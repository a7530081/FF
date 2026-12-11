# 職業任務、裝備與外觀

### 主手與職業行動

戰鬥從角色實際裝備的主手讀取台服 Item／ClassJobCategory。角色可持有並裝上符合等級的跨職主手；主手適用目前職業時，才能使用該職的戰鬥配置。咒術士與黑魔道士能否共用某把杖，以該道具實際的職業欄決定。空手或不相容時，自動與手動施法共用同一個拒絕判定，不消耗 MP、施法時間或冷卻。隊友採相同判定。試穿與投影只改玩家看到的外觀。[85 件主手對照](../evidence/jobs/weapon-compatibility.json) · [戰鬥回歸](../evidence/combat-checks-v31.json)

## 從行會入門到轉職

創角後向本職行會登記，再完成 Lv5、10、15、20、25、30 課業。原台服委託人、回報對象、等級與日誌文字來自安裝檔。入門以會面完成，後續課業縮編為本人在戰鬥中的有效攻擊或治療。伺服器依施放編號計次，同一次範圍命中多人只計一次。

完成原生起始職的 Lv10 任務可加入其他行會，兵裝開放永久保存。同一角色可向其他可玩基職行會登記，領取該行會的原生武器並從 Lv1 練起。接著能在城鎮切換已學職業，保留各自等級、慣用武器及角色最初的出生城市。[官方兵裝系統開放說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/fadf2b32981eb251c1d852a50cd25e9c20c4849c/)

| 可進階職業 | Lv30 任務 | 委託人 → 回報人 | 原台服職業證 |
| --- | --- | --- | --- |
| 咒術士 → 黑魔道士 | 66609《罪人的低語，命運的神諭》 | 雅雅凱 → 菈菈伊 | Item 4548 |
| 幻術士 → 白魔道士 | 66615《偉人的後繼者》 | 艾・斯密・雅恩 → 拉雅・奧・神納 | Item 4547 |
| 斧術士 → 戰士 | 66585《責任與使命》 | 威爾恩茲恩 → 居里斯・高吉 | Item 4544 |
| 弓術士 → 吟遊詩人 | 66621《詩與弓交織的旋律》 | 呂西安娜 → 讓泰爾 | Item 4546 |

四項皆要求原基職 Lv30、完成其 Lv30 課業及主線 66049《青葉的思考》。黑魔、白魔及戰士各有一場個人固定試煉，使用原地區及代表敵人。先接任，再擊倒目標、結算並向回報人交付。白魔可施放中療傷及神速詠唱，戰士可接暴風斬並在連擊恢復生命。[黑魔任務](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/eec832efc26/) · [白魔任務](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e3eba90aefc/) · [戰士任務](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/75e8ccec1f4/)

弓術士完成 65612《毫無迷惘的眼瞳》後，可向呂西安娜接任。依原日誌順序拜訪讓泰爾、拜訪普庫諾・珀奇、調查被盜的貨箱取得任務道具 2000813，再出示護身符並回報讓泰爾。每一步與持有道具均存檔。交付後可用原弓進入吟遊詩人構築，Lv30 直接取得賢者的敘事謠。舊版已永久取得資格的角色也可在城鎮切換吟遊詩人。[官方任務](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e8c7133b92a/) · [台服表格與位置](../evidence/jobs/bard-promotion-source.json) · [實際進場與重登紀錄](../evidence/jobs/bard-promotion-http.json)

吟遊詩人 Lv35 可從讓泰爾接《弓兵的戰歌》（66622）。在日誌前往東拉諾西亞接雨草樹林的指定地點後，可開始個人試煉。三隻徘徊之魂各依原始出生位置、模型、材質與比例出現。本作將這場野外討伐安排為三段單人戰鬥，生命與攻擊時序採本作設定。擊敗三隻並結算後須回報讓泰爾，從下一場戰鬥起可使用「光陰神的禮讚凱歌」。Lv45「死亡箭雨」屬於後續任務《罪孽深重的愚者》（66624）。[原生資料與位置](../evidence/jobs/bard-35-source.json) · [實際接任、交付與重登](../evidence/jobs/bard-35-http.json) · [日誌實拍](../evidence/client/bard/lesson-35/journal.png) · [接雨草樹林實拍](../evidence/client/bard/lesson-35/raincatcher-gully.png) · [台服職業指南](https://www.ffxiv.com.tw/web/intro/guide/battle/bard/) · [官方任務資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/c765d0b251b/)

安裝檔 ClassJob 指出 22 個有正式解鎖任務的戰鬥職業。其餘 18 個可從實際委託人修習、完成資格課業、向正確對象交付並永久收藏職業證。戰鬥動作與流派仍待實作。巴術士的學習進度可銜接召喚及學者。資料片直開職以目前戰鬥職業的等級及對應招募任務判定。

白魔道士《偉人的後繼者》的守護大樹召喚魔物。台服 QuestBattle 75 的怪物配置對應 Level 4293124、BNpcBase 1674 和 ModelChara 22。這隻紫色的禍蛛蠍使用原裝 m0001/b0003、材質 1、比例 2.5 及 cbbm_atk1 攻擊動作。戰鬥資料記錄的 Banemite 在台服名稱表 11、461 兩列皆為「禍蛛蠍」。[任務資料](https://ffxiv.gamerescape.com/wiki/Seer_Folly)

## 轉職後一起進副本

隊長向城鎮的副本引路人選擇路線和流派。進場後在「戰術設定」按「複製隊伍碼」。隊友可在自己城鎮的引路人處按「加入現有隊伍」，貼上隊伍碼，選擇本職流派，再按「加入隊伍」。兩人須連到同一個遊戲服務，並各自符合該副本的入場等級。職業轉職試煉仍須本人單獨完成。

兩個獨立的 Godot 視窗實際走到各自的引路人處。戰士進入風切採石場後複製隊伍碼；白魔在格里達尼亞貼上，加入後雙方均顯示同一場遭遇戰及兩位玩家。[雙客戶端驗收](../evidence/client/party-invitation/check.json) · [戰士複製隊伍碼](../evidence/client/party-invitation/leader-copied.png) · [白魔加入櫃檯](../evidence/client/party-invitation/guest-counter.png) · [白魔進場後的小隊列表](../evidence/client/party-invitation/guest-party.png)

斧術士從永久 Lv10 起習得超壓斧，轉為戰士後保留。此戰技瞬發，和其他戰技共用 2.5 秒冷卻。即使已選定較遠的敵人，也會以自己為圓心打擊 5 公尺內可見的敵人，每隻威力 110。原作技能說明標示提升仇恨，本作採傷害的五倍，再套用守護的十倍倍率。技能列使用台服 Action 41 的圖示 254。[台服戰士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/) · [本機原始欄位、圖示及雜湊](../evidence/combat/overpower-source.json)

三個獨立測試角色從原委託人接任、通過個人試煉、交付並裝備職業證，再組成戰士、白魔道士及黑魔道士三人隊伍。三人通過風切採石場並分別結算。戰士保留東側小蠍為目前目標，同一擊超壓斧對前哨和西側小蠍各造成 110 傷害。白魔的中療傷確實恢復戰士的生命，黑魔則命中前哨。測試只預置三條基職的 Lv30 修業與主線前置。[正常 Release 服務紀錄](../evidence/job-quests-http.json) · [同一擊的原始事件和座標](../evidence/combat/overpower-events.json)

## 任務獎勵

目前獎勵表與 117 筆職業任務、59 筆代表主線逐筆對齊。讀台服 Quest 的固定獎勵和五個候選格，保存 Item ID、數量、優質狀態、染色及金幣。玩家交任即得固定獎，能在裝備整備處為每份待領報酬挑一項。舊角色首次載入會補領已完成任務的固定獎與選擇權，依任務編號去重。

例如咒術士 Lv5《迫近之危》固定給 Item 2106 獸骨長杖，再從五個原生獎項擇一。選草布寬邊帽會保存 Item 2655 與染色 5。烏爾達哈開場及出使任務合計發 389 金幣，第二項任務另發一件 Item 6213。背包保存來源道具與數量，未實作使用行為的消耗品和裝備箱目前可持有。

## 首領掉落的武器

每名真人玩家擊倒下列尾王時獨立判定一次，依當場職業抽對應的武器，機率為本作設定的 35%。共同職業的基職及進階職使用同一把。原物品的使用等級照台服資料執行，較早通關的角色能先收藏。原有飾品、防具及任務素材照原規則獨立結算。

| 本作路線及尾王 | 斧術士／戰士 | 幻術士／白魔道士 | 咒術士／黑魔道士 | 弓術士／吟遊詩人 |
| --- | --- | --- | --- | --- |
| 風切採石場・霸星蛛蠍，取材自銅鈴銅山，武器 Lv15／物品等級 17 | [掠奪戰斧 31422](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/5f7dabb051d/) | [掠奪牧杖 31426](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/f9c3d4461aa/) | [掠奪長杖 31427](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/9158fb469f0/) | [掠奪短弓 31424](https://eu.finalfantasyxiv.com/lodestone/playguide/db/item/bbe9ccc8043/) |
| 托托・拉克千獄・霸星蛛蠍，武器 Lv24／物品等級 26 | [榆王牙 1768](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/963f020f7da/) | [假面太陽 2013](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/2fd0b9a4263/) | [金羊長杖 2117](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/e7dd53e089e/) | [夜梟之弓 1907](https://na.finalfantasyxiv.com/lodestone/playguide/db/item/ed95c6f02e1/) |

尾王武器名單與原副本寶箱核對。風切採石場的霸星蛛蠍使用本作改編的首領機制，沿用銅鈴銅山的原生武器掉落。千獄採霸星蛛蠍原有的尾王武器。伺服器用該角色、當局、敵人及道具組合決定擲骰，重連和重送不會刷新結果。[銅鈴銅山寶箱清單](https://ffxiv.consolegameswiki.com/wiki/Copperbell_Mines) · [千獄寶箱清單](https://ffxiv.consolegameswiki.com/wiki/The_Thousand_Maws_of_Toto-Rak)

千獄第二隻豹尾花使用台服 Item 3093–3095 的身體防具掉落。三件都是穿戴等級 24、物品等級 26，職業相容性、物防、魔防、圖示和模型來自各自的 Item 列。多人結算會把取得的防具加入角色裝備與外觀收藏。採石場的掠奪耳夾、強打筒靴、助手長靴與三件千獄防具皆已為 32 種可選角色外觀打包。實拍使用一種體型，其他體型核對模型與掛接檔案。[副本資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/cf7612fa294/) · [實際穿戴](../evidence/client/dungeon-armor/three-chestpieces.png) · [模型覆蓋紀錄](../evidence/client/dungeon-armor/body-coverage.json)

## 實際穿戴

每件原裝備依台服 Item 的 ClassJobCategory、LevelEquip 和 EquipSlotCategory 追溯職業、等級及占用部位。本作允許裝上已持有、符合現職等級的異職主手。交給職業戰鬥系統的武器性能及招式資格另查該主手的原生職業清單。穿戴異職武器會保留現職和已取得的職業資格。防具與外觀投影仍檢查原生職業及等級；超等掉落可以收藏，到達永久職業等級才可穿戴。[85 把主手與四職起始武器的原表](../evidence/jobs/weapon-compatibility.json)

角色分別記住每個養成職業最近裝上的武器。同一基職與其進階職共用這份選擇，另學其他職業、換回、關閉服務再開都能還原。舊隊伍讀檔時，若伺服器建立的 AI 隊友已在副本中且主手欄空缺，會補上當職起始武器。玩家可在裝備欄自行選用已取得的主手。

合用武器超過基準性能 8 的每一點增加本作直接攻擊與治療威力 1%。耐力轉換為生命。物防與魔防分別作用於敵方傷害類型，未分類的地面與持續傷害取兩種減傷倍率的平均，單屬性減傷上限 40%。這些係數是本作戰鬥平衡。

實體外觀從台服 Item.ModelMain 對回 MDL 與 IMC，再取得 MTRL、材質、屬性遮罩、必要的附加骨架及染色。戰鬥和城鎮共用角色裝備，武器接手部骨骼，衣物重新綁到人物骨架。領到可收藏物品時即登錄其外觀，衣櫃可套用與取消，仍保留實際穿戴物的戰鬥數值。原創副本道具的外形另借用類似的台服原模型。

可重建的來源、實測紀錄和畫面位於以下相對路徑。

| 檔案 | 內容 |
| --- | --- |
| `evidence/jobs/job-quest-sources.json`、`evidence/jobs/promotion-trials.json` | 任務資料、腳本雜湊、試煉地點與敵人模型 |
| `evidence/jobs/quest-reward-sources.json`、`evidence/jobs/quest-gear-conversion.json` | 台服欄位、每件模型與變體 |
| `evidence/job-quest-journeys.json`、`evidence/job-quests-http.json` | 全職資格及三場獨立 HTTP 試煉 |
| `evidence/native-dungeon-weapon-http.json` | 實際隊伍通關兩個副本、六把尾王掉裝 |
| `evidence/client/quest-gear-render.json`、`evidence/client/quest-gear-before-after.png` | 全部已轉換外觀逐件綁定 GPU 驗收及換裝對照 |

## 非本職主手

在城鎮裝備櫃台選擇其他職業的主手時，按鈕會先顯示「裝備後將暫停目前職業的技能」。進入戰鬥後，血量旁的 AUTO 保留玩家設定，啟用時顯示等候武器的黃燈。技能列與戰術選單讀取戰鬥快照的 `jobWeaponReady`，並在不相容時顯示職業名稱及換裝提示。選敵、移動和跳躍仍可使用。換回本職武器後，系統依技能原有的冷卻與觸發條件恢復施放。這是本作允許跨職持械的設計。

玩家以同一名弓術士在櫃台換上風化牧杖、進入副本、結算後換回風化短弓，再於下一場以熱鍵列觸發原始動作 97。測試只預先授予這名角色第二把武器。裝備選擇、拒絕原因與攻擊均經過正式服務。[副本與 HTTP 驗收](../evidence/client/weapon-requirement/check.json) · [手動技能鎖定畫面](../evidence/client/weapon-requirement/manual-disabled.png) · [恢復射擊畫面](../evidence/client/weapon-requirement/bow-restored.png)

## 本輪驗收

正常 Release 伺服器執行兩場原設定副本，六名隔離 Lv30 測試角色組成兩支三人隊伍。兩個尾王均成功擊殺，六人各拿到自己職業對應的原武器一件，並在結算後實際完成背包登錄、收藏、裝備。此驗收選用會命中 35% 區間的測試操作編號，以逐一覆蓋六個獎項。它驗證發獎路徑，實測次數不足以估算長期掉率。

另逐條完成 22 個職業資格並重載個人存檔，三項進階試煉以正常 HTTP 進場、擊殺、結算、交付與再次出戰。裝備測試涵蓋五選一、重送、職業限制、跨職回到原武器及舊角色補發。顯示卡逐件掛載 243 個可穿外觀，含六把尾王武器；原生 230 種物品圖示轉檔完成。裝備選單對五個候選獎項正常顯示原圖，發出領獎、穿戴與套外觀指令。

本輪採目前已支援的 c0101 人物骨架。野外素材與任務獎勵可持有，其使用效果按個別實作支援。副本首領僅加入表列的六把武器，尚未重建完整原作寶箱、隨機詞條、所有防具和其他職業的武器獎池。職業試煉為縮編內容，其餘資格課業及三項進階職的後續職業劇情、全套高等技能仍待開發。


Chain data per class/job and runnable counts: docs/job-quests.md.
