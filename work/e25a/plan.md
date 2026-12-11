# E25-A plan / continuation (live writer)

Stage 1 (offline build, then one live batch):
- [ ] 3 Monster skills: generator work/e25a/tools/build_mob_skills.py -> data/original-client/monster-skills.json (from work/e24/mob-action-join.json, high/medium only, labels, type+pct per action);
      engine: EnemyAttackDefinition optional ActionId/Recast/Auto/Status/HpBelow (old encounters byte-identical); FieldWorld ReadDatasetSpawns binds kit by BNpcName;
      Program.cs telegraph/hit events carry actionId + cast pos/rot; front r_cast sends ActorCast with TC action id + target pos; resolve Effect with action id; dodge log.
      Bosses from work/e25a/research/sastasha.md (351, 556, 722, 834, 555, 835, 9, 1000; Madison 2 adds at 50 % log 2038).
- [ ] 1 Exit: separate object index pool 0..39 (research duty-client.md: freeze cause INFERRED), Kawari fields (handler 0, radius, bound id), hidden exit until clear (AC 106 SetEventState 0), PopType filter; testaid warp to exit -> proximity scene -> frame of yes/no -> injected return [0] -> leave.
- [ ] 1 CT 819 handling (AbandonContent -> leave); InitZone flags experiment for duty name (OPEN).
- [ ] B R6 duty-cleared quest hook (cheap).
Stage 2: Sastasha director (sastasha.json steps), gauges, timing leftovers, coffer, docs.
B requests not yet taken: R1/R2 quest EObj interact, R3 0x35, R4 emote, R5 quest battle director, R7, R8 companion gear.

## Status 2026-12-09 (end of E25-A run)
- Done: exit EObj + prompt (MEASURED), return works (dret1-3, dsasdir2), return freeze cause = open client dialog after an injected yes (TEST AID now silent), exit leave +1.5 s, TerminateDirector after the return (batch 4), EObj pool, Sastasha director full sequence (dsasdir2), monster skills field (mob153), companion level sync (batch 4), R6.
- Next (ranked): owner clicks P14/P19 (real yes path); boss skills live once fights last (batch 4 numbers); duty name OPEN; cutscenes 175/176; coffer messages + item toast; gauges (lane-gauge-audit §3 items 1,2,4-9); timing_audit rerun; ROG pacing/pets; companion look (R8); B R1-R5/R7.
