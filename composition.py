"""Source-time camera decisions shared by project renders and rendered previews."""
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path


def decide(samples, profile, width, height):
    visible = [(t, sorted(boxes,key=lambda b:b[2]*b[3],reverse=True)) for t,boxes in samples if boxes]
    if width <= height or not samples or len(visible) < len(samples)*.5 or profile == 'tutorial':
        return {}
    def center(box):
        x,y,w,h = box
        return [min(1,max(0,x+w/2)), min(1,max(0,y+h/2))]
    pairs = [sorted([center(b) for b in boxes[:2]]) for _,boxes in visible if len(boxes)>=2]
    pairs = [pair for pair in pairs if pair[1][0]-pair[0][0]>.22]
    if len(pairs)>=len(samples)*.5 and profile!='gameplay':
        return dict(fit='stack', anchors=[[statistics.median(pair[i][k] for pair in pairs)
                    for k in range(2)] for i in range(2)])
    path = []
    for t,boxes in visible:
        x,y = center(boxes[0])
        if path:
            x,y = (.65*path[-1][1]+.35*x,.65*path[-1][2]+.35*y)
        path.append([round(t,3),round(x,4),round(y,4)])
    return dict(fit='webcam' if profile=='gameplay' else 'follow',camera=path)


def inspect(source, hits):
    try:
        import shortsmith as legacy
        legacy._load_detector()
    except (ImportError, RuntimeError, OSError) as exc:
        return [{} for _ in hits], str(exc)
    width=min(640,source['width']) // 2 * 2
    height=max(2,round(width*source['height']/source['width']/2)*2)
    result=[]
    for hit in hits:
        length=hit['end']-hit['start']
        shot_aware = hit.get('shot_aware', False) and hit['profile_used'] in ('podcast', 'interview')
        step=max(.2,length/240) if shot_aware else max(.5,length/32)
        cmd=['ffmpeg','-nostdin','-v','error','-ss',str(hit['start']),'-i',source['path'],
             '-t',str(length),'-an','-vf',f'fps={1/step},scale={width}:{height}',
             '-pix_fmt','bgr24','-f','rawvideo','-']
        samples=[]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            while data:=proc.stdout.read(width*height*3):
                frame=legacy.np.frombuffer(data,legacy.np.uint8).reshape(height,width,3)
                boxes=[]
                for candidate in legacy.detect_face_candidates(frame):
                    x,y,w,h=candidate['box']
                    boxes.append((x/width,y/height,w/width,h/height))
                samples.append((hit['start']+len(samples)*step,boxes))
            if proc.wait():
                raise ValueError('Camera analysis could not decode this clip')
        if shot_aware:
            boundaries = find_cuts(source['path'], hit['start'], hit['end'])
            result.append(dict(shots=direct_shots(samples, boundaries, hit['start'], hit['end'],
                                                  source['width'], source['height'])))
        else:
            result.append(decide(samples,hit['profile_used'],width,height))
    return result,''


def find_cuts(path, start, end):
    """Measure source cuts at the original frame rate, on bounded thumbnails."""
    command = ['ffmpeg', '-nostdin', '-hide_banner', '-v', 'info', '-ss', str(start),
               '-t', str(end-start), '-i', path, '-an',
               '-vf', "scale=160:-2,select='gt(scene,0.32)',showinfo", '-f', 'null', '-']
    result = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=180)
    if result.returncode:
        return None
    cuts = [start + float(pts) for pts in re.findall(r'showinfo[^\n]*pts_time:([\d.]+)', result.stderr)]
    # Skip imperceptibly short inserts rather than synthesizing a framing change
    # on them. Such a gap stays part of the next stable composition decision.
    accepted = []
    for t in cuts:
        if t - (accepted[-1] if accepted else start) >= .65 and end-t >= .65:
            accepted.append(t)
    # Extreme montage shots are better retained full-frame than recropped.
    return accepted if len(accepted) <= 23 else None


def direct_shots(samples, cuts, start, end, width, height):
    """Choose conservative framing independently for each source shot."""
    if cuts is None:
        return [dict(start=start, end=end, fit='blur',
                     camera_reason='Full image retained when source cuts cannot be tracked reliably')]
    bounds = [start, *cuts, end]
    shots = []
    spacing = statistics.median(b[0]-a[0] for a, b in zip(samples, samples[1:])) if len(samples) > 1 else 0
    guard = min(.2, max(0, spacing / 2))
    for a, b in zip(bounds, bounds[1:]):
        # The face sampler rounds to its output cadence; a sample close to a
        # measured source cut can already depict the following shot.
        left = a + guard if a != start else a
        right = b - guard if b != end else b
        frames = [(t, boxes) for t, boxes in samples if left <= t < right]
        decision = direct_shot(frames, width, height)
        shots.append(dict(start=a, end=b, **decision))
    return shots


def direct_shot(samples, width, height):
    fallback = dict(fit='blur', camera_reason='Full image retained when no portrait crop is reliable',
                    camera_evidence={'sample_count': len(samples)})
    if height >= width:
        return dict(fit='fit', camera_reason='Existing portrait composition retained')
    if height < 360 or len(samples) < 2:
        return fallback
    visible = [(t, [box for box in boxes if box[3] >= .12]) for t, boxes in samples]
    visible = [(t, boxes) for t, boxes in visible if boxes]
    evidence = dict(sample_count=len(samples), face_samples=len(visible))
    fallback['camera_evidence'] = evidence
    if len(visible) / len(samples) < .75:
        return fallback
    if sum(len(boxes) == 2 for _, boxes in visible) / len(samples) >= .75:
        paired = decide(visible, 'interview', width, height)
        if paired.get('fit') == 'stack':
            panel_width = min(1, height / width * 9/8)
            safe_pairs = 0
            for _, boxes in visible:
                if len(boxes) != 2:
                    continue
                safe = True
                for (x, _, face_w, _), anchor in zip(sorted(boxes), paired['anchors']):
                    left = min(1-panel_width, max(0, anchor[0]-panel_width/2))
                    margin = min(face_w*.15, .035)
                    safe &= left + margin <= x and x+face_w <= left+panel_width-margin
                safe_pairs += safe
            if safe_pairs / len(samples) >= .75:
                evidence['safe_pair_samples'] = safe_pairs
                return dict(paired, camera_reason='Two consistently visible subjects retained together',
                            camera_evidence=evidence)
        return fallback
    single = [(t, boxes[0]) for t, boxes in visible if len(boxes) == 1]
    if len(single) / len(samples) < .8:
        return fallback

    # Height bounds enlargement. A 480p source uses a taller sharp window than
    # fitting the landscape image, while keeping more source pixels per face.
    # Keep a sharp frame as tall as the source permits. At 1080p portrait,
    # height / 600 caps vertical enlargement at 3.2x for sources at least 360p.
    # The fit test below still requires side room in every reliable sample.
    preferred_fraction = min(1, max(.58, height / 600))
    centers = [x+w/2 for _, (x, _, w, _) in single]
    center = statistics.median(centers)

    def fits(anchor, box, crop_width):
        left = min(1-crop_width, max(0, anchor-crop_width/2))
        x, _, face_w, _ = box
        side_room = min(face_w*.35, .045)
        return left + side_room <= x and x + face_w <= left + crop_width - side_room

    def result(fraction, camera, style):
        result_evidence = dict(evidence, crop_fit_samples=len(single),
                               face_area_ratio=round(statistics.median(box[2]*box[3] for _, box in single), 4))
        return dict(fit='follow', camera=camera, focus_fraction=round(fraction, 3),
                    camera_evidence=result_evidence, camera_reason=style)

    medium_fraction = max(.58, preferred_fraction * .82)
    # A stable, distant face can justify a modestly taller image on a 360p
    # source. Keep the same shot and reserve horizontal room around the face.
    median_face_area = statistics.median(box[2]*box[3] for _, box in single)
    closer_fraction = min(.72, height / 520)
    if (closer_fraction > preferred_fraction and median_face_area <= .032
            and len(single) >= 8 and len(single) == len(samples)
            and max(centers) - min(centers) <= .08):
        closer_width = min(1, height / width * (9/16) / closer_fraction)
        if all(fits(center, (x-face_w*.45, y, face_w*1.9, face_h), closer_width)
               for _, (x, y, face_w, face_h) in single):
            return result(closer_fraction, [[single[0][0], round(center, 4), .5]],
                          'Taller stable portrait window with measured side room')

    for fraction in dict.fromkeys((preferred_fraction, medium_fraction)):
        crop_width = min(1, height / width * (9/16) / fraction)
        if all(fits(center, box, crop_width) for _, box in single):
            reason = ('Stable single-subject crop within the original camera shot'
                      if fraction == preferred_fraction else 'Wider stable crop preserves more space around the subject')
            return result(fraction, [[single[0][0], round(center, 4), .5]], reason)

    # Prefer a stable medium frame to artificial camera motion. Tracking is
    # a fallback when a credible subject actually moves within the shot.
    if max(abs(a-b) for a, b in zip(centers, centers[1:])) > .18:
        return fallback
    crop_width = min(1, height / width * (9/16) / medium_fraction)
    camera = []
    for i, (t, box) in enumerate(single):
        x = statistics.median(centers[max(0, i-2):i+3])
        if not fits(x, box, crop_width):
            return fallback
        if not camera or abs(x - camera[-1][1]) > .025:
            camera.append([round(t, 3), round(x, 4), .5])
    if len(camera) > 128:
        return fallback
    return result(medium_fraction, camera, 'Tracked medium crop follows measured subject movement')


def render_parts(segments, clip):
    """Expand source EDL only where a shot-specific rendering decision applies."""
    shots = clip.get('shots', [])
    for segment in segments:
        pts = {segment['start'], segment['end']}
        for shot in shots:
            pts.update(t for t in (shot['start'], shot['end']) if segment['start'] < t < segment['end'])
        points = sorted(pts)
        for a, b in zip(points, points[1:]):
            middle = (a+b)/2
            shot = next((item for item in shots if item['start'] <= middle < item['end']), None)
            part = dict(clip, **{key: value for key, value in shot.items()
                                 if key not in ('start', 'end')}) if shot else clip
            yield dict(segment, start=a, end=b), part


def validate(clip):
    path=clip.get('camera',[])
    if len(path)>128:
        raise ValueError('Too many camera positions')
    prev=-1
    for t,x,y in path:
        if not all(math.isfinite(v) for v in (t,x,y)) or t<=prev or not (0<=x<=1 and 0<=y<=1):
            raise ValueError('Invalid camera position')
        prev=t
    anchors=clip.get('anchors',[[.25,.5],[.75,.5]])
    if len(anchors)!=2 or any(len(a)!=2 or any(not 0<=v<=1 for v in a) for a in anchors):
        raise ValueError('Invalid stack positions')
    fraction = clip.get('focus_fraction', 1)
    if not math.isfinite(fraction) or not .5 <= fraction <= 1:
        raise ValueError('Invalid sharp picture height')
    shots = clip.get('shots', [])
    if len(shots) > 24:
        raise ValueError('Too many shot decisions')
    previous_end = 0
    for shot in shots:
        start, end = shot['start'], shot['end']
        if not (math.isfinite(start) and math.isfinite(end) and previous_end <= start < end):
            raise ValueError('Invalid shot timing')
        if shot.get('fit') not in ('fit', 'blur', 'follow', 'stack') or 'shots' in shot:
            raise ValueError('Invalid shot layout')
        validate(shot)
        previous_end = end


def graph(clip, start, w, h):
    def axis(index,default):
        path=clip.get('camera',[])
        if not path:
            return str(default)
        expr=str(path[-1][index])
        for a,b in reversed(list(zip(path,path[1:]))):
            u,v=a[index],b[index]
            interp=f'{u}+({v}-{u})*clip((t+{start}-{a[0]})/{b[0]-a[0]},0,1)'
            expr=f'if(lt(t+{start},{b[0]}),{interp},{expr})'
        return expr
    def crop(ow,oh,x,y):
        return (f'scale={ow}:{oh}:force_original_aspect_ratio=increase,'
                f"crop={ow}:{oh}:'clip(iw*({x})-ow/2,0,iw-ow)':'clip(ih*({y})-oh/2,0,ih-oh)',setsar=1")
    if clip['fit']=='follow':
        focus_h = max(2, round(h * clip.get('focus_fraction', 1) / 2) * 2)
        x, y = axis(1,clip['x']), axis(2,clip['y'])
        if focus_h == h:
            return crop(w,h,x,y)
        if clip.get('neutral_background'):
            return f'{crop(w,focus_h,x,y)},pad={w}:{h}:0:(oh-ih)/2:color=0x101923'
        return (f"split[ambient][sharp];[ambient]scale={w//4}:{h//4}:force_original_aspect_ratio=increase,"
                f"crop={w//4}:{h//4},boxblur=8:2,scale={w}:{h},setsar=1,eq=brightness=-0.18[base];"
                f"[sharp]{crop(w,focus_h,x,y)}[main];[base][main]overlay=0:(H-h)/2")
    if clip['fit']=='webcam':
        top=h//3//2*2
        return (f"split[a][b];[a]{crop(w,top,axis(1,clip['x']),axis(2,clip['y']))}[face];"
                f"[b]scale={w}:{h-top}:force_original_aspect_ratio=decrease,pad={w}:{h-top}:(ow-iw)/2:(oh-ih)/2,setsar=1[game];"
                '[face][game]vstack')
    a,b=clip.get('anchors',[[.25,.5],[.75,.5]])
    return f'split[a][b];[a]{crop(w,h//2,*a)}[left];[b]{crop(w,h//2,*b)}[right];[left][right]vstack'


if __name__=='__main__':
    from workspace import atomic
    source,hits=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    layouts,warning=inspect(source,hits)
    atomic(sys.argv[2],dict(layouts=layouts,warning=warning))

