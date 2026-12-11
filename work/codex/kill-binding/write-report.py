from pathlib import Path
import json
O=Path('work/codex/kill-binding');p=O/'k2-readiness.py';s=p.read_text(encoding='utf-8').replace("r['structural_fields_present_for_k2_steps']","r['record_only_fields_present_for_k2_steps']");p.write_text(s,encoding='utf-8')
c=json.loads((O/'candidates.json').read_text(encoding='utf-8'));k=json.loads((O/'k2-readiness.json').read_text(encoding='utf-8'));rec=json.loads((O/'recalculation.json').read_text(encoding='utf-8'))
head='''結論：沒有足夠證據新增綁定或計數器。59 個候選 tuple 全部保留 OPEN；28 個 K2 任務仍缺「擊殺是否為交談完成前置條件」的伺服器語意。固定 a55dd3f 前後重算皆為可玩清單 164、資料齊全但未列出 91，兩項預期增加均 0。這不是完整原版流程的實機驗收。

新增實際卡點：65855 的 seq3／4／5 共 3 個候選使用 Level3631814，但本機 Level.Object=12、Type=9，候選 BNpcBase=9。此推定位置不可直接拿來生成 Base9。原生列及三個 tuple 見 candidates.json；不以相同模型、地區或舊配置替代用途證據。

|項目|本輪結果|標記|
|---|---|---|
|59 個候選|34 任務、59 個(quest,seq,Base,Level) tuple，153個候選名稱逐一回讀；59個Base均存在、名稱未變；56個Level/Object吻合，3個不吻合|MEASURED-static；名稱用途 OPEN|
|28 個 K2|28/28 的導出步驟有 kill/talk 同序列；9個只剩產生器的K2閘門，19個另有閘門；原生可見窗口不能證明擊殺完成前置|MEASURED-static；規則 OPEN|
|65824／65843|釐清目標數量與隱藏伺服器計數不同層；不猜 UI8 閾值，提供 blockedCounters 保守 guard|MEASURED-static / REF / OPEN|
|重新計算|164→164、91→91；data gate passing 254→254；blocked264→264|MEASURED-static，非實機|
|修補／驗證|counter-policy.patch 僅修改產生器與綁定檔的「提案」；固定Codex副本前後產生與9項純Python檢查通過|MEASURED-static|

清單與工具：

- 候選：work/e25d/out/kill-evidence.json（schema e25d-kill-evidence/2，counts.candidate=59）；產生器 work/e25d/tools/kill_evidence.py。已採用的 bind19 + bind-sole60 共79筆不重做。apply_kill_bindings.py 會寫主線，本輪沒有執行。
- K2：work/e25c/for-A.md 第4節；實際閘門為 work/e25d/tools/build_playable_e25d.py:239 起的 event enemies + talk target。重用任務13 work/codex/lookups/08-kill-talk.json 的原生 Quest listener 核對，避免重查同一張表。
- 兩計數器：work/e25d/out/small-gaps.json counters.open；產生工具 work/e25d/tools/small_gaps_e25d.py:38–41。該工具會寫主線，本輪沒有執行。
- 本輪原生讀表用 tools/job_audit/local_excel.py:39，Level schema tools/engine_route/town_schemas/Level.yml；本機 EXH/EXD 雜湊列於 candidates.json 與 k2-readiness.json。36張任務文字表包括34候選任務與2計數器任務；沒有逐檔掃素材。

59 個候選逐筆如下。每筆已查 BNpcName、BNpcBase、Level 及該任務文字表（精確 sheet、EXH/EXD雜湊與被查文字row key均在 candidates.json）。表中的名稱僅是候選，不是採用綁定；原文照台服 BNpcName。候選來源的 Garland／舊 Sapphire 配對只屬 INFERRED／REF，本機名稱存在不能證明用途。未再重掃全素材。

|#|任務／seq|Base／Level|台服候選 BNpcName（列號）|判定|
|---|---|---|---|---|
'''
parts=[head]
for i,r in enumerate(c['rows'],1):
 names='、'.join(f"{p['name']}({p['bnpcNameId']})" for p in r['candidates']);why='Level.Object=12，與Base9不符' if not r['level_object_matches_base'] else ('sole配對與任務所指敵人不同，不能強綁' if r['other_monsters_or_person'] else '無本步驟名稱命中，配對用途未定')
 parts.append(f"|{i}|{r['questId']}／{r['seq']}|{r['bnpcBaseId']}／{r['layoutLevelRow']}|{names}|OPEN：{why}|\n")
parts.append('''
另有不在這59筆內的無候選項：69407／seq1／Base55，舊 counts.none=1，未冒充已解。153個候選名稱均和本機讀值一致，沒有據此新增任何採用項。動態 SeString 有巨集時不能把移除巨集後的顯示字串當作完整原文；本輪沒有宣稱解出其用途。

K2 需要四層資料：每個對手的 BNpcName＋Base＋正確 Level/位置、生成觸發／波次／去重、交談 NPC 與場景順序、擊殺後是否及如何允許交談完成（含隱藏計數器／旗標）。只讀到 listener spawn/despawn window 或 IsAcceptEvent 分支，只能證明可見性／可互動性，不能代替伺服器完成條件。K1已接線不等於K2完成。

下表的「其他閘門已過」僅指原專案產生器在固定基準的 evaluate() 沒有其餘理由，不代表所有執行時依賴或實機表現已驗。K2步驟內位置與場景的 cache欄位檢查另外保留在 k2-readiness.json，不能把 cache沒有literal position 就說本機沒有資料。部分kill型步驟不走一般talk位置閘門，因此這9個仍須人工查觸發／NPC／場景。

|任務|K2共存seq|其他資料閘門|共同缺口|
|---|---|---|---|
''')
for r in k['rows']:
 other='產生器其他閘門已過' if r['only_k2_gate'] else '；'.join(r['other_data_gates']).replace('|','／')
 parts.append(f"|{r['questId']} {r['name']}|{','.join(map(str,r['same_derived_sequences']))}|{other}|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|\n")
parts.append('''
9個只剩產生器K2閘門：66154、66311、66314、66335、66606、66630、67225、67249、67562。其餘19個的名稱、場景、配置等具體理由如上及 JSON。61個相關 Level 原生列另核對；未因此推定所有可見成員應同時生成。

兩個計數器與修補：

- 65824「常在的劍術士」seq1：本機衍生記錄 ToDo0 qty=1，文字是交談＋戰鬥；有兩個敵人 Level3976825/3976826。收錄 Sapphire ClsGla101.cpp:102–135 以 UI8AL 數兩次擊殺後進 seq2。這兩個數字屬不同層，不必互相矛盾：qty1可以是一組任務目標，UI8AL2則是舊版伺服器隱藏進度。台服 Lua IsTodoChecked 沒有可採用的 UI8 表達式，不能把 qty 改2或直接新增counter2宣稱正確。任務名稱精確值見 counter-findings.json（以本機記錄為準）。
- 65843「礦石狂」seq1：ToDo0 qty=0，目標是把大塊銀礦石放入 EObj2000268；Level3785130/3785131/3785134。Sapphire SubWil064.cpp:84–112 首隻死亡後才生另兩隻、UI8AL設1，另兩隻再遞增，完成條件卻≥4，另有UI8BH旗標。單次走這段分支只得1+2=3，達4的額外來源未證；因此舊腳本也不是可直接採用的完整台服規則。

counter-findings.json 只擷取必要條件與來源行號／雜湊，沒有複製外部來源程式碼。R10 index的敵人/Level線索已參考；其schema本身不能補出上述伺服器predicate，沒有執行R10程式。

counter-policy.patch 是保守防誤綁提案，不是遊戲功能修復完成：在既有 kill-bindings.json 形式保留 bindings/counters，新增 blockedCounters metadata；產生器不採用兩個已知未決 tuple 的普通 UI8 overlay，並把 OPEN 原因記入 gates。counter-proposal.json採既有 bindings/counters形式，新採用陣列皆空。套用需整批審閱兩檔：work/e25d/tools/build_playable_e25d.py、data/original-client/quests/kill-bindings.json。真正的K2或連鎖生成修補須有同版 server語意／實機證據，這輪沒有假填。

重新計算與驗證：

- 固定 Git a55dd3f，618個tracked輸入35,687,247 bytes，另3個非state fixture含 records、歷史164清單及Questionable社群資料，共15,906,798 bytes；逐檔雜湊見 replay-inputs.json。不是讀 Claude 正在變動的主線檔做前後比較。
- 原專案 build_playable_e25d.py先算 before，僅在 Codex副本套guard再算 after，所有寫入已查為明確 OUT下6個JSON（原工具57–58、476–496）。結果集合相同：playable164、data-ready未列91、data-gate-pass254、blocked264，delta全0。164+91與254差1是R0保留65637（原本即有order-dp場景閘門），不能混成全數資料已齊。
- check-proposal.py：9項PASS，包括故意提供兩個錯誤UI8 overlay仍被guard擋下、一般65797 counter保留、其他任務definition完全不變、兩個OPEN原因明列、選取集合不變、59筆名稱與3個Level例外、Codex副本 reverse apply--check。沒有監聽、state或遊戲；不把這些當成原版實機測試。

重跑：用既有venv的 python -B，prepare-replay.py需要尚不存在的replay目錄；recalculate.py也要求新的before/after輸出，不覆蓋既有計算。若已有本輪輸出可直接跑 check-proposal.py檢查，不必重建／重算。replay/out/*.local.log 留本機不提交。所有修改只有本任務目錄，沒有提交／暫存／套用主資料夾。

下一步交給Claude／擁有者：先決定是否接受此保守guard；補65855的listener→Level用途核對、59筆正確Name連結，以及K2與兩計數器同版完成條件。未決語意不能靠增加可玩清單數量略過。
''')
# Replace typo-prone prose names using the already extracted native cache names.
f=json.loads((O/'counter-findings.json').read_text(encoding='utf-8'))
for r in f['rows']:
 if r['questId']==65824:parts=[s.replace('65824「常在的劍術士」',f"65824「{r['quest']}」") for s in parts]
 if r['questId']==65843:parts=[s.replace('65843「礦石狂」',f"65843「{r['quest']}」") for s in parts]
(O/'report.md').write_text(''.join(parts),encoding='utf-8')
(O/'STATUS.md').write_text('''結論：任務7離線交付完成。59候選維持OPEN、28K2完成資料/缺口表、兩計數器保守guard提案。原服務與遊戲未啟動；主線未改。

已完成：
- candidates.json：59 tuple、153候選名稱、36張任務文字表／BNpcName／BNpcBase／Level最少證據；新發現65855三tuple的Level.Object12與Base9不符。
- k2-readiness.json：重用任務13原生28份Quest listener；本任務補查61個Level；9個只剩產生器K2閘門、19個另有缺口，全部server predicate仍OPEN。
- counter-findings.json / counter-proposal.json / counter-policy.patch：不猜UI8值，只做明確guard。
- 固定a55dd3f前後產生器計算164/91/254/264均不變；validation.json 9項PASS。

未決：59個名稱用途、K2/波次/交談完成predicate、兩計數器同版server語意與實機驗收；65855位置連結需修正前先確認。
下一步：主執行緒審閱並只提交本任務白名單，依序整合任務13/4；由Claude或擁有者決定是否套guard，不能宣稱玩法完成。
''',encoding='utf-8')
print('report generated',len(c['rows']),'candidate rows',len(k['rows']),'K2 rows')
