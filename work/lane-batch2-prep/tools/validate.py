import json,glob,sys
sys.path.insert(0,'tools/job_audit')
from pathlib import Path
import local_excel
EXD=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
enpc=local_excel.read_sheet(EXD,'ENpcResident',None); bnpc=local_excel.read_sheet(EXD,'BNpcName',None,source_columns={0}); qs=local_excel.read_sheet(EXD,'Quest',None,source_columns={0})
D=Path('work/lane-batch2-prep/out/data/original-client'); errs=[]; checked=collections=0
def load(p): return json.load(open(p,encoding='utf8'))
n_names=0
def nm(kind,sheet,i,name,where):
    global n_names; n_names+=1
    v=sheet.rows.get(i,{}).get('Column0')
    if v!=name: errs.append(f'{where}: {kind} {i} name {name!r} != sheet {v!r}')
# NpcTable accessors
for t in (181,182,183):
    d=load(D/f'npcs/{t}.json')
    assert d['territory']==t
    for n in d['npcs']:
        n['enpcBaseId'];n['spawn']['policy']; 
        if n['spawn']['policy']=='quest-gated': n['spawn']['questIds']
        nm('ENpc',enpc,n['enpcBaseId'],n['name'],f'npcs/{t}')
# QuestCatalog.Load mirror
for fn in ('playable-batch2.json','playable.json'):
    d=load(D/f'quests/{fn}'); seen=set()
    for q in d['quests']:
        assert q['questId'] not in seen; seen.add(q['questId'])
        req=q['requirements']; req['categoryName'];req['previous'];req['previousJoin']
        for k in ('issuer','receiver'): int(q[k]['enpcBaseId'])
        for s in q['steps']:
            int(s['seq']); str(s['type'])
            for t in s['targetEnpc']: int(t['enpcBaseId'])
            for k in s['kills']:
                int(k['bnpcNameId']);str(k['name']);int(k['qty'])
                if k['counter'] not in ["UI8AL","UI8AH","UI8BL","UI8BH","UI8CL","UI8CH","UI8DL","UI8DH","UI8EL","UI8EH","UI8FL","UI8FH"]: errs.append(f'{q["questId"]} counter {k["counter"]}')
                if fn=='playable-batch2.json': nm('BNpc',bnpc,k['bnpcNameId'],k['name'],f'quest {q["questId"]}')
        rw=q['rewards']; int(rw['gil']);int(rw['expFactor'])
        for key in('items','optionalItems'):
            for i in rw[key]: int(i['itemId']);int(i['count'])
        if fn=='playable-batch2.json':
            nm('Quest',qs,q['questId'],q['name'],'playable-batch2')
            for r in ('issuer','receiver'): nm('ENpc',enpc,q[r]['enpcBaseId'],q[r]['name'],f'quest {q["questId"]} {r}')
            for s in q['steps']:
                for t in s['targetEnpc']: nm('ENpc',enpc,t['enpcBaseId'],t['name'],f'quest {q["questId"]} seq {s["seq"]}')
                for k in s['kills']:
                    if not k['spawnTerritories']: errs.append(f'quest {q["questId"]} kill {k["name"]} no spawn territory')
print('merged playable quests',len(load(D/'quests/playable.json')['quests']))
# scoped kills names
for k in load(D/'quest-kills.json')['kills']:
    if k.get('bnpcNameId') and k['nameTier'] in('sheet','reference-bound') : nm('BNpc',bnpc,k['bnpcNameId'],k['name'],f'quest-kills {k["questId"]}')
    elif k.get('bnpcNameId'): n_names+=0
# corrections
c=load(D/'corrections/msq-66060-70058-issuer.json')['corrections'][0]; nm('ENpc',enpc,c['right']['enpcBaseId'],c['right']['name'],'correction')
print('names checked',n_names,'errors',len(errs)); print('\n'.join(errs[:20]))
