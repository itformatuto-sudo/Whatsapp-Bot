@echo off
REM 🚀 Démarrer le dashboard WBOT (Windows)
REM Usage: run_dashboard.bat

title WBOT Dashboard
cd /d "%~dp0"

echo 🤖 Lancement du dashboard WBOT...
echo 📍 Acces : http://localhost:8501
echo.
echo Appuyez sur Ctrl+C pour arreter
echo.

REM Verifie que le fichier existe
if not exist "flask_dashboard_v4.py" (
    echo ❌ Erreur : flask_dashboard_v4.py introuvable dans %cd%
    pause
    exit /b 1
)

REM Detecte une commande Python disponible
where python >nul 2>nul
if %errorlevel%==0 (
    python flask_dashboard_v4.py
    goto end
)

where py >nul 2>nul
if %errorlevel%==0 (
    py flask_dashboard_v4.py
    goto end
)

echo ❌ Erreur : Python introuvable dans le PATH.
echo    Installez Python depuis https://python.org
pause
exit /b 1

:end
echo.
echo Dashboard arrete.
pause
