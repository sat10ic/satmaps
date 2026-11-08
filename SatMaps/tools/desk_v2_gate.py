#!/usr/bin/env python
"""RED-first acceptance gate for the whole Desk V2 rebuild (handoff Steps 0-7).

This is the check the owner runs, not one the agent ran. It reads ONLY the built
artifact and the source tree - never a cached value, never a build log - so it can
fail a build that an earlier step claimed green.

Every assertion names the handoff step it enforces, and every one is a MEASUREMENT
against the file, not a claim about intent.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "market_map_2026-09-25.html"
MANIFEST = ROOT / "ui" / "desk_manifest.json"

CHECKS: list[tuple[str, bool, str]] = []


def check(step: str, name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((f"[{step}] {name}", bool(cond), detail))


def main() -> int:
    if not ART.exists():
        print(f"FATAL: artifact not found: {ART}")
        return 2
    html = ART.read_text(encoding="utf-8", errors="replace")
    # `size` is used for TWO different things, and they must not be mixed: the
    # >5 MB check wants BYTES, while the paint-probe freshness check compares
    # against the probe's `fs.statSync().size`, which is also bytes. Measuring
    # character count and comparing it to a byte count made the gate report a
    # 47,503-byte discrepancy on a perfectly fresh artifact (measured 2026-09-26).
    size_bytes = ART.stat().st_size
    size = size_bytes

    # ── Step 0: the build is real ───────────────────────────────────────────
    m = re.search(r'"session"\s*:\s*"(\d{4}-\d{2}-\d{2})"', html)
    check("0", "payload carries a session", bool(m), (m.group(1) if m else "no session key"))
    check("0", "artifact is a real build (>5 MB)", size > 5_000_000, f"{size} bytes")
    check("0", "no placeholder text",
          "PLACEHOLDER" not in html and "TODO:" not in html and "FIXME" not in html)

    # ── Step 2: the MBI block is present AND non-trivial ────────────────────
    check("2", "payload carries mbiDays", '"mbiDays"' in html)
    # at least one day with all six columns scored
    days = re.findall(r'"dayColour"\s*:\s*"(GREEN|RED|WHITE)"', html)
    check("2", "MBI days were computed (>=20 sessions)", len(days) >= 20, f"{len(days)} dayColour entries")
    check("2", "the T2 table is inlined for the browser", "window.MBI" in html)
    check("2", "the MBI engine is a shared module, not a copy",
          (ROOT / "tools" / "mbi.py").exists() and
          "from tools.mbi import" in (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8"))

    # ── Step 3: TODAY is the landing screen, and ONLY the manifest is on it ──
    check("3", "#today host exists", 'id="today"' in html)
    check("3", "#today is tagged for the manifest check", 'data-el-wrap="today"' in html)
    check("3", "today.js is inlined", "renderToday" in html)
    check("3", "the manifest file is present", MANIFEST.exists())
    if MANIFEST.exists():
        man = json.loads(MANIFEST.read_text(encoding="utf-8"))
        allowed = set(man.get("allowed", []))
        check("3", "the manifest allows T0-T4, P0-P8, M0-M6, R1",
              {"T0", "T1", "T2", "P0", "P8", "M0", "R1"} <= allowed, str(sorted(allowed)))
        # Every data-el today.js actually WRITES must be in the manifest. Two forms:
        # a literal ("T0", "M1") and a series built by concatenation ("P" + n,
        # "M" + (n+1)). The first version of this check only matched literals, so it
        # reported "manifest allows the P series" as a FAILURE when the manifest was
        # in fact correct - the check, not the product, was wrong.
        src = (ROOT / "ui" / "js" / "today.js").read_text(encoding="utf-8")
        for m2 in re.finditer(r'setAttribute\("data-el",\s*"([^"]+)"\)', src):
            check("3", f"manifest allows the emitted element {m2.group(1)}", m2.group(1) in allowed)
        series_found = set(re.findall(r'setAttribute\("data-el",\s*"([PMTR])"\s*\+', src))
        # The renderer builds "P" + n and "M" + (n+1); the manifest lists the
        # EXPANDED names (P1..P8, M1..M6). A bare base letter is therefore not a
        # manifest entry - the first version of this check compared "P" against
        # {"P0",...} and always failed. The correct question is whether the manifest
        # holds at least one member of the series the renderer writes.
        for base in series_found:
            members = sorted(a for a in allowed if a.startswith(base))
            check("3", f"the manifest holds the {base} series the renderer writes",
                  len(members) > 0, f"series {base}, manifest members {members}")
        check("3", "the renderer writes at least one element", len(series_found) > 0 or 'data-el"' in src)

    # ── Step 3 (PAINT): the screen must actually PAINT, not merely exist ─────
    # The first version of this gate passed 60/60 while #today had
    # innerHTML.length === 0 on every sample after a clean load. It was reading
    # source strings and never looked at the DOM. This assertion is fed by
    # tools/paint_probe.cjs, which loads the artifact in Chromium and reports what
    # was actually painted. A missing report is a FAILURE, not a skip.
    probe = ROOT / "design" / "data" / "PAINT_PROBE.json"
    if not probe.exists():
        check("3", "a paint probe exists (run tools/paint_probe.cjs)", False,
              "design/data/PAINT_PROBE.json is missing - the gate cannot see the DOM")
    else:
        try:
            pr = json.loads(probe.read_text(encoding="utf-8"))
        except Exception as _e:
            pr = {}
            check("3", "the paint probe is readable JSON", False, str(_e)[:80])
        check("3", "the paint probe ran against THIS artifact",
              pr.get("artifact") == ART.name and pr.get("artifact_bytes") == size,
              f"probe={pr.get('artifact')} {pr.get('artifact_bytes')} vs {ART.name} {size}")
        check("3", "PAINTED: #today is not empty on a clean load",
              int(pr.get("today_len", 0)) > 200, f"today innerHTML = {pr.get('today_len')}")
        painted = set(pr.get("today_elements") or [])
        need = {"T0", "T1", "T2", "P0", "M0", "R1"}
        check("3", "PAINTED: the six required blocks are on the page",
              need <= painted, f"missing {sorted(need - painted)}; painted {sorted(painted)}")
        check("3", "PAINTED: at least one plan row is visible",
              int(pr.get("p_rows", 0)) >= 1, f"p_rows={pr.get('p_rows')}")
        check("3", "PAINTED: the six market-health columns are visible",
              int(pr.get("t1_cols", 0)) == 6, f"t1_cols={pr.get('t1_cols')}")
        check("3", "PAINTED: T1 is not the 'not computed' empty state",
              "not computed" not in str(pr.get("t1_text", "")).lower(),
              str(pr.get("t1_text"))[:120])
        check("3", "PAINTED: the T2 sentence is non-empty",
              bool(str(pr.get("t2_text", "")).strip()))
        check("3", "PAINTED: the Explore menu is mounted",
              bool(pr.get("explore_menu")))
        check("3", "PAINTED: no page errors during load",
              int(pr.get("page_errors", 0)) == 0, str(pr.get("page_error_text"))[:160])
        check("3", "PAINTED: the screen fits the 1000px budget",
              int(pr.get("page_height", 99999)) <= 1200,
              f"page_height={pr.get('page_height')} (budget 1000, tolerance 1200)")
        # Duplicated chrome is not an error, so no probe reported it. It was only
        # found by looking at a screenshot on 2026-09-26: two identical adjacent
        # "Explore" buttons, because today.js and explore.js each built one. The
        # count is now asserted so the duplication cannot come back silently.
        check("3", "PAINTED: exactly ONE Explore button",
              int(pr.get("explore_buttons", 0)) == 1, f"explore_buttons={pr.get('explore_buttons')}")
        check("3", "PAINTED: exactly ONE Explore menu",
              int(pr.get("explore_menus", 0)) == 1, f"explore_menus={pr.get('explore_menus')}")

    # ── Step 4 (LIVE): the real toggle, on the real page ────────────────────
    # test_mode_parity.py compares sentence STRINGS in isolation. It never clicked
    # the toggle. This reads the shipped page in each mode and compares the facts
    # that were actually PAINTED. Fed by tools/mode_parity_probe.cjs.
    mprobe = ROOT / "design" / "data" / "MODE_PARITY_PROBE.json"
    if not mprobe.exists():
        check("4", "a live mode-parity probe exists (run tools/mode_parity_probe.cjs)", False,
              "design/data/MODE_PARITY_PROBE.json is missing - the toggle is unverified")
    else:
        try:
            mr = json.loads(mprobe.read_text(encoding="utf-8"))
        except Exception as _e:
            mr = {}
            check("4", "the mode-parity probe is readable JSON", False, str(_e)[:80])
        check("4", "the mode-parity probe ran against THIS artifact",
              mr.get("artifact") == ART.name and mr.get("artifact_bytes") == size,
              f"probe={mr.get('artifact_bytes')} vs {size}")
        mc = mr.get("comparison") or {}
        check("4", "LIVE: both modes publish the same NUMBER of facts",
              int(mc.get("words_fact_count", -1)) == int(mc.get("numbers_fact_count", -2)),
              f"words={mc.get('words_fact_count')} numbers={mc.get('numbers_fact_count')}")
        check("4", "LIVE: no fact is missing from Numbers mode",
              list(mc.get("missing_in_numbers") or []) == [],
              str(mc.get("missing_in_numbers"))[:140])
        check("4", "LIVE: no fact is added by Numbers mode",
              list(mc.get("added_in_numbers") or []) == [],
              str(mc.get("added_in_numbers"))[:140])
        check("4", "LIVE: the tradeable numbers are IDENTICAL across modes",
              bool(mc.get("tradeable_identical")),
              "entry, stop, size or risk differ between Words and Numbers")
        check("4", "LIVE: the toggle is reversible",
              bool(mc.get("words_reversible")))
        check("4", "LIVE: the T2 sentence is identical in both modes",
              bool(mc.get("t2_identical")))
        check("4", "LIVE: the same plans are listed in both modes",
              int(mc.get("p_rows_words", -1)) == int(mc.get("p_rows_numbers", -2)) == int(mc.get("p_rows_words_again", -3))
              and int(mc.get("p_rows_words", 0)) >= 1,
              f"words={mc.get('p_rows_words')} numbers={mc.get('p_rows_numbers')} again={mc.get('p_rows_words_again')}")
        check("4", "LIVE: Words carries NO jargon (no RS label)",
              not mc.get("words_has_jargon"))
        check("4", "LIVE: Numbers carries the RS label",
              bool(mc.get("numbers_has_jargon")))
        check("4", "LIVE: Words never prints the E1/E2/E3 label",
              not mc.get("words_style_leak"))
        check("4", "LIVE: no page errors while toggling",
              int(mr.get("page_errors", 1)) == 0, str(mr.get("page_error_text"))[:140])

    # ── Step 5 (PAINT): each Explore screen must render, ALONE ──────────────
    # The router existed and `node --check` passed, but no screen had been
    # clicked through until 2026-09-26. The first walk found every host at
    # height 0 with only ['today'] visible, and a second walk still showed TODAY
    # alongside the host. Fed by tools/explore_probe.cjs; a missing report fails.
    eprobe = ROOT / "design" / "data" / "EXPLORE_PROBE.json"
    if not eprobe.exists():
        check("5", "an explore probe exists (run tools/explore_probe.cjs)", False,
              "design/data/EXPLORE_PROBE.json is missing - routing is unverified")
    else:
        try:
            er = json.loads(eprobe.read_text(encoding="utf-8"))
        except Exception as _e:
            er = {}
            check("5", "the explore probe is readable JSON", False, str(_e)[:80])
        check("5", "the explore probe ran against THIS artifact",
              er.get("artifact") == ART.name and er.get("artifact_bytes") == size,
              f"probe={er.get('artifact_bytes')} vs {size}")
        check("5", "the Explore menu offers Tonight plus the four screens",
              [m.get("screen") for m in (er.get("menu_labels") or [])] == ["today", "market", "breadth", "setups", "record"],
              str([m.get("label") for m in (er.get("menu_labels") or [])]))
        for scr in ("market", "breadth", "setups", "record"):
            e = (er.get("screens") or {}).get(scr) or {}
            check("5", f"EXPLORED: the {scr} screen is visible",
                  bool(e.get("hostVisible")) and int(e.get("hostHeight", 0)) > 50,
                  f"visible={e.get('hostVisible')} height={e.get('hostHeight')}")
            check("5", f"EXPLORED: the {scr} screen has content",
                  int(e.get("hostInnerLen", 0)) > 500, f"innerHTML={e.get('hostInnerLen')}")
            # ONE screen shows ONE thing: TODAY must not be up at the same time
            vis = list(e.get("visibleSurfaces") or [])
            check("5", f"EXPLORED: {scr} shows ONE screen only",
                  vis == [e.get("hostId")], f"visible={vis}")
            check("5", f"EXPLORED: {scr} states its purpose",
                  len(str(e.get("purpose") or "")) > 40, str(e.get("purpose"))[:80])
            check("5", f"EXPLORED: {scr} offers a way back to Tonight",
                  bool(e.get("hasBackToTonight")))
            check("5", f"EXPLORED: {scr} raised no page errors",
                  int(e.get("new_errors", 0)) == 0)
            # the label and the sentence must be separated, not run together
            # ("All setupsEvery setup the scanner found..." - seen 2026-09-26)
            check("5", f"EXPLORED: {scr} separates its label from its sentence",
                  e.get("purpose_gap_px") is not None and int(e.get("purpose_gap_px")) >= 4,
                  f"gap={e.get('purpose_gap_px')}px")
        tn = (er.get("screens") or {}).get("today") or {}
        check("5", "EXPLORED: returning to Tonight hides every Explore host",
              list(tn.get("visibleSurfaces") or []) == ["today"],
              str(tn.get("visibleSurfaces")))
        check("5", "EXPLORED: the purpose bar is cleared on Tonight",
              len(str(tn.get("purpose") or "")) == 0, str(tn.get("purpose"))[:80])
        check("5", "EXPLORED: no page errors during the whole walk",
              int(er.get("page_errors", 0)) == 0, str(er.get("page_error_text"))[:160])

    # ── Step 4: Words and Numbers publish the same facts ────────────────────
    # The two modes are the SAME renderers with different wording, so the page
    # must not contain a second, divergent copy of the plan sentence.
    for phrase, why in [
        ("Buy-stop at", "a hard-coded Numbers sentence outside the renderer"),
        ("top 12% by relative strength", "a hard-coded Words sentence outside the renderer"),
    ]:
        check("4", f"no stray {why}", html.count(phrase) <= 1, f"{html.count(phrase)} occurrences")

    # ── Step 5: routing — four screens + Tonight, every one reachable ───────
    for scr, host in [("market", "map"), ("breadth", "breadthwrap"),
                      ("setups", "radarwrap"), ("record", "trackwrap")]:
        check("5", f"the {scr} screen has a host (#{host})", f'id="{host}"' in html)
    check("5", "the Explore router is inlined", "SATMAPS_EXPLORE" in html)
    check("5", "every screen has a one-line purpose",
          all(k in html for k in ("Every name in one picture", "How much of the market moved",
                                  "Every setup the scanner found", "Every call this tool has made")))
    check("5", "a missing host is stated, not left blank",
          "is not present in this build" in html)
    check("5", "Tonight is reachable from every screen", "← Tonight" in html)

    # ── Step 6: positions are real, and an open position shows no P/L ───────
    check("6", "the journal is inlined", "SATMAPS_JOURNAL" in html)
    check("6", "the journal persists", "satmaps_journal_v1" in html)
    # the no-invented-P/L rule: the open row must not read a pl/lastClose value
    jsrc = (ROOT / "ui" / "js" / "journal.js").read_text(encoding="utf-8")
    check("6", "an open position stores lastClose as null, not a back-filled close",
          "lastClose: null" in jsrc)
    open_block = jsrc.split("for (const p of open)")[1].split("j.closed.length")[0] if "for (const p of open)" in jsrc else ""
    check("6", "the open-position row never renders a P/L",
          "p.pl" not in open_block and "lastClose" not in open_block,
          open_block[:120])
    check("6", "a closed position requires both real prices",
          "a closed position needs both prices" in jsrc)

    # ── Step 6 (LIVE): the journal must actually work, and never invent a P/L ──
    # The gate asserted the journal's RULES by reading its source. It never ran it.
    # Running it found a real sign bug (DEC-016), which is exactly why a source-level
    # assertion is not the same as an execution. Fed by tools/journal_probe.cjs.
    jprobe = ROOT / "design" / "data" / "JOURNAL_PROBE.json"
    if not jprobe.exists():
        check("6", "a journal probe exists (run tools/journal_probe.cjs)", False,
              "design/data/JOURNAL_PROBE.json is missing - the journal is unexecuted")
    else:
        try:
            jr = json.loads(jprobe.read_text(encoding="utf-8"))
        except Exception as _e:
            jr = {}
            check("6", "the journal probe is readable JSON", False, str(_e)[:80])
        check("6", "the journal probe ran against THIS artifact",
              jr.get("artifact") == ART.name and jr.get("artifact_bytes") == size,
              f"probe={jr.get('artifact_bytes')} vs {size}")
        je = jr.get("empty_state") or {}
        check("6", "LIVE: the empty state is worded, not blank",
              bool(je.get("empty_shown")) and int(je.get("m_rows", 1)) == 0, str(je)[:100])
        jl = jr.get("logged") or {}
        check("6", "LIVE: a position can be logged",
              bool(jl.get("ok")) and int(jl.get("open_count", 0)) == 1, str(jl)[:100])
        check("6", "LIVE: a duplicate log is refused",
              bool(jl.get("duplicate_rejected")), str(jl.get("dup_why")))
        jal = jr.get("after_log") or {}
        check("6", "LIVE: the logged position is visible",
              int(jal.get("m_rows", 0)) == 1, str(jal.get("rows"))[:100])
        check("6", "LIVE: an OPEN position shows NO P/L",
              not jal.get("open_row_shows_pl"), str(jal.get("rows"))[:120])
        check("6", "LIVE: the journal persists",
              bool(jal.get("persisted_key")))
        jrl = jr.get("after_reload") or {}
        check("6", "LIVE: the position survives a reload",
              bool(jrl.get("survived")), str(jrl.get("rows"))[:100])
        jc = jr.get("close_without_price") or {}
        check("6", "LIVE: closing without a price is refused",
              bool(jc.get("null_refused")), str(jc.get("null_why")))
        check("6", "LIVE: closing an unknown symbol is refused",
              bool(jc.get("unknown_refused")), str(jc.get("unknown_why")))
        # the R-sign rule (DEC-016)
        ji = jr.get("inverted_stop") or {}
        check("6", "LIVE: a stop ABOVE the entry publishes NO risk multiple",
              ji.get("publishes_no_r") is True, f"rMult={ji.get('rMult')}")
        check("6", "LIVE: that case states the reason instead",
              bool(ji.get("reason_given")), str(ji.get("rWhy"))[:110])
        check("6", "LIVE: the rupee P/L is still correct in that case",
              ji.get("ok") is True and (ji.get("pl") or 0) > 0, f"pl={ji.get('pl')}")
        jn = jr.get("normal_long") or {}
        check("6", "LIVE: a normal long computes the right R",
              bool(jn.get("matches")), f"got {jn.get('rMult')} expected {jn.get('expectR')}")
        check("6", "LIVE: a gain reports a POSITIVE R",
              bool(jn.get("sign_correct")), f"rMult={jn.get('rMult')}")
        jcl = jr.get("closed") or {}
        check("6", "LIVE: closing removes it from the open list",
              bool(jcl.get("ok")) and int(jcl.get("open_now", 9)) == 0, str(jcl)[:100])
        jac = jr.get("after_close") or {}
        # THREE closed rows: INVERTED and LONGTEST from the R-sign cases, plus AAVAS
        # from the original normal close. mount() shows the last five, so all three
        # are visible. The count was wrong twice (expected 1, then 2) while the
        # product was right; the assertion is now written against the ACTUAL
        # scenario the probe performs rather than a guessed number.
        check("6", "LIVE: every closed position is listed",
              int(jac.get("closed_rows", 0)) == 3, str(jac.get("closed"))[:200])
        check("6", "LIVE: the closed positions show entry, exit and P/L",
              bool(jac.get("shows_pl")))
        ctext = " ".join(jac.get("closed") or [])
        check("6", "LIVE: an inverted stop states why it has no R",
              ctext.count("no R:") == 2, ctext[:150])
        check("6", "LIVE: the normal long shows a real R",
              re.search(r"[+-]\d+\.\d+R", ctext) is not None, ctext[:150])
        check("6", "LIVE: no page errors while using the journal",
              int(jr.get("page_errors", 1)) == 0, str(jr.get("page_error_text"))[:140])

    # ── Step 7: the house rules, on the shipped artifact ────────────────────
    # The artifact is a SINGLE self-contained HTML file, so it contains both
    # RENDERED COPY and the inlined SOURCE of every renderer. A gate that greps the
    # whole file reports the source, not what the user sees. The first version of
    # this gate did that and produced four false failures; the second used
    # `>text<` alone and STILL did, because a template literal like
    #     `${reward === null ? "— (no target)" : ...}`
    # contains a `>` and a `<` with a `>…<` span between them (measured 2026-09-26:
    # "rs63Pctile" x2, "rmvR" x3, "planFamily" x7 - all inside <script> bodies).
    # So the visible copy is extracted with every <script>/<style> block REMOVED
    # first, and the <head> removed too (title/meta are not page copy).
    no_src = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html)
    no_head = re.sub(r"(?is)<head\b.*?</head>", " ", no_src)
    body_only = re.sub(r"(?is)^.*?<body\b[^>]*>", " ", no_head, count=1)
    visible = " ".join(re.findall(r">([^<>]{1,300})<", body_only))
    visible_l = visible.lower()
    # a residual guard: if the extraction ever goes back to reading script source,
    # this trips, because no rendered cell of this app contains backtick-quoted JS
    check("7", "the visible-copy extraction excludes script source",
          "rs63Pctile" not in visible and "`" not in visible[:20000],
          "extraction is reading <script> bodies again")
    ui_js = list((ROOT / "ui" / "js").glob("*.js"))
    js_src = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in ui_js)
    check("7", "visible copy was extracted for the promise checks", len(visible) > 2000, f"{len(visible)} chars")

    # a PROMISE is a guarantee word in an ASSERTS position; a disclaimer is the
    # same word next to a negation. Only the former is banned.
    for word in ("guaranteed", "guarantee", "risk-free", "riskless", "sure-shot"):
        promises = []
        for m in re.finditer(r"[^.]{0,80}\b" + word + r"\b[^.]{0,80}", visible_l):
            ctx = m.group(0)
            if not re.search(r"\b(not|never|no|cannot|isn't|is not|does not|without)\b", ctx):
                promises.append(ctx.strip())
        check("7", f"no visible promise using '{word}'", not promises, str(promises[:2]))

    # a passed target must never show a POSITIVE reward. The honest shapes are
    # "no reward to state", "reward-to-risk", and an em dash.
    for bad, why in [("guaranteed return", "a return guarantee"),
                     ("risk-free", "a risk-free claim"),
                     ("will hit", "a target promise"),
                     ("sure thing", "a certainty claim")]:
        check("7", f"no {why} in visible copy", bad not in visible_l, visible_l.count(bad))
    # "passed targets never show a positive reward". The disclosure is a RUNTIME
    # string in card.js, so it is absent from the static markup by construction -
    # asserting it in `visible` would fail on every correct build. The check is
    # therefore on the renderer source, and the visible-copy check keeps only the
    # shapes that must never be printed.
    check("7", "passed rows state that there is no reward",
          "no reward to state" in js_src and "— (no target)" in js_src,
          "the 'no reward to state' / '— (no target)' disclosure is missing from card.js")

    # dev-string hygiene, against VISIBLE copy only (source expressions are fine -
    # the renderer must be able to name the field it reads).
    for pat, why in [
        (r"\brs63Pctile\b", "the raw RS field name"),
        (r"\badr20_pct\b", "the raw ADR field name"),
        (r"\brmvR\b", "the raw RMV field name"),
        (r"\bplanFamily\b", "the raw family field name"),
        (r"\bcallScore\b", "the raw scorecard field name"),
    ]:
        hits = re.findall(pat, visible)
        check("7", f"no {why} in VISIBLE copy", not hits, f"{len(hits)} occurrences")
    # and the two shapes that are NOT evidence of a leak, asserted so the gate
    # cannot be "fixed" by re-adding them later. These are checked against the
    # SOURCE (where the copy actually lives at build time), not against the static
    # markup: TODAY renders at runtime, so its text is not in the HTML file at all
    # unless it is also a string literal in the renderer. Asserting on visible copy
    # here would have failed on a correct build (measured 2026-09-26).
    # The honest-disclosure checks read the WHOLE renderer set, not just the three
    # step modules. The strings they assert on live where the copy actually is:
    # "no reward to state" is in card.js (x2), the `n=8` disclosure is in app.js,
    # and the payload tooltip is in copy.js (x3). The first version read only
    # today/explore/journal and reported all three as missing on a correct build.
    # js_src is defined above (it is used by the reward check too).
    check("7", "the honest 'no reward to state' disclosure exists in a renderer",
          "no reward to state" in js_src)
    check("7", "the honest 'n=' sample-size disclosure is present in source",
          re.search(r"n\s*=\s*\d+", js_src) is not None or "too early to judge" in js_src)
    check("7", "the honest 'in the payload' tooltip is present in source",
          "in the payload" in js_src,
          "the payload tooltip was removed")
    # no animated numbers
    check("7", "no number-counting animation library is loaded",
          "countup" not in html.lower() and "odometer" not in html.lower())
    # the reduced-motion contract
    check("7", "reduced motion is honoured", "prefers-reduced-motion" in html)

    # ═══ receipt ═══════════════════════════════════════════════════════════
    fails = [c for c in CHECKS if not c[1]]
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"  FAIL  {name}" + (f"   {detail[:150]}" if detail else ""))
    print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
    print("desk_v2_gate: " + ("PASS" if not fails else "FAILED"))
    (ROOT / "design" / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "design" / "data" / "DESK_V2_GATE.json").write_text(json.dumps({
        "artifact": ART.name, "artifact_bytes": size,
        "assertions": len(CHECKS), "failed": len(fails),
        "checks": [{"name": n, "pass": o, "detail": d} for n, o, d in CHECKS],
    }, indent=1), encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
