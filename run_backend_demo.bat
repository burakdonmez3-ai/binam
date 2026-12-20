@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=python"
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON=%~dp0.venv\Scripts\python.exe"

echo Yan Yana demo sunucusu baslatiliyor...
echo Saglik kontrolu: http://127.0.0.1:8000/health
echo Kapatmak icin Ctrl+C kullanin.
"%PYTHON%" -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
if errorlevel 1 (
    echo.
    echo Sunucu baslatilamadi. Python ve backend paketlerinin kurulu oldugunu kontrol edin.
    echo Ilk kurulum komutlari README.md dosyasinda.
)
pause
