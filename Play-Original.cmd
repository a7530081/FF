@echo off
rem Original-client route: rules host + protocol front + game, all on 127.0.0.1; everything stops when the game exits.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Play-Original.ps1" %*
