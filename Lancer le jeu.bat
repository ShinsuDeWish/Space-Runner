@echo off
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
echo Mode debug : les erreurs s'affichent ici.
%PY% -c "import pygame" >nul 2>nul || %PY% -m pip install pygame
%PY% launcher.py
echo.
echo Le launcher s'est ferme. Appuie sur une touche pour fermer.
pause >nul
