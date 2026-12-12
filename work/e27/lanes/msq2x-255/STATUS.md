# E27 lane msq2x-255: status

Scope: main story after the 2.0 credits, patch 2.55 block, from 65906 伊達的決心 to 65964 希望的燈火. These are stations 206-221 in the numbering of `work/e26/plan/msq-c.md`.
Deliverable: `0001-e27-msq2x-255.patch`. It adds new files only, with LF line ends. `git apply --check` passes from the repo root at HEAD ba05409, the last check (lane start was e1a9920).
None of this has been played in the client. Every test below is an engineering check only.

## Result in one line

Of the 16 quests, 7 are already installed and 8 stay OPEN behind closed capabilities. The remaining quest, **65963 漫長的慶功會** (station 220), is authored here with a corrected scene map.
The patch also carries a **proposal** for installed 65964 希望的燈火: its scene map never plays scene 5, which holds the 2.55 ending cutscenes and the staff roll. The proposal is not registered.
In natural play the block stops first at 65954 交錯的思緒 (station 211, event-enemies) and then at 70127 (InstanceContent 5063). 65963 therefore needs a test grant of 65962.

## Block and order (how it was derived)

- Order (MEASURED-static): `data/original-client/quests/msq-arr.json` `convergenceSuffix[205:221]`. This is the same method and the same station numbers as msq-c.md section 0. The ordering itself is generator output (INFERRED for ordering, as msq-c says).
- Block boundary:
  - MEASURED: on the Quest sheet `Id`, stations 198-205 are GaiUse501..508 (65965 犧牲與誓言 = GaiUse508_00429), and stations 206-221 are GaiUse601..616. The one exception is 70127, which is XxcUse607_04591.
  - INFERRED: that the 6xx block is patch 2.55. The client sheets have no patch field.
  - External reference (behaviour/identification only): consolegameswiki `User:Blackskye/sandbox/msq` lists 16 quests for 2.55, starting after the last 2.5 quest. The count and the position agree.
- Branch (MEASURED, Quest sheet PreviousQuest):
  - 65956 has two followers: 65957 → 65958 (the 塔塔露 line) and 65959 → 65960 (the 乙太學者 line).
  - 65961 needs both 65958 and 65960 (PreviousQuestJoin 1 = all).
  - Stations 214-217 are therefore two parallel branches. msq-arr linearises them.

## Per-quest inventory (stations 206-221)

Columns: station, id, name (Quest sheet, verbatim), previous (sheet), installed in playable.json (order), capabilities from definitions-e25d.json, status / exact blocker.

| st | id | name | previous | installed | caps | status / exact blocker |
|---|---|---|---|---|---|---|
| 206 | 65906 | 伊達的決心 | 65965 | Y (176; needsTestGrant 65965) | hand-over | Seq 2/3 deliver-item 買花的錢 2001546 / 梅茵菲娜雛菊 2001547. Needs OF_QUEST_ALLOW_HANDOVER=1; the answer carrier is M2 OPEN. 65965 (2.5) is not installed. |
| 207 | 65907 | 來自伊修加爾德的請求 | 65906 | Y (177) | - | No static blocker (never played). |
| 208 | 65908 | 邪龍狂嘯 | 65907 | Y (178) | cutscene | No static blocker. POPRANGE0 relocation is not served (shared gap, see open item 3). |
| 209 | 65909 | 投身戰場 | 65908 | Y (179) | - | No static blocker. |
| 210 | 65927 | 召集義勇兵 | 65909 | Y (180) | - | No static blocker. |
| 211 | 65954 | 交錯的思緒 | 65927 | N | event-enemies* | **OPEN.** Event-enemies capability closed. Seq 4 kills 蜻蜓飛蜥 ×3 and 突擊雙足飛龍 ×3; seq 5 kills 丘崗龍鳥 ×5 and 部落之首. Spawn tier is legacy_layout_candidate. Each kill step has an EObj 指定地點. |
| 212 | 70127 | 皇都伊修加爾德保衛戰 | 65954 | N | cutscene, quest-battle* | **OPEN.** Content 5063 is InstanceContent (CFC 885 ec045, TerritoryType 1068; questbattle-enemies.md appendix C), not a QuestBattle row. `quest-battles/5063.json` has null territory and entry and 0 enemies. No entry interaction is aligned. Seq 2 has no scene mapping. Seq 1 and 3 are order-dp, with 7 order-dp actors in seq 3. |
| 213 | 65956 | 塔塔露的憂鬱 | 70127 | N | eobj-interact* | **OPEN.** Seq 1 interact-eobj 指定地點 (Level 5607483, eobjBaseId null). |
| 214 | 65957 | 進擊的塔塔露 | 65956 | N | eobj-interact* | **OPEN.** Seq 3 interact-eobj 指定地點 Level 5583562 plus 1 unnamed EObj. Seq 3 is order-dp. |
| 215 | 65958 | 大家都愛塔塔露 | 65957 | N | event-enemies* | **OPEN.** Seq 3 kill 莫高海蛇 (BNpcName 3340 / BNpcBase 3660; only Garland gives this binding) at 指定地點 Level 5584487. |
| 216 | 65959 | 臨時護衛 | 65956 | N | event-enemies* | **OPEN.** Three kill steps: 飛虻陷阱草 ×3; BNpcBase 130 ×2 + 樹妖; 亡魂 ×5. BNpcBase 130 has no BNpcName, so its name is unknown and the quest stays closed. |
| 217 | 65960 | 乙太學者的再次調查 | 65959 | N | eobj-interact* | **OPEN.** Seq 2 指定地點 Level 5607547. Seq 1, seq 2 and the report talks are order-dp. |
| 218 | 65961 | 慶功會為誰而開 | 65958 + 65960 | Y (181; needsTestGrant 65958, 65960) | cutscene | No static blocker. POPRANGE0 relocation is not served. |
| 219 | 65962 | 廢棄月臺的偶遇 | 65961 | N | cutscene, eobj-interact* | **OPEN.** Seq 2/3 wait-at-location 指定地點 Level 5608173/5608174. Seq 4 interact-eobj 微弱的光芒 Level 5572886 (order-dp). The report hands over event item 微髒的瓶子 2001545 (M2). |
| 220 | 65963 | 漫長的慶功會 | 65962 | N → **authored here** | cutscene | **Registered** (register.json). It needs a test grant of 65962. The relocation is OPEN (see below). |
| 221 | 65964 | 希望的燈火 | 65963 | Y (182; needsTestGrant 65963) | cutscene | Scene 5 (2.55 ending + PlayStaffRoll) is unmapped. A **proposal** is in the patch. |

`*` = not in FrontServedCapabilities (`src/Reimagined.Runs/ClientQuests.cs:105`; `work/original-client-run/event_flow.py` SUPPORTED_CAPABILITIES).
Counts: 16 quests. 7 installed, 1 registered, 8 OPEN. The one duty in this block is 70127: InstanceContent 5063 / ContentFinderCondition 885 (OPEN). The project has no `duties/cfc-885.json` (checked with ls).

## What the patch adds (all new files)

| File | Purpose |
|---|---|
| `data/original-client/quests/e27-msq2x-255/65963.json` | Quest object in `playable.json` schema. It is the `definitions-e25d.json` record with the seq 0/1/2 interactions remapped. `gates` is emptied. It sets `needsTestGrant [65962]` and `prerequisitesInList false`. An `e27_255` block holds provenance and relocations. `order` is not set. |
| `data/original-client/quests/e27-msq2x-255/scenes/65963.json` | Scene map (`original-client-quest-scenes/1`) built from `scenes/65963.json` with the remap. It keeps the previous values in `e27_255Previous` and adds `e27_255Relocations`. |
| `data/original-client/quests/e27-msq2x-255/proposals/scenes/65964.json` | **Proposal, not registered.** It is `scenes/65964.json` with scene 5 appended after the reward scene 4 (`any`). |
| `data/original-client/quests/e27-msq2x-255/register.json` | Registration (1 quest), the proposal, the installed list (7) and the OPEN list (8, with blockers), plus the merge steps. |
| `tools/quest_e27_255/build_e27_255.py` | Rebuilds the three JSON data files from the repo data. It writes only to `--out`. |
| `tools/quest_e27_255/check_e27_255.py` | Checker against the local TC sheets (rules below). |
| `tools/quest_e27_255/test_e27_255.py` | 27 unittest cases: checker positives and negatives (including the 巴薩羅繆/皮平 swap), builder reproduction, front consumer (SceneRun walk, zero-status No pin), inertness. Four are skipped in merged mode. |

Switches: none. The patch is inert until it is registered. No code reads `e27-msq2x-255/`, and `test_nothing_reads_the_folder` checks `src/` and `work/original-client-run/` for this.
Shared files are untouched: playable.json, scenes/65963.json, scenes/65964.json and indices.

### Merge steps for the integrator (also in register.json `merge`)
1. Append `e27-msq2x-255/65963.json` to `playable.json` `quests`, with `order` between 65961 (181) and 65964 (182).
2. **Replace** `scenes/65963.json` with `e27-msq2x-255/scenes/65963.json`. SceneDocs reads only `scenes/<id>.json`.
3. In 65964, set `needsTestGrant` [65963] → [] and `prerequisitesInList` → true.
4. Update `scenes/index.json` and `playable-blocked-e25d.json` (and the coverage files, if they are kept current).
5. Optional, a separate decision: replace `scenes/65964.json` with the proposal.
6. Rerun `check_e27_255.py --merged` and `test_e27_255.py` with `E27_255_MERGED=1`.
7. Hazards:
   - Confidence `speaker-pair` ranks 0 in scene_flow, so `live_list.py` will list 娜娜莫的侍女 and 皮平 as weak.
   - Regenerating playable.json from definitions-e25d.json drops the merge.

## 65963 remap: evidence

Generated mapping (order-dp, the reason the quest was not installed): 娜娜莫的侍女 → 4 (cutscene only), 巴薩羅繆 → 7, 皮平 → 8 (cutscene only). Scenes 2, 3 and 6 were never played.

- MEASURED (`data/story/scenes/65963.json`, decode of `game_script/quest/004/gaiuse615_00427.luab`):
  - Speaker keys by scene: 1 MOMODI; 3 LADYINWAITING00427 + SYSTEM + Q1 (YesNo 要前往娜娜莫的房間嗎？); 5 MOMODI; 6 BARTHOLOMEW; 7 PIPPIN/ALPHINAUD/CID; 9 ALPHINAUD; 10 HAURCHEFANT; 11 ALPHINAUD; 12 YAELLE.
  - Scenes 2 (cutscenes 713, 714), 4 (715 … 750) and 8 (751, 752) have no talk speaker.
  - The IsAcceptEvent chain is seq 1 ACTOR1 / ACTOR0 / ACTOR2, seq 2 ACTOR3 / ACTOR4, and FINISH ACTOR5 / ACTOR6 / ACTOR7. The checker's event-order rule requires the heads to ascend along it: 0 | 3, 5, 6 | 7, 9 | 10, 11, 12.
  - The keys LADYINWAITING00427, BARTHOLOMEW and PIPPIN have no data join to an NPC (`speakers[].status` "no data join"). Those three bindings rest on the key spelling plus the event order, not on a data join. A 巴薩羅繆/皮平 swap passes the speaker rule; the event-order rule rejects it (test).
- MEASURED (`data/story/cutscenes/*.json` lines):
  - 713 gaiuse60230: the lady-in-waiting says 我這就去將英雄帶到這裡.
  - 714 gaiuse60240: the banquet; the hero 好像到流沙屋找莫莫蒂去了.
  - 715 gaiuse60250 opens with 陛下，客人到了.
  - 751: 希德 says 我們這就起飛. 752 is r1f1 (Coerthas): 我們到巨龍首營地去.
- External behaviour reference: the consolegameswiki `The_Parting_Glass` dialogue lists the voiced cutscene under "Accepting the quest", after 莫莫蒂's lines.
- INFERRED chains:
  - seq 0 莫莫蒂: 0 → 1 → 2.
  - seq 1 娜娜莫的侍女: 3 → 4. 巴薩羅繆: 6.
  - seq 2 皮平: 7 → 8.
  - Unchanged: 莫莫蒂 5 (join), 阿爾菲諾 1011622 9 (join), and seq 255 10/11/12.
  - Result: every decoded scene 0-12 is used exactly once.
- Relocation:
  - MEASURED (script defines + Level sheet): POPRANGE0 = Level 5608625 (T141 中薩納蘭, 76.35/-0.47/-169.68, 2.6 m from 皮平's Level 5608517). POPRANGE1 = Level 5608535 (T155, 222.87/252.33/119.04).
  - INFERRED: POPRANGE0 applies after scene 4 and POPRANGE1 after scene 8.
  - OPEN: the only POPRANGE consumer found in `src/` and `work/original-client-run/` is `src/Reimagined.OriginalFront/OpeningExit.cs`, for opening exits from `data/original-client/opening/exits.json`, which has no row for 65963. The front's `scene-zone-move` travel request is emitted only after a fade-out-without-fade-in scene and carries no target (scene_flow.py:266, M3).
  - Scene 4 and scene 8 end on `Skip(SKIP_FINALIZE_AUTO_FADEIN)`; scene 7 ends on FadeOut. What the client does when no zone move follows (control returned in place, or a stall) is unmeasured, so it is a live question, not a claim.
  - MEASURED: 33 installed quests carry POPRANGE defines (msq-arr.json defines against playable.json). Six of them are `attune` quests (冒險者入門), 2 declare scene-zone-move (66056, 66989) and the rest declare no relocation capability (e.g. 65908, 65961, 65964). INFERRED: that they share the same relocation gap.

## Checker rules (`check_e27_255.py --defs <dir> --repo-root <repo>`)

Sheets are read through `tools/story/_msq_schema.py`, filtered to the rows needed. Nothing is rescanned or extracted. The checker is derived from the msq-b lane checker. It checks:
- The LoadCore keys are present.
- Quest row: Name / Id / level / PreviousQuest / Join / Issuer / TargetEnd.
- Rewards and item names (Item Column9). categoryName comes from ClassJobCategory.
- Every NPC: ENpcResident Singular verbatim, and the Level row with Object / Territory / position within 0.01.
- Listeners per sequence.
- ToDo / SEQ_ text rows.
- Every scene exists, and the definition and the scene map agree.
- **Speaker rule:** the head talk scene has a speaker. A named key never heads an NPC of another name. A single-key scene key belongs to NPCs of one name only, so 阿爾菲諾 1011622 and 1010928 may share ALPHINAUD.
- **Coverage:** every decoded scene is used exactly once, and playPlan chains are consistent.
- Capabilities served, and no kill / EObj / QB / trade / order-dp / gates.
- Chain: previous is listed, registered earlier, or in needsTestGrant.
- POPRANGE Level rows.
- **Block partition:** installed + open + register = convergenceSuffix stations 206-221. Station numbers, names and the 6xx nativeId block are checked, installed quests must be listed and the others must not.
- No file for an OPEN or installed quest.
- Proposal coverage.

Result: `ok 65963 漫長的慶功會: 4 steps, 6 NPC placements checked`, 0 errors.
Negative tests:
- The generator's own record and map fail (order-dp, gates, unused scenes 2/3/6, no talk scene for 侍女/皮平).
- The current installed `scenes/65964.json` fails coverage (`scene 5 is used by no interaction`).

## What I ran

All work ran in the scratch directory `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/m255`. Python: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.
- `git apply --check work/e27/lanes/msq2x-255/0001-e27-msq2x-255.patch` from the repo root: OK, at HEAD b31962f.
- Applied the patch into an empty scratch directory, then:
  - `check_e27_255.py`: 0 errors.
  - `test_e27_255.py` (E27_255_REPO_ROOT=repo, E27_255_DEFS=applied dir): **27 tests OK**.
- Merged mode, on a scratch composite root. It holds copies of the files the checker and tests open: the quests/*.json lists, scenes/65963 and 65964, data/story/scenes/65963 and 65964, ClientQuests.cs, _msq_schema.py, the schema .yml files and only `*.py` of work/original-client-run. I applied the patch there and performed merge steps 1-3 (order 182, 65964 → 183).
  - `check_e27_255.py --merged`: 0 errors.
  - `E27_255_MERGED=1 test_e27_255.py`: 27 run, OK, 4 skipped.
  - Half merge (playable entry added, shared scene map left as generated): `--merged` fails with `scenes/65963.json is not the lane scene map`.
  - After the merge the builder refuses to run, because its generator input carries the override.
- Front consumer (in tests): `QuestPlans(scenes_new=True)` on an in-memory playable.json + 65963, with SceneDocs on the lane map.
  - Heads: seq 0 → 0, seq 1 侍女 → 3, seq 2 皮平 → 7, seq 255 → 10.
  - Seq 1/2 get `scenesBlocked` on the flat path because their chains carry a `when`. `scene_interaction` still resolves both, so `_available` is True only with 65962 completed at level 50.
  - SceneRun walk:
    - accept returns [1], [], [] → plays 0, 1, 2, with an `accept` op.
    - 侍女 returns [], [] → plays 3, 4, then `talk` seq 1.
    - 皮平 → plays 7, 8, then `talk` seq 2.
- Rules side: copied `src/Reimagined.Runs/*.cs` to scratch and built a probe console with work/engine_route/dotnet (private `--artifacts-path`, -m:1). The build reported no warnings or errors. The probe source is kept in `smoke-dotnet/` (Program.cs, Smoke.csproj; it expects `../Runs/Reimagined.Runs.csproj` next to it).
  - `QuestCatalog.Load` on playable.json + 65963 loads 188 quests. 65963 has steps 0 accept, 1 talk, 2 talk, 255 report; caps [cutscene].
  - Before 65962: `prerequisite`. After: ok, and accept → seq 1.
  - Talk 皮平 at seq 1 → wrong-npc. 巴薩羅繆 → wrong-npc (non-completing). 侍女 → seq 2. 阿爾菲諾 → wrong-npc. 皮平 → seq 255.
  - Complete at 雅艾勒 → wrong-npc; at 奧爾什方 → ok.
  - `Reachable(65963)` False and `Reachable(65964)` False, because 65962 is OPEN.

Not run: the game, any server or listener, `work/e14/run-suites.sh`, or the repo test suites. I made no git writes in the repo; the patch was built in a separate scratch git directory.

## Open items

1. **Top item:** the 65963 relocation.
   - The original places the player at POPRANGE0 (中薩納蘭, beside 皮平) after the escape cutscene, and at POPRANGE1 (T155) after the airship cutscene (INFERRED from the Level rows and the cutscene content).
   - Nothing on the served path does that (the only POPRANGE consumer is OpeningExit.cs, for opening exits). 33 installed quests carry POPRANGE defines too (INFERRED shared gap).
   - Suggested fix (shared, one rule): read POPRANGE<n> from the script defines and, after the scene that ends the step, send the zone move to that Level row. This needs the live zone-change carrier (M3).
2. The chain is cut before 65963. 65962 is OPEN (eobj-interact, wait-at-location, hand-over), and the 2.55 line already stops at 65954 (event-enemies) and 70127 (InstanceContent 5063). With 65965 granted, natural play can reach only 65906 (hand-over switch) through 65927, so 65963 needs a `questgrant` of 65962.
3. 65964 proposal: whether scene 5 really follows the reward scene 4 in the server flow is INFERRED from the script order (scene 4 holds QuestReward / QuestCompleted, scene 5 holds the cutscenes and PlayStaffRoll 1). Not applied.
4. Scene 3 of 65963 has a YesNo with `CancelEventScene` on No. Yes returns no args, so no `when` over params can tell Yes from No.
   - `event_flow.py` reads the EventReturn status byte (event_packets.py decode, `status`). On a non-zero status it finishes the session before `SceneRun.on_return` runs (0x32/0x33 = cancelled, E21 quest-wire P2), so no scene 4 plays.
   - If CancelEventScene arrives with status 0, the `any` gate plays scene 4 and the step advances. A test pins this behaviour (`test_zero_status_no_on_scene_3_still_plays_4`).
   - The scene-3 record carries `yesNo` / `cancelOnNo` markers. Which status a No sends is unmeasured (the same question as limsa-65643-testplay.md:63).
5. Cutscene flags (M1) for scenes 2, 4 and 8 are sent as on every SceneRun. Scene 4 chains 18 cutscenes (715-750, including 783/784).
6. `expAmount` is null (formula not recovered). There are no item rewards to check beyond the sheet.

## Questions only a live session can answer

- After accepting 65963 from 莫莫蒂 (65962 granted, level 50, OF_SCENES_NEW=1), does scene 2 (cutscenes 713/714) play right after scene 1?
- Talking to 娜娜莫的侍女: does scene 3 show the long-cutscene notice and YesNo, and on Yes does scene 4 play all its cutscenes? What return arrives on No?
- After scene 4, where is the player in the original: T141 at Level 5608625, or still in 烏爾達哈? What does the client expect from the server for this move? With today's server (no move sent), does control return after `SKIP_FINALIZE_AUTO_FADEIN`, or does the client stall?
- On No in scene 3, what return status arrives (0, or 0x32/0x33)?
- Does 巴薩羅繆's talk (scene 6) play his single line without advancing? Does 皮平 play 7 then 8, and where does the player land afterwards (T155 Level 5608535)?
- For 65964 with the proposal: after the reward in scene 4, does scene 5 play the ending cutscenes and the staff roll?
