# 台服精選主線與戰鬥

目前資料對應安裝版 `2026.11.05.0000.0000`。主線從三城開場到 7.3《迎向明日的路標》。`config/story/campaign.json` 保存台服任務列、職業等級、任務委託與交還對象、原始前置和能對到本機 CUTB 的過場。首城分流後，各職業共同走同一條精選主線。每段的目標說明會指出需要完成的本作戰鬥。

## 重建

從專案根目錄執行。素材安裝路徑預設為 `D:/Download/FINAL FANTASY XIV TC`，所有輸出留在專案下。

```powershell
python tools/story/build_campaign.py
python tools/story/build_battles.py
python tools/story/build_battle_weather.py
python tools/engine_route/prepare_story_battles.py field
python tools/engine_route/prepare_story_battles.py actors
```

3.0 的「不戰自勝的熟人」依 QuestBattle 的敵方首領配置追到原生模型，怪名取自台服 BNpcName。4.0 至 7.3 的五個討伐戰使用台服 Quest、InstanceContent、ContentFinderCondition、BNpcBase、ModelChara、Action 和原始場景檔。各場普通難度的敵方 ID 與技能對照來自相應的 BossMod 原始碼，固定版本連結保存在 `config/story/battles.json`。

模型、材質、骨架與待機、攻擊、死亡動畫取自本機。攻擊動作沿技能的 ActionTimeline、TMB 與 PAP 解析。戰場由原生地形板或 LGB 的舞台模型取樣，再挑出連續的 15 × 15 地面格。六場皆使用原區域的 WeatherRate、LVB 和 ENVB 正午設定。Godot 另外提供近景補光，三個大型首領縮放至單機戰鬥鏡頭可辨識的尺寸。單階段戰區挑選一組原生舞台圖層，傷害、預警與生命值依本作規則配置。

## 驗證

實際 Godot 場景與首個攻擊動畫的截圖、場地物件數、骨架與取樣結果在 `evidence/client/story/battles/`。每場的驗證工具為 `check_story_battle_client.gd`，以原始 Quest 列號作為唯一引數。

HTTP 測試工具 `tests/verify_story_battle_http.py` 使用隔離存檔。它只預填之前的主線任務 ID，再透過正常服務執行接取、戰鬥、結算、回報。報告在 `evidence/story/battle-http.json`。原戰鬥推薦等級分別為 58、67、80、90、100、100。這版採接取主線作為額外戰區的入場條件。

[台服 7.3 官方版本說明](https://www.ffxiv.com.tw/web/special/dawntrail/patch_7_3/)

## 任務場景腳本（WP02）

`luab_decode.py` 讀取客戶端 Lua 5.1 位元組碼（不執行），`build_quest_scenes.py` 輸出 `data/story/scenes/`，`check_luab_decode.py` 驗證全部 6,464 個命名腳本。格式、詞彙與覆蓋率見 [../../docs/quest-scenes.md](../../docs/quest-scenes.md)。
