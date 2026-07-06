"""Tutorial-Controller: Einführungs-Tutorial (Teil 1 + Teil 2)."""

import math
import pygame
from lang import T

from config import (
    WIDTH, HEIGHT,
    TEXT_LIGHT, TEXT_DIM,
    DRAW_X, DRAW_Y, DISC_X, DISC_Y, CARD_W, CARD_H,
    CT_OPTION, CT_RESOURCE, CT_CHOICE,
    WEITERE_X, WEITERE_Y, UNBENUTZT_X, UNBENUTZT_Y,
    STORE_X, STORE_Y,
    SLOT_WISSEN_THRESHOLDS,
)

_TUT_OP_NAME = 'Erstes Ritual'

# advance-Werte je Schritt:
#   'dismiss'                → nur Space/Enter beendet den Schritt
#   ('dismiss_or', callable) → Space/Enter ODER Bedingung
#   callable                 → nur Bedingung (kein manueller Dismiss)
# Optionale Schritt-Felder:
#   on_enter   (Method-Name str) → einmaliger Effekt beim Erreichen des Schritts
#   silent: True               → kein Popup, kein Highlight (z.B. stilles Warten)


class TutorialController:
    def __init__(self, gs, renderer, start_step=0):
        self.gs       = gs
        self.renderer = renderer
        self._step    = 0
        self._done    = False

        self._op_intro_shown   = False
        self._showing_op_intro = False

        # popup_dismissible: Leertaste blendet die Textbox aus, ohne den
        # Schritt zu beenden (Schritt wartet auf seine eigene Bedingung).
        self._popup_hidden = False

        self._new_game_requested = False
        self._new_game_btn_rect  = None

        self.ctx = {
            'enter_pressed': False,
            'space_commit':  False,
        }

        # Abreise stuck-detection
        self._abreise_spaces        = 0    # spaces pressed without pack-step progress
        self._abreise_last_step_val = 0    # last observed gs.abreise_step
        self._showing_stuck_popup   = False
        self._stuck_popup_shown     = False

        # Win-Timer: 5 Sekunden Gewinnscreen stehenlassen
        self._win_timer = 0.0

        # Götter-Demo: Stufe-5-Karte im Feld gesehen? (siehe _god_lv5_used)
        self._god_lv5_seen = False

        self._steps = self._build_steps()
        if start_step > 0:
            self.jump_to_step(start_step)

    def jump_to_step(self, n):
        self._step         = n
        self._popup_hidden = False
        self._win_timer    = 0.0
        self.ctx['space_commit']  = False
        self.ctx['enter_pressed'] = False
        if n < len(self._steps):
            self._run_on_enter(self._steps[n])

    # ── Schritt-Definitionen ─────────────────────────────────────────────────

    def _build_steps(self):
        return [
            # ── Teil 1 ──
            # 0 – Begrüßung
            {'text':    T('tut_s0_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 1 – Ressourcen-Übersicht
            {'text':    T('tut_s1_text'),
             'highlight': 'resources_hud',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 2 – Nachziehstapel
            {'text':    T('tut_s2_text'),
             'highlight': 'draw_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 3 – Slots
            {'text':    T('tut_s3_text'),
             'highlight': 'slots_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 4 – Ablagestapel
            {'text':    T('tut_s4_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 5 – Wahlkarten (ct_choice) erklären + Demo-Karte einspielen
            {'text':    T('tut_s_choice1_text'),
             'highlight': 'choice_card',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_choice'},

            # 6 – INTERAKTIV: eine Hälfte der Wahlkarte wählen. Bedingung OHNE
            #     face_down-Check: eine noch flippende Wahlkarte ist weiterhin
            #     CT_CHOICE → kein vorzeitiges Advancen, erst beim Auflösen.
            {'text':    T('tut_s_choice2_text'),
             'highlight': 'choice_card',
             'advance':   lambda gs, ctx: not any(
                 sp is not None and sp.card.card_type == CT_CHOICE
                 for sp in gs.slots),
             'hint':      T('tut_hint_choice_klick')},

            # 7 – LEERTASTE üben, bis der Schließer auftaucht
            {'text':    T('tut_s5_text'),
             'highlight': 'draw_pile',
             'advance':   lambda gs, ctx: any(
                 sp is not None and not sp.face_down
                 and getattr(sp.card, 'schließer', False)
                 for sp in gs.slots),
             'hint':      T('tut_hint_karten_ziehen')},

            # 8 – ENTER erklären
            {'text':    T('tut_s6_text'),
             'highlight': 'draw_pile',
             'advance':   lambda gs, ctx: ctx.get('enter_pressed'),
             'hint':      T('tut_hint_runde_beenden')},

            # 9 – Optionskarte auswählen
            {'text':    T('tut_s7_text'),
             'highlight': 'first_option',
             'advance':   lambda gs, ctx: bool(gs.selection),
             'hint':      T('tut_hint_op_klick')},

            # 10 – Spacebar erklären
            {'text':    T('tut_s8_text'),
             'highlight': None,
             'advance':   lambda gs, ctx: ctx.get('space_commit'),
             'hint':      T('tut_hint_zug_best')},

            # 11 – Freies-Spiel-Popup
            {'text':    T('tut_s9_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_schliessen')},

            # 12 – Stilles Warten auf 2 Reliquien
            {'silent':   True,
             'advance':  lambda gs, ctx: gs.resources.get('reliquie', 0) >= 2},

            # 13 – Teil-1-Abschluss-Popup
            {'text':    T('tut_s11_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_teil2')},

            # ── Teil 2 ──
            # 14 – Übergangs-Setup
            {'text':    T('tut_s12_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_rebuild_for_teil2'},

            # 15 – Normale Ressourcenkarte
            {'text':    T('tut_s13_text'),
             'highlight': 'resource_cards',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_normal_resource'},

            # 16 – Flags allgemein
            {'text':    T('tut_s14_text'),
             'highlight': 'resource_cards',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 17 – Unendlich-Ressourcenkarte
            {'text':    T('tut_s15_text'),
             'highlight': 'infinite_resource',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_infinite_resource'},

            # 18 – Weitere-Optionen-Stapel erscheint
            {'text':    T('tut_s16_text'),
             'highlight': 'weitere_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_weitere'},

            # 19 – 3 Kultisten sammeln
            {'text':    T('tut_s17_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 20 – Auf Weitere klicken
            {'text':    T('tut_s18_text'),
             'highlight': 'weitere_pile',
             'advance':   lambda gs, ctx: gs.weitere_viewing is not None,
             'hint':      T('tut_hint_weitere_schieben')},

            # 21 – Im Weitere-Viewing
            {'text':    T('tut_s19_text'),
             'highlight': None,
             'advance':   lambda gs, ctx: gs.weitere_viewing is None,
             'popup_dismissible': True,
             'hint':      T('tut_hint_popup_blendet')},

            # 22 – Nach dem Viewing
            {'text':    T('tut_s20_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 23 – Ungenutzte-Optionen-Stapel
            {'text':    T('tut_s21_text'),
             'highlight': 'unbenutzt_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_unbenutzte'},

            # 24 – Rückholen via Kontakte
            {'text':    T('tut_s22_text'),
             'highlight': 'unbenutzt_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 25 – Speicherslots erscheinen
            {'text':    T('tut_s23_text'),
             'highlight': 'storage',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_storage'},

            # 26 – Wissen-/Geld-Anforderungen
            {'text':    T('tut_s24_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_activate_real_thresholds'},

            # 27 – Bedienung erklären
            {'text':    T('tut_s25_text'),
             'highlight': 'storage',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 28 – Großes Kultopfer erscheint verdeckt
            {'text':    T('tut_s26_text'),
             'highlight': None,
             'advance':   lambda gs, ctx: any(
                 sp is not None and not sp.face_down
                 and sp.card.name == 'Großes Kultopfer'
                 for sp in gs.slots),
             'hint':      T('tut_hint_weiterschieben'),
             'on_enter':  '_setup_kultopfer_demo'},

            # 29 – Kultopfer sichtbar → speichern!
            {'text':    T('tut_s27_text'),
             'highlight': 'storage',
             'advance':   lambda gs, ctx: any(
                 s is not None and s.card.name == 'Großes Kultopfer'
                 for s in gs.storage_slots),
             'hint':      T('tut_hint_kultopfer')},

            # 30 – Speicher-Karte benutzen oder wegschieben
            {'text':    T('tut_s28_text'),
             'highlight': 'storage',
             'advance':   lambda gs, ctx: all(s is None for s in gs.storage_slots),
             'hint':      T('tut_hint_karte_nutzen')},

            # 31 – Teil-2-Abschluss
            {'text':    T('tut_s29_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_teil3')},

            # ── Teil 3: Abreise ──
            # 32 – Einführung Abreise
            {'text':    T('tut_s30_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_abreise_section'},

            # 33 – Spieler soll Abreise starten
            {'text':    T('tut_s31_text'),
             'highlight': None,
             'advance':   lambda gs, ctx: gs.abreise_mode == 'packing',
             'popup_dismissible': True,
             'hint':      T('tut_hint_abreise')},

            # 34 – Freies Spiel bis Sieg
            {'silent':   True,
             'advance':  'game_won_delayed'},

            # ── Bonus 1: Götteroptionen ──
            # 35 – Weichenstellung
            {'text':    T('tut_s33_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_fortsetzen')},

            # 36 – Übergang nach Sieg
            {'text':    T('tut_s34_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_post_abreise_section'},

            # 37 – INTERAKTIV: Stufe 1 (besonders: kein Umlauf) nutzen
            {'text':    T('tut_s35_text'),
             'highlight': 'god_card',
             'advance':   lambda gs, ctx: gs.god_levels.get('geld', 1) >= 2,
             'hint':      T('tut_hint_gott_klick'),
             'on_enter':  '_setup_god_demo'},

            # 38 – INTERAKTIV: Stufen 2–4 (normal: Umlauf) bis Stufe 5 steigern
            {'text':    T('tut_s36_text'),
             'highlight': 'god_card',
             'advance':   lambda gs, ctx: gs.god_levels.get('geld', 1) >= 5,
             'hint':      T('tut_hint_gott_steigern')},

            # 39 – INTERAKTIV: Stufe 5 (besonders: einmalig) beschwören
            {'text':    T('tut_s37_text'),
             'highlight': 'god_card',
             'advance':   lambda gs, ctx: self._god_lv5_used(gs),
             'hint':      T('tut_hint_gott_klick'),
             'on_enter':  '_arm_god_lv5'},

            # ── Bonus 2: Gefahren ──
            # 40 – Gefahrkarte erscheint
            {'text':    T('tut_s38_text'),
             'highlight': 'danger_card',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_danger_demo'},

            # 41 – INTERAKTIV: Gier abwehren
            {'text':    T('tut_s39_text'),
             'highlight': 'danger_card',
             'advance':   lambda gs, ctx: gs.resources.get('geld', 0) < 5,
             'hint':      T('tut_hint_gier_klick')},

            # 42 – Nach Abwehr: Stufen + tödlich
            {'text':    T('tut_s40_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 43 – Zwei Upgrade-Pfade
            {'text':    T('tut_s41_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 44 – ENTER-Trick
            {'text':    T('tut_s42_text'),
             'highlight': 'draw_pile',
             'advance':   lambda gs, ctx: ctx.get('enter_pressed'),
             'hint':      T('tut_hint_enter_demo'),
             'on_enter':  '_setup_enter_demo'},

            # 45 – Langfristig + Schwierigkeit
            {'text':    T('tut_s43_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 46 – Verdacht + Polizei
            {'text':    T('tut_s44_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # 47 – Schluss
            {'text':    T('tut_s45_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_verlassen')},
        ]

    @property
    def OP_INTRO_TEXT(self):
        return T('tut_op_intro_text')

    @property
    def OP_INTRO_HINT(self):
        return T('tut_op_intro_hint')

    @property
    def STUCK_TEXT(self):
        return T('tut_stuck_text')

    @property
    def STUCK_HINT(self):
        return T('tut_stuck_hint')

    # ── on_enter-Aktionen ────────────────────────────────────────────────────

    def _demo_choice(self, gs):
        """Spielt eine WAHLKARTE (ct_choice) oben auf den Nachziehstapel und
        kaskadiert sie ins (noch leere) Feld – die erste Karte, die der Spieler
        kennenlernt. Klickt er später eine Hälfte, wird daraus die echte Option."""
        from cards import make_choice_card
        ch = make_choice_card('Großeinkauf', 'Marktstand')
        gs.draw_pile.insert(0, ch)
        gs._cascade_draw()

    def _rebuild_for_teil2(self, gs):
        """Räumt das Spielfeld auf und baut ein neues Deck für Teil 2."""
        gs.rebuild_for_tutorial_teil2()

    def _demo_normal_resource(self, gs):
        """Mischt eine normale Kultist-Karte (Wert 1) oben auf und kaskadiert sie."""
        from cards import make_resource_card
        card = make_resource_card('kultist', infinite=False, amount=1)
        gs.draw_pile.insert(0, card)
        gs._cascade_draw()

    def _demo_infinite_resource(self, gs):
        """Mischt eine ∞×2 Kultist-Karte oben auf und kaskadiert sie."""
        from cards import make_resource_card
        card = make_resource_card('kultist', infinite=True, amount=2)
        gs.draw_pile.insert(0, card)
        gs._cascade_draw()

    def _setup_kultopfer_demo(self, gs):
        """Macht den Ungenutzt-Stapel sichtbar und beschwört 'Großes Kultopfer'
        oben auf den Nachziehstapel. Startet sofort die Cascade, sodass die
        Karte parallel zur erscheinenden Textbox ins Spielfeld wandert."""
        from cards import Card
        gs.tutorial_hide_unbenutzte = False
        gs.runde1_info_sprite = None
        kultopfer = Card(CT_OPTION, 'Großes Kultopfer',
                         [('kultist', 20, False)],
                         [('reliquie', 7, False)],
                         uses=1)
        gs.draw_pile.insert(0, kultopfer)
        gs._cascade_draw()

    def _reveal_weitere(self, gs):
        """Macht den Weiteren-Stapel sichtbar und füllt ihn mit 5 Demo-Optionen."""
        from cards import Card
        gs.tutorial_hide_weitere = False
        def _o(name, ins, outs):
            return Card(CT_OPTION, name, ins, outs, uses=1)
        gs.weitere_optionen_pile = [
            _o('Geheimer Schrein',  [('geld', 3, False)], [('reliquie', 1, False), ('wissen', 1, False)]),
            _o('Versammlung',       [('geld', 1, False)], [('kultist', 2, False)]),
            _o('Forschungsbüchlein',[('geld', 2, False)], [('wissen', 3, False)]),
            _o('Reiseproviant',     [('geld', 2, False)], [('vorrat', 3, False)]),
            _o('Kontaktaufnahme',   [('geld', 1, False)], [('kontakt', 1, False)]),
        ]

    def _reveal_unbenutzte(self, gs):
        """Macht den Ungenutzte-Stapel sichtbar (bleibt leer – Großes Kultopfer
        kommt stattdessen über den Nachziehstapel ins Spielfeld, siehe Step 20)."""
        gs.tutorial_hide_unbenutzte = False
        gs.runde1_info_sprite = None

    def _reveal_storage(self, gs):
        """Macht die Speicherslots sichtbar."""
        gs.tutorial_hide_storage = False

    def _activate_real_thresholds(self, gs):
        """Wissensvoraussetzungen ab hier dauerhaft aktivieren (Wissen → 0,
        obere Reihe verdeckt) und genug Geld geben, um einen Speicherslot
        freizuschalten (mind. 10 – reicht für Slot 1 mit Puffer oder Slot 2).
        trigger_slot_flips dreht Top-Row-Karten automatisch face-down."""
        gs.resources['wissen']    = 0
        gs.resources['geld']      = max(gs.resources.get('geld', 0), 10)
        gs.slot_wissen_thresholds = list(SLOT_WISSEN_THRESHOLDS)
        gs.trigger_slot_flips()

    def _setup_abreise_section(self, gs):
        """Räumt das Spielfeld auf, gibt 5/5/5 Ressourcen, baut das Teil-1-Deck
        neu auf und schaltet den Abreise-Button frei."""
        import random as _random
        from cards import Card, make_schließer_card, make_insert_card
        from config import CT_OPTION

        # Spielfeld zurücksetzen
        gs.slots              = [None] * len(gs.slots)
        gs.flying_cards       = []
        gs.flying_resources   = []
        gs.storage_slots      = [None, None]
        gs.selection          = []
        gs.shuffle_state      = 'idle'
        gs.shuffle_t          = 0.0
        gs._shuffle_bucket    = []
        gs.pending_dual       = None
        gs._dual_queue        = []
        gs._folge_choices     = []
        gs.pending_folge_choice = None
        gs.weitere_viewing    = None
        gs.unbenutzte_viewing = None
        gs.discard_pile       = []
        gs.weitere_optionen_pile    = []
        gs.unbenutzte_optionen_pile = []

        # Abreise-Zustand zurücksetzen
        gs.abreise_mode           = None
        gs.abreise_confirm        = None
        gs.abreise_score          = 0
        gs.abreise_step           = 0
        gs._abreise_card_spawned  = False
        gs.abreise_warning_popup  = None

        # Ressourcen
        gs.resources['geld']     = 5
        gs.resources['vorrat']   = 5
        gs.resources['reliquie'] = 5
        gs.resources['kultist']  = 0
        gs.resources['wissen']   = 0
        gs.resources['verdacht'] = 0
        gs.resources['kontakt']  = 0

        # Abreise-Button einblenden
        gs.tutorial_hide_abreise = False

        # Stuck-Zähler zurücksetzen
        self._abreise_spaces        = 0
        self._abreise_last_step_val = 0

        # Teil-1-Deck aufbauen (8 Optionen + Operation + Schließer)
        def _topt(name, inputs, outputs):
            return Card(CT_OPTION, name, inputs, outputs, uses=1)

        options = [
            _topt('Günstige Lieferung',   [('geld',    1, False)], [('vorrat',  2, False)]),
            _topt('Anwerbung',            [('geld',    1, False)], [('kultist', 2, False)]),
            _topt('Kultpredigt',          [('vorrat',  2, False)], [('kultist', 3, False)]),
            _topt('Ritualvorbereitungen', [('geld',    2, False)], [('kultist', 2, False), ('wissen', 2, False)]),
            _topt('Verborgene Gabe',      [('vorrat',  2, False)], [('reliquie', 1, False)]),
            _topt('Kultopfer',            [('kultist', 2, False)], [('reliquie', 1, False)]),
            _topt('Reichliches Kultopfer',[('kultist', 3, False)], [('reliquie', 2, False)]),
            _topt('Fundus auffüllen',     [('geld',    1, False)], [('vorrat',  1, False), ('kultist', 1, False)]),
        ]
        op_card = make_insert_card('tut_operation_start')
        _random.shuffle(options)
        gs.draw_pile = options[:4] + [op_card] + options[4:] + [make_schließer_card()]
        gs._cascade_draw()

    def _setup_post_abreise_section(self, gs):
        """Räumt das Spielfeld nach dem Sieg auf, damit die Bonus-Sektionen
        (Götteroptionen, Gefahren) auf einem sauberen Hintergrund laufen.
        Setzt Wissen hoch, damit Demo-Karten in den Bonus-Sektionen sichtbar
        sind (die persistenten Wissens-Restriktionen aus Teil 2 werden hier
        aufgehoben – die Bonus-Sektionen sind reine Konzept-Demos)."""
        gs.game_won = False
        gs.slots                = [None] * len(gs.slots)
        gs.flying_cards         = []
        gs.flying_resources     = []
        gs.draw_pile            = []
        gs.discard_pile         = []
        gs.weitere_optionen_pile    = []
        gs.unbenutzte_optionen_pile = []
        gs.storage_slots        = [None, None]
        gs.selection            = []
        gs.shuffle_state        = 'idle'
        gs.shuffle_t            = 0.0
        gs._shuffle_bucket      = []
        gs.pending_dual         = None
        gs._dual_queue          = []
        gs._folge_choices       = []
        gs.pending_folge_choice = None
        gs.weitere_viewing      = None
        gs.unbenutzte_viewing   = None
        gs.abreise_mode         = None
        gs.abreise_confirm      = None
        gs.abreise_warning_popup = None
        gs.tutorial_hide_abreise = True
        gs.tutorial_hide_weitere = True
        gs.tutorial_hide_unbenutzte = True
        gs.tutorial_hide_storage = True
        # Wissens-Restriktion aufheben, damit alle Demo-Karten direkt face-up
        # in den Slots erscheinen.
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        gs.resources['wissen']    = 20
        gs.trigger_slot_flips()

    def _clear_field_for_bonus(self, gs):
        """Spielfeld komplett leeren (für Bonus-Demos: Götteroptionen + Gefahren)."""
        gs.slots                = [None] * len(gs.slots)
        gs.flying_cards         = []
        gs.flying_resources     = []
        gs.draw_pile            = []
        gs.discard_pile         = []
        gs.weitere_optionen_pile    = []
        gs.unbenutzte_optionen_pile = []
        gs.selection            = []
        gs.shuffle_state        = 'idle'
        gs.shuffle_t            = 0.0
        gs._shuffle_bucket      = []
        gs.pending_dual         = None
        gs._dual_queue          = []
        gs._folge_choices       = []
        gs.pending_folge_choice = None
        gs.weitere_viewing      = None
        gs.unbenutzte_viewing   = None

    def _setup_god_demo(self, gs):
        """Spielfeld leeren, reichlich Geld geben, Geld-Gott auf Stufe 1
        einspielen. Da NUR die Gottkarte im Feld liegt (Nachzieh- und
        Ablagestapel sind leer), mischt das Spiel nach jeder Nutzung
        automatisch die nächste Stufe zurück ins Feld – so kann der Spieler
        den Gott Schritt für Schritt von Stufe 1 bis 5 hochnutzen.
        Kosten gesamt: 3+6+9+12+15 = 45 Geld."""
        from cards import make_divine_option_card
        self._clear_field_for_bonus(gs)
        for r in list(gs.god_levels):
            gs.god_levels[r] = 1
        gs.resources['geld']     = 60   # Puffer über den 45 Geld Gesamtkosten
        gs.resources['vorrat']   = 0
        gs.resources['kultist']  = 0
        gs.resources['reliquie'] = 0
        gs.resources['verdacht'] = 0
        gs.resources['kontakt']  = 0
        gs.resources['wissen']   = 20   # Top-Row sichtbar (Gott-Karte face-up)
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        gs.tutorial_no_danger = True    # Auto-Reshuffle darf keine Gefahr eskalieren
        god_card = make_divine_option_card('geld', 1)
        gs.draw_pile.insert(0, god_card)
        gs._cascade_draw()

    def _arm_god_lv5(self, gs):
        """Schritt 37 betreten: Merker zurücksetzen. Erst NACHDEM die Stufe-5-
        Karte im Feld erschienen ist, zählt ihr späteres Verschwinden als
        'verbraucht' (verhindert Fehlauslösung während des Einmischens)."""
        self._god_lv5_seen = False

    def _god_lv5_used(self, gs):
        """True, sobald die Stufe-5-Götteroption im Feld gesehen wurde und
        danach verschwunden ist (einmalig → beim Nutzen zerstört, kehrt nicht
        zurück). Bewusst UNABHÄNGIG vom Mischzustand: nach der letzten Nutzung
        ist das Feld leer, was das Auto-Reshuffle in eine Endlosschleife
        schickt (shuffle_state nie 'idle') – darauf darf die Bedingung nicht
        warten."""
        from config import CT_GOD
        if any(sp is not None and sp.card.card_type == CT_GOD for sp in gs.slots):
            self._god_lv5_seen = True
            return False
        if any(getattr(fc, 'card', None) is not None
               and fc.card.card_type == CT_GOD for fc in gs.flying_cards):
            return False
        return self._god_lv5_seen

    def _setup_danger_demo(self, gs):
        """Spielfeld leeren, 5 Geld geben, Gier Lv1 einspielen.
        Danach 11 1-Geld-Füllkarten in den Nachziehstapel legen, damit der
        Spieler die Gier durch die Slots schieben und beobachten kann –
        der Stapel wird aber leer, BEVOR die Gier am Ende durchgereicht
        werden könnte (kein Push-Off zur Ablage, kein Auto-Upgrade)."""
        from cards import make_danger_card, make_resource_card
        self._clear_field_for_bonus(gs)
        gs.resources['geld']     = 5
        gs.resources['vorrat']   = 0
        gs.resources['kultist']  = 0
        gs.resources['reliquie'] = 0
        gs.resources['verdacht'] = 0
        gs.resources['kontakt']  = 0
        gs.resources['wissen']   = 20   # Top-Row sichtbar, damit Gier face-up
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        danger = make_danger_card('geld', level=1)
        gs.draw_pile.insert(0, danger)
        # 11 Füllkarten: genau so viele, dass die Gier am Ende in Slot 11
        # landet und der Nachziehstapel leer ist – weiteres Drücken bewirkt
        # dann nichts mehr, die Gier wird nicht aus der Ablage geschoben.
        for _ in range(11):
            filler = make_resource_card('geld', infinite=False, amount=1)
            gs.draw_pile.append(filler)
        gs._cascade_draw()

    def _setup_enter_demo(self, gs):
        """Demo für den ENTER-Trick: Schließer ist im Slot zu sehen, der
        Nachziehstapel enthält nur noch wenige Karten – darunter eine
        tödliche Polizei (verdacht-Gefahr Lv1, immer tödlich). Ohne ENTER
        würde sie als nächste in die Slots wandern. Der Spieler soll ENTER
        drücken; durch tutorial_no_danger wird beim Reshuffle keine
        Gefahr ungewollt hochgelevelt."""
        from cards import make_danger_card, make_resource_card
        self._clear_field_for_bonus(gs)
        gs.resources['geld']     = 0
        gs.resources['vorrat']   = 0
        gs.resources['kultist']  = 0
        gs.resources['reliquie'] = 0
        gs.resources['verdacht'] = 0
        gs.resources['kontakt']  = 0
        gs.resources['wissen']   = 20
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        # Sicherstellen, dass der Reshuffle beim ENTER nichts hochlevelt
        gs.tutorial_no_danger = True
        # Vier harmlose Füllkarten als Slot-Inhalt, damit das Feld nicht
        # leer wirkt.
        for _ in range(4):
            gs.draw_pile.append(make_resource_card('geld', infinite=False, amount=1))
        # Tödliche Polizei (verdacht Lv1 – immer tödlich) als allerletzte
        # Karte im Stapel: bleibt zunächst im Nachziehstapel und ist daher
        # noch nicht im Feld zu sehen – würde aber als nächste rauskommen.
        gs.draw_pile.append(make_danger_card('verdacht', level=1))
        # Nur die vier Füller ins Feld kaskadieren; die Polizei bleibt als
        # einzige (noch unsichtbare) Bedrohung im Nachziehstapel.
        for _ in range(4):
            gs._cascade_draw()

    def _dismiss_stuck_popup(self):
        """Schließt das 'zu gierig'-Popup, nullt Reliquien und löst die
        Abreise-Karten-Erscheinung aus."""
        self._showing_stuck_popup = False
        self.gs.resources['reliquie'] = 0
        if self.gs.abreise_mode in ('packing', 'failed'):
            self.gs.abreise_mode = 'ready'
        self.gs._maybe_spawn_abreise_card()

    def request_new_game(self):
        """Spieler hat 'Neues Spiel' im Fork-Schritt gedrückt."""
        self._new_game_requested = True
        self._done = True

    # ── Steuerungsrechte ─────────────────────────────────────────────────────

    def allows_action(self, action):
        if self._showing_op_intro:
            return False
        if self._done:
            return True
        step = self._step
        # Teil 1
        if step <= 4:
            return False        # Begrüßung, Ressourcen, Nachzieh, Slots, Ablage
        if step == 5:           # Wahlkarte erklärt – nur lesen
            return False
        if step == 6:           # Wahlkarte: eine Hälfte anklicken
            return action == 'click'
        if step == 7:           # "Drücke LEERTASTE"
            return action == 'space'
        if step == 8:           # "Drücke ENTER"
            return action == 'enter'
        if step == 9:           # "Klicke eine Karte"
            return action == 'click'
        if step in (10, 11):    # Spacebar / Cycling-Popup
            return True
        if step == 12:          # Silent wait → freies Spiel
            return True
        if step == 13:          # Teil-1-Abschluss
            return False
        # Teil 2
        if step in (14, 15, 16, 17, 18, 19):
            return False        # Lehrschritte – Dismiss only
        if step == 20:          # 3 Kultisten sammeln + Klick auf Weitere
            if action == 'space' and self.gs.resources.get('kultist', 0) >= 3:
                return False    # Kein weiteres Schieben wenn 3 Kultisten schon da
            return action in ('space', 'click')
        if step == 21:          # Weitere-Viewing-Modal
            return True
        if step == 22:
            return False        # Pfeil/recyc-Erklärung
        if step == 23:
            return False        # Ungenutzt-Intro
        if step in (24, 25, 26, 27):
            return False        # Lehrschritte (Kontakte-Hinweis, Speicher-Intro, Wissen-Req, Bedienung)
        if step == 28:          # Kultopfer wartet auf Sichtbarwerden
            return action == 'space'
        if step == 29:          # Kultopfer speichern – keine Leertaste, sonst rutscht es raus
            return action == 'click'
        if step == 30:
            return True         # Spieler muss Speicher-Karte nutzen oder wegschieben
        if step == 31:
            return False        # Teil-2-/Teil-3-Übergang (Dismiss)
        if step == 32:
            return False        # Abreise-Einführung (Dismiss)
        if step in (33, 34):
            return True         # Freies Spiel: Abreise starten + durchspielen
        if step in (37, 38, 39, 41):
            return action in ('space', 'click')  # Interaktiv: Götteroption nutzen / Gier abwehren
        if step == 44:
            return action == 'enter'   # ENTER-Trick-Demo
        if 35 <= step <= 47:
            return False        # Bonus-Sektionen (Götteroptionen, Gefahren): nur Lesen
        return False

    # ── Interne Helpers ──────────────────────────────────────────────────────

    def _find_tut_op_rect(self):
        for rect, idx in self.renderer.slot_rects:
            sp = self.gs.slots[idx]
            if (sp is not None
                    and not sp.face_down
                    and sp.card.name == _TUT_OP_NAME):
                return rect
        return None

    def _run_on_enter(self, step):
        cb = step.get('on_enter')
        if cb is None:
            return
        if isinstance(cb, str):
            fn = getattr(self, cb, None)
            if fn:
                fn(self.gs)
        elif callable(cb):
            cb(self.gs)

    # ── Öffentliche API ──────────────────────────────────────────────────────

    def update(self, dt):
        if self._done:
            return

        # Abreise stuck-Erkennung: Schritt 32 (freies Spiel bis Sieg)
        if self._step == 34 and not self._stuck_popup_shown:
            gs = self.gs
            if (gs.abreise_mode in ('packing', 'failed')
                    and not gs._abreise_card_spawned):
                cur = gs.abreise_step
                if cur != self._abreise_last_step_val:
                    self._abreise_last_step_val = cur
                    self._abreise_spaces = 0
                if self._abreise_spaces > 10:
                    self._showing_stuck_popup = True
                    self._stuck_popup_shown   = True
                    return

        # Win-Timer: Schritt 32 wartet 5 Sekunden nach Sieg
        if self._step == 34 and not self._showing_stuck_popup:
            if self.gs.game_won:
                self._win_timer += dt
                if self._win_timer >= 5.0:
                    self._advance()
            return

        # Op-Intro-Interrupt nur während freies-Spiel-Phase Teil 1 (Schritt 9-10)
        if (not self._op_intro_shown
                and not self._showing_op_intro
                and self._step in (11, 12)):
            if self._find_tut_op_rect() is not None:
                self._showing_op_intro = True
                return

        if self._showing_op_intro:
            return

        if self._step >= len(self._steps):
            self._done = True
            return

        step = self._steps[self._step]
        cond = step.get('advance')

        if cond == 'dismiss':
            pass
        elif isinstance(cond, tuple) and cond[0] == 'dismiss_or':
            if cond[1](self.gs, self.ctx):
                self._advance()
        elif callable(cond):
            if cond(self.gs, self.ctx):
                self._advance()

    def _advance(self):
        # on_dismiss des aktuellen Schritts feuern, bevor wir weiterspringen
        if self._step < len(self._steps):
            cur = self._steps[self._step]
            cb = cur.get('on_dismiss')
            if cb is not None:
                if isinstance(cb, str):
                    fn = getattr(self, cb, None)
                    if fn:
                        fn(self.gs)
                elif callable(cb):
                    cb(self.gs)
        self._step += 1
        self.ctx['space_commit']  = False
        self.ctx['enter_pressed'] = False
        self._popup_hidden = False     # neuer Schritt → Popup wieder zeigen
        self._win_timer    = 0.0
        if self._step >= len(self._steps):
            self._done = True
            return
        self._run_on_enter(self._steps[self._step])

    def handle_event(self, event):
        if self._done:
            return False

        # Win-Timer (Schritt 32, game_won): ESC und R blockieren
        if self._step == 34 and self.gs.game_won:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_r):
                return True

        if self._showing_stuck_popup:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                    self._dismiss_stuck_popup()
                    return True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._dismiss_stuck_popup()
                return True
            return True  # alle anderen Events während des Stuck-Popups konsumieren

        if self._showing_op_intro:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                    self._showing_op_intro = False
                    self._op_intro_shown   = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._showing_op_intro = False
                self._op_intro_shown   = True
            return True

        if self._step >= len(self._steps):
            return False

        step = self._steps[self._step]
        cond = step.get('advance')
        is_dismiss = (cond == 'dismiss'
                      or (isinstance(cond, tuple) and cond[0] == 'dismiss_or'))

        # "Neues Spiel"-Button im Fork-Schritt (step 33)
        if self._step == 35:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if (self._new_game_btn_rect is not None
                        and self._new_game_btn_rect.collidepoint(event.pos)):
                    self.request_new_game()
                    return True

        if is_dismiss:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._advance()
                    return True
            return False

        # popup_dismissible: Leertaste/Enter blendet nur die Textbox aus,
        # ohne den Schritt zu beenden. Das Event wird konsumiert, sodass
        # die Spielsteuerung dahinter es NICHT mitbekommt (für die Auswahl
        # in Weitere/Unbenutzt ist das wichtig, sonst würde die erste
        # Leertaste den Auswahlvorgang sofort weiterschalten).
        if step.get('popup_dismissible') and not self._popup_hidden:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self._popup_hidden = True
                    return True
        return False

    def notify_enter(self):
        self.ctx['enter_pressed'] = True

    def notify_space_commit(self):
        self.ctx['space_commit'] = True
        if (not self._done
                and self._step == 34
                and not self.gs._abreise_card_spawned
                and not self._showing_stuck_popup
                and not self._stuck_popup_shown):
            self._abreise_spaces += 1

    def is_done(self):
        return self._done

    # ── Zeichnen ─────────────────────────────────────────────────────────────

    def draw(self, screen, fonts):
        if self._done:
            return

        t = pygame.time.get_ticks() / 1000.0

        # Ambient-Highlight der Erstes-Ritual-Karte während freies-Spiel Teil 1
        if self._step in (11, 12) and not self._op_intro_shown:
            op_rect = self._find_tut_op_rect()
            if op_rect is not None:
                self._draw_highlight(screen, op_rect, (255, 200, 50), t, pulse=True)

        if self._showing_stuck_popup:
            self._draw_popup(screen, self.STUCK_TEXT, self.STUCK_HINT, fonts)
            return

        if self._showing_op_intro:
            self._draw_popup(screen, self.OP_INTRO_TEXT, self.OP_INTRO_HINT, fonts)
            return

        if self._step >= len(self._steps):
            return

        step = self._steps[self._step]
        if step.get('silent'):
            return

        hl = step.get('highlight')
        if hl == 'draw_pile':
            self._draw_highlight(screen,
                pygame.Rect(DRAW_X, DRAW_Y, CARD_W, CARD_H), (100, 200, 255), t)
        elif hl == 'discard_pile':
            self._draw_highlight(screen,
                pygame.Rect(DISC_X, DISC_Y, CARD_W, CARD_H), (100, 200, 255), t)
        elif hl == 'slots_all':
            for rect, _ in self.renderer.slot_rects:
                self._draw_highlight(screen, rect, (100, 200, 255), t)
        elif hl == 'resource_cards':
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_RESOURCE):
                    self._draw_highlight(screen, rect, (100, 200, 255), t)
        elif hl == 'infinite_resource':
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_RESOURCE
                        and getattr(sp.card, 'infinite', False)):
                    self._draw_highlight(screen, rect, (100, 200, 255), t)
        elif hl == 'first_option':
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_OPTION
                        and not getattr(sp.card, 'passiv', False)
                        and sp.card.name != _TUT_OP_NAME):
                    self._draw_highlight(screen, rect, (100, 200, 255), t)
                    break
        elif hl == 'choice_card':
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_CHOICE):
                    self._draw_highlight(screen, rect, (255, 200, 50), t, pulse=True)
        elif hl == 'weitere_pile':
            self._draw_highlight(screen,
                pygame.Rect(WEITERE_X, WEITERE_Y, CARD_W, CARD_H), (100, 200, 255), t)
        elif hl == 'unbenutzt_pile':
            self._draw_highlight(screen,
                pygame.Rect(UNBENUTZT_X, UNBENUTZT_Y, CARD_W, CARD_H), (100, 200, 255), t)
        elif hl == 'storage':
            for entry in self.renderer.storage_slot_rects:
                self._draw_highlight(screen, entry[1], (100, 200, 255), t)
        elif hl == 'resources_hud':
            from config import (RESOURCE_BAR_X, RESOURCE_BAR_Y,
                                RESOURCE_BAR_SPACING, RES_ORDER)
            n      = len(RES_ORDER)
            pad_x  = 12
            bar_x  = RESOURCE_BAR_X - pad_x
            bar_y  = RESOURCE_BAR_Y + 20
            bar_w  = n * RESOURCE_BAR_SPACING + pad_x
            bar_h  = 230
            self._draw_highlight(screen,
                pygame.Rect(bar_x, bar_y, bar_w, bar_h), (100, 200, 255), t)
        elif hl == 'god_card':
            from config import CT_GOD
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_GOD):
                    self._draw_highlight(screen, rect, (255, 200, 50), t, pulse=True)
        elif hl == 'danger_card':
            from config import CT_DANGER
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None
                        and not sp.face_down
                        and sp.card.card_type == CT_DANGER):
                    self._draw_highlight(screen, rect, (255, 90, 90), t, pulse=True)

        self._new_game_btn_rect = None
        if step.get('text') and not self._popup_hidden:
            popup_rect = self._draw_popup(screen, step['text'], step.get('hint', ''), fonts)
            if self._step == 35 and popup_rect:
                btn_w, btn_h = 220, 44
                btn_x = popup_rect.centerx - btn_w // 2
                btn_y = popup_rect.bottom + 14
                btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
                self._new_game_btn_rect = btn_rect
                pygame.draw.rect(screen, (45, 100, 55), btn_rect, border_radius=8)
                pygame.draw.rect(screen, (90, 190, 100), btn_rect, 2, border_radius=8)
                lbl = fonts['label'].render(T('tut_new_game_btn'), True, (200, 240, 205))
                screen.blit(lbl, (btn_rect.centerx - lbl.get_width() // 2,
                                  btn_rect.centery - lbl.get_height() // 2))

    def _draw_highlight(self, screen, rect, color, t, pulse=False):
        pad = 5
        r = pygame.Rect(rect.x - pad, rect.y - pad,
                        rect.w + pad * 2, rect.h + pad * 2)
        alpha = int(140 + 80 * math.sin(t * (3.0 if pulse else 2.5)))
        surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(surf, (*color, alpha),
                         pygame.Rect(0, 0, r.w, r.h), 4, border_radius=10)
        screen.blit(surf, (r.x, r.y))

    def _draw_popup(self, screen, text, hint, fonts):
        font   = fonts.get('tutorial_big', fonts['big'])
        max_w  = min(1200, WIDTH - 80)
        pad    = 40

        raw_lines = text.split('\n')
        wrapped   = []
        for raw in raw_lines:
            if not raw.strip():
                wrapped.append('')
                continue
            words = raw.split(' ')
            cur   = ''
            for w in words:
                test = (cur + ' ' + w).strip()
                if font.size(test)[0] > max_w:
                    if cur:
                        wrapped.append(cur)
                    cur = w
                else:
                    cur = test
            if cur:
                wrapped.append(cur)

        line_h = font.get_height() + 6
        box_w  = max_w + pad * 2
        n_content = sum(1 for l in wrapped if l)
        n_blank   = sum(1 for l in wrapped if not l)
        hint_h    = line_h if hint else 0
        box_h = (n_content * line_h
                 + n_blank * (line_h // 2)
                 + hint_h + 10
                 + pad * 2)

        bx = DISC_X - box_w - 10
        by = (HEIGHT - box_h) // 2 - 50

        bg_surf = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        bg_surf.fill((28, 22, 40, 248))
        screen.blit(bg_surf, (bx, by))
        pygame.draw.rect(screen, (160, 140, 200),
                         pygame.Rect(bx, by, box_w, box_h), 2, border_radius=12)

        y = by + pad
        for line in wrapped:
            if not line:
                y += line_h // 2
                continue
            surf = font.render(line, True, TEXT_LIGHT)
            screen.blit(surf, (bx + pad, y))
            y += line_h

        if hint:
            y += 8
            hs = fonts['label'].render(hint, True, TEXT_DIM)
            screen.blit(hs, (bx + box_w - hs.get_width() - pad, y))

        return pygame.Rect(bx, by, box_w, box_h)
