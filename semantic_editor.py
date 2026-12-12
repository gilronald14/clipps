"""Optional semantic evidence for editorial ranking. This module never downloads weights."""

from collections import Counter
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
from typing import Protocol

import story


@dataclass(frozen=True)
class EditorialEvidence:
    opening: str
    continuation: str
    closing: str
    question_parts: tuple[str, ...] = ()


@dataclass(frozen=True)
class SemanticAssessment:
    relevance: float
    opening_to_body: float
    opening_to_payoff: float
    question_coverage: tuple[float, ...]


class SemanticProvider(Protocol):
    name: str

    def assess(self, evidence: EditorialEvidence) -> SemanticAssessment: ...


def evidence_for(transcript, hit):
    """Use only the candidate's source cues. Never generate editorial copy."""
    indices = [i for i, cue in enumerate(transcript)
               if cue['start'] < hit['end'] and cue['end'] > hit['start']]
    if len(indices) < 2:
        return None
    metadata = hit.get('story', {})
    allowed = set(indices)
    opening_ids = [i for i in metadata.get('opening_cues', []) if i in allowed] or indices[:1]
    closing_ids = [i for i in metadata.get('closing_cues', []) if i in allowed] or indices[-1:]
    body_ids = [i for i in indices if i not in opening_ids]

    def extract(cues):
        return ' '.join(transcript[i]['text'] for i in cues).strip()

    return EditorialEvidence(extract(opening_ids), extract(body_ids), extract(closing_ids),
                             tuple(metadata.get('question_parts', ())))


class DistributionalProvider:
    """Small CPU-only latent semantic reranker fitted to a separate reference corpus.

    Similarity is topical evidence, not entailment. The experiment cannot infer
    whether an omitted qualifier changes a spoken claim.
    """

    name = 'offline_distributional_experimental'

    def __init__(self, documents, terms=384, dimensions=48):
        import numpy as np

        self.np = np
        if not 8 <= terms <= 768 or not 2 <= dimensions <= terms:
            raise ValueError('Invalid semantic model dimensions')
        rows = [Counter(story.topics(doc)) for doc in documents]
        rows = [row for row in rows if row]
        if len(rows) < 12:
            raise ValueError('Need at least 12 distinct source passages')
        df = Counter(word for row in rows for word in row)
        ordered = [word for word, count in sorted(df.items(), key=lambda value: (-value[1], value[0]))
                   if count >= 2][:terms]
        if len(ordered) < 8:
            raise ValueError('Reference corpus has too few repeated content terms')
        self.vocabulary = {word: index for index, word in enumerate(ordered)}
        self.idf = np.array([1 + math.log((1 + len(rows)) / (1 + df[word]))
                             for word in ordered], dtype=np.float32)
        matrix = np.stack([self.vectorize(row) for row in rows])
        covariance = matrix.T @ matrix
        _, vectors = np.linalg.eigh(covariance)
        self.projection = np.ascontiguousarray(vectors[:, -dimensions:])

    def vectorize(self, counts):
        vector = self.np.zeros(len(self.vocabulary), dtype=self.np.float32)
        for word, frequency in counts.items():
            index = self.vocabulary.get(word)
            if index is not None:
                vector[index] = (1 + math.log(frequency)) * self.idf[index]
        norm = self.np.linalg.norm(vector)
        return vector / norm if norm else vector

    def similarity(self, first, second):
        a, b = (self.vectorize(Counter(story.topics(value))) @ self.projection
                for value in (first, second))
        scale = float(self.np.linalg.norm(a) * self.np.linalg.norm(b))
        return max(0.0, min(1.0, float(a @ b) / scale)) if scale > 1e-8 else 0.0

    def assess(self, evidence):
        body = self.similarity(evidence.opening, evidence.continuation)
        payoff = self.similarity(evidence.opening, evidence.closing)
        parts = tuple(self.similarity(part, evidence.continuation)
                      for part in evidence.question_parts)
        coverage = min(parts, default=body)
        return SemanticAssessment(.45 * body + .25 * payoff + .30 * coverage, body, payoff, parts)


def read_reference(path):
    path = Path(path)
    if path.stat().st_size > 12 * 1024 * 1024:
        raise ValueError('Semantic reference corpus exceeds 12 MiB')
    source = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(source, dict):
        source = source.get('segments', [])
    if not isinstance(source, list):
        raise ValueError('Invalid semantic reference corpus')
    documents = [row if isinstance(row, str) else row.get('text', '')
                 for row in source[:4096] if isinstance(row, (str, dict))]
    return list(dict.fromkeys(doc[:4000] for doc in documents if isinstance(doc, str) and doc.strip()))


def rerank(transcript, hits, provider=None):
    """Return ranked candidates and evidence. Default and failed opt-ins preserve Phase 2."""
    choices = list(hits)
    if provider is None:
        requested = os.getenv('CLIPPS_SEMANTIC_PROVIDER', '').strip().lower()
        if requested != 'distributional':
            return choices, {'provider': 'heuristic', 'status': 'disabled' if not requested else 'unavailable'}
        try:
            provider = DistributionalProvider(read_reference(os.environ['CLIPPS_SEMANTIC_CORPUS']))
        except (KeyError, ImportError, OSError, ValueError, ArithmeticError) as error:
            return choices, {'provider': 'heuristic', 'status': 'unavailable',
                             'reason': type(error).__name__}
    scored = []
    try:
        for hit in choices:
            evidence = evidence_for(transcript, hit)
            if evidence is None:
                scored.append((hit['score'], hit))
                continue
            outcome = provider.assess(evidence)
            numbers = (outcome.relevance, outcome.opening_to_body,
                       outcome.opening_to_payoff, *outcome.question_coverage)
            if any(not math.isfinite(number) or not 0 <= number <= 1 for number in numbers):
                raise ValueError('Invalid semantic evidence')
            record = dict(hit, semantic=dict(provider=provider.name,
                          relevance=round(outcome.relevance, 4),
                          opening_to_body=round(outcome.opening_to_body, 4),
                          opening_to_payoff=round(outcome.opening_to_payoff, 4),
                          question_coverage=[round(value, 4) for value in outcome.question_coverage],
                          entailment_verified=False, qualifiers_verified=False))
            scored.append((hit['score'] + .35 * outcome.relevance, record))
    except (AttributeError, ValueError, TypeError, ArithmeticError, OSError, RuntimeError) as error:
        return choices, {'provider': 'heuristic', 'status': 'unavailable',
                         'reason': type(error).__name__}
    return [hit for _, hit in sorted(scored, key=lambda item: item[0], reverse=True)], {
        'provider': provider.name, 'status': 'experimental', 'scored': sum('semantic' in h for _, h in scored),
        'limitation': 'Topical relevance only; standalone context, payoff and qualifiers require editorial review.',
    }
