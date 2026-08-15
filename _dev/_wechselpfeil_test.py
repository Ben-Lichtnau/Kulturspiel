"""Fokus-Test des Wechselpfeils (flip_option / flip_blocked_reason).

Geprüft wird:
  1) Wechseln MITTEN IN EINER AUSWAHL ist erlaubt – bezahlt wird aber aus dem,
     was nach der Auswahl übrig bleibt (keine doppelte Ausgabe).
  2) Die Karte, die selbst vorausgewählt ist, lässt sich NICHT wechseln
     (ihr Auswahleintrag zeigte sonst auf eine Karte, die es nicht mehr gibt).
  3) FLIP_COOLDOWN: derselbe Pfeil ist 2 s gesperrt – ein Doppelklick dreht die
     Karte nicht mehr sofort zurück. Nach Ablauf geht es wieder.
  4) Die Sperre hängt an DIESER Karte, nicht am Brett: der Nachbarslot bleibt frei.

Start:  python _dev/_wechselpfeil_test.py
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame; pygame.init(); pygame.display.set_mode((1, 1))

import carddata
from cards import make_option_card
from config import CT_OPTION
from gamestate import GameState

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


def _option(name):
    data = next(d for d in carddata.BASE_OPTION_DATA if d[0] == name)
    return make_option_card(data)


# Ein Paar mit Gegenkarte: Großeinkauf ↔ Marktstand.
PAAR_A, PAAR_B = 'Großeinkauf', 'Marktstand'


def _fresh(idx=11, zweit_idx=10):
    """Brett mit einer wechselbaren Option auf `idx` und einer schlichten,
    bezahlbaren Option auf `zweit_idx` (die wird vorausgewählt)."""
    aspirant = next(c for c in carddata.CHARACTERS if c['id'] == 'aspirant')
    gs = GameState(character=aspirant)
    for k in gs.resources:
        gs.resources[k] = 200
    gs.resources['verdacht'] = 0
    while gs.draw_pile and any(s is None for s in gs.slots):
        gs._cascade_draw()
    _settle(gs)
    for i, nm in ((idx, PAAR_A), (zweit_idx, PAAR_B)):
        sp = gs.slots[i]
        assert sp is not None, f'Slot {i} leer'
        sp.card      = _option(nm)
        sp.face_down = False
    return gs


print('1) Wechsel während einer laufenden Auswahl:')
gs = _fresh()
gs.click_slot(10)                      # andere Karte vorwählen
check(len(gs.selection) == 1, f'eine Karte vorausgewählt (ist {len(gs.selection)})')
vorrat_vor = gs.resources['vorrat']
check(gs.flip_blocked_reason(11) is None,
      f'Wechsel erlaubt trotz Auswahl (Grund: {gs.flip_blocked_reason(11)})')
gs.flip_option(11)
check(gs.slots[11].card.name == PAAR_B,
      f'Karte gewechselt zu {PAAR_B} (ist {gs.slots[11].card.name})')
cost_res, cost_amt = gs.switch_cost()
check(gs.resources['vorrat'] == vorrat_vor - (cost_amt if cost_res == 'vorrat' else 0),
      f'einmal bezahlt ({vorrat_vor} → {gs.resources["vorrat"]})')
check(len(gs.selection) == 1, 'die Auswahl steht unverändert')

print('\n2) Kosten werden gegen den Auswahl-Rest gerechnet:')
gs = _fresh()
cost_res, cost_amt = gs.switch_cost()
braucht = sum(c for res, c, _r in gs.effective_inputs(gs.slots[10].card)
              if res == cost_res)
assert braucht, f'{PAAR_B} zahlt kein {cost_res} – Testaufbau taugt nicht'
# Genau eine Einheit zu wenig für BEIDES: die Auswahl geht, der Wechsel nicht.
gs.resources[cost_res] = braucht + cost_amt - 1
gs.click_slot(10)
check(len(gs.selection) == 1, 'die Auswahl selbst ist bezahlbar')
check(gs.flip_blocked_reason(11) == 'kosten',
      f'gesperrt, weil die Auswahl die {cost_res} schon verplant hat '
      f'(Grund: {gs.flip_blocked_reason(11)})')
# Eine Einheit mehr, und beides geht zusammen.
gs.resources[cost_res] += 1
check(gs.flip_blocked_reason(11) is None,
      f'mit einer Einheit mehr wieder erlaubt (Grund: {gs.flip_blocked_reason(11)})')

print('\n3) Die vorausgewählte Karte selbst ist tabu:')
gs = _fresh()
gs.click_slot(11)                          # DIE wechselbare Karte wählen
check(len(gs.selection) == 1, 'Karte 11 ist gewählt')
check(gs.flip_blocked_reason(11) == 'auswahl',
      f'Wechsel der eigenen Auswahl gesperrt (Grund: {gs.flip_blocked_reason(11)})')
gs.flip_option(11)
check(gs.slots[11].card.name == PAAR_A, 'Karte unverändert')

print('\n4) Sperrfrist gegen den Doppelklick:')
gs = _fresh()
gs.flip_option(11)
check(gs.slots[11].card.name == PAAR_B, 'erster Wechsel ging durch')
check(gs.flip_blocked_reason(11) == 'cooldown',
      f'sofortiger zweiter Klick gesperrt (Grund: {gs.flip_blocked_reason(11)})')
gs.flip_option(11)
check(gs.slots[11].card.name == PAAR_B, 'nicht zurückgedreht')
check(gs.flip_blocked_reason(10) is None,
      'der Nachbarpfeil bleibt frei (Sperre hängt an der Karte)')
# Frist abwarten
for _ in range(int(gs.FLIP_COOLDOWN / 0.05) + 2):
    gs.tick(0.05)
check(gs.flip_cooldown_left(11) == 0.0,
      f'Frist abgelaufen (Rest {gs.flip_cooldown_left(11):.2f}s)')
check(gs.flip_blocked_reason(11) is None,
      f'danach wieder erlaubt (Grund: {gs.flip_blocked_reason(11)})')
gs.flip_option(11)
check(gs.slots[11].card.name == PAAR_A, 'jetzt zurückgewechselt')

print()
if fails:
    print(f'{len(fails)} FEHLER:')
    for f in fails:
        print('  -', f)
    sys.exit(1)
print('ALLE WECHSELPFEIL-CHECKS OK')
