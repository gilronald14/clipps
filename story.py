"""Offline, explainable interview story ranking. Lexical evidence is not entailment."""
import math
import re
from collections import Counter

WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+", re.I)
STOP = set("""a an and are as at be been but by can could did do does for from had has have
he her here him his how i if in is it its just like me more my of on or our really
say she so some than that the their them then there these they this those to too up
us very was we were what when where which who why will with would you your
feel think most much about also know right things thing get going don't that's""".split())
CONTEXT_DEPENDENT = re.compile(
    r"^(?:(?:so|and|but|well|yeah|right|okay)[, ]+)*(?:and then|but then|because|what about|"
    r"what do you mean|why is that|how does that|how do you do that|are there ones|"
    r"why do you think that's|(?:i think\s+)?(?:it(?:'s| is)|they(?:'re| are)|"
    r"that(?:'s| is)|this(?:'s| is)))\b", re.I)
VAGUE_REFERENCE = re.compile(
    r"\b(?:all of those|those two things|between these|what i mean by that|things that people want|"
    r"it(?:'s| is) rolled out|going to be all of|a bunch of different things|"
    r"where this is going to|the same thing|rough version of that|end of the spectrum|"
    r"people need that|we just showed too|leads to this dynamic)\b", re.I)
SUBORDINATE = re.compile(r"^(?:(?:and|but|so)[, ]+)*(?:(?:even if|if|which|that we're)\b|mean,)", re.I)
INTRO = ('about to interview', 'coming up', 'stay tuned', 'my goal for this conversation',
         'my goal in this conversation', 'please watch my', 'link in the description',
         'subscribe to the channel', 'this episode is sponsored', 'promo code',
         'join our patreon', 'join us patreon', 'on patreon', 'our patreon',
         'support the show', 'before we get into the episode')
QUESTION_START = re.compile(r"^(?:so[, ]+)?(?:who|what|where|when|why|how|is|are|can|could|do|did|does|would|will)\b", re.I)
SECOND_QUESTION = re.compile(r"\b(?:and|or)\s+(?=(?:who|what|where|when|why|how|can|could|do|did|does|would|will)\b)", re.I)
EXPLANATION = re.compile(r"\b(?:because|for example|that means|so that|the reason|as a result|which means|turns out|instead)\b", re.I)
CAUSE = re.compile(r"\b(?:because|the reason|due to|caused by|stemmed from|resulted from|led to|as a result)\b", re.I)
WHY = re.compile(r"^(?:so[, ]+)?why\b", re.I)
EXPERIENCE = re.compile(r"\b(?:i remember|i realized|i learned|i felt|i was afraid|we discovered|never expected)\b", re.I)
FOLLOW_UP = re.compile(
    r"^(?:then\b|(?:and |so )?i (?:just )?mean[, ]+|"
    r"(?:there (?:is|are)|there['’]s) (?:a couple|a few|several)\b|"
    r"(?:another|the other) (?:one|thing|example)\b|"
    r"(?:and |but |so )?(?:given that|talking about|one of (?:those|these|them))\b)", re.I)
UNRESOLVED_GROUP = re.compile(r"^(?:and |but |so )?(?:some|all|few|many|one|two|three) of "
                              r"(?:these|those|them)\b", re.I)
UNRESOLVED_SETUP = re.compile(
    r"^(?:(?:and|but|so|like|yeah|right|well)[, ]+)*"
    r"(?:for (?:them|him|her) to\b|if (?:they|he|she|it)\b|"
    r"you(?:['']re| are) (?:kind of|sort of)\b|"
    r"(?:when|after|before) (?:they|he|she|it)\b)", re.I)
COMPARISON = re.compile(r'\b(?:compared with|compared to|whereas|versus|in contrast)\b', re.I)
PRODUCT = re.compile(r'\b(?:product|headset|prototype|device|software|application)\b', re.I)
SPOKEN_PREAMBLE = re.compile(
    r"^(?:(?:oh|yeah|well|right|like|(?:so[, ]+)?basically|so[, ]+like|i (?:just )?mean)[, ]+)+",
    re.I)
UNNAMED_SPECULATION = re.compile(
    r"^i(?:'m| am) (?:curious|interested) to (?:see|find out) (?:how|what) "
    r"[^,.!?]{0,45}\bit(?:'ll|'s| will| would| is)\b", re.I)
ARTICLE_RESTART = re.compile(r'^(?:\S+\s+){0,6}(?:a|an|the),\s+(?:a|an|the)\b', re.I)
DANGLING_TAIL = re.compile(r'\b(?:and|or|but|because|unless|of|to|with)[.!?]$', re.I)
UNRESOLVED_OPENING = re.compile(
    r"^(?:or\b|(?:(?:and|so|but)[, ]+)?(?:it was (?:like |about |around )?\d|"
    r"from [^.!?]{1,32} to [^.!?]{1,32} to (?:there|it|they)\b|"
    r"(?:one|another|an) example of (?:that|this)\b))", re.I)


def editorial_kind(opening, body, parts):
    text = opening + ' ' + body
    if parts:
        return 'question_answer'
    if COMPARISON.search(text):
        return 'comparison'
    if EXPERIENCE.search(text):
        return 'personal_experience'
    if PRODUCT.search(text) and EXPLANATION.search(body):
        return 'product_explanation'
    if EXPLANATION.search(body):
        return 'educational_explanation'
    return 'statement'


def words(text):
    return WORDS.findall(text.casefold())


def topics(text):
    return {word.removesuffix('s') if len(word) > 4 else word
            for word in words(text) if word not in STOP and len(word) > 2}


def is_intro(text):
    return any(phrase in text.casefold() for phrase in INTRO)


def question_parts(text):
    if not text.endswith('?') or not QUESTION_START.match(text):
        return []
    return [part.strip() for part in SECOND_QUESTION.split(text) if part.strip()]


def sentence_spans(transcript):
    """Group ASR cues into sentence-shaped spans with original source indices."""
    result, pending = [], []
    dropped_fragment = False
    for i, cue in sorted(enumerate(transcript), key=lambda entry: entry[1]['start']):
        text = cue['text'].strip()
        if not text:
            continue
        if pending and cue['start'] - pending[-1][1]['end'] > 1.5:
            pending = []
            dropped_fragment = True
        pending.append((i, cue))
        if text.endswith(('.', '?', '!')):
            result.append(dict(start=pending[0][1]['start'], end=cue['end'],
                               text=' '.join(item['text'].strip() for _, item in pending),
                               cues=[n for n, _ in pending], break_before=dropped_fragment))
            pending = []
            dropped_fragment = False
    return result


def select(transcript, minimum, maximum, duration, profile='interview'):
    """Return non-overlapping candidates with source evidence and explicit uncertainty."""
    sentences = sentence_spans(transcript)
    counts = Counter(word for sentence in sentences for word in topics(sentence['text']))
    weight = {word: 1 + math.log((1+len(sentences))/(1+n)) for word, n in counts.items()}
    candidates = []
    ordered = sorted(enumerate(transcript), key=lambda entry: entry[1]['start'])
    previous_end = {index: ordered[pos-1][1]['end'] if pos else 0
                    for pos, (index, _) in enumerate(ordered)}
    next_start = {index: ordered[pos+1][1]['start'] if pos+1 < len(ordered) else duration
                  for pos, (index, _) in enumerate(ordered)}
    for i, opening in enumerate(sentences):
        text = opening['text']
        standalone = SPOKEN_PREAMBLE.sub('', text)
        opening_words = words(standalone)
        if (len(opening_words) < 6 or ARTICLE_RESTART.match(standalone) or UNRESOLVED_OPENING.match(standalone)
                or DANGLING_TAIL.search(text) or CONTEXT_DEPENDENT.match(standalone) or VAGUE_REFERENCE.search(text)
                or SUBORDINATE.match(standalone) or FOLLOW_UP.match(text) or FOLLOW_UP.match(standalone)
                or re.match(r'^(?:but|and) also\b', standalone, re.I) or UNRESOLVED_GROUP.match(standalone)
                or UNRESOLVED_SETUP.match(standalone) or UNNAMED_SPECULATION.match(standalone) or is_intro(text)
                or (len(opening_words) <= 10 and {'them', 'that', 'those'} & set(opening_words))):
            continue
        parts = question_parts(text)
        if text.endswith('?') and not parts:
            continue
        question_topics = [topics(part) for part in parts]
        if parts and any(not part for part in question_topics):
            continue
        initial = topics(text)
        if len(initial) < 2:
            continue
        start = max(0, opening['start'] - .12, min(opening['start'], previous_end[opening['cues'][0]]))
        body = []
        for j in range(i+1, len(sentences)):
            closing = sentences[j]
            if closing['break_before'] or closing['end'] > start + maximum or is_intro(closing['text']):
                break
            if question_parts(closing['text']):
                break
            body.append(closing)
            end = min(duration, closing['end'] + .12,
                      max(closing['end'], next_start[closing['cues'][-1]]))
            if end - start < minimum:
                continue
            body_text = ' '.join(item['text'] for item in body)
            body_topics = topics(body_text)
            if len(words(body_text)) < 14:
                continue
            covered = [sorted(part & body_topics) for part in question_topics]
            # Each part needs distinct topical evidence. Bare agreement and
            # unrelated conclusions cannot qualify as an answer.
            if parts and (any(not match for match in covered)
                          or len(set().union(*(set(m) for m in covered))) < len(covered)):
                continue
            # A reason must appear in a topical sentence, not an unrelated aside.
            causal_matches = [
                [cue for sentence in body
                 if part & topics(sentence['text']) and CAUSE.search(sentence['text'])
                 for cue in sentence['cues']]
                for question, part in zip(parts, question_topics) if WHY.match(question)
            ]
            if any(not cues for cues in causal_matches):
                continue
            overlap = initial & body_topics
            if not parts and not overlap:
                continue
            payoff = closing['text']
            closing_statement = SPOKEN_PREAMBLE.sub('', payoff)
            if (len(words(payoff)) < 6 or payoff.endswith('?') or DANGLING_TAIL.search(payoff)
                    or ARTICLE_RESTART.match(closing_statement) or UNRESOLVED_OPENING.match(closing_statement)
                    or VAGUE_REFERENCE.search(payoff)
                    or SUBORDINATE.match(closing_statement) or CONTEXT_DEPENDENT.match(closing_statement)
                    or UNRESOLVED_SETUP.match(closing_statement)
                    or len(topics(payoff)) < 3
                    or payoff.casefold().startswith(('i don\'t know.', 'it depends.'))):
                continue
            explained = bool(EXPLANATION.search(body_text))
            emotional = bool(EXPERIENCE.search(text + ' ' + body_text))
            relevance = sum(weight[word] for word in overlap) / sum(weight[word] for word in initial)
            if parts and len(body_topics - initial) < 5:
                continue
            if not parts and relevance < .09:
                continue
            score = 1.0 + relevance + .18*explained + .13*emotional
            score += .15 * bool(topics(payoff) & initial)
            if not parts and not (topics(payoff) & initial) and not CAUSE.search(payoff):
                score -= .22
            score += .28 * bool(parts)
            score += min(len(body_topics-initial), 20) * .009
            score -= (end-start-minimum) * .006
            if i and re.match(r'i remember thinking\b', text, re.I) and initial & topics(sentences[i-1]['text']):
                score -= .35
            answer_cues = [[cue for sentence in body if topics(sentence['text']) & part
                            for cue in sentence['cues']] for part in question_topics]
            candidates.append(dict(start=start, end=end, peak=opening['start'], score=score,
                                   profile_used=profile, reason='Offline story evidence: lexical correspondence',
                                   story=dict(method='offline_lexical_heuristic', verified=False,
                                              kind=editorial_kind(text, body_text, parts),
                                              opening_cues=opening['cues'],
                                              closing_cues=closing['cues'],
                                              question_parts=parts, answer_topic_matches=covered,
                                              answer_cue_matches=answer_cues,
                                              causal_cue_matches=causal_matches,
                                              topic_continuity=round(relevance, 3),
                                              explanation_signal=explained, emotional_signal=emotional,
                                              source_order_preserved=True)))
    selected = []
    for hit in sorted(candidates, key=lambda entry: entry['score'], reverse=True):
        if not any(min(hit['end'], old['end']) > max(hit['start'], old['start']) for old in selected):
            selected.append(hit)
    return selected

