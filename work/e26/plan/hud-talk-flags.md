# hud-talk-flags: ordinary NPC dialogue should hide the HUD (owner remark, E26-live2 item 7)

Read-only study, nothing edited, built or run. Labels: MEASURED (file:line or data count), INFERRED, OPEN.
Reference scripts are Sapphire 3.3 (`work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl`, `official_tw_7_3_rule: false`) and R10 clues. No value below was ever accepted by the TC 7.3 client except the 66130 scene 4 sample.

## 1. Short answer

1. MEASURED-live (owner, docs/original-client-play.md E26-live2 items 4 and 7): flags 0 leave the HUD up in talk scenes; 0xC02 on the cutscene scene 66130/4 hid it, returned normally, reward and Lv2 followed.
2. MEASURED (data count): `OF_QUEST_SCENE_FLAGS=2` is NOT the ordinary-talk rule. Its 20 extra rows (`scene_flag_table.py:49-61`, `scene-flags.json` class `other`) are all scenes with `hasFade: true` (Sapphire plays them as FADE_OUT cutscene-like scenes with 0xC02/0x80C02), not plain talk. Plain talk/offer/reward scenes are in no table row at all.
3. MEASURED (Sapphire vs TC scene roles, 1,720 matched scenes below; the table shows only the five most common flag strings per role, so rows do not sum to the match count): the 3.3 reference does not hide the whole HUD for plain talk. Plain offer/talk/accepted/reward/trade/prompt scenes use HIDE_HOTBAR (0x2000) or NONE. HIDE_UI (0x800) with CONDITION_CUTSCENE (0x400) and FADE_OUT (0x2) appears only on cutscene-like scenes. So the owner's "hide the HUD like the original" has two candidate flag sets (0x2000 versus 0x800), and which one the TC 7.3 client wants for talk is OPEN. Section 5 stages both.
4. Nothing in client data fixes the flags: R10 `legacy/r4/runtime_protocol/source/ffcs_EventHandler.cs:25,573-600` only shows that `SceneFlags` is a ulong at EventHandler +0x88 and lists the same bit names as the local exe table (cutscene.md section 3); no per-scene values.

## 2. Where flags are chosen today (MEASURED-static)

| Path | File:line | Flag sent |
| --- | --- | --- |
| SceneRun (OF_SCENES_NEW=1, quest scenes from client-Lua docs) | scene_flow.py:159 `scene_flags.get(scene, cutscene_flags if isCutscene else 0)` | 0 for every non-cutscene scene unless the table row exists; cutscene scenes: OF_QUEST_CUTSCENE_FLAGS (0/0xC01) or table |
| Table hook | event_flow.py:682-689; scene_flag_table.py `mode()`/`applies()` | mode 1 = class cutscene (29 rows applied), mode 2 = also class other with source ref-sapphire-3.3 (49 applied of 84) |
| Flat quest accept / report | event_flow.py:1014, 1033 | 0 |
| DefaultTalk, no quest (city NPCs) | event_flow.py:962 `flags=0` | 0 |
| SwitchTalk nested DefaultTalk | event_flow.py:983-985 | 0x2001 (HIDE_HOTBAR with NO_DEFAULT_CAMERA, REFERENCE Kawari; HUD result never recorded: OPEN) |
| Shop (GilShop/SpecialShop) | event_flow.py:65, 1113, 1163 | 0x2001 on the last shop scene, 0 before (REFERENCE Kawari) |
| Aetheryte menu | event_flow.py:66, 1193-1198 | 0x2000 (REFERENCE) |
| Opening 506 modes | event_flow.py:1290-1291 | scene 0 = 0x4BAC05 (R10 retail capture, clue), scene 1 = OF_OPENING_SCENE1_FLAGS (default 0) |
| intro_tour (OF_QUEST_INTRO) | intro_tour.py:115-129; data intro-tour.json `sceneFlags` = {} | 0, or OF_QUEST_INTRO_FADE_FLAGS only for scenes in `lastFadeIsFadeOut`. It never reads scene-flags.json (scene_flag_table.py header says so) |

Consequence: the owner's quests are served mostly by intro_tour (66104/5/6, 65621, 65659, 65660, 65644) and by SceneRun (66130 etc.). A talk-flag change has to be made in three places (SceneRun table, intro_tour `_flags`, the flat DefaultTalk/accept/report paths), not only in the table.

## 3. Evidence per scene class

Method (this session, read-only): for every `playQuestScene(player, getId(), N, FLAGS, ...)` in the jsonl I took the flag names, joined them to the TC scene doc of the same (quest, scene) (`data/original-client/quests/scenes/*.json`: 5,653 distinct scenes; roles from client Lua) and counted. The join assumes the 3.3 scene number equals the TC scene number (INFERRED, same assumption as the table). Counts are per TC role; "Sapphire" columns are matched scenes only.

TC scene census (MEASURED): talk 2662, empty-handler 588, offer 512, reward 503, accepted 372, other 327, item-hand-over (NpcTrade) 300, cutscene 180, quest-battle-prompt 108, system-message 73, fade-transition 24, declined 2, completed 2.

| TC role | Sapphire matches | HIDE_HOTBAR only | NONE | HIDE_UI group (FADE_OUT / CONDITION_CUTSCENE / HIDE_UI) | other |
| --- | --- | --- | --- | --- | --- |
| offer (yes/no accept prompt inside the scene) | 200 | 164 | 36 | 0 | 0 |
| talk | 608 | 482 | 81 | 32 | 6 EOBJ-invis + HIDE_HOTBAR |
| accepted | 130 | 92 | 10 | 24 | 2 EOBJ |
| reward (reward window) | 198 | 118 | 27 | 39 | 4 EOBJ |
| item-hand-over (NpcTrade) | 95 | 83 | 12 | 0 | 0 |
| quest-battle-prompt | 38 | 31 | 7 | 0 | 0 |
| empty-handler | 280 | 168 | 112 | 0 | 0 |
| cutscene (isCutscene) | 63 | 0 | 0 | 59 (0xC02 family) | 4 composite |
| system-message / fade-transition | 9 / 4 | 5 / 0 | 0 | 4 / 4 | 0 |

Rule set derived from the table (all INFERRED from 3.3; mark each live test as the real measurement):

| Class | Proposed flag | Evidence | Must not / risk |
| --- | --- | --- | --- |
| A. Cutscene scenes (`isCutscene`) | 0xC02 (already table mode 1) | 57 of 63 matches use FADE_OUT\|CCS\|HIDE_UI; live sample 66130/4 PASS | 0x2 needs a later FadeIn (E24 black-screen precedent) |
| B. Plain talk / offer (yes-no) / accepted, no fade | HIDE_HOTBAR 0x2000 first; HIDE_UI 0x800 alone as the alternative | offer 164/200, talk 482/608, accepted 92/130 use HIDE_HOTBAR; the yes/no prompt is a client-side dialogue inside the same scene, so it is covered by the offer row | Do not add 0x400: it makes the client set condition 35, and a Conditions 792 during the scene rebuilds the bit set without 35 (bridge_front.py:800-817; cutscene.md item 9) |
| C. Talk/accepted scenes with `hasFade` (the table's class other) | 0x80C02 / 0xC02 as in mode 2 | all 20 extra mode-2 rows have hasFade; Sapphire treats them as fade cutscenes | These are not ordinary dialogue; do not use them as the HUD answer |
| D. Reward scenes (reward window) | same as B (0x2000 or none); 0xC02 only when the TC scene itself is a fade/cutscene | Plain reward: HIDE_HOTBAR 118/198, NONE 27. 39 reward scenes carry the HIDE_UI group in 3.3, so a reward window coexisting with HIDE_UI occurred at least in the 3.3 reference (INFERRED, not TC) | The mode-2 note "reward window under HIDE_UI unknown" stays OPEN until stage 4 below. Never test it on a first-time reward the owner cannot repeat |
| E. NpcTrade / item-hand-over | HIDE_HOTBAR 0x2000 | 83/95 | Do not use HIDE_UI/0x400: the answer carrier is the scene return (M2 measured 2026-12-12: cancel `[]`, hand over `[1]`), and the trade window is a separate addon. Test last |
| F. Shops (GilShop/SpecialShop) | keep 0x2001 (existing) | REFERENCE Kawari only; HUD result unrecorded | no HIDE_UI; keep as is |
| G. Quest-battle prompt | HIDE_HOTBAR (31/38) | prompt = yes/no | keep out of the first rounds |
| H. empty-handler (588) and `empty` scenes | 0 | no dialogue to show; a flag would flicker the HUD for nothing | never flag |
| I. Nested events (SwitchTalk -> DefaultTalk), aetheryte menu | existing 0x2001 / 0x2000 | REFERENCE; HUD result unknown | check what the owner already saw there before changing |
| J. Opening / EnterTerritory | not this rule | 0x4BAC05 is the retail opening capture, 506 answer modes are separate | out of scope |
| K. Direct city-NPC DefaultTalk (flat, no quest) | same as B | event_flow.py:962 sends 0 today; it is the most common "ordinary NPC dialogue" | no table row exists; needs its own switch |

Never apply the flag if the scene's EventFinish path is not closing the event: HIDE flags are cleared by EventFinish (cutscene.md item 7), so any scene that can be left open (watchdog, abandoned reward) would keep the HUD hidden. The unclosed-event protections (E26-live2-fix: refusal ends the event) matter more once talk scenes hide the HUD.

## 4. Existing switches and what is missing

- Existing: `OF_QUEST_SCENE_FLAGS=1/2` (front only; scene_flag_table.py). Mode 2 is class C, not class B/D/E.
- Missing (design only, nothing written): a third mode (suggested name `OF_QUEST_TALK_FLAGS`, default off, independent) that fills `scene_flags` for scenes without a table row from a role map, e.g. `{"offer": 0x2000, "talk": 0x2000, "accepted": 0x2000, "reward": 0x2000}` read from a new object in scene-flags.json, skipping any scene with `isCutscene`, `hasFade`, `fadeOutWithoutFadeIn`, `empty`, `handsOverItems`, `startsQuestBattle` (classes A, C, E, G, H). Value env-overridable for the live A/B (0x2000 versus 0x800).
- The same value needs hooks in intro_tour.py `_flags` (scene role is already in `_scene(row, scene, role)`) and the flat DefaultTalk route (event_flow.py:962), otherwise 66104/65621/... and city NPCs stay at 0.
- Tests to add with that change: switch off = byte-identical payloads for all 5,653 scenes; role map never touches classes A/C/E/G/H; applied values are single exe bits.

## 5. Staged live plan (owner-operated; code and flags only, never to be claimed from code)

Use a fresh test character and a state copy; one new character per stage that consumes a quest. Common record to keep: the front log line `sceneflags: quest N table flags ...` and `EventPlay` flags, the EventReturn status and elapsed seconds, a screenshot with and without the HUD, and whether the dialogue window, chat and yes/no prompt still work.

| Stage | Setting | Scene | Observe | Pass / next |
| --- | --- | --- | --- | --- |
| 0 | control: flags 0 | 66130 scenes 0, 1, 2 | HUD stays (already MEASURED-live) | no run needed |
| 1 | `OF_QUEST_SCENE_FLAGS=2`, as in work/e26/live/cutflags.md A-3 | 66130 accept: scene 1 (0x80C02, hasFade) only; do not turn in under mode 2 | does the fade scene hide the HUD, can it be skipped (DISABLE_SKIP), black screen after, scene 2 follows | Tells only about class C. Answers nothing for plain talk, so it is a safety step, not the HUD fix |
| 2 | third mode, 0x2000, accept scene only | 66130 scene 0 (Wymond offer with yes/no) | which HUD parts hide (hotbars only? whole HUD?); accept and refusal prompts work; EventFinish restores everything | If only hotbars hide and the owner wants more, stage 3 |
| 3 | value 0x800 (no 0x400), same scene on a new character | 66130 scene 0 | whole HUD hidden? can the player still move or be moved by 792? chat and dialogue window intact | Choose between 0x2000 and 0x800 per owner view |
| 4 | chosen value on accepted and talk scenes | 66130 scene 2, 66105 intro scenes (needs intro_tour hook) | continuity between consecutive scenes (flag toggles per scene, flicker) | stop on flicker; then consider holding the flag across the interaction (OPEN, EventPlay is per scene) |
| 5 | chosen value on reward scenes | a repeatable report, not the first reward: e.g. a quest the owner can redo on a fresh character | reward window and item/EXP/gil display shown, after-effect on level-up banner | if the window is hidden or the return is lost, drop class D to 0 and keep B |
| 6 | NpcTrade | 66105 trade at 131 (塞塞羅加, M2 measured) | trade window opens, cancel `[]` and hand over `[1]` still return | keep 0 for E if anything differs |
| 7 | direct city NPC DefaultTalk (new flat switch) | any 130 NPC with a plain line | HUD hides and restores; interrupted by moving away, no stuck HUD | gate behind its own switch |
| 8 | shop 0x2001 and SwitchTalk 0x2001 | check old logs first for HUD behaviour, then one run | whether those already hide the hotbar (this tells the true meaning of 0x2000/0x2001 on TC) | free information; do it early (can be stage 2') |

Order suggestion: stage 8 observation of the existing 0x2001/0x2000 scenes costs nothing and says what HIDE_HOTBAR looks like on the TC client before anything new is sent. After each stage record in work/e26/live/ and docs/original-client-play.md, labeled MEASURED-live only for what the owner saw.

## 6. Character-creation overlapping windows (owner report): what is known

Report text: not found in the repo. grep over docs/, work/e26/live, work/e26/specs, work/e26/review and docs/original-client-charamake.md for the owner's wording returned nothing; the only "overlap" notes are unrelated (party row text, NPC copies). So which windows overlap, at which step, and with what screenshot is OPEN; ask the owner.

Known facts (MEASURED-static unless stated):
- Character creation screens are client-local (race/tribe/appearance/class/guardian/name pages): no packet until ReserveName (docs/original-client-charamake.md section 1 rows 3-7). The server only answers `CharaMake` op 11 with `CharaMakeReply` op 14 (payload 2568 B, seq+1, action at +10, CharacterDetails at +0x30; chara_lobby.py:297-345, lobby_b.py:254-256) or `NackReply` op 2 (536 B, error + Error-sheet row 13004/13006, lobby_b.py:258-259, sizes in SERVER_OPS lobby_b.py:103). The reply layout is REFERENCE Kawari, sizes MEASURED from the exe table, field meanings partly INFERRED (charamake.md section 2).
- Logs of real owner sessions (work/original-client-run/logs): lobby-b-1797056413-play.log shows five ReserveName refusals in about 90 s (names 緋色, 夏拉, 洛里萊, 測試, 你好; reason `format`, NackReply 13004, lines 99-189). Cause was the two-word rule, fixed in commit 28bdc41 (`name_problem` relaxed). Sessions 1797056842 and 1797065754 went ReserveName -> reply -> Create -> reply -> GameLogin cleanly (Create reply then GameLogin about 4 s later), so the server side sequence completes without visible protocol error.
- Create requests carry `world=0` while ReserveName carries 4033 (log lines 87/96); the replies use the lobby world either way (INFERRED harmless since the flow completes).
- The ServiceLoginReply shows a remaining-days value of 1,158,029,649 (INFERRED from low32 of an unset expiry, lobby_b.py comment near `p_service_login_reply`), a candidate source of an extra subscription notice on the select screen.
- Never compared against a real retail lobby capture: the only references are Kawari (chara_make.rs) and the exe sizes; R10 has `legacy/r4/runtime_protocol` and `modules/tw_protocol` documents but no creation-screen UI evidence (not searched further than the README list).

Candidate causes, ranked by how well the evidence fits (all INFERRED/OPEN):
1. Stacked error dialogs from repeated Nack replies (13004 "無法使用指定的角色名" shown once per refusal; five in session 1797056413). Plausible only for the first session; fixed since.
2. Notice or progress windows opened by the client while it waits for a reply whose `seq` or action does not match (client may keep a "communicating with the server" window until the matching CharaMakeReply). Evidence against: replies echo seq+1 as Kawari and the client proceeded. Worth one check: log whether a window stays after Create.
3. Extra windows from the select screen itself: the abnormal subscription days in ServiceLoginReply, the u16 +0x3e creation-button flag (charamake.md gap 8, REFERENCE only), or missing lobby pushes (DistWorldInfo/DistRetainerInfo are sent, p_dist_world_info lobby_b.py:182, retainer all-zero as Kawari).
4. Client-side layout only: UI scale, window size or DPI for the launched copy (launch is in-memory patched, the screen layout comes from the client). A pure client matter if the overlap happens on pages that never touch the server.
5. Replies to actions the client sends during creation that we answer with a Nack (actions other than 1/2/4/8/10/12/13 give NackReply 2002/13006, chara_lobby.py:342-343 "UNVERIFIED client reaction"; the raw `c<N>-charamake` capture holds the real list). A Nack there would add a second error window on top of the creation UI.

Next local lookups (no new extraction): list every action code present in `lobby-b-*-c*-charamake.bin` (3000/1000/1000 bytes, three files) and in the play logs to see whether any request fell into the unsupported branch; count how many `NackReply` or unusual replies sit between ReserveName and Create in each session; ask the owner for one screenshot of the overlap and the step. Do not change the lobby until the step is known.

## 7. Open items

- OPEN: whether TC 7.3 hides HUD parts for talk via 0x2000, 0x800, or by client default when the server supplies the right event type; Sapphire shows only the 3.3 server side.
- OPEN: whether per-scene flags are the only mechanism (the client could also hide the HUD when an EventPlay scene uses a talk camera; flat DefaultTalk at flags 0 keeps the HUD up, owner observation, so something is missing from our scene).
- OPEN: reward window under HIDE_UI on TC.
- OPEN: 792 during a 0x400 scene (avoid 0x400 on talk).
