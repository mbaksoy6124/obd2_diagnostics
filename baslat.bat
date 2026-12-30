@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo Uygulama baslatilirken hata olustu.
    pause
)
