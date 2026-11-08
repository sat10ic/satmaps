# INCIDENT — S-70 artifact stopped loading: an infinite MutationObserver loop (2026-10-05)

## Symptom

`views/staging/s70_analyst_briefing_20261005_orch08.html` (41,343 KB, BUILD_EXIT=0) **never finished
parsing** in Chromium. `page.goto` timed out at 300 s, then 540 s. Even `waitUntil:"domcontentloaded"`
never fired. The previous build (orch04, 3 KB smaller) loaded in **3 seconds**.

This blocked both S-70's and S-16's verification for ~40 minutes of wall clock.

## Bisection (measured, not guessed)

| Test | Result |
|---|---|
| orch04 as-is | DOM at **+3,015 ms** |
| orch08 as-is | HANGS (no DOM event at all) |
| orch08 with my CSS comments stripped | HANGS — not the comments |
| orch08 with orch04's `analyst.js` swapped in | DOM at **+5,968 ms** — **isolated to my JS** |
| orch08 + my `analyst.js` + loop fix | DOM at **+6,256 ms**, load +7,286 ms |

The embedded block **parsed fine** as JavaScript (`new Function` OK), so it was not a syntax error —
it was a runtime loop.

## Root cause

```js
var obs = new window.MutationObserver(function () { boot(); });
obs.observe(document.body, { childList: true, subtree: true });
```

`boot()` **mounts DOM nodes** (masthead button, Moves link, drawer row, Health block). Each mount is a
mutation, which wakes the observer, which calls `boot()` again, which mounts… **forever**. The document
never finished parsing, so the page never painted at all.

The history is the tell: the observer was originally **throttled** (every 40th mutation). I removed the
throttle to fix a *different* real bug — the app rewrites its masthead markup, wiping the injected
button, and a throttled re-attach left it gone for the whole session. **Removing the throttle removed
the only thing that was accidentally stopping the feedback loop.** Two real bugs, one fix created the
other.

## Fix

Re-entrancy guard whose marker expires on a **macrotask**, because the observer callback is a
*microtask* — a flag cleared in a `finally` is already false by the time it runs:

```js
function boot() {
  if (window.__SATMAPS_S70_MOUNTING) return;
  window.__SATMAPS_S70_MOUNTING = true;
  try { /* mounts */ }
  finally { window.setTimeout(function () { window.__SATMAPS_S70_MOUNTING = false; }, 0); }
}
```

This keeps surfaces responsive (no throttle) *and* breaks the cycle.

## Second defect the new error-surfacing immediately caught

With the loop fixed, the page loaded but the button still didn't mount. The mount-error reporting I
had added earlier (replacing silent `catch (_) {}`) named it exactly:

> `masthead: Failed to execute 'insertBefore' on 'Node': The node before which the new node is to be
> inserted is not a child of this node.`

`btn-open-settings` is inside `header` initially, but the app's later render replaces it, so the
reference became stale. Fixed: insert before Settings only when it is still a child of this host,
otherwise append. **Silent catches had been hiding both bugs.**

## Verification

- Load: **+7.3 s** (was: never)
- Module present, `Briefing` button mounted, **exactly 1** Moves link, 1 drawer row, **0 mount errors**
- OFF sheet opens with `PROPOSAL · NOT AN ORDER` + `ASSISTANT OFF`
- Suites: service **161/161**, UI **108/108**

## Rules adopted (DEC-093)

1. **A module that mounts DOM must guard its own observer against its own mutations.** Throttling is
   not the fix (it loses surfaces); re-entrancy with a macrotask-scoped marker is.
2. **An observer whose callback mounts nodes is a feedback loop until proven otherwise.** Any
   self-mount + `subtree: true` observer gets a re-entrancy marker as a code-review requirement.
3. **A stub that accepts what the browser rejects will ship the bug.** The DOM stub modelled
   `className` as writable and let the SVG crash through; the same stub class must model
   read-only-ness (fixed), and load-time behaviour needs a real-browser check, not just a parse check.
4. **`catch (_) {}` around a mount is a defect, not defensive style.** Every mount step reports its own
   failure by name into `window.__SATMAPS_S70_MOUNT_ERRORS` and logs once.
5. **When one artifact behaves differently from its predecessor, bisect the artifact — do not raise
   timeouts.** Raising 300 s → 540 s bought nothing; a 3 KB diff test cost 2 minutes and named the file.