"""Headless-Smoke-Test (Sicherheitsnetz für Refactors).

Prüft zwei Dinge ohne Fenster:
  1) RENDER: jede Kartenvariante wird auf eine Surface gezeichnet (fängt
     Renderer-Abstürze – relevant für Titel/Ressourcen/Tag-Änderungen).
  2) SIMULATION: pro Charakter wird ein GameState aufgebaut, die Hand
     ausgeteilt, und ein "Affen"-Spieler benutzt sichtbare Karten +
     mischt mehrfach (fängt Logik-Abstürze in tick/push_off/reshuffle).

Start:  python _smoke_test.py
Exit-Code 0 = alles ok, 1 = mindestens ein Fehler, 2 = Timeout (Stuck-Abbruch).

Stuck-Sicherung: Ein Watchdog bricht den Lauf ab, wenn SMOKE_TIMEOUT Sekunden
(Default 30) lang kein Fortschritt mehr gemeldet wurde – verhindert endlos
hängende Läufe. Limit anpassbar:  SMOKE_TIMEOUT=120 python _smoke_test.py
"""
import os
import sys
import threading
import time
import traceback

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame
pygame.init()
pygame.display.set_mode((1, 1))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    CARD_W, CARD_H, BG_COLOR, CT_DANGER, SLOT_COUNT,
)
from cards import (
    make_option_card, make_divine_option_card, make_danger_card,
    make_insert_card, make_special_card, make_raecher_card,
    make_raecher_eternal_card, make_schließer_card, MAX_DANGER_LEVEL,
    danger_max_level,
)
from carddata import (
    BASE_OPTION_DATA, INSERT_CARD_DATA, GOD_OPTION_BASES,
    DANGER_BASES, SPECIAL_CARD_DATA, CHARACTERS,
)
from gamestate import GameState
from renderer import Renderer

errors = []

# ── Stuck-Sicherung (Watchdog) ───────────────────────────────────────────────
# Bricht den Test ab, wenn SMOKE_TIMEOUT s lang kein Fortschritt (Heartbeat)
# mehr gemeldet wurde. Cross-platform – kein SIGALRM nötig, läuft auch unter
# Windows. Hartes os._exit, damit auch echte Endlosschleifen in der Spiellogik
# sterben (ein langsamer, aber fortschreitender Lauf wird NIE gekillt, weil der
# Heartbeat dann ständig erneuert wird).
_TIMEOUT_S = float(os.environ.get('SMOKE_TIMEOUT', '30'))
_beat = time.monotonic()
_stage = 'start'


def _touch(stage=None):
    """Heartbeat: signalisiert dem Watchdog Fortschritt (optional mit Stelle)."""
    global _beat, _stage
    _beat = time.monotonic()
    if stage is not None:
        _stage = stage


def _watchdog():
    while True:
        time.sleep(1.0)
        idle = time.monotonic() - _beat
        if idle > _TIMEOUT_S:
            sys.stderr.write(
                f"\n[TIMEOUT] Kein Fortschritt seit {idle:.0f}s "
                f"(Stelle: {_stage}) – Abbruch nach {_TIMEOUT_S:.0f}s-Limit.\n"
            )
            sys.stderr.flush()
            try:
                sys.stdout.flush()
            except Exception:
                pass
            os._exit(2)


threading.Thread(target=_watchdog, daemon=True).start()


def _record(label, exc):
    errors.append(label)
    print(f"  [FAIL] {label}\n    {exc.__class__.__name__}: {exc}")
    traceback.print_exc()


# ─────────────────────────────────────────────────────────────────────────────
# 1) RENDER: jede Karte auf eine Surface zeichnen
# ─────────────────────────────────────────────────────────────────────────────
def _all_cards():
    cards = []
    for data in BASE_OPTION_DATA:
        try:
            cards.append((f"option:{data[0]}", make_option_card(data)))
        except Exception as e:
            _record(f"make_option_card({data[0]})", e)
    for res in GOD_OPTION_BASES:
        for lv in range(1, 6):
            cards.append((f"god:{res}:{lv}", make_divine_option_card(res, lv)))
    for res in DANGER_BASES:
        for lv in range(1, danger_max_level(res) + 1):
            cards.append((f"danger:{res}:{lv}", make_danger_card(res, lv)))
    for key in INSERT_CARD_DATA:
        try:
            cards.append((f"insert:{key}", make_insert_card(key)))
        except Exception as e:
            _record(f"make_insert_card({key})", e)
    for key in SPECIAL_CARD_DATA:
        try:
            cards.append((f"special:{key}", make_special_card(key)))
        except Exception as e:
            _record(f"make_special_card({key})", e)
    cards.append(("raecher", make_raecher_card()))
    for lv in range(1, 6):
        cards.append((f"raecher_eternal:{lv}", make_raecher_eternal_card(lv)))
    cards.append(("schließer", make_schließer_card()))
    return cards


def test_render():
    print("RENDER-Test …")
    r = Renderer(pygame.Surface((1, 1)))
    r._verdacht_now = 7
    r._beschlagnahmung_target = ('geld', 4)
    surf = pygame.Surface((CARD_W, CARD_H))
    n = 0
    for label, card in _all_cards():
        _touch(f"render:{label}")
        surf.fill(BG_COLOR)
        r.screen = surf
        r._flag_tag_rects = []
        r._card_ref_rects = []
        try:
            is_danger = card.card_type == CT_DANGER
            r.draw_card(card, 0, 0, affordable=True,
                        highlight_danger=is_danger, pulse_lift=0)
            n += 1
        except Exception as e:
            _record(f"draw_card({label})", e)
    print(f"  {n} Karten gerendert.")


# ─────────────────────────────────────────────────────────────────────────────
# 2) SIMULATION: GameState pro Charakter "durchspielen"
# ─────────────────────────────────────────────────────────────────────────────
# Obergrenze für Nachzieh- + Ablagestapel während der Simulation. Darüber
# bricht der Lauf des Charakters kontrolliert ab (s. test_simulation).
_DECK_LIMIT = int(os.environ.get('SMOKE_DECK_LIMIT', '250'))


def _settle(gs, max_frames=400):
    """Tickt bis nichts mehr animiert/mischt (oder Frame-Limit)."""
    for _ in range(max_frames):
        gs.tick(0.05)
        if gs.game_over or gs.game_won:
            return
        if not gs.is_animating() and not gs.is_shuffling() \
                and not gs.flying_cards and gs.shuffle_state == 'idle':
            return


def _clear_overlays(gs):
    """Beantwortet wartende Overlays defensiv, gibt True wenn etwas getan wurde."""
    if gs.danger_announcement is not None:
        gs.dismiss_danger_announcement(); return True
    if gs.pending_folge_choice is not None:
        gs.confirm_folge_choice(0); return True
    if gs.pending_dual is not None:
        # confirm_dual() SCHWEIGT, wenn die Aufteilung unvollständig ist und
        # keine Seite 'nichts' heißt (gamestate.confirm_dual: schlichtes return).
        # Der Affe teilt aber nie auf – ohne den Escape-Nachschlag bliebe das
        # Overlay für immer offen und der Test hinge, bis der Watchdog zuschlägt.
        try:
            gs.confirm_dual()
        except Exception:
            gs.dual_escape()
        if gs.pending_dual is not None:
            gs.dual_escape()
        return True
    if gs.pending_card_target is not None:
        # erstes sichtbares Slot-Ziel anklicken, sonst abbrechen
        for i, sp in enumerate(gs.slots):
            if sp is not None and not sp.face_down:
                gs.click_slot(i); break
        gs.pending_card_target = None
        return True
    if getattr(gs, 'pending_erleuchtung_discard', None) is not None:
        gs.pending_erleuchtung_discard = None; return True
    if getattr(gs, 'ferne_wahl', None) is not None:
        # Rundenende-Wahl der Fernen Zukunft: erste freie Karte nehmen, danach
        # den Preis bezahlen. Ohne das hinge jeder Reshuffle für immer.
        while gs.ferne_wahl is not None:
            frei = [i for i, c in enumerate(gs.ferne_wahl['cards']) if c is not None]
            if not frei:
                gs.commit_ferne_wahl(None)
                break
            gs.commit_ferne_wahl(frei[0])
        return True
    return False


def test_simulation():
    print("SIMULATION-Test …")
    for char in CHARACTERS:
        label = char['name']
        _touch(f"sim:{label}")
        try:
            gs = GameState(character=char)
            # üppige Ressourcen, damit Commits bezahlbar sind
            for k in gs.resources:
                gs.resources[k] = 50
            gs.resources['verdacht'] = 0
            # Hand austeilen
            while gs.draw_pile and any(s is None for s in gs.slots):
                gs._cascade_draw()
            _settle(gs)

            commits = 0
            for step in range(220):
                _touch(f"sim:{label}:step{step}")
                if gs.game_over or gs.game_won:
                    break
                if _clear_overlays(gs):
                    _settle(gs)
                    continue
                if gs.is_animating() or gs.is_shuffling() or gs.flying_cards:
                    gs.tick(0.05)
                    continue
                # genug Ressourcen nachfüllen
                for k in gs.resources:
                    if k != 'verdacht' and gs.resources[k] < 20:
                        gs.resources[k] = 50
                # Notbremse: Der Affe wendet nie ALLE Gefahren ab, und auf
                # Maximalstufe VERDOPPELT sich die Kartenzahl bei jedem Mischen.
                # Ohne Deckel wächst das Deck exponentiell (58 → 130 000 Karten
                # in gut zehn Runden), und weil tick() pro Frame über sämtliche
                # Stapel läuft (_refresh_dynamic_cards), kriecht der Test dann
                # nur noch. Das ist kein Fehler, den dieser Test finden soll –
                # ein echter Spieler wäre längst tot. Also abbrechen und sagen,
                # warum: der Lauf hat bis hierhin ohnehin alles abgedeckt.
                deckgroesse = len(gs.draw_pile) + len(gs.discard_pile)
                if deckgroesse > _DECK_LIMIT:
                    print(f"  [i]  {label}: bei Zug {gs.turn_no} abgebrochen – "
                          f"Deck auf {deckgroesse} Karten angewachsen "
                          f"(Gefahren-Verdopplung, siehe _DECK_LIMIT).")
                    break
                # eine sichtbare, anklickbare Option/Gefahr wählen + committen.
                # GEFAHREN ZUERST: das ist nicht nur realistischer (ein Spieler
                # wendet ab, was ihn umbringt), es hält auch die Gefahrenstufen
                # unten und damit das Deck klein – der Test bleibt schnell.
                picked = False
                kandidaten = [i for i, sp in enumerate(gs.slots)
                              if sp is not None and not sp.face_down
                              and not getattr(sp.card, 'passiv', False)]
                kandidaten.sort(key=lambda i: gs.slots[i].card.card_type != CT_DANGER)
                for i in kandidaten:
                    c = gs.slots[i].card
                    try:
                        gs.click_slot(i)
                    except Exception as e:
                        _record(f"sim[{label}].click_slot({c.name})", e)
                        raise
                    picked = True
                    break
                if picked and not _clear_overlays(gs):
                    gs.commit_turn(); commits += 1
                else:
                    gs.reshuffle_manual()
                _settle(gs)
            print(f"  [OK] {label}: {commits} Commits, Zug {gs.turn_no}")
        except Exception as e:
            _record(f"sim[{label}]", e)


if __name__ == '__main__':
    test_render()
    test_simulation()
    print()
    if errors:
        print(f"FEHLER: {len(errors)} Problem(e):")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("ALLES OK [OK]")
    sys.exit(0)
