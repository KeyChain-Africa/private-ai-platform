#!/bin/bash
DATE=$(date +%Y-%m-%d_%H-%M)
mkdir -p backups
tar -czf "backups/sunia_backup_$DATE.tar.gz" database/
echo "Sauvegarde créée : backups/sunia_backup_$DATE.tar.gz"
