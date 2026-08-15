"""Karten-Datentyp und Fabrikfunktionen."""

import math

import config
from config import CT_OPTION, CT_RESOURCE, CT_GOD, CT_DANGER, CT_CHOICE, RES_NAMES, RESOURCE_COLORS

# Maximales Level für ALLE Ressourcengefahren (inkl. verdacht und reliquie).
# Bis MAX wird beim Upgrade auf das nächsthöhere Level kollabiert; ab MAX
# verdoppelt sich stattdessen die Anzahl der Gefahrkarten (siehe gamestate).
MAX_DANGER_LEVEL = 5

# ── scalable (nur TESTVERSION) ────────────────────────────────────────────────
# Eine CT_OPTION ohne diese Flags und ohne 'extra' bekommt das k/n-Level-System
# (siehe gamestate: Mehrfach-Aktivierung pro Runde, n±1 bei Ablage, Kontakt-
# Auszahlung). Persistentes Level n = card.original_uses, Runden-Rest k = card.uses
# (k wird je Aktivierung −1 und bei Ablage auf n zurückgesetzt).
_SCALABLE_EXCLUDE = frozenset({
    'operation', 'ritual', 'gierig', 'vergänglich', 'abnutzung',
    'passiv', 'schützt', 'schließer', 'einmalig', 'bleibt_im_umlauf',
    'erstellt_rituale',
})


def kfm_round(x):
    """Kaufmännische Rundung: ab 0.5 wird aufgerundet (0.5→1, 2.5→3).

    Anders als Pythons round() (Banker-Rundung). Mengen sind stets ≥ 0.
    """
    return int(math.floor(x + 0.5))


def razzia_cost(verdacht, level):
    """Razzia-Eduktkosten (frei aus Geld+Kontakt zahlbar).

    Kosten = verdacht × level / 5 (kaufm. gerundet).
    """
    return kfm_round(verdacht * level / 5)


def _round_amounts(entries):
    """Rundet die Mengen in einer inputs/outputs-Liste kaufmännisch.

    Erlaubt damit rationale Werte als Mengenangabe auf allen Karten.
    Eintragsformat: (res, count, recyc); res darf ein Doppelressourcen-Tupel sein.
    """
    return [(res, kfm_round(count), recyc) for res, count, recyc in entries]
from carddata import (
    INSERT_CARD_DATA, GOD_OPTION_BASES, DANGER_BASES, SPECIAL_CARD_DATA,
    OPERATION_STUFE, JOSHUA_OPERATIONEN, KOMBI_OF, STATISCHE_GEFAHREN, ASYL_DANGER_INF,
    ASYL_DANGER_NAMES, _TAG_ASYL,
    FIXPLATZ_SLOT_LABELS, FIXPLATZ_SLOT_TIP, TAG_KOMMT_NAEHER, TIP_KOMMT_NAEHER,
    TAG_SCHERGEN, TIP_SCHERGEN, TAG_ALLES_VERLOREN, UNERBITTLICH_WUNDEN,
    SCHWARZE_WUNDE_NAME, SCHWARZE_WUNDE_TIP, BUERGERKRIEG_POOL,
    BUERGERKRIEG_START,
)


def danger_max_level(res):
    """Maximales Level einer Gefahr. Statische Asyl-Gefahren reichen bis 10,
    alle anderen bis MAX_DANGER_LEVEL (5)."""
    return 10 if res in STATISCHE_GEFAHREN else MAX_DANGER_LEVEL




# ── Flag-Registry: EINZIGE Quelle für Flag-Anzeige (Tag-Chip + Tooltip) ───────
#
# Früher waren diese Infos dreifach gepflegt: Card.__init__ (Attribut),
# renderer.tag_specs (Chip + Farbe + Bedingung) und renderer.FLAG_TIPS (Text).
# Jetzt: ein FlagSpec pro angezeigtem Flag. Card-Attribute der EINFACHEN Flags
# (reine Set-Mitgliedschaft) kommen aus SIMPLE_FLAG_ATTRS.
#
# Ein neues, einfaches Flag hinzufügen:
#   1) Attributnamen in SIMPLE_FLAG_ATTRS eintragen (→ self.<flag> = <flag> in flags)
#   2) optional einen FlagSpec in FLAG_DISPLAY ergänzen (Chip + Tooltip)
# Gameplay-Logik bleibt in gamestate.py.

# ── Disposition: das Schicksal einer Karte beim Erreichen des Ablagestapels ───
#
# card.disposition beantwortet GENAU EINE Frage: Wird die Karte zerstört, wenn
# sie den ABLAGESTAPEL erreicht? (Der Unbenutzt-Stapel ist ein anderer Ort und
# zerstört nie – dort parken ungenutzte Nicht-Umlauf-Optionen und kehren zurück.
# einmalig-Karten werden deshalb nie dorthin geroutet, sondern stets zur Ablage –
# so feuert einmalig egal über welchen der beiden Stapel die Karte abgeht.)
#
#   disposition          zerstört bei      zerstört, wenn         Tag
#                        BENUTZUNG?         UNGENUTZT abgelegt?
#   ─────────────────────────────────────────────────────────────────────────
#   bleibend (default)    nein              nein                  –
#   einmalig              ja                ja  (egal wie!)       EINMALIG
#   abnutzung             ja                nein (bleibt Umlauf)  ABNUTZUNG
#   vergänglich           nein (Nutzung      ja                   VERGÄNGLICH
#                              rettet sie)
#
# einmalig = „weg, sobald sie den Ablagestapel IRGENDWIE erreicht" (benutzt,
#   ungenutzt geschoben, per Erleuchtung+ abgelegt). Wird nie auf den
#   Unbenutzt-Stapel geroutet, damit sie auch ungenutzt nach dem Reshuffle
#   zerstört wird. Für klassische Einmalkarten (Operationsstufen, Gott Lv5,
#   Rächer, nicht-∞ Ressourcenkarten).
# abnutzung = „nur die Benutzung verbraucht sie; ungenutzt bleibt sie im
#   Umlauf". Für Umlaufkarten, die geduldig zirkulieren, bis man sie nutzt
#   (Ritual-/Kombistufen, Rächer in Ketten, Gustav, Ich haue besser ab).
# vergänglich = der Gegenfall: überlebt Benutzung, vergeht nur ungenutzt
#   (Wir kopieren und verbreiten).
#
# einmalig und abnutzung sind NICHT fast-gleich: einmalig zerstört auch
# beim ungenutzten Erreichen der Ablage (Erleuchtung+!), abnutzung nicht.
# disposition ist die kanonische Quelle – tick UND Anzeige lesen nur dies.
# Orthogonale Zusatzeffekte (effekt_bei_ablage, objekt_der_durchsuchungen, Recyc)
# bleiben eigene Attribute – disposition entscheidet nur das *Ob* der Zerstörung.
DISP_KEEP         = 'bleibend'
DISP_EINMALIG     = 'einmalig'      # zerstört, sobald Ablagestapel erreicht (immer)
DISP_ABNUTZUNG    = 'abnutzung'     # zerstört nur bei Benutzung (sonst Umlauf)
DISP_VERGAENGLICH = 'vergänglich'   # zerstört nur ungenutzt (überlebt Benutzung)


def disposition_from_flags(flags):
    """Leitet die disposition aus den Flag-Tokens ab.
    Token-Name == Disposition-Wort (einheitlich), plus zwei Sonderfälle:
      'einmalig'    → DISP_EINMALIG      (immer bei Ablage)
      'abnutzung'   → DISP_ABNUTZUNG     (nur bei Benutzung)
      'vergänglich' → DISP_VERGAENGLICH  (nur ungenutzt)
      'operation'   → DISP_ABNUTZUNG     (Operationsstufe verbraucht bei Nutzung)
      'ritual'      → DISP_ABNUTZUNG     (impliziert Verbrauch-bei-Nutzung;
                      ungenutzt feuert separat der Ritual-Abbruch in gamestate).

    Reihenfolge: 'vergänglich' und 'einmalig' stehen VOR 'operation'/'ritual'.
    Die beiden sind AUSDRÜCKLICHE Angaben, 'operation'/'ritual' liefern nur den
    Standardfall ABNUTZUNG – eine ausdrückliche Angabe schlägt einen Standard.
    'vergänglich' ist dabei das genaue Gegenteil (überlebt Benutzung, vergeht
    nur ungenutzt): ohne diese Reihenfolge wäre „Wir kopieren und verbreiten"
    (operation + vergänglich) verkehrt herum, und ihr Objekt-der-Durchsuchungen-
    Effekt (siehe _arrive_destroyed_effects) hätte nie feuern können.
    'einmalig' ist die Verschärfung (zerstört auch UNGENUTZT): davon leben die
    vier Asyl-Aufnahmekarten – sie sind Operationsstufen, sollen aber ungenutzt
    nicht ins Archiv wandern, sondern vergehen (Ausgänge X / X)."""
    if 'vergänglich' in flags: return DISP_VERGAENGLICH
    if 'einmalig'    in flags: return DISP_EINMALIG
    if 'operation'   in flags: return DISP_ABNUTZUNG
    if 'abnutzung'   in flags: return DISP_ABNUTZUNG
    if 'ritual'      in flags: return DISP_ABNUTZUNG
    return DISP_KEEP


class FlagSpec:
    """Anzeige-Spezifikation eines Flags: Tag-Chip-Label, Farben (dunkler/heller
    Kartengrund), Tooltip und Sichtbarkeits-Bedingung."""
    __slots__ = ('tag_key', 'label', 'col_dark', 'col_light', 'tip', 'cond')

    def __init__(self, tag_key, label, col_dark, col_light, tip, cond):
        self.tag_key   = tag_key
        self.label     = label
        self.col_dark  = col_dark
        self.col_light = col_light
        self.tip       = tip
        self.cond      = cond

    def active(self, card):
        return bool(self.cond(card))

    def color(self, dark_bg):
        return self.col_dark if dark_bg else self.col_light


def _attr(name):
    """Bedingung: einfaches Attribut ist truthy (late-binding-sicher)."""
    return lambda c, _n=name: bool(getattr(c, _n, False))


# Ressourcefarben für Spiegel-Flags inkl. schwäche/verletzung (nicht in RESOURCE_COLORS).
_SPIEGEL_RES_COLORS = {
    **RESOURCE_COLORS,
    'schwäche':   (170, 170, 100),
    'verletzung': (210, 90,  90),
}

# Reihenfolge = Anzeigereihenfolge der Tag-Chips auf der Karte.
FLAG_DISPLAY = [
    FlagSpec('ressource', "RESSOURCE", (130, 210, 130), (40, 100, 40),
             "Ressourcenkarte – gibt automatisch die Ressource, sobald sie den "
             "Ablagestapel erreicht.",
             lambda c: c.card_type == CT_RESOURCE),
    # Nicht neben ALLE SICHTBAR: wenn ohnehin das ganze Feld offen liegt, ist
    # „diese eine Karte liegt offen" keine Zusatzinformation mehr.
    FlagSpec('sichtbar', "SICHTBAR", (130, 210, 160), (40, 130, 70),
             "Immer sichtbar – liegt immer offen, unabhängig vom Wissensstand.",
             lambda c: (getattr(c, 'immer_sichtbar', False)
                        and getattr(c, 'extra', None) not in (
                            'erleuchtung', 'erleuchtung_discard'))),
    FlagSpec('passiv', "PASSIV", (130, 210, 160), (40, 130, 70),
             "Passiv – kann nicht angeklickt oder genutzt werden.",
             _attr('passiv')),
    FlagSpec('speicherbar', "SPEICHERBAR", (100, 190, 220), (30, 110, 160),
             "Speicherbar – kann trotz Passivität auf einen Speicherslot "
             "abgelegt und wieder herausgenommen werden.",
             _attr('speicherbar')),
    FlagSpec('alle_sichtbar', "ALLE SICHTBAR", (150, 200, 245), (30, 90, 160),
             "Solange diese Karte im Feld liegt, liegen ALLE Karten offen – "
             "unabhängig vom Wissensstand.",
             lambda c: getattr(c, 'extra', None) in ('erleuchtung',
                                                     'erleuchtung_discard')),
    # 'tödlich' hat bewusst KEINEN Chip mehr: die Wirkung steht als Effektzeile
    # „Niederlage" am Push-off-Viertelkreis (derive_effekte) – Chip und Zeile
    # wären dieselbe Aussage zweimal.
    # 'statisch' wird ebenfalls nicht als Chip angezeigt – die Wirkung steht als
    # Textzeile unten auf der Karte (siehe renderer.draw_card).
    FlagSpec('schwindend', "SCHWINDEND", (160, 210, 170), (30, 130, 70),
             "Schwindend – wenn diese Gefahr abgewendet (genutzt) wird, sinkt "
             "sie um 1 Level.",
             _attr('schwindend')),
    FlagSpec('beschlagnahmt', "BESCHLAGNAHMT", (225, 115, 115), (180, 25, 25),
             "Beschlagnahmung – Bestechung: 2 Geld/Kontakt je permanent (∞) "
             "produzierter Einheit der häufigsten ∞-Ressource (gestapelte ∞×N "
             "zählen N). Nicht bezahlt: ALLE ∞-Karten dieses Typs verschwinden "
             "aus dem Spiel. Kehrt übers Mischen zurück.",
             lambda c: getattr(c, 'confiscates', 0) or getattr(c, 'beschlagnahmung_dynamic', False)),
    # 'gierig' hat bewusst KEINEN Chip mehr: die Wirkung steht als Effektzeile
    # „Gierig: Kosten steigen um Basiswert" am Nutzungs-Viertelkreis. Der
    # dynamische Tooltip (aktuelle Kosten) hängt jetzt an dieser Zeile
    # (renderer._flag_tooltip_text, Schlüssel 'effekt:gierig').
    FlagSpec('rabatt_20', "20% RABATT", (100, 200, 130), (30, 130, 70),
             "20% Rabatt – alle Eduktkosten außer Verdacht sind um 20% reduziert. "
             "Verdacht im Produkt ist ebenfalls um 20% reduziert.",
             _attr('rabatt_20')),
    FlagSpec('rabatt_50', "50% RABATT", (240, 210, 60), (180, 140, 0),
             "50% Rabatt – alle Eduktkosten außer Verdacht sind um 50% reduziert. "
             "Verdacht im Produkt ist ebenfalls um 50% reduziert. "
             "Stapel nicht mit anderen Rabatten.",
             _attr('rabatt_50')),
    FlagSpec('erstellt_rituale', "RITUALE", (190, 140, 50), (140, 90, 10),
             "Rituale sind mächtige, mehrstufige Ketten. Die letzte Stufe jedes "
             "Rituals erfordert einen Blutmond. Kommt eine Ritual-Karte ungenutzt "
             "auf die Ablage, entsteht ein Rächer der Götter und alle Karten "
             "dieses Rituals werden vernichtet. "
             "Ausnahme: Die Startkarte jedes Rituals fällt bei Nichtnutzung "
             "folgenlos weg – erst die Folgestufen sind bindend.",
             _attr('erstellt_rituale')),
    FlagSpec('schützt', "SCHÜTZT", (220, 200, 140), (160, 130, 50),
             "Schützt – es springt immer nur EIN Schützer an: der äußerste "
             "(kleinster Slot, Speicher zuletzt). Er blockiert Schwäche-/"
             "Verletzungs-Zuwachs für je 1 Leben und fängt tödliche Gefahren "
             "ab, statt dass du verlierst – das kostet pauschal 5 Leben. Bei 0 "
             "Leben löst er sich auf.",
             _attr('schützt')),
    FlagSpec('schwarzer_spiegel', "SPIEGEL", (160, 100, 210), (80, 40, 150),
             "Der Schwarze Spiegel invertiert Gefahrenänderungen nach oben und unten. "
             "Pro Gefahr kann er dies zweimal tun, die dritte Änderung "
             "bricht ihn.",
             _attr('schwarzer_spiegel')),
    # Spiegel-Kratzer / Tiefer-Riss Flags (dynamisch auf den schwarzer_spiegel gesetzt)
    # Farben entsprechen der jeweiligen Ressource; schwäche/verletzung haben eigene
    # Fallback-Farben da sie nicht in RESOURCE_COLORS stehen.
    *[FlagSpec(f'spiegel_kratzer_{res}',
               f'{label}: Ein leichter Kratzer',
               _SPIEGEL_RES_COLORS[res],
               tuple(max(0, c - 70) for c in _SPIEGEL_RES_COLORS[res]),
               f'Die {label}-Gefahr wurde bereits einmal vom Spiegel invertiert.',
               lambda c, _f=f'spiegel_kratzer_{res}': _f in c.flags)
      for res, label in [('geld','Geld'),('vorrat','Vorrat'),('wissen','Wissen'),
                         ('kontakt','Kontakt'),('kultist','Kultist'),('reliquie','Reliquie'),
                         ('verdacht','Verdacht')]],
    *[FlagSpec(f'spiegel_riss_{res}',
               f'{label.upper()}: EIN TIEFER RISS',
               _SPIEGEL_RES_COLORS[res],
               tuple(max(0, c - 70) for c in _SPIEGEL_RES_COLORS[res]),
               f'Die {label}-Gefahr wurde zweimal invertiert – der Spiegel bricht beim nächsten Mal.',
               lambda c, _f=f'spiegel_riss_{res}': _f in c.flags)
      for res, label in [('geld','Geld'),('vorrat','Vorrat'),('wissen','Wissen'),
                         ('kontakt','Kontakt'),('kultist','Kultist'),('reliquie','Reliquie'),
                         ('verdacht','Verdacht')]],
    FlagSpec('liegt_unten', "UNTEN", (120, 160, 200), (120, 160, 200),
             "Liegt unten – diese Karte landet nach jedem Mischen ganz unten "
             "im Nachziehstapel.",
             _attr('liegt_unten')),
    FlagSpec('liegt_oben', "OBEN", (200, 160, 120), (180, 120, 60),
             "Liegt oben – diese Karte landet nach jedem Mischen ganz oben "
             "im Nachziehstapel.",
             _attr('liegt_oben')),
    FlagSpec('in_starthand', "STARTHAND", (150, 200, 150), (60, 130, 70),
             "In der Starthand – diese Karte ist zu Spielbeginn garantiert im "
             "Deck und landet nie in der Fernen Zukunft.",
             _attr('in_starthand')),
    FlagSpec('erblindung', "ERBLINDUNG", (140, 140, 200), (60, 60, 140),
             "Es wird schwarz um mich. Nur ein spezielles Pulver kann mich "
             "jetzt retten.",
             _attr('erblindung')),
    # Der frühere Chip GANZER ZUG ist hier bewusst NICHT mehr eingetragen.
    # Er ist im parametrischen Chip „m Zug/Züge" aufgegangen, den der Renderer
    # selbst baut (Label und Tooltip hängen an card.zuege).
    # Siehe renderer.draw_card und renderer._flag_tooltip_text.
    FlagSpec('schließer', "SCHLIESS.", (190, 210, 230), (80, 110, 150),
             "Dieser Stapel war nur für dich bestimmt. Ich gehe jetzt und "
             "schließe ihn.",
             _attr('schließer')),
    FlagSpec('benötigt_blutmond', "BLUTMOND", (180, 60, 60), (140, 20, 20),
             "Diese Option ist nur während eines Blutmondes verfügbar.",
             _attr('benötigt_blutmond')),
    FlagSpec('benötigt_raecher_in_ketten', "RÄCHER IN KETTEN", (100, 60, 140), (70, 30, 110),
             "Verschwindet, sobald kein Rächer in Ketten mehr im Spiel ist.",
             _attr('benötigt_raecher_in_ketten')),
    FlagSpec('ritual', "RITUAL", (190, 140, 50), (150, 90, 10),
             "Ritualkarte: Rituale sind spezielle Operationen. Wird eine Karte ungenutzt " "abgelegt, entsteht ein Rächer der Götter und alle Karten dieses Rituals "
             "werden vernichtet.",
             _attr('ritual')),
]

# tag_key → Tooltip-Text (für Renderer-Hover; dynamische Fälle wie 'gierig'
# und 'folge_formula:' überschreibt der Renderer weiterhin selbst).
FLAG_TIP_BY_KEY = {spec.tag_key: spec.tip for spec in FLAG_DISPLAY}
# Tag-lose Tooltips (kein eigener Chip; teils via display_tags gezeigt) –
# hier nur als Nachschlag-Reserve, damit kein Text verloren geht.
FLAG_TIP_BY_KEY.update({
    # ── Tooltips von Effektzeilen (Schlüssel = Effekt.key ohne 'effekt:') ─────
    # Sie standen früher an Chips, die es nicht mehr gibt (TÖDLICH, „m Züge").
    # Der Renderer streift das Präfix ab und landet hier (_flag_tooltip_text).
    # Wortgleich mit dem früheren TÖDLICH-Chip – derselbe Satz, nur an der
    # Effektzeile statt am Chip (die Übersetzung gilt unverändert weiter).
    'niederlage': ("Tödlich – erreicht diese Karte UNGENUTZT den Ablagestapel, "
                   "ist das Spiel verloren."),
    'zuege_ungenutzt': ("So viele Züge kostet es, wenn diese Karte UNGENUTZT "
                        "herausgeschoben wird."),
    'blutmond_weiter': ("Sind die Leben dieses Schützers aufgebraucht, vergeht "
                        "er – und der Blutmond zieht weiter: „Der Blutmond hält "
                        "an“ verschwindet und die Mond-Gefahr fällt auf 0. "
                        "Es ist der einzige Weg, den Blutmond wieder loszuwerden."),
    'entfernt_seher': ("Prophet und Großer Seher verschwinden vollständig aus "
                       "dem Spiel – aus allen Stapeln und aus dem Feld."),
    'objekt_der_durchsuchungen': ("Dies ist, wonach sie her sind. Wird diese "
                                  "Karte ungenutzt herausgeschoben, vergeht sie "
                                  "– und nimmt eine Beschlagnahmung mit."),
    'folgekarte': ("Diese Karte legt nach der Nutzung eine oder "
                   "mehrere Karten in den Nachzieh- oder Ablagestapel."),
    'operation': "Teil einer Operation – Stufenkarte einer mehrstufigen Kette.",
    'gustav_dynamic': "Kosten: 80% deines aktuellen Verdachts (live berechnet).",
    'nutzung_rundenende': ("Nach Nutzung wird sofort der Zug beendet – nicht "
                           "klickbar, wenn dieses Auto-Commit eine tödliche "
                           "Gefahr schöbe."),
    'egbert_aktiv': "Egbert, der Betörer – aktive Freundschaft.",
    'joshua_aktiv': ("Solange sichtbar: jede Nicht-Ritual-Operation (Kirchenbau, "
                     "Untergrundpresse, Großer Aufstand, Asyl) produziert +3 "
                     "Kontakt zusätzlich."),
    'rabia_aktiv': ("Solange sichtbar: alle Gottesoptionen und alle abwendbaren "
                    "Gefahren erhalten 20% Rabatt."),
    # ── Symbol-Tooltips (Effekt-/Kombizeile unten auf der Karte) ──────────────
    # Werden vom Renderer als 'sym:<key>'-Hover registriert (siehe
    # _flag_tooltip_text). Jedes Symbol auf einer Folgekarten-/Kombizeile ist
    # einzeln hoverbar.
    'sym_nachzieh': ("↑ – Diese Folgekarte wird oben auf den Nachziehstapel "
                     "gelegt."),
    'sym_ablage':   ("↓ – Diese Folgekarte wird auf den Ablagestapel gelegt."),
    'sym_wirdzu':   ("→ – Diese Karte verwandelt sich nach der Nutzung in die "
                     "genannte Karte."),
    'sym_entfernen': ("× – Die genannte Karte wird aus dem Spiel entfernt "
                      "(bei „(1×)“ nur ein einzelnes Exemplar, sonst alle)."),
    'sym_und':      ("+ – UND: alle genannten Folgekarten entstehen gemeinsam."),
    'sym_oder':     ("/ – ODER: du wählst genau eine der genannten Karten aus."),
    'sym_kombi':    ("+ / = – Diese Karten werden zusammengeführt: wählst du "
                     "sie im selben Zug gemeinsam aus, verschmelzen sie zum "
                     "Ergebnis rechts vom =."),
    # ── Recycling-/Unendlich-Symbole auf den Ressourcenkreisen ────────────────
    'res_recyc_edukt':   ("Lege für jedes Symbol eine verbrauchbare Ressource "
                          "dieses Typs auf den Ablagestapel."),
    'res_inf_edukt':     ("Verbrauche für jedes Symbol eine wiederkehrende "
                          "Ressource dieses Typs aus deinem Deck."),
    'res_recyc_produkt': ("Lege für jedes Symbol eine verbrauchbare Ressource "
                          "dieses Typs auf den Ablagestapel, anstatt die "
                          "Ressource direkt zu erhalten."),
    'res_inf_produkt':   ("Lege für jedes Symbol eine unverbrauchbare Ressource "
                          "dieses Typs auf den Ablagestapel."),
    # ── Voraussetzungen auf der Mittellinie ───────────────────────────────────
    'res_voraussetzung': ("Diese Ressourcen benötigst du, um diese Option "
                          "überhaupt nutzen zu können. Sie werden dir nicht "
                          "abgezogen."),
})

# Einfache Flags: reine Set-Mitgliedschaft → gleichnamiges bool-Attribut.
SIMPLE_FLAG_ATTRS = (
    'passiv', 'immer_sichtbar', 'einmalig', 'bleibt_im_umlauf',
    'tödlich', 'statisch', 'schwindend', 'erblindung', 'verschwinde',
    'vertreibt_erleuchtung', 'gierig', 'liegt_unten', 'liegt_oben', 'in_starthand',
    'schließer',
    'fixplatz_speicher_2', 'fixplatz_speicher_1', 'predigt', 'raserei_dynamic',
    'buergerkrieg_ende', 'vergiftet_wunden', 'schattenspender', 'blender_dynamic',
    'dieb_verlust', 'schwarzassasin_wunde', 'blender_reset',
    'ganzer_zug', 'operation', 'gustav_dynamic',
    'nutzung_rundenende', 'bunter_hund_aktiv',
    'objekt_der_durchsuchungen', 'abnutzung', 'vergänglich',
    'rabia_aktiv', 'egbert_aktiv', 'joshua_aktiv', 'benötigt_blutmond',
    'rabatt_20', 'rabatt_50', 'erstellt_rituale', 'schützt',
    'schwarzer_spiegel', 'wiederverwertung_aktiv',
    'knochenverwertung', 'spiegel_schliff_dynamic', 'speicherbar',
    'benötigt_raecher_in_ketten', 'polizei_bedingung', 'ablenkung_bedingung',
    # Interne Mechanik-Flags (kein Tag-Chip; früher als 'x' in flags / display_tag
    # abgefragt – jetzt einheitlich als Attribut, siehe Stage-2-Bereinigung).
    'militaer_uebernimmt', 'keine_gnade', 'unsägliches_verlangen',
    'alles_zu_seiner_zeit', 'ritual', 'ritual_auftakt',
)


# ─────────────────────────────────────────────────────────────────────────────
# AUSGÄNGE – was mit der Karte SELBST geschieht
#
# Für jedes der beiden Ereignisse (Nutzung / ungenutzt herausgeschoben) gilt
# genau EINER dieser Ausgänge. Sie werden als großes Symbol in die untere linke
# (Nutzung) bzw. untere rechte Ecke (Push-off) gezeichnet, je in einem
# Viertelkreis. Das ersetzt die Flags einmalig / abnutzung / vergänglich /
# bleibt_im_umlauf vollständig: die vier waren nur eine indirekte Kodierung
# genau dieser Matrix, und zwar eine, die dem Spieler nie sagte WOHIN.
#
#   disposition          Nutzung   ungenutzt
#   bleibend                /          \
#   abnutzung               X          \
#   einmalig                X          X
#   vergänglich             /          X
#   + bleibt_im_umlauf      /          /      (immer Ablage)
#
# AUSGANG_NIE bedeutet: dieses Ereignis kann bei dieser Karte gar nicht
# eintreten (passive Karten lassen sich nie nutzen). Dann wird KEIN Symbol
# gezeichnet; der Hover am leeren Viertelkreis erklärt, dass es nicht vorkommt.
# ─────────────────────────────────────────────────────────────────────────────
AUSGANG_ABLAGE    = 'ablage'      # /   Karte kommt auf den Ablagestapel
AUSGANG_ARCHIV    = 'archiv'      # \   Karte kommt ins Archiv
AUSGANG_ZERSTOERT = 'zerstoert'   # X   Karte wird zerstört
AUSGANG_ERSETZT   = 'ersetzt'     # →   Karte wird durch eine andere ersetzt
AUSGANG_NIE       = None          #     Ereignis kann nicht eintreten

# Das Ersetzt-Symbol ist derselbe Pfeil wie bei einer WirdZu-Folgekarte
# (sym_wirdzu): „aus dieser Karte wird jene". Der frühere Gedankenstrich sagte
# das nicht – er sah aus wie „nichts passiert".
AUSGANG_SYMBOL = {
    AUSGANG_ABLAGE:    '/',
    AUSGANG_ARCHIV:    '\\',
    AUSGANG_ZERSTOERT: 'X',
    AUSGANG_ERSETZT:   '→',
}


class Effekt:
    """Ein zusätzlicher Effekt, den eine Karte auslöst – alles außer dem
    Verbleib der Karte selbst (der ist der Ausgang, s.o.).

    key       – interner Name, Referenz für die Logik
    tag_key   – Sprachschlüssel des sichtbaren Texts; der Renderer löst ihn mit
                T(tag_key, **params) auf. Bewusst eine Referenz statt eines
                fertigen Strings: cards.py darf lang.py nicht importieren, und
                die Texte müssen übersetzbar bleiben.
    params    – Platzhalterwerte für den Sprachschlüssel
    herkunft  – 'use' | 'pushoff' | 'beide' | 'zerstörung'; bestimmt, mit
                welchem Viertelkreis die Textbox per Linie verbunden wird. Jeder
                Effekt MUSS eine Herkunft haben – er kann nicht aus dem Nichts
                entstehen.
                'zerstörung' ist der Sonderfall OHNE Viertelkreis: der Effekt
                hängt weder an der Nutzung noch am Herausschieben, sondern am
                Vergehen der Karte selbst (Blutmond-Schützer). Der Renderer
                findet dafür kein Zentrum und zeichnet die Zeile deshalb ohne
                Verbindungslinie – genau richtig, denn beide Ecken behaupteten
                sonst etwas Falsches.
    bedingt   – True, wenn der Effekt nur unter Umständen feuert (Ritualabbruch
                verschont die Auftaktkarte, schwindend nur bei genutzten
                Gefahren …). Die Anzeige kann das kennzeichnen, statt zu lügen.
    gut       – True = Vorteil, False = Nachteil, None = neutral. Nur Farbe.
    rang      – Lesereihenfolge. Der Renderer sortiert nach (rang, Textlänge)
                und zeichnet von unten nach oben, d.h. kleiner rang = weiter
                UNTEN = zuletzt gelesen. Default 0; −1 nehmen Nebenwirkungen,
                die nach der eigentlichen Handlung kommen (Gefahr auf festen
                Wert setzen). Ohne dieses Feld entschied allein die Textlänge,
                und eine Nebenwirkung konnte mitten zwischen den Handlungen
                landen.
    """
    __slots__ = ('key', 'tag_key', 'params', 'herkunft', 'bedingt', 'gut', 'rang')

    HERKUNFT = ('use', 'pushoff', 'beide', 'zerstörung')

    def __init__(self, key, tag_key, herkunft, params=None, bedingt=False,
                 gut=None, rang=0):
        assert herkunft in self.HERKUNFT, herkunft
        self.key      = key
        self.tag_key  = tag_key
        self.params   = params or {}
        self.herkunft = herkunft
        self.bedingt  = bedingt
        self.gut      = gut
        self.rang     = rang

    def gilt_fuer(self, ereignis):
        return self.herkunft == ereignis or self.herkunft == 'beide'

    def __repr__(self):
        return f"Effekt({self.key!r}, {self.tag_key!r}, {self.herkunft!r})"


# Die sieben Ressourcengefahren – für die Sammelzeile, wenn eine Karte sie
# alle auf denselben Wert setzt (sonst stünden sieben Zeilen auf der Karte).
_RES_GEFAHREN = ('geld', 'vorrat', 'wissen', 'kontakt', 'kultist',
                 'reliquie', 'verdacht')


def _gefahr_effekte(card, mods, herkunft, prefix_key=None):
    """Baut Effekte aus einer danger_mods-Liste. Deckt alle drei Schreibweisen
    ab: (res, delta), (res,'set',lv), (res,'upgrade_n',n).

    Sonderfall: Setzt die Karte ALLE sieben Ressourcengefahren auf denselben
    Wert („Brand zur Eröffnung"), wird daraus EINE Sammelzeile statt sieben.
    """
    sets = {e[0]: e[2] for e in (mods or [])
            if isinstance(e, tuple) and len(e) == 3 and e[1] == 'set'}
    if set(sets) >= set(_RES_GEFAHREN) and len(set(sets.values())) == 1:
        lv   = next(iter(sets.values()))
        rest = [e for e in mods
                if not (isinstance(e, tuple) and len(e) == 3 and e[1] == 'set'
                        and e[0] in _RES_GEFAHREN)]
        key  = 'card_fx_alle_gefahren_0' if lv == 0 else 'card_fx_alle_gefahren_set'
        sammel = [Effekt('alle_gefahren', key, herkunft, {'lv': lv}, gut=(lv == 0))]
        return sammel + _gefahr_effekte(card, rest, herkunft, prefix_key)
    out = []
    for i, entry in enumerate(mods or []):
        if not isinstance(entry, tuple) or not entry:
            continue
        dres = entry[0]
        if len(entry) == 3 and entry[1] == 'upgrade_n':
            out.append(Effekt(f'gefahr_up_{dres}_{i}', 'card_fx_gefahr_upgrade', herkunft,
                              {'res': dres, 'n': entry[2]}, gut=False))
        elif len(entry) == 3 and entry[1] == 'set':
            # rang=-1: „Gefahr X → Lv.n" ist eine Nebenwirkung, keine Handlung.
            # Sie gehört unter die Folgekarten-Zeilen (Staatsstreich).
            out.append(Effekt(f'gefahr_set_{dres}_{i}', 'card_fx_gefahr_set', herkunft,
                              {'res': dres, 'lv': entry[2]}, gut=False, rang=-1))
        elif len(entry) == 2 and isinstance(entry[1], int):
            # Verb statt Rechenausdruck: „Verringert Razzia-Gefahr" liest sich
            # ein Spieler sofort, „Gefahr Verdacht −1Lv" musste er entziffern.
            # Die ×n-Variante gibt es nur, weil |delta| > 1 grundsätzlich möglich
            # ist – in den Kartendaten steht bislang überall ±1.
            delta = entry[1]
            richtung = 'senken' if delta < 0 else 'steigern'
            key  = f'card_fx_gefahr_{richtung}'
            if abs(delta) > 1:
                key += '_n'
            out.append(Effekt(f'gefahr_{dres}_{i}', key, herkunft,
                              {'res': dres, 'delta': delta}, gut=(delta < 0)))
    return out


def wissen_floor_wert(extra, default=0):
    """N aus dem extra-Namen 'wissen_floor_N' (0, wenn es keiner ist).

    Eine Quelle für Anzeige (derive_effekte) und Wirkung (gamestate) – die Zahl
    steht damit ausschließlich in den Kartendaten."""
    if not extra or not str(extra).startswith('wissen_floor_'):
        return default
    try:
        return int(str(extra)[len('wissen_floor_'):])
    except ValueError:
        return default


def _folge_effekte(entries, herkunft, prefix):
    """Folgekarten-Einträge → Effektzeilen, mit Herkunft ('use' | 'pushoff').

    JEDE Folgekarte wird ein eigener Effekt mit eigener Zeile und eigener
    Verbindungslinie – eine Sammelzahl („Folgekarten: 2") sagt dem Spieler
    nichts. Eine Wahl-Gruppe bleibt EINE Zeile, in der alle Alternativen
    ausgeschrieben stehen; so bleibt sie später als Ganzes hoverbar.
    wird_zu ist KEIN Effekt, sondern der Ausgang „ersetzt".
    """
    out = []
    for i, e in enumerate(entries or []):
        if not isinstance(e, tuple) or not e:
            continue
        tag = e[0]
        if tag == 'wird_zu':
            continue
        key = f'{prefix}_{i}'
        if tag == 'wahl_wird_zu' and len(e) >= 2:
            # Wie 'wahl', aber der Pfeil ist der Ersetzt-Pfeil: die gewählte
            # Karte landet nicht auf einem Stapel, sie wird DIESE Karte.
            out.append(Effekt(key, 'card_fx_folge', herkunft,
                              {'keys': list(e[1]), 'pfeil': '→',
                               'n': 1, 'oder': True}))
        elif tag == 'wahl' and len(e) >= 2:
            keys, ziel = e[1], (e[2] if len(e) > 2 else 'ablage')
            out.append(Effekt(key, 'card_fx_folge', herkunft,
                              {'keys': list(keys), 'pfeil': _folge_pfeil(ziel),
                               'n': 1, 'oder': True}))
        elif tag == 'legen_n' and len(e) >= 4:
            out.append(Effekt(key, 'card_fx_folge', herkunft,
                              {'keys': [e[1]], 'pfeil': _folge_pfeil(e[3]),
                               'n': e[2], 'oder': False}))
        elif tag in ('entfernt', 'entfernt_einen') and len(e) == 2:
            out.append(Effekt(key, 'card_fx_folge', herkunft,
                              {'keys': [e[1]], 'pfeil': '×', 'n': 1,
                               'oder': False,
                               'einzeln': tag == 'entfernt_einen'}, gut=True))
        elif len(e) == 2:
            out.append(Effekt(key, 'card_fx_folge', herkunft,
                              {'keys': [e[0]], 'pfeil': _folge_pfeil(e[1]),
                               'n': 1, 'oder': False}))
    return out


def _folge_pfeil(ziel):
    """Zielsymbol einer Folgekarte – wie im alten System: ↑ Nachziehstapel,
    ↓ Ablage. (× für Entfernen setzt der Aufrufer direkt.)"""
    return '↑' if ziel in ('nachzieh', 'nachziehstapel') else '↓'


def folge_namen(keys):
    """Kartennamen zu Folgekarten-Schlüsseln (deutsch; der Renderer übersetzt)."""
    out = []
    for k in keys:
        data = INSERT_CARD_DATA.get(k) or SPECIAL_CARD_DATA.get(k)
        out.append(data.get('name', k) if data else k)
    return out


def _ersatz_name(card, ausgang):
    """Name der Karte, durch die ersetzt wird – nur beim Ersetzt-Ausgang.

    Zwei Quellen: eine WirdZu-Folgekarte (dann steht der Zielname in
    INSERT_CARD_DATA) oder eine geschobene Kaskadengefahr (dann ist es die
    nächsthöhere Stufe derselben Gefahr). Ohne diesen Namen wäre das „—"
    stumm – es sagt DASS ersetzt wird, aber nicht wodurch.
    """
    if ausgang != AUSGANG_ERSETZT:
        return None
    for quelle in ('folgekarten', 'ungenutzt_folgekarten'):
        for e in (getattr(card, quelle, None) or []):
            if isinstance(e, tuple) and len(e) == 2 and e[0] == 'wird_zu':
                data = INSERT_CARD_DATA.get(e[1]) or SPECIAL_CARD_DATA.get(e[1])
                return data.get('name') if data else e[1]
    if card.card_type == CT_DANGER and getattr(card, 'kaskaden_gefahr', False):
        res    = getattr(card, 'danger_for', None)
        lv     = getattr(card, 'danger_level', 1)
        namen  = DANGER_BASES.get(res, ([], []))[0]
        if namen:
            return namen[min(lv + 1, len(namen)) - 1]
    return None


def derive_effekte(card):
    """Alle Zusatzeffekte einer Karte als Effekt-Liste, jeder mit Herkunft.

    EINZIGE Quelle für die Effektzeilen und ihre Verbindungslinien zu den
    beiden Viertelkreisen. Ersetzt die frühere if-Kette im Renderer, in der
    Herkunft nur implizit als „Unbenutzt:"-Textpräfix vorkam.

    NICHT enthalten sind Nutzungs-BEDINGUNGEN (benötigt_blutmond,
    polizei_bedingung, ablenkung_bedingung, Kostenformeln wie Razzia oder
    Knochenverwertung). Die beschreiben, OB man die Karte spielen darf, nicht
    was danach passiert – sie bleiben Chips bzw. Kostenzeilen.
    """
    eff = []
    passiv = getattr(card, 'passiv', False)

    # ── Züge ─────────────────────────────────────────────────────────────────
    # EINZIGE Anzeige der Zugkosten: der frühere Chip „m Züge" oben auf der
    # Karte ist entfallen, er sagte dasselbe wie diese Zeile. Singular/Plural
    # über zwei Sprachschlüssel – „1 Züge" war schlicht falsch.
    def _zuege_key(m):
        return 'card_fx_zug' if m == 1 else 'card_fx_zuege'
    if getattr(card, 'zuege', 0) and not passiv:
        eff.append(Effekt('zuege', _zuege_key(card.zuege), 'use',
                          {'m': card.zuege}, gut=False))
    if getattr(card, 'zuege_ungenutzt', 0):
        eff.append(Effekt('zuege_ungenutzt', _zuege_key(card.zuege_ungenutzt),
                          'pushoff', {'m': card.zuege_ungenutzt}, gut=False))

    # ── Gefahrenänderungen ───────────────────────────────────────────────────
    # danger_mods feuern bei NUTZUNG – außer bei passiven Karten, die sich nie
    # nutzen lassen; dort ist der Push-off der einzige mögliche Auslöser.
    eff += _gefahr_effekte(card, getattr(card, 'danger_mods', None),
                           'pushoff' if passiv else 'use')
    eff += _gefahr_effekte(card, getattr(card, 'ungenutzt_danger_mods', None),
                           'pushoff')

    # ── extra-Mechaniken (alle nur bei Nutzung) ──────────────────────────────
    ex = getattr(card, 'extra', None)
    # 'erleuchtung' steht bewusst NICHT hier: „alle Karten sichtbar" ist kein
    # Ereignis bei Nutzung oder Push-off, sondern eine Eigenschaft, solange die
    # Karte im Feld liegt – also ein Flag-Chip (FLAG_DISPLAY 'alle_sichtbar').
    # 'erleuchtung_discard' bleibt: das Ablegen ist eine echte Aktion.
    _EXTRA = {
        'erleuchtung_discard': 'card_fx_erleuchtung_discard',
        'swap_io':             'card_fx_swap_io',
        'flip_buy_once':       'card_fx_flip_buy',
        'startet_abreise':     'card_fx_startet_abreise',
        'lange_hand_schwur':   'card_fx_lange_hand',
    }
    if ex in _EXTRA:
        # lange_hand_schwur ist bewusst neutral: Rabatt und Todesurteil in
        # einem Satz – weder grün noch rot wäre ehrlich.
        _gut = None if ex == 'lange_hand_schwur' else (ex != 'startet_abreise')
        eff.append(Effekt(ex, _EXTRA[ex], 'use', gut=_gut))
    elif ex and ex.startswith('wissen_floor_'):
        # wissen_floor_N: hebt das Wissen auf mindestens N. Die Zahl steht im
        # Namen (wie bei boost_usesN), damit sie nur an einer Stelle lebt –
        # in den Kartendaten – und nicht zusätzlich in gamestate und lang.
        eff.append(Effekt('wissen_floor', 'card_fx_wissen_floor', 'use',
                          {'n': wissen_floor_wert(ex)}, gut=True))
    elif ex and ex.startswith('boost_uses'):
        try:    n = int(ex[len('boost_uses'):])
        except ValueError: n = 1
        if not config.TESTVERSION and ex == 'boost_uses2':
            n = 5
        eff.append(Effekt('boost', 'card_fx_boost_use' if n == 1 else 'card_fx_boost_uses',
                          'use', {'n': n}, gut=True))

    # ── Folgekarten (bei Nutzung) ────────────────────────────────────────────
    # JEDE Folgekarte wird ein eigener Effekt mit eigener Zeile und eigener
    # Verbindungslinie – eine Sammelzahl („Folgekarten: 2") sagt dem Spieler
    # nichts. Eine Wahl-Gruppe bleibt EINE Zeile, in der alle Alternativen
    # ausgeschrieben stehen; so bleibt sie später als Ganzes hoverbar.
    # wird_zu ist KEIN Effekt, sondern der Ausgang „ersetzt".
    eff += _folge_effekte(getattr(card, 'folgekarten', None), 'use', 'folge')
    # Dasselbe für Effekte, die erst beim Herausschieben feuern. Passive Karten
    # haben gar keinen anderen Auslöser.
    eff += _folge_effekte(getattr(card, 'ungenutzt_folgekarten', None),
                          'pushoff', 'ufolge')

    # ── Erblindung (Dämmerung): was der Push-off wirklich anrichtet ──────────
    # Die frühere Zeile „Nacht: Plätze fordern bis N Wissen" ist entfallen – die
    # neue Schwellenleiter steht nach dem Herausschieben ohnehin an jedem Slot,
    # die Zeile war eine Zahl ohne Handlung. Geblieben sind die beiden Dinge,
    # die man sonst nirgends sieht: die Seher verschwinden aus dem Spiel und
    # nachgezogene Erleuchtungen kommen gar nicht erst durch.
    if getattr(card, 'vertreibt_erleuchtung', False):
        eff.append(Effekt('entfernt_seher', 'card_fx_entfernt_seher',
                          'pushoff', gut=False))
        eff.append(Effekt('vertreibt_erleuchtung', 'card_fx_vertreibt_erl',
                          'pushoff', gut=False))

    # ── Blutmond-Schützer: was sein Vergehen auslöst ─────────────────────────
    # Herkunft 'zerstörung': weder Nutzung (die Karte ist passiv) noch Push-off
    # (der stuft sie nur hoch) – die Zeile feuert, wenn die Leben aufgebraucht
    # sind. Deshalb bewusst OHNE Verbindungslinie zu einem Viertelkreis.
    if getattr(card, 'mond_schützer', False):
        eff.append(Effekt('blutmond_weiter', 'card_fx_blutmond_weiter',
                          'zerstörung', gut=True))

    # ── Endzustände ──────────────────────────────────────────────────────────
    if getattr(card, 'tödlich', False):
        eff.append(Effekt('niederlage', 'card_fx_niederlage', 'pushoff', gut=False))
    if getattr(card, 'schwarze_wunden', 0):
        # Passive Karten können nur herausgeschoben werden – sonst wäre die
        # Herkunft 'use'. Der Unerbittliche Rächer ist der einzige Fall.
        eff.append(Effekt('schwarze_wunden',
                          'card_fx_schwarze_wunde' if card.schwarze_wunden == 1
                          else 'card_fx_schwarze_wunden',
                          'use' if not passiv else 'pushoff',
                          {'n': card.schwarze_wunden}, gut=False))
    if getattr(card, 'verschwinde', False):
        # _arrive_normal_landing prüft verschwinde OHNE was_used – der Sieg
        # greift also über beide Wege, nicht nur beim Rausschieben.
        eff.append(Effekt('sieg', 'card_fx_sieg', 'beide', gut=True))
    if getattr(card, 'ritual', False) and not getattr(card, 'ritual_auftakt', False):
        eff.append(Effekt('ritualabbruch', 'card_fx_ritualabbruch', 'pushoff',
                          gut=False))
    if getattr(card, 'schließer', False):
        # Beide Zeilen stehen auf JEDEM Schließer – auch auf den Eremit-
        # Schließern, die sonst nur ihre eigene Zyklus-Mechanik zeigten. Rein
        # deskriptiv: ausgeführt wird das weiterhin zentral im Reshuffle
        # (_begin_schließer_reshuffle → _apply_wissens_verschleiss,
        # reshuffle_with_consumption → Ferne Zukunft). Ohne die Zeilen war der
        # halbe Wissensbestand die einzige unangekündigte Dauerabgabe im Spiel.
        eff.append(Effekt('mischen', 'card_fx_mischen', 'pushoff'))
        eff.append(Effekt('wissen_halbiert', 'card_fx_wissen_halbiert',
                          'pushoff', gut=False))
    if getattr(card, 'unsägliches_verlangen', False):
        # Raserei ungenutzt → eine Wunde (s. gamestate._arrive_pushed_danger)
        eff.append(Effekt('raserei_wunde', 'card_fx_gefahr_delta', 'pushoff',
                          {'res': 'verletzung', 'delta': 1}, gut=False))
    if getattr(card, 'buergerkrieg_ende', False):
        # 5× aus dem Bürgerkriegspool eingemischt, ungenutzt geschoben (s.
        # gamestate._arrive_normal_landing). Verdacht→Lv.0
        # (ungenutzt_danger_mods) und Beschlagnahmung-Entfernung
        # (ungenutzt_folgekarten) zeigen sich schon generisch als eigene
        # Effektzeilen (_gefahr_effekte/_folge_effekte oben) – hier nur der
        # Rest, für den es keinen Verb gibt.
        # 'keys' listet den Pool AUS DER DATENQUELLE: der Spieler soll nicht
        # raten müssen, was ihn erwartet, und der Text kann nicht von
        # BUERGERKRIEG_POOL abdriften. Der Renderer löst die Schlüssel über
        # _effekt_params zu übersetzten Kartennamen auf ({namen}).
        # Die Zahl ist DYNAMISCH: sie steht so in der Zeile, wie sie beim
        # nächsten Push-off gilt (card.buergerkrieg_n, wächst je Push-off).
        # Bewusst ohne Zusatz „steigt jedes Mal" – die Zeile nennt die Zahl,
        # mehr nicht; wer zweimal hinschaut, sieht sie selbst wachsen.
        eff.append(Effekt('buergerkrieg_ende', 'card_fx_buergerkrieg_ende',
                          'pushoff', {'n': getattr(card, 'buergerkrieg_n',
                                                   BUERGERKRIEG_START),
                                      'keys': list(BUERGERKRIEG_POOL)}))
    if getattr(card, 'dieb_verlust', False):
        # Dieb ungenutzt geschoben: −3 Geld/Vorrat/Reliquie direkt vom
        # Bestand (kein Gefahr-Verb, da keine Gefahrstufe betroffen ist).
        eff.append(Effekt('dieb_verlust', 'card_fx_dieb_verlust', 'pushoff', gut=False))
    if getattr(card, 'schwarzassasin_wunde', False):
        # Schwarzassasin ungenutzt geschoben: 1 Schwarze Wunde. Bewusst NICHT
        # über card.schwarze_wunden (dessen derive_effekte-Herkunft 'use' für
        # nicht-passive Karten annimmt – hier soll es aber nur bei UNGENUTZTEM
        # Pushoff feuern, nicht beim Bezahlen).
        eff.append(Effekt('schwarzassasin_wunde', 'card_fx_schwarzassasin_wunde',
                          'pushoff', gut=False))
    if getattr(card, 'blender_reset', False):
        eff.append(Effekt('blender_reset', 'card_fx_blender_reset',
                          'pushoff', gut=False))
    if getattr(card, 'objekt_der_durchsuchungen', False):
        # „Wir kopieren und verbreiten" ist vergänglich: ungenutzt geschoben
        # wird sie zerstört und nimmt dabei eine Beschlagnahmung mit
        # (gamestate._arrive_destroyed_effects). Genau ein Auslöser, also
        # Herkunft 'pushoff' – früher stand das als Flag-Chip oben auf der
        # Karte und behauptete damit einen zweiten, dauerhaften Zustand.
        eff.append(Effekt('objekt_der_durchsuchungen',
                          'card_fx_objekt_durchsuchungen', 'pushoff', gut=True))

    # ── Gefahr-Sonderfälle ───────────────────────────────────────────────────
    if getattr(card, 'schwindend', False):
        # nur wenn die Gefahr GENUTZT (abgewendet) wurde
        eff.append(Effekt('schwindend', 'card_fx_genutzt_gefahr', 'use',
                          bedingt=True, gut=True))
    if getattr(card, 'statisch', False):
        lv = getattr(card, 'danger_level', 1)
        key = ('card_fx_ungenutzt_verdacht_lv'
               if getattr(card, 'danger_for', None) == 'querulant'
               else 'card_fx_ungenutzt_verdacht')
        eff.append(Effekt('statisch_verdacht', key, 'pushoff', {'lv': lv}, gut=False))
    if (getattr(card, 'danger_for', None) == 'reliquie'
            and not getattr(card, 'is_raecher', False)):
        # Die Rächer entstehen beim ABWENDEN der Reliquiengefahr (Nutzung, s.
        # gamestate._apply_slot_card), nicht beim Herausschieben – ungenutzt
        # stuft sie sich wie jede andere Gefahr hoch und ist auf Lv.5 tödlich.
        # Als card_fx_folge-Zeile gebaut, damit „Rächer der Götter" wie jede
        # andere genannte Karte hoverbar ist (Projektionskette). Pfeil ↑: sie
        # kommen oben auf den NACHZIEHSTAPEL, nicht auf die Ablage.
        _lv = getattr(card, 'danger_level', 1)
        eff.append(Effekt('raecher_spawn', 'card_fx_folge', 'use',
                          {'keys': ['raecher_der_goetter'], 'n': max(1, _lv),
                           'pfeil': '↑', 'oder': False}, gut=False))

    # ── Ressourcenkarten: Ertrag beim Erreichen der Ablage ───────────────────
    # Greift über beide Wege gleichermaßen – daher 'beide'.
    if getattr(card, 'effekt_bei_ablage', False) and card.resource:
        eff.append(Effekt('ressourcenertrag', 'card_fx_ressourcenertrag', 'beide',
                          {'res': card.resource, 'n': getattr(card, 'amount', 1)},
                          gut=True))

    # ── gierig: Kosten wachsen nach jeder Nutzung ────────────────────────────
    if getattr(card, 'gierig', False):
        eff.append(Effekt('gierig', 'card_fx_gierig_wachstum', 'use', gut=False))
    return eff


def card_ausgaenge(card):
    """(ausgang_use, ausgang_pushoff) für eine Karte.

    EINZIGE Quelle für die beiden Ecksymbole. Muss exakt das reproduzieren,
    was gamestate beim Commit (_apply_slot_card / Ablage-Zweig) und beim
    Herausschieben (_push_off + _arrive_*) tatsächlich tut – der Gegentest in
    _dev prüft das über den gesamten Kartenbestand.

    Nicht abgebildet ist bewusst der Startschutz (die ersten Runden gehen ALLE
    ungenutzten Optionen zur Ablage statt ins Archiv). Das ist Spielzustand,
    kein Karteneigenschaft; die Archivkarte erklärt dem Spieler zu Spielbeginn,
    dass das Archiv vorerst leer bleibt.
    """
    disp = getattr(card, 'disposition', DISP_KEEP)

    # ── Nutzung ──────────────────────────────────────────────────────────────
    if getattr(card, 'passiv', False):
        use = AUSGANG_NIE                      # passive Karten sind nie nutzbar
    elif any(isinstance(e, tuple) and e and e[0] in ('wird_zu', 'wahl_wird_zu')
             for e in (getattr(card, 'folgekarten', None) or [])):
        # wird_zu = feste Ersetzung, wahl_wird_zu = der Spieler wählt, wodurch
        # ersetzt wird. Beide Male verlässt die Karte ihren Slot NICHT.
        use = AUSGANG_ERSETZT
    elif disp in (DISP_EINMALIG, DISP_ABNUTZUNG):
        # Bei uses>1 gilt das erst für die LETZTE Nutzung – die Uses-Anzeige
        # kommuniziert das Zwischenspiel, das Symbol den Endzustand.
        use = AUSGANG_ZERSTOERT
    else:
        use = AUSGANG_ABLAGE

    # ── ungenutzt herausgeschoben ────────────────────────────────────────────
    # Ein wird_zu in ungenutzt_folgekarten schlägt ALLES andere: die Karte wird
    # beim Herausschieben ersetzt, statt zerstört zu werden oder auf einem
    # Stapel zu landen. Muss deshalb vor dem einmalig-Zweig stehen.
    if any(isinstance(e, tuple) and e and e[0] == 'wird_zu'
           for e in (getattr(card, 'ungenutzt_folgekarten', None) or [])):
        push = AUSGANG_ERSETZT
    elif disp in (DISP_EINMALIG, DISP_VERGAENGLICH):
        push = AUSGANG_ZERSTOERT
    elif getattr(card, 'ritual', False) and not getattr(card, 'ritual_auftakt', False):
        # Ritualabbruch: die Karte wird vernichtet (und reißt ihre Gruppe mit –
        # das ist ein EFFEKT, kein Ausgang, s. Effekt 'ritualabbruch').
        push = AUSGANG_ZERSTOERT
    elif (card.card_type == CT_DANGER
          and getattr(card, 'kaskaden_gefahr', False)
          and not getattr(card, 'statisch', False)
          and not getattr(card, 'tödlich', False)):
        # 'statisch' ist hier die Ausnahme: die Asyl-Gefahren stufen sich beim
        # Herausschieben NICHT selbst hoch (gamestate._arrive_pushed_danger),
        # sie landen auf der Ablage und schicken nur Verdacht hinterher. Ohne
        # diese Zeile behauptete ihr Ecksymbol eine Ersetzung, die nie kommt.
        # Eine geschobene Kaskadengefahr landet NICHT auf der Ablage – sie wird
        # per _replace_danger_inplace durch ihre nächsthöhere Stufe ERSETZT.
        # Genau der Ersetzt-Ausgang; die „neue Karte in der Mitte" ist die
        # Folgestufe. Auf Maximalstufe ist sie tödlich und geht wirklich zur
        # Ablage (plus Niederlage-Effekt) – daher die tödlich-Ausnahme.
        push = AUSGANG_ERSETZT
    elif getattr(card, 'bleibt_im_umlauf', False) or getattr(card, 'ritual', False):
        # ritual zirkuliert wie umlauf (gamestate: eff_umlauf) – auch die
        # Auftaktkarte, die ohne Strafe still auf der Ablage landet.
        push = AUSGANG_ABLAGE
    elif card.card_type in (CT_OPTION, CT_GOD, CT_CHOICE):
        push = AUSGANG_ARCHIV
    else:
        push = AUSGANG_ABLAGE                  # sonstige Gefahren, Ressourcen
    return use, push


class Card:
    def __init__(self, card_type, name, inputs=None, outputs=None, extra=None,
                 resource=None, god=None, level=1, relic_id=None, danger_for=None,
                 uses=1, flags=None, folgekarten=None, infinite=False,
                 danger_mods=None, display_tags=None):
        self.card_type   = card_type
        self.name        = name
        # Voraussetzungen (recyc='req') werden hier ein für alle Mal aus den
        # Edukten herausgelöst: sie sind KEIN Preis, sondern eine Schwelle, die
        # vor der Zahlung geprüft wird (Anzeige: auf der Mittellinie). Weil sie
        # gar nicht erst in self.inputs landen, kann sie kein Zahlungs-, Recyc-,
        # Rabatt-, Dual- oder Flip-Pfad versehentlich als Kosten behandeln.
        _all_in           = _round_amounts(inputs or [])
        self.inputs       = [e for e in _all_in if e[2] != 'req']
        self.requirements = [e for e in _all_in if e[2] == 'req']
        self.outputs     = _round_amounts(outputs or [])
        self.extra       = extra
        self.resource    = resource
        self.infinite    = infinite
        self.god         = god
        self.relic_id    = relic_id
        self.danger_for  = danger_for
        self.uses          = uses
        self.original_uses = uses
        self.flags       = flags or set()
        # folgekarten: Liste von Einträgen, die nach Nutzung der Karte ins Deck
        #   kommen. Jeder Eintrag ist entweder
        #     (card_key, ziel)                – genau eine Folgekarte
        #     ('wahl', [card_key, ...], ziel) – Auswahl-Overlay, Spieler wählt 1
        #   ziel ∈ {'ablage', 'nachzieh'}. Mehrere Einträge = mehrere Folgekarten.
        self.folgekarten = folgekarten or []
        # danger_mods : list von (res, delta) – ändert beim Anwenden direkt
        #   danger_levels[res] um delta (res='max' → höchste aktive Gefahr).
        #   Edge: delta<0 (reduzieren) = +8/Level ; delta>0 (erhöhen) = -8/Level.
        self.danger_mods = danger_mods or []
        # ungenutzt_danger_mods: wie danger_mods, aber nur wenn die Karte
        #   UNGENUTZT die Ablage erreicht (Option mit bleibt_im_umlauf).
        self.ungenutzt_danger_mods = []
        # ungenutzt_folgekarten: dasselbe für folgekarten – Effekte, die erst
        #   beim Herausschieben feuern. Passive Karten (Dämmerung) haben gar
        #   keinen anderen Auslöser: sie lassen sich nie nutzen.
        self.ungenutzt_folgekarten = []
        # slot_schwellen: setzt beim Herausschieben die Wissensschwellen ALLER
        #   Slots dauerhaft neu (Erblindung). Steht in den Kartendaten, damit
        #   die Leiter nicht als Magiezahl in gamestate liegt.
        self.slot_schwellen = None
        # display_tags: {label: tooltip} – rein visuelle Tags ohne Gameplay-Effekt.
        # Werden auf der Karte als anklickbare Chips gezeigt; Hover zeigt tooltip.
        self.display_tags = display_tags or {}

        # ── Flag-Attribute ───────────────────────────────────────────────────
        # Einfache Flags (reine Set-Mitgliedschaft) → gleichnamiges bool-Attribut.
        # Bedeutung/Anzeige jedes Flags: FLAG_DISPLAY (Tag-Chip + Tooltip).
        # Spielwirkung: gamestate.py. Vollständige Liste: SIMPLE_FLAG_ATTRS.
        for _f in SIMPLE_FLAG_ATTRS:
            setattr(self, _f, _f in self.flags)
        # ── zuege: wie viele ZÜGE diese Karte kostet ──────────────────────────
        # Eine einzige Zahl beschreibt beides, was früher zwei Flags waren:
        #   'ganzer_zug'  → zuege = 1  (verbraucht den laufenden Zug, nicht
        #                               kombinierbar – das ist die Wirkung)
        #   'zuege_M'     → zuege = M  (der laufende Zug PLUS M−1 automatische
        #                               Zugbestätigungen danach)
        # Anzeige ist entsprechend „1 Zug" / „M Züge" – ein Chip statt zweier.
        # ganzer_zug bleibt als internes Attribut die Verhaltensquelle (Auswahl-
        # sperre in gamestate/renderer), zuege ist die Zahl darüber.
        # Parametrisch, deshalb kein Eintrag in SIMPLE_FLAG_ATTRS.
        # zuege_ungenutzt_N: Züge, die fällig werden, wenn die Karte UNGENUTZT
        # herausgeschoben wird (Schwächeanfall: liegenlassen ist billiger als
        # entfernen, kommt dafür jeden Umlauf wieder). Muss VOR der zuege_-
        # Schleife geparst werden, weil das Präfix sonst kollidiert.
        # Grob gebaut – die Zwei-Zahlen-Logik wird noch überarbeitet.
        self.derive_zuege()
        # ── Ausgänge + Effekte ────────────────────────────────────────────────
        # Beide werden am Ende von __init__ abgeleitet (nach allen Flags und
        # Attributen) und von Fabriken, die danach noch Attribute setzen
        # (make_wunde_card, make_danger_card …), per refresh_ausgaenge()
        # aufgefrischt. Der Renderer liest ausschließlich diese drei Felder.
        self.ausgang_use     = None
        self.ausgang_pushoff = None
        self.effekte         = []

        # disposition: kanonisches „Was passiert beim Erreichen der Ablage?".
        # Aus den (Alt-)Flag-Tokens abgeleitet; make_resource_card überschreibt.
        self.disposition = disposition_from_flags(self.flags)

        # ── Sonder-Initialisierungen (kein reines 'flag in flags') ────────────
        # effekt_bei_ablage → Ressourcen-Effekt beim Erreichen der Ablage; bei
        #   ∞-Karten automatisch, normale Ressourcenkarten setzen es in
        #   make_resource_card.
        self.effekt_bei_ablage = self.infinite
        # gierig: Kostenmultiplikator (×faktor), steigt um gierig_step pro Nutzung.
        self.gierig_faktor      = 1
        self.gierig_base_inputs = list(self.inputs)
        self.gierig_step        = 1
        # „Der Bürgerkrieg dauert an": wie viele Übeltäter der nächste Push-off
        # einmischt. Startwert BUERGERKRIEG_START, danach je Push-off +1 (s.
        # gamestate._arrive_normal_landing). Die Zahl steht live in der
        # Effektzeile – der Krieg wird schlimmer, solange man ihn laufen lässt.
        self.buergerkrieg_n     = BUERGERKRIEG_START
        # ritual_gruppe → Gruppen-Schlüssel einer Ritual-Kette (z.B. 'trabant');
        #   unbenutzt auf Ablage → ganze Gruppe wird entfernt.
        self.ritual_gruppe = None
        # (Schwarzer Spiegel: Kratzer/Riss werden als String-Flags direkt auf
        #  spiegel.flags gesetzt, z.B. 'spiegel_kratzer_geld', 'spiegel_riss_geld'.)
        # amount → Einheiten pro Durchgang bei gestapelten Ressourcenkarten.
        self.amount            = 1
        # operation_stufe → Stufe in der Operationskette (über Fabrik gesetzt).
        self.operation_stufe   = None
        # joshua_faehig → True bei Nicht-Ritual-Operationen (Joshua +3 Kontakt).
        self.joshua_faehig     = False

        # scalable (nur TESTVERSION): CT_OPTION ohne Ausschluss-Flags/extra.
        # original_uses = n (Level), uses = k (Runden-Rest). Siehe _SCALABLE_EXCLUDE.
        self.scalable = (
            config.TESTVERSION
            and self.card_type == CT_OPTION
            and self.extra is None
            and not (self.flags & _SCALABLE_EXCLUDE)
        )
        # Gottesoptionen-spezifisch
        self.divine_option   = False
        self.level           = level
        # Gefahren-spezifisch
        self.danger_level    = 1
        # kaskaden_gefahr → True NUR für echte Levelgefahren aus make_danger_card
        #   (Ressourcen-/Verdacht-/Schwäche-/Verletzung-/Mond-/statische Gefahr).
        #   Skriptgesteuerte Sondergefahren (Raserei, Aufstand, Militärantwort,
        #   Beschlagnahmung, Dämmerung …) sind KEINE Kaskadengefahren, auch wenn
        #   sie per Default danger_for='verdacht' tragen. Steuert _is_typed_danger
        #   und damit danger_count + alle Kaskaden-Operationen.
        self.kaskaden_gefahr = False
        self.verdacht_razzia = False
        self.is_raecher      = False
        # ── Fixplatz: die Karte ist an EINEN Slot genagelt ────────────────────
        # fixplatz_slot → 1-basierte Slotnummer (1 = neben dem Nachziehstapel,
        #   SLOT_COUNT = vor der Ablage) oder None. Zwei Karten tragen ihn:
        #   die Wunden (make_wunde_card) und der Unerbittliche Rächer.
        #   Wirkung in gamestate: hereinkommende Karten überspringen den Slot,
        #   das Mischen räumt ihn nicht ab, und keine andere Fixplatzkarte darf
        #   ihn verdrängen (deshalb kickt eine Wunde nie den Unerbittlichen).
        # unerbittlich → nur der Unerbittliche Rächer: wandernder Fixplatz.
        # schwarze_wunden → so viele Schwarze Wunden schlägt diese Karte, wenn
        #   sie UNGENUTZT die Ablage erreicht. Der Unerbittliche ist deshalb
        #   selbst nicht tödlich: er verwundet nur unheilbar. (Und pocht so
        #   auch nicht die ganze Partie über rot.)
        # schwarze_wunde → diese Karte IST eine Schwarze Wunde: passiv, nie
        #   heilbar, ihr Poolplatz ist dauerhaft verbraucht.
        # alles_ist_verloren → Endzustand: Fixplatz verloren, Enter gesperrt.
        self.fixplatz_slot      = None
        self.unerbittlich       = False
        self.schwarze_wunden    = 0
        self.schwarze_wunde     = False
        self.alles_ist_verloren = False
        # confiscates → NUR für die Beschlagnahmung-Gefahr: wird die Karte
        #   ungenutzt auf die Ablage geschoben, verschwinden so viele
        #   ∞-Ressourcenkarten des größten ∞-Bestands aus dem Spiel. 0 = aus.
        self.confiscates     = 0
        # gegenkarte_key → Name der Gegenkarte in BASE_OPTION_DATA (nur einfache Optionen)
        self.gegenkarte_key  = None
        # insert_key → INSERT_CARD_DATA-Schlüssel (nur bei via make_insert_card erstellten Karten)
        self.insert_key      = None

        self.refresh_ausgaenge()

    def derive_zuege(self):
        """Leitet zuege / zuege_ungenutzt / push_extra aus den Flags ab.

        Eigene Methode, weil die In-Place-Verwandlung (_transform_card_inplace)
        die Flags austauscht, ohne durch __init__ zu laufen: ohne diesen Aufruf
        behielte eine verwandelte Karte die Zugzahl ihrer alten Identität.
        """
        self.zuege_ungenutzt = 0
        _UNG = 'zuege_ungenutzt_'
        for _f in self.flags:
            if isinstance(_f, str) and _f.startswith(_UNG):
                try:
                    self.zuege_ungenutzt = max(self.zuege_ungenutzt, int(_f[len(_UNG):]))
                except ValueError:
                    pass
        self.zuege = 1 if self.ganzer_zug else 0
        for _f in self.flags:
            if isinstance(_f, str) and _f.startswith('zuege_') and not _f.startswith(_UNG):
                try:
                    self.zuege = max(self.zuege, int(_f[len('zuege_'):]))
                except ValueError:
                    pass
        if self.zuege >= 1:
            self.ganzer_zug = True          # jede Zug-Karte blockiert Kombis
        # push_extra: die AUTOMATISCHEN Zusatzbestätigungen (zuege ohne den
        # eigenen Zug). gamestate liest nur dies.
        self.push_extra = max(0, self.zuege - 1)

    def refresh_ausgaenge(self):
        """Leitet Ausgänge und Effekte neu ab. Muss aufgerufen werden, nachdem
        eine Fabrik oder eine Mutation Attribute geändert hat, die sie
        beeinflussen (danger_level, is_raecher, ritual_auftakt,
        _transform_card_inplace …). Im Konstruktor läuft sie automatisch."""
        self.ausgang_use, self.ausgang_pushoff = card_ausgaenge(self)
        self.effekte = derive_effekte(self)
        # Der Ersetzt-Ausgang verlangt, dass die neue Karte benannt wird –
        # sonst sagt das „—" nicht, wodurch ersetzt wird.
        self.ersatz_use     = _ersatz_name(self, self.ausgang_use)
        self.ersatz_pushoff = _ersatz_name(self, self.ausgang_pushoff)

    def __repr__(self):
        return f"<{self.card_type}:{self.name}>"


# ── Fabrikfunktionen ──────────────────────────────────────────────────────────

def make_option_card(data):
    """Erstellt eine Optionskarte aus einem Tupel.

    Tupel: (name, inputs, outputs, extra, uses, flags, folgekarten,
            danger_mods, display_tags) – ab Element 4 (extra) optional.
    """
    from carddata import GEGENKARTE_PAIRS
    name    = data[0]
    inputs  = data[1]
    outputs = data[2]
    if config.TESTVERSION:
        from carddata_test import OPTION_OVERRIDES
        if name in OPTION_OVERRIDES:
            inputs, outputs = OPTION_OVERRIDES[name]
    extra        = data[3] if len(data) > 3 else None
    uses         = data[4] if len(data) > 4 else 1
    flags        = data[5] if len(data) > 5 else set()
    folgekarten  = data[6] if len(data) > 6 else []
    danger_mods  = data[7] if len(data) > 7 else []
    display_tags = data[8] if len(data) > 8 else {}
    operation_stufe = data[9] if len(data) > 9 else None
    card = Card(CT_OPTION, name, inputs, outputs, extra,
                uses=uses, flags=flags, folgekarten=folgekarten,
                danger_mods=danger_mods, display_tags=display_tags)
    card.gegenkarte_key = GEGENKARTE_PAIRS.get(name)
    if operation_stufe is not None:
        card.operation_stufe = operation_stufe
    card.joshua_faehig = name in JOSHUA_OPERATIONEN
    return card


def make_choice_card(name_a, name_b, card_a=None, card_b=None):
    """ct_choice: bündelt das Optionspaar (name_a oben, name_b unten).
    Klick auf eine Hälfte ersetzt die Choice-Karte inplace durch die jeweilige
    Option (scalable, frisch). choice_top/bottom tragen Name + Edukt-Ressourcen
    (für die Ressourcenkreise; bei Verdacht-Paaren hat eine Hälfte 0, die andere 2).

    card_a/card_b: fertige Karten statt eines Namens aus BASE_OPTION_DATA.
    Nur so kann das Tutorial eigene Paare bauen – seine Optionen stehen
    absichtlich in keiner Kartendatei (s. gamestate._init_tutorial_deck)."""
    from carddata import BASE_OPTION_DATA
    by_name = {d[0]: d for d in BASE_OPTION_DATA}

    def _edukt(nm, fertig):
        if fertig is not None:
            return list(fertig.inputs)
        d = by_name.get(nm)
        ins = d[1] if d else []
        if config.TESTVERSION:
            from carddata_test import OPTION_OVERRIDES
            if nm in OPTION_OVERRIDES:
                ins = OPTION_OVERRIDES[nm][0]
        return ins

    card = Card(CT_CHOICE, f"{name_a} / {name_b}", inputs=[], outputs=[])
    card.choice_top    = {'name': name_a, 'edukt': _edukt(name_a, card_a),
                          'card': card_a}
    card.choice_bottom = {'name': name_b, 'edukt': _edukt(name_b, card_b),
                          'card': card_b}
    return card


def resolve_choice_option(name, info=None):
    """Erzeugt die Optionskarte (scalable) für eine in der Choice gewählte Hälfte.

    info: die choice_top/choice_bottom-Hälfte. Trägt sie eine fertige Karte
    (Tutorial-Paare), gilt die – sonst wird der Name in BASE_OPTION_DATA
    nachgeschlagen."""
    if info is not None and info.get('card') is not None:
        return info['card']
    from carddata import BASE_OPTION_DATA
    for d in BASE_OPTION_DATA:
        if d[0] == name:
            return make_option_card(d)
    return None


def make_tutorial_option(name):
    """Übungskarte des Tutorials aus TUTORIAL_OPTION_DATA (s. carddata)."""
    from carddata import TUTORIAL_OPTION_DATA
    ins, outs = TUTORIAL_OPTION_DATA[name]
    return Card(CT_OPTION, name, list(ins), list(outs), uses=1)


def make_tutorial_choice(index):
    """Wahlkarte aus dem index-ten Paar von TUTORIAL_CHOICE_PAIRS. Die beiden
    Hälften werden fertig mitgegeben – ihre Namen stehen in keiner der Datei-
    tabellen, die resolve_choice_option sonst durchsucht."""
    from carddata import TUTORIAL_CHOICE_PAIRS
    a, b = TUTORIAL_CHOICE_PAIRS[index]
    return make_choice_card(a, b, make_tutorial_option(a), make_tutorial_option(b))


def make_preview_card(key):
    """Karte für die Hover-Projektion (Renderer-Kette). Löst BEIDE Schlüssel-
    arten auf: erst den Insert-Key (INSERT_CARD_DATA), dann den Kartennamen
    einer einfachen Option (BASE_OPTION_DATA).

    Nötig, seit auch Nicht-Insert-Karten projiziert werden: die Gegenkarte des
    Vorratswechsel-Pfeils und die beiden Hälften einer Wahlkarte sind über
    ihren NAMEN referenziert, nicht über einen Insert-Key. Gibt None zurück,
    wenn der Schlüssel zu nichts passt – die Kette endet dann dort."""
    try:
        return make_insert_card(key)
    except Exception:
        pass
    try:
        return resolve_choice_option(key)
    except Exception:
        return None


def make_divine_option_card(res, level):
    """Erstellt eine kaskadierende Gottesoptionskarte für die Ressource und das Level."""
    names, base_inputs, base_extras = GOD_OPTION_BASES[res]
    if config.TESTVERSION:
        from carddata_test import GOD_OVERRIDES
        if res in GOD_OVERRIDES:
            base_inputs, base_extras = GOD_OVERRIDES[res]
    name = names[min(level, 5) - 1]
    inputs  = [(r, n * level, False) for r, n in base_inputs]
    # Stufe 5 ist das Ultimative – der Gott wird beschworen: 6 Reliquien.
    reliquie_out = 6 if level >= 5 else level - 1
    outputs = [('reliquie', reliquie_out, False)] + [(r, n * level, False) for r, n in base_extras]
    if level >= 5:
        flags = {'einmalig'}
    elif level >= 2:
        flags = {'bleibt_im_umlauf'}
    else:
        flags = set()
    card = Card(CT_GOD, name, inputs, outputs, god=res, level=level, flags=flags)
    card.divine_option = True
    return card


def make_danger_card(res, level=1):
    """Erstellt eine Gefahrenkarte mit dem angegebenen Level (skalierte Kosten)."""
    names, base_cost = DANGER_BASES[res]
    if res in STATISCHE_GEFAHREN:
        # Statische Asyl-Gefahr: Edukt (Avert-Kosten) skaliert mit Level;
        # Produkt = 1×Level ∞-Ressource + 1 Kultist (flach, NICHT × Level).
        # Nie tödlich. Name: "Hungerleider" (L1) / "2 Hungerleider" (L2+).
        singular, plural = ASYL_DANGER_NAMES[res]
        asyl_name = singular if level == 1 else f"{level} {plural}"
        inputs  = [(r, n * level, False) for r, n in base_cost]
        inf_res = ASYL_DANGER_INF[res]
        outputs = [(inf_res, level, 'inf'), ('kultist', 1, False)]
        card = Card(CT_DANGER, asyl_name, inputs, outputs,
                    danger_for=res, flags={'statisch', 'schwindend'},
                    display_tags=_TAG_ASYL)
        card.danger_level    = level
        card.kaskaden_gefahr = True
        # MUSS sein: die Push-off-Zeile heißt „+N Verdacht" mit N = Stufe, und
        # die Stufe steht erst hier fest. Ohne dieses Neuableiten trug jede
        # Asyl-Gefahr die im Konstruktor angenommene Stufe 1 – ein Zehnerpack
        # Hungerleider drohte sichtbar mit +1 Verdacht statt mit +10.
        card.refresh_ausgaenge()
        return card
    if res == 'mond':
        # Mond-Gefahr: PASSIV auf JEDER Stufe und ohne Edukt – sie lässt sich
        # nicht mehr abwenden, sie zieht nur ihre Bahn. (Früher war sie eine
        # aktive Karte, die man mit 1–3 Reliquien abkaufte und die dabei
        # 'Der Blutmond hält an' mitnahm – eine Handlung, die kaum jemand
        # durchschaute: man bezahlte dafür, den eigenen Blutmond zu beenden.)
        #
        # Ab Lv.4 ist sie stattdessen ein SCHÜTZER mit `level` Leben. Sind die
        # aufgebraucht, wird die Karte zerstört – und mit ihr endet der
        # Blutmond ('Der Blutmond zieht weiter', s.
        # gamestate._on_mond_schützer_zerstört). Das ist der EINZIGE Weg, ihn
        # loszuwerden; wer den Schutz nicht rechtzeitig verbraucht, sieht die
        # Karte auf Lv.5 hochlaufen, und die ist tödlich.
        #
        # immer_sichtbar ist Pflicht, nicht Kosmetik: ein verdeckter Schützer
        # wird von _find_schützt_vor_tod_sprite nicht gefunden und schützte
        # still vor gar nichts.
        name  = names[min(level, 6) - 1]
        flags = {'passiv', 'immer_sichtbar'}
        uses  = 1
        if level >= MAX_DANGER_LEVEL:
            flags.add('tödlich')
        if level >= 4:
            flags.add('schützt')
            uses = level                 # X Leben = Stufe der Gefahr
        card = Card(CT_DANGER, name, [], [],
                    danger_for='mond', flags=flags, uses=uses)
        card.danger_level    = level
        card.kaskaden_gefahr = True
        card.mond_danger     = True
        # Trägt die Zerstörungs-Effektzeile UND ist in gamestate die Bedingung
        # dafür, dass dieser Schützer sich NICHT verankern darf (er soll seiner
        # eigenen Eskalation nicht ausweichen).
        card.mond_schützer   = (level >= 4)
        card.refresh_ausgaenge()
        return card
    name = names[min(level, 6) - 1]
    if res in ('reliquie', 'verdacht'):
        inputs = []
    else:
        inputs = [(r, n * level, False) for r, n in base_cost]
    flags = set()
    if level >= MAX_DANGER_LEVEL:
        flags.add('tödlich')
    # Polizei (verdacht) ist wie alle anderen Gefahren erst auf Lv.5 tödlich –
    # unabhängig von der Schwierigkeit (Stufe 1–4 immer harmlos).
    card = Card(CT_DANGER, name, inputs, [], danger_for=res, flags=flags)
    card.danger_level    = level
    card.kaskaden_gefahr = True
    if res == 'verdacht':
        card.verdacht_razzia = True
    card.refresh_ausgaenge()
    return card


def make_wunde_card(slot, schwarz=False):
    """Eine Karte aus dem Wunden-Pool. `slot` ist der 1-basierte Fixplatz
    (1–12); die 12 Wunden unterscheiden sich in NICHTS sonst.

    bleibt_im_umlauf und an ihren Fixplatz genagelt – sie blockiert einfach
    ihren Platz, bis die Verletzung auskuriert wird. Name und Tooltip kommen aus
    INSERT_CARD_DATA['meine_wunde'], damit es nur EINE Textquelle gibt (die der
    Übersetzungsprüfer auch findet); hier kommt allein der Fixplatz dazu.

    `schwarz=True` erzeugt dieselbe Karte als SCHWARZE WUNDE: umbenannt, ohne
    Heilkosten und dafür passiv. Mechanisch also eine ganz
    normale Wunde, die sich nur nie wieder heilen lässt – ihr Slot im Pool ist
    für den Rest der Partie verbraucht. Wer keine Wunde mehr im Pool hat,
    stirbt (s. gamestate._place_wunde / WUNDE_COUNT)."""
    card = make_insert_card('meine_wunde')
    if schwarz:
        card.name = SCHWARZE_WUNDE_NAME
        card.flags.discard('zuege_1')
        # Unheilbar → auch kein Heilpreis. Ohne das trüge die passive (nicht
        # anklickbare) Karte den Heilpreis sichtbar als Edukt und verspräche
        # einen Ausweg, den es nicht gibt.
        card.inputs = []
        card.flags.add('passiv')
        card.passiv       = True
        card.zuege        = 0
        card.push_extra   = 0
        card.display_tags = {SCHWARZE_WUNDE_NAME: SCHWARZE_WUNDE_TIP}
        card.schwarze_wunde = True
    card.fixplatz_slot = slot
    card.ist_wunde     = True
    card.refresh_ausgaenge()
    return card


def make_raecher_card():
    """Erstellt einen Rächer der Götter (einmalig – löst sich nach Abwenden auf).

    Immer tödlich: wird er ungenutzt auf die Ablage geschoben, endet das
    Spiel (ein Rächer hat kein Level, daher keine Level-Schwelle wie bei
    Ressourcengefahren – Option B).

    Jeder Rächer kostet IMMER dual_base (5) – es gibt keine teureren Rächer.
    Eine hohe Reliquiengefahr äußert sich allein in der ANZAHL der Rächer
    (siehe gamestate: Stufe X → X Rächer), nicht in ihrem Preis."""
    data = INSERT_CARD_DATA['raecher_der_goetter']
    card = Card(CT_DANGER, data['name'],
                [(('kultist', 'reliquie'), data['dual_base'], False)], [],
                danger_for='reliquie', flags={'einmalig', 'tödlich'})
    card.danger_level = 1
    card.is_raecher   = True
    card.refresh_ausgaenge()
    return card


def unerbittlich_display_tags(slot):
    """Die Chips des Unerbittlichen Rächers für seinen aktuellen Fixplatz.

    `slot` ist 1-basiert; None bedeutet: Fixplatz verloren, Endzustand
    „Alles ist verloren". Dann fallen „Kommt näher" und „Meine Schergen …"
    weg – beide beschreiben ein Vorrücken, das es nicht mehr gibt, und eine
    Karte darf nichts behaupten, was nicht mehr passiert.
    """
    if slot is None:
        return {TAG_ALLES_VERLOREN: ''}
    label = FIXPLATZ_SLOT_LABELS[min(max(slot, 1), len(FIXPLATZ_SLOT_LABELS)) - 1]
    return {
        label:              FIXPLATZ_SLOT_TIP,
        TAG_KOMMT_NAEHER:   TIP_KOMMT_NAEHER,
        TAG_SCHERGEN:       TIP_SCHERGEN,
    }


def set_schützer_fixplatz(card, slot):
    """Verankert einen Schützer (Wächter / Rächer in Ketten) auf `slot` – oder
    löst die Verankerung wieder (slot=None).

    Schützer sind die einzigen Karten, die ihren Fixplatz erst IM SPIEL
    bekommen: sie wandern wie jede andere Karte über das Förderband, und erst
    in dem Moment, in dem der Push sie auf die Ablage schieben würde, nageln
    sie sich an ihrem aktuellen Platz fest (s. gamestate._verankere_schützer).
    Da sie passiv sind, bleiben sie dort, bis ihre Leben aufgebraucht sind.

    Der Chip ist derselbe wie beim Unerbittlichen Rächer – dieselbe Mechanik,
    dieselbe (bereits übersetzte) Beschriftung. display_tags wird dabei
    kopiert, nie in-place verändert: bei Karten ohne eigene Tags reicht
    make_insert_card das Default-Dict durch.
    """
    card.fixplatz_slot = slot
    tags = {k: v for k, v in card.display_tags.items()
            if k not in FIXPLATZ_SLOT_LABELS}
    if slot is not None:
        label = FIXPLATZ_SLOT_LABELS[min(max(slot, 1), len(FIXPLATZ_SLOT_LABELS)) - 1]
        tags[label] = FIXPLATZ_SLOT_TIP
    card.display_tags = tags


def make_raecher_eternal_card(level=1):
    """Erstellt den Unerbittlichen Rächer der Götter – die Startgefahr des
    Gefallenen Engels.

    Anders als der gewöhnliche Rächer ist er keine bezahlbare Gefahr: er hat
    kein Edukt und ist passiv, also überhaupt nicht abwendbar. Er ist auch
    selbst NICHT tödlich – sonst würde er die ganze Partie über rot pochen,
    obwohl er ein Dutzend Runden lang nur wandert. Erreicht er ungenutzt die
    Ablage, schlägt er stattdessen UNERBITTLICH_WUNDEN Schwarze Wunden: drei
    Slots, die nie wieder frei werden. Getötet hat er damit noch niemanden –
    aber der Weg dorthin ist ab da sehr kurz.

    Alles Übrige ist Bewegung: er startet auf Fixplatz Slot 1 und rückt Richtung
    Ablage vor (gamestate._unerbittlicher_schritt). Zeitdruck statt Kosten.
    """
    card = Card(CT_DANGER, 'Unerbittlicher Rächer der Götter',
                [], [],
                danger_for='reliquie',
                flags={'passiv', 'immer_sichtbar'},
                display_tags=unerbittlich_display_tags(1))
    card.danger_level     = level
    card.is_raecher       = True
    card.unerbittlich     = True
    card.schwarze_wunden  = UNERBITTLICH_WUNDEN
    card.fixplatz_slot    = 1
    card.refresh_ausgaenge()
    return card


def make_beschlagnahmung_card():
    """Erstellt eine Beschlagnahmung – dynamische Gefahr.

    Bestechung: Live-Berechnung – 2 Geld/Kontakt (Doppelressource) je
    permanent (∞) produzierter Einheit des häufigsten Ressourcentyps
    (außer Verdacht; gestapelte ∞×N-Karten zählen N). Wird sie ungenutzt
    auf die Ablage geschoben, verschwinden ALLE ∞-Karten dieses Typs aus
    dem Spiel. Kehrt übers Mischen zurück (dauerhafte Bedrohung)."""
    data = INSERT_CARD_DATA['beschlagnahmung']
    card = Card(CT_DANGER, data['name'], [], [],
                danger_for=None)
    card.beschlagnahmung_dynamic = True
    return card


def resource_card_title(res_name, infinite=False, amount=1):
    """Baut den Ressourcenkarten-Titel aus dem (ggf. übersetzten) Ressourcennamen
    plus sprachneutralen Symbolen (∞, ×). Eine Quelle für make_resource_card (DE)
    und den Renderer (lokalisiert via TCard(RES_NAMES[res]))."""
    if amount > 1:
        return f"∞×{amount} {res_name}" if infinite else f"{res_name} ×{amount}"
    return f"∞ {res_name}" if infinite else res_name


def make_resource_card(res, infinite=False, amount=1):
    """Erstellt eine Ressourcenkarte.
    Beide Typen: face_down nach Wissen-Schwelle; nicht anklickbar (CT_RESOURCE-Check).
    Reguläre Karten: geben Ressource beim Landen auf Ablage, lösen sich dann auf.
    Infinite-Karten: geben Ressource beim Landen auf Ablage, bleiben dort (kehren zurück).
    amount > 1 → gestapelte Karte: gibt `amount` Einheiten pro Durchgang statt 1.
    """
    name = resource_card_title(RES_NAMES[res], infinite, amount)
    card = Card(CT_RESOURCE, name, resource=res, infinite=infinite)
    card.amount = amount
    if not infinite:
        card.effekt_bei_ablage = True
        card.einmalig          = True
        card.disposition       = DISP_EINMALIG
    return card


def make_insert_card(key):
    """Erstellt eine Karte aus INSERT_CARD_DATA (für Deck-Einfüge-Mechanik)."""
    if key == 'raecher_der_goetter':
        return make_raecher_card()
    if key == 'beschlagnahmung':
        return make_beschlagnahmung_card()
    data = INSERT_CARD_DATA[key]
    ins  = data.get('inputs', [])
    outs = data.get('outputs', [])
    if config.TESTVERSION:
        from carddata_test import INSERT_OVERRIDES
        if key in INSERT_OVERRIDES:
            ins, outs = INSERT_OVERRIDES[key]
    # Beltane-Vorteil: die Berufe werfen das Doppelte ab (s. difficulty.py).
    # Hier und nur hier, damit die Karte in JEDER Quelle verdoppelt ist –
    # Startdeck, Wahl aus „Mein täglich Brot?", Hover-Projektion.
    if key.startswith('job_'):
        import difficulty
        f = difficulty.job_output_factor()
        if f != 1:
            outs = [(r, n * f, rc) for r, n, rc in outs]
    if data['type'] == 'danger':
        card = Card(CT_DANGER,
                    data['name'],
                    ins,
                    outs,
                    flags=data.get('flags', set()),
                    folgekarten=data.get('folgekarten', []),
                    danger_mods=data.get('danger_mods', []),
                    display_tags=data.get('display_tags', {}))
        card.danger_for  = data.get('danger_for', 'verdacht')
        card.gierig_step = data.get('gierig_step', 1)
        card.confiscates = data.get('confiscates', 0)
        card.leer_text   = data.get('leer_text', '')
        if 'ungenutzt_danger_mods' in data:
            card.ungenutzt_danger_mods = list(data['ungenutzt_danger_mods'])
            card.refresh_ausgaenge()   # Effektzeile nachziehen
        return card
    else:
        flags = set(data.get('flags', set()))
        if key in OPERATION_STUFE:
            flags.add('operation')
        card = Card(CT_OPTION,
                    data['name'],
                    ins,
                    outs,
                    extra=data.get('extra'),
                    uses=data.get('uses', 1),
                    flags=flags,
                    folgekarten=data.get('folgekarten', []),
                    danger_mods=data.get('danger_mods', []),
                    display_tags=data.get('display_tags', {}))
        if key in OPERATION_STUFE:
            card.operation_stufe = OPERATION_STUFE[key]
        elif 'operation_stufe' in data:
            card.operation_stufe = data['operation_stufe']
        card.joshua_faehig = key in JOSHUA_OPERATIONEN
        if key in KOMBI_OF:
            card.kombi        = KOMBI_OF[key]
            card.kombi_member = key
        if 'ritual_gruppe' in data:
            card.ritual_gruppe = data['ritual_gruppe']
        if 'ungenutzt_danger_mods' in data:
            card.ungenutzt_danger_mods = list(data['ungenutzt_danger_mods'])
            card.refresh_ausgaenge()   # Effektzeile nachziehen
        _apply_pushoff_data(card, data)
        if 'schwarze_wunden' in data:
            card.schwarze_wunden = data['schwarze_wunden']
            card.refresh_ausgaenge()   # Effektzeile nachziehen
        card.insert_key = key
        return card


def _apply_pushoff_data(card, data):
    """Felder, die erst beim Herausschieben wirken – und die Ausgänge/Effekte
    davon abhängen lassen, also muss danach refresh_ausgaenge() laufen."""
    dirty = False
    if 'ungenutzt_folgekarten' in data:
        card.ungenutzt_folgekarten = list(data['ungenutzt_folgekarten'])
        dirty = True
    if 'slot_schwellen' in data:
        card.slot_schwellen = list(data['slot_schwellen'])
        dirty = True
    if dirty:
        card.refresh_ausgaenge()


def make_special_card(key):
    """Erstellt eine Sonderoption aus SPECIAL_CARD_DATA (nur über Charakterstart).
    Unterstützt type='option' (Standard) und type='danger'."""
    data = SPECIAL_CARD_DATA[key]
    card_type = CT_DANGER if data.get('type') == 'danger' else CT_OPTION
    ins  = data.get('inputs', [])
    outs = data.get('outputs', [])
    if config.TESTVERSION:
        from carddata_test import SPECIAL_OVERRIDES
        if key in SPECIAL_OVERRIDES:
            ins, outs = SPECIAL_OVERRIDES[key]
    card = Card(card_type,
                data['name'],
                ins,
                outs,
                extra=data.get('extra'),
                uses=data.get('uses', 1),
                flags=data.get('flags', set()),
                folgekarten=data.get('folgekarten', []),
                danger_for=data.get('danger_for'),
                danger_mods=data.get('danger_mods', []),
                display_tags=data.get('display_tags', {}))
    if 'ungenutzt_danger_mods' in data:
        card.ungenutzt_danger_mods = list(data['ungenutzt_danger_mods'])
        card.refresh_ausgaenge()   # Effektzeile nachziehen
    if 'schwarze_wunden' in data:
        card.schwarze_wunden = data['schwarze_wunden']
        card.refresh_ausgaenge()   # Effektzeile nachziehen
    _apply_pushoff_data(card, data)
    card.insert_key = key
    return card


def make_gegenkarte(card):
    """Erstellt die Gegenkarte einer einfachen Option per Key-Lookup in BASE_OPTION_DATA.
    Gibt None zurück wenn keine Gegenkarte registriert ist."""
    key = getattr(card, 'gegenkarte_key', None)
    if key is None:
        return None
    from carddata import BASE_OPTION_DATA
    for data in BASE_OPTION_DATA:
        if data[0] == key:
            return make_option_card(data)
    return None


def make_schließer_card():
    """Schließerkarte: passives Ende des Stapels, immer ganz unten."""
    card = Card(CT_OPTION,
                'Schließer',
                inputs=[],
                outputs=[],
                uses=1,
                flags={'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schließer'})
    return card
