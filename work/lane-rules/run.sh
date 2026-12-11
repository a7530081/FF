#!/bin/sh
# usage: run.sh <outdir-name>  -> builds and runs all suites in the lane copy; logs in $OUT/logs
cd /d/Download/remake/work/lane-rules
OUT=${1:-build-base}; mkdir -p $OUT/logs
R=/d/Download/remake/work/engine_route
export DOTNET_CLI_HOME=$R/dotnet-home NUGET_PACKAGES=$R/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
D=$R/dotnet/dotnet.exe
: > $OUT/logs/summary.txt
for p in Combat Runs JobEngine; do
  $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $OUT/logs/summary.txt
done
$D build tests/Reimagined.JobSim/Reimagined.JobSim.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-JobSim.log 2>&1 || echo "BUILD FAIL JobSim" >> $OUT/logs/summary.txt
for p in Combat Runs JobEngine; do
  dll=$OUT/bin/Reimagined.$p.Checks/release/Reimagined.$p.Checks.dll
  timeout 1800 $D $dll "$PWD" > $OUT/logs/run-$p.log 2>&1; echo "$p exit $?" >> $OUT/logs/summary.txt
done
J=$OUT/bin/Reimagined.JobSim/release/Reimagined.JobSim.dll
$D $J golden "$PWD" $OUT/logs/golden.txt > $OUT/logs/run-golden.log 2>&1; echo "golden exit $?" >> $OUT/logs/summary.txt
for m in rotation roles starters; do $D $J $m "$PWD" > $OUT/logs/run-$m.log 2>&1; echo "$m exit $?" >> $OUT/logs/summary.txt; done
cp evidence/jobs/rotation-golden-thm-blm.txt $OUT/logs/rotation-actual.txt; cp evidence/jobs/rotation-golden-roles.txt $OUT/logs/roles-actual.txt; cp evidence/jobs/rotation-golden-starters.txt $OUT/logs/starters-actual.txt
echo done >> $OUT/logs/summary.txt
