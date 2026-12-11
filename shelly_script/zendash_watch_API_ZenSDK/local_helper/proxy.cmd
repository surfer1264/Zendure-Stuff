@echo off
rem Startet den Proxy aus dem Ordner darueber. Einstellungen und Zustand
rem (zendure_*.json) bleiben in diesem Ordner.
set "ZENDURE_DATA_DIR=%~dp0."
python3 "%~dp0..\zendure_proxy.py" --no-browser -q
