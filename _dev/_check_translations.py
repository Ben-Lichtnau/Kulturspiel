"""Übersetzungs-Audit: prüft, ob jeder deutsche Text, der über TCard() angezeigt
wird, einen Eintrag im Glossar lang._CARD_STRINGS hat – und umgekehrt, ob jeder
Glossarschlüssel noch von einer Quelle referenziert wird.

Hintergrund: TCard(text) schlägt mit dem DEUTSCHEN Text als Schlüssel im Glossar
nach. Ändert sich ein deutsches Original, passt der Schlüssel nicht mehr →
für EN/ES wird 'xxx' angezeigt (großflächige Panne). Dieses Skript findet beide
Seiten:
  • FEHLEN  : Quelltext ohne Glossareintrag  → zeigt 'xxx'
  • VERWAIST: Glossareintrag ohne Quelle      → deutsches Original geändert/entfernt

Nur Übersetzungs-Werkzeug, kein Spielcode.
"""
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
    DANGER_BASES, SPECIAL_CARD_DATA, CHARACTERS, GAME_OVER_TEXTS,
)
from config import RES_NAMES
import lang

strings: set[str] = set()
# Merkt sich je Quell-String, woher er stammt – für lesbare Fundstellen.
origin: dict[str, str] = {}

def add(s, where=''):
    if isinstance(s, str) and s.strip():
        strings.add(s)
        origin.setdefault(s, where)

# Felder eines Card-Objekts, die im Renderer durch TCard() laufen.
def harvest(card, where=''):
    add(getattr(card, 'name', None), where + ' .name')
    add(getattr(card, 'leer_text', None), where + ' .leer_text')
    add(getattr(card, 'tip', None), where + ' .tip')
    dt = getattr(card, 'display_tags', None)
    if isinstance(dt, dict):
        for label, tip in dt.items():
            add(label, where + ' tag-label'); add(tip, where + ' tag-tip')
    elif isinstance(dt, (list, tuple)):
        for x in dt:
            add(x, where + ' tag')

# ── Karten aus allen Fabriken ────────────────────────────────────────────────
for data in BASE_OPTION_DATA:
    try:
        c = make_option_card(data)
        harvest(c, f"BASE_OPTION_DATA[{getattr(c, 'name', '?')!r}]")
    except Exception as e:
        print(f"!! make_option_card scheiterte: {e!r} für {data!r:.80}", file=sys.stderr)
for res in GOD_OPTION_BASES:
    for lv in range(1, 6):
        try: harvest(make_divine_option_card(res, lv), f"divine[{res} Lv{lv}]")
        except Exception: pass
for res in DANGER_BASES:
    for lv in range(1, danger_max_level(res) + 1):
        try: harvest(make_danger_card(res, lv), f"danger[{res} Lv{lv}]")
        except Exception: pass
for key in INSERT_CARD_DATA:
    try: harvest(make_insert_card(key), f"INSERT[{key}]")
    except Exception: pass
for key in SPECIAL_CARD_DATA:
    try: harvest(make_special_card(key), f"SPECIAL[{key}]")
    except Exception: pass
try: harvest(make_raecher_card(), "raecher")
except Exception: pass
for lv in range(1, 6):
    try: harvest(make_raecher_eternal_card(lv), f"raecher_eternal[Lv{lv}]")
    except Exception: pass
try: harvest(make_schließer_card(), "schließer")
except Exception: pass

# Übungskarten des Tutorials. Sie liefen lange durch keinen Prüfer, weil sie
# inline im Tutorialcode standen; seit sie in carddata liegen, gehören sie hier
# dazu wie jede andere Karte (in EN/ES stand sonst 'xxx' auf jeder von ihnen).
from carddata import TUTORIAL_OPTION_DATA
from cards import make_tutorial_option
for _name in TUTORIAL_OPTION_DATA:
    try: harvest(make_tutorial_option(_name), f"TUTORIAL[{_name}]")
    except Exception: pass

# ── Flag-Tooltips (statische) ────────────────────────────────────────────────
for spec in FLAG_DISPLAY:
    add(spec.tip, f"FLAG_DISPLAY[{spec.tag_key}].tip")
    add(getattr(spec, 'label', None), f"FLAG_DISPLAY[{spec.tag_key}].label")

# ── Tag-lose Tooltips (Effektzeilen, Symbole, Ressourcenkreise) ──────────────
# FLAG_TIP_BY_KEY enthält NICHT nur die aus FLAG_DISPLAY abgeleiteten Chips,
# sondern auch alle Tooltips OHNE Chip: Effektzeilen (seit dem Chip-Abbau),
# die Symbole der Folgekarten-/Kombizeilen (sym_*), die Recycling-Symbole auf
# den Ressourcenkreisen (res_*) und die Freundschafts-Flags.
#
# Diese zweite Hälfte war der lange bestehende Blindfleck des Prüfers: sie ging
# ebenso durch TCard wie jeder Kartentext, wurde hier aber nie eingesammelt und
# stand deshalb in keinem Glossar – in EN/ES erschien schlicht 'xxx'.
from cards import FLAG_TIP_BY_KEY
for _k, _tip in FLAG_TIP_BY_KEY.items():
    add(_tip, f"FLAG_TIP_BY_KEY[{_k}]")

# ── Charaktere (Auswahl-Bildschirm) ──────────────────────────────────────────
for ch in CHARACTERS:
    add(ch.get('name'), f"CHARACTER[{ch.get('id')}].name")
    add(ch.get('desc'), f"CHARACTER[{ch.get('id')}].desc")

# ── Game-Over-Flavour ────────────────────────────────────────────────────────
for k, v in GAME_OVER_TEXTS.items():
    add(v, f"GAME_OVER_TEXTS[{k}]")

# ── Ressourcennamen ──────────────────────────────────────────────────────────
for k, v in RES_NAMES.items():
    add(v, f"RES_NAMES[{k}]")

# ── Wandernder Fixplatz des Unerbittlichen Rächers ───────────────────────────
# Die Karte trägt immer nur EIN Slot-Label; die übrigen elf entstehen erst zur
# Laufzeit, wenn er vorrückt. Ohne diese Zeile stünden sie als VERWAIST da.
from carddata import (FIXPLATZ_SLOT_LABELS, TAG_ALLES_VERLOREN,
                      SCHWARZE_WUNDE_NAME, SCHWARZE_WUNDE_TIP)
for lit in FIXPLATZ_SLOT_LABELS:
    add(lit, "FIXPLATZ_SLOT_LABELS")
# Sein Endzustand ersetzt zur Laufzeit alle drei Chips (kein Tooltip).
add(TAG_ALLES_VERLOREN, "TAG_ALLES_VERLOREN")

# ── Schwarze Wunde ───────────────────────────────────────────────────────────
# Entsteht nur zur Laufzeit aus einer Wunde (cards.make_wunde_card(schwarz=True)),
# steht also in keiner Kartendatentabelle.
add(SCHWARZE_WUNDE_NAME, "SCHWARZE_WUNDE_NAME")
add(SCHWARZE_WUNDE_TIP,  "SCHWARZE_WUNDE_TIP")

# ── Kombi-Formeln ────────────────────────────────────────────────────────────
# Stehen nicht auf einer Karte, sondern in KOMBI_GROUPS[gid]['formel_teile'] –
# eine Token-Liste, deren Kartenverweise (kurzname, insert_key) der Renderer
# EINZELN durch TCard schickt (renderer._build_kombi_segments).
from carddata import KOMBI_GROUPS
for _gid, _grp in KOMBI_GROUPS.items():
    for _tok in _grp.get('formel_teile', ()):
        if not isinstance(_tok, str):
            add(_tok[0], f"KOMBI_GROUPS[{_gid}].formel_teile")

# ── Gefahrennamen in Effektzeilen ────────────────────────────────────────────
# carddata.GEFAHR_FX_NAMEN: „Razzia-Gefahr" statt „Verdacht" usw. Der Renderer
# schickt sie durch TCard (renderer._effekt_params).
from carddata import GEFAHR_FX_NAMEN
for _res, _nm in GEFAHR_FX_NAMEN.items():
    add(_nm, f"GEFAHR_FX_NAMEN[{_res}]")

# ── Popup-Texte aus dem Spielzustand ─────────────────────────────────────────
# Ebenfalls kein Kartenfeld, aber sehr wohl übersetzt (renderer: abreise_warning_popup).
add("Deine Flucht steht kurz bevor.", "gamestate.abreise_warning_popup")

# ── Legacy-Namen ─────────────────────────────────────────────────────────────
# 'Spekulant' hieß der Couponschneider vor der Umbenennung. Der Name steht noch
# in alten Highscore-/Defeat-Dateien und muss übersetzbar bleiben, obwohl ihn
# keine Kartendatei mehr erzeugt.
add("Spekulant", "Legacy-Charaktername (alte Highscores)")

# ── Im Renderer fest verdrahtete TCard()-Literale ────────────────────────────
for lit in ('Unerbittlicher Rächer der Götter', 'Blutmond'):
    add(lit, "renderer-literal")

# ── Auswertung ───────────────────────────────────────────────────────────────
missing = sorted(s for s in strings if s not in lang._CARD_STRINGS)
orphans = sorted(k for k in lang._CARD_STRINGS if k not in strings)

print(f"\n=== {len(missing)} FEHLEN (Quelle ohne Glossar → zeigt 'xxx') ===\n")
for s in missing:
    print(f"  [{origin.get(s,'?')}]")
    print(f"    {s!r}\n")

print(f"\n=== {len(orphans)} VERWAIST (Glossar ohne Quelle → DE geändert/entfernt?) ===\n")
for s in orphans:
    print(f"    {s!r}")

print(f"\n--- {len(strings)} Quell-Strings gesamt, "
      f"{len(lang._CARD_STRINGS)} Glossar-Einträge ---")
