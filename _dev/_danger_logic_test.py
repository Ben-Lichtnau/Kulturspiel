"""Gezielter Test des H-Modells für levelbare Gefahren (Upgrade/Downgrade/Set).

Kein Fenster nötig. Prüft die Invarianten:
  - Level 1–4: immer genau EINE Karte (inplace, Slot bleibt).
  - Level 5: Anzahl = Zweierpotenz; Upgrade verdoppelt, Downgrade halbiert.
  - Set: normalisiert auf eine Karte; gleiche Stufe = abgefangen.
  - Upgrade nimmt NIE eine Gefahr aus ihrem Slot.
"""
import os, sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gamestate import GameState
from cards import make_danger_card
from carddata import CHARACTERS
from sprite import CardSprite
from config import SLOT_X, SLOT_Y

fails = []
def check(cond, msg):
    print(("  [OK] " if cond else "  [FAIL] ") + msg)
    if not cond:
        fails.append(msg)

def fresh():
    gs = GameState(character=CHARACTERS[0])
    # alles leeren, kontrollierte Ausgangslage
    gs.draw_pile = []
    gs.discard_pile = []
    gs.slots = [None] * len(gs.slots)
    gs.storage_slots = [None, None]
    gs.flying_cards = []
    for r in gs.danger_levels:
        gs.danger_levels[r] = 0
    # Overlay-Queue still
    gs.danger_announcement = None
    gs._danger_announcement_queue = []
    return gs

def drain_announce(gs):
    gs.danger_announcement = None
    gs._danger_announcement_queue = []

# Prüfobjekt: eine gewöhnliche, nicht-statische Ressourcengefahr (Max 5).
# Hier stand bis 2026-08-08 'verletzung' – das ist seit dem Kaskaden-Ausbau
# keine Gefahr mehr, sondern eine Begleitkarte (Meine Wunde), steht also gar
# nicht mehr in danger_levels. Der Test brach deshalb gleich im ersten Check
# mit KeyError ab und prüfte seither NICHTS.
RES = 'geld'

print("1) Upgrade 0→5 hält genau eine Karte (inplace)")
gs = fresh()
for target in range(1, 6):
    gs._upgrade_danger(RES, announce=False)
    check(gs.danger_levels[RES] == target, f"Level == {target}")
    check(gs.danger_count(RES) == 1, f"Anzahl == 1 bei Lv.{target}")

print("2) Upgrade ab Lv.5 verdoppelt (1→2→4→8)")
gs = fresh()
gs.danger_levels[RES] = 5
gs.discard_pile.append(make_danger_card(RES, 5))  # 1 Karte
for expect in (2, 4, 8):
    gs._upgrade_danger(RES, announce=False)
    check(gs.danger_count(RES) == expect, f"Anzahl == {expect}")
    check(gs.danger_levels[RES] == 5, "Level bleibt 5")

print("3) Downgrade bei Lv.5-Cluster halbiert (8→4→2→1, bleibt Lv.5)")
for expect in (4, 2, 1):
    gs._downgrade_danger(RES, announce=False)
    check(gs.danger_count(RES) == expect, f"Anzahl == {expect}")
    check(gs.danger_levels[RES] == 5, "Level bleibt 5")

print("4) Downgrade bei Lv.5 Einzelkarte → Lv.4 Einzelkarte")
gs._downgrade_danger(RES, announce=False)
check(gs.danger_levels[RES] == 4, "Level == 4")
check(gs.danger_count(RES) == 1, "Anzahl == 1")

print("5) Downgrade 4→0 (bannen)")
for target in (3, 2, 1, 0):
    gs._downgrade_danger(RES, announce=False)
    check(gs.danger_levels[RES] == target, f"Level == {target}")
check(gs.danger_count(RES) == 0, "keine Karte mehr nach Bannen")

print("6) Upgrade nimmt Gefahr NIE aus dem Slot")
gs = fresh()
gs.danger_levels[RES] = 2
sp = CardSprite(make_danger_card(RES, 2), SLOT_X[0], SLOT_Y[0], face_down=False)
gs.slots[0] = sp
gs._upgrade_danger(RES, announce=False)
check(gs.slots[0] is sp, "Slot-Sprite-Objekt unverändert (nicht geräumt)")
check(gs.slots[0].card.danger_level == 3, "Karte im Slot inplace auf Lv.3")
check(gs.danger_count(RES) == 1, "weiterhin genau eine Karte")

print("7) Set: gleiche Stufe → abgefangen (keine Änderung)")
gs = fresh()
gs.danger_levels[RES] = 5
for _ in range(4):
    gs.discard_pile.append(make_danger_card(RES, 5))  # 4 Karten
before = gs.danger_count(RES)
gs._set_danger(RES, 5, announce=True)
check(gs.danger_count(RES) == before == 4, "4 Karten bleiben unangetastet")
check(gs.danger_announcement is None, "kein Overlay bei gleicher Stufe")

print("8) Set 5×4 → Lv.3: normalisiert auf eine Karte Lv.3")
drain_announce(gs)
gs._set_danger(RES, 3, announce=True)
check(gs.danger_levels[RES] == 3, "Level == 3")
check(gs.danger_count(RES) == 1, "genau eine Karte")
ann = gs.danger_announcement
check(ann is not None and ann['dir'] == 'down', "Overlay-Richtung 'down'")
check(ann['old_count'] == 4 and ann['new_count'] == 1, "old_count 4 → new_count 1")

print("9) Set von 0 → Lv.4: spawnt eine Karte (neue Gefahr)")
gs = fresh()
gs._set_danger(RES, 4, announce=True)
check(gs.danger_levels[RES] == 4, "Level == 4")
check(gs.danger_count(RES) == 1, "genau eine Karte")
check(gs.danger_announcement['dir'] == 'up', "Overlay-Richtung 'up'")

print("10) Delta-Split: +3 von Lv.4 → Lv.5 ×4 (drei Einzelschritte)")
gs = fresh()
gs.danger_levels[RES] = 4
gs.discard_pile.append(make_danger_card(RES, 4))
class _C:  # minimaler Karten-Stub mit danger_mods
    mond_danger = False
    danger_mods = [(RES, 3)]
gs._apply_danger_mods(_C())
check(gs.danger_levels[RES] == 5, "Level == 5")
check(gs.danger_count(RES) == 4, "Anzahl == 4 (1→1 bei 4→5, dann ×2, ×2)")

print("11) Statische Gefahr (gelehrter) bleibt Einzelkarte bis Lv.10, kein Cluster")
gs = fresh()
STAT = 'gelehrter'
for target in range(1, 11):
    gs._upgrade_danger(STAT, announce=False)
    check(gs.danger_count(STAT) == 1, f"statisch: genau 1 Karte bei Lv.{target}")
check(gs.danger_levels[STAT] == 10, "statisch cappt bei Lv.10")
gs._upgrade_danger(STAT, announce=False)
check(gs.danger_count(STAT) == 1, "statisch verdoppelt NICHT am Max")
gs._downgrade_danger(STAT, announce=False)
check(gs.danger_levels[STAT] == 9 and gs.danger_count(STAT) == 1,
      "statisch: Downgrade Lv.10→9, weiterhin 1 Karte")

print("12) Overlay rendert für alle Ankündigungs-Formen")
from renderer import Renderer
from config import WIDTH, HEIGHT, BG_COLOR
r = Renderer(pygame.Surface((WIDTH, HEIGHT)))
shapes = {
    'neu (0→1)':   dict(res=RES, dir='up',   old_level=0, new_level=1, old_count=0, new_count=1),
    'verstärkt':   dict(res=RES, dir='up',   old_level=2, new_level=3, old_count=1, new_count=1),
    'verdoppelt':  dict(res=RES, dir='up',   old_level=5, new_level=5, old_count=4, new_count=8),
    'halbiert':    dict(res=RES, dir='down', old_level=5, new_level=5, old_count=8, new_count=4),
    'geschwächt':  dict(res=RES, dir='down', old_level=3, new_level=2, old_count=1, new_count=1),
    'gebannt':     dict(res=RES, dir='down', old_level=1, new_level=0, old_count=1, new_count=0),
    'set runter':  dict(res=RES, dir='down', old_level=5, new_level=3, old_count=4, new_count=1),
}
for label, base in shapes.items():
    ann = dict(base)
    ann['card']     = make_danger_card(RES, max(1, ann['new_level']))
    ann['old_card'] = make_danger_card(RES, max(1, ann['old_level']))
    gs = fresh(); gs.danger_announcement = ann
    r.screen = pygame.Surface((WIDTH, HEIGHT)); r.screen.fill(BG_COLOR)
    try:
        r.draw_danger_announcement_overlay(gs)
        check(True, f"Overlay '{label}' gerendert")
    except Exception as e:
        check(False, f"Overlay '{label}': {e.__class__.__name__}: {e}")

print()
if fails:
    print(f"FEHLER: {len(fails)} Checks fehlgeschlagen")
    sys.exit(1)
print("ALLE DANGER-LOGIK-CHECKS OK")
