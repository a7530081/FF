"""Join Garland mob browse+docs to local TC sheets by id. UTF-8 output.
args: browse.json docsdir core.json spawnsdir tcdir toolsdir outdir
"""
import sys,json,glob,collections
from pathlib import Path
browse,docs,core,spawns,tc,tools,out=[Path(a) for a in sys.argv[1:8]]
sys.path.insert(0,str(tools))
import local_excel as L
B=json.load(open(browse,encoding='utf-8'))['browse']
core=json.load(open(core,encoding='utf-8'))['locationIndex']
bn=L.read_sheet(tc,'BNpcName',source_columns={0}).rows
bb=L.read_sheet(tc,'BNpcBase',source_columns={4}).rows if False else L.read_sheet(tc,'BNpcBase',source_columns={0}).rows
pn=L.read_sheet(tc,'PlaceName',source_columns={0}).rows
tt=L.read_sheet(tc,'TerritoryType').rows
# placename -> territories
p2t=collections.defaultdict(list)
for k,v in tt.items():
    if v.get('Column9'): p2t[v['Column9']].append({'territoryType':k,'bg':v.get('Column0')})
# spawn groups from project files
sp=collections.defaultdict(list); spterr={}
for f in sorted(glob.glob(str(spawns/'*.json'))):
    if Path(f).name.startswith('_'): continue
    d=json.load(open(f,encoding='utf-8'));t=d['territory']
    spterr[t['territoryType']]=t['placeNameId']
    for sec in ('ambient',):
        for g in d.get(sec,[]):
            b=g['bnpcBase']['value'];n=g['bnpcName']['id']['value'];lv=g['levelRange']['value']
            sp[(b,n)].append({'territoryType':t['territoryType'],'placeNameId':t['placeNameId'],'levelRange':lv,'count':g.get('count')})
def lvrange(s):
    try:
        a=[int(x) for x in s.split(' - ')];return a
    except: return None
def isarr(m):
    loc=core.get(str(m['z']));return bool(loc) and loc.get('parentId') in (22,23,24,25,26)
rows=[];stats=collections.Counter();missing=[];keys=collections.Counter()
for m in B:
    lv=lvrange(m['l'])
    if not ((lv and max(lv)<=50) or (lv is None and isarr(m))): continue
    i=m['i'];base,name=divmod(i,10**10)
    f=docs/f'{i}.json'
    doc=None
    if f.exists():
        try: doc=json.load(open(f,encoding='utf-8'))
        except Exception as e: stats['badjson']+=1
    mob=doc['mob'] if doc else {}
    for k in mob: keys[k]+=1
    if doc and mob.get('id')!=i: stats['idmismatch']+=1
    nrow=bn.get(name); brow=bb.get(base)
    loc=core.get(str(m['z']))
    zid=m['z']
    terr=[dict(t,hasSpawnFile=(t['territoryType'] in spterr)) for t in p2t.get(zid,[])]
    r={'garlandId':i,'bnpcBaseId':base,'bnpcNameId':name,
       'tcDisplayName':(nrow or {}).get('Column0'),'bnpcNameInTc73':nrow is not None,'bnpcBaseInTc73':brow is not None,
       'enName':m['n'],'levelText':m['l'],'levelRange':lv,
       'garlandZoneId':zid,'garlandZoneEn':(loc or {}).get('name'),'garlandZoneParentEn':(core.get(str(loc.get('parentId')),{}) or {}).get('name') if loc else None,
       'tcPlaceName':(pn.get(zid) or {}).get('Column0'),'territoryTypeCandidates':terr,
       'garlandCoords':mob.get('coords'),'coordsNote':'single Garland map-marker [x,y,z?]; not a spawn list' if mob.get('coords') else None,
       'instanceId':mob.get('instance'),'quest':mob.get('quest'),
       'actionIds':None,'actionIdsGap':'Garland public mob doc has no action list',
       'drops':mob.get('drops'),'currency':mob.get('currency'),
       'inProjectSpawnFiles':sp.get((base,name)) or None,
       'source':f'https://www.garlandtools.org/db/doc/mob/en/2/{i}.json','fetched':'2026-12-08' if doc else None,
       'arrFieldZone':isarr(m)}
    rows.append(r)
    stats['rows']+=1
    if not nrow: stats['name_missing_in_tc']+=1; missing.append(('name',i,base,name,m['n'],m['z']))
    if not brow: stats['base_missing_in_tc']+=1; missing.append(('base',i,base,name,m['n'],m['z']))
    if not doc: stats['nodoc']+=1
    if r['inProjectSpawnFiles']: stats['in_spawn_files']+=1
    if r['arrFieldZone']: stats['arrFieldZone']+=1
    if r['territoryTypeCandidates']: stats['has_territory']+=1
    if r['garlandCoords']: stats['coords']+=1
    if r['drops']: stats['drops']+=1
(out/'mobs-arr.json').write_text(json.dumps({'schema':'lane-mobdata/mobs-arr/1','fetched':'2026-12-08','source':'garlandtools.org doc/mob/en/2 (patch 7.5 data) joined to TC 7.3 sheets by id','mobDocKeysSeen':keys,'rows':rows},ensure_ascii=False,indent=1),encoding='utf-8')
(out/'stats.json').write_text(json.dumps({'stats':stats,'keys':keys,'missing':missing[:400]},ensure_ascii=False,indent=1),encoding='utf-8')
print(stats,keys)
# id hypothesis: project spawn groups -> Garland
G={m['i']:m for m in B}
chk=[];hit=miss=0;zone_ok=0;lv_ok=0
for (b,n),lst in sorted(sp.items()):
    i=b*10**10+n;g=G.get(i)
    for e in lst:
        if g:
            hit+=1;zone_ok+= (g['z']==e['placeNameId']);gl=lvrange(g['l'])
            lv_ok+= bool(gl and gl[0]<=e['levelRange'][1] and e['levelRange'][0]<=gl[-1])
        else: miss+=1
        chk.append({'base':b,'name':n,'tcName':(bn.get(n) or {}).get('Column0'),'territory':e['territoryType'],'placeNameId':e['placeNameId'],'projLevel':e['levelRange'],'garlandId':i,'garlandFound':bool(g),'garlandEn':g and g['n'],'garlandZone':g and g['z'],'garlandLevel':g and g['l']})
(out/'idcheck.json').write_text(json.dumps({'groups':len(chk),'garlandFound':hit,'notFound':miss,'zoneEqual':zone_ok,'levelOverlap':lv_ok,'rows':chk},ensure_ascii=False,indent=1),encoding='utf-8')
print('idcheck',len(chk),hit,miss,zone_ok,lv_ok)
allmiss=[(m['i'],m['n'],m['l'],m['z']) for m in B if (m['i']%10**10) not in bn or (m['i']//10**10) not in bb]
drift={'browseRowsAll':len(B),'nameOrBaseMissingInTc73':len(allmiss),'nameMissing':sum(1 for m in B if (m['i']%10**10) not in bn),'baseMissing':sum(1 for m in B if (m['i']//10**10) not in bb),'rows':allmiss}
(out/'drift-all-browse.json').write_text(json.dumps(drift,ensure_ascii=False,indent=1),encoding='utf-8')
print('drift',{k:v for k,v in drift.items() if k!='rows'})
