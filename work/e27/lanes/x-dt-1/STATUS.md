# E27 lane x-dt-1: Dawntrail (黃金遺產) main story 7.0-7.3, slice 1 of 3 (positions 1-42)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built (.NET not needed: no code is added), and no git write was made. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result

- Slice 1 = **42 quests, 70396 前往未知的冒險 (position 1) to 70437 慈父之慮 (position 42)** of the 125-quest Dawntrail main story (genre 13 黃金遺產 = 100, genre 14 黃金遺產終章 = 25; all 42 of slice 1 are genre 13). Next slice starts at 70438 為守護笑容而戰.
- **0 quests registered, 42 OPEN**, each with exact blocker texts in `register.json` `notRegistered`, re-derived by the checker.
  - **42/42 touch only territories without NPC data** (11 TerritoryType rows, section 4; none is served by `data/territories/served-index.json` either). This alone blocks the whole slice.
  - 32 need a closed capability: eobj-interact 29, event-enemies 5, instance-duty 3, emote 2, quest-battle 1.
  - 28 have `scene-map.json` complete=false (scene-dispatch-open), 7 only `inferred-order`.
- **10 quests need only served capabilities** (talk / hand-over / cutscene): 70406, 70409, 70413, 70416, 70418, 70424, 70425, 70431, 70432, 70435. They get definition DRAFTS (`registered:false`, `enabled:false`) carrying their remaining blockers.
- **3 would pass the lane rule as soon as NPC data exists for their territory** (`onlyTerritoryBlocked`): 70413 了解佩魯佩魯族 (1185, 1187), 70424 拯救烏克・拉瑪特 (1188), 70431 封之試煉 (1187). Scene map complete (speaker-join / structure), no closed capability.

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=5 and JournalGenre 13 or 14 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id). Columns via `tools/story/tc-layout.json` (Quest.exh sha256 asserted) and `tools/story/_msq_schema.py`, the same reader and rule as x-hw-3 / msq-c. Result: 125 quests. Per-expansion genre counts printed by the probe: (5,13) 黃金遺產 100, (5,14) 黃金遺產終章 25.
- Codex clue `work/codex/dt-base/routes/main.json` has the identical 125-id order and 0 name mismatches against the Quest sheet (MEASURED, `register.json` `codexClue`). Codex values were not used as a source.
- **Split (INFERRED convention):** 3 consecutive slices of sizes 42, 42, 41 (`divmod(125, 3)`, first slices take the remainder; same convention as x-hw-3/x-hw-4).
- **Chain (MEASURED):** every slice quest's PreviousQuest list is checked against the sheet. The only previous quest outside the main-story set is 70289 (Endwalker, for 70396). Branch: 70407 follows 70400 (not 70406); 70414 needs both 70406 and 70413 (two parallel arcs 70401-70406 Hanu and 70407-70413 Pelupelu join at 70414).
- **Patch label:** Codex's `version` field says 700 for these quests; the local Quest data used here has no patch field, so "7.0" for slice 1 is INFERRED.

## 2. Delivered files

`0001-e27-x-dt-1.patch`: 14 NEW files, modifies nothing (`git apply --numstat`: 0 deletions).

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-dt-1/register.json` | Inert register (`registered/enabled/live=false`): slice facts (ids, sizes, nextSliceFirst, outsidePrevious), `codexClue`, `servedCapabilities`, `quests` (empty), `draftsOnly` (10), `draftsBlockedBy`, `onlyTerritoryBlocked` (3), `notRegistered` (42 with blocker kinds and texts), `territories` (11 rows) |
| `.../inventory.json` | Per-quest inventory: position, id, TC name, nativeId, level, journal, previous, issuer/receiver with placement and exact-instance flag, steps (kinds, ToDo texts, targets with placements), script actors, script step kinds, cutscene ids, event items, duties (with `servedAtHead`), quest battles, rewards, scene-map facts, capabilities, closed capabilities, blockers, Codex clue (status, version, abilities) |
| `.../70406.json` ... `70435.json` (10) | Definition drafts: steps, placements, rewards, per-scene speaker keys / cutscene ids / kinds, speakers, scene-map candidates, blockers. Not in the definitions-e25d schema, not loadable |
| `tools/original-client/quests/e27_x_dt_1/check.py` | Read-only checker `[repo root [lane folder]]`, exit 0 = no problem |
| `tools/original-client/quests/e27_x_dt_1/test_check.py` | 52 plain-assert checks, 28 of them negative mutations on a temp copy of the lane folder |

Lane-folder extra (not in the patch): `build_xdt1.py <repo> <out>` rebuilds every data file and both tables below (read-only on the repo; reads ClientQuests.cs and duties/index.json from `git show HEAD:`).

**Switches / inertness:** no switch, no hook, so no HOOKS.md. Nothing reads `data/original-client/quests/e27-x-dt-1` (checker scans src/*.cs, work/original-client-run/*.py, tools/*.py|*.cs for the folder name: 0 hits).

**Registration rule (same as x-hw-3).** Listed in `quests[]` only when (a) every territory has `data/original-client/npcs/<id>.json`, (b) every capability is in `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene (MEASURED `src/Reimagined.Runs/ClientQuests.cs:101` at HEAD, line 105 in the writer's working tree, same set), (c) scene-map.json `complete=true` with a basis other than `inferred-order`. Capabilities are INFERRED from script facts: cutscene = quest declares cutscenes; hand-over = a `trade` step; emote = ToDo text contains 情感動作; Level type 51 / area targets count as eobj-interact.

## 3. Per-quest inventory (MEASURED from the Quest sheet, ENpcResident names verbatim, data/story projections; `*` = territory has no NPC data)

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 70396 | 前往未知的冒險 | 90 | 70289 | 歐吉卡・岑吉卡 -> 艾倫維爾; 指定地點(EObj) / 艾倫維爾 / 熱情洋溢的船員 / 豐讓丹 / 魯加族探險家 / 拉拉菲爾族貿易商人 / 曾是傭兵的輝鱗族 / 可露兒 / 艾倫維爾 | 962*,987*,1185*,1206* | 1:interact-eobj 2:talk 3:area 4:standby+talk 5:standby+talk 6:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 2 | 70397 | 圖萊尤拉聯合王國 | 90 | 70396 | 烏克・拉瑪特 -> 可露兒; 烏克・拉瑪特 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 可露兒 / 可露兒 | 1185* | 1:talk 2:area+talk 3:area+talk 4:area+talk 5:area+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 3 | 70398 | 遊覽王都 | 90 | 70397 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 / 可露兒 / 烏克・拉瑪特 | 1185* | 1:talk 2:area+talk 3:area+talk 4:area+talk 5:area+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 4 | 70399 | 王走過的旅程 | 90 | 70398 | 可露兒 -> 烏克・拉瑪特; 指定地點(EObj) / 烏克・拉瑪特 / 布魯克・耶伏 / 可露兒 / 烏克・拉瑪特 | 1185* | 1:interact-eobj 2:talk 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 5 | 70400 | 繼位儀式 | 90 | 70399 | 艾倫維爾 -> 烏克・拉瑪特; 烏克・拉瑪特 / 阿爾菲諾 / 艾倫維爾 / 指定地點(EObj) / 烏克・拉瑪特 | 1185* | 1:talk 2:talk 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 6 | 70401 | 克扎瑪烏卡濕地 | 90 | 70400 | 哈努族協助者 -> 艾倫維爾; 烏克・拉瑪特 / 可露兒 / 艾倫維爾 | 1185*,1188* | 1:talk 2:area 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 7 | 70402 | 祭祀之民——哈努族 | 90 | 70401 | 烏克・拉瑪特 -> 阿爾菲諾; 無精打采的哈努族 / 觀測地點(EObj) / 烏克・拉瑪特 / 堆積的蘆葦束(EObj) / 用蘆葦編造的船隻(EObj) / 阿爾菲諾 | 1188* | 1:interact-eobj+talk 2:talk 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 8 | 70403 | 葦之試煉 | 90 | 70402 | 烏克・拉瑪特 -> 可露兒; 烏克・拉瑪特 / 枯竭的蘆葦(EObj) / 水田裡的水(EObj) / 水田的泥土(EObj) / 小青蛙 / 烏克・拉瑪特 / 烏克・拉瑪特 / 可露兒 | 1188* | 1:talk 2:interact-eobj+talk 3:talk 4:talk 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 9 | 70404 | 船匠烏克・耶伏 | 90 | 70403 | 利努哈努 -> 烏克・拉瑪特; 利努哈努 / 烏克・耶伏 / 利努哈努 / 可露兒 / 利努哈努 / (BNpcBase) / (BNpcBase) / 利努哈努 / 烏克・耶伏 / 烏克・拉瑪特 | 1188* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area+kill 7:talk 8:talk 255:talk | cutscene,eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 10 | 70405 | 展翅節 | 90 | 70404 | 烏克・拉瑪特 -> 利努哈努; 烏克・拉瑪特 / 指定地點(EObj) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / 利努哈努 | 1188* | 1:talk 2:interact-eobj+kill 3:interact-eobj+kill 4:interact-eobj+kill 5:interact-eobj 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 11 | 70406 | 了解哈努族 | 90 | 70405 | 烏克・耶伏 -> 烏克・拉瑪特; 無精打采的哈努族 / 憂慮的哈努族 / 悲傷的哈努族 / 烏克・耶伏 / 烏克・拉瑪特 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1185*,1188* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 12 | 70407 | 奧闊帕恰山 | 90 | 70400 | 佩魯佩魯族協助者 -> 艾倫維爾; 佩魯佩魯族協助者 / 艾倫維爾 | 1185*,1187* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 13 | 70408 | 行商之民——佩魯佩魯族 | 90 | 70407 | 烏克・拉瑪特 -> 烏克・拉瑪特; 像是工匠的佩魯佩魯族 / 瑪布露 / 急個性的佩魯佩魯族 / 烏克・拉瑪特 / 烏克・拉瑪特 / 瑪布露 / 語速快的佩魯佩魯族 / 強壯的佩魯佩魯族 / 文靜的佩魯佩魯族 / 指定地點(EObj) / 烏克・拉瑪特 | 1187* | 1:talk 2:talk 3:talk 4:talk 5:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 14 | 70409 | 金之試煉 | 90 | 70408 | 艾倫維爾 -> 瑪布露; 哈維利 / 烏克・拉瑪特 / 烏克・拉瑪特 / 瑪布露 / 瑪布露 | 1187* | 1:talk 2:talk 3:talk 4:talk 255:talk | hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 15 | 70410 | 瑪布露的夢想 | 90 | 70409 | 烏克・拉瑪特 -> 米普露; 瑪布露 / 烏克・拉瑪特 / 米普露 | 1187* | 1:talk 2:talk 3:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 16 | 70411 | 出色的交易 | 90 | 70410 | 烏克・拉瑪特 -> 瑪布露; 瑪布露 / 波貝加 / 拉普露 / 祖維利 / 瑪布露 / 戈畢利 / 烏克・拉瑪特 / 指定地點(EObj) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / 烏克・拉瑪特 / 瑪布露 | 1187* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:interact-eobj+kill 7:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 17 | 70412 | 烏克・拉瑪特與羊駝 | 90 | 70411 | 烏克・拉瑪特 -> 瑪布露; 烏克・拉瑪特 / 阿爾菲諾 / 烏克・拉瑪特 / 烏克・拉瑪特 / 瑪布露 | 1187* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene,emote,hand-over (emote) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 18 | 70413 | 了解佩魯佩魯族 | 90 | 70412 | 瑪布露 -> 烏克・拉瑪特; 瑪布露 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1185*,1187* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 19 | 70414 | 真正的自己 | 91 | 70406,70413 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 洛皮利 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1185* | 1:talk 2:talk 3:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 20 | 70415 | 為了圖拉爾的人民 | 91 | 70414 | 烏克・拉瑪特 -> 烏克・拉瑪特; 豐讓丹 / 艾倫維爾 / 烏克・拉瑪特 / 阿爾菲諾 / 烏克・拉瑪特 | 1167*,1185*,1188* | 1:talk 2:talk 3:area 4:area 5:talk 6:talk 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | CFC 826 叢林激流生息河岸 [迷宮挑戰, TT 1167, not served] | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 21 | 70416 | 收集之民——莫布林族 | 92 | 70415 | 艾倫維爾 -> 拉寇洛坷; 烏克・拉瑪特 / 艾倫維爾 / 拉寇洛坷 | 1188* | 1:talk 2:talk 255:talk | - (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 22 | 70417 | 罐子工的看護人 | 92 | 70416 | 拉寇洛坷 -> 拉寇洛坷; 烏克・拉瑪特 / 拉寇洛坷 / 指定地點(EObj) / 拉寇洛坷 / 拉寇洛坷 | 1188* | 1:talk 2:talk 3:interact-eobj 4:area 5:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 23 | 70418 | 罐之試煉 | 92 | 70417 | 柯納 -> 烏克・拉瑪特; 瑞笛洛珂 / 烏克・拉瑪特 / 洛皮利 / 豐讓丹 / 烏克・拉瑪特 | 1185*,1188* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 24 | 70419 | 一位國王，一位父親 | 92 | 70418 | 烏克・拉瑪特 -> 烏克・拉瑪特; 佩謝夸 / 聯王宮的守門人 / 烏克・拉瑪特 | 1185*,1210* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5068 (no QuestBattle row) | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 25 | 70420 | 和平的形式 | 92 | 70419 | 烏克・拉瑪特 -> 瑞笛洛珂; 指定地點(EObj) / 指定地點(EObj) / 烏克・拉瑪特 / 烏克・拉瑪特 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 瑞笛洛珂 | 1185*,1188* | 1:interact-eobj 2:area+interact-eobj 3:talk 4:talk 5:interact-eobj 6:interact-eobj 7:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 26 | 70421 | 失蹤的公主 | 92 | 70420 | 柯納 -> 柯納; 莫布林族守門人 / 佩魯佩魯族旅行商人 / 柯納 / 柯納 / 溫柔的靈豹之民男性 / 柯納 / 柯納 / 興致高昂的莫布林族 / 柯納 / 柯納 / 充滿活力的佩魯佩魯族男性 / 柯納 | 1188* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 7:talk 8:talk 255:talk | emote (emote) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 27 | 70422 | 兄長之責 | 92 | 70421 | 柯納 -> 柯納; 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 柯納 / 指定地點(EObj) / 到達地點(EObj) / 指定地點(EObj) / 到達地點(EObj) / 指定地點(EObj) / 柯納 | 1188* | 1:interact-eobj 2:kill 3:talk 4:interact-eobj 5:area+interact-eobj+standby 6:area+interact-eobj+standby 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 28 | 70423 | 艾倫維爾與海牛 | 92 | 70422 | 柯納 -> 柯納; 艾倫維爾 / 指定地點(EObj) / 指定地點(EObj) / 艾倫維爾 / 柯納 | 1188* | 1:talk 2:interact-eobj 3:interact-eobj 4:talk 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 29 | 70424 | 拯救烏克・拉瑪特 | 92 | 70423 | 柯納 -> 烏克・拉瑪特; 烏克・拉瑪特 | 1188* | 255:talk | cutscene (none) | - | complete/structure | territory-not-served |
| 30 | 70425 | 記憶之民——尤卡巨人族 | 93 | 70424 | 烏克・拉瑪特 -> 烏克・拉瑪特; 烏克・拉瑪特 / 艾倫維爾 / 烏克・拉瑪特 / 烏克・拉瑪特 / 烏克・拉瑪特 | 1187*,1188* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 31 | 70426 | 墓之試煉 | 93 | 70425 | 阿爾菲諾 -> 烏克・拉瑪特; 由格渥 / 祖菲拉 / 澤波洛 / 指定地點(EObj) / 可露兒 / 艾倫維爾 / 烏克・拉瑪特 / 烏克・拉瑪特 / 阿莉塞 / 烏克・拉瑪特 | 1187* | 1:talk 2:interact-eobj 3:talk 4:talk 5:talk 6:talk 7:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 32 | 70427 | 祭司長固伏魯 | 93 | 70426 | 烏克・拉瑪特 -> 阿爾菲諾; 阿爾菲諾 | 1187*,1193* | 1:area 2:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | CFC 824 通天絕壁沃克佐莫山 [迷宮挑戰, TT 1193, not served] | complete/structure | territory-not-served,unserved-capability |
| 33 | 70428 | 混亂的迴響 | 93 | 70427 | 阿爾菲諾 -> 烏克・拉瑪特; 由格渥 / 祖菲拉 / 澤波洛 / 指定地點(EObj) / 神殿的守門人 / 烏克・拉瑪特 | 1187* | 1:talk 2:interact-eobj 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 34 | 70429 | 追蹤！乙太指向器 | 93 | 70428 | 艾倫維爾 -> 艾倫維爾; 艾倫維爾 / 乙太指向器 / 艾倫維爾 / (BNpcBase) / 艾倫維爾 / 乙太指向器 / 艾倫維爾 / (BNpcBase) / 艾倫維爾 / 乙太指向器 / 艾倫維爾 / 艾倫維爾 | 1187* | 1:talk 2:talk 3:kill 4:talk 5:talk 6:kill 7:talk 8:talk 255:talk | event-enemies (event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 35 | 70430 | 最強威爪 | 93 | 70429 | 艾倫維爾 -> 艾倫維爾; 艾倫維爾 / 艾倫維爾 / 艾倫維爾 / 艾倫維爾 | 1187*,1195* | 1:talk 2:talk 3:talk 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | CFC 832 艷翼蛇鳥殲滅戰 [討伐殲滅戰, TT 1195, not served] | complete/speaker-join | territory-not-served,unserved-capability |
| 36 | 70431 | 封之試煉 | 93 | 70430 | 桑克瑞德 -> 烏克・拉瑪特; 烏克・拉瑪特 / 烏克・拉瑪特 | 1187* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 37 | 70432 | 烏克・拉瑪特眼中的和平 | 93 | 70431 | 艾倫維爾 -> 阿爾菲諾; 艾倫維爾 / 靈豹之民店員 / 烏克・拉瑪特 / 烏克・拉瑪特 / 阿爾菲諾 | 1185*,1187* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 38 | 70433 | 飛向亞克特爾樹海 | 94 | 70432 | 阿爾菲諾 -> 阿爾菲諾; 起降所的員工 / 艾倫維爾 / 艾倫維爾 / 阿爾菲諾 | 1185*,1189* | 1:talk 2:area 3:talk 4:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 39 | 70434 | 森林獵人——靈豹之民 | 94 | 70433 | 烏克・拉瑪特 -> 烏克・拉瑪特; 柯納 / 指定地點(EObj) / 烏克・拉瑪特 | 1189* | 1:talk 2:area 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 40 | 70435 | 無知引發衝突，理解建立友誼 | 94 | 70434 | 柯納 -> 烏克・拉瑪特; 靈豹之民烹調師 / 柯納 / 烏克・拉瑪特 / 烏克・耶伏 / 烏克・拉瑪特 | 1189* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 41 | 70436 | 食之試煉 | 94 | 70435 | 柯納 -> 烏克・拉瑪特; 烏克・耶伏 / 柯納 / 指定地點(EObj) / 烏克・拉瑪特 | 1189* | 1:talk 2:talk 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 42 | 70437 | 慈父之慮 | 94 | 70436 | 阿爾菲諾 -> 洪姆・魯可; 洪姆・魯可 / 洪姆・魯可 / 洪姆・魯可 | 1189* | 1:area 2:talk 3:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |

Duties in slice 1 (MEASURED from the projections; none in HEAD `data/original-client/duties/index.json`): CFC 826 叢林激流生息河岸 (IC 94, TT 1167, 迷宮挑戰, Lv 91) in 70415; CFC 824 通天絕壁沃克佐莫山 (IC 92, TT 1193, 迷宮挑戰, Lv 93) in 70427; CFC 832 艷翼蛇鳥殲滅戰 (IC 20093, TT 1195, 討伐殲滅戰, Lv 93) in 70430. Quest battle QB 5068 in 70419 has **no QuestBattle sheet row** (projection note); its territory 1210 金凰大堂 comes from the quest's territory params. No boss / BNpcName binding is authored here (names stay OPEN; see xrev-黃金-a B1/B7/B8).

## 4. Territories (once for the slice)

"NPC data" = `data/original-client/npcs/<id>.json`; "authority serves" = `data/territories/served-index.json`. Place name via TerritoryType Column5 -> PlaceName (column identity INFERRED as in x-hw-3, values MEASURED).

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 962 | k5t1 | 舊薩雷安 | NO | None | 70396 |
| 987 | k5e1 | 正廳 | NO | None | 70396 |
| 1167 | y6d1 | 生息河岸 | NO | None | 70415 |
| 1185 | y6t1 | 圖萊尤拉 | NO | None | 70396,70397,70398,70399,70400,70401,70406,70407,70413,70414,70415,70418,70419,70420,70432,70433 |
| 1187 | y6f1 | 奧闊帕恰山 | NO | None | 70407,70408,70409,70410,70411,70412,70413,70425,70426,70427,70428,70429,70430,70431,70432 |
| 1188 | y6f2 | 克扎瑪烏卡濕地 | NO | None | 70401,70402,70403,70404,70405,70406,70415,70416,70417,70418,70420,70421,70422,70423,70424,70425 |
| 1189 | y6f3 | 亞克特爾樹海 | NO | None | 70433,70434,70435,70436,70437 |
| 1193 | y6d2 | 沃克佐莫山 | NO | None | 70427 |
| 1195 | y6fa | 沃刻拉朵山 | NO | None | 70430 |
| 1206 | y6e3 | 航船甲板 | NO | None | 70396 |
| 1210 | ec050 | 金凰大堂 | NO | None | 70419 |

All 11 are blockers (not served, no NPC data): 962, 987, 1167, 1185, 1187, 1188, 1189, 1193, 1195, 1206, 1210. Unblocking value: 1188 (16 quests), 1185 (16), 1187 (15), 1189 (5).

## 5. The ten drafts (MEASURED from scene-map.json and data/story/scenes)

| Quest | scene map | accept / turn-in | steps with no scene | unassigned scenes | items / notes |
|---|---|---|---|---|---|
| 70406 了解哈努族 | open | 0,1 / 30 | 無精打采的哈努族, 憂慮的哈努族, 悲傷的哈努族, 烏克・耶伏 | 27 scenes | - |
| 70409 金之試煉 | open | 0,1 / 38 | 哈維利, 瑪布露 | 3,4,5,8,9,12-15,17,18 | trade: event items 2003479 羊駝絨, 2003485 毛絨斗篷; menu + spawn scenes |
| 70413 了解佩魯佩魯族 | complete / speaker-join | 0,1 / 15 | - | 13 scenes | - |
| 70416 收集之民——莫布林族 | complete / inferred-order | 0,1 / 16 | - | none | menu + spawn |
| 70418 罐之試煉 | open | 0,1 / 24 | 瑞笛洛珂, 洛皮利, 豐讓丹 | 10 scenes | - |
| 70424 拯救烏克・拉瑪特 | complete / structure | 0,1 / 3 | - | 2,4,5,6,7 | - |
| 70425 記憶之民——尤卡巨人族 | complete / inferred-order | 0,1 / 27 | - | 21 | menu |
| 70431 封之試煉 | complete / speaker-join | 0,1 / 17 | - | 19 scenes | - |
| 70432 烏克・拉瑪特眼中的和平 | open | 0,1 / 24 | 靈豹之民店員 | 13 scenes | spawn |
| 70435 無知引發衝突，理解建立友誼 | open | 0,1 / 14 | 靈豹之民烹調師, 烏克・拉瑪特, 烏克・耶伏 | 11 | spawn |

- Even the three `onlyTerritoryBlocked` quests have unassigned scenes (70424: 2,4,5,6,7; 70413/70431: 13 and 19). scene-map.json still says complete; whether those scenes play (cutscene / repeat talk) is OPEN and must be measured before a definition leaves draft.
- 70409 has two hand-over items: HEAD ClientQuests.cs advances a deliver step on the first trade (noted by msq2x-21-23 / x-hw-3), which may not fit two items (INFERRED, OPEN).

## 6. Exactly what was run

- Probe (scratch, outside the repo): genre counts per expansion from the Quest sheet (output in section 1).
- `build_xdt1.py D:/Download/remake <scratch>/out` with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`; asserts name, level, previous quests, order key, issuer/target names against the sheet for all 42 quests and the served capability set. Output: `slice 42 registered [] drafts [70406, 70409, 70413, 70416, 70418, 70424, 70425, 70431, 70432, 70435]`.
- Patch made from a scratch `git init` (core.autocrlf=false). `git apply --check work/e27/lanes/x-dt-1/0001-e27-x-dt-1.patch` from the repo root: **OK** at HEAD 31931bf2 (MEASURED).
- Patch applied into an empty scratch repo; `check.py D:/Download/remake <applied lane>`: **0 problems**; `test_check.py`: **52 checks passed**.
- Not run: .NET, anything touching the game, servers or ports, run-suites.

## 7. Overlaps

- No other `register.json` under work/e27/lanes or data/original-client/quests/e27-* names a slice quest id (checker info line). x-dt-2 / x-dt-3 folders do not exist yet; they should start at 70438 (position 43) and 70480 (position 85) per the 42/42/41 split.
- Codex `work/codex/dt-base` covers the same 125 quests as unapplied proposals (definitions.patch, 70415-contact, 70427-intro, 70430-*, arrival-routes, etc.). xrev-黃金-a/-b review those. Clues used here: order (identical), quest-status.json status/abilities (recorded as `clueCodex`, all 42 names agree, not used in any decision). Codex's DT C# journeys do not compile on HEAD without 11 prerequisite patches and have no activation path (xrev-黃金-a A1/A4); nothing was taken from them.

## 8. OPEN items and the shortest measurement

1. **NPC data for the 11 Dawntrail territories** (top blocker, all 42 quests). Shortest: produce `data/original-client/npcs/1188.json`, `1185.json`, `1187.json` with the existing territory NPC pipeline (its producer is not identified by this lane, OPEN), then rerun `build_xdt1.py` + `check.py`; 70413, 70424, 70431 would then become registrable by data. Live check after that: enter 1187/1188 on the local server and confirm the issuer appears at the listed Level row.
2. **Scene dispatch** for the 28 open and 7 inferred quests, and the unassigned scenes of the 3 complete ones. Shortest: with the previous quest test-granted, talk to each draft's accept NPC and each target on the local server and record which scene id the client plays per (actor, sequence).
3. **Closed capabilities**: eobj-interact (29 quests), event-enemies (70404, 70405, 70411, 70422, 70429; BNpcBase only, no BNpcName binding), emote (70412, 70421), quest battle QB 5068 (no sheet row), duties CFC 826 / 824 / 832 (no duty data at HEAD).
4. **Reachability**: 70396 needs 70289 (Endwalker end) completed; nothing in EW is served, so any trial needs a test grant.
