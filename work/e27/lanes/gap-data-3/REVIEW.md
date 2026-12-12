# Review gap-data-3 (read-only)
Verdict: integrate-after-fix
- git apply --check OK; 10 new files, all under data/original-client/quests/e27-gap-data-3/; register enabled=false, register[]=[] (inert); no user/private paths (only default --exd install path in the checker).
- Independent check of all 8 quests: 202 NPC/actor/BNpc references vs TC ENpcResident/BNpcName sheets, 0 mismatches (actorName null only where sheet name is empty); scene ids checked in data/story/scenes for 65748, 65888, 66391, 70127, 66894, 65665, 65589, 66039 all exist.
- Fixes: (1) kill entries for BNpc 901 (66039) and 3179 (65589) carry "name": null although BNpcName gives 棱柱礦爬蟲 / 第六大隊魔導先鋒; fill verbatim. (2) 65888 conflicts with quest-battles/index.json (QB 42 seq 4 vs seq 5): integrator must reconcile before registering. (3) Lane has 8 quests, so the 12-quest spot-check was done over all 8.
- STATUS.md honest (all INFERRED, 66894/70127 open, nothing registrable).
