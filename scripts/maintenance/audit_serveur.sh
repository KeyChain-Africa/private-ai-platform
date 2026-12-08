#!/bin/bash
echo "=========================================================="
echo "   SOLUTECH AI — AUDIT INFRASTRUCTURE SERVEUR (PHASE 1)   "
echo "=========================================================="
echo ""
echo "[1] SYSTÈME D'EXPLOITATION"
uname -a
grep -E '^(PRETTY_NAME|VERSION)=' /etc/os-release 2>/dev/null
echo ""
echo "[2] PROCESSEUR (CPU)"
lscpu | grep -E 'Model name|Socket|Core|Thread|CPU\(s\):'
echo ""
echo "[3] MÉMOIRE VIVE (RAM)"
free -h
echo ""
echo "[4] CARTE GRAPHIQUE (GPU & VRAM)"
if command -v nvidia-smi &> /dev/null; then
    nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv,noheader
else
    echo "Aucun GPU NVIDIA détecté (Mode inférence CPU uniquement)."
fi
echo ""
echo "[5] ESPACE DISQUE DISPONIBLE"
df -h / | awk 'NR==1 || NR==2 {print $1, $2, $3, $4, $5}'
echo ""
echo "[6] OUTILS DE CONTENEURISATION"
docker --version 2>/dev/null || echo "Docker : Non installé"
docker compose version 2>/dev/null || echo "Docker Compose : Non installé"
echo "=========================================================="
