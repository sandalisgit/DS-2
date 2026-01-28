@echo off
REM Banking Transfer System - Phase 1 Startup Script (Windows)

echo ============================================================
echo Banking Transfer System - Phase 1
echo ============================================================
echo.
echo This script will start both the server and client.
echo.
echo Press Ctrl+C in the server window to stop the system.
echo.
pause

echo Starting BAS Server...
start "BAS Server" cmd /k python bas_server.py

echo Waiting for server to initialize...
timeout /t 3 /nobreak > nul

echo Starting BC Client...
start "BC Client" cmd /k python bc_client.py

echo.
echo System started! Check the opened windows.
echo.
pause
