"""Offline NLI comparison. Human-authored claims only; never a creative editor."""

import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import re
import sys
import time

LABELS = {'entailment', 'neutral', 'contradiction'}


def label_order(config):
    mapping = config.get('id2label', {})
    labels = tuple(str(mapping.get(str(index), '')).lower() for index in range(3))
    if set(labels) != LABELS:
        raise ValueError('Expected an explicit three-class NLI id2label mapping.')
    return labels


def distribution(logits, labels):
    if len(logits) != 3 or len(labels) != 3 or set(labels) != LABELS or not all(map(math.isfinite, logits)):
        raise ValueError('Expected three finite logits and named NLI labels.')
    exp = [math.exp(value-max(logits)) for value in logits]
    total = sum(exp)
    return dict(zip(labels, (value/total for value in exp)))


class OfflineNLI:
    def __init__(self, directory, *, threads=4, max_tokens=384):
        root = Path(directory).resolve()
        model = root / 'model_quint8_avx2.onnx'
        tokenizer = root / 'tokenizer.json'
        config = root / 'config.json'
        if not all(path.is_file() for path in (model, tokenizer, config)):
            raise FileNotFoundError('Expected model_quint8_avx2.onnx, tokenizer.json and config.json in the local bundle.')
        if not 1 <= threads <= 16 or not 16 <= max_tokens <= 512:
            raise ValueError('Invalid CPU thread or token limit.')
        self.labels = label_order(json.loads(config.read_text(encoding='utf-8')))
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.no_truncation()
        self.max_tokens = max_tokens
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = ort.InferenceSession(str(model), sess_options=options, providers=['CPUExecutionProvider'])

    def predict(self, premise, hypothesis):
        if not premise.strip() or not hypothesis.strip() or len(premise)+len(hypothesis)>24000:
            raise ValueError('Provide bounded nonempty premise and claim text.')
        encoded = self.tokenizer.encode(premise, hypothesis)
        if len(encoded.ids) > self.max_tokens:
            raise ValueError('Pair exceeds token budget; evaluating a truncated source could remove qualifiers.')
        arrays = {'input_ids': encoded.ids, 'attention_mask': encoded.attention_mask,
                  'token_type_ids': encoded.type_ids}
        inputs = {}
        for entry in self.session.get_inputs():
            if entry.name not in arrays or entry.type not in ('tensor(int64)', 'tensor(int32)'):
                raise ValueError(f'Unsupported NLI input: {entry.name}')
            dtype = self.np.int32 if entry.type == 'tensor(int32)' else self.np.int64
            inputs[entry.name] = self.np.asarray([arrays[entry.name]], dtype=dtype)
        values = self.session.run(['logits'], inputs)[0]
        if values.shape != (1, 3):
            raise ValueError('ONNX export did not return single-pair NLI logits.')
        return distribution(values[0].tolist(), self.labels)


def _keywords(text):
    return set(re.findall(r'[a-z0-9]+', text.lower())) - set(
        'a an are as at be by for from had has have in is it of on or that the to was were will with'.split()
    )


def evaluate(predict, rows):
    if not rows:
        raise ValueError('At least one labeled pair is required.')
    report = []
    for row in rows:
        premise, hypothesis, expected = row['premise'], row['hypothesis'], row['label']
        if expected not in LABELS or not isinstance(row['id'], str):
            raise ValueError('Each fixture needs a named NLI label and ID.')
        terms = _keywords(hypothesis)
        overlap = len(_keywords(premise) & terms) / max(1, len(terms))
        start = time.perf_counter()
        scores = predict(premise, hypothesis)
        elapsed = time.perf_counter() - start
        report.append(dict(id=row['id'], expected=expected,
                           predicted=max(scores, key=scores.get), scores=scores,
                           lexical_baseline='entailment' if overlap >= .65 else 'neutral',
                           latency_ms=round(1000*elapsed, 3)))
    thresholds = []
    for threshold in (.5, .7, .85, .95, .99):
        approved = [row for row in report if row['predicted'] == 'entailment'
                    and row['scores']['entailment'] >= threshold]
        thresholds.append(dict(min_entailment=threshold, approvals=len(approved),
                               abstentions=len(report)-len(approved),
                               false_approvals=sum(row['expected'] != 'entailment' for row in approved),
                               true_approvals=sum(row['expected'] == 'entailment' for row in approved)))
    return dict(pairs=len(report), nli_accuracy=sum(x['expected']==x['predicted'] for x in report)/len(report),
                lexical_accuracy=sum(x['expected']==x['lexical_baseline'] for x in report)/len(report),
                thresholds=thresholds, results=report)


def peak_rss_mib():
    if sys.platform == 'win32':
        class Counters(ctypes.Structure):
            _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
                (name, ctypes.c_size_t) for name in ('peak_working', 'working', 'peak_paged', 'paged',
                                                    'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile')]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        handle = ctypes.c_void_p(-1)
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return round(counters.peak_working/1048576, 2)
        return None
    import resource
    divisor = 1048576 if sys.platform == 'darwin' else 1024
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/divisor, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('labeled_pairs', type=Path, help='JSON array of id, premise, hypothesis and label')
    parser.add_argument('--threads', type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args()
    try:
        started = time.perf_counter()
        model = OfflineNLI(args.bundle, threads=args.threads)
        load_seconds = time.perf_counter() - started
        metrics = evaluate(model.predict, json.loads(args.labeled_pairs.read_text(encoding='utf-8-sig')))
    except (FileNotFoundError, ValueError, KeyError, ImportError) as exc:
        parser.exit(2, f'NLI experiment unavailable: {exc}\n')
    metrics.update(load_seconds=round(load_seconds, 3), peak_process_rss_mib=peak_rss_mib(),
                   provider='CPUExecutionProvider', dedicated_gpu_used=False,
                   limitation='Annotated claims only; no hook ranking or editorial quality claim.')
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
