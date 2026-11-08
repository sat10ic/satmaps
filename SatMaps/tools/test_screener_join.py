# tools/test_screener_join.py - acceptance for the screener.in fundamentals crosswalk (PHASE 2c, TDD).
# Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_screener_join.py
# Plain script (no pytest). Exits 1 on any failure.
#
# What it locks:
#   1. cohort crosswalk match count >= 26/32 (matched pairs printed)
#   2. every cohort symbol is either matched or listed in `unmatched` - never dropped silently
#   3. every unmatched entry carries name + reason (and closest screener candidates for hand-fill)
#   4. BAFNAPH row present, matched_name == 'Bafna Pharma.', cmp/pe/roce/mcap non-null, cap_tier == 'Micro'
#   5. eps_ttm == round(cmp/pe, 2) whenever pe is a non-zero number; None otherwise (never invented from np_qtr)
#   6. cap_tier rule honoured on every row that has mcap_cr
#   7. ledger labels present on every row (source / snapshot / status)
#   8. no key drift: exactly the spec'd per-symbol keys
#   9. determinism: build() twice -> identical canonical JSON; file on disk == build() output
#  10. matched screener rows are unique across symbols; values trace back to the source row
import difflib
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

P = F = 0
def ok(cond, msg):
    global P, F
    print((' [PASS] ' if cond else ' [FAIL] ') + str(msg))
    P += bool(cond)
    F += (not cond)

SPEC_KEYS = {
    'cmp', 'pe', 'eps_ttm', 'mcap_cr', 'cap_tier', 'div_yield', 'roce',
    'np_qtr_cr', 'qtr_np_var_pct', 'sales_qtr_cr', 'qtr_sales_var_pct',
    'matched_name', 'source', 'snapshot', 'status',
}
HAND_CHECK = ['BAFNAPH', 'GCSL', 'SANSERA', 'SSWL', 'SETL']


def tier_of(m):
    if m is None:
        return None
    if m >= 50000:
        return 'Mega'
    if m >= 17000:
        return 'Large'
    if m >= 5000:
        return 'Mid'
    if m >= 1000:
        return 'Small'
    return 'Micro'


# ---- 0. module import (RED here before the builder exists) --------------------
try:
    bld = importlib.import_module('build_screener_fundamentals')
    ok(True, 'tools/build_screener_fundamentals.py importable')
except Exception as exc:  # noqa: BLE001
    ok(False, 'tools/build_screener_fundamentals.py importable (%s: %s)' % (type(exc).__name__, exc))
    print('\nSCREENER JOIN: %d PASSED, %d FAILED' % (P, F))
    sys.exit(1)

# ---- 1. cohort ----------------------------------------------------------------
cohort = bld.parse_cohort()
ok(len(cohort) == 32 and len(set(cohort)) == 32, 'COHORT parsed from tools/build_rts_histories.py = 32 unique symbols (%d)' % len(cohort))

out = bld.build()
syms = out.get('symbols', {})
unmatched = out.get('unmatched', [])
matched_syms = sorted(syms.keys())

# ---- 2. match count + printed pairs ------------------------------------------
print('\n--- matched pairs (%d/%d) ---' % (len(matched_syms), len(cohort)))
for s in matched_syms:
    print('  %-12s -> %s' % (s, syms[s]['matched_name']))
ok(len(matched_syms) >= 26, 'crosswalk matched >= 26/32 (got %d/32)' % len(matched_syms))

# ---- 3. no silent drops ------------------------------------------------------
covered = set(matched_syms) | set(u['symbol'] for u in unmatched)
ok(covered == set(cohort), 'every cohort symbol matched or listed in unmatched (covered %d/32, silent drops: %s)'
   % (len(covered), sorted(set(cohort) - covered)))
ok(len(unmatched) == len(cohort) - len(matched_syms), 'unmatched list length agrees with the match count (%d)' % len(unmatched))
ok(all(u.get('name') and str(u.get('reason', '')).strip() for u in unmatched),
   'every unmatched entry carries name + non-empty reason')
ok(all(isinstance(u.get('closest'), list) and len(u['closest']) >= 1 for u in unmatched),
   'every unmatched entry lists closest screener names for hand-fill')

# ---- 4. BAFNAPH hand-check row ----------------------------------------------
b = syms.get('BAFNAPH')
ok(b is not None, 'BAFNAPH row present')
if b:
    ok(b['matched_name'] == 'Bafna Pharma.', "BAFNAPH matched_name == 'Bafna Pharma.' (got %r)" % b['matched_name'])
    ok(all(b[k] is not None for k in ('cmp', 'pe', 'roce', 'mcap_cr')), 'BAFNAPH cmp/pe/roce/mcap non-null (%s)' % {k: b[k] for k in ('cmp', 'pe', 'roce', 'mcap_cr')})
    ok(b['eps_ttm'] is not None and abs(b['eps_ttm'] - round(b['cmp'] / b['pe'], 2)) < 1e-9,
       'BAFNAPH eps_ttm == round(cmp/pe, 2) (%s == %s)' % (b['eps_ttm'], round(b['cmp'] / b['pe'], 2)))
    ok(b['cap_tier'] == 'Micro', "BAFNAPH cap_tier == 'Micro' at mcap %s Cr (got %s)" % (b['mcap_cr'], b['cap_tier']))

# ---- 5. eps rule, tier rule, labels, keys -----------------------------------
bad_eps = []
bad_tier = []
bad_keys = []
bad_labels = []
for s, r in syms.items():
    pe, cmp_v = r['pe'], r['cmp']
    if pe is not None and pe != 0:
        if not (r['eps_ttm'] is not None and abs(r['eps_ttm'] - round(cmp_v / pe, 2)) < 1e-9):
            bad_eps.append((s, cmp_v, pe, r['eps_ttm']))
    elif r['eps_ttm'] is not None:
        bad_eps.append((s, cmp_v, pe, r['eps_ttm']))
    if r['cap_tier'] != tier_of(r['mcap_cr']):
        bad_tier.append((s, r['mcap_cr'], r['cap_tier']))
    if set(r.keys()) != SPEC_KEYS:
        bad_keys.append((s, sorted(set(r.keys()) ^ SPEC_KEYS)))
    if r['source'] != bld.SOURCE_LABEL or r['snapshot'] != bld.SNAPSHOT or r['status'] != bld.STATUS:
        bad_labels.append(s)

ok(not bad_eps, 'eps_ttm is always cmp/pe when pe is non-zero, else null - never invented (%d bad: %s)' % (len(bad_eps), bad_eps[:3]))
ok(not bad_tier, 'cap_tier follows the 50k/17k/5k/1k rule on every row (%d bad: %s)' % (len(bad_tier), bad_tier[:3]))
ok(not bad_keys, 'per-symbol keys match the spec exactly (%d bad: %s)' % (len(bad_keys), bad_keys[:3]))
ok(not bad_labels, 'source/snapshot/status labels on every row (bad: %s)' % bad_labels[:3])
ok(out.get('snapshot') == '2026-09-14' and 'UNCALIBRATED' in json.dumps(out.get('status', '')),
   'top-level snapshot 2026-09-14 + UNCALIBRATED status (%s / %s)' % (out.get('snapshot'), out.get('status')))
ok('cap_tier_rule' in out and '50000' in out['cap_tier_rule'], 'top-level cap_tier_rule documented with the rule')

# ---- 6. no two symbols share one screener row; values trace to source --------
names = [r['matched_name'] for r in syms.values()]
ok(len(names) == len(set(names)), 'no screener row is claimed twice (%d rows for %d symbols)' % (len(set(names)), len(names)))
src_rows = {str(r['company']).strip(): r for r in bld.load_screener()}
trace_bad = []
for s in list(syms)[:12]:
    row = src_rows.get(syms[s]['matched_name'])
    if row is None or bld.to_float(row['cmp']) is None:
        continue
    if syms[s]['cmp'] != bld.to_float(row['cmp']):
        trace_bad.append((s, syms[s]['cmp'], row['cmp']))
ok(not trace_bad, 'cmp traces back to the source row (non-packed rows; %d mismatches)' % len(trace_bad))

# ---- 7. determinism ----------------------------------------------------------
a = json.dumps(bld.build(), sort_keys=True, ensure_ascii=False)
c = json.dumps(bld.build(), sort_keys=True, ensure_ascii=False)
ok(a == c, 'double build() in-process is identical (deterministic core)')
path = os.path.join(ROOT, 'design', 'data', 'screener_fundamentals.json')
ok(os.path.exists(path), 'design/data/screener_fundamentals.json exists')
if os.path.exists(path):
    on_disk = json.load(open(path, encoding='utf-8'))
    ok(json.dumps(on_disk, sort_keys=True, ensure_ascii=False) == a,
       'file on disk equals a fresh build (artifact is current, no stale bytes)')

# ---- 8. hand-check print -----------------------------------------------------
print('\n--- HAND-CHECK PAIRS (parent eyeball) ---')
for s in HAND_CHECK:
    r = syms.get(s)
    if not r:
        print('  %-10s MISSING' % s)
        continue
    print('  %-10s %-28s cmp=%-9s pe=%-8s eps_ttm=%-7s mcap=%-10s tier=%-6s roce=%-7s npvar=%-8s svar=%s'
          % (s, r['matched_name'], r['cmp'], r['pe'], r['eps_ttm'], r['mcap_cr'], r['cap_tier'],
             r['roce'], r['qtr_np_var_pct'], r['qtr_sales_var_pct']))
print('  (unmatched: %s)' % ', '.join('%s [%s]' % (u['symbol'], u['name']) for u in unmatched))

print('\nSCREENER JOIN: %d PASSED, %d FAILED' % (P, F))
sys.exit(1 if F else 0)
