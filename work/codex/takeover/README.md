結論：已準備依序套用的離線修補堆疊；主資料夾未套用。（MEASURED-static）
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

03相對task18補上測試適配：開能力後仍驗證已列與待列的K1集合；一般counter檢查明確排除依Level記功的event member。測試能力開關保留原值。前端測試允許K1依Level記功，並保留一般成員與其ToDo的UI8檢查。04只改兩份能力、兩處固定數量及產生資料（已核對恰好7個路徑）。

## 新增任務與依據

- 02：164 → 187；新增 66045 拂曉血盟, 66219 森林的意志給我指引, 66220 直至大海吞噬一切, 66221 為了財富為了國家, 66049 青葉的思考, 66052 海都的仇敵, 66056 星星之火, 66711 拂曉之所在, 69412 前往喪靈鐘, 66725 善王駕到, 69418 新的開拓者, 66896 利維坦討伐戰, 66899 混沌的漩渦, 66978 暴雨將至, 69420 黑手的下場, 66984 雷神拉姆, 66989 神靈歸位、靈魂輪迴, 65590 來自皇都的特使, 69423 抄寫師捕捉作戰, 65622 銀白的女神殿騎士, 69424 穆恩布瑞達的秘策, 65908 邪龍狂嘯, 65961 慶功會為誰而開
- 04：187 → 222；新增 65584 土之試煉, 65938 土地的希望, 65917 調查飛行的魔物, 69389 其名為屈伊伯龍男爵, 65923 取回遺留的貨物, 65571 勇氣之卵石, 65679 勇氣之卵石, 65850 斧術的基石, 65851 斧術的基石, 65629 希爾菲的試煉, 66255 陌生人, 66274 穿針引線, 66292 佯動的狼煙, 66322 眼中的災禍之光, 66345 泰蛋討伐勇武傳, 66346 泰蛋討伐勇武後傳, 66386 人的命運，酒的命運, 66054 遠方來客, 66592 敬仰的背影, 66616 森林的哀嘆, 66622 弓兵的戰歌, 66425 回收遺失的貨物, 66463 炊事前線, 66623 光陰神的境地, 69406 最後的偏屬性水晶, 66537 帝國頻道阻塞干擾, 66538 另一類軍禮, 66588 英雄巡禮, 66589 較量, 66594 勾心鬥角, 66607 邪龍之聲, 69410 追星, 66895 超越之力與不滅之人, 65954 交錯的思緒, 65958 大家都愛塔塔露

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

## 修正後重跑與黃金樣本

02初次Quests41/43的兩項歷史斷言已修正並重跑為43/43；詳02-test-corrections.md。04初次前端61/62的K1無UI8舊前提，修正放在03，已用03精確event_flow／playable快照重播及04實際工作副本各重跑為62/62；詳03-counter-recheck.json與04-counter-recheck.json。這些只改檢查，其他已通過的套件源碼與輸入不變。

每層736個全量戰鬥樣本、12個THM/BLM、26個坦補、27個起始職業循環均通過；四組輸出SHA-256與基準逐層相同，詳golden-comparison.json及*-golden-hashes.json。這不涵蓋只有實機能看的畫面。

重建副本時先用prepare-fixtures.py複製清單內非state fixture，再手動依序套patch與run-layer.py；每次標籤須使用新名稱，腳本拒絕覆蓋舊建置資料夾。prepare-fixtures.py已做語法檢查；此次實際複製／雜湊核對由前段同等步驟完成，未再重複拷貝整批。

無正式總數的腳本另以PASS／FAIL輸出行數列於matrix與case-counts.json；這不是assert數。03、04修正後counter檢查均62/62。基準另有兩支未追蹤的store_host／store_overlay會啟動HTTP或桌面視窗，已唯讀分類並跳過，見suite-inventory.json。
