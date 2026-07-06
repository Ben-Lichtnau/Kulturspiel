@echo off
REM =====================================================================
REM  Kulturspiel bauen  -  einfach doppelklicken.
REM
REM  Baut aus ALLEN .py-Dateien eine einzige dist\Kulturspiel.exe
REM  (ruft build.ps1 / PyInstaller auf).
REM
REM  Einmalige Voraussetzung:  pip install pyinstaller
REM  Danach reicht Doppelklick. Das Fenster bleibt am Ende offen.
REM =====================================================================
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1"
echo.
echo Fertig. Ergebnis liegt in  dist\Kulturspiel.exe
echo Fenster kann geschlossen werden.
pause
