# -*- coding: utf-8 -*-
from pathlib import Path
from datetime import datetime
import hashlib

ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
ART = ROOT / "market_map_preview_signal.html"
data = ART.read_bytes()
SHA = hashlib.sha256(data).hexdigest().upper()
BYTES = len(data)
MTIME = datetime.fromtimestamp(ART.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S IST")

# --- TASKS.md prepend ---
TASKS = ROOT / "TASKS.md"
t = TASKS.read_text(encoding="utf-8")
block = f"""# SatMaps task record

- [x] §6.2 Slice D - MBI six health columns → bullet charts + T3 20-day heat, 2026-09-28. Re-skinned `today-t1-health` plain blocks into `.mbi-bullet` value-vs-threshold tracks (thresholds = tools/mbi.py MBI_THRESHOLDS: r10/r20 >75/<50, r50/r200 ≥85/<60, nhnl NH≥2×NL, r45 orange>400/red<50). Hover = value + rule. Stepped L→R fill (CSS steps, reduced-motion snaps). T3 ribbon kept as `.today-t3-heat` calendar strip (20 cells, stepped opacity) — not duplicated. Cold-load `tools/sb_verify_slice_defg.cjs`: bullets 6 / fills 6 / marks 6 / titlesWithRule 6 / t3cells 20 / vals [80,54,60.6,87.3,63,302] / console []. Shots `views/audit/_map_probe/mbi_bullets.png`, `mbi_t3_heat.png`. Attribution-ID: attr-satmaps-signal-wave1-mbi-bullets-20260928-001.
- [x] §6.2 Slice E - Health feeds freshness timeline, 2026-09-28. Explore→Data health `paintFreshnessTimeline`: bars end at each feed as-of on session calendar vs build session; stale tail hatched. Feeds from payload only: session, intel.meta.as_of, trackRecord.session_end, ipoIdentity.sourceAsOf (no invented ages; non-session dates floor to latest ≤ as-of). Verify: rows 4, staleBars 3, vals aligned/2 behind/3 behind/4 behind. Shot `feed_freshness_timeline.png`. Attribution-ID: attr-satmaps-signal-wave1-feed-freshness-20260928-001.
- [x] §6.2 Slice F - Participation waffle 10×10, 2026-09-28. TODAY host `.today-waffles` from `breadth.series.above20dma/above50dma/above200dma` tail %; 100 cells, stagger fill, hover count. Verify: 3 grids, won 120 / woff 180, labs 35% / 37.7% / 46.6%, minFont 11. Shot `participation_waffles.png`. Attribution-ID: attr-satmaps-signal-wave1-participation-waffle-20260928-001.
- [ ] §6.2 Slice G - Theme ranking bump chart — SKIPPED (data gap), 2026-09-28. Payload has `themeRanks` (single overall rank) plus theme fields `rankRs20`, `rankRs63`, `rankDelta5d` only. **No 1D/5D/1M/3M rank series** to plot without inventing ranks. Documented; do not fabricate. Attribution-ID: attr-satmaps-signal-wave1-theme-bump-gap-20260928-001.
- [x] Preview rebuild after D/E/F, 2026-09-28. `build_theme_matrix.py --no-history --out market_map_preview_signal.html` (Python 3.14). SHA256 `{SHA}` · {BYTES:,} bytes · mtime {MTIME}. Probe exit 0. Pulse-width already in app.js source (no post-splice needed). Attribution-ID: attr-satmaps-signal-wave1-slice-defg-build-20260928-001.

"""
# Keep prior content after first heading
if t.startswith("# SatMaps task record"):
    rest = t.split("\n", 1)[1]
    # drop leading blank
    while rest.startswith("\n"):
        rest = rest[1:]
    t_new = block + rest
else:
    t_new = block + "\n" + t
TASKS.write_text(t_new, encoding="utf-8")
print("TASKS updated")

# --- WORK_LOG append before LOG:END if present, else append ---
WL = ROOT / "WORK_LOG.md"
w = WL.read_text(encoding="utf-8")
entry = f"""
### 2026-09-28 07:50 IST - §6.2 slices D/E/F (G data-gap skip) → DONE

- **D** MBI health blocks → bullet charts in `ui/js/today.js` + hero.css; T3 ribbon integrated as 20-day calendar heat (stepped). Thresholds from `tools/mbi.py` only.
- **E** Explore Data health freshness timeline in `ui/js/explore.js` (session / surveillance / track / IPO as-of vs build; stale hatched).
- **F** Participation 10×10 waffles on TODAY from `breadth.series.above{{20,50,200}}dma`.
- **G** SKIPPED: no 1D/5D/1M/3M theme rank series in payload (only themeRanks + rankRs20/63 + rankDelta5d).
- Artifact `market_map_preview_signal.html` SHA256 `{SHA}` ({BYTES:,} B, {MTIME}).
- Verify `tools/sb_verify_slice_defg.cjs` exit 0. Shots under `views/audit/_map_probe/`.
- Hard rules held: preview only, visual only, no maths/ranking invention, no §7.4, no GSAP/CDN.

"""
marker = "<!-- LOG:END -->"
if marker in w:
    w = w.replace(marker, entry + marker, 1)
else:
    w = w.rstrip() + "\n" + entry
WL.write_text(w, encoding="utf-8")
print("WORK_LOG updated")

# --- Handoff §17 ---
HO = ROOT / "design" / "HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md"
h = HO.read_text(encoding="utf-8")
sec = f"""
## 17. §6.2 Slices D/E/F (+ G gap) - bullets / freshness / waffles (2026-09-28, SatCodes / Grok Bot)

**Attribution-IDs:**
- `attr-satmaps-signal-wave1-mbi-bullets-20260928-001`
- `attr-satmaps-signal-wave1-feed-freshness-20260928-001`
- `attr-satmaps-signal-wave1-participation-waffle-20260928-001`
- `attr-satmaps-signal-wave1-theme-bump-gap-20260928-001`
- `attr-satmaps-signal-wave1-slice-defg-build-20260928-001`

### 17.1 Slice D - MBI bullets + T3 heat (PASS)

| check | result |
|---|---|
| `.mbi-bullet` | 6 |
| `.mbi-bullet-fill` / marks | 6 / 6 |
| hover titles with rule | 6 |
| values (session 2026-09-25) | 80, 54, 60.6, 87.3, 63 NH, 302 |
| `.today-t3-heat` cells | 20 (existing ribbon, stepped; not duplicated) |
| console errors | 0 |
| shots | `views/audit/_map_probe/mbi_bullets.png`, `mbi_t3_heat.png` |

Plain colour squares replaced. Threshold bands = `MBI_THRESHOLDS` from `tools/mbi.py`.

### 17.2 Slice E - feed freshness timeline (PASS)

| feed | as-of | vs build 2026-09-25 |
|---|---|---|
| Market / breadth session | 2026-09-25 | aligned |
| Surveillance | 2026-09-23 | 2 behind |
| Track record | 2026-09-22 | 3 behind |
| IPO identity | 2026-09-21 | 4 behind |

Stale segments hatched. Shot `feed_freshness_timeline.png`.

### 17.3 Slice F - participation waffles (PASS)

| series | pct | filled/100 |
|---|---|---|
| above20dma | 35% | 35 |
| above50dma | 37.7% | 38 |
| above200dma | 46.6% | 47 |

Shot `participation_waffles.png`. 11px floor OK.

### 17.4 Slice G - theme bump chart (SKIPPED — data gap)

Payload inventory:
- `themeRanks`: single overall rank per theme name
- per theme: `rankRs20`, `rankRs63`, `rankDelta5d` only
- **missing:** rank series across windows **1D / 5D / 1M / 3M**

Per owner rule: do not invent ranks. Gap documented; implement when builder emits multi-window ranks.

### 17.5 Artifact

`market_map_preview_signal.html`
- mtime **{MTIME}**
- bytes **{BYTES:,}**
- SHA256 `{SHA}`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`
- pulse-width already in `app.js` (no post-build splice)

### 17.6 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; **theme bump chart (needs rank series)**; remaining §6.2 theme-drawer small-multiples; `E_market` overlaps.

"""
if "## 17." in h:
    # replace from ## 17 to end or next ## 18
    import re
    h2 = re.sub(r"\n## 17\..*", "\n" + sec.strip() + "\n", h, count=1, flags=re.S)
    if h2 == h:
        h = h.rstrip() + "\n" + sec
    else:
        h = h2
else:
    h = h.rstrip() + "\n" + sec
HO.write_text(h, encoding="utf-8")
print("HANDOFF §17 updated")
print("SHA", SHA)
print("BYTES", BYTES)
print("MTIME", MTIME)
