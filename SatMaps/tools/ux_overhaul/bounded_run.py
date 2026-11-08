"""Run a verification command in a Windows job with a 440 MiB resident tree memory ceiling.
Only this runner's children belong to the job. No existing server is touched.
Usage: python bounded_run.py command args...
"""
import ctypes as c
from ctypes import wintypes as w
import subprocess
import sys
import time
import psutil

class Basic(c.Structure):
    _fields_ = [("PerProcessUserTimeLimit", c.c_longlong), ("PerJobUserTimeLimit", c.c_longlong), ("LimitFlags", w.DWORD), ("MinimumWorkingSetSize", c.c_size_t), ("MaximumWorkingSetSize", c.c_size_t), ("ActiveProcessLimit", w.DWORD), ("Affinity", c.c_size_t), ("PriorityClass", w.DWORD), ("SchedulingClass", w.DWORD)]
class IO(c.Structure):
    _fields_ = [(name, c.c_ulonglong) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
class Extended(c.Structure):
    _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO), ("ProcessMemoryLimit", c.c_size_t), ("JobMemoryLimit", c.c_size_t), ("PeakProcessMemoryUsed", c.c_size_t), ("PeakJobMemoryUsed", c.c_size_t)]
k = c.WinDLL("kernel32", use_last_error=True)
k.CreateJobObjectW.restype = w.HANDLE
k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
k.QueryInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.c_void_p]
k.CloseHandle.argtypes = [w.HANDLE]
k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.OpenProcess.restype = w.HANDLE
k.SetProcessWorkingSetSize.argtypes = [w.HANDLE, c.c_size_t, c.c_size_t]
k.SetProcessWorkingSetSizeEx.argtypes = [w.HANDLE, c.c_size_t, c.c_size_t, w.DWORD]
job = k.CreateJobObjectW(None, None)
limits = Extended()
limits.BasicLimitInformation.LimitFlags = 0x2000
limits.JobMemoryLimit = 440 * 1024 * 1024
if not k.SetInformationJobObject(job, 9, c.byref(limits), c.sizeof(limits)):
    raise c.WinError(c.get_last_error())
try:
    child = subprocess.Popen(sys.argv[1:])
    if not k.AssignProcessToJobObject(job, w.HANDLE(int(child._handle))):
        child.terminate()
        raise c.WinError(c.get_last_error())
    peak = 0
    tracked = psutil.Process(child.pid)
    limited = set()
    while child.poll() is None:
        try:
            processes = [tracked, *tracked.children(recursive=True), psutil.Process()]
            for proc in processes:
                if proc.pid not in limited or proc.memory_info().rss > 90*1024*1024:
                    handle = k.OpenProcess(0x100 | 0x400, False, proc.pid)
                    if handle:
                        if proc.memory_info().rss > 90*1024*1024:
                            k.SetProcessWorkingSetSize(handle, c.c_size_t(-1), c.c_size_t(-1))
                        if k.SetProcessWorkingSetSizeEx(handle, 8*1024*1024, 80*1024*1024, 4):
                            limited.add(proc.pid)
                        k.CloseHandle(handle)
            rss = sum(p.memory_info().rss for p in processes if p.is_running())
            peak = max(peak, rss)
            if rss > 440 * 1024 * 1024:
                k.CloseHandle(job)
                job = None
                raise MemoryError(f"Own command tree exceeded 440 MiB RAM: {rss / 1048576:.1f} MiB")
        except psutil.NoSuchProcess:
            pass
        time.sleep(.005)
    code = child.returncode
    usage = Extended()
    k.QueryInformationJobObject(job, 9, c.byref(usage), c.sizeof(usage), None)
    print(f"Bounded command peak resident RAM: {peak / 1048576:.1f} MiB (guard 440 MiB)", flush=True)
finally:
    if job: k.CloseHandle(job)
sys.exit(code)
