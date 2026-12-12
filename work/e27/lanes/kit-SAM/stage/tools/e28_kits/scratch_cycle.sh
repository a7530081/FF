#!/bin/sh
# scratch cycle: rebuild data, resync overlay + test project into the scratch repo copy, build, run. usage: scratch_cycle.sh <scratch dir>
R0=/d/Download/remake; S="$1"; R=$S/repo; L=$R0/work/e27/lanes/kit-SAM/stage
if [ -z "$NOBUILD" ]; then cd $R0 && $R0/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 $L/tools/e28_kits/build_sam_kit.py . $R/data/jobs/e28-kits/SAM || exit 1; fi
K=$R/data/jobs/e28-kits/SAM; J=$R/data/jobs
cp $K/curated/sam.json $K/curated/sam.kit.json $J/curated/; cp $K/strategies/sam.json $J/strategies/; cp $K/spec-rotations/sam.json $J/spec-rotations/; cp $K/catalog.sam.json $J/e28-sam-catalog.json
$L/tools/e28_kits/scratch_build.sh $S
cd $R && timeout 550 $R0/work/engine_route/dotnet/dotnet.exe $S/art/bin/Reimagined.SamKit.Checks/debug/Reimagined.SamKit.Checks.dll $R $S/result.json > $S/run.log 2>&1
echo "exit $?" >> $S/run.log
