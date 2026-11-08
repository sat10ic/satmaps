import urllib.request, http.cookiejar, json, sys, time
cj=http.cookiejar.CookieJar(); op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36'
def get(u,ref='https://www.nseindia.com/ipo-tracker?type=ipo_year',acc='application/json, text/plain, */*'):
    r=urllib.request.Request(u,headers={'User-Agent':UA,'Accept':acc,'Accept-Language':'en-US,en;q=0.9','Referer':ref})
    with op.open(r,timeout=30) as f: return f.status,f.read()
print(get('https://www.nseindia.com/',acc='text/html')[0]); time.sleep(1)
print(get('https://www.nseindia.com/ipo-tracker?type=ipo_year',acc='text/html')[0]); time.sleep(1)
for p in sys.argv[1:]:
    try:
        s,b=get('https://www.nseindia.com'+p); print('OK',p,s,len(b),b[:300])
        open(p.strip('/').replace('/','_').replace('?','_').replace('&','_').replace('=','-')[:80]+'.raw','wb').write(b)
    except Exception as e: print('ERR',p,e)
    time.sleep(1)
