@echo off
cd /d "%~dp0"
python -m pip install playwright || goto err
python -m playwright install chromium || goto err
python evaluate.py || goto err
python record_demo.py
if errorlevel 1 goto err
echo Video demo_video klasorunde.
pause
exit /b 0
:err
echo Video olusturulamadi. Hata mesajini kontrol edin.
pause
exit /b 1
