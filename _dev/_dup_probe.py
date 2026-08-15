"""Probe: kann eine levelbare Gefahr unterhalb Max count>1 erreichen?
Treibt wiederholte Reshuffles mit Verdacht als dominanter Ressource."""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass

from gamestate import GameState
from carddata import CHARACTERS
from cards import MAX_DANGER_LEVEL, danger_max_level
from config import CT_DANGER

STATISCHE = None
try:
    from cards import STATISCHE_GEFAHREN as STATISCHE
except Exception:
    STATISCHE = set()

def invariant_broken(gs):
    bad = []
    for res, lv in gs.danger_levels.items():
        if res in STATISCHE:
            continue
        cnt = gs.danger_count(res)
        mx = danger_max_level(res)
        if 0 < lv < mx and cnt > 1:
            bad.append((res, lv, cnt))
        # auch: Level==0 aber Karten existieren = Desync
        if lv == 0 and cnt > 0:
            bad.append((res, lv, cnt, 'LEVEL0-DESYNC'))
        # Level gesetzt aber keine Karte
        if lv > 0 and cnt == 0:
            bad.append((res, lv, cnt, 'NOCARD-DESYNC'))
    return bad

def settle(gs, max_frames=600):
    for _ in range(max_frames):
        gs.tick(0.05)
        if gs.game_over or gs.game_won:
            return
        if (not gs.is_animating() and not gs.is_shuffling()
                and not gs.flying_cards and gs.shuffle_state == 'idle'):
            return

def clear_overlays(gs):
    if gs.danger_announcement is not None:
        gs.dismiss_danger_announcement(); return True
    if getattr(gs, 'pending_folge_choice', None) is not None:
        gs.confirm_folge_choice(0); return True
    if getattr(gs, 'pending_dual', None) is not None:
        try: gs.confirm_dual()
        except Exception: gs.dual_escape()
        return True
    if getattr(gs, 'ferne_wahl', None) is not None:
        # Diese Probe interessiert sich nur für Gefahren: Wahl sofort beenden,
        # sonst käme der Reshuffle nie zustande.
        gs.commit_ferne_wahl(None); return True
    return False

gs = GameState(character=CHARACTERS[0])
for k in gs.resources:
    gs.resources[k] = 0
gs.resources['verdacht'] = 60   # Verdacht dominiert → jedes Reshuffle upgradet Verdacht

while gs.draw_pile and any(s is None for s in gs.slots):
    gs._cascade_draw()
settle(gs)

print("Start: danger_levels=", {k: v for k, v in gs.danger_levels.items() if v}, flush=True)
for turn in range(40):
    if gs.game_over or gs.game_won:
        print(f"[Zug {turn}] game_over={gs.game_over} game_won={gs.game_won}")
        break
    # Overlays wegklicken
    guard = 0
    while clear_overlays(gs):
        settle(gs); guard += 1
        if guard > 20: break
    # verdacht hochhalten
    gs.resources['verdacht'] = 60
    gs.reshuffle_manual()
    settle(gs)
    # nach dem Reshuffle: noch offene Ankündigungen wegklicken
    guard = 0
    while clear_overlays(gs):
        settle(gs); guard += 1
        if guard > 20: break
    bad = invariant_broken(gs)
    vc = gs.danger_count('verdacht'); vl = gs.danger_levels.get('verdacht', 0)
    print(f"[Zug {turn}] verdacht Lv.{vl} ×{vc}  | alle: "
          + ", ".join(f"{r}:Lv{l}×{gs.danger_count(r)}"
                       for r, l in gs.danger_levels.items() if l), flush=True )
    if bad:
        print("  !!! INVARIANTE VERLETZT:", bad, flush=True)
        break
else:
    print("Keine Verletzung in 40 Zügen.", flush=True)
