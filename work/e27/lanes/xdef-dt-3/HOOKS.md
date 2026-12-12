# HOOKS for the integrator (xdef-dt-3). The patch adds 85 NEW files and edits nothing.

1. Apply AFTER blk-npcs-dt (its NPC tables are what every npcTable presence claim in the definitions refers to):
   `git apply work/e27/lanes/blk-npcs-dt/blk-npcs-dt.patch && git apply work/e27/lanes/xdef-dt-3/0001-e28-xdef-dt-3.patch`
2. Verify (expect `0 problems`; without blk-npcs-dt the checker reports NPC-table problems by design):
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e28-xdef-dt-3/check.py`
   `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e28-xdef-dt-3/test_check.py` (expect `test_check: 0 failures`)
   Before blk-npcs-dt is merged, pass an overlay root: `... check.py <repo root> --npcs <dir containing data/original-client/npcs from the applied blk-npcs-dt patch>`.
3. No code hook, no switch: nothing reads `data/original-client/quests/e28-xdef-dt-3/` (register.json `registered=false enabled=false live=false`).
   Consumer sketch: `for q in json.load(open(D+'register.json'))['quests']: d = json.load(open(D+q['file']))`; scene maps in `scenes/<id>.json`.
4. Do not merge another lane's file into this folder. x-dt-3's `e27-x-dt-3` inventory and its 12 drafts are superseded by these files; do not load both.
