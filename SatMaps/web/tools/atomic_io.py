"""Shared atomic text/JSON writer for web/tools builders (RB_OPS item 5).

Every output is written to a per-process temp file and moved over the target with os.replace. On Windows that
replace fails with PermissionError [WinError 5/32] while another process (the dev server, a parallel test, an editor)
holds the target open. The move is retried 10 times, 0.5 s apart (about 5 s in total). If it still fails, the content is
copied over the target (a plain write can succeed where a replace needs delete access). The copy is then re-read and
its size and SHA-256 are compared with the temp file before the copy counts as written.

Outcomes, as refresh_all.build_state() reports them:
  - replaced: normal move, nothing to report.
  - copied and verified: the target is correct. The name goes to WRITE_NOTES (informational, NOT degraded).
  - failed: the target was not updated (the copy raised, or the re-read did not match). The name goes to FAILED_WRITES,
    and the build is BUILD_DEGRADED naming that file. The error is raised to the caller.
"""
import hashlib
import json
import os
import shutil
import time

REPLACE_ATTEMPTS = 10         # total tries for os.replace
REPLACE_DELAY = 0.5           # seconds between tries (9 waits, about 4.5 s)
WRITE_NOTES: list = []        # basenames of targets written by a verified copy-then-delete (one entry per write)
FAILED_WRITES: list = []      # basenames of targets NOT updated (replace and verified copy both failed, or the copy did not verify)


def _digest(path: str) -> tuple:
    """(size in bytes, sha256 hex) of a file, read in chunks."""
    h = hashlib.sha256()
    size = 0
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest()


def _is_lock_error(e: OSError) -> bool:
    """True for the Windows errors a held-open target raises: sharing violations, access denied, and the Invalid argument
    (errno 22) seen when a mapped file refuses a write."""
    return isinstance(e, PermissionError) or getattr(e, 'errno', None) in (13, 22) or getattr(e, 'winerror', None) in (5, 32, 33)


def _named_error(e: OSError, dst: str) -> OSError:
    """The same OSError subclass with dst in the message, so a failure always names the file it could not update."""
    return type(e)(getattr(e, 'errno', 0) or 0, f'{e.strerror or e}: {dst}', dst)


def _replace_or_copy(src: str, dst: str, attempts: int, delay: float, sleep) -> str:
    last = None
    for i in range(attempts):
        try:
            os.replace(src, dst)
            return 'replaced'
        except OSError as e:
            if not _is_lock_error(e):
                raise
            last = e
            if i + 1 < attempts:
                sleep(delay)
    want = _digest(src)  # hash the temp file before the copy, so the re-read can be compared with it
    try:
        shutil.copyfile(src, dst)
    except OSError:
        raise _named_error(last, dst) from last
    got = _digest(dst)  # re-read the target after the copy
    if got != want:
        raise OSError(f'copy fallback for {os.path.basename(dst)} did not verify: size {got[0]} vs {want[0]} bytes, or the SHA-256 differs')
    try:
        os.remove(src)
    except OSError:
        pass
    WRITE_NOTES.append(os.path.basename(dst))
    return 'copied'


def replace_with_retry(src: str, dst: str, attempts: int = None,
                       delay: float = None, sleep=None) -> str:
    """Move src over dst. Returns 'replaced' on a normal move, or 'copied' when every replace try was refused and the
    verified copy-then-delete fallback succeeded (dst is then recorded in WRITE_NOTES, not as a failure). When the target
    is not updated (the fallback copy raised or did not verify), dst is recorded in FAILED_WRITES and the error is raised."""
    attempts = REPLACE_ATTEMPTS if attempts is None else attempts
    delay = REPLACE_DELAY if delay is None else delay
    sleep = time.sleep if sleep is None else sleep
    try:
        return _replace_or_copy(src, dst, attempts, delay, sleep)
    except Exception:
        FAILED_WRITES.append(os.path.basename(dst))
        raise


def write_text_atomic(path: str, text: str, newline: str = '\n') -> int:
    """Write text to path atomically (tmp + replace with retry, verified copy fallback). Returns the file size in bytes.
    newline='\\n' (default) writes LF unchanged; newline=None translates to os.linesep, as a plain open() does on Windows."""
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, 'w', encoding='utf-8', newline=newline) as fh:
            fh.write(text)
        replace_with_retry(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return os.path.getsize(path)


def write_json_atomic(path: str, obj, *, newline=None, **json_kwargs) -> int:
    """Serialise obj with json.dumps(**json_kwargs) and write it atomically. Returns the file size in bytes.
    The kwargs are the json.dump kwargs (ensure_ascii, separators, indent, default, ...). The default newline=None
    translates '\\n' to os.linesep exactly as json.dump(..., open(path, 'w')) did; pass newline='\\n' for a fixed LF."""
    return write_text_atomic(path, json.dumps(obj, **json_kwargs), newline=newline)


def configure_utf8_stdio() -> None:
    """UTF-8 stdout/stderr that never raises on an unencodable character (RB_OPS 3: the Windows cp1252 'charmap' crash).
    Called at the start of each entry point, so the fix does not depend on PYTHONIOENCODING being set in the environment."""
    import sys
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):  # not a text stream that can be reconfigured
            pass
