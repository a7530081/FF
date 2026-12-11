#!/bin/sh
# E13 suite runner (E11 + Items.Checks + Quests.Checks): usage run-suites.sh <outdir> [dotnet|python|all]
# Builds and runs every .NET suite, JobSim goldens, OriginalFront self-test, python tests. Logs in <outdir>/logs.
ROOT=/d/Download/remake
cd $ROOT
OUT=${1:-work/e13/suites}; WHAT=${2:-all}; mkdir -p $OUT/logs
R=$ROOT/work/engine_route
export DOTNET_CLI_HOME=$R/dotnet-home NUGET_PACKAGES=$R/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
# E10 ran Server.Checks with the long story walk skipped (it is a 30+ min walk); same here
export FFXIV_SERVER_CHECKS_SKIP_WALK=1 PYTHONIOENCODING=utf-8
# E11: the HTTP host checks default to src/Reimagined.Server/bin/Release (stale); use this build
export FFXIV_SERVER_TEST_DLL=$ROOT/$OUT/bin/Reimagined.Server/release/Reimagined.Server.dll
D=$R/dotnet/dotnet.exe
PY=$ROOT/work/original-client-study/venv/Scripts/python.exe
S=$OUT/logs/summary.txt
: > $S
if [ "$WHAT" != python ]; then
for p in Combat Runs Domain JobEngine JobQuests Server; do
  $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
done
$D build tests/Reimagined.JobSim/Reimagined.JobSim.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-JobSim.log 2>&1 || echo "BUILD FAIL JobSim" >> $S
$D build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-OriginalFront.log 2>&1 || echo "BUILD FAIL OriginalFront" >> $S
for p in Combat Runs JobEngine JobQuests; do
  timeout 2400 $D $OUT/bin/Reimagined.$p.Checks/release/Reimagined.$p.Checks.dll "$ROOT" > $OUT/logs/run-$p.log 2>&1; echo "$p exit $?" >> $S
done
timeout 1200 $D $OUT/bin/Reimagined.Domain.Checks/release/Reimagined.Domain.Checks.dll $OUT/logs/domain-checks.json > $OUT/logs/run-Domain.log 2>&1; echo "Domain exit $?" >> $S
timeout 3600 $D $OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $OUT/logs/run-Server.log 2>&1; echo "Server exit $?" >> $S
J=$OUT/bin/Reimagined.JobSim/release/Reimagined.JobSim.dll
timeout 3600 $D $J golden "$ROOT" $OUT/logs/golden.txt > $OUT/logs/run-golden.log 2>&1; echo "golden exit $?" >> $S
for m in rotation roles starters; do timeout 1800 $D $J $m "$ROOT" > $OUT/logs/run-$m.log 2>&1; echo "$m exit $?" >> $S; done
# E13: lane check projects (items, quests). Their saves go to a scratch dir under work/e13 (path keeps the lane name the guard asks for)
for p in Items Quests; do
  [ -f tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj ] || continue
  $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
done
mkdir -p $ROOT/work/e13/tmp/lane-items $ROOT/work/e13/tmp/lane-events
[ -f $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll ] && { REIMAGINED_ITEMS_TMP=$ROOT/work/e13/tmp/lane-items/ timeout 1200 $D $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll > $OUT/logs/run-Items.log 2>&1; echo "Items exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll ] && { REIMAGINED_QUESTS_TMP=$ROOT/work/e13/tmp/lane-events/ timeout 1200 $D $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll > $OUT/logs/run-Quests.log 2>&1; echo "Quests exit $?" >> $S; }
timeout 1800 $D $OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll --self-test --project-root "$ROOT" > $OUT/logs/run-selftest.log 2>&1; echo "selftest exit $?" >> $S
fi
if [ "$WHAT" != dotnet ]; then
cd $ROOT/work/original-client-run
for t in test_*.py; do
  timeout 1800 $PY -B $t > $ROOT/$OUT/logs/py-$t.log 2>&1; echo "$t exit $?" >> $ROOT/$S
done
cd $ROOT
fi
echo done >> $S
