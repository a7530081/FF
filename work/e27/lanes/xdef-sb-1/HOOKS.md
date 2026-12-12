# xdef-sb-1 hooks (one line each, in order; the patch adds new files only, nothing existing is edited)

1. `git apply work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch`  (first: every `npcTable.status = ok` claim in the definitions assumes these NPC tables are in the tree)
2. `git apply work/e27/lanes/xdef-sb-1/xdef-sb-1.patch`  (85 new files under `data/original-client/quests/e28-xdef-sb-1/`)
3. `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e28-xdef-sb-1/check.py`  (exit 0 = consistent; the NPC-table cross-check runs per territory only when `data/original-client/npcs/<T>.json` exists)
4. `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e28-xdef-sb-1/test_check.py`  (16 planted mistakes, all caught when step 1 is applied; 13 without the NPC tables)
5. Not registered: nothing reads the folder. To open one quest later copy its steps into playable.json and `scenes/<id>.json` to `quests/scenes/<id>.json` after its `definition.gates` (zone conversion) and `closedCapabilities` are served and its open items are closed.
6. Superseded: `data/original-client/quests/e27-x-sb-1/` (drafts, scene maps, inventory). Both folders are inert and can coexist (no file collision); prefer this one for the 41 ids.
7. Served capabilities are read from event_flow.py `SUPPORTED_CAPABILITIES` (front). The rules side (ClientQuests.cs) now also lists `quest-var-sync` (switch-gated, writer change); recorded in register `rulesOnlyCapabilities`, so a later front/rules change makes `check.py` flag a stale register: rerun the builder.
