# xdef-shb-1 READY (2026-12-13)

## Verdict
ready-data-only. 40 full definitions (all of 68815 .. 68854, chain positions 1-40 of the 157-quest 漆黑 chain) plus 40 pipeline scene maps, register.json, checker and tests, as 83 NEW files (`0001-e28-xdef-shb-1.patch`, `git apply --check` OK at the working tree). Inert until merged: no code hook, no switch. Never seen in the client.

## Switch
None (`OF_SCENES_NEW=1` is the existing switch for the front to read `scenes/<id>.json`; nothing here is wired to it).

## What it unblocks
- Every quest of the slice has an exact definition: steps, issuer/receiver and step NPCs bound to Level rows and the blk-npcs-shb tables, event objects, kill targets (BNpcBase + Level rows), QuestBattle 185 and InstanceContent ids (68836 -> IC 72, 68848 -> IC 65) by id, cutscenes, rewards, capability tokens, journal text, scene pins with confidence.
- 4 of 40 have `definition.open == []` (68818 68824 68835 68847; 68835 only through the IsAcceptEvent count pairing, its scene dispatch is INFERRED, x-shb-1 had it undetermined); the other 36 carry exact missing data (144 items: 101 scene pins, 30 eobj placements, 12 kill names, 1 attune target).
- The 6 x-shb-1 drafts are superseded; the x-shb-1 "territory has NPC data" blocker is gone for 813 814 815 816 819 820 844 (tables from blk-npcs-shb); 821 837 861 842 877 have tables with 0-8 rows (instance/gated actors, OPEN).

## Slice problems asked about
67150, 67181 (Heavensward) and 68498 (Stormblood) are not in this slice (checker asserts it). Slice boundary 68815..68854; 68721 enters (Stormblood 英雄輓歌); next slice starts 68855. Joins 68836 (68826+68835) and 68846 (68843+68844+68845) recorded.

## Conflicts with other lanes
- blk-npcs-shb must be merged FIRST (checker compares npcTable claims to the tables). blk-npcs-ew's 813 815 819 820 are supersets: either is fine for the claims (re-run check.py).
- x-shb-1: no conflict (different folder); supersedes its six drafts. xdef-shb-2 starts at 68855.
- xdef-hw-1 templates: builder/checker are derived from them via derive.py; if that lane's builder changes, rerun derive.py.

## Not playable yet (play gates per quest in `playGates`)
Closed capabilities: eobj-interact 23 quests, event-enemies 10, emote 2, instance-duty 2, attune 1, quest-battle 1. Territories not in served-index: 813 814 815 816 819 820 821 837 842 844 861 877. See STATUS.md.
