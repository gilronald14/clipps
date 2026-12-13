"""Readable portrait subtitles. Render timing stays anchored to the source."""
import os
import re
from pathlib import Path


KEYWORD = re.compile(r'\d|[A-Z]{2,}')
CONNECTED = set('a an the in of to from with at our their his her its my your'.split())
PRODUCT_SPELLING = {'quest3': 'Quest\u202f3', 'quest3s': 'Quest\u202f3S'}


def _measure(size):
    try:
        from PIL import ImageFont
        for family, path in (
            ('Arial', Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'arialbd.ttf'),
            ('DejaVu Sans', Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')),
            ('Liberation Sans', Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf')),
        ):
            if path.is_file():
                font = ImageFont.truetype(str(path), size)
                return family, font.getlength, 'font-metrics'
    except (ImportError, OSError):
        pass
    # Deliberately pessimistic when metrics are unavailable. Never reduce font
    # size to fit long sentences. Split them into additional readable phrases.
    return 'Arial', lambda text: len(text) * size, 'conservative-estimate'


def _words(clip, transcript, quality):
    offset = 0.0
    for segment in clip['segments']:
        left, right = segment['start'], segment['end']
        for cue in sorted(transcript, key=lambda item: item['start']):
            start, end = max(left, cue['start']), min(right, cue['end'])
            if end <= start:
                continue
            words = cue.get('words', [])
            text = cue['text']
            if words and ''.join(text.split()) == ''.join(w['text'].strip() for w in words):
                candidates = [(w['text'].strip(), max(start, w['start']), min(end, w['end']))
                              for w in words if w['end'] > start and w['start'] < end]
                measured = True
            else:
                # Cue timing cannot identify the words that survived a cut.
                if start > cue['start'] + .001 or end < cue['end'] - .001:
                    quality['untimed_clipped_cues'] += 1
                    continue
                tokens = text.split()
                if not tokens:
                    continue
                length = (end - start) / len(tokens)
                candidates = [(word, start + i * length, start + (i + 1) * length)
                              for i, word in enumerate(tokens)]
                measured = False
            for word, begin, finish in candidates:
                if word and finish > begin:
                    key = word.rstrip('.,!?').casefold()
                    if key in PRODUCT_SPELLING:
                        word = PRODUCT_SPELLING[key] + word[len(key):]
                    yield word, offset + begin - left, offset + finish - left, measured
        offset += right - left


def _lines(words, measure, width):
    lines = ['']
    for word in words:
        joined = ' '.join(filter(None, (lines[-1], word)))
        if lines[-1] and measure(joined) > width:
            lines.append(word)
        else:
            lines[-1] = joined
    if len(lines) != 2:
        return lines
    choices = []
    for index in range(1, len(words)):
        left, right = ' '.join(words[:index]), ' '.join(words[index:])
        a, b = measure(left), measure(right)
        if max(a, b) <= width:
            penalty = width * .24 if words[index-1].lower() in CONNECTED else 0
            choices.append((abs(a-b) + penalty, left, right))
    return list(min(choices)[1:]) if choices else lines


def _timestamp(value):
    seconds, centis = divmod(round(value * 100), 100)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours}:{minutes:02}:{seconds:02}.{centis:02}'


def _safe(text):
    return text.translate(str.maketrans({'\\': '＼', '{': '｛', '}': '｝'}))


def _semantic_emphasis(words, concepts=()):
    normalized = [word.strip('.,!?').casefold() for word in words]
    for concept in concepts:
        parts = concept.casefold().split()
        for i in range(len(words) - len(parts) + 1):
            if normalized[i:i+len(parts)] == parts:
                return i + len(parts) - 1
    for index, word in enumerate(words):
        if KEYWORD.search(word) and len(word.strip('.,!?')) > 1:
            return index
    return None


def _position(clip, height, size):
    # Prefer the lower safe band. Use the top band only when measured
    # subject boxes have less overlap there. Coordinates are normalized
    # rendered portrait rectangles: left, top, right, bottom.
    boxes = [box for box in clip.get('caption_avoid', ()) if len(box) == 4]
    band = 2.5 * size / height

    def overlap(y):
        return sum(max(0, min(box[2], .83) - max(box[0], .09)) *
                   max(0, min(box[3], y) - max(box[1], y - band))
                   for box in boxes)

    y = min((.78, .24), key=overlap)
    return round(height * y), round(overlap(y), 4)


def _active_word_events(phrase, lines, start, end, tags):
    """Keep line geometry fixed and color only measured word intervals."""
    start, end = round(start * 100), round(end * 100)
    intervals = {}
    cuts = {start, end}
    for index, (_, begin, finish, _) in enumerate(phrase):
        begin = max(start, round(begin * 100))
        finish = min(end, round(finish * 100))
        if index + 1 < len(phrase):
            finish = min(finish, round(phrase[index + 1][1] * 100))
        if begin < finish:
            intervals[begin] = (index, finish)
            cuts.update((begin, finish))
    ordered = sorted(cuts)
    active = None
    for begin, finish in zip(ordered, ordered[1:]):
        if begin in intervals:
            active, active_end = intervals[begin]
        if active is not None and begin >= active_end:
            active = None
        rendered = []
        word_index = 0
        for line in lines:
            styled = []
            for word in line.split(' '):
                text = _safe(word)
                if word_index == active:
                    text = r'{\1c&H00D7F8&}' + text + r'{\1c&HFFFFFF&}'
                styled.append(text)
                word_index += 1
            rendered.append(' '.join(styled))
        yield (
            f'Dialogue: 0,{_timestamp(begin/100)},{_timestamp(finish/100)},Caption,,0,0,0,,'
            + '{' + tags + '}' + r'\N'.join(rendered), active is not None,
        )


def build(clip, transcript, width, height):
    """Return ASS and measurable caption QC. Does not alter the transcript."""
    requested = clip.get('font_size', 62 * width / 1080)
    size = round(max(52 * width / 1080, min(76 * width / 1080, requested)))
    family, measure, measure_source = _measure(size)
    limit = width * .74
    phrases = []
    current = []
    quality = {'untimed_clipped_cues': 0}
    for token in _words(clip, transcript, quality):
        word, begin, finish, _ = token
        if current:
            lines = _lines([entry[0] for entry in current] + [word], measure, limit)
            previous = current[-1]
            if (len(lines) > 2 or len(current) >= 8 or finish - current[0][1] > 2.65
                    or begin - previous[2] > .45 or re.search(r'[.!?]$', previous[0])
                    or (len(current) >= 4 and re.search(r'[,;:]$', previous[0]))):
                phrases.append(current)
                current = []
        current.append(token)
    if current:
        phrases.append(current)
    y, face_overlap = _position(clip, height, size)
    outline = max(2, round(width / 270))
    body = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {width}', f'PlayResY: {height}',
        'WrapStyle: 2', 'ScaledBorderAndShadow: yes', '[V4+ Styles]',
        'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
        f'Style: Caption,{family},{size},&H00FFFFFF,&H00FFFFFF,&H00101820,&H50000000,-1,0,0,0,100,100,0,0,1,{outline},1,2,0,0,0,1',
        '[Events]', 'Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text',
    ]
    max_width = 0.0
    overflow = 0
    emphasis_count = 0
    fast_count = 0
    last_emphasis = -10.0
    progressive = clip.get('caption_style') == 'progressive'
    active_word = clip.get('caption_style') == 'active_word'
    active_events = 0
    active_fallbacks = 0
    reveal_phrases = 0
    reveal_fallbacks = 0
    reveal_events = 0
    duration = sum(segment['end'] - segment['start'] for segment in clip['segments'])
    for index, phrase in enumerate(phrases):
        words = [token[0] for token in phrase]
        start, spoken_end = phrase[0][1], phrase[-1][2]
        next_start = phrases[index + 1][0][1] if index + 1 < len(phrases) else float('inf')
        # Use available silence to leave short labels readable. Never cover the
        # next phrase or retain a caption beyond the edited timeline.
        end = min(next_start, duration, max(spoken_end, start + .60))
        if end - start < .011:
            continue
        if len(' '.join(words)) / (end - start) > 22:
            fast_count += 1
        lines = _lines(words, measure, limit)
        widest = max(map(measure, lines))
        max_width = max(max_width, widest)
        tags = rf'\an2\pos({round(width * .46)},{y})'
        if widest > limit:
            overflow += 1
            tags += rf'\fscx{int(100 * limit / widest)}'
        if active_word:
            if all(token[3] for token in phrase):
                for event, highlighted in _active_word_events(phrase, lines, start, end, tags):
                    body.append(event)
                    active_events += highlighted
                continue
            active_fallbacks += 1
        # Reserve the final line geometry with invisible future words.
        if progressive:
            if all(token[3] for token in phrase):
                boundaries = {}
                for word_index, token in enumerate(phrase):
                    at = round(max(start, token[1]) * 100)
                    if at < round(end * 100):
                        boundaries[at] = word_index
                if boundaries:
                    reveal_phrases += 1
                    cuts = sorted(boundaries) + [round(end * 100)]
                    for step, at in enumerate(cuts[:-1]):
                        shown = boundaries[at]
                        rendered = []
                        word_index = 0
                        for line in lines:
                            styled = []
                            for word in line.split(' '):
                                style = (r'{\alpha&HFF&}' if word_index > shown
                                         else r'{\alpha&H00&\1c&H00D7F8&}' if word_index == shown
                                         else r'{\alpha&H00&\1c&HFFFFFF&}')
                                styled.append(style + _safe(word))
                                word_index += 1
                            rendered.append(' '.join(styled))
                        body.append(f'Dialogue: 0,{_timestamp(at/100)},{_timestamp(cuts[step+1]/100)},Caption,,0,0,0,,'
                                    + '{' + tags + '}' + r'\N'.join(rendered))
                        reveal_events += 1
                    continue
            # Do not present estimated per-word times as measured synchronization.
            reveal_fallbacks += 1
        selected = (_semantic_emphasis(words, clip.get('caption_focus', ()))
                    if clip.get('caption_emphasis', True) and widest <= limit and start - last_emphasis >= 2
                    and all(token[3] for token in phrase) else None)
        if selected is not None:
            last_emphasis = phrase[selected][1]
        word_index = 0
        rendered = []
        for line in lines:
            styled = []
            for word in line.split(' '):
                txt = _safe(word)
                if word_index == selected:
                    when = max(0, int((phrase[word_index][1] - start) * 1000))
                    txt = r'{\t(' + f'{when},{when + 100}' + r',\1c&H00D7F8&)}' + txt + r'{\rCaption}'
                    emphasis_count += 1
                styled.append(txt)
                word_index += 1
            rendered.append(' '.join(styled))
        body.append(f'Dialogue: 0,{_timestamp(start)},{_timestamp(end)},Caption,,0,0,0,,'
                    + '{' + tags + '}' + r'\N'.join(rendered))
    report = dict(
        phrases=len(phrases), word_timed=sum(all(token[3] for token in phrase) for phrase in phrases),
        estimated_timing=sum(not all(token[3] for token in phrase) for phrase in phrases),
        max_lines=max((len(_lines([token[0] for token in phrase], measure, limit)) for phrase in phrases), default=0),
        max_unscaled_width_px=round(max_width, 1), max_target_width_px=round(limit, 1),
        horizontally_fitted_phrases=overflow, measured_by=measure_source, font_px=size,
        font_phone_px=round(size * 360 / width, 1), position_y_px=y, keyword_emphases=emphasis_count,
        fast_phrases=fast_count, subject_overlap_estimate=face_overlap,
        caption_mode='active_word' if active_word else 'progressive' if progressive else 'phrase',
        active_word_events=active_events, active_word_fallback_phrases=active_fallbacks,
        progressive_phrases=reveal_phrases, progressive_events=reveal_events,
        progressive_fallback_phrases=reveal_fallbacks,
        **quality,
    )
    return '\n'.join(body) + '\n', report
