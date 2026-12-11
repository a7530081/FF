# 台服原作查證與系統實作規範

適用於 FFXIV Reimagined V3.1。這份索引用來找到各系統的行為依據、實作位置與驗收案例。台服安裝版本以 campaign.json 的 installedBuild 為準，目前精選主線資料覆蓋到 7.3。各項功能的完成度與缺口查閱 [tasks.md](tasks.md) 和 [progress.md](progress.md)。

## 每次新增功能時

挑選素材前應能回答它原屬於哪個對象，以及原作在哪個事件使用它。怪物以該任務或副本的配置核對 BNpcName、BNpcBase 和模型材質；玩家會看到的名稱逐字取自台服。技能特效與聲音則追查技能的動作時間軸和觸發點。尚缺對應關係時，把缺口留在該系統文件。採石場這類跨副本重組的玩法要在遊戲入口標明改編。[可玩怪物逐筆對照](../evidence/enemies/tc-display-names.json)

1. 先找下表對應的系統文件與相同類型的實機案例。確認功能在原作中的適用版本、PvE 或 PvP、角色條件、地區、操作設定與例外。把「何時可以、何時不行、結束後變成什麼狀態」寫成可測條件。
2. 用台服官方指南查玩家看得到的行為，用本機資料列、時間軸、圖示與音軌確認精確對應。操作摘要沒有說明二次按鍵時，進一步查遊戲內設定文字。客戶端無法說明的伺服器時序，用相符版本的實機紀錄查證並記下出處與時間點。
3. 在所屬系統文件留下三項資訊：已查明的原作行為及適用範圍、V3.1 刻意修改的規則及理由、待查的條件及下一個可驗證步驟。在 manifest 維護 ID、來源路徑和雜湊；其他文件連回去即可。
4. 同一項任務完成規則、操作、適用素材、取消與重入。以玩家實際入口測一個正常案例和最容易誤判的反例。對多人可見的狀態另測隊友視角，對永久資料另測讀檔。變更共用規則時，重跑引用它的案例。來源版本或素材雜湊都相同時，沿用既有查證與轉換結果。

## 系統入口與驗收

要從網站或安裝檔找資料，可先依功能查[常用來源與已核對案例](research-sources.md)。有結論的條目連回台服表、素材路徑或實測；同一物件在不同地區使用不同譯名時，以資料列編號交叉搜尋。遇到版本差異，將兩個版本與影響記在該系統的文件。

| 系統 | 實作前應確定的規則 | 代表性驗收與既有文件 |
|---|---|---|
| 隊伍職責與玩家循環 | 逐招核對職業、前置、連擊與資源，另記威脅轉移、補師支援距離及當下要中斷循環的條件。 | 坦克帶怪、接回脫隊敵人、首領朝向及戰士低血連擊見[職業戰術](auto-combat-v31.md#坦克帶怪與收隊)。[換職後同伴保留與補位](../evidence/combat/companion-roles-field.json) |
| 捏角、髮型與美容師 | 初始選項追 CharaMakeType，後天取得追 HairMakeType、CharaMakeCustomize 和 ItemAction。依部族、性別、臉型取得有效組合；材質與色票另追 human.cmp。 | 換族、換臉後核對髮型。開關挑染後檢查近景、隊友與讀檔。美容師開放任務與髮型書的使用條件分開測。[外觀與美容師](adventure-progression.md) · [取得規則](../evidence/client/creation/tc-hairstyle-acquisition.json) · [挑染實測](../evidence/client/creation/highlight-render.json) |
| 選職時預覽特職套裝 | CharaMakeClassEquip 以基礎職業指向預覽用的主副手與五個防具部位；同外形物品可能有多個 ID。 | 切換種族、職業及預覽模式後核對模型。正式建角仍只取得該職起始裝備。[八職試穿來源](../config/characters/job-preview-outfits.json) · [台服官方選職範例](https://www.ffxiv.com.tw/web/intro/beginner/page01.html) |
| 建角、出生城與居民 | 台服 ClassJob 對照職能、初始武器、行會與任務。分別保存解鎖門檻、取得後等級及是否承接基職等級。圖鑑與可建立資格各有來源。NPC 外觀、裝備、位置各自追溯。 | 選擇初始職業後預覽相應角色與城鎮；點選後期特職只改圖鑑，提交建角仍由權威驗證。進城、重選及隊友視角核對保存後的外觀。[創角規範](adventure-progression.md) · [42 項檢查](../evidence/client/creation/guide-check.json) · [多人外觀與出生城](../evidence/client/town-origins.json) |
| 移動、坐騎與傳送 | 分開判斷角色進度、地區風脈、載具能力、駕駛席和操作設定。潛水須核對劇情事件及可潛水域。 | 單按跳、跳中再按起飛、鎖飛區、空中乘客、傳送後狀態各測一次。[坐騎配套](presentation-requirements.md) · [跳躍與起飛實測](../evidence/client/movement/jump-check.json) · [各區飛行解鎖實測](../evidence/client/field/flight-progression.json) |
| 主線、轉職、任務與過場 | 逐任務核對版本、前置、發布與交付 NPC、事件順序、獎勵及開放能力的確切步驟。壓縮劇情時記下保留的關鍵事件。 | 在領取、劇情中、交付後分別驗證解鎖；跳過過場與重登仍能續行。[主線資料](../config/story/campaign.json) · [職業任務](job-quests-and-equipment.md) |
| 職業、技能與量譜 | 區分 PvE、PvP、特性、職能技能與極限爆發。核對升級替代、資源、充能、射程、施放對象、取消，以及量譜顯示時機。 | 黑魔紋施放、離開圓心、重置、返回與到期，要在同一場戰鬥接續測。[職業稽核](skill-audit-v31.md) · [技能演出](skill-vfx-reference.md) |
| 選取、仇恨、治療與狀態 | 區分當前目標、敵方目標、敵群連結、仇恨排名與實際命中；明訂單人與組隊的可選治療對象。 | 切換目標、滿血與有效治療、坦克奪回仇恨、束縛到期；同步檢查敵人行為與 HUD。[指示線](target-lines.md) · [自動施法](auto-combat-v31.md) |
| 永久養成、裝備與掉落 | 職業等級、轉職資格、裝備條件、任務獎勵和副本結算分開保存。原表只證實物品存在時，掉率與獲取途徑另查。 | 完成任務、獲得物品、換職、結算、重試及重讀存檔，獎勵只發一次。[裝備與任務](job-quests-and-equipment.md) · [成長系統](run-system-v31.md) |
| 局內構築、升級與自動循環 | 以 V3.1 定義卡池、權重、進化、被動和流派策略；原作資料支援技能關係與職業特色。記錄每個自行設計的數值。 | 檢查前置、互斥、替換與資源；同一套規則覆蓋單體、敵群、低血量及混合隊伍。[局內規則](run-system-v31.md) · [自動戰鬥](auto-combat-v31.md) |
| 地區、野怪、怪潮與 F.A.T.E. | 核對地區、推薦等級、物種、原生模型、接戰條件及刷新。為本作設計的波次與選用原作招式的演練各自標示。 | 出城接敵、關閉自動戰鬥、換目標、返回地區、領取掉落。[野外怪潮](field-hordes.md) |
| 副本、討伐、高難與深層迷宮 | 各副本逐一核對進入條件、職能、人數、場地、階段、首領技能、全滅重試與掉落。死者宮殿另外核對起始樓層、專用裝備、魔陶器、隊伍存檔。 | 從入口到結算，包含至少一次機制失敗。高難固定構築與 Roguelike 構築分開測。[高難實戰規範與絕究極範例](high-end-encounters.md) · [托托・拉克](totorak-reference.md) · [深層迷宮官方指南](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/deepdungeon/index.html) |
| 單人、AI 與多人 | 原作劇情輔助器逐副本列可用同伴，新生支援副本使用固定成員。V3.1 另提供真人、AI 混合與一致的技能資源規則。 | 用同一場景測玩家加 AI、全真人與混合隊伍，確認選卡期間隊友能行動，以及隊長、斷線、重入與結算歸屬。[權威與存檔](server-v31.md) · [台服劇情輔助器](https://www.ffxiv.com.tw/web/intro/guide/game_manual/dutysupport/index.html) |
| HUD、模型、動作、音樂與音效 | 依台服圖集與原生資產找實際狀態和掛點。配樂要區分區域、子區域、坐騎、普通戰、首領與勝利；一次性音效檢查重播。 | 從玩法觸發再離開；驗證資產、時序、聲音輸出與清理。新資產格式記入同一工具。[演出製作](presentation-requirements.md) · [副本音樂](dungeon-audio.md) · [材質](material-fidelity.md) |
| 其他原作系統 | 製作採集、住宅、金碟、社交與 PvP 有各自的原作條件。被 V3.1 任務引用時，先定位具體功能、版本與資料列，再決定採用範圍。 | 目前此列提供調查入口，逐項實作與驗收待排程。[台服遊戲指南](https://www.ffxiv.com.tw/web/intro/guide/) · [製作採集指南](https://www.ffxiv.com.tw/web/intro/guide/crafting_gathering/) |

## 台服介面與視窗對照

下次製作視窗可從[台服遊戲畫面導覽](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html)中同名的小節查操作與開放條件。素材綁定採本機資料列與圖集，官方圖片用來核對畫面。現有入口與仍需接入的互動如下。

| 手冊中的視窗 | 本作入口與驗收 |
|---|---|
| 角色、兵裝庫、物品 | 城鎮裝備整備。部位頁籤沿用 ArmouryBoard 的標記，實際裝備另查 Item.iconId。機工士的主手分類使用共用標記，所持白鋼步槍保留槍械原圖。背包保留堆疊數。[部位實拍](../evidence/client/collection-windows/armoury-slot-menu.png) · [步槍實拍](../evidence/client/collection-windows/armoury-machinist-weapon.png) |
| 日誌、主線導覽、任務情報 | J 開日誌，查主線、職業、已完成紀錄及報酬。物品預覽按 Quest 的固定、任選及數量分組。手冊中的主線下一步與任務追蹤有不同用途；未來接地圖時要實測點目的地開啟相符區域。[報酬實拍](../evidence/client/collection-windows/quest-rewards.png) |
| 坐騎一覽、坐騎速度、風脈泉 | 野外 M 開坐騎一覽，依現有解鎖顯示 Mount 圖示，可直接召喚。坐騎速度與風脈泉另按地區查詢，目前這兩份原作清單仍待接入。[坐騎一覽實拍](../evidence/client/collection-windows/mount-guide.png) |
| 導向地圖、地圖、傳送 | 導向地圖應顯示面向與附近標記，點擊可開完整區域圖。傳送要依已造訪據點與可用目的地決定。後續需核對區域樓層、地圖座標與目的地，不從場景截圖推定地圖標記。 |
| 訊息欄、狀態資訊 | 一般通知、戰鬥結果和劇情對話依用途查閱；有時限的強弱化狀態核對狀態圖示與剩餘時間。將後續介面分別綁定實際事件、Status 資料及伺服器到期時間。 |
| 任務搜尋器、劇情輔助器 | 核對副本名稱、進入條件與可用 NPC。從選定副本、編成、入場到退出測同一份隊伍，保留本作固定構築與 Roguelike 構築之分。 |

## 實作順序

台服 Action 4「坐騎」的 Cast100ms 為 10。野外召喚開始後，伺服器向同區玩家同步坐騎編號、開始與完成時間，滿 60 個伺服器刻度才切換為騎乘；期間可行走。已用兩個獨立帳號核對移動呼叫、重複請求、完成前拒絕上車與完成後乘客座位。本作取消召喚、離場及交戰均清除尚未完成的呼叫。新增坐騎時，另追駕駛與各乘客的原生座位動作；官方指明部分坐騎沒有 7.3 新增的上座演出。[7.2 移動召喚](https://na.finalfantasyxiv.com/lodestone/topics/detail/3c4910f373e497acd3428c37f6358e341e4cc06d/) · [7.3 上座動畫](https://na.finalfantasyxiv.com/lodestone/topics/detail/c04405c6cbe8519a0b6c8aa5e4d88a5d447419c9/) · [召喚與同區觀察紀錄](../evidence/travel/mount-call-authority.json)

坐騎動作依騎手的原生骨架及座位載入。四種坐騎、九個座位已對 18 種身體骨架檢查上下車與動作切換。特定體型缺該座位專屬 PAP 時，使用相同座位的共用動作，依目標骨架的原始姿勢與骨長轉換。坐騎縮放以駕駛的體型查 MountCustomize，乘客保留自己的身高。騎乘姿態與衣物穿插仍需逐款畫面比對。[各體型原生縮放](../config/travel/mount-body-scales.json) · [162 組座位驗收](../evidence/travel/race-rider-motion.json)

### 外圍系統的本機資料入口

下列 EXH 已在同一份台服安裝中確認存在。這張表記錄之後從哪裡查，以及需要額外核對的行為；資料表存在只代表可以開始追資料列。

| 類別 | 先查台服表 | 納入玩法時要確認 |
|---|---|---|
| 生產、採集、釣魚 | Recipe、GatheringPoint、FishParameter | 配方和採集點解鎖、道具產出、地圖、天候與時間條件。 |
| 住宅、社交、收藏 | HousingFurniture、Emote、Companion、Orchestrion、Achievement | 擺放限制、動作可用狀態、收藏取得與角色保存。 |
| 金碟與休閒競技 | GoldSaucerTextData、TripleTriadCard、ChocoboRaceAbility | 每種活動獨立的參加條件、規則、計分與獎勵。 |
| PvP | PvPAction、Frontline | 模式、玩家同步規則及專用技能；技能 ID 與 PvE 稽核分開記錄。 |
| 其他地圖與內容開放 | ContentFinderCondition、DeepDungeon、Aetheryte、WeatherRate | 該內容入口、地區傳送、環境條件、隊伍規模與進度歸屬。 |

排程沿用 V3.1 任務圖。先讓原始資產、運動與戰鬥事件可觀察，再以咒術士／黑魔道士走通永久養成、進本、局內構築、首領戰與結算。坦克與補師沿用同一套規則驗證後，再擴充更多職業、版本與副本。新任務引用既有規則時，只查新增差異；例如新增一隻雙座坐騎，先核對該隻的原始座骨、跳躍、變形與音軌，飛行區域解鎖直接沿用共用系統。

## 已查出會改變實作的差異

- **按鍵與角色設定。** 台服 Addon 7645–7647 分別是飛行操作類型、自動與手動說明。本作依玩家偏好預設手動；角色選自動後，當地飛行條件仍然有效。[本機設定文字](../evidence/travel/mount-catalog.json) · [官方操作與設定差異](https://jp.finalfantasyxiv.com/lodestone/topics/detail/8fe819184fa9f441fe018c134584e3bd75a7a4d1)
- **任務進行中就可能解鎖。** 紅蓮任務 68020 的台服事件文字在交付之前已要求玩家潛入海底。後續開放紅玉海時，驗收要從接受算盤的法術開始。[任務來源與原文](../evidence/travel/mount-catalog.json)
- **副本條件與小隊規則。** 小隊上限與副本入場人數是兩個條件。死者宮殿固定隊伍允許 1–4 人自由職能；托托・拉克則另查自身副本。建立新副本時引用其原始條件。[台服組隊手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/pp/index.html) · [死者宮殿固定隊伍](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/deepdungeon/index.html)
- **同區可能有不同配樂。** 西薩納蘭的頂層日間曲欄不足以還原目前野外；所用地塊落在原生 LGB 音樂區域 4083551，該區域另指向 BGM 47。擴大可走範圍時，重驗邊界、區域優先序與晝夜狀態。[來源及空間資料](../data/jobs/area-audio-sources.json)
