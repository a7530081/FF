# E27 lane gap-unlock-2: unlock-system quests of the 2.0 list (slice 2 of 2)

Engineering data only. Nothing was played; no server, game, listener or port was touched; only `work/e27/lanes/gap-unlock-2/` was written in the main tree.
HEAD at the last check: e8c0de7e (2026-12-12 integration-readiness pass: patch re-checked, applied in scratch, checker 0 errors / 0 warnings; see FINAL/READY.md). Dependencies of `build_gap_unlock_2.py` / `check_gap_unlock_2.py`: the read-only TC install sheets at `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (hard-coded constant `EXD`) and the untracked local schemas `state/test-work/story-schemas/{04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest,ContentFinderCondition,InstanceContent}.yml` (same convention as tools/story/build_msq.py); without them the scripts cannot run, the JSON data stays valid. Deliverables here: `gap-unlock-2.patch` (8 NEW files under `data/original-client/quests/e27-gap-unlock-2/`; `git apply --check` from the repo root: exit 0), `register.json` (copy of the one inside the patch), `check-output.txt` (last checker run: 0 errors, 0 warnings).

## Selection (INFERRED rule: quest-status.json has no group field)
`work/codex/arr-base/quest-status.json`: entries whose `reason` contains "not an MSQ or class/job quest" = 40 quests; sorted by id, index % 2 == 1 = 20 quests (the checker re-derives this). Groups seen: `unlock:dungeon-unlock` (16) and `unlock:mounts` (4). None of the group is retainers / dyes / materia / glamour / aesthetician / housing: the 2.0 list only has dungeon-unlock and chocobo-mount unlock quests.
gap-unlock-1 (even slice) was read: no shared quest id with this lane.

## What the patch contains
| File | Purpose |
|---|---|
| `66406.json`, `66515.json`, `66925.json`, `66947.json` | `definitions-e25d.json` record (playable.json shape, steps unchanged) + `e27gu2` block: `pendingEffects` (the duty unlock), `scriptEffects` (ScreenImage / LogMessage / SystemTalk of the decoded script, with their conditions), `previousStatus`. `capabilities` = tokens derived from step types (empty: accept / talk / report only). `enabled:false` |
| `unlock-facts.json` | one fact row per selected quest (Quest-sheet values, classification, unlocked / entered CFC resolved through InstanceContent -> ContentFinderCondition, script markers, retired successors) |
| `register.json` | `register: []`; `candidates`, `held`, `retired`, `covered`, `systemSpec`, `merge` |
| `build_gap_unlock_2.py` / `check_gap_unlock_2.py` | regenerate all of the above from sheets + repo data (writes only to `--out`) / validator |

Nothing reads the folder; no shared list was edited.

## Per-quest result
Evidence labels: MEASURED = sheet row / decoded-script line (file:line not applicable, rows given); INFERRED; OPEN.

| Quest | Lv | Class | Result | Evidence / open |
|---|---|---|---|---|
| 66406 古神殿的陰影 | 47 | instance-unlock, CANDIDATE | definition written; unlocks CFC 10 神靈聖域放浪神古神殿 (pending effect) and, if not yet unlocked, the Content Finder | MEASURED: Quest.InstanceContentUnlock 10 -> InstanceContent 10 -> CFC 10; issuer 阿琳 1006340 (Level 4334487, terr 140), receiver 阿巴濟・恰巴濟 1006356 (Level 4260169, terr 139); script scene 2 (reward): ScreenImage 91 if `IsContentFinderUnlocked()==false`, ScreenImage 88, LogMessage 3702 = 任務搜尋器的「通常任務」中增加了新的任務。, two SystemTalk texts. Rewards optionalItems (4 rings + 亞拉戈金幣 x2) already have a precedent (62 of 187 playable quests carry optionalItems). OPEN: no consumer for the unlock; scene map is `structure` confidence |
| 66515 調查澤梅爾要塞 | 41 | instance-unlock, CANDIDATE | definition written; unlocks CFC 13 山中戰線澤梅爾要塞 (+ Content Finder) | MEASURED: InstanceContentUnlock 13 = script INSTANCEDUNGEON0 13; 卡里洛 1006382 (155) -> 奧菲麗 1006516 (155); scene 2: ScreenImage 91 (only if the Content Finder is still locked), ScreenImage 83, LogMessage 3702 under `IsInstanceContentUnlocked(INSTANCEDUNGEON0)==false`. The generator token `instance-duty` comes from `instances[]` (the unlocked duty), not from a step: tokens here are derived from steps (none); both values are kept in `e27gu2` |
| 66925 腐朽魔都 | 50 | instance-unlock, CANDIDATE (closed by prerequisite) | definition written; unlocks CFC 22 腐壞遺跡無限城市街古跡 | MEASURED: InstanceContentUnlock 22; 艾・斯密・雅恩 1000692 (133) -> 拉雅・奧・神納 1006751 (153) -> 阿爾菲努 1008543 (153); scene 3 ScreenImage 186 (UNLOCK_IMAGE_DUNGEON) + LogMessage 3702, unconditional. previous 70058 is in definitions but not in playable.json. OPEN: report step has two interactions (scene 3 completes, scene 4 does not), `join` confidence |
| 66947 再次陷入困境的盟友 | 50 | instance-unlock, CANDIDATE (closed by prerequisite) | definition written; unlocks CFC 20 紛爭要地布雷福洛克斯野營地 | MEASURED: InstanceContentUnlock 20; 布魯茲恩古 1006975 (156) -> 維斯凱特 1006266 (137) -> 布雷福洛克斯 1006268 (137); scene 3 ScreenImage 181 + LogMessage 3702. Same prerequisite / scene-4 OPEN as 66925 |
| 66751 食人莊園 | 50 | instance-unlock | covered: gap-data-2 (receiver EObj 莊園大門 2003023, Level 4515177) | unlocks CFC 19 惡靈府邸靜語莊園; needs `eobj-interact`; not duplicated here |
| 65632 聖堂中的陷阱 | 50 | instance-entry, HELD | no definition; spec in register `held` | needs `instance-duty` (CFC 26 甦醒遺跡喀恩埋沒聖堂), prerequisite 70058. Scene 5 (talk 比比姆, seq 2) plays ScreenImage 252 + LogMessage 3702 unconditionally: INFERRED to be where CFC 26 becomes listed (no InstanceContentUnlock, CFC.UnlockQuest 0). OPEN conflict: Quest.InstanceContent[0] = 9 (古代遺跡喀恩埋沒聖堂) vs script / journal = 26; seq 3 and 4 are both instance-entry |
| 65967 血染古神殿 | 50 | instance-entry, HELD | spec only | CFC 30 武裝聖域放浪神古神殿; scene 5 (seq 2 talk 阿巴濟・恰巴濟) ScreenImage 265 + LogMessage via a define without value (row OPEN); Quest.InstanceContent[0] = 10 vs script 30 |
| 67061 夙願得償 | 50 | instance-entry, HELD | spec only | CFC 25 激戰城塞石衛塔; scene 4 (seq 2 talk 納特朗) ScreenImage 224 + LogMessage 3702 |
| 66665 來自北方的協助請求（雙蛇黨） | 44 | instance-entry, GC, HELD | spec only | CFC 13; GC 2 rank gate and seal reward: open-grand-company lane (no GC state); Quest.CurrencyRewardCount 1265 MEASURED, currency item INFERRED = seal |
| 66667 黃金谷掃蕩作戰（黑渦團） | 47 | instance-entry, GC, HELD | spec only | CFC 5 毒霧洞窟黃金谷; GC 1; CurrencyRewardCount 1366 |
| 66669 黃金谷掃蕩作戰（不滅隊） | 47 | instance-entry, GC, HELD | spec only | CFC 5; GC 3; CurrencyRewardCount 1366 |
| 65894 挑戰未知的工匠 | 50 | relic chain (黃道武器), HELD | spec only | 4 duties CFC 5 / 19 / 22 / 28, event items 黃輝石 / 虛無魔布 / 無限城紙片 / 蒼茫玉 (EventItem 2001532-5), trade items 亞拉戈樹脂, 高質的研缽, 高質的缽杵, 大炎獸核心, 靈峰泉水 (names verbatim); needs `instance-duty` + `hand-over-multi`, prerequisite chain 65892.. not playable |
| 65896 慈母手中物 | 50 | relic chain, HELD | spec only | duties 14 / 17 / 24 / 25 (names in unlock-facts.json), event items 2001540-3; prerequisites 65892 and 66676 |
| 66211 挑戰沙斯塔夏之人 | 15 | RETIRED variant | no definition | MEASURED: IssuerStart 1034221 (ENpcResident name empty), IssuerLocation 0, ToDo text says abandon and re-accept at 巴德龍. Successor 65781 (same name; QuestLock 65781 on this row) |
| 66672 南方堡死戰 | 50 | RETIRED variant | no definition | same retired pattern; same-name row 69409 (INFERRED successor, same previous-chain position) |
| 66718 埋沒聖堂的尋石之旅 | 50 | RETIRED variant | no definition | same pattern; NO same-name row and no QuestLock link; sibling retired quests in the chain (66716 / 66720 / 66721) have same-name rows 69412 / 67097 / 67098 but 66718 has none: successor OPEN (this quest's duty is CFC 9 古代遺跡喀恩埋沒聖堂) |
| 66572 賢者行軍行動 | 49 | RETIRED variant | covered: gap-data-1 (superseded by 70057) | same pattern |
| 66236 / 66238 我的專屬陸行鳥 | 20 | mount-unlock | covered: open-chocobo (register blockedQuests), gap-order-1 (66236 definition), gap-order-3 | not duplicated |
| 67096 培育陸行鳥的秘訣 | 30 | mount-unlock | covered: open-chocobo | not duplicated |

Count: resolved 20 of 20 classified; 4 definitions authored (none can be registered yet), 8 held with spec, 3 retired (+66572 via gap-data-1), 5 covered by other lanes. Closed-for-play: all 20 (see systemSpec / prerequisites).

## System side spec (register `systemSpec`)
- S1 Side-quest duty unlock has no consumer: `ClientDuties.cs:34` reads only `duty.unlock.msqQuest.id` and `DutyHost.Unlocked` (DutyHost.cs:66-69) tests one quest id in `QuestsSeen`. Needed: an any-of unlock list per duty filled from Quest.InstanceContentUnlock (66406 -> 10, 66515 -> 13, 66751 -> 19, 66947 -> 20, 66925 -> 22).
- S2 `data/original-client/duties` has no cfc-5/9/10/13/14/19/20/22/25/26/28/30.
- S3 66406 and 66515 also unlock the Content Finder itself; where the client stores it is OPEN (docs/original-client-play.md 4264). No unlock packet is named here on purpose.
- S4 The ScreenImage / LogMessage 3702 / SystemTalk lines are played by the quest scene; whether any server packet is needed is OPEN.
- S5 Never offer the retired variants (issuer ENpc 1034221 has no name or placement).
- S6 Duty-entry quests need quest-driven duty entry and clear credit plus prerequisite 70058.

## Shortest live measurements (per open item)
1. 66406 (no prerequisite): accept 阿琳 (territory 140), report to 阿巴濟・恰巴濟 (139); watch reward scene 2: ScreenImage 91 / 88, LogMessage 3702, the two SystemTalk lines; afterwards open the Content Finder and check whether CFC 10 is listed. Records the unlock bit / packet (OPEN).
2. 66515: same at 卡里洛 -> 奧菲麗 (155) with CFC 13.
3. 66925 / 66947 need 70058 done (or a test grant): at the report step note which scene the client plays (3 vs 4) and the unlock result.
4. 65632 / 65967 / 67061: at the seq-2 talk (比比姆 / 阿巴濟・恰巴濟 / 納特朗) watch ScreenImage 252 / 265 / 224 and LogMessage, then look for CFC 26 / 30 / 25 in the Content Finder.

## Exactly what was run
- `build_gap_unlock_2.py --repo-root <repo> --out <stage>` (sheets read-only through tools/story/_msq_schema.py); patch made in a scratch git repo outside the project; `git apply --check` from the repo root: exit 0 (twice, also on the lane copy).
- `check_gap_unlock_2.py --repo-root <repo>`: 0 errors, 0 warnings (selection re-derivation, byte-identical regeneration, Quest / ENpcResident / Level / InstanceContent / CFC / LogMessage / Item / EventItem rows, classification rules, LoadCore keys, token derivation, register partition, coverage claims grep).
- Mutation test in a scratch copy: 9 mutations (level, NPC name, CFC name, enabled flag, dropped held quest, fact name, closed token, retired flag, LogMessage text) were each reported, each one also by at least one non-regeneration check.
- Not run: work/e14/run-suites.sh, game, servers, .NET build or tests, tools/job_audit/check_enemy_names.py (no monsters involved), any web research (everything came from local sheets and decoded scripts).

## Not resolved here
Everything about client behaviour (where the unlock is stored, the unlock packet, the scene-4 interaction of 66925 / 66947, which duty credits 65632 / 65967), the successor of 66718, the LogMessage row of 65967, GC state and seals.
