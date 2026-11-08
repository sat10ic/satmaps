# Dhan token helper: implementation and verification boundary

Attribution-ID: attr-satmaps-dhan-token-helper-20261026-001

Implementation is present. Runtime acceptance remains blocked: Windows refused
both supplied executables with `Access is denied`. No Python tests executed.

## Delivered

| File | Lines | Change |
|---|---:|---|
| tools/dhan_token.py | 375 | Stdlib CLI, TOTP, renewal, hidden token paste, noninteractive ensure, atomic .env updates |
| tools/test_dhan_token.py | 389 | Temporary files and fake HTTP; security, persistence, CLI and nightly contracts |
| Dhan Login.cmd | 3 | Exact Python executable, login, pause |
| Dhan Token Status.cmd | 3 | Exact Python executable, status, pause |
| tools/register_dhan_renew_task.ps1 | 26 | Two daily interactive-user triggers, catch-up, unregister switch; not run |
| web/tools/refresh_all.py | 232 | Early, non-fatal token check, including already-fresh runs |
| web/tools/stamps.py | 229 | Safe Dhan token source retained through success and failure freshness writes |
| web/tools/positions.py | 628 | Only the AUTH_FAILED message text changed |

TASKS.md and the append-only design/MODEL_WORK_LOG.jsonl also record this work.

## Verification

- Requested pytest command: attempted; executable launch failed with `Access is denied`.
- Absolute Python with `-m pytest`: attempted; same launch failure.
- Windows PowerShell parser: scheduled-task script passed syntax checking without execution.
- Both launcher files passed exact command, argument and pause checks.
- Independent .NET HMAC-SHA1 calculation confirmed the supplied RFC 6238 fixture.
  This checks the fixture and algorithm, not execution of the Python implementation.
- Static review checked secret output boundaries, redirect refusal, byte preservation,
  atomic replacement/cleanup, noninteractive ensure, and freshness non-fatality.
- The real parent .env was never read, opened, printed or copied. No Dhan network
  calls, scheduler registration or git commands were performed.

Run from the SatMaps repository in a host that permits the supplied executables:

```powershell
& 'C:\Users\satta\AppData\Local\Programs\Python\Python314\Scripts\pytest.exe' tools/test_dhan_token.py web/tools/test_w6_positions.py -q -p no:cacheprovider --basetemp 'C:\Users\satta\AppData\Local\Temp\claude\C--Users-satta-Downloads-koreanguy\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\pyt_dhan'
```

## Owner steps

1. Set DHAN_CLIENT_ID in the existing parent .env yourself. Enable TOTP in
   Dhan Web > DhanHQ Trading APIs > Setup TOTP.
2. Double-click Dhan Login.cmd. Enter the PIN and six-digit authenticator code.
3. From SatMaps, register the optional schedule once:
   `powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\register_dhan_renew_task.ps1`.
   To remove it, run the same command with `-Unregister` appended.
4. Double-click Dhan Token Status.cmd to inspect status. For a token generated on
   Dhan Web, run the absolute Python executable with `tools\dhan_token.py set-token`.

Optional DHAN_PIN and DHAN_TOTP_SECRET entries enable unattended recovery through
nightly ensure. PIN plus TOTP secret on disk grants full account access to anyone
with the file. The warning is printed once per process when these opt-ins are used.

## Decisions and remaining uncertainty

- Login checks profile before committing the new token, then displays status after
  saving. This prioritizes the requirement that every network failure leave .env
  untouched over the requested write-then-status sequence.
- Offset-free expiry timestamps are interpreted as IST, consistent with this repo.
- Renew expiryTime is optional; absent/unusable expiry falls back to the documented
  24-hour lifetime. The response parser accepts accessToken/token at root or data.
- Unverified: the live renew response shape and whether TOTP-minted tokens can be
  renewed. Dhan documents renewal only for active tokens generated from Dhan Web.
- Unverified: Python runtime tests, existing W6 regressions, live authentication,
  launcher interaction and scheduler execution. No passing-test claim is made.
