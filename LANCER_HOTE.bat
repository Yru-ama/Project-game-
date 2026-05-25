@echo off
title Z-Village - Hote
cd /d "%~dp0"

echo.
echo ============================================================
echo   Z-Village -- Lancement HOTE (serveur + jeu)
echo ============================================================
echo.

:: ─── Detection Python ────────────────────────────────────────
set PY_CMD=
python --version >nul 2>&1 && set PY_CMD=python
if "%PY_CMD%"=="" (py --version >nul 2>&1 && set PY_CMD=py)
if "%PY_CMD%"=="" (python3 --version >nul 2>&1 && set PY_CMD=python3)

if "%PY_CMD%"=="" (
    echo  [ECHEC] Python introuvable.
    echo          Lancez INSTALLER.bat pour installer Python et Panda3D.
    echo.
    pause
    exit /b 1
)

:: ─── Detection Panda3D ───────────────────────────────────────
%PY_CMD% -c "import panda3d" >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ECHEC] Panda3D non installe.
    echo          Lancez INSTALLER.bat pour l'installer automatiquement.
    echo.
    pause
    exit /b 1
)

:: ─── Verification optionnelle du pare-feu ───────────────────
netsh advfirewall firewall show rule name="Z-Village TCP 5555" >nul 2>&1
if %errorlevel% neq 0 (
    netsh advfirewall firewall show rule name="Ouverture Port 5555 TCP" >nul 2>&1
    if %errorlevel% neq 0 (
        echo  [AVERT] Aucune regle de pare-feu detectee pour le port 5555.
        echo          Si les clients ne peuvent pas se connecter, lancez
        echo          INSTALLER.bat en administrateur pour ouvrir les ports.
        echo.
    )
)

:: ─── Affichage de l'IP locale ────────────────────────────────
echo  Votre adresse IP locale (a communiquer aux autres joueurs) :
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    set IP=%%a
    setlocal enabledelayedexpansion
    set IP=!IP: =!
    echo      !IP!
    endlocal
)
echo.

:: ─── Lancement serveur ───────────────────────────────────────
echo  [1/2] Demarrage du serveur...
start "Z-Village SERVEUR" cmd /k "title Z-Village SERVEUR && cd /d "%~dp0serveur_t" && %PY_CMD% serveur.py"

:: Attente que le serveur soit pret
timeout /t 2 /nobreak > nul

:: ─── Lancement client ────────────────────────────────────────
echo  [2/2] Demarrage du jeu...
start "Z-Village JEU" cmd /k "title Z-Village JEU && cd /d "%~dp0serveur_t" && %PY_CMD% main.py"

echo.
echo  Les deux fenetres sont ouvertes.
echo  Gardez-les ouvertes pendant toute la partie.
echo.
echo  Pour arreter : fermez la fenetre "Z-Village SERVEUR".
echo.
pause
