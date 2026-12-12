# E27 lane msq2x-21-23: main story 2.1-2.3 (after the 2.0 credits)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, and no git write was made. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Scope: stations **142-179** of the msq-arr convergence suffix, 38 quests, 66711 拂曉之所在 to 66996 艾奧傑亞的守護者. 21 are already in playable.json and 17 are not.
- **2 quests registered** (new definition files):
  - **69415 拂曉的使命** (st152, 2.2): order-dp seq 2 is confirmed by a named speaker key; no remap.
  - **66993 先鋒組織** (st176, 2.3): the generated seq 2/5/8 scene map contradicts the speaker keys, so it is remapped and comes with a replacement scene map.
- **15 stay OPEN**, each with an exact blocker in `register.json` `notRegistered`, which the checker verifies against the data:
  - 13 have a closed capability.
  - 66979: emote ToDo.
  - 66996: deliver-item to 8 NPCs, which HEAD rules finish after the first trade.
- Assuming 70058 (end of 2.0) is completed or granted, a walk from st142 stops at **st143 69410 追星** (event-enemies; MEASURED-static). Both registered quests need test grants to be reached (see section 4).

## 1. Order and patch split

- **Order (MEASURED-static):** `data/original-client/quests/msq-arr.json` `convergenceSuffix` indices 141..178, the same method and station numbering as work/e26/plan/msq-c.md section 0. Each quest's `requirements.previousQuests` is the station before it (a linear chain). The checker verifies previous/next against all three city routes.
- **Patch split (INFERRED):** 2.1 = st142-151, 2.2 = st152-165, 2.3 = st166-179. The local data has no patch field.
  - Source: consolegameswiki "Seventh Astral Era Main Scenario Quests" (post-6.x reduced MSQ). It lists 2.1 with 10 quests, 2.2 with 14 and 2.3 with 14, and 80 for 2.1-2.55, which equals the 80 local stations 142-221.
  - Cross-check against the msq-arr issuers at each boundary. The wiki's first/last givers are Minfilia/Minfilia (2.1), Minfilia/Yugiri (2.2) and Minfilia/Slafborn (2.3). Local issuers:
    - st142 66711 敏菲利亞, st151 69414 敏菲利亞
    - st152 69415 敏菲利亞, st165 66899 夕霧
    - st166 66978 敏菲利亞, st179 66996 斯拉佛伯恩
  - The wiki also names a 2.3 quest "Eorzea Defended" that is unlocked by the last 2.3 quest and not counted. In msq-arr the only quest with 66996 as a previous quest is 65588 抄寫師的陰影 (st180, the first 2.4 quest; MEASURED by scan of `previousQuests` ids). "Eorzea Defended" is therefore not a station of the suffix (OPEN: which TC quest it is).
  - The wiki says this content was revised, so the TC 7.3 quest set is the reduced one. That agrees with the local count of 80.

## 2. Patch

`0001-e27-msq2x-21-23.patch` contains 6 NEW files and modifies nothing. `git apply --check` from the repo root passes at HEAD ba05409 (MEASURED, last step of the lane; earlier checks at 0c8b636 and b31962f; the rules probe used `git archive` of 0c8b636).

| File | Content |
|---|---|
| `data/original-client/quests/e27-msq2x-21-23/69415.json` | The playable-entry shape: the definitions-e25d object with `gates` moved into `e27.gatesAtSource`, `e27Basis` on seq 2, `needsTestGrant []` and `prerequisitesInList true`. `order` is not set; the integrator sets it after 69414. |
| `.../66993.json` | Same shape. 14 interactions of seq 2/5/8 are remapped (old values in `e27Previous`), with confidence `speaker-pair`, `repeatScene` and `e27Basis`. `needsTestGrant [66992]`. |
| `.../scenes/66993.json` | Replacement for `quests/scenes/66993.json`, which SceneDocs reads. It has the same remap, rebuilt scene records, and `repeatSceneRecord`. `unusedScenes` and `readiness` are recomputed, with the old values in `e27Previous`. |
| `.../register.json` | `quests[]` (2), `installed[]` (21), `notRegistered[]` (15 with `blockerKinds` and `blockers`), `proposals[]` (66996 per-NPC trade data, NOT registered), `patchSplit`, `merge` steps. |
| `tools/original-client/quests/e27_msq2x_21_23/check.py` | Read-only checker. Usage: `[repo root [lane folder]] [--merged]`. Exit 0 = no problem. |
| `tools/original-client/quests/e27_msq2x_21_23/test_check.py` | 17 plain-assert checks, 12 of them negative mutations, plus a post-merge check. |

**Switches / inertness:**
- No switch is added. The folder is inert until the integrator merges it.
- MEASURED by the `test_nothing_reads_the_folder` check: no `.cs`/`.py` under `src/` or `work/original-client-run/` names `e27-msq2x-21-23`.
- QuestCatalog/QuestPlans read playable.json, and SceneDocs reads `quests/scenes/<id>.json`.
- Once merged, both quests need `OF_SCENES_NEW=1`, like the installed post-2.0 quests. Their multi-target steps have empty `scenes[]`, which are filled from `interactions[]` only in that mode (event_flow.py QuestPlans).

**Merge steps** (also in register.json `merge`):
1. Append both objects to playable.json and set `order`.
2. **Replace** `scenes/66993.json`.
3. Update the derived lists that still call them order-dp or blocked (`scenes/index.json`, `playable-blocked-e25d.json`).
4. Rerun `check.py --merged` and `test_check.py`. The equality test makes the checker report a playable entry that differs from the lane file.

Lane-folder extras (not in the patch):
- `build_msq2x.py <repo> <out>`: rebuilds every patch data file and `inventory.md` from repo data, read-only.
- `smoke-dotnet/`: the rules probe used in section 4.

**Hazards for the integrator** (MEASURED by grep of work/original-client-run):
- `speaker-pair` ranks 0 in `SceneDocs.interaction` (scene_flow.py:94), below `order-dp` (1).
- The replacement map keeps `readiness.mappedForPlay: false`.
- No play path filters on either value. The only `min_rank` > 0 caller and the only `mappedForPlay` reader are in test_event_flow.py:738-744, for another quest. A tool that lists rank < 2 as weak (for example work/e25c/tools/live_list.py, as msq-b notes) will list the 14 remapped talks.
- Regenerating playable.json from definitions-e25d.json drops this merge.

## 3. Evidence for the two registrations

**69415 拂曉的使命**
- Steps: 0 accept 敏菲利亞 (351); 1 talk 雅・修朵拉 (140, Level 4620020); 2 talk 弗弗魯帕 (140, 3629823); 255 report 桑克瑞德 (140, 4620221).
- MEASURED (client-lua-static, data/story/scenes/69415.json):
  - Scene 4 is the only scene with speaker key FUFULUPA.
  - `speakers.FUFULUPA.name` = 弗弗魯帕 (basis "global-consistent (7 quests)").
  - The scene map already gives 1002058 → scene 4. The source gate was only "order-dp".
- OPEN:
  - Scenes 5 (THANCRED, 4 lines) and 6 (cutscene 460, gaiuse20110, `playedByQuests [69415]`) are in no playPlan, so cutscene 460 is not played.
  - Precedent: 13 installed quests leave cutscene scenes unassigned (MEASURED scan of playable.json; for example 69411, 69414, 66514).
  - INFERRED from the text: scene 5 ends with Thancred saying he will tell Urianger, and cutscene 460 opens with Thancred calling him. Not used.
  - The hooks have no SEQ_2 branch at all, so how the client offers the seq-2 talk is unmeasured.
  - Fade: scene 6 ends with `Skip(SKIP_FINALIZE_AUTO_FADEIN)`, and reward scene 7 starts with `Wait(30)`, `FadeIn`, `WaitForFade` (MEASURED-static). Without scene 6 the reward scene fades in from a screen that was never faded out. Whether that is harmless is OPEN (live question 1).
  - There are 4 choice reward items, and no front path exists for a choice window.

**66993 先鋒組織**
- Why remap (MEASURED, data/story/scenes/66993.json against definitions-e25d / scenes/66993.json): the generated map gives
  - 雷納 scene 7 (speaker CARVALLAIN), 卡爾瓦蘭 8 (RHOSWEN), 羅絲溫 9;
  - 勞倫修斯 17 (CEINGULED), 賽因古蕾德 19 (URSANDEL);
  - 威爾雷德 30 (SYNTGOHT), 奧爾森 31 (LANDEBERT);
  - 赫・納恩薩 its own repeat scene 11 (rated `join`).
  - Scenes 4/6/10/14/15/26/27/29 were unused.
- New map (completing / repeat):

  | seq | NPC → scenes |
  |---|---|
  | 2 | 雷納 4/5, 卡爾瓦蘭 6/7, 羅絲溫 8/9, 赫・納恩薩 10/11 (里奧爾 3, unchanged) |
  | 5 | 勞倫修斯 14, 阿麗亞娜 15/16, 賽因古蕾德 17/18, 于爾桑代爾 19/20, 伊西多爾 21 (non-completing) |
  | 8 | 威爾雷德 26, 奧爾森 27/28, 辛特戈特 29/30, 蘭德伯特 31/32, 耶蘿・姆恩 33/34 |

- Grounding (MEASURED-static; the checker enforces each point):
  - Each speaker key occurs only in its own scene group.
  - The actor define order (ACTOR3..6, 9..13, 16..20) equals the scene-group order, the same order as the IsAcceptEvent chain.
  - Each repeat scene uses the same key and later text rows (for example 080 → 090, 180 → 190, 270 → 280).
  - Two keys have a data name join: RIOL = 里奧爾 and HNAANZA = 赫・納恩薩.
  - INFERRED: the other 12 keys are joined to names by romanisation only (script.speakers "no data join"). Define order is the grounding.
- The rebuilt scene records come from a constructor that reproduces all 24 existing talk records of scenes/66993.json exactly (MEASURED, 0 differences).
- Menu: scene 14 (勞倫修斯, 還記得勞倫修斯嗎？) only selects lines inside the scene. Precedent menus on completing scenes in installed quests: 66001, 69420 (MEASURED scan).
- OPEN:
  - Scene 36 (cutscene 538) is in no playPlan (same precedent as above). INFERRED: scene 35 ends with FadeOut, so 36 follows it.
  - Repeat scenes are only recorded.
  - Previous quest 66992 is not installed (QB89).

## 4. Rules probe and reachability

Probe against HEAD rules: `git archive HEAD src` into scratch, then build `smoke-dotnet` with the lane dotnet: 0 warnings, 0 errors. Input is HEAD playable.json plus the 2 files (MEASURED engineering output, not client behaviour).

- **69415:**
  - Accept is refused with `prerequisite` before 69414, with `level` at Lv49, and is ok at Lv50.
  - 弗弗魯帕 at seq 1 gives wrong-npc. 雅・修朵拉 moves to seq 2. 敏菲利亞 1008546 gives wrong-npc. 弗弗魯帕 moves to seq 255.
  - Completing at 桑克瑞德 is ok.
- **66993:**
  - Steps: 2 talk×5, 5 talk×4, 8 talk×5.
  - Seq 2 needs 5 distinct NPCs; 雷納 again gives `already-credited`. 伊西多爾 at seq 5 gives wrong-npc.
  - The probe walks through to seq 255, and completing at 阿爾菲諾 1009021 is ok.
- `Reachable` is False for both:
  - 69415 ← 69414 (in playable, but its own needsTestGrant is [66728] = st150, which is not installed). Playing 69414 also needs `OF_QUEST_ALLOW_HANDOVER=1` (hand-over to 尤里安傑), or grant 69414 directly.
  - 66993 ← 66992 (QB89).
  - Trying them needs `questgrant 66728` (then 69414 and 69415) or `questgrant 69414`, or `questgrant 66992`.

## 5. What I ran / did not run

Ran (Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8; scratch = session scratchpad/l2123):
1. Survey of the 38 quests (capabilities, gates, hooks, quest battles, instances), plus detail dumps of 69415/66979/66993/66996.
2. `build_msq2x.py D:/Download/remake <scratch>/out` → 2 registered, 15 OPEN, 21 installed.
3. Scene-record constructor validation: 24/24 identical.
4. `check.py`: 0 problems (1 NOTE: menu in 66993 scene 14).
5. `test_check.py`: **17 checks, 0 failed**. They ran on the build tree and again on a copy made by `git apply` of the final patch into an empty directory; that data is identical to the build tree (`diff -r --strip-trailing-cr`).
   - The negatives cover: 66979 registered (emote + shifted map), unremapped 66993, 66996 (deliver-multi), a duty quest, name mutations, a Level row, definition vs scene map, the repeat-scene rule, the define-order rule, chain/grant/station, a false OPEN blocker, and coverage.
   - A post-merge check: an identical entry plus `order` passes, a changed field is reported, and `--merged` requires the entry to be present.
   - The front consumer is a read-only import of the working-tree event_flow/scene_flow. Over `QuestPlans(scenes_new=True)` with SceneDocs, the heads come out as 69415 s2 → 4; 66993 s2 → 4/6, s5 → 14, s8 → 26/33. No step is blocked, and no capability is unsupported.
6. .NET rules probe (section 4).
7. Web: one search plus one fetch of consolegameswiki (patch split only).
8. `git apply --check -v` from the repo root: 6 files OK, exit 0.

Not run:
- The game, any server/listener, work/e14/run-suites.sh, or the repo's own suites.
- `tools/job_audit/check_enemy_names.py` (no enemies in the registered quests).
- pytest (not installed; the tests are plain scripts).
- No sheet re-read: Quest-sheet listener rows are taken from the existing scene maps (`listenerRow`).

## 6. OPEN blockers (not registered)

`register.json` `notRegistered` gives the exact text. Kinds (multi-label): unserved-capability 13, wrong-speaker 5, instance 3, emote-todo 1, quest-battle 1, deliver-multi 1.

- **Duties:**
  - 善王莫古爾・莫古XII世殲滅戰 CFC 66 (st148; duty file tracked in HEAD).
  - 真 利維坦殲滅戰 CFC 72 (st163) and 真 拉姆殲滅戰 CFC 77 (st173). Their duty files exist only as untracked working-tree files from another lane; not in HEAD.
  - All three are also blocked by the closed `instance-duty` capability.
- **Quest battle:** QB89 (st175 66992; file tracked in HEAD).
- **66979 追查難民暴動的原因:**
  - The report ToDo is 「對顫抖的男人做「安撫」的情感動作」 (client-sheet). The emote objective is hidden by `capabilities: []`, and no emote id is in the data.
  - Its seq 1-3 map is shifted by one: 勞班 → scene 3 (SWIFT), 斯威夫特 → 4 (AMALBERGA), while scene 2 holds RAUBAHN.
  - Even with emote served, the map needs a remap like 66993's.
- **66996 艾奧傑亞的守護者:**
  - Seq 2 needs 8 volunteers (ToDo qty 8). HEAD `ClientQuests.cs:545` advances a deliver-item step on the first trade.
  - The per-NPC path (QuestTradeMulti.cs, trade-multi.json, `OF_QUEST_TRADE_MULTI`) exists only in the writer's working tree. `register.json` `proposals[0]` holds its trade data (8 NPCs, trade/after scenes; their speaker keys agree).
  - Cutscene scenes 30/39/41 are unassigned.
- **wrong-speaker diagnostics:** these need a remap before any capability work helps.
  - Named-key mismatch (MEASURED-static): 66894.
  - Shared single-speaker key across two actors (INFERRED heuristic): 66726, 66883, 66995, 66979.
  - 66979 is also visible by hand: RAUBAHN's scene 2 is unused while 勞班 gets SWIFT's scene 3.
- **Installed-but-stalled** (secondary citation of msq-c.md rows, not re-measured here):
  - 147, 149, 159, 162, 172: zone 198/205 warp entry.
  - 158, 174: fade-out / zone-move stall.
  - 165, 166: trigger actor is not the step target.

## 7. Questions only a live session can answer

1. 69415 (`questgrant 69414`, Lv50, OF_SCENES_NEW=1):
   - Does 弗弗魯帕 play scene 4, with the spawned Thancred/Y'shtola walk-ins?
   - Does the original play scene 5 and cutscene 460 at the report? They are not sent today.
   - Does reward scene 7, which starts with FadeIn, look right without the cutscene before it?
2. 66993 (`questgrant 66992`):
   - Does each recruit play the remapped first scene with its own lines?
   - Does the journal counter advance 1/5 … 5/5 (UI8AL)? Does a second talk play the repeat scene?
   - Does the client send the Menu answer of scene 14 back, and does it matter?
   - After scene 35's FadeOut, does the screen return without cutscene 538?
3. Choice rewards (69415: 4 optional items; 66993): which window, and is a return value expected?
4. Which TC quest is "Eorzea Defended" (wiki 2.3 extra, unlocked after 66996)? The suffix continues 66996 → 65588, so it is not a station. This is a data question, answerable from the Quest sheet; it was not looked up here.

## 8. Per-quest inventory (stations 142-179; generated by build_msq2x.py from disk; `*` = capability closed on the front)

| st | patch | id | TC name | issuer -> receiver | Lv | steps (seq:type[target]) | caps (*=closed) | in playable | exact blocker (not installed) | duty / QB / cutscenes |
|---|---|---|---|---|---|---|---|---|---|---|
| 142 | 2.1 | 66711 | 拂曉之所在 | 敏菲利亞@砂之家 -> 阿爾菲諾@砂之家 | 50 | 1:talk[雅・修朵拉+4]; R:report[阿爾菲諾] | cutscene | Y | installed; previous [70058] not installed (needsTestGrant) | cutscenes 2 |
| 143 | 2.1 | 69410 | 追星 | 敏菲利亞@砂之家 -> 阿爾菲諾@東拉諾西亞 | 50 | 1:talk[阿爾菲諾]; 2:talk[格格魯玖]; 3:talk[雲格巴爾+1]; 4:talk[夏馬尼・洛馬尼]; 5:kill[灰白古卜]; 6:talk[芙・拉敏]; R:report[阿爾菲諾] | event-enemies* | N | closed capability: event-enemies | - |
| 144 | 2.1 | 69411 | 母與子 | 芙・拉敏@東拉諾西亞 -> 敏菲利亞@砂之家 | 50 | R:report[敏菲利亞] | - | Y | installed; previous [69410] not installed (needsTestGrant) | cutscenes 1 |
| 145 | 2.1 | 69412 | 前往喪靈鐘 | 敏菲利亞@砂之家 -> 斯拉佛伯恩@摩杜納 | 50 | 1:talk[敏菲利亞]; R:report[斯拉佛伯恩] | cutscene | Y | installed; no static blocker (never played) | cutscenes 1 |
| 146 | 2.1 | 69413 | 黑衣森林的覺醒者 | 斯拉佛伯恩@摩杜納 -> 沃爾賽勒@格里達尼亞新街 | 50 | 1:talk[塔塔露]; 2:talk[敏菲利亞]; R:report[沃爾賽勒] | - | Y | installed; no static blocker (never played) | - |
| 147 | 2.1 | 66725 | 善王駕到 | 沃爾賽勒@格里達尼亞新街 -> 艾・斯密・雅恩@格里達尼亞舊街 | 50 | 1:talk[嘉恩・艾・神納]; R:report[艾・斯密・雅恩] | cutscene | Y | installed; known partial stall (msq-c.md row 147, secondary citation): zone 198/205 warp entry has no handler | cutscenes 1 |
| 148 | 2.1 | 66726 | 大逆不道 | 艾・斯密・雅恩@格里達尼亞舊街 -> 普庫尼・啪咕@黑衣森林南部林區 | 50 | 1:talk[咕波洛・叩普]; 2:enter-area; 3:kill[瑟瑟發抖的莫古利]; 4:kill[惡毒魔菇,惡毒松鼠 x3,惡毒嬰猴,惡毒巨虻 x4,惡毒幼苗 x2,惡毒套索花,惡毒食腐獸,瑟瑟發抖的莫古利]; 5:talk[咕波洛・叩普]; 6:interact-eobj; 7:instance-entry; 8:instance-entry; R:report[普庫尼・啪咕+1] | eobj-interact*,event-enemies*,instance-duty* | N | closed capability: eobj-interact, event-enemies, instance-duty; duty 善王莫古爾・莫古XII世殲滅戰 (CFC 66, IC 20011, t1067, 討伐殲滅戰; duty file tracked in HEAD); scene map contradicts speaker keys: seq 1 咕波洛・叩普 -> scene 2 speaks KUPLOKOPP(?), a key also heading scenes of 普庫尼・啪咕; seq 255 普庫尼・啪咕 -> scene 29 speaks KUPLOKOPP(?), a key also heading scenes of 咕波洛・叩普; gate: steps [5] have no scene mapping; gate: steps [1, 6] are mapped by order alone (order-dp): measure in the client first; gate: kill: event enemies + talk target (K2): kill requirement OPEN; gate: kill: event enemies + talk target (K2): kill requirement OPEN | 善王莫古爾・莫古XII世殲滅戰 (CFC 66) |
| 149 | 2.1 | 66727 | 邪惡的引路人 | 拉雅・奧・神納@黑衣森林南部林區 -> 敏菲利亞@砂之家 | 50 | 1:talk[嘉恩・艾・神納]; R:report[敏菲利亞] | - | Y | installed; previous [66726] not installed (needsTestGrant); known partial stall (msq-c.md row 149, secondary citation): zone 198/205 warp entry | - |
| 150 | 2.1 | 66728 | 白與黑 | 敏菲利亞@砂之家 | 50 | 1:talk[尤里安傑]; 2:enter-area; 3:kill[粗野小頑童 x3]; 4:kill[陰森石像鬼]; 5:kill[扭曲石像鬼 x2]; 6:kill[無影幻術士 x2,無影咒術士 x2]; 7:talk[白袍無影]; R:report[敏菲利亞] | cutscene,eobj-interact*,event-enemies* | N | closed capability: eobj-interact, event-enemies | cutscenes 4 |
| 151 | 2.1 | 69414 | 前往石之家 | 敏菲利亞@砂之家 -> 敏菲利亞@石之家 | 50 | 1:deliver-item[尤里安傑]; 2:talk[塔塔露]; R:report[敏菲利亞] | hand-over | Y | installed; hand-over needs OF_QUEST_ALLOW_HANDOVER=1; previous [66728] not installed (needsTestGrant) | cutscenes 2 |
| 152 | 2.2 | 69415 | 拂曉的使命 | 敏菲利亞@石之家 -> 桑克瑞德@西薩納蘭 | 50 | 1:talk[雅・修朵拉]; 2:talk[弗弗魯帕]; R:report[桑克瑞德] | - | N | REGISTERED by this lane: seq 2 order-dp scene 4 confirmed by speaker key FUFULUPA (named 弗弗魯帕); scenes 5/6 (cutscene 460) unassigned OPEN | cutscenes 1 |
| 153 | 2.2 | 66882 | 水晶失竊事件 | 桑克瑞德@西薩納蘭 -> 弗弗魯帕@西薩納蘭 | 50 | 1:talk[弗弗魯帕]; 2:kill[不明身份的掠奪者 x4]; 3:talk[雅・修朵拉]; R:report[弗弗魯帕] | event-enemies* | N | closed capability: event-enemies; gate: event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified; gate: event enemy BNpcBase 2853: name inferred, spawn membership and trigger unverified | - |
| 154 | 2.2 | 66883 | 異邦的來訪者 | 桑克瑞德@西薩納蘭 -> 勞班@烏爾達哈來生回廊 | 50 | 1:talk[阿爾菲諾]; 2:enter-area; 3:talk[阿爾菲諾]; 4:talk[夕霧]; 5:talk[莫莫蒂]; 6:deliver-item[弗里德烏里希+1]; 7:talk[莫莫蒂]; 8:talk[夕霧]; R:report[勞班] | cutscene,eobj-interact*,hand-over | N | closed capability: eobj-interact; scene map contradicts speaker keys: seq 4 夕霧 -> scene 13 speaks YUGIRI(夕霧), a key also heading scenes of 異邦難民領袖; seq 8 夕霧 -> scene 31 speaks YUGIRI(夕霧), a key also heading scenes of 異邦難民領袖; gate: steps [3] are mapped by order alone (order-dp): measure in the client first; hand-over needs OF_QUEST_ALLOW_HANDOVER=1 (answer carrier M2 OPEN) | cutscenes 2 |
| 155 | 2.2 | 69416 | 安身之處 | 勞班@烏爾達哈來生回廊 -> 阿爾菲諾@烏爾達哈現世回廊 | 50 | 1:talk[勞班]; R:report[阿爾菲諾] | - | Y | installed; previous [66883] not installed (needsTestGrant) | - |
| 156 | 2.2 | 69417 | 多瑪的孩子們 | 阿爾菲諾@烏爾達哈現世回廊 -> 寶山@西薩納蘭 | 50 | 1:talk[寶山]; 2:talk[陽山]; 3:talk[藏起來的孩子+2]; R:report[寶山] | - | Y | installed; no static blocker (never played) | - |
| 157 | 2.2 | 66888 | 前往烏爾達哈 | 寶山@西薩納蘭 -> 阿爾菲諾@烏爾達哈現世回廊 | 50 | 1:talk[人族車夫]; 2:kill[徘徊之眼]; 3:talk[人族車夫]; R:report[阿爾菲諾] | event-enemies* | N | closed capability: event-enemies; gate: steps [3] are mapped by order alone (order-dp): measure in the client first | cutscenes 1 |
| 158 | 2.2 | 69418 | 新的開拓者 | 阿爾菲諾@烏爾達哈現世回廊 -> 敏菲利亞@石之家 | 50 | 1:talk[斯拉佛伯恩]; 2:talk[夕霧]; 3:talk[敏菲利亞]; R:report[敏菲利亞] | cutscene,scene-zone-move | Y | installed; previous [66888] not installed (needsTestGrant); known partial stall (msq-c.md row 158, secondary citation): scene 17 fade-out/zone-move stall | cutscenes 3 |
| 159 | 2.2 | 66892 | 兩位領袖 | 敏菲利亞@石之家 -> 法爾克布瑞達@西拉諾西亞 | 50 | 1:talk[梅爾維布]; R:report[法爾克布瑞達] | - | Y | installed; known partial stall (msq-c.md row 159, secondary citation): zone 198/205 warp entry | - |
| 160 | 2.2 | 66894 | 逝於海中的生命 | 法爾克布瑞達@西拉諾西亞 | 50 | 1:talk[黑渦團二等甲兵]; 2:kill[海蛇掠奪者 x3]; 3:talk[士兵的遺體+1]; R:report[法爾克布瑞達] | event-enemies* | N | closed capability: event-enemies; scene map contradicts speaker keys: seq 1 黑渦團二等甲兵 -> scene 2 speaks FALKBRYDA(法爾克布瑞達); seq 1 黑渦團二等甲兵 -> scene 3 speaks FALKBRYDA(法爾克布瑞達); seq 255 法爾克布瑞達 -> scene 16 speaks FALKBRYDA(法爾克布瑞達), a key also heading scenes of 黑渦團二等甲兵; gate: steps [3] have no scene mapping; gate: steps [1] are mapped by order alone (order-dp): measure in the client first | - |
| 161 | 2.2 | 66895 | 超越之力與不滅之人 | 法爾克布瑞達@西拉諾西亞 -> 梅爾維布@西拉諾西亞 | 50 | 1:kill[礁鱗護衛 x2,礁爪護衛 x2]; 2:kill[礁棘護衛 x2,礁鱗護衛 x2,礁爪護衛 x2,礁齒護衛 x2]; 3:kill[礁棘護衛,礁齒護衛,海蛇阻礙者]; 4:talk[雅・修朵拉]; R:report[梅爾維布] | event-enemies* | N | closed capability: event-enemies | cutscenes 2 |
| 162 | 2.2 | 66896 | 利維坦討伐戰 | 梅爾維布@西拉諾西亞 -> 愛因扎爾@拉諾西亞低地 | 50 | 1:talk[梅爾維布]; 2:talk[夕霧]; 3:talk[黑渦團一等甲兵]; R:report[愛因扎爾] | cutscene | Y | installed; previous [66895] not installed (needsTestGrant); known partial stall (msq-c.md row 162, secondary citation): zone 198/205 warp entry | cutscenes 1 |
| 163 | 2.2 | 66897 | 決戰利姆薩・羅敏薩 | 愛因扎爾@拉諾西亞低地 -> 梅爾維布@提督室 | 50 | 1:instance-entry; R:report[梅爾維布] | instance-duty* | N | closed capability: instance-duty; duty 真 利維坦殲滅戰 (CFC 72, IC 20017, t281, 討伐殲滅戰; duty file untracked working-tree file from another lane) | 真 利維坦殲滅戰 (CFC 72), cutscenes 2 |
| 164 | 2.2 | 66898 | 海都的地下組織 | 贊特海爾@利姆薩・羅敏薩下層甲板 -> 眼光敏銳的男人@利姆薩・羅敏薩下層甲板 | 50 | R:report[眼光敏銳的男人] | - | Y | installed; previous [66897] not installed (needsTestGrant) | - |
| 165 | 2.2 | 66899 | 混沌的漩渦 | 夕霧@利姆薩・羅敏薩下層甲板 -> 敏菲利亞@石之家 | 50 | R:report[敏菲利亞] | cutscene | Y | installed; known partial stall (msq-c.md row 165, secondary citation): scene 4 trigger actor is not the step target | cutscenes 2 |
| 166 | 2.3 | 66978 | 暴雨將至 | 敏菲利亞@石之家 -> 阿爾菲諾@烏爾達哈現世回廊 | 50 | 1:talk[難民訪問者]; R:report[阿爾菲諾] | cutscene | Y | installed; known partial stall (msq-c.md row 166, secondary citation): scene 6 trigger actor is not the step target | cutscenes 1 |
| 167 | 2.3 | 66979 | 追查難民暴動的原因 | 阿爾菲諾@烏爾達哈現世回廊 -> 顫抖的男人@中薩納蘭 | 50 | 1:talk[勞班]; 2:talk[斯威夫特]; 3:talk[阿馬爾博加+1]; 4:talk[塞塞瓦卡]; 5:talk[顫抖的男人]; R:report[顫抖的男人] | - | N | seq 255 ToDo 「對顫抖的男人做「安撫」的情感動作」 is an emote objective (client-sheet ToDo text); no emote id in the data, emote is not a served capability; scene map contradicts speaker keys: seq 1 勞班 -> scene 3 speaks SWIFT(?), a key also heading scenes of 斯威夫特; seq 2 斯威夫特 -> scene 4 speaks AMALBERGA(?), a key also heading scenes of 阿馬爾博加; seq 3 阿馬爾博加 -> scene 5 speaks AMALBERGA(?), a key also heading scenes of 斯威夫特; gate: steps [1, 2, 3] are mapped by order alone (order-dp): measure in the client first | - |
| 168 | 2.3 | 69419 | 手握武器的人們 | 顫抖的男人@中薩納蘭 | 50 | 1:kill[武裝難民 x5,發動攻勢的劍術士,維持守勢的劍術士]; 2:talk[難民風貌的男人]; R:report[顫抖的男人] | event-enemies* | N | closed capability: event-enemies; gate: steps [2] are mapped by order alone (order-dp): measure in the client first; gate: kill: event enemies + talk target (K2): kill requirement OPEN | - |
| 169 | 2.3 | 69420 | 黑手的下場 | 顫抖的男人@中薩納蘭 -> 斯威夫特@烏爾達哈現世回廊 | 50 | 1:talk[艾勒]; 2:talk[可疑的商人]; 3:talk[鐵燈團衛兵]; R:report[斯威夫特] | cutscene | Y | installed; previous [69419] not installed (needsTestGrant) | cutscenes 1 |
| 170 | 2.3 | 66982 | 前線計畫 | 斯威夫特@烏爾達哈現世回廊 -> 巴薩羅繆@烏爾達哈來生回廊 | 50 | R:report[巴薩羅繆] | cutscene | Y | installed; no static blocker (never played) | cutscenes 3 |
| 171 | 2.3 | 66983 | 無盡的紛爭 | 阿爾菲諾@烏爾達哈來生回廊 -> 敏菲利亞@石之家 | 50 | R:report[敏菲利亞] | - | Y | installed; no static blocker (never played) | - |
| 172 | 2.3 | 66984 | 雷神拉姆 | 敏菲利亞@石之家 -> 雙蛇黨中牙士@黑衣森林東部林區 | 50 | 1:talk[沃爾賽勒]; 2:talk[嘉恩・艾・神納]; R:report[雙蛇黨中牙士] | cutscene | Y | installed; known partial stall (msq-c.md row 172, secondary citation): zone 198/205 warp entry | cutscenes 1 |
| 173 | 2.3 | 69421 | 制裁之雷 | 雙蛇黨中牙士@黑衣森林東部林區 | 50 | 1:talk[馬奇希奧]; 2:talk[馬奇希奧]; 3:talk[帕帕力莫]; 4:enter-area; 5:instance-entry; 6:instance-entry; R:report[雙蛇黨中牙士] | eobj-interact*,instance-duty* | N | closed capability: eobj-interact, instance-duty; duty 真 拉姆殲滅戰 (CFC 77, IC 20022, t374, 討伐殲滅戰; duty file untracked working-tree file from another lane) | 真 拉姆殲滅戰 (CFC 77), cutscenes 2 |
| 174 | 2.3 | 66989 | 神靈歸位、靈魂輪迴 | 雙蛇黨中牙士@黑衣森林東部林區 -> 敏菲利亞@石之家 | 50 | 1:talk[嘉恩・艾・神納]; 2:talk[帕帕力莫]; R:report[敏菲利亞] | cutscene,scene-zone-move | Y | installed; previous [69421] not installed (needsTestGrant); known partial stall (msq-c.md row 174, secondary citation): scene 14 fade-out/zone-move stall | cutscenes 3 |
| 175 | 2.3 | 66992 | 絕不倒下 | 敏菲利亞@石之家 -> 阿爾菲諾@石之家 | 50 | 1:talk[陽山]; 2:talk[赫利・博爾達]; R:report[阿爾菲諾] | quest-battle* | N | closed capability: quest-battle; quest battle QB89 (territory [379]; file tracked in HEAD); gate: steps [2] have no scene mapping; gate: steps [1] are mapped by order alone (order-dp): measure in the client first | QB89 |
| 176 | 2.3 | 66993 | 先鋒組織 | 阿爾菲諾@石之家 | 50 | 1:talk[阿爾菲諾]; 2:talk[里奧爾+4]; 3:talk[阿爾菲諾]; 4:talk[阿爾菲諾]; 5:talk[勞倫修斯+3]; 6:talk[阿爾菲諾]; 7:talk[阿爾菲諾]; 8:talk[威爾雷德+4]; 9:talk[阿爾菲諾]; R:report[阿爾菲諾] | - | N | REGISTERED by this lane: seq 2/5/8 remapped by speaker key (generated map contradicted it); needs questgrant 66992; scene 36 (cutscene 538) unassigned OPEN | cutscenes 1 |
| 177 | 2.3 | 66994 | 喧囂的街角 | 敏菲利亞@石之家 -> 奧爾什方@庫爾札斯中央高地 | 50 | 1:talk[斯拉佛伯恩]; R:report[奧爾什方] | - | Y | installed; previous [66993] not installed (needsTestGrant) | - |
| 178 | 2.3 | 66995 | 風霜驟臨 | 奧爾什方@庫爾札斯中央高地 -> 斯拉佛伯恩@摩杜納 | 50 | 1:talk[德里耶蒙]; 2:talk[遇襲的商人]; 3:kill[老練的異端者 x2]; 4:talk[狄蘭達爾家的騎兵]; 5:talk[狄蘭達爾家的騎兵]; 6:talk[德里耶蒙]; 7:talk[奧爾什方]; R:report[斯拉佛伯恩] | cutscene,event-enemies* | N | closed capability: event-enemies; scene map contradicts speaker keys: seq 4 狄蘭達爾家的騎兵 -> scene 18 speaks CAVALRYMAN01459(?), a key also heading scenes of 朗斯費爾; gate: steps [5] have no scene mapping; gate: steps [4] are mapped by order alone (order-dp): measure in the client first | cutscenes 3 |
| 179 | 2.3 | 66996 | 艾奧傑亞的守護者 | 斯拉佛伯恩@摩杜納 -> 敏菲利亞@石之家 | 50 | 1:talk[塔塔露]; 2:deliver-item[里奧爾+7]; 3:talk[阿爾菲諾]; R:report[敏菲利亞] | hand-over | N | seq 2 deliver-item ToDo qty 8 to 8 NPCs: HEAD ClientQuests.cs:545 advances a deliver-item step on the first trade; gate: steps [2] are mapped by order alone (order-dp): measure in the client first; hand-over needs OF_QUEST_ALLOW_HANDOVER=1 (answer carrier M2 OPEN) | cutscenes 4 |
