@echo off
REM Open Browser for OTA Power Gym
REM Run this if the automatic browser opening doesn't work

setlocal enabledelayedexpansion

set URL=http://127.0.0.1:8000/

echo Opening OTA Power Gym in browser...
echo URL: %URL%
echo.

REM Try to open in Chrome app mode first
if exist "%PROGRAMFILES%\Google\Chrome\Application\chrome.exe" (
    start "" "%PROGRAMFILES%\Google\Chrome\Application\chrome.exe" --app=%URL%
    goto :end
)

if exist "%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe" (
    start "" "%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe" --app=%URL%
    goto :end
)

if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
    start "" "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" --app=%URL%
    goto :end
)

REM Try Edge
if exist "%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe" --app=%URL%
    goto :end
)

REM Fallback to default browser
start %URL%

:end
echo Browser opened. If it didn't work, manually visit: %URL%
pause