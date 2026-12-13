"""Persistent manual editing workspace. Stdlib + native FFmpeg; no AI required.
All editing times are source seconds; ordered segments define edited time.
"""
import copy
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
import offline_scan
import composition
import editorial
import editorial_director
import editorial_memory
import feedback_interpreter
import story
import story_hooks
import editorial_assets
import motion_graphics
import semantic_editor

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('CLIPPS_PROJECTS', ROOT / 'projects')).resolve()
LOCK = threading.RLock()
ACTIVE = {}
LEGACY_BUSY = lambda: False


def number(value, low, high):
    n = float(value)
    if not math.isfinite(n) or not low <= n <= high:
        raise ValueError(f'Expected a finite number between {low} and {high}')
    return n


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def identity(path):
    p = Path(path).resolve()
    s = p.stat()
    return {'path': str(p), 'size': s.st_size, 'mtime_ns': s.st_mtime_ns}


def probe(path):
    path = str(Path(path).resolve(strict=True))
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams',
                        '-of', 'json', path], capture_output=True, encoding="utf-8", timeout=30)
    if r.returncode:
        raise ValueError('Cannot read this media. Check the codec or choose an undamaged file.')
    d = json.loads(r.stdout)
    v = next((s for s in d.get('streams', []) if s['codec_type'] == 'video'
              and not s.get('disposition', {}).get('attached_pic')), None)
    audio = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
    if not v and not audio:
        raise ValueError('No playable audio or video stream')
    has_video = bool(v)
    v = v or {}
    duration = number(d.get('format', {}).get('duration') or (v or audio).get('duration'), .01, 604800)
    def rate(s):
        try:
            a, b = s.split('/')
            return float(a) / float(b)
        except (ValueError, ZeroDivisionError, AttributeError):
            return 0
    rotation = int(float(v.get('tags', {}).get('rotate', 0)))
    for side in v.get('side_data_list', []):
        rotation = int(side.get('rotation', rotation))
    w, h = v.get('width', 720), v.get('height', 1280)
    if abs(rotation) % 180 == 90:
        w, h = h, w
    return dict(identity(path), duration=duration, width=w, height=h,
                fps=rate(v.get('avg_frame_rate')) or 30, rotation=rotation,
                audio=bool(audio), video=has_video, channels=(audio or {}).get('channels'),
                sample_rate=(audio or {}).get('sample_rate'), video_index=v.get('index'),
                codec=v.get('codec_name'), timing='source seconds; export CFR 30 fps')


def folder(pid):
    if not re.fullmatch(r'[0-9a-f]{32}', str(pid)):
        raise ValueError('Invalid project ID')
    return DATA / pid


def load(pid):
    with LOCK:
        p = json.loads((folder(pid) / 'project.json').read_text(encoding='utf-8'))
        if p.get('schema') == 1:
            p['source'].setdefault('video', True)
            p['schema'] = 2
        if p.get('schema') != 2:
            raise ValueError('Unsupported project schema; keep this file and use a compatible app version')
        return p


def validate(p):
    duration = number(p['source']['duration'], .01, 604800)
    if not isinstance(p['clips'], list) or len(p['clips']) > 100:
        raise ValueError('At most 100 clips per project')
    ids = set()
    for c in p['clips']:
        if not re.fullmatch(r'[0-9a-f]{32}', c['id']) or c['id'] in ids:
            raise ValueError('Invalid or duplicate clip ID')
        ids.add(c['id'])
        if not isinstance(c['segments'], list) or not 1 <= len(c['segments']) <= 100:
            raise ValueError('Each clip needs 1–100 ordered segments')
        for s in c['segments']:
            s['start'] = number(s['start'], 0, duration)
            s['end'] = number(s['end'], 0, duration)
            if s['end'] - s['start'] < 1 / 30:
                raise ValueError('Each segment must be at least one output frame')
        if c.get('caption_style','plain') not in ('plain','word','hype'):
            raise ValueError('Unknown caption style')
        if c.get('resolution','720p') not in ('720p','1080p'):
            raise ValueError('Choose 720p or 1080p')
        c['title'] = str(c.get('title', 'Clip'))[:160]
        if c.get('aspect') not in ('9:16', '16:9', '1:1'):
            raise ValueError('Choose 9:16, 16:9, or 1:1')
        if c.get('fit') not in ('fit', 'fill', 'blur','follow','stack','webcam'):
            raise ValueError('Choose fit, fill or blurred background')
        composition.validate(c)
        c['crf'] = int(number(c.get('crf',20),16,28))
        c['x'] = number(c.get('x', .5), 0, 1)
        c['y'] = number(c.get('y', .5), 0, 1)
        c['gain'] = number(c.get('gain', 0), -60, 12)
        c['font_size'] = number(c.get('font_size', 40), 16, 80)
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}', c.get('color', '#ffffff')):
            raise ValueError('Invalid caption color')
    if len(p.get('transcript', [])) > 50000:
        raise ValueError('Transcript is too large')
    for s in p.get('transcript', []):
        s['start'] = number(s['start'], 0, duration)
        s['end'] = number(s['end'], 0, duration)
        if s['end'] <= s['start']:
            raise ValueError('Caption end must follow its start')
        s['text'] = str(s['text'])[:2000]
    return p


def new_clip(start, end, title='New clip'):
    return dict(id=uuid.uuid4().hex, title=title, segments=[dict(start=start, end=end)],
                aspect='9:16', fit='fit', x=.5, y=.5, gain=0, mute=False,
                normalize=False, captions=True, font_size=40, color='#ffffff',
                platform='YouTube Shorts', resolution='720p')


def create(path):
    source = probe(path)
    first_clip = new_clip(0, min(30, source['duration']), 'Manual starting clip')
    if source['video'] and source['width'] > source['height']:
        # Preserve the entire widescreen image without black sidebars.
        first_clip['fit'] = 'blur'
    p = dict(schema=2, id=uuid.uuid4().hex, revision=0, title=Path(path).stem,
             source=source, transcript=[], clips=[first_clip],
             jobs=[], created=time.time(), updated=time.time())
    atomic(folder(p['id']) / 'project.json', p)
    return p


def save(pid, incoming):
    with LOCK:
        old = load(pid)
        if incoming.get('revision') != old['revision']:
            raise ValueError('Project changed in another tab. Reload before editing.')
        # Source, jobs and identity are server-owned.
        p = copy.deepcopy(old)
        for key in ('title', 'clips', 'transcript'):
            p[key] = incoming[key]
        validate(p)
        p['revision'] += 1
        p['updated'] = time.time()
        atomic(folder(pid) / 'project.json', p)
        return p


def cues(clip, transcript, emphasize=False):
    """Intersect source captions with every EDL segment and remap to edited time."""
    out, offset = [], 0.0
    for seg in clip['segments']:
        for cue in transcript:
            a, b = max(seg['start'], cue['start']), min(seg['end'], cue['end'])
            if b > a:
                text = cue['text']
                words = cue.get('words', [])
                if words and ''.join(text.split()) == ''.join(w['text'].strip() for w in words):
                    kept = [w for w in words if w['end'] > a and w['start'] < b]
                    if not kept:
                        continue
                    if emphasize:
                        for w in kept:
                            begin,finish=max(a,w['start']),min(b,w['end'])
                            if finish>begin:
                                out.append(dict(start=offset+begin-seg['start'],end=offset+finish-seg['start'],
                                                text=w['text'],emphasized=True))
                        continue
                    text = ' '.join(w['text'] for w in kept)
                    a, b = max(a, kept[0]['start']), min(b, kept[-1]['end'])
                elif clip.get('caption_engine') == 'professional' and (
                        a > cue['start'] + .001 or b < cue['end'] - .001):
                    continue
                out.append(dict(start=offset + a - seg['start'],
                                end=offset + b - seg['start'], text=text))
        offset += seg['end'] - seg['start']
    return sorted(out, key=lambda x: x['start'])


# Accent colours for the "hype" caption style, in ASS &HBBGGRR& order:
# yellow, red, green, purple — the rotating key-word colours viral clips use.
HYPE_ACCENTS = ('00D7FF', '4040FF', '78FF50', 'FF78AA')


def ass_text(text):
    """Keep subtitle control characters from becoming format commands."""
    return (text.replace(chr(92), chr(0xff3c)).replace('{', chr(0xff5b))
            .replace('}', chr(0xff5d)).replace(chr(13), '').replace(chr(10), chr(92) + 'N'))


def hype_events(cues):
    """Group word-level cues into short chunks shown together.

    Each Dialogue spans one word's timing but renders the WHOLE chunk, with the
    current word accented (colour + scale pop) — the karaoke look from viral
    Shorts: short uppercase phrase, key word flashes, rest stays white.
    """
    chunks, cur = [], []
    for cue in cues:
        if cur and (cue['start'] - cur[-1]['end'] > .6 or len(cur) >= 4):
            chunks.append(cur)
            cur = []
        cur.append(cue)
    if cur:
        chunks.append(cur)
    out, accent_i = [], 0
    for chunk in chunks:
        start, end = chunk[0]['start'], chunk[-1]['end']
        for i, w in enumerate(chunk):
            w_end = chunk[i + 1]['start'] if i + 1 < len(chunk) else end
            if w_end <= w['start']:
                w_end = w['start'] + .05
            words = []
            for j, other in enumerate(chunk):
                word = ass_text(other['text']).upper()
                if j == i and len(other['text'].strip()) >= 3:
                    word = (f'{{\\c&H{HYPE_ACCENTS[accent_i % len(HYPE_ACCENTS)]}&'
                            f'\\fscx115\\fscy115\\t(0,80,\\fscx100\\fscy100)}}{word}{{\\r}}')
                    accent_i += 1
                words.append(word)
            out.append((w['start'], w_end, ' '.join(words)))
    return out


def subtitles(clip, transcript, kind='srt'):
    def stamp(t):
        ms = round(t * 1000)
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f'{h:02}:{m:02}:{s:02}{"," if kind == "srt" else "."}{ms:03}'
    lines = ['WEBVTT\n'] if kind == 'vtt' else []
    for i, c in enumerate(cues(clip, transcript), 1):
        # SRT/VTT must not interpret user markup or timestamp delimiters.
        text = c['text'].replace('-->', '→').replace('<', '‹').replace('>', '›')
        lines.append(f'{i}\n{stamp(c["start"])} --> {stamp(c["end"])}\n{text}\n')
    return '\n'.join(lines)


def kill(proc):
    if proc.poll() is not None:
        return
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def update_job(pid, jid, **values):
    with LOCK:
        p = load(pid)
        j = next(j for j in p['jobs'] if j['id'] == jid)
        previous = j.get('stage')
        if previous in ('Local transcription', 'Measuring audio and motion',
                        'Checking local face layouts', 'Checking edit choices with optional local director'):
            if 'stage' in values and values['stage'] != previous and values.get('state') not in ('failed', 'cancelled', 'interrupted'):
                stages = j.setdefault('completed_stages', [])
                if previous not in stages:
                    stages.append(previous)
        j.update(values)
        atomic(folder(pid) / 'project.json', p)


def start(pid, action, clip_ids=None, language='auto', model='base', count=7, min_sec=20, max_sec=45, profile='auto', platform='YouTube Shorts', resolution='720p', out_dir=None, mode='scan', revision_of=None, feedback_id=None, confirm_feedback=False):
    with LOCK:
        if LEGACY_BUSY():
            raise ValueError('The automatic generator is running. Wait or stop it first.')
        p = load(pid)
        if identity(p['source']['path']) != {k: p['source'][k] for k in ('path', 'size', 'mtime_ns')}:
            raise ValueError('Source file changed. Import it as a new project to protect timing.')
        if profile not in offline_scan.PROFILES:
            raise ValueError('Unknown content profile')
        if platform not in ('custom', 'YouTube Shorts', 'TikTok', 'Instagram Reels', 'Facebook Reels', 'Vertical', 'Square', 'Landscape'):
            raise ValueError('Unknown export platform')
        if resolution not in ('720p', '1080p'):
            raise ValueError('Unknown export resolution')
        if action not in ('export', 'preview', 'analyze', 'scan', 'proxy', 'waveform', 'auto'):
            raise ValueError('Unknown action')
        selected = [c for c in p['clips'] if c['id'] in (clip_ids or [])]
        if action in ('export','preview') and not selected:
            raise ValueError('Select at least one clip')
        if action == 'waveform' and not p['source']['audio']:
            raise ValueError('This source has no audio waveform')
        if mode not in ('scan', 'analyze'):
            raise ValueError('Unknown analysis mode')
        smart = action == 'analyze' or (action == 'auto' and mode == 'analyze')
        if smart and not revision_of and p['source']['audio'] and not p['transcript']:
            # Smart transcription is optional. Detect missing packages before
            # creating a background job so the UI shows actionable advice.
            from importlib.util import find_spec
            missing = [name for name in ('numpy', 'faster_whisper')
                       if find_spec(name) is None]
            if missing and action == 'auto':
                mode = 'scan'
            elif missing:
                raise ValueError(
                    'Offline Smart needs local Python packages: ' + ', '.join(missing)
                    + '. Install them in the Python environment launching Clipps'
                    + ' (prefer a Python 3.11 virtual environment).'
                    + ' Or choose Pure offline (no models) to analyze without AI.')
        if not re.fullmatch(r'auto|[a-z]{2,3}', language) or model not in ('tiny', 'base', 'small', 'medium'):
            raise ValueError('Invalid transcription settings')
        count = int(number(count, 1, 30))
        min_sec = number(min_sec, 1, 600)
        max_sec = number(max_sec, min_sec, 600)
        export_dir = None
        if action in ('export', 'auto') and out_dir:
            export_dir = str(Path(out_dir))
            try:
                Path(export_dir).mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise ValueError(f'Cannot use that export folder: {e}')
        opts = dict(count=count, min_sec=min_sec, max_sec=max_sec, profile=profile,
                    platform=platform, resolution=resolution, out_dir=export_dir)
        if action == 'auto':
            opts.update(mode=mode, language=language, model=model)
            registry = global_preferences()
            if registry['enabled'] and not registry.get('paused'):
                opts.update(registry['profiles'].get(profile, {}).get('changes', {}))
            preferences = folder(pid) / 'editorial-preferences.json'
            if preferences.exists() and not registry.get('paused'):
                saved = json.loads(preferences.read_text(encoding='utf-8'))
                opts.update(saved.get(profile, {}))
            if revision_of:
                previous = next((j for j in p['jobs'] if j['id'] == revision_of and j['action'] == 'auto'), None)
                if not previous or not previous['files'] or identity(p['source']['path']) != previous['source_identity']:
                    raise ValueError('Choose a completed automatic job to revise')
                history_path = folder(pid) / previous['id'] / 'feedback.json'
                if not history_path.exists():
                    raise ValueError('Save revision feedback first')
                history = json.loads(history_path.read_text(encoding='utf-8'))
                feedback = next((entry for entry in history if entry['id'] == feedback_id), None)
                if not feedback or feedback['verdict'] != 'revise':
                    raise ValueError('Choose revision feedback')
                changes = feedback['changes']
                if feedback.get('status') == 'confirmation':
                    if confirm_feedback is not True:
                        raise ValueError('Confirm the proposed changes first')
                    changes = feedback['semantic_proposal']['changes']
                if not changes:
                    raise ValueError('Choose feedback with a supported correction')
                opts.update(revision_of=revision_of, feedback_id=feedback['id'],
                            revision_clip=feedback['clip'], changes=changes,
                            feedback_unhandled=feedback.get('unhandled', []),
                            profile=previous['options']['profile'], count=1)
            for existing in reversed(p['jobs']):
                if existing['id'] in ACTIVE and existing['action'] == 'auto' and existing['options'] == opts:
                    return existing
        if ACTIVE:
            raise ValueError('A workspace job is already running. Wait or cancel it first.')
        jid = uuid.uuid4().hex
        job = dict(id=jid, action=action, state='queued', stage='queued', progress=None,
                   files=[], error='', options=opts, revision=p['revision'], created=time.time())
        if action == 'auto':
            job['source_identity'] = identity(p['source']['path'])
        p['jobs'] = (p['jobs'] + [job])[-30:]
        atomic(folder(pid) / 'project.json', p)
        launch(p, job, selected, language, model)
        return job


def launch(p, job, selected, language, model):
    ACTIVE[job['id']] = dict(cancel=threading.Event(), proc=None, shutdown=False)
    threading.Thread(target=worker, args=(p, job, selected, language, model), daemon=True).start()


def resume(pid, jid):
    with LOCK:
        p = load(pid)
        job = next((j for j in p['jobs'] if j['id'] == jid), None)
        if not job or job['action'] != 'auto':
            raise ValueError('No automatic job found')
        if jid in ACTIVE:
            return job
        if ACTIVE or LEGACY_BUSY():
            raise ValueError('Wait for the active job to finish')
        if job['state'] not in ('interrupted', 'failed'):
            raise ValueError('Only interrupted or failed jobs can be resumed')
        if identity(p['source']['path']) != job['source_identity'] or p['revision'] != job['revision']:
            raise ValueError('Source or edits changed. Start a new job.')
        job.update(state='queued', stage='Resuming', error='')
        atomic(folder(pid) / 'project.json', p)
        launch(p, job, [], job['options']['language'], job['options']['model'])
        return job


def worker(p, job, selected, language, model):
    pid, jid = p['id'], job['id']
    ctl = ACTIVE[jid]
    work = folder(pid) / jid
    def run(args):
        if ctl['cancel'].is_set():
            raise InterruptedError('Cancelled')
        with open(work / 'process.log', 'w', encoding='utf-8') as log:
            proc = subprocess.Popen(args, cwd=work, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=os.name != 'nt',
                                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            with LOCK:
                ctl['proc'] = proc
            try:
                while proc.poll() is None:
                    if ctl['cancel'].wait(.15):
                        kill(proc)
                        raise InterruptedError('Cancelled')
                if proc.returncode:
                    raise RuntimeError((work / 'process.log').read_text(encoding='utf-8', errors='replace')[-2500:])
            finally:
                if proc.poll() is None:
                    kill(proc)
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                with LOCK:
                    ctl['proc'] = None
        with (work / 'stages.log').open('a', encoding='utf-8') as history:
            history.write((work / 'process.log').read_text(encoding='utf-8', errors='replace') + '\n')
        if ctl['cancel'].is_set():
            raise InterruptedError('Cancelled')
    try:
        work.mkdir(exist_ok=True)
        if ctl['cancel'].is_set():
            raise InterruptedError('Cancelled')
        update_job(pid, jid, state='running', stage=job['action'])
        if job['action'] == 'proxy':
            source = p['source']
            partial = work / 'preview.partial.mp4'
            cmd = ['ffmpeg','-nostdin','-v','error','-y','-i',source['path']]
            if source.get('video', True):
                cmd += ['-map', f"0:{source['video_index']}" if source.get('video_index') is not None else '0:v:0',
                        '-vf', "scale=640:640:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"]
            else:
                cmd += ['-filter_complex','[0:a]showwaves=s=360x640:mode=cline:rate=30[v]','-map','[v]']
            run(cmd + ['-map','0:a:0?','-c:a','aac','-c:v','libx264','-threads','2','-r','30',
                       '-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(partial)])
            if abs(probe(partial)['duration'] - source['duration']) > .3:
                raise ValueError('Preview duration differs from source')
            with LOCK:
                if ctl['cancel'].is_set():
                    raise InterruptedError('Cancelled')
                current = load(pid)
                if identity(source['path']) != {k: source[k] for k in ('path','size','mtime_ns')}:
                    raise ValueError('Source changed during preview generation')
                proxy = folder(pid) / 'preview.mp4'
                os.replace(partial,proxy)
                current['proxy'] = str(proxy)
                atomic(folder(pid) / 'project.json', current)
            update_job(pid,jid,state='completed',stage='Preview ready',progress=1)
        elif job['action'] == 'waveform':
            run([os.sys.executable, str(ROOT / 'workspace.py'), '--waveform',
                 p['source']['path'], str(work / 'waveform.json'), str(p['source']['duration'])])
            with LOCK:
                current = load(pid)
                current['waveform'] = json.loads((work / 'waveform.json').read_text())
                atomic(folder(pid) / 'project.json', current)
            update_job(pid, jid, state='completed', stage='completed')
        elif job['action'] == 'auto' and (work / 'plan.json').exists():
            checkpoint = editorial.load_checkpoint(work / 'plan.json', job)
            finish_auto(p, job, checkpoint, work, run, ctl)
        elif job['action'] == 'auto' and job['options'].get('revision_of'):
            previous_id = job['options']['revision_of']
            previous = next(j for j in p['jobs'] if j['id'] == previous_id)
            original = editorial.load_checkpoint(folder(pid) / previous_id / 'plan.json', previous)
            checkpoint = editorial.revise(original, job)
            atomic(work / 'plan.json', checkpoint)
            finish_auto(p, job, checkpoint, work, run, ctl)
        elif job['action'] in ('scan','analyze','auto'):
            transcript = None
            cues_for_ranking = p['transcript']
            smart = job['action'] == 'analyze' or job['options'].get('mode') == 'analyze'
            if smart and not cues_for_ranking and p['source']['audio']:
                update_job(pid,jid,stage='Local transcription')
                try:
                    run([os.sys.executable, str(ROOT / 'workspace.py'), '--transcribe',
                         p['source']['path'], str(work / 'transcript.json'), language, model])
                except RuntimeError as error:
                    if job['action'] != 'auto' or 'Whisper model is not on this disk' not in str(error):
                        raise
                    update_job(pid, jid, analysis_warning='Local speech model unavailable. Using audio and motion signals.')
                else:
                    transcript = json.loads((work / 'transcript.json').read_text(encoding='utf-8'))
                    cues_for_ranking = transcript['segments']
            update_job(pid,jid,stage='Measuring audio and motion')
            cache = folder(pid) / 'signals-v2.json'
            try:
                data = json.loads(cache.read_text(encoding='utf-8'))
                if not isinstance(data.get('signals'), dict):
                    data = {}
            except (OSError, ValueError, AttributeError):
                data = {}
            source_id = identity(p['source']['path'])
            if data.get('source') != source_id:
                atomic(work / 'source.json', p['source'])
                run([os.sys.executable, str(ROOT / 'offline_scan.py'), str(work / 'source.json'),
                     str(work / 'signals.json')])
                data = dict(source=source_id, signals=json.loads((work / 'signals.json').read_text()))
                atomic(cache, data)
            opts = job['options']
            hits = offline_scan.rank(p['source'], data['signals'], cues_for_ranking, opts['count'],
                                     opts['min_sec'], opts['max_sec'], opts['profile'])
            if job['action'] == 'auto' and cues_for_ranking and opts['profile'] in ('auto', 'podcast', 'interview'):
                passages = story.select(cues_for_ranking, opts['min_sec'], opts['max_sec'],
                                        p['source']['duration'],
                                        profile='podcast' if opts['profile'] == 'podcast' else 'interview')
                passages, semantic_report = semantic_editor.rerank(cues_for_ranking, passages)
                update_job(pid, jid, semantic=semantic_report)
                hits = [dict(story_hooks.refine(hit, cues_for_ranking, opts['min_sec'], opts['max_sec']), shot_aware=True)
                        for hit in passages[:opts['count'] * 2]]
                if not hits:
                    update_job(pid, jid, analysis_warning='No transcript passages passed the offline story evidence checks.')
            layouts = [{} for _ in hits]
            if smart and hits and p['source'].get('video',True):
                update_job(pid,jid,stage='Checking local face layouts')
                atomic(work/'camera-input.json',[p['source'],hits])
                run([os.sys.executable,str(ROOT/'composition.py'),str(work/'camera-input.json'),str(work/'camera.json')])
                camera=json.loads((work/'camera.json').read_text(encoding='utf8'))
                layouts=camera['layouts']
                if camera['warning']:
                    update_job(pid,jid,camera_warning=camera['warning'])
            if job['action'] == 'auto':
                use_director = bool(cues_for_ranking) and editorial_director.enabled(opts['count'])
                checkpoint = editorial.plan(job, p['source'], hits, layouts, cues_for_ranking,
                                            candidate_limit=editorial_director.MAX_CANDIDATES if use_director else None)
                if use_director and checkpoint['clips']:
                    update_job(pid, jid, stage='Checking edit choices with optional local director')
                    checkpoint = editorial_director.direct(checkpoint, p['source'], opts)
                    update_job(pid, jid, director=checkpoint['director'])
                atomic(work / 'plan.json', checkpoint)
                finish_auto(p, job, checkpoint, work, run, ctl)
                return
            with LOCK:
                current = load(pid)
                if ctl['cancel'].is_set():
                    raise InterruptedError('Cancelled')
                if current['revision'] != p['revision'] or source_id != identity(p['source']['path']):
                    raise ValueError('Project or media changed during analysis. Run the scan again.')
                if transcript is not None:
                    current['transcript'] = cues_for_ranking
                    current['analysis'] = {key: transcript.get(key) for key in ('provider','timing','model','language')}
                known = {c.get('suggestion', {}).get('origin') for c in current['clips']}
                added = 0
                for hit,layout in zip(hits,layouts):
                    origin = f"{opts['profile']}:{hit['start']:.3f}:{hit['end']:.3f}"
                    if origin in known:
                        continue
                    clip = new_clip(hit['start'], hit['end'], f"Highlight at {hit['peak']}s")
                    clip['platform'] = opts['platform']
                    clip['resolution'] = opts['resolution']
                    if opts['platform'] == 'Square':
                        clip['aspect'] = '1:1'
                    elif opts['platform'] == 'Landscape':
                        clip['aspect'] = '16:9'
                    if p['source'].get('video', True) and p['source']['width'] > p['source']['height']:
                        # Safe default for a landscape clip until face/screen
                        # analysis supplies a more specific layout.
                        clip['fit'] = 'blur'
                    clip['suggestion'] = dict(hit, origin=origin, profile=opts['profile'], version=1,
                        warning='Review context and payoff.', excerpt='', provider='offline-signals')
                    clip.update(layout)
                    clip['normalize'] = p['source']['audio']
                    clip['suggestion']['excerpt'] = ' '.join(c['text'] for c in cues_for_ranking
                        if c['start'] < hit['end'] and c['end'] > hit['start'])[:800]
                    current['clips'].append(clip)
                    added += 1
                validate(current)
                current['revision'] += 1
                current['updated'] = time.time()
                atomic(folder(pid) / 'project.json', current)
            update_job(pid, jid, state='completed', stage=f'{added} new suggestions', progress=1)
        else:
            files = []
            for idx, c in enumerate(selected):
                update_job(pid, jid, stage=f'Rendering {idx + 1}/{len(selected)}', progress=idx / len(selected))
                name = re.sub(r'[^\w-]+', '_', c['title']).strip('_.')[:70] or 'clip'
                dest = work / f'{idx+1:02}_{name}.mp4'
                render(p, c, dest, run)
                files.append(str(dest))
            # Copy finished clips and their sidecars to the requested export
            # folder, so they are not buried in projects/<id>/<job>/. Sidecars
            # keep the MP4's final stem, so subtitle files still auto-load.
            export_dir = job['options'].get('out_dir')
            copied = []
            if export_dir:
                root = Path(export_dir)
                for f in files:
                    src = Path(f)
                    target = root / src.name
                    if target.exists():
                        target = root / f'{src.stem} ({uuid.uuid4().hex[:4]}){src.suffix}'
                    shutil.copy2(src, target)
                    copied.append(str(target))
                    for ext in ('.srt', '.vtt', '.json'):
                        side = src.with_suffix(ext)
                        if side.exists():
                            shutil.copy2(side, root / (target.stem + ext))
            update_job(pid, jid, state='completed', stage='completed', progress=1, files=files,
                       exported_to=export_dir or '', copied=copied)
    except InterruptedError:
        update_job(pid, jid, state='interrupted' if ctl['shutdown'] else 'cancelled',
                   stage='interrupted' if ctl['shutdown'] else 'cancelled')
    except Exception as e:
        update_job(pid, jid, state='failed', stage='failed', error=str(e)[-2500:])
    finally:
        # Delete only this job's intermediates, retain final MP4/caption files and diagnostic log.
        for item in work.glob('*'):
            if item.name.endswith('.partial.mp4') or re.fullmatch(r'part_\d+\.mp4|concat.txt|captions.ass', item.name):
                item.unlink(missing_ok=True)
        with LOCK:
            ACTIVE.pop(jid, None)


def finish_auto(project, job, plan, work, run, control):
    pid, jid = project['id'], job['id']
    source = project['source']['path']

    def verify_inputs():
        if control['cancel'].is_set():
            raise InterruptedError('Cancelled')
        if identity(source) != job['source_identity'] or load(pid)['revision'] != job['revision']:
            raise ValueError('Source or edits changed. Start a new job.')

    snapshot = dict(project, transcript=plan['transcript'])
    files = []
    for index, event in enumerate(plan['clips'], 1):
        verify_inputs()
        update_job(pid, jid, stage=f"Rendering {index}/{len(plan['clips'])}", progress=(index-1)/len(plan['clips']))
        dest = work / f'{index:02}_highlight.mp4'
        if not editorial.artifact_valid(dest, event):
            clip = new_clip(event['start'], event['end'], event['title'])
            clip.update(event['render'])
            clip['require_active_word'] = job['options'].get('changes', {}).get('captions') == 'active_word'
            clip['suggestion'] = event
            repairs = []
            try:
                render(snapshot, clip, dest, run)
            except (ValueError, RuntimeError) as error:
                if not clip.get('shots'):
                    raise
                repairs.append({'reason': str(error)[-500:], 'action': 'Retry with full-frame composition'})
                clip.pop('shots')
                clip['fit'] = 'blur'
                update_job(pid, jid, stage=f'Correcting camera render {index}/{len(plan["clips"])}')
                render(snapshot, clip, dest, run)
            update_job(pid, jid, stage=f'Checking clip {index}/{len(plan["clips"])}')
            run(['ffmpeg', '-nostdin', '-v', 'info', '-i', str(dest), '-an',
                 '-vf', 'blackdetect=d=0.25:pix_th=0.10', '-f', 'null', '-'])
            visual_report = (work / 'process.log').read_text(encoding='utf-8', errors='replace')
            sidecar = json.loads(dest.with_suffix('.json').read_text(encoding='utf-8'))
            sidecar['editorial_qc'] = {
                'story_verified': False,
                'black_intervals': [list(map(float, match)) for match in re.findall(
                    r'black_start:([0-9.]+) black_end:([0-9.]+) black_duration:([0-9.]+)', visual_report)],
                'repair_attempts': repairs,
                'composition': clip.get('shots', [{'fit': clip['fit']}]),
                'independent_review': 'pending',
            }
            atomic(dest.with_suffix('.json'), sidecar)
            if project['source']['audio']:
                run(['ffmpeg', '-nostdin', '-v', 'info', '-i', str(dest), '-vn',
                     '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'])
                report = (work / 'process.log').read_text(encoding='utf-8', errors='replace')
                match = re.search(r'\{\s*"input_i".*?\}', report, re.S)
                if not match:
                    raise ValueError('Final audio measurement unavailable')
                values = json.loads(match.group())
                sidecar = json.loads(dest.with_suffix('.json').read_text(encoding='utf-8'))
                sidecar['final_audio'] = {key: values[key] for key in ('input_i', 'input_tp', 'input_lra')}
                atomic(dest.with_suffix('.json'), sidecar)
            atomic(dest.with_suffix('.validated.json'), editorial.artifact_manifest(dest, event))
        files.append(str(dest))
        update_job(pid, jid, rendered_count=len(files), progress=index/len(plan['clips']))
    verify_inputs()
    export_dir = job['options']['out_dir']
    copied = []
    publication = None
    if export_dir and files:
        root = Path(export_dir)
        target = root / f'CLIPPS-{jid}'
        staging = root / f'.CLIPPS-{jid}.partial'
        if not target.exists():
            staging.mkdir(exist_ok=True)
            for file in files:
                for member in editorial.members(Path(file)):
                    verify_inputs()
                    shutil.copy2(member, staging / member.name)
            publication = staging, target
        checked = staging if publication else target
        for file in files:
            for member in editorial.members(Path(file)):
                if editorial.digest(member) != editorial.digest(checked / member.name):
                    raise ValueError('Export destination contains a different or incomplete delivery')
        copied = [str(target / Path(f).name) for f in files]
    with LOCK:
        verify_inputs()
        if publication:
            os.replace(*publication)
        label = f"{len(files)} of {job['options']['count']} clips delivered" if files else 'No suitable clips found'
        director_status = plan.get('director', {}).get('status')
        if director_status == 'fallback':
            label += ' (local director unavailable, used offline selection)'
        elif director_status == 'abstained':
            label = 'Local director found no suitable clips'
        update_job(pid, jid, state='completed', stage=label, progress=1, files=files,
                   exported_to=export_dir or '', copied=copied)


def render(p, c, dest, run):
    """Same EDL drives render and UI playback. Accurate re-encoded cuts, 30fps output."""
    w, h = {'9:16': (720, 1280), '16:9': (1280, 720), '1:1': (720, 720)}[c['aspect']]
    if c.get('resolution') == '1080p':
        w, h = w * 3 // 2, h * 3 // 2
    work = dest.parent
    def video_filter(c, source_start):
        if c['fit'] in ('stack', 'follow', 'webcam', 'portrait'):
            return composition.graph(c, source_start, w, h)
        if c['fit'] == 'fit':
            vf = f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2'
        elif c['fit'] == 'blur':
            vf = (f'split[base][subject];[base]scale={w//4}:{h//4}:force_original_aspect_ratio=increase,'
                  f'crop={w//4}:{h//4},boxblur=8,scale={w}:{h},setsar=1[bg];'
                  f'[subject]scale={w}:{h}:force_original_aspect_ratio=decrease,setsar=1[fg];'
                  '[bg][fg]overlay=(W-w)/2:(H-h)/2')
        else:
            vf = (f'scale={w}:{h}:force_original_aspect_ratio=increase,'
                  f'crop={w}:{h}:(iw-ow)*{c["x"]}:(ih-oh)*{c["y"]}')
        return vf

    parts = []
    for i, (seg, part_clip) in enumerate(composition.render_parts(c['segments'], c)):
        part = work / f'part_{i}.mp4'
        vf = video_filter(part_clip, seg['start'])
        cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-ss', str(seg['start']),
               '-i', p['source']['path'], '-t', str(seg['end'] - seg['start']),
               '-map', '0:v:0', '-vf', vf + ',setsar=1', '-r', '30',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(c.get('crf',20)), '-pix_fmt', 'yuv420p']
        if not p['source'].get('video', True):
            i_map = cmd.index('-map')
            cmd[i_map:i_map+4] = ['-filter_complex',
                f'[0:a:0]showwaves=s={w}x{h}:mode=cline:rate=30:colors=0x81c8ff,setsar=1[wave]',
                '-map', '[wave]']
        elif p['source'].get('video_index') is not None:
            cmd[cmd.index('-map')+1] = f"0:{p['source']['video_index']}"
        if p['source']['audio'] and not c['mute']:
            af = f'volume={c["gain"]}dB'
            cmd += ['-map', '0:a:0', '-af', af, '-c:a', 'aac', '-ar', '48000', '-ac', '2']
        else:
            cmd += ['-an']
        run(cmd + [str(part)])
        parts.append(part)
    (work / 'concat.txt').write_text(''.join(f"file '{x.name}'\n" for x in parts), encoding='utf-8')
    temp = dest.with_suffix('.partial.mp4')
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '1', '-i', 'concat.txt']
    effects = (c.get('suggestion') or {}).get('enhancements', {})
    final_input = ['-f', 'concat', '-safe', '1', '-i', 'concat.txt']
    if effects.get('b_roll') or effects.get('music'):
        assembly = work / 'asset-input.partial.mp4'
        mixed = work / 'asset-mix.partial.mp4'
        run(cmd + ['-c', 'copy', str(assembly)])
        duration = sum(seg['end'] - seg['start'] for seg in c['segments'])
        if editorial_assets.apply(assembly, mixed, effects, run, duration=duration, width=w, height=h):
            final_input = ['-i', str(mixed)]
            cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-y'] + final_input
    mapped = cues(c, p['transcript'], emphasize=c.get('caption_style') in ('word', 'hype'))
    caption_qc = None
    if c['captions'] and p['transcript'] and c.get('caption_engine') == 'professional':
        import captions_professional
        focus = [card['caption_focus'] for card in effects.get('graphics') or [] if card.get('caption_focus')]
        ass, caption_qc = captions_professional.build(dict(c, caption_focus=focus), p['transcript'], w, h)
        if c.get('require_active_word') and (
                not caption_qc['active_word_events'] or caption_qc['active_word_fallback_phrases']
                or caption_qc['untimed_clipped_cues']):
            raise ValueError('This clip needs measured timing for every caption phrase before active-word highlighting can be applied.')
        (work / 'captions.ass').write_text(ass, encoding='utf-8')
        cmd += ['-vf', 'subtitles=captions.ass', '-c:v', 'libx264', '-preset', 'veryfast',
                '-crf', str(c.get('crf', 20)), '-c:a', 'copy']
    elif c['captions'] and mapped:
        # ASS dialogue is plain text; strip override syntax and escape line breaks.
        def ts(t):
            cs = round(t * 100)
            hh, cs = divmod(cs, 360000)
            mm, cs = divmod(cs, 6000)
            ss, cs = divmod(cs, 100)
            return f'{hh}:{mm:02}:{ss:02}.{cs:02}'
        events_header = ('[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n')
        if c.get('caption_style') == 'hype':
            # The viral-Shorts look: heavy uppercase text in short chunks, the
            # spoken word popping in a rotating accent colour. Sits higher than
            # the plain style so it floats over the action.
            header = (f'Style: Hype,Arial Black,{int(c["font_size"] * 1.4)},&H00FFFFFF,&H00FFFFFF,'
                      '&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,4,1,2,40,40,'
                      f'{int(h * 0.18)},1\n')
            ass = (f'[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\n'
                   '[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n'
                   + header + events_header)
            for s, e, txt in hype_events(mapped):
                txt = txt.replace('\r', '').replace('\n', r'\N')
                ass += f'Dialogue: 0,{ts(s)},{ts(e)},Hype,,0,0,0,,{txt}\n'
        else:
            color = c['color'].lstrip('#')
            bgr = color[4:6] + color[2:4] + color[0:2]
            header = (f'Style: Default,Arial,{c["font_size"]},&H00{bgr},&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,1,2,50,50,90,1\n')
            ass = (f'[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\n'
                   '[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n'
                   + header + events_header)
            for cue in mapped:
                txt = ass_text(cue['text'])
                if cue.get('emphasized'):
                    txt = r'{\fscx108\fscy108\t(0,90,\fscx100\fscy100)}' + txt
                ass += f'Dialogue: 0,{ts(cue["start"])},{ts(cue["end"])},Default,,0,0,0,,{txt}\n'
        (work / 'captions.ass').write_text(ass, encoding='utf-8')
        cmd += ['-vf', 'subtitles=captions.ass', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(c.get('crf',20)), '-c:a', 'copy']
    else:
        cmd += ['-c', 'copy']
    graphics = motion_graphics.build(effects.get('graphics'), w, h)
    if graphics:
        (work / 'graphics.ass').write_text(graphics, encoding='utf-8')
        pane = motion_graphics.layout_filter(effects.get('graphics'), w, h, clip=c, source=p['source'])
        if '-vf' in cmd:
            idx = cmd.index('-vf') + 1
            cmd[idx] = ','.join(filter(None, (pane, cmd[idx], 'subtitles=graphics.ass')))
        else:
            cmd = cmd[:-2] + ['-vf', ','.join(filter(None, (pane, 'subtitles=graphics.ass'))),
                              '-c:v', 'libx264', '-crf', '20', '-c:a', 'copy']
    if c['normalize'] and not c['mute'] and p['source']['audio']:
        norm = 'loudnorm=I=-16:TP=-1.5:LRA=11'
        run(['ffmpeg','-nostdin','-v','info'] + final_input +
            ['-vn','-af',norm+':print_format=json','-f','null','-'])
        log = (work / 'process.log').read_text(encoding='utf-8',errors='replace')
        stats = re.search(r'\{\s*"input_i".*?\}',log,re.S)
        if stats:
            values = json.loads(stats.group())
            fields = {'measured_I':'input_i','measured_TP':'input_tp','measured_LRA':'input_lra',
                      'measured_thresh':'input_thresh','offset':'target_offset'}
            if all(math.isfinite(float(values[k])) for k in fields.values()):
                norm += ''.join(f':{k}={values[v]}' for k,v in fields.items()) + ':linear=true'
        cmd += ['-c:a','aac','-af',norm,'-ar','48000']
        if '-c' in cmd:
            cmd[cmd.index('-c')] = '-c:v'
    run(cmd + ['-movflags', '+faststart', str(temp)])
    actual = probe(temp)
    expected = sum(s['end'] - s['start'] for s in c['segments'])
    if (actual['width'], actual['height']) != (w, h) or abs(actual['duration'] - expected) > max(.25, len(parts) / 30 + .1):
        raise ValueError('Export validation failed: dimensions or duration did not match the edit')
    if actual['audio'] != bool(p['source']['audio'] and not c['mute']):
        raise ValueError('Export validation failed: audio stream mismatch')
    run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(temp), '-f', 'null', '-'])
    os.replace(temp, dest)
    seconds = actual['duration']
    if w > h or seconds > 180:
        shorts = 'Outside the square/vertical or three-minute Shorts limits.'
    elif seconds > 60:
        shorts = 'An active copyright claim can block this Short worldwide.'
    else:
        shorts = 'Review rights before publishing.'
    atomic(dest.with_suffix('.json'), dict(source=identity(p['source']['path']), segments=c['segments'],
        dimensions=[w,h], duration=actual['duration'], fps=actual['fps'], codec=actual['codec'],
        audio=actual['audio'], review_rights=True, youtube_shorts_note=shorts, suggestion=c.get('suggestion'), caption_qc=caption_qc))
    for kind in ('srt', 'vtt'):
        dest.with_suffix('.' + kind).write_text(subtitles(c, p['transcript'], kind), encoding='utf-8')


def shutdown():
    with LOCK:
        for ctl in list(ACTIVE.values()):
            ctl['shutdown'] = True
            ctl['cancel'].set()
            if ctl.get('proc'):
                kill(ctl['proc'])


def recover():
    DATA.mkdir(parents=True, exist_ok=True)
    for path in DATA.glob('*/project.json'):
        try:
            p = json.loads(path.read_text(encoding='utf-8'))
            if p.get('schema') not in (1, 2):
                continue
            changed = False
            for j in p.get('jobs', []):
                if j['state'] in ('queued', 'running'):
                    j.update(state='interrupted' if j.get('action') == 'auto' else 'failed', stage='interrupted', error='Application stopped during this job. Retry when ready.')
                    changed = True
            if changed:
                atomic(path, p)
        except (ValueError, OSError):
            continue


def global_preferences():
    path = DATA / 'global-editorial-preferences.json'
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return {'enabled': False, 'profiles': {}}


def interpret_feedback(pid, body):
    if not feedback_interpreter.enabled() or body.get('verdict') != 'revise':
        return None
    note = body.get('note', '')
    if not isinstance(note, str) or len(note) > 1000:
        raise ValueError('Feedback must be at most 1,000 characters')
    if not note.strip():
        return None
    project = load(pid)
    job = next((job for job in project['jobs'] if job['id'] == body['job']
                and job['action'] == 'auto' and job['state'] == 'completed'), None)
    clip = body.get('clip')
    if not job or type(clip) is not int or not 0 <= clip < len(job['files']):
        raise ValueError('Choose a completed automatic clip')
    try:
        plan = editorial.load_checkpoint(folder(pid) / job['id'] / 'plan.json', job)
        event = plan['clips'][clip]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return {}, [], ['The source editing plan is unavailable for this delivery.'], False
    profile = job['options']['profile']
    registry = global_preferences()
    preferences = {}
    if not registry.get('paused'):
        if registry.get('enabled'):
            preferences.update(registry['profiles'].get(profile, {}).get('changes', {}))
        local = editorial_memory.read(folder(pid) / 'editorial-preferences.json', {})
        preferences.update(local.get(profile, {}))
    quality = {}
    if os.environ.get('CLIPPS_FEEDBACK_REASONING') == 'outcome':
        measured = editorial_memory.clip_details(job, clip)
        quality = {
            key: {k: values[k] for k in fields if k in values}
            for key, fields in (
                ('caption_qc', ('font_phone_px', 'word_timed', 'max_lines', 'subject_overlap_estimate')),
                ('audio_qc', ('input_i', 'input_tp')),
            )
            if isinstance(values := measured.get(key), dict)
        }
    return feedback_interpreter.interpret(note, event, plan['transcript'], preferences, quality=quality)


def api(handler, method, route, query):
    """Return True when a workspace route was handled."""
    if route in ('/', '/index.html', '/editor') and method == 'GET':
        page = 'editor.html' if route == '/editor' else 'studio.html'
        handler._send(200, (ROOT / page).read_text(encoding='utf-8'), 'text/html; charset=utf-8')
        return True
    if not route.startswith('/api/workspace/'):
        return False
    try:
        op = route.rsplit('/', 1)[-1]
        pid = (query.get('id') or [''])[0]
        if method == 'GET':
            if op == 'list':
                result = []
                for path in DATA.glob('*/project.json'):
                    try:
                        p = load(path.parent.name)
                        result.append({k: p[k] for k in ('id', 'title', 'updated')})
                    except (ValueError, OSError, KeyError):
                        continue
                handler._send(200, sorted(result, key=lambda p: p['updated'], reverse=True))
            elif op == 'preferences':
                handler._send(200, global_preferences())
            elif op == 'editorial-memory':
                with LOCK:
                    registry = global_preferences()
                    rows = editorial_memory.history(DATA)
                    archive = editorial_memory.read(DATA / 'editorial-memory-imports.json', [])
                    handler._send(200, dict(schema=1, registry=registry, history=rows + archive,
                                            proposals=editorial_memory.proposals(rows, registry),
                                            project_preferences=editorial_memory.project_preferences(DATA)))
            elif op == 'project':
                handler._send(200, load(pid))
            elif op == 'download':
                job_id = (query.get('job') or [''])[0]
                job = next((j for j in load(pid)['jobs'] if j['id'] == job_id and
                            j['state'] == 'completed' and j.get('files')), None)
                if job is None:
                    raise ValueError('Choose a completed delivery')
                with tempfile.TemporaryDirectory(dir=DATA) as directory:
                    archive = Path(directory) / 'CLIPPS-Shorts.zip'
                    with zipfile.ZipFile(archive, 'w', allowZip64=True) as bundle:
                        for index, file in enumerate(job['files'], 1):
                            bundle.write(file, f'CLIPPS-{index:02}.mp4')
                    handler._serve_file(str(archive))
            elif op == 'file':
                p = load(pid)
                path = (query.get('path') or [''])[0]
                allowed = {p['source']['path']}
                if p.get('proxy'):
                    allowed.add(p['proxy'])
                for j in p['jobs']:
                    for f in j.get('files', []):
                        allowed.update((f, str(Path(f).with_suffix('.srt')), str(Path(f).with_suffix('.vtt')), str(Path(f).with_suffix('.json'))))
                # Windows may canonicalize the drive/path spelling during import.
                # Compare resolved paths instead of raw strings, but serve only
                # the already approved project path, never an arbitrary request.
                canonical = lambda candidate: os.path.normcase(os.path.realpath(candidate))
                approved = {canonical(candidate): candidate for candidate in allowed}
                selected = approved.get(canonical(path)) if path else None
                if selected is None:
                    raise ValueError('File is not part of this project')
                handler._serve_file(selected)
            else:
                raise ValueError('Unknown workspace operation')
        else:
            body = handler._json_body()
            if op == 'create':
                result = create(body['source'])
            elif op == 'save':
                result = save(pid, body)
            elif op in ('export', 'preview', 'analyze', 'scan', 'proxy', 'waveform', 'auto'):
                result = start(pid, op, body.get('clips'), body.get('language', 'auto'), body.get('model', 'base'), body.get('count', 7), body.get('min_sec', 20), body.get('max_sec', 45), body.get('profile','auto'), body.get('platform','YouTube Shorts'), body.get('resolution','720p'), body.get('out_dir'), body.get('mode', 'scan'), body.get('revision_of'), body.get('feedback_id'), body.get('confirm_feedback'))
            elif op == 'resume':
                result = resume(pid, body['job'])
            elif op == 'preferences':
                with LOCK:
                    result = global_preferences()
                    action = body.get('action')
                    if action == 'reset':
                        result = {'enabled': False, 'profiles': {}}
                    elif action in ('enable', 'disable'):
                        result['enabled'] = action == 'enable'
                    else:
                        raise ValueError('Choose enable, disable or reset')
                    atomic(DATA / 'global-editorial-preferences.json', result)
            elif op == 'editorial-memory':
                with LOCK:
                    result = global_preferences()
                    action = body.get('action')
                    if action == 'pause':
                        result['paused'] = True
                    elif action == 'resume':
                        result['paused'] = False
                    elif action == 'remove':
                        if body.get('project'):
                            load(body['project'])
                            path = folder(body['project']) / 'editorial-preferences.json'
                            choices = editorial_memory.read(path, {})
                            choices.get(body.get('profile'), {}).pop(body.get('key'), None)
                            atomic(path, choices)
                        else:
                            entry = result['profiles'].get(body.get('profile'), {})
                            entry.get('changes', {}).pop(body.get('key'), None)
                    elif action in ('approve', 'dismiss'):
                        proposals = editorial_memory.proposals(editorial_memory.history(DATA), result)
                        proposal = next((p for p in proposals if p['id'] == body.get('id')), None)
                        if proposal is None:
                            raise ValueError('This suggestion is no longer available')
                        if action == 'dismiss':
                            result.setdefault('dismissed', []).append(proposal['id'])
                        else:
                            entry = result['profiles'].setdefault(proposal['profile'],
                                                                 {'changes': {}, 'evidence': []})
                            entry['changes'][proposal['key']] = proposal['value']
                            entry['evidence'].append({'approved_proposal': proposal})
                            result['enabled'] = True
                    elif action == 'restore':
                        document = body.get('document')
                        result = editorial_memory.restore_registry(document)
                        restored_projects = editorial_memory.restore_projects(DATA, document)
                        incoming = document.get('history', [])
                        if not isinstance(incoming, list) or not all(isinstance(row, dict) for row in incoming):
                            raise ValueError('Invalid feedback history')
                        # Imported audit rows are viewable and exportable, but cannot vote.
                        path = DATA / 'editorial-memory-imports.json'
                        old_rows = editorial_memory.read(path, [])
                        keys = {(row.get('project'), row.get('job'), row.get('id'))
                                for row in old_rows + editorial_memory.history(DATA)}
                        for row in incoming:
                            key = tuple(row.get(k) for k in ('project', 'job', 'id'))
                            if not all(isinstance(item, str) and len(item) <= 64 for item in key):
                                raise ValueError('Invalid feedback identifier')
                            if key not in keys:
                                old_rows.append(row)
                                keys.add(key)
                        atomic(path, old_rows)
                        for preference_path, scopes in restored_projects.items():
                            atomic(preference_path, scopes)
                    else:
                        raise ValueError('Unknown editorial memory operation')
                    atomic(DATA / 'global-editorial-preferences.json', result)
            elif op == 'feedback':
                interpretation = interpret_feedback(pid, body)
                with LOCK:
                    project = load(pid)
                    job = next((j for j in project['jobs'] if j['id'] == body['job'] and j['action'] == 'auto'), None)
                    if not job or not job['files']:
                        raise ValueError('No automatic delivery found')
                    if body.get('scope') == 'global' and body.get('verdict') == 'keep' and job['options']['profile'] == 'auto':
                        raise ValueError('Choose a content profile before saving a preference for future projects')
                    clip = body.get('clip')
                    if type(clip) is not int or not 0 <= clip < len(job['files']):
                        raise ValueError('Choose a delivered clip')
                    if body.get('timestamp') is not None:
                        body['timestamp'] = number(body['timestamp'], 0, 600)
                    path = folder(pid) / job['id'] / 'feedback.json'
                    # A graphic upgrade can only use a treatment already grounded
                    # in this clip's sealed plan. Older or missing plans cannot
                    # authorize a new graphic.
                    graphics_kinds = ()
                    if body.get('verdict') == 'revise':
                        try:
                            plan = editorial.load_checkpoint(folder(pid) / job['id'] / 'plan.json', job)
                            graphics_kinds = tuple(card.get('kind') for card in
                                (plan['clips'][clip]['enhancements'].get('graphics') or [])
                                if card.get('layout') == 'panel')
                        except (OSError, ValueError, KeyError, IndexError, TypeError):
                            pass
                    result = editorial.feedback(path, body, graphics_kinds=graphics_kinds, retain_unresolved=True,
                                                interpretation=interpretation)
                    result[-1].update(project=pid, version=job['id'], recorded_at=time.time(),
                                      technical_verification='completed' if job['state'] == 'completed' else job['state'])
                    atomic(path, result)
                    latest = result[-1]
                    if latest['scope'] in ('project', 'global') and latest['status'] == 'approved':
                        preferences = folder(pid) / 'editorial-preferences.json'
                        saved = json.loads(preferences.read_text(encoding='utf-8')) if preferences.exists() else {}
                        profile = job['options']['profile']
                        changes = latest['changes']
                        if job['options'].get('changes'):
                            changes = dict(job['options']['changes'], **changes)
                        if latest['scope'] == 'project':
                            saved.setdefault(profile, {}).update(changes)
                            atomic(preferences, saved)
                        elif changes and profile != 'auto':
                            first_registry = not (DATA / 'global-editorial-preferences.json').exists()
                            registry = global_preferences()
                            entry = registry['profiles'].setdefault(profile, {'changes': {}, 'evidence': []})
                            entry['changes'].update(changes)
                            entry['evidence'].append({'project': pid, 'job': job['id'], 'clip': clip,
                                                      'feedback': latest['id'], 'changes': changes})
                            if first_registry:
                                registry['enabled'] = True
                            atomic(DATA / 'global-editorial-preferences.json', registry)
            elif op == 'cancel':
                with LOCK:
                    j = ACTIVE.get(body['job'])
                    if not j or not any(x['id'] == body['job'] for x in load(pid)['jobs']):
                        raise ValueError('No active job found')
                    j['cancel'].set()
                result = {'ok': True}
            elif op == 'relink':
                with LOCK:
                    if ACTIVE:
                        raise ValueError('Wait for the active job before relinking')
                    p = load(pid)
                    src = probe(body['source'])
                    old = p['source']
                    if any(src[k] != old[k] for k in ('width', 'height', 'audio')) or abs(src['duration'] - old['duration']) > .05:
                        raise ValueError('Replacement media has different duration, dimensions, or audio. Import it as a new project.')
                    p['source'] = src
                    p.pop('proxy',None)
                    p['revision'] += 1
                    atomic(folder(pid) / 'project.json', p)
                    result = p
            else:
                raise ValueError('Unknown workspace operation')
            handler._send(200, result)
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as e:
        handler._send(400, {'error': str(e)})
    return True


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 5 and sys.argv[1] == '--waveform':
        import struct
        # Bound memory to 1500 bins regardless of recording length.
        hop = max(100, math.ceil(float(sys.argv[4]) * 1000 / 1500))
        proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-i', sys.argv[2],
            '-vn', '-ac', '1', '-ar', '1000', '-f', 's16le', '-'], stdout=subprocess.PIPE)
        bins = []
        while True:
            raw = proc.stdout.read(hop * 2)
            if not raw:
                break
            samples = [v[0] / 32768 for v in struct.iter_unpack('<h', raw)]
            bins.append(round(math.sqrt(sum(v*v for v in samples) / len(samples)), 5))
        if proc.wait():
            raise SystemExit('Audio decoding failed')
        atomic(sys.argv[3], {'hop': hop / 1000, 'rms': bins})
    elif len(sys.argv) == 6 and sys.argv[1] == '--transcribe':
        # A raw traceback here would surface in the UI; explain instead. The
        # scheduler pre-checks most cases, this covers anything it missed.
        try:
            from transcribe_source import transcribe
        except ImportError as missing:
            raise SystemExit(
                'Offline smart needs local transcription libraries that are not installed '
                f'(missing: {missing.name}). Use Pure offline mode — it needs no models — '
                'or run setup.bat on a connected PC to install them.')
        transcribe(sys.argv[2], sys.argv[3], language=None if sys.argv[4] == 'auto' else sys.argv[4], model=sys.argv[5], reuse=False)
