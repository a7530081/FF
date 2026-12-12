#!/bin/sh
# E14 suite runner (E13 + Travel.Checks + travel data check): usage run-suites.sh <outdir> [dotnet|python|all]
# Builds and runs every .NET suite, JobSim goldens, OriginalFront self-test, python tests. Logs in <outdir>/logs.
ROOT=/d/Download/remake
cd $ROOT
OUT=${1:-work/e14/suites}; WHAT=${2:-all}; mkdir -p $OUT/logs
R=$ROOT/work/engine_route
export DOTNET_CLI_HOME=$R/dotnet-home NUGET_PACKAGES=$R/nuget MSBuildEnableWorkloadResolver=false DOTNET_NOLOGO=1
# E10 ran Server.Checks with the long story walk skipped (it is a 30+ min walk); same here
export FFXIV_SERVER_CHECKS_SKIP_WALK=1 PYTHONIOENCODING=utf-8
# E26-intro: the suites assert the default (switch off) state; a switch left set in the calling shell must not reach them (the intro checks set it themselves)
unset OF_QUEST_INTRO OF_QUEST_INTRO_FADE_FLAGS OF_QUEST_INTRO_TRADE_AID
# E26-testplay: same for the trial-quest and scene-probe switches (their checks set them themselves)
unset OF_QUEST_TRIAL OF_SCENE_PROBE
# E26-cutflags: same for the per-scene flag table and the deferred opening exit (their checks set them themselves)
unset OF_QUEST_SCENE_FLAGS OF_OPENING_EXIT
# E26-ranges: the range / room switches are off in every suite; the checks set them themselves
unset OF_QUEST_RANGE OF_QUEST_RANGE_FALLBACK OF_ROOM_WARP OF_ROOM_WARP_COND OF_ROOM_WARP_NPC OF_ROOM_WARP_SPAWN OF_ROOM_WARP_SPAWN_HANDLER OF_NPC_EOBJ_BYTE2
# E26-stations: the station trial switches are off in every suite; the checks set them themselves
unset OF_QUEST_EOBJ OF_QUEST_EOBJ_CAST OF_QUEST_EOBJ_SPAWN OF_QUEST_EOBJ_SPAWN_HANDLER OF_QUEST_BATTLE OF_QUEST_EVENT_ENEMIES OF_QUEST_EMOTE
# E26-duty: the duty wire tokens and the opening rescue override are off in every suite; the checks set them themselves
unset OF_DUTY_WIRE OF_DUTY_FINDER_STATES OF_DUTY_FINDER_TIMEOUT_S OF_OPENING_TESTAID_EXIT
# E26-fix: the opening no-exit guard switch and the intro yield release time are off in every suite; the checks set them themselves
unset OF_OPENING_NO_EXIT OF_QUEST_INTRO_YIELD_RELEASE_S
# E26-hittiming: the hit timing / EffectResultBasic / cast bar switches are off in every suite; the checks set them themselves
unset OF_HIT_TMB OF_HIT_TMB_CAP_S OF_HIT_TMB_MIN_S OF_HIT_RESULT OF_MOB_CASTBAR OF_MOB_CASTBAR_CUT_S
# E26-enter: the opening 506 answer mode and the zone-line rescue are unset in every suite (E26-live2: unset OF_OPENING_ENTER = arg, the
# MEASURED-live default); test_opening_enter.py / test_e26_live2.py set them themselves. E26-live2: the director arg switch is off too.
unset OF_OPENING_ENTER OF_OPENING_SEQ OF_OPENING_SCENE1_FLAGS OF_ZONELINE_RESCUE OF_ZONELINE_RESCUE_S OF_ZONELINE_RESCUE_MODE OF_DUTY_ENTER_ARG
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
for p in Items Quests Travel Duty Store IntroTour QuestTrial QuestRange RoomWarp StationTrial; do   # E16: + Duty (lane-duty merge); E21: + Store (lane-store-impl merge); E26-intro: + IntroTour; E26-testplay: + QuestTrial; E26-ranges: + QuestRange, RoomWarp; E26-stations: + StationTrial
  [ -f tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj ] || continue
  $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
done
mkdir -p $ROOT/work/e14/tmp/lane-items $ROOT/work/e14/tmp/lane-events $ROOT/work/e14/tmp/lane-travel
[ -f $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll ] && { REIMAGINED_ITEMS_TMP=$ROOT/work/e14/tmp/lane-items/ timeout 1200 $D $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll > $OUT/logs/run-Items.log 2>&1; echo "Items exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll ] && { REIMAGINED_QUESTS_TMP=$ROOT/work/e14/tmp/lane-events/ timeout 1200 $D $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll > $OUT/logs/run-Quests.log 2>&1; echo "Quests exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll ] && { REIMAGINED_TRAVEL_TMP=$ROOT/work/e14/tmp/lane-travel/ timeout 1200 $D $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll > $OUT/logs/run-Travel.log 2>&1; echo "Travel exit $?" >> $S; }
mkdir -p $ROOT/work/e16/tmp/duty
[ -f $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll ] && { REIMAGINED_DUTY_TMP=$ROOT/work/e16/tmp/duty timeout 1200 $D $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll > $OUT/logs/run-Duty.log 2>&1; echo "Duty exit $?" >> $S; }
mkdir -p $ROOT/work/e21/tmp/lane-store-impl
[ -f $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll ] && { REIMAGINED_STORE_TMP=$ROOT/work/e21/tmp/lane-store-impl/ REIMAGINED_STORE_DATA=$ROOT/data/original-client/store/catalogue.json timeout 1200 $D $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll "$ROOT" > $OUT/logs/run-Store.log 2>&1; echo "Store exit $?" >> $S; }   # E21
mkdir -p $ROOT/work/e26/tmp/intro-checks
[ -f $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll ] && { REIMAGINED_INTRO_TMP=$ROOT/work/e26/tmp/intro-checks timeout 1200 $D $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll "$ROOT" > $OUT/logs/run-IntroTour.log 2>&1; echo "IntroTour exit $?" >> $S; }   # E26-intro
mkdir -p $ROOT/work/e26/tmp/trial-checks
[ -f $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll ] && { REIMAGINED_TRIAL_TMP=$ROOT/work/e26/tmp/trial-checks timeout 1200 $D $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll "$ROOT" > $OUT/logs/run-QuestTrial.log 2>&1; echo "QuestTrial exit $?" >> $S; }   # E26-testplay
[ -f $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll ] && { REIMAGINED_RANGE_TMP=$ROOT/work/e26/tmp/range-checks timeout 1200 $D $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll "$ROOT" > $OUT/logs/run-QuestRange.log 2>&1; echo "QuestRange exit $?" >> $S; }   # E26-ranges
[ -f $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll ] && { timeout 1200 $D $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll "$ROOT" > $OUT/logs/run-RoomWarp.log 2>&1; echo "RoomWarp exit $?" >> $S; }   # E26-ranges
mkdir -p $ROOT/work/e26/tmp/station-checks
[ -f $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll ] && { REIMAGINED_STATION_TMP=$ROOT/work/e26/tmp/station-checks timeout 1200 $D $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll "$ROOT" > $OUT/logs/run-StationTrial.log 2>&1; echo "StationTrial exit $?" >> $S; }   # E26-stations
timeout 1800 $D $OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll --self-test --project-root "$ROOT" > $OUT/logs/run-selftest.log 2>&1; echo "selftest exit $?" >> $S
fi
if [ "$WHAT" != dotnet ]; then
cd $ROOT/work/original-client-run
for t in test_*.py; do
  timeout 1800 $PY -B $t > $ROOT/$OUT/logs/py-$t.log 2>&1; echo "$t exit $?" >> $ROOT/$S
done
cd $ROOT
timeout 600 $PY -B tools/original-client/travel/check_travel_data.py > $OUT/logs/py-check_travel_data.log 2>&1; echo "check_travel_data exit $?" >> $S
timeout 600 $PY -B tools/check_duty_data.py > $OUT/logs/py-check_duty_data.log 2>&1; echo "check_duty_data exit $?" >> $S   # E16 lane-duty merge
fi
echo done >> $S
