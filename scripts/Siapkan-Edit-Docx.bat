@echo off
setlocal
cd /d "%~dp0.."

set "PYCMD="
where py >nul 2>nul && (py -3 --version >nul 2>nul && set "PYCMD=py -3")
if not defined PYCMD (
  where python >nul 2>nul && (python --version >nul 2>nul && set "PYCMD=python")
)
if not defined PYCMD (
  where python3 >nul 2>nul && (python3 --version >nul 2>nul && set "PYCMD=python3")
)

if not defined PYCMD (
  echo.
  echo Python 3 belum terpasang di Windows kamu.
  echo Unduh dulu dari: https://www.python.org/downloads/
  echo Penting: saat install, centang kotak "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

echo Menyiapkan folder data/ dan fitur edit CV .docx (.venv lokal)...
echo.
%PYCMD% tools\setup_env.py --all
echo.
pause
