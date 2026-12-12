# E28 lane xdef-ew-4: Endwalker (曉月之終途) main story slice 4 of 4, full definitions (2026-12-13)

Engineering data only. Nothing was played; no game, server or listener started; main tree untouched (git read-only); scratch outside the repo. Labels: MEASURED (file/sheet row/command output), INFERRED, OPEN.

## Result
- 38 definitions (chain positions 118-155, ids 70071 .. 70289, all MEASURED from data/story/msq/chain.json filtered to 曉月之終途, 155 quests, sizes 39/39/39/38; first 70071, last 70289, same set and order as x-ew-4) + 38 scene maps + register.json + check.py + test_check.py = 79 NEW files under data/original-client/quests/e28-xdef-ew-4/. Patch `0001-e28-xdef-ew-4.patch` (sha256 5a764f78...a87e): `git apply --check` OK from the repo root; applied in an empty scratch dir, check.py `quests 38 open items 322 errors 0`; test_check.py: 16 planted mistakes all caught.
- Each definition: requirements, issuer/receiver, per-sequence steps, NPC targets with Level row/position and `npcTable` verdict (blk-npcs-ew applied in scratch as overlay), EObj/area rows, kills bound to BNpcName where the quest text names it, per-(sequence, actor) scene dispatch with confidence/basis, event items, trade scenes, rewards, duty (CFC/IC, c5-ew-duties file path) and QuestBattle references by id, cutscene rows, capability tokens with basis, `closedCapabilities`, `gates[]` (territories not in served-index.json: 37, runtime gate), `definition.open[]` = exact missing datum.
- Built by `build_xdef_ew_4.py` (derived from xdef-ew-2 builder = vendored side-north pipeline on the installed TC sheets and decoded quest Lua; two changes: area-target NPCs narrowed by the territory of the todo's Level type-51 area (INFERRED, base id only), and "talk with companion at a place" todos that carry the kill flag but have no listener row are no longer reported as kills).
- Complete (no open datum): 7 = 70133, 70206, 70207, 70213, 70274, 70281, 70287. Playable without a closed capability: 70206, 70207, 70281, 70287 (cutscene only). Open items 322: scene-pin-open 310 (order-dp candidate scenes, never pinned), quest-battle-data 3, kill-name-open 4, step-completion-open 2, npc-not-placed 2, kill-target-open 1.

## Exact missing data (non scene-pin)
- QuestBattle 5062 (70130), 5065 (70209), 5067 (70288): no QuestBattle sheet row, no territory, no data/original-client/quest-battles/<id>.json (x-ew-4 had the same finding).
- 70208 BNpcBase 16028/16029/16030 (Level rows 9629497/9629500/9629502, territory 958) and 70275 BNpcBase 16332 (Level 9844145): the todo text names no BNpcName; enemy-bindings status unresolved (no capture for m5f2); world-evidence has no bnpc_name_id for them (only placement references and a community path row naming quest/sequence). Needs the BNpcName id.
- 70129 seq 3 todo 2 「在第四監獄尋找聰明的妖異」: kill flag with no BNpcBase listener row (enemy group 5000000 / use-action): target identity unknown.
- 70271 seq 3 and 70286 seq 2: step completion is a special listener with no quest battle or instance; what completes it is unmeasured (70286 zone-arrival INFERRED from special 5020000).
- 70278 高貝扎 (1045856) and 70284 零 (1045667): area-target NPC, several table rows in the quest territories; which instance is placed is not determined.
- Closed capabilities (not served at HEAD): instance-duty 7 quests, eobj-interact 13, event-enemies 5, quest-battle 3, emote 1. Duties/QB ids per quest are in each file; duty bodies live in c5-ew-duties (inert).
- Known slice problems 67150 / 67181 / 68498: none is a 曉月 quest (Heavensward x2, Stormblood), so none falls into this slice; recorded in register.json knownProblems.

## Not done
- No web lookup was made: every name and id is from local sheets/data; the web would only name the 5 unresolved enemies in English, which cannot bind a TC BNpcName id.
- Scene pins need a client observation (OPEN). Nothing here was seen in the client.

## Run
`work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/xdef-ew-4/build_xdef_ew_4.py <repo> <stage outside repo> <overlay with blk-npcs-ew applied>` then `make_patch.py <stage> <patch>`. Note: the shared scratchpad is used by other lanes; one stage dir of mine was deleted mid-run by another process, so the final run used a private subdirectory.
