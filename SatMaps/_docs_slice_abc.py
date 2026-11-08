from pathlib import Path
from datetime import datetime
ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
SHA = "BCF1E74F38FB9C9F89581D2B3F69D2FF3CEA1F6D83E1D65760153A60DD8DCE61"
BYTES = 29656809
# mtime local
import os
mtime = datetime.fromtimestamp((ROOT / "market_map_preview_signal.html").stat().st_mtime)
MTIME_STR = mtime.strftime("%Y-%m-%d %H:%M:%S IST")

# ── TASKS.md prepend ──
tasks = (ROOT / "TASKS.md").read_text(encoding="utf-8")
entry = f"""# SatMaps task record

- [x] §6.2 Slice A — stock chip 5-session persistence strip, 2026-09-28. Removed residual r.seq underbar path; `.chip-days` now sourced from `getStockCandles` last 6 closes → 5 close-to-close returns (oldest→today), intensity via `colourReturn` buckets, `.flat` paper for |r|<0.25%, hatched `.miss`, tooltip = 5 dates + % each; skeleton until candle store ready then `fillVisibleChipDays()` from `initCandleStore`. Glyphs unchanged. Cold-load `tools/sb_verify_slice_abc.cjs`: chips 1305 / chipDays 1305 / ready 1304 / withTitlePct+dates 1304 / allFive true / consoleErrors []. Shot `views/audit/_map_probe/chip_persist_strip.png`. Attribution-ID: attr-satmaps-signal-wave1-chip-persist-20260928-001.
- [x] §6.2 Slice B — thick day-columns on card/rail mini charts, 2026-09-28. Plan-card mini (`today.js` already emitted `.p-chart-col`/bands): added missing hero.css fills for cols + 12% shaded trigger/stop bands + 2px edges. Masthead `>50DMA` `pulseSparkSvg` polyline → thick cols (width 100, gap-aware ≥60% slot). Radar `paintCandSpark` dashed trigger/stop → shaded bands (in-range stop too). Verify: plan cols 60 / bands 6 / edges 6 / legacyDashed 0; pulseCols 20 / pulsePoly 0. Shots `plan_thick_cols.png`, `pulse_thick_cols.png`. Attribution-ID: attr-satmaps-signal-wave1-thick-cols-20260928-001.
- [x] §6.2 Slice C — stock drawer multi-clock strip, 2026-09-28. Inventory: feed-freshness timeline absent; MBI still plain blocks (t3 20-day heat ribbon already present); drawer multi-clock missing → implemented. `paintDrawerMultiClock(r)` from `c7/c21/c63/c126` (same within-row encoding as discovery glyph); host `#d-multi-clock` in shell + JS create; hero.css strip styles. Verify: present, 4 bars + 4 labs, title e.g. `c7: +3.12% · c21: -1.81% · c63: +37.48% · c126: +69.47%`. Shot `drawer_multi_clock.png`. Attribution-ID: attr-satmaps-signal-wave1-drawer-clocks-20260928-001.
- [x] Preview rebuild after A/B/C JS, 2026-09-28. `build_theme_matrix.py` → `market_map_preview_signal.html` then pulse-width surgical splice. Final SHA256 `{SHA}` · {BYTES:,} bytes · mtime {MTIME_STR}. Probe `tools/sb_verify_slice_abc.cjs` exit 0. Attribution-ID: attr-satmaps-signal-wave1-slice-abc-build-20260928-001.

"""
if "attr-satmaps-signal-wave1-chip-persist-20260928-001" not in tasks:
    # replace header line only
    if tasks.startswith("# SatMaps task record"):
        tasks = entry + tasks[len("# SatMaps task record\n"):]
    else:
        tasks = entry + tasks
    (ROOT / "TASKS.md").write_text(tasks, encoding="utf-8")
    print("TASKS.md updated")
else:
    print("TASKS already has entries")

# ── WORK_LOG append ──
wl = ROOT / "WORK_LOG.md"
block = f"""
## 2026-09-28 — §6.2 Slices A+B+C (chip persist / thick cols / drawer clocks)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-chip-persist-20260928-001`
- `attr-satmaps-signal-wave1-thick-cols-20260928-001`
- `attr-satmaps-signal-wave1-drawer-clocks-20260928-001`
- `attr-satmaps-signal-wave1-slice-abc-build-20260928-001`

**Artifact:** `market_map_preview_signal.html`
- SHA256 `{SHA}`
- bytes {BYTES:,}
- mtime {MTIME_STR}

**Files:** `ui/js/app.js`, `ui/js/card.js`, `ui/css/hero.css`, `ui/html/shell.html`; probes `tools/sb_verify_slice_abc.cjs`, `tools/sb_shot_slice_abc.cjs`.

**Verify (cold-load):** consoleErrors []; Slice A ready 1304/1305 chip-days with date+% tooltips; Slice B plan cols/bands + pulse thick cols; Slice C drawer 4-bar multi-clock. Shots under `views/audit/_map_probe/`.

**Remaining §6.2 gaps (not this slice):** MBI bullet charts (blocks still plain; t3 heat ribbon exists); Health feed freshness timeline; participation waffle; regime timeline ribbon upgrade; Moves new/moved arrows (owner-gated); theme rank bump; GSAP/d3 adoption (owner-gated library).

"""
text = wl.read_text(encoding="utf-8") if wl.exists() else ""
if "attr-satmaps-signal-wave1-chip-persist-20260928-001" not in text:
    wl.write_text(block + text, encoding="utf-8")
    print("WORK_LOG.md prepended")
else:
    print("WORK_LOG already has entries")

# ── Handoff §16 ──
ho = ROOT / "design" / "HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md"
ht = ho.read_text(encoding="utf-8")
sec = f"""
## 16. §6.2 Slices A+B+C — chip persist / thick cols / drawer clocks (2026-09-28, SatCodes / Grok Bot)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-chip-persist-20260928-001`
- `attr-satmaps-signal-wave1-thick-cols-20260928-001`
- `attr-satmaps-signal-wave1-drawer-clocks-20260928-001`
- `attr-satmaps-signal-wave1-slice-abc-build-20260928-001`

### 16.1 Slice A — 5-session persistence strip (PASS)

Owner §6.2 verbatim: remove single `--ret-mag` underbar (already gone); replace with 5 equal cells, 2px gaps, oldest→today from **`getStockCandles` last 6 closes** (not `r.seq`); tooltip 5 dates + %; skeleton then candle-ready repaint.

| check | result |
|---|---|
| `#cards-map-slot .chip` | 1305 |
| `.chip-days` | 1305 (allFive cells) |
| `data-persist=ready` | 1304 (1 skeleton / no candles) |
| tooltips with dates + % | 1304 |
| flat / miss / coloured cells | 750 / 17 / 5758 |
| console errors | 0 |
| shot | `views/audit/_map_probe/chip_persist_strip.png` |

Helpers: `chipPersistCells` / `paintChipDaysEl` / `fillVisibleChipDays` hooked from `initCandleStore`. Glyphs E/IPO/EP/■ untouched.

### 16.2 Slice B — thick day-columns (PASS)

| surface | change |
|---|---|
| Plans tonight mini | CSS for `.p-chart-col-*` + shaded `.p-chart-*-band` / 2px edges (JS already emitted cols) |
| Masthead >50DMA | `pulseSparkSvg` polyline → thick cols; width 100; gap-aware ≥60% slot |
| Radar row spark | dashed trigger/stop → 12% shaded bands + 2px edge; in-range stop band added |
| Full drawer candle | unchanged (thin/candle allowed) |

Verify: plan cols 60, bands 6, edges 6, legacyDashed 0; pulseCols 20, pulsePoly 0.

### 16.3 Slice C — drawer multi-clock (PASS) — inventory pick

| candidate | status before this slice |
|---|---|
| Health feed freshness timeline | **missing** (track/intel text only) |
| MBI bullet charts + 20-day heat | blocks still plain; **t3 ribbon already present** |
| Stock drawer multi-clock | **missing** ← implemented |

`paintDrawerMultiClock` reads `c7/c21/c63/c126`; host `#d-multi-clock`; same within-row peak encoding as discovery glyph. Verified 4 bars + labs; title carries all four windows.

### 16.4 Artifact

`market_map_preview_signal.html`
- mtime **{MTIME_STR}**
- bytes **{BYTES:,}**
- SHA256 `{SHA}`
- build: Python 3.14 `build_theme_matrix.py --no-history` + pulse-width surgical splice

### 16.5 Still open / owner-gated (unchanged from §15.4)

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; MBI bullets; feed freshness timeline; participation waffle; theme bump chart; `E_market` overlaps.

"""
if "attr-satmaps-signal-wave1-chip-persist-20260928-001" not in ht:
    ho.write_text(ht.rstrip() + "\n" + sec, encoding="utf-8")
    print("HANDOFF §16 appended")
else:
    print("HANDOFF already has §16")
print("docs done", MTIME_STR, SHA)
