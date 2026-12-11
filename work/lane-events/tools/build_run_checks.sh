#!/bin/sh
# Assemble the isolated build copy under work/lane-events/build and run the .NET checks. Never touches live src/.
set -e
cd "$(dirname "$0")/.."
B=build
rm -rf $B/src/Reimagined.Runs $B/src/Reimagined.OriginalFront $B/tests
mkdir -p $B/src/Reimagined.OriginalFront $B/tests/Reimagined.Quests.Checks
cp -r ../../src/Reimagined.Runs $B/src/ && rm -rf $B/src/Reimagined.Runs/bin $B/src/Reimagined.Runs/obj
cp ../lane-items/changed/src/Reimagined.Runs/*.cs $B/src/Reimagined.Runs/
cp ../lane-items/changed/src/Reimagined.OriginalFront/InventoryHost.cs $B/src/Reimagined.OriginalFront/
cp changed/src/Reimagined.Runs/*.cs $B/src/Reimagined.Runs/
cp changed/src/Reimagined.OriginalFront/QuestHost.cs $B/src/Reimagined.OriginalFront/
cp changed/tests/Reimagined.Quests.Checks/* $B/tests/Reimagined.Quests.Checks/
export DOTNET_CLI_HOME="$(pwd)/$B/dotnet-home" DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 TMP="$(pwd)/$B/tmp" TEMP="$(pwd)/$B/tmp"
cd $B/tests/Reimagined.Quests.Checks
../../../../engine_route/dotnet/dotnet.exe build -nodeReuse:false -p:UseSharedCompilation=false -c Release -v q 2>&1 | grep -E "error|Warn|Error" || true
../../../../engine_route/dotnet/dotnet.exe bin/Release/net8.0/Reimagined.Quests.Checks.dll
