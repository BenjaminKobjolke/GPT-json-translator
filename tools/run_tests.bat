@echo off
setlocal
:: timeout.exe refuses redirected input, so it fails when nobody is at the keyboard (watcher, CI, agent)
set "UNATTENDED="
"%SystemRoot%\System32\timeout.exe" /t 0 >nul 2>nul || set "UNATTENDED=1"
echo ========================================
echo  Python Project - Run Tests
echo ========================================
echo.

:: Check if uv is installed
where uv >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ERROR: uv is not installed or not in PATH
    echo Please install uv first: https://docs.astral.sh/uv/getting-started/installation/
    if not defined UNATTENDED pause
    exit /b 1
)

echo Running tests...
echo.
uv run pytest tests/ -v
set "TEST_EXIT=%ERRORLEVEL%"
if %TEST_EXIT% neq 0 (
    echo.
    echo ========================================
    echo  Some tests failed!
    echo ========================================
) else (
    echo.
    echo ========================================
    echo  All tests passed!
    echo ========================================
)
echo.
if not defined UNATTENDED pause
exit /b %TEST_EXIT%
