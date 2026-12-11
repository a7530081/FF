"""Batch-2 merge package builder (offline). Writes only under work/lane-batch2-prep/out/. Reads data/, work/lane-* read-only."""
import json,glob,os,sys,shutil,collections,copy
from pathlib import Path
sys.path.insert(0,'tools/job_audit')
import local_excel
ROOT=Path('.'); OUT=ROOT/'work/lane-batch2-prep/out'
D=OUT/'data/original-client'
for p in ('npcs','quests','corrections','spawns-levelsheet'): (D/p).mkdir(parents=True,exist_ok=True)
def load(p): return json.load(open(p,encoding='utf8'))
def dump(o,p): json.dump(o,open(p,'w',encoding='utf8'),ensure_ascii=False,indent=1)
EXD=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
enpc=local_excel.read_sheet(EXD,'ENpcResident',None); bnpc=local_excel.read_sheet(EXD,'BNpcName',None,source_columns={0}); qsheet=local_excel.read_sheet(EXD,'Quest',None,source_columns={0})
plan=load('work/lane-msq/out/msq-2.0-plan.json'); pbyid={q['questId']:q for q in plan['quests']}
jq=[]
for f in sorted(glob.glob('work/lane-jobquests/out/jobquests-*.json')): jq+=load(f)['quests']
l1=[q for q in jq if q['level']<=1]
records=load('work/quest-data/cache/records.json')
index={q['questId']:q for q in load('data/original-client/quests/index-quests.json')['quests']}
playable_now={q['questId']:q for q in load('data/original-client/quests/playable.json')['quests']}
msq_ids=[]
for c in ('limsa','gridania','uldah'): msq_ids+=plan['cityRoutes'][c][:10]
msq_ids=list(dict.fromkeys(msq_ids)); l1_ids=[q['questId'] for q in l1]
scope=list(dict.fromkeys(msq_ids+l1_ids))
# ---- NPC placements (merged: data + lane-world-data out/npcs for opening 181-183)
npc_by_base=collections.defaultdict(list)
for f in glob.glob('data/original-client/npcs/*.json'):
    d=load(f)
    for n in d['npcs']: npc_by_base[n['enpcBaseId']].append((d['territory'],n))
for t in (181,182,183):
    d=load(f'work/lane-world-data/out/npcs/{t}.json'); dump(d,D/f'npcs/{t}.json')
    for n in d['npcs']: npc_by_base[n['enpcBaseId']].append((t,n))
spawn_terr=collections.defaultdict(set)
for f in glob.glob('data/original-client/spawns/*.json'):
    if Path(f).stem.isdigit():
        d=load(f)
        for g in d.get('ambient',[]):
            bn=g['bnpcName']['id']; bn=bn['value'] if isinstance(bn,dict) else bn; spawn_terr[int(bn)].add(int(Path(f).stem))
CAT_OK=None
def npc_ref(a): return dict(enpcBaseId=a['id'],name=a.get('name'),territoryId=a.get('territoryId'),levelRow=a.get('levelId'),position=a.get('position'),evidence=a.get('placementLabel'))
UI8=["UI8AL","UI8AH","UI8BL","UI8BH","UI8CL","UI8CH","UI8DL","UI8DH","UI8EL","UI8EH","UI8FL","UI8FH"]
def mapped(step):
    s=step.get('scenes'); return list(s['mapped']) if isinstance(s,dict) else []
def calls(step):
    s=step.get('scenes'); return {c['scene']:c for c in (s.get('calls') or [])} if isinstance(s,dict) else {}
def kqty(st,k):
    q=k.get('toDoQty')
    if q: return q
    for t in st['todos']:
        if t['todoIndex']==k['todoIndex']: return (t.get('luaCounter') or {}).get('max') or 0
    return 0
def evaluate(qid,r):
    why=[]; ix=index[qid]
    if not ix['stepListComplete']: why.append('step list incomplete in the quest records: '+'; '.join(map(str,ix.get('missing') or [])) )
    types=[s['type'] for s in r['steps']]
    if 'guild-join-dialogue' in types: why.append('guild-join: event_flow.GUILD_JOIN_RESULT is the constant 7 (THM); this class answers a different result (see guild-join-results.json)')
    bad=set(types)-{'accept','talk','kill','report','accept-and-complete','guild-join-dialogue'}
    if bad: why.append('step types %s need systems not available'%sorted(bad))
    if r['questBattles']: why.append('quest battle')
    if r.get('instances'): why.append('instance entry')
    if r['requirements'].get('grandCompany'): why.append('grand company requirement')
    if r['rewards']['optionalItems']: why.append('reward choice (optionalItems): no choice window')
    summ={s['scene']:s for s in r.get('scenesSummary',[])}; mp=set()
    for st in r['steps']:
        mp|=set(mapped(st))
        if st['type'] in('accept','report') and not mapped(st) and st['type']!='guild-join-dialogue': why.append('%s step has no mapped scene'%st['type'])
    for sc,s in summ.items():
        if sc in mp:
            if s.get('cutscenes'): why.append('mapped scene %d plays a cutscene'%sc)
        elif s.get('cutscenes') or s.get('questBattle'): why.append('unmapped scene %d has a cutscene/battle'%sc)
    if ix['sceneDispatch']=='incomplete': why.append('scene dispatch incomplete')
    sd=load(f'data/original-client/quests/scenes/{qid}.json')
    for i in sd['interactions']:
        for sc in i['scenes']:
            if sc.get('fadeOutWithoutFadeIn'): why.append('seq %s scene %s: fade-out without fade-in (zone move, M3 unmeasured)'%(i['sequence'],sc['scene']))
            if sc.get('handsOverItems'): why.append('seq %s scene %s: item hand-over (M2 carrier unmeasured)'%(i['sequence'],sc['scene']))
            if sc.get('startsQuestBattle'): why.append('seq %s: quest battle prompt'%i['sequence'])
        if i['confidence'] in ('order-dp','inferred'): why.append('seq %s scene mapping confidence %s (never counted as resolved)'%(i['sequence'],i['confidence']))
    if not sd['readiness'].get('mappedForPlay'): why.append('scene map not mappedForPlay')
    for role in ('issuer','receiver'):
        a=r.get(role)
        if not a or not a.get('territoryId') or not a.get('position'): why.append('%s has no placement'%role); continue
        if a['id'] not in npc_by_base: why.append('%s ENpc %s (%s) not in any placement file'%(role,a['id'],a.get('name')))
    for st in r['steps']:
        if st['type']=='talk':
            for a in st['actors']:
                if a.get('role')=='target' and a['id'] not in npc_by_base: why.append('talk target %s not placed'%a['id'])
        for k in st.get('kill') or []:
            nid=k.get('bnpcNameId')
            if not nid: why.append('kill target BNpcBase %s has no BNpcName'%k['bnpcBaseId'])
            elif nid not in spawn_terr: why.append('kill target %s (BNpcName %s) has no ambient spawn group in data/original-client/spawns'%(k.get('bnpcName'),nid))
            elif not kqty(st,k): why.append('kill count missing for %s'%k.get('bnpcName'))
        if st['type']=='kill':
            for t in st['todos']:
                v=(t.get('luaCounter') or {}).get('var')
                if v not in UI8: why.append('kill counter var %r not a UI8 nibble'%v)
    return why
def plan_entry(qid,r):
    steps=[]
    scene_doc=load(f'data/original-client/quests/scenes/{qid}.json')
    for st in r['steps']:
        c=calls(st)
        steps.append(dict(seq=st['seq'],type=st['type'],
          targetEnpc=[npc_ref(a) for a in st['actors'] if a.get('role') in('issuer','target') and a.get('kind')=='ENpcResident'],
          todos=[dict(index=t['todoIndex'],text=t['text'],qty=t['qty'],counter=(t.get('luaCounter') or {}).get('var'),counterMax=(t.get('luaCounter') or {}).get('max')) for t in st['todos']],
          kills=[dict(bnpcNameId=k['bnpcNameId'],name=k['bnpcName'],qty=kqty(st,k),qtySource=('sheet ToDoQty' if k.get('toDoQty') else 'script counter max (Lua GetTodoArgs)'),todoIndex=k['todoIndex'],counter=next((t['luaCounter']['var'] for t in st['todos'] if t['todoIndex']==k['todoIndex']),None),bnpcBaseId=k['bnpcBaseId'],nameEvidence=k.get('bnpcNameLabel'),spawnTerritories=sorted(spawn_terr.get(k['bnpcNameId'],[]))) for k in (st.get('kill') or [])],
          scenes=[dict(scene=sc,offer=bool(c.get(sc,{}).get('questOffer')),accepted=bool(c.get(sc,{}).get('questAccepted')),reward=bool(c.get(sc,{}).get('questReward')),completed=bool(c.get(sc,{}).get('questCompleted'))) for sc in mapped(st)],
          interactions=[dict(actorId=i['actor']['id'],actorName=i['actor']['name'],trigger=i['trigger'],headScene=i['headScene'],confidence=i['confidence'],playPlan=i['playPlan'],hasCutscene=i['hasCutscene'],handsOverItems=i['handsOverItems'],tradeItems=i['tradeItems'],startsQuestBattle=i['startsQuestBattle'],completesStep=i['completesStep']) for i in scene_doc['interactions'] if i['sequence']==st['seq']],
          journalText=(st.get('journalText') or {}).get('text')))
    return dict(questId=qid,name=r['name'],nativeId=r['nativeId'],level=r['level'],genre=r['genre'],groups=[m['group']+':'+m['name'] for m in r['memberships']],
      requirements=dict(categoryName=r['requirements']['classJobCategory']['name'],categoryId=r['requirements']['classJobCategory']['id'],startClassJobId=(r['requirements'].get('startClassVariant') or {}).get('classJobId'),previous=[p['id'] for p in r['requirements']['previousQuests'] if p and p.get('id')],previousJoin=r['requirements']['previousQuestJoin'],evidence='client-sheet'),
      issuer=npc_ref(r['issuer']),receiver=npc_ref(r['receiver']),steps=steps,
      rewards=dict(gil=r['rewards']['gil'],expFactor=r['rewards']['expFactor'],expAmount=None,items=[dict(itemId=i['itemId'],name=i['name'],count=i['count']) for i in r['rewards']['items']],optionalItems=[dict(itemId=i['itemId'],name=i['name'],count=i['count']) for i in r['rewards']['optionalItems']],systemRewards=r['rewards']['systemRewards'],evidence='client-sheet'),
      sceneDispatch=index[qid]['sceneDispatch'],clientEvidenceComplete=index[qid]['clientEvidenceComplete'],routeOrder=None,capabilities=[],tier='A',sceneMapFile=f'scenes/{qid}.json',sceneSchema=2)
good,blocked=[],[]
for qid in scope:
    r=records[str(qid)]; why=evaluate(qid,r)
    src='msq' if qid in msq_ids else 'class-L1'
    if qid in playable_now: blocked.append(dict(questId=qid,name=r['name'],level=r['level'],source=src,reasons=['already in data/original-client/quests/playable.json'])); continue
    if why: blocked.append(dict(questId=qid,name=r['name'],level=r['level'],source=src,reasons=why))
    else: good.append(plan_entry(qid,r))
# aliases among scoped (start-class variants), same rule as build_playable.py
aliases={}
for qid in scope:
    r=records[str(qid)]; scv=r['requirements'].get('startClassVariant')
    if scv:
        for oid in scope:
            o=records[str(oid)]
            if oid!=qid and o['name']==r['name'] and o['issuer']['id']==r['issuer']['id'] and not o['requirements'].get('startClassVariant'):
                aliases.setdefault(oid,set()).add(qid); aliases.setdefault(qid,set()).add(oid)
gids={q['questId'] for q in good}
for q in good:
    prev=q['requirements']['previous']; q['needsTestGrant']=[p for p in prev if not ({p}|aliases.get(p,set()))&(gids|set(playable_now))]; q['prerequisitesInList']=not q['needsTestGrant']; q['order']=len(playable_now)+good.index(q)
doc=dict(schema='original-client-playable-quests/2',status='engineering data (batch 2 supplement); nothing played; selection = every checked step type completable by event_flow today; implementation_choice',aliases={str(k):sorted(v) for k,v in aliases.items() if k in gids or v&gids},quests=good)
dump(doc,D/'quests/playable-batch2.json')
dump(dict(schema='original-client-playable-blocked/2',note='scoped quests that are NOT offered; reasons are those of tools/build_batch2.py evaluate()',count=len(blocked),blocked=blocked),D/'quests/playable-batch2-blocked.json')
# merged file (existing playable.json + batch2) for a one-copy drop
pj=load('data/original-client/quests/playable.json'); merged=copy.deepcopy(pj)
merged['quests']+=good
for k,v in doc['aliases'].items(): merged['aliases'].setdefault(k,v)
merged['status']=pj['status']+' | + batch2 supplement (work/lane-batch2-prep)'
dump(merged,D/'quests/playable.json')
# guild-join results per class (scene map returns)
gj={}
for q in l1:
    if q['kind']=='guild-join':
        d=load(f"data/original-client/quests/scenes/{q['questId']}.json")
        ret=d['interactions'][0]['scenes'][0].get('returns')
        gj[q['classJobAbbr']]=dict(questId=q['questId'],name=q['name'],issuer=q['issuer']['name'],issuerTerritory=q['issuer']['territoryId'],issuerEnpcBaseId=q['issuer']['enpcBaseId'],sceneReturns=ret,evidence='client-lua-static (scenes/<id>.json scene 0 returns)')
dump(dict(note='answer carried by the guild YesNo scene; event_flow.GUILD_JOIN_RESULT=7 fits THM only',classes=gj),D/'quests/guild-join-results.json')
# corrections
def issuer_loc():
    rows=[(t,n) for t,n in npc_by_base[1006657]]
    return [dict(territory=t,instanceId=n.get('instanceId'),position=n.get('position'),policy=n['spawn']['policy'],name=n['name']) for t,n in rows]
dump(dict(schema='lane-batch2-corrections/1',corrections=[dict(quests=[66060,70058],field='issuer',wrong=dict(enpcBaseId=1034221,where='work/lane-msq/out/msq-2.0-plan.json (66060), work/lane-world-data baselines (npc-placement-missing 1 open), data/original-client/quests/scenes/66060.json define'),
 right=dict(enpcBaseId=1006657,name=enpc.rows[1006657]['Column0'],territory=147,placements=issuer_loc()),
 evidence=dict(questSheet='Quest row 66060 Column2 = 1006657 and row 70058 Column2 = 1006657 (issuer column, MEASURED from the installed TC sheet); row 66060 also has 1034221 in the script-parameter column 1470, ENpcResident 1034221 has an empty name (no placement can exist)',npcPlacement='data/original-client/npcs/147.json already holds 1006657 勞班 standing'),
 consequence='no placement is missing for these two quests; the msq plan counts 66060 as the 1 open npc-placement-missing quest wrongly; patch the issuer field of msq-2.0-plan.json / blockers.json when the plan is regenerated')]),D/'corrections/msq-66060-70058-issuer.json')
# territory supplement (181,182,183 + field territories used by scope)
terr=load('work/lane-world-data/out/territories.json')
need_t={181,182,183}
for qid in msq_ids:
    for t in pbyid[qid]['territories']: need_t.add(t)
sup=dict(terr); sup['territories']=[t for t in terr['territories'] if t['territory'] in need_t]; sup['counts']={'territories':len(sup['territories'])}
dump(sup,D/'territories-supplement.json')
# quest kills (scope) + levelsheet files of their territories
qk=load('work/lane-world-data/out/quest-kills.json'); mine=[k for k in qk['kills'] if k.get('questId') in set(scope)]
dump(dict(schema=qk['schema'],status=qk['status'],tierLegend=qk['tierLegend'],note='scoped subset; entries with nameTier candidate-*/missing carry no bnpcNameId and must not be bound',kills=mine),D/'quest-kills.json')
kt={k['territory'] for k in mine if k.get('territory')}
for t in sorted(kt):
    p=Path(f'work/lane-world-data/out/spawns/{t}.json')
    if p.exists() and t!=180: shutil.copy(p,D/f'spawns-levelsheet/{t}.json')
print('scope',len(scope),'playable-batch2',len(good),[q['questId'] for q in good],'blocked',len(blocked),'kill territories',sorted(kt),'spawns copied',os.listdir(D/'spawns-levelsheet'))
json.dump(dict(msq_ids=msq_ids,l1_ids=l1_ids),open(OUT/'scope.json','w'))
