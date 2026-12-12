# E27 lane gap-unlock-1: out-of-scope unlock quests (slice 1 of 2)

Engineering data only. Nothing was played, no server or game was started, nothing in the main tree was touched (only `work/e27/lanes/gap-unlock-1/`). HEAD at the last check: 5525a4fe (it moved several times during the lane; the patch only adds new files).
Deliverable: `gap-unlock-1.patch` (23 NEW files under `data/original-client/quests/e27-gap-unlock-1/`: 20 quest definitions, `register.json`, `build_gap_unlock_1.py`, `check_gap_unlock_1.py`; `git apply --check` from the repo root: exit 0), `register.json` (copy of the one in the patch), `check-output.txt` (last checker run: 0 errors).

## Selection

`work/codex/arr-base/quest-status.json` has 521 entries. Group "out-of-scope unlock quests" = reason contains "not an MSQ or class/job quest" (its generator groups are `unlock:dungeon-unlock` or `unlock:mounts`): 40 quests, sorted by id, index mod 2 == 0 gives 20 quests (INFERRED grouping rule: the file has no explicit group field). The unlock kinds in this slice are dungeon unlocks (18) and mount/chocobo (1: 66237); 66236 and 66238 (odd index) and the retainer / dye / materia / glamour / levequest / housing systems named in the lane brief have **no quest in this slice**: the group in the data holds only dungeon unlocks, chocobo companion quests and `REWARD_MOUNT_OPEN` / `UNLOCK_FARMING_CHOCOBO`, grand-company rank quests.
Covered elsewhere: none of the 20 has a definition in another lane (checked: no `<id>.json` file, no register entry, and no `diff --git .../<id>.json` header in any `work/e27/lanes/*/*.patch` other than this lane's). Research-only overlaps: `open-chocobo` (66236-38 chain, its STATUS lists 66237) and `open-grand-company` (66664-69, STATUS item 7: GC gate not evaluated) own the systems; this lane only records the quests' data and pending effects.

## What the patch contains

| File | Purpose |
|---|---|
| `<id>.json` x20 | `definitions-e25d.json` record (playable.json shape) with `capabilities` = tokens the STEPS need, `gates` = the generator gates minus the scope gate "not an MSQ or class/job quest" (kept in `e27gu1.originalGates`), plus an `e27gu1` block: `status` (CANDIDATE or CLOSED), capability evidence, EObj / NPC placements, QuestParams, define bindings and `unlock` = effects + `unlockParams` |
| `register.json` | `register[]` (5 candidates, short form), `candidates[]` and `held[]` (full records: tokens, closed tokens, open items with MEASURED/INFERRED/OPEN labels, `pendingEffects`, shortest live measurement) |
| `build_gap_unlock_1.py` | rebuilds all of the above from repo data (writes only to `--out`; output is deterministic, two runs identical) |
| `check_gap_unlock_1.py` | validator against the local TC sheets |

Two rule changes against gap-cap-1 (decisions, not measurements): (0) `Quest.InstanceContent[0..2]` is read as a REQUIRED CLEARED DUTY, not an unlock (see 65966, 66671, 66946): it becomes `e27gu1.unlock.dutyClearRequirements` plus the blocking open item `duty-clear-gate`. (1) the generator's `instance-duty` capability is added from `instances[]` alone for unlock quests (66300, 66550, 66671, 66946 carry it although their steps are accept + report); here `instance-duty` is a token only when the quest has an `instance-entry` step (entering a duty is what needs the duty machinery, unlocking one is a quest-completion effect). (2) the scope gate is the group definition, not a gap, so it is dropped from `gates`; every other generator gate becomes an open item.

## Exactly what was run

- `python -I -B -X utf8 build_gap_unlock_1.py --repo-root D:/Download/remake --out <scratch>` (twice: identical output); patch made in a scratch git repo outside the project; `git apply --check` from the repo root: exit 0.
- `python -I -B -X utf8 check_gap_unlock_1.py --repo-root D:/Download/remake --defs <patch tree>`: **0 errors, 20 quests** (reads the sheets through `tools/story/_msq_schema.py`). It checks per quest: Quest sheet (Name, Id, level, previous/join, IssuerStart/IssuerLocation, TargetEnd, rewards incl. Item names, ClassJobCategory), ENpcResident names verbatim, Level rows of every NPC, listeners, ToDo/journal text rows, scene ids against the decoded scripts and the scene map, EObjName and EObj Level rows, EventItem names, ContentFinderCondition names; **new here**: `Quest.InstanceContentUnlock` -> InstanceContent -> CFC id / name / territory equals the recorded sheet-based effect, every recorded duty effect CFC name verbatim, GrandCompany name / rank, `SystemReward[0..1]` -> QuestRewardOther row (name, icon), the unlock-related QuestParams instructions equal the sheet's, every non-sheet duty effect traces to an `INSTANCEDUNGEON#` arg (InstanceContent id -> CFC) and a derived `duty-unlock` needs `UNLOCK_ADD_NEW_CONTENT_TO_CF`, `Quest.InstanceContent[]` equals the recorded clear requirements and the `duty-clear-gate` item, duty-file presence is only a note when it changes, scope gate absent, candidate status consistent (a registered quest has no closed token and no blocking open item, and carries pendingEffects).
- Negative test (mutated copies in a scratch dir): 12 mutations (effect CFC name, effect CFC id, scope gate re-added, effects removed, blocked quest registered, QuestRewardOther id, grand company id, NPC name, unlockParams, capabilities, duty effect not traceable to a param, clear requirement dropped) are each reported. This found and fixed two checker holes (an IndexError when the effect list is emptied; the EObj Level-row lookup was keyed by id so a repeated EObj lost its row).
- Not run: `work/e14/run-suites.sh`, game, servers, `tools/job_audit/check_enemy_names.py`, any front/rules test suite. No quest of this slice has kills or event enemies (0 ENEMY rows), so no BNpcName binding was needed.

## Per-quest result

Candidate = no closed capability token and no blocking open item (the quest could be played with served capabilities: cutscene / guild-join / hand-over / scene-zone-move). The unlock effect is PENDING for every quest: nothing in `src/` or the front applies it. `prev` = Quest sheet PreviousQuest (MEASURED); "not listed" = not in playable.json, so the quest is reachable only by a test grant (INFERRED consequence).

| Quest | Lv | Result | Unlock effect (pending) | Open / closed by |
|---|---|---|---|---|
| 66233 日影地修練所的邀請 | 19 | CANDIDATE | duty-unlock CFC 7 魔獸領域日影地修練所 (Quest.InstanceContentUnlock 7, MEASURED) | prev 66110 not listed |
| 66300 埋在聖堂中的疑惑 | 32 | CANDIDATE, no prev | duty-unlock CFC 9 古代遺跡喀恩埋沒聖堂 (MEASURED) | none |
| 66550 黃金之谷 | 44 | CANDIDATE, no prev | duty-unlock CFC 5 毒霧洞窟黃金谷 (MEASURED) | none |
| 66744 魅惑航路的歌聲 | 50 | CANDIDATE | duty-unlock CFC 17 領航明燈天狼星燈塔 (MEASURED) | prev 70058 not listed |
| 66752 逝於銅鈴銅山 | 50 | CANDIDATE | duty-unlock CFC 18 騷亂坑道銅鈴銅山 (MEASURED) | prev 70058 not listed |
| 66671 古堡惡靈 | 50 | closed: duty-clear-gate | duty-unlock CFC 14 邪教駐地無限城古堡 (Quest.InstanceContentUnlock, MEASURED) | requires CFC 5 毒霧洞窟黃金谷 cleared (`Quest.InstanceContent[0]` = 5, join 1; MEASURED column, meaning INFERRED); prev 70058 not listed |
| 66946 挑戰日影地修練所 | 50 | closed: duty-clear-gate | duty-unlock CFC 21 劍鬥領域日影地修練所 (MEASURED) | requires CFC 7 魔獸領域日影地修練所 cleared (`InstanceContent[0]` = 7); prev 70058 not listed |
| 65630 禍起沙斯塔夏 | 50 | closed: instance-duty | CFC 28 (INFERRED; sheet column empty) | seq 3 instance-entry |
| 65966 古堡凶影 | 50 | closed: instance-duty, duty-clear-gate | CFC 29 邪念妖地無限城古堡 entered (INSTANCEDUNGEON0; the sheet does not say unlocked) | requires CFC 14 邪教駐地無限城古堡 cleared (`InstanceContent[0]` = 14); seq 3 instance-entry |
| 65893 滴水之恩 | 50 | closed: instance-duty | CFC 13 / 20 / 21 / 27 entered (relic quest, 4 duties, 2 hand-in rounds) | seq 2, 4 instance-entry; trades |
| 65895 激情與夢想 | 50 | closed: instance-duty | CFC 10 / 18 / 23 / 26 entered (relic quest, 4 duties) | seq 1, 3, 5, 7 instance-entry |
| 66677 神秘地圖 | 50 | closed: instance-duty | CFC 22 entered (the quest asks for a random-duty clear item) | seq 1 instance-entry |
| 66060 超越幻想，究極武器 | 50 | closed: eobj-interact, instance-duty | CFC 16 (INFERRED); duty file cfc-16.json exists (untracked in the working tree at the time), its unlock.msqQuest is 70058 | issuer 1034221 and receiver 敏菲利亞 1006692 have no placement; 2 order-dp interactions; a second Quest row of the same name, 70058 (超越幻想，究極武器, MSQ), is the previous quest of most others in this slice and the duty file's unlock quest (MEASURED: names equal in the sheet; whether 66060 is a re-issue or a variant is OPEN) |
| 66457 獻給親愛的戰友 | 35 | closed: eobj-interact | duty-unlock CFC 12 流沙迷宮樵鳴洞 (MEASURED) | EObj 2001019 指定地點 (Level row 4298981); 3 order-dp interactions |
| 67060 靈殿昏暗的深處 | 50 | closed: eobj-interact, instance-duty | CFC 24 (INFERRED) + system-flag UNLOCK_DUNGEON_TAM_TARA_HARD 221 (meaning from the name only) | EObj 2004329 莉亞維娜之墓; 4 order-dp |
| 67062 霧過天晴破艦島 | 50 | closed: eobj-interact, instance-duty | CFC 23 (INFERRED) | EObj interaction; 2 order-dp; trade 霧鬚王的金箱 |
| 66664 來自北方的協助請求（黑渦團） | 44 | closed: instance-duty, gc gate | CFC 13 (INFERRED); GC 黑渦團 rank 7 | GC gate not evaluated |
| 66666 來自北方的協助請求（不滅隊） | 44 | closed: instance-duty, gc gate | CFC 13 (INFERRED); GC 不滅隊 rank 7 | same |
| 66668 黃金谷掃蕩作戰（雙蛇黨） | 47 | closed: instance-duty, gc gate | CFC 5 (INFERRED); GC 雙蛇黨 rank 8 | same; prev 66665 not listed |
| 66237 我的專屬陸行鳥（黑渦團） | 20 | closed: gc gate, order-dp, trade item | QuestRewardOther 17 (name unreadable "？？？？", icon 60044) + item 陸行鳥笛; GC 黑渦團 | hand-in trade has no eventItemId (as open-chocobo item (c)); 3 order-dp (scenes 3/4/5) |

Resolved with no open item beyond the unlock effect being pending and the previous quest being unlisted: the 5 candidates (66233, 66300, 66550, 66744, 66752). They are NOT added to any shared list; `register.json` `register[]` names them for the integrator.

Evidence labels: MEASURED = sheet row / project data read by the checker (Quest incl. InstanceContent / InstanceContentUnlock, Level, ENpcResident, EObjName, ContentFinderCondition, InstanceContent, GrandCompany, QuestRewardOther, QuestParams instruction names, client-layout files, decoded script defines). INFERRED = duty unlock derived from `INSTANCEDUNGEON#` + `UNLOCK_ADD_NEW_CONTENT_TO_CF` (the instruction name; same idea as `tools/story/build_msq.py:557`, but restricted here to duties the quest's own params name), the meaning of `Quest.InstanceContent[]` as a cleared-duty requirement, reachability by test grant, the chocobo companion meaning. OPEN = anything about client behaviour, the meaning of the `UNLOCK_IMAGE_DUNGEON` / `HOW_TO_nnn` / `SCREENIMAGEn` / `UNLOCK_ADD_NEW_CONTENT_TO_CF` args (all recorded in `e27gu1.unlock.unlockParams`; which sheet they index is not found in the local sheets), where the client stores "duty unlocked".

## What the system side needs (specification only)

1. Duty unlock (all `duty-unlock` effects). Rules: when the quest completes, record the duty as unlocked. Today `DutyHost.Unlocked()` (src/Reimagined.OriginalFront/DutyHost.cs:66-69) reads `DutyDef.UnlockQuest` of a `data/original-client/duties/cfc-<n>.json` file plus `w.QuestsSeen`; of this slice's duties only CFC 16 and 27 have a file (`dutyData` in the register), so the rest need the duty lane's data and a per-duty unlock quest taken from `Quest.InstanceContentUnlock` (not `ContentFinderCondition.UnlockQuest`, which the project found unusable, docs/main-scenario.md:136). The packet docs (docs/original-client-*-packets.md) contain NO duty-unlock packet; ACS 131 is reference-only. Client: the Duty Finder only lists a duty if the client holds an unlock bit whose storage is UNKNOWN (work/original-client-run/duty_flow.py:163-165); ACS 131 UnlockInstanceContent {InstanceContent row, 1} is a REFERENCE-only candidate (work/original-client-run/duty_director.py:34, work/e26/specs/duty-packets.md:76). Presentation: the quest script's `UNLOCK_IMAGE_DUNGEON n` / `HOW_TO_000 134` / `SCREENIMAGE1` are not served by any packet today (OPEN).
2. Instance entry (closed quests with `instance-entry` steps): the quest-driven duty entry is a duty-lane item (`DutyHost` credits instance-entry by CFC id from `instances[]`, ClientQuests.cs:56/244); needs the token `instance-duty` served on both sides.
3. Grand company gate (66664-69, 66237): evaluate `Quest.GrandCompany` / `GrandCompanyRank` before offering; owned by open-grand-company (GC membership state, rank). This slice only records the sheet values.
4. 66237 chocobo: the packet is known: mount unlock = ACS 903 {Mount.Order, unlocked, Mount row} and the PlayerSetup bitmask indexed by Mount.Order (docs/original-client-travel-packets.md:41 and :113, MEASURED) and the `travel unlock-mount` test aid exists (open-chocobo STATUS); QuestRewardOther 17 itself has no known packet (OPEN). The quest route needs the voucher hand-in with a real event item and the naming dialog.
5. Duty clear requirement (65966, 66671, 66946): see `duty-clear` in the effect spec: `ClientQuests` must read the cleared-duty set before offering; the clear is a duty-lane result.
6. 67060: `UNLOCK_DUNGEON_TAM_TARA_HARD 221` is a system flag of unknown storage (name suggests the hard-mode duty CFC 24 慘劇靈殿塔姆・塔拉墓園, INFERRED).

## Shortest live measurement

- Candidates (66300 / 66550 first: no previous quest): grant the character level, accept at the issuer (奈德里克・艾恩哈特 1005021, territory 140, Level row 4265812), then report at the receiver; at the report scene record every packet the client sends and receives and whether the client plays an unlock image / how-to page / new-content notice (the `UNLOCK_*` instruction args are in `e27gu1.unlock.unlockParams`), and whether the report completes without further server data. That settles whether the unlock presentation is script-local or needs a server packet.
- 66457: use EObj 指定地點 (Level row 4298981, territory 141) at seq 1; record EventStart and which scene answers (order-dp).
- 66237: at seq 1 hand 陸行鳥券 to 弗雷蓋姆 1001027 and record the NpcTrade scene return values and which item the client expects (event item id is missing in the data).
- Instance-entry quests: at the instance-entry step record how the client enters the duty and what it sends on clear (duty lane measurements).

## Integrator notes

- Registering a candidate lets the player finish the quest but nothing unlocks the duty (pending). Decide whether to list candidates before the duty-unlock system exists; 66233 needs its previous quest 66110 granted; 66744 / 66752 need 70058 (test grant, listed under `needsTestGrant`); 66300 / 66550 have no previous quest.
- Drop the `e27gu1` key on merge if the loader rejects unknown keys (the front reads `capabilities`, `sceneMapFile`, `nativeId`; the host reads `gates` only through the generator, not at runtime as far as `ClientQuests.cs` shows: INFERRED).
- Rerun `check_gap_unlock_1.py` (with `--merged` after the merge).
