"""Conservative, source-order opening trims with explicit evidence."""
import re


DEMO_OPENING = re.compile(r"^when i (?:did|tried|used) (?:that|the|a) (.{3,38}?) demo\b", re.I)
DEMO_PAYOFF = re.compile(r"\b(?:broke|shattered|stopped|crashed|worked|failed|fell)\b", re.I)
RESTART = re.compile(r"^we just shipped or now it['’]s\s+([a-z][a-z\d-]+[,])", re.I)
NAMED_SETUP = re.compile(r'^(?:for example,\s*)?(?:you|we) mentioned\s+([\w -]{8,70})\.$', re.I)


def refine(hit, transcript, minimum, maximum=None):
    """Keep the original end and timeline order; only move a supported in-point."""
    rows = [(i, cue) for i, cue in enumerate(transcript)
            if hit['start'] <= cue['start'] < cue['end'] <= hit['end']]
    if not rows:
        return hit
    index, first = rows[0]
    if index and maximum is not None and re.match(r'^basically\b', first['text'].strip(), re.I):
        setup = transcript[index - 1]
        name = NAMED_SETUP.fullmatch(setup['text'].strip())
        gap = first['start'] - setup['end']
        start = max(0, setup['start'] - .08)
        if name and .1 <= gap <= .85 and setup['end'] <= hit['start'] and hit['end'] - start <= maximum:
            concept = {word[:7] for word in re.findall(r'[a-z]{7,}', name[1].casefold())}
            analogy = {word[:7] for word in re.findall(r'[a-z]{7,}', first['text'].casefold())
                       if word != 'basically'}
            if concept & analogy:
                return dict(hit, start=start, hook=dict(
                    kind='named_setup', previous_start=hit['start'], cue_ids=[index - 1, index],
                    edit_start=start, reason='Name the concept before its spoken analogy'))
    restart = RESTART.match(first['text'].strip())
    if restart and len(rows) > 1 and re.search(r'\b(?:new|latest)\b', first['text'], re.I):
        token = restart[1].casefold()
        exact = next((w for w in first.get('words', []) if w['text'].strip().casefold() == token), None)
        if exact and hit['end'] - exact['start'] >= minimum:
            start = exact['start']
            return dict(hit, start=start, hook=dict(kind='speech_restart', previous_start=hit['start'],
                        cue_ids=[index], edit_start=start, reason='Start at the named subject after a spoken restart'))
    for position, (index, cue) in enumerate(rows[1:], 1):
        match = DEMO_OPENING.match(cue['text'].strip())
        if not match or cue['start'] - hit['start'] > 18 or hit['end'] - cue['start'] < minimum:
            continue
        remainder = ' '.join(row['text'] for _, row in rows[position + 1:])
        omitted = ' '.join(row['text'] for _, row in rows[:position])
        if (DEMO_PAYOFF.search(remainder) and re.search(r'\b(?:virtual|simulation|simulated)\b', remainder, re.I)
                and not re.search(r'\b(?:never|not|unless|except|hypothetically)\b', omitted, re.I)
                and not any(re.match(r'\s*(?:what|why|when|where|how|did|could|can)\b', row['text'], re.I)
                            and row['text'].strip().endswith('?') for _, row in rows[:position])):
            start = cue['start'] - .08
            return dict(hit, start=start, hook=dict(kind='demo_anecdote', previous_start=hit['start'],
                        cue_ids=[index], edit_start=start, reason='Begin with the named demo and retain its outcome'))
    return hit
