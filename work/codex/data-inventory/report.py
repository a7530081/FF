import json,collections,re,difflib,hashlib,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent
load=lambda n:json.loads((O/n).read_text(encoding='utf-8'))
meta=load('metadata.json'); files=load('manifest.local.json');scan=load('scan-findings.json'); large=load('large-files.json'); nontext=load('nontext.json');cls={x['path']:x for x in load('classification.json')};groups={x['path']:x for x in meta['groups']}
flags={x['path']:set(x['types']) for x in scan['findings']};badtext={x['path'] for x in scan['skipped_text']}|{x['path'] for x in scan['errors']}|set(scan['changed_during_scan']);untext={x['path'] for x in nontext};headers={x['file']:x for x in load('header-evidence.json')}; registry=load('producer-registry.json')
def human(n):
 for suffix in ['B','KiB','MiB','GiB','TiB']:
  if n<1024 or suffix=='TiB':return f'{n:.2f} {suffix}'
  n/=1024
def red(p):return re.sub(r'(?i)([a-z]:[\\/]Users[\\/])[^\\/\s"\']+',r'\1<user>',p)
def unit(p):
 parts=p.split('/')
 if len(parts)==2:return p
 if len(parts)>=4:return '/'.join(parts[:3])
 return '/'.join(parts[:2])+'/[直屬檔案]'
def category(p):
 for k in sorted(cls,key=len,reverse=True):
  if p.startswith(k+'/') or p==k:return cls[k]['category'],cls[k]['producers']
 return 'OPEN',[]
def runtime_or_tests(p):
 # Prefixes verified in rules/front/test data loaders; not a claim every row is exercised.
 return p.startswith(('config/','data/jobs/','data/territories/','data/story/msq/','data/story/scenes/','data/original-client/'))
entries=[];buckets={};upload=[]
for f in files:
 p=red(f['path']);types=flags.get(p,set());cat,producers=category(p);reason=[]
 exact_producers=registry.get(p,[]) if p in headers else []
 if exact_producers:
  producers=exact_producers
  if any(t['exists'] for t in exact_producers):cat='B（檔頭工具線索）'
 # IP/email/account-shaped hits alone can be game/test metadata. Still require owner review; never quote values.
 if types:choice='要我決定';reason.append('文字命中：'+','.join(sorted(types)))
 elif f['bytes']>50_000_000:choice='要我決定';reason.append('單檔超過50 MB（十進位）；預設仍留本機')
 elif p in badtext:choice='要我決定';reason.append('未完成文字掃描、讀取失敗或盤點期間變動')
 elif p.startswith('state/'):

  if 'OPEN' in cat or (not producers and cat.startswith('B/C/E')):
   choice='要我決定';reason.append('state來源工具未唯一定位；預設留本機，本patch不提議放行state')
  else:
   choice='建議留在本機';reason.append('執行進度／測試產出／轉換素材與快取，不提交state')
 elif p in untext:choice='要我決定';reason.append('不是已確認文字，來源及用途需覆核')
 elif runtime_or_tests(p):
  # Provenance needs at least an extant producer-family path or a self-describing manual rule.
  established=any(t['exists'] for t in producers) or bool(headers.get(p,{}).get('manual_rule_marker'))
  if p.startswith('data/original-client/items/') and not p.endswith('/item-actions.json'):established=False
  if p.startswith('config/towns/') and not p.endswith(('/daynight.json','/daylight.json')):established=False
  if established:
   choice='建議上傳';reason.append('現行規則／前端／測試候選資料；有工具家族或人工規約線索，無本輪命中')
  else:choice='要我決定';reason.append('現行可能讀取，但未唯一定位可再生或手寫來源')
 else:
  choice='建議留在本機';reason.append('非本輪確認的現行或測試必要資料；衍生／參考輸出')
 e={'path':p,'bytes':f['bytes'],'choice':choice,'category':cat,'reason':'; '.join(reason)};entries.append(e)
 if choice=='建議上傳':upload.append(p)
 key=(choice,unit(p));b=buckets.setdefault(key,{'path':unit(p),'choice':choice,'files':0,'bytes':0,'categories':set(),'reasons':set()});b['files']+=1;b['bytes']+=f['bytes'];b['categories'].add(cat);b['reasons'].update(reason)
# Protected folders are only aggregate metadata, not actual filenames.
for p in ['state/original-client','state/server-v31']:
 g=groups[p];buckets[('建議留在本機',p)]={'path':p,'choice':'建議留在本機','files':g['files'],'bytes':g['bytes'],'categories':{'D（未開內容）'},'reasons':{'受保護存檔；只統計數量與大小，未開檔、未複製'}}
for b in buckets.values():b['categories']=sorted(b['categories']);b['reasons']=sorted(b['reasons'])
counts={}
for choice in ['建議上傳','建議留在本機','要我決定']:
 rows=[b for b in buckets.values() if b['choice']==choice]
 counts[choice]={'groups':len(rows),'files':sum(b['files'] for b in rows),'bytes':sum(b['bytes'] for b in rows)}
assert sum(x['files'] for x in counts.values())==sum(groups[k]['files'] for k in ['config','data','state'])
assert sum(x['bytes'] for x in counts.values())==sum(groups[k]['bytes'] for k in ['config','data','state'])
assert all(p.startswith(('config/','data/')) and p not in flags and p not in badtext and p not in untext for p in upload)
(O/'recommendations.json').write_text(json.dumps({'evidence':'MEASURED-static + INFERRED recommendation; owner approval required','totals':counts,'groups':sorted(buckets.values(),key=lambda b:(b['choice'],b['path'])),'upload_exact_paths':upload},ensure_ascii=False,indent=2),encoding='utf-8')
# Only proposed changes: unignore traversal, immediately reignore all files, then exact safe allowlist.
original=(R/'.gitignore').read_bytes();old=original.decode('utf-8');new=old+'\n# Task14 proposed exact allowlist; owner approval required before applying\n'
for root in ['config','data']:
 selected=sorted(p for p in upload if p.startswith(root+'/'))
 if not selected:continue
 new+='!/'+root+'/\n/'+root+'/**\n'
 dirs=set()
 for p in selected:
  bits=p.split('/')
  for j in range(2,len(bits)):dirs.add('/'.join(bits[:j]))
 for d in sorted(dirs,key=lambda p:(p.count('/'),p)):new+='!/'+d+'/\n'
 for p in selected:
  assert not any(x in p for x in '\n\r!*?[')
  new+='!/'+p+'\n'
patch=''.join(line if line.endswith('\n') else line+'\n'+chr(92)+' No newline at end of file\n' for line in difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/.gitignore',tofile='b/.gitignore'))
(O/'gitignore.patch').write_bytes(patch.encode('utf-8'))
(O/'gitignore-proposed.local.txt').write_bytes(new.encode('utf-8'))
(O/'decision-files.md').write_text('# 要我決定：逐檔種類\n只列檔名、種類、大小；不包含命中字串。state受保護兩處沒有內容掃描。\n\n| 檔名 | 位元組 | 種類／原因 |\n| --- | ---: | --- |\n'+'\n'.join(f"| {e['path']} | {e['bytes']} | {e['reason']} |" for e in entries if e['choice']=='要我決定')+'\n',encoding='utf-8')
(O/'nontext-summary.json').write_text(json.dumps({'files':len(nontext),'types':dict(collections.Counter(x['kind'] for x in nontext)),'full_local_listing':'nontext.json (local only; filenames/kinds/sizes, no content)','extension_counts':dict(collections.Counter(Path(x['path']).suffix.lower() or '[no extension]' for x in nontext))},ensure_ascii=False,indent=2),encoding='utf-8')
# Report begins with the exact requested conclusion.
u=counts['建議上傳'];d=counts['要我決定'];l=counts['建議留在本機'];types=collections.Counter(k for x in scan['findings'] for k in x['types'])
lines=[f"結論：建議上傳 {human(u['bytes'])}（{u['bytes']} 位元組、{u['files']} 檔）；有擋路發現：疑似敏感欄位／個人路徑、超大檔、來源未明及快取依賴；要你決定 {d['groups']} 組（{d['files']} 檔、{human(d['bytes'])}）。所有資料目前仍未暫存／上傳，修補檔未套用。",'', '# 任務14：data、config、state上傳前盤點','', '此報告只提供檔名與種類，不提供密碼、權杖、帳號、電子郵件或IP的實際內容。MEASURED-static為本機統計／文字種類；分類、上傳建議為INFERRED；未驗證標OPEN。','', '## 三份清單（互斥、可相加）','',f"- 建議上傳：{u['files']}檔，{human(u['bytes'])}。",f"- 建議留在本機：{l['files']}檔，{human(l['bytes'])}。",f"- 要我決定：{d['files']}檔，{human(d['bytes'])}。",'','表中同一路徑若出現在不同清單，指該目錄內不同檔案集合，不是重複計數；直屬檔案另列。上傳精確白名單見recommendations.json，需決定的逐檔原因見decision-files.md。']
for choice in ['建議上傳','建議留在本機','要我決定']:
 lines+=['',f'### {choice}','','| 路徑／集合 | 檔案數 | 大小 | 類別與理由 |','| --- | ---: | ---: | --- |']
 for b in sorted((x for x in buckets.values() if x['choice']==choice),key=lambda b:b['path']):
  reasons=b['reasons'];note='；'.join(reasons[:3])+('；其餘見逐檔清單' if len(reasons)>3 else '')
  lines.append(f"| {b['path']} | {b['files']} | {human(b['bytes'])} | {','.join(b['categories'])}；{note} |")
lines+=['','## 大小、內容種類與來源','','| 根目錄 | 檔案數 | 邏輯大小 |','| --- | ---: | ---: |']
for p in ['config','data','state']:
 g=groups[p];lines.append(f"| {p} | {g['files']} | {human(g['bytes'])}（{g['bytes']} B） |")
lines+=['','第一、第二層目錄的數量／大小／副檔名／最大10檔／日期範圍見sizes.md（metadata.json可機器核對）。父子目錄不可相加。分類逐目錄見classification.md、classification.json；來源位置及Git追蹤情況見producer-registry.json。工具家族只涵蓋已知部分，不能視為逐檔來源證明；來源未明者需擁有者決定。','C類不能只憑名字判定：conversion-cache含現行碰撞與markers，並非刪掉即在啟動時完整重建。A/B混合設定與kit可能保留人工規則，不能當純匯出物。','所有重新產生時間均OPEN：本輪未生成或計時，亦無可信逐項耗時；不從檔案mtime猜作者或工時。部分工具不在Git或依賴額外schema／轉換工具／素材包，因此只上傳JSON仍不等於重建管線完整。','', '## 敏感種類與大型／非文字資料','',f"完整掃描的文字檔 {scan['text_files_scanned']} 個；讀取 {human(scan['bytes_read'])}。保護目錄內容讀取0；超過50MiB文字不讀，列為需決定；未知副檔名沒有宣稱乾淨。",'', '| 命中種類 | 檔案數 |','| --- | ---: |']
for kind in ['private-key','service-token-shape','jwt-shape','credential-field','session-field','account-field','email-shape','windows-user-path','ipv4-shape','sensitive-filename']:types.setdefault(kind,0)
for k,n in sorted(types.items()):lines.append(f'| {k} | {n} |')
lines += ['',f"含Windows使用者路徑的檔案數：{types.get('windows-user-path',0)}；只報檔名，不寫出實際使用者名稱。",f"單檔超過50 MB（十進位）：{len(large)}；其中超過100 MB：{sum(x['over_100MB'] for x in large)}。large-files.json列逐檔名稱與大小。",f"非文字／未知副檔名 {len(nontext)} 檔：分類統計見nontext-summary.json，完整檔名種類清單nontext.json保留本機（不含檔案內容）。已知二進位依副檔名判斷，未逐檔開啟驗格式；解碼失敗另列，不能都當已確認二進位。",f"讀取失敗 {len(scan['errors'])}；略過的大文字 {len(scan['skipped_text'])}；掃描前大小／mtime變動 {len(scan['changed_during_scan'])}。任何未覆蓋範圍均不能宣稱無機密。",'命中只代表形狀／欄位，遊戲資料中的account、IP、session可能是模擬或回送位址；沒有把疑似命中說成真實帳號，也沒有將未命中說成已證明無機密。此輪IP模式主要涵蓋IPv4；IPv6、非標準欄位名、非UTF編碼、二進位及編碼後的憑證不屬完整安全稽核。','', '### 第一次排除的商城測試','','work/original-client-run/test_store_host.py:126、test_store_overlay.py:110的權杖是固定本機測試字串（測試替身），不是由外部帳號取得的憑證。store_web.py:77另以secrets.token_urlsafe產生本機工作階段存取權杖，:79將工作階段資訊寫本機；這類執行資料應留在本機。只記種類，不貼字串。來源呼叫名稱與行號見store-call-kinds.json。原兩支測試仍維持排除，本輪不改它們。','', '## 執行時必要路徑','','指定33項路徑的存在／檔數／大小及額外來源常數見runtime-paths.json；唯一缺少的指定項為data/tests/zone。這是唯讀觀察，未建立缺項。','主線入口的config/dungeons、job-trials、story、travel，及state/conversion-cache/field-hunts的讀取證據在src/Reimagined.OriginalFront/Program.cs:114–119。Territories.cs:116、174另依賴territories與towns快取。因此「儲存庫加本機遊戲即可完整啟動」目前未證明；不能把state必要快取誤當私人成果一起提交。','', '## 測試可攜性','','逐一列出35支Python測試與13個.NET檢查／JobSim專案（實際數量以test-dependencies.json為準）的直接與間接路徑候選，見tests.md。import／ProjectReference、行號保留JSON；動態路徑、條件式寫入及work歷史fixture仍OPEN。','上傳資料是測試的部分前提，不是保證通過；Quests的work歷史fixture、Runs真實存檔複製、Server碰撞資料／state輸出仍須隔離。沒有遊戲的環境可跑哪些套件需另做驗證，本輪未跑測試或啟動服務。','', '## 修補檔與提交界線','','gitignore.patch只提出精確檔案白名單，不放行整個state，也不放行疑似命中／大檔／來源未明集合。父目錄僅允許Git遍歷，隨即重新忽略全部，再逐檔放行。舊二進位／憑證排除繼續保留。','本輪只提交本任務的work/codex資料與REPORT更新；manifest.local.json、nontext.json等大量本機中繼明細不提交。原data/config/state及.gitignore均未修改或暫存。','下一步需你審閱三份清單、確認白名單及需決定集合；收到明確同意後才由後續任務套用patch與提交指定資料夾。此次完成後停止。']
(O/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
(O/'STATUS.md').write_text('# 任務14狀態\n結論：盤點與報告完成，修補檔未套用；待提交前驗證。\n產出：report.md、gitignore.patch、分類、大小、掃描種類、執行與測試依賴明細。\n限制：保護目錄只統計；未知／超大文字未宣稱安全；沒有執行遊戲、測試或資料產生器。\n下一步：檢查patch與提交清單，只提交本任務work/codex，再停等擁有者。\n',encoding='utf-8')
(O/'summary.json').write_text(json.dumps({'totals':counts,'findings_by_type':dict(types),'large_files':len(large),'protected_content_reads':0,'gitignore_original_sha256':hashlib.sha256(original).hexdigest(),'scan_complete_with_documented_exclusions':True},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(counts,ensure_ascii=False))
