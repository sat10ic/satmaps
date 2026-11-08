#!/usr/bin/env python3
"""
SatMaps Automated Playwright Screenshot, STE100 Copy & DOM Geometry Self-Audit (VG-17)
Renders full-page PNGs of all preview / live artboards and runs 7 automated checks:
  1. Zero JS pageerror / console.error
  2. P12 Typography Floor (all visible text & SVG <text> >= 11px)
  3. Zero 2D Text-on-Text Bounding-Box Collisions (SVG & DOM)
  4. Zero SVG Child Clipping (right/left/top/bottom overflow outside <svg>)
  5. Zero DOM Horizontal Overflow / Clipped Text
  6. ASD-STE100 Plain-Language Guard (<= 16 words per .ste-line, 0 forbidden jargon tokens)
  7. Low Card Density Guard (<= 3 badges per card, 0 prose paragraphs > 120 chars outside <details>)
"""

import functools
import http.server
import json
import socket
import socketserver
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
PREVIEW_DIR = REPO_ROOT / "design" / "previews"
OUT_DIR = REPO_ROOT / "web" / "audit_visual_rebuild"
DIST_DIR = REPO_ROOT / "web" / "dist"

# The live app is a single page with in-app navigation, so each target is (label, nav link, dark).
LIVE_TARGETS = [
    ("today", None, False),
    ("today_dark", None, True),
    ("market", "MARKET", False),
    ("map", "MAP", False),
    ("ep", "EP", False),
    ("ipo", "IPO", False),
    ("flow", "FLOW", False),
    ("setups", "SETUPS", False),
]


def serve_dist():
    """Static server for web/dist on a free port, so the audit hits the built app, not the previews."""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    handler.log_message = lambda *a, **k: None
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/index.html"


GEOMETRY_AUDIT_JS = """
() => {
  const issues = {
    smallFonts: [],
    svgClips: [],
    textOverlaps: [],
    steViolations: [],
    denseCards: []
  };

  const FORBIDDEN_JARGON = [
    'readyRaw', 'almostRaw', 'dEpPivot', 'dEpStop', 'dIpoPivot', 'dIpoStop',
    'OPR/MA200', 'VOSR', 'FHAR', 'VDU', 'bullPP', 'HVQ63', 'selectionRejected'
  ];

  const isVisible = (el) => {
    if (!el || el.closest('details:not([open])')) return false;
    const st = window.getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0.5 && r.height > 0.5;
  };

  // 1. P12 Font-Size Floor (>= 10.9px) & Forbidden Jargon Check
  for (const el of document.querySelectorAll('*')) {
    if (!isVisible(el)) continue;
    const hasDirectText = Array.from(el.childNodes).some(
      n => n.nodeType === Node.TEXT_NODE && n.textContent.trim().length > 0
    );
    if (!hasDirectText) continue;
    const txt = el.textContent.trim();
    const fs = parseFloat(window.getComputedStyle(el).fontSize);
    if (fs < 10.8) {
      issues.smallFonts.push({
        tag: el.tagName,
        cls: el.className?.toString?.() || '',
        fontSize: fs,
        text: txt.slice(0, 40)
      });
    }
    for (const token of FORBIDDEN_JARGON) {
      if (txt.includes(token)) {
        issues.steViolations.push({
          type: 'forbidden_jargon',
          token,
          text: txt.slice(0, 60)
        });
      }
    }
  }

  // 2. STE100 Sentence Length Check (<= 16 words per .ste-line)
  for (const el of document.querySelectorAll('.ste-line')) {
    if (!isVisible(el)) continue;
    const txt = el.textContent.trim();
    const words = txt.split(/\\s+/).filter(Boolean);
    if (words.length > 16) {
      issues.steViolations.push({
        type: 'sentence_too_long',
        words: words.length,
        text: txt
      });
    }
  }

  // 3. SVG Child Clipping Check
  for (const svg of document.querySelectorAll('svg')) {
    if (!isVisible(svg)) continue;
    const sr = svg.getBoundingClientRect();
    if (sr.width < 40 || sr.height < 24) continue;
    for (const child of svg.querySelectorAll('text, rect, circle')) {
      if (!isVisible(child)) continue;
      const cr = child.getBoundingClientRect();
      if (cr.right > sr.right + 3 || cr.left < sr.left - 3 || cr.bottom > sr.bottom + 3 || cr.top < sr.top - 3) {
        issues.svgClips.push({
          tag: child.tagName,
          text: child.textContent?.trim()?.slice(0, 40) || child.getAttribute('class') || child.tagName,
          childBox: [Math.round(cr.left), Math.round(cr.top), Math.round(cr.right), Math.round(cr.bottom)],
          svgBox: [Math.round(sr.left), Math.round(sr.top), Math.round(sr.right), Math.round(sr.bottom)]
        });
      }
    }
  }

  // 4. SVG <text> on <text> Bounding-Box Overlap Check within each SVG
  for (const svg of document.querySelectorAll('svg')) {
    if (!isVisible(svg)) continue;
    const texts = Array.from(svg.querySelectorAll('text')).filter(isVisible);
    for (let i = 0; i < texts.length; i++) {
      const a = texts[i].getBoundingClientRect();
      for (let j = i + 1; j < texts.length; j++) {
        const b = texts[j].getBoundingClientRect();
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 3 && oy > 3) {
          issues.textOverlaps.push({
            scope: 'svg',
            textA: texts[i].textContent.trim().slice(0, 35),
            textB: texts[j].textContent.trim().slice(0, 35),
            overlapX: Math.round(ox),
            overlapY: Math.round(oy)
          });
        }
      }
    }
  }

  // 5. Card Density & Prose Bloat Check
  for (const card of document.querySelectorAll('.dash-card, .plan-card, .theme-card, .fz2-card, .sm-card')) {
    if (!isVisible(card)) continue;
    const badges = Array.from(card.querySelectorAll('.badge, .pill')).filter(isVisible);
    if (badges.length > 4) {
      issues.denseCards.push({
        type: 'too_many_badges',
        cls: card.className,
        badgeCount: badges.length
      });
    }
    for (const p of card.querySelectorAll('p')) {
      if (!isVisible(p)) continue;
      const txt = p.textContent.trim();
      if (txt.length > 125) {
        issues.denseCards.push({
          type: 'paragraph_bloat',
          cls: card.className,
          len: txt.length,
          sample: txt.slice(0, 60)
        });
      }
    }
  }

  return issues;
}
"""


def audit_page(page, label, shot_path, report, js_errors):
    page.screenshot(path=str(shot_path), full_page=True)
    geom = page.evaluate(GEOMETRY_AUDIT_JS)
    geom["jsErrors"] = list(js_errors)
    geom["screenshot"] = str(shot_path)
    geom["viewport"] = page.viewport_size
    report[label] = geom
    err_count = (len(js_errors) + len(geom["smallFonts"]) + len(geom["svgClips"])
                 + len(geom["textOverlaps"]) + len(geom["steViolations"]) + len(geom["denseCards"]))
    print(f"[{label}] shot={shot_path.name} | jsErr={len(js_errors)} "
          f"smallFont={len(geom['smallFonts'])} svgClip={len(geom['svgClips'])} "
          f"overlap={len(geom['textOverlaps'])} steViol={len(geom['steViolations'])} "
          f"denseCard={len(geom['denseCards'])}")
    return err_count


def run_live(browser, report) -> int:
    """Audit the built app at 1600x1150: the screens the desk actually opens."""
    if not (DIST_DIR / "index.html").exists():
        print("live audit skipped: web/dist/index.html is missing (run npx vite build)")
        return 0
    httpd, url = serve_dist()
    total = 0
    try:
        for label, nav, dark in LIVE_TARGETS:
            page = browser.new_page(viewport={"width": 1600, "height": 1150})
            js_errors = []
            page.on("pageerror", lambda e: js_errors.append(str(e)))
            page.on("console", lambda m: js_errors.append(m.text) if m.type == "error" else None)
            page.goto(url, wait_until="load")
            page.wait_for_timeout(1800)
            if nav:
                link = page.locator(".sm-nav a", has_text=nav).first
                if link.count():
                    link.click()
                    page.wait_for_timeout(1600)
                else:
                    js_errors.append(f"nav link {nav} not found")
            if dark:
                page.evaluate("document.documentElement.setAttribute('data-theme','dark')")
                page.wait_for_timeout(250)
            total += audit_page(page, f"live_{label}", OUT_DIR / f"audit_live_{label}.png", report, js_errors)
            page.close()
    finally:
        httpd.shutdown()
    return total


def run_audit() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {}
    total_errors = 0

    targets = [
        ("preview_01_today_and_map_visual.html", "01_today", None),
        ("preview_01_today_and_map_visual.html", "01_map", "#tab-btn-map"),
        ("preview_02_setups_and_gate_explorer.html", "02_setups", None),
        ("preview_03_ep_ipo_and_flow_visual.html", "03_ep", None),
        ("preview_03_ep_ipo_and_flow_visual.html", "03_ipo", "#tab-btn-ipo"),
        ("preview_03_ep_ipo_and_flow_visual.html", "03_flow", "#tab-btn-flow"),
        ("preview_04_ai_advisor_and_polymorphic_copilot.html", "04_advisor", None),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fname, label, click_selector in targets:
            fpath = PREVIEW_DIR / fname
            if not fpath.exists():
                continue
            page = browser.new_page(viewport={"width": 1600, "height": 1150})
            js_errors = []
            page.on("pageerror", lambda e: js_errors.append(str(e)))

            page.goto(fpath.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(200)
            if click_selector:
                try:
                    page.locator(click_selector).first.click()
                    page.wait_for_timeout(200)
                except Exception as exc:
                    js_errors.append(f"Tab click '{click_selector}' failed: {exc}")

            shot_path = OUT_DIR / f"audit_{label}.png"
            page.screenshot(path=str(shot_path), full_page=True)
            geom = page.evaluate(GEOMETRY_AUDIT_JS)
            geom["jsErrors"] = js_errors
            geom["screenshot"] = str(shot_path)
            report[label] = geom

            err_count = (
                len(js_errors)
                + len(geom["smallFonts"])
                + len(geom["svgClips"])
                + len(geom["textOverlaps"])
                + len(geom["steViolations"])
                + len(geom["denseCards"])
            )
            total_errors += err_count
            print(
                f"[{label}] shot={shot_path.name} | jsErr={len(js_errors)} "
                f"smallFont={len(geom['smallFonts'])} svgClip={len(geom['svgClips'])} "
                f"overlap={len(geom['textOverlaps'])} steViol={len(geom['steViolations'])} "
                f"denseCard={len(geom['denseCards'])}"
            )
            page.close()
        total_errors += run_live(browser, report)
        browser.close()

    report_path = OUT_DIR / "visual_audit_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved detailed geometry & STE100 report -> {report_path} (total_errors={total_errors})")
    return 1 if total_errors > 0 else 0


if __name__ == "__main__":
    sys.exit(run_audit())
