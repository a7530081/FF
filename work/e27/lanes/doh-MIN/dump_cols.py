import json,sys
sys.path.insert(0,'D:/Download/remake/work/e27/lanes/doh-MIN')
from sheets_min import SCHEMA
want={'ClassJob':['Name','Abbreviation','UnlockQuest'],'Item':['Name','StackSize'],'GatheringItem':['Item','GatheringItemLevel','IsHidden'],
'GatheringPointBase':['GatheringType','GatheringLevel']+['Item[%d]'%i for i in range(8)],
'GatheringPoint':['GatheringPointBase','TerritoryType','PlaceName','Type','Count','GatheringSubCategory','GatheringPointBonus[0]','GatheringPointBonus[1]'],
'GatheringType':['Name'],'PlaceName':['Name'],'CraftType':['Name'],
'Recipe':['CraftType','ItemResult','AmountResult']+['Ingredient[%d]'%i for i in range(8)]+['AmountIngredient[%d]'%i for i in range(8)]}
out={}
for t,ks in want.items():
    lay=json.loads((SCHEMA/(t+'.json')).read_bytes())
    f={x['name']:x for x in lay['fields']}
    out[t]={k:[f[k]['original_index'],f[k]['original_offset'],f[k]['original_type_code']] for k in ks}
print(json.dumps(out,separators=(',',':')))
