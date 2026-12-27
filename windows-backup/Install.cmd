@echo off
rem Double-click to set up the ZicZac backup. Windows asks for permission once.
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-ZicZacBackup.ps1"
pause
