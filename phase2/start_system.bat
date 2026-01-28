@echo off
REM Banking Transfer System - Phase 2 Startup Script (Windows)

echo ============================================================
echo Banking Transfer System - Phase 2 (Three-Tier)
echo ============================================================
echo.
echo Starting all servers...
echo.
echo Press Ctrl+C in any server window to stop.
echo.
pause

echo Starting BDB Server (Database)...
start "BDB Server" cmd /k python bdb_server.py

echo Waiting for BDB to initialize...
timeout /t 3 /nobreak > nul

echo Starting BAS Server (Application)...
start "BAS Server" cmd /k python bas_server.py

echo Waiting for BAS to initialize...
timeout /t 3 /nobreak > nul

echo Starting BC Client...
start "BC Client" cmd /k python bc_client.py

echo.
echo System started! Check the opened windows.
echo.
echo Server startup order:
echo   1. BDB Server (port 9090) - Database
echo   2. BAS Server (port 9091) - Application Logic
echo   3. BC Client - User Interface
echo.
pause
