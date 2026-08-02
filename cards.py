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
    Entferne, Gefahr,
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

    Reihenfolge: 'vergänglich' steht VOR 'operation'/'ritual', weil es deren
    genaues Gegenteil ist (überlebt Benutzung, vergeht nur ungenutzt) – es ist
    also ein expliziter Override, keine Kollision. 'operation'/'ritual' liefern
    nur den Standardfall ABNUTZUNG. Ohne diese Reihenfolge wäre „Wir kopieren
    und verbreiten" (operation + vergänglich) in ihr Gegenteil verkehrt: bei
    Benutzung zerstört, ungenutzt überlebend – und ihr Objekt-der-Durchsuchungen-
    Effekt (siehe _arrive_destroyed_effects) hätte nie feuern können."""
    if 'vergänglich' in flags: return DISP_VERGAENGLICH
    if 'operation'   in flags: return DISP_ABNUTZUNG
    if 'abnutzung'   in flags: return DISP_ABNUTZUNG
    if 'ritual'      in flags: return DISP_ABNUTZUNG
    if 'einmalig'    in flags: return DISP_EINMALIG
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
    FlagSpec('sichtbar', "SICHTBAR", (130, 210, 160), (40, 130, 70),
             "Immer sichtbar – liegt immer offen, unabhängig vom Wissensstand.",
             _attr('immer_sichtbar')),
    FlagSpec('passiv', "PASSIV", (130, 210, 160), (40, 130, 70),
             "Passiv – kann nicht angeklickt oder genutzt werden.",
             _attr('passiv')),
    FlagSpec('speicherbar', "SPEICHERBAR", (100, 190, 220), (30, 110, 160),
             "Speicherbar – kann trotz Passivität auf einen Speicherslot "
             "abgelegt und wieder herausgenommen werden.",
             _attr('speicherbar')),
    FlagSpec('tödlich', "TÖDLICH", (225, 115, 115), (180, 25, 25),
             "Tödlich – erreicht diese Karte UNGENUTZT den Ablagestapel, ist "
             "das Spiel verloren.",
             _attr('tödlich')),
    # 'statisch' wird bewusst NICHT als Chip angezeigt – die Wirkung steht als
    # „Unbenutzt: …"-Textzeile unten auf der Karte (siehe renderer.draw_card).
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
    FlagSpec('gierig', "GIERIG", (235, 170, 80), (175, 95, 10),
             "Gierig – bei jeder Nutzung steigen die Kosten um den Basiswert.",
             _attr('gierig')),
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
             "Schützt – blockiert Schwäche-/Verletzungs-Upgrades (je 1 Leben) und "
             "fängt tödliche Gefahren ab, statt dass du verlierst. Das Abfangen "
             "kostet Leben je nach Gefahrstärke; bei 0 Leben löst er sich auf.",
             _attr('schützt')),
    FlagSpec('schwarzer_spiegel', "SPIEGEL", (160, 100, 210), (80, 40, 150),
             "Der Schwarze Spiegel invertiert Gefahrenänderungen nach oben und unten. "
             "Pro Ressource kann er dies zweimal tun, die dritte Änderung bricht ihn.",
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
                         ('verdacht','Verdacht'),('schwäche','Schwäche'),('verletzung','Verletzung')]],
    *[FlagSpec(f'spiegel_riss_{res}',
               f'{label.upper()}: EIN TIEFER RISS',
               _SPIEGEL_RES_COLORS[res],
               tuple(max(0, c - 70) for c in _SPIEGEL_RES_COLORS[res]),
               f'Die {label}-Gefahr wurde zweimal invertiert – der Spiegel bricht beim nächsten Mal.',
               lambda c, _f=f'spiegel_riss_{res}': _f in c.flags)
      for res, label in [('geld','Geld'),('vorrat','Vorrat'),('wissen','Wissen'),
                         ('kontakt','Kontakt'),('kultist','Kultist'),('reliquie','Reliquie'),
                         ('verdacht','Verdacht'),('schwäche','Schwäche'),('verletzung','Verletzung')]],
    FlagSpec('umlauf', "UMLAUF", (165, 180, 215), (65, 85, 150),
             "Bleibt im Umlauf – geht nach der Nutzung immer auf den "
             "Ablagestapel, wird also nie aussortiert.",
             lambda c: getattr(c, 'bleibt_im_umlauf', False) and not getattr(c, 'verschwinde', False)),
    FlagSpec('liegt_unten', "UNTEN", (120, 160, 200), (120, 160, 200),
             "Liegt unten – diese Karte landet nach jedem Mischen ganz unten "
             "im Nachziehstapel.",
             _attr('liegt_unten')),
    FlagSpec('liegt_oben', "OBEN", (200, 160, 120), (180, 120, 60),
             "Liegt oben – diese Karte landet nach jedem Mischen ganz oben "
             "im Nachziehstapel.",
             _attr('liegt_oben')),
    FlagSpec('erblindung', "ERBLINDUNG", (140, 140, 200), (60, 60, 140),
             "Es wird schwarz um mich. Nur ein spezielles Pulver kann mich "
             "jetzt retten.",
             _attr('erblindung')),
    # „m Zug/Züge": ein Chip für beides – den verbrauchten Zug UND die
    # automatischen Zusatzbestätigungen. Label und Tooltip sind parametrisch
    # (Zahl der Karte), deshalb baut der Renderer diesen Chip selbst; hier steht
    # nur die Farbe. Siehe renderer.draw_card / _flag_tooltip_text.
    FlagSpec('zuege', "ZUG", (210, 160, 90), (160, 100, 20),
             "Diese Karte verbraucht Züge – nicht kombinierbar mit anderen "
             "Karten.",
             lambda c: False),
    FlagSpec('schließer', "SCHLIESS.", (190, 210, 230), (80, 110, 150),
             "Dieser Stapel war nur für dich bestimmt. Ich gehe jetzt und "
             "schließe ihn.",
             _attr('schließer')),
    FlagSpec('einmalig', "EINMALIG", (215, 150, 150), (150, 65, 65),
             "Einmalig – verschwindet aus dem Spiel, sobald sie irgendwie abgelegt wird.",
             lambda c: getattr(c, 'disposition', DISP_KEEP) == DISP_EINMALIG
                       and c.card_type != CT_RESOURCE),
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
    FlagSpec('macht_unverwundbar', "UNVERWUNDBAR", (160, 100, 210), (110, 50, 170),
             "Solange sichtbar: Ungenutzte Gefahren bringt keine Niederlage, außer in einem speziellen Fall...",
             _attr('macht_unverwundbar')),
    FlagSpec('abnutzung', "ABNUTZUNG", (215, 170, 120), (150, 95, 35),
             "Diese Karte wird bei Benutzung zerstört.",
             lambda c: getattr(c, 'disposition', DISP_KEEP) == DISP_ABNUTZUNG
                       and not getattr(c, 'ritual', False)
                       and not getattr(c, 'operation', False)),
    FlagSpec('vergänglich', "VERGÄNGLICH", (200, 140, 60), (160, 90, 20),
             "Diese Karte wird bei ungenutztem Ablegen zerstört.",
             lambda c: getattr(c, 'disposition', DISP_KEEP) == DISP_VERGAENGLICH),
]

# tag_key → Tooltip-Text (für Renderer-Hover; dynamische Fälle wie 'gierig'
# und 'folge_formula:' überschreibt der Renderer weiterhin selbst).
FLAG_TIP_BY_KEY = {spec.tag_key: spec.tip for spec in FLAG_DISPLAY}
# Tag-lose Tooltips (kein eigener Chip; teils via display_tags gezeigt) –
# hier nur als Nachschlag-Reserve, damit kein Text verloren geht.
FLAG_TIP_BY_KEY.update({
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
    'rabia_aktiv': ("Solange sichtbar: alle Gottesoptionen erhalten 20% Rabatt."),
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
})

# Einfache Flags: reine Set-Mitgliedschaft → gleichnamiges bool-Attribut.
SIMPLE_FLAG_ATTRS = (
    'passiv', 'immer_sichtbar', 'einmalig', 'bleibt_im_umlauf',
    'tödlich', 'statisch', 'schwindend', 'erblindung', 'verschwinde',
    'vertreibt_erleuchtung', 'gierig', 'liegt_unten', 'liegt_oben', 'schließer',
    'fixplatz_speicher_2', 'fixplatz_speicher_1', 'predigt', 'raserei_dynamic',
    'ausnahmezustand', 'ganzer_zug', 'operation', 'gustav_dynamic',
    'nutzung_rundenende', 'bunter_hund_aktiv',
    'objekt_der_durchsuchungen', 'abnutzung', 'vergänglich',
    'rabia_aktiv', 'egbert_aktiv', 'joshua_aktiv', 'benötigt_blutmond',
    'macht_unverwundbar', 'rabatt_20', 'rabatt_50', 'erstellt_rituale', 'schützt',
    'schwarzer_spiegel', 'wiederverwertung_aktiv',
    'knochenverwertung', 'spiegel_schliff_dynamic', 'speicherbar',
    'benötigt_raecher_in_ketten', 'polizei_bedingung', 'ablenkung_bedingung',
    # Interne Mechanik-Flags (kein Tag-Chip; früher als 'x' in flags / display_tag
    # abgefragt – jetzt einheitlich als Attribut, siehe Stage-2-Bereinigung).
    'militaer_uebernimmt', 'keine_gnade', 'unsägliches_verlangen',
    'alles_zu_seiner_zeit', 'ritual', 'ritual_auftakt', 'raeterepublik_dynamic',
)


class Card:
    def __init__(self, card_type, name, inputs=None, outputs=None, extra=None,
                 resource=None, god=None, level=1, relic_id=None, danger_for=None,
                 uses=1, flags=None, folgekarten=None, infinite=False,
                 danger_mods=None, display_tags=None):
        self.card_type   = card_type
        self.name        = name
        self.inputs      = _round_amounts(inputs  or [])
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
        self.zuege = 1 if self.ganzer_zug else 0
        for _f in self.flags:
            if isinstance(_f, str) and _f.startswith('zuege_'):
                try:
                    self.zuege = max(self.zuege, int(_f[len('zuege_'):]))
                except ValueError:
                    pass
        if self.zuege >= 1:
            self.ganzer_zug = True          # jede Zug-Karte blockiert Kombis
        # push_extra: die AUTOMATISCHEN Zusatzbestätigungen (zuege ohne den
        # eigenen Zug). gamestate liest nur dies.
        self.push_extra = max(0, self.zuege - 1)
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
        # confiscates → NUR für die Beschlagnahmung-Gefahr: wird die Karte
        #   ungenutzt auf die Ablage geschoben, verschwinden so viele
        #   ∞-Ressourcenkarten des größten ∞-Bestands aus dem Spiel. 0 = aus.
        self.confiscates     = 0
        # gegenkarte_key → Name der Gegenkarte in BASE_OPTION_DATA (nur einfache Optionen)
        self.gegenkarte_key  = None
        # insert_key → INSERT_CARD_DATA-Schlüssel (nur bei via make_insert_card erstellten Karten)
        self.insert_key      = None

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


def make_choice_card(name_a, name_b):
    """ct_choice (TESTVERSION): bündelt das Optionspaar (name_a oben, name_b unten).
    Klick auf eine Hälfte ersetzt die Choice-Karte inplace durch die jeweilige
    Option (scalable, frisch). choice_top/bottom tragen Name + Edukt-Ressourcen
    (für die Ressourcenkreise; bei Verdacht-Paaren hat eine Hälfte 0, die andere 2)."""
    from carddata import BASE_OPTION_DATA
    by_name = {d[0]: d for d in BASE_OPTION_DATA}

    def _edukt(nm):
        d = by_name.get(nm)
        ins = d[1] if d else []
        if config.TESTVERSION:
            from carddata_test import OPTION_OVERRIDES
            if nm in OPTION_OVERRIDES:
                ins = OPTION_OVERRIDES[nm][0]
        return ins

    card = Card(CT_CHOICE, f"{name_a} / {name_b}", inputs=[], outputs=[])
    card.choice_top    = {'name': name_a, 'edukt': _edukt(name_a)}
    card.choice_bottom = {'name': name_b, 'edukt': _edukt(name_b)}
    return card


def resolve_choice_option(name):
    """Erzeugt die Optionskarte (scalable) für eine in der Choice gewählte Hälfte."""
    from carddata import BASE_OPTION_DATA
    for d in BASE_OPTION_DATA:
        if d[0] == name:
            return make_option_card(d)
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
        return card
    if res == 'mond':
        # Mond-Gefahr: Kosten level-spezifisch; Lv.4–5 macht_unverwundbar; Lv.5 tödlich.
        # Abwenden entfernt 'Der Blutmond hält an' (via folgekarten).
        # Ungenutzt schieben: Schwäche−level, Verletzung−level (in tick() ausgeführt),
        # dann Mond-Upgrade (danger_mods nur für Anzeige am Kartenrand).
        name = names[min(level, 6) - 1]
        if level <= 3:
            inputs = []
        elif level == 4:
            inputs = [('reliquie', 1, False)]
        else:
            inputs = [('reliquie', 3, False)]
        flags = set()
        if level >= MAX_DANGER_LEVEL:
            flags.add('tödlich')
        if level >= 4:
            flags.add('macht_unverwundbar')
        card = Card(CT_DANGER, name, inputs, [],
                    danger_for='mond', flags=flags,
                    folgekarten=[Entferne('blutmond_haelt_an')],
                    danger_mods=[Gefahr('schwäche', -level), Gefahr('verletzung', -level)])
        card.danger_level    = level
        card.kaskaden_gefahr = True
        card.mond_danger     = True
        return card
    name = names[min(level, 6) - 1]
    if res in ('reliquie', 'verdacht', 'schwäche', 'verletzung'):
        inputs = []
    else:
        inputs = [(r, n * level, False) for r, n in base_cost]
    flags = set()
    if level >= MAX_DANGER_LEVEL:
        flags.add('tödlich')
    if res == 'verdacht':
        flags.add('tödlich')
    if res in ('schwäche', 'verletzung'):
        flags.add('ganzer_zug')
        flags.add('einmalig')
        # Schwäche: 6,8,10,12,14 (4+2×lv). Verletzung: 8,12,16,20,24 (4+4×lv).
        if res == 'verletzung':
            uses = 4 + 4 * level
        else:
            uses = 4 + 2 * level
        card = Card(CT_DANGER, name, inputs, [], danger_for=res, flags=flags, uses=uses)
        card.danger_level    = level
        card.kaskaden_gefahr = True
        card.original_uses   = uses
        return card
    card = Card(CT_DANGER, name, inputs, [], danger_for=res, flags=flags)
    card.danger_level    = level
    card.kaskaden_gefahr = True
    if res == 'verdacht':
        card.verdacht_razzia = True
    return card


def make_raecher_card(level=1):
    """Erstellt einen Rächer der Götter (einmalig – löst sich nach Abwenden auf).

    Immer tödlich: wird er ungenutzt auf die Ablage geschoben, endet das
    Spiel (ein Rächer hat kein Level, daher keine Level-Schwelle wie bei
    Ressourcengefahren – Option B)."""
    data = INSERT_CARD_DATA['raecher_der_goetter']
    amount = data['dual_base'] * level
    card = Card(CT_DANGER, data['name'],
                [(('kultist', 'reliquie'), amount, False)], [],
                danger_for='reliquie', flags={'einmalig', 'tödlich'})
    card.danger_level = level
    card.is_raecher   = True
    return card


def make_raecher_eternal_card(level=1):
    """Erstellt einen Wiederkehrenden Rächer der Götter ("Der Zorn, der nicht
    ruht" – kehrt nach Abwenden zurück). Synonym zum einmaligen Rächer und
    ebenso immer tödlich, wenn er ungenutzt auf die Ablage geschoben wird."""
    data = INSERT_CARD_DATA['raecher_der_goetter']
    amount = data['dual_base'] * level
    card = Card(CT_DANGER, 'Unerbittlicher Rächer der Götter',
                [(('kultist', 'reliquie'), amount, False)], [],
                danger_for='reliquie', flags={'tödlich'})
    card.danger_level = level
    card.is_raecher   = True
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


def make_insert_card(key, level=1):
    """Erstellt eine Karte aus INSERT_CARD_DATA (für Deck-Einfüge-Mechanik)."""
    if key == 'raecher_der_goetter':
        return make_raecher_card(level)
    if key == 'beschlagnahmung':
        return make_beschlagnahmung_card()
    data = INSERT_CARD_DATA[key]
    ins  = data.get('inputs', [])
    outs = data.get('outputs', [])
    if config.TESTVERSION:
        from carddata_test import INSERT_OVERRIDES
        if key in INSERT_OVERRIDES:
            ins, outs = INSERT_OVERRIDES[key]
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
        card.insert_key = key
        return card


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
    return Card(card_type,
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
