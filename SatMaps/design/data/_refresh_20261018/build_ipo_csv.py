import json, csv, io, datetime as dt
HDR="Company Name,Symbol,Listed On,Issue Price,Listing Day Close,Listing Day Gain/Loss Change,Listing Day Gain/Loss Percentage Change,LTP,Gain/Loss Change,Gain/Loss Percentage Change"
def num(v, zero_dash=False):
    if v is None or str(v).strip() in ('','-'): return '"-"'
    x=float(str(v).replace(',',''))
    if zero_dash and x==0: return '"-"'
    return '"'+f"{x:,.2f}"+'"'
def pct(v):
    if v is None or str(v).strip() in ('','-'): return ' -'
    return f" {float(v):.2f}%"
def name(s):
    s=str(s).strip()
    return '"'+s.replace('"','""')+'"' if (',' in s or '"' in s) else s
def line(x):
    return ','.join([name(x['COMPANYNAME']), x['SYMBOL'].strip(), x['LISTED_ON'].strip(), num(x['ISSUE_PRICE']), num(x['LISTED_DAY_CLOSE'],True),
        num(x['LISTED_DAY_GAIN']), pct(x['LISTED_DAY_GAIN_PER']), num(x['LTP']), num(x['GAIN_LOSS']), pct(x['GAIN_LOSS_PER'])])
new=json.load(open('ipo_tracker_summary_20261018.json',encoding='utf-8'))['data']
past={x['symbol'].strip():x for x in json.load(open('_api_public_past_issues.raw',encoding='utf-8'))}
oldtxt=open('../ipo_in_year_2026-09-23.csv',encoding='utf-8').read()
oldL=oldtxt.split('\n'); assert oldL[0]==HDR
oldrows={}
for l in oldL[1:]:
    r=next(csv.reader([l])); oldrows[r[1]]=(l,r)
# formatter fidelity: static fields (cols 0-6) of overlapping rows must match byte-for-byte
mis=[]
for x in new:
    s=x['SYMBOL'].strip()
    if s in oldrows:
        a=','.join(line(x).split(',')[:0]) # placeholder
        nr=next(csv.reader([line(x)])); orow=oldrows[s][1]
        if nr[:7]!=orow[:7]: mis.append((s,nr[:7],orow[:7]))
print('static-field mismatches',len(mis)); [print(m) for m in mis[:8]]
# verify new-only rows vs public-past-issues
nsyms={x['SYMBOL'].strip() for x in new}
ver=[]
mon={m:i+1 for i,m in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split())}
def pdate(s):
    try: d,m,y=s.strip().split('-'); return f"{int(d):02d}-{mon[m.upper()]:02d}-{y}"
    except Exception: return None
for x in new:
    s=x['SYMBOL'].strip()
    if s in oldrows: continue
    p=past.get(s)
    ok_d = p is not None and pdate(p.get('listingDate',''))==x['LISTED_ON'].strip()
    try: ok_p = p is not None and float(str(p.get('issuePrice','')).strip())==float(x['ISSUE_PRICE'])
    except Exception: ok_p=False
    ver.append((x['LISTED_ON'],s,x['MARKETTYPE'],x['ISSUE_PRICE'],ok_d,ok_p, p and p.get('securityType')))
for v in sorted(ver): print(v)
out=[HDR]+[line(x) for x in new]+[oldrows[s][0] for s in [r for r in oldrows] if s not in nsyms]
open('ipo_in_year_merged_20261018.csv','w',encoding='utf-8',newline='').write('\n'.join(out))
json.dump({'newRows':sorted(ver),'retainedOldOnly':[s for s in oldrows if s not in nsyms]},open('ipo_merge_report.json','w'),indent=1)
print('out rows',len(out)-1,'nse',len(new),'retained',len(out)-1-len(new))
