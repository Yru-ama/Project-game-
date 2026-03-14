@echo off
title Z-Village - Lanceur
cd /d "%~dp0"

echo ================================
echo     Z-Village - Lanceur
echo ================================
echo.

:: Lancer le serveur dans une nouvelle fenetre
set "SERVEUR_TITRE=Z-Village SERVEUR"
echo [1/2] Demarrage du serveur...
start "%SERVEUR_TITRE%" cmd /c "title %SERVEUR_TITRE% && python serveur.py"

:: Attendre 2 secondes que le serveur soit prêt
timeout /t 2 /nobreak > nul

:: Lancer le jeu dans une nouvelle fenetre
set "JEU_TITRE=Z-Village JEU"
echo [2/2] Demarrage du jeu...
start "%JEU_TITRE%" cmd /c "title %JEU_TITRE% && python main.py"

echo.
echo Jeu lancé ; le serveur continue de tourner dans sa fenêtre.
echo Fermez manuellement la fenêtre serveur pour arrêter.
pause > nul
