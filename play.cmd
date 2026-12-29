@echo off
rem Starts RelativityCraft. The first time it fetches the finished game (about 10 MB) from this project's releases. Nothing is installed.
setlocal
cd /d "%~dp0"
set "GAME=dist-relativitycraft\RelativityCraft.exe"
if exist "%GAME%" goto play
echo Fetching RelativityCraft (about 10 MB, only this once) ...
if not exist dist-relativitycraft mkdir dist-relativitycraft
"%SystemRoot%\System32\curl.exe" -fL --retry 2 -o dist-relativitycraft\game.zip "https://github.com/Alfazettalfa/RelativityCraft/releases/latest/download/RelativityCraft-Windows.zip"
if errorlevel 1 goto failed
"%SystemRoot%\System32\tar.exe" -xf dist-relativitycraft\game.zip -C dist-relativitycraft
if errorlevel 1 goto failed
del dist-relativitycraft\game.zip
if not exist "%GAME%" goto failed
:play
start "" "%GAME%" %*
exit /b 0
:failed
echo.
echo The game could not be fetched. Is this PC online? It can also be downloaded by hand from
echo https://github.com/Alfazettalfa/RelativityCraft/releases
pause
exit /b 1
