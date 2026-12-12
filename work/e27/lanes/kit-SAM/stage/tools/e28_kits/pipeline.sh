#!/bin/sh
# final pipeline: patch -> clean-room (records openers) -> builder with oracle -> patch -> clean-room. usage: pipeline.sh <scratch dir>
R0=/d/Download/remake; S="$1"; W=$R0/work/e27/lanes/kit-SAM; T=$W/stage/tools/e28_kits; PY="$R0/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8"
cd $R0
$PY $T/build_sam_kit.py . $W/stage/data/jobs/e28-kits/SAM && $PY $T/make_patch.py $W/stage $W/kit-SAM.patch && git apply --check $W/kit-SAM.patch || exit 1
sh $T/cleanroom.sh $S; cp $S/result-clean.json $S/result-pass1.json; cp $S/run-clean.log $S/run-pass1.log
$PY $T/build_sam_kit.py . $W/stage/data/jobs/e28-kits/SAM $S/result-pass1.json && $PY $T/make_patch.py $W/stage $W/kit-SAM.patch && git apply --check $W/kit-SAM.patch || exit 1
sh $T/cleanroom.sh $S
echo finished
