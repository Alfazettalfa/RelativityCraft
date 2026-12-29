@echo off
rem Starts RelativityCraft. The first time it fetches the finished game (one file, about 20 MB) from this project's releases. Nothing is installed.
setlocal
cd /d "%~dp0"
set "GAME=dist-relativitycraft\RelativityCraft.exe"
if exist "%GAME%" goto play
echo Fetching RelativityCraft (about 20 MB, only this once) ...
if not exist dist-relativitycraft mkdir dist-relativitycraft
curl.exe -fL --retry 2 -o "%GAME%.part" "https://github.com/Alfazettalfa/RelativityCraft/releases/latest/download/RelativityCraft.exe"
if errorlevel 1 goto failed
move /y "%GAME%.part" "%GAME%" >nul
if errorlevel 1 goto failed
:play
start "" "%GAME%" %*
exit /b 0
:failed
echo.
echo The game could not be fetched. Is this PC online? It can also be downloaded by hand from
echo https://github.com/Alfazettalfa/RelativityCraft/releases
pause
exit /b 1
