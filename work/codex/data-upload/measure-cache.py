from pathlib import Path
import json,re,stat,collections
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
meta=json.loads((R/'work/codex/data-inventory/manifest.local.json').read_text(encoding='utf-8'));idx=json.loads((R/'data/territories/served-index.json').read_text(encoding='utf-8'))
entries=idx.get('territories',{});served={bg for bg,e in entries.items() if e.get('served') is not None}
zones=json.loads((R/'config/travel/fields.json').read_text(encoding='utf-8'));zone_ids={str(x.get('id',x.get('Id'))) for x in zones}
rules=[('collision',re.compile(r'^state/conversion-cache/territories/([^/]+)/collision/collision\.rcol$'),'src/Reimagined.Server/Territories.cs:121,137,162'),('markers',re.compile(r'^state/conversion-cache/territories/([^/]+)/scene/markers\.json$'),'src/Reimagined.Server/Territories.cs:138,245'),('spawns-fallback',re.compile(r'^state/conversion-cache/territories/([^/]+)/spawns/spawns\.json$'),'src/Reimagined.Server/FieldWorld.cs:167-173; conditional fallback when data dataset absent'),('music',re.compile(r'^state/conversion-cache/territories/([^/]+)/music/music\.json$'),'src/Reimagined.Server/FieldWorld.cs:222-225'),('navigation',re.compile(r'^state/conversion-cache/field-hunts/([^/]+)/navigation\.json$'),'src/Reimagined.Server/FieldTravel.cs:119-121'),('region',re.compile(r'^state/conversion-cache/field-hunts/([^/]+)/region\.json$'),'src/Reimagined.Server/FieldTravel.cs:141'),('uldah-district',re.compile(r'^state/conversion-cache/towns/uldah/district\.json$'),'src/Reimagined.Server/Territories.cs:174-177')]
rows=[];errors=[]
for f in meta:
 for kind,pattern,source in rules:
  m=pattern.match(f['path'])
  if not m:continue
  try:
   st=(R/f['path']).lstat()
   if getattr(st,'st_file_attributes',0)&0x400 or not stat.S_ISREG(st.st_mode):raise ValueError('non-regular-or-link')
   active=(m.group(1) in served or (kind=='collision' and m.group(1)=='f1r1')) if kind in {'collision','markers','spawns-fallback','music'} else (m.group(1) in zone_ids if kind in {'navigation','region'} else True)
   rows.append({'path':f['path'],'bytes':st.st_size,'kind':kind,'source':source,'current_index_or_config_selects':active,'evidence':'MEASURED-static conditional read, not live tracing'})
  except (OSError,ValueError) as ex:errors.append({'path':f['path'],'kind':type(ex).__name__})
# Bounded source inspection for absent zone fixture: exact literal plus segmented path tokens.
zone_refs=[]
for folder in ['src','tests','tools','work/original-client-run']:
 for directory,dirs,names in __import__('os').walk(R/folder):
  dirs[:]=[d for d in dirs if d not in {'bin','obj','logs','.godot','__pycache__','game','userdata','node_modules'}]
  for name in names:
   p=Path(directory)/name
   if p.suffix not in {'.cs','.py','.gd','.sh','.ps1'}:continue
   try:s=p.read_text(encoding='utf-8-sig')
   except (OSError,UnicodeError):continue
   if 'data/tests/zone' in s.replace('\\','/'):
    zone_refs.append({'source':p.relative_to(R).as_posix(),'kind':'literal reference'})
   literals=re.findall(r'''["']([^"'\r\n]+)["']''',s)
   if any(literals[i:i+3]==['data','tests','zone'] for i in range(len(literals)-2)):
    zone_refs.append({'source':p.relative_to(R).as_posix(),'kind':'segmented path literals'})
summary=lambda xs:{'files':len(xs),'bytes':sum(x['bytes'] for x in xs),'over_50MB':sum(x['bytes']>50_000_000 for x in xs),'over_100MB':sum(x['bytes']>100_000_000 for x in xs)}
j={'all_matching_patterns':summary(rows),'current_index_or_config':summary([x for x in rows if x['current_index_or_config_selects']]),'files':rows,'errors':errors,'zone_exists':(R/'data/tests/zone').exists(),'zone_references':zone_refs,'note':'Pattern superset includes inactive baked packs. Active subset uses served-index + fields config; spawns are fallback, music conditional; no state content opened.'}
(O/'runtime-cache.json').write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 主線轉換快取唯讀量測','結論：下列為靜態條件式讀取清單，不是本輪實機追蹤。未開啟任何state檔案內容，僅更新檔案大小。',json.dumps({k:j[k] for k in ['all_matching_patterns','current_index_or_config']},ensure_ascii=False),'','| 相對路徑 | 位元組 | 現行索引／設定選用 | 來源 |','| --- | ---: | --- | --- |']+[f"| {x['path']} | {x['bytes']} | {x['current_index_or_config_selects']} | {x['source']} |" for x in rows]
lines += ['','補查發現music/music.json也由FieldWorld讀取，原任務清單未列；spawns為data原生生成表不存在時的回退，不能混稱每次啟動都讀。','刪碰撞／markers會使相應區域不提供或失去碰撞；navigation缺少會拒絕進入該野外，region影響風脈座標；district影響城鎮出生設定；music缺少會失去範圍音樂提示。','',f"data/tests/zone存在：{j['zone_exists']}。在src、tests、tools與原版前端的字面及三段路徑常數搜尋結果：{len(zone_refs)}筆。讀取端檔名見runtime-cache.json；是否必備或可略過跨檢須按分支判定，不能等同所有測試都缺fixture。","測試搜尋涵蓋.NET與tests/client；本輪未執行測試。重新產生快取需要遊戲／素材及對應工具，耗時未量測，任務16再完整分類。"] + [x["source"] for x in zone_refs]
(O/'runtime-cache.md').write_text('\n'.join(lines)+'\n',encoding='utf-8');print(json.dumps({k:j[k] for k in ['all_matching_patterns','current_index_or_config','errors','zone_exists','zone_references']},ensure_ascii=False))
