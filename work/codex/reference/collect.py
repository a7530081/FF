from pathlib import Path
import os,stat,re,json,collections
R=Path('D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10');O=Path('D:/Download/remake/work/codex/reference')
texts={'.md','.txt','.json','.csv','.html','.htm','.yml','.yaml'};binary={'.exe','.dll','.zip','.7z','.rar','.sqlite','.db','.pdb'}
topics={'a過場動畫':r'EventPlay|EventReturn|cutscene|0xC01|旗標','b場景順序':r'65643|scene.order|場景順序','c事件敵人':r'event.enemy|spawn.group|eventEnemy|QuestEventEnemyKill|事件敵人','d任務戰鬥':r'QuestBattle|battle.enter|battle.result','e物件區域':r'EObj|EventAction|PopType|抵達|EnterRange','f副本進退':r'ContentFinder|DutyFinder|duty.enter|duty.leave|副本進場','g繁中協定':r'opcode|tw_protocol|host_integration|封包','h時序量表解鎖':r'gauge|UnlockLink|CastTime|時序|量表','i其他':r'ParamGrow|collision|驗收|acceptance'}
rows=[];groups=collections.defaultdict(lambda:{'files':0,'bytes':0,'extensions':collections.Counter()});hits=collections.defaultdict(list);skipped=[]
for folder,ds,fs in os.walk(R):
 ds[:]=[d for d in ds if not getattr((Path(folder)/d).lstat(),'st_file_attributes',0)&0x400]
 for fn in fs:
  p=Path(folder)/fn;st=p.lstat();rel=p.relative_to(R).as_posix()
  if getattr(st,'st_file_attributes',0)&0x400:continue
  ext=p.suffix.lower();parts=rel.split('/')
  for n in range(len(parts)):
   key='/'.join(parts[:n]) or '.';g=groups[key];g['files']+=1;g['bytes']+=st.st_size;g['extensions'][ext]+=1
  row={'file':rel,'bytes':st.st_size,'extension':ext,'kind':'其他/程式；不執行','version':'OPEN','source':'OPEN'}
  if st.st_size>50_000_000 or ext in binary:row['kind']='大檔／執行檔／封存／資料庫，未開啟';skipped.append(rel)
  elif ext in texts:
   try:s=p.read_text(encoding='utf-8-sig')
   except (OSError,UnicodeError):row['kind']='OPEN：無法UTF8讀取';rows.append(row);continue
   secret=bool(re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|\bghp_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9_-]{20,}|(?i:password|access_token|api_key)\s*["\']?\s*[:=]\s*["\'][^"\']{12,}',s))
   row['kind']='含機密樣式；內容不索引' if secret else '文字線索'
   if not secret:
    title=next((x.strip('# \t')[:120] for x in s.splitlines() if x.startswith('#')), 'JSON/表格結構資料' if ext in {'.json','.csv'} else '文字說明')
    row['subject']=re.sub(r'(?i)[A-Z]:[\\/]Users[\\/][^\\/\s]+','使用者資料夾',title)
    row['version']='7.3／TW（文件自述，未驗證）' if re.search(r'7\.3|TW73|2026\.11\.05',s) else 'OPEN'
    row['source']='有來源欄位/URL（未驗證）' if re.search(r'https?://|source_build|sourceReference|provenance',s) else '未見明確來源'
    row['contains_instructions']=bool(re.search(r'請執行|請安裝|請連到|pip install|npm install|python .*\.py|Run:',s,re.I))
    for topic,pattern in topics.items():
     for no,line in enumerate(s.splitlines(),1):
      if re.search(pattern,line,re.I):
       if len(hits[topic])<300:hits[topic].append({'file':rel,'line':no})
       break
  elif ext=='.pdf':row['kind']='PDF，未解析內容；OPEN'
  rows.append(row)
for x in groups.values():x['extensions']=dict(x['extensions'])
(O/'inventory.json').write_text(json.dumps({'root':str(R),'files':rows,'directories':dict(groups),'topics':dict(hits),'unopened':skipped},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'text_documents':sum(x['extension'] in texts for x in rows),'unopened':len(skipped),'topics':{k:len(v) for k,v in hits.items()}}))
