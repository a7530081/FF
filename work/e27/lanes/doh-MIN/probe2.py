import sys, json
sys.path.insert(0,'D:/Download/remake/work/e27/lanes/doh-MIN')
from sheets_min import *
R={}
cj,ok=table('ClassJob',['Name','Abbreviation'],{16}); print('ClassJob16',cj,ok)
gt,ok=table('GatheringType',['Name']); print('GatheringType',gt,ok)
ct,ok=table('CraftType',['Name']); print('CraftType',ct,ok)
ritems=[5106,5432,5124,5519,5599,5491,5125,5138,5168,5115,5121]
it,_=table('Item',['Name','StackSize'],set(ritems)); print({k:v['Name'] for k,v in it.items()})
gi,ok=table('GatheringItem',['Item','GatheringItemLevel','IsHidden']); print('GI',len(gi),ok)
gb,ok=table('GatheringPointBase',['GatheringType','GatheringLevel']+['Item[%d]'%i for i in range(8)]); print('GB',len(gb),ok)
gp,ok=table('GatheringPoint',['GatheringPointBase','TerritoryType','PlaceName','Type','Count','GatheringSubCategory','GatheringPointBonus[0]','GatheringPointBonus[1]']); print('GP',len(gp),ok)
pn,_=table('PlaceName',['Name'])
tt_l=json.loads((SCHEMA/'TerritoryType.json').read_bytes()); print([f['name'] for f in tt_l['fields']][:12])
ttl,_=table('TerritoryType',['Name','PlaceName'])
def place(i): return pn.get(i,{}).get('Name')
out={}
ritems=[5106,5432,5124,5519,5599,5491,5125,5138,5168,5115,5121]
for it_id in ritems:
    rows=[g for g,v in gi.items() if v['Item']==it_id]
    res=[]
    for g in rows:
        bases=[b for b,v in gb.items() if g in [v['Item[%d]'%i] for i in range(8)]]
        for b in bases:
            pts=[p for p,v in gp.items() if v['GatheringPointBase']==b]
            res.append({'gatheringItemRow':g,'itemLevelRow':gi[g]['GatheringItemLevel'],'hidden':gi[g]['IsHidden'],'base':b,'type':gb[b]['GatheringType'],'typeName':gt[gb[b]['GatheringType']]['Name'],'lvl':gb[b]['GatheringLevel'],
              'points':[(p,gp[p]['TerritoryType'],ttl.get(gp[p]['TerritoryType'],{}).get('Name'),place(gp[p]['PlaceName']),gp[p]['Type'],gp[p]['Count'],gp[p]['GatheringSubCategory']) for p in pts]})
    print(it_id,it[it_id]['Name'],len(rows),'GI rows;',len(res),'bases')
    for r in res:
        print('   GI',r['gatheringItemRow'],'ilvlrow',r['itemLevelRow'],'hid',r['hidden'],'base',r['base'],r['typeName'],'lvl',r['lvl'],'points',len(r['points']), r['points'][:4])
