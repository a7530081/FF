#!/bin/sh
cd /d/Download/remake/work/lane-rules
OUT=${1:-build-combat}; mkdir -p $OUT/logs
R=/d/Download/remake/work/engine_route
export DOTNET_CLI_HOME=$R/dotnet-home NUGET_PACKAGES=$R/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
D=$R/dotnet/dotnet.exe
$D build tests/Reimagined.Combat.Checks/Reimagined.Combat.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-Combat.log 2>&1 || { echo BUILD FAIL; tail -30 $OUT/logs/build-Combat.log; exit 1; }
timeout 1800 $D $OUT/bin/Reimagined.Combat.Checks/release/Reimagined.Combat.Checks.dll "$PWD" > $OUT/logs/run-Combat.log 2>&1; echo "exit $?"
grep -E "^FAIL" $OUT/logs/run-Combat.log | cut -c1-600; grep -c "^PASS" $OUT/logs/run-Combat.log
