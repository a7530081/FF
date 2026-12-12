# HOOKS for the integrator (xdef-hw-3). The patch adds 37 NEW files and edits nothing.

1. Apply (after blk-npcs-hw, which supplies the NPC tables; the checker also passes without it):
   `git apply work/e27/lanes/blk-npcs-hw/0001-e27-blk-npcs-hw.patch && git apply work/e27/lanes/xdef-hw-3/0001-e28-xdef-hw-3.patch`
2. Verify:
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/quests/e28_xdef_hw_3/check.py` (expect `0 problem(s)`; without blk-npcs-hw it prints `info: skipped: NPC table cross-check`)
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/quests/e28_xdef_hw_3/test_check.py` (expect `19 checks passed`)
3. No code hook and no switch: nothing reads `data/original-client/quests/e28-xdef-hw-3/`. A consumer loads `register.json` (schema `e28-xdef-register/1`, `quests[]`, `complete[]`, `open[]`) and then `<id>.json` (schema `e28-xdef-quest/1`).
   One-line consumer sketch (python): `for q in json.load(open(D+'register.json'))['quests']: d = json.load(open(D+q['file']))`.
4. Do NOT also merge another lane's file into `data/original-client/quests/e28-xdef-hw-3/`; the folder is owned by this lane. No `npcs/*.json` is in this patch (blk-npcs-hw owns them).
5. Step vocabulary is the definitions-e25d one plus `instance-result` and `quest-battle-result` (the result half of a duty/quest battle, pseudo listener 5020000); a seq 255 step with an event-object target is a report on that object (67204 interact-eobj, 67202 investigate).
