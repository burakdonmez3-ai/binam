@echo off
setlocal
cd /d "%~dp0"
echo Bina Karti demo backend baslatiliyor...
echo Kapatmak icin bu pencereyi kapatabilir veya Ctrl+C kullanabilirsin.
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
pause
