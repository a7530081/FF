"""Cross-check boss objectives and same-territory actors without authorizing a clear trigger."""
import hashlib,json,re,sqlite3,sys
from collections import Counter
from pathlib import Path
out=Path(__file__).resolve().parent
arr=out.parents[1]
repo=arr.parents[2]
sys.path.insert(0,str(repo/'tools/job_audit'))
from local_excel import read_sheet
exd=repo.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'
schema=repo.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema'
assets=repo.parent/'nj4h96'
order=[6,8,57,11,58,15,16,830,27,32,72,77,79,59,60,61,84]
headers={}
def read(table,cols,ids=None):
    header=(exd/(table+'.exh')).read_bytes()
    hint=json.loads((schema/(table+'.json')).read_bytes())
    assert hashlib.sha256(header).hexdigest()==hint['header_sha256'],table
    sh=read_sheet(exd,table,source_columns=set(cols),row_ids=ids)
    headers[table]=hint['header_sha256']
    return {i:{c['sourceColumn']:r[c['name']] for c in sh.columns} for i,r in sh.rows.items()}
docs={c:json.loads((arr/f'15-duty-coverage/candidates/cfc-{c}.json').read_bytes()) for c in order}
cfc=read('ContentFinderCondition',[1,3,43],set(order))
ics=read('InstanceContent',[8,11,12,13,14,15],{r[3] for r in cfc.values()})
names=read('BNpcName',[0])
levels=read('Level',[5,6,9,0,1,2])
texts=read('InstanceContentTextData',[0],{t['id'] for d in docs.values() for t in d['text']['instanceContentTextData']})
bases=read('BNpcBase',[3,5])
db=sqlite3.connect((assets/'index/assets.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)
rows=[]
for c,d in docs.items():
    terr,ic,title=(cfc[c][1],cfc[c][3],cfc[c][43])
    assert terr==d['duty']['territoryType'] and ic==d['duty']['instanceContentRow'] and title==d['duty']['tcName'] and ics[ic][8]==c
    content=[(r['id'],texts[r['id']][0]) for r in d['text']['instanceContentTextData']]
    targets=[(i,t[2:]) for i,t in content if re.fullmatch(r'打倒[^。！\n]{1,24}',t)]
    hint=re.sub(r'^(真 )|(?:討伐戰|殲滅戰|破壞作戰)$','',title)
    terms={t for i,t in targets if t!='???'}|({hint} if d['duty']['dutyClass']=='trial' else set())
    if ics[ic][13] in names and names[ics[ic][13]][0]:terms.add(names[ics[ic][13]][0])
    actors=[]
    for obs in d['observedOnlyNames']:
        actors.append((obs['bnpcNameId'],obs['bnpcBase'],'observation',obs['rows']))
    for g in d['monsterGroups']:
        for b in g['model']['observedBasesForThisName']:
            actors.append((g['placement']['bnpcNameId'],b,'observation',None))
        actors.append((g['placement']['bnpcNameId'],g['model']['bnpcBase'],'legacy',g['placement']['count']))
    journal_source = None
    if c == 32:
        journal = json.loads((repo / "data/story/msq/quests/65902.json").read_bytes())["text"]["journal"]
        completed, = [r for r in journal if r["key"] == "SEQ_04"]
        name = names[3374][0]
        assert ("討伐了甦醒過來的" + name) in completed["text"]
        terms.add(name)
        journal_source = "data/story/msq/quests/65902.json#text.journal[SEQ_04]"
    matches=[dict(nameId=n,name=names[n][0],base=b,model=bases.get(b,{}).get(5),rank=bases.get(b,{}).get(3),source=s,count=num)
             for n,b,s,num in sorted(set(actors),key=str) if n in names and any(names[n][0]==v or names[n][0].startswith(v+'・') for v in terms)]
    lvl=[dict(instance=i,base=r[6],pos=[r[0],r[1],r[2]]) for i,r in levels.items() if r[9]==terr and r[5]==9]
    stem=d['duty']['bg']
    layout=[]
    for gp,rel in db.execute("select game_path,json from scenes where game_path like ? and game_path like '%/plan%.lgb' order by game_path",('%/'+stem+'/level/%',)):
        raw=json.loads((assets/rel).read_bytes())
        layers=[l for group in raw['groups'] for l in group['layers']]
        actorsL=[dict(instance=a['id'],nameId=a.get('nameId'),base=a.get('baseId'),pos=a['pos'],layer=l['name']) for l in layers for a in l['instances'] if a['type']=='BattleNPC']
        layout.append(dict(source=gp,actors=actorsL,layers=len(layers)))
    reference=schema.parents[3]/'modules/duties/provenance/reborn_global73/BossMod/Modules/RealmReborn'
    hints=[]
    pair={(m['nameId'],m['base']) for m in matches if m['source']=='observation'}
    for module in reference.glob('*/*/*.cs'):
        contentRef=module.read_text('utf-8-sig')
        match=re.search(r'GroupID\s*=\s*(\d+),\s*NameID\s*=\s*(\d+)',contentRef)
        boss=re.search(r'^\s*Boss\s*=\s*(0x[\dA-Fa-f]+)',contentRef,re.M)
        if match and boss and int(match[1])==c and (int(match[2]),int(boss[1],16)) in pair:
            hints.append(dict(file=module.relative_to(reference).as_posix(),nameId=int(match[2]),base=int(boss[1],16)))
    rows.append(dict(journalSource=journal_source,communityModuleMatches=sorted(hints,key=lambda x:x['file']),cfc=c,territory=terr,instanceContent=ic,title=title,nativeFields=ics[ic],defeatTexts=targets,comparedTerms=sorted(terms),matchedActors=matches,nativeLevelActors=lvl,layouts=layout))
# Distinguish Leviathan's explicitly named tail from its identically described body candidates.
trial = next(r for r in rows if r["cfc"] == 72)
observed = {a["bnpcBase"]: a for a in docs[72]["observedOnlyNames"]}
ids = {2663, 2694, 2695, 2696, 2765}
native = read("BNpcBase", range(26), ids)
assert native[2663] == native[2695] and len(native[2663]) == 26
assert observed[2694]["bnpcNameId"] == 2551 and names[2551][0] == "利維坦的尾巴"
trial["leviathanForms"] = {
    "identicalNativeBaseRows": [2663, 2695], "comparedColumns": 26,
    "forms": [dict(base=b, nameId=observed[b]["bnpcNameId"], name=names[observed[b]["bnpcNameId"]][0],
                   model=native[b][5], rank=native[b][3], observations=observed[b]["rows"]) for b in sorted(ids)]
}
(out/'rows.json').write_text(json.dumps(dict(nativeHeaders=headers,rows=rows),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for r in rows:
    print(r['cfc'],r['defeatTexts'],len(r['nativeLevelActors']),sum(len(l['actors']) for l in r['layouts']),[(m['nameId'],m['base'],m['source']) for m in r['matchedActors']])
