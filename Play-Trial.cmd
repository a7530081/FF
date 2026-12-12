@echo off
rem E26 trial launcher: the switch set of live session 1 (opening territory, new scenes, intro quests) plus the per-scene cutscene flag table
rem (mode 1: only scenes that play a cutscene; values INFERRED). Everything here is default-off in Play-Original.cmd.
set OF_OPENING=1
set OF_SCENES_NEW=1
set OF_QUEST_CUTSCENE_FLAGS=0
set OF_QUEST_INTRO=1
set OF_QUEST_SCENE_FLAGS=1
rem E27 (default off): $env:OF_TRIAL_SCENE_FLAGS=3 before this launcher replaces mode 1 by the mode-3 talk stage (unset = mode 1 as before)
if defined OF_TRIAL_SCENE_FLAGS set OF_QUEST_SCENE_FLAGS=%OF_TRIAL_SCENE_FLAGS%
call "%~dp0Play-Original.cmd" %*
