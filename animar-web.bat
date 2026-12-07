@echo off
rem Abre la web local del agente animador (formulario, progreso y descarga).
cd /d "%~dp0"
python web.py %*
if errorlevel 1 pause
