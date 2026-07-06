import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

from gamestate import GameState
from carddata import CHARACTERS
from cards import make_danger_card, make_insert_card
from sprite import CardSprite
from config import SLOT_X, SLOT_Y

def fresh():
    gs = GameState(character=CHARACTERS[0])
    gs.draw_pile = []; gs.discard_pile = []
    gs.slots = [None]*len(gs.slots); gs.storage_slots = [None, None]
    gs.flying_cards = []
    for r in gs.danger_levels: gs.danger_levels[r] = 0
    gs.danger_announcement = None
    gs._danger_announcement_queue = []
    return gs

print("== Test A: militaerantwort + normale Verdacht-Gefahr Lv.1 ==")
gs = fresh()
gs.danger_levels['verdacht'] = 1
gs.discard_pile.append(make_danger_card('verdacht', 1))   # normale Lv.1
mil = make_insert_card('militaerantwort')
print("  militaerantwort: danger_for=", getattr(mil, 'danger_for', None),
      " danger_level=", getattr(mil, 'danger_level', '?'),
      " militaer_uebernimmt=", getattr(mil, 'militaer_uebernimmt', False))
gs.slots[0] = CardSprite(mil, SLOT_X[0], SLOT_Y[0], face_down=False)
print("  danger_levels['verdacht'] =", gs.danger_levels['verdacht'])
print("  danger_count('verdacht')  =", gs.danger_count('verdacht'),
      " -> Anzeige waere: Lv.%d x%d" % (gs.danger_levels['verdacht'], gs.danger_count('verdacht')))

print()
print("== Test B: militaerantwort wird beim Upgrade ueberschrieben? ==")
gs = fresh()
gs.danger_levels['verdacht'] = 1
mil = make_insert_card('militaerantwort')
gs.slots[0] = CardSprite(mil, SLOT_X[0], SLOT_Y[0], face_down=False)
gs.discard_pile.append(make_danger_card('verdacht', 1))
print("  vor Upgrade: count=", gs.danger_count('verdacht'),
      " slot0=", gs.slots[0].card.name)
gs._upgrade_danger('verdacht', announce=False)
print("  nach Upgrade: level=", gs.danger_levels['verdacht'],
      " count=", gs.danger_count('verdacht'),
      " slot0=", gs.slots[0].card.name,
      " militaer noch da?=", getattr(gs.slots[0].card, 'militaer_uebernimmt', False))
