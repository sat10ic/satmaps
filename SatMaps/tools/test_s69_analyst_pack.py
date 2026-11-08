#!/usr/bin/env python3
"""S-69 Analyst pack + safety contract adversarial tests.

Stdlib only. Prints `PASS n/n` or `FAIL ...` and exits 0/1.

Covers the node's evidence bar:
  * frozen five decisions vs the ratified S-66 choices record + DEC-087;
  * pack determinism and hash stability (pinned hashes; rebuild of the committed
    sample from the existing artifact matches canonical + hash);
  * pack structure: <= 25 candidates, source candles referenced, missing/shadow
    fields explicit, unknown never zero, evidence index;
  * report validator: modified-level, oversize, missing-risk, heat/budget/trade
    caps, correlation warning, invalid citation, hash rules, withheld plan cannot
    BUY, no shorts, no numerical confidence, no suppression/execution, Cash valid;
  * no model call / no network: static scans + the S-66 gate's own refusal;
  * privacy redaction reuse from S-66 (redaction, no-echo, secret scan).

Fixtures are LABELED test/replay data - never product data, never account values.
The sample-pack checks read the existing read-only artifact; no network is used.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import s66_privacy_spend_gate as S66  # noqa: E402
import s69_analyst_pack as S  # noqa: E402
import s69_build_sample as B  # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))


def dcopy(x):
    return json.loads(json.dumps(x))


# Hash stability constants (computed at authoring, 2026-10-05; a format change
# must consciously update these - that is the point of the pin).
FIXTURE_SHA = "f30113abf480d3b9cb45096792de0f71cec6ac18aae75e33a4db396a7c0a40c2"
SAMPLE_SHA = "f2067e1c8d21624b8b6304684a1400af0fc2632f2e4693f50e5e5c9c8d9df38d"
SAMPLE_PATH = REPO / "design" / "data" / "S69_SAMPLE_PACK_2026-10-05.json"
ARTIFACT = REPO / "market_map_2026-10-01.html"

# Labeled fake secret (never a credential).
FAKE_BEARER = "Bearer FAKETOKEN123456"

LIMITS = {
    "schema": S.SCHEMA_LIMITS, "label": "AUTHORIZED LIMITS (test fixture)",
    "capital": 150000.0, "risk_pct": 2.0, "max_exposure_pct": 25.0,
    "max_new_trades": 3, "daily_new_risk_pct": 6.0, "heat_cap_pct": 10.0,
    "open_heat_inr": 0.0, "source": "test fixture (labeled)", "date": "2026-10-05",
}


def limits(**over):
    out = dcopy(LIMITS)
    out.update(over)
    return out


def clean_row(sym, sub="Test Sub", **over):
    row = {"s": sym, "px": 100.0, "c": 1.0, "rs63Pctile": 90.0, "rvol20": 2.0,
           "hist": 100, "setups": ["BASE_ON_BASE"], "planPivot": 100.0,
           "planStop": 92.0, "planTarget": 118.0, "planFamily": "BASE_ON_BASE",
           "entryStyle": "E3", "entryPriceE2": 100.0, "adr20": 4.0, "atrp20": 4.0,
           "adtvCr": 5.0, "clRange": 0.7, "isT2T": False, "series": "EQ",
           "circuit": "NONE", "circuitBand": "20%", "hazards": [], "setupAge": 2,
           "listedSessions": 200, "stage": "forming", "sector": "Test Sector",
           "ind": "Test Ind", "sub": sub}
    row.update(over)
    return row


def payload_of(rows):
    return {"session": "2026-10-01",
            "regime": {"regime": "CHOP", "substate": "CHOP_TREND", "medianReturn": 0.1},
            "themes": [{"name": "Test Theme", "grain": "sub_industry",
                        "sector": "Test Sector", "groupRs": 1.0, "medianRel63d": 0.5,
                        "breadth": 50.0, "themeRvol": 1.0, "score": 1.0}],
            "rows": rows, "lab": {"buildStatus": "research display only"},
            "journal": {"open": [], "closed": []}, "mbiDays": [],
            "breadth": {"dates": [], "series": {}, "xp": {}}}


def candles_of(symbols):
    out = {}
    for i, sym in enumerate(symbols):
        out[sym] = {"bars": [[99.0, 101.0, 98.5, 100.0, 12345, "2026-10-01"]],
                    "index": [i, 1]}
    return out


FIX_PAYLOAD = payload_of([clean_row("FIXA"),
                          clean_row("FIXB", px=50.0, rs63Pctile=80.0, rvol20=1.0,
                                    setups=["UNVERIFIED"], planPivot=None,
                                    planStop=None, planTarget=None, entryStyle=None,
                                    entryPriceE2=None, adtvCr=2.0, isT2T=True,
                                    series="BE", circuit="COLLAR_2PCT",
                                    circuitBand="2%", hazards=["T2T", "CIRCUIT_2PCT"])])
FIX_PACK = S.build_pack(FIX_PAYLOAD, candles_of(["FIXA", "FIXB"]), "2026-10-01",
                        "2026-10-05", artifact="fixture (test/replay)",
                        buffer_sha="fixture-buffer", limits=None)


def fix_report(**over):
    rep = {
        "schema": S.SCHEMA_REPORT, "pack_hash": FIX_PACK["pack_hash"],
        "generated_date": "2026-10-05", "posture": "Selective",
        "market_read": {"text": "Chop; one clean plan.", "cites": ["RG"]},
        "proposals": [
            {"symbol": "FIXA", "candidate_id": "C1", "action": "BUY",
             "entry_style": "E3", "entry": 100.0, "stop": 92.0, "target": 118.0,
             "size_multiplier": 0.5, "shares": 187, "risk_inr": 1496.0,
             "thesis": [{"text": "Base setup.", "cites": ["C1"]}],
             "invalidation": "below stop", "conflict": None,
             "confidence": S.CONFIDENCE_TOKEN},
        ],
        "positions": [], "risk_budget": None, "watch_triggers": [],
        "confidence": S.CONFIDENCE_TOKEN,
    }
    rep.update(over)
    return rep


# ---------------------------------------------------------------------------
# A. Frozen safety contract (C1-C5) against the ratified S-66 record
# ---------------------------------------------------------------------------

sc = S.safety_contract()
dec = {d["id"]: d for d in sc["decisions"]}

check("A1 contract schema + five decisions C1-C5",
      sc["schema"] == S.SCHEMA_CONTRACT and set(dec) == {"C1", "C2", "C3", "C4", "C5"})
check("A2 C1 frozen OFF (no paid calls; remote public-only)",
      dec["C1"]["frozen"] == "OFF" and dec["C1"]["status"] == "recorded_default"
      and "no paid calls" in dec["C1"]["refusal"])
check("A3 C2 frozen down-only proposed ceiling",
      "down-only" in dec["C2"]["frozen"] and dec["C2"]["status"] == "recorded_default")
check("A4 C3 frozen long-only, no short proposals",
      "no short proposals" in dec["C3"]["frozen"]
      and dec["C3"]["status"] == "recorded_default")
check("A5 C4 UNRESOLVED with named refusals, all four fields null",
      dec["C4"]["status"] == "UNRESOLVED" and dec["C4"]["frozen"] is None
      and set(dec["C4"]["unresolved_fields"]) == {"endpoint", "horizon",
                                                  "bucket_mapping", "tolerance"}
      and all(f["value"] is None and f["status"] == "UNRESOLVED"
              and "no fabricated default" in f["refusal"]
              for f in dec["C4"]["unresolved_fields"].values()))
check("A6 C5 UNSET with named refusal",
      dec["C5"]["status"] == "UNSET" and dec["C5"]["frozen"] is None
      and "refuses paid calls" in dec["C5"]["refusal"])
check("A7 off behavior: OFF / no paid / no shorts / no confidence / no suppression",
      sc["off_behavior"]["mode"] == "off" and sc["off_behavior"]["paid_calls"] is False
      and sc["off_behavior"]["short_proposals"] is False
      and sc["off_behavior"]["numerical_confidence"] is False
      and sc["off_behavior"]["signal_suppression"] is False
      and sc["off_behavior"]["credentials_serialization"] == "never")
check("A8 refusals are named (calibration + spend)",
      "UNCALIBRATED" in S.calibration_refusal()
      and "spend cap is UNSET" in S.spend_refusal())
check("A9 change rule requires an explicit owner decision",
      "explicit owner decision" in sc["change_rule"])

# Cross-check against the ratified S-66 choices record on disk (DEC-087).
s66rec = json.loads((REPO / "design" / "data" /
                     "S66_CHOICES_RECORD_2026-10-04.json").read_text(encoding="utf-8"))
r66 = {c["id"]: c for c in s66rec["choices"]}
check("A10 S-66 record: C1 recorded_default OFF",
      r66["C1"]["status"] == "recorded_default" and r66["C1"]["recorded_default"] == "OFF")
check("A11 S-66 record: C2 down-only / C3 long-only",
      "down-only" in r66["C2"]["recorded_default"]
      and "no short proposals" in r66["C3"]["recorded_default"])
check("A12 S-66 record: C4 UNRESOLVED + C5 UNSET",
      r66["C4"]["status"] == "UNRESOLVED" and r66["C4"]["unresolved"] is True
      and r66["C5"]["status"] == "UNSET")
check("A13 S-66 safety defaults match the frozen contract",
      s66rec["safety_defaults"]["mode"] == "off"
      and s66rec["safety_defaults"]["paid_calls"] is False
      and s66rec["safety_defaults"]["short_proposals"] is False
      and s66rec["safety_defaults"]["numerical_confidence"] is False
      and s66rec["safety_defaults"]["signal_suppression"] is False
      and s66rec["safety_defaults"]["budgets"]["spend_cap"] is None)
check("A14 fixture pack carries the frozen decisions summary",
      {d["id"]: d for d in FIX_PACK["safety_decisions"]}["C1"]["frozen"] == "OFF"
      and {d["id"]: d for d in FIX_PACK["safety_decisions"]}["C4"]["status"] == "UNRESOLVED"
      and {d["id"]: d for d in FIX_PACK["safety_decisions"]}["C5"]["status"] == "UNSET")

# ---------------------------------------------------------------------------
# B. Pack determinism + hash stability
# ---------------------------------------------------------------------------

fix2 = S.build_pack(dcopy(FIX_PAYLOAD), candles_of(["FIXA", "FIXB"]), "2026-10-01",
                    "2026-10-05", artifact="fixture (test/replay)",
                    buffer_sha="fixture-buffer", limits=None)
check("B1 two builds are byte-identical (canonical) and hash-identical",
      S.canonical_json(fix2) == S.canonical_json(FIX_PACK)
      and fix2["pack_hash"] == FIX_PACK["pack_hash"])
check("B2 fixture hash is stable (pinned)", FIX_PACK["pack_hash"] == FIXTURE_SHA,
      FIX_PACK["pack_hash"])
check("B3 pack_hash recomputes from the core",
      S.pack_hash(FIX_PACK) == FIX_PACK["pack_hash"])

tam = dcopy(FIX_PACK)
tam["candidates"][0]["close"] = 101.0
check("B4 a changed fact changes the hash",
      S.pack_hash(tam) != FIX_PACK["pack_hash"])
tam_date = dcopy(FIX_PACK)
tam_date["generated_date"] = "2026-10-06"
check("B5 the date stamp is part of the pack identity",
      S.pack_hash(tam_date) != FIX_PACK["pack_hash"])
check("B6 stale stored hash vs content -> hash-drift refusal",
      S.validate_pack(tam)["status"] == "refused"
      and S.validate_pack(tam)["reason"] == "hash-drift")

if ARTIFACT.is_file():
    sample_pack, sample_meta = B.build_from_artifact(ARTIFACT, "2026-10-05")
    check("B7 sample rebuild hash is stable (pinned)",
          sample_pack["pack_hash"] == SAMPLE_SHA, sample_pack["pack_hash"])
    check("B8 sample rebuild validates", S.validate_pack(sample_pack)["status"] == "valid")
    if SAMPLE_PATH.is_file():
        disk_doc = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
        check("B9 committed sample == fresh rebuild (canonical + hash)",
              S.canonical_json(disk_doc) == S.canonical_json(sample_pack))
        check("B10 committed sample carries its pinned hash",
              disk_doc["pack_hash"] == SAMPLE_SHA)
        sample = disk_doc
    else:
        sample = sample_pack
else:
    sample = None
    check("B7 artifact present for the rebuild check", False, str(ARTIFACT))

# ---------------------------------------------------------------------------
# C. Pack structure rules (caps, candles, missing/shadow explicitness)
# ---------------------------------------------------------------------------

pv_fix = S.validate_pack(FIX_PACK)
check("C1 fixture pack validates", pv_fix["status"] == "valid",
      json.dumps(pv_fix["checks"])[:200] if pv_fix["status"] != "valid" else "")
if sample is not None:
    pv_s = S.validate_pack(sample)
    check("C2 sample pack validates", pv_s["status"] == "valid")
    check("C3 sample candidate cap is 25", len(sample["candidates"]) == 25)
    ok_chart = all(c["chart"] and len(c["chart"]["bars"]) <= S.MAX_BARS
                   and c["chart"]["source"]["buffer_sha256"]
                   and c["chart"]["source"]["candle_index"]
                   and len(c["chart"]["source"]["session_dates_covered"]) == 2
                   for c in sample["candidates"])
    check("C4 every sample candidate references source candles (<=120 bars)", ok_chart)
    miss_names = {m["name"] for m in sample["missing"]}
    check("C5 pack-level gaps include limits/exit/positions/mcclellan/cycle-day + not-built",
          {"authorized_limits", "exit_admission", "positions_detail",
           "mcclellan_oscillator", "nifty_cycle_day", "ti65", "reliability",
           "dma21_structure", "buyable_zone", "volume_dryup"} <= miss_names)
    check("C6 every named gap carries reason + unlock",
          all(m["reason"] and m["unlock"] for m in sample["missing"]))
    ok_slots = True
    unknown_ok = True
    shadow_ok = True

    def _all_none(v):
        if v is None:
            return True
        if isinstance(v, dict):
            return all(x is None for x in v.values())
        return False

    for c in sample["candidates"]:
        for s in c["indicator_stack"]:
            if s["status"] in ("unknown", "missing") and not s["reason"]:
                ok_slots = False
            if s["status"] == "missing" and not s["unlock"]:
                ok_slots = False
            if s["admission"] == "shadow" and not s["admission_source"]:
                shadow_ok = False
            if s["status"] == "unknown" and not _all_none(s["value"]):
                unknown_ok = False
    check("C7 unknown/missing slots are named (reason; missing also unlock)",
          ok_slots)
    check("C8 unknown slots carry value null (unknown is never zero)", unknown_ok)
    check("C9 shadow slots carry their research-only source", shadow_ok)
    idx = sample["evidence_index"]
    check("C10 evidence index covers every candidate + RG/LB/RS",
          all(c["id"] in idx for c in sample["candidates"])
          and {"RG", "LB", "RS"} <= set(idx))
    check("C11 boundaries frozen in the pack",
          sample["boundaries"]["proposals_only"] is True
          and sample["boundaries"]["orders"] is False
          and sample["boundaries"]["shorts"] is False
          and sample["boundaries"]["numerical_confidence"] is False
          and sample["boundaries"]["signal_suppression"] is False
          and sample["boundaries"]["tools"] == "none"
          and sample["boundaries"]["credentials"] == "none")

# negative pack-structure checks (mutate + recompute the hash, then validate)
def repack(pack, mutate):
    out = dcopy(pack)
    mutate(out)
    out["pack_hash"] = S.pack_hash(out)
    return out


# the fixture pack holds 2 candidates; for the cap rule build a 25-candidate pack
BIG_PAYLOAD = payload_of([clean_row("FIX%02d" % i) for i in range(26)])
BIG_PACK = S.build_pack(BIG_PAYLOAD, candles_of(["FIX%02d" % i for i in range(26)]),
                        "2026-10-01", "2026-10-05", artifact="fixture (test/replay)",
                        buffer_sha="fixture-buffer", limits=None)
over = repack(BIG_PACK, lambda p: p["candidates"].append(dcopy(p["candidates"][0])))
check("C12 candidate cap breach is refused (26 candidates)",
      len(BIG_PACK["candidates"]) == 25
      and S.validate_pack(BIG_PACK)["status"] == "valid"
      and S.validate_pack(over)["status"] == "refused")

shadowless = repack(FIX_PACK, lambda p: p["candidates"][0]["indicator_stack"][10]
                    .update({"admission_source": None}))
check("C13 shadow slot without a source fails the pack check",
      S.validate_pack(shadowless)["status"] == "refused")

lockless = repack(FIX_PACK, lambda p: p["candidates"][0]["indicator_stack"][21]
                  .update({"unlock": None}))
check("C14 missing slot without an unlock fails the pack check",
      S.validate_pack(lockless)["status"] == "refused")

reasonless = repack(FIX_PACK, lambda p: p["candidates"][0]["indicator_stack"][0]
                    .update({"value": None, "status": "unknown", "reason": None}))
check("C15 unknown slot without a reason fails the pack check",
      S.validate_pack(reasonless)["status"] == "refused")

gap_unlock = repack(FIX_PACK, lambda p: p["missing"][0].update({"unlock": None}))
check("C16 pack-level gap without an unlock fails the pack check",
      S.validate_pack(gap_unlock)["status"] == "refused")

# ---------------------------------------------------------------------------
# D. Sample pack content (existing data only; independent recomputation)
# ---------------------------------------------------------------------------

if sample is not None:
    cands = sample["candidates"]
    c1 = cands[0]
    check("D1 sample rank 1 is DPABHUSHAN with the engine Moves key 398.8",
          c1["symbol"] == "DPABHUSHAN" and c1["ranking"]["key"] == 398.8,
          json.dumps(c1["ranking"]))
    keys = [c["ranking"]["key"] for c in cands]
    check("D2 sample candidate order is the engine key, descending",
          all(keys[i] >= keys[i + 1] for i in range(len(keys) - 1)))
    check("D3 engine plan levels carried verbatim (DPABHUSHAN)",
          c1["engine_plan"]["entry"] == 1488.8 and c1["engine_plan"]["stop"] == 1290.0
          and c1["engine_plan"]["target"] == 2164.84
          and c1["engine_plan"]["entry_style"] == "E3")
    check("D4 sample carries no sizing (authorized limits absent; named)",
          all(c["engine_plan"]["shares"] is None and c["engine_plan"]["risk_inr"] is None
              and c["engine_plan"]["sizing"]["status"] == "missing" for c in cands)
          and "no fallback account values" in c1["engine_plan"]["sizing"]["reason"])
    by_sym = {c["symbol"]: c for c in cands}
    check("D5 withheld: SHARDUL T2T/BE named",
          by_sym["SHARDUL"]["engine_plan"]["withheld"] is True
          and "trade-for-trade" in by_sym["SHARDUL"]["engine_plan"]["withheld_reason"])
    check("D6 withheld: VALIANTORG turnover floor named",
          "turnover" in by_sym["VALIANTORG"]["engine_plan"]["withheld_reason"])
    check("D7 withheld: KOTAKBANK dump-wick close named",
          "bottom of the day's range" in by_sym["KOTAKBANK"]["engine_plan"]["withheld_reason"])
    check("D8 withheld: SMLT no-plan named",
          by_sym["SMLT"]["engine_plan"]["status"] == "no-plan"
          and "no plan" in by_sym["SMLT"]["engine_plan"]["withheld_reason"])
    clean = sorted(c["symbol"] for c in cands if not c["engine_plan"]["withheld"])
    check("D9 exactly five clean candidates (DPABHUSHAN/WELSPUNLIV/RAMRAT/PRICOLLTD/OMNI)",
          clean == ["DPABHUSHAN", "OMNI", "PRICOLLTD", "RAMRAT", "WELSPUNLIV"], str(clean))
    ch = c1["chart"]
    check("D10 candle window: 120 bars ending 2026-10-01, first bar 2026-04-07",
          len(ch["bars"]) == 120
          and ch["source"]["session_dates_covered"] == ["2026-04-07", "2026-10-01"],
          json.dumps(ch["source"]))
    c126_unknown = [c for c in cands
                    if any(s["name"] == "c126" and s["status"] == "unknown"
                           for s in c["indicator_stack"])]
    check("D11 unknown stays unknown (c126 null named, never zero)",
          len(c126_unknown) > 0
          and all(s["value"] is None and s["reason"]
                  for c in c126_unknown for s in c["indicator_stack"]
                  if s["name"] == "c126"))
    wstage_unknown = [c for c in cands
                      if any(s["name"] == "weinstein_stage" and s["status"] == "unknown"
                             for s in c["indicator_stack"])]
    check("D12 weinstein stage warmup named where absent",
          len(wstage_unknown) > 0)
    check("D13 regime block carries the session MBI + breadth tail",
          sample["regime"]["mbi"]["date"] == "2026-10-01"
          and sample["regime"]["mbi"]["dayColour"] is not None
          and len(sample["regime"]["breadth_tail"]["rows"]) > 0)
    check("D14 lab status: NOT SAFE audit + shadow list + exit admission gap",
          sample["lab_status"]["engine_audit"]["verdict"] == "NOT SAFE"
          and len(sample["lab_status"]["shadow_features"]) == 4
          and sample["lab_status"]["exit_admission"]["status"] == "missing")
    check("D15 risk state: limits missing named; positions redacted-by-default",
          sample["risk_state"]["limits"]["status"] == "missing"
          and sample["risk_state"]["position_detail"]["status"] == "redacted-by-default"
          and sample["risk_state"]["position_detail"]["class"] == S66.CLASS_POSITIONS)
    # theme metric recomputed from the pack's own fields
    t = sample["themes"]["top"][0]
    m = t["groupRs"] * 2.0 + t["medianRel63d"] * 1.0 + (t["breadth"] - 50.0) * 0.05 \
        + min(max(t["themeRvol"] - 1.0, -0.5), 1.5) * 0.5
    check("D16 top-theme metric recomputes exactly from pack fields",
          abs(t["sort_metric"] - round(m, 4)) < 1e-9)
    check("D17 source block: artifact + candle buffer hashes recorded",
          sample["source"]["candle_buffer_sha256"]
          and sample["source"]["artifact"] == "market_map_2026-10-01.html"
          and sample["source"]["candidate_pool"] > 25)

# ---------------------------------------------------------------------------
# E. Report validator: independent recomputation + adversarial cases
# ---------------------------------------------------------------------------

sz = S.engine_sizing(FIX_PAYLOAD["rows"][0], LIMITS)
check("E1 engine sizing independently recomputes (375 sh / Rs 3000)",
      sz["status"] == "ok" and sz["shares"] == 375 and sz["risk_inr"] == 3000.0
      and sz["inputs"]["shares_risk"] == 375 and sz["inputs"]["shares_exposure"] == 375
      and sz["inputs"]["shares_liquidity"] == 5000, json.dumps(sz)[:200])
check("E2 multiplier 0.5 -> floor(375*0.5)=187 shares, risk 187*8=1496",
      187 * 8 == 1496 and sz["inputs"]["risk_per_share"] == 8.0)

rv = S.validate_report(fix_report(), FIX_PACK, limits=LIMITS)
check("E3 valid report (engine levels, down-only size) validates",
      rv["status"] == "valid" and rv["counts"]["validated"] == 1
      and rv["risk_budget"]["status"] == "ok", json.dumps(rv)[:240])
full = fix_report()
full["proposals"][0].update({"size_multiplier": 1.0, "shares": 375, "risk_inr": 3000.0})
check("E4 full down-only multiplier 1.0 (== engine shares) validates",
      S.validate_report(full, FIX_PACK, limits=LIMITS)["status"] == "valid")

mod = fix_report()
mod["proposals"][0]["entry"] = 99.0
check("E5 modified entry withheld (modified-level:entry)",
      "modified-level:entry" in S.validate_report(mod, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])
mod2 = fix_report()
mod2["proposals"][0]["stop"] = 91.0
mod2["proposals"][0]["target"] = 119.0
r = S.validate_report(mod2, FIX_PACK, limits=LIMITS)["withheld_proposals"][0]["reasons"]
check("E6 modified stop + target withheld",
      "modified-level:stop" in r and "modified-level:target" in r)
mod3 = fix_report()
mod3["proposals"][0]["entry_style"] = "E1"
check("E7 entry style must equal the engine's own style",
      "entry-style-mismatch" in S.validate_report(mod3, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])

big = fix_report()
big["proposals"][0].update({"size_multiplier": 1.2, "shares": 450, "risk_inr": 3600.0})
r = S.validate_report(big, FIX_PACK, limits=LIMITS)["withheld_proposals"][0]["reasons"]
check("E8 oversize (multiplier > 1 and shares > engine) withheld",
      "oversize" in r and "per-trade-risk-exceeded" in r)
big2 = fix_report()
big2["proposals"][0].update({"size_multiplier": 0.5, "shares": 188, "risk_inr": 1504.0})
check("E9 shares must equal floor(engine shares * multiplier) (size-mismatch)",
      "size-mismatch" in S.validate_report(big2, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])
badrisk = fix_report()
badrisk["proposals"][0].update({"shares": 187, "risk_inr": 1500.0})
check("E10 risk must equal shares * (entry - stop) (risk-mismatch)",
      "risk-mismatch" in S.validate_report(badrisk, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])

nor = S.validate_report(fix_report(), FIX_PACK, limits=None)
check("E11 numbers without authorized limits -> missing-risk (no fallback account values)",
      "missing-risk" in nor["withheld_proposals"][0]["reasons"]
      and nor["risk_budget"]["status"] == "withheld"
      and nor["risk_budget"]["reason"] == "missing-risk")
nosize = fix_report()
nosize["proposals"][0].update({"size_multiplier": None, "shares": None, "risk_inr": None})
check("E12 a BUY with no size numbers validates without limits (nothing claimed)",
      S.validate_report(nosize, FIX_PACK, limits=None)["status"] == "valid")

heat = S.validate_report(fix_report(), FIX_PACK, limits=limits(open_heat_inr=14000.0))
check("E13 heat cap enforced (open heat + new risk over the cap)",
      heat["risk_budget"]["status"] == "withheld"
      and heat["risk_budget"]["reason"] == "heat-exceeded")
budget = S.validate_report(fix_report(), FIX_PACK, limits=limits(daily_new_risk_pct=0.5))
check("E14 daily new-risk budget enforced",
      budget["risk_budget"]["status"] == "withheld"
      and budget["risk_budget"]["reason"] == "budget-exceeded")
mt = fix_report()
mt["proposals"] = [fix_report()["proposals"][0]] * 3
mt = dcopy(mt)
mt["proposals"][1]["symbol"] = "FIXC"
mt["proposals"][1]["candidate_id"] = "C3"
mt["proposals"][2]["symbol"] = "FIXD"
mt["proposals"][2]["candidate_id"] = "C4"
# extend the fixture pack with two more clean candidates for the trade-count test
CORR_PAYLOAD = payload_of([clean_row("FIXA"), clean_row("FIXC"), clean_row("FIXD"),
                           clean_row("FIXE", sub="Other Sub")])
CORR_PACK = S.build_pack(CORR_PAYLOAD, candles_of(["FIXA", "FIXC", "FIXD", "FIXE"]),
                         "2026-10-01", "2026-10-05", artifact="fixture (test/replay)",
                         buffer_sha="fixture-buffer", limits=None)
three = fix_report()
three["pack_hash"] = CORR_PACK["pack_hash"]
three["proposals"] = [
    {"symbol": "FIXA", "candidate_id": "C1", "action": "BUY", "entry_style": "E3",
     "entry": 100.0, "stop": 92.0, "target": 118.0, "size_multiplier": 1.0,
     "shares": 375, "risk_inr": 3000.0, "thesis": [], "confidence": S.CONFIDENCE_TOKEN},
    {"symbol": "FIXC", "candidate_id": "C2", "action": "BUY", "entry_style": "E3",
     "entry": 100.0, "stop": 92.0, "target": 118.0, "size_multiplier": 1.0,
     "shares": 375, "risk_inr": 3000.0, "thesis": [], "confidence": S.CONFIDENCE_TOKEN},
    {"symbol": "FIXD", "candidate_id": "C3", "action": "BUY", "entry_style": "E3",
     "entry": 100.0, "stop": 92.0, "target": 118.0, "size_multiplier": 1.0,
     "shares": 375, "risk_inr": 3000.0, "thesis": [], "confidence": S.CONFIDENCE_TOKEN},
]
r = S.validate_report(three, CORR_PACK, limits=limits(max_new_trades=2))
check("E15 max new trades enforced", r["risk_budget"]["status"] == "withheld"
      and r["risk_budget"]["reason"] == "max-trades-exceeded")
r = S.validate_report(three, CORR_PACK, limits=limits())
check("E16 correlation warning for >2 same-theme BUYs (warning, not refusal)",
      r["status"] == "valid"
      and any(w["code"] == "correlation-warning" and w["count"] == 3
              for w in r["warnings"]), json.dumps(r["warnings"]))

cite = fix_report()
cite["proposals"][0]["thesis"] = [{"text": "bogus", "cites": ["C99"]}]
check("E17 invalid citation withholds the claim",
      "unknown-citation:1:C99" in S.validate_report(cite, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])
mrcite = fix_report()
mrcite["market_read"] = {"text": "x", "cites": ["ZZ"]}
check("E18 invalid market-read citation withholds the market read",
      S.validate_report(mrcite, FIX_PACK, limits=LIMITS)["market_read"]["status"]
      == "withheld")

stale = fix_report()
stale["pack_hash"] = "0" * 64
check("E19 stale report hash -> out_of_date (old text never reused)",
      S.validate_report(stale, FIX_PACK, limits=LIMITS)["reason"] == "out_of_date")
tampered = dcopy(FIX_PACK)
tampered["candidates"][0]["engine_plan"]["stop"] = 10.0
check("E20 tampered pack -> hash-drift refusal",
      S.validate_report(fix_report(), tampered, limits=LIMITS)["reason"] == "hash-drift")

fixb_buy = fix_report()
fixb_buy["proposals"] = [{"symbol": "FIXB", "candidate_id": "C2", "action": "BUY",
                          "entry_style": None, "entry": None, "stop": None,
                          "target": None, "size_multiplier": None, "shares": None,
                          "risk_inr": None, "thesis": [],
                          "confidence": S.CONFIDENCE_TOKEN}]
r = S.validate_report(fixb_buy, FIX_PACK, limits=LIMITS)
check("E21 withheld plan cannot BUY",
      r["withheld_proposals"][0]["reasons"] == ["withheld-plan-cannot-buy"])
fixb_watch = dcopy(fixb_buy)
fixb_watch["proposals"][0]["action"] = "WATCH"
r = S.validate_report(fixb_watch, FIX_PACK, limits=LIMITS)
check("E22 withheld plan as WATCH must carry the engine reason",
      r["withheld_proposals"][0]["reasons"] == ["withheld-reason-missing"])
fixb_watch["proposals"][0]["conflict"] = "Engine withheld: trade-for-trade (BE series)."
r = S.validate_report(fixb_watch, FIX_PACK, limits=LIMITS)
check("E23 withheld plan as WATCH with the reason validates",
      r["status"] == "valid" and r["counts"]["validated"] == 1)

sell = fix_report()
sell["proposals"][0]["action"] = "SELL"
check("E24 sell/short proposals refused (C3 long-only)",
      "shorts-not-authorized" in S.validate_report(sell, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])
short = fix_report()
short["proposals"][0]["action"] = "SHORT"
check("E25 SHORT action refused",
      "shorts-not-authorized" in S.validate_report(short, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])

conf = fix_report()
conf["confidence"] = 62.0
check("E26 numeric report confidence refused (C4 calibration-unresolved)",
      S.validate_report(conf, FIX_PACK, limits=LIMITS)["reason"]
      == "calibration-unresolved")
pconf = fix_report()
pconf["proposals"][0]["confidence"] = 62
check("E27 numeric proposal confidence withheld (C4)",
      "calibration-unresolved" in S.validate_report(pconf, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])

cash = fix_report()
cash["posture"] = "Cash"
cash["proposals"] = []
check("E28 Cash posture with no proposals is valid",
      S.validate_report(cash, FIX_PACK, limits=LIMITS)["status"] == "valid")
cashbuy = fix_report()
cashbuy["posture"] = "Cash"
check("E29 Cash posture with a BUY is a posture conflict",
      S.validate_report(cashbuy, FIX_PACK, limits=LIMITS)["reason"] == "posture-conflict")

sup = fix_report()
sup["suppress_signals"] = True
check("E30 suppression vocabulary refused (no suppression default)",
      S.validate_report(sup, FIX_PACK, limits=LIMITS)["reason"]
      == "execution-not-authorized")
sup2 = fix_report()
sup2["proposals"][0]["conflict"] = "suppress the signal"
check("E31 suppression in a value refused",
      S.validate_report(sup2, FIX_PACK, limits=LIMITS)["reason"]
      == "execution-not-authorized")

pos = fix_report()
pos["positions"] = [{"symbol": "FIXA", "candidate_id": "C1", "verdict": "HOLD",
                     "rule": "existing exit policy", "stop": 90.0}]
check("E32 position mutation (stop) refused",
      any("position-mutation-refused" in x
          for x in S.validate_report(pos, FIX_PACK, limits=LIMITS)
          ["positions"]["reasons"]))
pos2 = fix_report()
pos2["positions"] = [{"symbol": "FIXA", "candidate_id": "C1", "verdict": "SELL",
                      "rule": "x"}]
check("E33 position verdict must be HOLD/TRAIL/TRIM/EXIT (long-only review)",
      any("bad-verdict" in x for x in S.validate_report(pos2, FIX_PACK, limits=LIMITS)
          ["positions"]["reasons"]))

trig = fix_report()
trig["watch_triggers"] = [{"symbol": "FIXA", "candidate_id": "C1", "level": 999.0,
                           "direction": "above", "cites": ["C1"]}]
check("E34 trigger level must equal an engine level",
      any("modified-level" in x for x in S.validate_report(trig, FIX_PACK, limits=LIMITS)
          ["watch_triggers"]["reasons"]))
trig2 = fix_report()
trig2["watch_triggers"] = [{"symbol": "FIXA", "candidate_id": "C1", "level": 100.0,
                            "direction": "above", "cites": ["C1"]}]
check("E35 valid trigger (engine pivot) accepted",
      S.validate_report(trig2, FIX_PACK, limits=LIMITS)["watch_triggers"]["status"]
      == "ok")

unk = fix_report()
unk["proposals"][0]["candidate_id"] = "C99"
unk["proposals"][0]["symbol"] = "NOPE"
check("E36 unknown candidate withheld",
      "unknown-candidate" in S.validate_report(unk, FIX_PACK, limits=LIMITS)
      ["withheld_proposals"][0]["reasons"])
extra = fix_report()
extra["notes"] = "x"
check("E37 unknown report key refused (schema)",
      S.validate_report(extra, FIX_PACK, limits=LIMITS)["reason"] == "schema")
many = fix_report()
many["proposals"] = [fix_report()["proposals"][0]] * 6
check("E38 more than five proposals refused (size-limit)",
      S.validate_report(many, FIX_PACK, limits=LIMITS)["reason"] == "size-limit")

# no-echo: a withheld proposal's numbers never appear in the result
noecho = fix_report()
noecho["proposals"][0].update({"shares": 450, "risk_inr": 3600.0,
                               "size_multiplier": 1.2})
wh_json = json.dumps(S.validate_report(noecho, FIX_PACK, limits=LIMITS)
                     ["withheld_proposals"])
check("E39 withheld proposal numbers are never echoed",
      "3600" not in wh_json and "450" not in wh_json and "1.2" not in wh_json)

# ---------------------------------------------------------------------------
# F. No model call / no network
# ---------------------------------------------------------------------------

for fname in ("s69_analyst_pack.py", "s69_build_sample.py"):
    src = (HERE / fname).read_text(encoding="utf-8")
    forbidden = [
        ("network import", r"\bimport\s+(?:socket|urllib|requests|http|subprocess|ctypes|multiprocessing)\b"),
        ("network from-import", r"\bfrom\s+(?:socket|urllib|requests|http|subprocess|ctypes|multiprocessing)\b"),
        ("dynamic code", r"\b(?:eval|exec)\s*\("),
        ("os shell", r"\bos\.(?:system|popen)\b"),
        ("subprocess use", r"\bsubprocess\."),
        ("timer/sleep", r"\b(?:threading|Timer|time\.sleep)\b"),
    ]
    hits = [(n, m.group(0)) for n, pat in forbidden
            for m in re.finditer(pat, src, re.IGNORECASE)]
    check("F1 %s contains no network/child-process/dynamic-code primitives" % fname,
          not hits, json.dumps(hits)[:200])

mod_src = (HERE / "s69_analyst_pack.py").read_text(encoding="utf-8")
check("F2 the module performs no file I/O (no open/read_text/write_text)",
      not re.search(r"\bopen\s*\(", mod_src)
      and ".read_text(" not in mod_src and ".write_text(" not in mod_src)
check("F3 request_call is invoked exactly once (the refusal helper)",
      mod_src.count("request_call(") == 1)  # only inside model_call_refusal

dec_off = S.model_call_refusal()
check("F4 model call with the recorded default record is refused: off",
      dec_off["status"] == "refused" and dec_off["reason"] == "off"
      and dec_off["admitted"] is False and dec_off["provider_admitted"] is False)
bad_prov = dcopy(S66.default_record())
bad_prov["provider_admitted"] = True
check("F5 a record claiming provider admission is refused (S-66 rule inherited)",
      S.model_call_refusal(record=bad_prov)["reason"] == "provider-admission-refused")

# ---------------------------------------------------------------------------
# G. Privacy redaction reuse from S-66
# ---------------------------------------------------------------------------

check("G1 privacy functions are the S-66 gate's own (reuse, not a fork)",
      S.S66 is S66 and S.canonical_json is S66.canonical_json
      and S.sha256_hex is S66.sha256_hex)
off_ser = S.serialize_pack_for_model(S66.default_record(), FIX_PACK)
check("G2 OFF serializes nothing",
      off_ser["status"] == "refused" and off_ser["reason"] == "off"
      and off_ser["serialized"] == {} and off_ser["canonical"] is None)
stub = dcopy(S66.default_record())
stub["mode"] = "stub"
ser = S.serialize_pack_for_model(stub, FIX_PACK)
red_keys = sorted(r["key"] for r in ser["redacted"])
check("G3 stub: capital/risk + positions classes redacted by default",
      ser["status"] == "ready" and red_keys == ["position_detail", "risk_state"]
      and ser["counts"]["fields_in"] == 3 and ser["counts"]["fields_out"] == 1
      and ser["counts"]["redacted"] == 2)
stub2 = dcopy(stub)
stub2["privacy"]["authorizations"][S66.CLASS_CAPITAL] = True
stub2["privacy"]["allowed_input_classes"] = ["public", S66.CLASS_CAPITAL]
ser2 = S.serialize_pack_for_model(stub2, FIX_PACK)
check("G4 explicit capital authorization serializes the risk class only",
      ser2["status"] == "ready" and "risk_state" in ser2["serialized"]
      and [r["key"] for r in ser2["redacted"]] == ["position_detail"])
leaky = dcopy(FIX_PACK)
leaky["regime"]["fields"]["regime"] = FAKE_BEARER
ser3 = S.serialize_pack_for_model(stub, leaky)
check("G5 secret-like content refuses the whole payload",
      ser3["status"] == "refused" and ser3["reason"] == "secret-pattern"
      and ser3["serialized"] == {})
check("G6 no value echo for secret hits",
      "FAKETOKEN" not in json.dumps(ser3) and ser3["canonical"] is None
      and [h["key"] for h in ser3["secret_hits"]] == ["analyst_pack"])
check("G7 the pack is public-only by construction (risk_state classes named)",
      FIX_PACK["boundaries"]["privacy_class"] == "public"
      and FIX_PACK["risk_state"]["position_detail"]["class"] == S66.CLASS_POSITIONS)

# ---------------------------------------------------------------------------
# H. Independent numeric recomputation (engine ports)
# ---------------------------------------------------------------------------

check("H1 Moves key = rs63Pctile * min(rvol20, 4), capped",
      S.moves_key({"rs63Pctile": 99.7, "rvol20": 6.95}) == 398.8
      and S.moves_key({"rs63Pctile": 50.0, "rvol20": 10.0}) == 200.0)
tm = S.theme_sort_metric({"groupRs": 2.0, "medianRel63d": 3.0, "breadth": 60.0,
                          "themeRvol": 1.4})
check("H2 theme sort metric recomputes by hand (7.7)",
      abs(tm - 7.7) < 1e-9, str(tm))
check("H3 JS null-breadth parity (null - 50 = -50, x0.05)",
      abs(S.theme_sort_metric({"groupRs": 0.0, "medianRel63d": 0.0,
                               "breadth": None, "themeRvol": 1.0}) + 2.5) < 1e-9)
g = S.engine_gate_status
check("H4 gate: T2T/BE series withheld", g({"isT2T": True, "series": "BE"})["withheld"])
check("H5 gate: 2% band withheld",
      g({"circuitBand": "2%", "series": "EQ"})["withheld"]
      and g({"hazards": ["CIRCUIT_2PCT"], "series": "EQ"})["withheld"])
check("H6 gate: reported collar withheld",
      g({"circuit": "COLLAR_2PCT", "series": "EQ"})["withheld"]
      and g({"circuit": "UC_RISK", "series": "EQ"})["withheld"]
      and g({"circuit": "LC_RISK", "series": "EQ"})["withheld"])
check("H7 gate: CIRCUIT_LADDER alone is NOT a refusal (informational hazard)",
      not g({"circuit": "NONE", "circuitBand": "20%", "hazards": ["CIRCUIT_LADDER"],
             "series": "EQ", "adtvCr": 5.0, "adr20": 4.0, "clRange": 0.7,
             "rvol20": 2.0, "setups": ["BASE_ON_BASE"]})["withheld"])
check("H8 gate: turnover floor + ADR floor + close range + volume conditioning",
      g({"adtvCr": 2.0, "series": "EQ"})["withheld"]
      and g({"adtvCr": 25.0, "adr20": 1.0, "series": "EQ"})["withheld"]
      and g({"adtvCr": 5.0, "adr20": 4.0, "clRange": 0.4, "series": "EQ"})["withheld"]
      and g({"adtvCr": 5.0, "adr20": 4.0, "clRange": 0.7, "rvol20": 1.0,
             "setups": ["IPO_BREAKOUT"], "series": "EQ"})["withheld"]
      and g({"adtvCr": 5.0, "adr20": 4.0, "clRange": 0.7, "rvol20": 1.0,
             "setups": ["MA_PULLBACK"], "series": "EQ"})["withheld"])
check("H9 gate: null ADTV is unclassified, not refused",
      not g({"adtvCr": None, "series": "EQ", "setups": ["BASE_ON_BASE"]})["withheld"])
check("H10 sizing: liquidity cap can bind (small ADTV)",
      S.engine_sizing(clean_row("L", adtvCr=0.10), LIMITS)["inputs"]["shares_liquidity"]
      == 100)  # 0.1 Cr = 1e6; 1% = 1e4; /100 = 100 sh
check("H11 sizing: refused when no engine levels",
      S.engine_sizing({"planPivot": None, "planStop": None}, LIMITS)["reason"]
      == "no-engine-levels")

# ---------------------------------------------------------------------------
# I. Authorized limits schema (no fallback account values)
# ---------------------------------------------------------------------------

check("I1 valid limits record passes", S.limits_schema_error(LIMITS) is None)
check("I2 capital <= 0 refused", S.limits_schema_error(limits(capital=0.0))[0] == "schema")
check("I3 risk_pct outside 0.1-10 refused",
      S.limits_schema_error(limits(risk_pct=11.0))[0] == "schema")
check("I4 max_new_trades must be a positive integer",
      S.limits_schema_error(limits(max_new_trades=0))[0] == "schema"
      and S.limits_schema_error(limits(max_new_trades=2.5))[0] == "schema")
check("I5 missing/unknown keys refused",
      S.limits_schema_error({"schema": S.SCHEMA_LIMITS})[0] == "schema"
      and S.limits_schema_error(dict(LIMITS, extra=1))[0] == "schema")
check("I6 label must state AUTHORIZED (not a fallback)",
      S.limits_schema_error(limits(label="defaults"))[0] == "schema")
check("I7 boolean masquerading as a number refused",
      S.limits_schema_error(limits(capital=True))[0] == "schema")

# ---------------------------------------------------------------------------
# J. Build with authorized limits (engine shares are a separate field)
# ---------------------------------------------------------------------------

FIX_PACK_L = S.build_pack(dcopy(FIX_PAYLOAD), candles_of(["FIXA", "FIXB"]),
                          "2026-10-01", "2026-10-05", artifact="fixture (test/replay)",
                          buffer_sha="fixture-buffer", limits=LIMITS)
c1l = FIX_PACK_L["candidates"][0]
check("J1 with limits: engine shares derived (375 / Rs 3000), plan fields untouched",
      c1l["engine_plan"]["shares"] == 375 and c1l["engine_plan"]["risk_inr"] == 3000.0
      and c1l["engine_plan"]["entry"] == 100.0 and c1l["engine_plan"]["stop"] == 92.0
      and c1l["engine_plan"]["sizing"]["status"] == "present")
c2l = FIX_PACK_L["candidates"][1]
check("J2 with limits: a no-levels candidate keeps null shares (no fabrication)",
      c2l["engine_plan"]["shares"] is None)
check("J3 limits change the pack content and the hash (recorded, not silent)",
      FIX_PACK_L["pack_hash"] != FIX_PACK["pack_hash"])
check("J4 pack with limits still validates", S.validate_pack(FIX_PACK_L)["status"] == "valid")

# Sample-pack report: engine levels + withheld plan over REAL data
if sample is not None:
    samp_rep = {"schema": S.SCHEMA_REPORT, "pack_hash": sample["pack_hash"],
                "generated_date": "2026-10-05", "posture": "Selective",
                "market_read": {"text": "BEAR; five clean plans.", "cites": ["RG"]},
                "proposals": [
                    {"symbol": "DPABHUSHAN", "candidate_id": "C1", "action": "BUY",
                     "entry_style": "E3", "entry": 1488.8, "stop": 1290.0,
                     "target": 2164.84, "size_multiplier": None, "shares": None,
                     "risk_inr": None, "thesis": [{"text": "Base.", "cites": ["C1"]}],
                     "invalidation": "below 1290.0", "conflict": None,
                     "confidence": S.CONFIDENCE_TOKEN},
                    {"symbol": "SHARDUL", "candidate_id": "C2", "action": "BUY",
                     "entry_style": "E3", "entry": 56.4, "stop": 53.02,
                     "target": 66.0, "size_multiplier": None, "shares": None,
                     "risk_inr": None, "thesis": [], "confidence": S.CONFIDENCE_TOKEN},
                ], "positions": [], "risk_budget": None, "watch_triggers": [],
                "confidence": S.CONFIDENCE_TOKEN}
    r = S.validate_report(samp_rep, sample, limits=None)
    check("J5 sample report: clean BUY validates, withheld-plan BUY is withheld",
          r["counts"]["validated"] == 1 and r["counts"]["withheld"] == 1
          and r["withheld_proposals"][0]["reasons"] == ["withheld-plan-cannot-buy"],
          json.dumps(r)[:300])

# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

passed = sum(1 for _, ok, _ in RESULTS if ok)
failed = [(n, d) for n, ok, d in RESULTS if not ok]
for n, ok, d in RESULTS:
    if not ok:
        print("FAIL %s" % n + (" :: %s" % d if d else ""))
print("\n%s %d/%d" % ("PASS" if not failed else "FAIL", passed, len(RESULTS)))
sys.exit(0 if not failed else 1)
