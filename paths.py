"""Zentrale Ablage für nutzerspezifische Daten (Highscores, Saves, Settings).

Im normalen Skriptbetrieb (`python kulturspiel.py`) liegt alles wie bisher
neben den .py-Dateien – bequem für die Entwicklung.

Als gefrorene .exe (PyInstaller --onefile) zeigt __file__ jedoch in einen
temporären Entpackordner, der beim Beenden gelöscht wird. Dort dürfen wir
nichts Dauerhaftes speichern. Deshalb schreiben wir dann nach
%APPDATA%\\Kulturspiel (bzw. ins Home-Verzeichnis als Fallback).
"""

import os
import sys

APP_NAME = 'Kulturspiel'


def user_data_dir():
    """Verzeichnis für persistente Spieldaten. Wird bei Bedarf angelegt."""
    if getattr(sys, 'frozen', False):
        # Als .exe gebündelt -> stabiler, nutzerspezifischer Ort.
        base = os.environ.get('APPDATA') or os.path.expanduser('~')
        path = os.path.join(base, APP_NAME)
    else:
        # Als Skript -> wie bisher direkt im Projektordner.
        path = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(path, exist_ok=True)
    return path
