# V3.1 progress

## 2026-12-17 · Shared host and verified offline release

[Current verification](../work/codex/integration/README.md) covers 8c2e9748, stored locally as `v2-69e8abc656a270a1`. The normal build now uses the shared writer and the same content resolver for both processes. All 77 reviewed offline suites, 1,531 host assertions and 60 service scenarios passed. The launcher was not run. The trials remain opt-in. The [story inventory](../work/codex/integration/story-coverage/report.md) distinguishes 309 available sources from 726 missing entries. The 19 new compiled routes require explicit scene review. This is the pause point requested by the owner. Earlier entries below describe superseded builds.

## 2026-12-17 · Paused after 77a7e6d6 and the isolated checks in ddee3450

[Release verification](../work/codex/integration/README.md) supersedes the previous candidate. The inactive v2-e1ba7d19d1875018 passed 1,531 host assertions and 49 service scenarios with 994 external inputs. Two optional scene sequences now require completion evidence. The 66347 stationary objective passed in isolation only. The contest is still blocked. There was no new client session.

## 2026-12-17 · Offline release candidate e7fcca85

[Integrated evidence](../work/codex/integration/README.md) records package v2-ca2d73d18c7a21e4 and 990 external inputs. All 47 service profiles, 46 regression suites and 1,531 host assertions passed. The two conditional field objectives now use server-issued, character-bound, single-use deaths. The walking route into 339 is independent of ferry qualification. No active version switch, game launch or player save was used. The continuous route beyond 66346 still has a synthetic contest result.

原版用戶端路線 E25-A（2026-12-09，零輸入實機）：沙斯塔夏導演流程（照 Kawari s1d1_re.lua）全程跑通到通關、退出與返回：錯／對珊瑚、隱藏開關、四個首領的封鎖訊息、鑰匙掉在屍體處、門、麥迪森 50% 放狗，聊天訊息為台服原文（e25-dsasdir2）。E24 以來的「返回卡在讀取畫面」查明與 TerminateDirector／BoundByDuty 無關（dret1/2/3 都回得去），而是測試輔助代答「是」後用戶端視窗沒關；測試輔助改為不開視窗。返回後副本 HUD 殘留，改成返回區域載入後送 TerminateDirector（batch 4 驗證，見 original-client-play.md「E25-A」第 5 節）。野外怪物技能已有 TC 動作詠唱與範圍（e25-mob153）；副本首領因隊友在同步副本仍用 Lv44 數值、13–18 秒就倒而沒放技能，已改為隊友跟隨副本等級同步。這些都是零輸入批次與工程檢查，不是擁有者遊玩；擁有者點擊項目在 work/e25/click-session.md P 節。

原版用戶端路線 E24：沙斯塔夏溶洞（cfc 4）現在由規則端自己模擬（OF_DUTY=1）：副本地圖 1036、100 個以台服 BNpcName 綁定的怪物位置、3 名招募隊友、首領倒下判定、最終首領「海虎牙 鄧恩」倒下後通關給經驗 23500、全滅在入口重來、離開後隊友解散。自檢 60/60 用規則戰鬥打完三個首領；實機只有零輸入記錄（畫面全黑），門、機關、首領技能時間軸、等級同步都還沒有。傷害資料依協調者決定修正：推薦裝改為主屬性優先並填滿每格、武器項用 TC 職業係數、信念 140、坦克 Lv50 斜率 56，沒有加任何倍率；但多數推薦裝只能從副本首領掉落取得，實際遊玩目前拿不到。依使用者 12-08 指示改做通用任務機制：新的資料驅動產生器把 2.0 主線與 Lv1–50 職業任務全部跑過同一組門檻，playable.json 從 32 條擴到 123 條（前端實際會提供 100 條；新任務都沒有在用戶端跑過）；覆蓋表顯示主線 298 條中只有 71 條前端會提供、新角色一條都接不到（開場過場動畫與以太之光登錄還沒做），三城主線分別停在 Lv4–5，主要阻擋是場景對照（224 條只靠順序推定）與物件互動、任務戰鬥、過場動畫三種前端機制。技能鎖過渡規則改用「可達」判斷，清單變長不會鎖住技能。另完成研究（導演流程、0x35 原因、48 場任務戰鬥綁定、Lv52+ 記錄）、規則端的物件互動操作與裝備稽核修正。E24 後段：出手時序修正（命中造成的 HP 延到 Effect 送出後 0.6 s 才送，這個值是 implementation_choice；擊倒在最後一發命中之後；自動攻擊專門分支；詠速實際套用到 GCD 與詠唱；原版路線不套 Roguelike 詠唱被動；隊友詠唱中不插能力技；冷卻與次數對 Action 表比對 0 不符），實機零輸入封包順序閘門通過，HP 條在畫面上何時動仍待擁有者看。副本寶箱：擁有者在 e24-dsas 點寶箱沒反應，原因是用戶端的 op 383 沒有處理，現已接上開箱與規則寶箱；通關 EXP 原本直接以 TC 數值加到專案曲線（一次升 5 級），已改成依 ParamGrow 換算。擁有者接著回報寶箱開了卻沒有物品、副本的人形怪沒穿衣服：寶箱物品現在走背包路徑（單人直接給玩家，不擲骰，改編）；裸體的原因是怪物模型表只涵蓋野外，副本與任務戰鬥的怪物用了沒有裝備的預設人形，表已擴到所有配置（1647 個 base），4 個 TC 本身沒有裝備的人形列為缺口。量表依規格逐職業比對：上限與解鎖 0 不符，補了秘銀暴風、連珠箭、開膛槍、療傷的量表或觸發效果；騎士忠義是原版規則（自動攻擊 +5，只有騎士），劍術士沒有忠義量表；仍有 9 個職業的特殊量表引擎沒有。E24 副本基礎（批次 6–8，螢幕開著，擁有者看了批次 7、8）：退出點與捷徑 EObj 由 LGB 位置生成；進場導演開場（等用戶端回傳才結束；先前 8 s 保底在過場中途結束事件，過場播完畫面停黑，已改）；過場期間規則世界整個暫停（閘門 0 個出手）；BoundByDuty 狀態位元；等級同步（畫面顯示「等級被同步到了18級。」與 18 級圖示，規則端技能與 HP 也照 18，打怪 EXP 不再解除）；戰鬥狀態不再每次換怪就閃爍；「目前狀態無法使用」主因（792 詠唱位元殘留）修正後 THM Lv50 300 s 0 拒絕。仍未解決：擁有者站上退出圈點擊時用戶端什麼都沒送（改成伺服器在 2 m 內播放離開對話，未實機）、副本名稱空白、取得物品 toast、門／鑰匙／珊瑚等機關、首領技能。怪物技能對照表 work/e24/mob-action-join.json（446 個生成怪物中 311 個有證據技能），引擎尚未接上。[E24 紀錄](original-client-play.md#e24-副本戰鬥世界沙斯塔夏傷害資料修正任務研究與規則2026-12-08)

原版用戶端路線 E20：零輸入實機確認雅雅凱「交談」現在會顯示行會接待台詞（巢狀 DefaultTalk，e20-eq1-050.png），換區後衝刺與進食圖示仍在（e20-est-026.png）。同批完成怪物 HP v3、等級差經驗、食物經驗加成與延長、藥水冷卻 ACS 16、狀態移除限制、商店回購、自然回復、脫戰條件、陣亡返回與隊友復活。實機 Lv1 對 Lv1 擊殺時間：THM 13.1–18.4 s、MRD 11.4–13.8 s、ARC 10.1–14.6 s 達標。CNJ 15.1–23.2 s，5 次中 3 次超過 20 s，未達標。站在雅雅凱旁送 65881 接任務場景 0，用戶端顯示其台詞並等待點擊（e20-eq2-040.png）。按鈕類行為仍待擁有者點擊。[E20 紀錄](original-client-play.md#e202026-12-08擁有者第二次點擊回報與-batch-2)

城鎮副本入口新增八人協作演練。在同一套權威程式下，一位玩家與七位 AI 實際踩出雙塔各三人，八人分攤各承受 105。另一隊由兩位獨立玩家與六位 AI 組成，少人進塔與走出分攤圈均觸發失敗傷害，兩隊都完成結算回城。[八人演練與驗證紀錄](party-mechanic-drill.md)

副本櫃檯可展開「查看裝備掉落率」，清單從實際伺服器掉落規則讀取，依目前職業篩選，並顯示台服物品圖示。採石場弓術士看到掠奪耳夾 50%、掠奪短弓 35%、強打筒靴必定取得。原版資料確認的是寶箱品項；上述數字皆屬本作的個人掉落設定。[畫面文字驗證](../evidence/client/dungeon-armor/quarry-rates.json) · [官方寶箱對照](../evidence/jobs/quarry-loot-source.json)

千獄第二隻豹尾花掉落台服三件身體防具「永暗」「劫道棉甲」「苦行者短袍」。新掉落使用原生 Item 3093–3095，對應職業、穿戴等級和外觀均取自安裝檔。採石場另接入耳部的掠奪耳夾、腳部的強打筒靴與助手長靴。四名角色的掉落測試包含穿戴千獄防具，外觀煙測在同一個創角體型上實際渲染三組上衣、腳部和耳部組合。[穿戴實圖](../evidence/client/dungeon-armor/three-chestpieces.png) · [模型掛接](../evidence/client/dungeon-armor/check.json) · [正常副本掉落](../evidence/native-dungeon-weapon-http.json)

弓術士及吟遊詩人的副本掉落已接上台服「夜梟之弓」（千獄）與「掠奪短弓」（採石場沿用銅鈴銅山獎勵）。兩場四人小隊測過掉落、穿戴及外觀收藏。格里達尼亞實機另驗左手持弓、背後箭袋、套用與清除投影。[權威掉落](../evidence/native-dungeon-weapon-http.json) · [模型與投影實測](../evidence/client/dungeon-bows/check.json)

吟遊詩人 Lv35《弓兵的戰歌》已可接任、在接雨草樹林等待、討伐三隻徘徊之魂並回報讓泰爾。權威測試分別驗證職業、等級、等待、擊殺與交付門檻，重登後在風切採石場取得「光陰神的禮讚凱歌」。三隻怪物均使用台服 BNpcName 2051 與各自的原生體型。[任務實錄](../evidence/jobs/bard-35-http.json) · [原始位置與任務技能](../evidence/jobs/bard-35-source.json)

三個起始城的水晶已能選擇其他兩城對應的野外。角色完成主線 65781《挑戰沙斯塔夏之人》後顯示額外目的地，沿用伺服器既有的通行條件。傳送後進入可自由走動的野外，怪潮仍是另一個選項。三座城在解鎖前後共驗 18 個按鈕顯示條件，六個跨區選項都送出正確的野外 ID。這是本作三個起始區之間的移動方式，完整原作水晶交感網仍待製作。

托托・拉克千獄已從正常入口驗過一趟。第三個首領倒下後，台服圖示 120022「完成！」顯示一次；取消退出留在副本，確認後返回烏爾達哈，重新選角仍只獲得一次 4,300 職業經驗。橫幅使用原生關鍵幀，播放速度採本作 30 fps。[通關畫面與退出驗證](../evidence/client/duty-clear/render.json)

弓術士 Lv30 完成《毫無迷惘的眼瞳》與《青葉的思考》後，已可從格里達尼亞行會接《詩與弓交織的旋律》。實測依序拜訪讓泰爾與普庫諾・珀奇、從貨箱取回護身符、重登後出示並交付。交付後可選吟遊詩人，進場能用賢者的敘事謠。[任務原始資料](../evidence/jobs/bard-promotion-source.json) · [權威轉職與重登](../evidence/jobs/bard-promotion-http.json)

三場職業試煉與六場主線遭遇已各由獨立角色接任及進場。黑魔試煉的深空之魂、戰士試煉的瘋狂帝龜與《不戰自勝的熟人》的4號哥布林坦克王均已對上台服怪名及模型。白魔試煉的禍蛛蠍有兩筆同名台服資料，目前只能確認顯示文字。[九場進場紀錄](../evidence/enemies/quest-name-http.json) · [原生職業戰位置與怪名](../evidence/jobs/promotion-trials.json)

已從台服安裝檔核對 21 條戰鬥路線的 88 處出場、召喚和預覽名稱。黑魔轉職的「深空之魂」能追到出場實例 4308050；戰士任務的首領為「瘋狂帝龜」，與隨從「瘋狂恐龜」各有名稱列。主線「不戰自勝的熟人」的敵方首領為「4號哥布林坦克王」。白魔任務的兩個候選列（11、461）都寫「禍蛛蠍」，實際出場使用的列號仍待確認。「永恆黑暗」的原文尾端空格保存在稽核紀錄。[名稱檢查](../evidence/enemies/tc-display-names.json) · [轉職任務配置](../evidence/jobs/promotion-trials.json) · [主線首領來源](../config/story/battles.json)

風切採石場沿用銅鈴銅山的場景。前庭守衛和增援採用台服「伴星蛛蠍」（BNpcName 443），末關首領採用「霸星蛛蠍」（444）。兩者共用模型但分別使用材質 1 與 2，均依托托・拉克千獄的配置交叉核對。這是本作安排的遭遇。三個起始區域的怪潮末波保留強化數值，名牌顯示台服怪名。新增的檢查從戰鬥配置追查一般出場、分階段增援、技能召喚物與野外預覽。[名稱稽核](../evidence/enemies/tc-display-names.json) · [原生配置與材質對照](../tools/engine_route/evidence/enemies/enemy-bindings.json)

風切採石場第二關兩隻伴星蛛蠍現會近戰追擊。隊長專打首領的測試中，兩隻活蠍從相距 7.6 公尺聚至 1.224 公尺，斧術士一次超壓斧命中首領與兩隻增援。隊長自由選敵的另一場則有一隻在坦克接齊前被集火擊倒。此前的 48 場黑魔比較保留為調整前基線；調整後另以同一配對種子重跑三種流派，三場均通關。[增援與仇恨](../evidence/combat/tank-pull-quarry.json) · [自由選敵對照](../evidence/combat/tank-pull-quarry-free-target.json) · [更新後單人驗證](../evidence/combat/build-comparison-pursuit-smoke.md)

正常遊戲的隊長可以在戰術設定複製隊伍碼，隊友從各城鎮的副本櫃檯貼上加入。兩個獨立客戶端驗過戰士與白魔道士同場、輸入錯碼後重試及成功加入。[雙視窗測試](../evidence/client/party-invitation/check.json) · [加入畫面](../evidence/client/party-invitation/guest-counter.png)

斧術士在中央薩納蘭三波怪潮實際帶怪，三次超壓斧依次打中 2、4、6 個目標。另一場由三個獨立帳號完成戰士、白魔道士與黑魔道士的轉職後組隊進入採石場；仇恨按受擊敵人計算，補師能直接治療坦克，三人均取得自己的結算。[怪潮紀錄](../evidence/combat/tank-pull-field.json) · [轉職與組隊結算](../evidence/job-quests-http.json)

黑魔三流派完成 16 個配對種子的風切採石場測試，共 48 場，均擊倒兩名首領並結算。相同裝備、進場等級及走位條件下，火、冰、雷的中位通關時間分別為 38.27、63.42、41.90 秒。這份單人比較留作後續坦補混隊的對照。[測試條件與戰鬥分布](../evidence/combat/build-comparison.md)

升級重抽優先顯示新牌，牌池已全數列出時保留次數。實機按鈕測試找出人物資訊欄曾擋住重抽，已調整輸入與繪製順序；等級 1 與 17 咒術士經由野外首波升級，通過 28 項檢查。[低等級實測](../evidence/client/draft-reroll/level-1.json) · [等級 17 實測](../evidence/client/draft-reroll/level-17.json)

黑魔 AUTO 現在會依首領實際鎖定的隊員、預警形狀與命中時刻選擇昏亂或沉穩詠唱，也會在自己的攻擊詠唱中處理威脅。雙人測試驗過單體魔法擊退的減傷、免擊退，以及未受威脅的隊員保留冷卻。五項法系職能的技能說明已接入局內資料。[條件與實測](auto-combat-v31.md#法系職能與首領預警)

風切採石場兩名黑魔在前庭擊倒敵人、升到局內等級 2，實際抽取並取得台服圖示 2664 的穢濁。職業等級 70 的卡片顯示詠唱 2 秒及等級 80 的特性，等級 86 的卡片顯示瞬發。已學技能顯示當前階級威力，升級卡才顯示下一階變化。魔泉的伺服器冷卻與說明同步採用等級表，等級 83 為 120 秒，84 為 100 秒。火狀態以外使用失敗時不會進入冷卻。[等級 70 實拍](../evidence/client/polyglot/foul-card-70.png) · [等級 86 實拍](../evidence/client/polyglot/foul-card-86.png) · [說明回歸](../tools/engine_route/check_skill_descriptions.gd)

駕駛召喚已接台服原始起手、持續與收手三段局部骨架動作，接著播放坐騎座位的首次入座片段，再進入騎乘姿勢。移動中的獨角獸、靜止呼叫加隆德 GL-IS 均已錄下連續畫面。另一帳號搭乘的是 GL-IS 側車座。稽核列出每款坐騎和座位的 PAP 來源，方便擴充時檢查個別例外。[獨角獸實錄](../evidence/client/travel/mount-transitions/moving-unicorn.webp) · [加隆德實錄](../evidence/client/travel/mount-transitions/garlond-driver.webp) · [骨架與動作來源](../evidence/travel/mount-transitions.json)

野外召喚由即刻切換坐騎改為台服 Action 4 的一秒召喚，同區玩家可見召喚進度。巡航驅逐者實測從第 25 刻開始、第 85 刻完成，角色在過程中移動 1.48 公尺；另一個帳號於完成後登上第一個乘客座位。[實測](../evidence/travel/mount-call-authority.json)

創角的職業圖鑑已採用台服 charamake_classselector.uld 標題圖、導線與職業列表底圖。Godot 核對載入的三張圖，並驗過咒術士可建立、黑魔只能預覽解鎖任務。本作圖鑑保留擴充職業分組與解鎖說明。[職業選擇畫面](../evidence/client/creation/native-class-selector.png) · [素材來源](../evidence/client/creation/class-selector-source.json)

兵裝庫、日誌、坐騎一覽的視窗素材已從台服 armouryboard.uld、journal.uld、mountnotebook.uld 分別核對。三者引用的 WindowA 九片窗框及標題線相同，可共享轉換結果。共用按鈕使用 ButtonA，下拉選單、日誌分組條和捲軸滑塊也已接上原圖。[來源與分片座標](../evidence/client/collection-windows/window-sources.json) · [日誌實拍](../evidence/client/collection-windows/quest-rewards.png)

野外與副本已接入台服焦點目標情報。切換當前目標、取消選取後仍能觀察原敵人的 HP 和讀條。四個獨立帳號進入中央林區怪潮實測，快捷鍵、點擊取回、右鍵選單及擊倒後清除等 25 項通過，原有目標與仇恨欄 29 項回歸通過。[畫面與行為](target-lines.md) · [焦點驗收](../evidence/client/controls/focus-target.json) · [雙目標詠唱實拍](../evidence/client/controls/focus-casting.png)

小隊列表已接入台服原生 ULD 背景、HP／MP 量條與職業圖示。正式 Godot 客戶端從單人狩獵轉入混合小隊，驗證單人預設隱藏、自己置頂，點選隊長後由熱鍵施放療傷。[遊戲實拍](../evidence/client/controls/party-list-mixed.png) · [驗收紀錄](../evidence/client/controls/party-list.json) · [台服行為與素材來源](client-v31.md#小隊列表)

依台服畫面導覽更新城鎮兵裝庫、任務日誌與野外坐騎一覽。Godot 從城鎮整備篩出頭部的草布寬邊帽，展開《迫近之危》看見一份固定與五份候選報酬，在野外打開四種已解鎖坐騎的原圖清單並點選召喚獨角獸。驗收使用隔離角色預置裝備及解鎖任務。[逐項結果](../evidence/client/collection-windows/check.json) · [其他視窗對照](system-reference.md#台服介面與視窗對照)

黑魔道士有靈極心時施放火光，10,000 MP 會剩下 3,400，第二發用盡餘額。實測涵蓋 57 級尚未取得特性、58 級剩一至三階靈極心、100 級兩發火光接耀星，以及火苗大火焰與絕望的消耗差異。[資料與規則](auto-combat-v31.md) · [權威施法紀錄](../evidence/combat/umbral-heart-costs.json)

風切採石場以六位隔離的 86 級黑魔，實測擊殺、升級選卡後的 AUTO。只取得穢濁能打單體，只取得異言能打敵群。兩招皆有時，單體選異言（1,412），兩或三隻聚在一起改用穢濁（952，每個次目標 714）。抽選種子固定，命中及通曉消耗由正式副本伺服器記錄。技能卡同步顯示範圍與次目標威力。[六場副本紀錄](../evidence/combat/polyglot-quarry.json) · [施法規則與台服來源](auto-combat-v31.md)

台服 Item 與 ClassJobCategory 已逐筆核對目前 85 把可裝備主手，含四個職業的起始武器及三個舊存檔名稱。弓術士取得超等的 24 級斧能收藏，裝上 1 級斧後換回幻術士、重讀存檔，再度換職仍能找回各自的主手。舊副本 AI 空手補裝、保留既有異職武器、22 條職業資格及 29 項養成回歸均已通過。四位獨立帳號在野外互相看見了所穿裝備及外觀。[主手資料](../evidence/jobs/weapon-compatibility.json) · [裝備實測](../evidence/job-quest-journeys.json) · [養成回歸](../evidence/run-checks-v31.json) · [隊友裝備實拍](../evidence/client/creation/identities/equipped-field-peers.png)

弓術士在城鎮換上風化牧杖後，副本中仍可移動與跳躍。AUTO 等待，手動強力射擊被伺服器拒絕，MP、施法與冷卻維持原值。回城換回風化短弓後再次進本，實際按技能觸發 Action 97 並開始共用冷卻。隔離測試僅預放第二把武器到背包，兩次換裝都經過正式裝備介面。[實機流程與權威回應](../evidence/client/weapon-requirement/check.json) · [武器適用職業表](../evidence/jobs/weapon-compatibility.json)

黑魔「雷脈游移」修正了先抽雷電、尚無火系攻擊時只能上一次持續傷害的問題。30 級黑魔在風切採石場選卡後開啟 AUTO，會自行用星靈移位取得雲砧。相同 10.25 秒內，修正前雷電只命中前哨，修正後依序命中前哨、東側小蠍與西側小蠍。另兩種流派保持原施放紀錄。單體續雷、未取得雷電及已持有火焰也通過測試。[修正前](../evidence/combat/thunder-rotation-before.json) · [修正後](../evidence/combat/thunder-rotation.json) · [遊戲實拍](../evidence/combat/thunder-rotation.png) · [版本與條件](auto-combat-v31.md)

已用正式創角表單逐組選取 132 個臉型，核對可見髮型與原生縮圖，並試選每張臉清單的最後一款，確認角色模型同步更新。32 組身分合計 1,509 個髮型選項，逐項選單比對通過。[表單驗收](../evidence/client/creation/shape-picker.json) · [開發用資料來源索引](research-sources.md)

台服 32 組創角身分的 1,509 個髮型選項與 132 個臉型選項已完成轉製及四職 GPU 驗收。髮型共對應 858 個身形與模型組合。逐款圖集使用可搭配的原生臉型，保留美容師取得條件。[全表與逐款圖集索引](../evidence/client/creation/all-creation-hairstyles.json) · [原始取得條件](../evidence/client/creation/tc-hairstyle-acquisition.json) · [硌獅男性實拍](../evidence/client/creation/races/24/hairstyles.jpg)

新增族別的五件低階掉落外觀及 30 件持握裝備已跑過 31 組身體與部族的 GPU 穿脫測試。創角近景的髮片已讀取台服正常的 0.75 透明門檻與原生法線，保留玩家調整的髮色。[身形換裝比較](../evidence/client/creation/race-gear/sampled-equipment.jpg) · [髮材質前後](../evidence/client/creation/hair-4-comparison.jpg) · [來源與尚待轉換範圍](client-v31.md#角色外觀持弓與換裝)

創角已開放台服八族、十六部族與男女共 32 組，每組都有原始身高範圍、骨架及合法臉髮配對。權威測試替每組各建一名咒術士、幻術士、斧術士與弓術士。128 名新角色的外觀均在伺服器重開後保存，舊版中原之民存檔與先前的建角重送也通過。硌獅族限定髮型另有錯誤臉型拒絕實測。[可玩組合與重登實測](../evidence/client/creation/identity-authority.json) · [台服部族材質](../evidence/client/creation/tc-clan-materials.json) · [創角資料說明](adventure-progression.md)

創角已由純色背景換成台服 z1c1 的原生以太星空、光帶與光盤。Godot 實際切換全身和臉部視角，驗證左右鍵分別環繞鏡頭與轉動角色，也驗過外觀選單攔截拖曳。七張臉型與四張髮型按鈕的像素和台服原版縮圖一致。[創角實拍](../evidence/client/creation/native-face-selection.png) · [背景及按鈕 GPU 驗收](../evidence/client/creation/aetherial-render.json)

弓術士已驗證從格里達尼亞建角、裝備台服「風化短弓」、向行會報到，到黑衣森林中央林區以「強力射擊」擊殺野怪、結算及重登。鷹眼觸發、直線射擊、猛者強擊與毒咬箭的行動條件有獨立權威測試。權威已逐一接受七種臉型與四種髮型的 28 組搭配。另以臉 7、髮 4 驗證膚色、髮色、瞳色及身高在角色列表、存檔、野外旁觀者和副本隊友快照一致。[弓術士開場實測](../evidence/jobs/archer-opening.json) · [戰鬥回歸](../evidence/combat-checks-v31.json) · [兼修與轉職驗收](../evidence/job-quest-journeys.json)

托托・拉克最終首領已實裝黏網落點與小食腐獸苞。花苞使用台服原模型，無法設為目標，會預告 3 秒後爆炸，玩家可跑出 7.05 公尺範圍避開中毒。四個獨立連線實際完成三場首領與回城結算，Godot 截圖確認花苞外觀與消失時間。[花苞實拍](../evidence/enemy-motion/fleshy-pod-in-game.png) · [權威戰鬥紀錄](../evidence/server-totorak-pod-live.json) · [來源與調整範圍](totorak-reference.md)

創角的 42 項職業圖鑑與三個已開放起始職業已從正式表單驗證。職業列顯示原生圖示、操作職能、武器或轉職變化及任務門檻，支援巴術士的雙轉職方向。各類中尚未可玩的職業保留明確狀態。[圖鑑與三城建角證據](../evidence/client/creation/guide-check.json) · [功能與範圍](adventure-progression.md)

托托・拉克三場首領戰及西薩納蘭怪潮都已實測結算回城／返回野外。畫面依角色交易結果顯示永久經驗、局內成長、掉落與新達到門檻的局內技能。試煉通關與怪潮結算已分別驗過原生技能圖示，摘要關閉後輪詢不重播。[副本實測](../evidence/client/full-run.json) · [怪潮實測](../evidence/client/horde/client-check.json)

Character creation can use 42 original framed class/job icons from TC ClassJob 1–42, including crafting and gathering. Each local icon is the 64×64 HD RGBA texture named by the sheet abbreviation, with its original color and transparency. [Source rows and asset hashes](../evidence/client/creation/job-icons.json) · [All 42 icons](../evidence/client/creation/framed-jobs.png)

托托・拉克尾王的「小食腐獸苞」已套用台服原始模型、材質及尺寸。四人實機已確認花苞會在黏網指定位置出現，在自己的毒液飛散結算時移除。另修正中毒時，空來源欄位造成束縛狀態列每幀報錯。[實際首領戰](../evidence/enemy-motion/fleshy-pod-in-game.png) · [來源及驗證](totorak-enemy-presentation-audit.md#graffiass-fleshy-pod)

The first Toto-Rak study boss now emits the original Acid Mist smoke card and expanding dome. A four-owner run captured both layers while the boss was alive, identified the exact release, and verified that the effect expired. [Actual gameplay capture](../evidence/enemy-motion/acid-mist-in-game.png) · [Native playback and open effects](totorak-enemy-presentation-audit.md#acid-mist-in-the-playable-encounter)

城鎮、野外及副本的空白鍵現在可讓角色徒步跳躍。三處皆以當前地形為落點，實機確認起跳、空中與落地使用台服原生動作。跳躍高度在本作設定為 1.1 公尺。戰鬥實測中，人物在超過 1 公尺高時仍會被腳下範圍攻擊命中，並受束縛。四款坐騎可在鎖飛區普通跳躍。已開放飛行的野外預設在跳躍中再按一次才起飛，玩家可在坐騎選單切換自動起飛。隊友能從同一份伺服器狀態看到駕駛的位置與高度。[三地操作與設定驗收](../evidence/client/movement/jump-check.json) · [地面與空中實拍](../evidence/client/movement/jump-comparison.jpg) · [原生動作來源](../evidence/travel/ground-jump-sources.json) · [戰鬥回歸](../evidence/combat-checks-v31.json)

三座可探索的野外已從正式主線接任、交付驗證飛行解鎖。《超越幻想，究極武器》對應新生 17 區共用的原生風脈組。後續 30 區則各自計算當地任務與野外風脈，152 處野外風脈各有台服 EObj 及 Level 座標。庫爾札斯西部高地完成最後一處風脈後的重啟持久化及其他區域的獨立進度已通過隔離權威測試。後期完整可走地圖、野外風脈互動呈現及支線還需逐區接入。[區域原表轉製](../config/travel/flight.json) · [出生野外實測與隔離風脈測試](../evidence/client/field/flight-progression.json)

台服坐騎索引有 316 筆具名稱、模型與圖示的記錄。巡航驅逐者已成為第 4 款可騎乘的坐騎，使用原生雙座掛點、騎姿、飛行變形、上下車聲及 BGM 812。單機版把取得條件設在《命運的止境》。四款坐騎的實機檢查涵蓋 8 個上下車音效與 9 個座位。潛水已查到任務 68020 的解鎖事件與台服文字，可潛水地形與水下移動仍待整合。[本機索引與任務文字](../evidence/travel/mount-catalog.json) · [野外操作](../evidence/client/field/mount-audio.json) · [座位](../evidence/travel/mount-seat-render.json)

十條主線、轉職與副本路線通過進場、交戰和結算配樂檢查。西薩納蘭野外戰鬥使用 BGM 52，日間行走使用原生區域 4083551 所指定的 BGM 47。共用音訊轉換器核對來源、解碼器、工具及輸出雜湊；相同素材再次執行可重用，輸出損壞可重建。[副本實測](../evidence/client/duty-music.json) · [區域音樂](../data/jobs/area-audio-sources.json) · [快取回歸](../evidence/client/audio-conversion-cache.json)

Black Mage Ley Lines now plays its caster flash and native sound, and leaves the local VFX row 377 crest on the ground. The level-96 normal hotbar render check moved over 7 m away, relocated the crest with Retrace, returned to its new center with Between the Lines, and observed its removal at the original 20-second limit. The field uses three native flat crest layers. The upright rim, projected glow and full native material blending remain open. [Ground measurements and captures](../evidence/client/controls/ley-lines-ground.json) · [Verified release and ground assets](skill-vfx-reference.md#persistent-ley-lines-on-the-ground)

Between the Lines (魔紋步, Action 7419) now checks the Black Mage's distance to their own Ley Lines before moving or charging recast. The level-62 combat check walked beyond 25 m, returned to exactly 25 m and confirmed the teleport. Reuse failed at tick 179 and succeeded at tick 180 (3 seconds). An enemy hit configured with TC status 13 applies Bind until the authority's expiry tick. Walking, Aetherial Manipulation and Between the Lines resume at expiry. Ordinary casting and relocating Ley Lines with Retrace remain available while bound. [TC Black Mage guide](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) · [Combat evidence](../evidence/combat-checks-v31.json)

Effective healing now influences enemy decisions in the shared combat simulation. In a four-player Central Shroud fight, a full-health Cure produced zero threat and restoring 12 HP to a teammate gave the healer 2 threat on each of three enemies. The target HUD followed the change. A separate deterministic check preserved an already committed enemy attack while redirecting its next attack. The 50% conversion rate and division across attack-capable enemies are standalone balance choices. [Four-player gameplay and captures](../evidence/client/healing/cure-enmity.json) · [Combat regression results](../evidence/combat-checks-v31.json)

The three starter streets now lead to their actual native field exit corridors. The GPU client walked each reconstructed gate, returned safely, opened and closed the city's crystal, selected free exploration, and entered the local horde with auto battle disabled. [City-by-city results](../evidence/client/field/city-gates/passages.json) · [In-game views](../evidence/client/field/city-gates/three-starter-cities.jpg) · [Source placement records](../evidence/towns/city-passages.json).

## 2026-12-04 field encounters and target information

A GPU client sent Space through the normal input path in Ul'dah, western Thanalan and Windcut Quarry. The character rose 1.086, 1.099 and 1.049 metres above local ground respectively. All three native jump clips played in each scene. A second press in midair kept the original jump, with a fresh jump available after landing. In manual mode, holding Space including a keyboard repeat made the unicorn jump once and land. Releasing and pressing it again in midair enabled flight only for the character who had unlocked the area. The other character stayed grounded after the arc. The M menu changed the first character's flight control to automatic, and the choice survived leaving and entering the field again. [GPU captures](../evidence/client/movement/jump-comparison.jpg) · [Independent characters, key presses and sampled heights](../evidence/client/movement/jump-check.json)

The Godot client entered and cleared six main-scenario battles, three promotion trials and Windcut Quarry. All 23 music checks passed, including quarry exploration, ordinary enemies, distinct boss themes and victory. Both boss themes survived removal of the recent combat events. [Source assignments and limits](dungeon-audio.md) · [Ten playable routes](../evidence/client/duty-music.json)

The four playable mounts have eight original summon and dismount sounds. The TC sequence for the Cruise Chaser summon starts its two tracks together, applies gains of 1.0 and 0.7, and ends them at 2.227 and 3.960 seconds. Its dismount uses one track at gain 0.8 for 1.393 seconds. The converter retains stereo where present and renders native random-pitch ranges at their neutral setting. All eight produced audible-range samples on the Godot master bus through their field 3D players. [Original tracks, commands and hashes](../evidence/client/field/mount-sound-sources.json) · [In-engine mixing results](../evidence/client/field/mount-sound-playback.json)

The enemy list uses the TC atlas's four personal enmity symbols. Independent tanks changed the same enemy's response from green to yellow, orange and red through actual damage. The game client and the authorities observed 0, 4500, 6900 and 11400 enmity against the other tank's 9000. [Screenshots and numerical snapshots](../evidence/client/controls/enmity-list.json) · [Source and breakpoint provenance](client-v31.md#combat-controls-and-targets)

Walking through the native gate of each starting town enters its field. The city's crystal offers direct travel to its local monster horde. On foot, an enabled AUTO engages an ordinary creature within 2.15 m or a pack within 2.4 m. Switching it off allows passage and manual engagement. The preference is saved per character. Riding does not pull enemies. After settlement a contact re-arms once the player leaves the 3.5 m area. The field uses the same native terrain instance when combat starts and ends. [Town gates](../evidence/client/field/city-gates/passages.json) · [Contact and persistence](../evidence/client/field/contact-http.json)

AUTO sits beside the character parameters. The skill strip uses the original action icons and 81 ULD parts from the installed ActionBar atlas to display actual global and individual cooldowns. The target gauge displays the selected enemy's health and its current action recipient. The enemy list reports each player's personal enmity against each enemy. [TC screen guide](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html) · [Target HUD and party checks](../evidence/client/controls/target-hud.json)

The TC client names two independent indicators, 目標線 (Addon 7575) and 聯繫線 (7576). The official UI guide depicts yellow links between enemies that join the same pull and discusses selection, level difference and party size. The installed target-line and target-line-glow textures are white arrow masks under common/graphics/texture. A red incoming arrow is shown once when a hostile enemy turns to the local character. It fades in 0.65 seconds in this game. The duration and tint are presentation settings. Sustained enmity and a scripted cast targeting another party member appear in the HUD. [Official link illustration](https://na.finalfantasyxiv.com/uiguide/battle/battle-target/target_linkline.html) · [Original targeting artwork](../evidence/client/target-marks-source.json) · [Firsthand account of incoming aggro](https://requnix.com/final-fantasy-xiv-a-realm-reborn-review/) · [Rendered horde](../evidence/client/horde/client-check.json)

The native auto-attack tutorial image, TC display commands, and the official screenshots for enemy links and enemy-list symbols are documented in [台服目標線與聯繫線的來源](target-lines.md).

Selecting a monster in any of the three starter fields opens its name and HP from the encounter definition. The selected member of a fixed three-monster wave links to the other two. A solitary enemy has a cursor and no link. The field links clear on deselection and combat entry. [Pack selection and field captures](field-hordes.md) · [Enemy-list symbol check with four players](../evidence/client/controls/enmity-list.json)

The three starter fields have opt-in three-wave encounters using their local wildlife. The real level-one MRD, THM and CNJ HTTP journeys observed 3, 5 and 7 enemies alive, selected personal abilities, reached run level 8, earned 750 career XP and returned to ordinary hunting. The tests also cover same-field co-op, remote entry rejection, retry safety and resuming the second wave after an authority restart. [Rules and source models](field-hordes.md) · [HTTP results](../evidence/field-hordes-http.json).

The White Mage trial at Quest 66615 now loads a packed Central Shroud forest with twelve native terrain tiles, 123 placed forest objects and the original river wave, whitecap and color parameters. The ground grid follows the submerged stone bed. A live 1440 × 900 solo run captured the creek and both banks while the level-30 conjurer healed for 400 and resumed attacking. [Original and corrected views](../evidence/client/healing/whm-river-comparison.jpg) · [Local source and render evidence](../evidence/client/healing/whm-river-evidence.json).

The six adapted main-scenario fights passed the real HTTP accept, combat, settlement and turn-in checks. The Godot captures use the six TC arena layouts, their source attack clips and individual weather profiles. See [the rendered encounters](../evidence/client/story/battle-scenes.jpg) and [the authority report](../evidence/story/battle-http.json). The three starter fields also show a second local species. Fresh characters defeated the wharf rat, star marmot and ground squirrel, received native inventory materials and returned to the field. [Wildlife loot results](../evidence/client/field/wildlife-drops.json).

## 2026-12-04 playable campaign, field travel and healer decisions

The current TC campaign ends at Quest 70909, patch 7.3. The journal holds three city openings and one shared persistent quest sequence. Source quest contacts, objectives, dialogue, CUTB references and original recommended levels are in `config/story/campaign.json`. Story turn-ins award permanent experience aligned to the levels covered by the condensed sequence. An accepted battle objective requires a new clear. Three careers reached the last TC quest in `evidence/run-checks-v31.json`. Six distinct expansion fights also passed the live service path in `evidence/story/battle-http.json`. A verified source CUTB reference and a playable motion excerpt are tracked separately. The excerpt uses native character motion and adapted framing.

The three starting class promotions use their respective source contacts, battlefields, enemy models and job crystals. The service also persists the qualifications for 22 combat jobs. Production combat is currently available for THM, BLM, CNJ, WHM, MRD and WAR. Item appearance and job eligibility are distinct from collecting a qualification. The playable quest and equipment checks are in `evidence/job-quest-journeys.json` and `evidence/jobs/`.

The field gate opens a bounded original starter district in each region. Wild battles use the authoritative combat rules and settle back into the field. Three mount models use their native ground/flight PAPs, player riding poses and EID seat offsets. Ordinary rides, the one-tier ground bonus, two-seat shared flight and the four-seat wagon were exercised with five independent authenticated characters. The collection unlocks and distances are tuned for this adaptation. See `evidence/client/field/authority.json` and `evidence/travel/mount-seat-render.json`.

Automatic healers forecast current enemy warnings, poison and damaging fields over the next casting opportunity. The decision considers reachable living party members including the caster, mitigation, shields, MP, cast duration and heals already on their way. Confirmed light injuries leave the attack rotation running. Tests cover predicted lethal blows, targets evading a warning, two healers, the two Cure potencies, status damage and target retention. In a solo CNJ promotion fight the service recorded 600 HP, a 400 HP self-heal and a return to Stone, with zero manual heal requests. See `evidence/combat/solo-autocure.json` and `evidence/combat-checks-v31.json`.

The client plays 14 native-motion dialogue excerpts across all 12 chapters. The three opening hand-ins used newly created characters. Later chapter replays used an in-memory journal fixture. All excerpts passed the rendered check at 1440 × 900. Adapted framing and native dialogue are documented in `evidence/client/story/client-render-check.json`. The two ARR duty bosses now each have three locally sourced weapon rewards. In this adaptation each human participant rolls independently at 35% for the equipped job. Six isolated characters received, collected and equipped the matching items through the running service. See `evidence/native-dungeon-weapon-http.json`.

The ability drawer uses locally decoded Triple Triad paper, charcoal and frame art, original skill icons and the journal divider. Its multiplayer flow remains non-blocking. The client shows the manual healing controls on demand while automatic casting is active.

## Active goal

Deliver the complete V3.1 game described in MASTER-SPEC-V3.1.md. Permanent job progression, job-specific Roguelike construction, automated combat strategies, original dungeons and mixed human/AI cooperation are the current product direction. The full goal is active. No product milestone is accepted.

V3.1 changes the earlier V2 direction. Retain the V2 visual quality, local immutable source handling, measurable performance and actual human-play acceptance requirements. Four-job contextual combat and extensive dynamic exploration/social simulation have exited the immediate development priority.

## Retained authoritative engineering state

- Original source and extracted archive library remain on D:/Download/FINAL FANTASY XIV TC. Client version recorded as 2026.11.05.0000.0000.
- Incremental SQLite catalog indexes 58 archives, 1,647,381 resources and 6,017 recovered original paths. Source CRC, archive identity, source DAT offset and materialized SHA-256 are retained.
- All 971,323 BIN entries have bounded header evidence. 95,061 remain unknown and 91,491 are collision-tree candidates requiring structural validation. Counts identify containers and do not establish visual/animation completeness.
- Native original m0001 scorpion was converted and rendered using actual mesh/diffuse TEX. Its extracted MDL matches Lumina's independent SqPack bytes. Advanced shader fidelity and animation binding remain incomplete.
- Native c0101 skeleton and PAP animation were processed by XAT into FBX. Prior logs record 106 bones and 30/31 frames. Current work is binding original skin weights to that evaluated skeleton and verifying real playback.
- Native SCD music converted through Lumina and actual Godot Vorbis mixing produced 8,192 nonzero stereo frames from a 70.16-second stream. Event routing and in-scene playback timing remain incomplete.
- Existing .NET8 Domain console checks report 16 engineering passes for ownership, transactional action reservation, idempotent impacts, snapshots and V2 job interactions. Conflicting V2 gameplay is historical, not V3 completion evidence.
- Actual recorded test computer is i9-13900K / RTX4090 / 32GB RAM. Results on this machine do not prove RTX3060 / 16GB target performance.

## Current work

### Run decisions and starting cities

- The first mid-run boss grants a personal choice. A player can bank a reroll or wager it on surviving the next encounter and avoiding its ground warnings. A mid-route win grants a normal legal ability choice, and a win against the final boss instead awards one quarter of the route's fixed career-clear XP at settlement. Leaving the card alone takes the reroll. The UI uses supplied icons. The player can read which learned attacks a passive affects before drafting it. The real Godot run selected the trial in Toto-Rak, cleared the challenge and selected the reroll in Copperbell. Network, reward and UI probes are recorded separately in evidence/server-intermission-checks-v31.json and evidence/client/intermission/.
- Three-town creation, re-selection and street interactions passed through the Godot client. Each city uses its own geometry, daytime music and three local residents: nine distinct ENpcBase identities and nine distinct mesh assemblies. The client uses native gear variations and dyes, SKLB/PAP idle, race-specific gear deformation, head/hat visibility and model skin/hair/iris inputs. The TC human.cmp has ten shared color pages before the clan/gender palettes. Its rendering parameters are distinct from its character-creation swatches. Source bytes, positions, clothes and the palette regression are retained in evidence/towns/. The nine dialogue captures are in evidence/client/residents/.

- Thaumaturge starts in Ul’dah, Conjurer in Gridania and Marauder in Limsa. Their permanent origin and source-equipped starting weapons passed character creation and reselection. The tank and healer enter actual combat with their role abilities. Conjurer's Stone and Marauder's Tomahawk were both observed in a dungeon. See evidence/client/town-origins.json, conjurer-effects.json and marauder-effects.json.
- Windcut Quarry opens at permanent Lv8 with Lv9 recommended. The rendered run cleared all three starter encounters, settled, and cleared both measured Copperbell rooms with native lighting, floor sampling and the ridgeback accessory. The game remains in development. City fidelity, owned equipment appearance, the scope of the original storyline and balanced repeated runs remain open.
- The subsequent rendered FinalTrial run used both live trial buttons. The early challenge succeeded in Toto-Rak; the quarry final challenge advertised and settled exactly 1,475 permanent XP. The direct HTTP/WS test also restarted the authority mid-challenge and checked duplicate settlement. The current reports are evidence/client/full-run.json and evidence/server-intermission-final-v31.json.

### Earlier integration

- Actual battle now shows charge, release and impact with six existing texture files, independent timing and geometry for fire, ice and thunder, and smoke for poison releases. Blizzard, Fire and instant Thunder appeared in the rendered HTTP client after legitimate acquisition. Spell presentation remains a project composition with an explicit visual travel delay. Combat calculates damage at its authoritative resolve tick.
- Choice cards and the bottom HUD were rebuilt around existing ability icons. Cards show the primary effect, rank or acquisition state, and usable collection actions. The HUD shows health and mana separately, live cast progress, movement percentage, current element and active/passive slots. Burst policy now uses one control, with settlement offered when the run ends.
- Preview and resolved enemy attack events carry the same authoritative footprint. The client separates warnings, attack releases and persistent areas. Acid Mist displays reused smoke; the project's circular and line attacks now map to the proper existing presentation records. Shape/timing continuity is covered by the combat suite. Complete original attack cadence and full VFX reconstruction remain open.
- Gray Ember Waystation is a walkable, authored safe area with three stations, existing animated avatars and reused local props/surface textures. The survey commission sends the player to the practice route, where defeats grant protected per-run loot. The player can return the sample once, equip the reward and carry equipped health into the next run. See adventure-progression.md.
- The official comparison lists Toto-Rak at level 24 with level 27 sync. The accessible level-one practice route and its recommended run levels 1/2/4 are project values. Different regions with their own actual level gates and enemy tables remain to be added.
- Authoritative checks pass 34 combat and 22 run/persistence cases. The actual first integrated street→quest→combat→turn-in→equip→second-run test passed with 1105 equipped HP. The earlier paused integration failure is historical; its report remains available separately.
- Latest actual rendered full-run evidence reports `passed=true`, 46.926 seconds for the timed section, three stages, five first-run decisions, four source enemy release sounds, and successful Fire and instant Thunder impacts sampled from a subsequent legal loadout. The output includes authored town textures/props and captures. The launcher `Play.cmd` passed an isolated service/readiness/client smoke run through its `-Verify` path. This evidence remains below the human play and complete game gates.

### Historical pause and model handoff

The user requested a stopping point and model switch after observing that no skill VFX appears in the game. This observation is correct: source VFX recovery and isolated rendering are not integrated live spell presentation. All active agents were interrupted. Resume only when requested; prioritize a visible source-backed cast/release/impact chain in the actual game. See PAUSE-HANDOFF-2026-12-04.md.

At that pause, the full-client test failed after 25.176s because no original enemy release sound played. The failure is preserved in `full-run-enemy-audio-first-failure.json`. Subsequent actual client checks exercised the frozen manifest and played source release sounds. Dungeon environment quality still requires further work.

### Latest integration evidence (2026-12-04)

- **Spell chain, second pass (2026-12-05).** Scope was cut by the coordinator to drawing, size and hit reaction; the no-release cause table, the move of other rows to the shared path, release-take packing and pooling were handed on (partial cause table in `docs/skill-vfx-reference.md`).
  - Drawn now from source numbers, vertex layout inferred and listed in the reference: Polyline trails and bolts, Line, Laser, Disc, Decal, DecalRing. Static count over the rebuilt library (113 Action rows): 4,302 emitted particles drawn, 283 skipped (zero-life 119, embedded model without a map 99, distortion or secondary map only 62, bind point 2, other 1).
  - Evidence tiers. In the playable client, Fire, Blizzard and Thunder pass every chain assertion with Line and Polyline layers built, no script error and the hit hook counted: rendered in `evidence/client/spell-chain/core3/` (frames and sheets; another Godot overlapped it, so its timings are not judged, and it still drew map-less models) and headless on the final code in `final-headless/`. Disc, Decal and higher-tier actions have rendered frames only from a standalone scene without authority or fight (`shapes-standalone/`); their in-client rendered runs were stopped with the scope cut.
  - Size: no scale or bind-point error found; nothing enlarged. Fire's burst is post-sized by its source emitter scale 0.3 and binds to the recipient's base.
  - Hit reaction: `MonsterHitReaction.gd` layers `cbba_add_dmg_f` over the playing clip when damage is shown. Standalone check on the 16 converted Western Thanalan monsters passes (`hit-reaction/`). No enterable route spawns a model with the clip, so it cannot play in a fight yet; its look is unverified against the original.
  - Known failures and doubts: map-less embedded models switched off after an opaque purple dome in Thunder III, grid pattern on Fire II's decal, dark halo at the caster; `core-perf` not regenerated (about 400 `Reimagined.Runs.Checks` processes were alive, so no frame cost was judged).
- **Spell chain (2026-12-04/05).** A shared Action → TMB → AVFX/SCD library covers all 74 catalog and encounter Action rows (`state/conversion-cache/vfx/actions/`). The playable client presents cast, release, travel, impact, sounds and cleanup from it for the thaumaturge and black mage rows except Foul 7422, Xenoglossy 16507 and Ley Lines 3573, which keep their older typed presenters; other jobs also keep their older presenters unless `--generic-actions` is set. Shown enemy health, the damage number and defeat wait for the source impact frame on the client only.
  - Rendered evidence (RTX 4090, ordinary hotbar clicks in Windcut Quarry): `evidence/client/spell-chain/core/` (default camera) and `core-orbit/` (orbit camera). Fire, Blizzard and Thunder pass all stage assertions in both. Damage number after release: Blizzard 574–584 ms (source 567), Thunder 951–966 ms (967), Fire 956–994 ms (967). Interrupted cast: `core-perf/` passes with a synthetic `cast-cancelled`; that run overlapped another Godot check and its last perf cast found the caster dead.
  - Frame cost in the rendered client: median 3.8–5.0 ms idle and 4.0–5.1 ms while effects play; the release frame peaks at 17–24 ms; script build is 0.9–3.7 ms per stage, 9–11 ms for the first cast effect of a run. Nodes and materials are not pooled.
  - `tools/Check-Client.ps1 -Render -FullRun` (2026-12-05 00:2x): no script errors, 5 original enemy release sounds, spell phases and captures present; the run fails at "Town, quest, loot or equipped health verification failed" (`reachedQuest`, `reachedRoute`, `returnedToRoute` false), which is the town code under rewrite. The earlier "No original enemy release sound played" failure did not reproduce. The previous file is kept as `evidence/client/spell-chain/full-run.before-rerun.json`. `MarauderEffectCheck` and `ConjurerEffectCheck` report false both on the current client and on the pre-change rollback client.
  - Headless kit pass (`evidence/client/spell-chain/kit-summary.json`): 16 further THM/BLM actions produced their stages and timing in the headless client (logic and layer counts, not pixels); 15 produced no release event after the click (cause not determined: unmet prerequisite or rejected command); Despair failed two assertions.
  - Not drawn: trails, lightning strips, lasers, decals, discs. Not present: monster hit reaction, packed release takes for non-thaumaturge actions, original fly text. Effects are small and visually rough at the default camera distance; no visual parity is claimed and no human has judged them. Details: `docs/skill-vfx-reference.md`, `evidence/client/spell-chain/coverage.md`.

- Latest steering requires original skill and enemy presentation research, online verification of unknowns, icon/effect ability choices, reduced-speed casting movement and native job UI. See presentation-requirements.md. Source version differences and unknown timing must remain explicit.
- Actual Godot HTTP client completed all three reconstructed stages, five choices, settlement (+4300 career XP, permanent level9) and a fresh run at run level1. Latest evidence/client/full-run.json reports passed=true,24.441 seconds, now with original animated enemies and source music routing/mixing; corresponding stage/choice/settlement screenshots exist. This is a very short engineering route and does not establish dungeon length, balance, visual fidelity or human acceptance.
- Four enemy variants now use original animated scenes: native idle, death and verified Acid Mist / Silkscreen / Realm Shaker / Sticky Web / tail release clips. Twelve actual render samples and source/scene hashes are in evidence/enemy-motion. No missing weighted bones were found; original material, VFX and timing fidelity remain separate gates.
- Player scene now has thirteen independently selected native clips, including distinct Fire/Blizzard/Thunder releases, 187 bones and seven original parts. Native starter colorset/index textures restore the original tan cloth/brown leather. Actual cast-completed events trigger releases (including instant skills); cancelled casts no longer cause a release animation.
- Original music now loads through NativeMusic.gd with user volume control. Source links prove territory1039 -> BGMSituation1016 -> exploration42/battle16 and InstanceContent1 WinBGM18. Godot decoded three native tracks and verified source-tagged loop boundaries; full client mixed1,227,776 frames and observed battle -> victory -> stop -> next-run battle. Exact original per-boss music overrides remain unverified; current battle routing uses the territory battle cue as an explicit reconstructed policy. See dungeon-audio.md.
- VFX investigation recovered the original nested magic_thm_end timeline/shared cmth_shoot1c release flash. Native curve evaluation passes504 cases against the unchanged pinned upstream evaluator. Supported source particles and point emitters render by native-frame index; whole effect, unknown modes, attachment semantics and AVFX real-time rate remain unaccepted.
- Client now displays original skill icons with effect/rank descriptions and an automatic upgrade drawer. Native black-mage gauges use original ULD hierarchy/rotation/atlas parts, replacing the earlier approximated positions. Fixed-state native-job-gauges.png checks early and late resources separately from actual unlock behavior.
- Current combat verification is34/34 after original resource-capacity corrections and structured VFX event fields. Element tiers follow1/20/35; resources retain V3.1 acquisition gates. Moving hardcasts continue at45% speed. Original source-backed VFX bindings are now cached, but actual emitter/timeline playback remains in progress.
- Current server evidence/server-totorak-variants-movement-v31.json records12/12 real HTTP checks, including original enemy model/material variants, moving casts, three bosses, parts/adds and settlement. It supersedes earlier counts below for current engineering coverage.

- Earlier native player scene contained eleven clips; the thirteen-clip/colorset update above supersedes it. The XAT exporter selected the wrong animation in multi-clip containers; corrected isolated-container exports supersede prior motion evidence. Full native shader/attachment/VFX fidelity remains incomplete.
- Local ContentFinderCondition row 1 identifies Toto-Rak territory 1039; TerritoryType links the original f1r1 scene. SceneBridge parsed 3,324 native instances and eleven shared source groups without read errors. TERA supplies 142 terrain plates; ten boss-near floor plates and fifteen structural models are cached. Spawn floor height is sampled from actual horizontal terrain triangles. Conditional visibility, original lighting/shaders and PCB collision are unverified.
- Runs library has twenty-one real-catalog progression/offer/persistence checks. Combat library has twenty-one headless checks covering acquired-loadout fire/ice/mana, passives, choices, spatial warnings and shared party rules. Runtime supports 55 of 58 catalog abilities; three limit breaks remain undefined and the host filters unsupported draft choices. Entire-catalog and actual client gameplay acceptance remain pending.
- Server tests exercised actual HTTP/WebSocket clients through combat-earned XP, independent choices, boss settlement, restart/resume and the next run. Canonical evidence/server-checks-v31.json records nine passes and zero failures, including manual-action idempotence. A test setup failure during added coverage was fixed and historical evidence retained. This is network engineering evidence, not full client/cooperative acceptance.
- The actual Godot candidate created an isolated character through HTTP, entered a run, loaded original Toto-Rak terrain/structures and native characters/monster, and displayed a live skill offer. evidence/client/integration.json and integration.png were generated by that client. The visible map uses approximate diffuse materials; white structural surfaces, initial underwear, static enemies and missing VFX remain clear quality gaps. Full client-run acceptance is pending.
- Authorized isolated RO login/character/town inspection is recorded in ro-flow-reference.md. The user supplied 灰機 Wiki as an additional game-data reference; see research-sources.md for version/provenance and access limits.
- Browser fallback successfully read Toto-Rak mechanics, including the explicit 6.1 redesign. totorak-reference.md records the source and implementation gap. The initial three-scorpion encounter is an engineering test, not the original dungeon; source-grounded threshold/add/poison/tail mechanics are the next integration task.
- Latest actual client render prefers player-starter.scn: verified level-one wearable appearance and THM Item2055 scepter on the native socket. This replaces underwear presentation without granting artifact inventory or stats. White garment/colorset fidelity remains unresolved; evidence/client/integration.png was regenerated and visually inspected.

- Migrate persistent design, task dependencies and acceptance to V3.1 without deleting prior engineering evidence.
- Audit original THM/BLM actions, traits, role/tactical and limit abilities against local _tc data and official job information. Every source Action requires a disposition and original/new ID relation.
- Implement generic permanent career/job eligibility and run progression, prerequisites, constrained weighted offers, reroll/exclusion/pity, replacement/evolution and idempotent settlement.
- Integrate a candidate client/authority for starting a run, automated job-aware combat, in-run ability choices, boss mechanics and settlement.
- Complete native skeletal animation and original scene/skill presentation.

## Priority integration path

1. Authoritative source skill audit and three distinct BLM build profiles.
2. Career progression and THM-to-BLM job change outside runs.
3. Data-driven run skill families, offers, six active/six passive initial capacity and prerequisites.
4. Automatic fire/ice/mana strategy that adapts to the actual acquired skills, manual tactical interventions and burst policies.
5. Original dungeon and boss encounters, run experience/choice/reward/settlement loop.
6. AI and multiplayer through the same rules, without global level-up pauses.
7. Tank/healer validation, content expansion and actual play/balance/quality review.

## Unproven product requirements

There is no accepted complete V3.1 playable dungeon loop yet. Full skill audit, native animation/VFX/material fidelity, original scene reconstruction, role genericity, multiplayer mixed-party play, lower-target hardware performance and human quality review remain incomplete until actual evidence is recorded.

Update progress from files and runtime results. Do not promote engineering milestones into product acceptance.

### Typed Action presentation and original Fire playback
The normal client now reads event-to-stage bindings from src/Reimagined.Client/ActionPresentation.gd. Six previously bound Action rows (41, 114, 141, 3561, 7422, 16507) share the dispatcher and per-library loader. A release may target the caster, a recipient or an enemy. Damage events are consumed from the simulation, never generated by a rendered frame. Missing legacy particle textures are recorded and skip playback.
The Godot dispatch regression tools/engine_route/check_action_dispatch.gd passed contact, recipient, release and zero-damage suppression. The rendered Fire HUD test passed on RTX 4090: 180 damage, weapon socket, both source audio calls and three captured phases, no generic Fire cue. See evidence/client/fire/play.json and sequence.png. Test audio output uses Godot Dummy; listening and original-footage comparison remain separate checks.

### Local project location
The active project is D:/Download/FINAL FANTASY XIV TC/素材提取/remake. The game launcher, engine tools, development state and technical review attachments are in this directory. The Codex outputs copy predates the migration.
Start-LocalGame.ps1 -Verify built the .NET server locally with zero errors and returned HTTP 200 from /health. Godot reported clientReady and nativeActor. This verifies launch and actor loading.

### Technical review runtime checks
The Fire HUD test now correlates the authority event, first sampled lower-HP snapshot and HUD value, first visible impact cue, and first observed projectile progress at or above 95%. The D-drive GPU run recorded cast completion and 180 damage at tick 493 under the same cast ID. Snapshot tick 495 and the HUD first showed 1620/1800 in the same client sample. The projectile crossed the near-contact threshold 1201 ms later. DamageEnemy writes health before emitting damage, so this release already applies damage on the authority; the HUD follows the snapshot. The 95% threshold is a repeatable visual measurement rather than collision or an original-game offset. Evidence: evidence/client/fire/play.json.
The authored party.eight-drill was verified from the Godot town counter with one human-controlled slot and seven AI. Authority occupancy was 3, 3 and 8. The client completed, settled and opened a distinct run with no carried mechanic marker in its initial snapshot. Evidence: evidence/client/encounter-entry/party.eight-drill. The GPU runner reported four ObjectDB instances at shutdown.

### Field walking and town water follow-up
FieldExploration now interpolates unmounted actor positions between authoritative snapshots and follows the interpolated local position with the camera. Entry and large displacement still snap. TownWater adds animated diffuse glints from the existing two moving wave samples. Limsa and Gridania each bind three water materials and their referenced wave texture files exist. Uldah's current district exports no water bindings.
Source audit found a cropped town render region and narrower playable bounds, a portal transition into a separate field scene, three common ordinary spawn points in FieldTravel.cs and a separate optional horde contact. These are current project boundaries and test placements. The rendered field regression passed field combat / return / source NPC / speed / shared flight / four seats. A same-route frame-time comparison is still needed to quantify render stutter separately from snapshot stepping.

2026-12-04 frame-pacing measurement (rendered client, hidden window, scripted route, RTX 4090, vsync 120 Hz; not human play and not the RTX 3060 target). Evidence: evidence/client/perf/ (run1–run5, load-move, load-move-seeded; rerun with tools/Measure-ClientPerf.ps1 and compare against run5). Town and field held 8.3 ms average with P99 under 9 ms. Toto-Rak averaged 15–17 ms with P99 25–33 ms; about 11 ms of its 13.2 ms uncapped frame is shadows from 12 local lights. Scene entry blocks one frame for 0.9–1.4 s (town), 0.4 s (field) and 4.5–7.1 s (Toto-Rak). Player motion is a sawtooth in field and dungeon because the client chases the latest snapshot, and the dungeon camera moves on about one frame in twelve. In 3 of 4 runs the server stopped answering for 13–14 s and the client then froze for 14–92 s because it creates one threaded request per move command with nothing limiting how many are pending; the server-side trigger is not identified (it did not recur in the one run with workstation GC). Without the client, a copy of the real 573 KB save gave request latency of 38 ms median and 685 ms maximum with 0.3–0.7 s tick stalls at each kill, from whole-save disk I/O under the tick lock. Fixes are in progress; none is verified yet.

2026-12-04 movement-bounds audit (code and caches only): every scene confines the player to a hand-set numeric box of 5–31 m inside a much larger render, and Toto-Rak has no bounds and a flat floor. A read-only probe (work/fullmap_probe/) decoded the installation's PCB collision for Ul'dah 130 and Toto-Rak 1039 completely; floors match the rendered terrain within 0.05 m on 94.8% and 99.7% of samples. work/map_inventory/territories.csv lists 1,063 TerritoryType rows over 550 distinct scenes; its categories are heuristic. No local client data places field monsters per territory. Full-territory restoration is tracked as U01–U04 in tasks.md; nothing there has rendered-client evidence yet.

### 2026-12-05 spell chain follow-up (agent B): hit reaction switched off, release takes exported
- **Hit reaction disabled.** `MonsterHitReaction.HIT_REACTION_ENABLED = false`; `react()` returns `disabled`, counted in `SpellEffects.evidence().hitReactions` as `disabled|<rig>`. `tests/client/MonsterHitReactionCheck.gd` now expects `disabled` and zero bone movement by default (headless run: all 16 models `disabled`, peak 0, `evidence/client/spell-chain/hit-reaction/report-default.json`); `-- --measure` re-enables it for analysis and writes `report.json`. Cause analysis is in `docs/skill-vfx-reference.md` ("Monster hit reaction: why it is off"). Headless engineering evidence only.
- **Release takes.** `tools/engine_route/prepare_release_motions.py` exported the takes named by the release timelines of 50 Action rows of ARC/BRD/MRD/WAR/CNJ/WHM (0 gaps; GLA/PLD have no row in the library and no player scene) into `state/conversion-cache/vfx/release-motions/` (18 body libraries, 272 MB, local only). `NativeActionLibrary.release_clip` + `SpellEffects.release_clip` load them as the `release` library. Standalone check `tests/client/ReleaseMotionCheck.gd`: 50/50 rows resolve and move the skeleton (headless). Not yet seen in a rendered cast.

### 2026-12-05 official TC job guide import and acquisition audit (reference data only)
- Fetched the 22 official job guide pages (`ffxiv.com.tw/.../guide/battle/<slug>/`, sequential, 1.5 s apart) into `work/official_guide/raw/` (local only) and parsed them to `data/jobs/reference/official-guide/<job>.json` plus `index.json` (`tools/job_audit/parse_official_guide.py`). Pages show Lv100 content, Last Update 2026/09/29; Blue Mage's page is prose only (no skill tables).
- `tools/job_audit/audit_official_guide.py` cross-checks them against `data/jobs/generated/**` and writes `data/jobs/reference/official-guide-crosscheck.json` and `acquisition-audit.json`; `tools/job_audit/make_official_guide_doc.py` renders `docs/job-official-guide.md`. Result: every quest-gated action on the pages binds to a real Quest row through `Action.UnlockLink` (no unbound); no level mismatches; 32 implemented abilities (GLA/MRD/ARC/CNJ/THM/PLD/WAR/BRD/WHM/BLM) lack the `requiredQuestId` the sheet implies, and most of those quests are not in `job-quests.json`.
- Engineering data check only. No code, catalog, curated kit or strategy was changed, and nothing was verified in the client.

### 2026-12-05 seamless field 140 client presentation and shared loading cover (client agent)
- **Built:**
  - The w1f1 field is drawn on the combat page from `state.world`:
    - TerritoryStream with plates in cells (the pack was rebuilt with `build_scene.py 140 --skip-convert --plates-in-cells`)
    - w1f1 collision prediction, the orbit camera and territory music
    - idle monsters from `state.world` with converted models and TC names from the authority
    - fights in place, with no page switch
    - a field leave button and exit hints
  - A shared `LoadingCover` covers town, field and bound-duty scene changes and holds input until the collision and the cells near the arrival are ready.
  - The stair-landing error in 130 has two parts. The predictor extrapolated the mover's ledge drop: no longer. The mover drops 1 m in a single tick: this remains, so the rendered 1.0 m maximum is unchanged.
  - Decals take the floor height near the server warning height.
  - Details and every number are in docs/client-v31.md, "Seamless field 140".
- **Rendered:** `evidence/territories/w1f1/field-client-t6` passed every step:
  - gate to 140 behind the cover
  - three companions (MRD/CNJ/ARC)
  - monster drawn, fought and killed in place
  - 120 m walk across the x = 384 and z = 128 cell boundaries
  - leave by the button
  - walk back through ExitRange 2369965

  Its only reported problem is the music range mismatch (client silent at the PopRange, the authority in zone-in range 4083218). t5 stopped on an authority mover dead stop; t2-t4 walk figures are walker artifacts.
- **Engineering:**
  - TerritoryCollisionCheck: 0/15,760 mismatches on w1t1, w1t2 and w1f1 after the vector re-export.
  - MotionSmoothingCheck and MotionIntegrationCheck pass headless after the LocalPredictor and Main changes.
  - The stair simulation is in `work/territory-client/stair-repro/`.
  - Mover dead-stop reproductions are in `work/territory-client/snag-repro/`.
- **Server Release DLL:** rebuilt 2026-12-05 02:16 after the coordinator's 02:05 server change; the field runs before it used the 01:09 build. An earlier rebuild attempt around 01:3x failed on another agent's StoryQuests.cs.
- **Reported to the server owner:**
  - MapRangeBGM cylinder radius differs: client 0.5, authority 1.
  - Player-driven mover dead stops on w1f1 slopes (step-length dependent; reproduced on the 02:16 build with `work/territory-client/snag-repro/snag_probe.py`).
  - An engaged field monster emitted no attack in a 30 s fight (t6).
  - The authority carries about 1.8 m of town move into the first field arrival; cause unconfirmed.
  - There is no client-loading hold.
  - `state.mode` is absent.
- **Town reruns** `evidence/territories/w1t1/town-client-r6` and `-r7` passed: 7/7 exits, stations, music and Toto-Rak behind the cover.
  - 141 now enters the seamless field w1f2.
  - Town load: 3.1 s with no other Godot running, 8.7 s with another agent's client running.
  - Leaving a field mid-load froze one frame for 4.5-9.0 s; fixed with `TerritoryStream.retired`, now 0.25-0.35 s.
- **Open:**
  - cell unloads
  - decal height measured numerically
  - the 141 field itself
  - texture release
  - native field lighting
  - mounts in the field
  - attack clip
- Not a complete field; no human playtest.

## 2026-12-05 Quest kill-target bindings, level-bracket cross-check, BLU spells

- `tools/story/build_enemy_bindings.py` writes `data/story/msq/enemy-bindings.json`: 69 of 549 name-less `ENEMY#` entries bound (63 strict, 6 flagged drift) through spawn-capture instance ids; 480 unresolved (430 need a capture file not held locally). The quest LGB layers do not contain the BNpc (see main-scenario.md section 10). Engineering check only; nothing seen in the client.
- Level brackets: 凶殘裂 30, 暴風碎 35, 九天連箭 68, 聖靈 64 are not generator defects (identical-text branch, below-unlock clipping, no such branch in the TC text, bracket start). No regeneration.
- `tools/job_audit/build_blu_spells.py` writes `data/jobs/reference/blu-spells.json` (124 spells); column meanings of the Aoz sheets are inferred, no schema copy exists.
- Follow-up: fetched 6 Sapphire captures (27 territories have no reference file). Bindings now 109 bound (103 strict, 6 drift), 440 unresolved, with rule a/b candidates (31 single-consistent, 96 ambiguous). See main-scenario.md 10.1.

### 2026-12-05 spell chain follow-up (agent B), closing state
- Monster hit reaction disabled behind `HIT_REACTION_ENABLED` (headless verified); release take pipeline (50 rows) built with headless check; typed-presenter recognition and companion-weakening fixture added to the spell-chain check.
- Not done: rendered orbit for Blizzard III / Thunder III, rendered A/B for generic path, Meteor and tail actions, core-perf. See docs/skill-vfx-reference.md.

## 2026-12-05 WP04 data half: original NPC placement and appearance rows (w1t1, w1t2, w1f1, w1f2)

- New `tools/territory/npcs/` (`build_npcs.py`, `propose_stations.py`, `check_npcs.py`, `schemas_src/`) writes `data/territories/npcs/<bg>.json`, `index.json`, `model-paths.json`, `station-proposals.json`; method, column identification, counts, proposals and gaps in `docs/territory-npcs.md`. Nothing converted; shared store, `src/`, `state/` untouched.
- 2,826 EventNPC placements (1,202 / 653 / 550 / 421; planevent counts equal the ledger 1,202 / 637 / 550 / 401, planmap adds 36), 2,722 distinct ENpcBase. By layer class: festival 762, generic 890, quest 1,041, opening-only 18, test 115. Every base resolves to ENpcBase and ENpcResident; names verbatim (1,464 placements named). Level rows by instance id on 1,418 placements. 2,712 of 2,724 per-territory bases have every body, face, hair, equipment and weapon path found in the game index (11 have no model rows, 1 has ModelChara type 4). Quest join from the issuer side: 18 sheet-side misses added with `viaJoin`, 0 of 208 msq/job-quest pairs missing.
- 1,957 distinct mdl paths would need conversion, 1,538 of them for generic and quest placements only (equipment 1,221, hair 310, weapons 165, face 118, accessories 63, demihuman 27, monster 21, body 19, tail 13). Existence verified against assets.sqlite (1,951 of 1,952) and the installation index2 hash set; sample of 200 200/200.
- Proposals (not applied): quest = 莫莫蒂 (1001353, Level row 3146810, (21.07, 7.45, -78.78)) or the reachable guild counter 帕帕斯; gear = 勞力士 (1004417, (-33.61, 9.11, -84.26)); route = chocobo porter 米米古恩 (1001978, (55.36, 4.12, -143.90)) or the ExitRange 2377075; aetheryte = Aetheryte row 9 at (-144.51, -1.35, -169.66). The invented plaza points hold no gear, quest or route NPC in the original.
- `check_npcs.py` 21 engineering checks pass (yaw equals Level.Yaw on 1,418 rows). Not seen in any client; flood reachability is the existing gate result (1,686 of 2,064 base-layer markers); layer-set and festival conditions are carried raw.


## 2026-12-05 Monster models batch 2 (engineering only)
- Converted/reused monster and demihuman scenes for w1f2, w1f3, f1f1, s1f1, f1f2, f1f3, f1f4, s1f2, s1f3, s1f4 with `territory-monsters/convert_territory.py` (shared index, per-territory `enemies.json`/`report.json`). Demihuman attack/hit/death/move clips found in `bt_swd_sld` resident PAPs; w1f1 giants rebuilt. Fixed material-variant argument, bridge working directory and missing-path handling in `w1f1/convert.py`.
- Known failures: AssetBridge NullReference (m0027b0002), `_EMPTY_SAMPLER_g_SamplerIndex` (m0020, m0153), zero-motion idle only (m0185/m0186/m0201/m9994), partial clips (m0166, m9993, m0111), d1012 missing idle.pap. Stills not rendered (Godot busy); additive-clip blendHint not exposed by XAT (header byte 0x4e vs 0x0e is a consistent empirical marker only). Details in docs/territory-spawns.md. Not seen in any client.


## 2026-12-05 WP02 quest scene-script decoder (engineering only)
- `tools/story/luab_decode.py` (own Lua 5.1 bytecode reader plus static analyser, never executes), `build_quest_scenes.py`, `check_luab_decode.py`. Output `data/story/scenes/<questId>.json` for all 1,035 main-scenario quests (403,725 scene steps), `data/story/scenes/system/` for 38 scripts (opening 4, warp 17, transport 9, system 6, story 1, shared quest.luab), `vocabulary.json`, `index.json`. Details and numbers in [quest-scenes.md](quest-scenes.md).
- Check run over all 6,464 named scripts: 0 parse failures, 10,065,263 of 10,065,263 instructions visited, 1,831,719 decoded calls equal to the CALL/TAILCALL count, 99.72% of call arguments resolved statically, 201,477 of 201,493 text keys resolve to a TC sheet row. Token scan agrees with the ledger (YesNoQuestBattle 273, QUESTBATTLE0 273, ENEMY0 1,254); the real quest script count is 5,416 (the ledger's 5,412 missed rows whose first path candidate is a guess), so all 1,035 chain quests have a script (LucKma101_03279 included).
- Hand comparison of 66130, 66104 and 66131 against their journal text: order and content agree. First 20 Ul'dah quests against `uldah-opening-steps.json`: cutscene counts agree 20 of 20; dialogue counts equal in 12, within 3 in six, two explained (cutscene-internal lines, duty-internal scenes).
- Inverse text check: 35,531 of 218,442 non-journal sheet rows (16.3%) are referenced by no decoded call (cutscene and duty text, e.g. the 41 registration-cutscene rows of 66130). Display speaker names exist on 56 of 44,374 talk steps; the speaker token is on all. 152 scenes keep a residual jmp, 13 a backward conditional, 18 a while-style body (flagged in index.json).
- Known gaps: engine constants (SPEAK_*, ACTION_TIMELINE_*, ARRANGE_TYPE_*, MOVE_*, FADE_*) have names only; the unit of `Wait` is unproven; the scene-to-actor/sequence mapping is server logic and absent; helper closures and the 955 custom-talk scripts are parsed but their hooks are not exported (P04). The scene interpreter, server scene trigger and CUTB playback do not exist yet; nothing was played in the client.
- docs/main-scenario.md and docs/research-sources.md stale statements corrected (scripts are client-side; luac 6,464 of 6,697, cutb 3,724, uld 558, sklb 11,644 named).
- 2026-12-05 follow-up: stills rendered for all ten territories (`evidence/territories/<bg>/monsters/`, contact sheets `sheet-N.png`); eye review found placeholder cube meshes (m0153 green, m0020 black) and camera crops, no broken textures. AssetBridge fixed (empty sampler slots skipped, framework-mapper fallback recorded) and verified on side build `state/side-bridge-build`; binary swap pending because the bake holds the dll. d1012 has no resident combat PAP in any class; idle-only models identified by name (ballista, gate, fungus, snowman). Details in docs/territory-spawns.md.
- 2026-12-05 BG material variants (client adapter):
  - **Changed.** `NativeBgMaterial.gd` now draws the bg.shpk material-key variants and bgprop.shpk from the sidecar data. Rules come from the installed shader bytecode (packages identified in `D:/Download/nj4h96/raw/shpk` by their index2 hash; disassembly in `evidence/territories/bg-variants/shpk/`):
    - `b616dc5a`: one layer by default; lerp by vertex alpha (1df2985c); height blend from the normal-map alpha (941820be).
    - `4f4f0636=bd94649a`: additive vertex paint.
    - `a9a3ee25=72aaa9ae`: alpha test at `29ac0223`.
    - The anti-tiling key `36f72d5f` is identified but not reproduced.
  - **Census** (`tests/client/bg_material_census.py`, instance-surfaces) of old to new fallbacks: f1r1 3,801 → 3, w1f1 15,954 → 35, w1t1 5,487 → 37, w1t2 5,845 → 25. The remainder is water/river (labelled neutral tone), crystal (diffuse) and verticalfog (hidden).
  - **Toto-Rak white floor disc.** It was not a fallback but already-adapted `*_bgs0/_bgs1` plate materials blending toward a white dummy layer 1. The default texture mode never samples layer 1.
  - **Rendered standalone** before/after (`tests/client/BgVariantMaterialCheck.gd`, `evidence/territories/bg-variants/{f1r1,w1f1}/`):
    - f1r1: the white areas are gone.
    - w1f1: everything is textured but much darker. The adapter squared albedo. (Correction, same day: the probe numbers show the engine does decode ALBEDO and encode the lit output, so the square was a double decode; it was removed, see the next entry.)
    - Timing was unchanged within noise, but other Godot instances were running.
  - **Checks.** The headless `apply()` check passed on f1r1/w1f1/w1t1. `TerritoryLodDummyCheck` passed (exit 0).
  - **Not live in the game.** TerritoryStream (Ul'dah, w1f1, f1r1) still has its own old acceptance test until the client agent applies the change written in docs/territory-pipeline.md "BG material variants". The NativeScene path (SafeTown Limsa/Gridania, Quarry, TrialField) uses the new rules but was not rendered.
  - **Pipeline requests:** a material cull flag in the sidecar; an alpha-keeping cache for height-blend normal maps (the current `_n` cache is RGTC_RG).
  - **Not verified:** any comparison with the original game; the game client; distant foliage thinning under the alpha test.

## 2026-12-05 WP02 round 2: speakers, scene hints, custom-talk, opening flow, CUTB survey (engineering only)
- Speaker names: rule R1 (define/handle receiver), R2 (QuestOffer scene -> issuer), R3 (QuestReward scene -> final target) in `build_quest_scenes.py`; 10,149 of 44,374 talk steps (22.9%) now carry a TC display name (62 / 563 / 9,524), 34,225 stay null with the token, 0 ambiguous. No guessing by order.
- `data/story/scenes/scene-hints.json` (1,035 quests): offer only in scene 0 for all 1,035; one reward scene for all 1,035; the full frame (offer 0, accepted 1, one reward) fits 932; 103 accept in another single scene; 953 have IsAcceptEvent (sequence, actor) pairs; 625 have cutscene scenes.
- `data/story/scenes/custom/` (956 scripts, 907 with a CustomTalk row, 149 reachable from territories 130/131/140/141, 205 NPC bindings; 14,898 of 14,969 text keys resolve) via `tools/story/build_custom_talk.py`.
- `docs/opening-flow.md`, `data/story/opening/{uldah,gridania,limsa,character-creation}.json` via `tools/story/build_opening_flow.py`: Opening/OpeningSystemDefine/CharaMakeType decoded, cutscene ids to CUTB paths and sizes, ranges to Level positions, first quest and second quest per start class. Spawn position, the server call of onLogin, CharaMakeClassEquip columns and control-mode result are unknown.
- CUTB survey (`tools/story/survey_cutb.py`, `evidence/story/cutb-survey.json`): 49 distinct CUTB files from the first 60 Ul'dah chain quests (16 quests with cutscenes), 7.46 MB, median 127 KB. Dialogue text keys are plain ASCII inside the files: 45 of 49 contain them (919 keys); 832 of the 1,299 script-unreferenced non-journal rows of those quests occur in a CUTB of the same quest (64%; 36 of 36 for 66130). No parser written.
- Known gaps: 467 script-unreferenced rows not found in the surveyed CUTBs; 123 CUTB keys not in the quest's own sheet (untraced); section bodies (CTTL/TM* tags) undecoded; nothing played in a client.

- 2026-12-05 WP04 conversion half (territory NPC appearances): 432 appearances converted from 447 placements (437 placed), 10 skipped (9 non-human, 1 failed), manifests `data/territories/npcs/<bg>.appearance.json`, 38 standalone stills in `evidence/territories/town-npcs/`, about 4.9 GB. Weapon attachment gap for unsupported families, 68 missing hair extra skeletons, no sit poses. Not verified in the client. Details: docs/territory-npcs.md "Appearance conversion".

## 2026-12-05 client round: field loose ends and no-chore UI

- Done and rendered (scripted input, not human play): music cylinder radius 1; neutral join wording; walk-clip hysteresis (worst 10 starts per monster); fight camera assist (assist and touched cases); field mounts with companions (seeded career); real WASD/right-drag/wheel in town and field; `territory-ready` hook (accepted only on the 03:10 server build; the 02:16 Release DLL lacks the command); GLA selectable at creation; choice drawer (countdown, key override, one resolve, auto-pick toggle); job HUD gauges/effects/weave/combo.
- Shown with FIXED data only: drawer offers, HUD cue fields and the WAR stand-in actor; 141 monsters (authority lists none: no w1f2 spawns). m0153/m0020 placeholder meshes hidden (gap).
- Not done / unverified: real in-run HUD and offers; last build/route preselection rendered; fight-camera yield mid-fight; black silhouette of one w1f2 model; original gauge art (gap recorded); no human playtest. Evidence: `evidence/territories/w1f1/cl-field-6`, `cl-field-gla-1`, `cl-field-141b`, `cl-mount-1`; detail in docs/client-v31.md.


## 2026-12-05 WP02 round 3: cutscene subtitles, global speakers, CUTB sections (engineering only)
- `tools/story/build_cutscenes.py` (post-pass after build_quest_scenes.py): `data/story/cutscenes/<id>.json` for 1,363 cutscenes played by the 1,035 quests and the opening scripts (29,998 ordered lines, 29,989 with TC text, 7 unresolved; 5,606 lines in quest sheets, 24,210 in the `cut_scene` sheets; 1,145 with an SE file). Order is file string order with the CTTL entry index per line; playback order unproven. 1,419 of 1,452 PlayCutScene steps marked with `cutsceneFiles`/`cutsceneLines` (33 unresolved defines remain; 2 ids have no CUTB).
- The 123 untraced CUTB keys of the first-60 survey are keys of neighbouring quests' sheets (118 resolve by key prefix; 7 keys are missing from their own sheet).
- Global token table: 279 of 282 tokens consistent, 3 conflict (RAUBAHN, RYNE, ALMET, left null); tokens with 2+ quests applied as `global-consistent`: talk-step speakers 10,149 -> 30,287 of 44,374 (68.3%). Top 30 unresolved tokens listed in docs/quest-scenes.md. The conflicts show R3 can be wrong for a token, so single-quest R3 names are the weakest data.
- CUTB sections (`tools/story/survey_cutb_sections.py`, `evidence/story/cutb-sections.json`): header, directory, +116 base, size field vs span, TMLB/TMDH/TMAL/TMAC/TMTR/C### chunk tree, 60 tags with fixed sizes. No parser.
- Known gaps: playback order of lines, the speaker of every `cut_scene` line outside the global table, meaning of the 60 record types, the 33 unresolved cutscene defines; nothing played in a client.

- 2026-12-05 BG material colour convention and TerritoryStream routing:
  - **Decision: the adapter no longer squares albedo.**
    - The shared store holds the native texel bytes. The game's shader squares them, which is its decode to linear.
    - The engine probe (`tests/client/BgColourEngineProbe.gd`) shows that this gl_compatibility set-up decodes ALBEDO, lights it and encodes the result: a lit 0.5 reads 0.255 / 0.502 / 0.686 at light 0.25 / 1 / 2. So `colour²` decoded twice.
    - Flat lit quads with real textures under the town and field-140 lights (`BgColourConventionCheck.gd -- probe`) come out at the single-decode value within about 0.04 when plain, and at about half when squared.
    - Paint, the layer lerp and the height blend stay in the shader's encoded space, as in the native shader before its square.
    - Today's dark brick walls in the town were the double decode. No light or exposure change.
  - **TerritoryStream.gd routed** through `NativeBgMaterial.classify/build/fallback`, in material code only.
    - Height-blend normal maps load uncompressed RGBA8 from the PNG under the process-wide cache.
    - Sidecars are dropped after each build; keeping them cost about 50 MB per territory.
    - The legacy `CODE` is removed. CRLF in the `.gd` had silently broken the variant `#define` insertion, so `variant_shader()` now normalises line endings.
    - `BgVariantMaterialCheck.gd` was retired; `BgColourConventionCheck.gd` and `BgColourEngineProbe.gd` were added.
  - **Standalone renders through TerritoryStream itself** (`evidence/territories/bg-variants/colour/`, today / plain / squared sheets per scene, with each scene's client lights mirrored).
    - Fallback instance-surfaces: w1t1 4,761 → 37, w1f1 3,476 → 5, f1r1 847 → 3.
    - Texture memory: w1t1 98.9 → 125.7 MB, w1f1 57.3 → 237.2 MB (6 height maps 83.9 MB), f1r1 42.0 → 44.7 MB.
    - Largest attach over all runs: w1t1 2.3–4.8 → 3.2–7.0 ms, w1f1 4.0–18.2 → 2.5–8.3 ms, f1r1 0.9–3.4 → 5.1–9.6 ms (plus a 60–120 ms first-cell spike in two of four runs).
    - First-draw variant compile: 37–254 ms warm, up to 1.27 s cold, once per process.
    - w1t1 stream flight, three pairs: p95 12.0 / 12.6 → 16.0 / 16.6 ms before-then-after, but 15.5 → 16.0 ms in reverse order, so the regression is not confirmed (other Godot instances varied). No hitches, no problems.
    - The teal patches in the plain w1f1 wide view are terrain-plate vertex paint (bluish vertex RGB) under thinner alpha-tested foliage, not water.
    - The pre-change stream and the final diff are in `colour/legacy/`.
  - **Checks.** `TerritoryLodDummyCheck` and `BgVariantApplyCheck` passed. Other agents' Godot instances ran throughout, so the timings are indicative.
  - **Not verified:**
    - the game client;
    - the NativeScene consumers (SafeTown, Quarry, TrialField), now brighter and not rendered;
    - whether LoadingCover hides the first-draw compile on the dungeon entry;
    - any comparison with the original game.
  - **Next:**
    - pipeline: an alpha-keeping BC3 bake of the height normals (14 fields, 10–179 MB uncompressed each) and a cull flag;
    - client: profile the p95 rise on paint surfaces.

- 2026-12-05 WP04 phase 3 (standing NPCs, tools and data only, nothing seen in the client): weapons: 211 appearances now carry a sheathed weapon (families 201, 301, 901, 1708, 601, 7001, 7201, 5601, 5101, 5301 added; keys for most are inferred, see table in docs/territory-npcs.md), 14 are hidden by atch scale 0, 6 stay unresolved (1703, 5121, 9001, 697). 1001612 fixed (hair `kind`). 9 non-human NPCs converted through the territory-monster tools (chocobo d0001, moogles d1013/d1006, monster m0059), clip names native. 2 NPCs carry a Behavior-named pose clip (s_doze, lie_suffering), 20 chair-marker NPCs stay standing (no clip named). Textures are shared (4.9 GB -> about 2.3 GB, absolute paths, same load steps). 121 stale failed status entries removed. Stills and contact sheets under evidence/territories/town-npcs/ (weapons, nonhuman, poses).

### 2026-12-05 spell chain follow-up 2 (agent B)
- Done: additive probe (all references large, converter mis-decodes, reaction stays off); cause table finished except Xenoglossy (unverified), Umbral Soul, Flare Star, Meteor (named rejections); library rebuilt with GLA/PLD (127 rows) and 64 release rows exported; orbit Blizzard III and Thunder III rendered and read; Fire II decal checked standalone; A/B for ARC, CNJ/WHM, BRD, Ley Lines and Foul run; Bloodletter 110 and Cure II 135 moved to the shared chain.
- Fixed in the check: arrow-node hang, typed-row number rule, quest gates, entry wait, overlap mode.
- Not done: melee A/B, GLA scene, core-perf, motion-fit verdicts (caster too small in sheets), Xenoglossy.

## 2026-12-05 V3.1 server round: job engine, field fixes, MSQ runtime, quest gates, scenes, original stations (engineering only)

Everything below is engineering evidence: in-process checks and HTTP checks on private ports. Nothing was seen in a client, and no human played it.

- **Job engine on the server (A0):** manifest loading, companion level sync and mirror-leader planning, auto-pick on by default with a toggle, Reprisal hook, and the tank stance decision.
- **Field (A1–A3, client findings):**
  - `field-attune` uses the field-world position.
  - Companion hold rule `field-companion-hold-v1`, before → after:
    - target Lv2 星點栗鼠: companions kill it in 0.02 s and the player deals 0 → the player lands the first hit at 1.72 s (259 damage);
    - hearing aggro Lv5 嗜食盲頭蟹 with no player cast: companions kill it in 0.08 s → they open at hold-timeout 9.98 s.
  - Engaged monsters attack: first hit at 3.08 s and 3.47 s (BNpcName 262 and 49).
  - Loading hold until `territory-ready`, or 5 s: a carried move travels 0 m.
  - `state.mode` is set. The event kinds `field-engaged` and `field-joined` are distinct.
  - Mover fallback, round 2: no drop and no climb in fallback pieces, and the walk graph floods with the strict rule. The w1f1 slope point now travels 15 m with 0 stuck ticks; the second point is a real 0.85 m rock.
  - 141 central exits work both ways.
  - Companion `mountId` per rider (rule `companion-mount-v1`), a `mountCall` payload, and a wider mounted formation (4.5 m back, 3.2 m to the side).
  - Music range extent documented as ±1 on all axes.
- **MSQ step runtime (B):** data-driven, with the no-chore rules and the `state.quests` contract (docs/server-v31.md, docs/main-scenario.md 6.6).
  - Ul'dah THM walk: 66130 → 66106 → 66131 → 66207, then blocked at 66086 (QuestBattle 37 has no route).
  - 22 quests are runnable. Blocked: territory not built 948; instanced battle without a route 4; quest-layer spawn not implemented 5; kill target unbound 1; instance not built 1; other 2.
  - Enemy bindings file: 166 quests read, using 103 strict, 6 drift and 20 presumed entries. The labels are in `objective.source`.
- **Quest-gated abilities (C):**
  - 37 gates for the 10 implemented jobs, with the sheet issuer, level and prerequisites.
  - Gates are offered automatically when the level is reached and are completed by one interaction at the original NPC. Practice counts are adapted and labelled.
  - Companions are exempt from quests but not from levels.
  - Existing careers keep their level. Gated skills stay locked until the quest is done: a Lv60+ BLM lacks Blizzard IV, Fire IV, Flare, Freeze, Thunder III, Ley Lines and the ice-shift ability until its quests are done; Foul needs 68128.
  - 32 quest-gated traits are recorded (13 in implemented jobs, none in the current kits).
  - Bracket check: base-class actions resolve the job's copy after promotion and the class's copy before. Example: Lv84 Fast Blade is 150 for GLA and 200 for PLD.
- **Quest scenes:** `tools/story/build_scene_map.py` writes `data/story/msq/scene-map.json`. `state.quests` exposes the accept, step and turn-in scenes with their rule and play mode.
  - First 60 Ul'dah quests: 37 complete (17 with no interaction steps, 3 speaker-join, 4 inferred-name, 13 inferred-order); 22 of them leave no content scene unassigned.
  - All 1,035 quests: 450 complete.
  - The NPC-interaction and scene-result contract is published and not implemented (docs/server-v31.md).
- **Original town stations:**
  - quest 莫莫蒂 1001353 (4 m from the counter side; nearest reachable floor 1.77–1.98 m)
  - guild 帕帕斯 1001310
  - gear 勞力士 1004417
  - route 米米古恩 1001978
  - aetheryte: crystal row 9 (8 m; its own PopRange is 6.6 m from the marker)

  Fast travel uses `town-aethernet` (crystal plus shards 33 and 34). Nearby NPC placements appear in `state.territory.npcs` and `state.world.npcs`. The existing client takes the station positions from the server, so its stations move.
- **Field spawns:** `w1f2` `spawns.json` has 627 ambient placements and 20 BNpcNames, from Sapphire 620aed1 placements with TC names. The other 10 fields already had spawn files. `check_enemy_names.py` passes 1,323 names; non-ambient unnamed groups are now listed rather than failing.
- **Tests (latest runs, scratch build):** Runs 37/0, JobEngine 36/0, JobQuests 23/0, Combat 90/0, Server 67/0 in-process plus 34/0 HTTP (final run after the mover round 2). Python verifiers pass on the scratch DLL: companion_roles (fixed for CompanionPlanner), job_quest, story_battle, field_hordes, tank_pull and eight_party.
- **Geometry:** the failures listed before (walls in f1f1/f1f2/f1f3/f1f4/f1t2/w1e4/w1f4/w1fa, NPC floors in f1t1/w1e6) are unchanged by this round. The s1f5 walk to exit 180 fails with and without the fallback; its pack was rebuilt at 04:11 by another agent. The s1fa pack (rebuilt 04:22 by another agent) produces an empty walk graph because its gate-input lists 0 PopRange starts and 0 exits. The checks now report this as a failure ("walk graph floods from the PopRange starts", 0 nodes) and no longer crash. Its walls are at 290/300. The w1f5 walls are at 299/300, with the same result under `--no-fallback --no-slide`; its pack was rebuilt at 04:57 by another agent, so the mover change did not cause this. The snag-region run passes 20/20.
- **Known open items:**
  - The default Release DLL could not be rebuilt: it is locked by four spell-chain server processes of another agent. A current build (with `territory-ready`, `town-aethernet` and the new state fields) is at `work/server-v31-current/Reimagined.Server.dll` (local only).
  - Quest-layer spawns, quest battles and NPC-interaction scenes are not implemented.
  - The 130 stair landing still drops 1 m in one tick.
  - A journal "go to" was not added.

## Spell chain round 3 (partial)

- SpellChainCheck.gd: typed arrow nodes no longer crash the effect loop (`cue.get("layers")` guard). Headless k10-xg3 (overlapped: timings not judged): Xenoglossy released, number 15 ms after release (expected 66.7 ms); Fire Shift and Amplifier released.
- Melee approach via server move works (GLA, MRD rows released with numbers). WAR/PLD rows hit target-out-of-range-or-sight then actor-downed; not resolved. Flare Star prerequisite plan not rerun. Umbral Soul rerun k10-us3 in progress at hand-back time.
- Standalone rendered motion sheets: evidence/client/spell-chain/release-shots. In-client zoomed A/B for CNJ, Foul, Ley Lines, ARC not done.

## 2026-12-05 client round 3: standing NPCs, talk, quest-scene interpreter

- **Done (rendered, scratch server DLL 03:10, port 17555):** `TerritoryNpcs.gd` streams and draws the manifest NPCs of the territory (manifest clip played, name plates, null names tolerated, missing scenes tolerated); `SceneInterpreter.gd` and `SceneWindow.gd` play quest scene files with the no-chore options; weave and combo cues on separate lines; music extent +-1.
- **Evidence:** `evidence/territories/w1f1/cl-npc-4/` (NPC stills incl. sword, chocobo, moogle, m0059 monster, doze NPC; quest 66130 scenes 0, 1, 2, 4, 5 with offer, reward, subtitles), `evidence/story/scene-interpreter-parse-check.json` (1,035 quests, 711 unknown steps: jmp, script_function, until_jump_back), `evidence/territories/bg-variants/legacy-frames/` (SafeTown, Quarry, TrialField frames, nothing blown out in one frame each).
- **Local hook, not the authority:** the talk ran through `Main.talk_hook`; the server has no talk or scene-result command in this client yet.
- **Regression:** TerritoryTownCheck `cl-town-3` clean (`cl-town-2` had two exit timeouts that did not recur); TerritoryFieldCheck `cl-field-8` clean (`cl-field-7` had one first-W real-input failure that did not recur). TerritoryMusicCheck green earlier. Timings not judged.
- **Known gaps:** Talk/SelectString/JournalAccept ULD not bound (project window style used); lying NPC (w1t2) and close-ups of posed NPCs not captured; pop conditions not interpreted; 1,359 player-state conditions unevaluated; 51 cutscene steps without files; whether the territory-switch frames of the town exits (593 ms and 227 ms) were behind the cover is not recorded; m0027 and m0178 black models are a conversion gap (ORM red channel ~ 0). No human playtest.
- **Next:** server talk and scene-result commands, bind the original Talk windows from their ULD, capture w1t2 NPCs, record cover state in the town check frames.

## 2026-12-05 quest dialogue window ULDs (data and assets only)

- Parsed with the existing AssetBridge/Lumina route and exported `data/ui/uld/{talk,selectstring,journalaccept,journalresult,todolist}.json` (25 unique textures, 279 parts, 125 widget + 364 component nodes; Addon text resolved; nj4h96 std and `_hr1` PNG paths recorded). Tools: `tools/ui/uld_export.py`, `tools/ui/uld_render.py`. Textures in `state/conversion-cache/ui/quest-windows/`. Flat reconstructions and part sheets in `evidence/ui/uld/`. Mapping and gaps in [ui-windows.md](ui-windows.md).
- **Gap:** SelectYesno has no ULD in the installed sqpack or the index (several names tried). Timelines/state alternates are not exported by Lumina. Talk default frame variant and some component roles are inferred, not verified.
- Not shown in the game client; nothing under src/ changed. Next: bind Talk/SelectString/JournalAccept/JournalResult/ToDoList in SceneWindow, locate SelectYesno, decide timeline handling.

## 2026-12-05 client round 4: quest windows with the game's own art

- **Done (rendered, local hook, `evidence/territories/w1f1/cl-npc-7/`):** `UldArt.gd` + `SceneWindow.gd` draw Talk (dialogue), JournalAccept (offer), JournalResult (reward) and SelectString (menu and a substitute yes/no) from `data/ui/uld/*.json` and the quest-windows textures; auto/skip strip kept outside the frames. Details and differences from the flat reconstructions are in `docs/client-v31.md` "Quest windows with the game's own art".
- **Unverified:** Talk frame variant 2:0, arrow part 1:1, timeline states, game font. **Substitute:** yes/no (no SelectYesno ULD locally).
- **Not done:** detail-panel components, scrollbar, close buttons, `_hr1` scale, original-position alignment; no server talk command (still a local hook); no human playtest.

## 2026-12-05 party limit break (server, engineering only)

- Added a shared party limit gauge per combat world (dungeon party and field session), the `limit-break {abilityId, targetId?}` command and the per-career `auto-limit-break {enabled}` setting (default on). Details, numbers and refusals: [server-v31.md, Limit break](server-v31.md#limit-break-2026-12-05-engineering-only).
- Data: Skyshard/Starstorm/Meteor (Actions 203/204/205) cast, range, effect range and potency come verbatim from the generated TC rows (cross-checked against nj4h96 Action/ActionTransient). Gauge size, bars by party size, fill rates and the 0.25 damage scale are project balance rules.
- Tests (scratch builds): Combat.Checks 95/0 (5 new), JobEngine.Checks 36/0, Runs.Checks 37/0, Server.Checks in-process limit-break checks 3/0. HTTP host on port 17451: refusals, toggle, and a Toto-Rak run where the default auto rule fired Starstorm on Graffias and the run settled. Full Server.Checks HTTP suite not rerun in this change.
- Finding: Meteor (3 bars, parties of 5-8) is not reachable in current content; the eight-party drill peaks at 1 bar. Decide whether to change the bars rule or wait for longer content.
- Known gaps: tank, healer and ranged physical limit breaks are not defined; no client gauge HUD or button; nothing rendered or played.

## 2026-12-05 Spell chain remaining rows (k11 runs)
- Released headless: Umbral Soul (check fixed: intermission panel covered the hotbar after a clear, missing-target access, typed-node property access), WAR 42, PLD 29, GLA 21 (impact expectation was wrong, hit timeline empty) and GLA 7381 (hit stage accepted). Not released: Flare Star (companions kill all entry enemies before 6 soul; ridgeback is a later wave) and Sheltron (oath only fills under enmity). Details and evidence in docs/skill-vfx-reference.md "Spell chain follow-up 4".
- Motion sheets read for 11 rows; flags: MRD 31/37 sheets byte-identical, PLD 29 sword floats off the hand in one pose, WAR 51 axe absent in one pose. Foul and Ley Lines A/B rendered: neither moved (Foul generic worse; Ley Lines generic richer but persistence/Retrace/expiry not captured).
- Client finding for the client owner: after a run clear the IntermissionPanel overlaps the hotbar and takes its clicks.
- Check changes only: tests/client/SpellChainCheck.gd, check_spell_chain.py (`--pre-wait`, `--no-target-check`, trace lines). All headless or rendered check output, not human play; timings overlapped and not judged.
## 2026-12-05 Client follows server town/field state (cl-5)
- Done and checked in rendered runs (not human play): town stations/aethernet/posed NPCs (cl-town-6, 0 problems), Talk window + player-name token + GLA creation frame (cl-npc-8), field 141 engage with event order (cl-field141-1), IntermissionPanel click-through (engineering check). Detail in docs/client-v31.md "Client follows the server's town and field state".
- Check changes: TerritoryTownCheck walks to 60% of station range; TerritoryFieldCheck fights in 141 and records `eventOrder`.
- Open: uncovered long frames after town switch, 141 fight frame, w1f1 standing field NPC, companion mount rendering, hotbar click in a real dungeon clear, server `npc-interact` (unimplemented).
## 2026-12-05 Territory lighting from the game's LayLight data (WP06, partial)
- Done, rendered standalone checks (not the game client under play, not human play): `tools/territory/export_lights.py` writes `state/conversion-cache/territories/<bg>/lighting/lights.json` for w1t1, w1t2, w1f1, f1r1 (lights, EnvSet volumes, AMB probes, ENVB keyframes; no change to build_scene.py or SceneBridge). `src/Reimagined.Client/TerritoryLights.gd` draws the interior lights of Ul'dah 130/131 through a pool of 8 omni + 8 spot lights (limits measured with `tests/client/LightLimitProbe.gd`: 8+8 per object, 32 per frame); hook = one line in `TerritoryTown._territory`, `TerritoryStream.gd` untouched; sun energy of the town from the ENVB noon record = one line in Main.gd. Colour probe: Godot decodes `light_color` bytes once, so bytes are passed as Color8.
- Evidence (`evidence/territories/lighting/`): Quicksand counter 0.161 → 0.303 and seating 0.173 → 0.311 mean luma with 15 lights in range, all drawn; plaza unchanged (0 lights; 0.312 → 0.321 with the data sun energy, no clipping); w1t2 interior1 0.215 → 0.384; w1f1 gate and f1r1 unchanged. Frame time +0.9 ms in the Quicksand (single samples).
- Known failures/gaps: the original curve and radius are not in the data, and two of three readings (Godot inverse-power decay, fitted normalised curve) leave the room as dark as before; the shipped `window` reading is a candidate chosen because the interior ambient in the data is about zero. Ambient from AMB SH not applied (normalisation unverified); ENVB kinds 1, 2, 8, 11, 12 undecoded; outdoor lamps are off by rule, not by data; no shadows from local lights; w1f1 and dungeons not wired; the dungeon path may point its spot lights upward (+Z beam axis not turned). Client camera of posed-doze-side-a not reproduced exactly. Detail in docs/territory-pipeline.md "Lighting".
- Next: decide the light reading against the original look (human comparison), wire w1f1 and the other territories through the bound-stream path in Main.gd, decode ENVB kinds 9/10 exposure, time-of-day and weather driver on the sidecar keyframes.
## 2026-12-05 Data-driven territory serving and travel (server, engineering only)
- Every baked town, field and indoor pack is served from `data/territories/served-index.json` (new `tools/server/build_served_index.py`): 34 packs (8 towns, 8 indoor, 18 fields incl. r2f1/a2f1 baked by another agent meanwhile). Collision loads lazily (424 ms / 65 MB at startup vs 1,691 ms / 2,075 MB eager). Geometry-gate failures (`data/territories/geometry-gate.json`, new `tools/server/run_geometry_gate.py`) are listed as `defects`, not held back. Per-pack table, travel contract and numbers: [server-v31.md, Data-driven territories and travel](server-v31.md#data-driven-territories-and-travel-2026-12-05-engineering-only).
- New commands `teleport`, `warp`, `territory-go` (`src/Reimagined.Server/TerritoryTravel.cs`, `data/territories/travel-index.json` from new `tools/server/build_travel_index.py`; fares via new `src/Reimagined.Runs/TravelFares.cs`). Teleport fee is a labelled project rule (no sheet source). 66064 grants the Ul'dah airship flights (quest text evidence); 69414 grants the teleport to 156.
- Settle after stopping mid-descent in `TownPresence.Tick` and the mounted field path.
- Tests (scratch builds, port 17453): full Server.Checks 81 passed / 0 failed (evidence/server-checks-v31-territories-20261205.json; previous recorded run evidence/server-checks-v31.json 67/0 predates limit break). New: 9 TerritoryChecks + measurements, HTTP `travel_commands_through_the_host_reply_refuse_and_replay`; `town_move_refused_where_no_town_territory_is_baked` became `town_presence_serves_the_gridania_birth_town_from_data` (behaviour change by design). Town 16, Field 26, Story 8 all pass. tools/job_audit/check_enemy_names.py: 1632 names, 0 issues.
- Found: the host start is not lazy yet: StoryQuestHost.cs line 36 (`fields.Territories[...]`) loads 9 fields and 9 collisions (story host 2.5 s); one-line fix `fields.Places(territory, bnpcNameId)` requested from the story runtime owner. Travel retries replay their receipt; arrival refused after payment is refunded.
- Territory demand (tools/story/build_territory_demand.py now reads the served index): Ul'dah THM 206 runnable by the tool's mirror (was 21); next ranks r1fa (a `*fa` solo duty, not served by rule), w1d5, d2f1, d2f3, r2e3, d2t1. Server chain walk unchanged: 4 quests, blocked at 66086 (QuestBattle 37 has no route). Coverage runnable-if-prerequisites 22 → 207.
- Known gaps: entry warps into 210/212 have no placed source (`territory-go` workaround); NPC placement files and appearance manifests exist only for w1t1/w1t2/w1f1/w1f2; r2f1/a2f1 have no gate input and no spawns; the on-foot field path does not use the new settle; no rendered client or human play of any of this.
- Next: NPC placements + appearance manifests in chain order (w1e4, s1t1, s1t2, f1t1, f1t2, s1f4, f1f1, w1e6, w1f3, w1f4, ...); QuestBattle 37 route; client use of `travel`/`kind`/`defects`.
## 2026-12-05 MSQ by NPC talk, quest-layer enemies, demand, stair, limit break (server, engineering only)
- Implemented the published contract in docs/server-v31.md: `npc-interact` / `scene-result` / `cancel-interaction` / `story-goto` (new `src/Reimagined.Server/NpcInteraction.cs`; StoryProgress Interactive/Pending/Resolved in `src/Reimagined.Runs/StoryQuests.cs`), npc-pop-v1 (opening-only placements are now listed with `visible`/`pop`), quest-spawn-v1 (new `src/Reimagined.Server/FieldWorld.QuestSpawns.cs`). Once a character has talked, ENpc parts complete only through scene-result; EObj/aetheryte/area still complete on arrival. A receipt descriptor property collision (`kind`/`Kind`) was fixed in the story receipt.
- Quest-layer enemies for 65843, 66039, 69389, 66882, 66888 spawn on their step and count kills. 67168/69599 are entries to 351 (l1e1), not battles, and are now arrival steps.
- Quest battles (66086/QB37, 65856/QB18, 66196 QB44): local reference data is incomplete; `data/story/msq/quest-battles.json`, `tools/story/build_quest_battles.py`, questions per battle and the blocked-step presentation in docs/main-scenario.md §11. QB37 is not implemented.
- `data/story/msq/territory-demand.json` regenerated. Next ranks: r1fa, w1d5, d2f1, d2f3, r2e3, d2t1, d2f2, d2e3, a2f2, s1f6.
- Stair: CharacterMover descent slope/settle. The 130 landing per-tick drop is now 0.150 m (was 1.001 m); `evidence/territories/w1t1/stair-descent.json`. The combat re-grounding path is not yet continuous.
- Limit break: `limit-break` and `auto-limit-break` commands with Meteor (rows 203/204/205). Gauge bars by party size are 1/2/3. With 4 members (2 bars) Meteor cannot be reached.
- Coverage: runnable-if-prerequisites 250, chain in order 4 (66130, 66106, 66131, 66207), blocked at 66086. Interaction walk completes those 4 by talking.
- Tests (scratch builds, port 17449): Server 48/0, Runs 37/0, Combat 95/0, JobQuests 23/0, JobEngine 36/0 → evidence/server-checks-v31.json. Release DLL rebuilt at its default output (src/Reimagined.Server/bin/Release/net8.0).
- Not verified: client use of npc-interact/scene-result/pop/quest spawns; rendered or human play; QB37 and the other battles; any quest past 66086.
- Next: answer the §11.2 questions and route QB37; NPC manifests in the listed pack order; client port of the stair settle.
## 2026-12-05 Client talk/journal/travel against the real server (cl-6; rendered scripted runs, not human play)
- Client now uses `npc-interact` / `scene-result` / `cancel-interaction` / `story-goto` / `teleport` / `warp` / `territory-go` / `limit-break` / `auto-limit-break`; the local quest-scene fallback is removed (only the parse-check hook stays). New: `QuestGuide.gd` (tracker, journal, 前往 world marker + distance, travel offers with fee, blocked reason verbatim), `LimitBreakHud.gd`, `NamePlate.gd` (screen-constant size, distance fade), generic town/field creation for any served pack (NPCs without an appearance manifest = plate only, counted in `npcs.evidence()`), field lights attach. Runner `tools/perf/Run-ClientCheck.ps1` (isolated server on a private port, seeded copy of a state dir, never the live save). Driver `tests/client/StoryE2ECheck.gd` (modes: default story chain, `--mode=packs`).
- End-to-end (evidence/story/e2e-0 and e2e-1; character select -> Ul'dah spawn): 66130 accept and turn-in, 66106 (aetheryte attune, 雅雅凱 in 130, 塞塞羅加 in 131 via exit hop, Momodi), 66131, 66207 (three guard deliveries), then the journal/G show the server's blocked reason for 66086 (QuestBattle 37). All talks used real click and Space input. 0 problems; 1 driver gap fixed (guide key lacked the target, three same-text deliver objectives).
- Travel: T menu rendered (teleport row with fee 218 gil from 141), real teleport arrival; `territory-go` into never-opened s1t1 (128), f1t1 (132), s1f1 (134), w1f3 (145) -> evidence/territories/<bg>/cl-pack-entry-1.
- Problems found: (1) s1t1 stream logs 95x `MAX_MESH_SURFACES` at TerritoryStream.gd:264 (a model with >256 surfaces; not edited per rules); (2) w1f3 arrival frame is under the terrain (camera sees the underside, party below the ground; cells not loaded or spawn below ground; y is constant so the fall check did not trigger); (3) s1t1 and f1t1 arrival rooms are very dark; town side panel still shows 烏爾達哈 in Limsa/Gridania; (4) the blocked-reason text is shown twice in the field tracker after a G press; the legacy "請選擇" bar overlaps the hotbar while a select window is open; journal header bar overlaps text when blocked; (5) s1t1 16 and f1t1 17 NPCs are plate-only (no appearance manifest), s1f1 3.
- Not verified: task 5 (kill objective in 141: no seeded career built), limit break fire/L key with a full gauge (gauge 0/2 and the auto toggle render in the field), warp NPC (airship/ferry) menu, field lights frame (w1f1), plate size on monsters, three-pack music correctness (cues bgm.25 / bgm.6 / bgm.28 / bgm.48 recorded, not compared to the original), timings (not judged).

## 2026-12-05 Monster hit reaction decode and re-enable
- Pack parser (read-only copy in `work/spell_chain/pack_copy/`) shows `cbba_add_dmg_f` has blendHint 1 and delta tracks ending on identity; our converted clip's `rest^-1*q` equals the raw delta (same per-frame angles), so no export change. The earlier "mis-decode" diagnosis is refuted; amplitude is intrinsic (peak 85 to 121 degrees on single bones). Hypothesis table in docs/skill-vfx-reference.md "Hit reaction decode".
- `MonsterHitReaction.gd`: weight 0.15, per-bone cap 12, chain cap 25, translation dropped, restart-with-blend. `HIT_REACTION_ENABLED = true`. `MonsterHitReactionCheck.gd` rewritten (virtual time, all 148 converted enemy scenes, 130 carry the clip): global posed difference max 24.9 degrees for single, 6 rapid hits, two casters, and during the move clip (was 117 before the caps). Evidence `evidence/client/spell-chain/hit-reaction/report-v2.json`, `contact-sheet-v2.jpg`.
- Not verified: amplitude against the original game, human play, in-fight view through the spell chain (the encounter calls `HitReaction.react` unchanged in SpellEffects.gd line 718, not touched). 18 scenes lack the clip and get no reaction. Not touched: pack, Main.gd, SpellEffects.gd, careers.json; no commits.

## 2026-12-05 Day/night cycle and street lamps (WP06)
- Data: no lamp switch found. LayLight records have no time/condition field and every lamp layer is unconditional; the lamp SGB (854 bytes; control `door4.sgb` has extra instance types and sound records) holds one BgPart and one light; the lamp material has a static emissive constant (4, 1.78, 0.39); ENVB kind names from Physis (0 GlobalLighting, 1 FakeSpecular, 2 Cloud, 8 Wetness, 9 ToneMapping, 11 Effect, 12 Starfield, 13 VerticalFog), none a lamp or light switch. `ambient_attenuation` (2.0 at 20:00-03:00, 0 from 05:57) is a named candidate only; the Quicksand ENVB carries the same series. Result: always-on exterior lights (data-neutral).
- Added: `src/Reimagined.Client/WorldClock.gd`, `tools/territory/export_daynight.py`, `config/towns/daynight.json`, `tests/client/{DayNightCheck,WorldClockCheck,WorldClockTownWiring}.gd`, `tests/client/make_daynight_sheet.py`. `TerritoryLights.gd`: exterior lights drawn by default when the focus is outdoors, interior lights only with a shared volume. Main.gd: two one-line hooks (town block, bound field "world" path). docs/territory-pipeline.md "Time of day", research-sources.md (Eorzea time rate, ENVB kinds), gap-ledger WP06.
- Checks: WorldClockCheck passes headless (noon keys, wrap, restore); WorldClockTownWiring passes with a real TerritoryTown; rendered sheets for w1t1 aetheryte hall / open plaza / lamp street / Quicksand and w1f1 gate at 06, 12, 18, 00 under `evidence/territories/lighting/daynight/`. Quicksand noon luma 0.303 unchanged. Street lights in range 13 (plaza and street views), all drawn within 8 omni + 8 spot.
- Not done / known: no human play; w1t2 not rendered; sun/moon direction fixed, no stars/moon/cloud textures, lamp glass not emissive (TerritoryStream strips emissive), lights pass through walls, 06:00 and 18:00 are the data's swap keys (darker than midnight), candidates: linear interpolation, AMB ratio ambient, sky darkening. Next: decode bg.shpk for a time global, emissive for the lamp material, a sun/moon path, weather table (WeatherRate).

## 2026-12-05 CUTB timeline parser (WP02/WP08 data, engineering evidence only)
- New `tools/story/cutb_parse.py` (stdlib; run after `build_cutscenes.py`). It writes `data/story/cutscenes/<id>.timeline.json` for all 1,363 cutscenes (local, git-ignored) and patches `<id>.json` lines with `playOrder`/`playFrame`/`playSeconds`/`playPath`/`cutbSpeaker`. Evidence is in `evidence/story/cutb-timeline.json`; the record table and confidence labels are in docs/quest-scenes.md "CUTB timeline". CUTB copies are in `work/cutb/` (607 MB, local); the pack was only read.
- Format findings:
  - Section start = offset relative to the directory entry's offset field (verified 17,140/17,140; the round 3 "+116" rule is wrong in general).
  - CTTL is a TMB timeline with the same TMAC→TMTR→C### linkage as the action TMB.
  - CTCB is the play graph: start, end, timeline and join nodes, condition tokens and parallel successors.
  - CTAL is the actor table, with kind 4 = ENpc id, kind 2 = player stand-in and (1, 0) = camera.
  - The frame rate is 30 fps: a pap duration join of 38/40 clips, and C010 duration equals its frame range in 28,358/28,358 records with time control off.
- Results:
  - Line order on the default branch is monotone in sheet rows for 1,215/1,289 comparable cutscenes, against 260 for byte order. 18,245 export lines moved.
  - Lines with a speaker went from 17,630 to 28,004/29,998 (+10,374 from the owning actor). Agreement with existing token speakers is 17,228/17,385; 157 disagreements are kept and recorded.
  - Records by confidence: verified 17.2%, consistent 36.7%, guess 32.2%, undecoded 14.0% of 712,266.
- Also fixed the `section` index in `build_cutscenes.py`, which used the wrong offset rule, and reran it (idempotent).
- Validated on 188 (manwil00110: lines `_30…_65` in key order; Momodi, the shabby man and the bill collector by ENpc), 154, 2482, 2653 (6-way choice branch) and 3692.
- Not done:
  - Camera position, target and FOV (TMFC values).
  - The condition-variable meaning.
  - C064/C016/C019/C039/C071/C114 semantics (guesses).
  - 70 rare tags.
  - 514 answer keys with no referencing record.
  - Any client cutscene player, rendered check or human playtest. Nothing here proves playback looks right.
- Next: TMFC curve decode for camera keys (C004 → curve id), a client cutscene player that consumes the timeline JSON (subtitles plus actor placement first), and a branch-variable table.
## 2026-12-05 Adapted quest battles (改編, qb-adapt-v1), chain rewalk, stair vectors (server, engineering only)
- Coordinator decision (2026-12-05): play QuestBattle 37/18/44 as labelled adaptations from local data only. The wiki lookup answered nothing; this is recorded in docs/main-scenario.md §11.2, and §11.4 has the table.
- **Data:** `data/story/msq/quest-battle-adaptations.json`, from the new `tools/story/build_quest_battle_adaptations.py`.
- **Code (new files):**
  - `src/Reimagined.Runs/StoryBattles.cs`: battle step type, `StoryBattleWon`.
  - `src/Reimagined.Server/FieldWorld.QuestBattle.cs`: private session on the host bg, waves, ally, win/KO, no save.
  - `src/Reimagined.Server/StoryQuestHost.Battles.cs`: launch/return, `quest-battle-start` and `quest-battle-leave`.
- **Code (edits):**
  - StoryQuests.cs: compile, plan and scene-result.
  - FieldWorld.cs; NpcInteraction.cs (`result.battle`).
  - AuthorityHost.cs: stale run dropped.
  - TerritoryTravel.cs: no travel in a duty.
  - CombatWorld.Territory.cs: `DownActorForCheck`, used only by checks.
  - Companion name pool repeats with a number instead of throwing.
- **Contract:** docs/server-v31.md "Quest battles (qb-adapt-v1)". The client port items are in docs/client-v31.md "Server rules the client must port".
- **Names:** tools/job_audit/check_enemy_names.py now checks the battle file: 1813 names, 0 issues.
- **Tests (scratch builds, port 17449, story-only in-process):**
  - First run: 9 passed, 4 failed.
  - The chain walk won QB37 in 15.9 s and completed 66086. Its failure was a check assertion broken by the bounded recent log; the assertion is fixed.
  - The talker check tried the battle with a "no" answer. The check now stops at the launch.
  - The QB37 duty check hit the companion name pool limit. The pool and the owner are fixed.
  - The QB18/44 start check failed returning to (0,0,0). Return now catches the error, and the check uses the real launch point.
  - The rerun was stopped on the coordinator's request, so these fixes are untested. Evidence: evidence/server/msq-step-runtime.json (first run).
- **Coverage (first run):**
  - Runnable if prerequisites were met: 252.
  - Instanced battle with no route: 16.
  - Duties not represented (QuestBattle param, no battle ToDo): 65872 and 9 later quests.
- **Chain walk:** 5 in order (66130, 66106, 66131, 66207, 66086). It stopped at the old 12-min wall-clock cap before 65839 預約的禮品, so this is not a game blocker. The cap is now 40 min, untested.
- **Stair:** client vectors re-exported with `grounded` and the descent settings to work/territory-client/{w1t1,w1t2,w1f1}-vectors.json. Moves changed against the previous export: 25/27/20 of 3000. TerritoryCollisionCheck.gd was not rerun.
- **Not done:**
  - Default Release DLL not rebuilt this round: another agent's server runs from it (PID 77776).
  - Full suites not rerun.
  - No client, rendered or human play.

## 2026-12-05 ULD timelines and third LGB layout (engineering checks only, no client run)

- tools/ui/uld_timeline.py parses raw ULDs (timelines, key groups, labels, flags). Verified against Lumina JSON (0 geometry/flag/timelineId differences). Exports data/ui/uld/{talk,selectstring,journalaccept,journalresult,todolist}.timeline.json and merges default visibility/anchors into the layout JSON. Anchors are the flag high nibble (moderate confidence); uld_render.py renders the default state (evidence/ui/uld/*.png re-rendered).
- Settled in docs/ui-windows.md: Talk default frame (label 101 = part 2:0) and the label-to-node map, part 1:1 is the next-page arrow with a bob loop, WindowA_Button/ButtonA states (tint and offset only). Still unknown: the three 9 px Talk labels, JournalResult component 1002, which event selects each Talk label. Nothing verified in a running client.
- SelectYesno: name hash c071e1db is absent from sqpack and pack. Structural candidate pack member 921bfd49_3_000068086a80 (400x256, two ButtonA 是/否) adopted as `parsed-candidate` (tools/ui/uld_unnamed.py, data/ui/uld/selectyesno.json); hash unconfirmed.
- SceneBridge reads the third LGB layer layout (tools/scene_bridge/Program.cs `ParseOldLayers`); 7 non-empty files of the 20 in _failed.txt now parse (f1d1, 140, 141, w1ti, s1ti, s1f5, l1f1), the other 13 are empty 72-byte groups. Byte-identical output on four already-parsing files. The bake binary was not replaced (new build in work/scene_bridge_variant/out). Territories not rebuilt; a rebuild would add 12 benchmark BNPC and 3 markers to 141, nothing to 140, and no range changes. f1d1 holds 170 BattleNPC (NameId 0) contrary to docs/territory-spawns.md; recorded, not adopted. Details and the 20-file table in docs/territory-pipeline.md.
- Next: switch the bake binary and bump ToolVersion after the running bake ends; confirm the SelectYesno hash; play Talk/button timelines in the client.

- 2026-12-05 all-quests export: 5,262 quest records, quests-index.json, 40 job chains (docs/job-quests.md), non-main scenes/cutscenes/scene map/enemy bindings. Pack cross-check: params identical 5,262/5,262, title/id equal, journal equal (pack pads lists with 空/無), text keys identical 5,133 (129 quests have extra QIB_*_TODO keys only we carry; installed sheet agrees with ours). Engineering data only; not played. Next: server loader for data/story/quests and jobquests, recompute runnability.

## 2026-12-05 Time of day second pass: dawn/dusk, sun path, emission, sky, all packs (rendered engineering checks only, not human play, no parity claim)

- **Dawn/dusk cause found in the data.** The kind-0 keys at 05:57-06:01 and 17:57-18:03 are a 6-minute sun/moon hand-over (both 0.1); the four-hour sheets sampled exactly that key. Ambient scale, saturation, extra ambient (black) and parameters are flat over 24 h; AMB L0 is lowest at the hand-over (hypothesis "AMB carries dawn/dusk" rejected); kind 9 `adapted_luminance_w` 0.18/0.30/0.40 would darken night, so the "exposure raises night" hypothesis is not supported (candidate flag, off). Kind 12 Starfield fields fixed to floats. Full keyframe table, 24 h luma table and cross-file statistics: docs/territory-pipeline.md "Time of day, second pass".
- **WorldClock.gd:** sun/moon direction arc (project choice, labelled; no sun path in the data: LVB/SGB `43200` block is a per-territory time default, a2f1/w1d5/w1fa/r1fa differ), hand-over blend and kind 9 exposure as off-by-default switches, sky horizon tint from Cloud colours, shared light rotation/colour/energy and exposure restored on release. Noon luma unchanged (0.389 street). A small notch at 18:00 remains in the data-exact default (0.214 against 0.304 at 17:00 and 0.232 at 19:00).
- **NativeBgMaterial.gd:** EMISSION = colour x sqrt(38a64362) for single-layer materials (lamp glass, lanterns, crystal); layered-mode materials are counted but not applied (they made fences glow). The DXBC does not prove the rule (candidate). `tests/client/BgEmissionEngineProbe.gd` measured EMISSION in the compatibility renderer (written straight, clips at 1).
- **Tools:** `export_daynight.py --served` (owner choice recorded, tolerant, kind 9/10, extra ambient) ran for all 45 packs, `export_lights.py` for the 41 that lacked lights; all global ENVB parsed. `DayNightCheck.gd` got views (lamp, window, aetheryte, w1f1 tower/lantern/fence, w1t2 and s1t1 arrival) and switches; sheets via `make_daynight_sheet.py`, `make_emission_sheet.py`.
- **Known wrong / open:** no stars or moon (no linked texture; `we_star01f_y.avfx` and `sky_012_o.atex` found in the index but not referenced by any ENVB); lamp lights still bleed through walls; w1t2 and s1t1 arrival cameras are wall close-ups; window/anvil/crystal emission shows little; 06:00 and 18:00 frames stay dark with the data-exact keys (grazing 6-degree light); lamp hours still not in the data.

## 2026-12-05 E2 static protocol recovery for the TC client (static analysis only; nothing launched or connected)

- **PASS.** All 72 published TW 7.3 server opcodes (FFXIVOpcodes raw JSON, re-read) land on live cases of the zone dispatcher (forwarder 0x1fb22d0, 746 opcodes, each going to a distinct handler vtable slot; main dispatcher 0x17c0bc0). The slot order is the source order, so the TW names form contiguous families and align with Sapphire 3.x sequential opcodes. Duty-recorder sizes match Kawari for 14 of 16 named packets; the 2 differences are packets Global grew after 7.3, so the TC structs are 7.3-era.
- Client sends: 182 distinct opcodes from 299 call sites (3 send thunks). UpdatePosition 911 and InventoryModify 355 have sizes that match Kawari. FFXIVOpcodes' TW 544 and 188 send only 8 bytes (conflict).
- Server candidates found:
  - likely: PartyList 136, AoeEffect8/16/24/32 335/175/619/186, Despawn 706, ObjectDespawn 584, Hate/Hater 801/984, ModelEquip 420, QuestActiveList 398, UpdateQuest 718, QuestCompleteList 503 (751-byte bitmask);
  - guess: QuestFinish 419, QuestTracker 820.
- Lobby:
  - Opcodes are unshuffled: 1, 2, 12-16, 21-23, 500, 501.
  - Blowfish key base 0x12345678 with **version 7201** (Global Kawari uses 7500).
- Compression: received zone bundles are accepted uncompressed (byte +0x21 = 0). The client always Oodle-compresses what it sends, so the server needs an Oodle decoder.
- Obfuscation: enabled only when the InitZone payload byte at offset 0x15 is 0xFA (seeds at 0x16/0x17/0x18; seed packet 944). Otherwise the client skips unscrambling. 19 opcodes are scrambled.
- Command line: `DEV.<key>=` / `SYS.<key>=` are applied to the dev and system config tables. The full key list is in the doc.
- Files:
  - docs/original-client-protocol.md
  - data/original-client/opcodes-tc-7.3.json
  - scripts in work/original-client-study/ (git-ignored, exe copy included)
- Not done:
  - any runtime test;
  - client opcode names beyond 911, 355 and 603;
  - the Oodle decode source.
- Next: E1 logging stub (design in the doc §6), then name the client opcodes from its log.

## 2026-12-05 Client round cl-7: arrival, mesh split, labels, verification (rendered client runs; not human play)

- **w1f3 arrival under the terrain:** cause was stale-scene reuse on a field-to-field territory change (134 to 145); fixed in `Main._refresh` (`_world_territory_swapped`). New real arrival check (walkable collision under the feet and a rendered surface within 0.3 m): all four fresh packs 128, 132, 134, 145 ok at arrival and 2 s later (evidence/story/e2e-2/packs/check.json). `_audit_arrival` asks the server once through `territory-go` when only ground above is found; not exercised (no real bad start exists).
- **MAX_MESH_SURFACES:** TerritoryStream mesh code splits at 250 surfaces. Surface counts add up: s1t1 8755/8755, f1t1 4197/4197, w1t1 3498/3498 (headless TerritoryMeshSplitCheck); real client logs 0 errors.
- **Dark arrival rooms:** diagnosed, not fixed here (owner of TerritoryLights/WorldClock): see docs/client-v31.md "pending for lighting". Lights exported for all served packs; whitelist limits attach to w1t1/w1t2/w1f1; ambient near black; sidecar lights hand-attached are bright (floor luma 0.003 to 0.52) but over-saturated.
- **Labels:** served PlaceName in the side panel, "返回<real destination>", Chinese short blocked line (seen in the journal and tracker, evidence/story/e2e-2/blocked-line), full reason once as the journal detail line; strip/tracker/journal-header overlaps fixed. Warp rows no longer show "<null>" or English reasons (seen in seeded-warp frame 08).
- **Runs:** seeded kill in 141 (tracker 0/3 to "report", quest-layer enemy appeared), warp menus (lift, airship), w1f1 and Quicksand lights on vs off (Quicksand off is black), plates (small, about 10 px at 15 m), limit break fired by hand after natural fill (no server seed exists). Evidence under evidence/story/e2e-2/.
- **NPC manifests:** picked up as soon as they exist (no hard-coded list). Fixed a crash: manifest `heightScale` null made `TerritoryNpcs._attach` fail 500 times. s1t1 entry: drawn 16, plate-only 1, hidden by population 10.
- **Story chain rerun (evidence/story/e2e-2/chain):** 66130, 66106 pass; 66131 stops: in 141 the walker found no field A* path to the 帕帕夏恩 target (75.3, 2.1, 316.4) at 32 m (gap logged, 0 problems). Earlier e2e-1 passed this step; cause not found (collision/A* or step-down not ported, see "Server rules the client must port"). 66086 blocked line was therefore checked with a seeded career (66130..66207 done): journal and tracker read "主線在「大霸王樹下」暫停：任務戰鬥尚未開放（和帕帕夏恩對話）"; the server still offers no quest battle for 66086, so no launch was played.
- **Not verified:** real bad-start arrival retry; limit break with a server-seeded full gauge; human play. The first two seeded-warp runs were disturbed by another agent's WorldClock.gd compile error (town did not render); the evidence kept is from the run after it compiled.

## 2026-12-05 Territory bake, main-story order batch four and two defect fixes (engineering checks only, headless, no rendered or client run)

- **Built (27 packs):** 331 r1fa, 1053 w1d5, 205 f1e5, 351 l1e1, 198 s1e4, 395 r1e2, 204 f1e4, Heavensward 418 r2t1, 419 r2t2, 433 r2e4, 397 r2f1, 401 a2f1, 398 d2f1, 400 d2f3, 428 r2e3, 478 d2t1, 399 d2f2, 463 d2e3, 402 a2f2, then 180 s1f6, 636 l1e3, the dropped duties 1042 r1d1, 1043 w1d4, 136 s1h1 and the inns 177, 178, 179; per-id gates for 1047, 1044, 1048, 1052. Table with all evidence columns: docs/territory-pipeline.md (fourth-batch table); music: docs/territory-music.md; spawns: docs/territory-spawns.md. `bake_height_normals.py` now runs at the end of `build_scene.py`.
- **Heavensward layouts** (LGB, PCB, materials) parsed without errors on all 12 packs, 0 conversion failures; Level-gate misses of 400 and 401 are unclassified.
- **Defect 1, coastal flood:** `tools/territory/flood_bound.py` clips the flood pack to the Map-sheet extent; the depth rule was measured and rejected. 135 and 138 and the reruns of 148, 132, 146, 155, 156 are complete. Details in docs/territory-pipeline.md "Coastal flood bound". 180 s1f6 was also lowered from a lower bound to complete (18.15 M nodes at a 24 M cap).
- **Defect 2, starts:** 1046 had no start markers; a fallback (EventNPC, then EventObject, recorded as `startSource`) now gives 4/4 snapped starts. 139's two starts sit in closed pockets walled by analytic-box colliders; evidence now reports `mainGroupPass` and `isolatedPockets` with coordinates.
- **Known failures / gaps:** Level gate below 95 % in 401 (89.46), 400 (83.21), 180 (93.54), 402 (94.17), 398 (94.52); misses unclassified. 400 and 402 have 0 ExitRange markers in their layers; unreached exits 478 (blocked by a 0x400 surface: diag-ignore-0x400 reaches 2/2) and 397 (18.5 m, uninvestigated); 1042 r1d1 area 755k m2 is an unexplained anomaly. No Heavensward spawn reference (Sapphire has ARR only). Not reached: remaining uldahTerritoryOrder entries (f1fa, o1fa, r1d3 and others), per-id spawns for 1044/1048/1052/1047. Access rule for the nj4h96 index checked (tools/territory, flood_bound, check_enemy_names, build_job_trials): none reference it; they read the TC install, the TC table export and the project's own state/assets.sqlite read-only.
- **Not verified:** nothing was rendered or walked in the client; no territory is complete or verified in play.
## 2026-12-05 Quest-battle round verified: story checks 13/0, suites, chain walk to QB18 (server, engineering only)
- **Build:** server and Server.Checks built clean (0 warnings, 0 errors) to a scratch directory. The default Release DLL was rebuilt at the end: no process held it (the earlier server, PID 77776, had exited).
- **Story checks (in-process, story only, scratch build, port 17449):** 10 story checks + 3 limit-break checks = 13 passed / 0 failed. The four untested fixes from the previous entry now pass (chain-walk log assertion, talker stop at launch, QB37 duty with its own owner, QB18/44 start at the real launch point). Wall clock about 38 min, almost all of it the chain walk.
- **Other suites (scratch outputs):** Combat.Checks 95/0, Runs.Checks 37/0, Domain.Checks 19/0, JobEngine.Checks 36/0, JobQuests.Checks 23 PASS lines and exit 0. Geometry.Checks exit 1 with 334 PASS / 26 FAIL (wall-block ratios 289-299/300, NPC standable ratios, exits d2t1/r2f1 no path, s1f5 walk). They are baked-territory checks of other regions; this round touched none of that code. Not compared against a pre-round run, so "pre-existing" is not proven. Full HTTP-host section of Server.Checks was not rerun (story and limit checks only; the field/territory/town in-process sections ran earlier and are untouched).
- **Chain walk (fresh Uldah THM, real collision):** 8 quests completed in order: 66130, 66106, 66131, 66207, 66086 (QB37 won in 15.9 s), 65839, 69388 (inserted by the route), 65843. The walk then accepted 65856 成功的兩面 and launched its adapted duty QB18; the stall is "65856 battle 維斯坦 in 141: reaching the objective changed nothing" after a 481 s duty with no won/lost entry. This is a real blocker, not the wall-clock cap.
- **QB18 diagnosis (opt-in diagnostic, below):** a Lv1 THM with the starter staff alone (QB18 has no ally) against INIT_POP_01 泥土魔像 (Lv9, 437 HP, scale 2, force-engaged). For 600 s the player stays at 1000/1000 HP and auto-battle is on, the golem stays at 437/437 and "moving" but stops 6.3 m from the player (same floor, y -28.3 vs -28.7), nobody damages anybody, there is no outcome and no timeout. A stalemate. QB44 on the same setup is lost in 18.9 s (3 guards), so the duty machinery works; QB18's start point (adapted, 12 m toward a type-5 marker) or its geometry leaves the golem unable to close and the player unable to cast. The cause (line of sight, path or auto-cast target selection) is not determined. There is also no stalemate exit in the rules. Not fixed: this needs a design decision, not a one-line patch.
- **Check changes:** StoryChecks.cs gained two opt-in knobs: `FFXIV_SERVER_CHECKS_SKIP_WALK=1` (skip the 38-minute walk) and `FFXIV_SERVER_CHECKS_QB_FIGHT=1` with `FFXIV_SERVER_CHECKS_QB_FIGHT_SECONDS` (let the QB18/44 duties run and record health, positions and outcome). Defaults are unchanged. A skip-walk run overwrites evidence/server/msq-step-runtime.json; the full walk was rerun afterwards to restore it.
- **Not verified:** no client, rendered output or human play; QB18 playable outcome; the other 252 runnable quests; Geometry failures against a baseline.
- **Next:** find why QB18's golem stops at 6.3 m and the player does not cast (try the player on the golem's side, or its auto-target rule when a target is outside line of sight), then add a stalemate exit; then the walk continues from 65856.

## 2026-12-05 NPC placements and appearances for the next 20 packs (WP04 phase 2, engineering and stills only)
- Packs w1e4, s1t1, s1t2, f1t1, f1t2, s1f4, f1f1, w1e6, w1f3, w1f4, f1f2, f1f3, s1f5, f1f4, s1f2, s1f3, r1f1, l1f1, w1f5, s1f1: placement files for all (9,281 placements in the placement files, of which 2,936 are in the appearance manifests by tier), appearances for 2,936 placements (2,929 drawn, 2,587 distinct, 2,400 new, 204 non-human, 12 posed), manifests regenerated, `check_npcs.py --bgs` 89 passed / 0 failed, a 16-NPC sheet per pack looked at. Per-pack table, scope rule, weapon-family table and open points: docs/territory-npcs.md "Phase 2".
- Found and fixed: planner.lgb was never read by the scene cache (Limsa/Gridania/Black Shroud main-scenario NPCs were missing); empty Body/Hands/Legs/Feet slots were drawn as missing parts (now bare body e0000; 227 appearances rebuilt, first-four manifests regenerated); Viera face index and Hrothgar tails t0002-t0004 in `prepare_town_npcs.build()`; five god/event monsters had no idle (cbnm_id0 chosen).
- Not done: 7 placements without appearance (3 modelless actors, 4 Xaela faces with Face 103); unresolved weapon families (7101, 9001, 5701, 1703, 1801, 2301 ...); Viera ears; layer-set gating; nothing seen in the game client. Disk: town-npcs about 14 GB (was 1.3 GB), textures +1.8 GB.
- Next: decide the Xaela face index and the remaining weapon keys from an original source; client use of the new manifests.

## 2026-12-05 QB18 soft-lock: cause, fix, stalemate guard; chain walk to 66159 (server, engineering only)
- **Cause (instrumented, StoryChecks opt-in probes):** the reported stall was (1) plus (3); (2) is a latent shared bug found on the way (it appeared only after an interim start-first prewarm, run7) and fixed. For the 481 s chain-walk duty the cause was not determined separately (its tile may have been seeded by another requester). (1) Adapted start data: the type-5 marker Level 4163982 is only 8.1 m from the golem and sits on a rock, so "12 m toward the marker" put the start 3.9 m beyond it in a closed pocket: a flood from the start has 116 cells and does not contain the golem; chest-height (1.4 m) and 0.5 m sight to the golem blocked (hit at -240.63,-26.84,117.56), clear only at 2.5 m. The Lv1 THM's Blizzard was refused `target-out-of-range-or-sight` every GCD (no cast event in 40 s). (2) Shared rule: `RegionalWalkGraphs` served the first requester's flood to the whole 32 m tile; once the start seeded it (116 nodes, above the 64-node discard), the golem outside it never got a route (`fromNode -1`, path false). (3) Check timing: duty ticks outran the wall clock (20 sim-s in 169 ms) while a w1f2 tile flood takes about 2-9 s of wall time, so in the 20-40 s probes the golem's own tile flood was never finished (`requested 1 built 0`, 70+ sidesteps) and it pressed into the lip at 6.29 m; once a golem-seeded graph existed (run4) it routed around, closed to 1.15 m and the fight started. For the earlier 600 s run and the 481 s chain-walk duty, "not built" is inferred, not measured. In real time the stall would probably have resolved once a golem-seeded build finished; unverified.
- **Fixes:** generator `tools/story/build_quest_battle_adaptations.py`: at most halfway to the marker (QB18 4.0 m, QB44 3.6 m; "2 m short" was tried and still stood on the rock). Regenerated `data/story/msq/quest-battle-adaptations.json` (only the two start points and bases changed); `check_enemy_names.py` 1813 names, 0 issues. `RegionalWalkGraphs` (`regional-graph-seeds-v2`): a requester only gets a graph that contains it; otherwise another flood is seeded from it (one build per tile at a time, max 4 seeds, none within 2 m of an earlier one; a discarded seed is dropped and re-tried after the existing backoff). Field check `field_regional_graph_reseeds_for_a_requester_outside_a_pocket_flood` seeds a 141 tile from the old pocket start and requires the golem home to get its own containing graph. Duty start prewarms the tiles of placements, ally and start (non-blocking); `FieldWorlds.WaitQuestBattleRoutes` is used by checks and the chain walk whose ticks outrun the wall clock.
- **Stalemate guard (`qb-stalemate-v1`):** 60 s without any health loss on either side ends the duty as `outcome: "stalemate"` with `outcomeReason`, returns to the launch point like a loss (no penalty, step open); `secondsSinceDamage` and `stalemateSeconds` in `state.world.questBattle`. Documented in docs/server-v31.md.
- **New/changed checks:** QB18/44 now fight to a result by default (cap 120 s) and must end won/lost; `story_quest_battle_starts_and_first_groups_reach_each_other_on_the_walk_graph` (floods both ways, all three battles); `story_quest_battle_stalemate_ends_the_duty_and_returns_without_penalty` (enemy removed from the combat world and auto-battle off, check-only; stalemate at 59.5 s, back in 141, log line). Probes stay opt-in (`FFXIV_SERVER_CHECKS_QB_FIGHT`, `_QB_SEED_PROBE`, `_QB_ROUTE_PROBE`).
- **Results (scratch builds, then Release rebuilt at the default output; no process held the DLL):** Server.Checks in-process (territory, town, field, story with the full walk, limit) 53 passed / 0 failed after the final change (52/0 on the run before the discard-seed fix and the re-seed fixture; the walk result was identical); QB18 won by the Lv1 THM in 9.5 s, QB44 lost in 15.8 s. Combat 95/0, Runs 37/0, Domain 19/0, JobEngine 36/0, JobQuests 23/0. HTTP-host section and Geometry.Checks not rerun.
- **Chain walk (fresh Ul'dah THM):** 9 quests in order: 66130, 66106, 66131, 66207, 66086 (QB37 won 15.9 s), 65839, 69388, 65843, 65856 (QB18 won 10.5 s). Next blocker: 66159 前往地平關, talk to 達達內恩 in 140: the walker is stuck at (251.1, 53.4, 108.6) after 4 re-plans (next waypoint (60.8, 45.1, -204.8)). Not a duty; cause not determined. The walker plans on its own flood (PcbDerivedWalkGraph, not RegionalWalkGraphs) and moves the player by input, so the regional-graph change is not on its path, but there is no pre-change baseline (the walk never reached 140 before). Wall clock 39 min.
- **Also:** QB44's start moved too (nearest guard 1.2 m from the start). The stalemate reason is visible only during the 3 s return window (`questBattle` is null after the return; the authority's `BattleLog` keeps the line).
- **Not verified:** no client, rendered output or human play; real-time duty behaviour (the server tick was never run at 60 Hz for these duties); the QB18 golem's behaviour under the new start in the client; field fights beyond the existing field section.
- **Next:** 66159 walker stall in 140 (route from (251, 53, 109)).

## 2026-12-05 66159 walk stall in Western Thanalan: cause, fix, chain walk to 20 quests (server, engineering only)
- **Cause (measured):** at (251.112, 53.358, 108.612) in 140 no standable face lies under the exact centre (`TryGetGround` +-5 cm false, `CanStandAt` false, `PcbCombatGeometry.TryGround` false), but the shared mover holds the body there through its 8-point support ring and moves it in all 8 directions (raw `CharacterMover.Move`: 8/8 moved). `PcbCombatGeometry.Move` (used by the player on foot, companions and monsters) re-grounded only with the exact-centre rule and, finding nothing, froze the body (0 of 8 directions moved, 20 ticks of input per direction moved the session 0 m). The walker followed a correct 689-node route to that point (flood 1.38 M nodes, not truncated), stopped there for 4 x 20 s and gave up. The same stall reproduced from a different start (the 130 exit arrival, 541 m away; 4314 ticks to reach the same point), so it was deterministic and not a disconnected pocket, a missing route, a bake gap on the route or the 314 m leg. After the fix the same two probes arrive (replans 0 from the arrival; the stuck start walks to 達達內恩 in 9098 ticks).
- **Fix (shared rule, Combat):** `PcbCombatGeometry.Move` re-grounds first with `TryGround`, then with `Territory.Mover.TrySnapToGround` (the mover's own support rule), and only then refuses. A body that no rule can ground is still frozen as before. Not a walker-only change.
- **Next blocker found by the continued walk (harness class, fixed in the check):** 65865 (defeat 光蚊群) failed with "no reachable approach in w1f1 ... (flood 92730 nodes)". The guide position of a kill step is the centre of its area marker (Level 3999661, levelType 51, radius 304 m) at y 40.85; the only standable floor at that x/z is 50.85 (standable levels at the goal xz: 50.85; start flood 300 m: nearest node 0.2 m away but 10 m higher; goal-side flood cannot even snap). Kills count anywhere in the served territory and the hunt loop walks to live monsters, so `GoTo` now only routes to the territory and skips the point walk while inside the marker radius (else walks to within min(radius, 60 m)). The server's own rule is unchanged (a human is not path-driven).
- **Checks added/changed (StoryChecks.cs):** `story_combat_geometry_moves_a_body_held_only_by_the_support_ring` (always on; the fixture point must have no centre ground and at least 6 of 8 directions must move; measured 8/8). Opt-in knobs: `FFXIV_SERVER_CHECKS_WALK_PROBE="<territory>:<x>:<y>:<z>[:<from territory>[:<x,y,z start>]]"` (walk one leg; with `_DIAG=1` per-direction mover/geometry/session probes, with `_FLOOD=1` flood sizes, height ranges, standable levels at the goal and `_BNPC=<id>` spawn grounds), `FFXIV_SERVER_CHECKS_WALK_SEED="66130,..."` (seed completions before the walk; the chain still replayed some of them, so it saves less than hoped), `FFXIV_SERVER_CHECKS_WALK_MINUTES` (wall-clock cap, default 90; the walk now takes about 60 min).
- **Chain walk (fresh Ul'dah THM, real collision, no seeding, scratch build):** 20 quests in order: 66130, 66106, 66131, 66207, 66086 (QB37 won 15.9 s), 65839, 69388, 65843, 65856 (QB18 won 10.5 s), 66159, 65864, 66039, 65865, 65866, 69389, 65868, 65869, 65870, 65872, 66164. Level 15, walk 43.9 game-minutes, 13 snags, wall 60 min. Next blocker (a different kind, no walk or geometry problem): 66087 至寶的暗影, instanced battle QuestBattle 38 (TerritoryType 271) has no run route; its enemies and win condition are not in local data (QuestBattle script).
- **Suites (scratch builds):** Server.Checks story section 16 PASS / 0 FAIL; Combat.Checks 95/0, Runs.Checks 37/0, Domain.Checks 19/0, JobEngine.Checks 36/0; Server.Checks without the story section (territory, town, field, limit break) 41 PASS / 0 FAIL, so 57 in-process checks passed / 0 failed. Geometry.Checks and the HTTP-host section were not rerun (baseline of the 26 Geometry failures was never established).
- **Not verified:** nothing rendered or played; the new `Move` fallback in real-time play and with companions and monsters at other places (only the checks above ran); the chain after 66164 beyond the 66087 duty; the evidence file comes from a 150-minute-cap run, the default cap is now 90 minutes (was 40, which the walk now exceeds).
- **Next:** QuestBattle 38 (66087): find its data in the local QuestBattle/TC records or record the gap; then the walk continues.

## 2026-12-05 - Quest battle survey and generic `qb-adapt-v1` adaptations

- **Survey:** `tools/story/survey_quest_battles.py` -> `data/story/msq/quest-battle-survey.json` (85 QuestBattle rows of the 1,035-quest chain; 33 ARR rows tabulated in docs/server-v31.md "Quest battle survey and generic adaptations"). LGB layers hold none of these BattleNPC placements (only some marker/warp ids); Level rows are the only placement source; no BNpcBase -> BNpcName link exists.
- **Generator:** `tools/story/qb_generic.py` + `build_quest_battle_adaptations.py`: 10 ARR battles adapted (QB37/18/44 unchanged byte for byte, new QB35, 11, 15, 29, 36, 12, 38 incl. 66087 至寶的暗影). Unresolved with reasons: 17 quests without a 5020000 content-result ToDo (duty inside a talk/area scene or listener 5010000), 66057 (untie objective), QB5060/5061/5063 (no sheet row), 52 expansion >= 1 rows (out of scope). Non-boss names are BNpcName row 750 (`unnamed-row-750`), not guesses.
- **Code:** StoryBattles.cs (allies list, launchKind), StoryQuests.cs (launch kinds, `SeedStoryActive`), FieldWorld.QuestBattle.cs (phased allies), check_enemy_names.py (allies), StoryChecks.cs (all-battle fight check, 66087 check, `STORY_ONLY_NAME` knob).
- **Measured:** every adapted battle starts and its first group is mutually reachable; all fight to a result with THM at Lv1 and quest level. QB44 is lost in 15.8 s at Lv1 and Lv17 (not tuned). Others won in 9.5-32 s.
- **13 vs 16:** 13 story + 3 limit-break checks; `SKIP_WALK=1` records the walk as a vacuous PASS; any `WALK_SEED` fails the walk's gil assertion by design.
- **Suites (scratch builds):** Server.Checks story section (unseeded full walk, in-process) 17 PASS / 0 FAIL; Combat 95/0; Runs 37/0; Domain 19/0; JobEngine 36/0; JobQuests 23/0; check_enemy_names.py 1902 names, 0 issues (was 1813).
- **Chain walk (fresh Ul'dah THM, no seeding):** 20 quests completed (evidence/server/msq-step-runtime.json, 158,257 ticks, 44 game minutes, 13 snags), QB37 won 15.9 s, QB18 won 10.5 s. Next blocker: 66087 ToDo 0 "deliver" to 歐文 in 銀胄團總長室 (210): `No exit route from 130 to 210` (indoor map with no served exits; entry warp 131098 has no placed source; hint: guard 1004005 YesNo + POPRANGE Level 4087066). Kind: missing territory transition, not a QB38 data problem. QB38 is therefore covered only by the seeded in-process check.
- **Not verified:** nothing rendered or human-played; real-time 60 Hz tick; QB38's real launch; duties of the unresolved quests; Geometry.Checks and the HTTP host section not rerun; placeholder names.
- **Next:** serve the 210 entry (or labelled adaptation), then continue the walk to QB38 and QB44 (behind unserved Copperbell).

## 2026-12-05 (late) - territory transitions from NPCs/objects, SKIP_WALK, QB44, chain walk to 66064 (engineering only, nothing rendered)

- **Rule (generic, data-generated):** tools/server/build_scripted_entries.py joins Warp rows with no placed holder to quest TERRITORYTYPEn/POPRANGEn params plus a matching YesNo system text (source actor accepted via IsAcceptEvent, placed outside the destination) and adds Level-row-placed ENpc/EObj holders; both merge into data/territories/travel-index.json (subtypes `quest-script-entry`, `level-row-holder`) and write data/territories/transition-survey.json. Server: TravelWarp.QuestScript, quest-active unlock, Intro and ArrivalFacing in the travel snapshot; npc-interact returns `transitions`; story-goto `walkOnly` routes over exits and free warps. Client contract is in docs/server-v31.md.
- **Result:** 210 (銀胄團總長室) is entered via guard 1004005 (warp 131098) and left via EObj 2001695 (131085). New check `story_quest_script_entry_to_210_...` passes.
- **SKIP_WALK:** recorded as skipped, not passed; partial runs write `msq-step-runtime.partial-<knobs>.json`.
- **QB44 (66196):** measured, not tuned; options in docs/server-v31.md.
- **Chain walk (unseeded, full):** 23 quests in order (65839 ... 69389), 66.3 game minutes, QB37 15.9 s, QB18 10.5 s, QB38 30.7 s won. Next blocker 66064 (new kind): the Ul'dah airship-landing region of 130 is not reachable on foot; needs the lift warps 131095/131097 from 131 as a two-hop route.
- **Suites:** Server.Checks in-process all sections 0 failed; Combat/Runs not touched by this change beyond the earlier run.
- **Not verified:** rendering, human play, 60 Hz real-time tick, Geometry.Checks, HTTP-host section, JobQuests rerun; common-actor basis for 131121 is inferred; QB44 options 2-3 are estimates.

## 2026-12-06 原版用戶端路線：階段 B 實機通過

實機畫面證據，非真人試玩。未修改的 exe 複本經記憶體修補後連上本機登入伺服器（`work/original-client-run/lobby_b.py`），到達選角畫面；只有 `127.0.0.1:54994` 一條連線，安裝資料夾與使用者文件資料夾無變動。按「開始遊戲」的當機原因是登入伺服器欄位編號為 0（接受 1–13），已在記憶體內固定為 1。細節、位址與未驗證項目見 `docs/original-client-e1.md` 的 2026-12-06 段。下一步是階段 C：角色清單內放入角色、進入世界、區域伺服器與用戶端壓縮封包解碼。

## 2026-12-06 原版用戶端路線：階段 C 靜態準備（未啟動遊戲）

工程檢查，非實機結果。依 exe 靜態分析與 Kawari d6b7f9b 參考，完成進入世界所需的伺服器端準備：
- 登入伺服器：角色項目（0x4a0，exe 量得）、ClientSelectData、可用天數探測、GameLoginReply（160 位元組，exe 量得）。
- 新增區域／聊天伺服器 `work/original-client-run/zone_c.py`，只綁定 127.0.0.1。
- `launch_mem.py` 以兩處 6 位元組記憶體修補關閉用戶端送出端的 Oodle 壓縮（`E1_NO_OODLE_SEND` 控制，寫入前核對原始位元組）。

自測結果：`test_zone_c.py` 40/40，`test_lobby_b.py` 32/32。這些只證明內部一致，不代表台服用戶端接受。

另查明：
- 登入欄位設定函式由存檔的 `WorldId` 經 World 列的資料中心決定。
- 台服 World 列為 4028–4035，資料中心 151，超出 1–13，正常路徑未明。
- 可用天數為 u64 到期秒數減現在時間。

執行步驟、合格紀錄與失敗對照表見 `docs/original-client-e1.md` 的「Stage C」段。下一步：照該段實機跑一次並存證。

## 2026-12-06 原版用戶端路線：階段 C 實機進入世界

實機畫面證據，非真人試玩。未修改的 exe 複本經記憶體修補，連上本機登入＋區域伺服器（`work/original-client-run/zone_c.py`），選角後進入烏爾達哈並可移動；只連 127.0.0.1 兩個埠，安裝資料夾無變動。證據 `evidence/original-client/c1-*.jpg`，細節見 `docs/original-client-e1.md` 最末段。下一步 E3：生成怪物與 NPC 隊友、伺服器驅動施法（自動戰鬥）、接上既有 .NET 規則。

## 2026-12-06 原版用戶端路線：E3 靜態準備（自動戰鬥、NPC 隊友，未啟動遊戲）

工程檢查，非實機結果。依 exe 靜態分析、台服表格與 Kawari／Sapphire 參考，在 `work/original-client-run/` 完成 E3 的伺服器端準備。每項實驗各有獨立旗標，預設全關，由定時腳本或控制檔驅動，不需按鍵。
- E3.0 無輸入登入：命令列參數都無法略過標題與選角。`launch_mem.py` 新增三處記憶體修補（`E3_AUTO_START`、`E3_AUTO_CHARA`，預設關閉，寫入前核對原始位元組）。開場影片已由複本設定檔略過。
- E3.1 位置：解碼 911 與 316（ping，每 10 秒）。
- E3.2 測試怪物：西薩納蘭既有綁定的「星點栗鼠」（BNpcBase 351／BNpcName 262／ModelChara 26），在烏爾達哈作協定測試配置。生成封包 198，刪除封包 706。
- E3.3 NPC 隊友：改為招募／解散指令才出現。隊伍名單有兩種候選做法，一是 ActorControlSelf 276／257 的協力者欄位，一是 PartyList 136，皆未證實。
- E3.4 伺服器驅動戰鬥：施法 166、效果 872 與 AoE 家族、HP 589、死亡 ActorControl 6／14／2、GCD 冷卻 ActorControlSelf 16。靜態判斷：伺服器替玩家發起的施法會播動畫，但多半沒有施法條。
- E3.5 用戶端技能請求：opcode 473（另有 117、115）。可選接受（回傳相同序號的效果）或拒絕（ActorControlSelf 700）。
- E3.6 載入約 46 秒：四個「任務資料就緒」旗標都要設定，分別由 398、503、682、698 四個封包設定，伺服器原本都沒送。另加 ping 回覆 499 與 ZoneIn，伺服器會記錄 LOADWAIT 秒數。
- 新增 `run_e3.ps1`（一行指令跑一項實驗、截圖、收尾）與 `capture_window.py`（不送輸入的視窗截圖）。

自測結果：`test_e3.py` 73/73，`test_zone_c.py` 40/40，`test_lobby_b.py` 32/32。這些只證明內部一致，不代表台服用戶端接受。

封包表、來源、執行手冊、失敗對照表，以及 Python 前端銜接既有 .NET 規則的設計，見 `docs/original-client-e3.md`。下一步：主工作階段依手冊依序實機跑 E3.0 → E3.6 → E3.2 → E3.4 → E3.3 並存證。


### 2026-12-06 補充：E3.0 登入確認對話框（實機結果後的靜態修正）



- 實機 `run_e3.ps1 -Name auto -AutoLogin`（主工作階段執行）：三個 E3.0 修補生效，標題 → 大廳 → 角色清單無需輸入，PrintWindow 擷圖正常；但停在 SelectYesno「要以Local Tester登入嗎？」，沒有送出 GameLogin。
- 靜態原因：`0x4af460` 不是登入，而是呼叫 `0x4b8080` 開啟確認對話框（Lobby 第 25 列，回呼 kind 3）。agent 的 ReceiveEvent 為 vtable 第 0 格 `0x4bb6f0`，kind 3 = `0x4bd5d1`，值 0（是）才開始登入。
- 修正：`E3_AUTO_CHARA=1` 另把 `0x4b8080` 開頭 68 位元組換成直接呼叫 ReceiveEvent(agent, ret, {Int 0}, 1, 3) 的小段程式（先核對原始位元組），不建立對話框、不送任何視窗訊息或輸入。
- `test_e3.py` 73/73。尚未實機驗證；下一步由主工作階段重跑 `.\run_e3.ps1 -Name auto -AutoLogin -Seconds 150`。

## 2026-12-06 原版用戶端路線：E3 實機（免輸入登入、招募隊友、伺服器驅動戰鬥）

實機畫面證據，非真人試玩，全程未操控滑鼠鍵盤。免輸入自動登入進入世界；載入等待 50 秒降為 3.5 秒；腳本生成怪物、招募兩名友方 NPC、玩家每 2.5 秒自動施放暴雪三輪擊倒、解散，用戶端未當機。隊伍清單、玩家詠唱條（清單內）、敵對清單、MP 消耗、冷卻遮罩皆有畫面。缺口與細節見 `docs/original-client-e3.md` 最末段；證據 `evidence/original-client/e3-*.png`。使用者同日決定專心走此路線（AGENTS.md 2026-12-06 修訂）。

## 2026-12-06 主線路線：區域路由（route-regions-v1）、任務戰鬥同伴（qb-companions-v1）、新阻塞

工程檢查與伺服器量測；未渲染，非真人試玩。

**66064 失敗原因（實測）。** 從城鎮出生點（21.1, 7, -81.9）無上限洪填涵蓋 86,517 格，沒有一格在目標 3.2 m 內；目標艾麗艾諾拉在飛空艇坪大廳（y 83.2）。電梯 NPC 維拉海爾姆（instance 3643230）在出生區域內，Warp 131095 落在 130 的 PopRange 4164411，另開一個 2,601 格的區域，從那裡可走到目標。所以是同領地單跳電梯，前一代「130→131→再回 130」的讀法不成立；原本以領地 id 為單位的路由無法表達。

**A. route-regions-v1。** 新 `RouteReach.cs`；`NpcInteraction.Route` 以（領地、可走區域）為節點做 A*（出口 1、傳送 20、含同領地電梯），回傳 `route.steps` 與 Note 點名下一跳；`story-goto` 新增 kind `unreachable`；`StoryQuestHost.Tick` 背景預熱區域；檢查的步行器改用同一條伺服器路徑（最多 12 跳）。新增檢查 `story_route_names_the_lift_when_the_target_lies_in_a_part_of_the_territory_reachable_only_by_a_warp_arrival`。成本：區域洪填 130 16.6 s、131 26 s、133 30 s，區域上限 250,000 格（超過回 Unknown）；首次路由 17 s（領地層級界限時為 234 s）。

**B. qb-companions-v1（專案規則，2026-12-05，以 2026-12-06 擁有者指示補為「招募」）。** 沒有劇本隊友（`INIT_P_POP_*`）的任務戰鬥：玩家的一般 AI 同伴在戰鬥開始時招募入場、戰鬥結束時離開；有劇本隊友者只用隊友。`state.world.questBattle` 新增 `partyRule`、`companionsRecruited`、`companionsLeave`。已知小誤差：partyRule 文字只看戰鬥定義，同伴實際入場還需 `Career.FieldCompanions` 開啟。預設開關在 `territory-companions`（見 docs/server-v31.md）。

**戰鬥表（實測，Lv1 與任務等級 THM，起始法杖）：** 65981 QB11 21.1 s/100%；65983 QB12 30.7 s/80%、Lv14 28.2 s/100%；65665 QB15 4.0 s（過短）；65856 QB18 4.1 s（過短）；66005 QB29 4.0 s（過短）；66079 QB35 11.6 s；66080 QB36 27.6 s/51%、Lv14 27.2 s/42%；66087 QB38 32.2 s/51%、Lv14 29.1 s/62%；66196 QB44 11.4 s/76%、Lv17 10.0 s/88%（原本單人 15.8 s 敗，現靠戰鬥獲勝）。未調數值。

**完整未預設主線步行（最終樹，墻鐘約 77 min，遊戲內 66.7 min，13 個卡點，Lv16，gil 2967）：** 依序完成 65839, 65843, 65856, 65864, 65865, 65866, 65868, 65869, 65870, 65872, 66039, 66086, 66087, 66088, 66106, 66130, 66131, 66159, 66164, 66177, 66207, 69388, 69389；進入 66064，與莫莫蒂、艾麗艾諾拉對話（經電梯 131095）後，卡在 `interact 飛空艇跳板`（EObj 2001667）。

**新阻塞（新種類：領地內的碰撞閘門）。** 登機板 (-45.336, 84.112, -0.783) 可站立，自成 1,688 格區域；大廳區域最近格 (-32.75, 83.2, -9.25) 距離 15.17 m；直走 0.1 m 即停，0.41 m 處有材質 0x2000 的碰撞面。推測為事件／劇本開啟的登機閘門，未驗證；沒有 Warp 列可表達，未發明機制。下一步：查 130 大廳周邊 LGB/Level/EObj 的閘門與 0x2000 材質是否為已知事件閘位元。

**測試（最終樹）：** Server.Checks 行程內全部區段（含完整步行）57 通過／0 失敗／0 略過；另在加入 `companionsRecruited` 欄位後的建置重跑不含步行的區段 56 通過／0 失敗／1 略過（步行用前一建置跑，欄位僅為檢視新增）。Combat 95/0、Runs 37/0、Domain 19/0、JobEngine 36/0、JobQuests 23 PASS（exit 0）。

**未驗證：** 渲染、真人試玩、60 Hz 即時 tick、HTTP 主機區段、Geometry.Checks、原版登機閘門的實際行為。


## 2026-12-06 原版用戶端路線：野外怪物生成資料集（靜態資料，未進遊戲）

**客戶端配置查證（實測，單檔讀取，未掃描安裝目錄）：** 140/141/145 各自的 `.lvb` 只列出 bg、planevent、planlive、planmap、sound、vfx 六個 LGB（只有 w1f3 的 LVB 另列 planner）。21 個檔（含 planner、`.svb`、`.lcb`）全部取得並雜湊，LGB 中 BattleNPC（type 9）共 12 個，全在 w1f2 的 planner.lgb 測試層 `LVD_benchmark_01`（NameId 0，BaseId 2/14/26；舊版第三種層佈局，Level、PopInterval、AI 欄位未驗證）。`LVD_BNPC*`、`LVD_NM*` 層宣告 0 個物件；PopRange 只有 PopType/Index/InnerRadiusRatio，無怪物 id；EventNPC 是 ENpcBase 範圍；`.svb` 是 BG／SharedGroup／EventObject 的伺服器實例表，不含怪物，Sapphire 實例 id 在其中與所有 LGB 物件中皆為 0。16 張圖的快取圖層合計 BattleNPC 標記 0。結論：台服 7.3 客戶端不含這些地圖的野外怪物配置；格式支援 BattleNPC 但檔案是空殼。包內 LayoutAudit 工具未建置也未執行。

**產出：** `data/original-client/spawns/<territoryId>.json`（16 張 ARR 野外圖）、`_client-layout-audit.json`、`_comparison.json`；`tools/original-client/{audit_client_layout,build_spawns,check_spawns}.py`；`docs/original-client-spawns.md`。分層：`legacy_layout_candidate`（Sapphire 620aed1 原值）、`observation_cluster`（Mappy 群集、HP 觀測）、`implementation_choice`（秒、半徑、仇恨文字的解讀）、`client_layout` 只用於 Level 表第 9 型列（不計入野外）；沒有任何值標為官方。

**比較（實測）：** 專案 `spawns.json` 與包內 Sapphire 為同一檔（16 張 sha256 相同、實例 id 與野外配對全同），算同一來源。Sapphire 7,544 列、野外配對 475；Mappy 8,492 列（FATE 537、保留 7,276）；同配對 Mappy 到最近 Sapphire 點中位數 3.5–4.0 m（6,738 筆中 6,709 在 30 m 內、8 筆超過 100 m）；Mappy 獨有配對 167（獵物標記 24、只在 Sapphire 非野外組 89 另列；143 組成 295 個觀測群集）；Level 表 9 型 1,342 列，988 與 Sapphire 實例 id 相同（973 同 Base、15 不同）。

**檢查：** `check_spawns.py` 16 張 0 問題（亦以改名稱、座標、重複 id、錯誤分層的負向測試驗證）；`check_enemy_names.py` 讀固定路徑、不會看到新檔，未執行（規則已在新檢查中重現）。

**缺口：** 野外怪物重生單位與數值、仇恨與脫戰規則、技能、掉落、EXP 均無台服來源；13 個野外點的巡邏路徑 id 全不在包內路徑表；伺服器尚未改讀這些檔案（`FieldWorld.cs` 仍讀 conversion-cache）。下一步：把 `FieldWorld` 的生成來源改讀 `data/original-client/spawns`（候選層標明），再用原版客戶端實機確認名稱與位置。

## 2026-12-06 原版用戶端路線 E4：.NET 規則橋接、自動戰鬥、原生中央詠唱條

實機畫面與紀錄證據，非真人試玩，未操作輸入。詳見 `docs/original-client-play.md`，證據放在 `evidence/original-client/e4-*.png`。

- 新增 `src/Reimagined.OriginalFront`：JSON lines 規則主機，127.0.0.1:54996，自檢 13/13。前端為 `work/original-client-run/bridge_front.py`。
- 進入領地 140 的原野。怪物（BNpcName 逐字）、玩家 THM 自動輪轉、三名同伴、傷害、死亡與隊伍清單 4 列，全部由 .NET 規則驅動。
- **中央詠唱條（MEASURED，擷圖）：** ACS `0x750` 透過 `E4_CAST_QUEUE` 修補讓用戶端自己執行 UseAction，因此用戶端會送出 473。另外 PlayerStats 的加速原本為 0，用戶端把所有魔法當瞬發，詠唱條從未出現；改成加速 100、各項速度 56 後，「暴雪 發動中」的詠唱條出現。
- **修正：**
  - `FieldWorld.SyncClientPosition` 改為只有實際移動才重新放置角色，不再以「relocated」打斷詠唱；
  - 開場站位改為必須有視線，周圍也要開闊。
- **一鍵執行：** `Play-Original.cmd`，實測可進入世界並自動施放，結束後沒有殘留監聽。
- **e4a：** 遊戲連往 `ocsp.digicert.com`（Windows 憑證撤銷檢查），被監看終止；之後的執行已無外部連線。
- **測試：**
  - Python：bridge 20/20、zone_c 40/40、e3 73/73、lobby_b 32/32。
  - .NET：Combat.Checks 95 通過／0 失敗；Runs.Checks 37 通過／0 失敗；Server.Checks 跑到 1500 s 上限前為 55 通過／1 失敗，失敗的是另一代理正在修改的路由，未跑完。
  - 安裝目錄 232 檔、使用者資料 77 檔，皆無變動。
- **未驗證：**
  - 瞬發動作、手動按鍵、130→140 步行換區；
  - 同伴名字（目前只顯示等級）；
  - 同伴攻擊動作的擷圖；
  - 施法時間不一致（規則 1.7 s，用戶端 2.0 s，目前以 ActorCast 校正）。

## 2026-12-06 世界證據包第二版（四個壓縮檔）檢查

- **做了什麼（工程檢查，未進遊戲）：** 四檔 CRC 無誤、無不安全路徑；解開於 `work/world-evidence-pack/v2/`；兩份清單所列 16,201 個檔 SHA-256 全數相符；第一版 732 個成員在新主包內逐檔相同。包內腳本未執行。
- **與現有產出比對：** Level type 9：我們 16 張野外圖的 1,342 列全部相同（BNpcBase、座標）；475 組野外怪的 TC 名稱全部相同；使用中的 14 個封包代碼與包內台服 7.3 清單全部相同（同一社群來源，非獨立核對）。本專案未使用 QuestDefineClient，795 筆字串更正不影響現有資料。
- **結論：** 現有生成資料集與文件不需修改；細節與可用新資料列在 `docs/research-sources.md`「世界證據包第二版」。
- **未做／下一步：** 1,778 列屬於另外 107 個地區（TerritoryIntendedUse 9）但使用這 16 張圖地圖的 Level 配置尚未納入（任務戰鬥候選，未逐場核對）；未被 LVB 引用的 planner.lgb（副本怪物配置候選）尚未全面探查；新封包代碼（ActorMove 等）尚未在用戶端實測。

## 2026-12-06 原版用戶端路線 E5：對外連線、生成資料集、按需組隊、等級成長

細節、擷圖與 implementation_choice 標示見 `docs/original-client-play.md`「E5」。實機證據為擷圖與紀錄，**不是真人試玩**。
- **對外連線：** exe 內兩處 WinVerifyTrust（Logitech LED SDK、NVIDIA NGX）以記憶體修補改為不檢查撤銷、只用快取（`E5_NO_NET_VERIFY`，預設開，原位元組核對）。5 次實機的監看紀錄只有 loopback；計數 A=0、B=1。exe 不驗證自身簽章，e4a 那次 OCSP 的發出者仍是推論，因快取關係「沒有外連」不能證明因果。監看器在發現外連時先結束遊戲，再記錄位址與 DNS 快取。e5b 第一次執行因我的指令管線中斷，遊戲約 60 秒無監看。
- **生成資料集：** OriginalFront 對 140/141/145 讀 `data/original-client/spawns/<id>.json` 的野外組（140：384 個配置，0 問題）；重生、遊走、仇恨依資料檔 `interpreted`；有唯一觀測 HP 時採用。6 種怪物在擷圖中名稱逐字、等級相符、小地圖座標與換算差 ≤0.1。141/145 未實機。
- **組隊：** 開場只有玩家；`recruit` 後才加入，`disband`、換區、進城時離開。換區離隊未實機。
- **缺口處理：** 施法時間與 TC 表 0 不一致（1.7 s 是專案被動「快速詠唱」）；PlayerStats 依等級（修正暴擊索引）；同伴名字與等級顯示在隊伍列與名牌；等待用戶端 FinishZoning 才接戰；ActorMove 每角色 ≤5 Hz；怪物反擊扣血、HP 0 後於起點復活。同伴攻擊動作未確認。
- **成長：** 每擊殺 40 職業 EXP（專案規則），用戶端顯示 Level Up!、學會火焰、EXP 條；新等級在新原野 run 解鎖火焰，自動施放實際使用（e5e：火焰 34、暴雪 13，47/47 有用戶端原生 473）。雷電（瞬發）8 次都沒有用戶端 473。存檔 Lv1→3→7→8 跨執行保留。
- **修正：** 生成索引改取最小空閒值（超過約 130 不顯示）；移除會卡住用戶端佇列的 ActorCast 補送。
- **證據包第二版：** 台服封包清單確認現用的 ActorMove 0x00DE、ActorSetPos 0x03A9；用戶端不含怪物 AI、數值、EXP，因此反擊、EXP、數值都標為 implementation_choice。
- **測試：**
  - Python：bridge 22/22、zone_c 40/40、e3 73/73、lobby_b 32/32、level_packets 68/68；OriginalFront 自檢 19/19。
  - .NET：Combat 95/0、Runs 37/0、Domain 19/0、JobEngine 36/0、JobQuests 23 通過；Server.Checks（in-process、略過步行）56 通過／0 失敗／1 略過（步行；基準時失敗的 lift 路線本次通過）。
  - 安裝目錄 232 檔、使用者資料 77 檔，0 變動。
- **下一步：** 瞬發佇列、以用戶端 473 為施法起點、人形怪外觀、同伴攻擊動作、隊伍列文字重疊、141/145 實機、換區離隊實機。

## 2026-12-06 自動循環計畫步驟 2、4、5、6（規則層，THM／BLM）

依 `docs/auto-rotation-design.md` 第 4 節（狀態表見 4.2）。**只有工程檢查**：沒有啟動遊戲或伺服器，沒有用戶端證據，沒有真人試玩。
- **步驟 2 織入：** `Decision.cs` 新增 `DecisionContext`、`CanWeave`（BMR 結構＋6 tick 邊際）；有 kit 的職業自動決策預設 0.6 秒動畫鎖（手動指令不變；無 kit 的舊目錄仍為 0）；職能技能開始動畫鎖。
- **步驟 4 存活時間：** `TimeToKill.cs` 8 秒滾動估算，公開診斷 `CombatWorld.EstimateTimeToKill`。
- **步驟 5 擁有鏈：** `ResolveChain`（升級→基礎）、`FallbackAttack`（有合法攻擊就不閒置）；族群與門檻寫在 `thm.kit.json`／`blm.kit.json` 的 `"autoRotation"`，各附來源。
- **步驟 6 THM／BLM：** `ElementalRotation.cs`，保留火／冰與 MP 規則；3.7 的保留／變更已套用（細節見 `docs/job-rotations.md` 6 節更新）。
- **來源複查：** RSR @ab85a41d0d、BMR @30dea8fa25、Wrath @e34e8b8489 只讀網頁；「RSR 0.5 秒保護」查無，撤回；0.6 秒與雷電 3 秒改標 project-data；黑魔紋 ttk 20 秒標 implementation_choice。
- **測試：** Combat.Checks 98 通過／0 失敗（原 95＋新 3，其中轉換後接雷電的檢查改為 45 tick 內）；JobSim 舊 golden 736 情境逐位元相同；JobSim `rotation` 12 情境 0 失敗；JobEngine.Checks 36／0；Server、OriginalFront 僅編譯 0 錯誤 0 警告（未執行）。
- **已知問題：** CNJ 的 heal-forecast 在復活規則之前，即刻詠唱可能被救療用掉、首次復活是硬詠唱（步驟 9 處理）。
- **下一步：** 前端顯示 `strategy-rule`／`utility-used` 的織入時機（另一代理）；步驟 1、3、7–11。

## 2026-12-06 自動循環計畫步驟 8、9 與起始職業大綱（規則層，治療／坦克／ARC）

依 `docs/auto-rotation-design.md` 4.2。**只有工程檢查**：沒有啟動遊戲或伺服器，沒有用戶端證據，沒有真人試玩。
- **步驟 9 治療（CNJ／WHM，`healer-v1`）：** `RoleRotation.cs`。即刻復活優先；範圍治療依分散度（半徑 15、標準差 ≤ 0.25、平均 ≤ 0.75）；單體沿用預測治療；復活先織入即刻詠唱，即刻詠唱 8 秒以上才轉好或無敵人時才硬詠唱；能力技治療、康復、再生、神速咏唱、醒夢；DoT 有 10 秒存活門檻。**Q11 已修正**：留給復活的即刻不會被救療用掉（`Casting.cs`、`Healing.cs`）。
- **步驟 8 坦克（MRD／WAR、GLA／PLD，`tank-v1`）：** 連擊維持、依等級的範圍門檻、量譜不溢出、依預測 HP 的減傷階梯、無敵、非坦克被怪盯上時挑釁、插言只打標記可打斷的詠唱。
- **合約（新增欄位）：** `EnemyAttackDefinition.Interruptible`（`bool?`，預設 null 維持舊規則）。`config/` 的副本資料（伺服器代理負責）尚未填寫。
- **步驟 11 大綱：** 只有 ARC（`outline-v1`）。PGL、LNC、ROG、ACN 與 7.x 起始職業在可玩目錄中沒有條目或 kit，無法給循環（資料缺口）。
- **門檻來源：** 寫在各 `curated/<job>.kit.json` 的 `"autoRotation"`，複查 BMR @30dea8fa25、RSR @ab85a41d0d、Wrath @e34e8b8489；介於工具之間的值標 implementation_choice。
- **測試：** Combat.Checks 102 通過／0 失敗（原 98＋新 4；Swiftcast 檢查改為「下一個 GCD 是瞬發復活」；織入檢查納入已遷移職業，除 CNJ 外每職業至少 2 次；Overpower 檢查因 Lv26 起範圍門檻 3 改期望）；JobSim 舊 golden 736 情境逐位元相同；`rotation` 12／0；新 `roles` 26 情境 0 失敗（`tests/Reimagined.JobSim/roles-golden.txt`）；`simulate` 中 BRD／BLM／THM 列不變，已遷移職業無閒置 GCD、無溢出（WHM Lv70 百合溢出 2，未有苦難之心前依 BMR 不花，與先前相同）；`validate` ok；JobEngine.Checks 36／0（百合在 Lv74 前不硬花，維持原檢查）；Server、OriginalFront 僅編譯 0 錯誤（未執行）。
- **已知問題：** `pld.spirits_within`、`gla.circle_of_scorn` 缺 `castSeconds`（預設 2 秒詠唱，現在不織入）；autopilot 會逃離任何站在其中的預警圈，包含無法躲避的全場攻擊，治療可能因此走出射程而施法取消；康復走工具路徑，不扣 MP（未對 TC 驗證）；目錄缺死鬥、雪仇、鐵壁、神名、法令等坦克／治療能力技（清單見設計文件 4.2）。
- **下一步：** 前端顯示治療、復活、挑釁、減傷狀態；伺服器資料填 `interruptible`；步驟 1、7、10 與其他 DPS 職業。

## 2026-12-06 原版用戶端路線 E6：擁有者回饋（同伴參戰、元素量譜、升級來源、隊伍列 MP、能力技）

細節與擷圖見 `docs/original-client-play.md`「E6」。5 次實機（e6a–e6e），均為擷圖與紀錄，**不是真人試玩**。
- **同伴參戰：** 原因在規則端：開打保留規則加上 autopilot 讓同伴不出手、站在一起。只在 OriginalFront 開啟兩個 implementation_choice：玩家開始施法時同伴就開打，以及站位（近戰貼怪，遠程與治療在後方分散）。同伴的 ActorCast 與 Effect 以自己的 id 送出，有對應的傷害數字（160、140）、隊伍列詠唱條、Cure 治療玩家 282、近戰被怪打。攻擊動作本身沒有在擷圖中確認。低等怪會在玩家詠唱落地前被同伴打死。
- **元素量譜：** ActorGauge 987（靜態分析：只要 ClassJob 相符就開啟，不需解鎖）由規則端的星極火／靈極冰狀態驅動。冰（藍）、火（紅）兩種畫面都已取得。
- **升級來源：** 我們只送 ACS 7、UpdateClassInfo、ACS 10、PlayerStats，畫面全由用戶端產生；來源對照表見文件。已修正升級那一擊缺 EXP 行。兩行「90 點」是兩次擊殺，不是重複。音效未驗證。
- **隊伍列 MP：** helper 列在用戶端程式裡從不顯示 MP（靜態分析）。helper 模式加 StatusEffectList 851 後 HP 正確。partylist 模式顯示 MP，數字隨同伴施法改變（10000→9800），但名字被遮成「其他遊戲角色」，佇列拒絕也較多，所以預設仍用 helper。
- **能力技：** 同伴的能力技以 Effect 送出。玩家的能力技若送成伺服器 Effect，會讓用戶端拒絕之後的 GCD（e6a）；改成原生佇列後無害但沒有被執行（e6e），所以玩家能力技仍看不到，動作鎖的延遲也無法量測。
- **測試：**
  - Python：bridge 25/25、zone_c 40/40、e3 73/73、lobby_b 32/32、level_packets 68/68、gauge_packets 25/25、e5_party_mp 通過。
  - OriginalFront 自檢 24/24。
  - .NET 套件：Combat 98/0、Runs 37/0、Domain 19/0、JobEngine 36/0、JobQuests 23 通過；Server.Checks（in-process、略過步行）56 通過／0 失敗／1 略過。
  - 安裝目錄 232 檔、使用者資料 77 檔，0 變動。
- **下一步：** 見 `original-client-play.md` E6 待辦：玩家能力技時機、低等怪平衡、partylist 名字與拒絕、同伴攻擊動作擷圖、懸崖邊停滯、2、3 層量譜。

## 2026-12-06 原版用戶端路線 E7：原生能力技、雷電、隊伍列名字、狀態圖示、同伴動作、拒絕、量譜提示、等級相符的怪

詳見 `original-client-play.md` E7。

**實機（擷圖與紀錄，不是真人試玩）：**
- 共 6 次實機（e7a–e7f）。conn-watch 只連 loopback。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1. 能力技 | 昏亂 7560 原生執行，快捷列有冷卻 | `e7-addle-native-hotbar-recast89-…-e7a12.png` |
| 1. 鎖定時間 | 實測能力技 473 到下一個 GCD 473 為 **0.608 s**（e7a） | 紀錄 |
| 2. 雷電 | 補送雲砧 3870 後原生執行 | `e7a-thunder-native-floating-text-e7a-20.png` |
| 3. 隊伍列 | 名字與 MP 同時顯示（InitZone 登入旗標 0x0002）；預設改為 partylist | `e7-partylist-own-names-and-mp-e7a-t02.png`、`e7f-partylist-names-mp-allies-fighting-…-e7f-93.png` |
| 4. 狀態圖示 | 目標列有原生的雷電 DoT 圖示與秒數；**玩家自己的圖示仍看不到** | `e7f-target-thunder-dot-icon-21s-…-e7f-24.png` |
| 5. 同伴動作 | 觸發連拍拍到弓箭手拉弓 | `e7-ally-arc-heavy-shot-*.png` |
| 6. 拒絕與停滯 | 原因已量測：射程、視線，以及 seq 0 Effect 與佇列送出的競態造成 579。修正後 e7f 21 次送出中 19 次原生，沒有 579；但閘門在 e7f 未觸發 | — |
| 7. 量譜提示 | 以 PlayerSetup 旗標壓下（不出現），不是出現後自動消失 | — |
| 8. 量譜 | 3 層星極火（Lv35）、2 層靈極冰與 2 層星極火（Lv24）原生顯示；**MP 耗盡後轉冰沒有取得** | `e7d-gauge-astral-fire-3-…-e7d-18.png`、`e7f-gauge-umbral-ice-2-…-e7f-16.png` |
| 8. 等級相符的怪 | 修正前月滴巨人（亞人模型）隱形且無法選取，原因是缺 NpcEquip；加上後顯示並可選取 | `e7d-giant-npcequip-visible-…-e7d-14.png` |

- 服務中的 323 種 BNpcBase 有 136 種帶 NpcEquip，之前都可能隱形。

**規則端新事件（協調者通知）：**
- 前端已處理 HoT 跳數、復活（刪除後重生）、淨化與 strategy-rule 紀錄。
- 只有自檢；實機中同伴沒有受到需要治療的傷害，所以沒有觸發。

**工程檢查：**
- Python：bridge 42/42、zone_c 42/42、e3 75/75、gauge_packets 25/25、level_packets 68/68、lobby_b 32/32、e5_party_mp 通過。
- OriginalFront 自檢 28/28。另跑 5 次中有 1 次 E6 隊形檢查失敗（不穩定）。
- .NET 套件（`work/e7-suites-build`，07:08 建置）：Combat 102/0、Domain 19/0、JobEngine 36/0、JobQuests 23 通過、Server.Checks（in-process、略過步行）56 通過/0 失敗/1 略過。Runs 36/1：`deferred_writer_survives_process_kills_mid_write_and_replays_operations_once` 共跑 3 次（包括機器空閒時）都失敗（kill 後找不到 career.json，`PersistenceChecks.cs:246`）。E7 沒有改 Runs，E6 時為 37/0，需由負責 Runs 的人查。

**未做（規則端，只描述）：** 規則應在收到用戶端 473 時才開始施法，並在施法前檢查射程與視線；同伴的自動攻擊。

**下一步：** 見 E7 待辦。

## 2026-12-06 起始職業自動輪轉（PGL/MNK、LNC/DRG、ROG/NIN、ACN/SMN、SCH）

**做了什麼（只有工程檢查，沒有在用戶端或真人試玩驗證）：**
- 新增四份起始職業目錄 `data/jobs/{pugilist,lancer,rogue,arcanist}-starter.json`（`work/engine_jobs/make_starters.py` 產生，數值取自 `data/jobs/generated`）、九個職業的 curated／kit／strategy 檔與 `auto-rotation-models.json`。Lv1–50，模型 outline-v1（SCH 為 healer-v1），品質標為 outline。
- `gla.reprisal` 新增（GLA／PLD 的雪仇，引擎既有 `roleEffect: reprisal` 加 `PlanTankDuties` 規則，門檻為 implementation_choice）。`pld.spirits_within`、`gla.circle_of_scorn` 的 `castSeconds` 改 0（TC 為 oGCD）。
- `RoleRotation.cs` 加 `PlanGaugeGenerator`（oGCD 量譜產生器，例如吸取能量）與 Reprisal 規則。`make_curated.py` 保留 autoRotation 區塊，並在區塊遺失時拒絕寫入。
- 新增 JobSim `starters`（27 個情境）與 `starters-golden.txt`。
- MRD/WAR/CNJ/WHM 的補招式會改變 736 情境的舊 golden 第一行，因此以 `work/engine_jobs/pending/legacy-blocked-additions.json` 交付，未套用。

**工程檢查（真實目錄，Release）：** 舊 golden 736 情境與基準逐位元組相同；rotation 12／0；roles 26／0（golden 有意更新：PLD／GLA 現在會織入 oGCD 與雪仇，戰鬥提早結束使 GCD 由 48 變 46，已逐段檢查）；starters 27／0；Combat.Checks 102／0（`auto_weaves…` 檢查對 PGL、MNK 豁免，因其 oGCD 都耗氣，引擎沒有氣產生器）；JobEngine.Checks 54／0（基準 36，新職業增加逐職業檢查）；Runs.Checks 37／0（基準 36／1，該失敗為既有且本次未重現）；JobQuests.Checks 23。

**未做／缺口：** 寵物（卡邦庫爾、小仙女、埃吉）、忍術、氣、完美平衡、站位加成、功力疊層。ROG／NIN 無起始武器與城鎮，不會被同伴招募。SCH 不在治療位候選（ACN 的 partyRole 為 damage，需改 Runs）。見 `docs/auto-rotation-design.md`。

**下一步：** 伺服器端確認新職業的裝備表（item 1680／1819／2142 可能缺）；實機驗證。

## 2026-12-06 原版用戶端路線 E8：用戶端計時的施法、MP 循環、同伴自動攻擊、狀態圖示、人形怪、載入保護

詳見 `original-client-play.md` E8。

**實機（擷圖與紀錄，不是真人試玩）：** 4 次（e8a 153 Lv35 單人、e8b 156 Lv44 隊伍對人形群、e8c 137 Lv30 隊伍對地靈群、e8d 153 Lv35 單人，含全部修正）。conn-watch 只有 127.0.0.1；安裝目錄 232 檔、使用者資料 77 檔比對 0 變動 0 缺少。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1. 用戶端計時 | 計時完成：規則在 473 到達時開始施法（e8d 47 次確認，延遲 1–6 ms，請求→效果 = 規則詠唱 ±0.03 s，0 個 seq 0）。**「2 分鐘零取消」未達成**：e8d 3 次取消都是玩家被打倒（不是計時） | `e8a-montage-…-six-fire-casts-…png`、`e8d-montage-…png` |
| 2. MP 循環 | 星極火 3 MP 1000 → 靈極冰 1/2/3 → 大火焰 → 星極火 3，MP 條與規則逐格一致；HP 依等級（implementation_choice） | `e8d-*-e8d-91/93/98/100.png` |
| 3. 自動攻擊 | WAR action 7（90）、BRD action 8（80）原生浮字 | `e8b-war-ally-auto-attack-90-flytext-…-e8b-140.png` |
| 4. 狀態圖示 | 玩家圖示一直都有顯示（E7 判讀錯誤）；**同伴狀態與復活未取得**（同伴沒受傷） | `e8a-player-status-icons-…-e8a-69.png`、`e7a-player-status-icon-…-e7a-13.png` |
| 5. E7 修正 | 被用戶端計時取代；沒有伺服器計時的實機證明；e7a `:17` 原因已確認（規則瞬發雷電在佇列送出 2 ms 後擊殺目標） | 紀錄 |
| 6. 人形怪 | BNpcCustomize 26 位元組 + NpcEquip，第五大隊人形顯示 | `e8b-human-monster-fifth-cohort-…-e8b-19.png` |
| 7. Runs／隊形 | Runs 測試在首次存檔前被 kill 時的錯誤假設已修（原因 INFERRED：修正後 `killsBeforeFirstSave` 0，失敗未重現）；隊形自檢改固定種子，變成確定性（30 種子全過，條件未放寬，間距本身未變） | — |
| 8. 量譜提示 | 只記錄（0x866 bit 0x80）；「只出現一次」為推論 | — |

- 新發現並修正：施法中確認的能力技回傳錯誤 instance（e8a）；載入完成前就開打與送佇列（e8b/e8c）→ 場地凍結到 ready；test_bridge 主機輸出管線塞滿。
- 新發現未修：用戶端「目標在射程之外。」而規則判定可達（e8b、e8c）；用戶端「MP不足。」而規則判定足夠（e8b 星極火 3 大火焰 MP 3600，7 次，規則一直重排）；同伴幾乎不受傷（MEASURED），所以同伴狀態與復活沒有實機；Lv35 單人每 50–60 s 被打倒；暴雪在星極火 3 時規則 1.0 s、用戶端 2.0 s。

**工程檢查（不是用戶端證據）：**
- Python：test_bridge 54/54、e3 75/75、zone_c 42/42、lobby_b 32/32、gauge_packets 25/25、level_packets 68/68。
- OriginalFront 自檢 35/35（固定種子 e8seed1，隊形中位數 2.5 m）。
- .NET（`work/e8-suites-after`）：Combat.Checks 102/0、Runs.Checks 37/0、Domain 19/0、JobEngine 54/0、JobQuests 23 PASS。Server.Checks 55 PASS／1 FAIL／1 skipped，與基準相同；唯一失敗 `story_route_names_the_lift…`（既有，E8 前就失敗），見 `work/e8-suites-after/logs/run-Server.log`。
- JobSim：golden 與本輪基準（`work/e8-base-jobsim/logs/golden.txt`）完全相同（未重新產生；與 `work/engine_jobs/golden.txt` 的差異在修改前就存在）；rotation 12/0、roles 26/0，與基準相同。
- check_enemy_names 1902 名稱 0 問題；check_spawns 0 問題。

## 2026-12-06 原版用戶端路線 E9：規則與用戶端拒絕條件一致、隊伍生存、同伴狀態／治療／復活的實機

詳見 `original-client-play.md` E9。

**實機（擷圖與紀錄，不是真人試玩）：** 4 次。e9a 作廢（未指定 `-BridgeState`，測試等級被拒，Lv14）；e9b 156 Lv44（怪太少，只有 25 s 戰鬥）；**e9c 138 Lv44 隊伍，驗收，無測試輔助**；e9d 138 Lv44 隊伍，**使用標示的測試輔助**（`test hurt/down`）。conn-watch 只有 127.0.0.1；安裝目錄 232 檔、使用者資料 77 檔比對 0 變動 0 缺少；每次結束 0 個監聽。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1. 「MP不足。」 | 原因：規則的火苗（Status 165）沒送給用戶端；用戶端 MP 函式 0x8966a0 有 165 時大火焰免費（MEASURED）。修正後 e9c／e9d 共 8 次火苗大火焰 cast 0、MP 不變，0 次 MP 拒絕；探針讀到用戶端的 165 | `e9c-firestarter-165-icon-…-e9c-75.png`、`e9c-fire3-instant-flytext-685-…-e9c-76.png` |
| 1. 暴雪 2.0 s | E8 判讀錯誤（紀錄的是表的基本值），用戶端 0x895b04 在星極火 3 減半；規則 1.0 s 正確 | `e9-e8d-blizzard-af3-no-castbar-…-e8d-92.png` |
| 1. 射程 | 用戶端看到的距離被拒時 25.1–25.45 m（怪物位置落後，INFERRED）；規則 `client-range-margin-v1`；e8c seq 32 實為視線（貨車擺設）→ 安全網 `client-refusal-lockout-v1` | `e9-e8c-client-refusal-los-…-e8c-122.png` |
| 1. kit 對 TC Action 表 | 169 列；5 項資料錯誤已修（催眠／沉靜射程 30、詩人 3 個 oGCD castSeconds 0），43 項規則差異列出 | `work/e9/kit-action-sheet.json` |
| 2. 生存 | 原版用戶端路線怪物傷害 ×0.6（`original-front-monster-damage-v1`）；坦克站位 1.0 m（formation-v2）；離線單人倒地 2 → 1 次／180 s；隊伍 0 次倒地、WAR 拿仇恨。怪物 HP 是觀測值，未改 | 離線研究 |
| 3. 同伴狀態 | 再生 158 在 WAR、醒夢 1204 在 WHM（**測試輔助的後續**；無輔助的 e9c 0 筆） | `e9d-ally-status-regen-158-…-frames94-97.png` |
| 3. 治療受傷同伴 | 測試輔助：WAR 1507 → 中療傷 → 2417 → 療傷 → 3002 | `e9d-TESTAID-war-hurt-…-frames56-60.png` |
| 3. 復活 | 測試輔助：BRD 0 → WHM 詠唱復活 → 311 站起（重新生成呈現；原生復活動畫未確認） | `e9d-TESTAID-brd-down-…-frames82-90.png` |
| 3. 坦克減傷 | **未取得**（測試輔助落在戰鬥間隙） | — |
| 4. 驗收 e9c | **未達成**。MP／射程／視線拒絕 0；1 個 oGCD 沒有請求（佇列保留時間，INFERRED）；火苗最低 MP 5200（MP < 4000 的情況未實機重現）；同伴全程戰鬥；星極火→靈極冰 1/2/3→星極火擷圖；**取消 2（同伴先打死目標）**；**沒有連續 2 分鐘戰鬥**（地區怪物密度，最長 75 s） | `e9c-montage-…-gauge-mp.png` |
| 5. e8b 同伴閒置 | 用戶端拒絕迴圈 → 規則沒有 `cast-started` → `field-companion-hold-v1` 等 10 s（e8b 紀錄 12.0 s 無同伴 Effect）。INFERRED，第 1 項修好後不再發生 | 紀錄 |

**狀態檔：** e9a 寫入共用測試狀態 `state/original-client-runs/careers.json`（revision 601→602），使用者遊玩用的 `state/original-client` 與 `state/server-v31` 未碰。

**新發現未修：** 目標死亡作廢的昏亂 intent 仍留在用戶端佇列，之後被規則以 `invalid-role-target` 拒絕（e9c 3 次）；開場的大火焰／暴雪交替是 Roguelike 構築尚無火炎（離線除錯 MEASURED），不是錯誤。

- 2026-12-06 世界證據包第三版（重建三包＋規則續查一包）解開於 work/world-evidence-pack/v3、v3-rules；比對 f1d1／w1f2 planner 與 QB37／38／67 連結皆與既有結果相同；詳見 docs/research-sources.md 第三版一節。工程比對，未涉及用戶端畫面。

**工程檢查（不是用戶端證據）：**
- .NET（`work/e9-suites`，最終原始碼）：Combat.Checks 104/0（新增 2 項 ClientTimed）、Runs.Checks 37/0、Domain 19/0、JobEngine 54/0、JobQuests 23 PASS、Server.Checks 56 PASS／0 FAIL／1 skipped（走路檢查依設定略過；E8 的 `story_route_names_the_lift…` 這次通過，原因未查）。
- JobSim（`work/e9-after-jobsim`，以及最終原始碼重跑 `work/e9-final-jobsim`，兩次結果相同）：舊 golden 與本輪基準 `work/e9-base-jobsim` **逐位元組相同**；rotation 12/0、roles 26/0、starters 27/0，三個 golden 檔與 `tests/Reimagined.JobSim/*-golden.txt` 相同。**沒有重新產生任何 golden。**
- OriginalFront 自檢 36/36（新增「intent 在同一 tick 的狀態之後」；隊形中位數 2.2 m）。
- Python：test_bridge 54/54、e3 75/75、zone_c 42/42、lobby_b 32/32、gauge_packets 25/25、level_packets 68/68。
- check_kit_action_sheet 0 資料錯誤／43 規則差異；check_enemy_names 1902 名稱 0 問題；check_spawns 0 問題。

**下一步：** 見 `original-client-play.md`「E9 待辦」：同伴先打死玩家目標造成的取消、作廢 intent 殘留在用戶端佇列、連續 2 分鐘戰鬥所需的移動、坦克減傷實機、視線擺設、原生復活呈現。

- 2026-12-06 世界證據包第四版（ARR 野外與早期任務查核）解開於 work/world-evidence-pack/v4-arr-field；QB15／18／29 沙塵噴射、野外 HP 來源、Quest 前置欄位皆與既有做法一致；新增 THM 任務戰鬥 QB41／42／43 與主線 QB12／36／38 的敵方技能候選，尚未套用到遭遇資料。詳見 docs/research-sources.md 第四版一節。

## 2026-12-06 原版用戶端路線：原生創角、選角與登入（charamake）

擁有者問題「創角流程（職業、種族、性別、臉部等）是否完整」。結論：之前**不完整**——大廳只回一個固定角色，沒有處理 CharaMake，選角畫面的角色沒穿裝。[流程稽核、結構、來源、缺口與擁有者實測清單](original-client-charamake.md)

**做了什麼（只有工程檢查；沒有任何新流程的實機畫格，也沒有真人試玩）：**
- TC 表格資料 `data/original-client/charamake-tc.json`（`work/original-client-run/sheets/gen_charamake.py`）：8 個起始職業的起始武器（ClassJob.ItemStartingWeapon，如 1601 風化短劍、2055 風化咒杖）、ExpArrayIndex、起始城；8 族 × 2 性別初始服；起始城 → 主水晶 → 129／130／132 與 pop 座標；守護神 1–12；錯誤文字 13004／13006。
- 大廳（已套用）：新 `chara_lobby.py`；`lobby_b.py --chara-state` 處理 ReserveName（重名回 Nack 13004）、Create（存 `lobby-characters.json`）、Delete（軟刪除）、清單（最多 8 筆，含外觀、職業／等級、所在地、起始穿裝）、GameLogin 依 content id 選角。不加參數時逐位元組不變。舊存檔以 slot 0「Local Tester」（content id 與真實 GameLogin 記錄相同）保留。
- 區域端、規則端、啟動腳本：修補已備妥在 `work/original-client-run/pending-charamake/`，**未套用**（實機時段由另一個代理使用中）。規則端新增 `select`：建立 career、裝備該職業 StarterEquipmentId、進起始城主水晶；Play-Original 預設停在原生選角畫面，`-AutoLogin` 保留舊自動登入；run_e3 新增 `-SelectOnly`。

**工程檢查：** 正式目錄 test_lobby_b 68/68（原 32，新增真實 GameLogin／ServiceLogin 記錄與 Kawari 向量）。修補後鏡像：zone_c 42/42、bridge 55/55、e3 75/75、gauge_packets 25/25、level_packets 68/68、新 test_charamake 45/45（8 職業逐一建立並比對起始武器與起始城；真實 socket 的清單→GameLogin→區域；選角失敗不切換；新角色第二次登入仍回起始城）。規則端修補在暫存複本以 Release 編譯 0 警告 0 錯誤。

**測試中找到並已備妥修補的阻斷：** 非 THM 角色進區域會在 PlayerStats（職業係數表只有 THM／BLM）與元素量譜（對其他職業拋例外）中斷。

**缺口：** 實機全部未驗；開場過場（181–183 opening、EventStart／EventPlay）未做；GLA／PGL／LNC／ACN 未以玩家在原版用戶端跑過，非 THM 量譜未做；遊戲內登出回選角未支援；飾品與開場指環不給；真實 CharaMake 請求佈局未記錄（先擷取原始位元組）；改名／重設外觀等回 Nack。

**下一步：** 實機時段空出後套用修補、重建規則端，依 [charamake §9](original-client-charamake.md) 擷取選角清單與新角色進城畫格，再請擁有者照 §10 實測創角與取名。

- 2026-12-06 世界證據包第五版（Runtime_Evidence、Object_Observations）解開於 work/world-evidence-pack/v5-runtime、v5-objects；Previous_Evidence 內三檔雜湊與既有相同未重解。新增可用：THM／BLM 任務戰鬥敵方技能觀測時間、AkuTrack 副本與城鎮物件位置。尚未套用到任何遊戲資料。詳見 docs/research-sources.md 第五版一節。

## 2026-12-06 原版用戶端路線 E10：零取消的隊伍戰鬥、漫遊連戰、原生自動移動、原生倒地與復活、坦克減傷

詳見 `original-client-play.md` E10。

**實機（擷圖與紀錄，不是真人試玩）：** 7 次，場景 E10-S152（152，`--start-near-instance 3729746`、`--test-career-level 44`、`OF_FIELD_NONCE=e8seed2`、`--roam`、招募隊伍）。e10a 作廢（state 路徑錯，測試等級被拒）；e10b／e10c／e10d 無輔助；e10e 無輔助＋原生移動；e10f 140 非漫遊＋唯讀移動探針；e10g **使用標示的測試輔助**。每次都以 `accept_run.py` 檢查（`work/e10/accept-*.json`）。conn-watch 只有 127.0.0.1；每次結束 0 個監聽。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1. 零取消 | e10d：取消 0、ACS 700 0、無請求 0、規則拒絕 0（e10b 4、e10c 8 個 relocated 已用「漫遊後 1.5 s 不收位置」與「詠唱中位置延後」修好）；目標被同伴打死時改目標或空放（`client-cast-retarget-v1`／`client-confirm-retarget-v1`／`client-cast-resolve-v1`）；作廢 intent 以 0x750 type 0 清除用戶端佇列（E10_STUB） | `accept-e10d-1796568756.json` |
| 1. 用戶端拒絕 | 新生成怪 `SPAWN_SETTLE_S` 1.5；射程邊際 2.5 m（`client-range-margin-v2`，e10b 23.43 m 被拒）；鎖定目標只在有其他可打目標時才擋（`client-refusal-lockout-v2`） | `e10b-client-refusal-*.png` |
| 1. GCD 停頓 | **未達成**：e10d 最長 6.18 s、e10e 11.47 s（E9 基準 3.6 s） | accept json |
| 2. 連續 2 分鐘 | **未達成**：e10b 103.4 s、e10c 101.6 s、e10d 104.2 s、e10e 97.5 s；漫遊（`original-front-roam-v1`，`Play-Original.ps1 -Roam`，預設關）＋連拉（`original-front-chain-pull-v1`） | accept json |
| 3. 驗收其他 | 同伴全程參戰（e10d WAR 205、WHM 97、BRD 256 個動作）；星極火→靈極冰→星極火 PASS；火苗 Status 165 在星極火 3、MP 3600 時大火焰瞬發 MP 不變（畫面） | `e10b-firestarter-165-…-83.png`、`e10b-fire3-instant-…-84.png` |
| 4. 坦克減傷 | 測試輔助 `test hurt-engaged` 0.6 s 後 WAR 使用 action 44（戰鬥中） | `e10g-TESTAID-war-hurt-engaged-vengeance-44-frames57-60.png` |
| 5. 原生倒地／復活 | 同伴：順序 a（AC 200＋VFX 113）畫面確認灰名牌→紫色特效→站起→HP 311；順序 b（AC 81）紀錄＋畫格；玩家：AC 14＋SetMode 2 倒地、原生起身（順序 c）紀錄＋畫格。預設關（`--bridge-native-raise`、`--bridge-native-player-death`），玩家返回點對話框風險未排除 | `e10g-TESTAID-brd-*`、`e10g-TESTAID-player-down-*` |
| 6. 催眠／沉靜 | 依 TC Action 25880／16560 改為 2.5 s 詠唱、MP 800／600（`role-sleep-cast-v1`），詠唱結束才生效 | check_kit 169 列 0 資料差異／37 規則差異 |
| 6. 視線 | 「看不到目標。」由 `client-refusal-lockout-v2` 換目標；規則地形缺場景擺設，記為已知缺口 | 文件 |
| 6. story_route 偶發 | 診斷：tick%6 對齊（文件）；未修檢查，本輪通過 | `run-Server.log` |
| 卡頓 | 原因：漫遊用 ActorSetPos 每 0.104 s 瞬移 0.34 m（853 次）。改為用戶端原生 MoveTo（launch_mem `E10_AUTOMOVE` 預設開，ACS 0x751／0x752）：e10e 22 次 MoveTo，用戶端自己回報位置（平均 0.16 s），準確抵達。跑步動畫在暗處畫格無法判讀；幀時間未量 | `e10e-native-moveto-run-frames97-100-roam1.png` |
| WASD | 擁有者舊紀錄：位置不變、只有朝向變（符合詠唱自動轉向）。e10f 探針（MEASURED）：只有條件 1／26／27，擋走路的 4 個條件全為 0；**未重現**。MoveTo 期間用戶端忽略鍵盤（MEASURED 0x17151c2）。擁有者清單：`.\Play-Original.ps1 -MoveProbe`，閒置與詠唱中各按住 W，回傳 `logs\play-<stamp>-move-probe.txt` | `work/original-client-run/logs/e10f-move-probe.txt` |

**狀態檔：** 每次都在 `state/original-client-runs/<run>`；作廢的 e10a 資料夾已刪；`state/original-client` 與 `state/server-v31` 未碰。

**工程檢查（不是用戶端證據）：**
- .NET（`work/e10-suites`）：Runs.Checks 37/0、Domain 19/0、JobEngine 54/0、JobQuests 23 PASS、Server.Checks 56 PASS／0 FAIL／1 skipped（走路檢查依設定略過；`story_route_names_the_lift…` 本輪通過）。Combat.Checks 在套件中 103/2，修正後（`work/e10-combat2`，最終原始碼）105/0：新增「目標已死的請求改目標或空放」；射程測試改為 22 m（邊際 2.5）；催眠測試改為詠唱後檢查「睡眠中不出手、受傷後醒來」（詠唱期間怪物已開始的預警會被睡眠暫停，所以不再要求預警為空）。
- JobSim（`work/e10-jobsim`）：golden 與 E9 最終輸出 `work/e9-final-jobsim/logs/golden.txt` **逐位元組相同**（summary 的 DIFFERS 只是參考檔 `work/engine_jobs/golden.txt` 不存在）；rotation 12/0、roles 26/0、starters 27/0，三個輸出與 `tests/Reimagined.JobSim/*-golden.txt` 相同。**沒有重新產生任何 golden。**
- OriginalFront 自檢 36/36（`work/e10/selftest-2.txt`）。
- Python：test_bridge 55/55、e3 75/75、zone_c 42/42、lobby_b 68/68、gauge_packets 25/25、level_packets 68/68、inventory_packets 72/72。
- check_kit_action_sheet 169 列 0 資料差異／37 規則差異；check_enemy_names 1902 名稱 0 問題（生成資料未改）。

**下一步：** 見 `original-client-play.md`「E10 待辦」：連續 2 分鐘、GCD 停頓（MoveTo 改沿導航路徑分段）、擁有者確認自動移動順暢與 `-MoveProbe` 的 W、原生復活預設、第二次 BRD 未被復活、story_route 檢查、視線擺設。

- 2026-12-06 並行準備線（皆為靜態解析或資料檔，未在用戶端驗證）：事件／NPC／商店／任務封包 → docs/original-client-event-packets.md（event_packets.py 91/91）；物品封包 → docs/original-client-inventory-packets.md；道具資料 → docs/original-client-items.md；其餘 ARR 野外、副本、任務戰鬥怪物配置 → docs/original-client-spawns-arr.md（副本檔在 spawns/encounters/，不自動載入）。事件封包文件 §9 對 docs/original-client-features.md 有兩項更正：752／168 屬 EventResume 家族；「伺服器必須生成事件 NPC」未證實。

- 2026-12-06 移動／傳送／坐騎／天氣／探索與登入未回應請求的封包靜態解析 → docs/original-client-travel-packets.md（travel_packets.py 18/18；伺服器回覆皆未在用戶端試過）。

- 2026-12-06 任務步驟資料（職業任務 9 系、ARR 主線三城路線、副本／坐騎／以太之光解鎖，共 521 筆）→ data/original-client/quests/、docs/original-client-quests.md。步驟完整 112／521；場景對應、任務戰鬥啟動與行為多數無來源。未在用戶端或伺服器執行。

## 2026-12-06 原版用戶端路線 E11：規則線合併、創角上線、分段自動移動、手動移動優先、復活修正、PLD／SCH／NIN 隊伍

詳見 `original-client-play.md` E11 與 `original-client-charamake.md` §4／§9／§10。

**實機（PrintWindow 擷圖與紀錄，不是真人試玩）：** 13 次（cm1、cm2s、cm2、cm3、cm3b、cm3c、c1–c5、mv1、p1），每次 `state/original-client-runs/<run>`，結束後監聽 0；`state/original-client`、`state/server-v31` 未碰。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1A 規則線合併 | 26 檔與基準相同直接覆蓋、3 個新檔、2 檔（Casting.cs、Combat.Checks Program.cs）手動三方合併；`gap-closed` 前端只記錄 | `work/e11/premerge/`、自檢 |
| 1A golden | 合併後 legacy golden 與規則線 golden 逐位元組相同；E10 → E11：736 情境，239 變動（174 只有 loadout、65 行為）、497 相同；rotation／roles／starters 0 失敗；未重產 | `work/e11/golden-diff-e10-to-e11.txt` |
| 1B 創角上線 | 6 個修補套上（Play-Original 手動合併）；選角清單 5 筆、精靈族女 GLA（畫面確認）；GLA 進 130 主水晶旁、劍術士 1 級（畫面確認，熱鍵列空白）；Local Tester 舊角色登入 140（畫面確認 e11-cm3c）**但用戶端對排入動作 0 次請求、紅字「無法指定目標。」（MEASURED；歸因於選角路徑 INFERRED；最嚴重缺口：Play-Original 預設就是這條路徑且沒有略過開關）**；自動登入沒有選 slot 0（MEASURED；「記住上一次」INFERRED）；Play-Original 停在選角畫面由 `run_e3 -SelectOnly` 推論，待擁有者 | `evidence/original-client/e11-cm*` |
| 2 自動移動 | 沿規則路徑分段 MoveTo＋卡住偵測＋無路徑即略過：卡住 e11-c1 16 次（最長 10.5 s）→ c2–c4、p1 0 次；e11-c5 move-stuck 0 但 `roam-end stuck` 3（同一個 66 m 目標，最長 4.6 s），另有 35 次遠目標（85–280 m）無路徑略過；明亮區域連拍：用戶端位置每 0.333 s 一對、每對 1.95 m（約 5.85 m/s），畫面穩定前進；跑步動作被新手圖示擋住，待擁有者看 | `e11-mv1-*` |
| 3 手動優先 | Play-Original 預設不漫遊、不移動玩家；手動走路採用為真、打斷詠唱、停下後繼續；實機修掉 4 輪「沒人操作卻判成手動」（bridge_front 第一版轉送修正無效，p1 後才修好）：誤判 c1 3、c2 1、c3 1、c4 0、p1 1、**c5 0**；**待擁有者實測** | 自檢 40/40、Combat.Checks、test_bridge 56/56 |
| 4 連續 2 分鐘／停頓 ≤ 3.6 s／零取消 | 零取消：c4、c5 是，p1（與 c4 同版本）否；零拒絕：只有 c4（c5 有 1 次 no-request，原因未查）；最長連續 93–118 s（**未達**；c5 加了 `chainSkip` 仍 93.1 s，遠距離無路徑很可能是主因，INFERRED）；停頓最好 5.13 s（**未達**） | `work/e11/accept-e11-*.json` |
| 5 BRD 沒被復活 | 原因：脫戰休息在 WHM 復活詠唱中把 BRD 回滿，復活因目標不再倒地而取消；修正 `field-rest-keeps-raise-v1`，前端把 `actor-revived` 呈現為復活；**只有程式**，沒有直接檢查、未再實機 | e10g 紀錄 |
| 其他 | 同一 diff 作廢的 intent 不送（只有程式）；`StoryChecks` 一個測試先對齊 tick（測試修改，斷言不變） | — |
| 6 PLD／SCH／NIN | 招募成功、三人全程行動（219／89／160）；缺口：隊伍列表 HP 1000 與無職業圖示（SCH、NIN）、SCH／NIN 劍術士外觀、SCH 無小仙女 | `e11-p1-*` |

**工程檢查（不是用戶端證據）：**
- .NET（`work/e11/run-suites.sh work/e11/suites-final all`，Release，`work/e11/suites-final/logs/`）：Combat.Checks 115/115、Runs.Checks 37/37、Domain.Checks 19/19、JobEngine.Checks 55/55、JobQuests.Checks 23/23；JobSim golden 與 `work/engine_jobs/golden.txt` 逐位元組相同（未重產）、rotation 12、roles 26、starters 27 情境 0 失敗。
- Server.Checks（`FFXIV_SERVER_CHECKS_SKIP_WALK=1`，略過 30 分鐘以上的城鎮故事長走；`work/e11/suites-server/logs/run-Server.log`，最後一次 `FieldWorld.cs` 修改之後重建）：91 通過、0 失敗、1 略過。**更正**：suites1 與 suites-final 第一次 Server.Checks 都失敗 3／2 項——`story_route…`（tick 對齊，已改測試）以及 HTTP 主機的 `field_world_http_failure`／`integration_failure`：檢查預設啟動 `src/Reimagined.Server/bin/Release` 的舊 Server（12-05，合併前，不認得 `mitigationTier`）。這是測試環境問題；`run-suites.sh` 現在設 `FFXIV_SERVER_TEST_DLL` 指向同次建置。
- OriginalFront 自檢（實機用的 `work/original-front-build`，含 `chainSkip`）：40/40（`work/e11/selftest-final.txt`）；suites-final 裡的 39/39 是加 `chainSkip` 前的建置。
- Python（最終程式，`work/e11/final-py/`）：test_bridge 56/56、test_charamake 45/45、test_e3 75/75、test_gauge_packets 25/25、test_inventory_packets 72/72、test_level_packets 68/68、test_lobby_b 68/68、test_zone_c 42/42。
- `Play-Original.ps1`、`run_e3.ps1` PowerShell 語法剖析 0 錯誤（沒有實際執行 Play-Original）。
- 以上都是工程檢查，不是用戶端或真人試玩證據。
- 套件執行的副作用：`evidence/jobs/rotation-golden-{thm-blm,roles,starters}.txt` 被重寫（內容與 `work/lane-rules/evidence/jobs/` 逐位元組相同）；`evidence/server-checks-v31.json` 被重寫為這次 SKIP_WALK 的 Server.Checks 結果（91／0／1）。

**下一步：** 選角路徑不自動施法（最優先）；擁有者實測（創角、WASD、自動移動順暢）；連續 2 分鐘：先做遠距離尋路與卡住目標略過（c5 紀錄指向這裡，INFERRED），再考慮戰鬥中移向下一群；手動判斷多跑幾次；非咒術士玩家的熱鍵列與量譜；同伴呈現缺口。

## 2026-12-06 原版用戶端路線 E12：選角路徑不施法的原因、漫遊跨區尋路與連續戰鬥、自動登入 slot 0、登入雜訊回覆

詳細：`docs/original-client-play.md` E12 節；`docs/original-client-charamake.md`「E12 更新」。

| 項目 | 結果 | 證據 |
|---|---|---|
| 1 選角路徑不施法 | **原因（MEASURED，一次改一個變數 a1–a7）**：E11 的測試指令沒帶 `--e3-load`，用戶端沒收到任務清單封包（398／503／682／698）就在載入畫面等約 46 s，進場後對排入的動作 0 次請求；選角紀錄、等級、漫遊、起點都不是原因。E11 的「選角路徑」歸因與「Play-Original 預設很可能不能自動戰鬥」不成立（Play-Original 一直帶 `--e3-load all`）。修正：bridge 模式一律補 `quests,daily`。b1（Lv1、無 `--e3-load`）29 請求 0 拒絕；b3（存檔 Lv6）24 GCD；兩者畫面確認詠唱條。缺口：存檔位置 30 m 內沒有怪，不漫遊時 0 施法（b2） | `evidence/original-client/e12-b1-*`、`e12-b3-*`、`work/e12/accept-e12-a*.json` |
| 2 `-Roam` 連續戰鬥 | 跨區行走圖尋路（`original-front-native-path-v2`）、等待建圖、漫遊高度 35 m、`original-front-continuity-v1`。r4：183.0 s／2.46 s／0 取消／0 拒絕（四項都達到，一次）；f2：182.1 s／**4.49 s（未達）**；g1（最終版本）：196.9 s／0.43 s／0／0，但整場沒走路。f2 的 4.0 s 擊殺後空檔未查明（INFERRED 為計時；已加交戰失敗紀錄）。**不能說穩定達成** | `e12-r4-*`、`e12-g1-*` 畫面；`work/e12/stalls-*.txt` |
| 3 自動登入 slot 0 | `set_last_login.py` 改用戶端設定副本的 LastLogin0/1；l1：設成 slot 1 後仍登入 slot 0（GameLogin 0x…01，MEASURED）；游標由 LastLogin 還原是 INFERRED | `e12-l1-*` 畫面、紀錄 |
| 4 登入雜訊 | 未處理 opcode 各記一次；`--client-replies on`（Play-Original 預設開）回覆 677／386／580／510／646／479；s2：7 個回覆、479 只送 1 次（原本每 10 s 重送）、0 個 UNHANDLED，進場施法正常；只驗證 140 登入 | `e12-s2-*` 畫面 |

**工程檢查（不是用戶端證據）：**
- .NET（`work/e11/run-suites.sh work/e12/suites all`，Release，`work/e12/suites/logs/`）：Combat.Checks 115/115、Runs.Checks 37/37、Domain.Checks 19/19、JobEngine.Checks 55/55、JobQuests.Checks 23/23；Server.Checks（`FFXIV_SERVER_CHECKS_SKIP_WALK=1`）91 通過、0 失敗、1 略過；JobSim golden 與 `work/engine_jobs/golden.txt` 逐位元組相同（未重產）；rotation 12、roles 26、starters 27 情境 0 失敗。
- OriginalFront 自檢 41/41（套件內建置與實機用的 `work/original-front-build` 最終建置各一次；後者含交戰失敗紀錄）。
- Python：test_bridge 56/56、test_charamake 48/48、test_e3 75/75、test_event_packets 91/91、test_gauge_packets 25/25、test_inventory_packets 72/72、test_level_packets 68/68、test_lobby_b 68/68、test_travel_packets OK、test_zone_c 47/47。
- `Play-Original.ps1`、`run_e3.ps1` PowerShell 語法剖析 0 錯誤；Play-Original 本身沒有實際執行（實機都用同參數的 run_e3 鏡像，狀態在 `state/original-client-runs/<run>`）。
- 以上都是工程檢查，不是用戶端或真人試玩證據。套件的副作用：`evidence/jobs/rotation-golden-{thm-blm,roles,starters}.txt` 與 `evidence/server-checks-v31.json` 被重寫。

**下一步：** 擁有者在選角畫面親手點選；有走路的 `-Roam` run 再跑，看 4.0 s 空檔的交戰失敗原因碼；不漫遊時起點附近沒怪的提示；E10-S152 隊伍情境用新版重跑（規則 ④⑤ 對隊伍戰的影響）；城鎮與換區後的 479 回覆。

## 2026-12-06 到 7.3 的內容總表

- 由離線線自台服 7.3 資料表產生：`data/original-client/catalogue/`（duties.json、msq.json、job-quests.json、summary.md、README.md），產生程式在 `work/lane-catalogue/`。僅為資料整理，未經用戶端驗證。
- 主線 1,035 個任務，止於 70909「迎向明日的路標」（7.3）。主線必經副本 98 個：4 人 63、8 人 32、24 人 3（水晶塔）；另有 85 場單人任務戰鬥。
- 用戶端自帶 NPC 隊伍資料（DawnContent）涵蓋 67 個；其餘 31 個（28 個 8 人討伐戰與 3 個 24 人）需由本專案招募的隊友補滿。
- 待查：16 個主線任務有進副本監聽但對不到副本；接取條件值 17 意義不明。

## 2026-12-06 原版用戶端路線 E13：物品線與事件線合併、真實背包與換裝、怪物掉落、城鎮 NPC 與第一個任務循環

詳細：`docs/original-client-play.md` E13 節；`docs/original-client-inventory-packets.md` §5.3；`docs/original-client-event-packets.md` §8a。所有 run 沒有鍵盤／滑鼠輸入；標 TESTAID 的是伺服器端測試輔助，不是驗收遊玩。

| 項目 | 結果 | 證據 |
|---|---|---|
| 合併 | 物品線、事件線（after-items）手動合併，合併前副本 `work/e13/premerge/`；State.cs 同時有 clientInventory 與 clientQuests | 工程檢查 |
| 登入裝備與背包 | 新 THM 與擁有者存檔副本都送出裝備／兵裝庫／背包／金幣，用戶端進場無錯誤；舊存檔物品遷移到背包（MEASURED） | e13-i1b、i2、l1 紀錄 |
| 換裝 | 伺服器端換裝（TESTAID `invtest`）：模型依 420 改變；拒絕不送封包 | 畫面確認 `e13-i3-*` |
| 聊天行 | 751「獲得了「葡萄乾」×5」、750 單件，參數順序確認 | 畫面確認 `e13-i2-*`、`e13-q3-reward-chat-crop.png` |
| 怪物掉落 | 修正前 25 殺 0 掉落（view 排除本 tick 被殺的怪）；修正後 24 殺 16 次掉落行 | 畫面確認 `e13-l3-*` |
| 重登保存 | 陸行鳥套裝、金幣 500 保留 | 畫面確認 `e13-i2b-*` |
| U1 | 用戶端自己放置站立 NPC（沒有 NpcSpawn 也有名字與任務標記） | 畫面確認 `e13-n1-*` |
| U2 | kind 3 NpcSpawn 被接受並畫出 → 會重複；伺服器預設改為不送 | 畫面確認 `e13-q3-u2-*` |
| G7 | PlayerSpawn 後的 398／820 被接受，重登 +1.9 s 顯示追蹤欄 | 畫面確認 `e13-q2-tracker-strip-*` |
| 任務 65881 | 接任→對話（TESTAID）→擊殺計數（真實擊殺，141）→交付（TESTAID）→獎勵入背包、存檔 completed | 畫面確認 `e13-n2-*`、`e13-q2-*`、`e13-q3-*` |
| 擊殺後空檔 | 機制 MEASURED（r1 一次 2.0 s）：同 tick 交戰後才放棄打不到的怪，下次交戰等 2 s 週期；E12 的 4.0 s 是兩次這種情況為 INFERRED；修正為下一 tick 重試 | `work/e13/stalls-e13-r1.txt`、`stalls-e13-r2.txt` |
| `-Roam` 回歸 | r1 174.4 s／2.67 s，r2 178.1 s／2.50 s，都 0 取消 0 拒絕、有走路（2 次，不能說穩定） | 畫面確認 `e13-r1-*` |
| E10-S152 隊伍（1 次，沒看到退步，未驗證通過） | 97.4 s（未達 120）／6.23 s（未達 3.6，走 44 m 到下一群）、0 取消 0 拒絕、WAR 151／WHM 65／BRD 168、0 死亡 | 畫面確認 `e13-s152-*` |

**工程檢查（不是用戶端證據）：** Combat 115/115、Runs 37/37、Domain 19/19、JobEngine 55/55、JobQuests 23/23、Items 53/53、Quests 19/19、golden 逐位元組相同、rotation／roles／starters 0 失敗、OriginalFront 自檢 41/41、Python 15 個測試全過（含新 test_e13_aids 9/9）。**Server.Checks 89/1/1 略過：`integration_failure`（重啟後 55 s 內等不到 intermission）在事件線合併後兩次失敗，合併前的建置同時段重跑 91/0；原因未查明，未修**（詳見 E13 第 6 節）。

**沒做到／缺口：** 玩家點擊 NPC 的 Talk（766）沒有實機，任務步驟由測試輔助推進；用戶端主動的 355 背包操作、背包／角色視窗顯示都要擁有者；任務經驗封包沒送（G8）；`FieldWorld.Reward` 仍另存一份用戶端看不到的物品；howto 位置是 INFERRED；S152 未達 120 s／3.6 s。

**下一步：** 查明並修正 Server.Checks `integration_failure`（事件線合併後）；擁有者照 E13 清單（`docs/original-client-play.md` E13 第 7 節）點一次 NPC 對話與背包；依 766 的實際內容接上 EventStart／EventPlay 對話；任務經驗封包；移除舊 Reward 的第二份庫存；S152 漫遊找下一群的距離。

## 2026-12-07 原版用戶端路線 E14：對外連線、Server.Checks、旅行線合併與實機旅行、背包倒數兩排（Bug A）、以太之晶卡住（Bug B）

詳細：`docs/original-client-play.md` E14 節；`docs/original-client-travel-packets.md` §8。標 TESTAID 的是控制檔測試輔助，不是驗收遊玩。e14-t2／t3 裡的背包與以太之晶操作推定是擁有者在我啟動的視窗裡做的（INFERRED）。

| 項目 | 結果 | 證據 |
|---|---|---|
| 對外連線 | 原因：NVIDIA 行程內 DLL 的憑證撤銷檢查（MEASURED）；記憶體內 hook（net_guard）後 12 次啟動 0 次非迴路連線 | `work/e14/netguard-table.txt` |
| Server.Checks | 原因：`RouteReach.Prewarm` 在領地閘門上阻塞，tick 停 30–56 s；改 TryEnter 後 91/0 | 工程檢查 |
| 舊掉落第二份庫存 | 原版宿主關閉 `LegacyFieldLoot`；z2 存檔 `Career.Inventory` 不再增加（MEASURED） | per-run 存檔 |
| 旅行線合併 | 手動合併，合併前副本 `work/e14/premerge/` | 工程檢查 |
| 換區 140→141→130→140 | 都載入、怪物出現、地圖探索訊息；U-Z1 值 MEASURED；詠唱中換區先送 ACS 700 | 畫面確認 `e14-z2-*`、`e14-t2-*` |
| 傳送 | 金幣不足的拒絕訊息正確；**用戶端沒有學會傳送（Action 5）**，只能 TESTAID 伺服器提交；3 個目的地抵達；傳送費金幣顯示修正後 2,000→1,782 | 畫面確認 `e14-t1-*`、`e14-t2-*`、`e14-t4-*`、`e14-b2-TESTAID-teleport-fee-*` |
| 坐騎 | 814 單獨即可騎上；下坐騎 AC 930＋ACS 915；同乘 U-P1 無法判定；飛行潛水未測 | 畫面確認 `e14-t1-*` |
| MoveTo 跨區 | 用戶端自己送 527，既有 ZoneJump 換區；527 exit_id＝LGB InstanceId | 畫面確認 `e14-t3-TESTAID-walkto-*` |
| Bug A | 原因：容量表 25 格，用戶端是 35／50／25 等（MEASURED 0x8270e0）；修正容量並在拒絕時送兩格真實內容；修正前現象 MEASURED（e14-t2）；**修正後未實機** | `e14-t2-OWNER-bugA-*`；Items 56/56 |
| Bug B | e14-t3 都市傳送網視窗打開、選擇後伺服器只結束事件、之後 55 s 沒有位置更新（MEASURED）；改為 `[4,目的地]` 先結束再傳送、所有其他事件開始回開始＋結束、等規則端 5 s 逾時；e14-b2：開始＋結束後角色能走、同領地都市傳送兩次抵達（TESTAID）；**點擊路徑與「關閉選單後能否動」未實機** | `e14-t3-OWNER-bugB-*`、`e14-b2-TESTAID-*` |
| `-Roam` 回歸 | e14-r1：183.0 s／0.53 s、0 取消 0 拒絕 | 畫面確認 `e14-r1-*` |
| S152 回歸 | 95.7 s／8.63 s 未達（走 47 m 到下一群，MEASURED），0 取消 0 拒絕，同伴 134／75／177 | 畫面確認 `e14-s152-*` |

**工程檢查（不是用戶端證據）：** Combat 115、Runs 37、Domain 19、JobEngine 55、JobQuests 0 失敗、Server 91/0/1 略過、Items 56、Quests 19、Travel 24、golden 逐位元組相同、rotation／roles／starters 0 失敗、自檢 41；Python 17 個測試與 check_travel_data 全過。

**輸入：** 只在 e14-b1、b2 用過（標題列雙擊、兩次遊戲內點擊、一次被中止的 F1）；兩次點擊沒有選中目標，多次動作被「user interrupt」中止，b2 時 LINE 在前景，因此停止。點擊驗證留給擁有者清單（`docs/original-client-play.md` E14 第 8 節）。

**下一步：** 擁有者清單 16–27；查關閉以太之光選單後是否能動；選單後被拒絕的都市傳送要有回應；找傳送技能的解鎖；同乘座位與飛行；S152 走路距離。

## 2026-12-07 原版用戶端路線 E15：不會卡住的保證、傳送／返回解鎖、職業線與劇情線資料合併（實機中途被顯示環境擋下）

細節：`docs/original-client-play.md` E15 節。

**實機（紀錄與記憶體探針，沒有畫面）：** e15-a1–a3（130，TESTAID，無輸入）。MEASURED：PlayerSetup 解鎖位元 1／4 後，伺服器 ACS 203 OK 讓用戶端自己送出傳送 473（id 5），5.0 s 詠唱（探針 cond 27、`am+24=5`）後到達 141；原生佇列 `acs 0x750 1 6` 讓用戶端施放返回（id 6）並回到 130。Conditions 792 的 0x80 設、0x00 清 condition 32（探針）；用戶端 MoveTo 不受 32 影響，所以走路次數不能當釋放證據。被拒的都市傳送會收到 ACS 203 碼 4 與 792。a1–a3 擷圖全黑（螢幕關閉）。

**環境問題：** 為了取得畫面送了一次零位移滑鼠移動（02:34:58）喚醒螢幕；之後顯示輸出變成虛擬顯示器 WinDisc，用戶端連續 4 次跳「DirectX 出現異常錯誤。(10000000)」起不來。因此任務 3 的招募畫面與 CNJ／GLA 自動戰鬥、任務 4 的 S152、任務 5 的 M1–M3 **都沒有實機**。

**合併與改動（工程）：** lane-jobs（SMN／SCH／NIN 表、per-job 同伴外觀、level-health、progression 資料，自檢 `SHEET actions 180`、不一致 0）；近戰站位 2.0／2.6 m（範圍 0 的自身範圍技不算近戰）與 S152 預拉（預設關閉，`OF_PREPULL=1`；code，未實機）；做不完的任務（65866、交付道具的 65839／66155）不提供接任；lane-scenes（522 個場景對應、18 個可玩任務、101 個任務戰鬥檔、開場鏈；Python `QuestPlans` 讀 schema 2）。E15 前半的 C# 改動曾因 CS0122 沒有建置成功（a1–a3 用舊 DLL），已修正。

**工程檢查：** Combat 115、Runs 37、Domain 19、JobEngine 55、JobQuests 0 失敗、Server 91/0/1 略過、Items 56、Quests 19、Travel 24、golden 相同、rotation／roles／starters 0 失敗、自檢 41；Python 19 個測試與 check_travel_data 全部通過。對外連線 7 次啟動 0 次非迴路。

**下一步：** 擁有者開螢幕後重跑 e15-a4／p1／CNJ／GLA／S152／M1；擁有者清單（E15 第 8 節，取代舊清單）；傳送詠唱被打斷時取消伺服器提交；scene_flow 接到 EventFlow。


## 2026-12-07 原版用戶端路線 E16：預設路徑保護、啟動前螢幕檢查、傳送退款與取消、批次實機腳本、SceneRun、副本線合併（全部離線）

細節：`docs/original-client-play.md` E16 節。

**沒有實機：** 本輪沒有啟動用戶端、沒有任何輸入、沒有喚醒螢幕；所有新行為都是 code only, never run live。機器只有虛擬顯示器 WinDisc。

**改動（工程）：** 預設（無 `OF_SCENES_NEW`）時舊 13 個任務整份用 E14 資料（`playable-e14.json`，測試逐位元比對），新任務只提供 69392；遠程站位與 E14 相同（自檢）。`Play-Original.ps1`／`run_e3.ps1` 沒有實體螢幕時以繁中訊息拒絕；`wake_display.py` 停用。傳送到達被拒時退款並還原位置（`TravelRefund`）；CT 204／移動（INFERRED 1.0 m）／換區會取消伺服器 5 s 提交（用戶端真正的打斷封包待量測 T1）。`work/e16/live-batch.ps1`（零輸入批次，只做 dry run）。`OF_SCENES_NEW=1` 時 SceneRun 接上 EventFlow；交付步驟需 `OF_QUEST_ALLOW_HANDOVER=1`（規則端 `hand-over`）。lane-duty 合併在 `OF_DUTY=1` 後面（沙斯塔夏 CFC 4 先做；登記、進入、NPC 補滿 4＝1/1/2、8＝2/2/4、首領、寶箱、離開、返回；副本中凍結原地圖）。/say `recruit pld sch nin` 被丟掉的錯誤已修。

**工程檢查：** Combat 115、Runs 37、Domain 19、JobEngine 55、JobQuests 23、Server 91/0/1 略過、Items 56、Quests 20、Travel 25、Duty 4、自檢 47、golden／rotation／roles／starters 0 失敗；Python 21 個測試與 check_travel_data 20、check_duty_data 72 全部通過；check_enemy_names 0 問題。

**下一步：** 擁有者開螢幕後執行 `work\e16\live-batch.ps1`（E16 第 6 節清單）；量測 T1、M1–M3 與副本封包（導演、門、首領、寶箱、NPC 隊員）。


## 2026-12-07 原版用戶端路線 E17：792 保留伺服器狀態位、飛行／潛水／多人坐騎座位（全部預設關、全部離線）

細節：`docs/original-client-play.md` E17 節。

**沒有實機：** 沒有啟動用戶端、沒有輸入、沒有喚醒螢幕；新行為全是 code only, never run live。

**改動（工程）：** `_conditions_release` 保留位元 47／50／51（預設不設，輸出不變）。`OF_FLIGHT=1`：InitZone 0x10、ACS 165、503 加 66060、PlayerSetup 風脈位元、CT 616 與乘客的 InFlight；解鎖規則改編為主線里程碑（ARR set 19 ← 66060），永不在副本內。`OF_DIVE=1`：UnlockLink 340、599／220 → 474＋937（REF-unverified）、Diving 位元、5 秒安全釋放。`OF_PILLION=1`：0 起算座位、board_steps／alight_steps。量測 1–7 的唯讀探針與批次 f1／f4／f6／f7（只做 dry run）。

**預設不變：** golden（E17 修改前產生）13 項、與 E16 前端並排比對、登入封包逐位元相同（MEASURED，離線）。

**工程檢查：** run-suites 39 行全部 exit 0（Travel 30/30、test_e17_flight 62/62、自檢 47/47）。

**下一步：** 擁有者執行 `live-batch.ps1 -Only f1,f4,f6,f7` 與 E17 第 6 節的量測 8–10；依結果修正潛水回覆與乘客順序；為 3.0 以後的地圖補旅行資料與里程碑。


## 2026-12-07 原版用戶端路線 E18：批次判讀、控制檔競態、隊友 run id、巴哈姆特、衝刺、速度量測（零輸入實機）

細節：`docs/original-client-play.md` E18 節。

**實機（零輸入，TESTAID 控制檔驅動，不是驗收遊玩）：** e18-a4 傳送詠唱條與抵達 PASS；e18-cnj 207.5 s、卡頓 3.04 s PASS；e18-gla FAIL（自動攻擊打死怪後佇列 GCD 失效、「目標在射程之外。」，未修）；e18-s152a 116.6 s／s152b 102.9 s（退步原因已修，120 s 目標未達）；e18-s152c（480 s 視窗）：最長連續戰鬥 275.1 s（PASS ≥120 s）、GCD 卡頓 13.03 s（>3.6 s，FAIL）、0 取消、0 ACS 700、1 次 target-gone 失效、玩家死亡 1、WAR 145／WHM 54／BRD 84 動作；w1／w2 選角與 HUD 顯示 巴哈姆特 PASS；v1 衝刺狀態、飛字、冷卻與加速 PASS。

**速度（MEASURED，141）：** 步行約 6.0–6.3 m/s、衝刺約 8.1 m/s、專屬陸行鳥約 9.0–9.5 m/s；503 加 66260 後坐騎速度不變。飛行／潛水需擁有者操作。

**改動：** drive.py＋`_poll_control` 控制檔舊行判定；`FieldWorlds.AddCompanions` run id 重試；World 4033 巴哈姆特（載入時轉換舊 world 63，不改存檔）；`sprint`（Action 3 冷卻 60 s、Status 50、戰鬥 10 s／非戰鬥 20 s）；TEST AID `OF_TEST_503_EXTRA`；批次新 run。

**工程檢查：** 全部 exit 0（`sh work/e14/run-suites.sh work/e18/suites-final all`，`work/e18/suites-final/logs/summary.txt` 39 行＋done）：Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests、Travel、Duty、selftest 47/47；Python test_*.py 全部（test_bridge 59/59 含衝刺三項、test_e3 77/77、test_lobby_b 68/68、test_zone_c 47/47、test_e17_flight 62/62）。

**下一步：** GLA 近戰意圖換目標與靠近；S152 戰鬥間空檔；q1 站位後重跑；坐騎速度等級來源；擁有者清單（E18 第 5 節）。


## 2026-12-07 原版用戶端路線 E19（中途檢查點）：用戶端請求、近戰走近、物品使用、登出、擁有者測試啟動檔

- 規則端：近戰非 roam 走近、近戰意圖超距丟棄、自動攻擊讓技能；S152 overkill 保留上限 1 s、隊友卡層回位、重播已結束 run 換 id；新訊息 player-target／item-use／status-off（含坦克姿態）／cast-cancel／howto-seen／emote；setlevel 測試輔助（只限實驗存檔）。
- 前端：CT 3/104/105/306/500 與物品 473 type 2、登出 196→550、HowTo 37 B 逐 id；Play-Original.ps1 `-State`；work/e19/Play-OwnerTest.cmd。
- 離線：BUILD OK、SELFTEST 47/47、前端 python 測試全過（test_e19_front 19/19）；.NET Combat/Runs/JobEngine/JobQuests/Domain exit 0，其餘套件（Server、golden 等）在檢查點時仍在跑（work/e19/suites-cp）。
- 零輸入實機：e19-gla 連續戰鬥 217.9 s（最長間隔 8.88 s 未達 3.6 s）；e19-thm 登入施法正常但 141 無 roam 戰鬥短；e19b-own 物品使用被接受並送 835。詳見 docs/original-client-play.md E19 節。
- 已知未做：通用量表編碼器（非 THM/BLM）、天氣、坐騎速度與坐騎清單、q1/m1、OF_DUTY 等開關實機、S152 重跑、職業量表矩陣、文件最終版。下一步：等擁有者點擊結果後繼續 Batch 1。


## 2026-12-08 原版用戶端路線 E19（續）：擁有者點擊回報修正、怪物 HP v2、全職業量表、天氣／坐騎／特性、副本 Director、入會任務

- 擁有者 8 項：Tab 選怪（territory-target＋玩家選擇優先）、商店賣出（容器＋格）、任務接取（65719/65880、instanceId、SwitchTalk、無計畫提示）、食物參數、右鍵取消狀態、下坐騎同步、怪物 HP v2（同級單人擊殺約 9–13 s 實機量測）；以太之光共鳴動作仍缺。
- 新增：gauge_wire.py（21 個量表類別表驅動）、weather_front.py（TC WeatherRate）、坐騎解鎖清單與速度階段連結、特性任務 503 標記、飛行預設開、duty_director.py（ACS 100／834／AC 109／寶箱）。
- 零輸入實機：e19c（15 run）、e19d（6 run），結果 work/e19/batch2-result.md、batch3-result.md；雅雅凱入會對話開啟（e19d-xq1-075.png）、副本「開始！」橫幅（e19d-xdir-090.png）、THM Lv35 量表（e19c-xthm-072.png）。
- 離線：前端 python 測試全過；套件 work/e19/suites-final。
- 下一步：擁有者點擊清單（docs/original-client-play.md E19 續節）、共鳴詠唱封包、量表的特職階段、怪物 HP v3（依等級與配裝）、副本通關畫面確認。


## 2026-12-08 原版用戶端路線 E21：原版 HP／能力值管線、觀測怪物 HP、任務經驗、換職、陣亡耐久、水晶商城合併

### 規則與資料

**HP 與能力值**
- 原版 HP 公式 player-hp-v3：Lv90 白魔截圖向量 3538 通過；Lv50 LevelHP 改用 1400。
- 能力值管線 player-stats-v1（PlayerStatPipeline.cs），輸入：
  - 等級 × 職業係數；
  - 種族；
  - 裝備 BaseParam、HQ；
  - 食物；
  - 特性 技能效果提高 +10%／+30%。
- 管線輸出：
  - HP；
  - 輸出倍率（取代舊的裝備武器倍率，不重複計算）；
  - 物理／魔法受傷倍率；
  - PlayerStats（詠唱速度維持基準值）。

**怪物與經驗**
- 怪物 HP v5：直接用觀測值，F = 1。
- 任務經驗 quest-exp-v1：原版公式，「前往烤餅練兵所」1,040、「逃離中央堡」25,300 與公開數值相符。
- 怪物經驗 ×3：改編，2.0 主線結束等級計算見下。

**其他規則**
- 行會入會解鎖職業、武器換職、陣亡耐久 −2%、Return 900 s 冷卻、OF_PREGRANT（測試輔助）。

**水晶商城**
- 合併內容：
  - ClientStore／StoreHost；
  - store_flow 與前端掛鉤；
  - 啟動修補 B；
  - Store.Checks。
- 擊殺階級改由怪物 HP 推算。
- 寵物換區重送。

### 兩個擁有者目標（計算）

(a) 同等級擊殺時間。條件：觀測 HP，裝備用 recommended 套裝（IC），計入特性。

| 等級 | THM | CNJ |
|---|---|---|
| Lv1 | 3.8 s | 4.2 s |
| Lv10 | 10.0 s | 10.7 s |
| Lv20 | 10.8 s | 11.3 s |
| Lv30 | 16.4 s | 17.3 s |
| Lv40 | 20.9 s | 21.0 s |
| Lv50 | 13.3 s | 14.1 s |

- 離線 pacing（Lv5／Lv10）：6.5–15 s。

(b) 2.0 主線單職業結束等級（三城相同）。
- 經驗來源：
  - 任務 2.02M；
  - 必經副本通關 0.59M；
  - 主線本身要求的約 60 隻討伐。
- 結果 Lv46，未達目標。
- 加怪物經驗 ×3（改編）後：每任務順路打 2 隻 → Lv50；3 隻 → Lv51；4 隻 → Lv53。

### 實機（零輸入）

批次 1–4，結果檔 work/e21/live-batch-result-1..4.md。
- 城內 HP 與野外一致。
- 幻術士入會後，換武器即換職。
- 以太之光共鳴詠唱與習得訊息。
- 傳送網特效。
- 陣亡耐久。
- 商城：
  - 購買收據參數順序正確；
  - 四種解鎖訊息；
  - 第二份拒絕；
  - 寵物召喚與換區重送。
- `store open` 在床外被用戶端拒絕（710 錯誤 0x40）。
- 批次腳本修正：每次 run 清掉所有 OF_* 環境變數。舊版會把 OF_STORE*、OF_AETHERNET_FX 帶到同批次後面的 run。

### 已知失敗與缺口

- 任務場景零輸入 0x35／0x39。
- 開場 181–183 規則沒有地圖資料。
- 三城旅館房間＋床／衣櫥／鈴事件（試穿、髮型、樂譜靠它）。
- DutyHost 不發通關經驗。
- 物理職業傷害特性。
- ItemLevel 上限。
- GCD 不讀詠唱速度。
- 復活確認封包。
- S152。
- 副本實機。

### 下一步

- 擁有者依 work/e21/click-session.md 點擊。
- 補旅館與開場地圖。
- 副本通關經驗。

### E21.3（批次 4–9，2026-12-08）

- 擁有者說明：咒術士同級怪約 4 次詠唱是校準基準，其他職業照公式、裝備與技能加成不調掉。怪物 HP 去掉 E20 kit 係數（直接觀測值）；PacingChecks 改為咒術士 3–6 次、其他職業只標示不合理。`e21_owner_target_a…` 當時如實 FAIL（THM Lv30 9 次、CNJ Lv30–50 10–14 次）；E21.4 抽選取消後用原版技能組重算，THM 在範圍內，檢查 PASS。
- 實機：Lv1 冰結 21 = 公式 20.7；同場傷害上升來自 Roguelike 抽選（E21.4 起抽選已取消）。PlayerStats 在登入與換職後送達（修正 stats 早於 zone 連線被丟掉）。
- 商城第 8 節：頁面注入 P0 MEASURED；開啟 P2 MEASURED 失敗（710 0x40，handler 未註冊）。第 9 節網頁商城：零輸入實機真實 HTTP 購買、遊戲內收據、1269／5282 拒絕 MEASURED；12066 名稱是 TC 資料錯位，改用 Singular。
- 坐騎技能：data/original-client/mounts/mount-actions.json（324 坐騎、60 個有技能）；前端 `_mount_action` 回 Effect＋冷卻；零輸入實機 1／4／233／6 騎乘與 2437／2434／2435 MEASURED（請求形狀 INFERRED）。
- 已知失敗（E21.4 更正）：check_page_hooks 在目前的樹上 31 PASS；PacingChecks 已 PASS。
- 下一步：擁有者點擊（G5–G7、J13–J16）；InclusionShop handler 註冊；LevelMain／DIV Lv1–49 查證。

### E21 待辦（協調者 2026-12-08 追加，防止遺失）

依序：
1. quest-wire P1–P5（狀態位元組優先、去掉 quest 回傳尾兩值、guild join 以 params[0]==1、只在 Yes 前進、報酬選擇）＋P3 注入輔助與測試資料；guild-join-results.json 的 result N 是呼叫序號；E21.1 e21-eq3 的推進改標為 0x35 假推進。P6 任務經驗在城內顯示。
2. ~~Roguelike 抽選：每次選取寫到聊天欄~~ → 擁有者 2026-12-08 取消抽選，E21.4 改為原版技能組（OF_FIELD_DRAFT=1 只供參考）。
3. 能力值：場內升級後 PlayerStats 的 STAT_OVERRIDE（等級不符時失效）。
4. pacing 檢查：改由 pacing 測試以真實技能組量次數，THM 3–6，其他職業依公式 ±容許。
5. 商城價格：work/lane-store-prices（換算 USD×41.67/10 四捨五入×10、最低 10，錨點 $24 坐騎＝1000，implementation_choice）；正常遊玩可得的移出販售；12066 名稱改在 catalogue 產生器處理；重建頁面與 data.json，重跑 Store 測試。
6. 坐騎：travel/mounts.json 的 canFly／座位改依表（duty-mount/verified.md）；坐騎技能 id 與規則技能 id 交集檢查；e21-emact 畫面確認動畫。
7. event-entry：0xb68051 cave 呼叫 0xb45e00 建立 handler（商城 P2、系統選單）；duty：ACS 100 移到 PlayerSpawn 之後；寶箱封包欄位。
8. 商城 host（第 11 節）：store-host 加 proxy sink 鎖、連線紀錄；實機 V1–V5／H1–H2（零輸入下覆蓋層會隱藏）。
9. 復活提示（status 148、CT 200/205）與 S152 導航修補：有界，否則列缺口。
10. 一次實機批次 → 全套件 → 文件 → 交回。


### E21.4（2026-12-08）

- 擁有者設計變更：Roguelike 抽選取消。原版路線的 run 改帶原版技能組（等級＋職業任務，THM Lv1–50 與 TC 表 16 個技能完全一致；CNJ 缺 7571 營救），沒有 offer、沒有自動選、沒有抽選被動；場內升級與完成職業任務立刻學會。AI 隊友相同。
- 移除的偏差：詠唱中 45% 移動（改為移動中斷詠唱）、CNJ ×1.25 輸出係數（預設關）。
- 實機 e21-ekit（MEASURED 零輸入）：無抽選；Lv2 學會火炎並實際施放；傷害不再逐發上升；Lv1–5 怪 2–4 次詠唱；每次升級 PlayerStats 等級相符送出。
- quest-wire P1–P4 套用（P5 原本已是；P6 未做）；測試資料改成真實封包形狀。
- 商城定價：638 件（上架 551），65 件正常遊玩可得的移出，全目錄 163710；Store.Checks 23/23。
- 坐騎 canFly 改為 FlyingCondition ≠ 0；魔導裝甲熱鍵列未換成坐騎列（OPEN）。
- 未做：event-entry cave、副本 ACS 100／寶箱欄位、store-host proxy sink、復活提示、S152、P6、循環規格接入規劃器。
- 詳細：docs/original-client-play.md E21.4。

### E22（2026-12-08）

- 循環規格接入規劃器：derive 規格 → data/jobs/spec-rotations（19 職業）→ SpecRotation.cs。玩家與 AI 同一路徑；`OF_SPEC_ROTATION=0` 回 E21。離線矩陣 9 職業 × Lv1–50（推薦裝）2–11 次、2.5–17.5 s；THM 符合協調者校準。
- 修正：CNJ 營救 7571、THM／BLM 特性只算一次、共用 Action 的技能別名（e22-pgla2 實測插言被拒 8 次）。
- 原版極限技規則（單人 0、輕型 2、滿編 3、只隨時間），野外關閉；副本內極限技 OPEN（副本沒有戰鬥世界、量表封包未知）。
- S152：P1、P1b、P2（3D）、P3、P6、P7、P16 已做，實機未量。
- quest P6：任務完成後城內立即送經驗。
- 實機批次 1（零輸入，起始武器）：THM／CNJ／GLA Lv1–10 擊殺次數與離線一致；Lv20 以上起始武器很慢；畫面全黑（螢幕關閉）。批次 2（OF_TEST_GEAR=level，18 次執行）見 original-client-play.md E22 2b。
- 任務才給的技能（original-quest-lock-v1）：每個職業從 TC Action.UnlockLink 自動上鎖（181 個動作；目錄 58 個能力，其中 20 個新鎖），與 lane-jobquests 151 個一致；原版路線完成的任務（ClientQuests）現在也算；規格條目加 questLock。清單 evidence/jobs/quest-locked-actions.json。缺口：57 個鎖技能的任務在原版路線都還不能玩（playable.json 0 個）。天地人在清單上但目錄還沒有這個能力。
- BLU 暫緩（不在目錄，不能選、不能招募）。
- 副本通關經驗原本被 career-change-during-run 擋住（自我測試發現），改用 GrantDutyClearExperience；award 時送 level 訊息。
- ROG 實機沒有資料（建角拒絕 ROG，符合原版）。
- 自我測試 54/54；全套件通過（test_store_overlay 1 項為 E21 已知視窗量測問題）；JobEngine 55/55、Server pacing 0 failed（含任務鎖檢查）。
- 實機批次 3（每級一次執行）：THM/CNJ/GLA Lv10–50 見 E22 2c；eraise 量到 148 復活提示送出（記錄）。
- 點擊路線：work/e22/click-session.md、work/e22/Play-ClickTest.cmd。
- 詳細：docs/original-client-play.md E22。

### E23（2026-12-08）

- 任務鎖：57 個擋技能的任務在原版路線都還不能玩（44 個有記錄但要任務戰鬥／物件互動／場景分派，13 個沒有記錄）。加過渡規則 OF_QUEST_LOCK_INTERIM（改編，預設開；任務加入 playable.json 就自動恢復鎖），清單 evidence/jobs/quest-lock-interim.json。JobQuests 鎖住列表兩種來源都看。
- 極限技條數修正：輕型 1 條、最終首領第 2 條；滿編 3 條。
- 復活提示改為規則端等待回答，預設開；實機記錄量到提示→到期→拒絕→再提示。
- LNC 連擊：翻譯器支援 combo.step.hitN（TC 連擊前置），實機 LNC Lv20 直刺→開膛槍→貫通刺。
- 節奏 Lv20–40：原因在傷害端（Lv20→40 每點威力傷害 ×2，怪物 HP ×3.8；低等級攻擊力斜率 75 與推薦裝 INFERRED），未調整。實機 300 s 每級：THM Lv30 6.2 下／14.8 s，CNJ Lv30 9 下／20.4 s。
- 研究來源：Garland（無技能、無 HP）、Gamer Escape 技能表與 HP（T3）、青魔教學來源。
- 點擊清單：work/e23/click-session.md、work/e23/Play-ClickTest.cmd（唯一累積清單）。畫面全黑，沒有畫面證據。
- 詳細：docs/original-client-play.md E23。
