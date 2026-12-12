# E28 scout: what still keeps 2.0 quests closed (read-only, 2026-12-12)

Scope: the 521 quests of work/e27/lanes/arr-quest-status-v2.json (main 298, class 100, job 83, other 40), checked against the code at HEAD 2dfbadf0 plus the working tree (src/, work/original-client-run/), work/e28/live3.md, work/e27/lanes/INTEGRATION-MANIFEST.md and each lane's FINAL/READY.md and REVIEW.md. Nothing was built, run or played. The machine-readable copy is work/e28/capabilities.json.
Marks: MEASURED-live means live3 logs. MEASURED-static means code or data read now. INFERRED and OPEN as usual. Evidence classes: `live` (local trace), `packet-doc` (docs/original-client-*-packets.md, work/e26/specs, work/e26/ref), `reference` (D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10 via work/codex/reference/index.md; clue only), `none`.

## 0. Counting rule and two traps

- `blocks` is the number of the 521 quests whose normal completion needs the capability. Counts overlap. `sole` is the number for which it is the only closed capability in v2. `affects` is used where the defect degrades play without preventing completion. For the live3 cross-cutting defects without a v2 token, the count is an estimate from data/original-client/quests/definitions-e25d.json step data, labelled as such.
- v2 predates live3 and the E27 landings. eobj-interact, event-enemies, emote and hand-over-multi are **partial**, not missing. The code exists (station_flow.py, trade_multi.py, QuestHost.OnEmote, rules K1), and live3 measured it live. It is waived only for the allow-list of data/original-client/quests/station-trial.json and trial installs (OF_QUEST_TRIAL). Both capability lists are still `{cutscene, guild-join, hand-over, scene-zone-move}` (event_flow.py:376 SUPPORTED_CAPABILITIES; src/Reimagined.Runs/ClientQuests.cs:105 FrontServedCapabilities). What remains is general serving: both lists together, tools/claude/check_capabilities.py, and per-quest data from the lanes.
- A manifest "playable candidate" that needs `questgrant` is not normally playable. Seven of the 11 candidates from groups 1-3 need it (65949, 66426, 66058, 69415, 66993, 65588, 65963). Only 46 of the 521 are naturally reachable today.

## (a) Capabilities missing or partial

### a1. Cross-cutting live3 defects (first, ordered by quests blocked)

| # | Token | Blocks (sole) / affects | Front files | Rules files | Evidence |
| --- | --- | --- | --- | --- | --- |
| 1 | `quest-var-sync` (per-NPC/per-object completion flags, quest vars in UpdateQuest, marker update; re-talk "already given" line) | est. 193 quests with a multi-target step (two or more NPCs, two or more objects, emote, or counterMax>1); 32 of them have no other closed capability | event_packets.py update_quest:266, event_flow.py:950, trade_multi.py pre_route:153/note, station_flow.py, scene_flow.py | src/Reimagined.Runs/ClientQuests.cs (CounterNames:93, K1:497, distinct-key rule:404), QuestTradeMulti.cs, src/Reimagined.OriginalFront/QuestHost.cs | live: markers stay over credited guards (66207 F38347-F46450) and NPCs (69393); 69393 report at 伊達 not offered (CT3 only, F89138), cause OPEN. Vars layout: local Lua (data/story/scenes/<id>.json, nj4h96 scripts_readable). packet-doc: UpdateQuest layout in docs/original-client-event-packets.md. reference: Sapphire quest scripts (setUI8/setBitFlag8), clue only |
| 2 | `qb-entry-ct9003` (+ instance-mode serving and S1/S3/S5/S7 of the E27 review) | 99 (sole 24) | qb_front.py, station_flow.py (OF_QUEST_BATTLE), bridge_front.py ClientTrigger dispatch / _duty_client_trigger, event_flow.py scene_interaction | QuestBattleInstanceHost.cs:186-226, StationTrial.cs, Program.cs:2195-2254, src/Reimagined.Server/FieldWorld.QuestBattleInstance.cs; data/original-client/quest-battles/instance-bindings.json | live: 66079 stele scene 3 → text page, client CT 0x232b (9003) `[p1 0, p2 10, p3 35, p4 1]` and waits (F54781). MEASURED-static: p3 35 = QuestBattle id 35 of 66079 (quest-battles/index.json). p2 10 OPEN. The reply packet is OPEN (no 0x232b handler in the reference Sapphire copy, modules/quest_dispatch/source/sapphire/src). packet-doc: work/e26/specs/wp-quest-battle.md, work/e26/ref/duty.md §1 (CT 808 leave). The Yes return shape is unmeasured |
| 3 | `event-abort-cleanup` (generic: EventFinish for the client's open handler before any zone change, travel, death or QB entry; release the HOLD) | 99 hard (QB prompt lock); recovery for all 521 | bridge_front.py (_travel_test, zone change, `return ... with no open session ignored`), event_flow.py (_finish, open[]), scene_flow.py | Program.cs HOLD field (rules R773 `HOLD field until the client is ready`) | live: EventStart+EventFinish for the stuck handler released the lock (F59742-F59753); status 0x38 = interrupted by travel (F55756), 0x39 = refused (F59750) |
| 4 | `trade-single-retry` (E27 review M1, still open) | 2 installed (66003, 65938); 151 quests with a trade once trade-multi is general | trade_multi.py pre_route:153-165 (ignores row mode) | src/Reimagined.Runs/QuestTradeMulti.cs:112/133 (`already-credited` should be idempotent accept for mode single) | MEASURED-static (code read now: pre_route unchanged). live3's Esc-on-reward test was 66131, which is not in the trade table, so M1 is not cleared |
| 5 | `quest-aware-auto` (roam/auto stops or retargets when the step's kill target is credited; OF_ROAM_QUEST spec F2) | 0 hard; affects 176 kill-step quests + 127 event-enemy quests (overlevel, death loop) | bridge_front.py (`auto`, roam control) | Program.cs:1124-1213 roam-start / ENGAGE | live: kills 7-9 after 3/3 (F3399), 69389 kept fighting after seq 255 (F72736-F83165), death F83394 |
| 6 | `login-unlock-state` (aetheryte attune bits, home point, duty-finder and other main-command unlock links in PlayerSetup) | 60 instance-duty quests (finder locked) + 7 attune-step quests; teleport/return list for all | zone_c.py burst_a:300-322 (only mount orders applied) + p_player_setup:155-160 (unlock links 1,4 only); travel_flow.py playersetup_patch:58 (attune/home exists, **no caller at login**); bridge_front.py r_travel_state:1585 (ACS 507 only) | TravelHost / RunService.TravelSync (`home`, `attuned` already sent: R37 `home 9, attuned [9,125]`); DutyHost.cs Unlocked() | live: empty teleport list, blank home name in revive dialog, finder 「無法使用該指令」 with no packet. packet-doc: docs/original-client-travel-packets.md §4 (0x8c home u16, 0x3bf attune bits, MEASURED); zone_c.py 0x363 unlock-link mask (MEASURED E15). Local MainCommand row 33 「任務搜尋器」; its UnlockLink id is OPEN (reference legacy/r4/native/data/unlock_link_native_contract.json, clue) |
| 7 | `opening-cutscenes` + `scene-flag-rows` | 3 (one opening per city; directors 0x130001/0x130002 finished at once, Ul'dah 0x130003 by analogy INFERRED) + 65575 hand-in cutscene on eobj 2001659; est. 68 quests with a cutscene interaction and no scene-flags.json row (per quest, estimate; the live3 defect is per scene, e.g. 65643 scene 11) | event_flow.py opening handler:1289-1307 (OF_OPENING_ENTER scene40/scene0 only), scene_flag_table.py, station_flow eobj route for 2001659 | OpeningData.cs; data/story/opening/{limsa,gridania,uldah}.json; data/original-client/quests/scene-flags.json (84 rows) | live: F336-F341 (181), 183 `started and finished at once`; scene 11 HUD visible with flags 0. packet-doc: work/e26/specs/opening-talk-diagnosis.md, cutscene-flags-arrival.md; event_flow.py:1289 notes an R10 retail clue of scene 0 flags 0x4BAC05 (reference, clue) |
| 8 | `interact-castbar-combat-block` (EventAction cast before an object scene; refuse/hold quest interaction in combat; credited object stops replaying) | 0 hard; affects 186 eobj quests | station_flow.py cast_start (OF_QUEST_EOBJ_CAST exists, untried), eobj_probe.py | QuestHost.cs interact | live: no cast bar, item at once (66003); in-combat clicks were credited (F22760-F27049); replay of credited object (F23605). INFERRED packet AC 3 {1,row,0x4000004E} (Sapphire EventAction.cpp via docs/claude/research/05-eobj-range-enpc.md, reference) |
| 9 | `role-actions` (Bloodbath 7542, Second Wind 7541 and the other role actions by level in the rules ability table and in auto-rotation) | 0 hard; affects every class from Lv8-12 (QB and duty survivability) | (none; the request reaches the rules) | src/Reimagined.Runs/JobData.cs (RoleAction flag:316), data/jobs/curated/*.json (7542 disposition `tactical`, not implemented), Program.cs:1764-1788 abilityByAction | live: 7 x `REFUSED by the rules (no-rule-ability)` F78705-F79613 |
| 10 | `starter-gear-race` + `fresh-content-id` | 0 hard; affects every new non-Hyur-male character (equip-check quests 65985/66081/66088/66110 depend on a sane inventory) | chara_lobby.py FIRST_CONTENT_ID:24 / nextContentId:220-262 (fresh lobby restarts the counter; client reuses userdata HOTBAR.DAT) | Program.cs SelectCharacter:2618-2642 (CreateCharacter without race/gender; StarterGear.Seed(race, gender) exists in src/Reimagined.Runs/StarterGear.cs:48 but is not fed); inventory move error `Stored operation receipt is invalid` (R486) | live: Viera PGL got 2983 人族束腰衣 etc.; content ids 0x...02/0x...03 reused |
| 11 | `levelup-sync` (setlevel and any level result during a zone change send the level-up set; PlayerSpawn level from the same cache) | 0 hard (test aid; a quest-reward level-up during a zone change is INFERRED to hit the same path) | bridge_front.py ~4342 (class cache / UpdateClassInfo), level_packets.py | Program.cs setlevel TEST AID | live: Lv10 lost (F13981 3 ms after zone change), Lv21 fine (F85861) |
| 12 | `status-timer-resend` (zone-in resend uses expiry minus now; Brink of Death escalation) | 0 hard | bridge_front.py _status_entries:3489 / FinishZoning resend:703 | rules status lists `seconds` after a zone change (likely the world tick base; OPEN which side) | live: 43 → 99 s → 285 s → 393 s (F69830, F70024, F84702) |

### a2. Quest capabilities by quests unblocked (v2 tokens, re-checked against code)

| Token | Status now | Blocks (sole) | Front / rules files | Evidence |
| --- | --- | --- | --- | --- |
| `eobj-interact` (+ enter-area/investigate) | partial: works on allow-list (66003 3 objects MEASURED-live) | 186 (38) | station_flow.py, eobj_probe.py, event_flow.py:376; QuestHost.cs interact, ClientQuests.cs:105, StationTrial.cs | live carrier C1 Talk 766 `<instance><1><handler><0>` |
| `event-enemies` (K1 spawn + kill credit) | partial: 69389 MEASURED-live | 127 (44) | station_flow.py (waiver), bridge_front spawn lane; QuestHost.cs:26 EventEnemiesEnabled, ClientQuests K1, spawn groups e25d | live F64624, F71680; run tools/job_audit/check_enemy_names.py when spawn sources change |
| `quest-battle` | see a1 #2 | 99 (24) | — | — |
| `instance-duty` (quest-driven duty entry, clear → quest seq, recruited NPC party; DutyQuestResults keyed by (cfc, quest)) | partial: DutyHost exists (Sastasha line), finder locked client-side | 60 (28) | duty_finder.py, duty_flow.py, duty_wire.py, bridge_front duty hooks; DutyHost.cs, DutyQuestResults | duty.md, work/e26/specs/duty-packets.md; boss data blk-duty-bosses |
| `emote` | partial: counting MEASURED-live, report OPEN | 10 (3) | station_flow.py OF_QUEST_EMOTE; QuestHost.OnEmote | live op 994 only for the first emote; 伊達 not offered |
| `qty0-multi-talk` (shared rule, msq-b hook 1 / c5-arr-post option A) | missing | 8 (66284, 66711, 66313, 66379, 66474, 66496, 66499, 66155) | — ; ClientQuests.cs talk rule | manifest §共用規則 |
| `grand-company` | missing (open-grand-company + c5-sys-grand-company data) | 9 (3) | — ; OF_E27_GC lanes | lane data only |
| `equip-check` | missing | 4 (4): 65985, 66081, 66088, 66110 | — ; inventory rules | none (OPEN) |
| `duty-unlock-effect` (consumer for quest-granted duty unlocks) | missing | 4 (4): 66406, 66515, 66925, 66947; +5 gap-unlock-1 quests complete but unlock nothing | — ; DutyHost.Unlocked | none; Codex gap-unlock-2 OPEN storage bit |
| `use-action` | missing | 3: 65628, 65662, 65682 | — | none |
| `hand-over-multi` | partial: 66207 MEASURED-live (marker defect a1 #1) | 2 (1): 65856, 66207 | trade_multi.py, data/original-client/quests/trade-multi.json; QuestTradeMulti.cs | live F37026-F50129 |
| `wait-at-location` / range credit | partial: range events logged only (`no rules op`) | 2 by token (65591, 65592); 35 wait-at-location steps overall | range_flow.py (OF_QUEST_RANGE); rules RANGE op | live F65140 `logged only` |
| `event-npc` | missing | 2: 65883, 66391 | — | none |
| `combo-credit` | missing | 2: 66091, 66234 | — ; combat hook | none |
| `attune` (65645 adventurer intro) | partial: intro-tour attune served for 7 intro quests | 1: 65645 | intro_tour.py; gap-data-2 hook | live 66105 attune 9 |
| `poprange-shift-after-scene` | missing | 1-2 (65963 scenes 4/8) | scene_flow.py | none |

## (b) Non-capability blockers

1. **Missing definitions on the city route:** 66280 蠻神拉姆, 66282 從森林歸來, 66053 陰雲籠罩 (v2 missing-data; route positions 65-68). Two sources: blk-msq-missing (loadable definitions, 8 kill-name fixes; must precede msq-b) and Codex takeover2/gap-definitions (proposal format, `verifiedDispatch=false`, three marked OPEN). **Choice: blk-msq-missing.** It is in the consumer's format, the manifest's apply order already depends on it (msq-b needs 66280→66282), and the Codex copy is only a review aid. Use Codex as a cross-check of the native column reads. Upstream still waits: 66050 (instance-duty) and 66393 (eobj-interact + instance-duty).
2. **Other missing-data quests (34 in v2):** scene mapping missing for some steps (65583, 65628, 65800, 65854, 65887, 65889, 65975, 66098, 66102, 66103, 66585, 66587, 66614, 66627, 66894, 70127, 70058 …), kill BNpcBase without BNpcName (65610 724-726, 65684 2864-2866, 65801, 65855, 66601, 66611, 66613, 66617, 66629; blk-msq-missing fixes 8 of them), QB entry interaction not aligned (QB 3, 10, 34, 40, 55, 90, 5063). 70127 and 70058 point to InstanceContent 5063 and 5061 (CFC 885 / 867), not QuestBattle rows (Codex missing-34, MEASURED-static clue). Each stays closed with its gap until a lane fills it.
3. **Prerequisites outside the 521:** 66241 傳說中的武器工匠 → 66655-66663, 67115 (10 relic job quests; definition owner side-thanalan per manifest, Codex quest-66241 used as a cross-check); 65892 → 65893-65896; 66676 → 65896, 66677; 66582 → 66672 (retired); 66716 → 66718 (retired); 66698 → 67096 (open-chocobo).
4. **Retired versions (out of scope, never served):** 66060, 66211, 66572, 66672, 66718. Successors: 70058, 65781, 70057, 69409 (INFERRED), OPEN.
5. **Uninstalled class quests offered by the client:** 66090 堅若磐石 (PGL Lv5; v2 waiting eobj-interact + event-enemies; definition in class-PGL) was offered at 哈蒙 and answered `no plan` + LogMessage 5784 (live F12519-F12526). The checklist's 66089 一擊 is a different, already-playable quest. Class quest chains need every next quest installed or blocked cleanly.
6. **Level gaps (blk-exp-route):** quest EXP alone ends at Lv42. The stalls are 43→44 (66055), 46→49 (70057 賢者行軍行動: 166 kills at x3) and 49→50. The minimal faithful fix is clear-exp for CFC 11 / 13 / 5 (94,200 / 99,600 / 114,700) plus making 13 and 5 playable with their unlock quests 66515 and 66550. Live: kill EXP ~100 per Lv2-3 mob overlevels early quests (OPEN vs the original table).
7. **Unserved territories (blk-territories-arr, partial):** 144, 250, 339, 340, 341, 388 have Level-sheet stub placements (no appearance, handlers or instance id). 144/250/340/341/388 need a pack bake. tools/server/build_served_index.py must be rerun after the merge.
8. **Required duties without a proven clear:** blk-duty-bosses binds the bosses of 14 2.0 duties (13 confirmed by name, 830 name-only, terminal body 14592 INFERRED). No death→clear trigger, coffer, exit or return reward is measured. duty2x-a: 20 and 24 are candidates, 21, 23 and 25 are held. DutyQuestResults must be keyed by (cfc, quest): CFC 60 and 59 collide with HW/SB results.
9. **Quest-battle data:** enemies bound at data level for 90 of 98 battles (blk-qb-enemies). QB22/57/58/90-92 are unbound and QB87/88 need their fields. Start PopRange is OPEN for all, the nameplate check (L-5) is OPEN, and the host-field collision is used at battle coordinates (review S4).
10. **Scene order:** 8 needs-live-measurement quests (65643, 65748, 66412, 66979, 66996, 69391, 69394, 69399) plus most lane rebinds are order-dp / INFERRED. Implement the best-evidenced order and list each in live-checklist.
11. **questgrant dependence:** 7 manifest candidates need a questgrant for a prerequisite that is only in trial (65951, 66425, 66057, 69414, 66992, 66996, 65962). They become normal only once the chain before them is installed.
12. **65614 交織的陰謀:** held by msq-c, msq2x-24-25 and c5-arr-post checkers until a live measurement.

## (c) 2.0 lanes to integrate, in order

Apply only FINAL/ (READY.md present for every lane below; the blk-* lanes have a root READY.md). The manifest's apply proof is at c8bd0532 and HEAD is now 2dfbadf0, so rerun `git apply --check` for every step first (core.autocrlf=true). **No-switch patches** take effect on apply: runs-flake 01, rotation-LNC 01, rotation-PGL 02, rotation-ACN 0002/0003. They conflict with "Play-Original defaults unchanged". Wrap each behind an OF_* switch or record an explicit integrator decision.

| Order | Lane | Verdict (REVIEW / READY) | Codex takeover2 | Conflict / owner |
| --- | --- | --- | --- | --- |
| 1 | runs-flake | per-patch verdicts; 01 edits SaveStore.cs | none (do not use codex test-fixes/runs-timing.patch) | no switch |
| 2 | replay-real-host | integrate-after-fix (minor) | none | — |
| 3 | blk-msq-missing | READY data-only | gap-definitions (clue; not chosen, see b1) | must precede msq-b |
| 4 | gap-data-1 | integrate | none | owns 66572 (retired record) over gap-order-3 |
| 5 | gap-data-2 | integrate (minor) | none | owns 65697 over gap-order-4; 65645 intro hook |
| 6 | gap-data-3 | integrate-after-fix | yes: use FINAL (ours + Codex six-name fix); Codex keeps 65888/QB42 entry OPEN, so keep 65888 closed | owns 65665, 65888 over gap-order-4; 65589, 70127 ceded by gap-cap-4 |
| 7 | gap-data-4 | integrate | none | owns 66992 over gap-order-3 |
| 8 | gap-data-5 | integrate-after-fix (fixed in FINAL) | none | owns 65682 |
| 9 | gap-data-6 | integrate-after-fix (minor) | yes: merged into FINAL | owns 65798, 65993, 69398; 66060 retired |
| 10 | gap-cap-1 | integrate | none | owns 65879, 65915, 65954, 66055, 66895; 65915 also has trial/65915.json (register once) |
| 11 | gap-cap-2 | integrate | none | owns 65620, 65899, 66274 |
| 12 | gap-cap-3 | integrate | none | owns 66346 |
| 13 | gap-cap-4 | integrate-after-fix (fixed in FINAL) | yes: merged; FINAL only | owns 69419 over gap-order-2 |
| 14-19 | gap-order-1 … gap-order-6 | integrate / data-only | gap-order-4/-6: Codex audit compared, not used (flags missing review) | 66236 both files, scenes from gap-order-1; 67096 → open-chocobo |
| 20 | msq-a | integrate | none | 65949 needs questgrant 65951 |
| 21 | msq-b | integrate-after-fix (qty-0 rule hook 1) | none | 66284 |
| 22 | msq-c | integrate-after-fix (minor) | none | 66426, 66058; 65614 held |
| 23 | msq2x-21-23 | integrate | none | 69415, 66993 (supersedes msq-c OPEN) |
| 24 | msq2x-24-25 | integrate | none | 65588; before msq2x-255; drop 65963 from open[] |
| 25 | msq2x-255 | integrate | none | owns 65963 |
| 26 | c5-arr-post | integrate | none | rerun --merged after the msq2x lanes |
| 27 | gap-unlock-1 | integrate (registration is an owner decision) | none | 66060 record only; 66237 → open-chocobo |
| 28 | gap-unlock-2 | integrate-after-fix (minor) | yes: compared, not used | owns 66925 |
| 29-36 | class-ACN, ARC, CNJ, GLA, LNC, MRD, PGL, THM | ready-data-only (GLA integrate-after-fix) | none | 66098/66102/66103 → class-PGL; 65799-65801 → job-PLD |
| 37-45 | job-BLM, BRD, DRG, MNK, PLD, SCH, SMN, WAR, WHM | integrate / ready-data-only | none | 65995-65997 → job-SMN (one registration) |
| 46-49 | qb-1, qb-2, qb-3, qb-4 | integrate | none | QB26 → qb-1, QB52 → qb-3 |
| 50 | blk-qb-enemies | READY data | none | overlays qb-1..4 by (qb, levelRow, param) |
| 51-56 | duty-1, duty-2, duty-3, duty2x-a, duty2x-b, duty2x-c | integrate-after-fix / integrate | duty2x-a: Codex fix merged | duty2x-b after duty-2; bosses from blk-duty-bosses |
| 57 | blk-duty-bosses | READY data | none | wins bosses[] for 14 CFCs |
| 58 | blk-exp-route | READY | none | clear-exp rows CFC 11/13/5 |
| 59 | blk-territories-arr | partial data-only | none | 144 from blk-npcs-sb (include), siblings optional |
| 60-67 | rotation-MRD, GLA, ARC, THM (merged JobData hook), CNJ, LNC, PGL, ACN | integrate / integrate-after-fix | none | LNC/PGL/ACN no switch; THM HELD-0002 not applied |
| 68 | open-aetheryte | ready-data-only | yes: merged | needed by login-unlock-state |
| 69 | open-grand-company (then c5-sys-grand-company) | integrate | none | 9 GC quests |
| 70 | open-chocobo | ready-data-only | yes: merged | after open-grand-company; owns 66237, 67096 |
| 71 | side-thanalan (66241 only, for the relic chain) | ready-data-only | quest-66241 (cross-check) | owns 66241 |

Lanes not needed for the 2.0 MSQ/class/job scope (leave for later): doh-*, adapt-*, side-* except as noted, leve/fate, c5-sys-* other than grand-company, open-dye/glamour/guildhest/hunting-log/levequest/materia/retainer, all expansion lanes.
