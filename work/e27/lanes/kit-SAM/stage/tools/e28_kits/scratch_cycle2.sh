#!/bin/sh
# two-pass: first run records the openers, second pass builds the data with oracle openers and re-runs. usage: scratch_cycle2.sh <scratch dir>
S="$1"; L=/d/Download/remake/work/e27/lanes/kit-SAM/stage/tools/e28_kits
$L/scratch_cycle.sh $S; cp $S/run.log $S/run-pass1.log; cp $S/result.json $S/result-pass1.json
R0=/d/Download/remake; cd $R0 && $R0/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 $L/build_sam_kit.py . $S/repo/data/jobs/e28-kits/SAM $S/result-pass1.json
NOBUILD=1 $L/scratch_cycle.sh $S
