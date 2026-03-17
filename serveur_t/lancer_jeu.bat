@echo off
title Z-Village - Lanceur
cd /d "%~dp0"

echo ================================
echo     Z-Village - Lanceur
echo ================================
echo.

:: Lancer le serveur dans une nouvelle fenetre
echo [1/2] Demarrage du serveur...
start "Z-Village SERVEUR" cmd /k "title Z-Village SERVEUR && python serveur.py"

:: Attendre 2 secondes que le serveur soit pret
timeout /t 2 /nobreak > nul

:: Lancer le jeu dans une nouvelle fenetre
echo [2/2] Demarrage du jeu...
start "Z-Village JEU" cmd /k "title Z-Village JEU && python main.py"

echo.
echo Les deux fenetres sont ouvertes.
echo Fermez cette fenetre ou appuyez sur une touche.
pause > nul
