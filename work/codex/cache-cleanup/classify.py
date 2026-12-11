from pathlib import Path
import json,re,collections,fnmatch,os
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
files=json.loads((O/'state-metadata.local.json').read_text(encoding='utf-8'));refs=json.loads((O/'source-references.json').read_text(encoding='utf-8'));runtime=json.loads((R/'work/codex/data-upload/runtime-cache.json').read_text(encoding='utf-8'))
# Only two legacy-route producers are known to supply today's runtime inputs.
for ref in refs:
 if ref.get('note') and ref['source'] not in {'tools/engine_route/prepare_field_hunts.py','tools/engine_route/prepare_town_district.py'}:ref['category']='legacy-client';ref['note']='navigation/district names alone do not prove mainline use'
(O/'source-references.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf-8')
keep={x['path']:x for x in runtime['files']};ancestors=set()
for p in keep:
 bits=p.split('/')
 for n in range(3,len(bits)):ancestors.add('/'.join(bits[:n]))
# Split only the three mixed trees at boundaries around exact runtime files. Other top-level cache families are atomic.
def unit(p):
 bits=p.split('/')
 if p.startswith('state/conversion-cache/'):
  n=3
  while '/'.join(bits[:n]) in ancestors and n<len(bits):n+=1
  return '/'.join(bits[:n])
 if p.startswith('state/assets.sqlite'):return 'state/assets.sqlite（含WAL/SHM）'
 return '/'.join(bits[:2]) if len(bits)>2 else p
units={}
for f in files:
 key=unit(f['path']);b=units.setdefault(key,{'path':key,'files':0,'bytes':0,'paths':[]});b['files']+=1;b['bytes']+=f['bytes'];b['paths'].append(f['path'])
def overlaps(target,u):
 target=re.sub(r'\{[^}]*\}|%[sd]','*',target)
 if target=='state/conversion-cache':return False
 if target.startswith('state/conversion-cache/') and len(target.split('/'))<3:return False
 prefix=re.split(r'[*?]',target)[0].rstrip('/')
 if '*' not in target:return u==target or u.startswith(target+'/') or target.startswith(u+'/')
 return fnmatch.fnmatchcase(u,target) or fnmatch.fnmatchcase(u,target+'/*') or (prefix and (u==prefix or u.startswith(prefix+'/') or prefix.startswith(u+'/')))
def evidence_for(u):
 lookup='state/assets.sqlite' if u.startswith('state/assets.sqlite（') else u
 return [x for x in refs if overlaps(x['target'],lookup)]
rows=[]
for u,b in units.items():
 evidence=evidence_for(u);cats=collections.Counter(x['category'] for x in evidence);main_exact=u in keep
 if main_exact:
  choice='一定要留';kind='主線條件式執行讀取';impact='刪除將失去相應碰撞／區域提供、出生點、導航、風脈或音樂功能';ev=[{'source':keep[u]['source'],'line':None,'target':u,'category':'runtime-exact'}]+evidence
 elif cats['manual-hold']:
  choice='要我決定';kind='歷史轉換紀錄價值未決';impact='未找到程式讀取，但刪除會失去原場次轉換紀錄，不能等價重建';ev=evidence
 elif cats['tool']:
  choice='要我決定';kind='重新產生／資料工具引用';impact='對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀';ev=evidence
 elif cats['test']:
  choice='要我決定';kind='測試引用（可能兼舊用戶端）';impact='所列測試或其舊用戶端情境可能無法重跑；不影響已逐檔保留的主線快取';ev=evidence
 elif cats['runtime-source']:
  choice='要我決定';kind='主線來源靜態引用待解析';impact='未把未解析動態路徑冒充可刪；需確認呼叫分支';ev=evidence
 elif cats['data-binding']:
  choice='要我決定';kind='設定／資料綁定待確認消費端';impact='可能影響既有配方或呈現綁定，未證明僅舊用戶端';ev=evidence
 elif cats['legacy-client']:
  choice='可以刪';kind='只有舊自製用戶端路線有靜態引用';impact='舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換';ev=evidence
 elif u.startswith('state/conversion-cache/'):
  choice='可以刪';kind='未找到具體程式／工具／測試路徑引用';impact='會失去此批舊轉換輸出；動態引用仍OPEN，保證範圍限已核對來源，不宣稱無歷史證據價值';ev=[]
 else:
  choice='要我決定';kind='非轉換快取的歷史／執行／工具資料';impact='可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原';ev=evidence
 # A remaining resource unit may be shared by old-render and generator roots: never put it into deletion script if any tool/test ref exists.
 tests=sorted({x['source'] for x in evidence if x['category']=='test'})
 suite=[]
 for p in tests:
  if p.startswith('work/original-client-run/test_'):yes=True
  elif p.startswith('tests/client/'):yes=False
  else:yes=any('/Reimagined.'+s+'/' in p or '/Reimagined.'+s+'.Checks/' in p for s in ['Combat','Runs','Domain','JobEngine','JobQuests','Server','JobSim','Items','Quests','Travel','Duty','Store'])
  suite.append({'test':p,'in_e14_runner':yes})
 legacy_checks=sorted({x['source'] for x in evidence if x['source'].endswith('Check.gd')})
 for check in legacy_checks:
  if not any(x['test']==check for x in suite):suite.append({'test':check,'in_e14_runner':False,'route':'legacy Godot check'})
 tools=sorted({x['source'] for x in evidence if x['category'] in {'tool','legacy-client'}})
 rows.append({'path':u,'files':b['files'],'bytes':b['bytes'],'choice':choice,'kind':kind,'impact':impact,'regeneration':'未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建','evidence':ev[:30],'evidence_total':len(ev),'tests':suite,'tools':tools,'input_sources_present':{'game_install':(Path('D:/Download/FINAL FANTASY XIV TC/game')).is_dir(),'asset_pack':Path('D:/Download/nj4h96').is_dir(),'asset_index':(R/'state/assets.sqlite').is_file()},'exact_runtime':main_exact})
summary={}
for c in ['一定要留','可以刪','要我決定']:
 group=[x for x in rows if x['choice']==c];summary[c]={'groups':len(group),'files':sum(x['files'] for x in group),'bytes':sum(x['bytes'] for x in group)}
assert sum(x['files'] for x in rows)==len(files);assert sum(x['bytes'] for x in rows)==sum(x['bytes'] for x in files)
assert len([x for x in rows if x['exact_runtime']])==len(keep)
(O/'classification.json').write_text(json.dumps({'summary':summary,'units':rows,'runtime_keep_paths':sorted(keep)},ensure_ascii=False,indent=2),encoding='utf-8')
# First-level folder summary includes mixed labels, never claims a whole mixed tree can be removed.
first=[]
for name in sorted({x['path'].split('/')[2] for x in files if x['path'].startswith('state/conversion-cache/')}):
 prefix='state/conversion-cache/'+name;part=[x for x in rows if x['path']==prefix or x['path'].startswith(prefix+'/')];first.append({'path':prefix,'files':sum(x['files'] for x in part),'bytes':sum(x['bytes'] for x in part),'choices':dict(collections.Counter(x['choice'] for x in part)),'kinds':sorted({x['kind'] for x in part})})
(O/'first-level.json').write_text(json.dumps(first,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'summary':summary,'first_level':first},ensure_ascii=False))
