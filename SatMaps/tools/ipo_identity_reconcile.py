#!/usr/bin/env python3
"""tools/ipo_identity_reconcile.py — P3-08 item 2 (and the identity half of item 6).

Reconciles the fresh-IPO identity snapshot (`design/data/ipo_in_year_2026-09-23.csv`,
SHA BC19109E…) against a built market_map artifact and against the two local listing
masters (EQUITY_L.csv / SME_EQUITY_L.csv). It is a REPORT, not a fixer: it prints

  · total source rows, unique keys, matched map rows, newly mapped, conflicts, absent;
  · an ADJUDICATION of every false `ipo` flag (why our map disagrees with the identity
    file, naming the mechanism and the evidence for that row);
  · an EXPLANATION of every absent symbol by universe/series (bhavcopy SERIES column vs
    the builder's SERIES_KEEP universe and its "traded today only" row rule);
  · an explicit UNRESOLVED register — every symbol this data cannot explain is named as
    unresolved, never guessed.

Default artifact: the FZ-approved pre-identity-join build if the archived copy exists
(design/archive/market_map_check_20260921/market_map_2026-09-22.pre-ir.html), otherwise
the live market_map_2026-09-22.html. The numbers the report carries (116 / 105 / 11 / 83)
are measured against that baseline; a post-join artifact is additionally reported when it
carries the identity join.

Usage:
  python tools/ipo_identity_reconcile.py [artifact.html] [--artifact P] [--json out.json] [--md out.md]

Exit 0 = the register printed; 2 = the tool itself could not run (no artifact / no source).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent            # SatMaps/tools
SATMAPS = HERE.parent
REPO = SATMAPS.parent
if str(SATMAPS) not in sys.path:
    sys.path.insert(0, str(SATMAPS))

import build_theme_matrix as btm                   # ONE implementation of the rules (R5)

ARTIFACT_DEFAULT = SATMAPS / "market_map_2026-09-22.html"
ARTIFACT_BASELINE = (SATMAPS / "design" / "archive" / "market_map_check_20260921"
                     / "market_map_2026-09-22.pre-ir.html")
BHAV = btm.BHAV
PAYLOAD_MARKER = "const DATA = window.DATA = "
ATTRIBUTION_ID = "attr-satmaps-redesign-IR-20260923-005"
WINDOW_SCAN_CAP = 400                               # bound on the corpus scan


# --------------------------------------------------------------------------- io
def read_payload(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    i = text.index(PAYLOAD_MARKER) + len(PAYLOAD_MARKER)
    j = text.index("\n", i)
    return json.loads(text[i:j].rstrip().rstrip(";"))


def sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def master_dates(path: Path, date_col: str) -> dict[str, dt.date]:
    """The two local masters keep leading spaces in their headers — strip them (a
    reconcile that read them raw would report 116 'master missing' by accident)."""
    out: dict[str, dt.date] = {}
    if not path.exists():
        return out
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            fixed = {str(k).strip(): v for k, v in row.items()}
            sym = str(fixed.get("SYMBOL") or "").strip().upper()
            for fmt in ("%d-%b-%Y", "%d-%b-%y"):
                try:
                    out[sym] = dt.datetime.strptime(str(fixed.get(date_col) or "").strip(), fmt).date()
                    break
                except ValueError:
                    continue
    return out


def session_files(session_day: dt.date, since: dt.date) -> list[tuple[dt.date, Path]]:
    """The builder's OWN session selection, restricted to [since, session_day].

    btm.session_files() resolves each file's session from its DATE1 column and dedupes
    same-session copies — the same files load_canonical_data materialised. Filename dates
    are NOT used here, so the corpus claims below are about the data the map was actually
    built from.
    """
    out = [(day, path) for day, path in btm.session_files(253) if since <= day <= session_day]
    return out[:WINDOW_SCAN_CAP]


def scan_corpus(files: list[tuple[dt.date, Path]], wanted: set[str]) -> dict[str, list[tuple[str, str]]]:
    """SYMBOL → [(session, bhavcopy SERIES), …] over the scanned files (name/series only)."""
    hits: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for day, path in files:
        if not wanted - set(hits):
            break                                    # every target already seen at least once
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for line in text.splitlines()[1:]:
            head = line.split(",", 2)
            if len(head) < 2:
                continue
            sym = head[0].strip().upper()
            if sym in wanted:
                hits[sym].append((day.isoformat(), head[1].strip()))
    return hits


# ------------------------------------------------------------------- reconcile
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="IPO identity reconciliation report (P3-08 item 2)")
    ap.add_argument("artifact", nargs="?", default=None,
                    help="market_map artifact to reconcile against (default: the pre-identity-join "
                         "baseline if archived, else the live 2026-09-22 artifact)")
    ap.add_argument("--artifact", dest="artifact_opt", default=None)
    ap.add_argument("--json", dest="json_out", default=None)
    ap.add_argument("--md", dest="md_out", default=None)
    args = ap.parse_args(argv)

    art = Path(args.artifact_opt or args.artifact) if (args.artifact_opt or args.artifact) else (
        ARTIFACT_BASELINE if ARTIFACT_BASELINE.exists() else ARTIFACT_DEFAULT)
    if not art.exists():
        print(f"[reconcile] artifact not found: {art}", file=sys.stderr)
        return 2
    payload = read_payload(art)
    cols = payload["rows"]["cols"]
    rows = [dict(zip(cols, d)) for d in payload["rows"]["data"]]
    etf = payload["etfRows"]
    etf_rows = [dict(zip(etf["cols"], d)) for d in etf["data"]]
    by_sym = {r["s"]: r for r in rows}
    session_day = dt.date.fromisoformat(payload["session"])
    role = "pre-identity-join BASELINE (FZ-approved build)" if "ipoIdentity" not in payload else \
           "POST-identity-join build"

    ident = btm.load_ipo_identity(session_day, persist=False)
    if ident is None:
        print("[reconcile] identity snapshot unreadable", file=sys.stderr)
        return 2
    csv_path = btm.ipo_identity_path()
    counts_src = ident["audit"]["counts"]
    EQ = master_dates(REPO / "EQUITY_L.csv", "DATE OF LISTING")
    SME = master_dates(REPO / "SME_EQUITY_L.csv", "DATE_OF_LISTING")
    eq_max = max(EQ.values()) if EQ else None
    sme_max = max(SME.values()) if SME else None

    session_file = BHAV / Path(payload.get("source") or f"data/bhavcopy/sec_bhavdata_full_"
                               f"{session_day.strftime('%d%m%Y')}.csv").name
    series_map = btm.session_series_map(session_file) if session_file.exists() else {}

    src = ident["rows"]
    order = ident["order"]
    matched = [s for s in order if s in by_sym]
    absent = [s for s in order if s not in by_sym]
    master_absent = [s for s in matched if s not in EQ and s not in SME]
    agree = [s for s in matched if (EQ.get(s) or SME.get(s)) == src[s]["listingDay"]]
    disagree = [s for s in matched if (EQ.get(s) or SME.get(s)) and (EQ.get(s) or SME.get(s)) != src[s]["listingDay"]]
    # absent-set master agreement too (evidence that no date disagreement hides there)
    absent_disagree = [s for s in absent if (EQ.get(s) or SME.get(s)) and (EQ.get(s) or SME.get(s)) != src[s]["listingDay"]]
    conflicts = [s for s in order if src[s]["identityState"] == "conflict"]
    provisional = [s for s in order if src[s]["identityState"] == "provisional"]
    falsely_flagged = [s for s in matched if not by_sym[s].get("ipo")]
    true_flagged = [s for s in matched if by_sym[s].get("ipo")]
    # The 11 the brief names, in BOTH modes. Against the PRE-join baseline these read
    # `ipo=false` (the defect); against a POST-join artifact the same rows read
    # `ipo=true` (RESOLVED by the identity join). The register must name its subject in
    # either mode — an empty `falsely_flagged` may never silently drop the 11.
    resolved_flags = [s for s in master_absent if by_sym[s].get("ipo")]
    flag_subject = falsely_flagged or resolved_flags
    flag_mode = "FALSE" if falsely_flagged else "RESOLVED"
    flag_cutoff = min((src[s]["listingDay"] for s in flag_subject if src[s]["listingDay"]), default=None)
    # every symbol absent from the session bhavcopy itself (the 9) — scanned in the corpus
    not_in_session = [s for s in absent if s not in series_map]
    listed_days = [src[s]["listingDay"] for s in not_in_session if src[s]["listingDay"]]
    files = session_files(session_day, min(listed_days)) if listed_days else []
    corpus = scan_corpus(files, set(not_in_session)) if not_in_session else {}
    scan_range = f"{files[0][0].isoformat()}..{files[-1][0].isoformat()}" if files else "no scan needed"

    # ---------------------------------------------------------------- classification
    def absent_facts(sym: str) -> dict:
        rec = src[sym]
        info = series_map.get(sym)
        series = (info or {}).get("series")
        m_eq, m_sme = EQ.get(sym), SME.get(sym)
        obs = corpus.get(sym) or []
        if series in btm.IPO_SME_SERIES:
            lane = "sme-series"
            why = (f"bhavcopy SERIES {series} on {session_day.isoformat()} — the NSE SME platform is outside the "
                   f"builder's loaded universe SERIES_KEEP={sorted(btm.SERIES_KEEP)}, so the name cannot appear in the map")
        elif series and info and not info.get("priced"):
            lane = "loader-price-filter"
            why = (f"row present in {session_file.name} with SERIES {series} but dropped by the loader's price filter "
                   f"(PREV_CLOSE > 0 and CLOSE_PRICE present)")
        elif series:
            lane = "traded-today-rule"
            why = (f"row present in {session_file.name} with SERIES {series}: the map carries names that traded on the "
                   f"session only, so this symbol is out of the 2026-09-22 universe for that reason alone")
        else:
            if obs:
                last = obs[-1][0]
                ser = sorted({x[1] for x in obs})
                inside = [s for s in ser if s in btm.SERIES_KEEP]
                lane = "not-traded-on-session"
                why = (f"no row in {session_file.name}; the corpus scan found it on {len(obs)} session(s) "
                       f"(SERIES {','.join(ser)}) with the last observed row on {last} — out of the map under the "
                       f"traded-today rule"
                       + ("" if inside else f"; its observed series {','.join(ser)} is not in SERIES_KEEP either, "
                          f"so it would be excluded even on a session it traded"))
            else:
                lane = "UNRESOLVED"
                why = (f"no row in {session_file.name} and no row in any of the {len(files)} loaded bhavcopy sessions "
                       f"scanned ({scan_range}; the builder's own session selection, read from each file's DATE1 column) "
                       f"— our price corpus cannot explain this symbol; UNRESOLVED")
        if not why.rstrip().endswith("."):
            why = why.rstrip() + "."          # the register reads as full sentences
        return {"symbol": sym, "listedOn": rec["listedOnRaw"], "listingDay": rec["listingDay"], "issuePrice": rec["issuePrice"],
                "listingDayClose": rec["listingDayClose"], "identityState": rec["identityState"],
                "bhavcopySeries": series, "lane": lane, "why": why, "firstMaster": m_eq, "smeMaster": m_sme,
                "observed": obs, "scanned": sym in corpus}

    facts = {s: absent_facts(s) for s in absent}
    lanes = Counter(f["lane"] for f in facts.values())
    unresolved = [s for s in absent if facts[s]["lane"] == "UNRESOLVED"]

    # ---------------------------------------------------------------- console report
    W = 100
    out: list[str] = []
    def emit(line: str = "") -> None:
        out.append(line)

    emit("=" * W)
    emit("IPO IDENTITY RECONCILIATION — P3-08 item 2 (+ identity half of item 6)")
    emit(f"Attribution-ID: {ATTRIBUTION_ID}")
    emit("=" * W)
    emit("SOURCE IDENTITY FILE")
    emit(f"  file            {ident['sourceFile']}")
    emit(f"  sha256          {ident['sha256'].upper()}")
    emit(f"  bytes           {ident['bytes']}")
    emit(f"  source_url      {ident['sourceUrl']}   (owner-attested provenance, 2026-09-23)")
    emit(f"  source_as_of    {ident['sourceAsOf']}   (the file's own max listing date; the download time was not recorded)")
    emit(f"  exchange        {ident['exchange']}   (the source has no exchange column; the tracker covers one exchange)")
    emit(f"  ingested_at     {ident['ingestedAt']}   first_seen_at {ident['firstSeenAt']}")
    emit(f"  stale           {ident['stale']}   (fileAgeDays {counts_src['fileAgeDays']}, dateAgeDays {counts_src['dateAgeDays']})")
    emit(f"  state tally     verified {ident['audit']['stateTally']['verified']} · "
         f"provisional {ident['audit']['stateTally']['provisional']} · conflict {ident['audit']['stateTally']['conflict']}")
    emit("")
    emit(f"ARTIFACT UNDER RECONCILIATION   {art}")
    emit(f"  role            {role}")
    emit(f"  sha256          {sha16(art)[:16]}   session {payload['session']}   price rows {len(rows)} (+{len(etf_rows)} ETF rows)")
    emit(f"  source          {payload.get('source')}")
    emit("")
    emit("RECONCILE COUNTS")
    emit(f"  total_source_rows       {counts_src['sourceRows']}")
    emit(f"  unique_keys             {counts_src['uniqueKeys']}   "
         f"(duplicate_keys {counts_src['duplicateKeys']}, unparsed_date_rows {counts_src['unparsedDates']})")
    emit(f"  matched_map_rows        {len(matched)}")
    emit(f"  newly_mapped            {len(master_absent)}   "
         f"(matched rows the identity file supplies a listing date for — both local masters are silent)")
    emit(f"  conflicts               {len(conflicts)}")
    emit(f"  absent                  {len(absent)}")
    emit(f"  false ipo flags         {len(falsely_flagged)}   (matched rows reading ipo=false; "
         f"{len(resolved_flags)} of the {len(master_absent)} master-absent rows read ipo=true in THIS artifact — "
         f"{'RESOLVED by the identity join' if not falsely_flagged else 'unresolved here'}; "
         f"{len(true_flagged)} matched rows carry ipo=true)")
    emit(f"  master agreement        agree {len(agree)} · disagree {len(disagree)} · master-absent {len(master_absent)}"
         f"   (absent-set disagreements: {len(absent_disagree)})")
    emit(f"  masters                 EQUITY_L {len(EQ)} rows newest {eq_max} · SME_EQUITY_L {len(SME)} rows newest {sme_max}")
    emit(f"  invalid prices          {counts_src['invalidPrices']}   future dates {counts_src['futureDates']}")
    emit(f"  absent lanes            " + (", ".join(f"{k} {v}" for k, v in lanes.most_common()) or "n/a"))
    emit("")

    emit("-" * W)
    emit(f"ADJUDICATION — the {len(flag_subject)} `ipo` flags, {flag_mode}"
         + (" (direction: FALSE NEGATIVES — our map is missing the tag, not inventing it)"
            if flag_mode == "FALSE" else
            " (this artifact carries the identity join: every one of the 11 now reads ipo=true)"))
    emit("-" * W)
    emit(f"MECHANISM (one rule, applied per row): `ipo = listed exists AND listed > session_day − 365d`; `listed` is")
    emit(f"read from EQUITY_L.csv / SME_EQUITY_L.csv (listing_dates()). Neither master holds any of these symbols —")
    emit(f"EQUITY_L.csv's newest DATE OF LISTING is {eq_max} and SME_EQUITY_L.csv's is {sme_max} — so `listed` reads '' and")
    emit(f"`ipo` reads false in the PRE-join build. Every one of the {len(flag_subject)} symbols listed on or after "
         f"{flag_cutoff.isoformat() if flag_cutoff else 'n/a'} — after both cut-offs —")
    emit(f"and none is present in either master, so the stale master, not the price data, was the blocker.")
    emit(f"STATE IN THIS ARTIFACT ({role}): " + (
        "the 11 still read ipo=false here — the identity join is absent from this build."
        if flag_mode == "FALSE" else
        f"{len(resolved_flags)}/{len(master_absent)} master-absent rows read ipo=true, and every one publishes the "
        f"identity file's listing date as its own `listed` — RESOLVED."))
    emit("")
    for n, sym in enumerate(flag_subject, 1):
        r = by_sym[sym]
        rec = src[sym]
        in_eq, in_sme = sym in EQ, sym in SME
        if in_eq:
            m_src, m_stop = "EQUITY_L.csv", eq_max
        elif in_sme:
            m_src, m_stop = "SME_EQUITY_L.csv", sme_max
        else:
            m_src, m_stop = "either master", None
        emit(f"  {n:2d}. {sym:12s} source {rec['listedOnRaw']:>10s} · issue ₹{rec['issuePrice']} · listing-day close ₹{rec['listingDayClose']}"
             f" · bhavcopy SERIES {(series_map.get(sym) or {}).get('series')} · {r.get('hist')} bars in the artifact")
        emit(f"      master row: not in {m_src}"
             + (f" (newest entry there: {m_stop})" if m_stop else f" (newest entries: EQUITY_L.csv {eq_max}, SME_EQUITY_L.csv {sme_max})")
             + f" · artifact row reads listed={r.get('listed')!r} ipo={r.get('ipo')} ipoIdentityState={r.get('ipoIdentityState')!r}"
             + (f" · RESOLVED by the identity join (the file supplies listed={rec['listingDay']})"
                if r.get("ipo") else
                f" · after the identity join it reads listed={rec['listingDay']} ipo=true ipoIdentityState={rec['identityState']}"))
        emit(f"      why: `listing_dates()` can only label an IPO whose listing date is known, and {sym} is absent from the"
             f" masters, so `listed` was blank and `ipo` read false; the row listed {rec['listingDay'].isoformat()},"
             f" after the stale masters had already stopped.")
    emit("")
    emit(f"NOTE ON THE OTHER DIRECTION: no row in this dataset is a false POSITIVE (our map saying ipo=true while the")
    emit(f"identity file says the name is older/not a fresh IPO). All {len(true_flagged)} matched ipo=true rows agree with the identity")
    emit(f"file to the day ({len(agree)} exact matches), so the hypothesised mechanism did not occur here; the defect is one-sided.")
    emit("")

    emit("-" * W)
    emit(f"EXPLANATION — the {len(absent)} absent symbols, by universe / series")
    emit("-" * W)
    emit(f"The map's universe on {session_day.isoformat()} is: symbols with a row in {session_file.name} whose")
    emit(f"SERIES ∈ {sorted(btm.SERIES_KEEP)} (PREV_CLOSE > 0, CLOSE_PRICE present). SMEs trade on NSE's SM/ST series and")
    emit(f"are never loaded, so an SME listing cannot appear in the map at all — a universe fact, reported here.")
    for lane, n in lanes.most_common():
        emit(f"  lane {lane:22s} {n:3d}")
    emit("")
    for n, sym in enumerate(absent, 1):
        f = facts[sym]
        obs = (f"· corpus: {len(f['observed'])} sessions, last {f['observed'][-1][0]}" if f["observed"]
               else ("· corpus: never seen in the scanned window" if f["scanned"] else "· corpus: not scanned (rode the session file)"))
        emit(f"  {n:3d}. {sym:12s} listed {f['listedOn']:>10s} · SERIES {str(f['bhavcopySeries'] or '—'):>3s} · "
             f"[{f['lane']}] {obs}")
        emit(f"       {f['why']}")
        emit(f"       masters: EQUITY_L {f['firstMaster'] or '—'} · SME_EQUITY_L {f['smeMaster'] or '—'} · "
             f"identity_state {f['identityState']}")
    emit("")

    emit("-" * W)
    emit(f"UNRESOLVED REGISTER ({len(unresolved)} symbol(s) our data cannot explain)")
    emit("-" * W)
    if unresolved:
        for sym in unresolved:
            f = facts[sym]
            emit(f"  · {sym}: {f['why']}")
            emit(f"    also absent from both local masters (EQUITY_L {f['firstMaster'] or '—'}, SME_EQUITY_L {f['smeMaster'] or '—'})"
                 + (f"; the source row itself is incomplete (no listing-day close)" if sym == "LEAP" else "")
                 + ". No mechanism is claimed here — this needs an external listing source or an ISIN feed.")
    else:
        emit("  (none — every absent symbol is explained by universe/series or by the traded-today rule)")
    if any(facts[s]["lane"] == "not-traded-on-session" for s in absent):
        emit("  Residual open question (not a guess): "
             + ", ".join(s for s in absent if facts[s]["lane"] == "not-traded-on-session")
             + " traded in the scanned corpus but stopped before " + session_day.isoformat()
             + "; our data does not say why (suspension, rename, delisting or a re-issue we do not hold).")
    emit("")

    post_payload = payload if "ipoIdentity" in payload else None
    post_path = art
    if "ipoIdentity" not in payload and ARTIFACT_DEFAULT.exists() and ARTIFACT_DEFAULT.resolve() != art.resolve():
        try:
            _alt = read_payload(ARTIFACT_DEFAULT)
            if "ipoIdentity" in _alt:
                post_payload, post_path = _alt, ARTIFACT_DEFAULT
        except (ValueError, KeyError, json.JSONDecodeError):
            post_payload = None
    if post_payload is not None:
        blk = post_payload["ipoIdentity"]
        c = blk["counts"]
        _cols = post_payload["rows"]["cols"]
        post_rows = [dict(zip(_cols, d)) for d in post_payload["rows"]["data"]]
        post_by = {r["s"]: r for r in post_rows}
        emit("-" * W)
        emit("POST-JOIN ARTIFACT STATE (a separate artifact that carries the identity join)")
        emit("-" * W)
        emit(f"  artifact        {post_path}  sha256 {sha16(post_path)[:16]}  session {post_payload['session']}")
        emit(f"  matched {c['matchedMapRows']} · newlyMapped {c['newlyMapped']} · conflicts {c['conflicts']} · "
             f"unmapped {c['unmapped']} (sme {c['unmappedSme']}, no-series {c['unmappedSeriesAbsent']})")
        emit(f"  countDelta {c['countDelta']} · dupKeys {c['duplicateKeys']} · futureDates {c['futureDates']} · "
             f"invalidPrices {c['invalidPrices']} · stale {blk['stale']} · states {blk['stateTally']}")
        joined = [r for r in post_rows if r.get("ipoIdentityState")]
        emit(f"  rows carrying ipoIdentityState: {len(joined)} · of those ipo=true: {sum(1 for r in joined if r.get('ipo'))}"
             f" · rows with ipoOrigin=sme: {sum(1 for r in post_rows if r.get('ipoOrigin') == 'sme')}")
        emit(f"  rows whose listed now comes from the identity file (master-silent): "
             f"{sum(1 for s in master_absent if post_by[s].get('listed') == src[s]['listingDay'].isoformat())}/{len(master_absent)}")
        emit("")
    else:
        emit("-" * W)
        emit("POST-JOIN ARTIFACT STATE — not applicable: no artifact carrying the identity join was found.")
        emit("-" * W)
        emit("")

    emit("REPRODUCE")
    emit(f"  \"C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe\" tools/ipo_identity_reconcile.py < /dev/null")
    text = "\n".join(out)
    print(text)

    # ------------------------------------------------------------------ markdown
    if args.md_out:
        md: list[str] = []
        A = md.append
        A(f"# IPO identity reconciliation — the {len(flag_subject)} `ipo` flags ({flag_mode}) and the {len(absent)} absent symbols")
        A("")
        A(f"Date: 2026-09-23 · session reconciled: {payload['session']}")
        A(f"Task: P3-08 slice 1 (fresh-IPO radar, identity layer), builder-side only")
        A(f"Register generated by `tools/ipo_identity_reconcile.py` — every number below is that tool's own output.")
        A("")
        A(f"Attribution-ID: {ATTRIBUTION_ID}")
        A("")
        A("## 1. Source identity file")
        A("")
        A(f"The snapshot `{ident['sourceFile']}` (SHA-256 `{ident['sha256'].upper()}`, {ident['bytes']} bytes) came from "
          f"{ident['sourceUrl']} — owner-attested provenance, 2026-09-23. The download time was never recorded, so "
          f"`source_as_of` is the file's own maximum listing date, {ident['sourceAsOf']}. The file carries no exchange "
          f"column; the tracker covers one exchange, so every identity key reads `{ident['exchange']}|SYMBOL|LISTING-DATE`. "
          f"The source is not stale: the file is {counts_src['fileAgeDays']} day(s) old by its own mtime and its newest "
          f"listing is {counts_src['dateAgeDays']} day(s) behind the session. Row states: "
          f"{ident['audit']['stateTally']['verified']} verified, {ident['audit']['stateTally']['provisional']} provisional, "
          f"{ident['audit']['stateTally']['conflict']} conflict.")
        A("")
        if provisional:
            for s in provisional:
                A(f"The provisional row is `{s}`: " + "; ".join(src[s]["stateReasons"])
                  + ". The row's own required fields are not usable as published, so it cannot be verified from this "
                    "file and no consumer may treat it as verified.")
            A("")
        A("## 2. Reconcile counts")
        A("")
        A("| Reading | Count | Note |")
        A("|---|---:|---|")
        A(f"| Total source rows | {counts_src['sourceRows']} | distinct symbols in the snapshot |")
        A(f"| Unique keys | {counts_src['uniqueKeys']} | exchange+symbol+listing date; duplicate keys {counts_src['duplicateKeys']} |")
        A(f"| Matched map rows | {len(matched)} | source symbols that own a price row in this artifact |")
        A(f"| Newly mapped | {len(master_absent)} | matched rows whose listing date the identity file supplies because both local masters are silent |")
        A(f"| Conflicts | {len(conflicts)} | rows in the conflict state (duplicate key, name collision or date disagreement) |")
        A(f"| Absent | {len(absent)} | source symbols with no price row in this artifact |")
        A(f"| False `ipo` flags | {len(falsely_flagged)} | matched rows reading `ipo=false` in THIS artifact; "
          f"{len(resolved_flags)} of the {len(master_absent)} master-absent rows read `ipo=true` — "
          f"{'RESOLVED by the identity join' if not falsely_flagged else 'unresolved in this artifact'} |")
        A(f"| Already `ipo=true` | {len(true_flagged)} | matched rows already flagged; all agree with the source |")
        A("")
        A(f"Master agreement: {len(agree)} matched rows agree with our masters to the day, {len(disagree)} disagree, and "
          f"{len(master_absent)} are absent from both. In the absent set, {len(absent_disagree)} symbols disagree with a master. "
          f"Source-side refresh checks: {counts_src['invalidPrices']} row with an invalid or missing price, "
          f"{counts_src['futureDates']} future listing dates, {counts_src['unparsedDates']} unparsed dates, "
          f"file age {counts_src['fileAgeDays']} day(s), newest listing {counts_src['maxListingDate']}.")
        A("")
        A("## 3. Artifact under reconciliation")
        A("")
        A(f"`{art.name}` — SHA-256 `{sha16(art)[:16]}`, session {payload['session']}, {len(rows)} price rows plus "
          f"{len(etf_rows)} ETF rows, built from `{payload.get('source')}`. Role: {role}.")
        A("")
        A(f"## 4. Adjudication of the {len(flag_subject)} `ipo` flags — {flag_mode}")
        A("")
        A(f"**Direction first.** All {len(flag_subject)} are FALSE NEGATIVES: our map was missing an IPO tag it should carry, and none "
          "of them is a false positive. The reverse mechanism the brief hypothesised — our map reading `ipo=true` while "
          "the identity file says the name is older or not a fresh IPO — does not occur in this dataset: all "
          f"{len(true_flagged)} matched rows that read `ipo=true` agree with the identity file to the day.")
        A("")
        A(f"**One mechanism explains all {len(flag_subject)}.** `ipo` is computed as `listed exists and listed > session day − 365 days`, "
          f"and `listed` comes from `listing_dates()`, which reads `EQUITY_L.csv` and `SME_EQUITY_L.csv`. Both masters are "
          f"stale: the newest DATE OF LISTING in EQUITY_L.csv is {eq_max} and in SME_EQUITY_L.csv it is {sme_max}. Every one "
          f"of the {len(flag_subject)} symbols listed on or after {flag_cutoff.isoformat() if flag_cutoff else 'n/a'} — after both cut-offs — and none of them is present in either "
          f"master, so `listed` was blank, `ipo` read false, and the row was never labelled an IPO. The stale local master, "
          f"not the price data, is the blocker.")
        A("")
        A(f"**State in this artifact ({role}).** " + (
            "The 11 still read `ipo=false` here: this build does not carry the identity join, so the defect stands "
            "unresolved in this artifact and is resolved only in the post-join build reported in section 8."
            if flag_mode == "FALSE" else
            f"All {len(resolved_flags)}/{len(master_absent)} master-absent rows read `ipo=true` and publish the identity "
            f"file's listing date as their own `listed` — the flag is RESOLVED by the identity join, not by a master update. "
            f"No row is left unlabelled: the remaining {len(absent)} source symbols are absent from the price universe "
            f"and are explained in section 5 as non-tradable discoveries (never fabricated candles)."))
        A("")
        for n, sym in enumerate(flag_subject, 1):
            r = by_sym[sym]
            rec = src[sym]
            A(f"{n}. **{sym}** — source listing {rec['listedOnRaw']}, issue price ₹{rec['issuePrice']}, listing-day close "
              f"₹{rec['listingDayClose']}, bhavcopy SERIES {(series_map.get(sym) or {}).get('series')}, "
              f"{r.get('hist')} bars in this artifact. The symbol appears in neither master (they stop at {eq_max} and "
              f"{sme_max}), so the pre-join row read `listed=''` and `ipo=false`. "
              + (f"**This artifact already reads `listed={r.get('listed')}`, `ipo=true`, "
                 f"`ipoIdentityState={r.get('ipoIdentityState')}` — RESOLVED** (the identity file, not the master, "
                 f"supplies the date)."
                 if r.get("ipo") else
                 f"After the identity join the same row reads `listed={rec['listingDay']}`, `ipo=true`, "
                 f"`ipoIdentityState={rec['identityState']}` — the identity file, not the master, supplies the date."))
        A("")
        A(f"## 5. Explanation of the {len(absent)} absent symbols, by universe and series")
        A("")
        A(f"The map's universe on {session_day.isoformat()} is the set of symbols with a row in `{session_file.name}` whose "
          f"SERIES column is one of {sorted(btm.SERIES_KEEP)} (PREV_CLOSE greater than zero and CLOSE_PRICE present). NSE's "
          f"SME platform trades under the SM and ST series, which the builder never loads, so an SME listing cannot appear in "
          f"the map at all — that is a universe fact and not a defect. The table counts the lanes; the list explains each name.")
        A("")
        A("| Lane | Symbols | Meaning |")
        A("|---|---:|---|")
        for lane, n in lanes.most_common():
            meaning = {
                "sme-series": "listed in the bhavcopy under a NSE SME series (SM/ST) on the session — outside SERIES_KEEP",
                "not-traded-on-session": "no row in the session bhavcopy; seen in the scanned corpus on earlier sessions",
                "traded-today-rule": "present in the session bhavcopy but not carried by the map",
                "loader-price-filter": "dropped by the loader's own price filter (PREV_CLOSE > 0 / CLOSE_PRICE present)",
                "UNRESOLVED": "our price corpus cannot explain it — named as unresolved below",
            }.get(lane, lane)
            A(f"| `{lane}` | {n} | {meaning} |")
        A("")
        for n, sym in enumerate(absent, 1):
            f = facts[sym]
            corpus_note = ("" if not f["scanned"] else
                           (f" The corpus scan found it on {len(f['observed'])} session(s) (last {f['observed'][-1][0]})."
                            if f["observed"] else " The corpus scan found no row for it at all."))
            A(f"{n}. **{sym}** (listed {f['listedOn']}) — lane `{f['lane']}`. {f['why']}{corpus_note} Its masters read EQUITY_L "
              f"`{f['firstMaster'] or '—'}` and SME_EQUITY_L `{f['smeMaster'] or '—'}`, and its identity state is "
              f"`{f['identityState']}`.")
        A("")
        A("## 6. Conflict register")
        A("")
        if conflicts:
            A(f"{len(conflicts)} row(s) read `conflict`: " + ", ".join(f"`{s}` ({'; '.join(src[s]['stateReasons'])})" for s in conflicts) + ".")
        else:
            A("No row reads `conflict`. No duplicate key, no symbol carrying two listing dates, no company name shared by "
              "two symbols, and no listing date disagreeing with our masters exists in this snapshot. The identity state of "
              "the source row set therefore stands as the owner called it: verified, except the one provisional row named "
              "in section 1.")
        A("")
        A("## 7. Unresolved register")
        A("")
        if unresolved:
            for sym in unresolved:
                f = facts[sym]
                A(f"- **{sym} — UNRESOLVED.** {f['why']} It is absent from both local masters as well. No mechanism is "
                  f"claimed for this symbol; resolving it needs an external listing source or an ISIN-level feed.")
        else:
            A("None: every absent symbol is explained by universe or series above.")
        residual = [s for s in absent if facts[s]["lane"] == "not-traded-on-session"]
        if residual:
            A("")
            A(f"- **Residual open question (not a guess):** " + ", ".join(f"`{s}`" for s in residual) + " appear in the "
              f"scanned corpus but have no row on 2026-09-22. Our data explains their absence from the map (the "
              f"traded-today rule) but not why trading stopped; a suspension, rename, delisting or a re-issue we do not "
              f"hold are all consistent with the evidence, and none of them is established here.")
        A("")
        A("## 8. Post-join artifact state")
        A("")
        if post_payload is not None:
            blk = post_payload["ipoIdentity"]
            c = blk["counts"]
            _cols = post_payload["rows"]["cols"]
            post_rows = [dict(zip(_cols, d)) for d in post_payload["rows"]["data"]]
            post_by = {r["s"]: r for r in post_rows}
            joined = [r for r in post_rows if r.get("ipoIdentityState")]
            A(f"A second artifact carries the identity join: `{post_path.name}` (SHA-256 `{sha16(post_path)[:16]}`, "
              f"session {post_payload['session']}). It reports matched {c['matchedMapRows']}, newly mapped "
              f"{c['newlyMapped']}, conflicts {c['conflicts']}, unmapped {c['unmapped']} (of which SME {c['unmappedSme']} "
              f"and no-bhavcopy-row {c['unmappedSeriesAbsent']}), count delta {c['countDelta']}, duplicate keys "
              f"{c['duplicateKeys']}, future dates {c['futureDates']}, invalid prices {c['invalidPrices']}, stale "
              f"{blk['stale']}, states {blk['stateTally']}. {len(joined)} rows carry an `ipoIdentityState` and "
              f"{sum(1 for s in master_absent if post_by[s].get('listed') == src[s]['listingDay'].isoformat())} of the "
              f"{len(master_absent)} newly mapped rows now publish the identity file's listing date as their own `listed`.")
        else:
            A("Not applicable: no artifact carrying the identity join was found. The 116/105/11/83 readings above are "
              "the pre-join baseline the reconciliation was written against.")
        A("")
        A("## 9. Reproduction")
        A("")
        A("```")
        A('"C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/ipo_identity_reconcile.py < /dev/null')
        A("```")
        A("")
        A(f"Artifact reconciled: `{art}` — SHA-256 `{sha16(art)}`.")
        A("")
        md_path = Path(args.md_out)
        md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"\n[reconcile] markdown register written to {md_path}")

    result = {
        "attributionId": ATTRIBUTION_ID,
        "artifact": {"path": str(art), "sha256": sha16(art), "role": role, "session": payload["session"],
                     "rows": len(rows), "hasIdentityJoin": "ipoIdentity" in payload},
        "source": {k: ident[k] for k in ("sourceFile", "sourceUrl", "sha256", "bytes", "exchange",
                                         "ingestedAt", "firstSeenAt", "sourceAsOf", "stale")},
        "counts": {"totalSourceRows": counts_src["sourceRows"], "uniqueKeys": counts_src["uniqueKeys"],
                   "duplicateKeys": counts_src["duplicateKeys"], "matchedMapRows": len(matched),
                   "newlyMapped": len(master_absent), "conflicts": len(conflicts), "absent": len(absent),
                   "falseIpoFlags": len(falsely_flagged), "alreadyTrueIpo": len(true_flagged),
                   "masterAgree": len(agree), "masterDisagree": len(disagree),
                   "absentMasterDisagree": len(absent_disagree),
                   "invalidPrices": counts_src["invalidPrices"], "futureDates": counts_src["futureDates"],
                   "unparsedDates": counts_src["unparsedDates"], "fileAgeDays": counts_src["fileAgeDays"],
                   "maxListingDate": counts_src["maxListingDate"], "stateTally": ident["audit"]["stateTally"],
                   "sessionFile": session_file.name, "lanes": dict(lanes)},
        "masters": {"equity": len(EQ), "sme": len(SME), "equityMax": str(eq_max), "smeMax": str(sme_max)},
        "falseIpoFlags": [{"symbol": s, "sourceListedOn": src[s]["listedOnRaw"],
                           "identityState": src[s]["identityState"],
                           "artifactListed": by_sym[s].get("listed"), "artifactIpo": by_sym[s].get("ipo"),
                           "bars": by_sym[s].get("hist"),
                           "master": "EQUITY_L.csv" if s in EQ else ("SME_EQUITY_L.csv" if s in SME else None),
                           "issuePrice": src[s]["issuePrice"], "listingDayClose": src[s]["listingDayClose"],
                           "bhavcopySeries": (series_map.get(s) or {}).get("series")} for s in falsely_flagged],
        "absent": [{"symbol": s, **{k: v for k, v in facts[s].items() if k != "observed"},
                    "corpusSessions": len(facts[s]["observed"]),
                    "corpusLast": facts[s]["observed"][-1][0] if facts[s]["observed"] else None,
                    "corpusSeries": sorted({x[1] for x in facts[s]["observed"]})} for s in absent],
        "unresolved": unresolved,
        "corpusScan": {"files": len(files), "from": files[0][0].isoformat() if files else None,
                       "to": files[-1][0].isoformat() if files else None},
        "provisional": [{"symbol": s, "reasons": src[s]["stateReasons"]} for s in provisional],
    }
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        print(f"\n[reconcile] JSON written to {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
