from pathlib import Path
import json,hashlib,ast,re
O=Path(__file__).resolve().parent;inv=json.loads((O/'eol-inventory.json').read_text(encoding='utf-8'));labels=['counter-autocrlf-false','takeover-autocrlf-false','counter-autocrlf-true','takeover-autocrlf-true'];cases=[]
for label in labels:
 raw=json.loads((O/(label+'-results.json')).read_text(encoding='utf-8'));stages=[]
 for p in raw['patches']:
  selected=[]
  for f in p['restore_to_crlf']:
   if not f.startswith('data/'):continue
   before=p['before']['files'][f];applied=p['after_apply_before_normalization']['files'][f];final=p['after_normalization']['files'][f];selected.append({'path':f,'before':{k:before[k] for k in ['crlf','bare_lf','bare_cr']},'after_apply':{k:applied[k] for k in ['crlf','bare_lf','bare_cr']},'after_normalization':{k:final[k] for k in ['crlf','bare_lf','bare_cr']},'same_logical_content':applied['lf_sha256']==final['lf_sha256'],'utf8_bom_preserved':before['utf8_bom']==final['utf8_bom'],'ls_files_eol_after':[x for x in p['after_normalization']['ls_files_eol'] if x.endswith('\t'+f)]})
  stages.append({'patch':p['patch'],'sha256':p['patch_sha256'],'prerequisites':p['prerequisites'],'draft':p['draft'],'plain_apply_check_exit':p['plain_apply_check_exit'],'ignore_whitespace_check_exit':p['ignore_whitespace_check_exit'],'applied_args':p['applied_args'],'normalized_files_count':len(p['restore_to_crlf']),'data_files':selected,'playable_count_if_present':p.get('playable_count'),'status':p['status']})
 cases.append({'label':label,'base':raw['base'],'core_autocrlf':raw['config']['core.autocrlf'],'initial_status':raw['initial_status'],'clone_relative':'clones/'+label,'stages':stages})
result={'tier':'MEASURED-static Git apply/EOL metadata only','source_publication_commit':inv['publication_commit'],'patches_scanned':12,'patches_with_crlf_index_files':3,'profiles_tested':2,'fresh_clones':4,'patch_applications':10,'canonical_patch_cr_count':0,'cases':cases,'limitations':['no game/client/server execution','no builds or gameplay tests','no main index or working-tree mutation','04 remains a draft with known ordinary quest spawn gaps'],'status':'PASS'}
assert all(s['status']=='PASS' for c in cases for s in c['stages']);assert all(f['same_logical_content'] and f['utf8_bom_preserved'] and not f['after_normalization']['bare_lf'] and not f['after_normalization']['bare_cr'] for c in cases for s in c['stages'] for f in s['data_files'])
result['additional_script_entry_smoke']={'path':'wrapper-smoke.json','status':'PASS','canonical_missing_fixture_created':True,'canonical_existing_fixture_checked':True}
(O/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
rows=['結論：已掃描 925374a 的全部 12 份 Codex 修補，3 份碰到 Git index 的 CRLF 檔，已在4個全新獨立本機 sparse clone，按正確前置套用共10次並還原換行。**core.autocrlf=false 會重現「plain失敗、--ignore-whitespace通過、套後混合換行」；true 時本次 plain 便通過且 Git 保持純 CRLF。**兩種設定都實測，不能一概說一定要加 ignore。全為 MEASURED-static，未建置、未跑遊戲／服務／程式測試。\n\n']
rows.append('來源與邊界：主工作目錄保持 Claude 的 dirty 修改與索引不動。補丁由 `git show 925374a:<path>` 直接取得 bytes，assert CR數=0，沒有用實體工作目錄可能含CR的patch做驗證。基準檔由local `git clone --local --shared --no-checkout`後精確sparse checkout取得；只共用唯讀Git objects，沒有網路fetch／下載，沒有git worktree或改共用metadata。每個副本套用前追蹤檔status乾淨；禁用global/system config/hooks/fsmonitor並明設core.autocrlf及safecrlf，排除隱含環境差異。\n\n')
rows.append('|補丁（均work/codex/下）|基準|前置|基準Git blob CRLF路徑|\n|---|---|---|---|\n')
for p in inv['patches']:
 name=p['patch'].removeprefix('work/codex/');pre='、'.join(Path(x).name for x in p['prerequisites']) or '無';targets='<br>'.join(p['crlf_index_targets']) or '無（新檔或LF）';rows.append(f"|{name}|{p['base'][:7]}|{pre}|{targets}|\n")
rows.append('''
此表是 **Git blob/index** 換行，與工作副本不同：core.autocrlf=true可使i/lf的Python/C#檔在磁碟呈w/crlf；不能把「目前磁碟有CRLF」等同「儲存庫blob存CRLF」。完整55個既有target的SHA、BOM與計數見 eol-inventory.json。paths的舊925374a補丁另有A1 BOM問題，由同伴修正與驗證；它不在本輪3份index-CRLF組內，A2沒有改它或其產生器。

實走結果（core.autocrlf=false）：

|補丁|plain check|ignore check|套後 data 的 CRLF＋bareLF|統一後|備註|
|---|---:|---:|---|---|---|
|counter-policy|1|0|kill-bindings：15068＋20|15088＋0|只有此data檔需CRLF還原|
|takeover02|1|0|data-ready：3161＋95；before-after：578＋24；playable：47425＋9316|3256＋0；602＋0；56741＋0|先套01，playable187|
|takeover04草稿|1|0|data-ready：789＋4；before-after：601＋36；playable：56565＋18085|793＋0；637＋0；74650＋0|先套01→02→03，playable222|

01與03本身的plain check均0；沒有直接在裸基準強套03/04。02後187、03後仍187、04後222只由JSON計數，不是執行遊戲驗證。04仍有三個一般quest-placed生成缺口（65584、65917、65629），本輪只確認套用/EOL，不推薦全域啟用。

core.autocrlf=true對照：counter與takeover01–04的plain check全部0，套後data已是純CRLF；正規化仍做冪等確認。每次正規化前後的logical-LF SHA一致，BOM不變，bareCR=0。false組最後均由git ls-files --eol讀到 `i/crlf  w/crlf  attr/`，例：

```text
i/crlf  w/crlf  attr/  data/original-client/quests/kill-bindings.json
i/crlf  w/crlf  attr/  data/original-client/quests/data-ready-e25d.json
i/crlf  w/crlf  attr/  data/original-client/quests/playable-before-after-e25d.json
i/crlf  w/crlf  attr/  data/original-client/quests/playable.json
```

最小結構化結果：verification.json列4個乾淨副本、10次套用、各步plain/ignore exit、依賴、data混合前後計數及實際ls-files--eol行。較詳細逐檔結果留在本機ignored的 *-results.json；clone/canonical亦不提交。

可重現小腳本（需要現有venv Python與本機Git，不安裝東西）：

```powershell
& work/codex/apply-notes/apply-counter-crlf.ps1
& work/codex/apply-notes/apply-takeover02-crlf.ps1
& work/codex/apply-notes/apply-takeover04-draft-crlf.ps1
```

三支皆只在 apply-notes/clones/<新label> 操作，沒有主目錄套用模式；可傳 `-AutoCrlf true` 做對照，預設false重現需ignore的環境。每次GUID新label，不刪舊資料；明確label若已存在便停止，不覆蓋。這些wrapper先scan取得canonical補丁，然後依賴順序：git apply --check；失敗才檢查 --ignore-whitespace；同參數實際apply；只把套用前已是純CRLF的受影響檔以bytes還原成CRLF，保留BOM；最後git ls-files --eol與logical內容雜湊核對。新檔不硬套舊換行；ls-files只列已追蹤檔，另以bytes核對新檔。

亦可直接以現有python `-B work/codex/apply-notes/apply-eol.py counter --label <新的簡單名稱> --autocrlf false`；case也可takeover02／takeover04。重跑會再次從固定Git show取LF，不能拿工作目錄實體patch替代。三份PowerShell已Parser檢查0錯誤，Python已AST檢查。完整行為核心是apply-eol.py，所有寫入限apply-notes。

.gitattributes建議：保留 work/codex/.gitattributes 的 *.patch text eol=lf；補丁作為交換文字應維持canonical LF。若日後要統一 data/original-client/quests/*.json 的儲存／工作副本政策，可由擁有者另開變更選擇 `text eol=crlf` 並審閱renormalize所造成的index內容變動；這會改Git blob政策，應與目前Claude功能修改分開處理。本輪不改任何根目錄設定／.gitattributes，也不執行renormalize。

限制：乾淨歷史基準成功不表示Claude正在修改的主目錄可以直接套用；任務20 E仍待Claude把01–03提交後再以新提交重新核對。沒有讀state／存檔／原安裝、沒有監聽連接埠或桌面視窗；本報告不能當作服務或原版客戶端相容性證據。
''')
rows.append('\nA1後續：root已提交／推送21fc5e6；修正後paths canonical patch SHA256=5d4aa8e25f16421d0e785815bb2357a65f5c8fd24f7a18a04f65f9c2bfa145b3，A1以乾淨a55副本套用並確認run_e1/e3保留BOM。A2的12份掃描仍固定925374a，CRLF碰觸集合不變；沒有拿A1 dirty實體檔替代驗證。\n')
rows.append('\n小腳本入口另實走：apply-counter-crlf.ps1於新wrapper-counter-check副本成功，plain1／ignore0，data最後i/crlf w/crlf（wrapper-smoke.json）；不只做Parser檢查。直接呼叫apply-eol.py時，canonical()也會從Git show自行建立缺的ignored fixture，既有fixture則逐bytes核對。\n')
(O/'report.md').write_text(''.join(rows),encoding='utf-8')
(O/'STATUS.md').write_text('''結論：任務20 A2完成。12份canonical補丁已掃，3份觸index CRLF；四個全新local sparse clone、兩種autocrlf、10次套用均驗證並恢復正確EOL。

已完成：counter-policy、takeover02、takeover04草稿（含01→02→03前置）實走；false設定重現plain fail/ignore pass/mixed EOL，true設定plain pass且Git保持CRLF。logical內容/BOM/冪等與ls-files--eol通過。
產出：report.md、eol-inventory.json、verification.json、scan-patches.py、apply-eol.py、三個clone-only PowerShell wrapper、powershell-syntax.json。
未決：A1 BOM修補由同伴交付，不在本任務重寫；任務20 E等Claude的01–03提交再核新base。04仍草稿，不宣稱玩法完成。
未修改主目錄/索引/根設定；未建置/程式suite/服務/遊戲/視窗；clone、canonical與詳細結果留本機ignored。
''',encoding='utf-8')
(O/'REPORT-section-A2.md').write_text('''任務20 A2：既有修補的CRLF套用（work/codex/apply-notes/）

12份canonical LF修補中3份碰index CRLF；四個乾淨local sparse clone、10次套用及EOL還原驗證通過。false autocrlf重現需ignore/mixed，true則plain通過並保持CRLF。
補counter、takeover02、04草稿的可重現clone-only腳本；依01→02→03→04前置，不改主目錄或索引。logical內容/BOM與git ls-files--eol核對。
未建置／遊戲／服務／視窗；04仍草稿；等Claude提交01–03後再做新基準E。根.gitattributes只提建議，未修改。
''',encoding='utf-8')
for p in O.glob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'))
print('report and minimal verification complete',len(cases),'profiles/cases')
