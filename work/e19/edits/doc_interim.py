import io
PLAY = 'D:/Download/remake/docs/original-client-play.md'
PROG = 'D:/Download/remake/docs/progress.md'
sec = '''

## E19（中途檢查點，2026-12-07）：用戶端請求、近戰自動戰鬥、物品使用、登出

本節為中途檢查點，Batch 1 其餘工作（全職業量表、天氣、坐騎速度、q1/m1、OF_DUTY 等）在擁有者點擊測試後繼續。

### 規則端（C#，`sh work/original-front-build.sh test` BUILD OK，SELFTEST 47/47）
- 近戰玩家：非 --roam 時，戰鬥中的近戰角色也會走近目標（original-front-melee-close-v1）；超出觸及距離的近戰意圖丟棄並記錄 `melee-intent-dropped`；用戶端計時角色的自動攻擊在同目標意圖 1.5 s 內先讓技能（client-melee-first-v1）。
- S152：overkill 保留最多 1 s（elemental-overkill-guard-v3，只計 3 s 內有命中的隊友）；隊友卡在別的高度層 1.5 s 以上會被放回跟隨點（companion-strand-recover-v1）；招募時若重播到已結束的 run 會換下一個 id。
- 新訊息：`player-target`、`item-use`（data/original-client/items/item-actions.json，361 個 TC 物品，ItemAction 類型 847/848/844）、`status-off`（含坦克姿態 79/91/743/1833）、`cast-cancel`、`howto-seen`（<state>/howto-seen.json）、`emote`；測試輔助 `setlevel N`（只限 state/original-client-runs）。
- 量表訊息帶 jobId、坦克姿態、各職資源與 Polyglot 計時；前端目前仍只對 THM/BLM 送 987（通用編碼器未做）。

### 前端（Python）
- ClientTrigger：CT 3 → player-target（與最後排入的目標相同時略過）；CT 104 → 取消狀態（衝刺、食物由前端處理）；CT 105 → ACS 15 {538,1,action,1} 與 cast-cancel，傳送／返回詠唱改走 E16 取消；CT 306 → howto-seen；CT 500 → ActorControlTarget 290 回送與 emote；CT 1、4、420、108、830、1011、1002、816 只記錄。
- 物品：473 type 2 → item-use；回 Effect（物品 id、+0x1c ItemAction.Type、kind 2、來源 seq）、835 數量減一、食物狀態 48 由前端保留；拒絕送 ACS 700。
- 登出：用戶端 196 → 伺服器 550（REF Kawari {1,0..}；靜態量測 payload 不讀）。之後用戶端去向未知，待點擊。
- PlayerSetup HowTo 位元改為 37 B（0x5e6..0x60a），可依 howtoSeen 逐 id 設；Play-Original.ps1 仍保留 `--howto-seen 1`（逐 id 位元順序未經畫面證實）。
- Play-Original.ps1 新增 `-State <dir>`；`work/e19/Play-OwnerTest.cmd` 以 state/original-client 的複本在 state/original-client-runs/owner-test-<時間> 啟動，開 OF_QUEST_ALLOW_HANDOVER、OF_SCENES_NEW、OF_FLIGHT（141 測試開放）與 OF_OWNER_TEST（/say grant、gil、setlevel、travel unlock-mount/mount/dismount 測試輔助）。
- 離線：test_e19_front.py 19/19；其餘前端測試全過；test_e13_aids 10/10。

### 零輸入實機（批次 work/e16/live-batch.ps1，結束時 0 監聽、無遊戲行程、0 非迴路連線）
| run | 結果 | 證據 |
|---|---|---|
| e19-gla（新 GLA，140） | 量測：連續戰鬥 217.9 s，56 次 GCD；最長 GCD 間隔 8.88 s（目標間移動，>3.6 s 未達標）；7 次 disengage-unreachable | work/e16/live/accept-e19-gla.txt；evidence/original-client/e19-gla-001..074.png |
| e19-thm（既有存檔 Lv24，141，無測試輔助） | 登入與施法正常；141 怪物一擊即死且無 roam，最長戰鬥 5.1 s；1 次 Addle invalid-role-target | accept-e19-thm.txt；e19-thm-*.png |
| e19-own / e19b-own（擁有者開關組） | 登入、施法、grant 4551、坐騎 mount accepted；第一次物品使用因 arg 0 被當成背包 0 格 0 拒絕（stale-source），修正後 e19b 接受並送 835 | accept-e19b-own.txt；e19b-own-*.png |
- 實機量測到的用戶端請求：CT 306 howto 7（e19-thm、e19b-own）、CT 1 武器、CT 1011/1002/816/830；ACS 0x750 type 2 排入的物品 473 為 arg 0。
- 尚未實機：CT 3/104/105/500、食物、藥水回復畫面、登出、交付視窗、飛行。

### 擁有者點擊清單（work/e19/Play-OwnerTest.cmd；依價值排序）
1. 雙擊 work\\e19\\Play-OwnerTest.cmd，選角進場。記：能否進場、有無錯誤或卡住。
2. 走近怪物，看自動施法。記：中途停手是否超過約 4 秒、停在何處。
3. 戰鬥中按 Tab 換目標。看：下一招是否改打你選的怪。記：改打與否、約幾秒。
4. 點任務 NPC 對話並接任務。看：任務清單出現該任務。記：任務名、有無卡住。
5. 完成條件後交付。看：交付道具視窗；按確認後視窗是否關閉、任務是否完成。
6. 有報酬選擇的任務選一項。記：拿到的是否為所選物品。
7. /say grant 4551 5，再從道具欄使用藥水。看：數量減一、冷卻轉圈、受傷時 HP 回復。記：回復量。
8. /say grant 4650 2 後吃食物。看：狀態列出現進食圖示與時間。
9. 對衝刺或食物圖示按右鍵取消。看：圖示消失且不再跑回來。
10. 按衝刺。看：移動變快、圖示約 20 秒、技能冷卻約 60 秒；再按一次應被拒。
11. 詠唱中移動。看：詠唱中斷、角色不卡住、自動戰鬥繼續。
12. 輸入 /bow（鞠躬）。看：角色做動作。記：有無動作或錯誤訊息。
13. 以太之光：走近登錄；用城內以太之網傳送；再試傳送詠唱中移動取消。看：能否傳送、取消後能否再傳。
14. 背包拖曳物品到最後兩列。看：放得下；關開背包仍在原處。
15. NPC 商店買一件、賣一件（錢不夠先 /say gil 5000）。看：金錢與物品數正確。
16. 在中薩納蘭（141）：/say travel unlock-mount 1、/say travel mount 1，然後按跳躍。看：能否升空、降落、下坐騎。
17. 新手說明「?」：記哪些出現（目前預設全標已讀，出現即異常）。
18. 最後才試：選單「登出」。看：倒數後回標題或選角？能否再登入？記：畫面與秒數。
記錄方式：每項寫「項次、看到什麼、時間」；異常請截圖。記錄檔在 work\\original-client-run\\logs\\play-<時間>-*.log。
'''
with io.open(PLAY, 'a', encoding='utf-8', newline='') as f:
    f.write(sec)
prog = '''

## 2026-12-07 原版用戶端路線 E19（中途檢查點）：用戶端請求、近戰走近、物品使用、登出、擁有者測試啟動檔

- 規則端：近戰非 roam 走近、近戰意圖超距丟棄、自動攻擊讓技能；S152 overkill 保留上限 1 s、隊友卡層回位、重播已結束 run 換 id；新訊息 player-target／item-use／status-off（含坦克姿態）／cast-cancel／howto-seen／emote；setlevel 測試輔助（只限實驗存檔）。
- 前端：CT 3/104/105/306/500 與物品 473 type 2、登出 196→550、HowTo 37 B 逐 id；Play-Original.ps1 `-State`；work/e19/Play-OwnerTest.cmd。
- 離線：BUILD OK、SELFTEST 47/47、前端 python 測試全過（test_e19_front 19/19）；.NET Combat/Runs/JobEngine/JobQuests/Domain exit 0，其餘套件（Server、golden 等）在檢查點時仍在跑（work/e19/suites-cp）。
- 零輸入實機：e19-gla 連續戰鬥 217.9 s（最長間隔 8.88 s 未達 3.6 s）；e19-thm 登入施法正常但 141 無 roam 戰鬥短；e19b-own 物品使用被接受並送 835。詳見 docs/original-client-play.md E19 節。
- 已知未做：通用量表編碼器（非 THM/BLM）、天氣、坐騎速度與坐騎清單、q1/m1、OF_DUTY 等開關實機、S152 重跑、職業量表矩陣、文件最終版。下一步：等擁有者點擊結果後繼續 Batch 1。
'''
with io.open(PROG, 'a', encoding='utf-8', newline='') as f:
    f.write(prog)
print('ok')
