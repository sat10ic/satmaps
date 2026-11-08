"""Splice §6.2 beeswarm + mini-candle polish + RRG 11px into SatMaps sources."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
app = ROOT / "ui" / "js" / "app.js"
card = ROOT / "ui" / "js" / "card.js"
hero = ROOT / "ui" / "css" / "hero.css"
snippet = (ROOT / "tools" / "_tr_bee_snippet.js").read_text(encoding="utf-8")

# --- app.js: insert beeswarm before RENDERER END, call from renderTrackRecord ---
txt = app.read_text(encoding="utf-8")
marker_end = "// TRACK-RECORD TAB (T3) — RENDERER END"
if "paintTrackOutcomeViz" in txt and "tr-bee-dot" in txt:
    print("app.js beeswarm already present — skip insert")
else:
    if marker_end not in txt:
        raise SystemExit("RENDERER END marker missing")
    block = "\n" + snippet + "\n" + marker_end
    txt = txt.replace(marker_end, block, 1)
    print("inserted beeswarm snippet")

# Call paintTrackOutcomeViz at end of renderTrackRecord success path.
# Hook: just before the closing of renderTrackRecord — after the dayHeadEl block.
# We insert a call after TRACK_UI.key assignment path completes — specifically
# after the final `}` of the dayHeadEl block (before function end).
hook = """      }
    }
  }
}
// TRACK-RECORD TAB (T3) — RENDERER END"""
# Better: find unique spot near end of renderTrackRecord
needle = """        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
}
// TRACK-RECORD TAB (T3) — RENDERER END"""
# After our insert the marker moved; find the flags caption block end
if "paintTrackOutcomeViz(doc, meta, state, shown)" not in txt:
    call = """        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
  // §6.2 Record outcome beeswarm + calendar rail + family multiples (visual only)
  try { paintTrackOutcomeViz(doc, meta, state, shown); } catch (err) { try { console.warn("tr-bee", err); } catch (_) {} }
}
"""
    # Find the closing of renderTrackRecord: the flags block then function end
    # Look for unique string before function close
    uniq = "cap.textContent = \"FLAGS: every row on this day is"
    # Use a more reliable approach: after tbodyEl block's final braces inside renderTrackRecord
    old = """          cap.textContent = "FLAGS: every row on this day is “" + uniform + "” — column hidden.";
        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
}"""
    # Check exact chars - the curly quotes may differ
    idx = txt.find("FLAGS: every row on this day")
    if idx < 0:
        raise SystemExit("FLAGS caption not found")
    # Find the function-closing pattern after this
    close_pat = "\n}\n"
    # Walk from idx to find end of renderTrackRecord: after three closing braces of if dayHeadEl
    # Search for paint insertion point: the line `  }\n}` that closes renderTrackRecord
    # before beeswarm snippet or RENDERER END
    # Find "TRACK-RECORD TAB (T3) — RENDERER END" and walk backward to insert call before the `}` that closes renderTrackRecord
    rend = txt.find("// TRACK-RECORD TAB (T3) — RENDERER END")
    if rend < 0:
        raise SystemExit("RENDERER END gone")
    # The beeswarm snippet was inserted BEFORE RENDERER END, so renderTrackRecord's closing `}` is before the snippet.
    # Find `function renderTrackRecord` then find its matching end - easier: insert call just before snippet start marker
    bee_start = txt.find("function trBeeReducedMotion")
    if bee_start < 0:
        bee_start = txt.find("# §6.2 Record outcome beeswarm")
    if bee_start < 0:
        bee_start = txt.find("function trBeeRFromRow")
    # Walk back from bee_start to find the `}` closing renderTrackRecord
    # Actually structure is: renderTrackRecord(){ ... }\n\n SNIPPET \n RENDERER END
    # So insert call before the closing brace of renderTrackRecord
    # Find last occurrence of the flags remove block
    frag = """        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
}"""
    fi = txt.find(frag)
    if fi < 0:
        # try with different quote chars
        frag2 = txt[idx:idx+400]
        print("NEAR FLAGS:", repr(frag2[:300]))
        raise SystemExit("could not find flags close frag")
    insert_at = fi + len(frag) - 1  # position of final `}` of renderTrackRecord
    # Replace that final `}` with call + `}`
    before = txt[:insert_at]
    after = txt[insert_at:]  # starts with }
    # after should be "}\n\nfunction trBee..." or "}\n// TRACK..."
    replacement = """  // §6.2 Record outcome beeswarm + calendar rail + family multiples (visual only)
  try { paintTrackOutcomeViz(doc, meta, state, shown); } catch (err) { try { console.warn("tr-bee", err); } catch (_) {} }
}"""
    # The frag ends with `}` of function — replace that last char
    txt = before + replacement + after[1:]
    print("hooked paintTrackOutcomeViz into renderTrackRecord")
else:
    print("paintTrackOutcomeViz call already present")

# Fix RRG multiples font 10px -> 11px
if 'ctx.font = "700 10px' in txt:
    txt = txt.replace('ctx.font = "700 10px -apple-system, sans-serif";', 'ctx.font = "700 11px -apple-system, sans-serif";', 1)
    print("RRG multiples font -> 11px")
else:
    print("RRG font already 11 or different shape")

app.write_text(txt, encoding="utf-8")
print("app.js bytes", app.stat().st_size)

# --- card.js: family glyph + hover expand ---
ct = card.read_text(encoding="utf-8")
if "scFamilyGlyphHtml" not in ct:
    glyph_fn = r'''
// §6.2 Setups family glyph (visual stamp; maps planFamily/setups → EP/IPO/PB/SQ)
function scFamilyKey(r) {
  const setups = (r && Array.isArray(r.setups)) ? r.setups.map((s) => String(s || "").toUpperCase()) : [];
  const fam = String((r && (r.planFamily || r.patternName)) || "").toUpperCase();
  const blob = setups.join(" ") + " " + fam;
  if (/\bIPO\b/.test(blob) || blob.indexOf("IPO_") >= 0) return "IPO";
  if (blob.indexOf("SQUEEZE") >= 0) return "SQ";
  if (blob.indexOf("PULLBACK") >= 0 || blob.indexOf("MA_PULLBACK") >= 0 || blob.indexOf("MA_RECLAIM") >= 0 || blob.indexOf("AVWAP") >= 0 || blob.indexOf("UNDERCUT") >= 0) return "PB";
  if (blob.indexOf("EP") >= 0 || blob.indexOf("BASE_ON_BASE") >= 0 || blob.indexOf("FLAT_BASE") >= 0 || blob.indexOf("HVC") >= 0 || blob.indexOf("REACTOR") >= 0) return "EP";
  if (setups.length) return "SX";
  return null;
}
function scFamilyGlyphHtml(r) {
  const k = scFamilyKey(r);
  if (!k) return "";
  const label = (k === "PB") ? "PULLBACK" : (k === "SQ" ? "SQUEEZE" : (k === "SX" ? "SETUP" : k));
  return `<span class="sc-fam-glyph sc-fam-${k.toLowerCase()}" title="${scEsc("setup family: " + label)}" data-fam="${scEsc(k)}"${scCopyMark("sc-fam-glyph")}>${scEsc(k)}</span>`;
}
'''
    # Insert before scHeaderRow
    anchor = "function scHeaderRow(r, o) {"
    if anchor not in ct:
        raise SystemExit("scHeaderRow not found")
    ct = ct.replace(anchor, glyph_fn + "\n" + anchor, 1)
    # Add glyph into header row after symbol
    old_sym = """    `<span class="radar-card-sym sc-sym" title="${scEsc(symTitle)}"${scCopyMark(symKey)}>${scEsc(r.s)}</span>` +
    `<span class="rc-px num" title="last close"${scCopyMark("rc-px")}>${pxTxt}</span>` +"""
    new_sym = """    `<span class="radar-card-sym sc-sym" title="${scEsc(symTitle)}"${scCopyMark(symKey)}>${scEsc(r.s)}</span>` +
    scFamilyGlyphHtml(r) +
    `<span class="rc-px num" title="last close"${scCopyMark("rc-px")}>${pxTxt}</span>` +"""
    if old_sym not in ct:
        raise SystemExit("header sym splice not found")
    ct = ct.replace(old_sym, new_sym, 1)
    print("family glyph added to header")
else:
    print("family glyph already present")

# Hover expand mini-chart
if "scWireMiniExpand" not in ct:
    expand_fn = r'''
// §6.2 Setups row hover expands the mini-chart (re-paint; reduced-motion snaps).
const SC_MINI_EXPAND_H = 110;
function scWireMiniExpand(el, r) {
  if (!el || !r) return;
  const wrap = el.querySelector(".rc-candles-wrap");
  if (!wrap) return;
  if (el.dataset.miniExpandWired === "1") return;
  el.dataset.miniExpandWired = "1";
  const reduce = (() => { try { return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (_) { return false; } })();
  const paint = (h) => {
    try { paintMiniCandles(el, r, { height: h }); } catch (_) {}
  };
  el.addEventListener("mouseenter", () => {
    el.classList.add("sc-chart-exp");
    paint(SC_MINI_EXPAND_H);
  });
  el.addEventListener("mouseleave", () => {
    el.classList.remove("sc-chart-exp");
    paint(MINI_CANDLES_H);
  });
  el.addEventListener("focusin", () => {
    el.classList.add("sc-chart-exp");
    paint(SC_MINI_EXPAND_H);
  });
  el.addEventListener("focusout", () => {
    if (el.contains(document.activeElement)) return;
    el.classList.remove("sc-chart-exp");
    paint(MINI_CANDLES_H);
  });
  if (reduce) {
    // still expands, but CSS transition is killed by reduced-motion rules
  }
}
'''
    ct = ct.replace("function makeStockCardEl(row, opts) {", expand_fn + "\nfunction makeStockCardEl(row, opts) {", 1)
    # Wire after innerHTML
    old_wire = """  el.innerHTML = renderStockCard(r, o);
  try { scWireActions(el, r, o); } catch (_) { /* actions are never fatal */ }"""
    new_wire = """  el.innerHTML = renderStockCard(r, o);
  try { scWireActions(el, r, o); } catch (_) { /* actions are never fatal */ }
  try { scWireMiniExpand(el, r); } catch (_) { /* expand is never fatal */ }
  try { if (typeof paintMiniCandles === "function") paintMiniCandles(el, r); } catch (_) {}"""
    if old_wire not in ct:
        raise SystemExit("makeStockCardEl wire splice not found")
    ct = ct.replace(old_wire, new_wire, 1)
    print("hover expand wired")
else:
    print("hover expand already present")

card.write_text(ct, encoding="utf-8")
print("card.js bytes", card.stat().st_size)

# --- hero.css append ---
css_add = r'''

/* ---- §6.2 Record outcome beeswarm + Setups mini-candle polish (2026-09-28) ---- */
html[data-theme="signal"] .tr-viz {
  margin: 8px 0 12px;
  padding: 10px 12px;
  background: var(--paper, #FFFDF7);
  border: 2px solid var(--ink, #18140C);
}
html[data-theme="signal"] .tr-cal-rail {
  display: flex; flex-wrap: wrap; gap: 4px; align-items: center;
  margin: 0 0 10px; min-height: 28px;
}
html[data-theme="signal"] .tr-cal-day {
  border: 1px solid var(--ink, #18140C);
  background: #E8E2D6;
  padding: 0; cursor: pointer;
  box-sizing: border-box;
}
html[data-theme="signal"] .tr-cal-day.tr-cal-pos { background: rgba(31,122,76,0.55); }
html[data-theme="signal"] .tr-cal-day.tr-cal-neg { background: rgba(139,30,63,0.55); }
html[data-theme="signal"] .tr-cal-day.tr-cal-flat { background: #E8E2D6; }
html[data-theme="signal"] .tr-cal-day.on {
  outline: 2px solid #0B3D91; outline-offset: 1px;
  background: #0B3D91;
}
html[data-theme="signal"] .tr-bee-head {
  display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: baseline;
  margin: 0 0 6px;
}
html[data-theme="signal"] .tr-bee-title {
  font-size: 11px; font-weight: 700; letter-spacing: 0.06em;
  text-transform: uppercase; color: var(--ink, #18140C);
}
html[data-theme="signal"] .tr-bee-axis {
  font-size: 11px; color: #6B6558; font-family: var(--font-num, ui-monospace, monospace);
}
html[data-theme="signal"] .tr-bee {
  width: 100%; min-height: 168px; border: 1px solid #C9C2B4; background: #FFFDF7;
  overflow: hidden;
}
html[data-theme="signal"] .tr-bee-svg { display: block; width: 100%; height: auto; }
html[data-theme="signal"] .tr-bee-zero { stroke: #0B3D91; stroke-width: 1; stroke-dasharray: 3 3; }
html[data-theme="signal"] .tr-bee-lab {
  font-size: 11px; fill: #6B6558;
  font-family: var(--font-num, ui-monospace, monospace);
}
html[data-theme="signal"] .tr-bee-cap {
  font-size: 11px; fill: #18140C; font-weight: 700;
  font-family: var(--font-ui, system-ui, sans-serif);
}
html[data-theme="signal"] .tr-bee-dot { stroke: #18140C; stroke-width: 0.75; }
html[data-theme="signal"] .tr-bee-open {
  font-size: 11px; color: #6B6558; padding: 2px 6px;
}
html[data-theme="signal"] .tr-bee-fams {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 8px; margin-top: 10px;
}
html[data-theme="signal"] .tr-bee-fam {
  border: 1px solid #C9C2B4; background: #FFFDF7; padding: 4px;
}
html[data-theme="signal"] .tr-bee-note {
  font-size: 11px; color: #6B6558; margin: 8px 0 0; line-height: 1.35;
}

/* Setups family glyph + hover-expand mini candles */
html[data-theme="signal"] .sc-fam-glyph {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 22px; height: 16px; padding: 0 4px;
  font-size: 11px; font-weight: 700; letter-spacing: 0.04em;
  border: 1px solid #18140C; background: #FFFDF7; color: #18140C;
  margin: 0 4px 0 0; vertical-align: middle;
}
html[data-theme="signal"] .sc-fam-ep { background: #0B3D91; color: #FFFDF7; border-color: #0B3D91; }
html[data-theme="signal"] .sc-fam-ipo { background: #955300; color: #FFFDF7; border-color: #955300; }
html[data-theme="signal"] .sc-fam-pb { background: #1F7A4C; color: #FFFDF7; border-color: #1F7A4C; }
html[data-theme="signal"] .sc-fam-sq { background: #8B1E3F; color: #FFFDF7; border-color: #8B1E3F; }
html[data-theme="signal"] .sc-fam-sx { background: #FFFDF7; color: #0B3D91; border-color: #0B3D91; }

html[data-theme="signal"] .radar-card .rc-candles-cv,
html[data-theme="signal"] .sc-card .rc-candles-cv {
  transition: height 160ms steps(4);
}
html[data-theme="signal"] .radar-card.sc-chart-exp .rc-candles-wrap,
html[data-theme="signal"] .sc-card.sc-chart-exp .rc-candles-wrap {
  border-color: #0B3D91;
}
@media (prefers-reduced-motion: reduce) {
  html[data-theme="signal"] .radar-card .rc-candles-cv,
  html[data-theme="signal"] .sc-card .rc-candles-cv,
  html[data-theme="signal"] .tr-bee-dot {
    transition: none !important;
  }
}

/* RRG multiples toggle — ensure visible newsprint control */
html[data-theme="signal"] #cb-rrg-multiples { accent-color: #0B3D91; }
html[data-theme="signal"] label.st-label-cb { font-size: 11px; color: #18140C; }
html[data-theme="signal"] .rrg-multiples { background: #FFFDF7; }
html[data-theme="signal"] .rrg-mini {
  border: 2px solid #18140C; background: #FFFDF7; padding: 4px;
}
html[data-theme="signal"] .rrg-mini-cap {
  font-size: 11px; color: #18140C; font-weight: 700; margin-top: 4px;
}
'''

ht = hero.read_text(encoding="utf-8")
if "tr-bee-dot" in ht and "sc-fam-glyph" in ht:
    print("hero.css already has beeswarm/fam styles")
else:
    hero.write_text(ht.rstrip() + "\n" + css_add, encoding="utf-8")
    print("hero.css appended", hero.stat().st_size)

print("DONE")
