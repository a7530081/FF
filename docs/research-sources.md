# Research sources and provenance

2026-12-17 的[資料片任務比對](../work/codex/integration/compiled-routes/README.md)列出公開任務流程、台服場景編號、需再確認的五條路線及淡出位置。[66347 競賽](../work/codex/integration/route-qb59/README.md)與[金碟練習](../work/codex/integration/gold-activity/README.md)分別標明公開說明與本機估計值。公開流程可用於核對目標與互動順序。實際數值、台服畫面復原與回傳時機仍須另驗。

完整台服 7.3 參考包已放在本機 [CODEX_START_HERE](../state/reference-pack/ffxiv_codex_reference/CODEX_START_HERE.md)。新增綁定前對照[素材綁定指南](../state/reference-pack/ffxiv_codex_reference/ASSET_BINDING_GUIDE.md)與[實作契約](../state/reference-pack/ffxiv_codex_reference/IMPLEMENTATION_CONTRACT.md)。分卷及包內清單核對結果、實際安裝與提取建置記於[來源證據](../evidence/asset-audit/source-verification.json)。表列的候選路徑仍需從本地容器讀取並核對事件；引擎內播放和伺服器傷害取樣各自驗證。

使用者提供的[台服 7.3 資料與實作參考](references/tw-7-3/FFXIV_TW_7_3_Reference.md)供查找怪物、動作、受擊、音訊與事件關聯。[職業 UI 圖鑑](references/tw-7-3/ui_reference_gallery.html)收錄 33 張分類卡，可依職業搜尋；官方圖例需連線載入。圖鑑標明戰鬥指南以 7.2 為底，變更另查 7.3 筆記。實作時從既有本機索引核對原生資料列與使用事件，畫面和聲音使用玩家提供的安裝檔。

## 按製作問題查找

| 要解決的問題 | 已核對的入口 | 本作採用資料與待查項目 |
|---|---|---|
| 一個介面用哪個窗框、按鈕、圖示或捲軸？ | [台服畫面導覽與主選單](https://www.ffxiv.com.tw/web/intro/guide/game_manual/view/index.html)說明各視窗用途。圖像綁定以該視窗 ULD 的節點、圖集編號、分片和原始 TEX 為準。 | [三個視窗逐片來源](../evidence/client/collection-windows/window-sources.json) · [兵裝庫部位](../evidence/client/collection-windows/armoury-sources.json) · [坐騎收藏](../evidence/client/collection-windows/mount-entry-sources.json) · [實際客戶端驗收](../evidence/client/collection-windows/check.json) |
| 創角有哪些初始職業、試穿哪套衣服？ | [台服初學者學堂，含特職試穿圖](https://www.ffxiv.com.tw/web/intro/beginner/page01.html) · [創角操作手冊](https://www.ffxiv.com.tw/web/intro/guide/game_manual/start/index.html) | [八個基職的試穿模型與材質](../config/characters/job-preview-outfits.json) · [職業圖鑑與取得門檻](../config/jobs/creation-guide.json) |
| 髮型在創角開放、使用道具取得，還是由事件授予？ | [灰機 Wiki 道具 13705](https://ff14.huijiwiki.com/wiki/物品:发型样式：冒险者) · [典禮任務 67114](https://ff14.huijiwiki.com/wiki/Data:Quest/67114.json) | [台服逐列取得條件](../evidence/client/creation/tc-hairstyle-acquisition.json)。解鎖 286 對應物品 13705；台服尚無明確名稱的物品保留 ID，取得途徑待查。 |
| 美容師在哪裡開放？ | [灰機 Wiki 任務 66746](https://ff14.huijiwiki.com/wiki/Data:Quest/66746.json) · [國際服官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/3d4685a71a9/) | 台服 Quest 66746《天才美容師的過激絕技》，等級 15。發布者是 ENpcResident 1003601 絲・赫茱碧，地點資料列 Level 2367404。前置欄有兩筆同名《海都的工作》66209、66210；日後實作須按主線分支核對條件，再測交付與美容師互動。 |
| 黑魔的技能如何替換、量譜何時顯示？ | [台服黑魔道士指南](https://www.ffxiv.com.tw/web/intro/guide/battle/blackmage/) | [技能稽核](skill-audit-v31.md)保存原作技能關係；[局內規則](run-system-v31.md)記錄永久等級、局內進化與自行設計的限制。 |
| 副本首領何時觸發機制？ | [托托・拉克副本資料與 Wiki 修訂](totorak-reference.md) · [絕究極的更新說明與實戰紀錄](high-end-encounters.md) | 查同版本的階段、觸發條件及失敗案例。已查到的原生動畫、聲效對應與尚缺的事件分列於[首領演出稽核](totorak-enemy-presentation-audit.md)。 |
| 坐騎、區域音樂、仇恨線與深層迷宮各用哪份依據？ | [系統索引與查證案例](system-reference.md) | 索引保留坐騎操作設定、跨區飛行條件與區域音樂切換範例。[目標與指示線](target-lines.md)逐種說明何時顯示；深層迷宮以[台服專頁](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/deepdungeon/index.html)核對隊伍與樓層規則。 |

查灰機 Wiki 時，先搜尋具體物品、技能、任務或副本頁。若繁中名稱找不到，以本機 ID 查 Data 頁，再記下台服顯示名稱。採用新結論時，在所屬文件記錄適用地區、版本、資料列、可觀察的結果與未驗條件；索引只增加入口。

## User supplied sources

- Original local TC client and extraction: `D:/Download/FINAL FANTASY XIV TC` (read-only). Establish asset identity, local table fields, IDs, model references, timelines and version evidence here.
- [FF14 Chinese Wiki / 灰機 Wiki](https://ff14.huijiwiki.com/wiki/%E9%A6%96%E9%A1%B5), supplied by the user on 2026-12-04. Use for job relationships, dungeon routes, enemies, mechanics, unlock quests and equipment references. Compare each relevant revision with the local TC client version; Chinese-region/current-global values are not automatically TC values.
- [Kawari](https://codeberg.org/redstrate/Kawari), supplied by the user as a server implementation reference. Reuse must respect its actual license and documented coverage. Its existence does not establish complete retail server scripts.
- Local single-player RO project: `D:/Download/RO此處留存`, read-only UX reference. See ro-flow-reference.md for the authorized isolated inspection and actual observations.
- 單人與 NPC 同伴體驗另保留[使用者指定的《冒險島》影片](https://b23.tv/ZxKRwbc)。已找到相符的片名與作者 ggboy_____；短連結未取得可逐段核對的影片內容。若採用特定同伴行為，再記錄對應片段與實際觀察。

## Access and evidence

已透過搜尋開啟灰機 Wiki 的物品、任務與 Data 詳頁。首頁讀取失敗時可直接按 ID 或名稱查找條目。以下保留先前查托托・拉克時使用的瀏覽紀錄。

On 2026-12-04 the web reader could not open the homepage or detail pages, but the in-app browser successfully read the homepage and Toto-Rak dungeon page. Its visible last-edit link points to diff 1858977. See totorak-reference.md for the actual inspected mechanics. Black Mage detail was not read in this browser pass. Browser access is a working fallback for this site; do not treat a web-reader error as evidence the source is unavailable.

For each adopted mechanic record page/revision, inspected date, relevant game version, local Action/BNpc/territory IDs and whether behavior is original evidence, reconstruction, provisional balance or newly designed. Official job guides and patch notes remain useful cross-checks. Source IDs are retained even when behavior changes for V3.1.

Do not import entire reference sites, assume missing server code is recoverable from assets, or call a generic scorpion encounter an exact original boss recreation. Expand content from individually verified references.

## Local conversion pack `D:/Download/nj4h96` (supplied by the user 2026-12-05)

Read-only. Source is the same TC installation (`D:/Download/FINAL FANTASY XIV TC/素材提取`); the pack's own description is `讀我.md`. Nothing from it is copied into Git.

- `index/assets.sqlite`, table `assets(pack, member, kind, game_path, converted, raw)`, indexed on `game_path` and `kind`. 1,647,381 pack members, 1,087,421 with a recovered game path (hash match; several candidates are separated by `|`). Open with `file:...?mode=ro`.
- Use it as a second path index when the project's own recovery has no hit: `tex` 567,036 named, `mdl` 133,047, `mtrl` 60,112, `avfx` 45,354, `scd` 31,927, `sgb` 19,880, `pap` 19,041 (1,343 under `chara/demihuman/`), `tmb` 11,540, `lgb` 3,827.
- Named counts (query 2026-12-05): `luac` 6,464 of 6,697 (the quest, custom, opening, warp, transport and system client scripts; decoded by `tools/story/luab_decode.py`, see [quest-scenes.md](quest-scenes.md)), `cutb` 3,724 of 3,777, `uld` 558 of 1,159, `sklb` 11,644 of 11,804. `skp` and `shpk` remain unnamed. A path field may list several candidates separated by `|`; 13 luac rows list a real `game_script/quest/<nnn>/<id>.luab` beside a text-derived guess (for example LucKma101_03279), so match on the `quest/<nnn>/` candidate rather than the start of the string.
- `raw/<kind>/` holds unconverted originals (pap, sklb, avfx, tmb, sgb, lgb, lvb, luac, cutb, uld, mtrl, envb, movies). `tables/` holds sheet JSON without column names. `audio/` holds OGG/WAV, not auditioned.
- `models/` GLB are LOD0 static geometry without textures, skeleton or skinning, and `textures/` hold the top mip only. They are for identification. Playable content still goes through the project's own conversion (materials, bones, animation), and a path found here still needs its use verified before adoption.

- 台服官網職業指南（`https://www.ffxiv.com.tw/web/intro/guide/battle/<slug>/`，使用者指定，2026-12-05 抓取）：每個職業的專用技能、職能技能、特性（含「透過職業任務／特職任務獲得」註記）與量譜介面說明。解析結果、與本機 sheet 的對照、任務取得稽核與缺閘門清單見 [job-official-guide.md](job-official-guide.md)；資料在 `data/jobs/reference/official-guide/` 與 `data/jobs/reference/acquisition-audit.json`。本機 sheet 在名稱與數值衝突時為準；頁面只有 Lv100 內容。

## 灰機 Wiki access and skill cross-check (2026-12-05)

The site answers plain fetches with a bot check (HTTP 403). It is readable only in the session's built-in browser after the user has passed the check there; nothing bypasses it. Skill pages are `https://ff14.huijiwiki.com/wiki/Action:<Action row id>`; the structured source is `Data:Action/<id>.json` (`/index.php?title=Data:Action/<id>.json&action=raw`), which carries level, cast, recast, the unlock quest and the description with its level/job conditionals. It is the Simplified Chinese version, so names differ from TC and the patch may differ; content is CC BY-NC-SA 3.0.

Cross-check of the 210 Action rows of the ten implemented jobs, stored as `data/jobs/reference/huiji/actions-summary.txt` (`id:level:cast×10:recast×10:questId:level thresholds in the description`): unlock level, cast, recast and unlock quest agree with `data/jobs/generated/<job>/actions.json` on all 210. The level thresholds in the description agree with the local `parsed.levelBrackets` on 206 (base-class rows only carry the brackets in the job's folder, because the conditionals test the job id). Four differ and are unreviewed: 37 凶殘裂 (wiki adds 30), 45 暴風碎 (wiki adds 35), 3558 九天連箭 (wiki adds 68), 7384 聖靈 (wiki adds 64, its own unlock level). Low-level values therefore come from the local sheet's own conditional text, not from inference.

- Original ENpc/EventNPC placements, functions and appearance source rows for Ul'dah and Thanalan (w1t1, w1t2, w1f1, w1f2): [territory-npcs.md](territory-npcs.md); data in `data/territories/npcs/`.

### nj4h96 pack, second survey (2026-12-05, after the owner finished processing it)

Read `D:/Download/nj4h96/讀我.md` first: it lists tables, limits and what is still unconverted. Read-only; query the index, never scan.

New index tables in `index/assets.sqlite` beyond `assets`: `scenes` (28,392 lgb/sgb placement JSON; 20 failed, among them the planner.lgb layouts this project also fails on), `terrain` (446 plate lists), `skeletons` (11,804 JSON with reference pose), `animations` (82,958 GLB, one per pap, clip names in `names`, `extras.additive` from the Havok binding blendHint; 12,040 without a matched skeleton), `skinned` (38,979), `textured`, `model_materials`, `material_textures`, `scripts` (6,697 readable call listings), `quests` (all 5,281 quests: journal, objectives, dialogue, params ACTOR/EOBJECT/EVENTRANGE → id, npcNames).

Use by question:
- Additive hit reaction (gap-ledger "Pipeline gaps"): `havok.py`, `hkanim.py`, `batch_rig.py` in the pack root parse hkaSkeleton.referencePose and hkaAnimationBinding.blendHint, the fields our export lacked.
- Quests outside the main scenario (class/job quests such as `clsarc000_00021`, side quests): `quests/<name>.json` gives text and params for all 5,281; our own decoder covers the 1,035 main-scenario scripts.
- Placement lookups for territories not yet baked (NPCs, lamps, shared groups): `scenes` by game_path; SharedGroup entries need recursive expansion and parent transforms multiplied by the reader.
- Finding clips by name: `animations.names` (pap name coverage is otherwise 23%).

Limits stated by the pack: GLB look is approximate (no game shaders or dye); skinning and clips were spot-checked on a few monsters and one c0101 body only; names come from path-hash matching and may contain a few mismatches. Project content still goes through the project's own conversion; the pack is for identification, cross-checks and as a parser reference.

**Access rule (2026-12-05, user instruction):** the pack is still being processed by its owner while we use it. Open the index read-only (`sqlite3.connect('file:D:/Download/nj4h96/index/assets.sqlite?mode=ro', uri=True)`), keep queries short and close the connection, never write, create, lock or delete anything under the pack, tolerate a failed query or a missing file (retry later; an index rebuild may be in progress, or a `REBUILDING` marker may be present), and copy anything the project needs into `state/conversion-cache` or `evidence` instead of referencing pack paths at runtime. The wish list sent to the pack's owner is `docs/nj4h96-requests.md`.

### Eorzea time and ENVB timeline kinds (2026-12-05, WorldClock)

- **Eorzea time rate (reference-derived constant, not read from the installed data):** one Eorzean day = 70 real minutes, so 1 real second = 3600 / 175 = 20.571428 Eorzean seconds (the long-documented ratio of the live game, e.g. the FFXIV wiki "Eorzea Time" / Lodestone-era clock tools; the installed sheets were not shown to hold it). `src/Reimagined.Client/WorldClock.gd` uses it, anchored to the real (Unix) clock like the game, with a user offset and pause. The music hour boundaries in territory-music.md stay a separate unresolved item (M02).
- **ENVB timeline kind names**, from Physis `src/envs/mod.rs` (github.com/redstrate/Physis, fetched 2026-12-05; field lists from `src/envs/environment.rs`): 0 GlobalLighting (time, sunlight colour, ambient_light_scale, ambient_light_saturation, ambient_attenuation, extra ambient, moonlight colour, extra params), 1 FakeSpecular, 2 Cloud (main/alternate cloud id, intensities, diffuse colour, ambient colour), 3 Rain, 4 Snow, 5 Dust, 6 Wind, 7 LightShaft, 8 Wetness, 9 ToneMapping, 10 ColorFilter, 11 Effect, 12 Starfield (a/b/c intensity, moon colour, procedural star intensity), 13 VerticalFog, 20/21 ambient sound paths/flags, 29-35 Object visibility / transform / oscillator / rotation / colour kinds (none of them occurs in the w1t1 global ENVB). Physis documents no field meaning for `ambient_attenuation`. No kind is a lamp or light switch. Details: territory-pipeline.md, "Lighting" > "Time of day".

## 世界證據包（2026-12-06 使用者提供）

`FFXIV_TW_7_3_World_Evidence_2026-12-06.zip`（專案根目錄，Git 忽略），解開於 `work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/`。先讀其中的 `README_zh-TW.md` 與 `CODEX_HANDOFF_zh-TW.md`。內容為全地圖的怪物位置觀測（Mappy，47 張野外圖）、Sapphire 舊版配置與巡邏、BossMod／cactbot／Splatoon 的技能與時間軸參照、HP 觀測、掉落與獎勵、任務擊殺目標等 118 個資料集、899,686 列，另有 `world_evidence.sqlite`（唯讀查詢，`scripts/query_world.py`）。包內自帶驗證 `scripts/verify_package.py` 於本機執行通過（0 錯誤）。

使用規則照包內說明：各來源有證據層級與版本，名稱或整數相同不能當成官方行為的證明；觀測位置、生成點、巡邏點、任務標記語意不同，不可合併；為了先能運作而採用的值要標 `implementation_choice` 並記來源，不得寫成官方已驗證。此包同時更正了先前「野外怪物位置完全不在客戶端」的說法：LGB/SGB 內有 BattleNPC 配置欄位（Base、Name、等級、重生間隔、閒晃範圍、感知等），需以本機實檔解析確認。（已確認，見下節與 docs/original-client-spawns.md：格式支援，但台服實檔中 LVB 引用到的場景檔一筆都沒有。）

## 世界證據包第二版：四個壓縮檔（2026-12-06 使用者提供，更正第一版）

專案根目錄四個檔（Git 忽略），解開在同一個資料夾 `work/world-evidence-pack/v2/`（第一版 732 個成員與原包逐檔 CRC／大小相同，未重複解開，仍用 `work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/`）：

| 壓縮檔 | 內容 |
|---|---|
| `FFXIV_TW_7_3_Data_and_Verification_2026-12-06.zip` | 主包：全部客戶端表格（7,691 張、1,645,957 列）、七張主檔、Level 全表、任務／獎勵衍生表、`research_missing_rules/`（仇恨感知、掉落、傷害、位置補查）、查詢工具、固定版本的參考原始碼（Sapphire、Kawari、Machina、FFXIVOpcodes、FFXIVClientStructs） |
| `FFXIV_TW_7_3_Scenes_and_Lua_Native_2026-12-06.zip` | 全部地區場景閉包（550 個 LVB 根、17,931 個檔、2,209,487 個物件）、路徑雜湊目錄、Lua 位元碼的呼叫與控制流程 |
| `FFXIV_TW_7_3_Lua_Conditions_and_Calls_2026-12-06.zip` | 重建 Lua 的函式、呼叫、條件、回傳 |
| `FFXIV_TW_7_3_Lua_Bindings_2026-12-06.zip` | 重建 Lua 的全部綁定節點 |

先讀：`v2/READ_ME_FIRST_Expanded_zh_TW.md`、`v2/FFXIV_TW_7_3_Official_Client_Audit/README_zh-TW.md`（總報告）、`v2/FFXIV_TW_7_3_Rules_Supplement/FFXIV_Full_Monster_Rules_Audit_2026-12-06.md`、`v2/research_completion/SOURCE_CLAIMS_REVIEW.md`。查詢工具 `query_ffxiv_all.py`、`query_official_client.py`、`query_world_evidence.py`（執行前先讀過，Python `-I -B`）。

本機檢查（2026-12-06，工程檢查，不是遊戲內驗證）：四檔 `testzip` 無 CRC 錯誤、無不安全路徑；兩份 `file_manifest.json` 所列 16,201 個檔的 SHA-256 全數相符；包內腳本未執行。

### 它更正了什麼

第 2、3 項已和本專案資料逐列比對；第 1、4、5、6 項是包內報告的陳述，本機未另行重現。

1. **第一版不含完整怪物規則。** 先前「全部已含」只指「當次取得的證據已放進檔案」。逐怪的仇恨／感知參數、ATK／DEF、敵方傷害公式、掉落率、重生、技能排程仍然未知；第一版 10 種掉率欄位 51,184 次出現全部是 null（未知，不是 0）。
2. **客戶端場景檔沒有野外怪物配置。** LVB 引用到的全部 LGB／SGB 中 BattleNPC（type 9）與 ServerPath（type 66）都是 0。與我們 `docs/original-client-spawns.md` 對 16 張野外圖的結論一致。注意：這個閉包只含 LVB 引用到的檔（planner.lgb 只有 12 個）；我們另外在未被 LVB 引用的 planner.lgb 找到的 BattleNPC（w1f2 的 12 個測試物件、f1d1 的 170 個、NameId 皆 0）不在包內，兩者不衝突（已查包內 `dependencies.jsonl.gz`：f1d1.lvb 只引用 bg、vfx、planmap、planevent、planlive、sound 六個 LGB，沒有 planner）。
3. **Level 表仍有位置參照。** 59,074 列，其中 type 9 有 6,526 列（231 個 Territory、2,502 個 BNpcBase），type 66 有 146 列。與我們資料集比對：16 張圖的 1,342 列全部存在，BNpcBase 與座標完全相同（最大差 0.0001）。另有 1,778 列的 Map 屬於這 16 張圖、但 Level.Territory 是另外 107 個地區（Level.Territory 落在這 16 張圖而我們漏掉的為 0 列）。這 107 個地區在包內 TerritoryType 的 TerritoryIntendedUse 都是 9，Bg 重用野外場景（例如 311：Bg s1f3、QuestBattle 67），是任務戰鬥用地區的配置候選；逐一對應到哪場任務戰鬥尚未核對，尚未納入。
4. **QuestDefineClient 有 795 筆字串錯位**（社群 CSV 的子列字串起點算錯）。本專案沒有使用這張表（已搜尋 tools、src、docs），不受影響；日後要用時取 `research_completion/rewards_scripts/normalized/tw_questdefineclient_official_corrected_all.jsonl`。
5. **欄位語意更正**：XIVStats 的 `LevelId` 是封包 LayoutId，不是等級也不是 Level 表列號；`NoTarget` 只是記錄當下沒有目標；LuminaSupplemental MobSpawn 是地圖座標不是世界座標；Distance 的距離是玩家中心到怪物命中圈邊緣；Sapphire 具名掉落表實際沒有生效（onDeath 固定用 testTable）。
6. **客戶端腳本沒有怪物 AI。** `game_script/system/battlenpc.luab` 只有 212 bytes 的空初始化；QuestBattleDirector 有 50 個空的 OnSequence。野外與任務戰鬥的 AI、時間軸確定要由伺服器提供。

### 對原版用戶端路線直接有用的內容

- **封包代碼與社群清單一致（非獨立來源）。** `v2/research_completion/combat_stats/repositories/karashiiro__FFXIVOpcodes/source/FFXIVOpcodes/Ipcs_tw.cs`（commit ca02b50，標示 updated 7.3）與我們使用中的 14 個代碼全部相同——我們的 `data/original-client/opcodes-tc-7.3.json` 當初就取自同一份 FFXIVOpcodes TW 清單，所以這只證明版本沒有變動；真正的證據是這 14 個已在原版用戶端實際收發成功（PlayerSetup 483、UpdateHpMpTp 589、UpdateClassInfo 126、PlayerStats 337、ActorControl 921、ActorControlSelf 522、ActorCast 166、InitZone 916、PlayerSpawn 159、PrepareZoning 474、ContainerInfo 103、NpcSpawn 198、Effect 872、UpdatePosition 911）。另給出我們還沒用到的：ActorMove 0x00DE、ActorSetPos 0x03A9、ActorControlTarget 0x0317、EffectResult 0x03E2、EffectResultBasic 0x0118、StatusEffectList 0x0353、ActorGauge 0x03DB、EventStart 0x02D1、EventPlay 0x01F6（及 4–255 各式）、EventFinish 0x00B1、ItemInfo 0x01A0、UpdateInventorySlot 0x0343、WeatherChange 0x00E9、SystemLogMessage 0x01E8、Logout 0x0226。這些是社群清單，用之前仍要在用戶端實測。
- **台服封包結構**：`combat_stats/normalized/MACHINA_COMPILED_LAYOUTS.json`（Machina TraditionalChinese 的 13 個結構尺寸與位移：ActionEffect 1/8/16/24/32、EffectResult、StatusEffectList、UpdateHpMpTp 等）。
- **Kawari／Sapphire 原始碼**（固定版本，AGPL／各自授權）：封包欄位、事件流程、戰鬥流程的參考實作；其數值與 AI 常數是模擬器選擇，採用時標 `implementation_choice`。
- **主檔**：`official_masters/`（BNpcBase、BNpcName、Behavior、Battalion、LinkRace、TerritoryType、Map）。我們 475 組野外怪的 TC 名稱與包內 BNpcName 全數相同；它們的 BNpcBase.Behavior 全是 0，Battalion 多為 4（409 組），LinkRace 非零 42 組（連動候選，語意未驗證）。
- **感知分類與掉落關係**：MonsterDex／Radar 感知類型、LuminaSupplemental MobDrop 2,676 組怪物—物品關係（只有關係，沒有機率）。

仍然沒有來源的（採用任何值都要標 `implementation_choice`）：每怪感知半徑與視角、仇恨倍率、ATK／DEF、敵方技能威力與排程、掉落機率、EXP、重生時間、巡邏路線。
- **How established tools choose the next action (auto-rotation design):** [auto-rotation-design.md](auto-rotation-design.md). Survey of RotationSolver Reborn (LGPL-3.0), BossMod Reborn (BSD-3-Clause), WrathCombo (BSD-3-Clause) with revision and licence per tool, comparison with our planner (file:line), a level-bracketed priority design for THM/BLM, MRD/WAR and CNJ/WHM, outlines for the other jobs, an implementation order and open questions. Read 2026-12-06; web numbers are paraphrased summaries to re-check against the recorded revisions before hard-coding.

## 世界證據包第三版：重建三包＋規則續查一包（2026-12-06 使用者提供）

四個壓縮檔在專案根目錄（Git 忽略）。解開位置：

- `Reconstruction_Data`、`Reconstruction_Script_Context`、`Reconstruction_Script_Bindings` → `work/world-evidence-pack/v3/`（21,434 檔，1.6 GB）。總報告 `v3/FFXIV_TW_7_3_Reconstruction_Report_2026-12-06.md`，查詢說明 `v3/FFXIV_TW_7_3_Reconstruction_Update/QUERY_GUIDE_zh-TW.md`。
- `Rules_Continuation` → `work/world-evidence-pack/v3-rules/`（564 檔，305 MB）。總報告 `v3-rules/FFXIV_TW_7_3_Rules_Continuation/FFXIV_TW_7_3_Continuation_Report_2026-12-06.md`，資料表清單 `dataset_registry.csv`。

使用規則與前兩版相同（唯讀、包內腳本先讀再跑、Python `-I -B`、證據分層不升格為官方、採用值標 `implementation_choice`）。包內 `PACKAGE_VALIDATION.json`／`COMPONENT_VALIDATION.json` 自述 PASS、雜湊無不符；這是包自己的檢查結果，本專案沒有重跑它的驗證程式。兩份報告都明寫「全部正式服怪物完整規則」仍未完成。

### 本專案實際比對過的項目（2026-12-06）

- **f1d1 `planner.lgb`**：包內 170 BattleNPC、10 PositionMarker、1 PopRange、46,648 bytes、11 種 BaseId；與 `docs/territory-pipeline.md` 我們自己的解析結果相同。**w1f2 planner**：12 筆、BaseId 2／14／26 各 4、圖層 `LVD_benchmark_01`；與 `docs/original-client-spawns.md` 相同。來源：`v3/research_completion/rule_completion/verified_retained_bnpc/official_retained_bnpc_fields_all.jsonl.gz`（182 列）。
- **QuestBattle 連結**：`quest_battles_all.jsonl` 201 列；QB37→任務 66086、QB38→66087、QB67→66590，與我們已採用的對應相同。

其餘皆為包內陳述，尚未在本專案獨立核對。

### 它新增了什麼

1. **未引用配置全面展開**：場景閉包之外再讀 11,077 個配置來源，全部 174 個 planner 候選都查過，只有上述兩檔有 BattleNPC（共 182 筆）。也就是說**用戶端裡沒有其他副本的怪物配置可挖**，先前「探查未引用 planner.lgb 找副本配置」這個待辦可以結案：除 f1d1 外沒有。
2. **舊配置結構的讀法更正**：BattleNPC 物件已核對的共同前綴是 0x80（w1f2 為 0x88），用舊版 0x98 結構會把下一個物件讀成 `NormalAI`、`ServerPathId` 等欄位。使用這 182 筆時只信 0x80 內的欄位。
3. **1,778 筆任務戰鬥位置逐列接回來源**：1,775 列有明確的 Territory→QuestBattle→Quest 鏈（106 個地區），另 3 列追到 QB87 參數。檔案：`v3/research_completion/quest_battle_completion/normalized/level_type9_complete_join_audit_all.jsonl`、`review_1778_reused_map_rows_all.jsonl`、`questbattle_parameter_level_links_all.jsonl`。這是擴充任務戰鬥時的位置來源。注意：QB3、10、34、55、88 的第二場腳本用 `Btl2_`；QB13、19、50、54、87、88 的 Quest 欄指向 ArrayEventHandler（一對多任務）。
4. **2,005 句戰鬥宣告**（AddAction 1,152、AddTargeting 392 等），分布在 33 份腳本，全是 4.0 以後的職業任務／主線／活動戰鬥（如 `LucKmd101Btl`、`StmBda602Btl`、`JobBlm700Btl`）。**2.x 的任務戰鬥腳本沒有這類宣告**，所以目前的 THM／BLM 低等內容仍然沒有技能排程來源。演出用的 ActionTimeline 與戰鬥 Action 已分開（同號不可混用）。
5. **敵我關係的原生判定**（`v3-rules/research_continuation/native_behavior/`）：`Battalion[A][B]==1` 的有向矩陣查表、BNpcBase.Battalion 的靜態查詢、`LinkRace[A][B]` 查表，皆以台服主程式機器碼驗證。這確定了資料怎麼被讀，**沒有**給出感知半徑、連鎖距離或仇恨倍率。對我們的用途：伺服器決定「這隻怪對玩家是否敵對、是否與同族連動」時可以用這兩張表作為依據，距離與觸發仍是 `implementation_choice`。
6. **模式限定的數值與機率**（`v3-rules/research_continuation/stats_rewards/`、`spawn_ai/`）：深層迷宮 586 個敵人樓層情境的 HP／平均普攻（Global 7.3 時期的玩家研究）、優雷卡變異條件、深層迷宮掉箱樣本、官方明示的 Demiatma／Atma 機率、FATE 經驗表 400 格。全部限定在各自模式，不能套到野外怪。

### 仍然沒有來源的

每怪感知半徑與視線、仇恨倍率與衰減、追擊與回位、重生、固有攻防與命中暴擊、敵方技能排程（2.x 內容）、逐物品掉落機率、野外怪 EXP。這些繼續由伺服器自行設計並標 `implementation_choice`。

## 世界證據包第四版：ARR 野外與早期任務查核（2026-12-06 使用者提供）

`FFXIV_TW_7_3_ARR_Field_Verification_2026-12-06.zip`（專案根目錄，Git 忽略）→ `work/world-evidence-pack/v4-arr-field/`（416 檔，142 MB）。總報告 `FFXIV_TW_7_3_ARR_Field_Verification_Report_2026-12-06.md`；逐任務總表 `FFXIV_TW_7_3_Quest_Evidence_Matrix_2026-12-06.csv`（18 個 THM／BLM 任務＋1 個起始主線）；全任務戰鬥技能候選 `FFXIV_TW_7_3_QuestBattle_Action_Candidates_2026-12-06.csv`（571 列，131 個 QuestBattle）。使用規則同前三版。它同意先前的三項判斷（2,005 句宣告都是 4.0 以後內容、特殊模式數值不可套野外、逐怪規則仍不完整）。

### 本專案比對過的項目（2026-12-06）

- QB15／18／29 的 `DEF_ACTION_SAND_BREATH=445 沙塵噴射` 與 `docs/main-scenario.md` 既有紀錄相同。
- 野外 HP 觀測與我們 `docs/original-client-spawns.md` 用的是同一個 Mappy 來源（星點栗鼠 Lv1→44、Lv2→51 等），不是新的獨立來源。

### 對本專案有用的新內容

- **任務戰鬥的敵方技能候選（QuestBattle 參數名＋Action 列）**：咒術師職業任務 QB41（65887，Lv20）`中暴雪 146`；QB42（65888，Lv25）`雷電直擊 325`；QB43（65889，Lv30）`召喚妖異 867`、`冰寒霧氣 869`。我們已使用的主線戰鬥：QB12／36／38 `療傷 120`、`物防護 123`、`召喚妖異 867`，QB12／36 另有 `毀滅毒針 619`，QB36 `中療傷 135`。證據強度：參數名明示＋實際 Action 列存在；**哪個敵人用、何時用、機率都沒有來源**，排程仍是 `implementation_choice`。
- **咒術師任務戰鬥的怪物身份**：QB42 `INIT_POP_07=4035765` → Base 671／Name 781「虛無蠅王」Lv25；QB43 `INIT_POP_01=4031416` → Base 682／Name 841「茉門」Lv31，layout 4031423–4031425 → Base 1004／Name 1221「虛無戰士」Lv28。Name／等級來自模擬器配置與歷史位置觀測的嚴格相符，採用時仍須以 TC BNpcName 表核對名稱。
- **原作者畫面佐證**：Lv25 戰鬥的雷電直擊有敵方讀條與長方形地面預告（外部截圖，無數字 ID）；Lv30 戰鬥有三隻增援。沒有施放間隔。
- **任務計數條件**：96 筆客戶端 `IsTodoChecked` 回傳式（例 65882 三種怪各 3 隻、65884 為 8 隻）。這是用戶端顯示完成的條件，伺服器何時加計數仍無來源。
- **欄位更正**：Quest 的三個前置任務在 col 9／11／12，col 10 不是前置任務（170 列 col 10 非零）；ClassJob 的解鎖任務在 col 42。本專案的 `tools/job_audit/build_job_quests.py` 本來就用 col 9／11／12 與 col 42，與此一致，不需修改。

仍無來源：逐怪感知、仇恨、攻防、技能排程與間隔、掉落機率、base XP。

## 世界證據包第五版：實戰觀測與地圖物件（2026-12-06 使用者提供）

三個壓縮檔在專案根目錄（Git 忽略）：

- `Runtime_Evidence` → `work/world-evidence-pack/v5-runtime/`（935 檔，155 MB）。總報告 `v5-runtime/README_zh_TW.md`。
- `Object_Observations` → `work/world-evidence-pack/v5-objects/`（67 檔，328 MB）。說明 `v5-objects/aku_track_observations/AKUTRACK_EVIDENCE_README.zh-TW.md`。
- `Previous_Evidence`：內含第一版、Rules_Continuation、ARR_Field_Verification 三個原 ZIP；SHA-256 與專案根目錄既有的三個檔案相同（2026-12-06 比對），未重複解開。

使用規則同前（唯讀、包內腳本先讀再跑且不執行會連網的腳本如 `fetch_public_api_snapshot.py`、Python `-I -B`、證據分層、採用值標 `implementation_choice`）。本專案只讀了兩份總報告並抽查一張涵蓋表；其餘為包內陳述。報告自述仍未取得完整官方規則，且所有列 `_TW_7_3_verified=false`。

### 對本專案最有用的內容

1. **咒術師／黑魔職業任務的敵方技能實戰觀測**（2015 年舊國服實況影片逐幀，`v5-runtime/battle_videos/`、`integration/video_observed_enemy_casts.csv`、`video_enemy_action_observation_summary.csv`）：每場戰鬥實際看到的敵人、技能與讀條出現時間。例：Lv25 虛無蠅王的閃雷直擊相鄰間隔 7.5／6.5／7.5／6.5 秒，偶爾改放閃雷風息；Lv30 茉門 18 次冰凍、1 次冰寒霧氣、1 次召喚妖異，之後三隻 Lv28 增援；Lv5 盤旋兀鷲、Lv10 水蜥（水浪吐息）、Lv15 鉗蠍幫術士、Lv20 小魔精、35／40／45／50 級各場也都有。名稱是簡體畫面的轉寫，**採用時名稱與 Action 要回 TC 表核對**（配合第四版的 QuestBattle 參數候選）。版本是 2015 年，間隔是觀測值不是設定值 → 排程採用時標 `implementation_choice` 並註明此觀測。
2. **1 級任務九次野外交戰的經驗與掉物**（`v5-runtime/level1_video_followup/`）：星點栗鼠／大黃蜂 Lv1 擊殺 XP 85–104、猛烈鼩鼱 Lv3 104–123（含加成，舊版本）；狩獵筆記、任務回報 XP 對帳。可作野外怪 XP 量級參考，不是現行公式。
3. **AkuTrack 地圖物件位置**（`v5-objects/aku_track_observations/catalogue/`）：1,604,883 列物件，其中 BattleNpc 643,591 列、19,448 組 Base＋Name、877 個台服 Territory 有觀測；另有 EventNpc 155,088、EventObj 701,376、Aetheryte、Treasure、GatheringPoint 等。**這是第一個涵蓋副本的怪物位置來源**：抽查 `tw_all_territories_coverage.csv`，1036（沙斯塔夏溶洞）有 1,098 列 BattleNpc 觀測；野外 138／140／141／145／153 各約 7,000 列；任務戰鬥場景 268／269 各約 10 列。限制：沒有 HP／等級／敵我旗標，位置是「看到時所在位置」不是出生點，採集版本不明（國際版），同一隻怪會有多列。用途：副本與野外的怪物配置候選、城鎮 NPC 與可互動物件位置的交叉核對（功能還原第 2 階段）。
4. **ACT 原始戰鬥紀錄**（`v5-runtime/live_logs/`、`integration/`）：239 組怪物身分、2,177 條技能彙整，多為高等內容與副本；野外只有 18 組。對 ARR 低等內容幫助有限。
5. **Pocket Guide 技能彙整**（`v5-runtime/pocketguide_observations/`）：930 個區域、15,708 個 entity、58,018 條技能條目（名稱、類型、部分傷害），無時間與等級。可查「某區某怪被記錄過哪些技能」。
6. **官方敵人頁掉落陳述** 28 頁、**野怪傷害／節奏／感知的玩家實測**（`runtime_stats/`、`official_enemy_statements/`）：個案參考。

### 仍無來源

完整感知幾何、仇恨倍率、巡邏／追擊／回位、重生分布、技能選擇條件與機率、敵方攻防、掉落機率、基本經驗。

## Garland Tools 怪物清單與 Gamer Escape 狀態（2026-12-08，work/lane-mobdata）

- Garland Tools 公開 JSON（`https://www.garlandtools.org/db/doc/browse/en/2/mob.json`、逐筆 `doc/mob/en/2/<id>.json`；org 與 cn 鏡像都查過；資料為國際版 7.5）：每筆只有名稱、等級區間、一個代表區域（zone id = PlaceName id）、可能一個地圖標點與掉落物品 id。**沒有怪物技能（Actions）清單，也沒有 HP**，也沒有完整重生點。
- mob id = `BNpcBase×10^10 + BNpcName`：用專案 16 個野外領地 501 個群組驗證 501/501。Garland 5139 列的 BNpcName／BNpcBase 都存在於台服 7.3 表。顯示名稱只取 TC 表，不得顯示 Garland 的英文／簡中名。
- 整理後：work/lane-mobdata/mobs-arr.json（2735 隻，ARR 野外 ≤Lv50，名稱取自 TC 表；523 隻有掉落物品 id，**尚未對 TC Item 表核對**）。核對 Item 表後可用於掉落表。blu-teachers.md 只是候選。
- Gamer Escape：fetch 與內建瀏覽器都被 Cloudflare 驗證擋住（0 頁）；要擁有者自己通過驗證才能讀。
- 參考 HP（本機 Mappy 系觀測）：Lv10/20/30/40/50 = 192/413/780/1601/2589，與 monster HP v5 相差 ≤2%（work/lane-mobdata/hp-by-level.md）。

## Gamer Escape 怪物技能與 HP（2026-12-08，work/lane-mobdata/ge，T3）

- work/lane-mobdata/ge/REPORT.md、mob-actions.json：456 個 BNpcName 的 Gamer Escape 技能表（名稱、詠唱、距離、範圍、簡短效果；T3）。action-id-map.json：只有 15 個名稱能唯一對到 Action id，161 個有歧義：**不要猜 id**，要用 work/world-evidence-pack 的 BNpcBase→技能證據來解。
- HP（hp-ge.json，T3，未交叉驗證）：一般野外怪 Lv32 965、Lv38 1550、Lv45 2255、Lv47 2464、Lv48 2569、Lv49 2673、Lv50 2778（每級約 +104；同等級 HP 相同）；Lv10–29 與本專案的表相符。本專案 v5 在 Lv45–50 低約 7%；Lv50 的 2590（Mappy 觀測群 2589）和 GE 的 2778 不一致：改之前要先查兩者是不是不同等級或不同階級的怪（OPEN，記錄在 HP 證據文件）。這不解釋 Lv20–40 擊殺慢（那段 HP 一致），傷害端的調查照舊。
- 青魔教學來源（之後用）：work/lane-blu/bahamut-guide-teachers.md、work/lane-blu/wakingsands/（進行中：124 法術的區域、座標、怪物、條件，正在對 BNpcName id）。學習規則（T3）：怪物必須完成詠唱（不能被打斷，不必打中你），怪物死亡時你要活著；野外是機率，副本不同步是機率，同步是 100%。

## Final Fantasy Wiki 敵方技能 id（2026-12-08，work/lane-mobdata/fandom，T3，擁有者提供）

- work/lane-mobdata/fandom/：擁有者提供的 Final Fantasy Wiki「enemy actions」清單，共 2196 列敵方 Action id，全部存在於台服 Action 表。fandom/mob-action-ids.json 已和 Gamer Escape 技能表合併：本專案生成的 ARR 野外怪共 559 組（怪物, 技能），其中 480 組有 Action id，可信度分 high／medium／low／none；79 組未解，**不要猜**。
- 注意事項：
  - (a) 先前 GE 表的 `localActionId`（93 組）是青魔法師的**玩家**法術 id，不是敵方技能 id，不要用。例：敵方 High Voltage 是 1447，不是 11387。
  - (b) 26 組和先前依數值縮小範圍得到的 id 衝突（旗標 conflictWithPrior）。使用前先用 work/world-evidence-pack 的 BossMod／cactbot 交叉核對。
  - (c) 這份來源沒有威力、區域與時間軸。敵方技能威力因此沒有出處：怪物傷害沿用現有的觀測／推導尺度，逐技能威力標 INFERRED。
- 青魔教學用的敵方技能 id：fandom/blu-enemy-action-ids.json（之後再用）。
- 用途：替野外／副本怪物配技能時使用。顯示名稱仍取 TC 表。

## E25 副本導演、配置 HP 與怪物技能資料（2026-12-09，E25-A）

- 副本導演流程（沙斯塔夏 cfc 4）：Kawari `resources/scripts/content/s1d1_re.lua` 與 `servers/world/src/server/director.rs`（work/world-evidence-pack/v2/research_completion/combat_stats/repositories/redstrate__Kawari/source，第三方、唯讀，不執行），對照 Sapphire `src/scripts/instances/dungeons/Sastasha.cpp`。整理成步驟 S00–S20（含檔名:行號）：work/e25a/research/sastasha.md／sastasha.json；執行資料 data/original-client/duties/director-4.json；EObj 與 GimmickAccessor 用本機 TC 表（eobj-gimmicks.json，PopType=EObj Column2、Target=Column16）。
- 副本配置 HP：Kawari `resources/dropins/s1d1_re_planmap.json`（README：由 Packet Analyzer 產生；數值推定為正式服觀測，INFERRED）→ work/e25a/tools/build_duty_hp.py → data/original-client/spawns/encounters/1036.hp.json（92 個 layout，BNpcName＋BNpcBase 與本專案資料一致才採用）。執行時乘 OF_DUTY_PLACEMENT_HP_SCALE（E25 前段預設 0.35；batch 4 實機量到首領 7–19 秒倒下後改為預設 1，見 docs/original-client-play.md「E25-A」第 5 節）。
- 怪物技能：work/e24/mob-action-join.json（high／medium）→ work/e25a/tools/build_mob_skills.py → data/original-client/monster-skills.json（311 隻、514 個動作；形狀與距離取 TC Action 表 CastType／EffectRange／XAxisModifier／Omen，MEASURED-static；傷害用 work/lane-mobdata/monster-damage-reference.md 的最大 HP 百分比帶，implementation_choice；狀態 id 取 TC Status 表）。首領補充（BossMod／Sapphire 時間軸）寫在產生器的 OVERRIDES／BOSS_EXTRA，標 REF。
- 副本用戶端研究（EObj 物件索引池、SetEventState、退出、捷徑、副本名稱、物品取得圖示）：work/e25a/research/duty-client.md。
