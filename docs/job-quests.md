# Class and job quest chains (all quests export)

Engineering data only. Nothing here was played or rendered; the runnable counts are a Python mirror of the server's blocking rules, not the server's output.

## Outputs (all local, git-ignored)
- `data/story/quests/quests/<id>.json`: 5,262 quest records (build_msq.py --all-quests), same shape as `data/story/msq`. Also `enemy-bindings.json` and `scene-map.json` (all quests) in that folder.
- `data/story/quests-index.json`: one row per quest (genre, level, class/job, previous quests, issuer, reward, unlocks, script, scenes, cutscene calls, quest battles, instances, scene map).
- `data/story/jobquests/<ABBR>.json` for 40 classes/jobs plus `index.json`: ordered chain per job.
- `data/story/scenes/<id>.json` plus `*-nonmsq.json` aggregates and new cutscene files for non-main quests.
- Evidence: `evidence/story/quests-all-build.json`, `cutscene-export-nonmsq.json`, `quests-enemy-bindings.json`, `job-quests-build.json`, `pack-quests-crosscheck.json`.

Commands (run order): `build_msq.py --all-quests --out data/story/quests --evidence ...`, `build_quest_scenes.py --all-nonmsq`, `build_cutscenes.py --all-nonmsq`, `build_scene_map.py --all`, `build_enemy_bindings.py --quests-dir ...`, `build_class_job_quests.py`, `crosscheck_pack_quests.py`. Default modes of the shared builders stay byte-identical (verified against copies of the originals).

## Chains
Membership is the class genre (154-195), plus the parent class genre for jobs; order is topological over previousQuests, ties by (level, id); same-name same-level quests are listed as alternatives. Unlocks join Action.UnlockLink and Trait.Quest with the generated catalogs. The soul crystal comes from the unlock quest's otherReward.

Runnable = no blocker among: territory not built, instance, quest battle without adaptation, unbound kill, target without a placement ("other"), enemy not placed. Calibrated on the Ul'dah MSQ route (territory and instance exact; others within about 8 of the published figures).

| Job | Quests | Runnable | Scene map complete | Blockers |
|---|---|---|---|---|
| GLA 劍術士 | 10 | 3 | 8 | kill-unbound 6, other 1 |
| PGL 格鬥士 | 10 | 7 | 6 | kill-unbound 2, other 1 |
| MRD 斧術士 | 10 | 7 | 6 | kill-unbound 2, other 1 |
| LNC 槍術士 | 10 | 7 | 6 | kill-unbound 3 |
| ARC 弓術士 | 10 | 3 | 3 | kill-unbound 2, other 5 |
| CNJ 幻術士 | 10 | 8 | 4 | kill-unbound 2 |
| THM 咒術士 | 10 | 6 | 4 | kill-unbound 2, other 2 |
| CRP 木工師 | 22 | 17 | 18 | kill-unbound 1, other 1, territory 3 |
| BSM 鍛造師 | 22 | 20 | 17 | territory 2 |
| ARM 甲冑師 | 22 | 17 | 17 | instance 1, territory 4 |
| GSM 金工師 | 22 | 18 | 16 | territory 4 |
| LTW 皮革師 | 22 | 20 | 18 | territory 2 |
| WVR 裁縫師 | 22 | 16 | 15 | other 2, territory 4 |
| ALC 鍊金術師 | 22 | 21 | 16 | territory 1 |
| CUL 烹調師 | 22 | 19 | 16 | other 1, territory 2 |
| MIN 採掘師 | 22 | 14 | 17 | territory 8 |
| BTN 園藝師 | 22 | 17 | 16 | territory 5 |
| FSH 漁師 | 22 | 15 | 14 | territory 7 |
| PLD 騎士 | 29 | 12 | 14 | kill-unbound 11, other 2, instance 1, territory 1, quest-battle 2 |
| MNK 武僧 | 29 | 14 | 15 | kill-unbound 8, other 1, instance 1, territory 5 |
| WAR 戰士 | 30 | 16 | 19 | kill-unbound 5, other 3, territory 5, quest-battle 1 |
| DRG 龍騎士 | 30 | 12 | 16 | kill-unbound 10, instance 1, territory 7 |
| BRD 吟遊詩人 | 29 | 10 | 9 | kill-unbound 5, other 5, instance 1, territory 7, quest-battle 1 |
| WHM 白魔道士 | 30 | 15 | 13 | kill-unbound 5, territory 10 |
| BLM 黑魔道士 | 29 | 15 | 13 | kill-unbound 5, other 3, territory 4, quest-battle 2 |
| ACN 巴術士 | 11 | 4 | 7 | kill-unbound 6, other 1 |
| SMN 召喚士 | 30 | 9 | 15 | kill-unbound 11, other 2, territory 4, instance 1, enemy-not-placed 2, quest-battle 1 |
| SCH 學者 | 30 | 10 | 17 | kill-unbound 14, other 1, territory 2, instance 1, quest-battle 2 |
| ROG 雙劍士 | 10 | 4 | 3 | kill-unbound 5, quest-battle 1 |
| NIN 忍者 | 32 | 14 | 13 | kill-unbound 10, quest-battle 1, instance 1, territory 6 |
| MCH 機工士 | 22 | 8 | 9 | territory 4, kill-unbound 6, other 2, quest-battle 2 |
| DRK 暗黑騎士 | 18 | 7 | 3 | kill-unbound 4, territory 7 |
| AST 占星術師 | 20 | 11 | 17 | other 1, kill-unbound 3, territory 5 |
| SAM 武士 | 13 | 2 | 7 | other 4, quest-battle 1, kill-unbound 1, territory 5 |
| RDM 赤魔道士 | 13 | 3 | 4 | territory 6, other 1, kill-unbound 1, enemy-not-placed 1, quest-battle 1 |
| BLU 青魔道士 | 26 | 15 | 22 | kill-unbound 6, other 1, territory 4 |
| GNB 絕槍戰士 | 7 | 1 | 0 | kill-unbound 3, other 2, quest-battle 1 |
| DNC 舞者 | 7 | 2 | 5 | quest-battle 1, other 1, kill-unbound 2, territory 1 |
| RPR 奪魂者 | 6 | 0 | 2 | territory 6 |
| SGE 賢者 | 6 | 1 | 4 | territory 5 |
| VPR 毒蛇劍士 | 6 | 1 | 1 | quest-battle 2, other 1, kill-unbound 1, territory 1 |
| PCT 繪靈法師 | 6 | 1 | 4 | quest-battle 2, kill-unbound 1, territory 2 |

## Known gaps
- Runnable counts are a mirror; the server must recompute them.
- 125 BLU spell links do not resolve to quests. The "152 gating quests" figure was not reproducible (147 distinct, 94 absent from job-quests.json, audit flag 122).
- EXP amounts are not computed. Quest battle and instance content for job quests is not reconstructed. Scene-map inferred mappings are guesses.
- Non-main speaker rule: 12 tokens conflict (RYNE, RAUBAHN, ALMET, LISETTE, DAMIELLIOT, GODRIQUELAIN, MUSOSAI, KUIYKI, CLAUDIEN, NAROSHSKOAL, SECURITYSYSTEM, CHARLEMEND). 1,023 main-scenario steps in 85 tokens would gain a speaker name; not applied, so the 1,035 stay unchanged.
