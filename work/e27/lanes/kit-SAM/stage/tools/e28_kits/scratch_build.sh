#!/bin/sh
# scratch verification helper: sync lane stage into the scratch repo copy and build/run. usage: scratch_build.sh <scratch dir> [run]
R0=/d/Download/remake; S="$1"; R=$S/repo
cp $R0/work/e27/lanes/kit-SAM/stage/src/Reimagined.Combat/SamuraiGauges.cs $R/src/Reimagined.Combat/
rm -rf $R/tests/Reimagined.SamKit.Checks; cp -r $R0/work/e27/lanes/kit-SAM/stage/tests/Reimagined.SamKit.Checks $R/tests/
export DOTNET_CLI_HOME=$R0/work/engine_route/dotnet-home NUGET_PACKAGES=$R0/work/engine_route/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
cd $R && $R0/work/engine_route/dotnet/dotnet.exe build tests/Reimagined.SamKit.Checks --artifacts-path $S/art -v q 2>&1 | grep -E "error|成功|失敗" | sort -u | head -30
[ "$2" = run ] && $R0/work/engine_route/dotnet/dotnet.exe $S/art/bin/Reimagined.SamKit.Checks/debug/Reimagined.SamKit.Checks.dll $R $S/result.json
