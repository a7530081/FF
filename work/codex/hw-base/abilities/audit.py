"""Inventory TC 3.x MSQ declarations and independently check the current ARR implementation boundary."""
from collections import Counter,defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

OUT=Path(__file__).resolve().parent
REPO=OUT.parents[3]
BASE='326574c7b759d392e26bb09421f1bfe29329b163'
EXD=REPO.parent/'FINAL FANTASY XIV TC/素材提取/named_tables/exd'
LAYOUT=REPO.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema/Quest.json'
sys.path.insert(0,str(REPO/'tools/job_audit'))
from local_excel import read_sheet

def read(path): return json.loads(path.read_bytes())
def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
def git(*a):
    return subprocess.check_output(['git','-c','safe.directory='+REPO.as_posix(),'-C',str(REPO),*a])
def blob(path):return git('show',BASE+':'+path)
def header_fields(ids):
    schema=read(LAYOUT)
    header=hashlib.sha256((EXD/'Quest.exh').read_bytes()).hexdigest()
    assert header==schema['header_sha256']
    fields=[f for f in schema['fields'] if f['name'].startswith(('QuestParams[','TodoParams[','QuestListenerParams['))]
    sheet=read_sheet(EXD,'Quest',row_ids=ids,source_columns={f['original_index'] for f in fields})
    columns={c['sourceColumn']:c for c in sheet.columns};m={}
    for f in fields:
        c=columns[f['original_index']];assert (c['offset'],c['type'])==(f['original_offset'],f['original_type_code']);m[f['name']]=c['name']
    return sheet.rows,m,header

def native(row,m):
    val=lambda k:row[m[k]]
    params=[dict(instruction=val(f'QuestParams[{i}].ScriptInstruction'),value=val(f'QuestParams[{i}].ScriptArg'))
            for i in range(50) if val(f'QuestParams[{i}].ScriptInstruction')]
    raw=[]
    for i in range(64):
        p=f'QuestListenerParams[{i}].'
        if p+'Listener' not in m: break
        if not val(p+'Listener'): continue
        raw.append(dict(slot=i,**{k:val(p+k) for k in ['Listener','ConditionType','ConditionValue','ActorSpawnSeq','ActorDespawnSeq','Behavior','QuestUInt8A']}))
    return params,raw

@lru_cache(None)
def npc_instances(t):
    p=REPO/f'data/original-client/npcs/{t}.json'
    if not p.is_file():return None
    d=read(p);return {(n['enpcBaseId'],n['instanceId']) for n in d.get('npcs',[])}|{(n['eobjBaseId'],n['instanceId']) for n in d.get('eobjs',[])}

def placement(p):
    if not p:return None
    t=p.get('territoryId');lvl=p.get('levelId');base=p.get('object');type=p.get('levelType')
    found=None if type not in (8,45) else npc_instances(t)
    return dict(level=lvl,territory=t,type=type,base=base,frontend='not-applicable' if type not in (8,45) else
                'territory-not-installed' if found is None else 'exact-base-and-instance' if (base,lvl) in found else 'not-found')

def main():
    routes=read(OUT.parent/'routes/main.json');ids={r['id'] for r in routes}
    assert len(ids)==138 and Counter(r['genre'] for r in routes)=={3:94,4:25,5:19}
    native_rows,col,header=header_fields(ids);assert set(native_rows)==ids
    defs={q['questId'] for q in json.loads(blob('data/original-client/quests/definitions-e25d.json'))['quests']}
    play={q['questId'] for q in json.loads(blob('data/original-client/quests/playable.json'))['quests']}
    src=blob('src/Reimagined.Runs/ClientQuests.cs').decode('utf-8-sig')
    caps=set(re.findall(r'"([^"]+)"',next(l for l in src.splitlines() if ' FrontServedCapabilities = ' in l)))
    front=blob('work/original-client-run/event_flow.py').decode('utf-8-sig')
    import ast
    assert caps==ast.literal_eval(re.search(r'^SUPPORTED_CAPABILITIES = (\{[^}]+\})',front,re.M)[1])
    rows=[];phase=defaultdict(Counter);coverage=Counter();hints=Counter();candidateIds=defaultdict(list)
    for ref in routes:
        q=ref['id'];native_row=native_rows[q]
        d=read(REPO/f'data/story/msq/quests/{q}.json');lua=read(REPO/f'data/story/scenes/{q}.json')
        params,listeners=native(native_row,col)
        if params!=d['questParams']:raise ValueError(('script-args',q))
        assert d['id']==lua['questId']==q and ref['nativeId']==d['nativeId']==lua['nativeId']
        req=d['requirements'];assert [p['id'] for p in req['previousQuests']]==[p['id'] for p in ref['previous']] and req['previousQuestJoin']==ref['previousJoin']
        todos=[];kinds=set();roles=set()
        for t in d['objectives']['todos']:
            i=t['index'];p=f'TodoParams[{i}].';val=lambda k:native_row[col[p+k]]
            if [x for j in range(8) if (x:=val(f'ToDoLocation[{j}]'))]!=t['levels'] or val('ToDoCompleteSeq')!=t['completesSeq'] or val('ToDoQty')!=t['qty']:raise ValueError(('todo',q,i))
            targets=[{'id':v['id'],'kind':v['kind'],'role':v['role']} for v in t['targets']]
            kinds.update(v['kind'] for v in targets);roles.update(v['role'] for v in targets)
            todos.append(dict(index=i,seq=t['completesSeq'],qty=t['qty'],target=targets,levels=t['levels'],placements=[placement(x) for x in t['levelDetails']],text=t.get('text')))
        scenes=[]
        for s in lua['scenes']:
            scenes.append(dict(id=s['scene'],instructions=dict(Counter(step['kind'] for step in s['steps']))))
        instructions={v for s in scenes for v in s['instructions']}
        declared={p['instruction'] for p in params}
        categories=set()
        families={label:[p for p in params if re.fullmatch(rx,p['instruction'],re.I)] for label,rx in {
            'actor':'ACTOR[0-9]+','enemy':'ENEMY[0-9]+','object':'EOBJECT[0-9]+','inventoryItem':'ITEM[0-9]+',
            'eventItem':'(?:EVENTITEM|EVENT_ITEM|KEYITEM)[0-9]+','range':'(?:EVENTRANGE|POPRANGE)[0-9]+',
            'territory':'TERRITORYTYPE[0-9]+','aetheryte':'AETHERYTE[0-9]+','eventAction':'EVENT_ACTION_.*',
            'questBattle':'QUESTBATTLE[0-9]+','instance':'INSTANCEDUNGEON[0-9]+',
            'explicitEmote':'(?:EMOTE|EMOTION)[0-9]+'}.items()}
        if 'ENpcResident' in kinds:categories.add('actor-target')
        if 'EObj' in kinds:categories.add('object-target')
        if 'BNpcBase' in kinds:categories.add('enemy-target')
        if 'special' in kinds:categories.add('special-listener')
        if any(x['type']==51 for t in todos for x in t['placements']):categories.add('area-marker')
        if any(not t['target'] for t in todos):categories.add('no-projected-target')
        if 'trade' in instructions:categories.add('trade-scene')
        if 'cutscene' in instructions:categories.add('cutscene-instructions')
        if any('EMOTE' in x for x in declared):categories.add('emote-symbol')
        if any(x.startswith('EVENT_ACTION') for x in declared):categories.add('event-action-symbol')
        content=d['content']
        battles=[dict(id=b['questBattleId'],catalogEntry=(REPO/f"data/original-client/quest-battles/{b['questBattleId']}.json").is_file(),
                     territories=b['territoryIds']) for b in content['questBattles']]
        duties=[dict(id=b['instanceContentId'],cfc=b['cfcId'],territory=b['territoryId'],
                    catalogEntry=(REPO/f"data/original-client/duties/cfc-{b['cfcId']}.json").is_file()) for b in content['instanceContent']]
        if battles:categories.add('quest-battle-declared')
        if duties:categories.add('instance-content-declared')
        if content['aetherytes']:categories.add('aetheryte-declared')
        starts=placement((d.get('issuer') or {}).get('placement'));end=placement((d.get('target') or {}).get('placement'))
        mapped=(REPO/f'data/original-client/quests/scenes/{q}.json').is_file()
        missing=dict(definition=q not in defs,playable=q not in play,dispatch=not mapped,
                     issuerPlacement=not starts,reportPlacement=not end,unplacedTodoRows=[t['index'] for t in todos if not t['placements']],
                     unresolvedTargetRows=[t['index'] for t in todos if not t['target']],
                     noNativeScene=not scenes,decodeUnknownOps=lua['decode']['stats'].get('unknown_ops'))
        cut=[{'id':v['cutsceneId'],'file':(REPO/f"data/story/cutscenes/{v['cutsceneId']}.json").is_file(),
              'timeline':(REPO/f"data/story/cutscenes/{v['cutsceneId']}.timeline.json").is_file()} for v in d['cutscenes']]
        nonDialogue=categories-{'actor-target','cutscene-instructions'}
        if battles or duties:priority='content-results'
        elif nonDialogue:priority='mixed-or-unresolved'
        elif kinds=={'ENpcResident'} and all(t['target'] for t in todos) and todos:
            priority='actor-target-only-candidate'
        else:priority='insufficient-objective-evidence'
        candidateIds[priority].append(q);coverage.update(k for k,v in missing.items() if v)
        phase[ref['genre']][priority]+=1;hints.update(categories)
        rows.append(dict(id=q,name=ref['name'],genre=ref['genre'],order=ref['order'],branch=ref['branch'],nativeId=ref['nativeId'],
            previous=[p['id'] for p in ref['previous']],join=req['previousQuestJoinMeaning'],next=[p['id'] for p in ref['nextScenario']],
            requirements={k:v for k,v in req.items() if k not in ('previousQuests','previousQuestJoin','previousQuestJoinMeaning')},
            params=params,listeners=listeners,todos=todos,issuer=starts,report=end,declaredOrObserved=sorted(categories),
            questBattles=battles,duties=duties,cutscenes=cut,scenes=scenes,hooks=sorted(lua['hooks']),decode=lua['decode']['stats'],
            declaredFamilies=families,sceneAnchors={v:[sc['id'] for sc in scenes if v in sc['instructions']] for v in
                ['quest_offer','quest_accepted','quest_reward','quest_completed','trade','cutscene','yes_no_battle','move','menu','other']},
            allReportedObjectPlacementsExact=all(p and p['frontend']=='exact-base-and-instance' for p in
                [starts,end]+[p for t in todos for p in t['placements']]),
            candidate=priority,missing=missing))
    save('quests.json',rows)
    save('summary.json',dict(base=BASE,questHeader=header,total=len(rows),phase=phase,scope=Counter(r['genre'] for r in rows),activeArrCaps=sorted(caps),
         declarations=hints,missingQuests=coverage,candidates=candidateIds,
         totals={k:sum(len(r[k]) for r in rows) for k in ['params','listeners','todos','scenes','questBattles','duties','cutscenes']},
         fullyPlacedActorCandidates=[r['id'] for r in rows if r['candidate']=='actor-target-only-candidate' and r['allReportedObjectPlacementsExact']],
         nativeDeclarationQuestCounts={k:sum(bool(row['declaredFamilies'][k]) for row in rows) for k in rows[0]['declaredFamilies']},
         dutyCatalogMatches=sum(b['catalogEntry'] for q in rows for b in q['duties']),
         battleCatalogMatches=sum(b['catalogEntry'] for q in rows for b in q['questBattles'])))
if __name__=='__main__': main()
