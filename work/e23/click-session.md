# E23 點擊測試路線（E19–E23 所有要點擊的項目，一次遊玩做完；唯一的累積清單）

啟動：雙擊 `work\e23\Play-ClickTest.cmd`。它複製你的存檔到 `state\original-client-runs\clicktest-e23-<時間>`，只在這個視窗開啟待測功能。登入時自動給：治療劑 4551 ×5、水煮蛋類食物 4650 ×3、幻術士武器 1995、戰利水晶 36656 ×3000、坐騎古卜 6002 ×1（G5 用）、5 萬金幣、Lv10、幻術士行會已加入（OF_PREGRANT，測試輔助）。

交回：`work\original-client-run\logs\play-<時間>-front.log`、`-rules.log` 和你的截圖。下表「證明」欄是我會在記錄裡找的字串；你不必自己找。

項目來源：E19、E20、E21 點擊清單的未完成項，加上 E22 新項（L 節）與 E23 新項（M 節）。E21、E22 版本不再更新。E22 的畫面全是黑的（螢幕關閉），所以 E22 的項目都還沒有畫面證據。順序依路線，不依重要性。

## A. 登入與城內（烏爾達哈 130，或你的角色所在城）

| # | 位置／開關 | 你要點的 | 看什麼 | 證明（記錄字串） |
|---|---|---|---|---|
| A1 | 登入後原地 | 開「角色」視窗（C），看「屬性」頁 | 最大 HP、力量／靈巧／耐力／智力／精神、暴擊／信念／直擊、物理／魔法防禦、詠唱速度。截圖給我。Lv10 咒術士裸裝算式 HP 129（加種族、裝備耐力後會不同）；數字應等於記錄裡的 `player-stats` 那行 | rules `TIMELINE player-stats original-front-player-stats-v1 ...`；front `STATS PlayerStats sent` |
| A1b | 同上 | 兵裝庫換掉／卸下身體裝備，再換回；換一把武器 | 角色視窗的防禦、HP（有耐力的裝備）立即變動；換回後回到原值 | rules 新的 `player-stats` 行；front `STATS PlayerStats sent` |
| A2 | 同上 | 看 HP 條 | 城內與野外 HP 上限相同，不再是 100 或 1000 | front zone `hp`／`hpMax` |
| A3 | 登出再登入 | 選角 → 進入 | 回到原地 | front `select`、`TownLocation` |

## B. 咒術士行會任務 65881（E19 #1、E20 #1–2、E21 D）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| B1 | 咒術士行會 雅雅凱（〈行會接待員〉） | 交談 → 選「接受」 | 任務加入日誌、追蹤欄出現「和可可比格對話」 | front `op=710` 帶 `[1]`；`quest-op accept`；`UpdateQuest(op 718)` |
| B2 | 可可比格 | 交談，對話點完 | 這段畫面零輸入時會被用戶端以錯誤碼 0x35 立刻結束（MEASURED e21-eq3）。點擊時是否正常播完？是否有黑幕／移動？ | `op=710` 第 7 位元組應為 00（不是 35） |
| B3 | 140 西薩納蘭 | 打星點栗鼠、大黃蜂、猛烈蜥蜴各 3 隻 | 追蹤欄 0/3 → 3/3；之後顯示「向咒術士行會的可可布奇報告」 | `UpdateQuest` 計數、`QuestTracker` |
| B4 | 可可布奇 | 交談 → 報酬視窗選一件 → 確認 | 完成訊息、經驗、金幣、所選報酬入包。E22：城內也應立刻出現經驗訊息、經驗條增加（quest-wire P6） | `quest-op complete` 帶 `choice`；`inv-loot source quest`；rules `TIMELINE level-shown after quest` |
| B5 | 雅雅凱 | 再交談 | 65880（加入咒術士行會）可接，交給可可比格的交付視窗按確認後關閉 | `quest-op hand-over` |
| B6 | 其他任務 NPC（伊拉斯馬斯、加加庫塔） | 交談 | 「無法顯示，尚未開放。」而不是無聲關閉 | `EVENTS ... not supported` |

## C. 換職（E21 E）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| C1 | 城內，非戰鬥 | 兵裝庫 → 主手換成幻術士武器（1995） | 職業變幻術士、技能列與量表換成幻術士、等級正確；畫面會原地重新載入一次（改編：沒有已知的同場換職封包） | rules `TIMELINE class-change CNJ`；front `CLASSINFO`、`ZONE` |
| C2 | 同上 | 換回咒術士武器 | 回到咒術士與星極火／靈極冰量表 | `class-change THM` |
| C3 | 戰鬥中 | 試著換武器 | 應拒絕（本作規則） | rules `class change refused` 或 `inventory: refused` |

## D. 物品與狀態（E19 #7–8、E20 #3–5）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| D1 | 任意 | 吃 4650 | 進食 30 分；角色視窗：耐力 +1、直擊 +1、暴擊 +8%（上限 2）；最大 HP 約 +1 | rules `player-stats ... f27:8:2` |
| D2 | 再吃一次 | — | 延長，最多 60 分 | `item-use ... status=48` |
| D3 | 右鍵 | 取消進食／衝刺；試取消衰弱 | 進食、衝刺可取消；衰弱拒絕。原版相同嗎？ | front `STATUS off` |
| D4 | 受傷時 | 喝 4551 | 回復 min(32%, 160)，冷卻 25 秒 | `item-use type=847 amount` |
| D5 | 開衝刺後出城 | 換區 | 衝刺、進食圖示保留、時間連續 | `FinishZoning` 狀態重送 |

## E. 以太之光與傳送（E19 #10、E21 A／B）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| E1 | 未登錄的以太之光 | 交談登錄 | 有無動作／詠唱條（原版有）、登錄訊息 | `attune`、`LogMessage` |
| E2 | 城內以太之晶 | 傳送網選一個目的地 | 出發與抵達特效（OF_AETHERNET_FX） | front `aethernet FX` |
| E3 | 以太之光 | 設為返回點 | 對話框返回點名稱正確 | `ACS 507` |
| E4 | 野外 | 用「返回」兩次 | 第一次 5 秒詠唱後回返回點；第二次 15 分鐘內應被拒絕（Return 900 s 冷卻，T1） | `TRAVEL result return accepted=False reason=recast` |

## F. 野外戰鬥（E19 #4–5、E20 #8–12、E21 HP／傷害）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| F1 | 140，同等級怪 | 自動戰鬥 | 一隻幾次詠唱（你的記憶：咒術士約 4 次、約 10 秒；其他職業照公式，可以更快）；怪物 HP 直接用觀測值（Lv1 約 40、Lv5 約 90、Lv10 約 190），傷害是原版公式量級（Lv1 冰結約 21）。**Roguelike 抽選已取消**：同一場傷害不再一發比一發高（只有裝備、特性、星極火等原版來源） | rules `pacing`／front `EFFECT player amount`；不應再出現 `draft offer` |
| F2 | 同上 | Tab 換怪 | 下一招打你選的怪 | `target` |
| F3 | 戰鬥後站著 | — | 每 3 秒回 HP/MP 10%；戰鬥中 MP +200／3 秒（咒術士不適用，靈極冰回 MP） | `HP player`、`mp` |
| F4 | 被打倒 | 等對話框 → 確定 | 返回點名稱；回城、HP 滿、衰弱 43；裝備耐久 −2%（角色視窗看裝備耐久） | rules `TIMELINE ko durability -2%`、`death weakness` |
| F5 | 衰弱中進戰鬥 | — | 傷害約 ×0.75（改編，原版是主屬性 −25%） | `TIMELINE weakness output scale 0.75` |
| F6 | 招募白魔／幻術士後倒下 | — | 隊友復活你；原版會出現接受對話框，本作自動接受（改編）。請記差異 | `raised by` |
| F6b | 同 F6，但先在 Play-ClickTest.cmd 加 `set OF_RAISE_PROMPT=1`（或用 E22 新版，已預設加） | 隊友復活你時 | 應出現「要接受〈隊友名〉的救助嗎？」與倒數；按「是」站起，按「否」回到返回對話框。請各試一次 | front `RAISE offer`、`RAISE accepted`／`RAISE declined` |
| F7 | 衰弱中再倒下 | — | 變瀕死 44（×0.5） | `weakness output scale 0.50` |
| F1b | 140，同等級怪（E22） | 自動戰鬥，看聊天欄與熱鍵列 | 自動循環改成照職業循環規格（data/jobs/spec-rotations）：咒術士 Lv1 只冰結、約 2 次；Lv2 起會出火炎；Lv6 起雷電；Lv10 起移轉。幻術士會在血量低時先補血，Lv48 有營救。格鬥家應依序打連擊 → 正拳 → 崩拳（身形循環） | rules `RULES rotation mode: spec rotations`；`TIMELINE intent ... thm.fire` |
| F8 | 任意等級 | 看熱鍵列與技能清單（P） | 技能＝原版該職業該等級會的技能（含職業任務解鎖的）；升級時聊天欄出現「學會了…」，新技能立刻可用、自動施放也會用；沒有額外的 Roguelike 技能 | rules `RULES kit mode: original kit`、`original kit at LvN: … learned` |

## G. 坐騎（E20 #7、E19 #9、E21 選用開關）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| G1 | 141 | 召喚坐騎 → 跳躍起飛 → 降落 → 下坐騎 | 能飛、能降落、能下坐騎；騎乘時不再自動拉怪 | `TRAVEL result fly`、`dismount` |
| G2 | 同上，OF_MOUNT_SPEED=12 | 騎行 | 速度與你記憶中的原版比較 | `MOUNTSPEED ACS 928` |
| G3 | 招募隊友後騎多人坐騎 | — | 隊友上坐騎座位（OF_PILLION） | `OF_PILLION auto-seat` |
| G4 | 水邊（有可潛水的海域） | 游泳 → 下潛 | OF_DIVE 是否能潛 | `TRAVEL result water` |
| G5 | 141，騎古卜（商城 6002）或魔導裝甲（主線 70058） | 坐騎技能列（騎乘時的熱鍵列）**每個技能各按一次**，再立刻按第二次 | 動作／特效是否播放；第二次是否被冷卻擋下（約 2.5 s）；按鍵時用戶端送什麼（請求形狀是推測） | front `MOUNTACT <id> ... Effect sent`；refuse 為 `recast`；若沒有 MOUNTACT 行，記錄 `ACTIONREQ` 那行給我 |
| G6 | 騎乘中 | 聽背景音樂 | 是否換成坐騎專屬音樂（Mount.RideBGM） | 截圖／口述 |
| G7 | 騎乘中 | 試做情感動作（例如揮手） | 能否做（TC Emote 騎乘可用旗標是參考值） | `EMOTE` |

## H. 隊友（E21 選用）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| H1 | 野外，recruit | 站著不動 | 隊友先拉怪（OF_PREPULL） | rules `prepull-start` |

## I. 副本（E21 F，OF_DUTY=1）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| I1 | 任務搜尋器 | 登記一個已解鎖的副本 | 副本名稱是否空白；進場；計時器 | rules `duty-state`、front `CFNotify` |
| I2 | 副本內 | 打完／離開 | 通關畫面、寶箱、退出。E22：通關時應得到經驗（沙斯塔夏 23500，原版表值；攻略站寫 31290，請比較你記得的量） | `duty-result` 帶 `exp`；rules `duty clear EXP` |

## J. 水晶商城（改編；OF_STORE=1、OF_STORE_FITTING_PATCH=1、OF_STORE_CURRENCY=1）

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| J1 | 任意 | 開「貨幣」視窗 | 戰利水晶 3000 是否列在貨幣視窗（零輸入量不到） | front `STORE state: balance` |
| J2 | 任意 | 聊天輸入 `store open` | **已知失敗**（MEASURED e21-est 第 96 格）：用戶端回 710 錯誤 0x40，視窗不開；原因推測（INFERRED）是原版只在旅館床邊開放，旅館房間尚未提供。點一次確認是否同樣被拒 | front `STORE open`；rules `710 ... 0x40` |
| J3 | 試穿視窗 | **J2 失敗時略過**。改用聊天 `store buy <物品>` 買服裝 | 收到物品、記錄 1946 文字順序正確（MEASURED：`store buy` 可用） | front `STORE buy`；`STORE CT 0xF100`（試穿視窗開得了時才會有） |
| J4 | 聊天 | 戰利水晶不足時 `store buy <高價物品>`（試穿視窗不開，改用指令） | 顯示 5282，不扣東西 | `STORE` 5282 |
| J5 | 聊天 | `store buy 6165`（寵物）→ 背包使用 → 寵物清單召喚 | 學會訊息 609；寵物出現；換區後仍在（E21 補：換區重送） | front `STORE minion ... re-sent after FinishZoning` |
| J6 | 聊天 | （E21 定價：臉部配件 7 件都是遊戲內獎勵，**已不在商城販售**）`store buy 44261` 應被拒絕 | 不是商品（not-for-sale）；臉部配件改由原取得途徑 | `store-result not-for-sale` |
| J7 | 聊天 | `store buy 12041`（情感動作）→ 使用 → 做動作 | 5211；動作清單有「對拳」 | ACS 41 |
| J8 | 聊天 | `store buy 6002`（坐騎）→ 使用 → 召喚 | 610；能騎 | ACS 903 |
| J9 | 聊天 | `store buy 23333`（樂譜）→ 使用 | 3430；樂譜清單有（播放需要旅館房間：缺） | ACS 919 |
| J10 | 第二份 | 再用一次同一件 | 1269，物品留在背包 | `item-result` refused |
| J11 | 登出再登入 | — | 寵物／眼鏡／動作／坐騎／樂譜清單仍有 | front PlayerSetup 補位 |
| J12 | 野外打怪 | — | 偶爾獲得戰利水晶（機率） | `inv-loot` 36656 |
| J14 | 系統選單（OF_STORE_WEB=1） | 點「官方網站」，再點「資訊中心」 | 系統瀏覽器開啟**我們的商城網頁**（127.0.0.1:17480），不是官方網站。若沒開，記下來 | front `STORE web opened from WebURL row N`：請把每個入口的 N 告訴我 |
| J15 | 聊天 | `store web` | 瀏覽器開啟商城網頁；在網頁買一件 → 遊戲聊天欄出現 1946 收據、背包有物品、餘額減少；再買已持有的 → 「已習得〈物品名〉，無法再次獲得。」（物品名 E21 補上，未實機確認） | front `STORE web buy <id> -> ok` |
| J16 | 網頁開著時登出 | 在網頁按購買 | 顯示「角色不在線上，無法購買。」，網頁仍可瀏覽 | front `STORE web buy ... offline` |
| J17 |**暫不做（覆蓋層／store-host 的非 loopback 連線尚未量測，E21.4）**  遊戲內覆蓋層（OF_STORE_OVERLAY=1；Play-ClickTest 預設關，要測時另設） | 系統選單「官方網站」 | 商城以覆蓋層出現在遊戲畫面上（不是瀏覽器分頁）；再點一次關閉 | front `STORE overlay toggle` |
| J18 |**暫不做（覆蓋層／store-host 的非 loopback 連線尚未量測，E21.4）**  覆蓋層開著 | 按 Esc，或按右上角 × | 覆蓋層關閉；不用點滑鼠就能直接在聊天欄打字 | front `STORE overlay` close |
| J19 |**暫不做（覆蓋層／store-host 的非 loopback 連線尚未量測，E21.4）**  覆蓋層開著 | 在覆蓋層買一件；移動／縮放遊戲視窗；Alt-Tab 到別的程式；切換視窗／無邊框／全螢幕 | 收據出現在遊戲聊天欄；覆蓋層跟著遊戲視窗；切到別的程式時隱藏；全螢幕改開瀏覽器分頁 | 截圖 |
| J13 | 任意，OF_STORE_PAGE=1 | 熱鍵巨集 `/s 商城` | **已知失敗**（MEASURED e21-store-page）：用戶端回 710 錯誤 0x40，「商城」視窗不開（未註冊的事件處理器）。點一次確認 | front `store page open via chat`；`STORE page return scene 1` |

## L. E22 新項

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| L1 | 野外，單人或招募隊友 | 打怪一段時間 | **不應出現極限技量表**（原版野外沒有極限技；本作 E22 起野外關閉）。若畫面上出現極限技槽，記下來 | rules 沒有 `limit` 事件 |
| L2 | 幻術士 Lv48 以上，招募隊友後 | 熱鍵列放「營救」（7571）並對隊友按一次 | 隊友被拉到你身邊（規則端）；用戶端是否播動作、隊友位置是否同步 | rules `TIMELINE utility-used ... healer.rescue action=7571` |
| L3 | 野外，有高低差的地方（例如 152 東部森林的坡） | 自動戰鬥 + 漫遊 | 角色是否還會對著同一個坡反覆走（E22 修正：同一段走不過去會記住 2 分鐘、換別的怪；接近怪物時 10 秒的等待只對同一隻） | rules `move-stuck same segment after re-plan`、`roam-start approach` |
| L4 | 野外，招募隊友 | 跟著走、打怪 | 隊友不應再掉到下層地面（E22：隊友的走路拒絕一次掉落 3 m 以上的步伐） | rules 沒有 `companion-recover`；有 `move-drop-refused` 事件代表擋下了 |
| L5 | 任意職業 Lv20 以上 | 看技能傷害 | 咒術士／黑魔的特性加成只算一次（E22 修正重複計算）。若你記得原版同等級火炎的傷害量級，請比較 | rules `player-stats ... output x` |
| L6 | 咒術士 Lv15 以上，或弓箭手 Lv30 以上 | 看技能列與自動戰鬥 | （E23 改：過渡規則下這些技能暫時會有，見 M3）**職業任務給的技能，任務可玩後，沒完成就不會有**（E22：每個職業從 TC 表自動上鎖，例如崩潰要 65886、風蝕箭要 65612、忍者天地人要 68488）。原版路線目前還不能玩這些任務，所以這些技能暫時拿不到是預期的；若你看到它們出現或被自動施放，記下來 | rules 沒有該技能的 `strategy-rule`；evidence/jobs/quest-locked-actions.json |
| L7 | 選職業／招募隊友 | 看清單 | 不應出現青魔道士（暫緩，等研究完成） | — |

## M. E23 新項

| # | 位置 | 點 | 看什麼 | 證明 |
|---|---|---|---|---|
| M1 | 野外，招募隊友（有幻術士或白魔），讓自己倒下 | 等隊友施放復活 | 出現「要接受〈名字〉的救助嗎？」對話框；**按接受之前角色不應站起**。接受→站起；拒絕→留在地上、之後可回返；不按 60 秒→提示消失 | rules `TIMELINE raise-offered`、`RAISE answer from the client: accept`／`decline` |
| M2 | 槍術士 Lv20 前後 | 自動戰鬥 | 連擊應為 直刺 → 開膛槍／貫通刺（E23 修正前只會一直直刺） | rules `strategy-rule … lnc.vorpal_thrust`／`lnc.disembowel` |
| M3 | 咒術士 Lv15、Lv30 | 看技能列 | 崩潰（65886）、魔法護盾（65889）目前**會**出現：職業任務在本作還不能做，暫用過渡規則給技能（改編）。之後任務可做時，要做完任務才有 | front 記錄 `QUEST LOCK interim (OF_QUEST_LOCK_INTERIM, adaptation)` |
| M4 | 任一職業 Lv20–40 | 打同等級怪 | 每隻大約要幾下、幾秒。若你記得原版的感覺（例如咒術士 Lv30 約 4 下），請記下差多少；本作目前 Lv30 約 6–7 下 | rules `player-stats`、lobby `E3 DEATH` |

## K. 其他

| # | 點 | 看什麼 |
|---|---|---|
| K1 | 城內待 20 分鐘 | 天氣是否變化 |
| K2 | 開場（新角色） | 新角色開場地圖 181／182／183 是否正確（零輸入只能測到地圖載入） |

記錄方式同前：項次、看到什麼、時間；異常請截圖。
