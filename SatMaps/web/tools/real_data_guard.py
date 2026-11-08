"""Real-data guard for the web/tools suite: the owner's public data and the feed / decision / archive state must not be written by any test.

conftest.py calls take_snapshot() at session start; test_zz_real_data_untouched.py compares the current state with it. The snapshot maps
path -> (mtime_ns, size). A failure names the files; the fix is to point the writer at tmp_path (summarize(..., write=False), tmp summary paths).
"""
import os

_SAT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_GUARDED_DIRS = [  # (path under SatMaps, walk subfolders?)
    (('web', 'public', 'data'), True),
    (('design', 'data', 'feeds'), False),
    (('design', 'data', 'decisions'), True),
    (('design', 'data', 'candidate_archive'), True),
    (('design', 'data', 'presence_archive'), True),
    (('design', 'data', 'positions'), True),
]
SNAPSHOT: dict = {}


def current_state() -> dict:
    out = {}
    for parts, recurse in _GUARDED_DIRS:
        base = os.path.join(_SAT, *parts)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            for name in filenames:
                p = os.path.join(dirpath, name)
                st = os.stat(p)
                out[p] = (st.st_mtime_ns, st.st_size)
            if not recurse:
                dirnames[:] = []
    fno = os.path.join(_SAT, 'fno_symbols.json')
    if os.path.exists(fno):
        st = os.stat(fno)
        out[fno] = (st.st_mtime_ns, st.st_size)
    return out


def take_snapshot() -> None:
    SNAPSHOT.clear()
    SNAPSHOT.update(current_state())


def changed_since_snapshot() -> list:
    now = current_state()
    return sorted(p for p in set(SNAPSHOT) | set(now) if SNAPSHOT.get(p) != now.get(p))
