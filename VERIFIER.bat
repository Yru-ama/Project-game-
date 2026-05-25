@echo off
title Z-Village - Verification
cd /d "%~dp0"

echo.
echo ============================================================
echo   Z-Village -- Verification de l'environnement
echo ============================================================
echo.

:: ─── Detection Python ────────────────────────────────────────
set PY_CMD=
set PY_VER=

python --version >nul 2>&1
if %errorlevel%==0 (
    set PY_CMD=python
    for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
    goto :py_found
)

py --version >nul 2>&1
if %errorlevel%==0 (
    set PY_CMD=py
    for /f "tokens=2" %%v in ('py --version 2^>^&1') do set PY_VER=%%v
    goto :py_found
)

python3 --version >nul 2>&1
if %errorlevel%==0 (
    set PY_CMD=python3
    for /f "tokens=2" %%v in ('python3 --version 2^>^&1') do set PY_VER=%%v
    goto :py_found
)

echo [ECHEC]  Python          : NON INSTALLE
echo          Telechargez Python 3.10+ sur https://www.python.org/downloads/
set PY_OK=0
goto :check_panda

:py_found
echo [OK]     Python          : %PY_VER%  (commande : %PY_CMD%)

:: Verifier >= 3.7
for /f "tokens=1,2 delims=." %%a in ("%PY_VER%") do (
    set PY_MAJ=%%a
    set PY_MIN=%%b
)
if %PY_MAJ% LSS 3 (
    echo [ECHEC]  Version Python trop ancienne (minimum 3.7^)
    set PY_OK=0
    goto :check_panda
)
if %PY_MAJ%==3 if %PY_MIN% LSS 7 (
    echo [ECHEC]  Version Python trop ancienne (minimum 3.7^)
    set PY_OK=0
    goto :check_panda
)
set PY_OK=1

:: ─── Detection Panda3D ───────────────────────────────────────
:check_panda
if "%PY_OK%"=="0" (
    echo [IGNORE] Panda3D         : verification ignoree (Python manquant^)
    goto :check_pip
)

for /f "delims=" %%v in ('%PY_CMD% -c "import panda3d; print(panda3d.__version__)" 2^>nul') do set P3D_VER=%%v
if defined P3D_VER (
    echo [OK]     Panda3D         : %P3D_VER%
    set P3D_OK=1
) else (
    echo [ECHEC]  Panda3D         : NON INSTALLE
    echo          Lancez INSTALLER.bat pour l'installer automatiquement.
    set P3D_OK=0
)

:: ─── Detection pip ───────────────────────────────────────────
:check_pip
if "%PY_OK%"=="0" goto :check_files

for /f "tokens=2" %%v in ('%PY_CMD% -m pip --version 2^>nul') do set PIP_VER=%%v
if defined PIP_VER (
    echo [OK]     pip             : %PIP_VER%
) else (
    echo [AVERT]  pip             : non trouve (necessaire pour installer Panda3D^)
)

:: ─── Presence des fichiers du jeu ────────────────────────────
:check_files
echo.
echo --- Fichiers du jeu ---
if exist "%~dp0serveur_t\main.py"    (echo [OK]     main.py) else (echo [MANQUE] main.py)
if exist "%~dp0serveur_t\serveur.py" (echo [OK]     serveur.py) else (echo [MANQUE] serveur.py)
if exist "%~dp0serveur_t\monde.py"   (echo [OK]     monde.py) else (echo [MANQUE] monde.py)
if exist "%~dp0serveur_t\menu.py"    (echo [OK]     menu.py) else (echo [MANQUE] menu.py)
if exist "%~dp0Lobby.glb"            (echo [OK]     Lobby.glb) else (echo [MANQUE] Lobby.glb)
if exist "%~dp0zombie1.glb"          (echo [OK]     zombie1.glb) else (echo [MANQUE] zombie1.glb)
if exist "%~dp0Son\forest.ogg"       (echo [OK]     Son\forest.ogg) else (echo [MANQUE] Son\forest.ogg)

:: ─── Ports pare-feu ──────────────────────────────────────────
echo.
echo --- Pare-feu (ports 5555 / 5556^) ---
netsh advfirewall firewall show rule name="Ouverture Port 5555 TCP" >nul 2>&1
if %errorlevel%==0 (
    echo [OK]     Port 5555 TCP ouvert dans le pare-feu
) else (
    echo [INFO]   Port 5555 TCP : pas de regle explicite
    echo          (peut fonctionner quand meme si le pare-feu est permissif^)
)
netsh advfirewall firewall show rule name="Ouverture Port 5555 UDP" >nul 2>&1
if %errorlevel%==0 (
    echo [OK]     Port 5555 UDP ouvert dans le pare-feu
) else (
    echo [INFO]   Port 5555 UDP : pas de regle explicite
)

:: ─── Bilan ───────────────────────────────────────────────────
echo.
echo ============================================================
if "%PY_OK%"=="1" if "%P3D_OK%"=="1" (
    echo  TOUT EST PRET -- Lancez LANCER_HOTE.bat ou LANCER_CLIENT.bat
) else (
    echo  DES ELEMENTS MANQUENT -- Lancez INSTALLER.bat
)
echo ============================================================
echo.
pause
