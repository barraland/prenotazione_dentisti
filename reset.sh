#!/bin/bash
# Reset DB + sync Google Calendar
# Uso: ./reset.sh

cd "$(dirname "$0")"
echo "Fermo l'app se è in esecuzione..."
fuser -k 9999/tcp 2>/dev/null
sleep 1

echo "Reset database + Calendar sync..."
python3 reset_db.py

echo ""
echo "Riavvio l'app..."
python3 main.py
