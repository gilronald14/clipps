"""Versioned source evidence and render decisions for automatic production."""
import hashlib
import copy
import json
import re
import uuid
import editorial_assets
import motion_graphics
from pathlib import Path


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


def plan(job, source, hits, layouts, transcript, *, candidate_limit=None):
    options = job['options']
    catalog = json.loads(Path(__file__).with_name('editorial_lessons.json').read_text(encoding='utf-8'))
    lessons = catalog['modules']
    clips = []
    for hit, layout in zip(hits, layouts):
        if len(clips) >= (candidate_limit or options['count']):
            break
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
        applicable = ['continuity']
        if interview and spoken:
            applicable.append('story')
        if spoken:
            applicable.append('caption')
        if source['audio']:
            applicable.append('dialogue')
        reasons = ['Preserve the selected source sequence']
        if interview and spoken and not hit.get('story'):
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
                        font_size=lessons['caption']['font'][options['resolution']])
        if options.get('caption_scale'):
            settings['font_size'] = round(settings['font_size'] * options['caption_scale'])
        if source.get('video', True) and source['width'] > source['height']:
            settings['fit'] = 'blur'
            reasons.append('Keep the full frame when the active speaker is uncertain')
        # A stable two-shot includes both faces without inferring speaker identity.
        if layout.get('fit') == 'stack' and aspect == '9:16' and options.get('framing') != 'full':
            settings.update(layout)
            reasons[-1] = 'Keep both consistently visible subjects in frame'
        if aspect == '9:16' and layout.get('shots') and options.get('framing') != 'full':
            settings['shots'] = layout['shots']
            applicable.append('camera')
            reasons.append('Frame each source shot independently, with safe full-frame fallback')
        if spoken:
            settings['caption_engine'] = 'professional'
            settings['caption_emphasis'] = options.get('captions') != 'plain'
        if options.get('captions') == 'word' and any(cue.get('words') for cue in transcript):
            settings['caption_style'] = 'word'
        if spoken and options.get('captions') in ('progressive', 'active_word'):
            settings['caption_style'] = options['captions']
        clips.append(dict(
            start=start, end=end, title=f"Highlight at {start:.1f}s",
            evidence={'opening': spoken[:1], 'context': spoken[1:-1], 'closing': spoken[-1:]},
            selection=hit, reasons=reasons,
            lessons=applicable,
            confidence='heuristic' if spoken else 'signal-only',
            render=settings,
            enhancements={'music': None, 'b_roll': None, 'graphics': None, 'color': 'preserve'},
        ))
        if spoken:
            clips[-1]['enhancements'].update(editorial_assets.select(
                clips[-1], transcript, hit.get('profile_used', options['profile']), source['audio']))
            if aspect == '9:16' and not clips[-1]['enhancements'].get('b_roll'):
                clips[-1]['enhancements']['graphics'] = motion_graphics.plan(clips[-1], transcript)
            if any(clips[-1]['enhancements'].get(key) for key in ('music', 'b_roll')):
                applicable.append('licensed_assets')
        apply_creative_preferences(clips[-1], options)
    referenced = {key for event in clips for key in event['lessons']}
    payload = dict(version=VERSION, lesson_version=catalog['version'], key=job_key(job),
                   lessons={key: lessons[key] for key in sorted(referenced)},
                   transcript=transcript, clips=clips, revision_of=options.get('revision_of'))
    return seal(payload)


def seal(payload):
    return dict(payload, checksum=fingerprint(payload))


def apply_creative_preferences(event, preferences):
    effects = event['enhancements']
    settings = event['render']
    if preferences.get('background') == 'neutral':
        if settings.get('fit') == 'blur':
            settings['fit'] = 'fit'
        for shot in settings.get('shots', []):
            if shot['fit'] == 'blur':
                shot['fit'] = 'fit'
            elif shot['fit'] == 'follow' and shot.get('focus_fraction', 1) < 1:
                shot['neutral_background'] = True
        if settings.get('fit') == 'follow' and settings.get('focus_fraction', 1) < 1:
            settings['neutral_background'] = True
    if preferences.get('graphics') == 'off':
        effects['graphics'] = []
    elif preferences.get('graphics_style') == 'detailed_translation':
        for card in effects.get('graphics') or []:
            if card.get('kind') == 'translation' and card.get('layout') == 'panel':
                card['style'] = 'detailed_translation'
    if preferences.get('b_roll') == 'off':
        effects['b_roll'] = None
    if preferences.get('music') == 'off':
        effects['music'] = None
    elif preferences.get('music') == 'quieter' and effects.get('music'):
        effects['music']['gain_db'] = -24


def revise(original, job):
    """Re-render one clip with its original transcript, story and edit decisions."""
    options = job['options']
    result = copy.deepcopy(original)
    index = options['revision_clip']
    event = result['clips'][index]
    settings = event['render']
    changes = options['changes']
    if changes.get('framing') == 'full' and (settings.get('fit') == 'stack' or settings.get('shots')):
        settings['fit'] = 'blur'
        for key in ('anchors', 'camera', 'shots'):
            settings.pop(key, None)
    if 'captions' in changes:
        if changes['captions'] in ('word', 'progressive', 'active_word') and not any(cue.get('words') for cue in result['transcript']):
            raise ValueError('Word-level captions require a transcript with word timing; reanalyze the source first')
        if changes['captions'] == 'active_word':
            settings['caption_engine'] = 'professional'
        settings['caption_style'] = changes['captions']
        if settings.get('caption_engine') == 'professional':
            settings['caption_emphasis'] = changes['captions'] != 'plain'
    if 'caption_scale' in changes:
        current = settings['font_size']
        proposed = round(current * changes['caption_scale'])
        if settings.get('caption_engine') == 'professional':
            width = 1280 if settings['aspect'] == '16:9' else 720
            if settings['resolution'] == '1080p':
                width = width * 3 // 2
            minimum, maximum = round(52 * width / 1080), round(76 * width / 1080)
            normalized = lambda size: max(minimum, min(maximum, size))
            if normalized(current) != normalized(proposed):
                settings['font_size'] = normalized(proposed)
        else:
            settings['font_size'] = max(12, min(100, proposed))
    prior = original['clips'][index]
    apply_creative_preferences(event, changes)
    if settings == prior['render'] and event['enhancements'] == prior['enhancements']:
        raise ValueError('The requested change would leave this clip unchanged')
    event['revision'] = {'job': options['revision_of'], 'clip': index,
                         'feedback_id': options['feedback_id'], 'changes': changes}
    result.update(key=job_key(job), clips=[event], revision_of=options['revision_of'])
    return seal(result)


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


def feedback(path, body, *, graphics_kinds=(), retain_unresolved=False, interpretation=None):
    verdict = body.get('verdict')
    if verdict not in ('keep', 'revise', 'reject'):
        raise ValueError('Choose approve, revise or reject')
    framing = body.get('framing', 'auto')
    captions = body.get('captions', 'plain')
    if framing not in ('auto', 'full') or captions not in ('plain', 'word', 'progressive', 'active_word'):
        raise ValueError('Unknown revision preference')
    note = body.get('note', '')
    if not isinstance(note, str) or len(note) > 1000:
        raise ValueError('Feedback must be at most 1,000 characters')
    changes = {}
    if framing == 'full':
        changes['framing'] = framing
    if captions in ('word', 'progressive', 'active_word'):
        changes['captions'] = captions
    normalized = note.casefold()
    if re.search(r'(caption|subtitle).*(too (large|big)|smaller)|smaller.*(caption|subtitle)', normalized):
        changes['caption_scale'] = .8
    elif re.search(r'(caption|subtitle).*(too small|larger|bigger)|larger.*(caption|subtitle)', normalized):
        changes['caption_scale'] = 1.2
    # Explicit requests for progressive reveal are separate from legacy emphasis.
    static_request = re.search(r'\b(?:plain|static|stationary|non[- ]animated) (?:captions|subtitles)\b|'
                               r'\b(?:no|stop|disable|avoid|remove|don.t use|do not use) (?:the )?(?:word[- ]by[- ]word|progressive|karaoke|dynamic|animated)(?: (?:caption|subtitle)\w*)?\b|'
                               r'\b(?:make|keep) (?:the )?(?:captions|subtitles) (?:plain|static|stationary)\b|'
                               r'\b(?:don.t|do not|never) (?:reveal|show|animate)[^.!?]*word[- ]by[- ]word\b|'
                               r'stop.*caption.*animat|less caption emphasis|no caption emphasis', normalized)
    reveal_request = re.search(r'\b(?:word[- ]by[- ]word|one word at a time|progressive reveal|karaoke captions)\b|'
                               r'(?:caption|subtitle)\w*[^.!?]*(?:stationary|too static|follow (?:the |what (?:it|he|she) says|speech)|reveal (?:each |the )?word|appear as (?:it|they|he|she) (?:speak|says))|'
                               r'(?:sync|synchroniz)\w*[^.!?]*(?:caption|subtitle)\w*[^.!?]*(?:speech|spoken words)', normalized)
    if static_request:
        changes['captions'] = 'plain'
    elif reveal_request:
        changes['captions'] = 'progressive'
    if re.search(r'fewer zoom|no zoom|full frame|too (close|cropped)', normalized):
        changes['framing'] = 'full'
    if re.search(r'\b(?:less blur|no blur|remove (?:the )?blur|neutral background)\b', normalized):
        changes['background'] = 'neutral'
    if re.search(r'no graphics|remove.*graphic', normalized):
        changes['graphics'] = 'off'
    if re.search(r'\b(?:no|remove|skip) (?:the )?(?:b[- ]?roll|cutaways?)\b', normalized):
        changes['b_roll'] = 'off'
    if re.search(r'no music|remove.*music', normalized):
        changes['music'] = 'off'
    elif re.search(r'music.*(too loud|quieter)|quieter music', normalized):
        changes['music'] = 'quieter'
    unhandled = []
    if (re.search(r'\b(?:graphic(?:s|al)?|visual(?:s| effects)?|animation)\b', normalized)
            and re.search(r'\b(?:too simple|so simple|basic|more creative|improve|better|more detailed|redesign)\b', normalized)
            and changes.get('graphics') != 'off'):
        if 'translation' in graphics_kinds:
            changes['graphics_style'] = 'detailed_translation'
        else:
            unhandled.append('Creative graphics redesign is not yet supported for this clip; the original comment is retained.')
    proposal = None
    if interpretation is not None and verdict == 'revise':
        understood, labels, unhandled, automatic = interpretation
        changes = understood if automatic else {}
        if understood and not automatic:
            proposal = {'changes': understood, 'labels': labels}
    unresolved = verdict == 'revise' and not changes and proposal is None
    if unresolved and retain_unresolved:
        if not unhandled:
            unhandled.append('No supported editing change was identified. The feedback is retained for review.')
    elif unresolved:
        if unhandled:
            raise ValueError(unhandled[0].replace('; the original comment is retained', ''))
        raise ValueError('Try a supported correction such as “word by word captions”, “captions are too large”, or “use the full frame.”')
    rating = body.get('rating')
    if rating is not None and (type(rating) is not int or not 1 <= rating <= 5):
        raise ValueError('Choose a rating from one to five')
    scope = body.get('scope', 'project' if body.get('remember') is True else 'clip')
    if scope not in ('clip', 'project', 'global'):
        raise ValueError('Unknown preference scope')
    history = json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
    history.append(dict(id=uuid.uuid4().hex, verdict=verdict, note=note, rating=rating,
                        clip=body['clip'], timestamp=body.get('timestamp'),
                        scope=scope,
                        changes=changes, unhandled=unhandled, semantic_proposal=proposal,
                        status='confirmation' if proposal else 'unresolved' if unresolved else {
                            'keep': 'approved', 'reject': 'rejected', 'revise': 'proposed'}[verdict]))
    return history

