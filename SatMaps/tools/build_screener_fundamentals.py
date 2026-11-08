# tools/build_screener_fundamentals.py - crosswalk the Tradetm screener.in market scrape onto the 32-name RTS cohort
# and emit design/data/screener_fundamentals.json (data-only slice: no UI, no prototype files).
# Attribution-ID: attr-satmaps-screener-fundamentals-20260920-161
#
# SOURCE  : C:/Users/satta/Downloads/Tradetm/screener_data/screener_all_stocks.json
#           a LIST of 5,266 dicts, snapshot 2026-09-14, screener.in market page (company NAMES only - no NSE codes).
#           KNOWN SOURCE DEFECT (verified against the .xlsx twin, same defect in both files):
#             * 2,484 rows carry ONE packed whitespace-joined string in `cmp` and empty numeric fields;
#               where the string has exactly 9 tokens the documented column order is recoverable and
#               was validated (555/612 joinable rows: token[2] == market_cap within +-10% of an independent
#               mcap source, Tradetm stock_industry_map_resolved.csv, dated 2026-09-18).
#               Fewer than 9 tokens => the missing position is NOT knowable => only `cmp` is recovered.
#             * 517 rows are numerically blank in both twins -> every value null + reason (never invented).
#
# COHORT  : COHORT = [...] is PARSED from tools/build_rts_histories.py (single source of truth, 32 NSE symbols).
# CROSSWALK: normalized-name match (lowercase; '&'->and; punctuation stripped; Ltd/Limited/Co/Company/Pvt/The dropped;
#           spaces collapsed) on TOKEN sequences, screener token == alias token or one is a prefix of the other
#           (<=2-char screener tokens may be initials, e.g. 'T B Z' -> Tribhovandas Bhimji Zaveri), all screener
#           tokens must consume alias tokens IN ORDER, single-token matches only for single-token aliases.
#           ALIASES below expands each NSE symbol to its full company name(s) so truncation/abbreviation still joins.
#           Alias provenance: Tradetm/bananapatterns-audit/fresh/identity_join.csv + stock_industry_map_resolved.csv
#           (read-only; NOT a runtime dependency - the table is baked in here).
#           Matching is deterministic and unique: a tie at the top score = no match (hand-fill later).
# VALUES  : eps_ttm = cmp / pe when pe is a non-zero number, else null. EPS is NEVER derived from np_qtr (no shares).
#           cap_tier on market_cap Cr: >=50000 Mega | >=17000 Large | >=5000 Mid | >=1000 Small | else Micro.
# LEDGER  : every value is a 2026-09-14 snapshot, UNCALIBRATED, display-only. Nothing here is a trigger.
import ast
import difflib
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SOURCE_FILE = 'C:/Users/satta/Downloads/Tradetm/screener_data/screener_all_stocks.json'
SOURCE_LABEL = 'screener.in market scrape (Tradetm) via Tradetm/screener_data'
SNAPSHOT = '2026-09-14'
STATUS = 'snapshot \u00b7 UNCALIBRATED'
CAP_TIER_RULE = ('mcap_cr >= 50000 Mega | >= 17000 Large | >= 5000 Mid | >= 1000 Small | else Micro '
                 '(thresholds are desk convention for the 2026-09-14 snapshot; UNCALIBRATED)')
NUM_FIELDS = ['cmp', 'pe', 'market_cap', 'div_yield', 'np_qtr', 'qtr_profit_var', 'sales_qtr', 'qtr_sales_var', 'roce']
DROP_TOKENS = {'ltd', 'limited', 'co', 'company', 'pvt', 'private', 'the'}

# NSE symbol -> full company name(s). Hand-known pairs + provenance above. Extra names may be appended
# (a row may list several candidates) without touching the matcher.
ALIASES = {
    'MENONBE': ['Menon Bearings Limited'],
    'SSWL': ['Steel Strips Wheels Limited'],
    'VELJAN': ['Veljan Denison Limited'],
    'SANSERA': ['Sansera Engineering Limited'],
    'SHARDUL': ['Shardul Securities Limited'],
    'SHAREINDIA': ['Share India Securities Limited'],
    'ALMONDZ': ['Almondz Global Securities Limited'],
    'GCSL': ['Gretex Corporate Services Limited'],
    'UNIVASTU': ['Univastu India Limited'],
    'WELENT': ['Welspun Enterprises Limited'],
    'SETUINFRA': ['Setubandhan Infrastructure Limited'],
    'IL&FSENGG': ['IL&FS Engineering and Construction Company Limited'],
    'TBZ': ['Tribhovandas Bhimji Zaveri Limited'],
    'BLUESTONE': ['BlueStone Jewellery and Lifestyle Limited'],
    'DPABHUSHAN': ['D. P. Abhushan Limited'],
    'UNIVPHOTO': ['Universus Photo Imagings Limited'],
    'VIJIFIN': ['Viji Finance Limited'],
    'TFCILTD': ['Tourism Finance Corporation of India Limited'],
    'PAISALO': ['Paisalo Digital Limited'],
    'TAMBOLIIN': ['Tamboli Industries Limited'],
    'CALSOFT': ['California Software Company Limited'],
    'SUBEXLTD': ['Subex Limited'],
    '3IINFOLTD': ['3i Infotech Limited'],
    '63MOONS': ['63 moons technologies limited'],
    'KABRAEXTRU': ['Kabra Extrusion Technik Limited'],
    'SETL': ['Standard Engineering Technology Limited'],
    'MACPOWER': ['Macpower CNC Machines Limited'],
    'CYIENTDLM': ['Cyient DLM Limited'],
    'INDSWFTLAB': ['Ind-Swift Laboratories Limited'],
    'MOREPENLAB': ['Morepen Laboratories Limited'],
    'BAFNAPH': ['Bafna Pharmaceuticals Limited'],
    'VALIANTLAB': ['Valiant Laboratories Limited'],
}


# --------------------------------------------------------------------------- helpers
def to_float(v):
    """Numeric string -> float; '' / junk / None -> None."""
    if v is None:
        return None
    s = str(v).strip().replace(',', '')
    if s == '':
        return None
    try:
        return float(s)
    except ValueError:
        return None


def norm_tokens(name):
    s = str(name).lower().replace('&', ' and ')
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return [t for t in s.split() if t not in DROP_TOKENS]


def compact(name):
    return ''.join(norm_tokens(name))


def parse_cohort():
    """Read COHORT = [...] verbatim from tools/build_rts_histories.py (one writer owns it)."""
    p = os.path.join(HERE, 'build_rts_histories.py')
    src = open(p, encoding='utf-8').read()
    m = re.search(r'^COHORT\s*=\s*(\[[^\]]*\])', src, re.M | re.S)
    if not m:
        raise RuntimeError('COHORT literal not found in %s' % p)
    return list(ast.literal_eval(m.group(1)))


def load_screener(path=SOURCE_FILE):
    with open(path, encoding='utf-8') as f:
        rows = json.load(f)
    if not isinstance(rows, list):
        raise RuntimeError('screener source is not a list: %r' % type(rows))
    return rows


def _tok_ok(screener_tok, alias_tok):
    """Can a screener token consume an alias token?

    screener.in truncates + abbreviates company names, so:
      * equal                                   ('morepen' == 'morepen')
      * screener token is a truncation prefix   ('enginee' -> 'engineering')
      * alias token is a truncation prefix      ('dlm' consumes 'dlm')
      * <=2-char screener token = initialism    ('T B Z' -> Tribhovandas Bhimji Zaveri)
      * shared 3-char stem abbreviation, >=4 chars ('labs' -> 'laboratories', 'industri' -> 'industries')
    Order is enforced by the caller: every screener token must consume alias tokens IN ORDER, which keeps
    accidental joins out (e.g. 'Steel Strips Inf' cannot match 'Steel Strips Wheels Limited').
    """
    if screener_tok == alias_tok:
        return True
    if len(screener_tok) <= 2:
        return alias_tok.startswith(screener_tok)
    if alias_tok.startswith(screener_tok):
        return True
    if len(alias_tok) >= 3 and screener_tok.startswith(alias_tok):
        return True
    # tail abbreviation: shorter token differs from the longer only in its final character
    # ('labs' -> 'laboratories'; NOT 'uniparts' -> 'univastu', which shares only a 3-char stem)
    shorter, longer = (screener_tok, alias_tok) if len(screener_tok) <= len(alias_tok) else (alias_tok, screener_tok)
    if len(shorter) >= 4 and longer.startswith(shorter[:-1]):
        return True
    return False


def match_score(screener_name, alias_name):
    """0 = no match. >=1 = number of alias tokens consumed in order (all screener tokens must consume)."""
    st, at = norm_tokens(screener_name), norm_tokens(alias_name)
    if not st or not at:
        return 0
    i, matched = 0, 0
    for tok in st:
        while i < len(at) and not _tok_ok(tok, at[i]):
            i += 1
        if i == len(at):
            return 0
        matched += 1
        i += 1
    if matched >= 2:
        return matched
    # a single screener token may only claim a single-token alias, and only by exact compact equality
    if matched == 1 and len(at) == 1 and compact(screener_name) == compact(alias_name):
        return 1
    return 0


def split_row(row):
    """-> (values dict of 9 floats/None, alignment label, list of reasons)."""
    raw_cmp = str(row.get('cmp', '')).strip()
    vals = {k: to_float(row.get(k)) for k in NUM_FIELDS}
    reasons = []
    if raw_cmp == '':
        if all(v is None for v in vals.values()):
            return {'cmp': None, **{k: None for k in NUM_FIELDS[1:]}}, 'blank', \
                   ['screener row numerically blank (all 9 value fields empty) - no values to carry']
        return vals, 'aligned', reasons
    toks = raw_cmp.split()
    if len(toks) == 1:
        return vals, 'aligned', reasons
    # packed row: the scrape joined the 9 columns into `cmp`
    if len(toks) == 9:
        packed = [to_float(t) for t in toks]
        return dict(zip(NUM_FIELDS, packed)), 'packed-9', \
               ['source scrape packed 9 values into `cmp` (column shift); order recovered as '
                'cmp,pe,mcap,div,np,qtr_profit_var,sales,qtr_sales_var,roce (validated vs independent mcap source)']
    return ({'cmp': to_float(toks[0]), **{k: None for k in NUM_FIELDS[1:]}}, 'packed-%d' % len(toks),
            ['source scrape packed %d values into `cmp` (column shift) with an unknowable gap - only cmp recovered'
             % len(toks)])


def cap_tier(mcap_cr):
    if mcap_cr is None:
        return None, ['market_cap empty in the 2026-09-14 scrape row - cap_tier not assignable']
    if mcap_cr >= 50000:
        return 'Mega', []
    if mcap_cr >= 17000:
        return 'Large', []
    if mcap_cr >= 5000:
        return 'Mid', []
    if mcap_cr >= 1000:
        return 'Small', []
    return 'Micro', []


def _closest(name, screener_names, n=3):
    idx = {compact(x): x for x in screener_names}
    return [idx.get(k) or k for k in difflib.get_close_matches(compact(name), list(idx.keys()), n=n, cutoff=0.45)]


def crosswalk(cohort, rows):
    """-> (matches {sym: (row, score, alias)}, unmatched [{symbol, name, reason, closest}])."""
    screener_names = [str(r.get('company', '')).strip() for r in rows]
    matches, unmatched = {}, []
    for sym in cohort:
        aliases = ALIASES.get(sym) or []
        scored = []
        for row in rows:
            best = max((match_score(row.get('company', ''), a) for a in aliases), default=0)
            if best:
                scored.append((best, str(row.get('company', '')).strip(), row))
        scored.sort(key=lambda x: (-x[0], x[1]))
        if scored:
            top = scored[0][0]
            winners = [x for x in scored if x[0] == top]
            if len(winners) == 1:
                matches[sym] = (winners[0][2], top, aliases[0] if aliases else '')
                continue
            unmatched.append({
                'symbol': sym,
                'name': ALIASES.get(sym, [''])[0],
                'reason': 'ambiguous: %d screener names tie at score %d (%s) - resolve by hand before joining'
                          % (len(winners), top, ', '.join(w[1] for w in winners)),
                'closest': [w[1] for w in winners],
            })
            continue
        unmatched.append({
            'symbol': sym,
            'name': (ALIASES.get(sym) or [''])[0],
            'reason': ('no screener.in row in the 2026-09-14 scrape (5,266 names) matches this company - '
                       'absent from the scraped market pages; hand-fill ALIASES if it appears under another name'),
            'closest': _closest(ALIASES.get(sym, [''])[0], screener_names),
        })
    return matches, unmatched


def build():
    cohort = parse_cohort()
    rows = load_screener()
    matches, unmatched = crosswalk(cohort, rows)
    symbols, gaps, flags = {}, [], []
    for sym in cohort:
        hit = matches.get(sym)
        if not hit:
            continue
        row, _score, alias = hit
        vals, alignment, reasons = split_row(row)
        tier, tier_reasons = cap_tier(vals['market_cap'])
        if not reasons and not tier_reasons:
            reasons = []
        reasons = reasons + tier_reasons
        cmp_v, pe_v = vals['cmp'], vals['pe']
        eps_ttm = None
        if cmp_v is not None and pe_v is not None and pe_v != 0:
            eps_ttm = round(cmp_v / pe_v, 2)
        elif cmp_v is not None and pe_v == 0:
            reasons.append('pe = 0 in the scraped row -> eps_ttm not computable (never derived from np_qtr)')
        elif cmp_v is None:
            reasons.append('cmp empty in the scraped row -> eps_ttm not computable')
        elif pe_v is None:
            reasons.append('pe empty in the scraped row -> eps_ttm not computable')
        symbols[sym] = {
            'cmp': cmp_v,
            'pe': pe_v,
            'eps_ttm': eps_ttm,
            'mcap_cr': vals['market_cap'],
            'cap_tier': tier,
            'div_yield': vals['div_yield'],
            'roce': vals['roce'],
            'np_qtr_cr': vals['np_qtr'],
            'qtr_np_var_pct': vals['qtr_profit_var'],
            'sales_qtr_cr': vals['sales_qtr'],
            'qtr_sales_var_pct': vals['qtr_sales_var'],
            'matched_name': str(row.get('company', '')).strip(),
            'source': SOURCE_LABEL,
            'snapshot': SNAPSHOT,
            'status': STATUS,
        }
        if reasons:
            gaps.append({'symbol': sym, 'matched_name': symbols[sym]['matched_name'],
                         'alignment': alignment, 'reasons': reasons})
        if vals['div_yield'] is not None and vals['div_yield'] > 100:
            flags.append({'symbol': sym, 'matched_name': symbols[sym]['matched_name'], 'field': 'div_yield',
                          'value': vals['div_yield'],
                          'flag': 'implausible (>100%) in the source scrape row - passed through verbatim, do not use'})
        if vals['pe'] == 0 and vals['div_yield'] is not None and vals['div_yield'] > 100:
            flags.append({'symbol': sym, 'matched_name': symbols[sym]['matched_name'], 'field': 'row_alignment',
                          'value': 'pe=0 + div_yield>100%',
                          'flag': 'source row looks column-shifted (cmp is a single number, downstream fields '
                                  'implausible) - values passed through verbatim; treat this row as low confidence'})
        if alignment.startswith('packed-') and alignment != 'packed-9':
            flags.append({'symbol': sym, 'matched_name': symbols[sym]['matched_name'], 'field': 'alignment',
                          'value': alignment,
                          'flag': 'partial packed row: only cmp recovered (pe/mcap/etc. null, position unknowable)'})
    out = {
        'attribution_id': 'attr-satmaps-screener-fundamentals-20260920-161',
        'source': SOURCE_LABEL,
        'source_file': SOURCE_FILE,
        'snapshot': SNAPSHOT,
        'status': STATUS,
        'row_count': len(rows),
        'cohort_size': len(cohort),
        'matched_count': len(symbols),
        'cap_tier_rule': CAP_TIER_RULE,
        'value_semantics': 'eps_ttm = cmp / pe when pe is a non-zero number, else null; EPS is never derived from '
                           'np_qtr (no share count in this scrape). np_/sales_ values are single quarters in Cr; '
                           'qtr_*_var_pct are QoQ % from screener.in.',
        'notes': ['screener.in market scrape (Tradetm, snapshot 2026-09-14); company NAMES only - no NSE codes, so the '
                  'join is a normalized-name crosswalk (ALIASES in tools/build_screener_fundamentals.py).',
                  'SOURCE DEFECT: 2,484/5,266 rows pack all 9 values into `cmp` and 517 rows are numerically blank; '
                  '9-token packed rows are recovered in documented column order (validated against an independent mcap '
                  'source), shorter packed rows recover only cmp, blank rows carry nulls - see value_gaps.',
                  'display-only, UNCALIBRATED snapshot; no metric here is a trigger. Universe-wide crosswalk is '
                  'deferred to the nightly era (needs the full symbol<->name map).'],
        'symbols': symbols,
        'unmatched': [dict(u, closest=u['closest'][:5]) for u in sorted(unmatched, key=lambda u: u['symbol'])],
        'value_gaps': gaps,
        'quality_flags': flags,
    }
    return out


def main():
    out = build()
    path = os.path.join(ROOT, 'design', 'data', 'screener_fundamentals.json')
    blob = json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False) + '\n'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(blob)
    sha = hashlib.sha256(blob.encode('utf-8')).hexdigest()

    print('MATCHED %d/%d cohort symbols to the screener.in scrape (%d rows, snapshot %s)'
          % (out['matched_count'], out['cohort_size'], out['row_count'], SNAPSHOT))
    print('%-11s %-30s %-9s %-8s %-8s %-10s %-6s %-7s %-9s %s'
          % ('SYMBOL', 'SCREENER NAME', 'CMP', 'PE', 'EPS_TTM', 'MCAP_CR', 'TIER', 'ROCE', 'NP_VAR%', 'SALES_VAR%'))
    for sym in sorted(out['symbols']):
        r = out['symbols'][sym]
        print('%-11s %-30s %-9s %-8s %-8s %-10s %-6s %-7s %-9s %s'
              % (sym, r['matched_name'], r['cmp'], r['pe'], r['eps_ttm'], r['mcap_cr'], r['cap_tier'],
                 r['roce'], r['qtr_np_var_pct'], r['qtr_sales_var_pct']))
    print('\nUNMATCHED %d (listed with reason + closest screener names for hand-fill):' % len(out['unmatched']))
    for u in out['unmatched']:
        print('  %-11s %-45s closest=%s' % (u['symbol'], u['name'], u['closest']))
    print('\nVALUE GAPS %d / QUALITY FLAGS %d:' % (len(out['value_gaps']), len(out['quality_flags'])))
    for g in out['value_gaps']:
        print('  %-11s %s' % (g['symbol'], '; '.join(g['reasons'])[:150]))
    print('\nHAND-CHECK PAIRS (eyeball these):')
    for sym in ['BAFNAPH', 'GCSL', 'SANSERA', 'SSWL', 'SETL']:
        r = out['symbols'].get(sym)
        print('  %-10s %s' % (sym, 'MISSING' if not r else
              '%s | cmp=%s pe=%s eps_ttm=%s mcap=%s Cr %s | div=%s roce=%s np_var=%s%% sales_var=%s%%'
              % (r['matched_name'], r['cmp'], r['pe'], r['eps_ttm'], r['mcap_cr'], r['cap_tier'],
                 r['div_yield'], r['roce'], r['qtr_np_var_pct'], r['qtr_sales_var_pct'])))
    print('\nwrote design/data/screener_fundamentals.json (%d bytes, sha256 %s)' % (len(blob.encode('utf-8')), sha))
    return 0


if __name__ == '__main__':
    sys.exit(main())
