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

base=['CraftType','ItemResult','AmountResult','RecipeLevelTable','RequiredQuality','RequiredCraftsmanship','RequiredControl','Quest','ItemRequired','StatusRequired','SecretRecipeBook','IsSpecializationRequired','IsExpert','DifficultyFactor','DurabilityFactor','QualityFactor','CanHq','MaxAdjustableJobLevel']
recipes=table('Recipe',base+[f'{k}[{i}]' for k in ('Ingredient','AmountIngredient') for i in range(8)],{1,2,3})
levels=table('RecipeLevelTable',['ClassJobLevel','Difficulty','Durability','Quality','ProgressDivider','QualityDivider'],{r['RecipeLevelTable'] for r in recipes.values()})
types=table('CraftType',['Name'],{r['CraftType'] for r in recipes.values()})
rows=[]
for id,r in recipes.items():
    materials=[]
    for i in range(8):
        qty=r[f'AmountIngredient[{i}]'];item=r[f'Ingredient[{i}]']
        if qty:
            if qty<0 or item<=1:raise ValueError((id,i,item,qty))
            materials.append({'item':item,'quantity':qty})
    gates=['RequiredQuality','RequiredCraftsmanship','RequiredControl','Quest','ItemRequired','StatusRequired','SecretRecipeBook','IsSpecializationRequired','IsExpert','MaxAdjustableJobLevel']
    rows.append({'id':id,'craftType':r['CraftType'],'craftName':types[r['CraftType']]['Name'],'level':levels[r['RecipeLevelTable']]['ClassJobLevel'],
        'result':r['ItemResult'],'quantity':r['AmountResult'],'materials':materials,'simple':not any(r[k] for k in gates),
        'requirements':{k:r[k] for k in gates},'levelRow':r['RecipeLevelTable'],'levelData':levels[r['RecipeLevelTable']],
        'factors':{k:r[k] for k in ['DifficultyFactor','DurabilityFactor','QualityFactor','CanHq']}})
names=table('Item',['Name','StackSize'],{x['result'] for x in rows}|{m['item'] for x in rows for m in x['materials']})
for row in rows:
    row['name']=names[row['result']]['Name']
    for m in row['materials']:m['name']=names[m['item']]['Name']
emit('recipes.json',rows)

