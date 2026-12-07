@echo off
rem Arranca el agente desde esta carpeta, sin importar en que carpeta estes parado.
cd /d "%~dp0"
python agente.py %*
if errorlevel 1 (
    echo.
    echo No arranco. Si el error dice "No module named ...", faltan las dependencias:
    echo     python -m pip install -r requirements.txt
    echo.
    pause
)
