#!/bin/sh
# usage: run.sh label n [extra env assignments via env]
cd /d/Download/remake/tests/Reimagined.Server.Checks
export DOTNET_CLI_HOME=/d/Download/remake/work/engine_route/dotnet-home NUGET_PACKAGES=/d/Download/remake/work/engine_route/nuget MSBuildEnableWorkloadResolver=false
B=../../work/e10/story-check-build/bin
L=/d/Download/remake/work/e10/story-check/logs; mkdir -p $L
i=$2
FFXIV_SERVER_TEST_DLL=$PWD/$B/Reimagined.Server/release/Reimagined.Server.dll FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY=1 FFXIV_SERVER_CHECKS_ONLY_STORY=1 \
 timeout 4500 ../../work/engine_route/dotnet/dotnet.exe $B/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $L/$1-$i.log 2>&1
echo "$1-$i exit $?" >> $L/summary.txt
