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

echo ============================================================
echo   Update ingpo-loker (Data pribadi di folder data/ AMAN)
echo ============================================================
echo.
%PYCMD% tools\updater.py
set "STATUS=%ERRORLEVEL%"
echo.
if "%STATUS%"=="0" (
  echo Selesai! Semua data pribadi di folder data/ tetap aman dan utuh.
) else (
  echo Update belum selesai. Baca pesan di atas ^(data pribadi kamu tetap aman^).
)
echo.
pause
exit /b %STATUS%
