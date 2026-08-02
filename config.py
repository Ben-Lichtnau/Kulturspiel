"""Konstanten: Farben, Layout, Animations-Dauern, Kartentypen."""

WIDTH, HEIGHT = 1920, 1080
FPS = 60

# ----------------------------------------------------------------- Resolutions
# Jede Auflösung wird auf das native 1920×1080-Koordinatensystem skaliert.
RESOLUTIONS = [
    (1920, 1080),
    (1600,  900),
    (1366,  768),
    (1280,  720),
    (2560, 1440),
    (3840, 2160),
]
RESOLUTION_LABELS = [
    "1920×1080 (Standard)",
    "1600×900",
    "1366×768",
    "1280×720",
    "2560×1440",
    "3840×2160 (4K)",
]

# ---------------------------------------------------------------------- Colors
BG_COLOR = (35, 28, 45)
PANEL_BG = (50, 42, 60)
CARD_BG = (240, 230, 210)
CARD_BG_SELECTED = (200, 235, 250)
CARD_BG_UNAFFORDABLE = (95, 78, 78)
CARD_BG_PASSIVE = (75, 98, 82)
CARD_DANGER_BG = (235, 190, 190)
CARD_GOD_BG = (235, 220, 170)
# Deutlich dunkleres Gelb für Gottesoptionen: unnutzbar (statt Grau) und in Stapeln/Overlays.
CARD_GOD_BG_DARK = (120, 100, 52)
CARD_RESOURCE_BG = (210, 230, 210)
CARD_BORDER = (40, 30, 25)
CARD_BORDER_SELECTED = (40, 100, 180)
CARD_BACK_COLOR = (60, 35, 80)
CARD_BACK_BORDER = (140, 110, 170)
TEXT_DARK = (30, 25, 30)
TEXT_LIGHT = (240, 230, 230)
TEXT_DIM = (170, 160, 170)
BAR_LINE = (40, 35, 35)
LOCKED_SLOT_BG = (55, 48, 68)
LOCKED_SLOT_BORDER = (110, 100, 140)

# --------------------------------------------------------------- Resource defs
RESOURCE_COLORS = {
    'geld':     (245, 215, 60),
    'kultist':  (130, 55, 145),
    'vorrat':   (60, 180, 80),
    'reliquie': (215, 215, 220),
    'wissen':   (60, 110, 210),
    'verdacht': (210, 50, 65),
    'kontakt':  (230, 120, 20),
    'nichts':   (70, 70, 70),
}
RES_NAMES = {
    'geld': 'Geld', 'kultist': 'Kultist', 'vorrat': 'Vorrat',
    'reliquie': 'Reliquie', 'wissen': 'Wissen', 'verdacht': 'Verdacht',
    'kontakt': 'Kontakt', 'schwäche': 'Schwäche', 'verletzung': 'Verletzung',
    'nichts': 'Nichts',
    # Statische Asyl-Gefahren (nur als danger_for, keine echten Ressourcen)
    'flüchtling': 'Flüchtling', 'gelehrter': 'Gelehrter',
    'adliger': 'Adliger', 'querulant': 'Querulant',
    # Mond-Gefahr (Ritual des Trabanten)
    'mond': 'Mond',
}
RES_ORDER = ['geld', 'kultist', 'vorrat', 'wissen', 'kontakt', 'verdacht', 'reliquie']

# ----------------------------------------------------------- Card / UI sizing
CARD_W, CARD_H = 228, 304   # scaled up ~3.6%; inter-column gap 17→10px frees space
RES_R = 15

# ------------------------------------------------------------------- Layout
# Rows left-flush; piles (Nachzieh/Ablage/Weitere/Unbenutzte) on the right.
#
# Cascade: slot 0=U0 (rightmost upper, closest to Nachzieh)
#          slot 5=U5 (leftmost upper, drops down to L0 at x=10)
#          slot 6=L0 (leftmost lower)
#          slot 11=L5 (rightmost lower, closest to Ablage)
#
# Horizontal layout (8 columns, inter-gap 10px, left margin 10px):
#   SLOT_X[5/6]=10, stride=238, DRAW_X=1438, WEITERE_X=1676, right edge=1904

UPPER_ROW_Y = 10
LOWER_ROW_Y = 339   # UPPER_ROW_Y + CARD_H + 25 (25px gap between rows)

SLOT_COUNT = 12
_SLOT_GAP  = 238    # CARD_W + 10

# Nachziehstapel / Ablagestapel
DRAW_X, DRAW_Y = 1438, UPPER_ROW_Y
DISC_X, DISC_Y = 1438, LOWER_ROW_Y

# Weitere / Unbenutzte piles one gap to the right
WEITERE_X, WEITERE_Y     = 1676, UPPER_ROW_Y
ARCHIV_X, ARCHIV_Y = 1676, LOWER_ROW_Y

# Upper slots go LEFT from Nachziehstapel; lower go RIGHT back toward Ablagestapel
SLOT_X = [
    DRAW_X - 1 * _SLOT_GAP,   # U0 – 1200
    DRAW_X - 2 * _SLOT_GAP,   # U1 –  962
    DRAW_X - 3 * _SLOT_GAP,   # U2 –  724
    DRAW_X - 4 * _SLOT_GAP,   # U3 –  486
    DRAW_X - 5 * _SLOT_GAP,   # U4 –  248
    DRAW_X - 6 * _SLOT_GAP,   # U5 –   10  (leftmost upper)
    DRAW_X - 6 * _SLOT_GAP,   # L0 –   10  (leftmost lower, below U5)
    DRAW_X - 5 * _SLOT_GAP,   # L1 –  248
    DRAW_X - 4 * _SLOT_GAP,   # L2 –  486
    DRAW_X - 3 * _SLOT_GAP,   # L3 –  724
    DRAW_X - 2 * _SLOT_GAP,   # L4 –  962
    DRAW_X - 1 * _SLOT_GAP,   # L5 – 1200  (rightmost lower)
]
SLOT_Y = [UPPER_ROW_Y] * 6 + [LOWER_ROW_Y] * 6

# Upper row locked by Wissen (descending: leftmost/oldest = easiest to unlock)
# Lower row always revealed.
SLOT_WISSEN_THRESHOLDS = [15, 10, 7, 4, 2, 1, 0, 0, 0, 0, 0, 0]

# ---------------------------------------------------------- Bottom UI panel
# Resources: ~20% smaller circles (r=60 was 75), 20% tighter spacing
RESOURCE_BAR_SPACING = 160   # was 200
RESOURCE_BAR_X       = 20
RESOURCE_BAR_Y       = 695   # pushed as far down as possible

# Vertical divider between the 12 slots and the 4 pile columns
PILE_DIVIDER_X = 1433   # midpoint between slot-0 right edge (1428) and DRAW_X (1438)

# ─────────────────────────────────────────────────────────────────────────────
# Abreise-Panel (rechts neben der Ressourcenleiste, jetzt links vom Trennstrich)
# ─────────────────────────────────────────────────────────────────────────────
ABREISE_BTN_X = RESOURCE_BAR_X + 7 * RESOURCE_BAR_SPACING - 20   # 1100
ABREISE_BTN_Y = RESOURCE_BAR_Y + 44
ABREISE_BTN_W = 175
ABREISE_BTN_H = 58

# ─────────────────────────────────────────────────────────────────────────────
# Speicherslots (zwei, waagerecht, unter Ablage und Unbenutzte)
# ─────────────────────────────────────────────────────────────────────────────
STORE_X = [DISC_X, ARCHIV_X]          # [1438, 1676]
STORE_Y  = LOWER_ROW_Y + CARD_H + 25     # 668  (25px gap below lower row)
STORE_COSTS = [5, 10]                     # Aktivierungskosten (temporäres Geld) Slot 0 bzw. 1

# ---------------------------------------------------- Animation (seconds)
ANIM_SHIFT     = 0.30
ANIM_TO_DISC   = 0.40
ANIM_FROM_DRAW = 0.40
ANIM_FLIP      = 0.45

# ------------------------------------------------------- Card type tags
CT_OPTION   = 'option'
CT_RESOURCE = 'resource'
CT_GOD      = 'god'
CT_DANGER   = 'danger'
CT_CHOICE   = 'choice'   # TESTVERSION: bündelt ein Optionspaar (Wahl 1 von 2)

# ------------------------------------------------------- Debug
# Auf eine Charakter-ID setzen (z.B. 'spekulant') um den Auswahlscreen
# zu überspringen. None = normaler Auswahlscreen. DEBUG = DEBUG
DEBUG_CHARAKTER = 'debug'
# True → alle Operationskarten oben auf den Startstapel + Stufe-1-Ops bleibt_im_umlauf
DEBUG_ALLE_OPERATIONEN = False
# True → alle Karten aus carddata.GROSSE_OPTIONEN oben auf den Startstapel,
# dazu ein Blutmond (sonst wären die 6 blutmondgebundenen Großkarten tot).
# Dubletten werden vorher aus Zieh- und Weitere-Stapel entfernt.
DEBUG_GROSSE_OPTIONEN = True
# True → "[DEBUG] Highscores modifizieren"-Knopf im Highscore-Screen sichtbar
DEBUG_HIGHSCORE_EDITOR = True

# True → TESTVERSION (Balancing-/Experimentier-Build). EINZIGER Schalter für die
# alternative Spielfassung: andere Edukt/Produkt-Werte (carddata_test.py),
# passiver Kontakt über die scalable-Mechanik, ct_choice-Karten, kleinere
# Starthände. Mit False läuft das Spiel exakt wie die aktuelle Fassung – jede
# Test-Änderung MUSS hinter diesem Schalter liegen (kein anderer Code-Pfad ändert
# sich, wenn er aus ist).
TESTVERSION = False

# In der exportierten .exe (PyInstaller setzt sys.frozen) werden ALLE
# Debug-Schalter erzwungen ausgeschaltet – egal, was oben zum Testen stand.
# So kann nie versehentlich ein Debug-Build an andere gehen.
import sys as _sys
if getattr(_sys, 'frozen', False):
    DEBUG_CHARAKTER        = 'None'
    DEBUG_ALLE_OPERATIONEN = False
    DEBUG_GROSSE_OPTIONEN  = False
    DEBUG_HIGHSCORE_EDITOR = False
    TESTVERSION            = False
