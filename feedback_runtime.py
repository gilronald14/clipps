"""Lazy, bounded llama-server child for a separately staged local runtime."""
import atexit
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

PORT = 18080
OPENER = build_opener(ProxyHandler({}))
LOCK = threading.RLock()
PROCESS = None
LEASE = None


def acquire_lease():
    lease = open(Path(tempfile.gettempdir()) / 'clipps-managed-llama-18080.lock', 'a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            lease.seek(0)
            msvcrt.locking(lease.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lease.close()
        raise OSError('A managed CLIPPS inference instance is already running') from None
    return lease


def stop():
    global PROCESS, LEASE
    with LOCK:
        if PROCESS is not None:
            try:
                if PROCESS.poll() is None:
                    PROCESS.terminate()
                    try:
                        PROCESS.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        PROCESS.kill()
                        PROCESS.wait(timeout=5)
            finally:
                PROCESS = None
                if LEASE is not None:
                    LEASE.close()
                    LEASE = None
        elif LEASE is not None:
            LEASE.close()
            LEASE = None


def local_path(variable):
    path = Path(os.environ.get(variable, ''))
    if not path.is_absolute() or not path.is_file():
        raise ValueError(f'{variable} must point to a staged local file')
    return str(path)


def ensure():
    global PROCESS, LEASE
    with LOCK:
        if PROCESS is not None and PROCESS.poll() is None:
            return PORT
        stop()
        binary, model = (local_path(key) for key in ('CLIPPS_LLAMA_SERVER', 'CLIPPS_LLAMA_MODEL'))
        gpu_layers = int(os.environ.get('CLIPPS_LLAMA_GPU_LAYERS', '0'))
        if not 0 <= gpu_layers <= 99:
            raise ValueError('CLIPPS_LLAMA_GPU_LAYERS must be between 0 and 99')
        LEASE = acquire_lease()
        try:
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', PORT))
            PROCESS = subprocess.Popen([
                binary, '-m', model, '--alias', 'clipps-feedback',
                '--host', '127.0.0.1', '--port', str(PORT), '-c', '1024',
                '-t', '4', '-np', '1', '-ngl', str(gpu_layers),
            ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                if PROCESS.poll() is not None:
                    raise OSError('Managed llama-server exited during startup')
                try:
                    with OPENER.open(f'http://127.0.0.1:{PORT}/health', timeout=.5) as response:
                        if response.status == 200 and PROCESS.poll() is None:
                            return PORT
                except (OSError, URLError):
                    time.sleep(.2)
            raise OSError('Managed llama-server did not become ready')
        except BaseException:
            stop()
            raise


atexit.register(stop)
