#!/bin/bash
set -e
echo "=== Installation de SUNIA (IA Souveraine d'Entreprise) ==="
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt
mkdir -p database
echo "Installation terminée ! Lancez SUNIA avec : ./venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"
