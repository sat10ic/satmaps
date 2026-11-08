# sb_sync_js.cjs — WITHDRAWN, do not use

**Status: withdrawn 2026-09-28. The file was deleted. This note records why, so it
is not rebuilt a third time.**

## What it tried to do

Re-inline `ui/js/app.js` into an already-built artifact so a JS edit could be
cold-loaded and verified in seconds, instead of paying the full
`build_theme_matrix.py` run (~12 minutes per build).

## Why it cannot work

1. **`app.js` is not a standalone script.** It depends on placeholders the
   builder substitutes into the *shell*, not into the file:

   - `build_theme_matrix.py:9394` replaces `__PAYLOAD_JSON__`
   - `build_theme_matrix.py:9395` replaces `<!-- __INLINE_SCRIPTS__ -->`
   - `build_theme_matrix.py:9382-9383` replace `__INLINE_CSS__` / `__INLINE_APP_JS__`

   Patching the file text in directly produced
   `__PAYLOAD_JSON__ is not defined` and then
   `ReferenceError: STATE is not defined` at `paintCards`.

2. **The inlined block is a bundle, not one file.** The anchor-bounded region
   held ~279,687 chars while `ui/js/app.js` is ~499,417 chars, so the region
   spanned neighbouring concatenated scripts. Replacing it with just `app.js`
   removes those other files from the page — a silent, catastrophic edit.

3. Therefore any "fast JS path" has to reproduce the builder's concatenation
   order and substitution rules. At that point it *is* the builder, and a second
   implementation of the builder is a defect generator, not a convenience.

## What to use instead

| need | tool | cost |
|---|---|---|
| verify a **CSS** change | `tools/sb_shot_today.cjs`, `tools/sb_verify_css.cjs` | ~40 s |
| verify a **JS** change | `tools/sb_sync_js.cjs` — withdrawn; run the real build | ~12 min |
| read the payload schema | `tools/sb_payload_extract.py` | ~1 min |
| check glyph selection before building | `tools/sb_glyph_expected.py` | ~1 min |
| verify glyphs after building | `tools/sb_verify_glyphs.cjs` | ~1 min |

The lesson worth keeping: for JS, the cheap check is
`tools/sb_glyph_expected.py` (mirrors the predicate in Python against the real
payload) *before* the build, and `tools/sb_verify_glyphs.cjs` (reads the console
and the DOM) *after* it. Both are cheap. The expensive step is the build, and it
cannot be skipped for JS.
