@echo off
cd /d "%~dp0"
rem Se c'e' una versione nuova la mette al posto della vecchia (solo se SimpleTabs e' chiuso)
set LIBERO=1
if not exist "SimpleTabs\SimpleTabs.exe" goto scambio
rem Un programma aperto non si lascia aprire in scrittura
2>nul (call ;>>"SimpleTabs\SimpleTabs.exe") || set LIBERO=
:scambio
if defined LIBERO if exist "DT_nuova\SimpleTabs.exe" (
  if exist DT_prima rmdir /s /q DT_prima
  if exist SimpleTabs ren SimpleTabs DT_prima 2>nul
  if not exist SimpleTabs ren DT_nuova SimpleTabs
  if exist DT_prima rmdir /s /q DT_prima
)
if exist "SimpleTabs\SimpleTabs.exe" (
  start "" "%~dp0SimpleTabs\SimpleTabs.exe" "%~dp0SimpleTabs\avvia.py"
) else (
  start "" pythonw "%~dp0avvia.py"
)
