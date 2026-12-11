import sys,json,re,glob,collections
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel as L
R=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
# Action names
base=json.load(open('work/lane-blu/base.json',encoding='utf-8'))
names={b['name'] for b in base}
act=L.read_sheet(R,'Action',None,source_columns={0})
same=collections.defaultdict(list)
for i,r in act.rows.items():
    n=r.get('Column0')
    if n in names: same[n].append(i)
json.dump(same,open('work/lane-blu/action-name-matches.json','w',encoding='utf-8'),ensure_ascii=False)
print({k:v for k,v in list(same.items())[:10]})
# placement index
place=collections.defaultdict(list)
def add(i,src):
    if i: place[int(i)].append(src)
for f in glob.glob('data/original-client/spawns/*.json')+glob.glob('data/original-client/spawns/encounters/*.json'):
    if f.endswith('_client-layout-audit.json') or f.endswith('_comparison.json'): continue
    d=json.load(open(f,encoding='utf-8'))
    for sec in ('ambient','candidateClusters'):
        for g in d.get(sec,[]) or []:
            try: add(g['bnpcName']['id']['value'],'spawns/'+('encounters/' if 'encounters' in f else '')+Path(f).name+':'+sec)
            except Exception: pass
for f in glob.glob('work/lane-duty-data*/duties/cfc-*.json'):
    d=json.load(open(f,encoding='utf-8'))
    for b in d.get('bosses',[]): add(b.get('bnpcNameId'),'duty-data:'+Path(f).parent.parent.name+'/'+Path(f).name)
    t=d.get('territoryMonsterNamesObserved')
    if isinstance(t,list):
        for m in t:
            if isinstance(m,dict): add(m.get('bnpcNameId') or m.get('id'),'duty-data-trash:'+Path(f).name)
json.dump({str(k):v for k,v in place.items()},open('work/lane-blu/placement-index.json','w',encoding='utf-8'),ensure_ascii=False)
print(len(place))
