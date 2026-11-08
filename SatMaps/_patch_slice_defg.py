# -*- coding: utf-8 -*-
"""Patch SatMaps for §6.2 slices D/E/F (G documented as data gap).

D - MBI six health columns -> bullet charts + keep/integrate T3 20-day heat
E - Health feeds freshness timeline (stale hatched)
F - Participation waffle 10x10 for % above 20/50/200 DMA
G - Theme bump chart SKIPPED: no 1D/5D/1M/3M rank series in payload
"""
from pathlib import Path
import re

ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
TODAY = ROOT / "ui" / "js" / "today.js"
EXPLORE = ROOT / "ui" / "js" / "explore.js"
HERO = ROOT / "ui" / "css" / "hero.css"
APP_CSS = ROOT / "ui" / "css" / "app.css"
BREADTH = ROOT / "ui" / "js" / "breadth_command.js"

# ---------------------------------------------------------------------------
# D+F helpers inserted into today.js before renderT1
# ---------------------------------------------------------------------------
HELPERS = r'''
  /* ── §6.2 D: MBI bullet charts (value vs threshold band) ─────────────────
     Thresholds mirror tools/mbi.py MBI_THRESHOLDS exactly - display only, no
     re-scoring. Hover title = value + rule. Fill steps left→right on load.
     T3 ribbon below remains the 20-day calendar heat strip (do not duplicate). */
  const MBI_BULLET_DEFS = {
    r10:  { label: "R10",  name: "10-day average",      green: 75, red: 50, inclusive: false, domain: 150,
            rule: "green when ratio > 75; red when < 50 (above10/below10 × 100)" },
    r20:  { label: "R20",  name: "20-day average",      green: 75, red: 50, inclusive: false, domain: 150,
            rule: "green when ratio > 75; red when < 50 (above20/below20 × 100)" },
    r50:  { label: "R50",  name: "50-day average",      green: 85, red: 60, inclusive: true,  domain: 150,
            rule: "green when ratio ≥ 85; red when < 60 (above50/below50 × 100)" },
    r200: { label: "R200", name: "200-day average",     green: 85, red: 60, inclusive: true,  domain: 150,
            rule: "green when ratio ≥ 85; red when < 60 (above200/below200 × 100)" },
    nhnl: { label: "NHNL", name: "52-week highs vs lows", green: null, red: null, inclusive: false, domain: null,
            rule: "green when NH ≥ 2×NL; red when NL > NH; else white" },
    r45:  { label: "4.5R", name: "big up vs down days", green: 400, red: 50, inclusive: false, domain: 500, orange: true,
            rule: "orange (counts green) when ratio > 400; red when < 50; else white (up45/down45 × 100)" }
  };

  function mbiReducedMotion() {
    try {
      return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch (e) { return false; }
  }

  function paintMbiBullet(key, mbi, stepIndex) {
    const def = MBI_BULLET_DEFS[key];
    const cols = (mbi && mbi.cols) || {};
    const colours = (mbi && mbi.colours) || {};
    const reasons = (mbi && mbi.reasons) || {};
    const colour = colours[key] || "WHITE";
    const cell = el("div", "mbi-bullet hc-" + (
      (colour === "GREEN" || colour === "ORANGE") ? "up" : (colour === "RED" ? "down" : "neutral")
    ));
    cell.setAttribute("data-mbi-col", key);
    cell.setAttribute("data-el", "T1");

    const lab = el("div", "mbi-bullet-lab", def.label);
    cell.appendChild(lab);

    const track = el("div", "mbi-bullet-track");
    const w = 100; // percent track
    let value = null;
    let domainMax = def.domain || 100;
    let target = def.green;
    let tipValue = "";
    let miss = false;

    if (key === "nhnl") {
      const nh = cols.nhnlNh, nl = cols.nhnlNl;
      if (typeof nh === "number" && typeof nl === "number" && isFinite(nh) && isFinite(nl)) {
        value = nh;
        target = 2 * nl;
        domainMax = Math.max(nh, target, 10) * 1.15;
        tipValue = nh + " NH / " + nl + " NL (target 2×NL = " + target + ")";
      } else {
        miss = true;
        tipValue = "52-week NH/NL not available for this session";
      }
    } else {
      const raw = cols[key];
      if (typeof raw === "number" && isFinite(raw)) {
        value = raw;
        domainMax = Math.max(def.domain || 100, Math.ceil(Math.abs(raw) / 10) * 10, (def.green || 0) * 1.2);
        tipValue = (Math.round(raw * 100) / 100) + "";
      } else {
        miss = true;
        tipValue = "no value";
      }
    }

    const reasonBit = reasons[key] ? (" · " + reasons[key]) : "";
    cell.title = def.name + ": " + tipValue + " · " + def.rule + " · colour " + colour + reasonBit;

    if (miss) {
      track.classList.add("mbi-bullet-miss");
      track.appendChild(el("span", "mbi-bullet-miss-lab", "n/a"));
      cell.appendChild(track);
      const valEl = el("div", "mbi-bullet-val", "—");
      cell.appendChild(valEl);
      return cell;
    }

    // threshold bands as % of track (red / white / green zones) for ratio cols
    if (key !== "nhnl" && def.red != null && def.green != null) {
      const redPct = Math.min(100, (def.red / domainMax) * 100);
      const greenPct = Math.min(100, (def.green / domainMax) * 100);
      const bandRed = el("i", "mbi-band mbi-band-red");
      bandRed.style.left = "0%";
      bandRed.style.width = redPct + "%";
      const bandWhite = el("i", "mbi-band mbi-band-white");
      bandWhite.style.left = redPct + "%";
      bandWhite.style.width = Math.max(0, greenPct - redPct) + "%";
      const bandGreen = el("i", "mbi-band mbi-band-green");
      bandGreen.style.left = greenPct + "%";
      bandGreen.style.width = Math.max(0, 100 - greenPct) + "%";
      track.appendChild(bandRed);
      track.appendChild(bandWhite);
      track.appendChild(bandGreen);
    } else if (key === "nhnl" && target != null) {
      // pale target zone from 0..target, green beyond
      const tPct = Math.min(100, (target / domainMax) * 100);
      const bandLo = el("i", "mbi-band mbi-band-white");
      bandLo.style.left = "0%";
      bandLo.style.width = tPct + "%";
      const bandHi = el("i", "mbi-band mbi-band-green");
      bandHi.style.left = tPct + "%";
      bandHi.style.width = Math.max(0, 100 - tPct) + "%";
      track.appendChild(bandLo);
      track.appendChild(bandHi);
    }

    const fill = el("i", "mbi-bullet-fill");
    const fillPct = Math.max(0, Math.min(100, (Math.max(0, value) / domainMax) * 100));
    fill.style.setProperty("--mbi-fill", fillPct + "%");
    fill.setAttribute("data-step", String(stepIndex));
    if (mbiReducedMotion()) fill.classList.add("no-motion");
    track.appendChild(fill);

    if (target != null && isFinite(target)) {
      const mark = el("i", "mbi-bullet-mark");
      mark.style.left = Math.max(0, Math.min(100, (target / domainMax) * 100)) + "%";
      track.appendChild(mark);
    }

    cell.appendChild(track);
    const valStr = (key === "nhnl")
      ? (Math.round(value) + "")
      : (Math.abs(value) >= 100 ? Math.round(value) + "" : (Math.round(value * 10) / 10) + "");
    cell.appendChild(el("div", "mbi-bullet-val", valStr));
    return cell;
  }

  /* ── §6.2 F: participation waffle 10×10 ─────────────────────────────────
     Cells = rounded % from breadth.series.above{20,50,200}dma tail. Hover a
     filled cell shows "N of 100 ≈ pct% above … DMA". No invented ranks. */
  function lastSeriesPct(series) {
    if (!series || !series.length) return null;
    for (let i = series.length - 1; i >= 0; i--) {
      const v = series[i];
      if (typeof v === "number" && isFinite(v)) return v;
    }
    return null;
  }

  function paintParticipationWaffles(host) {
    const D = (typeof DATA !== "undefined") ? DATA : {};
    const series = (D.breadth && D.breadth.series) || {};
    const specs = [
      { key: "above20dma", label: "above 20 DMA", short: "20" },
      { key: "above50dma", label: "above 50 DMA", short: "50" },
      { key: "above200dma", label: "above 200 DMA", short: "200" }
    ];
    const wrap = el("div", "today-waffles");
    wrap.setAttribute("data-el", "participation-waffle");
    wrap.setAttribute("aria-label", "Participation - share of names above 20/50/200 DMA");
    let any = false;
    specs.forEach((sp, si) => {
      const pct = lastSeriesPct(series[sp.key]);
      const card = el("div", "today-waffle");
      card.setAttribute("data-waffle", sp.key);
      if (pct === null) {
        card.appendChild(el("div", "today-waffle-lab muted", sp.label + " · not in payload"));
        wrap.appendChild(card);
        return;
      }
      any = true;
      const filled = Math.max(0, Math.min(100, Math.round(pct)));
      const lab = el("div", "today-waffle-lab", sp.label + " · " + (Math.round(pct * 10) / 10) + "%");
      card.appendChild(lab);
      const grid = el("div", "today-waffle-grid");
      grid.setAttribute("role", "img");
      grid.setAttribute("aria-label", filled + " of 100 names above " + sp.short + " DMA");
      for (let i = 0; i < 100; i++) {
        const cell = el("i", i < filled ? "w-on" : "w-off");
        cell.style.setProperty("--w-delay", (si * 30 + i * 3) + "ms");
        if (mbiReducedMotion()) cell.classList.add("no-motion");
        cell.title = (i < filled)
          ? ((i + 1) + " of 100 ≈ " + filled + "% " + sp.label)
          : (filled + " of 100 filled · " + sp.label);
        grid.appendChild(cell);
      }
      card.appendChild(grid);
      wrap.appendChild(card);
    });
    if (!any) {
      wrap.appendChild(el("div", "muted", "Participation series (above20/50/200dma) not present in this build."));
    }
    host.appendChild(wrap);
  }

'''

# Replacement for the plain health blocks section inside renderT1
OLD_HEALTH = r'''    // §5.6 — the 6 health blocks (R10 R20 R50 R200 NHNL 4.5R): 2px ink-bordered
    // squares, filled with the full up/down colour + white text, neutral = paper
    // + ink text. Reads the SAME `colours` object the `why ?` table below reads,
    // so the blocks and the popover can never disagree with each other.
    const names = { r10: "10-day average", r20: "20-day average", r50: "50-day average",
      r200: "200-day average", nhnl: "52-week highs vs lows", r45: "big up vs down days" };
    const health = el("div", "today-t1-health");
    health.setAttribute("data-el", "T1");
    keys.forEach((k) => {
      const c = colours[k] || "WHITE";
      const cls = (c === "GREEN" || c === "ORANGE") ? "up" : (c === "RED" ? "down" : "neutral");
      const cell = el("div", "today-t1-health-cell hc-" + cls);
      cell.appendChild(el("span", "today-t1-health-label", k === "r45" ? "4.5R" : k.toUpperCase()));
      if (mbi.reasons && mbi.reasons[k]) cell.title = `${names[k]}: ${mbi.reasons[k]}`;
      health.appendChild(cell);
    });
    wrap.appendChild(health);'''

# The file may use special dashes - read actual bytes around the section
def find_health_block(text: str):
    # Prefer marker comments / class names that are stable
    start = text.find('const health = el("div", "today-t1-health");')
    if start < 0:
        raise SystemExit("today-t1-health block not found")
    # Walk back to the comment start "//" before names or health
    # Find the line with names =
    names_i = text.rfind("const names = { r10:", 0, start)
    comment_i = text.rfind("\n", 0, names_i if names_i >= 0 else start)
    # go back a few lines to include the §5.6 comment
    for _ in range(6):
        prev = text.rfind("\n", 0, comment_i)
        if prev < 0:
            break
        line = text[prev + 1:comment_i]
        if "health block" in line or "5.6" in line or "§5.6" in line or "\u00a7" in line or line.strip().startswith("//"):
            comment_i = prev
        else:
            # include one blank?
            if not line.strip():
                comment_i = prev
            else:
                break
    end = text.find("wrap.appendChild(health);", start)
    if end < 0:
        raise SystemExit("wrap.appendChild(health) not found")
    end = end + len("wrap.appendChild(health);")
    return comment_i + 1, end, text[comment_i + 1:end]

NEW_HEALTH = r'''    // §6.2 D — six MBI health columns as bullet charts (value vs threshold band).
    // Thresholds = tools/mbi.py MBI_THRESHOLDS. Same `colours` the why? table uses.
    // T3 ribbon below is the 20-day calendar heat strip (integrate, do not duplicate).
    const names = { r10: "10-day average", r20: "20-day average", r50: "50-day average",
      r200: "200-day average", nhnl: "52-week highs vs lows", r45: "big up vs down days" };
    const health = el("div", "today-t1-health today-t1-bullets");
    health.setAttribute("data-el", "T1");
    health.setAttribute("aria-label", "Market health bullet charts - six MBI columns");
    keys.forEach((k, ki) => {
      health.appendChild(paintMbiBullet(k, mbi, ki));
    });
    wrap.appendChild(health);'''


def patch_today():
    text = TODAY.read_text(encoding="utf-8")
    if "paintMbiBullet" in text and "today-t1-bullets" in text:
        print("today.js D already patched - skip helpers/health")
    else:
        # Insert helpers before renderT1
        anchor = "  function renderT1(host) {"
        assert anchor in text, "renderT1 anchor missing"
        if "function paintMbiBullet" not in text:
            text = text.replace(anchor, HELPERS + "\n" + anchor, 1)
            print("today.js helpers inserted")
        a, b, old = find_health_block(text)
        text = text[:a] + NEW_HEALTH + text[b:]
        print("today.js health -> bullets", len(old), "->", len(NEW_HEALTH))

    # Enhance T3 ribbon: add calendar-heat class + stepped fill attrs (keep existing)
    if 'ribbon.classList.add("today-t3-heat")' not in text:
        old_rib = 'const ribbon = el("div", "today-t3");\n    ribbon.setAttribute("data-el", "T3");'
        new_rib = (
            'const ribbon = el("div", "today-t3 today-t3-heat");\n'
            '    ribbon.setAttribute("data-el", "T3");\n'
            '    ribbon.setAttribute("aria-label", "20-day calendar heat strip - day colour");'
        )
        assert old_rib in text, "T3 ribbon anchor missing"
        text = text.replace(old_rib, new_rib, 1)
        # stepped fill on cells
        old_cell = 'const cell = el("span", "today-t3-cell t3-" + String(d.dayColour || "white").toLowerCase());'
        new_cell = (
            'const cell = el("span", "today-t3-cell t3-" + String(d.dayColour || "white").toLowerCase());\n'
            '        cell.style.setProperty("--t3-delay", (ri * 40) + "ms");\n'
            '        if (mbiReducedMotion()) cell.classList.add("no-motion");'
        )
        # need forEach index - check current forEach
        if "recent.forEach((d) =>" in text:
            text = text.replace("recent.forEach((d) =>", "recent.forEach((d, ri) =>", 1)
        assert old_cell in text, "T3 cell paint missing"
        text = text.replace(old_cell, new_cell, 1)
        print("today.js T3 heat strip stepped")

    # Mount waffles after T1 (inside renderToday), before T2
    if "paintParticipationWaffles" not in text or "paintParticipationWaffles(host)" not in text.split("function renderToday")[-1]:
        old_rt = "    renderT1(host);\n    renderT2(host);"
        new_rt = "    renderT1(host);\n    paintParticipationWaffles(host);\n    renderT2(host);"
        assert old_rt in text, "renderToday T1/T2 sequence missing"
        text = text.replace(old_rt, new_rt, 1)
        print("today.js F waffles mounted")

    TODAY.write_text(text, encoding="utf-8")
    print("today.js OK", TODAY.stat().st_size)


# ---------------------------------------------------------------------------
# E — freshness timeline in explore.js renderDataHealth
# ---------------------------------------------------------------------------
FRESHNESS_FN = r'''
  function dhSessionIndex(sessionDates, d) {
    if (!d || !sessionDates || !sessionDates.length) return -1;
    return sessionDates.indexOf(String(d));
  }

  function dhFeedAsOf(D) {
    // Only feeds with an explicit as-of / session_end / sourceAsOf in the payload.
    // Never invent ages. Build session is the right edge of every bar.
    const session = D.session || null;
    const intelMeta = (D.intel && D.intel.meta) || D.meta || {};
    const tr = D.trackRecord || {};
    const ipo = D.ipoIdentity || {};
    const feeds = [];
    feeds.push({ id: "bhav", label: "Market / breadth session", asOf: session, note: "payload.session" });
    if (intelMeta.as_of) {
      feeds.push({ id: "surv", label: "Surveillance", asOf: String(intelMeta.as_of), note: "intel.meta.as_of" });
    }
    if (tr.session_end) {
      feeds.push({ id: "track", label: "Track record", asOf: String(tr.session_end), note: "trackRecord.session_end" });
    }
    if (ipo.sourceAsOf) {
      feeds.push({ id: "ipo", label: "IPO identity", asOf: String(ipo.sourceAsOf), note: "ipoIdentity.sourceAsOf" });
    }
    if (D.generated_at) {
      // date-only for the timeline axis (session calendar); keep full stamp in note
      const g = String(D.generated_at);
      const day = g.length >= 10 ? g.slice(0, 10) : g;
      feeds.push({ id: "gen", label: "Artifact generated", asOf: day, note: "generated_at " + g });
    }
    return { session: session, feeds: feeds };
  }

  function paintFreshnessTimeline(card, D) {
    const sessionDates = Array.isArray(D.sessionDates) ? D.sessionDates.map(String) : [];
    const info = dhFeedAsOf(D);
    const session = info.session;
    if (!session || !info.feeds.length) {
      card.appendChild(el("p", "dh-desc muted", "Freshness timeline unavailable - build session or feed as-of dates missing."));
      return;
    }
    const sessionI = dhSessionIndex(sessionDates, session);
    // Window: last 15 sessions ending at build, or expand to include oldest feed as-of
    let startI = sessionI >= 0 ? Math.max(0, sessionI - 14) : 0;
    info.feeds.forEach((f) => {
      const i = dhSessionIndex(sessionDates, f.asOf);
      if (i >= 0 && i < startI) startI = i;
    });
    const endI = sessionI >= 0 ? sessionI : (sessionDates.length - 1);
    const win = (sessionDates.length && endI >= startI) ? sessionDates.slice(startI, endI + 1) : [session];
    const n = Math.max(1, win.length);

    const box = el("div", "dh-fresh");
    box.setAttribute("data-el", "feed-freshness-timeline");
    box.appendChild(el("h4", "dh-fresh-title", "Feed freshness timeline"));
    box.appendChild(el("p", "dh-fresh-cap",
      "Each bar ends at the feed's as-of on the session calendar. Build session " + session +
      " is the right edge. Hatched = sessions behind the build."));

    const axis = el("div", "dh-fresh-axis");
    axis.appendChild(el("span", null, win[0] || "—"));
    axis.appendChild(el("span", null, "build " + session));
    box.appendChild(axis);

    info.feeds.forEach((f) => {
      const row = el("div", "dh-fresh-row");
      row.setAttribute("data-feed", f.id);
      const lab = el("div", "dh-fresh-lab", f.label);
      const track = el("div", "dh-fresh-track");
      const asOfI = dhSessionIndex(win, f.asOf);
      const freshEnd = asOfI >= 0 ? asOfI + 1 : 0;
      const freshPct = (freshEnd / n) * 100;
      const stalePct = Math.max(0, 100 - freshPct);
      const fresh = el("i", "dh-fresh-bar");
      fresh.style.width = freshPct + "%";
      const stale = el("i", "dh-fresh-stale");
      stale.style.width = stalePct + "%";
      track.appendChild(fresh);
      if (stalePct > 0.5) track.appendChild(stale);
      const mark = el("i", "dh-fresh-end");
      mark.style.left = Math.min(100, freshPct) + "%";
      track.appendChild(mark);
      const gap = (sessionI >= 0 && asOfI >= 0)
        ? (sessionI - (startI + asOfI))
        : null;
      // recompute gap on full calendar when possible
      const fullAsOf = dhSessionIndex(sessionDates, f.asOf);
      const gapSessions = (sessionI >= 0 && fullAsOf >= 0) ? (sessionI - fullAsOf) : null;
      let status = "as-of " + f.asOf;
      if (gapSessions === 0) status += " · aligned";
      else if (gapSessions != null && gapSessions > 0) status += " · " + gapSessions + " session" + (gapSessions === 1 ? "" : "s") + " behind";
      else if (gapSessions != null && gapSessions < 0) status += " · " + Math.abs(gapSessions) + " ahead";
      else status += " · distance n/a";
      row.title = f.label + ": " + status + " (" + f.note + ")";
      const val = el("div", "dh-fresh-val", status);
      row.appendChild(lab);
      row.appendChild(track);
      row.appendChild(val);
      box.appendChild(row);
    });
    card.appendChild(box);
  }

'''

def patch_explore():
    text = EXPLORE.read_text(encoding="utf-8")
    if "paintFreshnessTimeline" in text:
        print("explore.js E already patched")
    else:
        # Insert helpers before renderDataHealth
        anchor = "  function renderDataHealth(host) {"
        assert anchor in text, "renderDataHealth missing"
        text = text.replace(anchor, FRESHNESS_FN + "\n" + anchor, 1)
        # Call after the main card grid is appended
        old = "    card.appendChild(grid);\n    host.appendChild(card);"
        new = "    card.appendChild(grid);\n    paintFreshnessTimeline(card, D);\n    host.appendChild(card);"
        assert old in text, "dh card append anchor missing"
        text = text.replace(old, new, 1)
        EXPLORE.write_text(text, encoding="utf-8")
        print("explore.js E OK", EXPLORE.stat().st_size)


# ---------------------------------------------------------------------------
# CSS for bullets / waffles / freshness / T3 step
# ---------------------------------------------------------------------------
CSS = r'''
/* ── §6.2 D: MBI bullet charts (replace plain health blocks) ───────────── */
html[data-theme="signal"] .today-t1-health.today-t1-bullets {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 6px;
  width: 100%;
  margin: 8px 0;
}
html[data-theme="signal"] .mbi-bullet {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding: 4px 5px 5px;
  border: 2px solid var(--sig-bone, #2a2a2a);
  background: var(--sig-paper, #f4f1ea);
  cursor: help;
}
html[data-theme="signal"] .mbi-bullet.hc-up { border-color: var(--up); }
html[data-theme="signal"] .mbi-bullet.hc-down { border-color: var(--down); }
html[data-theme="signal"] .mbi-bullet-lab {
  font: 700 11px var(--font-num, ui-monospace, monospace);
  letter-spacing: .04em;
  color: var(--sig-ink, #111);
}
html[data-theme="signal"] .mbi-bullet-track {
  position: relative;
  height: 14px;
  width: 100%;
  background: color-mix(in srgb, var(--sig-ink) 8%, var(--sig-paper));
  overflow: hidden;
}
html[data-theme="signal"] .mbi-band {
  position: absolute;
  top: 0; bottom: 0;
  display: block;
  opacity: .35;
  pointer-events: none;
}
html[data-theme="signal"] .mbi-band-red { background: var(--down); }
html[data-theme="signal"] .mbi-band-white { background: color-mix(in srgb, var(--sig-ink) 18%, transparent); }
html[data-theme="signal"] .mbi-band-green { background: var(--up); }
html[data-theme="signal"] .mbi-bullet-fill {
  position: absolute;
  left: 0; top: 3px; bottom: 3px;
  width: 0;
  background: var(--sig-ink, #111);
  display: block;
  animation: mbi-bullet-step 420ms steps(8, end) forwards;
  animation-delay: calc(var(--mbi-step, 0) * 70ms);
}
html[data-theme="signal"] .mbi-bullet-fill[data-step="0"] { --mbi-step: 0; }
html[data-theme="signal"] .mbi-bullet-fill[data-step="1"] { --mbi-step: 1; }
html[data-theme="signal"] .mbi-bullet-fill[data-step="2"] { --mbi-step: 2; }
html[data-theme="signal"] .mbi-bullet-fill[data-step="3"] { --mbi-step: 3; }
html[data-theme="signal"] .mbi-bullet-fill[data-step="4"] { --mbi-step: 4; }
html[data-theme="signal"] .mbi-bullet-fill[data-step="5"] { --mbi-step: 5; }
html[data-theme="signal"] .mbi-bullet-fill.no-motion,
html[data-theme="signal"] .mbi-bullet-fill[data-step].no-motion {
  animation: none;
  width: var(--mbi-fill, 0%);
}
@keyframes mbi-bullet-step {
  from { width: 0; }
  to { width: var(--mbi-fill, 0%); }
}
html[data-theme="signal"] .mbi-bullet-mark {
  position: absolute;
  top: -1px; bottom: -1px;
  width: 2px;
  margin-left: -1px;
  background: var(--sig-blue, #1a4f8b);
  display: block;
  z-index: 2;
}
html[data-theme="signal"] .mbi-bullet-val {
  font: 700 11px var(--font-num, ui-monospace, monospace);
  color: var(--sig-ink, #111);
  text-align: right;
}
html[data-theme="signal"] .mbi-bullet-miss {
  background: repeating-linear-gradient(45deg,
    color-mix(in srgb, var(--sig-ink) 22%, transparent),
    color-mix(in srgb, var(--sig-ink) 22%, transparent) 2px,
    transparent 2px, transparent 4px);
}
html[data-theme="signal"] .mbi-bullet-miss-lab {
  font: 700 11px var(--font-num, ui-monospace, monospace);
  color: var(--sig-ink, #111);
  opacity: .7;
  padding: 0 4px;
}

/* T3 20-day calendar heat — stepped reveal (existing ribbon, not duplicated) */
html[data-theme="signal"] .today-t3-heat .today-t3-cell {
  opacity: 0;
  animation: t3-heat-in 180ms steps(2, end) forwards;
  animation-delay: var(--t3-delay, 0ms);
}
html[data-theme="signal"] .today-t3-heat .today-t3-cell.no-motion {
  animation: none;
  opacity: 1;
}
@keyframes t3-heat-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

/* ── §6.2 F: participation waffle 10×10 ─────────────────────────────────── */
html[data-theme="signal"] .today-waffles {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin: 6px 0 12px;
  padding: 8px;
  border: 1px solid var(--sig-bone, #2a2a2a);
}
html[data-theme="signal"] .today-waffle-lab {
  font: 700 11px var(--font-num, ui-monospace, monospace);
  margin-bottom: 4px;
  color: var(--sig-ink, #111);
}
html[data-theme="signal"] .today-waffle-grid {
  display: grid;
  grid-template-columns: repeat(10, 1fr);
  gap: 2px;
  width: 100%;
  max-width: 160px;
}
html[data-theme="signal"] .today-waffle-grid > i {
  display: block;
  aspect-ratio: 1;
  min-height: 8px;
  border-radius: 0;
}
html[data-theme="signal"] .today-waffle-grid > i.w-on {
  background: var(--up);
  opacity: 0;
  animation: waffle-cell-in 120ms steps(2, end) forwards;
  animation-delay: var(--w-delay, 0ms);
}
html[data-theme="signal"] .today-waffle-grid > i.w-off {
  background: color-mix(in srgb, var(--sig-ink) 12%, var(--sig-paper));
}
html[data-theme="signal"] .today-waffle-grid > i.w-on.no-motion {
  animation: none;
  opacity: 1;
}
@keyframes waffle-cell-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

/* ── §6.2 E: feed freshness timeline ────────────────────────────────────── */
html[data-theme="signal"] .dh-fresh {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--sig-bone, #2a2a2a);
}
html[data-theme="signal"] .dh-fresh-title {
  font: 700 12px var(--font-ui, system-ui, sans-serif);
  margin: 0 0 4px;
  color: var(--sig-ink, #111);
}
html[data-theme="signal"] .dh-fresh-cap {
  font: 500 11px var(--font-ui, system-ui, sans-serif);
  margin: 0 0 8px;
  color: var(--sig-ink, #111);
  opacity: .8;
}
html[data-theme="signal"] .dh-fresh-axis {
  display: flex;
  justify-content: space-between;
  font: 700 11px var(--font-num, ui-monospace, monospace);
  margin-bottom: 6px;
  color: var(--sig-ink, #111);
}
html[data-theme="signal"] .dh-fresh-row {
  display: grid;
  grid-template-columns: minmax(110px, 150px) minmax(0, 1fr) minmax(140px, 220px);
  gap: 8px;
  align-items: center;
  margin: 4px 0;
  cursor: help;
}
html[data-theme="signal"] .dh-fresh-lab {
  font: 700 11px var(--font-ui, system-ui, sans-serif);
  color: var(--sig-ink, #111);
}
html[data-theme="signal"] .dh-fresh-track {
  position: relative;
  display: flex;
  height: 12px;
  background: color-mix(in srgb, var(--sig-ink) 8%, var(--sig-paper));
  overflow: hidden;
}
html[data-theme="signal"] .dh-fresh-bar {
  display: block;
  height: 100%;
  background: var(--sig-ink, #111);
}
html[data-theme="signal"] .dh-fresh-stale {
  display: block;
  height: 100%;
  background: repeating-linear-gradient(45deg,
    color-mix(in srgb, var(--down) 55%, transparent),
    color-mix(in srgb, var(--down) 55%, transparent) 2px,
    transparent 2px, transparent 4px);
}
html[data-theme="signal"] .dh-fresh-end {
  position: absolute;
  top: -2px; bottom: -2px;
  width: 2px;
  margin-left: -1px;
  background: var(--sig-blue, #1a4f8b);
  display: block;
}
html[data-theme="signal"] .dh-fresh-val {
  font: 500 11px var(--font-num, ui-monospace, monospace);
  color: var(--sig-ink, #111);
}
@media (max-width: 900px) {
  html[data-theme="signal"] .today-t1-health.today-t1-bullets {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  html[data-theme="signal"] .today-waffles {
    grid-template-columns: 1fr;
  }
  html[data-theme="signal"] .dh-fresh-row {
    grid-template-columns: 1fr;
  }
}
'''

def patch_css():
    hero = HERO.read_text(encoding="utf-8")
    if "mbi-bullet-fill" in hero:
        print("hero.css already has bullets")
    else:
        # Replace old plain health block styles with a comment pointing to new
        old = """/* ── §5.6 the 6 MBI health blocks (T1) ────────────────────────────────── */
.today-t1-health { display: grid; grid-template-columns: repeat(6, 1fr); gap: 4px; width: 100%; margin: 8px 0; }
.today-t1-health-cell {
  display: flex; align-items: center; justify-content: center;
  height: 40px; border: 2px solid var(--sig-bone); background: var(--sig-ink);
}
.today-t1-health-cell.hc-up { background: var(--up); border-color: var(--up); }
.today-t1-health-cell.hc-down { background: var(--down); border-color: var(--down); }
.today-t1-health-cell.hc-neutral { background: var(--sig-paper); border-color: var(--sig-bone); }
.today-t1-health-label { font: 700 11px var(--font-num); letter-spacing: .04em; color: #fff; }
.today-t1-health-cell.hc-neutral .today-t1-health-label { color: var(--sig-ink); }"""
        # Encoding may vary for the dash - find by class markers
        marker = ".today-t1-health { display: grid; grid-template-columns: repeat(6, 1fr);"
        if marker in hero and "today-t1-bullets" not in hero:
            # Find start of comment block
            idx = hero.find(marker)
            # walk back to comment
            start = hero.rfind("/*", 0, idx)
            end = hero.find(".today-t1-health-cell.hc-neutral .today-t1-health-label { color: var(--sig-ink); }")
            assert start >= 0 and end >= 0
            end = end + len(".today-t1-health-cell.hc-neutral .today-t1-health-label { color: var(--sig-ink); }")
            hero = hero[:start] + "/* plain T1 health blocks replaced by §6.2 D bullets (see below) */\n" + hero[end:]
            print("hero.css removed plain health block styles")
        hero = hero.rstrip() + "\n\n" + CSS + "\n"
        HERO.write_text(hero, encoding="utf-8")
        print("hero.css OK", HERO.stat().st_size)

    # Ensure 11px floor on app.css T3 if needed - already 13x16 cells, labels are fine
    app = APP_CSS.read_text(encoding="utf-8")
    if "today-t3-heat" not in app:
        # leave app.css alone; hero.css signal theme owns the new rules
        print("app.css unchanged (signal rules in hero.css)")
    else:
        print("app.css already aware")


def main():
    patch_today()
    patch_explore()
    patch_css()
    # markers
    t = TODAY.read_text(encoding="utf-8")
    assert "paintMbiBullet" in t
    assert "paintParticipationWaffles" in t
    assert "today-t3-heat" in t
    e = EXPLORE.read_text(encoding="utf-8")
    assert "paintFreshnessTimeline" in e
    h = HERO.read_text(encoding="utf-8")
    assert "mbi-bullet-fill" in h
    assert "today-waffle-grid" in h
    assert "dh-fresh-stale" in h
    print("ALL MARKERS OK")

if __name__ == "__main__":
    main()
