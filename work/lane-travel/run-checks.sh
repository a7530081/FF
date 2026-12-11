#!/bin/bash
# Assemble the isolated build copy under work/lane-travel/build and run the travel checks there. Never touches the live src/ or tests/ trees.
# Every copy destination is inside work/lane-travel. The project's own SDK (work/engine_route/dotnet) is used read-only.
set -e
LANE="$(cd "$(dirname "$0")" && pwd)"
case "$LANE" in */work/lane-travel) ;; *) echo "not inside work/lane-travel: $LANE"; exit 2;; esac
ROOT="$(cd "$LANE/../.." && pwd)"
B="$LANE/build"
rm -rf "$B/src" "$B/tests"
mkdir -p "$B/src/Reimagined.Runs" "$B/src/Reimagined.OriginalFront" "$B/tests/Reimagined.Travel.Checks" "$B/tmp"
cp "$ROOT"/src/Reimagined.Runs/*.cs "$ROOT"/src/Reimagined.Runs/Reimagined.Runs.csproj "$B/src/Reimagined.Runs/"
# events lane (not merged in the live tree when this was written): only files that the live tree lacks or that this lane replaces
for f in ClientQuests.cs RunService.Quests.cs ShopCatalog.cs; do cp "$ROOT/work/lane-events/changed/src/Reimagined.Runs/$f" "$B/src/Reimagined.Runs/"; done
cp "$LANE"/changed/src/Reimagined.Runs/*.cs "$B/src/Reimagined.Runs/"          # State.cs (events State.cs + ClientTravel), ClientTravel.cs, RunService.Travel.cs
cp "$LANE"/changed/src/Reimagined.OriginalFront/TravelHost.cs "$B/src/Reimagined.OriginalFront/"
cp "$LANE"/changed/tests/Reimagined.Travel.Checks/* "$B/tests/Reimagined.Travel.Checks/"
export DOTNET_CLI_HOME="$B/dotnet-home" DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 TMP="$B/tmp" TEMP="$B/tmp"
DN="$ROOT/work/engine_route/dotnet/dotnet.exe"
cd "$B/tests/Reimagined.Travel.Checks"
"$DN" build -nodeReuse:false -p:UseSharedCompilation=false -c Release -v q 2>&1 | grep -E "error|warn" | sort -u || true
"$DN" bin/Release/net8.0/Reimagined.Travel.Checks.dll
