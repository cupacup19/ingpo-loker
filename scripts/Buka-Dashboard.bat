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

echo Membuka Career HQ Dashboard di browser (http://localhost:8765)...
echo Biarkan jendela ini tetap terbuka selama memakai dashboard.
echo Tutup jendela ini atau tekan Ctrl+C jika sudah selesai.
echo.
%PYCMD% tools\job_board_server.py
pause
