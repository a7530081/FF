# 可刪資料盤點（只盤點，沒有刪任何東西）

日期 2026-12-12。範圍：昨晚清理後留在 `state/conversion-cache` 的部分，目前共 100.68 GiB、232,752 檔（大小為檔案邏輯大小，不是實際佔用的磁碟區塊）。
這個資料夾整個被 Git 忽略，可由本機遊戲資料重新轉換，但重跑要花時間。

判定標準：搜尋 `src/`、`tests/`、`tools/`、`work/original-client-run`、`work/e14/run-suites.sh`、`Play-Original.ps1/.cmd`、`Play-Trial.cmd`、`work/e26`。
「現行主線」指 .NET 伺服器、OriginalFront、`run-suites.sh` 會跑的測試與 `work/original-client-run` 的 Python 測試。
Godot 用戶端（`src/Reimagined.Client`）、`tests/client/*.gd` 與 `tools/engine_route/check_*.gd` 不在現行路線，也不在 `run-suites.sh` 裡。
Codex 的清單只當資料看；它的引用行號我有抽樣重查，結論一致。

## 總表

| 分類 | 大小 |
| --- | ---: |
| 確定用不到 | 約 75.2 GiB |
| 不確定 | 約 24.5 GiB |
| 仍被引用 | 約 0.25 GiB（另有一定要留的檔案，見下） |
| 一定要留（不分析） | 205 個地圖快取檔 1.13 GiB，加上下面的其他保留項目 |

## 一、確定用不到（現行主線沒有任何讀取，只有舊 Godot 用戶端、Godot 測試或舊轉換器碰它）

刪除後的代價：舊 Godot 場景要看時得重新轉換。現行路線不受影響。

| 路徑 | 大小 | 檔數 | 誰讀 |
| --- | ---: | ---: | --- |
| state/conversion-cache/job-trials | 14.59 GiB | 4457 | 只有 src/Reimagined.Client/EncounterView.gd:53、Main.gd:2211、TrialField.gd:35 與 tests/client/*.gd。伺服器讀的是 config/job-trials.json，不是這個資料夾。 |
| state/conversion-cache/story-battles | 14.32 GiB | 6408 | 只有 EncounterView.gd:53、Main.gd:2211/2233、tools/engine_route/prepare_story_battles.py:15（產生器）、tools/story/build_battle_weather.py:59。 |
| state/conversion-cache/town-npcs | 13.50 GiB | 20956 | 只有 tools/territory/npcs/build_appearance_manifest.py、tools/engine_route/prepare_territory_npcs*.py（產生器）與 Godot 場景。 |
| state/conversion-cache/towns/limsa、gridania、uldah（uldah 的 district.json 除外） | 13.43 GiB | 7545 | 只有 tools/territory/check_scene.py:199、tools/engine_route/prepare_town_district.py:237、check_field_riders.gd:35 與 Godot 的 SafeTown/TerritoryTown。伺服器只讀 towns/uldah/district.json（Territories.cs:174），那一個檔要留。 |
| state/conversion-cache/field-hunts/134、140、148 的 models、field.scn、bg-native.json、environment，以及 actors、gungnir、motion | 約 7.15 GiB | 約 3360 | 伺服器只讀每區的 navigation.json 與 region.json（FieldTravel.cs:119,141），這兩個要留。其餘只有 Godot（Main.gd、EncounterView.gd）與 tests/client 讀。 |
| state/conversion-cache/sastasha | 5.37 GiB | 6446 | 只有 Main.gd:2072、tools/engine_route/prepare_sastasha_*.py、audit_sastasha.py、check_sastasha_rooms.gd 與 tests/client。Sastasha 副本現在由 OriginalFront 與 duty_sastasha.py 處理，不讀這裡。 |
| state/conversion-cache/territory-monsters | 3.64 GiB | 11792 | 只有 Main.gd:2306、EncounterView.gd:59、tests/client/TerritoryFieldCheck.gd:944 與舊轉換器。 |
| state/conversion-cache/totorak | 0.86 GiB | 1103 | 只有 Main.gd:2312/2373 與 tests/client（BgColourConventionCheck、TerritoryLightCheck）。 |
| state/conversion-cache/territories 內非保留部分（scene/layers、instances.json、manifest.json、cells、destinations、terrain、lighting、music/layers） | 約 1.15 GiB | 約 9700 | 伺服器與測試只讀 collision.rcol、markers.json、spawns.json、music.json（共 205 檔保留）。其餘只有 Godot 的 TerritoryTown/TerritoryLights/TerritoryMusic 讀。 |
| state/conversion-cache/vfx 內 actions 以外的部分（含 actions-staging 的 127 MiB 副本、release-motions、shaders 等） | 約 0.63 GiB | 約 3600 | 只有 Godot 的 SpellEffects.gd、NativeActionLibrary.gd、tests/client/ReleaseMotionCheck.gd。 |
| state/conversion-cache/enemies | 0.23 GiB | 2141 | 只有 EncounterView.gd:46/48、tests/client/MotionSmoothingCheck.gd:396 與 tools/asset_formats 的產生器。 |
| state/conversion-cache/mounts | 0.19 GiB | 1147 | 只有 Godot（WorldMounts.gd、FieldRider.gd、MountNotebook.gd 等）與 tools 的 prepare_mounts.py。 |
| state/conversion-cache/c0101 | 0.08 GiB | 310 | 只有 tests/client 與 tools/engine_route 的 Godot 用準備腳本。伺服器、測試裡出現的 "c0101" 只是外觀代碼字串，不是這個資料夾。 |
| state/conversion-cache/ui、totorak-gimmicks | 0.01 GiB | 389 | 只有 Godot（UpgradePanel.gd、UldArt.gd、BattleUiStyle.gd 等）與 tools/ui、prepare_totorak_pod.py。 |

## 二、不確定（現行主線不讀，但是舊轉換管線的共用輸入，刪了以後重跑轉換器要整批重建）

我沒看到現行主線讀它們。不確定的原因是要由你決定舊 Godot 轉換管線還要不要保留重跑的能力。

| 路徑 | 大小 | 檔數 | 說明 |
| --- | ---: | ---: | --- |
| state/conversion-cache/shared（textures 10.39、textures-godot 4.53、models 3.26 GiB） | 18.18 GiB | 143788 | 舊轉換器共用的內容雜湊倉庫，tools/territory/_scene_common.py:22、_scene_convert.py:6、bake_height_normals.py:9 讀寫，runtime 只有 tests/client/BgColourConventionCheck.gd:192。上面「確定用不到」的場景若要重新轉換都會用到它，所以兩者要一起決定。 |
| state/conversion-cache/creation（races 2.75、job-outfits 1.98、race-motions 0.56 GiB） | 5.50 GiB | 6096 | 讀它的是 tools/job_audit/build_creation_identities.py:23/27、tools/engine_route/prepare_*、verify_creator_hair_catalog.py:29。這些是老用戶端捏臉資料的產生與驗證，沒有主線測試讀。我沒查到它們有沒有寫進現行 data/config。 |
| state/conversion-cache/territories/*/collision 內 placements.json、collision-extent.rcol、manifest.json、gate-report*.json | 約 0.24 GiB | 約 190 | tests/Reimagined.Geometry.Checks 的 RealData 可能讀同資料夾旁邊的檔，我沒逐行追。Geometry.Checks 不在 run-suites.sh 裡。 |
| state/conversion-cache/audio | 0.37 GiB | 322 | 只有 Godot（NativeMusic.gd:39、FieldMountEffects.gd:9、TerritoryMusic.gd:4）與 tools/job_audit/build_duty_audio.py:11（會寫 data/jobs/duty-audio-sources.json）、build_dungeon_audio.py、build_area_audio.py、tools/territory/build_music.py:32。產生器會重寫 data，所以我標不確定。 |
| state/conversion-cache/field-sources、runlogs | 約 0.00 GiB | 242 | field-sources 只有 tools/engine_route/prepare_field_hunts.py:109 讀。runlogs 沒有任何引用，是歷史轉換紀錄，很小，留不留都行。 |

## 三、仍被引用（現行主線會讀，不能刪）

| 路徑 | 大小 | 引用處 |
| --- | ---: | --- |
| state/conversion-cache/vfx/actions（presentation.json 與 raw/ 的 TMB） | 約 0.12 GiB | work/original-client-run/test_hit_timing.py:82,85（run-suites.sh:75-77 會跑）。檔案不在時該測試只會 SKIP，不會失敗，但命中時間的來源核對就沒了。另有 work/e26/specs/combat-timing.md:52,104、work/e26/ref/tools/combat-timing_flytext_table.py:2 當證據讀。 |
| state/conversion-cache/territories/*/collision/gate-input.json（59 檔） | 約 6.6 MiB | tests/Reimagined.Geometry.Checks/Program.cs:69-70、StairChecks.cs:61。 |
| state/conversion-cache/field-hunts/<區>/navigation.json、region.json | 在一定要留的 205 檔內 | src/Reimagined.Server/FieldTravel.cs:119,141；Program.cs:49；OriginalFront/Program.cs:143；Server.Checks 的 FieldChecks/TownChecks/TerritoryChecks/StoryChecks/PacingChecks/LimitBreakChecks。 |
| state/conversion-cache/towns/uldah/district.json | 在 205 檔內 | src/Reimagined.Server/Territories.cs:174-181。 |

## 四、依你的規定列為保留，沒有分析

205 個必要地圖快取檔（collision.rcol、markers.json、spawns.json、music.json 等）、work/lane-flight、work/original-client-study、state/ 內所有存檔與 careers.json、state/original-client、遊戲安裝資料夾、素材包、work/original-client-run/game。
這次也沒有量測 D:/Download/FINAL FANTASY XIV TC 與 D:/Download/nj4h96。

## 備註與限制

- 我沒有啟動遊戲、伺服器、建置或測試，也沒有改任何現有檔案。
- 大小是我用 Python 掃目錄量到的邏輯大小，分項的「約」字是因為 territories 與 vfx 內的子項是依資料夾分類估算。
- 分類只依靜態搜尋。若有人要回頭做舊 Godot 畫面，第一類與第二類都要重新轉換。
- 若全數刪掉第一類，約釋出 75 GiB；一定要留與第三類不受影響。
