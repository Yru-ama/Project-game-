@echo off
title Z-Village - Client
cd /d "%~dp0"

echo.
echo ============================================================
echo   Z-Village -- Lancement CLIENT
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

:: ─── Rappel reseau ───────────────────────────────────────────
echo  Assurez-vous que :
echo    1. La machine hote a deja lance LANCER_HOTE.bat
echo    2. Vous etes sur le meme reseau Wi-Fi ou Ethernet que l'hote
echo.

:: ─── Lancement ───────────────────────────────────────────────
echo  Demarrage du jeu...
start "Z-Village JEU" cmd /k "title Z-Village JEU && cd /d "%~dp0serveur_t" && %PY_CMD% main.py"

echo.
echo  Le jeu est lance dans une nouvelle fenetre.
echo  Dans le menu, cliquez sur "Jouer" pour rejoindre la partie.
echo.
pause
