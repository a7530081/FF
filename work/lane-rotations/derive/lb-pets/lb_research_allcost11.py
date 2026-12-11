"""List every Action row using the limit gauge (PrimaryCostType 11) or ActionCategory 9 (T1). Writes _lb_cost11.json."""
import sys, json
sys.path.insert(0, 'D:/Download/remake/work/lane-rotations/derive/lb-pets')
from _h import sheet
a = sheet('Action', True).rows
at = sheet('ActionTimeline', True).rows
known = {x['actionId'] for x in json.load(open('D:/Download/remake/work/lane-rotations/derive/lb-pets/limit-breaks.json', encoding='utf-8'))['limitBreaks']}
rows = []
for i, r in a.items():
    if r['PrimaryCostType'] == 11 or r['ActionCategory'] == 9:
        e = at.get(r['AnimationEnd']) or {}
        rows.append(dict(id=i, name=r['Name'], cat=r['ActionCategory'], cost=r['PrimaryCostType'], costValue=r['PrimaryCostValue'], classJob=r['ClassJob'], isPvP=r['IsPvP'], isPlayer=r.get('IsPlayerAction'), cast=r['Cast100ms'] / 10, castType=r['CastType'], range=r['Range'], effectRange=r['EffectRange'], endKey=e.get('Key'), inPlayerList=i in known))
json.dump(rows, open('D:/Download/remake/work/lane-rotations/derive/lb-pets/_lb_cost11.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for x in rows:
    if not x['inPlayerList'] and not x['isPvP']: print(x)
print(len(rows), sum(not x['inPlayerList'] and not x['isPvP'] for x in rows))
