"""Regression: getaktete Kartenauflösung, Wundenschlange, Rabia, Schließer.

Deckt die Umbauten vom 2026-08-09 ab:
  1. Mehrkarten-Commit läuft getaktet (eine Karte sofort, der Rest im Abstand
     resolve_delay) – und ist erst danach fertig.
  2. Wunden fliegen NACH dem Push ein und meiden Gefahrenplätze.
  3. Rabias 20% gelten auch für abwendbare Gefahren.
  4. Der Wächter fängt auch GefahrHoch('schwäche', n) ab (nicht nur Deltas).
  5. Nach dem Schließer landet nichts mehr oben auf dem Nachziehstapel.
  6. „Objekt der Durchsuchungen" ist eine Effektzeile, kein Flag-Chip.

Start:  python _dev/_takt_wunden_test.py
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
from cards import (make_danger_card, make_insert_card, make_resource_card,
                   make_option_card, make_divine_option_card, make_raecher_card)
from carddata import CHARACTERS
from sprite import CardSprite
from config import SLOT_X, SLOT_Y, SLOT_COUNT, CT_DANGER

fails = 0


def check(cond, msg):
    global fails
    print(f"  [{'OK' if cond else 'FAIL'}] {msg}")
    if not cond:
        fails += 1


def fresh():
    gs = GameState(character=CHARACTERS[0])
    gs.slots = [None] * SLOT_COUNT
    gs.flying_cards = []
    gs.draw_pile = []
    return gs


def put(gs, idx, card):
    sp = CardSprite(card, SLOT_X[idx], SLOT_Y[idx], face_down=False)
    gs.slots[idx] = sp
    return sp


# ── 1) Getaktete Auflösung ────────────────────────────────────────────────────
print("1) Mehrkarten-Commit wird getaktet aufgelöst")
def geldquelle(n=1):
    """Kostenlose Optionskarte, die n Geld ausschüttet – klickbar und billig."""
    return make_option_card(("Geldquelle", [], [('geld', n, False)], None, 1))


gs = fresh()
gs.first_reshuffle_done   = True
gs.push_off_to_discard_rounds = 0
gs.resources['geld'] = 0
for i in range(3):
    put(gs, i, geldquelle())
    gs.click_slot(i)
check(len(gs.selection) == 3, f"3 Karten gewählt (ist {len(gs.selection)})")
gs.commit_turn()
check(gs.resources['geld'] == 1, f"nur die ERSTE Karte wirkt sofort (Geld={gs.resources['geld']})")
check(gs.resolve_active(), "die Auflösung läuft noch")
check(gs.is_animating(), "…und blockiert solange die Eingaben")
d = gs.resolve_delay()
gs.tick(d + 0.01)
check(gs.resources['geld'] == 2, f"nach einem Takt die zweite (Geld={gs.resources['geld']})")
gs.tick(d + 0.01)
check(gs.resources['geld'] == 3, f"nach zwei Takten die dritte (Geld={gs.resources['geld']})")
check(not gs.resolve_active(), "Queue leer")
for _ in range(60):
    gs.tick(0.05)
check(not gs.selection, "Zug abgeschlossen (Auswahl geleert)")

print("   Die Karten fliegen EINZELN weg, nicht erst am Zugende")
gs = fresh()
gs.first_reshuffle_done   = True
gs.push_off_to_discard_rounds = 0
gs.resources['geld'] = 0
for i in range(3):
    put(gs, i, geldquelle())
    gs.click_slot(i)
gs.commit_turn()
belegt = [i for i in range(3) if gs.slots[i] is not None]
check(belegt == [1, 2], f"nur die erste Karte hat ihren Slot verlassen (belegt: {belegt})")
gs.tick(gs.resolve_delay() + 0.01)
belegt = [i for i in range(3) if gs.slots[i] is not None]
check(belegt == [2], f"nach einem Takt ist die zweite unterwegs (belegt: {belegt})")
gs.tick(gs.resolve_delay() + 0.01)
check(all(gs.slots[i] is None for i in range(3)), "nach dem letzten Takt sind alle weg")

print("   Auren gelten für den ganzen Zug, egal in welcher Reihenfolge geklickt wird")
gs = fresh()
gs.first_reshuffle_done = True
gs.resources['kultist'] = 0
hund = make_insert_card('kellerverlag_kopieren')     # bunter_hund_aktiv
hund.inputs = []                                     # Reliquie sparen wir uns
put(gs, 0, hund)
put(gs, 1, make_option_card(("Kultquelle", [], [('kultist', 2, False)], None, 1)))
gs.click_slot(0)          # der Hund zuerst – er fliegt also zuerst weg
gs.click_slot(1)
gs.commit_turn()
for _ in range(200):
    gs.tick(0.05)
check(gs.resources['kultist'] == 4,
      f"Kultisten trotzdem verdoppelt (ist {gs.resources['kultist']}, erwartet 4)")

print("   Einkartenzug bleibt synchron")
gs = fresh()
gs.first_reshuffle_done = True
gs.resources['geld'] = 0
put(gs, 0, geldquelle(4))
gs.click_slot(0)
gs.commit_turn()
check(gs.resources['geld'] == 4 and not gs.resolve_active(),
      f"eine Karte wirkt sofort und ohne Queue (Geld={gs.resources['geld']})")

# ── 2) Wunden ────────────────────────────────────────────────────────────────
print("2) Wunden: erst der Push, dann der Einflug")
gs = fresh()
put(gs, 0, make_option_card(("Fueller", [('geld', 1, False)], [('vorrat', 1, False)], None, 1)))
vorher_pool = len(gs.wunden_pool)
gs._ziehe_wunde()
check(len(gs.wunden_pool) == vorher_pool,
      "beim Anmelden wird noch kein Platz aus dem Wundendeck genommen")
check(not any(sp is not None and getattr(sp.card, 'ist_wunde', False) for sp in gs.slots),
      "…und es liegt noch keine Wunde")
for _ in range(40):
    gs.tick(0.05)
check(len(gs.wunden_pool) == vorher_pool - 1, "nach dem Takt ist die Wunde gezogen")
check(any(sp is not None and getattr(sp.card, 'ist_wunde', False) for sp in gs.slots),
      "…und liegt auf dem Brett")

print("   Gefahrenplätze werden nachrangig gewählt")
gs = fresh()
# Slot 0 = Gefahr, Slot 5 = gewöhnliche Karte; alle übrigen Plätze sperren.
put(gs, 0, make_danger_card('geld', 1))
put(gs, 5, make_resource_card('geld', amount=1))
gs.wunden_pool = [1, 6]
check(gs._waehle_wunden_slot() == 6,
      f"Wunde wählt den Nicht-Gefahren-Platz (ist {gs._waehle_wunden_slot()})")
gs.wunden_pool = [1]
check(gs._waehle_wunden_slot() == 1,
      "…nimmt den Gefahrenplatz aber, wenn es der einzige ist")

print("   Tödliche Gefahren bleiben tabu, Fixplätze auch")
gs = fresh()
put(gs, 0, make_danger_card('geld', 5))
gs.slots[0].card.tödlich = True
gs.wunden_pool = [1]
check(gs._waehle_wunden_slot() is None, "kein Platz → keine Wunde, kein Tod")

# ── 3) Rabia ─────────────────────────────────────────────────────────────────
print("3) Rabia: 20% auf Gottesoptionen UND abwendbare Gefahren")
gs = fresh()
rabia  = make_insert_card('rabia')
gefahr = make_danger_card('geld', 3)
gott   = make_divine_option_card('geld', 1)
put(gs, 0, rabia)
put(gs, 1, gefahr)
put(gs, 2, gott)
basis_g = list(gefahr.inputs)
gs._refresh_dynamic_cards()
check(getattr(gefahr, 'rabatt_20', False), "abwendbare Gefahr trägt jetzt 20% Rabatt")
check(getattr(gott, 'rabatt_20', False), "Gottesoption unverändert mit 20% Rabatt")
guenstiger = gs.effective_inputs(gefahr)
check(guenstiger != basis_g, f"…und das schlägt auf die Kosten durch ({basis_g} → {guenstiger})")
gs.slots[0] = None
gs._refresh_dynamic_cards()
check(not getattr(gefahr, 'rabatt_20', False), "Rabia weg → Rabatt wieder weg")

print("   Passive Gefahren ohne Edukt bekommen keinen Chip")
gs = fresh()
put(gs, 0, make_insert_card('rabia'))
mond = make_danger_card('mond', 3)
put(gs, 1, mond)
gs._refresh_dynamic_cards()
check(not getattr(mond, 'rabatt_20', False),
      "nicht abkaufbare Gefahr bleibt ohne Rabattversprechen")

# ── 4) Wächter blockt Schwäche ───────────────────────────────────────────────
print("4) Wächter fängt auch GefahrHoch('schwäche', n) ab")
gs = fresh()
waechter = make_insert_card('waechter_karte')
waechter.uses = 10
put(gs, 0, waechter)
vor = len([c for c in gs.discard_pile if getattr(c, 'insert_key', None) == 'schwaecheanfall'])
gs._apply_danger_mod_list([('schwäche', 'upgrade_n', 3)])
nach = len([c for c in gs.discard_pile if getattr(c, 'insert_key', None) == 'schwaecheanfall'])
check(nach == vor, f"kein Schwächeanfall durchgekommen (ist {nach - vor})")
check(waechter.uses == 7, f"3 Leben bezahlt (uses={waechter.uses})")

gs = fresh()
vor = len([c for c in gs.discard_pile if getattr(c, 'insert_key', None) == 'schwaecheanfall'])
gs._apply_danger_mod_list([('schwäche', 'upgrade_n', 3)])
nach = len([c for c in gs.discard_pile if getattr(c, 'insert_key', None) == 'schwaecheanfall'])
check(nach - vor == 3, f"ohne Wächter kommen alle 3 durch (ist {nach - vor})")

# ── 5) Nach dem Schließer spawnt nichts mehr im Nachziehstapel ───────────────
print("5) Nach dem Schließer landet nichts mehr oben auf dem Nachziehstapel")
gs = fresh()
from cards import make_schließer_card
gs.draw_pile = [make_resource_card('geld'), make_schließer_card()]
check(gs._nachziehstapel_offen(), "Schließer im Stapel → Umlauf offen")
gs._lege_oben_auf_nachziehstapel(make_raecher_card())
check(getattr(gs.draw_pile[0], 'is_raecher', False), "Rächer kommt oben auf den Stapel")

gs.draw_pile = [make_resource_card('geld')]     # Schließer ist heraus
check(not gs._nachziehstapel_offen(), "Schließer raus → Umlauf geschlossen")
n_disc, n_draw = len(gs.discard_pile), len(gs.draw_pile)
gs._lege_oben_auf_nachziehstapel(make_raecher_card())
check(len(gs.discard_pile) == n_disc + 1 and len(gs.draw_pile) == n_draw,
      "jetzt geht der Rächer auf die Ablage statt in den Stapel")

print("   …auch der Zorn der Reliquiengefahr")
gs = fresh()
gs.draw_pile = []                       # kein Schließer mehr im Stapel
rel = make_danger_card('reliquie', 3)
put(gs, 0, rel)
n_disc = len(gs.discard_pile)
gs._apply_slot_card(rel)
check(not gs.draw_pile, f"keine Rächer im Nachziehstapel (ist {len(gs.draw_pile)})")
check(len(gs.discard_pile) - n_disc == 3, "die 3 Rächer liegen auf der Ablage")

# ── 6) Objekt der Durchsuchungen ─────────────────────────────────────────────
print("6) Objekt der Durchsuchungen ist eine Effektzeile, kein Chip")
kop = make_insert_card('kellerverlag_kopieren')
keys = [e.key for e in kop.effekte]
check('objekt_der_durchsuchungen' in keys, f"Effektzeile vorhanden (ist {keys})")
eff = next(e for e in kop.effekte if e.key == 'objekt_der_durchsuchungen')
check(eff.herkunft == 'pushoff', f"Herkunft pushoff (ist {eff.herkunft})")
check('Objekt der Durchsuchungen' not in kop.display_tags,
      f"kein Flag-Chip mehr (ist {sorted(kop.display_tags)})")
check(getattr(kop, 'objekt_der_durchsuchungen', False),
      "das Logik-Attribut bleibt erhalten")

print(f"\n{'ALLE TAKT-/WUNDEN-CHECKS OK' if fails == 0 else f'{fails} FEHLGESCHLAGEN'}")
sys.exit(1 if fails else 0)
