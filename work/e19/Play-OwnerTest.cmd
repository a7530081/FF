@echo off
rem E19 owner click-test launcher. Runs Play-Original.ps1 on a COPY of the normal save (state\original-client is only read),
rem in state\original-client-runs\owner-test-<time>, with the features under test switched on for this window only:
rem   OF_QUEST_ALLOW_HANDOVER=1  quest hand-over window (NpcTrade) path
rem   OF_SCENES_NEW=1            E17 scene runner
rem   OF_FLIGHT=1 OF_FLIGHT_TEST_ZONES=141  mount flight in 141 (TEST AID: 141 treated as flight-open)
rem   OF_OWNER_TEST=1            /say test aids: "grant 4551 5" (potions), "grant 4650 2" (food), "gil 5000", "setlevel 15"
rem Everything stops when the game is closed. Nothing here touches state\original-client.
setlocal
for %%i in ("%~dp0..\..") do set ROOT=%%~fi
for /f %%t in ('powershell -NoProfile -Command "[int][double]::Parse((Get-Date -UFormat %%s))"') do set STAMP=%%t
set DEST=%ROOT%\state\original-client-runs\owner-test-%STAMP%
mkdir "%DEST%"
copy /y "%ROOT%\state\original-client\careers.json" "%DEST%\careers.json" >nul
if exist "%ROOT%\state\original-client\lobby-characters.json" copy /y "%ROOT%\state\original-client\lobby-characters.json" "%DEST%\lobby-characters.json" >nul
if exist "%ROOT%\state\original-client\howto-seen.json" copy /y "%ROOT%\state\original-client\howto-seen.json" "%DEST%\howto-seen.json" >nul
set OF_QUEST_ALLOW_HANDOVER=1
set OF_SCENES_NEW=1
set OF_FLIGHT=1
set OF_FLIGHT_TEST_ZONES=141
set OF_OWNER_TEST=1
echo save copy: %DEST%
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%\Play-Original.ps1" -State "%DEST%" %*
endlocal
