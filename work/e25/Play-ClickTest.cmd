@echo off
rem E25 click-session launcher (work/e25/click-session.md; E19-E25 click items in one route). Runs Play-Original.ps1 on a COPY of the normal save (state\original-client is only read),
rem in state\original-client-runs\clicktest-e25-<time>. Everything below applies to this window only and stops when the game is closed.
rem Switched on for the click route (each one is a feature that still needs a human click; see click-session.md):
rem   OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=1   quest scenes, reward choice, hand-over window
rem   OF_FLIGHT=1 OF_FLIGHT_TEST_ZONES=...        mount flight in every ARR field (TEST AID)
rem   OF_DIVE=1 OF_PILLION=1                      diving, companions on a multi-seat mount
rem   OF_PREPULL=1                                companion pre-pull when the player stands still
rem   OF_MOUNT_SPEED=12                           ACS 928 mount speed (REFERENCE value, compare with the original)
rem   OF_AETHERNET_FX=1                           aethernet departure/arrival effect
rem   OF_DUTY=1                                   Duty Finder / duty name / timer / coffer path; (E24) the rules simulate Sastasha (OF_DUTY_COMBAT=0 = old hold)
rem   (E25) Sastasha director on by default (corals, switch, keys, doors, walls; OF_DUTY_DIRECTOR=0 = off); monster skills on (OF_MOB_SKILLS=0 = off);
rem         TerminateDirector 3 s after the duty return (OF_DUTY_TERMINATE=after; acs = E24); duty placement HP = Kawari planmap x1 (OF_DUTY_PLACEMENT_HP_SCALE); companions follow the duty level sync
rem   (E23) the raise prompt is on by default: the rules wait for your accept (OF_RAISE_PROMPT=0 = old instant raise)
rem   (E23) OF_QUEST_LOCK_INTERIM default on (adaptation): skills whose job quest is not playable yet are given anyway
rem   OF_OWNER_TEST=1                             /say test aids: "grant <item> <qty>", "gil <n>", "setlevel <n>"
rem   OF_STORE=1 OF_STORE_FITTING_PATCH=1 OF_STORE_CURRENCY=1   水晶商城 (改編): chat `store ...`, try-on window patch, 戰利水晶 from kills
rem   OF_PREGRANT=...                             TEST AID, once at login: potions, food, the CNJ weapon, 3000 戰利水晶, gil, Lv10, the 幻術士 guild joined (CNJ unlocked)
rem   (E22) the spec-rotation planner and the original limit-break rules are on by default (OF_SPEC_ROTATION=0 = E21 planner); no LB in the open field
rem Nothing here touches state\original-client. No account or official server is used (loopback only).
setlocal
for %%i in ("%~dp0..\..") do set ROOT=%%~fi
for /f %%t in ('powershell -NoProfile -Command "[int][double]::Parse((Get-Date -UFormat %%s))"') do set STAMP=%%t
set DEST=%ROOT%\state\original-client-runs\clicktest-e25-%STAMP%
mkdir "%DEST%"
copy /y "%ROOT%\state\original-client\careers.json" "%DEST%\careers.json" >nul
if exist "%ROOT%\state\original-client\lobby-characters.json" copy /y "%ROOT%\state\original-client\lobby-characters.json" "%DEST%\lobby-characters.json" >nul
if exist "%ROOT%\state\original-client\howto-seen.json" copy /y "%ROOT%\state\original-client\howto-seen.json" "%DEST%\howto-seen.json" >nul
set OF_SCENES_NEW=1
set OF_QUEST_ALLOW_HANDOVER=1
set OF_FLIGHT=1
set OF_FLIGHT_TEST_ZONES=134,135,137,138,139,140,141,145,146,147,148,152,153,154,155,156,180
set OF_DIVE=1
set OF_PILLION=1
set OF_PREPULL=1
set OF_MOUNT_SPEED=12
set OF_AETHERNET_FX=1
set OF_DUTY=1
set OF_RAISE_PROMPT=1
set OF_OWNER_TEST=1
set OF_STORE=1
set OF_STORE_FITTING_PATCH=1
set OF_STORE_CURRENCY=1
set OF_STORE_PAGE=1
set OF_STORE_WEB=1
set OF_PREGRANT=grant 4551 5;grant 4650 3;grant 1995 1;grant 36656 3000;grant 6002 1;gil 50000;setlevel 10;guildjoin 65718
echo save copy: %DEST%
echo click route: %ROOT%\work\e25\click-session.md
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%\Play-Original.ps1" -State "%DEST%" %*
endlocal
