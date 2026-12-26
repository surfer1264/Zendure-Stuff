@echo off
rem ======================================================================
rem  zen_konsole.cmd - lesende Befehle der lokalen Zendure-Konsole
rem  Doppelklick: Menue. Mit Angaben: werden an zen_konsole.py weitergereicht,
rem  z. B.  zen_konsole.cmd Sys.GetStatus
rem         zen_konsole.cmd 192.168.1.51 Device.GetPack
rem  Speicher-IPs stehen in config_local.py (Vorlage: config.py).
rem ======================================================================
setlocal
chcp 65001 >nul
set "HIER=%~dp0"

rem Python suchen: py-Starter, python, python3
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY where python3 >nul 2>nul && set "PY=python3"
if not defined PY (
  echo Python wurde nicht gefunden. Bitte Python ab 3.8 installieren.
  pause
  exit /b 1
)

if not "%~1"=="" (
  %PY% "%HIER%zen_konsole.py" %*
  exit /b %errorlevel%
)

if not exist "%HIER%config_local.py" (
  echo Hinweis: config_local.py fehlt. config.py als config_local.py kopieren
  echo und dort die IPs der Speicher eintragen.
  echo.
)

:menu
echo.
echo  Zendure-Konsole  ^(Speicher aus config_local.py^)
echo  ------------------------------------------------
echo   1  Alle Befehle durchprobieren
echo   2  Laufzeit seit Start        ^(Sys.GetStatus^)
echo   3  Firmware je Baugruppe      ^(Device.GetVer^)
echo   4  Akkupacks                  ^(Device.GetPack^)
echo   5  Energiezaehler             ^(Energy.GetLedger^)
echo   6  Fehlerzustand              ^(Device.GetError^)
echo   7  Batteriepass eingeschaltet? ^(Sys.GetZenconfig^)
echo   8  Eigener Befehl
echo   9  Liste der Befehle
echo   0  Ende  ^(auch: nur Enter^)
echo.
set "W="
set /p "W=Auswahl: "
rem Leere Eingabe (Enter oder Ende der Eingabe) beendet das Menue
if not defined W exit /b 0
if "%W%"=="1" %PY% "%HIER%zen_konsole.py" <nul
if "%W%"=="2" %PY% "%HIER%zen_konsole.py" Sys.GetStatus <nul
if "%W%"=="3" %PY% "%HIER%zen_konsole.py" Device.GetVer <nul
if "%W%"=="4" %PY% "%HIER%zen_konsole.py" Device.GetPack <nul
if "%W%"=="5" %PY% "%HIER%zen_konsole.py" Energy.GetLedger <nul
if "%W%"=="6" %PY% "%HIER%zen_konsole.py" Device.GetError <nul
if "%W%"=="7" %PY% "%HIER%zen_konsole.py" Sys.GetZenconfig --filter PASSPORT <nul
if "%W%"=="8" goto eigen
if "%W%"=="9" %PY% "%HIER%zen_konsole.py" liste <nul
if "%W%"=="0" exit /b 0
goto menu

:eigen
set "B="
set /p "B=Befehl (z. B. HEMS.GetConfig), optional davor IP: "
if defined B %PY% "%HIER%zen_konsole.py" %B% <nul
goto menu
