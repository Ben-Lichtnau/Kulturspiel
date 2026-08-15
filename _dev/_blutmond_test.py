"""Regression: Blutmond-Schützer (Mond-Gefahr ab Lv.4).

Prüft das Konzept „Der Blutmond zieht weiter":
  - Mond-Gefahr ist auf JEDER Stufe passiv und ohne Edukt (nicht abwendbar).
  - Lv.4/5 tragen 'schützt' mit `level` Leben, kein 'macht_unverwundbar' mehr.
  - Die Flag 'macht_unverwundbar' existiert nirgends mehr im Spiel.
  - Der Mond-Schützer VERANKERT sich nicht (er weicht seiner eigenen
    Eskalation nicht aus) – anders als Wächter / Rächer in Ketten.
  - Verbrauchte Leben → Karte zerstört → 'Der Blutmond hält an' verschwindet
    und danger_levels['mond'] fällt auf 0. Beide Verbrauchswege:
    Schwäche-/Verletzungs-Block und Abfang einer tödlichen Gefahr.

Start:  python _dev/_blutmond_test.py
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
from cards import make_danger_card, make_insert_card
from carddata import CHARACTERS
from sprite import CardSprite
from config import SLOT_X, SLOT_Y, SLOT_COUNT

fails = 0


def check(cond, msg):
    global fails
    print(f"  [{'OK' if cond else 'FAIL'}] {msg}")
    if not cond:
        fails += 1


def neues_spiel():
    return GameState(CHARACTERS[0])


def lege_in_slot(gs, card, idx):
    sp = CardSprite(card, SLOT_X[idx], SLOT_Y[idx], face_down=False)
    gs.slots[idx] = sp
    return sp


def blutmond_liegt(gs):
    name = 'Der Blutmond hält an'
    for sp in gs.slots + list(gs.storage_slots):
        if sp is not None and sp.card.name == name and not sp.destroying:
            return True
    return any(c.name == name
               for c in gs.draw_pile + gs.discard_pile
               + gs.weitere_optionen_pile + gs.archiv_pile)


print('1) Kartenaufbau je Stufe')
for lv in range(1, 6):
    c = make_danger_card('mond', lv)
    check(c.passiv and not c.inputs,
          f'Lv.{lv}: passiv und ohne Edukt')
    check(not hasattr(c, 'macht_unverwundbar'),
          f'Lv.{lv}: kein macht_unverwundbar-Attribut mehr')
    if lv >= 4:
        check(c.schützt and c.uses == lv and c.mond_schützer,
              f'Lv.{lv}: schützt mit {lv} Leben')
        check(any(e.key == 'blutmond_weiter' and e.herkunft == 'zerstörung'
                  for e in c.effekte),
              f'Lv.{lv}: Effektzeile „Der Blutmond zieht weiter" (Herkunft zerstörung)')
    else:
        check(not c.schützt and not c.mond_schützer,
              f'Lv.{lv}: (noch) kein Schützer')
check(make_danger_card('mond', 5).tödlich and not make_danger_card('mond', 4).tödlich,
      'nur Lv.5 ist tödlich')

print('2) macht_unverwundbar ist restlos aus dem Spiel')
import cards
check(all(s.tag_key != 'UNVERWUNDBAR' for s in cards.FLAG_DISPLAY),
      'kein UNVERWUNDBAR-Chip mehr in FLAG_DISPLAY')
check('macht_unverwundbar' not in cards.SIMPLE_FLAG_ATTRS,
      'nicht mehr in SIMPLE_FLAG_ATTRS')
check(not hasattr(GameState, '_macht_unverwundbar_active'),
      'gamestate._macht_unverwundbar_active entfernt')

print('3) Der Mond-Schützer verankert sich NICHT (kein Selbstschutz)')
gs = neues_spiel()
mond = lege_in_slot(gs, make_danger_card('mond', 4), 3)
check(not gs._ist_schützer(mond), 'Mond Lv.4 zählt nicht als verankerbarer Schützer')
waechter = lege_in_slot(gs, make_insert_card('waechter_karte'), 4)
check(gs._ist_schützer(waechter), 'Der Wächter dagegen schon')
# Volles Brett: der Push MUSS den Mond herausschieben, nicht den Wächter.
gs2 = neues_spiel()
for i in range(SLOT_COUNT):
    lege_in_slot(gs2, make_insert_card('meine_wunde'), i)
    gs2.slots[i].card.fixplatz_slot = None      # gewöhnliche Karten
lege_in_slot(gs2, make_danger_card('mond', 4), SLOT_COUNT - 1)
check(gs2._push_verlierer(gs2.slots, True) == SLOT_COUNT - 1,
      'volles Brett: der Mond-Schützer ist der Push-Verlierer')
gs2.slots[SLOT_COUNT - 1] = None
lege_in_slot(gs2, make_insert_card('waechter_karte'), SLOT_COUNT - 1)
check(gs2._push_verlierer(gs2.slots, True) == SLOT_COUNT - 2,
      'derselbe Platz mit Wächter: der verankert sich, ein anderer fällt')

print('4) Leben über Schwäche-Block verbraucht → Blutmond zieht weiter')
gs = neues_spiel()
gs.danger_levels['mond'] = 4
gs._place_folgekarte('blutmond_haelt_an', 'ablage')
lege_in_slot(gs, make_danger_card('mond', 4), 2)
check(blutmond_liegt(gs), 'Vorbedingung: „Der Blutmond hält an" liegt im Spiel')
check(gs._waechter_blockt('schwäche', 3) == 3, '3 Schwäche-Stufen geblockt')
check(gs.slots[2] is not None and gs.slots[2].card.uses == 1,
      'noch 1 Leben übrig, Karte liegt noch')
check(blutmond_liegt(gs), 'Blutmond bleibt, solange Leben übrig sind')
check(gs._waechter_blockt('schwäche', 1) == 1, 'letztes Leben verbraucht')
check(gs.slots[2] is None, 'Mond-Schützer aus dem Slot aufgelöst')
check(gs.danger_levels['mond'] == 0, 'danger_levels[mond] auf 0 zurückgesetzt')
check(not blutmond_liegt(gs), '„Der Blutmond hält an" ist aus dem Spiel')

print('5) Leben über den Abfang einer tödlichen Gefahr verbraucht')
gs = neues_spiel()
gs.danger_levels['mond'] = 5
gs._place_folgekarte('blutmond_haelt_an', 'ablage')
lege_in_slot(gs, make_danger_card('mond', 5), 1)
tot = make_danger_card('verdacht', 5)
check(gs._try_launch_schützer(tot), 'Mond-Schützer startet den Abfang')
for _ in range(600):                     # Flug + Auflösung austaktten
    gs.tick(1 / 60)
    if gs.danger_levels['mond'] == 0:
        break
check(gs.danger_levels['mond'] == 0,
      'pauschal 5 Leben → Schützer vergeht, Mond-Gefahr auf 0')
check(not blutmond_liegt(gs), '„Der Blutmond hält an" ist aus dem Spiel')
check(not gs.game_over, 'die tödliche Gefahr wurde abgefangen – keine Niederlage')

print()
print('ALLE BLUTMOND-CHECKS OK' if fails == 0 else f'{fails} FEHLER')
sys.exit(1 if fails else 0)
