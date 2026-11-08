# -*- coding: utf-8 -*-
"""Patch SatMaps for §6.2 Slice A (chip persistence from candles) + B (thick bars CSS + pulse)."""
from pathlib import Path
import hashlib

ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
APP = ROOT / "ui" / "js" / "app.js"
HERO = ROOT / "ui" / "css" / "hero.css"
CARD = ROOT / "ui" / "js" / "card.js"

# ─── Slice A helpers to insert just before function chip( ─────────────────────
HELPERS = r'''
/* ── §6.2 stock-chip 5-session persistence strip (owner 2026-09-28) ──────────
   Source: getStockCandles last 6 closes → 5 close-to-close returns, oldest left
   → today right. Skeleton (hatched) until the candle store is ready, then one
   guarded repaint from initCandleStore. Tooltip lists the 5 dates + % each.
   Neutral paper for |r| < 0.25%; up/down ramp intensity buckets otherwise;
   hatched for a missing session. Visual only — no ranking / plan maths. */
function chipPersistColour(ret) {
  if (ret === null || ret === undefined || !isFinite(ret)) return null;
  if (Math.abs(ret) < 0.25) return null; // caller paints .flat (paper)
  return colourReturn(ret);
}
function chipPersistCells(r) {
  // Returns { ready, cells:[{miss,ret,date,bg}], title }.
  // Candle shape from CANDLE_STORE: [o, h, l, c, v, dStr].
  let candles = [];
  try { candles = (typeof getStockCandles === "function") ? getStockCandles(r) : []; } catch (_) { candles = []; }
  if (!candles || candles.length < 2) {
    return {
      ready: false,
      cells: [0, 1, 2, 3, 4].map(() => ({ miss: true, ret: null, date: "", bg: null })),
      title: "5-session persistence — candles loading…"
    };
  }
  const tail = candles.slice(-6);
  const cells = [];
  const tip = [];
  // Need 6 closes for 5 returns; if fewer than 6, left-pad with misses.
  const nRet = Math.max(0, tail.length - 1);
  const missPad = Math.max(0, 5 - nRet);
  for (let k = 0; k < missPad; k++) {
    cells.push({ miss: true, ret: null, date: "", bg: null });
    tip.push("— · missing session");
  }
  for (let i = 1; i < tail.length && cells.length < 5; i++) {
    const prev = tail[i - 1], cur = tail[i];
    const c0 = prev && isFinite(Number(prev[3])) ? Number(prev[3]) : null;
    const c1 = cur && isFinite(Number(cur[3])) ? Number(cur[3]) : null;
    const dStr = (cur && cur[5]) ? String(cur[5]) : "";
    if (c0 === null || c1 === null || !(c0 > 0)) {
      cells.push({ miss: true, ret: null, date: dStr, bg: null });
      tip.push((dStr || "—") + " · missing session");
      continue;
    }
    const ret = ((c1 - c0) / c0) * 100;
    const bg = chipPersistColour(ret);
    cells.push({ miss: false, ret: ret, date: dStr, bg: bg });
    const sign = ret > 0 ? "+" : "";
    tip.push((dStr || "—") + " · " + sign + ret.toFixed(2) + "%");
  }
  while (cells.length < 5) {
    cells.push({ miss: true, ret: null, date: "", bg: null });
    tip.push("— · missing session");
  }
  return {
    ready: true,
    cells: cells.slice(0, 5),
    title: tip.join("\n")
  };
}
function paintChipDaysEl(daysEl, r) {
  if (!daysEl || !r) return false;
  const info = chipPersistCells(r);
  const html = info.cells.map((c) => {
    if (c.miss) return '<i class="miss"></i>';
    if (c.bg === null) return '<i class="flat"></i>';
    return '<i style="background:' + c.bg + '"></i>';
  }).join("");
  daysEl.innerHTML = html;
  daysEl.title = info.title;
  daysEl.setAttribute("data-persist", info.ready ? "ready" : "skeleton");
  return info.ready;
}
function fillVisibleChipDays() {
  // ONE guarded pass after CANDLE_STORE decodes — same shape as fillVisibleMiniCandles.
  const nodes = document.querySelectorAll(".chip .chip-days");
  if (!nodes || !nodes.length) return 0;
  const bySym = new Map();
  try {
    for (const row of allActiveRows()) {
      if (row && row.s) bySym.set(row.s, row);
    }
  } catch (_) { return 0; }
  let n = 0;
  for (const el of nodes) {
    const chip = el.closest ? el.closest(".chip") : null;
    const sym = chip && chip.dataset ? chip.dataset.symbol : null;
    const r = sym ? bySym.get(sym) : null;
    if (!r) continue;
    try { if (paintChipDaysEl(el, r)) n++; } catch (_) {}
  }
  return n;
}

'''

OLD_DAYS = r'''  // Row 3 (bottom edge): the persistence strip. Per spec §6.2 this ALWAYS shows the
  // last 5 sessions from r.seq, oldest left -> today right — EXCEPT when the owner
  // has selected a longer inset window (STATE.inset && STATE.period>1), in which case
  // the existing window-length seq strip (unchanged behaviour) is kept instead, since
  // that is the one case the owner asked to preserve a longer view.
  if (STATE.inset && STATE.period > 1 && STATE.period <= MAX_BOXES) {
    const seq = document.createElement("div");
    seq.className = "seq" + (STATE.period > 7 ? " tight" : "");
    const days = (r.seq || []).slice(-STATE.period);
    if (days.length < STATE.period) {
      for (let k = 0; k < STATE.period - days.length; k++) {
        const miss = document.createElement("i"); miss.className = "miss"; seq.appendChild(miss);
      }
    }
    for (const d of days) {
      const box = document.createElement("i");
      box.style.background = colourReturn(d);
      seq.appendChild(box);
    }
    el.appendChild(seq);
  } else {
    const seq5 = Array.isArray(r.seq) ? r.seq.slice(-5) : [];
    const cells = seq5.map((d) => `<i style="background:${colourReturn(d)}"></i>`);
    for (let k = seq5.length; k < 5; k++) cells.unshift('<i class="miss"></i>');
    const days = document.createElement("div");
    days.className = "chip-days";
    days.title = "last 5 sessions, oldest to newest";
    days.innerHTML = cells.join("");
    el.appendChild(days);
  }
'''

NEW_DAYS = r'''  // Row 3 (bottom edge): the 5-session persistence strip (§6.2). Source is
  // getStockCandles (last 6 closes → 5 returns), NOT r.seq. Skeleton until the
  // candle store is ready; fillVisibleChipDays() repaints once from initCandleStore.
  // Longer inset window (STATE.inset && STATE.period>1) keeps the existing window-
  // length seq strip — the one case the owner asked to preserve a longer view.
  if (STATE.inset && STATE.period > 1 && STATE.period <= MAX_BOXES) {
    const seq = document.createElement("div");
    seq.className = "seq" + (STATE.period > 7 ? " tight" : "");
    const days = (r.seq || []).slice(-STATE.period);
    if (days.length < STATE.period) {
      for (let k = 0; k < STATE.period - days.length; k++) {
        const miss = document.createElement("i"); miss.className = "miss"; seq.appendChild(miss);
      }
    }
    for (const d of days) {
      const box = document.createElement("i");
      box.style.background = colourReturn(d);
      seq.appendChild(box);
    }
    el.appendChild(seq);
  } else {
    const days = document.createElement("div");
    days.className = "chip-days";
    days.setAttribute("aria-hidden", "true");
    paintChipDaysEl(days, r);
    el.appendChild(days);
  }
'''

def patch_app():
    text = APP.read_text(encoding="utf-8")
    assert "function chipPersistCells" not in text, "helpers already present"
    assert "function chip(" in text
    assert OLD_DAYS in text, "OLD_DAYS block not found exactly — abort"
    text = text.replace(OLD_DAYS, NEW_DAYS, 1)
    # insert helpers before function chip(
    marker = "function chip(r, sub, ind) {"
    assert marker in text
    text = text.replace(marker, HELPERS + marker, 1)
    # hook fillVisibleChipDays into initCandleStore after fillVisibleRowSparks
    hook_old = "  try { fillVisibleRowSparks(); } catch (_) {}"
    hook_new = (
        "  try { fillVisibleRowSparks(); } catch (_) {}\n"
        "  // §6.2 chip persistence strip: chips painted before CANDLE_STORE decoded\n"
        "  // show a hatched skeleton; fill the 5 cells from real closes once here.\n"
        "  try { fillVisibleChipDays(); } catch (_) {}"
    )
    assert hook_old in text, "fillVisibleRowSparks hook missing"
    assert text.count(hook_old) >= 1
    text = text.replace(hook_old, hook_new, 1)

    # Slice B: pulseSparkSvg — thick day-columns instead of thin polyline
    old_pulse = '''function pulseSparkSvg(series, w, h) {
  if (!Array.isArray(series) || series.length < 2) return "";
  const vals = series.filter((v) => v !== null && v !== undefined && isFinite(Number(v))).map(Number);
  if (vals.length < 2) return "";
  const lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
  const span = (hi - lo) || 1;
  const step = w / (vals.length - 1);
  const pts = vals.map((v, i) => (i * step).toFixed(1) + "," + (h - ((v - lo) / span) * (h - 2) - 1).toFixed(1)).join(" ");
  return '<svg class="pulse-spark" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h +
    '" aria-hidden="true" focusable="false"><polyline points="' + pts + '" fill="none" stroke="currentColor" stroke-width="1" stroke-linejoin="round"/></svg>';
}'''
    new_pulse = '''function pulseSparkSvg(series, w, h) {
  // §6.2 chart weight: thick day-columns (bar ≥ 60% of slot, 2px gaps) coloured
  // up/down by session-over-session change of %above-50DMA. Thin polyline retired
  // on this masthead spark; full Breadth instruments may still use lines.
  if (!Array.isArray(series) || series.length < 2) return "";
  const vals = series.filter((v) => v !== null && v !== undefined && isFinite(Number(v))).map(Number);
  if (vals.length < 2) return "";
  const lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
  const span = (hi - lo) || 1;
  const n = vals.length;
  const slot = w / n;
  const barW = Math.max(1, slot - 2);
  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);
  const bars = vals.map((v, i) => {
    const x = i * slot + (slot - barW) / 2;
    const top = yOf(v);
    const barH = Math.max(0.5, h - top - 1);
    const dir = i === 0 ? "flat" : (v >= vals[i - 1] ? "up" : "down");
    return '<rect class="pulse-spark-col pulse-spark-col-' + dir + '" x="' + x.toFixed(1) +
      '" y="' + top.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + barH.toFixed(1) + '"/>';
  }).join("");
  return '<svg class="pulse-spark" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h +
    '" aria-hidden="true" focusable="false">' + bars + "</svg>";
}'''
    assert old_pulse in text, "pulseSparkSvg block not found"
    text = text.replace(old_pulse, new_pulse, 1)

    # Slice C prep marker: drawer multi-clock — insert after d-reactor line block
    # Find a stable anchor near drawer header metrics
    APP.write_text(text, encoding="utf-8")
    print("app.js patched OK", APP.stat().st_size)

def patch_hero():
    text = HERO.read_text(encoding="utf-8")
    # flat cell for |r|<0.25%
    flat_css = '''
html[data-theme="signal"] .cards-map-slot .chip .chip-days > i.flat,
html[data-theme="signal"] .cards-map-slot .chip .seq > i.flat {
  background: color-mix(in srgb, var(--sig-ink) 10%, var(--sig-paper));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--sig-ink) 18%, transparent);
}
'''
    if "chip-days > i.flat" not in text:
        anchor = 'html[data-theme="signal"] .cards-map-slot .chip .chip-days > i.miss,'
        assert anchor in text
        # insert after the miss block ends
        miss_end = '''html[data-theme="signal"] .cards-map-slot .chip .seq > i.miss {
  background: repeating-linear-gradient(45deg,
    color-mix(in srgb, var(--sig-ink) 22%, transparent),
    color-mix(in srgb, var(--sig-ink) 22%, transparent) 2px,
    transparent 2px, transparent 4px);
}'''
        assert miss_end in text
        text = text.replace(miss_end, miss_end + flat_css, 1)

    # Slice B: thick day-column + shaded band CSS for plan-card mini charts
    band_css = '''
/* §6.2 thick day-columns + shaded trigger/stop bands on plan-card mini charts.
   JS (today.js sparklineSvg) already emits .p-chart-col / .p-chart-band; these
   rules were missing so the rects rendered unstyled. Thin dashed .p-chart-trigger
   / .p-chart-stop kept as no-ops for any leftover markup. */
html[data-theme="signal"] #today .p-chart-col-up { fill: var(--up); }
html[data-theme="signal"] #today .p-chart-col-down { fill: var(--down); }
html[data-theme="signal"] #today .p-chart-col-flat { fill: color-mix(in srgb, var(--sig-ink) 35%, var(--sig-paper)); }
html[data-theme="signal"] #today .p-chart-trigger-band { fill: color-mix(in srgb, var(--sig-cobalt) 12%, transparent); }
html[data-theme="signal"] #today .p-chart-stop-band { fill: color-mix(in srgb, var(--down) 12%, transparent); }
html[data-theme="signal"] #today .p-chart-trigger-edge { stroke: var(--sig-cobalt); stroke-width: 2; }
html[data-theme="signal"] #today .p-chart-stop-edge { stroke: var(--down); stroke-width: 2; }
/* masthead >50DMA pulse spark — thick day-columns */
html[data-theme="signal"] .pulse-spark-col-up { fill: var(--up); }
html[data-theme="signal"] .pulse-spark-col-down { fill: var(--down); }
html[data-theme="signal"] .pulse-spark-col-flat { fill: color-mix(in srgb, var(--sig-ink) 40%, var(--sig-paper)); }
'''
    if "p-chart-col-up" not in text:
        # replace the old dashed-only rules block
        old = '''html[data-theme="signal"] #today .p-chart-line { stroke: var(--sig-ink); }
html[data-theme="signal"] #today .p-chart-trigger { stroke: var(--sig-cobalt); stroke-width: 1.5; stroke-dasharray: 4 3; }
html[data-theme="signal"] #today .p-chart-stop { stroke: var(--down); stroke-width: 1.5; stroke-dasharray: 4 3; }'''
        assert old in text, "old p-chart dashed rules missing"
        text = text.replace(old, old + "\n" + band_css, 1)

    HERO.write_text(text, encoding="utf-8")
    print("hero.css patched OK", HERO.stat().st_size)

def patch_card_sparks():
    """Slice B: replace dashed trigger/stop on radar cr-spark with shaded bands."""
    text = CARD.read_text(encoding="utf-8")
    # Replace the dashed trigger painting block inside paintCandSpark
    old = '''    // the dashed trigger line (clamped into the window; the title says where it is)
    if (pivot !== null) {
      const y = Math.max(g.pad, Math.min(g.pad + g.plot, g.yOf(pivot)));
      if (ctx.setLineDash) ctx.setLineDash(MINI_DASH);
      ctx.strokeStyle = MINI_PIVOT_INK;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(cssW, y);
      ctx.stroke();
      if (ctx.setLineDash) ctx.setLineDash([]);
    }
    // the off-range stop: a 4px edge arrow + its `stop ↓` label
    if (stop !== null && (stop < g.lo || stop > g.hi)) {
      const atBottom = stop < g.lo;
      const y = atBottom ? cssH - 1 : 1;
      const dir = atBottom ? 1 : -1;
      ctx.fillStyle = MINI_STOP_INK;
      ctx.beginPath();
      ctx.moveTo(cssW - 3, y);
      ctx.lineTo(cssW - 11, y);
      ctx.lineTo(cssW - 7, y + dir * 4);
      ctx.closePath();
      ctx.fill();
      ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const lab = atBottom ? "stop ↓" : "stop ↑";
      const tw = mcTextW(ctx, lab) + 6;
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(0, y - (atBottom ? 12 : -12), tw, 12);
      ctx.fillStyle = MINI_STOP_INK;
      if (ctx.fillText) ctx.fillText(lab, 3, y - (atBottom ? 6 : -6));
    }'''
    new = '''    // §6.2: trigger/stop as shaded horizontal bands (blue 12% / red 12%) with a
    // 2px solid edge — never thin dashed lines in this mini context. Off-range
    // stop keeps the edge arrow so a far stop is still readable.
    if (pivot !== null) {
      const y = Math.max(g.pad, Math.min(g.pad + g.plot, g.yOf(pivot)));
      ctx.fillStyle = "rgba(31,59,255,0.12)";
      ctx.fillRect(0, y - 2, cssW, 4);
      ctx.strokeStyle = MINI_PIVOT_INK;
      ctx.lineWidth = 2;
      if (ctx.setLineDash) ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(cssW, y);
      ctx.stroke();
    }
    if (stop !== null && stop >= g.lo && stop <= g.hi) {
      const y = Math.max(g.pad, Math.min(g.pad + g.plot, g.yOf(stop)));
      ctx.fillStyle = "rgba(200,16,46,0.12)";
      ctx.fillRect(0, y - 2, cssW, 4);
      ctx.strokeStyle = MINI_STOP_INK;
      ctx.lineWidth = 2;
      if (ctx.setLineDash) ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(cssW, y);
      ctx.stroke();
    } else if (stop !== null && (stop < g.lo || stop > g.hi)) {
      const atBottom = stop < g.lo;
      const y = atBottom ? cssH - 1 : 1;
      const dir = atBottom ? 1 : -1;
      ctx.fillStyle = MINI_STOP_INK;
      ctx.beginPath();
      ctx.moveTo(cssW - 3, y);
      ctx.lineTo(cssW - 11, y);
      ctx.lineTo(cssW - 7, y + dir * 4);
      ctx.closePath();
      ctx.fill();
      ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const lab = atBottom ? "stop ↓" : "stop ↑";
      const tw = mcTextW(ctx, lab) + 6;
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(0, y - (atBottom ? 12 : -12), tw, 12);
      ctx.fillStyle = MINI_STOP_INK;
      if (ctx.fillText) ctx.fillText(lab, 3, y - (atBottom ? 6 : -6));
    }'''
    if "shaded horizontal bands" in text:
        print("card.js already has shaded bands — skip")
        return
    assert old in text, "paintCandSpark trigger/stop block not found"
    text = text.replace(old, new, 1)
    # also update canvas title text that says "dashed"
    text = text.replace(
        ' (pivot !== null ? ` · trigger ₹${mcPrice(pivot)} dashed` : "") +\n'
        '    (stop !== null ? (stopOut ? ` · stop ₹${mcPrice(stop)} sits outside this window — the edge arrow points at it` : ` · stop ₹${mcPrice(stop)} dashed`) : "");',
        ' (pivot !== null ? ` · trigger ₹${mcPrice(pivot)} band` : "") +\n'
        '    (stop !== null ? (stopOut ? ` · stop ₹${mcPrice(stop)} sits outside this window — the edge arrow points at it` : ` · stop ₹${mcPrice(stop)} band`) : "");',
        1
    )
    CARD.write_text(text, encoding="utf-8")
    print("card.js patched OK", CARD.stat().st_size)

def main():
    # backups
    for p in (APP, HERO, CARD):
        bak = p.with_suffix(p.suffix + ".bak_sliceABC_20260928")
        if not bak.exists():
            bak.write_bytes(p.read_bytes())
            print("backup", bak.name)
    patch_app()
    patch_hero()
    patch_card_sparks()
    # syntax check markers
    app = APP.read_text(encoding="utf-8")
    assert "function chipPersistCells" in app
    assert "fillVisibleChipDays" in app
    assert "pulse-spark-col" in app
    assert "getStockCandles" in app[app.find("chipPersistCells"):app.find("chipPersistCells")+800]
    print("markers OK")

if __name__ == "__main__":
    main()
