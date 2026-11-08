# UX overhaul screen checker

Usage: `node tools/ux_overhaul/check_screen.cjs <route> [--round N] [--base http://127.0.0.1:5197]` (round 0 = before baseline).
Needs the Vite dev server running at the base URL. Read-only against the app; writes only under design/screens/overhaul/.
Outputs per round: `<route>/r<N>_1600.png` (viewport), `r<N>_1600_full.png`, `r<N>_1600_half.png` (800x500), `r<N>_390.png`, `r<N>_check.json`.
JSON fields: `pageHeight`/`fitsOneViewport` (document scrollHeight at 1600, must be <= 1000); `jargonHits` (spec section 3 left column plus brief regexes, hover cards and LAB excluded; each hit has phrase, snippet, selector).
`toggles` (visible NEW/CLASSIC buttons); `stamps` (elements whose whole text is a dashed stamp); `fontSizes` (min computed size, counts below 12 and 13 px, examples).
`blueOutsideAct` (topmost elements with the --signal blue, light #1f3bff or dark #5a78ff, lacking an act marker on self or ancestors; ACT = a class/data-attr token "act", e.g. data-act="1").
`consoleErrors`/`pageErrors`; `duplicateSentences` (repeated visible element text >= 12 chars); `overflow390` (flagged count at 390 wide, top-level paths).
stdout prints a PASS/FAIL table; exit code is 0 for any report result (2 only for bad usage).

## Bounded Windows verification

For a constrained workstation, wrap commands with `python tools/ux_overhaul/bounded_run.py ...`.
The runner assigns only its own descendants to a Windows job, trims their resident working sets,
and aborts that job if its measured tree exceeds 440 MiB. It never enumerates or stops an unrelated
process. The browser can run as a separate bounded command, with a dedicated temporary profile:

```powershell
python tools/ux_overhaul/bounded_run.py C:/Users/satta/AppData/Local/ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe --remote-debugging-port=9223 --disable-gpu --no-zygote --renderer-process-limit=1 --disable-extensions --disable-background-networking --js-flags=--max-old-space-size=128 --user-data-dir=C:/Users/satta/AppData/Local/Temp/satmaps-ux-tonight-browser-20261108 about:blank
```

Then use `--cdp http://127.0.0.1:9223` on each checker command. The checker closes only its own
contexts; it leaves the supplied browser running. Stop only the browser command you started after
verification. This does not start, restart or stop a Vite server. `verify_tonight.cjs` uses the same
CDP endpoint for additional step, drawer, keyboard, overlay and synthetic-position checks.

Checker corrections: the identity whitelist permits `.sm-brand` (and `.mast .brand`) plus the active
nav link. Hidden tooltip descendants are excluded from stamp detection. Repeated verdict words in
separate evidence rows are word pills, not duplicate sentences; the duplicate detector excludes them.
The requested plain phase word `bounce` remains a reported jargon hit and must be justified in the
screen report rather than silently removed from the detector.

Round 14 adds `/\b[A-Z0-9]+(?:_[A-Z0-9]+){2,}\b/` to catch raw signal IDs in body text.
Technical IDs remain allowed in hover cards.

The verification config `web/ux_verify.config.mts` disables Vite environment-file loading (`envDir: false`).
Build with `build({envDir:false})`; run Vitest with `--config ux_verify.config.mts --maxWorkers=1 --no-file-parallelism`.
