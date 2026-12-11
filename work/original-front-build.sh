#!/bin/sh
# build the original-client bridge into work/original-front-build (never the default Release output) and optionally self-test
# E16: fails on dotnet's own exit code (E15 ran a stale DLL because only " error " lines were grepped)
cd /d/Download/remake
export DOTNET_CLI_HOME=$PWD/work/engine_route/dotnet-home NUGET_PACKAGES=$PWD/work/engine_route/nuget MSBuildEnableWorkloadResolver=false
LOG=work/original-front-build/last-build.log
mkdir -p work/original-front-build
work/engine_route/dotnet/dotnet.exe build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj -c Release --artifacts-path work/original-front-build -m:1 -p:BuildInParallel=false > $LOG 2>&1
RC=$?
grep -E "error|warning CS" $LOG | sort -u | head -20
if [ $RC -ne 0 ]; then echo "BUILD FAILED exit $RC (see $LOG); the DLL in work/original-front-build is STALE"; exit $RC; fi
echo "BUILD OK"
[ "$1" = test ] && work/engine_route/dotnet/dotnet.exe work/original-front-build/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll --project-root "$PWD" --self-test 2>&1 | tail -40
exit 0
