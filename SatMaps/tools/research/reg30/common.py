"""Small streaming helpers and a hard memory ceiling for research commands."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_job = None


def limit_memory():
    """Limit this process and its children to 450 MB committed memory on Windows."""
    global _job
    if os.name != "nt" or _job is not None:
        return
    import ctypes as c
    from ctypes import wintypes as w

    class Basic(c.Structure):
        _fields_ = [("per_process", c.c_int64), ("per_job", c.c_int64),
                    ("flags", w.DWORD), ("min_ws", c.c_size_t), ("max_ws", c.c_size_t),
                    ("active", w.DWORD), ("affinity", c.c_size_t),
                    ("priority", w.DWORD), ("scheduling", w.DWORD)]

    class IO(c.Structure):
        _fields_ = [(name, c.c_uint64) for name in
                    ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]

    class Extended(c.Structure):
        _fields_ = [("basic", Basic), ("io", IO), ("process_mem", c.c_size_t),
                    ("job_mem", c.c_size_t), ("peak_process", c.c_size_t), ("peak_job", c.c_size_t)]

    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.CreateJobObjectW.argtypes = [c.c_void_p, w.LPCWSTR]
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k.GetCurrentProcess.restype = w.HANDLE
    handle = k.CreateJobObjectW(None, None)
    info = Extended()
    info.basic.flags = 0x100 | 0x200  # process + whole-job committed-memory limits
    info.process_mem = info.job_mem = 450_000_000
    if not handle or not k.SetInformationJobObject(handle, 9, c.byref(info), c.sizeof(info)):
        raise OSError(c.get_last_error(), "cannot set research memory limit")
    if not k.AssignProcessToJobObject(handle, k.GetCurrentProcess()):
        raise OSError(c.get_last_error(), "cannot assign research memory limit")
    _job = handle


def jsonl(path):
    if Path(path).exists():
        with Path(path).open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def append_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
