from pathlib import Path
import json,sys,hashlib,re
O=Path(__file__).resolve().parent;R=O.parents[2];G=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd');P=Path('D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema/Quest.json')
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
old=rd(O/'08-kill-talk.json');records=rd(R/'work/quest-data/cache/records.json');ids={x['id'] for x in old['quests']}|{65621,65659,65660,65644,65645,66104,66105,66106}
schema=rd(P);assert hashlib.sha256((G/'Quest.exh').read_bytes()).hexdigest()==schema['header_sha256']
fields=[f for f in schema['fields'] if f['name'].startswith(('QuestListenerParams[','QuestParams[')) or f['name']=='Name']
sys.path.insert(0,str(R/'tools/job_audit'));from local_excel import read_sheet
sheet=read_sheet(G,'Quest',row_ids=ids,source_columns={f['original_index'] for f in fields});cols={c['sourceColumn']:c for c in sheet.columns};mapping={}
for f in fields:
 c=cols[f['original_index']];assert c['offset']==f['original_offset'] and c['type']==f['original_type_code'];mapping[f['name']]=c['name']
native={qid:{n:row[c] for n,c in mapping.items()} for qid,row in sheet.rows.items()}
rawkeys={'index':None,'listener':'Listener','conditionType':'ConditionType','conditionValue':'ConditionValue','actorSpawnSeq':'ActorSpawnSeq','actorDespawnSeq':'ActorDespawnSeq','questUInt8A':'QuestUInt8A','behavior':'Behavior'}
def listeners(qid):
 row=native[qid];out=[]
 for i in range(64):
  prefix=f'QuestListenerParams[{i}].';r={k[len(prefix):]:v for k,v in row.items() if k.startswith(prefix)}
  if not r.get('Listener'):continue
  d={'index':i};d.update({k:r[v] for k,v in rawkeys.items() if v});d['extra_native_fields']={k:v for k,v in r.items() if k not in rawkeys.values()};out.append(d)
 return out
defs={q['questId']:q for q in rd(R/'data/original-client/quests/definitions-e25d.json')['quests']}
quests=[];raw_agree=[]
for previous in old['quests']:
 qid=previous['id'];q=records[str(qid)];raw=listeners(qid);cache={x['index']:x for x in q['listenerParamsRaw']};mismatch=[]
 for row in raw:
  for key in rawkeys:
   if cache.get(row['index'],{}).get(key)!=row.get(key):mismatch.append({'index':row['index'],'key':key,'cache':cache.get(row['index'],{}).get(key),'native':row.get(key)})
 assert not mismatch,(qid,mismatch)
 raw_agree.append(qid)
 kill_steps=[];talk_steps=[]
 normalized=previous.get('steps') or [{'seq':s.get('seq'),'type':s.get('type'),'hasKills':bool(s.get('kills')),'targetEnpc':s.get('targetEnpc',[])} for s in defs[qid].get('steps',[]) if s.get('type')=='kill' or s.get('targetEnpc')]
 for step in normalized:
  seq=step['seq'];rs=next((s for s in q['steps'] if s['seq']==seq),{})
  if step['hasKills']:
   members=[]
   for kill in rs.get('kill') or []:
    base=kill['bnpcBaseId'];level=kill.get('layoutLevelRow');slots=[]
    for row in raw:
     if row['listener']!=base:continue
     item=dict(row);item['matches_exact_Level']=bool(level and row['conditionType']==3 and row['conditionValue']==level);item['matches_visibility_start_to_derived_step']=row['actorSpawnSeq']==seq;slots.append(item)
    members.append({'bnpcBaseId':base,'layoutLevelRow':level,'raw_slots':slots})
   kill_steps.append({'derived_seq':seq,'members':members,'raw_source':f'Quest#{qid}.QuestListenerParams[*]'})
  targets=step.get('targetEnpc') or []
  if targets:
   npcs=[]
   for npc in targets:
    enpc=npc['enpcBaseId'];cases=[x for x in q.get('luaBindings',{}).get('isAcceptEvent',[]) if x.get('actorValue')==enpc]
    npcs.append({'enpcBaseId':enpc,'name':npc.get('name'),'raw_slots':[x for x in raw if x['listener']==enpc],'lua_accept_cases':cases,'lua_accept_sequences':sorted({x['seq'] for x in cases if x.get('returns') is True}),'meaning':'IsAcceptEvent availability, not proof of server-side killed-all predicate'})
   talk_steps.append({'derived_seq':seq,'targets':npcs})
 ks={x['derived_seq'] for x in kill_steps};ts={x['derived_seq'] for x in talk_steps};same=sorted(ks&ts)
 quests.append({'id':qid,'name':q['name'],'kill_sequences':sorted(ks),'talk_sequences':sorted(ts),'same_derived_sequences':same,'kill_listeners':kill_steps,'talk_listeners':talk_steps,'raw_cache_matches_native':True,'server_credit_sequence':'OPEN: ActorSpawnSeq/ActorDespawnSeq are visibility; derived step and IsAcceptEvent do not establish on-kill progression or kills-before-talk'})
result={'evidence':'MEASURED-static native Quest field values, with derived step mapping explicitly distinguished','schema':'codex-k2-raw-listeners/2','count':len(quests),'native_reader':'tools/job_audit/local_excel.py','native_quest_rows_read':len(native),'native_source_files':sheet.sources,'schema_reference':{'path':P.relative_to(P.parents[4]).as_posix(),'header_sha256':schema['header_sha256'],'schema_json_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'physical_layout_verified':True,'semantics':'Pinned schema names are community meanings; matching bytes verify layout, not server predicates.'},'records_source':{'path':'work/quest-data/cache/records.json','sha256':hashlib.sha256((R/'work/quest-data/cache/records.json').read_bytes()).hexdigest(),'raw_listener_rows_agree':len(raw_agree)},'raw_parser':'work/quest-data/build_quest_steps.py:201','quests':quests,'same_derived_sequence_quests':[q['id'] for q in quests if q['same_derived_sequences']],'OPEN':'Every same-sequence flag means coexisting normalized steps, not a verified kills-before-talk rule. Raw slot/index/window and IsAcceptEvent branches are retained to support later server-script verification.'}
(O/'08-kill-talk.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
opening=rd(O/'03-opening.json');validation=[]
for row in opening['quests']:
 qid=row['id'];n=native[qid];params={}
 for key,val in n.items():
  if key.startswith('QuestParams[') and key.endswith('.ScriptInstruction') and val:
   stem=key.rsplit('.',1)[0];params[val]=n.get(stem+'.ScriptArg')
 for key in ['TERRITORYTYPE0','POPRANGE0']:assert row[key]==params.get(key),(qid,key,row[key],params.get(key))
 row['native_quest_verified']=True;row['native_instructions']={key:val for key,val in params.items() if key.startswith(('TERRITORYTYPE','POPRANGE'))};row['previousQuests']=q=records[str(qid)]['requirements']['previousQuests'];validation.append(qid)
firsts=[65575,65643,66130];chains=[]
for first in firsts:
 follow=[{'id':int(qid),'name':q['name'],'startClassVariant':q['requirements'].get('startClassVariant')} for qid,q in records.items() if first in [x.get('id') if isinstance(x,dict) else x for x in q.get('requirements',{}).get('previousQuests',[])]]
 chains.append({'firstQuest':first,'direct_followups':follow})
opening['native_verification']={'reader':'tools/job_audit/local_excel.py','Quest_EXH_sha256':schema['header_sha256'],'verified_rows':validation};opening['same_build_first_quest_chains']=chains;opening['substitution']='None required: all seven requested IDs are present and directly follow the three first quests. 65644/65645 lack exact TERRITORYTYPE0/POPRANGE0 instructions; retain null. Ul dah additionally has THM variant66106, omitted in the question.';opening['OPEN']='Absence of exact instructions is not a version mismatch. Current server starts in canonical towns; these table links do not prove travel out of opening territories.'
(O/'03-opening.json').write_text(json.dumps(opening,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'quests':len(quests),'native_rows':len(native),'cache_raw_matches':len(raw_agree),'same_derived_sequence':len(result['same_derived_sequence_quests']),'opening_verified':len(validation)}))
