"""Persistente Spieleinstellungen (settings.json)."""

import json
import os

from paths import user_data_dir

_FILE = os.path.join(user_data_dir(), 'settings.json')

_defaults = {
    'resolution_idx': 0,   # Index in config.RESOLUTIONS
    'fullscreen':     False,
    'language':       'DE',  # Sprache: 'DE' | 'EN' | 'ES'
    # Kampagne: 'beltane' (einfach) | 'samhain' (schwer, Original).
    # Beltane ist NUR die Voreinstellung des allerersten Starts – sie bestimmt,
    # welche der beiden im Hauptmenü markiert ist, bevor der Spieler gewählt
    # hat. Die Kampagnenwahl selbst läuft unverändert (kulturspiel:
    # run_campaign_select, einmalig beim ersten „Neues Spiel"). Muss zu
    # difficulty.DEFAULT passen.
    'difficulty':     'beltane',
    # Abstand, in dem die Karten eines Mehrkarten-Zuges nacheinander aufgelöst
    # werden (Sekunden). Regler in den Optionen, Grenzen s. config.
    'resolve_delay':  0.4,
}
_data: dict = {}


def load():
    global _data
    _data = dict(_defaults)
    try:
        with open(_FILE, encoding='utf-8') as f:
            _data.update(json.load(f))
    except Exception:
        pass


def save():
    try:
        with open(_FILE, 'w', encoding='utf-8') as f:
            json.dump(_data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def get(key):
    return _data.get(key, _defaults.get(key))


def set(key, value):
    _data[key] = value
    save()


def reset():
    """Setzt ALLE Einstellungen auf die Auslieferungswerte zurück
    (Optionen → „Fortschritt löschen: Alles")."""
    global _data
    _data = dict(_defaults)
    save()


load()
