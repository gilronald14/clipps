"""Versioned source evidence and render decisions for automatic production."""
import hashlib
import json
import re
import uuid


VERSION = 1
LESSON_VERSION = 1
ARTIFACT_SUFFIXES = ('.mp4', '.srt', '.vtt', '.json')
TEASER_MARKERS = ('about to interview', 'coming up', 'stay tuned')
DEPENDENT_OPENING = re.compile(
    r"^(?:so,? )?(?:are there ones|what about|what do you mean|how does that|why is that)\b",
    re.IGNORECASE,
)


def is_teaser(text):
    return any(phrase in text.casefold() for phrase in TEASER_MARKERS)


def is_hook_question(text):
    return text.endswith('?') and bool(re.match(
        r"^(?:so,? )?(?:who|what|where|when|why|how|is|are|can|could|do|did|does|would|will)\b",
        text, re.IGNORECASE
    ))


def fingerprint(value):
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def job_key(job):
    return fingerprint([VERSION, LESSON_VERSION, job['source_identity'], job['revision'], job['options']])


def speech_candidates(transcript, minimum, maximum, duration):
    """Find complete source passages, favoring questions and resolved answers."""
    cues = sorted((c for c in transcript if c['text'].strip()), key=lambda c: c['start'])
    candidates = []
    for index, opening in enumerate(cues):
        text = opening['text'].strip()
        if index and not cues[index-1]['text'].rstrip().endswith(('.', '!', '?')):
            continue
        if text.lower().startswith(('and then ', 'but then ', 'because ', 'as i said ')):
            continue
        if text.endswith('?') and (len(text.split()) < 5 or not is_hook_question(text)):
            continue
        if is_teaser(text) or DEPENDENT_OPENING.match(text) or (text.endswith('?') and
                               text.lower().endswith(("that's happening?", "that happen?", "do that?"))):
            continue
        start = max(0, opening['start'] - .12)
        for cursor in range(index + 1, len(cues)):
            closing = cues[cursor]
            if is_teaser(closing['text']):
                break
            end = min(duration, closing['end'] + .15)
            span = end - start
            if span > maximum:
                break
            if span < minimum or not closing['text'].rstrip().endswith(('.', '!')):
                continue
            if cursor+1 < len(cues):
                end = min(end, cues[cursor+1]['start'])
            if index:
                start = max(start, cues[index-1]['end'])
            if end-start < minimum:
                continue
            question = is_hook_question(text)
            candidates.append(dict(start=start, end=end, peak=opening['start'],
                                   score=(2 if question else 1) - abs(span - 32) / 100,
                                   profile_used='interview',
                                   reason='Question with a sentence-aligned continuation' if question else
                                   'Sentence-aligned speech passage'))
            break
    selected = []
    for hit in sorted(candidates, key=lambda hit: hit['score'], reverse=True):
        if not any(min(hit['end'], old['end']) > max(hit['start'], old['start']) for old in selected):
            selected.append(hit)
    return selected


def plan(job, source, hits, layouts, transcript):
    options = job['options']
    clips = []
    for hit, layout in zip(hits, layouts):
        start, end = hit['start'], hit['end']
        spoken = [
            {'cue': index, 'start': cue['start'], 'end': cue['end'], 'text': cue['text']}
            for index, cue in enumerate(transcript)
            if cue['start'] < end and cue['end'] > start and cue.get('text', '').strip()
        ]
        interview = hit.get('profile_used') in ('interview', 'podcast')
        if interview and transcript and not spoken:
            continue
        if interview and any(is_teaser(cue['text']) for cue in spoken):
            continue
        reasons = ['Preserve the selected source sequence']
        if interview and spoken:
            # Avoid publishing a window that visibly severs its first or last cue.
            snapped_start = min(start, spoken[0]['start'])
            snapped_end = max(end, spoken[-1]['end'])
            if snapped_end - snapped_start > options['max_sec'] or snapped_end > source['duration']:
                continue
            start, end = snapped_start, snapped_end
            reasons.append('Keep the opening and closing speech cues intact')
        if any(max(0, min(end, c['end']) - max(start, c['start'])) /
               min(end-start, c['end']-c['start']) > .30 for c in clips):
            continue
        aspect = {'Square': '1:1', 'Landscape': '16:9'}.get(options['platform'], '9:16')
        settings = dict(platform=options['platform'], resolution=options['resolution'],
                        aspect=aspect, normalize=source['audio'], caption_style='plain',
                        font_size=62 if options['resolution'] == '1080p' else 44)
        if source.get('video', True) and source['width'] > source['height']:
            settings['fit'] = 'blur'
            reasons.append('Keep the full frame when the active speaker is uncertain')
        # A stable two-shot includes both faces without inferring speaker identity.
        if layout.get('fit') == 'stack' and aspect == '9:16' and options.get('framing') != 'full':
            settings.update(layout)
            reasons[-1] = 'Keep both consistently visible subjects in frame'
        if options.get('captions') == 'word' and any(cue.get('words') for cue in transcript):
            settings['caption_style'] = 'word'
        clips.append(dict(
            start=start, end=end, title=f"Highlight at {start:.1f}s",
            evidence={'opening': spoken[:1], 'context': spoken[1:-1], 'closing': spoken[-1:]},
            selection=hit, reasons=reasons,
            confidence='heuristic' if spoken else 'signal-only',
            render=settings,
            enhancements={'music': None, 'b_roll': None, 'graphics': None, 'color': 'preserve'},
        ))
    payload = dict(version=VERSION, lesson_version=LESSON_VERSION, key=job_key(job),
                   transcript=transcript, clips=clips, revision_of=options.get('revision_of'))
    return dict(payload, checksum=fingerprint(payload))


def load_checkpoint(path, job):
    data = json.loads(path.read_text(encoding='utf-8'))
    checksum = data.pop('checksum', None)
    if checksum != fingerprint(data) or data.get('key') != job_key(job) or data.get('version') != VERSION:
        raise ValueError('The editorial checkpoint is incompatible. Start a new job.')
    return data


def digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def members(dest):
    return [dest.with_suffix(ext) for ext in ARTIFACT_SUFFIXES]


def artifact_manifest(dest, event):
    return dict(plan=fingerprint(event), files={p.name: digest(p) for p in members(dest)})


def artifact_valid(dest, event):
    try:
        marker = json.loads(dest.with_suffix('.validated.json').read_text(encoding='utf-8'))
        return marker == artifact_manifest(dest, event)
    except (OSError, ValueError):
        return False


def feedback(path, body):
    verdict = body.get('verdict')
    if verdict not in ('keep', 'revise'):
        raise ValueError('Choose keep or revise')
    framing = body.get('framing', 'auto')
    captions = body.get('captions', 'plain')
    if framing not in ('auto', 'full') or captions not in ('plain', 'word'):
        raise ValueError('Unknown revision preference')
    note = body.get('note', '')
    if not isinstance(note, str) or len(note) > 1000:
        raise ValueError('Feedback must be at most 1,000 characters')
    history = json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
    history.append(dict(id=uuid.uuid4().hex, verdict=verdict, framing=framing, captions=captions, note=note))
    return history
