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
unset OF_QUEST_EOBJ OF_QUEST_EOBJ_CAST OF_QUEST_EOBJ_SPAWN OF_QUEST_EOBJ_SPAWN_HANDLER OF_QUEST_EOBJ_CARRIER OF_QUEST_BATTLE OF_QUEST_EVENT_ENEMIES OF_QUEST_EMOTE   # E27-eobj: + carrier sub-switch
# E26-duty: the duty wire tokens and the opening rescue override are off in every suite; the checks set them themselves
unset OF_DUTY_WIRE OF_DUTY_FINDER_STATES OF_DUTY_FINDER_TIMEOUT_S OF_OPENING_TESTAID_EXIT
# E26-fix: the opening no-exit guard switch and the intro yield release time are off in every suite; the checks set them themselves
unset OF_OPENING_NO_EXIT OF_QUEST_INTRO_YIELD_RELEASE_S
# E26-hittiming: the hit timing / EffectResultBasic / cast bar switches are off in every suite; the checks set them themselves
unset OF_HIT_TMB OF_HIT_TMB_CAP_S OF_HIT_TMB_MIN_S OF_HIT_RESULT OF_MOB_CASTBAR OF_MOB_CASTBAR_CUT_S
# E26-enter: the opening 506 answer mode and the zone-line rescue are unset in every suite (E26-live2: unset OF_OPENING_ENTER = arg, the
# MEASURED-live default); test_opening_enter.py / test_e26_live2.py set them themselves. E26-live2: the director arg switch is off too.
unset OF_OPENING_ENTER OF_OPENING_SEQ OF_OPENING_SCENE1_FLAGS OF_ZONELINE_RESCUE OF_ZONELINE_RESCUE_S OF_ZONELINE_RESCUE_MODE OF_DUTY_ENTER_ARG
# E28 quest-var-sync: the quest-variable switches are off in every suite (Play-Trial.cmd sets OF_QUEST_VARS=1); the checks set them themselves
unset OF_QUEST_VARS OF_QUEST_VARS_COMPLETE OF_QUEST_VARS_SEED OF_QUEST_VARS_ADVANCE OF_QUEST_VARS_RETALK OF_QUEST_TRADE_MULTI OF_QUEST_ALLOW_HANDOVER
# E28 qb-entry-ct9003: the prompt switches and the instance-mode switches Play-Trial.cmd sets are off in every suite; the checks set them themselves
unset OF_QB_PROMPT OF_QB_PROMPT_WIRE OF_DUTY OF_QB_WIRE OF_QB_BIND
# E28 event-abort-cleanup: Play-Trial.cmd sets OF_EVENT_ABORT; off in every suite (test_event_abort.py and the checks set it themselves)
unset OF_EVENT_ABORT OF_EVENT_ABORT_REOPEN_TARGET OF_EVENT_ABORT_REOPEN_SCENE
# E11: the HTTP host checks default to src/Reimagined.Server/bin/Release (stale); use this build
export FFXIV_SERVER_TEST_DLL=$ROOT/$OUT/bin/Reimagined.Server/release/Reimagined.Server.dll
D=$R/dotnet/dotnet.exe
PY=$ROOT/work/original-client-study/venv/Scripts/python.exe
S=$OUT/logs/summary.txt
: > $S
# E27 tiers (additive; dotnet|python|all below are untouched). Tier definitions: work/e27/test-tiers.md
#   fast   = after each implementation stage: core rules + lane checks + OriginalFront self-test + Server in-process (no story/HTTP) + python (no desktop-window tests), in parallel groups
#   full   = fast + JobSim rotation/roles/starters (before every commit)
#   legacy = old Godot-route checks only: Server story+HTTP+town (full run), Domain, JobSim golden, python store_host/store_overlay
case "$WHAT" in fast|full|legacy)
case $OUT in /*|?:*) OUTA=$OUT;; *) OUTA=$ROOT/$OUT;; esac
J=$OUT/bin/Reimagined.JobSim/release/Reimagined.JobSim.dll
if [ "$WHAT" = legacy ]; then BP="Domain Server"; else BP="Combat Runs JobEngine JobQuests Server"; fi
if [ "$WHAT" = full ]; then BP="$BP JobSim"; fi
if [ "$WHAT" = legacy ]; then BP="$BP JobSim"; fi
for p in $BP; do
  $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
done 2>/dev/null
[ "$WHAT" = legacy ] || {
  $D build src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-OriginalFront.log 2>&1 || echo "BUILD FAIL OriginalFront" >> $S
  for p in Items Quests Travel Duty Store IntroTour QuestTrial QuestRange RoomWarp StationTrial TradeMulti QuestVars; do   # E28: + QuestVars
    [ -f tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj ] || continue
    $D build tests/Reimagined.$p.Checks/Reimagined.$p.Checks.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-$p.log 2>&1 || echo "BUILD FAIL $p" >> $S
  done
}
# JobSim project (not Checks-suffixed) is needed for rotation/roles/starters/golden
[ "$WHAT" = fast ] || { $D build tests/Reimagined.JobSim/Reimagined.JobSim.csproj -c Release --artifacts-path $OUT -m:1 -p:BuildInParallel=false > $OUT/logs/build-JobSim.log 2>&1 || echo "BUILD FAIL JobSim" >> $S; }
mkdir -p $ROOT/work/e14/tmp/lane-items $ROOT/work/e14/tmp/lane-events $ROOT/work/e14/tmp/lane-travel $ROOT/work/e16/tmp/duty $ROOT/work/e21/tmp/lane-store-impl $ROOT/work/e26/tmp/intro-checks $ROOT/work/e26/tmp/trial-checks $ROOT/work/e26/tmp/station-checks $ROOT/work/e26/tmp/trade-checks $ROOT/work/e26/tmp/range-checks $ROOT/work/e28/tmp/questvars-checks
# every group runs in its own subshell and writes its own summary file; they are merged into summary.txt after `wait`
if [ "$WHAT" != legacy ]; then
( S=$OUT/logs/sum-g1.txt   # core rules
for p in Combat Runs JobQuests JobEngine; do
  timeout 2400 $D $OUT/bin/Reimagined.$p.Checks/release/Reimagined.$p.Checks.dll "$ROOT" > $OUT/logs/run-$p.log 2>&1; echo "$p exit $?" >> $S
done ) &
( S=$OUT/logs/sum-g2.txt   # lane checks, each with its own tmp dir
[ -f $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll ] && { REIMAGINED_ITEMS_TMP=$ROOT/work/e14/tmp/lane-items/ timeout 1200 $D $OUT/bin/Reimagined.Items.Checks/release/Reimagined.Items.Checks.dll > $OUT/logs/run-Items.log 2>&1; echo "Items exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll ] && { REIMAGINED_QUESTS_TMP=$ROOT/work/e14/tmp/lane-events/ timeout 1200 $D $OUT/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll > $OUT/logs/run-Quests.log 2>&1; echo "Quests exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll ] && { REIMAGINED_TRAVEL_TMP=$ROOT/work/e14/tmp/lane-travel/ timeout 1200 $D $OUT/bin/Reimagined.Travel.Checks/release/Reimagined.Travel.Checks.dll > $OUT/logs/run-Travel.log 2>&1; echo "Travel exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll ] && { REIMAGINED_DUTY_TMP=$ROOT/work/e16/tmp/duty timeout 1200 $D $OUT/bin/Reimagined.Duty.Checks/release/Reimagined.Duty.Checks.dll > $OUT/logs/run-Duty.log 2>&1; echo "Duty exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll ] && { REIMAGINED_STORE_TMP=$ROOT/work/e21/tmp/lane-store-impl/ REIMAGINED_STORE_DATA=$ROOT/data/original-client/store/catalogue.json timeout 1200 $D $OUT/bin/Reimagined.Store.Checks/release/Reimagined.Store.Checks.dll "$ROOT" > $OUT/logs/run-Store.log 2>&1; echo "Store exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll ] && { REIMAGINED_INTRO_TMP=$ROOT/work/e26/tmp/intro-checks timeout 1200 $D $OUT/bin/Reimagined.IntroTour.Checks/release/Reimagined.IntroTour.Checks.dll "$ROOT" > $OUT/logs/run-IntroTour.log 2>&1; echo "IntroTour exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll ] && { REIMAGINED_TRIAL_TMP=$ROOT/work/e26/tmp/trial-checks timeout 1200 $D $OUT/bin/Reimagined.QuestTrial.Checks/release/Reimagined.QuestTrial.Checks.dll "$ROOT" > $OUT/logs/run-QuestTrial.log 2>&1; echo "QuestTrial exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll ] && { REIMAGINED_RANGE_TMP=$ROOT/work/e26/tmp/range-checks timeout 1200 $D $OUT/bin/Reimagined.QuestRange.Checks/release/Reimagined.QuestRange.Checks.dll "$ROOT" > $OUT/logs/run-QuestRange.log 2>&1; echo "QuestRange exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll ] && { timeout 1200 $D $OUT/bin/Reimagined.RoomWarp.Checks/release/Reimagined.RoomWarp.Checks.dll "$ROOT" > $OUT/logs/run-RoomWarp.log 2>&1; echo "RoomWarp exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll ] && { REIMAGINED_STATION_TMP=$ROOT/work/e26/tmp/station-checks timeout 1200 $D $OUT/bin/Reimagined.StationTrial.Checks/release/Reimagined.StationTrial.Checks.dll "$ROOT" > $OUT/logs/run-StationTrial.log 2>&1; echo "StationTrial exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll ] && { REIMAGINED_TRADE_TMP=$ROOT/work/e26/tmp/trade-checks timeout 1200 $D $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll "$ROOT" > $OUT/logs/run-TradeMulti.log 2>&1; echo "TradeMulti exit $?" >> $S; }
[ -f $OUT/bin/Reimagined.QuestVars.Checks/release/Reimagined.QuestVars.Checks.dll ] && { REIMAGINED_QUESTVARS_TMP=$ROOT/work/e28/tmp/questvars-checks timeout 1200 $D $OUT/bin/Reimagined.QuestVars.Checks/release/Reimagined.QuestVars.Checks.dll "$ROOT" > $OUT/logs/run-QuestVars.log 2>&1; echo "QuestVars exit $?" >> $S; }   # E28 quest-var-sync
) &
( S=$OUT/logs/sum-g3.txt
timeout 1800 $D $OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll --self-test --project-root "$ROOT" > $OUT/logs/run-selftest.log 2>&1; echo "selftest exit $?" >> $S ) &
# Server.Checks in-process only: no 18 min story walk, no HTTP, no port
( S=$OUT/logs/sum-g4.txt; FFXIV_SERVER_CHECKS_SKIP_STORY=1 FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY=1 timeout 1800 $D $OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $OUT/logs/run-Server.log 2>&1; echo "Server(in-process) exit $?" >> $S ) &
# python: 6 parallel workers, one retry (test_e3 may collide on a random port); the two desktop-window tests belong to legacy
( cd $ROOT/work/original-client-run
pyone() { t=$1; timeout 1800 $PY -B $t > $OUTA/logs/py-$t.log 2>&1; rc=$?
  [ $rc -ne 0 ] && { timeout 1800 $PY -B $t > $OUTA/logs/py-$t.retry.log 2>&1; rc=$?; [ $rc -eq 0 ] && rc="0 (passed on retry; first run failed)"; }
  echo "$t exit $rc" > $OUTA/logs/sum-py-$t.txt; }
ls test_*.py | grep -v "test_store_host.py\|test_store_overlay.py" | { while read t; do pyone $t & while [ $(jobs -r | wc -l) -ge 6 ]; do sleep 1; done; done; wait; }
cd $ROOT
timeout 600 $PY -B tools/original-client/travel/check_travel_data.py > $OUT/logs/py-check_travel_data.log 2>&1; echo "check_travel_data exit $?" >> $OUT/logs/sum-py-data1.txt
timeout 600 $PY -B tools/check_duty_data.py > $OUT/logs/py-check_duty_data.log 2>&1; echo "check_duty_data exit $?" >> $OUT/logs/sum-py-data2.txt ) &
fi
if [ "$WHAT" = full ]; then
for m in rotation roles starters; do ( S=$OUT/logs/sum-$m.txt; timeout 1800 $D $J $m "$ROOT" > $OUT/logs/run-$m.log 2>&1; echo "$m exit $?" >> $S ) & done
fi
if [ "$WHAT" = legacy ]; then
( S=$OUT/logs/sum-legacy1.txt   # FFXIV_SERVER_TEST_PORT overrides the HTTP port 17449 if two runs may overlap
timeout 1200 $D $OUT/bin/Reimagined.Domain.Checks/release/Reimagined.Domain.Checks.dll $OUT/logs/domain-checks.json > $OUT/logs/run-Domain.log 2>&1; echo "Domain exit $?" >> $S
timeout 3600 $D $OUT/bin/Reimagined.Server.Checks/release/Reimagined.Server.Checks.dll > $OUT/logs/run-Server-full.log 2>&1; echo "Server(full: story+HTTP+town) exit $?" >> $S ) &
( S=$OUT/logs/sum-legacy2.txt
timeout 3600 $D $J golden "$ROOT" $OUT/logs/golden.txt > $OUT/logs/run-golden.log 2>&1; echo "golden exit $?" >> $S ) &
( cd $ROOT/work/original-client-run
for t in test_store_host.py test_store_overlay.py; do [ -f $t ] && { timeout 1800 $PY -B $t > $OUTA/logs/py-$t.log 2>&1; echo "$t exit $?" >> $OUTA/logs/sum-legacy3.txt; }; done ) &
fi
wait
cat $OUT/logs/sum-*.txt >> $S; rm -f $OUT/logs/sum-*.txt
echo done >> $S
exit 0;;
esac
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
for p in Items Quests Travel Duty Store IntroTour QuestTrial QuestRange RoomWarp StationTrial TradeMulti QuestVars; do   # E28: + QuestVars; E16: + Duty (lane-duty merge); E21: + Store (lane-store-impl merge); E26-intro: + IntroTour; E26-testplay: + QuestTrial; E26-ranges: + QuestRange, RoomWarp; E26-stations: + StationTrial; E27-handover: + TradeMulti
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
mkdir -p $ROOT/work/e26/tmp/trade-checks
[ -f $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll ] && { REIMAGINED_TRADE_TMP=$ROOT/work/e26/tmp/trade-checks timeout 1200 $D $OUT/bin/Reimagined.TradeMulti.Checks/release/Reimagined.TradeMulti.Checks.dll "$ROOT" > $OUT/logs/run-TradeMulti.log 2>&1; echo "TradeMulti exit $?" >> $S; }   # E27-handover
mkdir -p $ROOT/work/e28/tmp/questvars-checks
[ -f $OUT/bin/Reimagined.QuestVars.Checks/release/Reimagined.QuestVars.Checks.dll ] && { REIMAGINED_QUESTVARS_TMP=$ROOT/work/e28/tmp/questvars-checks timeout 1200 $D $OUT/bin/Reimagined.QuestVars.Checks/release/Reimagined.QuestVars.Checks.dll "$ROOT" > $OUT/logs/run-QuestVars.log 2>&1; echo "QuestVars exit $?" >> $S; }   # E28 quest-var-sync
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
