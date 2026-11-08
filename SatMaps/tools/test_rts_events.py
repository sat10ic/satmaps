# tools/test_rts_events.py - fixtures + acceptance for tools/build_rts_events.py (EVENT BOARD E1).
#
# Attribution-ID: attr-satmaps-rts-events-e1-20260920-169
# Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_rts_events.py
# RED  : ImportError - tools/build_rts_events.py absent (written first, TDD).
# GREEN: all checks pass; the emitted payload is byte-reproducible.
#
# Plain script, no pytest (repo convention). Exit 1 on any FAILED.
# Everything asserted here is a FACT read from the stores, never a score.
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

import build_rts_events as be  # noqa: E402  <- RED: module does not exist yet

P = 0
F = 0


def ok(cond, msg):
    global P, F
    print((' [PASS] ' if cond else ' [FAIL] ') + msg)
    P += bool(cond)
    F += (not cond)


KG = Path(r"C:/Users/satta/Downloads/koreanguy")
DS = KG / "data/reference/chartsmaze_evidence"

# ------------------------------------------------------------------ build ---
out = be.build()
cohort = out["cohort"]
unavail = out["unavailable"]


def na_index():
    idx = {}
    for e in unavail:
        idx.setdefault((e["symbol"], e["field"]), []).append(e["reason"])
    return idx


NA = na_index()

# ------------------------------------------------------- module identity -----
ok(be.ATTR == "attr-satmaps-rts-events-e1-20260920-169", "attribution id is the E1 id (%s)" % be.ATTR)
ok(out["asof"] == "2026-09-18", "asof is 2026-09-18 (%s)" % out["asof"])
ok(len(cohort) == 32, "cohort has 32 symbols (%d)" % len(cohort))
ok(out["clientNames"] and all(set(("client", "count", "buy", "sell")) <= set(c) for c in out["clientNames"]),
   "clientNames rows carry {client,count,buy,sell} (%d clients)" % len(out["clientNames"]))

# ------------------------------------------------------------- deals family --
deals_map, deal_counts = be.load_deals()
n_bulk = sum(len(v) for v in deals_map.values())
import pandas as pd  # noqa: E402

raw_bulk = len(pd.read_parquet(DS / "dataset=bulk-deals" / "evidence.parquet"))
raw_block = len(pd.read_parquet(DS / "dataset=block-deals" / "evidence.parquet"))
ok(deal_counts.get("bulk") == 3783 == raw_bulk, "bulk-deals parsed == 3,783 == parquet count (%s/%s)" % (deal_counts.get("bulk"), raw_bulk))
ok(deal_counts.get("block") == 169 == raw_block, "block-deals parsed == 169 == parquet count (%s/%s)" % (deal_counts.get("block"), raw_block))
ok(n_bulk == raw_bulk + raw_block == 3952, "deals map sums to both stores (%d rows over %d symbols)" % (n_bulk, len(deals_map)))

# value_cr math on one real cohort row (recomputed from the parquet, not the payload)
coh_deals = [(s, d) for s in sorted(cohort) for d in cohort[s]["deals"]]
ok(len(coh_deals) == 182, "cohort deal rows == 182 (%d)" % len(coh_deals))
sym0, d0 = coh_deals[0]
raw = pd.read_parquet(DS / ("dataset=" + ("bulk-deals" if d0["kind"] == "BULK_DEAL" else "block-deals")) / "evidence.parquet")
cands = [json.loads(r.payload_json) for r in raw.itertuples()
         if r.symbol == sym0 and r.event_date == d0["date"]
         and json.loads(r.payload_json)["client"] == d0["client"]
         and json.loads(r.payload_json)["side"] == d0["side"]]


def _val(p):
    return round(float(str(p["quantity_raw"]).replace(",", "")) * float(str(p["price_raw"]).replace(",", "")) / 1e7, 4)


match = [p for p in cands if _val(p) == d0["value_cr"]]
ok(bool(match), "value_cr == round(qty*price/1e7, 4) recomputed from the raw parquet row (%s %s %s %s -> %s)"
   % (sym0, d0["date"], d0["client"][:18], d0["side"], d0["value_cr"]))
ok(any(int(str(p["quantity_raw"]).replace(",", "")) == d0["qty"]
       and float(str(p["price_raw"]).replace(",", "")) == d0["price"] for p in match),
   "qty/price parsed from the comma-grouped raws (%s @ %s)" % (d0["qty"], d0["price"]))

# client_class: exact-match allowlist only, default unknown
ok(be.CLIENT_CLASSES == {}, "CLIENT_CLASSES allowlist starts EMPTY (0 curated entries)")
ok(all(d["client_class"] == "unknown" for _, d in coh_deals), "every emitted deal defaults client_class 'unknown' (0 allowlist hits)")
be.CLIENT_CLASSES["MANSI SHARE AND STOCK BROKING PRIVATE LIMITED"] = "BROKER"
ok(be.classify_client("MANSI SHARE AND STOCK BROKING PRIVATE LIMITED") == "BROKER", "exact match hits the allowlist")
ok(be.classify_client("MANSI SHARE AND STOCK BROKING") == "unknown", "substring/prefix does NOT match (no fuzzy matching)")
ok(be.classify_client("mansi share and stock broking private limited") == "unknown", "case-folded variant does NOT match (exact match only)")
be.CLIENT_CLASSES.clear()

# deals5d = last 5 distinct deal-feed sessions (2026-08-28..2026-09-03)
ok(out["deals_window"] == "2026-06-29..2026-09-03", "short deals window labelled (%s)" % out["deals_window"])
ok(out["deals5d_window"] == "2026-08-28..2026-09-03", "deals5d window labelled (%s)" % out["deals5d_window"])
t = cohort["TBZ"]["deals5d"]
ok(t["n"] == 32 and t["buy_cr"] > 0 and t["sell_cr"] > 0 and abs(t["net_cr"] - round(t["buy_cr"] - t["sell_cr"], 4)) < 1e-9,
   "deals5d aggregates per side + net on a real name (%s)" % t)
d5 = [d for d in cohort["TBZ"]["deals"] if d["date"] >= "2026-08-28"]
ok(len(d5) == t["n"], "deals5d n equals the count of that symbol's deals in the last-5 window (%d)" % t["n"])
ok(all("2026-06-29" <= d["date"] <= "2026-09-03" for _, d in coh_deals), "every emitted deal date sits inside the labelled window")
ok(all(d["available_at"] <= out["asof"] for _, d in coh_deals), "PIT: every emitted deal was available at asof")

# ------------------------------------------------------------ EP join -------
# Brief said BAFNAPH reacting_session '2026-08-11' (During). The FEED ROW says timing='After'
# (design/data/ep_earnings.jsonl, verified 2026-09-20) and SETTINGS_TIERS §C rolls post-close
# filings forward: the reacting session is the NEXT store session, 2026-08-12 -- which is also
# the board doc's own example chip ('AVWAP · EP Q1FY27 (08-12)'). Asserted against the data.
baf = cohort["BAFNAPH"]["ep"]
ok(baf is not None, "BAFNAPH carries an EP block")
ok(baf["filing_day"] == "2026-08-11" and baf["timing"] == "After", "BAFNAPH filing_day 2026-08-11, timing 'After' (feed row)")
ok(baf["reacting_session"] == "2026-08-12" and baf["reacting_basis"] == "next_session",
   "BAFNAPH reacting_session == 2026-08-12 (After -> next store session) (%s/%s)" % (baf["reacting_session"], baf["reacting_basis"]))
ok(cohort["BAFNAPH"]["avwapAnchor"]["kind"] == "EP" and cohort["BAFNAPH"]["avwapAnchor"]["date"] == "2026-08-12",
   "BAFNAPH anchor kind EP on the reacting session (%s)" % cohort["BAFNAPH"]["avwapAnchor"])
ok(baf["ed_status"] == "BROKE" and baf["ed_low"] == 273.75, "BAFNAPH ED headline BROKE at ed_low 273.75 (%s)" % baf["ed_status"])

mor = cohort["MOREPENLAB"]["ep"]
ok(mor is not None and mor["reacting_session"] == "2026-08-04" and mor["reacting_basis"] == "filing_day",
   "MOREPENLAB reacting_session == 2026-08-04 (During -> filing_day) (%s)" % (mor and mor["reacting_session"]))
ok(cohort["MOREPENLAB"]["avwapAnchor"]["kind"] == "EP", "MOREPENLAB anchor kind EP (%s)" % cohort["MOREPENLAB"]["avwapAnchor"]["kind"])
ok(mor["ed_status"] == "HELD" and mor["ed_low_broken"] is False, "MOREPENLAB ED headline HELD (%s)" % mor["ed_status"])
ok(mor["day0_pct"] is not None, "MOREPENLAB day-0 reaction read from the store (day0_pct %s)" % mor["day0_pct"])
ok(mor["post_earnings_gap_pct"] is None and ("MOREPENLAB", "ep.post_earnings_gap_pct") in NA,
   "During-market gap field is null WITH a reason (%s)" % (NA.get(("MOREPENLAB", "ep.post_earnings_gap_pct")) or [])[:1])

# a no-filing cohort symbol falls to the 40D cycle low
ok(cohort["SHARDUL"]["ep"] is None, "SHARDUL has no EP block (no filing in the feed)")
ok(("SHARDUL", "ep") in NA, "SHARDUL ep null carries a reason")
sh = cohort["SHARDUL"]["avwapAnchor"]
ok(sh["kind"] == "CYCLE40_LOW" and sh["date"] == "2026-08-07" and sh["pre_window"] is False,
   "SHARDUL anchor kind CYCLE40_LOW at the last-40-session low (%s)" % sh)
ok(sh["label"].startswith("40D Low"), "SHARDUL anchor label names the cycle low (%s)" % sh["label"])
al = cohort["ALMONDZ"]["avwapAnchor"]
ok(al["kind"] == "CYCLE40_LOW" and al["pre_window"] is True, "ALMONDZ 40D low sits before the pane start -> pre_window true (%s)" % al)
# EP filing that the store cannot cover: coverage guard, never a silent drop
ok(cohort["SETL"]["ep"]["filing_day"] == "2026-08-06" and cohort["SETL"]["ep"]["reacting_session"] is None,
   "SETL EP filing_day is in the feed but absent from the store dates -> reacting_session null")
ok(("SETL", "avwapAnchor.ep") in NA, "SETL EP anchor ineligibility carries a reason (%s)" % (NA.get(("SETL", "avwapAnchor.ep")) or [""])[0][:80])

# -------------------------------------------------------- golden list -------
ok(len(out["golden"]) == 11 and "ALUFLUOR" in out["golden"], "golden list == 11 names incl ALUFLUOR (%d)" % len(out["golden"]))
pay = be.read_v1_payload(be.V1_PAYLOAD)
g_recompute = sorted([r["s"] for r in pay.values() if r.get("ipo") and r.get("epCatalyst")])
ok(sorted(out["golden"]) == g_recompute, "golden list equals an independent ipo && epCatalyst pass over the payload")
ok(out["golden_def"].find("ipo && epCatalyst") >= 0, "golden_def states the definition (%s)" % out["golden_def"])
ok(all(cohort[s]["golden"] is False for s in cohort), "no cohort name is golden under the payload definition (0/32)")

# ------------------------------------------------- detectorHits addendum ----
bh = cohort["BAFNAPH"]["detectorHits"]
ok(bh["list"] == sorted(set(pay["BAFNAPH"]["setups"])) and bh["n"] == len(bh["list"]) == 4,
   "detectorHits = deduped sorted payload setups for the symbol (%s)" % bh)
ok(cohort["3IINFOLTD"]["detectorHits"]["n"] == 0 and cohort["3IINFOLTD"]["detectorHits"]["list"] == [],
   "a symbol with no detectors reports n=0 and an empty list (never invented)")
freq = out["detectorFrequency"]
uni = {}
for r in pay.values():
    for s in r.get("setups") or []:
        uni[s] = uni.get(s, 0) + 1
ok(freq == dict(sorted(uni.items(), key=lambda kv: (-kv[1], kv[0]))), "detectorFrequency == independent count over the 2,575-name universe (%d families)" % len(freq))
ok(out["universe"] == 2575, "universe size recorded (2575)")

# --------------------------------------------------------- feed staleness ---
ann = sorted(p.name.split("=", 1)[1] for p in (KG / "data/reference/announcements").iterdir() if p.is_dir() and p.name.startswith("date="))
fa = out["feedAge"]
ok(fa["announcements_last"] == ann[-1] == "2026-09-16", "feedAge.announcements_last == max announcements partition (%s)" % fa["announcements_last"])
ok(fa["days_old"] == 2 and fa["asof"] == out["asof"], "feedAge.days_old == 2 vs asof 2026-09-18 (%s)" % fa["days_old"])
ok(fa["partitions"] == len(ann), "feedAge.partitions == partition count (%s)" % fa["partitions"])

# --------------------------------------------------------- AVWAP series -----
from build_theme_matrix import load_canonical_data  # noqa: E402

all_dates, series = load_canonical_data(253)
b = series["BAFNAPH"]
bd = [str(x) for x in b["dates"]]
pts = cohort["BAFNAPH"]["avwap"]
ok([p["date"] for p in pts] == bd[-33:], "avwap points cover the symbol's last 33 store sessions (%d)" % len(pts))
anchor_date = cohort["BAFNAPH"]["avwapAnchor"]["date"]
ok(all(p["v"] is None for p in pts if p["date"] < anchor_date) and all(p["v"] is not None for p in pts if p["date"] >= anchor_date),
   "avwap is null exactly before the anchor and defined from it onward")
# independent recomputation of the formula for one date
ai = bd.index(anchor_date)
li = bd.index(pts[-1]["date"])
cv = 0.0
ct = 0.0
for i in range(ai, li + 1):
    tp = (b["highs"][i] + b["lows"][i] + b["closes"][i]) / 3.0
    vol = float(b["volumes"][i] or 0)
    cv += vol
    ct += tp * vol
ok(pts[-1]["v"] == round(ct / cv, 2), "AVWAP recomputed independently for BAFNAPH %s (%s == %s)" % (pts[-1]["date"], pts[-1]["v"], round(ct / cv, 2)))
ok(all(isinstance(p["v"], (int, float)) and abs(p["v"] - round(p["v"], 2)) < 1e-9 for p in pts if p["v"] is not None), "avwap values are rounded to 2dp")
# short-history name keeps its whole window (never padded)
ok(len(cohort["VELJAN"]["avwap"]) == min(33, len(series["VELJAN"]["dates"])), "short-history name emits its available sessions only (%d)" % len(cohort["VELJAN"]["avwap"]))
for s in cohort:
    if cohort[s]["avwapAnchor"]["kind"] == "EP":
        assert cohort[s]["avwapAnchor"]["date"] == cohort[s]["ep"]["reacting_session"], s
ok(True, "every EP anchor date equals the emitted reacting_session (32-name pass)")

# ------------------------------------------------------- listing / IPO ------
ok(cohort["VELJAN"]["listing"]["is_ipo"] is True and cohort["VELJAN"]["listing"]["listed"] == "2026-04-20",
   "VELJAN listing block echoes the calendar date + is_ipo (%s)" % cohort["VELJAN"]["listing"])
ok(cohort["BAFNAPH"]["listing"]["is_ipo"] is False, "BAFNAPH is_ipo false (outside the 365-day rule)")
ok(cohort["VELJAN"]["ipoGeometry"]["baseType"] == "SHALLOW_NARROW"
   and cohort["VELJAN"]["ipoGeometry"]["geometry_version"] == "ipo-geometry-v1-beea29fa",
   "ipoGeometry echoed as-is where it exists (%s)" % cohort["VELJAN"]["ipoGeometry"])
ok(("BAFNAPH", "ipoGeometry") in NA, "absent ipoGeometry carries a reason")
ok(any(l["symbol"] == "ALUFLUOR" and l["in_cohort"] is False for l in out["listings"]), "listings[] names an off-cohort recent listing (ALUFLUOR)")
ok(all(l["in_cohort"] is (l["symbol"] in cohort) for l in out["listings"]), "in_cohort flag agrees with cohort membership for every listings row")
ok(all(l["available_at"] <= out["asof"] for l in out["listings"] if l.get("ipo_context")), "PIT: ipo_context rows were available at asof")

# -------------------------------------------------------- nulls + reasons ---
missing = []
for s in sorted(cohort):
    c = cohort[s]
    if c["ep"] is None and (s, "ep") not in NA:
        missing.append(s + ".ep")
    if c["listing"] is None and (s, "listing") not in NA:
        missing.append(s + ".listing")
    if c["ipoGeometry"] is None and (s, "ipoGeometry") not in NA:
        missing.append(s + ".ipoGeometry")
    if c["ep"]:
        for k, v in c["ep"].items():
            if v is None and (s, "ep." + k) not in NA:
                missing.append(s + ".ep." + k)
ok(not missing, "every null field carries a reason in unavailable[] (%s)" % (missing[:6] or "none missing"))
ok(all(set(("symbol", "field", "reason")) <= set(e) for e in unavail), "unavailable[] rows are {symbol, field, reason}")

# ------------------------------------------- E2 new-field checks (UI slice inputs) -----
# The E2 UI slice renders these blocks; they are asserted here from the raw inputs, never from
# the page file's own claims. attribution: attr-satmaps-rts-events-e2-ui-20260920-177.

# slim-split: the page file carries what the EVENTS screen renders; the universe lists live in
# design/data/rts_events_universe.json and are NOT referenced by the page.
PAGE_JS = ROOT / "design" / "prototype" / "rts_events.js"
UNIVERSE = ROOT / "design" / "data" / "rts_events_universe.json"
page_txt = PAGE_JS.read_text(encoding="utf-8")
page_has_client_key = "clientNames" in json.loads(page_txt.split("window.RTS_EVENTS = ", 1)[1].rstrip().rstrip(";"))
ok(not page_has_client_key, "page payload carries NO clientNames key (E2 slim-split)")
page_obj0 = json.loads(page_txt.split("window.RTS_EVENTS = ", 1)[1].rstrip().rstrip(";"))
uni0 = json.loads(UNIVERSE.read_text(encoding="utf-8"))["clientNames"]
ok(not page_has_client_key and json.dumps(uni0[0], ensure_ascii=False)[1:-1] not in page_txt
   and json.dumps(uni0[-1], ensure_ascii=False)[1:-1] not in page_txt,
   "page carries no clientNames aggregate rows (the curation list stays in design/data/)")
ok(PAGE_JS.stat().st_size < 200000,
   "page file stays slim after the split (%d B vs the 209,218 B pre-split)" % PAGE_JS.stat().st_size)
ok(UNIVERSE.exists(), "design/data/rts_events_universe.json exists (slim-split target)")
uni_txt = UNIVERSE.read_text(encoding="utf-8")
uni = json.loads(uni_txt)
ok(len(uni["clientNames"]) == 690 and len(out["clientNames"]) == 690,
   "universe clientNames holds the 690-client curation list (%d)" % len(uni["clientNames"]))
ok(uni["clientNames"] == out["clientNames"], "universe clientNames == the build's clientNames (no transform, no truncation)")
ok(uni["attribution_id"] == out["attribution_id"] + "-universe" and uni["asof"] == out["asof"],
   "universe file names its attribution + asof (%s)" % uni["attribution_id"])
ok(uni_txt == be.emit_universe(out), "universe file on disk matches a fresh emit_universe byte-for-byte")
page_obj = json.loads(page_txt.split("window.RTS_EVENTS = ", 1)[1].rstrip().rstrip(";"))
ok(set(("cohortLabels", "rStrip", "changesSince", "feedAge", "detectorFrequency")) <= set(page_obj),
   "page payload carries the E2 blocks (cohortLabels / rStrip / changesSince)")
ok(all(set(("band", "rule")) <= set(c["band"]) for c in page_obj["cohort"].values()),
   "every cohort name carries a band block {band, rule}")

# rStrip recomputed from design/data/ep_avwap_backtest_20260920.json
bt = json.load(open(be.R_BACKTEST, encoding="utf-8"))
bs = bt["summary"]
bres = bt.get("results", [])
rs = out["rStrip"]
ok(rs["min_n"] == be.IPO_EP_MIN_N == 10, "rStrip.min_n == the imported MIN_N 10 (%s)" % rs["min_n"])
ok(rs["pops"]["n"] == bs["pops_entries"] and rs["pops"]["median_R"] == bs["pops_median_R"],
   "rStrip pops recomputed from the backtest summary (n=%s, median %sR)" % (rs["pops"]["n"], rs["pops"]["median_R"]))
ok(rs["weak"]["n"] == bs["weak_entries"] and rs["weak"]["median_R"] == bs["weak_median_R"],
   "rStrip weak recomputed from the backtest summary (n=%s, median %sR)" % (rs["weak"]["n"], rs["weak"]["median_R"]))
ok(rs["graded_total"] == len(bres) == 12, "rStrip.graded_total == len(results) == 12 (%s)" % rs["graded_total"])
ok(rs["voids"] == sum(1 for r in bres if r.get("void")) and rs["no_entry"] == sum(1 for r in bres if not r.get("entry")),
   "rStrip voids/no_entry recomputed per row (%s voids, %s no-entry)" % (rs["voids"], rs["no_entry"]))
ok(rs["low_sample"] is (min(bs["pops_entries"] or 0, bs["weak_entries"] or 0) < be.IPO_EP_MIN_N) and rs["low_sample"] is True,
   "rStrip.low_sample recomputed (either side below MIN_N) -> LOW SAMPLE gate armed")
ok(rs["source"] == "design/data/ep_avwap_backtest_20260920.json" and "INSUFFICIENT" in rs["caveat"],
   "rStrip names its source and the INSUFFICIENT ledger caveat")

# changesSince recomputed against the store dates and the emitted deals
cs = out["changesSince"]
prev = str(all_dates[-2])
ok(cs["asof"] == out["asof"] == "2026-09-18" and cs["prev_session"] == prev,
   "changesSince window == asof vs the previous store session (%s -> %s)" % (cs["prev_session"], cs["asof"]))
cs_new_ep = sorted(s for s, c in cohort.items() if c["ep"] and c["ep"].get("reacting_session") == cs["asof"])
ok(cs["new_ep_reacting"] == cs_new_ep, "changesSince.new_ep_reacting recomputed from the reacting sessions (%s)" % cs["new_ep_reacting"])
cs_new_list = sorted(l["symbol"] for l in out["listings"] if l.get("listing_date") == cs["asof"])
ok(cs["new_listings"] == cs_new_list, "changesSince.new_listings recomputed from the listings rows (%s)" % cs["new_listings"])
deal_dates = sorted({d["date"] for c in cohort.values() for d in c["deals"]})
ok(cs["deals_last_session"] == deal_dates[-1] == "2026-09-03",
   "changesSince.deals_last_session == last cohort deal date (%s)" % cs["deals_last_session"])
cs_new_deals = sorted(s for s, c in cohort.items() if any(d["date"] == cs["deals_last_session"] for d in c["deals"]))
ok(cs["new_cohort_deals"] == cs_new_deals == ["GCSL", "PAISALO", "TBZ"],
   "changesSince.new_cohort_deals recomputed from the deal rows (%s)" % cs["new_cohort_deals"])
ok("named absence" in cs["hand_note"] and "HAND" in cs["hand_note"],
   "changesSince carries the HAND named absence, never an invented movement")

# cohortLabels: §47 vocabulary + version + counts + 2 hand-checked names
cl = out["cohortLabels"]
ok(cl["version"] == "ipo-ep-v1-b31e2738" and cl["min_n"] == 10,
   "cohortLabels echoes the unidesk labeler version + MIN_N (%s)" % cl["version"])
ok(sum(cl["counts"].values()) + cl["outside_domain"] == len(cohort) == 32,
   "cohortLabels counts + outside_domain reconcile to the 32-name cohort (%s + %s)"
   % (sum(cl["counts"].values()), cl["outside_domain"]))
ok(cl["counts"] == {"IPO_BASE_ONLY": 2, "IPO_BASE_PLUS_EP": 0, "DEEP_IPO_PLUS_EP": 0,
                    "SHALLOW_IPO_PLUS_EP": 1, "ISOLATED_EP": 0, "THEME_CONFIRMED_EP": 0},
   "cohortLabels counts match the emitted vocabulary (%s)" % cl["counts"])
# hand recomputation from raw inputs: payload ipo flag + EP feed presence + ipo_geometry depth
pay2 = be.read_v1_payload(be.V1_PAYLOAD)
geom2 = json.load(open(be.IPO_GEOMETRY, encoding="utf-8")).get("entries", {})
vel_depth = be._f((geom2["VELJAN"].get("baseGeometry") or {}).get("depthPct"))
ok(cl["by_symbol"]["VELJAN"]["cohort"] == "SHALLOW_IPO_PLUS_EP"
   and bool(pay2["VELJAN"].get("ipo")) is True and vel_depth == 4.393,
   "VELJAN label recomputed by hand: ipo + EP + depth %s%% SHALLOW -> SHALLOW_IPO_PLUS_EP" % vel_depth)
ok(cl["by_symbol"]["TAMBOLIIN"]["cohort"] == "IPO_BASE_ONLY"
   and bool(pay2["TAMBOLIIN"].get("ipo")) is True and "TAMBOLIIN" not in be.load_ep_feed(),
   "TAMBOLIIN label recomputed by hand: ipo without an EP filing -> IPO_BASE_ONLY")
ok(cl["by_symbol"]["MENONBE"]["cohort"] is None and "outside" in cl["by_symbol"]["MENONBE"]["notes"][0],
   "MENONBE carries the outside-domain note, never a guessed cohort (%s)" % cl["by_symbol"]["MENONBE"]["notes"][0][:48])
ok(cl["theme_session"] == "2026-09-08" and "never backdated" in cl["theme_session_basis"],
   "cohortLabels theme session is the export session, explicitly never backdated")

# bands: every EP name with a reacting session carries one of the three bands; REACTING == age<=1
band_bad = []
for s, c in sorted(cohort.items()):
    if c["ep"] and c["ep"].get("age_sessions") is not None:
        if c["band"]["band"] not in ("REACTING", "DELAYED", "PULLBACK"):
            band_bad.append(s)
    elif c["band"]["band"] is not None:
        band_bad.append(s + " (band without a reacting session)")
ok(not band_bad, "every EP name with a reacting session carries one of the three bands (%s)" % (band_bad or "none missing"))
react_set = sorted(s for s, c in cohort.items()
                   if c["ep"] and c["ep"]["age_sessions"] is not None and c["ep"]["age_sessions"] <= 1)
ok(sorted(s for s, c in cohort.items() if c["band"]["band"] == "REACTING") == react_set,
   "REACTING set == age_sessions<=1 recomputed from the EP rows (%d)" % len(react_set))
ok(cohort["SETL"]["band"]["band"] is None and "not computable" in cohort["SETL"]["band"]["rule"],
   "SETL (filing not covered by the store) carries null band + rule - a named absence, not a guess")
pb = sorted(s for s, c in cohort.items() if c["band"]["band"] == "PULLBACK")
ok(pb == ["UNIVASTU"] and abs(cohort["UNIVASTU"]["band"]["dist_pct"]) <= be.EP_BAND_AVWAP_TOL_PCT,
   "PULLBACK set recomputed from the 2.0%% AVWAP tolerance (%s, dist %s%%)" % (pb, cohort["UNIVASTU"]["band"].get("dist_pct")))

# ------------------------------------------------------------ determinism ---
js1 = be.emit(out)      # payload already built above
js2 = be.emit()         # independent second build
ok(hashlib.sha256(js1.encode("utf-8")).hexdigest() == hashlib.sha256(js2.encode("utf-8")).hexdigest(),
   "two builds are byte-identical (sha256 %s)" % hashlib.sha256(js1.encode("utf-8")).hexdigest()[:12])
disk = (ROOT / "design" / "prototype" / "rts_events.js")
if disk.exists():
    ok(hashlib.sha256(disk.read_bytes()).hexdigest() == hashlib.sha256(js1.encode("utf-8")).hexdigest(),
       "the file on disk matches a fresh build (sha256 %s)" % hashlib.sha256(js1.encode("utf-8")).hexdigest()[:12])
else:
    ok(False, "design/prototype/rts_events.js exists (run the builder)")
ok(js1.startswith("// GENERATED by tools/build_rts_events.py - do not edit."), "generated header present")
ok("window.RTS_EVENTS = " in js1 and "attr-satmaps-rts-events-e1-20260920-169" in js1, "payload exposes window.RTS_EVENTS with the E1 attribution id")
ok(json.loads(js1.split("window.RTS_EVENTS = ", 1)[1].rstrip().rstrip(";"))["asof"] == "2026-09-18", "emitted JS parses as JSON after the window assignment")
# both emitted files are deterministic (E2 slim-split adds the second file)
u1 = be.emit_universe(out)
u2 = be.emit_universe()
ok(hashlib.sha256(u1.encode("utf-8")).hexdigest() == hashlib.sha256(u2.encode("utf-8")).hexdigest(),
   "universe payload: two builds are byte-identical (sha256 %s)" % hashlib.sha256(u1.encode("utf-8")).hexdigest()[:12])
ok(hashlib.sha256(UNIVERSE.read_bytes()).hexdigest() == hashlib.sha256(u1.encode("utf-8")).hexdigest(),
   "the universe file on disk matches a fresh build (sha256 %s)" % hashlib.sha256(u1.encode("utf-8")).hexdigest()[:12])

# -------------------------------------------------------------- notes -------
ok(isinstance(out["notes"], list) and len(out["notes"]) >= 3, "notes[] present (%d)" % len(out["notes"]))
ok(all(isinstance(n, str) and len(n) < 400 for n in out["notes"]), "notes are short factual strings (no prose blobs)")

print("\nRTS EVENTS E1: %d PASSED, %d FAILED" % (P, F))
sys.exit(1 if F else 0)
