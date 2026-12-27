@echo off
title My.Encartes - deixe esta janela aberta
cd /d "%~dp0"
start "" cmd /c "timeout /t 3 >nul & start http://localhost:4175/painel.html"
python servidor\servidor.py
echo.
pause
