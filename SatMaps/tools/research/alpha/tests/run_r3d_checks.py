"""Run the synthetic alpha suite with a hard Windows process-memory budget.

Invoke from SatMaps with the brief's Python. Never launches or stops a study.
"""
import ctypes
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import sys


def memory_budget():
    """Limit only this process's private commit to 450 MB, retain job handle."""
    class IO(ctypes.Structure):
        _fields_ = [(k, ctypes.c_ulonglong) for k in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class BASIC(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                    ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", W.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t),
                    ("ActiveProcessLimit", W.DWORD), ("Affinity", ctypes.c_size_t),
                    ("PriorityClass", W.DWORD), ("SchedulingClass", W.DWORD)]

    class LIMIT(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = W.HANDLE
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
    kernel.GetCurrentProcess.restype = W.HANDLE
    kernel.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    limits = LIMIT()
    limits.BasicLimitInformation.LimitFlags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    limits.ProcessMemoryLimit = 450_000_000
    if not job or not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()):
        raise ctypes.WinError(ctypes.get_last_error())
    return job


def peak_memory():
    class COUNTERS(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("PageFaultCount", W.DWORD)] + [
            (k, ctypes.c_size_t) for k in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                         "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                                         "PagefileUsage", "PeakPagefileUsage", "PrivateUsage")]
    counters = COUNTERS()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = W.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(peak_rss_bytes=counters.PeakWorkingSetSize, peak_private_commit_bytes=counters.PeakPagefileUsage)


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("This budget runner requires Windows Job Objects.")
    job_handle = memory_budget()
    # BLAS thread stacks can consume the private-memory budget before tests run.
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    # Disable third-party plugin auto-loading; this suite needs only core pytest.
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    import pytest
    code = pytest.main(["tools/research/alpha/tests", "-q", "-p", "no:cacheprovider",
                        "--basetemp", "design/agent_briefs/_pyt_r3d", "--tb=short"])
    evidence = dict(exit_code=code, memory_limit_bytes=450_000_000, **peak_memory())
    print(json.dumps(evidence))
    if not code:
        from test_r3d_axes import synthetic_fixture
        from tools.research.alpha import r3c, r3d_axes
        p, md, breadth = synthetic_fixture()
        enriched = r3c.enrich_axes(p, md, breadth)
        evidence["fixture_rows"] = len(enriched)
        evidence["coverage"] = {}
        for axis in r3d_axes.AXES:
            count = int(sum(value != r3d_axes.NC for value in enriched[axis]))
            # Second route, including explicit conservation of covered/missing rows.
            missing = int(enriched[axis].eq(r3d_axes.NC).sum())
            assert count + missing == len(enriched)
            evidence["coverage"][axis] = dict(covered=count, not_covered=missing)
        evidence.update(peak_memory())
        assert evidence["peak_rss_bytes"] < 500_000_000
        assert evidence["peak_private_commit_bytes"] < 500_000_000
        path = Path("design/data/diagnostics/r3d_verification_2026-11-08.json")
        path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(evidence))
    sys.exit(code)
