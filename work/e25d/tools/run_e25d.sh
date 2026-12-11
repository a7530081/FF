#!/bin/sh
# E25-D pipeline (offline, re-runnable). Order matters: bindings -> spawn groups -> small gaps -> generator -> coverage -> name checks.
cd /d/Download/remake
P=work/original-client-study/venv/Scripts/python.exe
set -e
$P -X utf8 -B work/e25d/tools/kill_evidence.py
$P -X utf8 -B work/e25d/tools/apply_kill_bindings.py
$P -X utf8 -B work/e25d/tools/spawn_groups_e25d.py
$P -X utf8 -B work/e25d/tools/small_gaps_e25d.py
$P -X utf8 -B work/e25d/tools/build_playable_e25d.py D:/Download/remake/work/e25d/out/gen > work/e25d/out/gen.log 2>&1
# install the E25-D generator files nothing in the front loads (atomic); playable.json is only compared, never rewritten here
$P -X utf8 -B -c "
import shutil, os, json
G='work/e25d/out/gen/'; Q='data/original-client/quests/'
print('generated playable.json equals installed:', json.load(open(G+'playable.json', encoding='utf-8')) == json.load(open(Q+'playable.json', encoding='utf-8')))
for s, d in (('data-ready.json', 'data-ready-e25d.json'), ('definitions.json', 'definitions-e25d.json'), ('playable-blocked.json', 'playable-blocked-e25d.json'), ('playable-before-after.json', 'playable-before-after-e25d.json')):
    shutil.copy2(G + s, Q + d + '.tmp'); os.replace(Q + d + '.tmp', Q + d)
"
E25C_PLAYABLE=data/original-client/quests/playable.json E25C_GEN=D:/Download/remake/work/e25d/out/gen E25C_COV_OUT=D:/Download/remake/work/e25d/out/coverage-raw.json \
  E25C_COV_MD=D:/Download/remake/work/e25d/out/coverage-raw.md $P -X utf8 -B work/e25c/tools/quest_coverage_e25c.py > work/e25d/out/coverage-raw.log
$P -X utf8 -B work/e25d/tools/coverage_e25d.py
$P -X utf8 -B work/e25d/tools/check_e25d_names.py
$P -X utf8 -B work/e25c/tools/check_e25c_names.py
