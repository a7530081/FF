from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'tools/job_audit'))
from local_excel import read_sheet
ASSETS=REPO.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'
SCHEMA=REPO.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema'
headers={}

def table(name,keys,ids):
    layout=json.loads((SCHEMA/(name+'.json')).read_bytes())
    header=hashlib.sha256((ASSETS/(name+'.exh')).read_bytes()).hexdigest()
    if header!=layout['header_sha256']:raise ValueError('EXH differs: '+name)
    fields={f['name']:f for f in layout['fields'] if f['name'] in keys}
    if fields.keys()!=set(keys):raise ValueError((name,set(keys)-fields.keys()))
    sheet=read_sheet(ASSETS,name,row_ids=set(ids),source_columns={f['original_index'] for f in fields.values()})
    physical={c['sourceColumn']:c for c in sheet.columns};mapping={}
    for key,f in fields.items():
        c=physical[f['original_index']]
        if (c['offset'],c['type'])!=(f['original_offset'],f['original_type_code']):raise ValueError((name,key))
        mapping[key]=c['name']
    if sheet.rows.keys()!=set(ids):raise ValueError('missing row: '+name)
    headers[name]=header
    return {i:{k:d[v] for k,v in mapping.items()} for i,d in sheet.rows.items()}

def emit(name,rows):
    output=HERE/'out';output.mkdir(exist_ok=True)
    (output/name).write_text(json.dumps({'headers':headers,'rows':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')

points=table('GatheringPoint',['GatheringPointBase','TerritoryType','PlaceName','Type','Count','GatheringSubCategory','GatheringPointBonus[0]','GatheringPointBonus[1]'],{30012,30013,32843})
bases=table('GatheringPointBase',['GatheringType','GatheringLevel',*[f'Item[{i}]' for i in range(8)]],{p['GatheringPointBase'] for p in points.values()})
gids={b[f'Item[{i}]'] for b in bases.values() for i in range(8)}-{0}
items=table('GatheringItem',['Item','GatheringItemLevel','IsHidden'],gids)
names=table('Item',['Name','StackSize'],{v['Item'] for v in items.values()})
types=table('GatheringType',['Name'],{v['GatheringType'] for v in bases.values()})
rows=[]
for id,p in points.items():
    base=p['GatheringPointBase'];b=bases[base];members=[]
    for slot in range(8):
        value=b[f'Item[{slot}]']
        if not value:continue
        item=items[value]['Item']
        members.append({'slot':slot,'gatherRow':value,'item':item,'name':names[item]['Name'],'itemLevelRow':items[value]['GatheringItemLevel'],'hidden':items[value]['IsHidden']})
    rows.append({'id':id,'base':base,'territory':p['TerritoryType'],'type':b['GatheringType'],'typeName':types[b['GatheringType']]['Name'],
        'level':b['GatheringLevel'],'place':p['PlaceName'],'countColumn':p['Count'],'pointType':p['Type'],
        'bonus':[p[f'GatheringPointBonus[{i}]'] for i in range(2) if p[f'GatheringPointBonus[{i}]']],
        'subcategory':p['GatheringSubCategory'],'members':members})
emit('points.json',rows)

