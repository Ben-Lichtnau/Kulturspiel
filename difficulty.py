"""Schwierigkeitsmodus / Kampagne.

Zwei Kampagnen mit Schwierigkeitsgefälle, benannt nach den beiden großen
keltischen Feuerfesten:

    'beltane'  – EINFACH: das lichte Maifeuer.  Berufe werfen das Doppelte ab,
                 halbierte (aufgerundete) Freischalt-Anforderungen.
    'samhain'  – SCHWER:  die Nacht der Toten. Das Original, unverändert und
                 unvergeben.  Standardwert.

Persistiert in settings.json unter dem Schlüssel 'difficulty'. Highscores und
Niederlagen werden pro Kampagne getrennt gespeichert (siehe kulturspiel.py).
"""

import settings

EASY    = 'beltane'
HARD    = 'samhain'
# Voreinstellung des allerersten Starts: im Hauptmenü ist Beltane markiert,
# solange der Spieler nichts gewählt hat. Samhain bleibt das Original – an der
# Kampagnenwahl selbst ändert das nichts, die läuft weiter einmalig beim ersten
# „Neues Spiel". Muss zu settings._defaults['difficulty'] passen.
DEFAULT = EASY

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


def job_output_factor():
    """Faktor auf den Ertrag der Berufe (INSERT_CARD_DATA['job_*']).

    Der Beltane-Vorteil sitzt bewusst HIER und nicht mehr in zusätzlichen
    Startschutz-Runden: Berufe sind der Boden des Spiels – wer nichts mehr
    hat, hat immer noch sie. Wird dieser Boden verdoppelt, ist die einfache
    Kampagne dort leichter, wo es dem Spieler wirklich hilft (in der Klemme),
    ohne irgendeine Frist zu verschieben.
    """
    return 2 if is_easy() else 1
