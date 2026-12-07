"""Source-bound editorial cards rendered in the upper portrait safe area."""
import re


PRODUCT = re.compile(r'\bquest\s*3(?:\s*(s)\b|\b)', re.I)
PRICE = re.compile(r'\$\s*(\d{2,4})(?![\d,]|\.\d)')


def plan(event, transcript):
    start, end = event['start'], event['end']
    cue_rows = [(i, cue) for i, cue in enumerate(transcript)
                if start <= cue['start'] and cue['end'] <= end]
    seen = {}
    current = None
    for i, cue in cue_rows:
        products = list(PRODUCT.finditer(cue['text']))
        if products:
            current = (bool(products[-1][1]), i, cue['start']) if len(products) == 1 else None
        prices = list(PRICE.finditer(cue['text']))
        if current and len(prices) == 1 and cue['start'] - current[2] <= 9:
            row = (int(prices[0][1]), current[1], i, cue['end'])
            if current[0] in seen and seen[current[0]][0] != row[0]:
                return []
            seen[current[0]] = row
    if set(seen) != {False, True}:
        return []
    old, new = seen[False], seen[True]
    if not new[3] < old[3] or old[0] <= new[0] or not any(
        re.search(r'\blast year\b', cue['text'], re.I)
        for i, cue in cue_rows if old[1] <= i <= old[2]
    ):
        return []
    proof = list(dict.fromkeys([old[1], old[2], new[1], new[2]]))
    at = max(4, old[3] - start - .8)
    candidates = [
        dict(kind='context', start=.35, end=3.8, title='Quest 3 vs Quest 3S',
             detail='Mixed reality headsets', cues=proof,
             reason='Name the products before the spoken comparison'),
        dict(kind='price', start=at, end=min(at + 4, end-start), title=f'Quest 3  ${old[0]}   |   Quest 3S  ${new[0]}',
             detail=f'${old[0]-new[0]} difference • Prices cited in interview',
             cues=proof, reason='Compare the two spoken historical prices'),
    ]
    shots = event.get('render', {}).get('shots', [])
    return [card for card in candidates if not any(
        shot['start'] < start + card['end'] and shot['end'] > start + card['start']
        and (shot['fit'] == 'stack' or shot.get('focus_fraction', 0) > .75)
        for shot in shots
    )]


def timestamp(seconds):
    ms = round(seconds * 100)
    return f'{ms//360000}:{ms//6000%60:02}:{ms//100%60:02}.{ms%100:02}'


def build(events, width, height):
    if not events or width >= height:
        return ''
    size = round(width * .043)
    rows = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {width}', f'PlayResY: {height}',
        'WrapStyle: 2', '[V4+ Styles]',
        'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
        f'Style: Fact,Arial,{size},&H00FFFFFF,&H00FFFFFF,&H001A1410,&H001A1410,-1,0,0,0,100,100,0,0,3,6,0,8,0,0,0,1',
        '[Events]', 'Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text',
    ]
    for event in events:
        if event['end'] - event['start'] < 1:
            continue
        position = rf'{{\an8\pos({width//2},{round(height*.093)})\fad(220,240)}}'
        detail = rf'\N{{\fs{round(size*.71)}\1c&H00C9E9&}}'
        rows.append(f"Dialogue: 0,{timestamp(event['start'])},{timestamp(event['end'])},Fact,,0,0,0,,"
                    + position + event['title'] + detail + event['detail'])
    return '\n'.join(rows) + '\n'
