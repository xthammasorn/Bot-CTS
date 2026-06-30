@echo off
cd /d %~dp0

echo ==========================
echo Running Playwright Script
echo ==========================

REM ใช้ py จะเสถียรกว่าในเครื่องบริษัท
py app.py

echo.
echo ==========================
echo DONE
echo ==========================
pause