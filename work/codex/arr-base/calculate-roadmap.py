"""Task22 part1: immutable Git + in-memory own-patch projection; no state, build, socket or game."""
from pathlib import Path
import json,subprocess,re,hashlib,collections,functools,argparse
O=Path(__file__).resolve().parent;R=O.parents[2];parser=argparse.ArgumentParser();parser.add_argument('--base',default='5235e88c02f0f0576cc5b366dd34287ec1b456c6');parser.add_argument('--with-takeover',action='store_true');parser.add_argument('--output',default='roadmap.json');args=parser.parse_args();assert Path(args.output).name==args.output;BASE=args.base;G=['git','-c','safe.directory='+R.as_posix(),'-C',str(R)];cache={};inputs={};virtual={}
def blob(path):
 if path not in cache:
  raw=subprocess.check_output(G+['show',BASE+':'+path]);cache[path]=raw;inputs[path]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 return cache[path]
def text(path):return virtual.get(path,blob(path).decode('utf-8-sig').replace('\r\n','\n'))
def doc(path):return json.loads(text(path))
def apply_patch(path):
 raw=blob(path).decode('utf-8-sig').replace('\r\n','\n');parts=re.split(r'^diff --git ',raw,flags=re.M)[1:]
 for part in parts:
  rows=part.splitlines();rel=rows[0].split(' b/',1)[1]
  if '--- /dev/null' in rows:source=[]
  else:source=text(rel).splitlines()
  out=[];cursor=0;i=1
  while i<len(rows):
   if not rows[i].startswith('@@ '):i+=1;continue
   m=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',rows[i]);assert m,(rel,rows[i]);start=int(m[1])-1 if int(m[1]) else 0;out+=source[cursor:start];cursor=start;i+=1
   while i<len(rows) and not rows[i].startswith('@@ '):
    line=rows[i]
    if line.startswith('\\'):i+=1;continue
    if not line:break
    mark,value=line[0],line[1:]
    if mark in ' -':assert cursor<len(source) and source[cursor]==value,(path,rel,cursor,line,source[cursor:cursor+1]);cursor+=1
    if mark in ' +':out.append(value)
    i+=1
  out+=source[cursor:];virtual[rel]='\n'.join(out)+'\n'
if args.with_takeover:
 for p in ['01-offline-01.patch','02-cutscene.patch','03-event-enemy.patch']:apply_patch('work/codex/takeover/patches/'+p)
unlock=doc('work/codex/unlock/quests.json')['quests'];defs={q['questId']:q for q in doc('data/original-client/quests/definitions-e25d.json')['quests']};cov={q['questId']:q for q in doc('data/original-client/quests/coverage-arr-e25d.json')['quests']};blocked={q['questId']:q for q in doc('data/original-client/quests/playable-blocked-e25d.json')['blocked']};play=doc('data/original-client/quests/playable.json')['quests'];listed={q['questId'] for q in play};assert len(listed)==187
chain=doc('data/story/msq/chain.json');cq={q['id']:q for q in chain['quests']};served={'guild-join','scene-zone-move','hand-over','cutscene'};capmap={'cutscene':'cutscene','event-enemies':'event-enemy','eobj-interact':'eobj','quest-battle':'quest-battle','instance-duty':'instance-duty','event-npc':'event-npc','emote':'emote','attune':'data'}
by={};added=[]
for old in unlock:
 q=dict(old);caps=set(defs.get(q['id'],{}).get('capabilities',cov.get(q['id'],{}).get('capabilities',[])));before=set(q['missing']);q['missing']=sorted((before|{capmap.get(c,'data') for c in caps-served})-{'cutscene'});q['runtime_caps']=sorted(caps);q['listed_01_03']=q['id'] in listed
 if 'data' in q['missing'] and 'data' not in before:added.append(q['id'])
 by[q['id']]=q
assert len(by)==521
TOKENS=['scene-order','eobj','event-enemy','quest-battle','instance-duty','data','kill-binding','kill-k2','emote','event-npc'];cities={'uldah':('烏爾達哈',66130,{'GLA':66104,'PGL':66105,'THM':66106}),'gridania':('格里達尼亞',65575,{'LNC':65621,'ARC':65659,'CNJ':65660}),'limsa':('利姆薩・羅敏薩',65643,{'MRD':65644,'ACN':65645})};main={q['id'] for q in by.values() if q['kind']=='main'};nonmain=set(by)-main
alt={qid:key for key,ids in chain['alternativeGroups'].items() for qid in ids};routeStages={}
for city in cities:
 stages=[];seen=set()
 for qid in chain['routes'][city]:
  if qid not in main:continue
  key=alt.get(qid,'quest:'+str(qid))
  if key in seen:continue
  seen.add(key);members=[x for x in chain['alternativeGroups'].get(key,[qid]) if x in main and x in chain['routes'][city]];stages.append({'key':key,'quests':members,'orderKey':cq[qid]['orderKey']})
 routeStages[city]=stages
# Unknown prerequisites remain false; any requires a genuinely completed candidate, no outside-chain free credit.
def met(q,got):
 req=q['requires'];return not req or (any(x in got for x in req) if q.get('previous_join','all')=='any' else all(x in got for x in req))
@functools.lru_cache(None)
def support(solved,done,listed_only=False):
 got=set(done);eligible=[by[qid] for qid in nonmain if set(by[qid]['missing'])<=set(solved) and (not listed_only or qid in listed)]
 while True:
  new={q['id'] for q in eligible if q['id'] not in got and met(q,got)}
  if not new:return frozenset(got)
  got|=new

def branch(city,job,solved,listed_only=False):
 stages=routeStages[city];choice=cities[city][2][job];solved=tuple(sorted(solved))
 @functools.lru_cache(None)
 def walk(index,done):
  if index==len(stages):return {'length':index,'completed':list(done),'next':None}
  stage=stages[index];members=stage['quests'];members=[x for x in members if x==choice] if stage['key']=='20:'+city else members;got=support(solved,done,listed_only);allowed=[];walls=[]
  for qid in members:
   q=by[qid];missing=sorted(set(q['missing'])-set(solved));unknown=[x for x in q['requires'] if x not in by];notmet=[x for x in q['requires'] if x not in got]
   if not missing and met(q,got) and (not listed_only or qid in listed):allowed.append(qid)
   else:walls.append({'id':qid,'name':q['name'],'missing':missing,'unmet_requires':notmet if not met(q,got) else [],'uncompleted_alternatives':notmet if q.get('previous_join','all')=='any' else [],'prerequisites_met':met(q,got),'unknown_requires':unknown,'previous_join':q.get('previous_join','all'),'not_in_187':qid not in listed})
  if not allowed:return {'length':index,'completed':list(done),'next':{'stage':index+1,'key':stage['key'],'quests':walls}}
  options=[walk(index+1,tuple(sorted((*done,qid)))) for qid in allowed];return max(options,key=lambda x:(x['length'],tuple(-i for i in x['completed'])))
 result=walk(0,());result['start_class']=job;result['last_completed']=[{'id':q,'name':by[q]['name']} for q in result['completed'] if q in stages[result['length']-1]['quests']] if result['length'] else [];return result
@functools.lru_cache(None)
def evaluate(solved):
 out={}
 for city,info in cities.items():
  branches=[branch(city,job,solved) for job in info[2]];out[city]={'city':info[0],'min':min(x['length'] for x in branches),'max':max(x['length'] for x in branches),'branches':branches,'route_stages':len(routeStages[city])}
 return out
base=evaluate(());steps=[];solved=set();priority={t:i for i,t in enumerate(TOKENS)}
for n in range(len(TOKENS)):
 before=evaluate(tuple(sorted(solved)));candidates=[]
 for token in TOKENS:
  if token in solved:continue
  after=evaluate(tuple(sorted(solved|{token})));gain=sum(after[c]['min']-before[c]['min'] for c in cities);gainmax=sum(after[c]['max']-before[c]['max'] for c in cities);candidates.append((gain,gainmax,-priority[token],token,after))
 gain,gainmax,_,token,after=max(candidates,key=lambda x:x[:3]);solved.add(token);steps.append({'order':n+1,'token':token,'gain_sum_city_min':gain,'gain_sum_city_max':gainmax,'sum_city_min':sum(after[c]['min'] for c in cities),'cities':after,'candidate_gains':[{'token':c[3],'gain_min':c[0],'gain_max':c[1]} for c in candidates],'classification':'INFERRED counterfactual: every data/scene/rules gap carrying this token is genuinely repaired, not just a capability constant opened.'})
# Historical data56 partition, preserving secondary origins.
data56=[]
for q in unlock:
 if 'data' not in q['missing']:continue
 d=defs.get(q['id']);reasons=blocked.get(q['id'],{}).get('reasons',[]);caps=set(d.get('capabilities',[])) if d else set();other=[r for r in reasons if not any(s in r.lower() for s in ['order-dp','scene mapping','k2','bnpcname','kill target'])];unmapped=sorted(caps-served-set(capmap))
 if q.get('definition_missing') or d is None:category='缺定義';method='由既有record建立可被QuestCatalog讀的完整步驟；不可只列入playable。'
 elif unmapped or any('not an msq or class/job' in x.lower() or 'grand company requirement' in x.lower() or 'systems not available' in x.lower() for x in other):category='能力還沒對應';method='分開審查use-action／解鎖任務群組範圍／軍團條件；不是補一個data開關。'
 else:category='缺欄位';method='逐筆補配置、目標型別／位置、UI8計數器或戰鬥入口映射；不足的保持OPEN。'
 data56.append({'id':q['id'],'name':q['name'],'category':category,'unmapped_caps':unmapped,'data_origin_reasons':other,'all_blocked_reasons':reasons,'definition_missing':d is None,'repair':method,'all_missing':q['missing'],'classification':'MEASURED-static reason classification; proposed repair INFERRED/OPEN'})
assert len(data56)==56
# MSQ required duties in story order, data availability distinct from runtime/live.
index=doc('data/original-client/duties/index.json');dindex={x['cfc']:x for x in index['duties']};skills=doc('work/codex/pack10/mob-skills.json')['mobs'];duties={}
for qid in main:
 q=defs.get(qid,{})
 for ins in q.get('instances',[]):
  cid=ins['cfcId'];row=duties.setdefault(cid,{'cfc':cid,'name':ins.get('name'),'level':ins.get('levelRequired'),'quests':[],'first_city_stages':{}});row['quests'].append({'id':qid,'name':by[qid]['name'],'orderKey':cq.get(qid,{}).get('orderKey')})
for row in duties.values():
 row['quests'].sort(key=lambda q:(q['orderKey'] or 99999,q['id']));qset={x['id'] for x in row['quests']}
 for city,stages in routeStages.items():
  ix=[i+1 for i,s in enumerate(stages) if qset&set(s['quests'])];row['first_city_stages'][city]=min(ix) if ix else None
 cid=row['cfc'];row['data_index_present']=cid in dindex;row['runtime_status']='CFC4既有實機報告；其餘資料存在不代表已掛載/跑通，交Claude。' if cid in dindex else '沒有此cfc的現成duties資料檔；OPEN。'
 if cid in dindex:
  detail=doc('data/original-client/duties/'+dindex[cid]['file']);groups=detail.get('monsterGroups',[]);names={g['placement']['bnpcNameId'] for g in groups if g.get('placement',{}).get('bnpcNameId')};bossnames={b['bnpcNameId'] for b in detail.get('bosses',[]) if b.get('bnpcNameId')};row['data_counts']=dindex[cid]['counts'];row['data_gaps']=dindex[cid]['gaps'];row['pack10']={'distinct_placement_names':len(names),'covered_name_ids':sorted(x for x in names if str(x) in skills),'uncovered_name_ids':sorted(x for x in names if str(x) not in skills),'boss_names':len(bossnames),'boss_covered':sorted(x for x in bossnames if str(x) in skills),'timeline_files':['chopper','madison1','madison2','denn'] if cid==4 else [],'note':'BNpcName→action coverage only; role/placement and runtime integration still separate; pct/timing INFERRED.'}
  pairs={(g['placement']['bnpcNameId'],g.get('model',{}).get('bnpcBase',0)) for g in groups if g.get('placement',{}).get('bnpcNameId')}
  usable=lambda pair:any(not a.get('bases') or pair[1] in a['bases'] for a in skills.get(str(pair[0]),{}).get('actions',[]))
  row['pack10']['distinct_name_base_pairs']=len(pairs);row['pack10']['covered_name_base_pairs']=[list(pair) for pair in sorted(pairs) if usable(pair)];row['pack10']['base_filter_source']='src/Reimagined.Server/MonsterSkills.cs:73'
 else:row['pack10']={'coverage':'OPEN: no verified duty placement names to join, do not match by similar name.'}
duties=sorted(duties.values(),key=lambda x:(min((q['orderKey'] for q in x['quests'] if q['orderKey'] is not None),default=99999),x['cfc']))
# Source path/line evidence from exact projected source, not dirty physical files.
needles={'work/original-client-run/event_flow.py':['SUPPORTED_CAPABILITIES =','def unsupported_capabilities','def _available','if unsupported_capabilities(q):',"OF_QUEST_ALLOW_HANDOVER",'aetheryte-op','def _resolve_talk'],'src/Reimagined.Runs/ClientQuests.cs':['FrontServedCapabilities =','private bool Reachable','Capabilities.Any','attune-first','public static','IsK1Step','K2','EventEnemyKilled','Interact('],'src/Reimagined.OriginalFront/QuestHost.cs':['battle-result','event-enemy','case "interact"','case "emote"','unknown-op'],'work/e25d/tools/build_playable_e25d.py':['caps.add("attune")','no scene mapping','order-dp','K2','no UI8','deliver-item target','FRONT_SERVED','before_listed','not an MSQ'],'work/original-client-run/bridge_front.py':['cfc == 4','cfcId','duty_sastasha','def r_gauge'],'src/Reimagined.Server/MonsterSkills.cs':['Attacks(int bnpcNameId','var usable ='], 'work/original-client-run/duty_sastasha.py':['def load','director-'], 'src/Reimagined.OriginalFront/Program.cs':['DutyWorldEnter','SetQuestSpawns','director-{cfc}','OF_DUTY']};proof={}
for file,terms in needles.items():
 s=text(file);proof[file]=[{'line':i,'term':term,'text':line.strip()[:240]} for i,line in enumerate(s.splitlines(),1) for term in terms if term in line]
runtime_map={'event-enemy':'event-enemies','eobj':'eobj-interact','quest-battle':'quest-battle','instance-duty':'instance-duty','emote':'emote','event-npc':'event-npc'};historical=collections.Counter(t for q in unlock for t in q['missing']);effective=collections.Counter(t for q in by.values() for t in q['missing']);counts=[]
for token in ['cutscene',*TOKENS]:
 affected=[q for q in by.values() if token in q['missing']];counts.append({'token':token,'historical_blocked':historical[token],'baseline_blocked':len(affected),'only_this':sum(q['missing']==[token] for q in affected),'multiple':sum(len(q['missing'])>1 for q in affected),'quest_ids':[q['id'] for q in affected],'runtime_capability':runtime_map.get(token,'cutscene' if token=='cutscene' else None),'warning':'synthetic gap class; not a runtime capability' if token not in runtime_map and token!='cutscene' else 'Both front and rules constants must be aligned; implementations/data/listing also required.'})
actual_cap_allowed=[q['questId'] for q in play if set(q.get('capabilities',[]))<=served];cap_only=[]
for token in TOKENS:
 cap=runtime_map.get(token);allowed=set(listed) # Opening constants alone never supplies new listing/data.
 cap_only.append({'token':token,'runtime_cap':cap,'listed_after':187,'newly_admitted_by_constant_only':len([q for q in play if set(q.get('capabilities',[]))<=served|({cap} if cap else set())])-len(actual_cap_allowed),'cities':{city:{'min':min(branch(city,job,{token} if cap else set(),listed_only=True)['length'] for job in cities[city][2]),'max':max(branch(city,job,{token} if cap else set(),listed_only=True)['length'] for job in cities[city][2])} for city in cities},'note':'Constants-only change on the existing187 list; no generator/data repaired. Counts are cap-filter candidates, not all availability conditions.'})
# Next atomic proposal: align existing attune flow's two constant lists only, while preserving every other data gap.
original_missing={qid:list(by[qid]['missing']) for qid in added}
for qid in added:by[qid]['missing']=[('attune-align' if x=='data' else x) for x in by[qid]['missing']]
support.cache_clear();evaluate.cache_clear();atomic=evaluate(('attune-align',))
for qid,missing in original_missing.items():by[qid]['missing']=missing
support.cache_clear();evaluate.cache_clear()
atomic={'token':'attune-align','scope_ids':added,'existing_runtime_flow':'ClientQuestRules.Talk attune-first/attune-aetheryte and EventFlow aetheryte-op already present; no packet guessed.','proposal':'Layer05 should verify and align attune in both capability constants; preserve exact aetheryte-target uncertainty and hand-over policy. Do not open all data.','cap_gate_candidates_after':len([q for q in play if set(q.get('capabilities',[]))<=served|{'attune'}]),'cities':atomic,'classification':'INFERRED atomic forecast only; no patch/build/game run in task22 part1.'}
unknown=sorted({(q['id'],p) for q in by.values() for p in q['requires'] if p not in by})
output={'base':BASE,'base_full':subprocess.check_output(G+['rev-parse',BASE]).decode().strip(),'projection':('Git base + own takeover01–03 applied in memory with every context checked' if args.with_takeover else 'Claude E26 committed Git sources, no extra takeover patch application')+'; normalized LF for static inspection only, no disk checkout/patch apply','scope':{'quests':521,'main':298,'class':183,'other':40,'label':'Task12/22 ARR scope; do not silently equate with launch-only2.0 or all later expansions.'},'classification':'MEASURED-static inputs; all route/repair forecasts INFERRED; no game measurement','method':{'prerequisites':'Unknown false; all=every known completed, any=at least one genuinely completed. Cycles have no free seed. Non-MSQ support quests use same predicate and are never counted in main length.','continuous':'ScenarioTree ordered city route; alternativeGroups collapse to one station; first class fixed independently for8 branches. At an alternative choose one path that has the longest legal prefix, ties by id. Stop at first unfinishable station; no disconnected reachable counts.','city_table':'min–max across legal starting classes; primary greedy maximizes sum of city minimum lengths, then sum maxima. Grand Company alternatives follow actual Previous joins, not all completed at once.','tie_break':'All equal gains use fixed order scene-order,eobj,event-enemy,quest-battle,instance-duty,data,kill-binding,kill-k2,emote,event-npc; scene-order wins zero-gain tie for Limsa first quest. Zero gains retained.','counterfactual':'Solving a token means genuinely repair every annotated missing order/data/rule, not adding a constant. Aggregate data is many separate repairs. No forecast is a new playable list or live guarantee.','not_modeled':'level/gear/job-guild/GrandCompany choice restrictions beyond Previous; exact scene playback; hand-over requiresOF_QUEST_ALLOW_HANDOVER=1; city181–183 availability/transfer handled byClaude.'},'baseline':{'listed':187,'cap_gate_allowed':len(actual_cap_allowed),'cap_held_ids':sorted(listed-set(actual_cap_allowed)),'served_caps':sorted(served),'cities':base,'extra_semantic_data_ids':added,'extra_semantic_data_reason':'attune in actual definitions/playable maps from attune-aetheryte. Rules talk and aetheryte-op flow already exist, but constants omitattune; not a synonym error and not an entirely missing system.'},'input_graph':list(by.values()),'route_stations':routeStages,'next_atomic_05':atomic,'counts':counts,'greedy':steps,'constants_only':cap_only,'unknown_prerequisites':[{'quest':q,'missing_previous':p} for q,p in unknown],'historical_data56':{'counts':dict(collections.Counter(x['category'] for x in data56)),'quests':data56},'duties':duties,'source_lines':proof,'source_fingerprints':inputs,'opening_territories':'181/182/183 and transition byClaude; no reimplementation here.','next_boundary':'Part1 complete only; layer05 and20B-D/21 not started. 20E can now rebase-check against5235e88; parent handles that task separately.'}
(O/args.output).write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'baseline187':187,'capAllowed':len(actual_cap_allowed),'cityLengths':{k:[v['min'],v['max']] for k,v in base.items()},'historicalData56':output['historical_data56']['counts'],'extra_attune':added,'greedy':[(x['token'],x['gain_sum_city_min'],{k:[v['min'],v['max']] for k,v in x['cities'].items()}) for x in steps],'duties':len(duties)},ensure_ascii=True))
