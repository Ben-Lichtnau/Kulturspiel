"""Regression: Bürgerkrieg-Neubau 2026-08-05 (buergerkrieg_dauert_an + die vier
Übeltäter Schläger/Dieb/Schwarzassasin/Blender). Umgebaut 2026-08-05:
buergerkrieg_dauert_an ist nicht mehr passiv – Edukt 10 Kultist/10 Kontakt ist
der Bailout (bezahlt → X, zerstört, kein Effekt); ungenutzt geschoben (/) löst
DREI eigene Effektzeilen aus (Verdacht→Lv.0, Beschlagnahmung entfernt, 5x
Übeltäter). Zweite Revision (gleicher Tag): Pushoff-Schaden der Übeltäter läuft
jetzt komplett übers Effektsystem (derive_effekte, Effektzeile unten), nicht
mehr über display_tags-Chips oben – Schläger nutzt dafür das generische
ungenutzt_danger_mods, Dieb/Schwarzassasin/Blender je ein eigenes Flag.

Dritte Revision (2026-08-08): der Ziehungspool heißt BUERGERKRIEG_POOL (vorher
UEBELTAETER_KEYS) und enthält als fünften Eintrag die Beutekarte
'unheilige_gueter' (CT_OPTION, 3 Kultist → 3 Reliquie, einmalig ⇒ X X) – nicht
jede gezogene Karte ist also noch eine Gefahr.

Prüft:
  1) buergerkrieg_dauert_an: Ausgänge (X/), Bailout ohne Nebeneffekt,
     ungenutzt-Pushoff MIT allen 3 Chaos-Effekten, Effektzeilen-Cache
     (card.effekte enthält alle 3 als getrennte Einträge); Pool-Inhalt
     (5 Keys, alle baubar) + Eigenschaften der Beutekarte.
  2) Schläger/Dieb/Schwarzassasin: Pushoff-Effekte (Wunde x3 / Ressourcenverlust
     / Schwarze Wunde) UND ihre Effektzeilen (card.effekte), KEINE display_tags
     mehr für den Pushoff-Schaden.
  3) Blender: live Edukt (X=11-Slotindex) + Schattenspender-Schwellen-Aura.
  4) Vergiftet Wunden (Schwarzassasin sichtbar): jede gezogene Wunde wird schwarz.

Kein Spielcode – reines Prüfwerkzeug. Start: python _dev/_buergerkrieg_test.py
"""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

from gamestate import GameState
from carddata import CHARACTERS, BUERGERKRIEG_POOL
from cards import (make_insert_card, make_beschlagnahmung_card, card_ausgaenge,
                   make_schließer_card,
                   AUSGANG_ZERSTOERT, AUSGANG_ABLAGE, CT_DANGER, CT_OPTION)
from sprite import CardSprite

fails = 0
def check(cond, msg):
    global fails
    print(("  [OK] " if cond else "  [FEHLT] ") + msg, flush=True)
    if not cond:
        fails += 1

def char(cid):
    return next(c for c in CHARACTERS if c['id'] == cid)

def fresh_gs():
    gs = GameState(character=char('altganove'))
    for r in list(gs.danger_levels):
        gs.danger_levels[r] = 0
    gs.draw_pile = []
    gs.discard_pile = []
    gs.slots = [None] * len(gs.slots)
    return gs

print("1) buergerkrieg_dauert_an: Bailout (X) vs. ungenutzt (/) + Chaos-Effekt")
card = make_insert_card('buergerkrieg_dauert_an')
check(not getattr(card, 'passiv', False), "Karte ist NICHT mehr passiv")
check(getattr(card, 'buergerkrieg_ende', False), "buergerkrieg_ende-Flag gesetzt")
check(card.disposition == 'abnutzung', f"disposition=abnutzung (ist {card.disposition})")
check(card.inputs == [('kultist', 10, False), ('kontakt', 10, False)],
      f"Bailout-Edukt 10 Kultist + 10 Kontakt (ist {card.inputs})")
use, push = card_ausgaenge(card)
check(use == AUSGANG_ZERSTOERT, f"Nutzung-Ausgang X (ist {use})")
check(push == AUSGANG_ABLAGE, f"Pushoff-Ausgang / (ist {push})")
eff_keys = [e.key for e in card.effekte]
check('buergerkrieg_ende' in eff_keys, f"Übeltäter-Effektzeile im Cache (card.effekte={eff_keys})")
check(any(k.startswith('gefahr_set_verdacht') for k in eff_keys),
      f"Verdacht-Lv.0-Effektzeile im Cache (card.effekte={eff_keys})")
check(any(k.startswith('ufolge') for k in eff_keys),
      f"Beschlagnahmung-Effektzeile (ungenutzt_folgekarten) im Cache (card.effekte={eff_keys})")
check(len(eff_keys) == 3, f"genau 3 getrennte Effektzeilen (sind {len(eff_keys)}: {eff_keys})")
check(not card.display_tags, f"kein display_tags-Chip mehr für den Chaos-Effekt (ist {card.display_tags})")

print("  1a) Bailout bezahlt (used_this_round=True) -> kein Chaos-Effekt")
gs = fresh_gs()
gs.danger_levels['verdacht'] = 3
gs.discard_pile.append(make_insert_card('beschlagnahmung'))
card2 = make_insert_card('buergerkrieg_dauert_an')
card2.used_this_round = True
sp = CardSprite(card2, 0, 0)
before_n = len(gs.draw_pile)
gs._arrive_destroyed_effects(sp)
check(gs.danger_levels.get('verdacht') == 3, "Verdacht-Level unverändert (Bailout bezahlt)")
check(any(c.name == 'Beschlagnahmung' for c in gs.discard_pile), "Beschlagnahmung-Karte NICHT entfernt")
check(len(gs.draw_pile) == before_n, "keine Übeltäter eingemischt")

print("  1b) Ungenutzt geschoben (used_this_round=False) -> Chaos-Effekt feuert")
gs = fresh_gs()
gs.danger_levels['verdacht'] = 3
gs.discard_pile.append(make_insert_card('beschlagnahmung'))
card3 = make_insert_card('buergerkrieg_dauert_an')
card3.used_this_round = False
sp = CardSprite(card3, 0, 0)
# Der Schließer muss im Stapel liegen: seit dem Umbau wird nur in einen noch
# OFFENEN Umlauf eingemischt, sonst gehen die Karten auf die Ablage.
gs.draw_pile.append(make_schließer_card())
before_n = len(gs.draw_pile)
still_flying = []
gs._arrive_normal_landing(sp, still_flying)
check(gs.danger_levels.get('verdacht', -1) == 0, f"Verdacht-Level auf 0 (ist {gs.danger_levels.get('verdacht')})")
check(not any(c.name == 'Beschlagnahmung' for c in gs.discard_pile), "Beschlagnahmung-Karte entfernt")
check(len(gs.draw_pile) - before_n == 5, f"5 Bürgerkriegskarten in den Nachziehstapel gemischt (sind {len(gs.draw_pile) - before_n})")
# Der Pool enthält seit 2026-08-08 auch die Beutekarte 'Unheilige Güter'
# (CT_OPTION, kein danger_for) – die Gefahr-Invarianten gelten nur für die vier
# Übeltäter, nicht mehr für jede gezogene Karte.
_neu    = [c for c in gs.draw_pile if not getattr(c, 'schließer', False)]
_gefahr = [c for c in _neu if c.card_type == CT_DANGER]

# Die Zahl ist dynamisch: 5, dann 6, 7 … je ungenutztem Push-off. Sie steht so
# auch in der Effektzeile (ohne erklärenden Zusatz – nur die Zahl).
def _zeilen_n(c):
    return next(e for e in c.effekte if e.key == 'buergerkrieg_ende').params['n']

_dyn = make_insert_card('buergerkrieg_dauert_an')
check(_zeilen_n(_dyn) == 5, f"Effektzeile startet bei 5 (ist {_zeilen_n(_dyn)})")
for _erwartet in (5, 6, 7):
    gs2 = fresh_gs()
    gs2.draw_pile = [make_schließer_card()]
    _dyn.used_this_round = False
    _vor = len(gs2.draw_pile)
    gs2._arrive_normal_landing(CardSprite(_dyn, 0, 0), [])
    check(len(gs2.draw_pile) - _vor == _erwartet,
          f"Push-off mischt {_erwartet} ein (sind {len(gs2.draw_pile) - _vor})")
    check(_zeilen_n(_dyn) == _erwartet + 1,
          f"Effektzeile zeigt danach {_erwartet + 1} (ist {_zeilen_n(_dyn)})")
check(all(c.danger_for == 'buergerkrieg' for c in _gefahr), "alle neuen GEFAHR-Karten danger_for='buergerkrieg'")
check(all(c.name == 'Unheilige Güter' for c in _neu if c.card_type != CT_DANGER),
      f"einzige Nicht-Gefahr im Pool ist die Beute (ist {[c.name for c in _neu if c.card_type != CT_DANGER]})")
check(not any(getattr(c, 'kaskaden_gefahr', False) for c in _neu), "keine der neuen Karten ist kaskaden_gefahr")

print("  1c) Pool: 4 Übeltäter + 1 Beutekarte, alle wirklich ziehbar")
check(len(BUERGERKRIEG_POOL) == 5, f"Pool hat 5 Einträge (ist {BUERGERKRIEG_POOL})")
check('unheilige_gueter' in BUERGERKRIEG_POOL, "'unheilige_gueter' liegt im Pool")
for _k in BUERGERKRIEG_POOL:
    try:
        _c = make_insert_card(_k)
        check(True, f"Pool-Key '{_k}' baubar -> {_c.name}")
    except Exception as _e:
        check(False, f"Pool-Key '{_k}' NICHT baubar: {_e!r}")
ug = make_insert_card('unheilige_gueter')
check(ug.card_type == CT_OPTION, f"Unheilige Güter ist CT_OPTION (ist {ug.card_type})")
check(ug.inputs == [('kultist', 3, False)], f"Edukt 3 Kultist (ist {ug.inputs})")
check(ug.outputs == [('reliquie', 3, False)], f"Produkt 3 Reliquie (ist {ug.outputs})")
ug_use, ug_push = card_ausgaenge(ug)
check(ug_use == AUSGANG_ZERSTOERT and ug_push == AUSGANG_ZERSTOERT,
      f"Ausgänge X X – genutzt wie ungenutzt zerstört (ist {ug_use}/{ug_push})")

print("2) Schläger/Dieb/Schwarzassasin: Pushoff-Effekte + Effektzeilen")
gs = fresh_gs()
still_flying = []
verletzung_vorher = len(gs.wunden_pool)
sl = make_insert_card('schlaeger')
check(sl.card_type == 'danger', "Schläger ist CT_DANGER")
check(sl.disposition == 'abnutzung', "Schläger disposition=abnutzung")
check(sl.ungenutzt_danger_mods == [('verletzung', 3)],
      f"Schläger-Schaden ist Daten (ungenutzt_danger_mods), kein Codeliteral (ist {sl.ungenutzt_danger_mods})")
sl_eff_keys = [e.key for e in sl.effekte]
check(any(k.startswith('gefahr_') for k in sl_eff_keys),
      f"Schläger-Effektzeile im Cache (unten), nicht als Chip (card.effekte={sl_eff_keys})")
check('Schläger' not in sl.display_tags, f"kein display_tags-Chip mehr für Schläger-Schaden (ist {sl.display_tags})")
sp = CardSprite(sl, 0, 0)
gs._arrive_pushed_danger(sp, still_flying)
gs.flush_wunden_queue()   # Wunden fliegen jetzt getaktet ein – hier sofort setzen
check(len(gs.wunden_pool) == verletzung_vorher - 3, f"Schläger-Pushoff: 3 Wunden gezogen (Pool {len(gs.wunden_pool)} statt {verletzung_vorher-3})")

gs = fresh_gs()
gs.resources['geld'] = 5; gs.resources['vorrat'] = 5; gs.resources['reliquie'] = 5
db = make_insert_card('dieb')
check(db.inputs == [('kultist', 5, True)], f"Dieb-Edukt recyclebar (ist {db.inputs})")
check(getattr(db, 'dieb_verlust', False), "Dieb trägt dieb_verlust-Flag")
db_eff_keys = [e.key for e in db.effekte]
check('dieb_verlust' in db_eff_keys, f"Dieb-Effektzeile im Cache (card.effekte={db_eff_keys})")
check('Dieb' not in db.display_tags, f"kein display_tags-Chip mehr für Dieb-Schaden (ist {db.display_tags})")
sp = CardSprite(db, 0, 0)
gs._arrive_pushed_danger(sp, still_flying)
check(gs.resources['geld'] == 2 and gs.resources['vorrat'] == 2 and gs.resources['reliquie'] == 2,
      f"Dieb-Pushoff: -3/-3/-3 (ist geld={gs.resources['geld']} vorrat={gs.resources['vorrat']} reliquie={gs.resources['reliquie']})")

gs = fresh_gs()
frei_vorher = len(gs.wunden_pool)
sa = make_insert_card('schwarzassasin')
check(getattr(sa, 'vergiftet_wunden', False), "Schwarzassasin trägt vergiftet_wunden-Flag (Aura)")
check(getattr(sa, 'schwarzassasin_wunde', False), "Schwarzassasin trägt schwarzassasin_wunde-Flag (Pushoff-Schaden)")
sa_eff_keys = [e.key for e in sa.effekte]
check('schwarzassasin_wunde' in sa_eff_keys, f"Schwarzassasin-Effektzeile im Cache (card.effekte={sa_eff_keys})")
check('Vergiftet Wunden' in sa.display_tags, "Vergiftet-Wunden-Aura bleibt als Chip (ist ein Dauereffekt, kein Pushoff-Schaden)")
check('Schwarzassasin' not in sa.display_tags, f"kein display_tags-Chip mehr für den Pushoff-Schaden (ist {sa.display_tags})")
sp = CardSprite(sa, 0, 0)
gs._arrive_pushed_danger(sp, still_flying)
gs.flush_wunden_queue()   # Wunden fliegen jetzt getaktet ein – hier sofort setzen
check(len(gs.wunden_pool) == frei_vorher - 1, "Schwarzassasin-Pushoff: 1 Wunde gezogen")
platz = next((sp2 for sp2 in gs.slots if sp2 is not None), None)
check(platz is not None and 'Schwarz' in platz.card.name,
      f"Schwarzassasin-Pushoff legt eine SCHWARZE Wunde (Karte: {getattr(platz, 'card', None) and platz.card.name})")

print("3) Blender: live Edukt + Schattenspender-Aura")
gs = fresh_gs()
vd = make_insert_card('blender')
check(getattr(vd, 'blender_dynamic', False), "blender_dynamic-Flag gesetzt")
check(getattr(vd, 'blender_reset', False), "blender_reset-Flag gesetzt (Pushoff-Schaden)")
vd_eff_keys = [e.key for e in vd.effekte]
check('blender_reset' in vd_eff_keys, f"Blender-Effektzeile im Cache (card.effekte={vd_eff_keys})")
check('Blender' in vd.display_tags and 'auf 0' not in vd.display_tags.get('Blender', ''),
      f"Blender-Chip nur noch Kosten-Erklärung, kein Pushoff-Schaden (ist {vd.display_tags.get('Blender')!r})")
still_flying_vd = []
gs.resources['wissen'] = 20
gs.slots[0] = CardSprite(vd, 0, 0, face_down=False)
gs._arrive_pushed_danger(CardSprite(vd, 0, 0), still_flying_vd)
check(gs.resources['wissen'] == 0, f"Blender-Pushoff: Wissen auf 0 (ist {gs.resources['wissen']})")
gs.slots[0] = None
gs.slots[0] = CardSprite(vd, 0, 0, face_down=False)
gs._refresh_dynamic_cards()
check(vd.inputs == [('kultist', 11, False)], f"Slot 0 -> X=11 (ist {vd.inputs})")
check(vd.requirements == [('wissen', 11, 'req')], f"Slot 0 -> Wissen-Schwelle 11 (ist {vd.requirements})")
gs.slots[0] = None
gs.slots[7] = CardSprite(vd, 0, 0, face_down=False)
gs._refresh_dynamic_cards()
check(vd.inputs == [('kultist', 4, False)], f"Slot 7 -> X=4 (ist {vd.inputs})")
gs.slots[7] = None
gs.slots[11] = CardSprite(vd, 0, 0, face_down=False)
gs._refresh_dynamic_cards()
check(vd.inputs == [('kultist', 0, False)], f"Slot 11 -> X=0 (ist {vd.inputs})")

gs = fresh_gs()
gs.slots[5] = CardSprite(vd, 0, 0, face_down=False)
base3 = gs.slot_wissen_thresholds[3]
base8 = gs.slot_wissen_thresholds[8]
check(gs._effective_slot_threshold(3) == base3 + 10, f"Slot 3 (hinter Blender@5) +10 (ist {gs._effective_slot_threshold(3)}, base {base3})")
check(gs._effective_slot_threshold(8) == base8, f"Slot 8 (vor Blender@5) unverändert (ist {gs._effective_slot_threshold(8)}, base {base8})")
gs.slots[5] = None

print("4) Vergiftet Wunden: NUR die passierte Wunde wird schwarz (keine globale Aura)")
gs = fresh_gs()
sa2 = make_insert_card('schwarzassasin')
gs._place_wunde(1, schwarz=False)   # Board-Slot 0 – wird vom Schwarzassasin passiert
gs._place_wunde(7, schwarz=False)   # Board-Slot 6 – bleibt unberührt
wunde_slot0 = gs.slots[0].card
wunde_slot6 = gs.slots[6].card
check(not getattr(wunde_slot0, 'schwarze_wunde', False), "Wunde auf Slot 0 startet normal")
check(not getattr(wunde_slot6, 'schwarze_wunde', False), "Wunde auf Slot 6 startet normal")

gs.draw_pile = [sa2]
gs._cascade_draw()
check(gs.slots[1] is not None and gs.slots[1].card is sa2,
      f"Schwarzassasin überspringt Slot 0 (Wunde) und landet auf Slot 1 (ist Slot1={getattr(gs.slots[1], 'card', None) and gs.slots[1].card.name})")
check(getattr(wunde_slot0, 'schwarze_wunde', False), "passierte Wunde (Slot 0) ist jetzt schwarz")
check(not getattr(wunde_slot6, 'schwarze_wunde', False), "NICHT passierte Wunde (Slot 6) bleibt normal – keine globale Aura")

frei = len(gs.wunden_pool)
gs._ziehe_wunde(schwarz=False)
gs.flush_wunden_queue()   # Wunden fliegen jetzt getaktet ein – hier sofort setzen
neue_wunde = next((sp2.card for sp2 in gs.slots
                    if sp2 is not None and getattr(sp2.card, 'ist_wunde', False)
                    and sp2.card is not wunde_slot0 and sp2.card is not wunde_slot6), None)
check(neue_wunde is not None and not getattr(neue_wunde, 'schwarze_wunde', False),
      "eine NEU gezogene Wunde bleibt normal, obwohl Schwarzassasin im Spiel ist (kein globaler Aura-Bug mehr)")

print(f"\n{'ALLE BÜRGERKRIEG-CHECKS OK' if fails == 0 else f'{fails} FEHLGESCHLAGEN'}")
sys.exit(1 if fails else 0)
