#!/bin/bash
# Script de démarrage pour Linux/macOS

# Créer l'environnement virtuel s'il n'existe pas
if [ ! -d "venv" ]; then
    echo "Création de l'environnement virtuel..."
    python3 -m venv venv
fi

# Activer l'environnement virtuel
source venv/bin/activate

# Installer les dépendances
echo "Installation des dépendances..."
pip install -r requirements.txt --quiet

# Démarrer le serveur
echo ""
echo "========================================"
echo "Démarrage du serveur..."
echo "========================================"
echo ""
echo "API disponible à: http://localhost:8000"
echo "Documentation: http://localhost:8000/docs"
echo ""

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
