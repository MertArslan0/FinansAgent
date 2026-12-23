@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
 echo Python bulunamadi. Once Python kurun.
 pause
 exit /b 1
)
python -m pip install pyinstaller || goto error
python -m pip install pymupdf || goto error
python -m PyInstaller --noconfirm --clean --onedir --windowed --name FinansAgent --add-data "outlook_classic.ps1;." app.py || goto error
echo EXE hazir: dist\FinansAgent\FinansAgent.exe
start "" "%~dp0dist\FinansAgent\FinansAgent.exe"
pause
exit /b 0
:error
echo Derleme basarisiz. Yukaridaki hata mesajini kontrol edin.
pause
exit /b 1
