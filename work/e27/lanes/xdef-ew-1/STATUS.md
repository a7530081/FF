# xdef-ew-1 STATUS (2026-12-13)

Engineering data only; nothing played, no game/server/listener started, main tree untouched outside this folder. MEASURED = sheet/file/command output, INFERRED = rule, OPEN = exact missing datum.

## Result (MEASURED, register.json totals)
39 of 39 quests defined; 2 have `definition.open == []` (69912 總督的判斷, 69927 顫抖的手); 556 open items: scene-pin-open 524, kill-name-open 20, step-completion-open 8, duty-data 2 (CFC 783, 785), quest-battle-data 2 (QB 5051, 5045).
69917 贊特海爾 (ENpcResident 1001029) has no Level row in the Quest sheet; it is found in data/original-client/npcs/129.json (standing, instance 4054953, handler list names 69917; all 102 npc files of repo + overlay searched by enpcBaseId) and bound as an INFERRED single-candidate link (search now includes TerritoryParams/PopRange territories, not only the quest territories).
Interactions: join 565, order-dp 496 (candidates only, never pins), structure 78, order-exact 43.
Capability tokens (quests): cutscene 27, eobj-interact 31, hand-over 9, scene-zone-move 8, event-enemies 7, instance-duty 2, quest-battle 2, emote 1. Differences against x-ew-1's inventory (MEASURED diff of the capability lists): this lane adds scene-zone-move on 8 quests (69893 69897 69904 69913 69917 69919 69930 69931; INFERRED from the 5020000 zone-arrival todo, eobj-interact stays closed on the same steps so playability is unchanged) and drops none. eobj-interact follows the repo rule (Level type 51 area rows of a step that is not a duty entry = arrival) and is the area-only token as in x-ew-1.
Closed (not served): eobj-interact, event-enemies, instance-duty, quest-battle, emote. Served set pinned to the HEAD set (cutscene guild-join hand-over scene-zone-move); the writer tree adds the switch-gated `quest-var-sync` to ClientQuests.cs only (event_flow.py has no such token yet): builder/checker accept exactly that difference.

## Method
1. Order/slice: data/story/msq/chain.json (155 曉月 quests, sizes 39/39/39/38; identical order to the x-ew-1 ScenarioTree derivation).
2. NPC tables: blk-npcs-ew.patch applied in scratch (65 files) is the overlay the builder reads first.
3. Records and scene maps: vendored side-north pipeline (work/e27/lanes/side-north/FINAL/tools/pipeline: build_record + scene_mapper alignment) run for exactly these 39 ids. The IsAcceptEvent listener-order cross-check is recorded per quest (`sceneDispatch.crossCheck`: readable 39/39, order consistent 38, inconsistent 69896); the xdef-hw-1 order-exact upgrade rule is NOT in this builder (it is the xdef-sb-1 copy), so no upgrades were made. Pins: structure/join/order-exact/reference = pinned; order-dp = candidate, written as scene-pin-open. The real client dispatch (EventStart scene per actor) is not in the local data (INFERRED alignment, never measured).
4. New in this lane (INFERRED from todo text + Quest sheet): special 5000000 (enemy-group pseudo listener) without BNpcBase target is a companion "go to / follow to the area" todo (69894 seq 3-8, 69897, 69901, 69906, 69908, 69910, 69920, 69921, 69923), not a kill; written as `followAreas[]` with area Level rows and the completing talk interaction, no event-enemies token; if no interaction completes it, a step-completion-open item. A straight copy of the xdef-sb-1 builder produced 17 kill-target-open items for these todos (MEASURED first run); now 0.
5. Kills: 20 BNpcBase groups in 7 quests; none bound by text macro (the 曉月 kill todos have no BNpcName macro): 69907 摩提夏 and 69921 武裝的屬州人 are unique-text candidates only, 69924 被控制的帝國兵 has 29 BNpcName rows with one identical text (`displayNameText` recorded, row id ambiguous), the rest unresolved. All keep kill-name-open items; no bound name means check_enemy_names.py has nothing to check.
6. Duties/solo: 69913 CFC 783 (territory 952) and 69931 CFC 785 (969) carry the c5-ew-duties register `heldOrOpen` row (state, reason, missing, body candidates); 69919 QB 5051 = CFC 812 踏破風雪 (1010) and 69930 QB 5045 = CFC 793 無盡寒夜 (1011) carry the `soloBattlesOpen` row; enemy rosters/waves OPEN.
7. Web: not used (all data local).

## Gates (runtime, not definition data)
Carried from x-ew-1 (recomputed here, checker re-derives them): script-kind-unverified on 19 quests (e.g. mount/play 69910, minigame 69899, gimmick 69927; set difference against the script kinds of the quests in playable.json) and standby-step on 6 quests. 69927 has `open == []` but still carries these gates.
Territories without served-index entry: 621 737 952 956 957 958 962 963 969 987 1010 1011 1024 (NPC tables exist for all except the instance arenas 952 969 1010 1011). Never measured in the client: spawn of any table row, layer gating, zone-line behaviour.

## Ran
builder (scratch stage + overlay outside the repo, ~15 s), make_patch.py, `git apply --check`, scratch apply, check.py (errors 0), test_check.py (all 19 caught). Builder/make_patch/src are lane-local (not in the patch except check.py/test_check.py).
