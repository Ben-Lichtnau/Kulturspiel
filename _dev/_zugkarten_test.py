"""Fokus-Test der „X Züge"-Karten: Auto-Commit, Doppelklick-Karenz, Speicherslot
und das Anhalten der Zug-Kette vor einem Gefahren-Overlay.

Geprüft wird:
  1) Slot: Klick auf eine Zug-Karte bestätigt NICHT sofort, sondern erst nach
     AUTO_COMMIT_DELAY – und ein Doppelklick in die Karenz fängt ihn ab.
  2) Speicherslot: dieselbe Karte verhält sich dort genauso (das fehlte ganz).
  3) Während der Karenz sind Einfachklicks tot (keine zweite Karte dazuwählen).
  4) Ein offenes Gefahren-Overlay hält die Auto-Push-Kette an und GIBT DIE
     EINGABEN FREI, statt sie hinter der Sperre weiterlaufen zu lassen.

Start:  python _dev/_zugkarten_test.py
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame; pygame.init(); pygame.display.set_mode((1, 1))

import carddata
from cards import Card
from config import CT_OPTION, DBLCLICK_MS
from gamestate import GameState
from sprite import CardSprite
from config import STORE_X, STORE_Y

fails = []
def check(cond, msg):
    print(("  [OK] " if cond else "  [FAIL] ") + msg)
    if not cond:
        fails.append(msg)


def _settle(gs, n=300):
    for _ in range(n):
        gs.tick(0.05)
        if not gs.is_animating() and not gs.is_shuffling() and not gs.flying_cards:
            return


def _zugkarte(name='Wochenlange Vorarbeit'):
    """Karte mit 3 Zügen: eigener Zug + 2 automatische Bestätigungen."""
    return Card(CT_OPTION, name, [('geld', 1, False)], [('wissen', 3, False)],
                uses=1, flags={'zuege_3'})


def _fresh(idx=11):
    """GameState mit reichlich Ressourcen und einer Zug-Karte auf Slot `idx`."""
    aspirant = next(c for c in carddata.CHARACTERS if c['id'] == 'aspirant')
    gs = GameState(character=aspirant)
    for k in gs.resources:
        gs.resources[k] = 200
    gs.resources['verdacht'] = 0
    while gs.draw_pile and any(s is None for s in gs.slots):
        gs._cascade_draw()
    _settle(gs)
    sp = gs.slots[idx]
    if sp is not None:
        sp.card = _zugkarte()
        sp.face_down = False
    gs.selection = []
    return gs, idx


# ── 0) Vorbedingung: Karenz > Doppelklick-Fenster ────────────────────────────
print("Karenz-Fenster:")
_gs, _ = _fresh()
check(_gs.AUTO_COMMIT_DELAY > DBLCLICK_MS / 1000.0,
      f"AUTO_COMMIT_DELAY ({_gs.AUTO_COMMIT_DELAY:.2f}s) > DBLCLICK_MS "
      f"({DBLCLICK_MS/1000.0:.2f}s)")
check(_zugkarte().zuege == 3, f"zuege_3 → zuege=3 (ist {_zugkarte().zuege})")
check(_zugkarte().push_extra == 2,
      f"zuege_3 → push_extra=2 (ist {_zugkarte().push_extra})")

# ── 1) Slot: Klick bestätigt erst nach der Karenz ────────────────────────────
print("\nSlot – Auto-Commit mit Karenz:")
gs, idx = _fresh()
turn_vorher = gs.turn_no
gs.click_slot(idx)
check(len(gs.selection) == 1, "Karte ist gewählt")
check(gs.turn_no == turn_vorher, "Zug NOCH NICHT bestätigt (Karenz läuft)")
check(gs.auto_commit_blocked(), "Karenz ist als laufend gemeldet")
gs.tick(0.1)
check(gs.turn_no == turn_vorher, "nach 0,1 s immer noch nicht bestätigt")
for _ in range(10):
    gs.tick(0.05)
check(gs.turn_no > turn_vorher, f"nach der Karenz bestätigt (Zug {gs.turn_no})")
check(not gs.auto_commit_blocked(), "Karenz abgeräumt")

# ── 2) Slot: Doppelklick in der Karenz fängt den Commit ab ───────────────────
print("\nSlot – Doppelklick legt in den Speicher statt zu bestätigen:")
gs, idx = _fresh()
gs.storage_active[0] = True
turn_vorher = gs.turn_no
gs.click_slot(idx)
gs.tick(0.05)                       # innerhalb des Doppelklick-Fensters
gs.double_click_slot_to_storage(idx)
check(not gs.auto_commit_blocked(), "Doppelklick hat die Karenz abgeräumt")
check(gs.selection == [], "Karte wieder aus der Auswahl")
_settle(gs)
check(gs.turn_no == turn_vorher, "Zug NICHT bestätigt")
check(gs.storage_slots[0] is not None
      and gs.storage_slots[0].card.zuege == 3, "Zug-Karte liegt im Speicher")

# ── 3) Speicherslot: gleiche Behandlung wie ein normaler Slot ────────────────
print("\nSpeicherslot – Auto-Commit (fehlte bisher komplett):")
gs, idx = _fresh()
gs.storage_active[0] = True
gs.storage_slots[0] = CardSprite(_zugkarte(), STORE_X[0], STORE_Y)
gs.slots[idx] = None
turn_vorher = gs.turn_no
gs.click_storage_slot(0)
check(len(gs.selection) == 1 and gs.selection[0]['kind'] == 'storage',
      "Speicher-Karte ist gewählt")
check(gs.turn_no == turn_vorher, "Zug NOCH NICHT bestätigt (Karenz läuft)")
check(gs.auto_commit_blocked(), "Karenz läuft auch vom Speicherslot aus")
for _ in range(10):
    gs.tick(0.05)
check(gs.turn_no > turn_vorher, f"nach der Karenz bestätigt (Zug {gs.turn_no})")
check(gs.auto_push_remaining == 2,
      f"2 Zwangszüge angefordert (ist {gs.auto_push_remaining})")

# ── 4) Karenz sperrt Einfachklicks auf andere Karten ─────────────────────────
print("\nKarenz sperrt Einfachklicks:")
gs, idx = _fresh()
gs.click_slot(idx)
vorher = len(gs.selection)
for j in range(12):
    if j != idx and gs.slots[j] is not None:
        gs.click_slot(j)
check(len(gs.selection) == vorher,
      f"keine zweite Karte dazugewählt (Auswahl {len(gs.selection)})")
gs.click_slot(idx)          # Einfachklick in der 50-ms-Lücke
check(len(gs.selection) == vorher, "Zug-Karte bleibt gewählt (nicht abgewählt)")

# ── 5) Gefahren-Overlay hält die Zug-Kette an ────────────────────────────────
print("\nGefahren-Overlay stoppt die Auto-Push-Kette:")
gs, idx = _fresh()
gs.start_auto_push(4)
check(gs.auto_push_active(), "Kette läuft, Eingaben gesperrt")
gs.danger_announcement = {'card': _zugkarte(), 'old_level': 1, 'new_level': 2,
                          'old_count': 1, 'new_count': 1}
check(not gs.auto_push_active(),
      "Overlay offen → Eingaben FREI (Overlay ist wegklickbar)")
rest = gs.auto_push_remaining
for _ in range(40):
    gs.tick(0.05)           # 2 s: ohne Fix wären das ~2 Commits
check(gs.auto_push_remaining == rest,
      f"Kette steht still, {rest} Züge bleiben offen (ist {gs.auto_push_remaining})")
check(gs.turn_no == 1, f"kein Commit im Hintergrund (Zug {gs.turn_no})")
gs.dismiss_danger_announcement()
check(gs.auto_push_active(), "nach dem Wegklicken läuft die Kette weiter")

print()
if fails:
    print(f"{len(fails)} FEHLER:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("ALLES OK [OK]")
