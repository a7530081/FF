#!/bin/sh
# Compile the whole OriginalFront project in an isolated copy: live src + items lane + events lane + the composed Program.cs hunks.
# Everything is written under work/lane-events/build/full. Never touches live src/.
set -e
cd "$(dirname "$0")/.."
F=build/full
rm -rf $F && mkdir -p $F
cp -r ../../src $F/src
find $F/src -type d \( -name bin -o -name obj \) -prune -exec rm -rf {} +
cp ../lane-items/changed/src/Reimagined.Runs/*.cs $F/src/Reimagined.Runs/
cp ../lane-items/changed/src/Reimagined.OriginalFront/InventoryHost.cs $F/src/Reimagined.OriginalFront/
cp changed/src/Reimagined.Runs/*.cs $F/src/Reimagined.Runs/
cp changed/src/Reimagined.OriginalFront/QuestHost.cs $F/src/Reimagined.OriginalFront/
cp build/patched/after-items/Program.cs $F/src/Reimagined.OriginalFront/Program.cs
export DOTNET_CLI_HOME="$(pwd)/build/dotnet-home" DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 TMP="$(pwd)/build/tmp" TEMP="$(pwd)/build/tmp"
cd $F/src/Reimagined.OriginalFront
../../../../../engine_route/dotnet/dotnet.exe build -nodeReuse:false -p:UseSharedCompilation=false -c Release -v q 2>&1 | grep -E "error|warn|Warn|Error|Elapsed|經過" | head -20 || true
