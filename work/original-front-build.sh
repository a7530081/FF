#!/bin/sh
# Offline incremental build. Never use a previous DLL after a failed build.
cd "$(dirname "$0")/.." || exit 1
export DOTNET_CLI_HOME="$PWD/work/engine_route/dotnet-home" NUGET_PACKAGES="$PWD/work/engine_route/nuget" MSBuildEnableWorkloadResolver=false
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true
OUT=work/original-front-build
LOG="$OUT/last-build.log"
DLL="$OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll"
mkdir -p "$OUT" || exit 1
work/engine_route/dotnet/dotnet.exe build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj -c Release --artifacts-path "$OUT" -m:1 -p:BuildInParallel=false --source "$NUGET_PACKAGES" -p:NuGetAudit=false --disable-build-servers -p:UseSharedCompilation=false -nologo -v:quiet > "$LOG" 2>&1
RC=$?
if [ "$RC" -ne 0 ]; then tail -40 "$LOG"; echo "BUILD FAILED exit $RC (see $LOG)"; exit "$RC"; fi
if [ ! -f "$DLL" ]; then echo "BUILD FAILED (missing output)"; exit 1; fi
echo "BUILD OK"
if [ "$1" = test ]; then
    work/engine_route/dotnet/dotnet.exe "$DLL" --project-root "$PWD" --self-test > "$OUT/last-selftest.log" 2>&1
    RC=$?
    tail -40 "$OUT/last-selftest.log"
    exit "$RC"
fi
