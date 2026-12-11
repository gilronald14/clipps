"""Source-bound editorial cards and temporary portrait compositions."""
import re
from collections import defaultdict


# Original CLIPPS vector artwork. Geometry is intentionally independent of
# product branding and does not depict any source footage.
TRANSLATION_ASSET = 'clipps.original.speech-flow.v1'


PRODUCT = re.compile(r'\bquest\s*3(?:\s*(s)\b|\b)', re.I)
PRICE = re.compile(r'\$\s*(\d{2,4})(?![\d,]|\.\d)')
HISTORICAL_PRICE = re.compile(
    r'^(?i:at launch|last year),\s+(?P<label>[A-Z][\w-]*(?:\s+[\w-]+){0,2})'
    r'\s+(?:was|cost)\s+\$(?P<price>\d{2,4})[.!]$')


def named_comparison(event, cue_rows):
    """Activate only for two distinct, explicitly named historical dollar prices."""
    found = [(index, cue, HISTORICAL_PRICE.fullmatch(cue['text'].strip()))
             for index, cue in cue_rows if cue['start'] >= event['start']]
    found = [(i, c, match) for i, c, match in found if match]
    if len(found) != 2:
        return []
    a, b = found
    names = [entry[2]['label'] for entry in found]
    if names[0].casefold() == names[1].casefold() or any(len(name) > 20 for name in names):
        return []
    prices = [int(entry[2]['price']) for entry in found]
    start = b[1]['end'] - event['start'] - .3
    end = min(start + 4, event['end'] - event['start'])
    if end - start < 2.5:
        return []
    return [dict(kind='price', layout='panel', start=start, end=end,
                 rows=[f'{name}  ${price}' for name, price in zip(names, prices)],
                 difference=f'${abs(prices[0]-prices[1])} difference', cues=[a[0], b[0]],
                 reason='Compare explicit historical prices stated for distinct products')]


def illustration(event, cue_rows):
    """Use a labeled diagram only when the source names the action and outcome."""
    for index, cue in cue_rows:
        if not re.search(r'\bdropped\b.*\bping[ -]pong paddle\b.*\bvirtual table\b', cue['text'], re.I):
            continue
        for outcome_index, outcome in cue_rows:
            if cue['end'] - .1 <= outcome['start'] <= cue['end'] + 1.2 and re.match(
                    r'\s*(?:and )?it shattered[.!]', outcome['text'], re.I):
                start = cue['start'] - event['start']
                end = min(event['end'], outcome['end'] + 1.2) - event['start']
                timed = next((word['start'] for word in outcome.get('words', [])
                              if word['text'].strip().rstrip('.!').casefold() == 'shattered'), None)
                impact = outcome['end'] if timed is None else timed
                return [dict(kind='illustration', layout='panel', start=start, end=end,
                             impact=impact - event['start'], title='Virtual ping-pong',
                             detail='Illustration of the story', cues=[index, outcome_index],
                             reason='Illustrate the narrated drop without implying recorded demo footage')]
    return []


def translation_explainer(event, cue_rows):
    """Illustrate the stated communication mechanism, without naming languages."""
    complete = [(i, cue) for i, cue in cue_rows if cue['start'] >= event['start']]
    for index, cue in complete:
        if not re.search(r'\b(?:universal translator|speech translation)\b', cue['text'], re.I):
            continue
        for (i, first), (j, second) in zip(complete, complete[1:]):
            if not 0 <= first['start'] - cue['end'] <= 16 or second['start'] - first['end'] > 1.2:
                continue
            wording = first['text'] + ' ' + second['text']
            if (not re.search(r'\b(?:we|people|speakers) can (?:all )?speak to\s+each other\b', wording, re.I)
                    or re.search(r"\b(?:not|never|cannot|can['’]t|couldn['’]t|don['’]t)\b", wording, re.I)
                    or not re.search(r'\breal\s*-?\s*time\s+in\s+different languages\b', wording, re.I)):
                continue
            start = max(2, first['start'] - event['start'])
            end = min(second['end'] - event['start'] + .8, start + 6, event['end'] - event['start'] - 1)
            if end - start >= 3:
                return [dict(kind='translation', layout='panel', start=start, end=end, asset_id=TRANSLATION_ASSET,
                             cues=[index, i, j], caption_focus='different languages',
                             reason='Illustrate the stated real-time conversation across languages')]
    return []


def plan(event, transcript):
    start, end = event['start'], event['end']
    cue_rows = [(i, cue) for i, cue in enumerate(transcript)
                if start < cue['end'] and cue['end'] <= end]
    illustration_cards = illustration(event, cue_rows)
    if illustration_cards:
        return illustration_cards
    comparison = named_comparison(event, cue_rows)
    if comparison:
        return comparison
    explanation = translation_explainer(event, cue_rows)
    if explanation:
        return explanation
    seen = {}
    current = None
    for i, cue in cue_rows:
        part = cue['text'] if cue['start'] >= start else ' '.join(
            word['text'] for word in cue.get('words', []) if word['start'] >= start)
        products = list(PRODUCT.finditer(part))
        if products:
            current = (bool(products[-1][1]), i, cue['start']) if len(products) == 1 else None
        prices = list(PRICE.finditer(part))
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
        dict(kind='price', layout='panel', start=at, end=min(at + 4, end-start), title=f'Quest 3  ${old[0]}   |   Quest 3S  ${new[0]}',
             rows=[f'Quest 3     ${old[0]}', f'Quest 3S  ${new[0]}'],
             detail=f'${old[0]-new[0]} difference • Prices cited in interview',
             difference=f'${old[0]-new[0]} difference',
             cues=proof, reason='Compare the two spoken historical prices'),
    ]
    shots = event.get('render', {}).get('shots', [])
    return [card for card in candidates if card.get('layout') == 'panel' or not any(
        shot['start'] < start + card['end'] and shot['end'] > start + card['start']
        and (shot['fit'] == 'stack' or shot.get('focus_fraction', 0) > .75)
        for shot in shots
    )]


def layout_filter(events, width, height, *, clip=None, source=None):
    panels = [event for event in events or [] if event.get('layout') == 'panel']
    if not panels or width >= height:
        return ''
    active = '+'.join(f"between(t,{e['start']:.3f},{e['end']:.3f})" for e in panels)
    tile_width = round(width * .37) * 2
    tile_height = round(height * .37) * 2
    if clip and source and len(clip['segments']) == 1 and source['width'] > source['height']:
        offset = clip['segments'][0]['start']
        spans = defaultdict(list)
        for shot in clip.get('shots', []):
            if shot['fit'] == 'blur':
                sharp = width * source['height'] / source['width']
            elif shot['fit'] == 'follow' and .5 <= shot.get('focus_fraction', 1) < .95:
                sharp = height * shot['focus_fraction']
            else:
                continue
            sharp = round(sharp/2)*2
            for event in panels:
                a = max(event['start'], shot['start'] - offset)
                b = min(event['end'], shot['end'] - offset)
                if b > a and 0 < sharp <= height:
                    spans[sharp].append(f'between(t,{a:.3f},{b:.3f})')
        if spans:
            taps = ''.join(f'[sharp{i}]' for i in range(len(spans)))
            graph = [f'split={len(spans)+2}[normal][small]{taps}',
                     f'[small]scale={tile_width}:{tile_height},'
                     f'pad={width}:{height}:(ow-iw)/2:oh-ih:color=0x101923[pane]',
                     f"[normal][pane]overlay=0:0:enable='{active}'[stack0]"]
            for i, (sharp, intervals) in enumerate(spans.items()):
                ratio = min(1, height*.66/sharp)
                sw, sh = round(width*ratio/2)*2, round(sharp*ratio/2)*2
                top = round((height+height*.27-sh)/2)
                graph.append(f'[sharp{i}]crop={width}:{sharp}:0:(ih-oh)/2,scale={sw}:{sh},'
                             f'pad={width}:{height}:(ow-iw)/2:{top}:color=0x101923[clean{i}]')
                output = f'[stack{i+1}]' if i+1 < len(spans) else ''
                graph.append(f"[stack{i}][clean{i}]overlay=0:0:enable='{'+'.join(intervals)}'{output}")
            return ';'.join(graph)
    return (f"split[normal][small];[small]scale={tile_width}:{tile_height},"
            f"pad={width}:{height}:(ow-iw)/2:oh-ih:color=0x101923[pane];"
            f"[normal][pane]overlay=0:0:enable='{active}'")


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
        def line(y, font, label, start=None, end=None, x=.5, layer=0):
            a = event['start'] if start is None else start
            b = event['end'] if end is None else end
            tag = rf'{{\an8\pos({round(width*x)},{round(height*y)})\fs{font}\fad(170,180)}}'
            rows.append(f'Dialogue: {layer},{timestamp(a)},{timestamp(b)},Fact,,0,0,0,,' + tag + label)

        if event.get('layout') == 'panel' and event['kind'] == 'price':
            longest = max(len(row) for row in event['rows'])
            large = min(round(width * .057), round(width * 1.15 / longest))
            colors = (r'{\1c&H00E7DF&}', r'{\1c&H00C9E9&}')
            for y, highlight, row in zip((.055,.102), colors, event['rows']):
                label, amount = row.rsplit('$', 1)
                line(y, large, label + highlight + '$' + amount)
            line(.151, round(width*.048), r'{\1c&H00C9E9&}' + event['difference'])
            line(.194, round(width*.039), 'Prices cited in interview')
        elif event['kind'] == 'translation':
            def vector(points, color, delay=0, moving=False):
                path = 'm ' + ' l '.join(f'{round(x*width)} {round(y*height)}' for x, y in points)
                position = r'\move(0,0,' + str(round(width*.11)) + ',0,0,500)' if moving else r'\pos(0,0)'
                style = rf'{{\an7{position}\p1\bord0\shad0\1c&H{color}&\fad(170,180)}}'
                rows.append(f"Dialogue: 1,{timestamp(event['start']+delay)},{timestamp(event['end'])},Fact,,0,0,0,," + style + path)

            if event.get('style') == 'detailed_translation':
                # All three labels explain the existing source-backed concept.
                # No specific languages, device, or unspoken claim is added.
                line(.036, round(width*.054), 'Real-time translation')
                for x, delay, heading, detail, color in (
                        (.055, .10, 'Speech in', 'One language', 'E4BD74'),
                        (.37, .40, 'Translation', 'Real time', 'C6A2EF'),
                        (.685, .70, 'Speech out', 'Another language', 'A9DCAF')):
                    vector([(x,.096),(x+.26,.096),(x+.26,.235),(x,.235)], '35251C', delay)
                    vector([(x,.096),(x+.26,.096),(x+.26,.101),(x,.101)], color, delay)
                    if heading == 'Translation':
                        vector([(x+.065,.145),(x+.17,.145),(x+.17,.135),(x+.202,.151),
                                (x+.17,.167),(x+.17,.157),(x+.065,.157)], color, delay)
                    else:
                        for dx, top, bottom in ((.076,.139,.159),(.113,.126,.172),(.15,.136,.162)):
                            vector([(x+dx,top),(x+dx+.019,top),(x+dx+.019,bottom),
                                    (x+dx,bottom)], color, delay)
                    line(.176, round(width*.037), heading, start=event['start']+delay, x=x+.13, layer=2)
                    line(.207, round(width*.027), detail, start=event['start']+delay, x=x+.13, layer=2)
                for x, delay in ((.319,.24),(.634,.54)):
                    vector([(x,.145),(x+.026,.145),(x+.026,.136),(x+.046,.152),
                            (x+.026,.168),(x+.026,.159),(x,.159)], 'D8BA69', delay)
                continue

            for x, delay, heading, detail in (
                    (.07, .10, 'Speech in', 'One language'),
                    (.55, .65, 'Speech out', 'Another language')):
                vector([(x,.103),(x+.38,.103),(x+.38,.230),(x,.230)], '35251C', delay)
                vector([(x,.103),(x+.38,.103),(x+.38,.107),(x,.107)], 'D8BA69', delay)
                for dx, top, bottom in ((.13,.137,.157),(.17,.129,.165),(.21,.138,.156)):
                    vector([(x+dx,top),(x+dx+.018,top),(x+dx+.018,bottom),(x+dx,bottom)], 'D8BA69', delay)
                line(.170, round(width*.048), heading, start=event['start']+delay, x=x+.19, layer=2)
                line(.202, round(width*.032), detail, start=event['start']+delay, x=x+.19, layer=2)
            vector([(.465,.156),(.535,.156),(.535,.160),(.465,.160)], '76614A', .25)
            vector([(.44,.152),(.455,.152),(.455,.164),(.44,.164)], 'D8BA69', .25, moving=True)
            line(.047, round(width*.059), 'Real-time translation')
        elif event['kind'] == 'illustration':
            line(.057, round(width*.057), event['title'])
            line(.112, round(width*.041), event['detail'])
            line(.178, round(width*.043), 'Paddle drops to table', end=event['impact'], x=.38)
            line(.178, round(width*.043), 'Paddle shatters', start=event['impact'], x=.38)
            x, y = round(width*.70), round(height*.217)
            u = max(3, round(width*.011))

            def shape(a, b, location, points):
                drawing = ' '.join(str(round(value*u)) if isinstance(value, int) else value for value in points)
                style = rf'{{\an7{location}\p1\bord0\shad0\1c&H00C9E9&}}'
                rows.append(f'Dialogue: 1,{timestamp(a)},{timestamp(b)},Fact,,0,0,0,,' + style + drawing)

            shape(event['start'], event['end'], rf'\pos({x-u},{y+u})',
                  ('m',0,0,'l',14,0,14,1,0,1))
            shape(event['start'], event['impact'], rf'\move({x},{y-8*u},{x},{y-3*u},0,750)',
                  ('m',0,1,'l',1,0,5,0,7,2,7,4,5,6,1,6,0,5,'m',7,2,'l',11,2,11,4,7,4))
            shape(event['impact'], event['end'], rf'\pos({x},{y-3*u})',
                  ('m',0,0,'l',5,1,1,3,'m',6,0,'l',10,2,7,4,'m',2,3,'l',5,2,6,4))
        else:
            line(.083, round(width*.051), event['title'])
            line(.12, round(width*.038), event['detail'])
    return '\n'.join(rows) + '\n'
