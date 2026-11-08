# -*- coding: utf-8 -*-
from pathlib import Path
ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
APP = ROOT / "ui" / "js" / "app.js"
HERO = ROOT / "ui" / "css" / "hero.css"
SHELL = ROOT / "ui" / "html" / "shell.html"

# Insert paintDrawerMultiClock function + call from openDrawer
FUNC = r'''
/* ── §6.2 stock-drawer multi-clock strip (D1a) ────────────────────────────────
   Four bar ticks for c7/c21/c63/c126 — same within-row encoding as the discovery
   strip glyph. Visual only; reads existing payload fields; missing windows hatch. */
function paintDrawerMultiClock(r) {
  const hostId = "d-multi-clock";
  let host = document.getElementById(hostId);
  const chartWrap = document.getElementById("drawer-chart-wrap");
  if (!host) {
    host = document.createElement("div");
    host.id = hostId;
    host.className = "drawer-clocks";
    host.setAttribute("data-el", "drawer-multi-clock");
    if (chartWrap && chartWrap.parentNode) {
      chartWrap.parentNode.insertBefore(host, chartWrap);
    } else {
      const drawer = document.getElementById("drawer");
      if (!drawer) return null;
      drawer.insertBefore(host, drawer.firstChild);
    }
  }
  if (!r) { host.innerHTML = ""; host.hidden = true; return host; }
  const wins = [
    ["c7", r.c7], ["c21", r.c21], ["c63", r.c63], ["c126", r.c126]
  ];
  const drawn = wins.filter(([, v]) => typeof v === "number" && isFinite(v));
  if (!drawn.length) {
    host.innerHTML = '<span class="drawer-clocks-empty muted">momentum windows not carried for this symbol</span>';
    host.title = "c7/c21/c63/c126 not present on this row";
    host.hidden = false;
    return host;
  }
  const peak = Math.max.apply(null, drawn.map(([, v]) => Math.abs(v)));
  const tip = wins.map(([k, v]) => {
    if (typeof v === "number" && isFinite(v)) {
      return k + ": " + (v >= 0 ? "+" : "") + Number(v).toFixed(2) + "%";
    }
    return k + ": not carried";
  }).join(" · ");
  const bars = wins.map(([k, v]) => {
    const has = (typeof v === "number" && isFinite(v));
    const cls = "drawer-clock" + (has ? (v >= 0 ? " up" : " down") : " na");
    const h = (has && peak > 0) ? Math.max(3, Math.round(Math.abs(v) / peak * 18))
      : (has ? 3 : 8);
    const lab = '<span class="drawer-clock-lab">' + k.replace(/^c/, "") + "</span>";
    return '<span class="drawer-clock-cell" title="' + k + '">' +
      '<i class="' + cls + '" style="height:' + h + 'px" aria-hidden="true"></i>' + lab + "</span>";
  }).join("");
  host.innerHTML = '<div class="drawer-clocks-label">MOMENTUM</div><div class="drawer-clocks-bars">' + bars + "</div>";
  host.title = tip;
  host.hidden = false;
  return host;
}

'''

def patch_app():
    text = APP.read_text(encoding="utf-8")
    if "function paintDrawerMultiClock" in text:
        print("paintDrawerMultiClock already present")
    else:
        # insert before openDrawer
        marker = "function openDrawer(sym) {"
        assert marker in text
        text = text.replace(marker, FUNC + marker, 1)
    # call after header basics — after d-change className set is a good spot
    call = '  try { paintDrawerMultiClock(r); } catch (_) {}\n'
    if "paintDrawerMultiClock(r)" in text[text.find("function openDrawer"):text.find("function openDrawer")+2500]:
        print("call already in openDrawer")
    else:
        anchor = '  chgEl.className = `d-val num ${r.c >= 0 ? "up" : "down"}`;\n  document.getElementById("d-turnover").textContent'
        # careful - turnover might be later. Use chgEl.className line alone
        anchor2 = '  chgEl.className = `d-val num ${r.c >= 0 ? "up" : "down"}`;\n'
        assert anchor2 in text, "chgEl className anchor missing"
        # only first occurrence inside openDrawer — replace once after openDrawer start
        od = text.find("function openDrawer(sym)")
        assert od >= 0
        # find anchor after od
        pos = text.find(anchor2, od)
        assert pos > od
        text = text[:pos+len(anchor2)] + call + text[pos+len(anchor2):]
    APP.write_text(text, encoding="utf-8")
    print("app.js drawer clock OK", APP.stat().st_size)

def patch_hero():
    text = HERO.read_text(encoding="utf-8")
    css = '''
/* ── §6.2 stock-drawer multi-clock strip ─────────────────────────────────── */
html[data-theme="signal"] #drawer .drawer-clocks {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  padding: 6px 10px 4px;
  border-bottom: 1px solid var(--sig-ink);
  margin: 0;
}
html[data-theme="signal"] #drawer .drawer-clocks-label {
  font: 700 11px var(--font-num);
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--sig-ink);
  align-self: center;
}
html[data-theme="signal"] #drawer .drawer-clocks-bars {
  display: flex;
  align-items: flex-end;
  gap: 6px;
  height: 28px;
  border-bottom: 2px solid var(--sig-ink);
  padding-bottom: 2px;
  cursor: help;
}
html[data-theme="signal"] #drawer .drawer-clock-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 14px;
}
html[data-theme="signal"] #drawer .drawer-clock {
  display: block;
  width: 5px;
  min-height: 3px;
  background: var(--ink-3, #666);
}
html[data-theme="signal"] #drawer .drawer-clock.up { background: var(--up); }
html[data-theme="signal"] #drawer .drawer-clock.down { background: var(--down); }
html[data-theme="signal"] #drawer .drawer-clock.na {
  height: 8px !important;
  background: repeating-linear-gradient(
    45deg,
    color-mix(in srgb, var(--sig-ink) 30%, transparent),
    color-mix(in srgb, var(--sig-ink) 30%, transparent) 1px,
    transparent 1px,
    transparent 3px);
}
html[data-theme="signal"] #drawer .drawer-clock-lab {
  font: 700 11px var(--font-num);
  color: var(--sig-ink);
  opacity: .7;
}
html[data-theme="signal"] #drawer .drawer-clocks-empty {
  font: 500 11px var(--font-ui);
}
'''
    if "drawer-clocks-bars" not in text:
        text = text + "\n" + css
        HERO.write_text(text, encoding="utf-8")
        print("hero.css drawer clocks OK", HERO.stat().st_size)
    else:
        print("hero drawer clocks already present")

# Optional: add empty host in shell so first paint has a slot (JS also creates it)
def patch_shell():
    text = SHELL.read_text(encoding="utf-8")
    if 'id="d-multi-clock"' in text:
        print("shell host exists")
        return
    needle = '  <div class="drawer-chart-section" id="drawer-chart-wrap">'
    assert needle in text
    insert = '  <div id="d-multi-clock" class="drawer-clocks" data-el="drawer-multi-clock" hidden></div>\n\n'
    text = text.replace(needle, insert + needle, 1)
    SHELL.write_text(text, encoding="utf-8")
    print("shell.html host OK")

patch_app()
patch_hero()
patch_shell()
print("Slice C done")
