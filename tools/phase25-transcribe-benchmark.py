import json, sys, time, ctypes
import subprocess
import numpy as np
from ctypes import wintypes
from pathlib import Path
from faster_whisper import WhisperModel
class Counters(ctypes.Structure):
    _fields_ = [('cb',wintypes.DWORD),('faults',wintypes.DWORD)] + [(x,ctypes.c_size_t) for x in ('peak','working','quota_peak_paged','quota_paged','quota_peak_nonpaged','quota_nonpaged','pagefile','peak_pagefile')]
ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
ctypes.windll.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
c = Counters()
c.cb = ctypes.sizeof(c)
source, snapshot = map(Path, sys.argv[1:])
decoded_at = time.perf_counter()
pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(source),
    '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
decode_seconds = time.perf_counter() - decoded_at
audio = np.frombuffer(pcm, dtype='<f4')
start = time.perf_counter()
model = WhisperModel(str(snapshot), device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)
loaded = time.perf_counter()
results = []
for _ in range(2):
    started = time.perf_counter()
    segments, info = model.transcribe(audio, language='en', beam_size=5, word_timestamps=True)
    segments = list(segments)
    results.append({'seconds': round(time.perf_counter()-started,3), 'audio_seconds': info.duration, 'word_timestamps': sum(len(segment.words or ()) for segment in segments)})
if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
    raise ctypes.WinError()
print(json.dumps({'model_load_seconds':round(loaded-start,3), 'decode_seconds':round(decode_seconds,3), 'peak_working_set_mib':round(c.peak/2**20,1), 'runs':results}))


