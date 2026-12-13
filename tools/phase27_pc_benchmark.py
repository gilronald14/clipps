"""Measure staged Phi runtime on an isolated Windows machine. No installation or downloads."""
import argparse
import json
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feedback_interpreter
import feedback_runtime


def device_used():
    try:
        result = subprocess.check_output([
            'nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits',
        ], text=True, timeout=5)
        return [int(line) for line in result.splitlines()]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    import os
    os.environ['CLIPPS_FEEDBACK_BACKEND'] = 'managed'
    started = time.perf_counter()
    baseline = device_used()
    samples = []
    stop = threading.Event()

    def observe():
        while not stop.is_set():
            samples.extend(device_used()[:1])
            stop.wait(.25)

    sampler = threading.Thread(target=observe, daemon=True)
    sampler.start()
    probes = []
    report = {'gpu_layers': os.environ.get('CLIPPS_LLAMA_GPU_LAYERS', '0'),
              'gpu_baseline_mib': baseline}
    try:
        feedback_runtime.ensure()
        report['startup_s'] = time.perf_counter() - started
        pid = feedback_runtime.PROCESS.pid
        report['pid'] = pid
        for _ in range(6):
            before = time.perf_counter()
            answer = feedback_interpreter.infer(
                'Return JSON with status set to ready.',
                {'request': 'Check the local inference service.'}, max_tokens=20, timeout=60,
            )
            probes.append({'latency_s': time.perf_counter() - before, 'valid': answer == {'status': 'ready'}})
        report['warm_median_s'] = statistics.median(row['latency_s'] for row in probes[1:])
        if os.name == 'nt':
            details = subprocess.check_output([
                'powershell.exe', '-NoProfile', '-Command',
                f'(Get-Process -Id {pid}).PeakWorkingSet64',
            ], text=True, timeout=10)
            report['peak_process_ram_mib'] = int(details.strip()) / 2**20
    finally:
        feedback_runtime.stop()
        stop.set()
        sampler.join(timeout=6)
        report['probes'] = probes
        report['peak_total_gpu_mib'] = max(samples, default=None)
        report['cleanup'] = feedback_runtime.PROCESS is None
        args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
