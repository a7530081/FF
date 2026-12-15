@echo off
rem E26 trial launcher: the switch set of live session 1 (opening territory, new scenes, intro quests) plus the per-scene cutscene flag table
rem (mode 1: only scenes that play a cutscene; values INFERRED). Everything here is default-off in Play-Original.cmd.
set OF_OPENING=1
rem Forward validated lobby identity for new characters. Existing careers keep their inventory.
if not defined OF_STARTER_APPEARANCE set "OF_STARTER_APPEARANCE=1"
set OF_SCENES_NEW=1
set OF_QUEST_CUTSCENE_FLAGS=0
set OF_QUEST_INTRO=1
set OF_QUEST_SCENE_FLAGS=1
rem E27 (default off): $env:OF_TRIAL_SCENE_FLAGS=3 before this launcher replaces mode 1 by the mode-3 talk stage (unset = mode 1 as before)
if defined OF_TRIAL_SCENE_FLAGS set OF_QUEST_SCENE_FLAGS=%OF_TRIAL_SCENE_FLAGS%
rem E28 quest-var-sync (work/e28/specs/quest-var-sync.md; INFERRED: the server sets each target's own quest-variable nibble, a multi-target
rem step advances after its last target, credited NPCs replay their repeat line). One line turns it off: set OF_QUEST_VARS=0 (or REM the line).
rem Variants: OF_QUEST_VARS_COMPLETE=first, OF_QUEST_VARS_RETALK=silent, OF_QUEST_VARS_SEED=off, OF_QUEST_VARS_ADVANCE=keep (work/e28/live-checklist.md).
set OF_QUEST_VARS=1
rem E28: single-NPC hand-over (NpcTrade) is MEASURED-live in live session 3 (work/e28/live3.md item 2: cancel 710, confirm 702 [1, item, qty]).
set OF_QUEST_ALLOW_HANDOVER=1
rem E28 qb-entry-ct9003 (work/e28/specs/qb-entry-ct9003.md): answer the quest-battle prompt's ClientTrigger 9003 (MEASURED-live live3 item 3:
rem the client waits for it) with ActorControlSelf 925 {slot, kind, qb, 1} (carrier INFERRED), then the solo instanced battle (E27 instance mode;
rem its duty wire order is the documented requirement of work/e26/specs/wp-quest-battle.md). One line turns the prompt answer off: set
rem OF_QB_PROMPT=0 (the capability quest-battle is then closed on both ends again). Variants: OF_QB_PROMPT_WIRE=reply=ac921|ipc748|ipc206|ipc845,
rem dialog=0, refuse=ff|finish, yes=ct823; OF_QB_BIND=strict refuses the data-level enemy names (work/e28/live-checklist.md).
set OF_QB_PROMPT=1
set OF_QUEST_BATTLE=instance
set OF_DUTY=1
if not defined OF_DUTY_WIRE set OF_DUTY_WIRE=spawnid,acs-late
rem E28 event-abort-cleanup (work/e28/specs/event-abort-cleanup.md): close the events the front would drop (zone change, death, quest-battle prompt
rem without an answer, /unstick). The recovery sequence of `reopen`/`cmd` is MEASURED-live (live3 L5); late, pre, retry, death and prompt are
rem INFERRED (work/e28/live-checklist.md A1-A6). One line turns it off: set OF_EVENT_ABORT=0 (or REM the line). Variants: drop tokens, late=once,
rem late-any, reopen=all, prompt=0; OF_EVENT_ABORT_REOPEN_TARGET=orig, OF_EVENT_ABORT_REOPEN_SCENE=<n>.
set OF_EVENT_ABORT=late,pre,reopen,retry=10,death,prompt=15,cmd
rem Optional single-session Ul'dah check. Keep the trial local to this invocation.
if "%OF_ARR_LIVE_ULDAH%"=="1" (
    setlocal
    set "OF_QUEST_TRIAL=66207"
    set "OF_QUEST_TRADE_MULTI=1"
    set "OF_QUEST_REPORT_TRADE=1"
    set "OF_QUEST_VARS_RETALK="
    set "OF_QUEST_VARS_COMPLETE="
    set "OF_QUEST_VARS_SEED="
    set "OF_QUEST_VARS_ADVANCE="
    set "OF_QB_PROMPT_WIRE="
    set "OF_QB_BIND="
    set "OF_QB_WIRE="
    set "OF_DUTY_WIRE=spawnid,acs-late"
)
call "%~dp0Play-Original.cmd" %*
