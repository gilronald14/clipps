"""Compare one local reranker against independently scored, fixed cue windows."""
import argparse
import ctypes
import json
import math
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import semantic_editor
import story


def peak_memory():
    if sys.platform != 'win32':
        import resource
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
                     (1024 ** 2 if sys.platform == 'darwin' else 1024), 1)
    class Counters(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
            (name, ctypes.c_size_t) for name in ('peak', 'working', 'quota_peak',
                'quota', 'nonpaged_peak', 'nonpaged', 'pagefile', 'peak_pagefile')]
    info = Counters()
    info.size = ctypes.sizeof(info)
    handle = ctypes.c_void_p(-1)
    if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(info), info.size):
        return round(info.peak / 1024 ** 2, 1)
    return None


def gpu_memory():
    try:
        return subprocess.check_output(
            ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
            text=True, timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('labels', type=Path)
    parser.add_argument('reference', type=Path, nargs='+')
    parser.add_argument('--profile', default='interview')
    parser.add_argument('--minimum', type=float, default=24)
    parser.add_argument('--maximum', type=float, default=62)
    parser.add_argument('--source-id')
    args = parser.parse_args()
    target = json.loads(args.target.read_text(encoding='utf-8'))
    transcript = target['segments']
    duration = target.get('duration') or max(row['end'] for row in transcript)
    ratings = json.loads(args.labels.read_text(encoding='utf-8'))
    if isinstance(ratings, dict):
        ratings = [row for row in ratings['windows'] if row['source'] == args.source_id]
    if not ratings:
        raise SystemExit('No ratings match this recording.')
    def key(hit):
        return round(hit['start'], 2), round(hit['end'], 2)
    grades = {key(row): sum(row[field] for field in ('relevance', 'standalone', 'payoff')) / 3
              for row in ratings}
    baseline = [hit for hit in story.select(transcript, args.minimum, args.maximum, duration,
                                           profile=args.profile) if key(hit) in grades]
    if len(baseline) != len(ratings):
        raise SystemExit('The fixed corpus no longer matches the baseline candidate windows.')
    docs = [text for ref in args.reference for text in semantic_editor.read_reference(ref)]
    if args.target.resolve() in {ref.resolve() for ref in args.reference}:
        raise SystemExit('Use independent reference text for the distributional model.')
    before = gpu_memory()
    started = time.perf_counter()
    model = semantic_editor.DistributionalProvider(docs)
    fit = time.perf_counter() - started
    started = time.perf_counter()
    candidate, report = semantic_editor.rerank(transcript, baseline, model)
    elapsed = time.perf_counter() - started
    def dcg(values):
        return sum((2 ** grade - 1) / math.log2(index+2) for index, grade in enumerate(values[:5]))
    ideal = dcg(sorted(grades.values(), reverse=True))
    print(json.dumps(dict(provider=report, labels=len(grades), reference_documents=len(docs),
          fit_ms=round(fit*1000, 1), rerank_ms=round(elapsed*1000, 1),
          peak_process_ram_mib=peak_memory(), gpu_device_used_mib_before=before,
          gpu_device_used_mib_after=gpu_memory(), gpu_compute='none: NumPy CPU',
          baseline_ndcg_at_5=round(dcg([grades[key(hit)] for hit in baseline])/ideal, 4),
          experimental_ndcg_at_5=round(dcg([grades[key(hit)] for hit in candidate])/ideal, 4),
          answer_completeness=dict(applicable=sum(r.get('answer_completeness') is not None for r in ratings),
                                   partial=sum(r.get('answer_completeness') == 1 for r in ratings),
                                   complete=sum(r.get('answer_completeness') == 2 for r in ratings),
                                   verified_by_provider=False),
          baseline_order=[key(hit) for hit in baseline], experimental_order=[key(hit) for hit in candidate]),
          indent=2))


if __name__ == '__main__':
    main()
