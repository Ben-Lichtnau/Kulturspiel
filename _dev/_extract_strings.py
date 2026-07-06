"""Einmal-Helfer: sammelt alle deutschen Strings, die über TCard() laufen
(Kartennamen, Flag-Tooltips, display_tags), und meldet, welche im Glossar
_CARD_STRINGS noch fehlen. Nur für die Übersetzungsarbeit, kein Spielcode."""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.stdout.reconfigure(encoding='utf-8')
import pygame; pygame.init(); pygame.display.set_mode((1, 1))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cards import (
    make_option_card, make_divine_option_card, make_danger_card,
    make_insert_card, make_special_card, make_raecher_card,
    make_raecher_eternal_card, make_schließer_card, danger_max_level,
    FLAG_DISPLAY,
)
from carddata import (
    BASE_OPTION_DATA, INSERT_CARD_DATA, GOD_OPTION_BASES,
    DANGER_BASES, SPECIAL_CARD_DATA,
)
import lang

strings = set()

def add(s):
    if isinstance(s, str) and s.strip():
        strings.add(s)

def harvest(card):
    add(getattr(card, 'name', None))
    dt = getattr(card, 'display_tags', None)
    if isinstance(dt, dict):
        for label, tip in dt.items():
            add(label); add(tip)
    elif isinstance(dt, (list, tuple)):
        for x in dt:
            add(x)

for data in BASE_OPTION_DATA:
    try: harvest(make_option_card(data))
    except Exception: pass
for res in GOD_OPTION_BASES:
    for lv in range(1, 6):
        try: harvest(make_divine_option_card(res, lv))
        except Exception: pass
for res in DANGER_BASES:
    for lv in range(1, danger_max_level(res) + 1):
        try: harvest(make_danger_card(res, lv))
        except Exception: pass
for key in INSERT_CARD_DATA:
    try: harvest(make_insert_card(key))
    except Exception: pass
for key in SPECIAL_CARD_DATA:
    try: harvest(make_special_card(key))
    except Exception: pass
for lv in range(1, 6):
    try: harvest(make_raecher_card(lv))
    except Exception: pass
    try: harvest(make_raecher_eternal_card(lv))
    except Exception: pass
try: harvest(make_schließer_card())
except Exception: pass

# Flag-Tooltips
for spec in FLAG_DISPLAY:
    add(spec.tip)

missing = sorted(s for s in strings if s not in lang._CARD_STRINGS)
have = sorted(s for s in strings if s in lang._CARD_STRINGS)
print(f"=== {len(missing)} FEHLEN, {len(have)} schon im Glossar ===\n")
for s in missing:
    print(repr(s))
