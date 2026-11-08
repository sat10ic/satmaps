from pathlib import Path
from datetime import datetime
import json

ROOT = Path(".")
attr = "attr-satmaps-signal-wave1-bee-setups-rrg-20260928-001"
sha = "1D7200C713A2415AA1A2E41B4B2C3C31F4B35F81D25254F87AA1E73B70AD77D0"
bytes_n = 29737731
mtime = "2026-09-28 08:35:08 IST"

# --- TASKS.md prepend done item ---
tasks = Path("TASKS.md")
tt = tasks.read_text(encoding="utf-8")
item = f"""# SatMaps task record

- [x] §6.2 Record outcome beeswarm + Setups mini-candles polish + RRG multiples verify, 2026-09-28. Record: SVG beeswarm of past calls by published fwd return % of p0 (h5 closed; honest non-R-multiple label), calendar rail (131 days), per-family small multiples (EP/IPO/PULLBACK/SQUEEZE), day-click FLIP (no GSAP CDN), open-only newest day falls back to published closed with freshness/stale note; **no equity curve**. Setups: family glyph (EP/IPO/PB/SQ) on cand-rows + expanded cards; R2b/cr-spark mini-candles + trigger/stop level bands; row hover expands spark 40→72px (re-paint). RRG: multiples toggle already present — verified 12/12 panels, caption 11px, newsprint skin. Cold-load `tools/sb_verify_bee_setups_rrg.cjs` PASS. Shots `views/audit/_map_probe/record_beeswarm.png`, `record_beeswarm_fams.png`, `setups_mini_candles.png`, `rrg_multiples.png`. Artifact SHA256 `{sha}` · {bytes_n:,} bytes · mtime {mtime}. Attribution-ID: {attr}.

"""
if "attr-satmaps-signal-wave1-bee-setups-rrg-20260928-001" in tt:
    print("TASKS already has item")
else:
    # replace first heading line only once
    if tt.startswith("# SatMaps task record"):
        tt = item + tt[len("# SatMaps task record"):].lstrip("\n")
    else:
        tt = item + tt
    tasks.write_text(tt, encoding="utf-8")
    print("TASKS updated")

# --- WORK_LOG.md append ---
wl = Path("WORK_LOG.md")
wt = wl.read_text(encoding="utf-8")
log = f"""
### 2026-09-28 08:35 IST - §6.2 Record beeswarm + Setups mini polish + RRG multiples → DONE

- **Record:** outcome beeswarm (dots by published fwd return % of p0 at closed h5; not stop-distance R); calendar rail; family multiples; day-click FLIP; stale/freshness note; no equity curve.
- **Setups:** family glyph + mini-candles (cr-spark / R2b) + level markers; row hover expands spark; expanded card keeps R2b painter.
- **RRG:** multiples toggle verified (was already in shell; handoff §18.3 said missing — corrected).
- Artifact `market_map_preview_signal.html` SHA256 `{sha}` ({bytes_n:,} B, {mtime}).
- Verify `tools/sb_verify_bee_setups_rrg.cjs` exit 0. Shots under `views/audit/_map_probe/`.
- Hard rules held: preview only, visual only, no invented outcomes, no §7.4, no GSAP CDN, no new/moved arrows, 11px floor.

"""
if attr in wt or "Record beeswarm + Setups mini polish" in wt:
    print("WORK_LOG already has entry")
else:
    if "<!-- LOG:END -->" in wt:
        wt = wt.replace("<!-- LOG:END -->", log + "<!-- LOG:END -->", 1)
    else:
        wt += log
    wl.write_text(wt, encoding="utf-8")
    print("WORK_LOG updated")

# --- handoff §19 ---
hf = Path("design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md")
ht = hf.read_text(encoding="utf-8")
sec = f"""
## 19. §6.2 Record beeswarm + Setups mini polish + RRG multiples (2026-09-28, SatCodes / Grok Bot)

**Attribution-ID:** `{attr}`

### 19.1 Built (PASS)

| check | result |
|---|---|
| Record beeswarm | SVG dots by published fwd return % of p0 (closed horizon, prefer h5); labelled **not** a stop-distance R-multiple |
| Calendar rail | `#tr-cal-rail` — 131 day cells, size∝n, colour by median closed h5; click selects day |
| Family multiples | 4 panels EP / IPO / PULLBACK / SQUEEZE |
| Day click FLIP | first/last invert/play on `.tr-bee-dot` (no GSAP CDN); reduced-motion snaps |
| Open-only newest day | falls back to published closed days with honesty note |
| Stale note | record ends 2026-09-22 vs build 2026-09-25 — rendered honestly |
| Equity curve | **not drawn** (no edge claim) |
| Setups mini-candles | cand-row `cr-spark` + trigger/stop bands; 435/437 with levels |
| Family glyph | `.sc-fam-glyph` EP/IPO/PB/SQ on rows (437) + expanded card |
| Row hover expand | spark 40→72px re-paint (`cr-spark-exp`); expanded card R2b intact |
| RRG multiples | `#cb-rrg-multiples` → 12/12 panels; caption 11px; was already in shell (§18.3 corrected) |
| fonts | minFont 11 |
| console | [] |
| verify | `tools/sb_verify_bee_setups_rrg.cjs` exit 0 |
| shots | `record_beeswarm.png`, `record_beeswarm_fams.png`, `setups_mini_candles.png`, `rrg_multiples.png` |

### 19.2 Artifact

`market_map_preview_signal.html`
- mtime **{mtime}**
- bytes **{bytes_n:,}**
- SHA256 `{sha}`
- build: Python 3.14 `build_theme_matrix.py --no-history --out market_map_preview_signal.html`

### 19.3 Remaining §6.2 required visuals (inventory after this slice)

| item | status |
|---|---|
| Theme drawer small multiples | PASS (§18) |
| MBI bullets / waffles / freshness / drawer clocks / chip persist / thick cols | PASS (earlier) |
| Theme ranking bump chart | SKIPPED — no multi-window rank series |
| Seasonality month heat-ring | OMITTED — not in payload as shadow |
| Record outcome beeswarm | **PASS** (this slice) |
| Setups mini-candles polish | **PASS** (this slice) |
| RRG multiples toggle | **PASS** (verified; already present) |
| Artboard new/moved arrows; 9px markers; §7.4; GSAP CDN | owner-gated / hard-disallowed |

### 19.4 Still open / owner-gated

Artboard new/moved arrows; strongest-two-reasons; 9px markers; §7.4 D3/G2/canonical/nightly; GSAP/d3 product library; theme bump chart (needs rank series); `E_market` overlaps; track-record refresh (stale vs build session — disclosed, not silently backfilled).
"""
if "## 19. §6.2 Record beeswarm" in ht:
    print("handoff §19 already present")
else:
    hf.write_text(ht.rstrip() + "\n" + sec, encoding="utf-8")
    print("handoff §19 appended")

# --- MODEL_WORK_LOG.jsonl ---
logp = Path("design/MODEL_WORK_LOG.jsonl")
rec = {
    "id": attr,
    "model": "grok-bot-executor",
    "host_tool": "SatCodes / Grok Bot (executor subagent)",
    "identity_basis": "host_verified",
    "wave": "signal-brutalism-v1",
    "deliverable": "§6.2 Record outcome beeswarm + Setups mini-candles polish + RRG multiples verify on preview",
    "role": "executor",
    "scope": "Visual only; preview artifact; no equity curve; no invented outcomes; no §7.4; no GSAP CDN",
    "files": [
        "ui/js/app.js",
        "ui/js/card.js",
        "ui/css/hero.css",
        "tools/sb_verify_bee_setups_rrg.cjs",
        "TASKS.md",
        "WORK_LOG.md",
        "design/HANDOFF_SIGNAL_WAVE1_GLYPHS_2026-09-28.md",
        "market_map_preview_signal.html",
    ],
    "verify": {
        "tool": "tools/sb_verify_bee_setups_rrg.cjs",
        "pass": True,
        "sha256": sha,
        "bytes": bytes_n,
        "mtime": mtime,
    },
    "timestamp_ist": "2026-09-28 08:35:08 IST",
}
if logp.exists():
    existing = logp.read_text(encoding="utf-8")
    if attr in existing:
        print("jsonl already has attr")
    else:
        with logp.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("jsonl appended")
else:
    logp.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
    print("jsonl created")

print("DOCS DONE")
