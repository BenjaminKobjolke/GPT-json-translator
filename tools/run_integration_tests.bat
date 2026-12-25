@echo off
setlocal
:: timeout.exe refuses redirected input, so it fails when nobody is at the keyboard (watcher, CI, agent)
set "UNATTENDED="
"%SystemRoot%\System32\timeout.exe" /t 0 >nul 2>nul || set "UNATTENDED=1"
echo ========================================
echo  Python Project - Run Integration Tests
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

echo Running integration tests...
echo.
uv run pytest tests/ -v -m integration
set "TEST_EXIT=%ERRORLEVEL%"
:: pytest exits 5 when no test is marked integration; that must not fail an unattended run
if %TEST_EXIT% equ 5 if defined UNATTENDED (
    echo No integration tests found, nothing to run.
    exit /b 0
)
if %TEST_EXIT% neq 0 (
    echo.
    echo ========================================
    echo  Some integration tests failed!
    echo ========================================
) else (
    echo.
    echo ========================================
    echo  All integration tests passed!
    echo ========================================
)
echo.
if not defined UNATTENDED pause
exit /b %TEST_EXIT%
