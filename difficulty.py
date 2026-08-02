"""Schwierigkeitsmodus / Kampagne.

Zwei Kampagnen mit Schwierigkeitsgefälle, benannt nach den beiden großen
keltischen Feuerfesten:

    'beltane'  – EINFACH: das lichte Maifeuer.  +1 Runde Startphase je Charakter,
                 halbierte (aufgerundete) Freischalt-Anforderungen.
    'samhain'  – SCHWER:  die Nacht der Toten. Das Original, unverändert und
                 unvergeben.  Standardwert.

Persistiert in settings.json unter dem Schlüssel 'difficulty'. Highscores und
Niederlagen werden pro Kampagne getrennt gespeichert (siehe kulturspiel.py).
"""

import settings

EASY    = 'beltane'
HARD    = 'samhain'
DEFAULT = HARD          # Samhain ist das Original

_VALID = (EASY, HARD)


def get():
    """Aktuelle Kampagne ('beltane' | 'samhain')."""
    d = settings.get('difficulty')
    return d if d in _VALID else DEFAULT


def set(mode):
    if mode in _VALID:
        settings.set('difficulty', mode)


def is_easy():
    return get() == EASY


def toggle():
    """Wechselt die Kampagne und gibt die neue zurück."""
    set(HARD if get() == EASY else EASY)
    return get()


def effective_unlock_req(char):
    """Freischalt-Anforderung eines Charakters für die aktuelle Kampagne.

    Im einfachen Modus (Beltane) halbiert, aufgerundet (z. B. 5→3, 25→13).
    """
    req = char.get('unlock_req', 0)
    if is_easy():
        return -(-req // 2)
    return req


def start_protection_bonus():
    """Zusätzliche Startschutz-Runden (push_off_to_discard_rounds) im
    einfachen Modus. 0 im Original."""
    return 1 if is_easy() else 0
