@echo off
REM Script de démarrage du microservice

REM Créer l'environnement virtuel s'il n'existe pas
if not exist "venv" (
    echo Création de l'environnement virtuel...
    python -m venv venv
)

REM Activer l'environnement virtuel
call venv\Scripts\activate.bat

REM Installer les dépendances
echo Installation des dépendances...
pip install -r requirements.txt --quiet

REM Démarrer le serveur
echo.
echo ========================================
echo Démarrage du serveur...
echo ========================================
echo.
echo API disponible à: http://localhost:8000
echo Documentation: http://localhost:8000/docs
echo.

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
