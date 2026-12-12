# HOOKS xdef-shb-3 (data only, no code hook)

Order matters. All commands from the repo root. `PY=work/original-client-study/venv/Scripts/python.exe`

1. NPC tables (prerequisite), in this order:
   - `git apply work/e27/lanes/blk-npcs-ew/blk-npcs-ew.patch`
   - `git apply --exclude=data/original-client/npcs/621.json --exclude=data/original-client/npcs/813.json --exclude=data/original-client/npcs/815.json --exclude=data/original-client/npcs/817.json --exclude=data/original-client/npcs/819.json --exclude=data/original-client/npcs/820.json --exclude=data/original-client/npcs/844.json work/e27/lanes/blk-npcs-shb/blk-npcs-shb.patch`
   (the 7 excluded files are carried by both; blk-npcs-ew's are supersets, per blk-npcs-shb READY.md. Both commands verified in an empty scratch repo: 93 npc files.)
   Alternative (also measured 0 problems from check.py): `git apply work/e27/lanes/blk-npcs-shb/blk-npcs-shb.patch` alone, without ew;.
2. This lane: `git apply work/e27/lanes/xdef-shb-3/0001-e28-xdef-shb-3.patch`
3. Check (expect `0 problems`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-shb-3/check.py`
4. Tests (expect `0 failures`): `$PY -I -B -X utf8 data/original-client/quests/e28-xdef-shb-3/test_check.py`
5. Without step 1 check.py reports about 740 npcTable mismatches (measured: 743). Before step 1 run it as `check.py . --npcs <scratch dir holding the applied ew + shb tables>`.
6. If xdef-shb-2 / xdef-shb-1 / xdef-shb-4 patches are merged too: folders are separate (`e28-xdef-shb-N`), file names are quest ids, the slices are disjoint (69157..69298 here). Do NOT also merge work/e27/lanes/x-shb-3 as drafts: it defines none (inventory only); its `e27-x-shb-3/inventory.json` rows are superseded by these files.
7. Consumer hook (none exists today; nothing reads `data/original-client/quests/e28-xdef-shb-3`): when a quest of this folder is registered, copy `scenes/<id>.json` to `data/original-client/quests/scenes/<id>.json` (schema `original-client-quest-scenes/1`) and build its playable.json entry from `<id>.json` (`steps[]`, `issuer`, `receiver`, `capabilities`, `sceneDispatch`); `definition.open == []` and an empty `playGates` are the gates to look at (today no quest of this slice has empty playGates: every one touches an unserved territory or a closed capability).
8. check.py also reads (read-only) `work/world-evidence-pack/v2/research_missing_rules/aggro/sources/xivstats/website/static/data/BnpcPairsSimple.json` and `data/story/**`; it fails with a file error if the pair file is absent.
9. Builder constants if the capability set changes: the writer lane's switch-gated token `quest-var-sync` is ignored by builder and checker; any other new token in event_flow.SUPPORTED_CAPABILITIES / ClientQuests.FrontServedCapabilities must stay equal in both or builder and check.py stop.
