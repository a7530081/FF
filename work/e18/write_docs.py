# E18: append the E18 section to docs/original-client-play.md and docs/progress.md (Write tool refuses these docs).
import io, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
S152C = io.open(os.path.join(ROOT, 'work', 'e18', 's152c-line.txt'), encoding='utf-8').read().strip()

PLAY = r'''

# E18（2026-12-07）：E16／E17 批次判讀、控制檔競態、隊友存檔衝突、伺服器名稱 巴哈姆特、衝刺、移動速度（零輸入實機）

> **本輪所有實機都是零輸入：** 沒有鍵盤／滑鼠、沒有電腦操控、沒有喚醒螢幕、沒有把視窗帶到前景。移動與動作只用 TESTAID 控制檔（`travel walkto` ＝用戶端自己的 MoveTo，ACS 0x751；`acs 0x750 1 <action> <target>` ＝用戶端原生動作佇列）。這些都不是驗收遊玩。畫面引用 `work/original-client-run/logs/<run>-<stamp>-NN.png`（紀錄編號；`evidence/original-client/e18-*-NNN.png` 依檔名重新編號，NNN ≠ NN）。批次結果：`work/e18/live-batch-result-r1.md`（a4、cnj、gla、s152a、s152b、w1、w2、v1）、`-r2.md`（v2）、`-r3.md`（s152c）；E16 批次的逐項判讀：`work/e18/triage-e16.md`。網路監看：每批 0 個非 loopback 連線，結束時 0 個監聽、0 個遊戲程序。

## 1. 判讀表（E16 批次 → E18 修正 → 重跑）

| run | 要看什麼 | MEASURED | 判定 | 原因／修正 |
|---|---|---|---|---|
| e16-a4 → e18-a4 | 傳送詠唱條＋抵達 | e16：沒有傳送 473。e18：473 id 5、提交、抵達 141；返回也通過；畫面 `e18-a4-1796675152-66` 顯示「傳送 發動中 02.92」，右上 巴哈姆特 | e16 FAIL → e18 **PASS** | `drive.py` 抓到前一次中斷的紀錄檔，指令早於伺服器的控制檔輪詢 → 被當成「既有行」跳過。修正：drive.py 只認啟動後建立的紀錄；`e3_exp._poll_control` 只把伺服器程序啟動前寫入的檔案視為舊行，同一程序換連線時不重放（`_CONTROL_DONE`）。測試 test_e3 77/77。 |
| e16-cnj → e18-cnj | 新 CNJ 自動戰鬥 | e16 進了起始城 132、0 場戰鬥。e18（TEST AID `OF_TEST_TERRITORY=148`）：最長連續戰鬥 207.5 s、GCD 卡頓 3.04 s、0 取消、0 拒絕、20 次 GCD（巨岩 119）；畫面 `e18-cnj-1796675338-17`：巨岩 240 打 2級 松鼠，熱鍵列有 巨岩／療傷 | e16 FAIL → e18 **PASS** | 新角色依 `SelectCharacter` 進職業起始城（implementation_choice）；批次改用同區域的野外。熱鍵列不是空的（MEASURED 畫面）。 |
| e16-gla → e18-gla | 新 GLA 自動戰鬥、近戰站位 | e18（140）：連續 209.3 s，但先鋒劍只確認 2 次、卡頓 37.85 s；67 個意圖在送進佇列後約 0.25 s 因 `target-gone` 過期；用戶端顯示「目標在射程之外。」（`e18-gla-1796675594-39`，Lv5，熱鍵列 先鋒劍＋2 技能）；玩家從頭到尾沒移動，怪走過來；7 次可見玩家 Effect 時的距離 1.9–2.75 m（中位 2.37，`work/e18/melee_dist.py`） | **FAIL（未修）** | 自動攻擊（90 威力）一擊打死 1 級怪，佇列中的 GCD 失去目標；意圖未完成時 `Approach` 在第 868 行提早返回，所以從不印 RANGE、也不靠近。見缺口 1。 |
| e16-s152a/b → e18-s152a/b | 隊伍情境 ≥120 s、卡頓 ≤3.6 s、0 取消 | e16：52.6 s、隊友 0 動作、死 5 次。e18-s152a：116.6 s（E14 95.7）、卡頓 8.17 s、0 取消、0 ACS 700、0 死亡，WAR 88／WHM 37／BRD 131 動作；畫面 `e18-s152a-1796675851-21` 隊伍戰鬥。e18-s152b（prepull 1）：102.9 s、卡頓 13.87 s、0 取消 | 退步已修；目標 **未達** | 原因：來源存檔（E14 結束狀態）已有固定 nonce `e8seed2` 的同伴 run → `run id already used`。修正：`FieldWorlds.AddCompanions` 遇 `run-id-already-used` 改用 `-again-<n>`（第一次不變）。s152a 的 116.6 s 戰鬥在 300 s 視窗結束前 1.8 s 才停（被截斷，INFERRED）。 |
| e18-s152c | 同 s152a、480 s 視窗 | S152C_LINE | ≥120 s **PASS**；卡頓 ≤3.6 s **FAIL** | 證實 s152a 被視窗截斷。卡頓 13.03 s 在第一次確認後 +238.3 s（未逐段判讀；INFERRED：移動／漫遊或玩家死亡期間）。 |
| e16-m1 | 過場旗標 0xC01 與 0 | 兩次 66130 scene 4 都在 71／108 ms 內被 710 結束；畫面 51 與 102 相同：沒有過場、角色可動 | 無法判定 | 此存檔沒有進行中的 66130（INFERRED），用戶端腳本立刻結束 scene 4，旗標差異沒被執行到。 |
| e16-q1 | 65881 Talk 接任務 | scene 0 → 710 101 ms → scene 2 → 710 336 ms → EventFinish；畫面 35：聊天欄兩次紅字「劇情被中斷。」，沒有接受對話，任務沒加入；單獨 scene 2 30 s 沒有 710、畫面無變化；角色事後可動 | FAIL | 玩家站在烏爾達哈抵達點，離 雅雅凱 很遠（INFERRED：超出事件範圍或用戶端沒有該 NPC）。下一步：先用 `OF_TEST_TOWN_POS` 放到 1002279 旁。 |
| e16-f1 | 飛行 M1–M3、link 340 | canFly 隨 ACS 165／164 切換；link340、q66060 True | PASS（記憶體） | - |
| e16-f4 | 玩家坐騎模式 4、隊友自己的 814 | 玩家 mode 4、mount 1、cond 4；三個 BattleNpc 隊友 mode 4＋mount 1，+0x22e8 是非零指標 → 0x866880 閘門通過；畫面 `e16-f4-1796673736-42` 三個隊友騎陸行鳥 | PASS | 期間玩家騎乘移動約 35 s、畫面 48 視窗被最大化：擁有者輸入（INFERRED），不是我們。 |
| e16-f6 | 多人坐騎 board_steps（151） | 乘客 mode 10、param 1/2/3、+0x88 = 0x10000001、mount 151、座位表 pending 有三人、active 空；畫面 `e16-f6-1796673902-60` 雷格里亞TYPE-G 上疊著三個名牌 | PASS（記憶體＋畫面） | active 表從未填入（INFERRED：用戶端自己搬移或需要回覆；不影響上座）。 |
| e16-f7 | ACS 41 {340,1} | link340 False → True，0.3 s | PASS | - |
| e18-w1 | 角色選擇畫面伺服器名稱 | 5 筆存成 world 63 的紀錄，標頭顯示「巴哈姆特」（`e18-w1-1796676484-17`） | **PASS** | 載入時把舊 world 改成 4033（不改存檔）。 |
| e18-w2 | 舊紀錄登入後 HUD | 右上「巴哈姆特」（`e18-w2-1796676570-26`，Local Tester Lv4 → 140） | **PASS** | 同上。 |
| e18-v1 | 速度、衝刺、坐騎 | 見第 3 節；畫面 `e18-v1-1796676646-52`：狀態列 衝刺 圖示剩 18、飛字「+衝刺」、熱鍵列 衝刺 冷卻 59 | **PASS** | - |
| e18-v2 | 503 標記 66260 完成後的坐騎速度 | 與 v1 相同（8.66 m/s 全程） | 無效果 | 見第 4 節。 |

## 2. 修正（工程＋實機）

- **控制檔第一行競態（通用）**：`work/e13/drive.py`、`work/original-client-run/e3_exp.py`（`_PROC_T0`、`_CONTROL_DONE`）；test_e3 新增「伺服器啟動後、PlayerSpawn 前寫入的行只執行一次」。實機：e18-a4（MEASURED）。
- **隊友 run id 衝突**：`src/Reimagined.Server/FieldWorld.cs` `AddCompanions` 重試（最多 16 次），紀錄 `COMPANION ... entered with attempt n`。實機：e18-s152a/b/c 隊友全部加入（MEASURED）。
- **伺服器名稱 巴哈姆特（TC World 4033，DC 151）**：`chara_lobby.DEFAULT_WORLD_ID/NAME`；`lobby_b` 預設與 entries 帶 world id；`zone_c.select` 用大廳的 world id；`work/e15/inject.py`、`work/e13/inject_thm.py`。舊紀錄（world 63）在載入時換成預設，不改 `state/original-client`。實機：w1、w2、a4、v1 畫面（MEASURED）。
- **衝刺（Action 3／GeneralAction 4）**：`Reimagined.OriginalFront` `Sprint`（副本內拒絕、60 s 冷卻＝Action 3 Recast100ms 600；GeneralAction 4 文字：戰鬥中 10 s、非戰鬥 20 s）；`bridge_front._sprint_action`／`r_sprint_result`／`_sprint_over`：Effect GainEffect（kind 14、param 30、status 50 衝刺「移動速度提高」，icon 210101）、玩家 StatusEffectList、到期移除；拒絕送 ACS 700。Status 50 與 param 30 的對應是 REF（Kawari Sprint_00003.lua＋其正式服封包），TC 表內沒有把 Action 3 連到 Status 50 的欄。test_bridge 新增三項（59/59）。
- **批次**：`work/e16/live-batch.ps1` `-Prefix`／`-Result`、`Lobby`／`Select` 欄、cnj／gla 的 `OF_TEST_TERRITORY`、accept_run `--json <path>`、新 run w1／w2／v1／v2／s152c。
- **TEST AID `OF_TEST_503_EXTRA`**：只在 503 封包把列出的任務標為完成（不改存檔、紀錄會印 TEST AID）。

## 3. 移動速度（MEASURED，e18-v1／v2，141，49.3 m 的 MoveTo 來回，`work/e18/speed.py`）

| 狀態 | 全程（含起步） | 穩定段 | 紀錄 |
|---|---|---|---|
| 步行 | 6.13／5.88 m/s | 6.26／6.02 m/s | v1 第 1、2 段 |
| 衝刺（status 50 param 30，伺服器只送狀態） | 7.74／7.74 m/s | 8.11／8.15 m/s（約 ×1.3） | v1 第 3、4 段；狀態 921.25 給、941.30 移除 |
| 坐騎 1（專屬陸行鳥） | 8.66／8.66 m/s | 9.02／9.53 m/s | v1 第 5、6 段 |
| 坐騎 1，503 加 66260 | 8.66／8.66 m/s | 9.55／8.98 m/s | v2 |

- 衝刺加速完全由用戶端依狀態計算：伺服器只送 Effect＋狀態表，沒有送任何速度值（MEASURED：步行 → 衝刺的速度差）。
- 第二次衝刺（冷卻內）用戶端自己沒有送 473（紀錄只有一次 SPRINT client 473）；熱鍵列顯示冷卻倒數（畫面 52：59；畫面 80：24）。伺服器的拒絕路徑只在離線測試（test_bridge）驗證。
- 坐騎速度：TerritoryType Column26＝MountSpeed（INFERRED，依綱要順序）：140→11、141→12、148→7，這三列都要求任務 66260「克拉克希奧的決心」。只在 503 標記 66260 完成**沒有改變**速度（v2，MEASURED）。用戶端從哪裡取速度等級仍未知（可能需要在載入前就有、或在 PlayerSetup 的其他欄位，INFERRED）；本輪不實作。
- 飛行與潛水速度：需要擁有者自己操作升空／下潛，零輸入下無法量測。

## 4. 畫面已驗證 vs 只有程式

| 項目 | 狀態 |
|---|---|
| 傳送詠唱條＋抵達、返回 | 畫面＋紀錄（e18-a4） |
| CNJ 自動戰鬥 | 畫面＋accept_run（e18-cnj） |
| GLA 近戰 | 畫面顯示「目標在射程之外」：未通過 |
| 隊伍戰鬥（S152） | 畫面＋accept_run；120 s 目標未達（見 s152c） |
| 多人坐騎上座 | 畫面＋記憶體（e16-f6） |
| 伺服器名稱 巴哈姆特 | 畫面（w1 選角、w2／a4／v1 HUD） |
| 衝刺狀態、飛字、冷卻、加速 | 畫面＋速度（e18-v1） |
| 衝刺被伺服器拒絕（副本內、冷卻） | 只有程式＋離線測試 |
| 坐騎速度等級 | 未知；503 方式無效（v2） |

## 5. 擁有者清單（取代先前清單；每步截圖並交回 `play-<時間>-front.log` 與 `-rules.log`）

1. 啟動 Play-Original，選角畫面伺服器欄與登入後右上角都應是「巴哈姆特」。
2. 在野外按 衝刺：狀態列出現 衝刺 圖示（約 20 秒），移動明顯變快；熱鍵列 60 秒冷卻。
3. 戰鬥中按 衝刺：圖示約 10 秒。冷卻中再按：不應生效。
4. 在副本內按 衝刺：應被拒絕（紅字或沒有反應）。
5. 用以太之光傳送：看到「傳送 發動中」詠唱條，抵達目的地。再用 返回。
6. 新建 幻術士：在黑衣森林野外讓自動戰鬥打 2 分鐘以上，確認不會卡住。
7. 新建 劍術士：在薩納蘭野外自動戰鬥；記錄是否常出現「目標在射程之外。」以及角色是否會自己走近怪物（已知問題）。
8. 在 152（東拉諾西亞）招募隊友（`recruit`），自動戰鬥 5 分鐘，記錄最長連續戰鬥與是否有人倒下。
9. 騎 專屬陸行鳥，在 141 跑一段，告訴我是否覺得比正式服慢（本輪量到約 9 m/s）。
10. 騎 雷格里亞TYPE-G 並招募隊友：隊友應自動坐上後座（三人）。
11. 若已解鎖飛行（`OF_FLIGHT=1`）：在 141 騎可飛坐騎升空，回報能否飛、飛行速度感覺。
12. 若有可潛水的水域（`OF_DIVE=1`）：試下潛與上浮，回報是否卡住（5 秒後應自動回原點）。
13. 在烏爾達哈走到 雅雅凱 旁再對話，回報是否出現接任務對話（目前遠距離會「劇情被中斷。」）。
14. 任何紅字訊息、卡住或閃退：截圖並記下時間。

## 6. 缺口（依優先順序）

1. **GLA（近戰）自動戰鬥**：自動攻擊打死低級怪後佇列中的 GCD 失效（67 次 `target-gone`）；意圖未完成時不會靠近（`Approach` 第 868 行提早返回）；用戶端「目標在射程之外。」。要改：意圖目標死亡就立即換目標／清佇列，並在近戰意圖等待時也執行靠近。
2. **S152 隊伍**：s152a 116.6 s、卡頓 8.17 s；s152b 102.9 s、卡頓 13.87 s；s152c 見判讀表。戰鬥間的空檔來自漫遊找下一群怪。
3. **q1／m1 劇情**：需要先站到 NPC 旁、且存檔有進行中的任務才能判定。
4. **坐騎速度等級**：只改 503 無效；來源未知。
5. **衝刺 Status 50／param 30 的對應**只有 REF；冷卻由用戶端自己擋，伺服器拒絕路徑沒有實機。
6. 多人坐騎座位 active 表沒有填入（上座正常）。
7. 飛行／潛水速度沒有量測（需擁有者操作）。

## 7. 工程檢查

SUITES_LINE

## 8. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/e13/drive.py` | 只認啟動後建立的紀錄 |
| `work/original-client-run/e3_exp.py`、`test_e3.py` | 控制檔舊行判定；測試 |
| `src/Reimagined.Server/FieldWorld.cs` | 隊友 run id 重試 |
| `src/Reimagined.OriginalFront/Program.cs` | `sprint` |
| `work/original-client-run/bridge_front.py` | 衝刺；`OF_TEST_503_EXTRA` |
| `work/original-client-run/chara_lobby.py`、`lobby_b.py`、`zone_c.py`、`work/e15/inject.py`、`work/e13/inject_thm.py` | 巴哈姆特 4033 |
| `work/original-client-run/test_lobby_b.py`、`test_zone_c.py`、`test_bridge.py` | 期望值更新；衝刺三項 |
| `work/e16/live-batch.ps1` | 見第 2 節 |
| `work/e18/` | `triage-e16.md`、`probe_summary.py`、`probe-f*.txt`、`speed.py`、`melee_dist.py`、`patch_batch_*.py`、`live-batch-result-r1/r2/r3.md`、`suites-final/` |
'''

PROG = r'''

## 2026-12-07 原版用戶端路線 E18：批次判讀、控制檔競態、隊友 run id、巴哈姆特、衝刺、速度量測（零輸入實機）

細節：`docs/original-client-play.md` E18 節。

**實機（零輸入，TESTAID 控制檔驅動，不是驗收遊玩）：** e18-a4 傳送詠唱條與抵達 PASS；e18-cnj 207.5 s、卡頓 3.04 s PASS；e18-gla FAIL（自動攻擊打死怪後佇列 GCD 失效、「目標在射程之外。」，未修）；e18-s152a 116.6 s／s152b 102.9 s（退步原因已修，120 s 目標未達）；S152C_LINE；w1／w2 選角與 HUD 顯示 巴哈姆特 PASS；v1 衝刺狀態、飛字、冷卻與加速 PASS。

**速度（MEASURED，141）：** 步行約 6.0–6.3 m/s、衝刺約 8.1 m/s、專屬陸行鳥約 9.0–9.5 m/s；503 加 66260 後坐騎速度不變。飛行／潛水需擁有者操作。

**改動：** drive.py＋`_poll_control` 控制檔舊行判定；`FieldWorlds.AddCompanions` run id 重試；World 4033 巴哈姆特（載入時轉換舊 world 63，不改存檔）；`sprint`（Action 3 冷卻 60 s、Status 50、戰鬥 10 s／非戰鬥 20 s）；TEST AID `OF_TEST_503_EXTRA`；批次新 run。

**工程檢查：** SUITES_LINE

**下一步：** GLA 近戰意圖換目標與靠近；S152 戰鬥間空檔；q1 站位後重跑；坐騎速度等級來源；擁有者清單（E18 第 5 節）。
'''

suites = io.open(os.path.join(ROOT, 'work', 'e18', 'suites-line.txt'), encoding='utf-8').read().strip()
for name, text in (('original-client-play.md', PLAY), ('progress.md', PROG)):
    p = os.path.join(ROOT, 'docs', name)
    cur = io.open(p, encoding='utf-8').read()
    if '# E18（2026-12-07）' in cur or '原版用戶端路線 E18' in cur:
        print('already has E18:', name); continue
    text = text.replace('S152C_LINE', S152C).replace('SUITES_LINE', suites)
    io.open(p, 'a', encoding='utf-8').write(text)
    print('appended', name, len(text))
