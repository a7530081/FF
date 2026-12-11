"""List CFC rows where candidate columns 85/86 (EXDSchema Unknown47/Unknown48) deviate from the ContentType pattern, plus sample rows. Writes _lb_cfc_col85.json."""
import sys, json
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
cfc = sheet('ContentFinderCondition').rows
ct = sheet('ContentType').rows
out = []
for i, r in cfc.items():
    if not r['Column0']: continue
    out.append(dict(cfc=i, name=r['Column0'], contentType=r['Column70'], contentTypeName=ct[r['Column70']]['Column0'] if r['Column70'] in ct else None,
                    memberType=r['Column61'], itemLevelRequired_c55=r['Column55'],
                    c85=r['Column85'], c86=r['Column86'], c87_highEnd=r['Column87'], c78=r['Column78'], c82=r['Column82']))
json.dump(out, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_cfc_col85.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('-- c85 True outside 2/3/4/5/28/30')
for x in out:
    if x['c85'] and x['contentType'] not in (2, 3, 4, 5, 28, 30): print(x)
print('-- c85 False in 2/3/4/5/28/30')
for x in out:
    if not x['c85'] and x['contentType'] in (2, 3, 4, 5, 28, 30): print(x)
print('-- c85 != c86')
for x in out:
    if x['c85'] != x['c86']: print(x)
print('-- ContentType 30 rows')
for x in out:
    if x['contentType'] == 30: print(x)
