@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist ".local\play\Scripts\python.exe" (
    echo Run the first-time setup in docs\play.md before launching.
    popd
    pause
    exit /b 1
)
".local\play\Scripts\python.exe" -m tools.play --uhd %*
set "flight_exit=%errorlevel%"
popd
if not "%flight_exit%"=="0" pause
exit /b %flight_exit%
