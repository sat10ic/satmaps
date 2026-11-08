import re
L=open('../ipo_in_year_2026-09-23.csv',encoding='utf-8').read().split('\n')
for l in L:
    if 'LEAP' in l or 'AMIRCHAND' in l or re.search(r'"\d{1,3},\d{3}',l) or '"-"' in l or ',,' in l: print(l)
