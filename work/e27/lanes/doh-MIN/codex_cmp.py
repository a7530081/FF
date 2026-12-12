import json,sys
sys.path.insert(0,'stage/data/original-client/quests/e27-doh-MIN'); sys.path.insert(0,'D:/Download/remake/work/e27/lanes/doh-MIN')
import check_doh_min as C
from pathlib import Path
root=Path('D:/Download/remake')
sh=C.Sheets(root,True); assert sh.ok
CX=root/'work/codex/systems'
pts=json.load(open(CX/'gathering/out/points.json',encoding='utf8'))['rows']
rec=json.load(open(CX/'crafting/out/recipes.json',encoding='utf8'))['rows']
mm=[]
gp=sh.table("GatheringPoint",["GatheringPointBase","TerritoryType","PlaceName","Type","Count"])
gb=sh.table("GatheringPointBase",["GatheringType","GatheringLevel"]+["Item[%d]"%i for i in range(8)])
gi=sh.table("GatheringItem",["Item","GatheringItemLevel","IsHidden"])
gt=sh.table("GatheringType",["Name"]); it=sh.table("Item",["Name","StackSize"])
for p in pts:
    s=gp[p['id']]; b=gb[s['GatheringPointBase']]
    chk={'base':(p['base'],s['GatheringPointBase']),'territory':(p['territory'],s['TerritoryType']),'type':(p['type'],b['GatheringType']),'typeName':(p['typeName'],gt[b['GatheringType']]['Name']),
         'level':(p['level'],b['GatheringLevel']),'place':(p['place'],s['PlaceName']),'countColumn':(p['countColumn'],s['Count']),'pointType':(p['pointType'],s['Type'])}
    for k,(a,b2) in chk.items():
        if a!=b2: mm.append((p['id'],k,a,b2))
    for m in p['members']:
        g=gi[m['gatherRow']]
        if g['Item']!=m['item'] or it[m['item']]['Name']!=m['name']: mm.append((p['id'],'member',m))
        if b['Item[%d]'%m['slot']]!=m['gatherRow']: mm.append((p['id'],'slot',m))
    print(p['id'],p['territory'],p['typeName'],p['level'],'pointType',p['pointType'],'count',p['countColumn'],'bonus',p['bonus'],[ (m['slot'],m['name']) for m in p['members']])
print('gathering mismatches',mm)
rc=sh.table("Recipe",["CraftType","ItemResult","AmountResult"]+["Ingredient[%d]"%i for i in range(8)]+["AmountIngredient[%d]"%i for i in range(8)],{r['id'] for r in rec})
ct=sh.table("CraftType",["Name"]); mm2=[]
for r in rec:
    s=rc[r['id']]
    if s['CraftType']!=r['craftType'] or ct[s['CraftType']]['Name']!=r['craftName'] or s['ItemResult']!=r['result'] or s['AmountResult']!=r['quantity']: mm2.append((r['id'],'head'))
    mats=[{'item':s['Ingredient[%d]'%i],'quantity':s['AmountIngredient[%d]'%i]} for i in range(8) if s['AmountIngredient[%d]'%i]]
    if [(m['item'],m['quantity']) for m in r['materials']]!=[(m['item'],m['quantity']) for m in mats]: mm2.append((r['id'],'mats'))
    print(r['id'],r['craftType'],r['craftName'],r['name'],[(m['item'],m['name'],m['quantity']) for m in r['materials']])
print('recipe mismatches',mm2)
# MIN items in sample recipe materials?
print('MIN quest items used by codex sample recipes:',[ (r['id'],m['item']) for r in rec for m in r['materials'] if m['item'] in (5106,5432,5124,5519,5599,5491,5125,5138,5168,5115,5121)])
cj=sh.table('ClassJob',['Name','Abbreviation','UnlockQuest'],set(range(0,20)))
print({k:(v['Abbreviation'],v['Name'],v['UnlockQuest']) for k,v in cj.items()})
