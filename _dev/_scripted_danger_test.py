"""Regression: skriptgesteuerte Sondergefahren (Raserei, Aufstand, Militär-
antwort, Beschlagnahmung, Dämmerung) dürfen NICHT als Kaskaden-Gefahr zählen.

Hintergrund-Bug: diese Karten tragen per Default danger_for='verdacht'. Dadurch
- trieb eine einzelne Raserei den Verdacht-Zähler auf 2 ("zwei Lv.1-Verdacht-
  gefahren"), und
- ein Verdacht-Upgrade verwandelte die Raserei via _replace_danger_inplace in
  eine gewöhnliche Verdachtgefahr (Sondermechanik zerstört).
Fix: nur Karten aus make_danger_card tragen kaskaden_gefahr=True; _is_typed_danger
verlangt diese Flag.
"""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

from gamestate import GameState
from carddata import CHARACTERS
from cards import make_insert_card, make_danger_card, make_beschlagnahmung_card

fails = 0
def check(cond, msg):
    global fails
    print(("  [OK] " if cond else "  [FEHLT] ") + msg, flush=True)
    if not cond:
        fails += 1

def char(cid):
    return next(c for c in CHARACTERS if c['id'] == cid)

gs = GameState(character=char('altganove'))   # echte Verdacht-Startgefahr
for r in list(gs.danger_levels):
    gs.danger_levels[r] = 0
gs.danger_levels['verdacht'] = 1
# echte Kaskaden-Verdachtgefahr Lv.1 auf die Ablage
gs.discard_pile = [c for c in gs.discard_pile if not gs._is_typed_danger(c, 'verdacht')]
gs.draw_pile    = [c for c in gs.draw_pile    if not gs._is_typed_danger(c, 'verdacht')]
gs.discard_pile.append(make_danger_card('verdacht', 1))

print("1) make_danger_card-Gefahr zählt als Kaskade")
check(gs.danger_count('verdacht') == 1, "echte Verdachtgefahr Lv.1 → count 1")

print("2) Skriptgefahren zählen NICHT als Verdacht-Kaskade")
scripted = {
    'raserei':       make_insert_card('raserei'),
    'aufstand_3a':   make_insert_card('aufstand_3a'),
    'aufstand_3b':   make_insert_card('aufstand_3b'),
    'militaerantwort': make_insert_card('militaerantwort'),
    'beschlagnahmung': make_beschlagnahmung_card(),
}
for name, c in scripted.items():
    check(not gs._is_typed_danger(c, 'verdacht'),
          f"{name} (danger_for={getattr(c,'danger_for',None)}) NICHT als Verdacht gezählt")

print("3) Eine Raserei auf der Ablage lässt count unverändert (kein Phantom-Duplikat)")
gs.discard_pile.append(scripted['raserei'])
check(gs.danger_count('verdacht') == 1, "weiterhin count 1 (statt 2)")

print("4) Verdacht-Upgrade hebt nur die echte Gefahr und bewahrt die Raserei")
gs._upgrade_danger('verdacht')
raserei_left = sum(1 for c in gs.discard_pile if getattr(c, 'raserei_dynamic', False))
check(gs.danger_levels['verdacht'] == 2, "Level 1 → 2")
check(gs.danger_count('verdacht') == 1, "count bleibt 1 (kein Duplikat)")
check(raserei_left == 1, "Raserei-Karte unangetastet (nicht in Verdachtgefahr verwandelt)")

print("5) Invariante: jede Kaskadengefahr unter Lv.5 hat höchstens 1 Karte")
from cards import danger_max_level, STATISCHE_GEFAHREN
bad = []
for res, lv in gs.danger_levels.items():
    if res in STATISCHE_GEFAHREN:
        continue
    cnt = gs.danger_count(res)
    if 0 < lv < danger_max_level(res) and cnt > 1:
        bad.append((res, lv, cnt))
check(not bad, f"keine Mehrfach-Gefahr unter Max ({bad})")

print()
if fails:
    print(f"FEHLGESCHLAGEN: {fails} Check(s)")
    sys.exit(1)
print("ALLE SKRIPTGEFAHR-CHECKS OK")
