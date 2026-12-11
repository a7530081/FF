結論：可刪候選18項、151134檔，合計39.31 GiB（42206413785 B邏輯大小）；一定要留205檔、1.13 GiB；另有704項、104.31 GiB待你決定。沒有刪除、搬移或修改state/data，刪除腳本連預覽都未執行。

# 任務16：轉換快取與state清理清單

MEASURED-static：本機檔案數／大小與來源位置；INFERRED：依讀取路徑與呼叫用途分類。未啟動遊戲，動態路徑與未實測重建標OPEN。數字是檔案邏輯大小，實際可釋放磁碟區塊未量測。

## 三份互斥清單

| 類別 | 項目數 | 檔案數 | 位元組 | 大小 |
| --- | ---: | ---: | ---: | ---: |
| 一定要留 | 205 | 205 | 1218178228 | 1.13 GiB |
| 可以刪 | 18 | 151134 | 42206413785 | 39.31 GiB |
| 要我決定 | 704 | 240501 | 112003462195 | 104.31 GiB |

兩個存檔目錄排除於本任務，沒有進入或開啟；其餘state共391840檔的三份集合加總精確相等。不能把整個towns、field-hunts或territories一起刪，因為每棵樹都有主線或工具需要的部分。

## 一定要留：主線逐檔讀取樣式

完整205個確切路徑、各檔大小、程式檔及行號見runtime-files.json和keep.md。現行索引／設定選取子集126檔、848789845 B；其餘為已烘焙區域或條件式回退／未選用設定，仍保留以維持現有可用輸入。
| 樣式 | 來源 | 刪除影響 |
| --- | --- | --- |
| territories/<bg>/collision/collision.rcol | src/Reimagined.Server/Territories.cs:121,137,162 | 對應碰撞／區域提供或Toto-Rak幾何失效 |
| territories/<bg>/scene/markers.json | Territories.cs:138,245 | 區域索引不再提供或地點／標記缺失 |
| territories/<bg>/spawns/spawns.json | FieldWorld.cs:167–173；124 | 原生生成表缺少或conversion-spawns分支的回退出生點失效 |
| territories/<bg>/music/music.json | FieldWorld.cs:222–225 | 範圍音樂提示缺失；此項是補查發現 |
| field-hunts/<id>/navigation.json | FieldTravel.cs:119–121 | 野外進入被拒絕 |
| field-hunts/<id>/region.json | FieldTravel.cs:141 | 風脈與原生座標對照缺失 |
| towns/uldah/district.json | Territories.cs:174–177 | 城鎮出生中心資料缺失 |

## 可以刪：照大小排序

| 路徑 | 檔案數 | 大小 | 分類／來源 | 刪掉會怎樣 |
| --- | ---: | ---: | --- | --- |
| state/conversion-cache/towns/npc-assets | 146328 | 36.08 GiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/copperbell | 2401 | 1.81 GiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/QuarryScene.gd:13 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/meetings | 29 | 557.36 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/quest-gear | 1841 | 525.73 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/ArcherArrow.gd:18、src/Reimagined.Client/GearRoom.gd:170、tools/engine_route/NativeActor/build_quest_gear.gd:11、tools/engine_route/check_armoury_slots.gd:63、tools/engine_route/check_weapon_hud.py:17 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/story | 235 | 170.69 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/StoryCutscene.gd:28、src/Reimagined.Client/StoryJournal.gd:68、src/Reimagined.Client/StoryJournal.gd:318、tools/engine_route/prepare_chapter_scenes.py:40、tools/engine_route/prepare_chapter_scenes.py:125 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/character-bridge-v2 | 90 | 64.29 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/stain-bridge-legacy | 90 | 64.29 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/character-bridge | 90 | 64.29 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/bg-test | 8 | 3.19 MiB | 未找到具體程式／工具／測試路徑引用；無具體引用；動態路徑仍OPEN | 會失去此批舊轉換輸出；動態引用仍OPEN，保證範圍限已核對來源，不宣稱無歷史證據價值 |
| state/conversion-cache/towns/all-resident-candidates.json | 1 | 3.18 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/m0001 | 10 | 1.54 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/EncounterView.gd:76 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/audio-alex01 | 2 | 1.38 MiB | 未找到具體程式／工具／測試路徑引用；無具體引用；動態路徑仍OPEN | 會失去此批舊轉換輸出；動態引用仍OPEN，保證範圍限已核對來源，不宣稱無歷史證據價值 |
| state/conversion-cache/towns/resident-candidates.json | 1 | 0.83 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/resident-schema | 4 | 0.00 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/ENpcBase.yml | 1 | 0.00 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/NpcEquip.yml | 1 | 0.00 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/Level.yml | 1 | 0.00 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |
| state/conversion-cache/towns/ENpcResident.yml | 1 | 0.00 MiB | 只有舊自製用戶端路線有靜態引用；src/Reimagined.Client/CreationGuideCheck.gd:38、src/Reimagined.Client/Main.gd:599、src/Reimagined.Client/SafeTown.gd:28、src/Reimagined.Client/TerritoryTown.gd:159、tools/engine_route/check_town_district.gd:51 | 舊Godot場景／模型／音效或其轉換流程會缺檔，需從本機來源重新轉換 |

這份「可以刪」限定目前原版用戶端主線與已核對工具／測試的路徑契約，包含停止維護的自製用戶端輸出；刪除會使其舊呈現或相關檢查缺檔。未找到具體引用不等於證明毫無歷史價值，仍由你檢查腳本後自行決定。

## 要你決定

完整704個單位在decision.md及classification.json；其中towns/limsa、towns/gridania雖非現行主線district讀取，仍是district生成器的其他城市分支輸入。
工具／測試引用的檔案不進刪除腳本；只找到根路徑或未解析動態輸入時，也沒有冒充逐檔讀取。

## conversion-cache每個第一層子資料夾

| 路徑 | 檔案數 | 大小 | 組成判定 |
| --- | ---: | ---: | --- |
| state/conversion-cache/audio | 322 | 375.35 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/audio-alex01 | 2 | 1.38 MiB | 未找到具體程式／工具／測試路徑引用；{'可以刪': 1} |
| state/conversion-cache/bg-test | 8 | 3.19 MiB | 未找到具體程式／工具／測試路徑引用；{'可以刪': 1} |
| state/conversion-cache/c0101 | 310 | 82.05 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/copperbell | 2401 | 1.81 GiB | 只有舊自製用戶端路線有靜態引用；{'可以刪': 1} |
| state/conversion-cache/creation | 6096 | 5.50 GiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/enemies | 2141 | 238.64 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/field-hunts | 3365 | 7.16 GiB | 主線條件式執行讀取、重新產生／資料工具引用；{'要我決定': 25, '一定要留': 6} |
| state/conversion-cache/field-sources | 12 | 0.98 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/job-trials | 4457 | 14.59 GiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/m0001 | 10 | 1.54 MiB | 只有舊自製用戶端路線有靜態引用；{'可以刪': 1} |
| state/conversion-cache/mounts | 1147 | 198.25 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/quest-gear | 1841 | 525.73 MiB | 只有舊自製用戶端路線有靜態引用；{'可以刪': 1} |
| state/conversion-cache/runlogs | 230 | 4.04 MiB | 歷史轉換紀錄價值未決；{'要我決定': 1} |
| state/conversion-cache/sastasha | 6446 | 5.37 GiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/shared | 143788 | 18.18 GiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/story | 235 | 170.69 MiB | 只有舊自製用戶端路線有靜態引用；{'可以刪': 1} |
| state/conversion-cache/story-battles | 6408 | 14.32 GiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/territories | 10449 | 2.49 GiB | 主線條件式執行讀取、重新產生／資料工具引用；{'要我決定': 629, '一定要留': 198} |
| state/conversion-cache/territory-monsters | 11792 | 3.64 GiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/totorak | 1103 | 878.65 MiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/totorak-gimmicks | 29 | 3.75 MiB | 測試引用（可能兼舊用戶端）；{'要我決定': 1} |
| state/conversion-cache/town-npcs | 20956 | 13.50 GiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/towns | 154183 | 50.25 GiB | 主線條件式執行讀取、只有舊自製用戶端路線有靜態引用、重新產生／資料工具引用；{'可以刪': 12, '要我決定': 16, '一定要留': 1} |
| state/conversion-cache/ui | 360 | 10.61 MiB | 重新產生／資料工具引用；{'要我決定': 1} |
| state/conversion-cache/vfx | 5795 | 764.93 MiB | 重新產生／資料工具引用；{'要我決定': 1} |

towns、field-hunts、territories依主線精確檔案拆開，保留清單之外逐單位判定見remainder.md。沒有將同一父子目錄重複計入三份合計。

## state其他大項

| 路徑 | 檔案數 | 大小 | 類型／引用 | 影響與重建 |
| --- | ---: | ---: | --- | --- |
| state/AssetBridge.dll.pre-emptysampler | 1 | 0.10 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/assets.sqlite（含WAL/SHM） | 3 | 807.89 MiB | 重新產生／資料工具引用；config/project.json:4、tools/asset_audit/build_project_mapping.py:67、tools/asset_formats/export_enemy_animation.py:121、tools/asset_formats/export_enemy_effects.py:38、tools/job_audit/build_blackmage_catalog.py:244 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/client-audio.json | 1 | 0.00 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/client-session.json | 1 | 0.00 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/test-work | 2011 | 472.68 MiB | 重新產生／資料工具引用；tests/client/check_spell_chain.py:102、tests/test_asset_catalog.py:20、tests/verify_auto_astral_finishers_http.py:53、tests/verify_bard_lesson_http.py:24、tests/verify_bard_promotion_http.py:25 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/technical-review | 2 | 0.07 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/side-bridge-build | 90 | 64.98 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/server-checks | 4064 | 1012.26 MiB | 重新產生／資料工具引用；tests/Reimagined.Server.Checks/Program.cs:22、work/e10/story-check/ChecksCopy/Program.cs:15 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/run-checks | 4 | 0.02 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/reference-pack | 209 | 703.35 MiB | 重新產生／資料工具引用；tools/asset_audit/build_project_mapping.py:13、tools/build_asset_inventory.py:19、tools/engine_route/prepare_sastasha_actors.py:19 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/original-client-runs | 1241 | 74.13 MiB | 重新產生／資料工具引用；src/Reimagined.OriginalFront/Program.cs:500、src/Reimagined.OriginalFront/Program.cs:502、src/Reimagined.OriginalFront/Program.cs:1609、src/Reimagined.OriginalFront/Program.cs:1628、src/Reimagined.OriginalFront/Program.cs:2646 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/local-runtime | 14 | 1.03 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/job-quest-check | 17 | 0.76 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/intermission-final | 11 | 0.61 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/encounter-ai-pack | 100 | 495.86 MiB | 非轉換快取的歷史／執行／工具資料；無具體引用；動態路徑仍OPEN | 可能失去測試、歷史紀錄或索引；存檔副本與歷史實測證據不可由重新跑測試還原；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/cache | 182 | 88.50 MiB | 設定／資料綁定待確認消費端；config/project.json:5 | 可能影響既有配方或呈現綁定，未證明僅舊用戶端；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |
| state/asset-audit | 3 | 1.13 GiB | 重新產生／資料工具引用；tools/build_asset_inventory.py:20、work/lane-rotations/derive/lb-pets/lb_research_finalize.py:88、work/lane-rotations/derive/lb-pets/lb_research_tmb.py:4 | 對應工具的輸入或可重用快取可能缺失；根路徑引用不等於每一個檔案都被讀；未量測；工具輸出通常需本機遊戲／素材包與所列工具，工具鏈未重跑；歷史實測／存檔副本不能等價重建 |

assets.sqlite的WAL/SHM一起統計，沒有開啟資料庫。original-client-runs是歷史實測與進度副本，不能把重新跑測試視為等價還原；不列為可刪。server-checks等測試輸出需由你決定是否保存故障證據。

## 工具、測試與重建

分類明細含每個單位的工具檔名、測試檔名、是否在work/e14/run-suites.sh。舊tests/client與src/Reimagined.Client/*Check.gd不在該套件；Geometry.Checks也不在E14 runner。直接路徑／靜態組合仍可能含寫出位置，沒有把全部靜態命中都宣稱為實際讀取。
主線重建依賴tools/server/build_served_index.py、run_geometry_gate.py，tools/territory的碰撞／markers／生成工具，tools/original-client的生成／傳送工具；collision/gate-input.json、gate-report.json及scene/layers等工具輸入列待決。
特別補上prepare_field_hunts.py:109透過import常數與root.parent讀取field-sources/npc-name-links.json，沒有把這個小資料夾誤刪。prepare_town_district.py:233起會讀models/model-lookup.json、terrain-selected及模型資料，相關城市輸入列待決。
主要來源的存在性（遊戲安裝、素材包、資產索引）均已用中繼資料確認存在；這不代表工具鏈或每個中間資料可完整重建。已定位的工具可能只是消費端，精確產生器未確定者為OPEN。
所有重建時間都未量測；本輪沒有跑生成器。舊橋接程式與中間轉換版本是否能完全重建也未驗證，不作保證。

## 供你自行檢查的腳本

remove-candidates.ps1預設只列路徑、檔案數、大小與快照是否相符，只有加上-Apply並通過ShouldProcess才會刪除。Codex沒有執行它，包括預覽。
腳本的18個目標全部是寫死的完整絕對路徑，不接受路徑參數，不含目標萬用字元或動態拼接。它拒絕conversion-cache之外、cache根目錄、存檔、保留／待決清單交疊，以及祖先或子樹中的junction/symlink。所有目標先驗證，Apply時檔案數／大小與快照不符就停止。
提供的只有靜態語法與路徑集合檢查，不宣稱已實際驗證刪除效果；有其他程式同時改動檔案時不提供交易保證。

## 方法與限制

沿用任務15的主線讀取量測，只更新一次state中繼資料，跳過存檔與連結點。來源分析1680個程式／設定檔，補上人工追查的import與Path.parent依賴。未重新掃描大素材內容。
報告與腳本是目前磁碟與程式的快照；動態反射、外部未列入的個人工具仍OPEN。原state與data沒有寫入；只提交本任務資料夾，然後停止等待你。
