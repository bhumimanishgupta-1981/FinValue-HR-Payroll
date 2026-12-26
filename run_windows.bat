@echo off
title FinValue HR & Payroll
python --version >nul 2>&1
if errorlevel 1 (
  echo Python was not found. Install Python 3.11 or later and enable "Add Python to PATH".
  pause
  exit /b 1
)
python app.py
if errorlevel 1 pause
