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
# Wunden / Schwächeanfall: eigene Hintergründe, damit die Leiden auf dem Feld
# sofort als solche zu erkennen sind (alle drei mit hellem Text).
CARD_BG_WUNDE           = (125, 35, 35)    # Meine Wunde – rot
CARD_BG_SCHWARZE_WUNDE  = (0, 0, 0)        # Schwarze Wunde – schwarz wie der Spiegel
CARD_BG_SCHWAECHEANFALL = (92, 88, 92)     # Ein Schwächeanfall – grau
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
    # Blasses Wissensblau: dieselbe Ressource, aber nur vorausgesetzt statt bezahlt.
    'wissensschwelle': (130, 170, 240),
}
RES_NAMES = {
    'geld': 'Geld', 'kultist': 'Kultist', 'vorrat': 'Vorrat',
    'reliquie': 'Reliquie', 'wissen': 'Wissen', 'verdacht': 'Verdacht',
    'kontakt': 'Kontakt', 'schwäche': 'Schwäche', 'verletzung': 'Verletzung',
    'nichts': 'Nichts', 'wissensschwelle': 'Wissensschwelle',
    # Statische Asyl-Gefahren (nur als danger_for, keine echten Ressourcen)
    'flüchtling': 'Flüchtling', 'gelehrter': 'Gelehrter',
    'adliger': 'Adliger', 'querulant': 'Querulant',
    # Mond-Gefahr (Ritual des Trabanten)
    'mond': 'Mond',
}
RES_ORDER = ['geld', 'kultist', 'vorrat', 'wissen', 'kontakt', 'verdacht', 'reliquie']

# ── Pseudo-Ressourcen in Doppelressourcen ────────────────────────────────────
# Sie stehen als eine Dual-Seite in einem Edukt, werden aber NIE abgezogen:
#   'nichts'          – kostet gar nichts, immer unbegrenzt verfügbar
#   'wissensschwelle' – jede zugewiesene Einheit hebt eine Wissens-SCHWELLE:
#                       du musst so viel Wissen haben, verlierst es aber nicht.
#                       Verfügbar also nur bis zur Höhe deines Wissens.
# Wer hier etwas ergänzt, muss NICHTS weiter anfassen: die Abzugsstellen
# (preview_after_selection, _execute_commit, confirm_dual) prüfen gegen diese
# Menge, die Verfügbarkeit läuft über SCHWELLEN_BASIS.
DUAL_PSEUDO_RES = frozenset({'nichts', 'wissensschwelle'})
# Pseudo-Ressource → echte Ressource, gegen die ihre Schwelle geprüft wird.
SCHWELLEN_BASIS = {'wissensschwelle': 'wissen'}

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
#
# Kalibriert auf den Wissens-Verschleiß am Schließer (50 %, abgerundet):
# bei Einkommen I pro Umlauf pendelt Wissen zwischen Tal ≈ I und Spitze ≈ 2I.
# Eine Schwelle T ist damit ab I ≈ T/2 in der zweiten Umlaufhälfte offen und ab
# I ≈ T durchgehend. Die alte Leiter [15,10,7,4,2,1] stammt aus der Zeit, als
# Wissen nur wuchs; im Spiel erwies sich schon [12,8,…] als zu sportlich.
SLOT_WISSEN_THRESHOLDS = [10, 7, 5, 3, 2, 1, 0, 0, 0, 0, 0, 0]

# Fenster der Tutorial-Textbox (tutorial._draw_popup). Die Oberkante liegt in
# der Lücke ZWISCHEN den beiden Kartenreihen: so bleibt die obere Reihe samt
# ihrer Ausgangssymbole (/, \, X, —) in jedem Schritt vollständig lesbar. Die
# Unterkante ist fest, damit die Box nicht von Schritt zu Schritt springt.
TUT_BOX_TOP    = LOWER_ROW_Y - 20     # 319 – knapp über der unteren Reihe
TUT_BOX_BOTTOM = 790

# Bonuskapitel des Tutorials (5 Götteroptionen, 6 Gefahren) ausblenden.
# True = das Tutorial endet nach der Flucht mit den beiden Lesetafeln, und die
# Kapitelauswahl zeigt nur noch die vier verbliebenen Kapitel. EINZIGER
# Schalter – Schrittliste und Kapitelreiter lesen beide von hier.
TUT_HIDE_BONUS_CHAPTERS = True

# ─────────────────────────────────────────────────────────────────────────────
# Tauschgriffe (Kontakt) – in der Lücke zwischen den beiden Kartenreihen.
#
# Die zwölf Slots stehen als sechs senkrechte Paare übereinander: Slot i liegt
# über Slot SLOT_COUNT-1-i, beide teilen sich ein X (SLOT_X[0] == SLOT_X[11]).
# Weil der Slot-Index ZUGLEICH die Position auf dem Förderband ist, verschiebt
# ein Tausch beide Karten um 11-2i Schritte:
#
#   Spalte (x)      Slots      Zeitsprung   Wissensschwelle oben
#   1200 (rechts)   0 ↔ 11     11              10
#    962            1 ↔ 10      9               7
#    724            2 ↔  9      7               5
#    486            3 ↔  8      5               3
#    248            4 ↔  7      3               2
#     10 (links)    5 ↔  6      1               1
#
# Der Preis ist überall gleich; WELCHE Spalte man nimmt, ist die Entscheidung.
# Dass der stärkste Griff zugleich der mit der höchsten Wissensschwelle ist
# (die obere Karte liegt dort meist verdeckt), ist beabsichtigt: die untere
# Karte sieht man immer, die Gegenleistung ist der Blindanteil des Preises.
# ─────────────────────────────────────────────────────────────────────────────
SWAP_GAP_TOP    = UPPER_ROW_Y + CARD_H     # 314 – Unterkante der oberen Reihe
SWAP_GAP_BOTTOM = LOWER_ROW_Y              # 339 – Oberkante der unteren Reihe
SWAP_HANDLE_W   = 68                       # Klickbreite, mittig über der Spalte
SWAP_HANDLE_H   = SWAP_GAP_BOTTOM - SWAP_GAP_TOP   # 25 – exakt die Lücke,
#   damit der Griff keine Klickfläche von den Karten stiehlt.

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
# Aktionsknöpfe „Zug bestätigen [SPACE]" und „Runde beenden [ENTER]"
# ─────────────────────────────────────────────────────────────────────────────
# Sie tun nichts Eigenes: ein Klick schickt genau dieselbe Taste ins Spiel.
# Platz: unter dem Ressourcen-Dreieck des Abreiseknopfs, links bündig mit ihm,
# rechts bis kurz vor den Trennstrich zu den Speicherslots.
ACTION_BTN_W   = 160          # wie der „Spiel speichern"-Knopf
ACTION_BTN_H   = 36
ACTION_BTN_GAP = 8
# Rechts bündig VOR dem Trennstrich: einen Knopf über der Kante könnte man für
# einen Teil der Speicherslots halten.
ACTION_BTN_X   = PILE_DIVIDER_X - (2 * ACTION_BTN_W + ACTION_BTN_GAP) - 5  # 1100
# Unterhalb der letzten Ressourcen-Beschriftung (RESOURCE_BAR_Y + 222 + Zeile):
# eine Zeile höher schnitte der linke Knopf das Wort „Reliquie" an.
ACTION_BTN_Y   = RESOURCE_BAR_Y + 245                                      # 940

# ─────────────────────────────────────────────────────────────────────────────
# Speicherslots (zwei, waagerecht, unter Ablage und Unbenutzte)
# ─────────────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# Wunden-Deck – liegt gedanklich LINKS AUSSERHALB des Bildschirms.
# Von hier fliegen „Meine Wunde"-Karten auf ihren Fixplatz und hierhin kehren
# sie zurück, wenn die Verletzung auskuriert wird. Nie sichtbar, dient nur als
# Start-/Zielpunkt der Fluganimation.
# ─────────────────────────────────────────────────────────────────────────────
WUNDEN_DECK_X = -CARD_W - 40
WUNDEN_DECK_Y = UPPER_ROW_Y

STORE_X = [DISC_X, ARCHIV_X]          # [1438, 1676]
STORE_Y  = LOWER_ROW_Y + CARD_H + 25     # 668  (25px gap below lower row)
STORE_COSTS = [5, 10]                     # Aktivierungskosten (temporäres Geld) Slot 0 bzw. 1

# ------------------------------------------------------------ Doppelklick
# Fenster für den zweiten Klick (Slot ⇄ Speicherslot). Die Karenz, mit der eine
# „X Züge"-Karte ihren Auto-Commit hinauszögert (GameState.AUTO_COMMIT_DELAY),
# muss GRÖSSER sein als dieses Fenster – sonst bestätigt sich der Zug, bevor der
# Doppelklick überhaupt zählen darf.
DBLCLICK_MS = 300

# ------------------------------------------- Auflösungstakt eines Mehrkarten-Zuges
# Bestätigt der Spieler mehrere Karten in einem Zug, werden sie NICHT in einem
# Frame abgearbeitet, sondern der Reihe nach – sonst ist nicht zu erkennen,
# welche Karte welchen Effekt ausgelöst hat. Der Wert ist über den Regler in den
# Optionen einstellbar (settings 'resolve_delay'), diese Grenzen gelten dabei.
RESOLVE_DELAY_MIN     = 0.1
RESOLVE_DELAY_MAX     = 2.0
RESOLVE_DELAY_DEFAULT = 0.4   # muss zu settings._defaults['resolve_delay'] passen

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
DEBUG_CHARAKTER = 'None'
# True → alle Operationskarten oben auf den Startstapel + Stufe-1-Ops bleibt_im_umlauf
DEBUG_ALLE_OPERATIONEN = False
# True → alle Karten aus carddata.GROSSE_OPTIONEN oben auf den Startstapel,
# dazu ein Blutmond (sonst wären die 6 blutmondgebundenen Großkarten tot).
# Dubletten werden vorher aus Zieh- und Weitere-Stapel entfernt.
DEBUG_GROSSE_OPTIONEN = False
# True → "Der Bürgerkrieg dauert an" liegt sofort oben auf dem Startstapel
# (zum Testen des Bürgerkrieg-Umbaus, ohne die Aufstand-Operation erst
# durchspielen zu müssen).
DEBUG_BUERGERKRIEG = False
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
    DEBUG_BUERGERKRIEG     = False
    DEBUG_HIGHSCORE_EDITOR = False
    TESTVERSION            = False
