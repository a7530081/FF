from pathlib import Path
import json,sys,copy,re,collections,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];sys.path.insert(0,str(R/'tools/job_audit'));from local_excel import read_sheet
native=json.loads((O/'native-actions.json').read_text(encoding='utf-8'));A={int(k):v for k,v in native['rows'].items()};N=json.loads((O/'native-names.json').read_text(encoding='utf-8'));join=json.loads((R/'work/e24/mob-action-join.json').read_text(encoding='utf-8'));engine=json.loads((R/'data/original-client/monster-skills.json').read_text(encoding='utf-8'));research=json.loads((R/'work/e25a/research/sastasha.json').read_text(encoding='utf-8'))
G=Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd');omen_ids={int(a.get('Omen') or 0) for a in A.values()};om=read_sheet(G,'Omen',None,row_ids=omen_ids);omens={i:r.get('Column0') for i,r in om.rows.items()}
checks=[];mismatches=[];versions=collections.defaultdict(list)
for mid,m in engine['mobs'].items():
 assert m['name']==N[mid],(mid,m['name'],N[mid])
 for a in m['actions']:
  r=A[a['actionId']]
  pairs={'name':r['Name'],'castSeconds':r['Cast100ms']/10,'recastSeconds':r['Recast100ms']/10,'castType':r['CastType'],'effectRange':r['EffectRange'],'xAxisModifier':r['XAxisModifier'],'rangeRaw':r['Range']}
  for k,v in pairs.items():
   if a.get(k)!=v:mismatches.append({'mob':int(mid),'action':a['actionId'],'field':k,'old':a.get(k),'native':v});a[k]=v
  a['basis']={'name':'MEASURED-static','castSeconds':'MEASURED-static','recastSeconds':'MEASURED-static','geometryInterpretation':'INFERRED','pctMaxHp':'INFERRED','statuses':'INFERRED'}
  a['damageTier']='pct_'+str(a['pctMaxHp']).replace('.','_');versions[a['actionId']].append((int(mid),a))
missing=[(i,m) for i,m in join['mobs'].items() if not m.get('actions')];assert len(missing)==135;assert set(engine['mobs'])=={i for i,m in join['mobs'].items() if m.get('actions')}
unbound=[]
for mid,m in missing:
 assert m['name_tc']==N[mid]
 reasons=sorted({x.get('reason','未採用候選') for x in m.get('unadopted_actions',[])}) or ['未找到有內容／配置出處可核對的怪物→技能證據']
 unbound.append({'bnpcNameId':int(mid),'name':N[mid],'status':'OPEN','reasons':reasons,'bases':sorted({p['bnpcBase'] for p in m.get('placements',[])}),'territories':m.get('territories',[]),'unadopted_candidate_groups':len(m.get('unadopted_actions',[])),'basis':'name MEASURED-static; association OPEN'})
(O/'unbound-135.json').write_text(json.dumps(unbound,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['結論：446個會出現的怪名中311已有技能、135仍OPEN；逐項原因沿用現有內容配對證據，不靠同名硬綁。','', '| BNpcName | 繁中名 | 原因 |','| ---: | --- | --- |']
for m in unbound:lines.append(f"| {m['bnpcNameId']} | {m['name']} | {'；'.join(m['reasons']).replace('|','/')} |")
(O/'unbound-135.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
# Runtime reader consumes mobs; the flat skills view is for the handbook validator only.
skills=[];shape_map={1:'single',2:'circle',3:'cone',4:'line',5:'circle',13:'cone'}
for sid,r in sorted(A.items()):
 v=versions.get(sid,[]);sample=v[0][1] if v else {};shape=shape_map.get(r['CastType']);assert shape,(sid,r)
 pct=sorted({a['pctMaxHp'] for _,a in v}) or [5.5]
 b={'name':'MEASURED-static','cast_seconds':'MEASURED-static','shape':'INFERRED','range':'MEASURED-static','width':'MEASURED-static','omen':'MEASURED-static','damage_tier':'INFERRED' if len(pct)==1 else 'OPEN'}
 row={'id':sid,'name':r['Name'],'cast_seconds':r['Cast100ms']/10,'shape':shape,'range':r['EffectRange'] if shape!='single' else r['Range'],'omen':r['Omen'] or None,'omen_path':omens.get(r['Omen']),'damage_tier':'pct_'+str(pct[0]).replace('.','_') if len(pct)==1 else None,'basis':b,'native_cast_type':r['CastType']}
 if row['range'] < 0:
  row['native_range']=row['range'];row['range']=None;b['range']='OPEN';row['range_note']='native Range=-1；實際距離未從Action列確定，runtime沿用既有radius推定'
 if shape=='cone':
  match=re.search(r'fan(\d{3})',omens.get(r['Omen']) or '');row['angle']=int(match.group(1)) if match else sample.get('angle');b['angle']='MEASURED-static' if match else 'INFERRED' if row['angle'] else 'OPEN'
 if shape in ['line','cross']:row['width']=r['XAxisModifier'] or None;b['width']='MEASURED-static' if row['width'] else 'OPEN'
 if len(pct)>1:row['per_mob_damage']={str(i):a['pctMaxHp'] for i,a in v};row['note']='Action351同技能在既有怪物配對有0/20兩種工程傷害，flat不選單一值；runtime採各mob的pctMaxHp（INFERRED）。'
 skills.append(row)
engine.update(version=1,damage_tiers={'pct_0_0':0,'pct_5_5':5.5,'pct_10_0':10,'pct_20_0':20},skills=skills,codex={'basis':'runtime mobs preserved from existing engine dataset; all scalar sheet fields rechecked locally','nativeEvidence':'native-actions.json','flatView':'not consumed by engine; validator interface; radius excludes per-monster inferred hitbox'})
(O/'mob-skills.json').write_text(json.dumps(engine,ensure_ascii=False,indent=1),encoding='utf-8')
# Timings mirror the current engine firstUse/recast policy; they are never presented as a verified original rotation.
T=O/'timelines';T.mkdir(exist_ok=True)
def timeline(key):
 b=research['bossActions'][key];out={'version':1,'content_id':4,'territory':1036,'boss':{'name':N[str(b['bnpcNameId'])],'bnpc_name_id':b['bnpcNameId'],'bnpc_base_id':b['bnpcBase']},'auto_attack':{'skill':870 if key in ['chopper','madison1'] else 7,'interval':3.0,'basis':'INFERRED','source':'MonsterSkills.cs AutoSeconds; Action存在不等於實際攻擊間隔'},'entries':[],'status':'INFERRED current-engine scheduling proposal; original boss rotation OPEN'}
 mob=engine['mobs'].get(str(b['bnpcNameId']),{})
 ids={'chopper':[351],'madison1':[],'madison2':[1000],'denn':[556,722,834]}[key]
 for sid in ids:
  a=next(a for a in mob['actions'] if a['actionId']==sid and (not a.get('bases') or b['bnpcBase'] in a['bases']));rec=max(6,a['recastSeconds']) if a['recastSeconds']>0 else 10
  out['entries'].append({'when':{'every':rec,'start':a.get('firstUseSeconds',0)},'skill':sid,'target':'self' if a.get('origin')=='self' else 'tank','basis':'INFERRED','source':'existing MonsterSkills.cs minimum sheet recast6 / default10 and current row firstUse; scalar cast/recast see native-actions.json','original_first_use':'OPEN' if not a.get('firstUseSeconds') else 'REF Sapphire; not measured TC'})
 if key=='madison1':out['expect']={'retreat_hp_below':50};out['entries'].append({'when':{'hp_below':50},'retreat':True,'basis':'INFERRED','source':'Sapphire Madison.json hpPctBetween0..50; Kawari only advances on death (conflict)'})
 if key=='madison2':out['entries'].append({'when':{'hp_below':50},'summon':{'name':N['1205'],'count':4,'bnpc_name_id':1205},'basis':'INFERRED','source':'Sapphire Madison2 Hounds; LogMessage2038 confirms wording; exact placement pairing unresolved in reference'})
 (T/(key+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
for key in ['chopper','madison1','madison2','denn']:timeline(key)
# Data/flow table, using our existing research and cross-checking every EObj against the installed duty dataset.
cfc=json.loads((R/'data/original-client/duties/cfc-4.json').read_text(encoding='utf-8'));duties={e['eobjBase'] for e in cfc['eventObjects']};gimmicks=json.loads((R/'data/original-client/duties/eobj-gimmicks.json').read_text(encoding='utf-8'))['eobjs'];steps=research['steps'];objs=[]
for e in research['eobjs']:
 assert e['eobjBase'] in duties
 use=[{'order':i,'step':st['id'],'trigger':st['trigger'],'source':st['source']} for i,st in enumerate(steps) if e['eobjBase'] in st.get('eobjs',[])]
 objs.append({'eobj':e['eobjBase'],'name':e['tcName'],'position':e['position'],'gimmick':gimmicks.get(str(e['eobjBase'])),'flow':use,'basis':'layout/name MEASURED-static; flow INFERRED from reference'})
objs.sort(key=lambda e:(e['flow'][0]['order'] if e['flow'] else 999,e['eobj']));(O/'sastasha-objects.json').write_text(json.dumps(objs,ensure_ascii=False,indent=2),encoding='utf-8');(O/'sastasha-flow.json').write_text(json.dumps([{'order':i,'id':s['id'],'trigger':s['trigger'],'eobjs':s.get('eobjs',[]),'source':s['source'],'note':s.get('notes',''),'basis':'INFERRED reference behavior, local object IDs crosschecked'} for i,s in enumerate(steps)],ensure_ascii=False,indent=2),encoding='utf-8')
lines=['結論：依參考流程排序，所有物件ID已回對cfc-4；不代表目前導演都已實作。','', '| EObj | 名稱 | Accessor列/型別 | handlerType | 流程／來源 |','| ---: | --- | --- | ---: | --- |']
for e in objs:
 g=e['gimmick'] or {};acc=e.get('flow') or [];ga=g.get('gimmickAccessor') or {};kind=str(ga['row'])+'/'+str(ga['type']) if ga else '—';lines.append(f"| {e['eobj']} | {e['name'] or '（無名稱）'} | {kind} | {g.get('handlerType','—')} | "+'; '.join(x['step']+' '+x['source'] for x in acc)+' |')
(O/'sastasha-objects.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
summary={'runtime_mobs':len(engine['mobs']),'runtime_actions':sum(len(m['actions']) for m in engine['mobs'].values()),'flat_actions':len(skills),'unbound':len(unbound),'native_scalar_mismatches_corrected':mismatches,'objects':len(objs),'objects_with_accessor':sum(bool((e['gimmick'] or {}).get('gimmickAccessor')) for e in objs),'unique_accessor_rows':len({e['gimmick']['gimmickAccessor']['row'] for e in objs if (e['gimmick'] or {}).get('gimmickAccessor')}),'flow_steps':len(steps),'timelines':4,'input_sha256':hashlib.sha256((R/'data/original-client/monster-skills.json').read_bytes()).hexdigest()};(O/'build-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))
