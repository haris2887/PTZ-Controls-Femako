#!/bin/sh
# Femako PTZ Controller - Touch Portal Plugin
# Targets Python 3.11 explicitly

cd "$(dirname "$0")"

# Try python3.11 explicitly first
if command -v python3.11 >/dev/null 2>&1; then
    python3.11 femako_ptz.py
elif command -v python3 >/dev/null 2>&1; then
    python3 femako_ptz.py
else
    python femako_ptz.py
fi
