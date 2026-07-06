"""Fokus-Test der scalable-Mechanik (k/n-Level, Mehrfach-Aktivierung, Kontakt).

Prüft die Kernlogik direkt (ohne die Animations-Maschinerie):
  1) Mehrfach-Aktivierung in click_slot: k zählt herunter, Reset bei k=0.
  2) _scalable_on_discard: Level-up bei Vollnutzung (+n Kontakt ab Stufe 3),
     Level-down bei Nichtnutzung, keine Änderung bei Teilnutzung.

Start:  python _dev/_scalable_test.py
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame; pygame.init(); pygame.display.set_mode((1, 1))

import config
config.TESTVERSION = True
import carddata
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


aspirant = next(c for c in carddata.CHARACTERS if c['id'] == 'aspirant')

# ── 1) Mehrfach-Aktivierung ───────────────────────────────────────────────────
print("Mehrfach-Aktivierung (click_slot):")
gs = GameState(character=aspirant)
for k in gs.resources:
    gs.resources[k] = 200
gs.resources['verdacht'] = 0
while gs.draw_pile and any(s is None for s in gs.slots):
    gs._cascade_draw()
_settle(gs)

idx = next((i for i, sp in enumerate(gs.slots)
            if sp is not None and not sp.face_down
            and getattr(sp.card, 'scalable', False)), None)
check(idx is not None, "scalable-Karte im Slot gefunden")
if idx is not None:
    card = gs.slots[idx].card
    card.original_uses = 3
    card.uses = 3
    gs.selection = []
    gs.click_slot(idx); gs.click_slot(idx); gs.click_slot(idx)
    cnt = sum(1 for e in gs.selection if e['kind'] == 'slot' and e['idx'] == idx)
    check(cnt == 3, f"3 Aktivierungen in Auswahl (ist {cnt})")
    check(card.uses == 0, f"k auf 0 (ist {card.uses})")
    gs.click_slot(idx)  # 4. Klick = Reset
    cnt2 = sum(1 for e in gs.selection if e['kind'] == 'slot' and e['idx'] == idx)
    check(cnt2 == 0 and card.uses == 3, f"Reset: 0 Aktivierungen, k=n (ist {cnt2}, k={card.uses})")

# ── 2) _scalable_on_discard ───────────────────────────────────────────────────
print("Level-Logik (_scalable_on_discard):")
gs2 = GameState(character=aspirant)
gs2.resources['kontakt'] = 0

def run(n, k, used):
    c = type('C', (), {})()
    c.original_uses = n; c.uses = k; c.name = 'T'
    gs2._scalable_on_discard(c, used)
    return c.original_uses, c.uses

# Vollnutzung Stufe 1 → 2, kein Kontakt
gs2.resources['kontakt'] = 0
n, k = run(1, 0, True)
check((n, k) == (2, 2) and gs2.resources['kontakt'] == 0, f"voll Stufe1 → n2,k2,Kt0 (ist {n},{k},{gs2.resources['kontakt']})")
# Vollnutzung Stufe 3 → 4, +3 Kontakt
gs2.resources['kontakt'] = 0
n, k = run(3, 0, True)
check((n, k) == (4, 4) and gs2.resources['kontakt'] == 3, f"voll Stufe3 → n4,k4,Kt3 (ist {n},{k},{gs2.resources['kontakt']})")
# Vollnutzung Stufe 4 → 5, +4 Kontakt
gs2.resources['kontakt'] = 0
n, k = run(4, 0, True)
check((n, k) == (5, 5) and gs2.resources['kontakt'] == 4, f"voll Stufe4 → n5,k5,Kt4 (ist {n},{k},{gs2.resources['kontakt']})")
# Teilnutzung Stufe 3 (k=1) → unverändert
gs2.resources['kontakt'] = 0
n, k = run(3, 1, True)
check((n, k) == (3, 3) and gs2.resources['kontakt'] == 0, f"teil Stufe3 → n3,k3,Kt0 (ist {n},{k},{gs2.resources['kontakt']})")
# Nichtnutzung Stufe 3 → 2
n, k = run(3, 3, False)
check((n, k) == (2, 2), f"ungenutzt Stufe3 → n2,k2 (ist {n},{k})")
# Nichtnutzung Stufe 1 → bleibt 1 (kein Downgrade)
n, k = run(1, 1, False)
check((n, k) == (1, 1), f"ungenutzt Stufe1 → n1,k1 (ist {n},{k})")

print()
if fails:
    print(f"FEHLER: {len(fails)}")
    sys.exit(1)
print("ALLES OK")
sys.exit(0)
