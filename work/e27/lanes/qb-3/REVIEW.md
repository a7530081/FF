# Review: lane qb-3 (QB52-QB75)

Date 2026-12-12. Read-only review. Nothing outside this file was written in the repo. No suites, game or servers were run.

## Verdict: integrate

## Checks
- Patch applies: `git apply --check` from repo root, exit 0. Also applied cleanly into an empty scratch git folder.
- Files: 26, all `--- /dev/null` new files: 24 `data/original-client/quest-battles/e27-3/qb-52..75.json`, `register.json`, `tools/quest-battles-e27/check_qb_e27_3.py`. No shared index or existing file is edited.
- Inert: nothing references `quest-battles/e27-3/`. Every battle is `closed`, and every enemy is `candidate` or `open`, never `bound`. The checker rejects `bound` without `placementEvidence` and any non-closed battle with unbound rows.
- Privacy and paths: no user paths, user names or AppData in the patch. The checker resolves the repo from `__file__`, and its `--project` is a CLI option. The only absolute path is the existing TC export path inside `work/quest-data/common.py`, which is not part of this patch.
- Network and process: the checker imports only argparse/copy/json/sys/pathlib plus the local sheet reader. It has no socket, subprocess, HTTP or file writes. Two bilibili `sourceUrl` strings are data citations labelled `video-observation`, with the same video series already cited in `data/original-client/quest-battles/40-42.json`.
- Names verbatim (independent spot check, reading BNpcName/Level/ENpcResident through `work/quest-data/common.py`, not through the lane checker): 14 random candidate rows matched TC BNpcName text exactly (e.g. 1813 第五大隊旗手, 245 蜥蜴人槍兵, 1936 瘋狂恐龜, 2096 虛無裂痕, 115 風元精, 614 雲水槍 富爾克, 1895 毒尾暗殺者, 1920 衰退樹妖, 1963 希拉狄哈魔石精, 1942 卡瑪普阿, 1392 原初的勇猛, 1293 龍蜥蜴, 1960 陰沉的傭兵). For each one, Level.Object equals `base.bnpcBaseId`. 4 ENpc rows matched ENpcResident Singular (1005185 盧恩族商人, 1005186 杜斯瑪伽, 1005187/1005188 海盜的手下). The REF id 1813 for QB65 was confirmed in `data/original-client/quest-battles/65.json`.
- Values cited: each row carries evidenceTier, evidencePaths and labels (MEASURED/REF/INFERRED/改編/OPEN). Monster level is labelled REF (Sapphire) with "no TC source". Action owner and timing are left UNKNOWN. Nothing invented was found.
- Checker asserts real things: it cross-checks QuestBattle fields and params, TerritoryType->CFC->QB, PopRange start rows, Level territory/type/position/object and BNpcName text. The selftest has 6 structural mutations.
- STATUS.md: honest. It says check_enemy_names.py, .NET, the game and the suites were not run. Counts are consistent: 346 enemies = 322 candidate + 24 open. Across enemies and allies there are 29 open rows in total, the extra 5 being allies.

## Nits (non-blocking)
- The selftest mutates only the structural layer. A mutation against `tc_checks` (e.g. a changed displayNameTC) would prove the sheet gate fails as well.
- After registration, the integrator must run `tools/job_audit/check_enemy_names.py`, as STATUS says.
