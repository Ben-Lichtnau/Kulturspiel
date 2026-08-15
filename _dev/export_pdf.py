"""
export_pdf.py – Rendert alle Spielkarten als Querformat-PDF.

Starte direkt: python export_pdf.py
Ausgabe: karten_export.pdf im selben Ordner.

Besonderheiten:
- Helle Kartenversion (affordable=True, highlight_danger=True für Gefahren)
- Live-Ressourcen werden auf 5 gesetzt (Verdacht, Beschlagnahmung)
- Gefahren nur auf Maximalstufe (MAX_DANGER_LEVEL)
- Operationskarten: je eine Baumseite am Ende, nicht auf regulären Seiten
- Keine Animationen (pulse_lift=0)
"""

import os
import sys

# Kein Fenster öffnen – muss VOR pygame.init() stehen
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame
pygame.init()
pygame.display.set_mode((1, 1))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    CARD_W, CARD_H,
    CT_OPTION, CT_RESOURCE, CT_GOD, CT_DANGER,
    BG_COLOR,
)
from cards import (
    make_option_card, make_divine_option_card, make_danger_card,
    make_insert_card, make_special_card, MAX_DANGER_LEVEL,
)
from carddata import (
    BASE_OPTION_DATA, INSERT_CARD_DATA, GOD_OPTION_BASES,
    DANGER_BASES, SPECIAL_CARD_DATA,
)
from renderer import Renderer

# ─── Seiten-Layout ───────────────────────────────────────────────────────────
SCALE       = 3   # Native Skalierung reguläre Seiten
OP_SCALE    = 6   # Native Skalierung Operationsseiten (Karten intern 2× schärfer)
PAGE_W      = 1920 * SCALE
PAGE_H      = 1080 * SCALE
MARGIN      = 15   * SCALE
CARD_PAD    = 8    * SCALE
BG          = BG_COLOR
ARROW_COLOR = (200, 190, 150)

# Karten in nativer Skalierung
CARD_SW    = CARD_W * SCALE      # reguläre Karten
CARD_SH    = CARD_H * SCALE
OP_CARD_SW = CARD_W * OP_SCALE   # Operationskarten (intern 2× größer, dann downscale)
OP_CARD_SH = CARD_H * OP_SCALE

CARDS_PER_ROW  = (PAGE_W - 2 * MARGIN) // (CARD_SW + CARD_PAD)
CARDS_PER_COL  = (PAGE_H - 2 * MARGIN) // (CARD_SH + CARD_PAD)
CARDS_PER_PAGE = CARDS_PER_ROW * CARDS_PER_COL

# ─── Operationsgruppen erkennen ──────────────────────────────────────────────
# Erkenne Operation-Follow-Keys über display_tags ODER Schlüsselprefix (Fallback
# für Karten ohne display_tags, z.B. aufstand_3b als Gefahrenkarte).

_OP_TAG_MAP = {
    'Operation: Kirchenbau':            ('kirche_',         None),
    'Operation: Ritual vorbereiten':    ('ritual_',         None),
    'Operation: Untergrundpresse':      ('kellerverlag_',    None),
    'Operation: Großer Aufstand':       ('aufstand_',       None),
    'Operation: Asyl-Netzwerk':         ('asyl_',           None),
    'Operation: Alte Freunde aufspüren':('alte_freunde_',   None),
}


def _collect_op_keys(tag_label, prefix):
    result = set()
    for k, d in INSERT_CARD_DATA.items():
        if tag_label in d.get('display_tags', {}):
            result.add(k)
        elif k.startswith(prefix):
            result.add(k)
    return result


KIRCHENBAU_KEYS       = _collect_op_keys('Operation: Kirchenbau',        'kirche_')
RITUAL_TRABANT_KEYS   = _collect_op_keys('Operation: Ritual des Trabanten',         'ritual_trabant')  | {'trabant_mondblut','trabant_sterne','trabant_stillstand','blutmond_haelt_an'}
RITUAL_WAECHTER_KEYS  = _collect_op_keys('Operation: Ritual des Wächters',           'ritual_waechter') | {'waechter_stein','waechter_knochen','waechter_erwecken','waechter_karte'}
RITUAL_SPIEGEL_KEYS   = _collect_op_keys('Operation: Ritual des Schwarzen Spiegels', 'ritual_spiegel')  | {'spiegel_schleifen','spiegel_weihen','schwarzer_spiegel'}
RITUAL_KETTEN_KEYS    = _collect_op_keys('Operation: Ritual der Ketten',             'ritual_ketten')   | {'ketten_schmieden','raecher_in_ketten','lass_die_ketten_los','bringe_raecher_zu_fall'}
RITUAL_LANGE_HAND_KEYS= _collect_op_keys('Operation: Ritual der Langen Hand',        'ritual_lange_hand')| {'lange_hand_eid'}
RITUAL_KEYS           = (RITUAL_TRABANT_KEYS | RITUAL_WAECHTER_KEYS | RITUAL_SPIEGEL_KEYS
                         | RITUAL_KETTEN_KEYS | RITUAL_LANGE_HAND_KEYS)

# Übersichtsseite „Ein Ritual vorbereiten": nur die 5 Ritual-Startkarten als Blätter
RITUAL_VORBEREITEN_KEYS = {
    'ritual_trabant', 'ritual_waechter', 'ritual_spiegel',
    'ritual_ketten', 'ritual_lange_hand',
}
UNTERGRUNDPRESSE_KEYS = _collect_op_keys('Operation: Untergrundpresse',  'presse_')
AUFSTAND_KEYS        = _collect_op_keys('Operation: Großer Aufstand',   'aufstand_')
ASYL_KEYS            = _collect_op_keys('Operation: Asyl-Netzwerk',     'asyl_')

# Alte Freunde: Wurzel + alle Äste explizit, da die Freundschaftskarten
# (egbert, joshua, gustav, rabia) kein gemeinsames Präfix und keinen
# Operation-Tag tragen → kein _collect_op_keys möglich.
ALTE_FREUNDE_KEYS = {
    'alte_freunde_aufspuren',
    'orta', 'titus', 'titus_sucht',
    'egbert', 'joshua', 'gustav', 'rabia',
}

ALL_OP_FOLLOW_KEYS = (
    KIRCHENBAU_KEYS | RITUAL_KEYS | UNTERGRUNDPRESSE_KEYS |
    AUFSTAND_KEYS   | ASYL_KEYS   | ALTE_FREUNDE_KEYS
)

# Operation-Root-Namen (BASE_OPTION_DATA oder INSERT_CARD_DATA)
OPERATION_ROOT_NAMES = {
    'Investiere in einen Kirchenbau',
    'Ein Ritual vorbereiten',
    'Kellerverlag gründen',
    'Unruhen anstiften',
    'Asyl gewähren',
    'Alte Freunde aufspüren',
    # Individuelle Ritual-Wurzeln (INSERT-Karten, müssen explizit aufgeführt sein)
    'Ritual des Trabanten',
    'Ritual des Wächters',
    'Ritual des Schwarzen Spiegels',
    'Ritual der Ketten',
    'Ritual der Langen Hand',
}

OPERATIONS = [
    # ── Direkte Operationen ──────────────────────────────────────────────────
    ('Kirchenbau',          'Investiere in einen Kirchenbau', KIRCHENBAU_KEYS),
    ('Untergrundpresse',    'Kellerverlag gründen',           UNTERGRUNDPRESSE_KEYS),
    ('Großer Aufstand',     'Unruhen anstiften',              AUFSTAND_KEYS),
    ('Asyl-Netzwerk',       'Asyl gewähren',                  ASYL_KEYS),
    ('Alte Freunde',        'Alte Freunde aufspüren',         ALTE_FREUNDE_KEYS),
    # ── Rituale (via „Ein Ritual vorbereiten") ───────────────────────────────
    ('Ritual des Trabanten',           'Ritual des Trabanten',            RITUAL_TRABANT_KEYS),
    ('Ritual des Wächters',            'Ritual des Wächters',             RITUAL_WAECHTER_KEYS),
    ('Ritual des Schwarzen Spiegels',  'Ritual des Schwarzen Spiegels',   RITUAL_SPIEGEL_KEYS),
    ('Ritual der Ketten',              'Ritual der Ketten',               RITUAL_KETTEN_KEYS),
    ('Ritual der Langen Hand',         'Ritual der Langen Hand',          RITUAL_LANGE_HAND_KEYS),
]

# ─── Renderer (nativ skaliert) ───────────────────────────────────────────────
import renderer as _renderer_mod

# Original-RES_R merken, dann auf SCALE hochskalieren
_original_RES_R = _renderer_mod.RES_R
_renderer_mod.RES_R = _original_RES_R * SCALE

_dummy = pygame.Surface((OP_CARD_SW, OP_CARD_SH))   # groß genug für beide Modi
renderer = Renderer(_dummy)

# Fonts auf s-fache Größe ersetzen
def _make_fonts(s):
    renderer.font_title    = pygame.font.SysFont('arial', int(18*s), bold=True)
    renderer.font_small    = pygame.font.SysFont('arial', int(14*s))
    renderer.font_tiny     = pygame.font.SysFont('arial', int(13*s))
    renderer.font_micro    = pygame.font.SysFont('arial', int(11*s))
    renderer.font_label    = pygame.font.SysFont('arial', int(16*s))
    renderer.font_big      = pygame.font.SysFont('arial', int(24*s), bold=True)
    renderer.font_huge     = pygame.font.SysFont('arial', int(31*s), bold=True)
    renderer.font_uses     = pygame.font.SysFont('arial', int(22*s), bold=True)
    renderer.font_res_num  = pygame.font.SysFont('arial', int(60*s), bold=True)
    renderer.font_res_name = pygame.font.SysFont('arial', int(32*s))
    renderer.font_res_diff = pygame.font.SysFont('arial', int(35*s))
    renderer.font_lv_big   = pygame.font.SysFont('arial', int(36*s), bold=True)
    renderer.font_lv_tiny  = pygame.font.SysFont('arial', int(20*s), bold=True)


def _set_renderer_scale(s):
    """Schaltet den Renderer auf Skalierungsfaktor s um (3 oder 6)."""
    _renderer_mod.RES_R       = _original_RES_R * s
    renderer._export_scale    = s
    _make_fonts(s)


_make_fonts(SCALE)
renderer._export_scale           = SCALE
renderer._verdacht_now           = 5
renderer._beschlagnahmung_target = ('geld', 5)


def _new_page():
    surf = pygame.Surface((PAGE_W, PAGE_H))
    surf.fill(BG)
    renderer.screen = surf
    renderer._flag_tag_rects = []
    renderer._card_ref_rects = []
    return surf


def _surf_to_pil(surf):
    from PIL import Image
    raw = pygame.image.tostring(surf, 'RGB')
    return Image.frombytes('RGB', surf.get_size(), raw)


def _render_card_to_surface(card, cw=None, ch=None):
    """Karte nativ auf cw×ch Surface rendern (Standard: CARD_SW×CARD_SH)."""
    if cw is None: cw = CARD_SW
    if ch is None: ch = CARD_SH
    tmp = pygame.Surface((cw, ch))
    tmp.fill(BG)
    old = renderer.screen
    renderer.screen = tmp
    renderer._flag_tag_rects = []
    is_danger = card.card_type == CT_DANGER
    renderer.draw_card(card, 0, 0,
                       affordable=True,
                       highlight_danger=is_danger,
                       w=cw, h=ch,
                       pulse_lift=0)
    renderer.screen = old
    return tmp


# ─── Reguläre Seiten ─────────────────────────────────────────────────────────

def _collect_regular_cards():
    cards = []

    # 1) Basis-Optionen (ohne Operationswurzeln)
    for data in BASE_OPTION_DATA:
        card = make_option_card(data)
        if card.name not in OPERATION_ROOT_NAMES:
            cards.append(card)

    # 2) Insert-Karten, die nicht zu Operationen gehören
    non_op_inserts = [
        'beschlagnahmung', 'raecher_der_goetter',
        'wiederverwertung', 'erleuchtung', 'erleuchtung_plus',
    ]
    for key in non_op_inserts:
        try:
            cards.append(make_insert_card(key))
        except Exception as e:
            print(f"  Warnung: insert '{key}' übersprungen: {e}")

    # 3) Sonderkarten (Charakterstart)
    for key in SPECIAL_CARD_DATA:
        try:
            cards.append(make_special_card(key))
        except Exception as e:
            print(f"  Warnung: special '{key}' übersprungen: {e}")

    # 4) Gottesoptionen Level 5 (Maximalstufe)
    for res in GOD_OPTION_BASES:
        cards.append(make_divine_option_card(res, 5))

    # 5) Gefahren auf Maximalstufe
    for res in DANGER_BASES:
        cards.append(make_danger_card(res, MAX_DANGER_LEVEL))

    return cards


def render_regular_pages():
    cards = _collect_regular_cards()
    print(f"  {len(cards)} reguläre Karten auf ~{-(-len(cards)//CARDS_PER_PAGE)} Seite(n)")
    pages = []
    surf = _new_page()
    col = row = 0

    for card in cards:
        card_surf = _render_card_to_surface(card)
        x = MARGIN + col * (CARD_SW + CARD_PAD)
        y = MARGIN + row * (CARD_SH + CARD_PAD)
        surf.blit(card_surf, (x, y))

        col += 1
        if col >= CARDS_PER_ROW:
            col = 0
            row += 1
        if row >= CARDS_PER_COL:
            pages.append(_surf_to_pil(surf))
            surf = _new_page()
            col = row = 0

    if col > 0 or row > 0:
        pages.append(_surf_to_pil(surf))

    return pages


# ─── Operationsbaum ──────────────────────────────────────────────────────────

def _build_tree(root_card, op_keys):
    """Baut Baum: {'card', 'children': [...]}  – nur Karten in op_keys traversieren."""
    seen = set()

    def _children_keys(card):
        result = []
        for entry in getattr(card, 'folgekarten', []):
            if len(entry) == 3 and entry[0] == 'wahl':
                _, keys, _ = entry
                result.extend(k for k in keys if k in op_keys)
            elif len(entry) == 2 and entry[0] == 'wahl_wird_zu':
                result.extend(k for k in entry[1] if k in op_keys)
            elif len(entry) == 4 and entry[0] == 'legen_n':
                k = entry[1]
                if k in op_keys:
                    result.append(k)
            elif len(entry) == 2:
                k, _ = entry
                if k in op_keys:
                    result.append(k)
        return result

    def _build(card, key=None):
        node = {'card': card, 'key': key, 'children': []}
        for ck in _children_keys(card):
            if ck in seen:
                continue
            seen.add(ck)
            try:
                child_card = make_insert_card(ck)
            except Exception:
                continue
            node['children'].append(_build(child_card, ck))
        return node

    seen.add(None)
    return _build(root_card)


def _count_leaves(node):
    if not node['children']:
        return 1
    return sum(_count_leaves(c) for c in node['children'])


def _tree_depth(node):
    if not node['children']:
        return 0
    return 1 + max(_tree_depth(c) for c in node['children'])


def _assign_positions(node, depth, leaf_h, leaf_counter, fit_scale, margin,
                      base_sw=None, base_sh=None):
    """Weist jedem Knoten x, cy (vertikale Mitte), cw, ch zu.
    fit_scale ist der Fit-Faktor über base_sw/base_sh hinaus (≤1)."""
    if base_sw is None: base_sw = CARD_SW
    if base_sh is None: base_sh = CARD_SH
    ARROW_GAP = int(base_sw * 0.4 * fit_scale)
    col_w     = int(base_sw * fit_scale) + ARROW_GAP
    node['x']  = margin + depth * col_w
    node['cw'] = max(1, int(base_sw * fit_scale))
    node['ch'] = max(1, int(base_sh * fit_scale))

    if not node['children']:
        idx = leaf_counter[0]
        leaf_counter[0] += 1
        node['cy'] = margin + idx * leaf_h + leaf_h // 2
    else:
        for child in node['children']:
            _assign_positions(child, depth + 1, leaf_h, leaf_counter, fit_scale, margin,
                              base_sw, base_sh)
        node['cy'] = (node['children'][0]['cy'] + node['children'][-1]['cy']) // 2


def _draw_arrow(surf, x1, y1, x2, y2):
    """Zeichnet einen dicken L-förmigen Pfeil von (x1,y1) nach (x2,y2)."""
    mid_x = (x1 + x2) // 2
    pts = [(x1, y1), (mid_x, y1), (mid_x, y2), (x2, y2)]
    pygame.draw.lines(surf, ARROW_COLOR, False, pts, max(1, int(5 * SCALE)))
    # Pfeilspitze
    arr = 10
    pygame.draw.polygon(surf, ARROW_COLOR, [
        (x2, y2),
        (x2 - arr, y2 - arr // 2),
        (x2 - arr, y2 + arr // 2),
    ])


def render_operation_page(root_card, op_keys, op_title):
    """Rendert eine Operationsbaum-Seite und gibt PIL.Image zurück."""
    tree   = _build_tree(root_card, op_keys)
    depth  = _tree_depth(tree)
    leaves = _count_leaves(tree)

    # Layout basiert auf OP_CARD_SW/SH (6×), Seite selbst ist 3×.
    # fit_scale: wie viel von der OP-Kartengröße noch auf die Seite passt (≤1.0)
    title_h   = int(36 * SCALE)
    avail_w   = PAGE_W - 2 * MARGIN
    avail_h   = PAGE_H - 2 * MARGIN - title_h
    arrow_gap = int(OP_CARD_SW * 0.4)

    fit_x = avail_w / ((depth + 1) * (OP_CARD_SW + arrow_gap))
    fit_y = avail_h / (leaves      * (OP_CARD_SH + CARD_PAD))
    fit_scale = min(1.0, fit_x, fit_y)

    leaf_h = int((OP_CARD_SH + CARD_PAD) * fit_scale)

    surf = _new_page()
    margin_top = MARGIN + title_h

    _assign_positions(tree, 0, leaf_h, [0], fit_scale, MARGIN, OP_CARD_SW, OP_CARD_SH)

    # Titel mit regulären Fonts (SCALE=3)
    title_surf = renderer.font_big.render(f"Operation: {op_title}", True, (230, 220, 200))
    surf.blit(title_surf, ((PAGE_W - title_surf.get_width()) // 2, MARGIN))

    # Renderer auf OP_SCALE schalten für Kartenrendering
    _set_renderer_scale(OP_SCALE)

    def _draw_node(node):
        cw = node['cw']
        ch = node['ch']
        cx = node['x']
        cy = node['cy'] - ch // 2 + margin_top

        # Karte in voller OP_SCALE-Auflösung rendern, dann auf Zielgröße downscalen
        card_surf = _render_card_to_surface(node['card'], OP_CARD_SW, OP_CARD_SH)
        if cw != OP_CARD_SW or ch != OP_CARD_SH:
            card_surf = pygame.transform.smoothscale(card_surf, (cw, ch))
        surf.blit(card_surf, (cx, cy))

        for child in node['children']:
            px1 = cx + cw
            py1 = node['cy'] + margin_top
            px2 = child['x']
            py2 = child['cy'] + margin_top
            _draw_arrow(surf, px1, py1, px2, py2)
            _draw_node(child)

    try:
        _draw_node(tree)
    finally:
        # Renderer zurück auf SCALE=3 für reguläre Seiten
        _set_renderer_scale(SCALE)

    return _surf_to_pil(surf)


def _find_node(node, key):
    """Findet den ersten Knoten mit diesem key im Baum."""
    if node.get('key') == key:
        return node
    for child in node['children']:
        result = _find_node(child, key)
        if result:
            return result
    return None


def render_kellerverlag_page(root_card, op_title):
    """Rendert die Untergrundpresse-Seite mit Kombi-Zusammenführungsdarstellung.

    Layout: Normaler Baum (Kellerverlag → Druckerei/Netz → bereit-Karten),
    dann zusammenlaufende L-Pfeile von beiden bereit-Karten zu den Kombi-Zielkarten
    (Wir kopieren + Beschlagnahmung).
    """
    tree   = _build_tree(root_card, UNTERGRUNDPRESSE_KEYS)
    depth  = _tree_depth(tree)
    leaves = _count_leaves(tree)

    title_h   = int(36 * SCALE)
    avail_w   = PAGE_W - 2 * MARGIN
    avail_h   = PAGE_H - 2 * MARGIN - title_h
    arrow_gap = int(OP_CARD_SW * 0.4)

    # +1 extra Spalte für die Kombi-Zielkarten
    fit_x = avail_w / ((depth + 2) * (OP_CARD_SW + arrow_gap))
    fit_y = avail_h / (leaves * (OP_CARD_SH + CARD_PAD))
    fit_scale = min(1.0, fit_x, fit_y)

    leaf_h = int((OP_CARD_SH + CARD_PAD) * fit_scale)

    surf = _new_page()
    margin_top = MARGIN + title_h

    _assign_positions(tree, 0, leaf_h, [0], fit_scale, MARGIN, OP_CARD_SW, OP_CARD_SH)

    title_surf = renderer.font_big.render(f"Operation: {op_title}", True, (230, 220, 200))
    surf.blit(title_surf, ((PAGE_W - title_surf.get_width()) // 2, MARGIN))

    _set_renderer_scale(OP_SCALE)

    def _draw_node(node):
        cw, ch = node['cw'], node['ch']
        cx = node['x']
        cy = node['cy'] - ch // 2 + margin_top
        card_surf = _render_card_to_surface(node['card'], OP_CARD_SW, OP_CARD_SH)
        if cw != OP_CARD_SW or ch != OP_CARD_SH:
            card_surf = pygame.transform.smoothscale(card_surf, (cw, ch))
        surf.blit(card_surf, (cx, cy))
        for child in node['children']:
            px1 = cx + cw
            py1 = node['cy'] + margin_top
            px2 = child['x']
            py2 = child['cy'] + margin_top
            _draw_arrow(surf, px1, py1, px2, py2)
            _draw_node(child)

    try:
        _draw_node(tree)

        # Kombi: von druckerei_bereit + netz_bereit → zusammenlaufend → zwei Zielkarten
        node_d = _find_node(tree, 'kellerverlag_druckerei_bereit')
        node_n = _find_node(tree, 'kellerverlag_netz_bereit')

        if node_d and node_n:
            cw = node_d['cw']
            ch = node_d['ch']
            ARROW_GAP_SCALED = int(OP_CARD_SW * 0.4 * fit_scale)

            # Zielkarten-X: eine Karte-Breite + Pfeil-Lücke rechts der bereit-Karten
            target_x = node_d['x'] + cw + ARROW_GAP_SCALED

            # Y-Positionen der Quellkarten (vertikale Mitte, absolut auf Seite)
            cy1 = node_d['cy'] + margin_top   # druckerei_bereit
            cy2 = node_n['cy'] + margin_top   # netz_bereit
            src_x_right = node_d['x'] + cw

            # Zusammenführungspunkt: Mitte zwischen Quelle rechts und Ziel links
            merge_x = (src_x_right + target_x) // 2

            line_w = max(1, int(5 * SCALE))

            # Horizontale Linien von den bereit-Karten zum Stamm
            pygame.draw.line(surf, ARROW_COLOR, (src_x_right, cy1), (merge_x, cy1), line_w)
            pygame.draw.line(surf, ARROW_COLOR, (src_x_right, cy2), (merge_x, cy2), line_w)
            # Vertikaler Stamm verbindet beide Linien (zeigt Zusammenführung)
            pygame.draw.line(surf, ARROW_COLOR, (merge_x, cy1), (merge_x, cy2), line_w)
            # Pfeile vom Stamm zu den Zielkarten (gleiche Y → rein horizontal)
            _draw_arrow(surf, merge_x, cy1, target_x, cy1)
            _draw_arrow(surf, merge_x, cy2, target_x, cy2)

            # Zielkarten rendern und positionieren
            kopieren_card = make_insert_card('kellerverlag_kopieren')
            beschlag_card = make_insert_card('beschlagnahmung')

            kopieren_surf = _render_card_to_surface(kopieren_card, OP_CARD_SW, OP_CARD_SH)
            kopieren_surf = pygame.transform.smoothscale(kopieren_surf, (cw, ch))
            surf.blit(kopieren_surf, (target_x, cy1 - ch // 2))

            beschlag_surf = _render_card_to_surface(beschlag_card, OP_CARD_SW, OP_CARD_SH)
            beschlag_surf = pygame.transform.smoothscale(beschlag_surf, (cw, ch))
            surf.blit(beschlag_surf, (target_x, cy2 - ch // 2))

    finally:
        _set_renderer_scale(SCALE)

    return _surf_to_pil(surf)


def render_operation_pages():
    # Operationswurzeln aus BASE_OPTION_DATA sammeln
    root_cards = {}
    for data in BASE_OPTION_DATA:
        card = make_option_card(data)
        if card.name in OPERATION_ROOT_NAMES:
            root_cards[card.name] = card

    # Insert-basierte Operationswurzeln (z.B. Alte Freunde aufspüren)
    for key, data in INSERT_CARD_DATA.items():
        name = data.get('name')
        if name in OPERATION_ROOT_NAMES:
            try:
                root_cards[name] = make_insert_card(key)
            except Exception as e:
                print(f"  Warnung: insert-Wurzel '{key}' übersprungen: {e}")

    pages = []
    for op_title, root_name, op_keys in OPERATIONS:
        root_card = root_cards.get(root_name)
        if root_card is None:
            print(f"  Warnung: Operationswurzel '{root_name}' nicht gefunden")
            continue
        print(f"  Operationsbaum: {op_title}")
        if root_name == 'Kellerverlag gründen':
            pages.append(render_kellerverlag_page(root_card, op_title))
        else:
            pages.append(render_operation_page(root_card, op_keys, op_title))

    return pages


# ─── Haupt ───────────────────────────────────────────────────────────────────

def main():
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               'karten_export.pdf')

    print("Kulturspiel – PDF-Export")
    print("=" * 40)

    print("Reguläre Seiten …")
    regular = render_regular_pages()

    print("Operationsseiten …")
    operations = render_operation_pages()

    all_pages = regular + operations
    print(f"Gesamt: {len(all_pages)} Seite(n)")

    print(f"Speichere nach: {output_path}")

    try:
        from PIL import Image
        all_pages[0].save(
            output_path,
            format='PDF',
            save_all=True,
            append_images=all_pages[1:],
            resolution=72.0 * SCALE,
        )
        print("Fertig.")
        import webbrowser
        from pathlib import Path
        webbrowser.open(Path(output_path).as_uri())
    except ImportError:
        print("Pillow nicht gefunden – speichere einzelne PNGs.")
        base = output_path.replace('.pdf', '')
        for i, img in enumerate(all_pages):
            path = f"{base}_seite{i+1:02d}.png"
            # PIL nicht verfügbar → pygame-Surface direkt speichern
            # (Surface wurde bereits zu PIL konvertiert – Fallback: nochmal rendern)
            print(f"  Hinweis: Installiere Pillow: pip install Pillow")
            break
    except Exception as e:
        print(f"Fehler beim Speichern: {e}")
        raise


if __name__ == '__main__':
    main()
