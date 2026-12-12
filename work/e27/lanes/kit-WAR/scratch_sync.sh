#!/bin/sh
# scratch only: regenerate stage, copy into the scratch root, build, run the checks. usage: scratch_sync.sh <scratch dir> [args via env]
R=/d/Download/remake; S=$1; L=$R/work/e27/lanes/kit-WAR
PY=$R/work/original-client-study/venv/Scripts/python.exe
$PY -I -B -X utf8 $L/build_kit_war.py $R $S/stage || exit 1
cp -r $L/stage-src/src/. $S/root/src/; cp -r $L/stage-src/tests/. $S/root/tests/; cp -r $S/stage/data/. $S/root/data/
export DOTNET_CLI_HOME=$R/work/engine_route/dotnet-home NUGET_PACKAGES=$R/work/engine_route/nuget MSBuildEnableWorkloadResolver=false DOTNET_ROOT=$R/work/engine_route/dotnet
cd $S/root/tests/Reimagined.WarKit.Checks && $R/work/engine_route/dotnet/dotnet build -c Debug --artifacts-path $S/art2 -v q 2>&1 | grep -E "error|warn" | head -20
E28_JOBS_DIR=$S/root/data/jobs $R/work/engine_route/dotnet/dotnet $S/art2/bin/Reimagined.WarKit.Checks/debug/Reimagined.WarKit.Checks.dll $S/root "$2"
