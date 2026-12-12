#!/bin/sh
# clean-room replay: fresh copies of src + data/jobs, git apply the PATCH FILE, apply hooks, build, run. usage: cleanroom.sh <scratch dir>
R0=/d/Download/remake; S="$1"; C=$S/clean; L=$R0/work/e27/lanes/kit-SAM
rm -rf $C; mkdir -p $C/src $C/data; cp -r $R0/src/Reimagined.Combat $R0/src/Reimagined.Runs $R0/src/Reimagined.Geometry $C/src/; cp -r $R0/data/jobs $C/data/
cd $C && git apply $L/kit-SAM.patch || { echo PATCH-APPLY-FAILED; exit 1; }
$R0/work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28_kits/apply_sam_hooks.py $C || exit 1
export DOTNET_CLI_HOME=$R0/work/engine_route/dotnet-home NUGET_PACKAGES=$R0/work/engine_route/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
$R0/work/engine_route/dotnet/dotnet.exe build tests/Reimagined.SamKit.Checks --artifacts-path $S/art3 -v q 2>&1 | grep -E "error|成功|失敗" | sort -u | head
timeout 580 $R0/work/engine_route/dotnet/dotnet.exe $S/art3/bin/Reimagined.SamKit.Checks/debug/Reimagined.SamKit.Checks.dll $C $S/result-clean.json > $S/run-clean.log 2>&1
echo "exit $?" >> $S/run-clean.log
