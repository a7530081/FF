from pathlib import Path
import json,hashlib,re
R=Path.cwd();O=R/'work/codex/takeover'
labels=['baseline-ready','01','02','03','04']; sets={x:json.loads((O/(x+'-results.json')).read_text(encoding='utf-8')) for x in labels if (O/(x+'-results.json')).exists()}
if (O/'baseline-supplement-results.json').exists():
 sup={x['name']:x for x in json.loads((O/'baseline-supplement-results.json').read_text(encoding='utf-8'))};sets['baseline-ready']=[sup.get(x['name'],x) for x in sets['baseline-ready']]
for rows in sets.values():
 for name,reason in [('test_store_host','HTTP監聽；本機未追蹤、副本無檔'),('test_store_overlay','HTTP與桌面Edge視窗並寫主線profile；本機未追蹤、副本無檔')]:
  if not any(x['name']==name for x in rows):rows.append({'name':name,'skipped':reason})
names=list(dict.fromkeys(x['name'] for rows in sets.values() for x in rows))
def text(r):
 if r is None:return '—'
 if 'skipped' in r:return 'SKIP'
 ss=r.get('summary',[]);tail='；'.join(s for s in ss if re.search(r'(CHECKS|checks:|\d+/\d+|passed|failures|ok \d|Ran \d|CUTSCENE)',s,re.I))
 if r.get('pass_lines',0) and not any(re.search(r'\d+/\d+|\d+ passed|Ran \d+|scenarios',x) for x in ss):tail += '；PASS行 '+str(r['pass_lines'])+'／FAIL行 '+str(r.get('fail_lines',0))+'（非assert數）'
 if len(tail)>200:tail=tail[-200:]
 return ('PASS' if r['exit']==0 else 'FAIL '+str(r['exit']))+(' '+tail.replace('|','/') if tail else '')
mat=['| 檢查 | 基準（補fixture後） | 01 | 02 | 03 | 04 |','| --- | --- | --- | --- | --- | --- |']
for name in names:mat.append('| '+name+' | '+' | '.join(text(next((r for r in sets.get(l,[]) if r['name']==name),None)) for l in labels)+' |')
(O/'matrix.md').write_text('\n'.join(mat)+'\n',encoding='utf-8')
skips={x['name']:x['skipped'] for x in sets.get('baseline-ready',[]) if 'skipped' in x}
(O/'baseline.md').write_text('''結論：基準的允許範圍已逐支執行；未讀真實存檔，未把缺fixture或跳過項目算通過。

起點 main `2311627`（來源程式仍同 d48e4a4／16f0fd6），原先缺的work fixture以只讀來源複製到副本。baseline-results.json是第一次結果；baseline-ready-results.json修正tmp參數並補fixture；baseline-supplement-results.json補最後兩支測試。報告矩陣的基準採最後可核對結果。

第一次誤納test_zone_c：它間接啟動本機測試ZoneServer；記錄確認「PASS all stage-C listening sockets released」。後續明確排除。未啟動遊戲。check_duty_data第一次嘗試缺副本state schema，後續依規則跳過；沒有讀取主資料夾state。

JobEngine的真實存檔migration分支因副本沒有存檔而略過；exit0不代表真實存檔相容性。Quests / Items / Travel / Duty / Store只用新建的scratch測試存檔。

未跑／範圍界線：

'''+''.join('- '+k+'：'+v+'。\n' for k,v in skips.items())+'\n主資料夾另有兩支未追蹤測試store_host與store_overlay；已唯讀核對會啟動HTTP／桌面視窗與寫主線profile，因此未複製或執行。完整檔名集合見suite-inventory.json。逐支結果見 [matrix.md](matrix.md)，原始 *.local.log 留本機不上傳。\n',encoding='utf-8')
adds={l:json.loads((O/(l+'-added-quests.json')).read_text(encoding='utf-8')) for l in ['02','04'] if (O/(l+'-added-quests.json')).exists()}
addtxt='\n'.join('- '+l+'：'+str(d['before'])+' → '+str(d['after'])+'；新增 '+', '.join(str(q['questId'])+' '+q['name'] for q in d['added']) for l,d in adds.items())
patchmeta=[]
for p in sorted((O/'patches').glob('*.patch')):patchmeta.append({'name':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(O/'patch-manifest.json').write_text(json.dumps({'base':'2311627','patches':patchmeta,'source':'01: origin/claude/offline-01 relative16f0fd6; 02–04: independent Codex worktree only'},ensure_ascii=False,indent=2),encoding='utf-8')
(O/'README.md').write_text('''結論：已準備依序套用的離線修補堆疊；主資料夾未套用。（MEASURED-static）
01補battle-result.won；02開cutscene、旗標切換、EventReturn逾時與既有scene hold；03接K1事件敵人。
182／183／181的開場區服務與合法轉場仍有缺口；本批不能證明四項任務已在原版客戶端走通。
04為待決草案：65584、65917、65629的一般計數專用怪生成尚未接，不能全開當已完成。
旗標、視覺、名牌、事件物件觸發與場景順序只由Claude／擁有者實機確認；本批沒有開遊戲。

## 怎麼套用

起點main：`2311627`；來源起點比task18多的只是work/codex報告。先審查patch-manifest.json與verified-stack.json。下面指令是給Claude／擁有者在乾淨的目標副本依序使用，本批未在主資料夾執行：

```powershell
git apply --check work/codex/takeover/patches/01-offline-01.patch
git apply work/codex/takeover/patches/01-offline-01.patch
# 跑battle-result、capabilities、scene_flow、duty_flow及矩陣允許套件
git apply --check work/codex/takeover/patches/02-cutscene.patch
git apply work/codex/takeover/patches/02-cutscene.patch
# 加跑test_codex_cutscene.py、Quests.Checks；重跑同一矩陣
git apply --check work/codex/takeover/patches/03-event-enemy.patch
git apply work/codex/takeover/patches/03-event-enemy.patch
# 重跑同一矩陣，能力仍只開到cutscene
# 只有決定要試event-enemies時才套04，之後同樣重跑完整矩陣
```

每次改能力必須跑 `tools/claude/check_capabilities.py`；使用本機既有venv的python -B，不安裝套件。run-layer.py可在重建的Codex隔離副本中重跑；它排除監聽與state依賴，所有輸出至takeover/out、tmp。主程式建置只build，不執行。02/04的資料由既有build_playable_e25d.py重產；舊164份列項由R0保留，僅order/test-grant隨清單重算。

04的範圍檢查見event-scope.json：同一能力名稱也用於一般計數任務專用怪；03的QuestFieldSpawns只取IsK1Step與eventEnemy.placement，沒有讀取另外15組quest-placed kill／1組quest-gated field group，因此上述三個新增候選沒有生成接線。這是MEASURED-static的確定缺口，04暫不建議全量套用；65938本身屬K1，受控驗收仍需擁有者明確選定該任務。要正式開放04前，應先補計數型群組生成，或另做可重產且不放行這三筆的資料閘門。

03相對task18補上兩項測試適配：開能力後仍驗證已列與待列的K1集合；一般counter檢查明確排除依Level記功的event member。測試能力開關保留原值。04只改兩份能力、兩處固定數量及產生資料。

## 新增任務與依據

'''+addtxt+'''

這些是產生器清單變化（MEASURED-static），不是新角色從第一個任務一路能走到的數量。任務18單獨event能力推算164→198；與cutscene合併的結果以04-added-quests.json為準。

另見skill-gates.json：以現行QuestCatalog.Reachable遞迴條件計算，02列項164→187但邏輯可達只35→37，增加的正是66130與65575；這仍未驗證182/183服務。既有57個技能閘門在02沒有新增Reachable，未觀察到這個選定集合的暫給技能退場；04的差異另以該JSON為準。此範圍不是整份SkillCatalog或實機技能可用性的驗收。

## 整疊驗證

逐支通過數、未跑原因見 [matrix.md](matrix.md)、[baseline.md](baseline.md)。各層raw logs留在本機，不上傳大輸出。01核對QuestHost讀布林`won`，scene_flow現在有`won: True`；這不會補上尚缺的battle-enter路由。

## 仍須實機與決定

- [territory-182.md](territory-182.md)：共用地圖已在快取，獨立開場區服務／可見層／轉場的綁定仍OPEN；02沒有硬接alias。65575的資料實際也在183，65643在181，不能沿用主城出生就當已走完開場。
- `OF_QUEST_CUTSCENE_FLAGS=0`先試目前值，再以同一流程試`0xC01`。只有真實EventReturn與畫面可決定，150秒逾時是保底政策（INFERRED）。
- _scene_hold沿用主機`scene on/off`暫停world tick；不是宣稱所有UI或任意外部更新都有完整緩衝佇列。
- 65643 order-dp不能當正確順序；見scene-order-65643.md。K2、事件物件觸發、battle-enter與區域轉場未由本批補齊。
- 擁有者決定是否套到03或另試04；修補套用、main提交與所有遊戲操作等Claude／擁有者。實機步驟見 [live-checklist.md](live-checklist.md)。
''',encoding='utf-8')
(O/'live-checklist.md').write_text('''結論：以下由擁有者自行操作；本批未執行任何遊戲或輸入。先處理開場區服務缺口，不能直接把測試援助當正常流程。

共通：審過並依序套patch、建置新的OriginalFront；使用既有核准的只連loopback啟動方式與測試角色。前端環境 `OF_EVENTS=1`、`OF_SCENES_NEW=1`、`OF_QUEST_CUTSCENE_FLAGS=0`。只在需比較時改成`0xC01`，其他條件保持同一組。操作前記錄patch SHA、build、環境變數及場次時間；不需要回報帳號或存檔內容。

日誌位置：work/original-client-run/logs/play-<stamp>-rules.log（quest refused、spawn sync、select territory）、play-<stamp>-front.log，以及同場lobby-b-*.log中的EVENTS、SCENE、EventPlay/EventReturn/EventFinish、quest-update；截圖由擁有者自行保存並標同一stamp。回報失敗時間前後各20行，刪去個人路徑與帳號資訊。

## 66130 歡迎來到沙漠之都

至少01+02。NPC維蒙德1003987在182，receiver莫莫蒂1003988也在182。**目前182未服務，先看territory-182.md並由Claude補上有資料依據的區域綁定；未補前停在這個卡點，不使用OF_TEST_TERRITORY強行宣稱成功。** 可服務後，由擁有者選擇合法進度角色，談維蒙德接受，確認0→1→2；交任務才看scene4的過場，scene1是對話。成功須同時有畫面、正常EventReturn、一次EventFinish、日誌完成與可繼續操作。黑屏時回報EVENTS scene4、return status、SCENE hold與逾時段；先0再0xC01，兩候選均未實測。

## 65575 歡迎來到森林之都

至少01+02。同一組共通環境。定義的發／交NPC在183，不能假設主城132等同183；先核對183服務與轉場。可服務後談貝爾特南1001148接受、到繆恩1001140交付。逐個記錄報告interaction與候選EObj過場，不把NPC對話成功算成過場已播。成功要完成狀態、畫面及EventReturn一致。失敗回報該quest的SceneRun plan、scene travel request not sent、EventReturn status與hold時序。

## 65938 土地的希望

若決定受控驗65938需要套到04；04仍是待決草案，不要嘗試其餘三項未接生成候選。只套03時能力仍未開，接不到是預期。至少10級且滿足前置，用正常可取得進度的測試角色。到134維爾克里特1003239接受；確認seq1、Level3927183成員在[-320.943,25.954,-526.726]生成。打倒海岸蛞蝓BNpcName962後確認日誌推進；到138利爾夫1003244交付。再查重登、離區、放棄、完成的清怪行為。native放棄封包未接的話停在該缺口，不把C#離線abandon測試算成UI成功。成功須正確位置／名牌、一次記功、398/820更新與完成畫面；失敗回報qq65938.1.3927183.<incarnation>的spawn/death、quest-update、spawn sync failed段。

## 65643 歡迎來到海洋之都

先到03，試過場旗標時用02的環境；04不會解除order-dp。NPC資料在181，服務入口與轉場也須先核對。依scene-order-65643.md，先0→1→2，再在同一任務狀態分別驗scene5、10、11，最後12/13。受控試播入口尚需Claude實作／審查，本批沒有給代理人送輸入。每次只試一條候選鏈、保存畫面及return；成功是NPC/任務進度與合理敘事皆一致，不能只看非零／零狀態。失敗回報handler65643、scene、status、params、SceneRun plan及一次EventFinish是否釋放。
''',encoding='utf-8')
print('reports generated',list(sets))
