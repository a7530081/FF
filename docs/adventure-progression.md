# Safe area, field progression and rewards

## 創角與職業圖鑑

「調整外觀」使用台服創角的臉型四欄、髮型五欄。選定的縮圖有亮藍色邊框，選項名稱保留在提示及讀屏文字。右側外觀面板沿用原生漸層、標題導線與確認圖示，漸層配合右側位置做水平鏡射。正式客戶端以新角色選取臉型 4、捲動至髮型 178，關閉再開後仍定位在同一款，進城存檔與預覽一致。[台服外觀教學](https://www.ffxiv.com.tw/web/intro/guide/game_manual/start/index.html) · [原始節點與材質](../evidence/client/creation/appearance-panel-source.json) · [臉型實拍](../evidence/client/creation/native-face-grid.png) · [髮型實拍](../evidence/client/creation/native-hair-grid.png) · [操作與存檔驗收](../evidence/client/creation/appearance-panel-check.json)

台服創角髮型選單有 1,509 筆族別與性別選項。美容師選單多出 1,338 筆，分別指向 46 個解鎖條件。以「髮型樣式：雷光&冰雪」為例，台服道具 14970 的 ItemAction 939 指向 UnlockLink 303，美容師也接受原季節活動資格。永結同心典禮款由 UnlockLink 228 控制。另有一個只留美容師提示的項目，其台服 Item 46798 名稱及使用動作為空。這些受限髮型均未納入創角清單。每組臉髮相容性會與伺服器規則逐項比對。[髮型取得與原表](../evidence/client/creation/tc-hairstyle-acquisition.json) · [權威組合測試](../evidence/client/creation/hair-eligibility-authority.json) · [官方活動與髮型書說明](https://store.finalfantasyxiv.com/ffxivstore/en-us/product/1176)

挑染可獨立啟閉。台服 human.cmp 第 1 頁提供套在頭髮上的 192 色，第 6 頁提供各色在選單中的顯示色。關閉或讀取舊存檔時沿用原有髮色，啟用後才記錄第二色。野外旁觀者、隊伍名單及重登會得到相同值。[實際建角、進場與重登](../evidence/jobs/archer-opening.json) · [原生色盤解析](../tools/asset_formats/npc_palette.py)

創角服裝的「特職」預覽由台服 CharaMakeClassEquip 的八列提供，透過 ClassJob 指向各起始職業。每列直接指定頭、身、手、腿、腳與主副武器的模型和款式。官方圖 14 顯示劍術士試穿騎士的英騎戰冠與英騎戰甲。弓術士使用詠詩襯衫和月神之弓，巴術士使用喚靈長衫與綠瞳列傳。試穿資料只描述外觀，多個可取得的道具可能共用同一個模型。[台服初學者學堂](https://www.ffxiv.com.tw/web/intro/beginner/page01.html) · [八套部位與款式](../config/characters/job-preview-outfits.json) · [台服原表證據](../evidence/client/creation/tc-job-preview-outfits.json)

髮型取得依台服道具及解鎖編號核對。例如「髮型樣式：冒險者」是物品 13705，使用動作 811 指向解鎖 286，遊戲提示 639 指向美容師。灰機 Wiki 的同一物品也記載使用後到美容師選擇。不同地區的商店、活動時間與價格需分開確認。[台服原表對照](../evidence/client/creation/tc-hairstyle-acquisition.json) · [灰機 Wiki 道具資料](https://ff14.huijiwiki.com/wiki/物品:发型样式：冒险者)

台服初學者學堂列出八個初始職業，分為防護二職、治療一職、近戰進攻二職及遠程進攻三職。圖鑑的八筆起始項目已逐職核對。原作可在選職時預覽特職服裝，已依 CharaMakeClassEquip 接入四個起始職業的試穿按鈕，32 組身分各以四職測試切換與還原，涵蓋 128 組試穿。[跨種族試穿實拍](../evidence/client/creation/job-outfits/races-four-jobs.jpg) · [128 組表單驗收](../evidence/client/creation/job-outfits/checks.json)。原生材質轉換後，四職武器可顯示各自的顏色與紋理。[四職試穿實拍](../evidence/client/creation/job-outfits/four-jobs.jpg)。[台服初學者學堂](https://www.ffxiv.com.tw/web/intro/beginner/page01.html)

挑染取自本機 human.cmp 的 192 格原生色盤。支援挑染的髮材質依原始法線貼圖藍色通道混合髮色及挑染色，關閉後回復單色。實際創角表單以同一角度開關挑染並比較渲染畫面。[挑染近景](../evidence/client/creation/hair-highlights.png) · [實機色彩比對](../evidence/client/creation/highlight-render.json)

台服 CharaMakeType 的 32 列對應八個種族、十六個部族、各兩種性別，共用或分用十八種原生骨架。每列的臉取自 Lobby 238，髮型取自 Lobby 234 及 CharaMakeCustomize。硌獅族髮型另有指定臉型。身高以該部族與性別在 human.cmp 的兩端值換算。創角、外觀更新和存檔會一併記錄種族、部族、性別與模型代碼。早期存檔的 c0101 角色重開仍沿用中原之民男性與原先選項。[台服種族介紹](https://www.ffxiv.com.tw/web/intro/races/index.html) · [各列資料與原始表雜湊](../evidence/client/creation/tc-creation-identities.json) · [建角與存檔回歸](../evidence/client/creation/identity-authority.json)

角色資產轉製後，執行 `tools/job_audit/build_creation_identities.py` 會將通過四職 Godot 渲染的組合寫入正式創角配置。敖龍、硌獅、維埃拉的第二部族部分臉型沿用本族的同一幾何與骨架，另在特定材質使用自己的臉、眼睛、鱗片或毛色。可用 `tools/job_audit/build_clan_materials.py` 從台服安裝檔重建 132 個臉型的對照及 109 份部族替代材質。每份替代材質記錄原始雜湊與引用的貼圖。[創角配置](../config/characters/appearance.json) · [部族模型與材質](../evidence/client/creation/tc-clan-materials.json)

創角預設使用台服 z1c1 以太空間。從 z1c1.lvb 追到 vfx.lgb，再讀取 z1c1_yuka01o.avfx 內嵌模型、UV、頂點透明度、材質色與 ATEX。正式表單顯示星空、兩層以太光帶與足下光盤，可在全身和臉部視角間切換。四層的混色、亮度與流速為本作 Godot 呈現值；其餘粒子、完整發射器時序與原版環境照明仍待比對。重建用 `tools/engine_route/prepare_creation_environment.py`，實際切頁及 GPU 比對用 `tools/engine_route/check_creation_environment.gd`。[來源雜湊](../evidence/client/creation/aetherial-source.json) · [創角實拍](../evidence/client/creation/aetherial-in-game.png) · [臉部視角](../evidence/client/creation/face-camera.png) · [原作以太環境說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/0ed1311044488224fe336cc7af51c138e6a3d3cf)

創角表單使用伺服器可建立的職業與台服 ClassJob 圖鑑。原作八個初始戰鬥職業都在清單內，目前可以咒術士、幻術士、斧術士、弓術士出發。預覽會連動出生城實景、武器及起始技能。左鍵拖曳環繞鏡頭，右鍵轉動角色，滾輪調整觀看距離。「調整外觀」會切到近景，可為全部 32 組角色選擇對應的原生臉與髮型，例如中原之民男性有七張臉與 53 款髮型，另可調整膚色、髮色、瞳色及身高。臉型按鈕使用 CharaMakeType 的原圖，髮型按鈕讀取對應的 CharaMakeCustomize 資料列。[官方創角手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/start/index.html) · [身高來源](../evidence/client/creation/stature.json) · [外觀實拍](../evidence/client/creation/native-face-selection.png) · [縮圖來源](../evidence/client/creation/appearance-portraits.json) · [重選與進城](../evidence/client/archer/entry.json)

職業圖鑑共有 42 項，含八個原作初始職業、一個後續加入行會的雙劍士、22 個戰鬥特職及 11 個製作與採集職業。職業取得門檻和取得後起始等級分開顯示，承接基職等級的轉職另用文字說明。各職業列出玩法變化、原作任務及 NPC；尚未實裝操作的條目可預覽。圖鑑的瀏覽選擇與建角表單獨立，按「選為初始職業」才套用到人物。[逐職資料](../config/jobs/creation-guide.json) · [台服職業圖示](../evidence/client/creation/job-icons.json) · [創角實機驗收](../evidence/client/creation/guide-check.json)

The character creation form previews the starting city associated with the selected class. The server saves the origin with the character. An existing character created before this field was available enters Ul’dah, including a Thaumaturge who has since become a Black Mage. Selecting another character loads that character’s district and start position. The local TerritoryType rows identify Limsa Lominsa (128), Ul’dah (130) and Gridania (132). The compact districts are built from supplied city models, materials, terrain plates and original placement data. The underlying terrain or platform sets the walking height. WASD moves and E opens the nearby contact. Each contact uses a local resident's identity and appearance. The station assignments and commission were authored for this game. [Official character creation manual](https://na.finalfantasyxiv.com/game_manual/start/)

| Starting class | City | Starter equipment |
|---|---|---|
| 咒術士 | 烏爾達哈 | Item 2055 |
| 幻術士 | 格里達尼亞 | 風化牧杖, Item 1995 |
| 弓術士 | 格里達尼亞 | 風化短弓, Item 1889 |
| 斧術士 | 利姆薩・羅敏薩 | 風化戰斧, Item 1749 |

Each district uses its daytime territory music. Local TerritoryType → BGMSituation → BGM rows select 44 for Ul’dah, 6 for Gridania and 25 for Limsa. Source SCD files, decoded SHA-256 values and Vorbis loop points are recorded in `data/jobs/area-audio-sources.json`. The current town presentation uses daylight. Original night and weather transitions remain open.

| City | Quest contact | Equipment contact | Departure contact |
|---|---|---|---|
| 烏爾達哈 | 莫莫蒂 | 扎吉爾斯維爾德 | 艾麗艾諾拉 |
| 格里達尼亞 | 繆恩 | 貝亞坦 | 辛格爾 |
| 利姆薩・羅敏薩 | 巴德龍 | 赫・納恩薩 | 布拉烏托塔 |

The quest contact issues 蛛窟巡查 and accepts the sample. The equipment contact handles inventory and the departure contact displays available routes and their level recommendations. The source positions, original titles, race, clothing and dyes are recorded in `evidence/towns/resident-sources.json`. Walk up and press E to see each resident in their district. The conversation camera uses the actual head bone to frame different heights.

The official game manual describes the quest and NPC indicators used as navigation references. [Official game manual](https://na.finalfantasyxiv.com/game_manual/view/)

## Route levels

`config/dungeons/totorak-study.json` owns the practice route's minimum permanent level 1 and recommended run levels 1, 2 and 4 by encounter. The player can see these before departure. The independent comparison for the original duty is level 24 with sync from level 27. These values are recorded separately because the short practice route currently omits level synchronization and original dungeon traversal. [Official Toto-Rak entry](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/cf7612fa294/)

Windcut Quarry opens at permanent job level 8, with level 9 recommended. It uses two separate areas of the installed Copperbell Mines (TerritoryType 1038). Its authored encounters use line knockback, a safe inner ring, persistent rubble slow and reinforcements. Entry, room bounds, checkpoints and drops come from the selected route on the server. `tools/engine_route/prepare_quarry.py` checks terrain samples across each combat rectangle when building the local district manifests.

## Reward rules

The first nonfinal boss in a Roguelike run offers each player a personal choice. 整備 grants a reroll immediately. 歷練 asks the player to survive the next room and avoid its ground warnings. Success grants another legal draft when a room remains, or 25% of the route's fixed permanent clear XP at settlement when the next boss is the last one. In the quarry that bonus is 1,475 XP. Ordinary tank damage does not break the trial. Other players keep moving, fighting or choosing. The draft and the intermission share space on the right of the screen. A missed decision takes the reroll.

| Source | Result |
|---|---|
| First flower boss | 夜巡皮環 on defeat, equippable at level 1, maximum HP +70 |
| Second guard vine | Each eligible TC body piece has a 35% roll. 永暗, 劫道棉甲 and 苦行者短袍 require level 24. |
| Final boss | One 蛛殼樣本 on defeat |
| Commission turn-in | Consumes one sample and grants 巡徑短靴 once, equippable at level 6, maximum HP +35 |
| 伴星蛛蠍 (first quarry boss) | 50% personal chance for 掠奪耳夾 (4206), level 15, all jobs. |
| 霸星蛛蠍 (final quarry boss) | One pair of level 15 boots for the current job. 強打筒靴 (3786) for Disciples of War or 助手長靴 (3787) for Disciples of Magic. The four class weapons keep their 35% personal roll. |

The quarry reuses items from the first and last Copperbell Mines boss coffers. Its personal drop chances are project settings. The former quarry coat and ring retain their old health bonuses and TC appearances for players who already own them. [Official Copperbell Mines loot](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/619923ac984/) · [TC item rows, icons and equippable jobs](../evidence/jobs/quarry-loot-source.json) · [Four-player loot and legacy save check](../evidence/native-dungeon-weapon-http.json)

Enemy defeats come from the combat authority. The grant has a stable receipt per run, enemy and character, and the deterministic chance roll is independent of the ability draft. Loot is persisted immediately. The settlement lists new rewards, and the career inventory holds validated equipment and quest items. A quest requires acceptance before turn-in. Equipment is checked for ownership, slot and career level, then its health bonus is applied when a new actor enters battle. Armor, boots and earrings can be worn directly or used as collected appearances.

Verification is recorded in `evidence/client/full-run.json` and `evidence/run-checks-v31.json`. Captures `town-entry.png`, `town-quest.png`, `town-route.png` and `town-equipped.png` are from actual play through the client. Additional independent maps, enemy level bands, a broader main story, outfit changes, and human quality review remain part of the full game objective.
