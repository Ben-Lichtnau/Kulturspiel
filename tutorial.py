"""Tutorial-Controller: Einführungs-Tutorial (alle Kapitel)."""

import math
import pygame
from lang import T

from config import (
    WIDTH, HEIGHT,
    TEXT_LIGHT, TEXT_DIM,
    DRAW_X, DRAW_Y, DISC_X, DISC_Y, CARD_W, CARD_H,
    CT_OPTION, CT_RESOURCE, CT_CHOICE,
    WEITERE_X, WEITERE_Y, ARCHIV_X, ARCHIV_Y,
    STORE_X, STORE_Y,
    SLOT_WISSEN_THRESHOLDS,
    TUT_BOX_TOP, TUT_BOX_BOTTOM,
    TUT_HIDE_BONUS_CHAPTERS,
)
from carddata import WUNDE_HEIL_VORRAT

_TUT_OP_NAME = 'Erstes Ritual'

# Kapitel: (Einsprung-Schritt-ID, Sprachschlüssel der Beschriftung). IDs statt
# Zahlen, damit ein eingeschobener Schritt nicht jedes Kapitel verschiebt.
# Kapitelauswahl (kulturspiel.run_tutorial_chapter_select) und Reiter
# (renderer.draw_tutorial_menu) lesen beide von hier.
_ALL_CHAPTERS = [
    ('begruessung',   'tut_kap1'),
    ('kk_intro',      'tut_kap_karten'),
    ('t2_setup',      'tut_kap2'),
    ('flucht_intro',  'tut_kap3'),
    ('goetter_intro', 'tut_kap4'),      # Bonus
    ('gefahr_intro',  'tut_kap5'),      # Bonus
]

# Schritte der beiden Bonuskapitel – inklusive der Weiche 'fork', die ohne sie
# nichts mehr anzubieten hätte. Sind sie ausgeblendet, hängen die beiden
# Lesetafeln direkt an der Flucht: das Tutorial endet dort regulär.
BONUS_STEP_IDS = frozenset((
    'fork',
    'goetter_intro', 'gott_lv1', 'gott_lv2_4', 'gott_lv5',
    'gefahr_intro', 'gefahr_abwehr', 'gefahr_stufen', 'gefahr_pfade',
    'gefahr_enter', 'gefahr_langfristig', 'gefahr_verdacht',
    'kaskade_wunde', 'kaskade_schwaeche',
))

_CHAPTERS = _ALL_CHAPTERS[:4] if TUT_HIDE_BONUS_CHAPTERS else _ALL_CHAPTERS
CHAPTER_IDS        = [cid for cid, _ in _CHAPTERS]
CHAPTER_LABEL_KEYS = [key for _, key in _CHAPTERS]

# advance-Werte je Schritt:
#   'dismiss'                → nur Space/Enter beendet den Schritt
#   ('dismiss_or', callable) → Space/Enter ODER Bedingung
#   callable                 → nur Bedingung (kein manueller Dismiss)
# Optionale Schritt-Felder:
#   id         (str)           → Name des Schritts; EINZIGE Art, einen Schritt
#                                anzusprechen (Kapitelsprung, Sonderlogik).
#                                Reihenfolge und Zahl der Schritte dürfen sich
#                                dadurch ändern, ohne dass Code nachgezogen
#                                werden muss.
#   allow                      → welche Spielaktionen der Schritt durchlässt
#                                (s. allows_action): fehlt = gar keine,
#                                'all' = alle, Tupel = genau diese,
#                                callable(gs, action) = Sonderfall.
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

        # Schriftgrade der Textbox – einmal gebaut, s. _popup_fonts.
        self._popup_font_cache = None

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
        if TUT_HIDE_BONUS_CHAPTERS:
            self._steps = [s for s in self._steps
                           if s.get('id') not in BONUS_STEP_IDS]
        self._index = {s['id']: i for i, s in enumerate(self._steps) if s.get('id')}
        if start_step:
            self.jump_to_step(start_step)

    def _resolve(self, step):
        """Schritt-ID oder Index → Index. Unbekannte ID = Anfang (nie Absturz)."""
        if isinstance(step, str):
            return self._index.get(step, 0)
        return step

    def _at(self, *ids):
        """True, wenn der aktuelle Schritt einer der genannten ist."""
        cur = self._steps[self._step].get('id') if self._step < len(self._steps) else None
        return cur in ids

    def jump_to_step(self, n):
        n = self._resolve(n)
        self._step         = n
        self._popup_hidden = False
        self._win_timer    = 0.0
        self.ctx['space_commit']  = False
        self.ctx['enter_pressed'] = False
        if n < len(self._steps):
            self._run_on_enter(self._steps[n])

    # ── Schritt-Definitionen ─────────────────────────────────────────────────

    def _build_steps(self):
        # Lokal wie die übrigen Spielmodul-Importe hier: der Controller wird
        # erst zur Laufzeit gebaut, und der Tauschpreis soll aus derselben
        # Quelle kommen wie Kosten und Preisschild.
        from gamestate import GameState
        return [
            # ── Kapitel 1: Grundlagen ────────────────────────────────────────
            {'id':        'begruessung',
             'text':      T('tut_s0_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'ressourcen',
             'text':      T('tut_s1_text'),
             'highlight': 'resources_hud',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'nachzieh',
             'text':      T('tut_s2_text'),
             'highlight': 'draw_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'slots',
             'text':      T('tut_s3_text'),
             'highlight': 'slots_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'ablage',
             'text':      T('tut_s4_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # Wahlkarten (ct_choice) erklären + Demo-Karte einspielen
            {'id':        'wahlkarte',
             'text':      T('tut_s_choice1_text'),
             'highlight': 'choice_card',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_choice'},

            # INTERAKTIV: eine Hälfte der Wahlkarte wählen. Bedingung OHNE
            # face_down-Check: eine noch flippende Wahlkarte ist weiterhin
            # CT_CHOICE → kein vorzeitiges Advancen, erst beim Auflösen.
            {'id':        'wahlkarte_klick',
             'text':      T('tut_s_choice2_text'),
             'highlight': 'choice_card',
             'allow':     ('click',),
             'advance': lambda gs, ctx: not any(
                 sp is not None and sp.card.card_type == CT_CHOICE
                 for sp in gs.slots),
             'hint':      T('tut_hint_choice_klick')},

            # LEERTASTE üben, bis der Schließer auftaucht
            {'id':        'leertaste',
             'text':      T('tut_s5_text'),
             'highlight': 'draw_pile',
             'allow':     ('space',),
             'advance': lambda gs, ctx: any(
                 sp is not None and not sp.face_down
                 and getattr(sp.card, 'schließer', False)
                 for sp in gs.slots),
             'hint':      T('tut_hint_karten_ziehen')},

            {'id':        'enter',
             'text':      T('tut_s6_text'),
             'highlight': 'draw_pile',
             'allow':     ('enter',),
             'advance':   lambda gs, ctx: ctx.get('enter_pressed'),
             'hint':      T('tut_hint_runde_beenden')},

            {'id':        'option_waehlen',
             'text':      T('tut_s7_text'),
             'highlight': 'first_option',
             'allow':     ('click',),
             'advance':   lambda gs, ctx: bool(gs.selection),
             'hint':      T('tut_hint_op_klick')},

            {'id':        'zug_bestaetigen',
             'text':      T('tut_s8_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   lambda gs, ctx: ctx.get('space_commit'),
             'hint':      T('tut_hint_zug_best')},

            {'id':        'freies_spiel',
             'text':      T('tut_s9_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_schliessen')},

            # Stilles Warten auf 2 Reliquien
            {'id':        'warte_reliquien',
             'silent':    True,
             'allow':     'all',
             'advance':   lambda gs, ctx: gs.resources.get('reliquie', 0) >= 2},

            {'id':        'teil1_ende',
             'text':      T('tut_s11_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_kartenkunde')},

            # ── Kapitel 2: Kartenkunde ───────────────────────────────────────
            # Leeres Feld, je Schritt eine Demokarte für genau ein Element der
            # Kartenanatomie. Nur die letzten beiden Schritte sind interaktiv.
            {'id':        'kk_intro',
             'text':      T('tut_kk_intro_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_setup'},

            {'id':        'kk_edukt',
             'text':      T('tut_kk_edukt_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'kk_recyc',
             'text':      T('tut_kk_recyc_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_recyc'},

            {'id':        'kk_mittellinie',
             'text':      T('tut_kk_mittellinie_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_mittellinie'},

            # Wissen steigt → der rote Ring schließt sich vor den Augen des
            # Spielers. Dafür ein eigener Schritt statt einer Textzeile mehr.
            {'id':        'kk_wissen',
             'text':      T('tut_kk_wissen_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_wissen_erfuellen'},

            {'id':        'kk_ausgaenge',
             'text':      T('tut_kk_ausgaenge_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_ausgaenge'},

            {'id':        'kk_chips',
             'text':      T('tut_kk_chips_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'kk_zuege',
             'text':      T('tut_kk_zuege_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_zuege'},

            {'id':        'kk_effekte',
             'text':      T('tut_kk_effekte_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_effekte'},

            {'id':        'kk_dual',
             'text':      T('tut_kk_dual_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_kk_dual'},

            # INTERAKTIV: Tauschgriff. Der Schritt startet mit GENAU dem
            # Tauschpreis an Kontakten (_kk_tausch), „Kontakte weg" ist damit
            # ein sicheres Zeichen für den Tausch. Beides hängt an
            # GameState.SWAP_KONTAKT_KOSTEN – ein anderer Preis darf das
            # Kapitel nicht in einen unlösbaren Schritt verwandeln.
            {'id':        'kk_tausch',
             'text':      T('tut_kk_tausch_text', k=GameState.SWAP_KONTAKT_KOSTEN),
             'highlight': None,
             'allow':     ('click',),
             'advance': lambda gs, ctx: (gs.resources.get('kontakt', 0)
                                         < gs.SWAP_KONTAKT_KOSTEN),
             'hint':      T('tut_hint_tausch_klick'),
             'on_enter':  '_kk_tausch'},

            # INTERAKTIV: Jobkarte wählen. WahlWirdZu ersetzt sie in-place, der
            # Kartenname wechselt also auf den gewählten Beruf.
            # Sie trägt KEIN zuege_N, läuft also über die normale Auswahl:
            # Klick allein reicht nicht, die Leertaste muss den Zug bestätigen.
            {'id':        'kk_job',
             'text':      T('tut_kk_job_text'),
             'highlight': 'demo_cards_all',
             'allow':     ('click', 'space'),
             'advance': lambda gs, ctx: not any(
                 sp is not None and sp.card.name == 'Mein täglich Brot?'
                 for sp in gs.slots),
             'hint':      T('tut_hint_job_klick'),
             'on_enter':  '_kk_job'},

            {'id':        'kk_ende',
             'text':      T('tut_kk_ende_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_teil2')},

            # ── Kapitel 3: Ressourcen & Speicher ─────────────────────────────
            {'id':        't2_setup',
             'text':      T('tut_s12_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_rebuild_for_teil2'},

            {'id':        't2_res_normal',
             'text':      T('tut_s13_text'),
             'highlight': 'resource_cards',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_normal_resource'},

            {'id':        't2_res_infinite',
             'text':      T('tut_s15_text'),
             'highlight': 'infinite_resource',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_demo_infinite_resource'},

            {'id':        't2_weitere',
             'text':      T('tut_s16_text'),
             'highlight': 'weitere_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_weitere'},

            {'id':        't2_kultisten',
             'text':      T('tut_s17_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # Klick auf die Ferne Zukunft; Leertaste nur, solange die Kultisten
            # noch fehlen (sonst schöbe man den bezahlten Blick weg).
            {'id':        't2_weitere_klick',
             'text':      T('tut_s18_text'),
             'highlight': 'weitere_pile',
             'allow': lambda gs, action: (
                 action == 'click'
                 or (action == 'space'
                     and gs.resources.get('kultist', 0) < gs.FERNE_BLICK_KULTISTEN)),
             'advance':   lambda gs, ctx: gs.weitere_viewing is not None,
             'hint':      T('tut_hint_weitere_schieben')},

            {'id':        't2_weitere_blick',
             'text':      T('tut_s19_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   lambda gs, ctx: gs.weitere_viewing is None,
             'popup_dismissible': True,
             'hint':      T('tut_hint_popup_blendet')},

            {'id':        't2_nach_blick',
             'text':      T('tut_s20_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        't2_archiv',
             'text':      T('tut_s21_text'),
             'highlight': 'archiv_pile_hl',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_archiv'},

            {'id':        't2_archiv_kontakt',
             'text':      T('tut_s22_text'),
             'highlight': 'archiv_pile_hl',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # INTERAKTIV: das Archiv einmal wirklich öffnen (Setup füllt es).
            {'id':        't2_archiv_demo',
             'text':      T('tut_archiv_demo_text'),
             'highlight': 'archiv_pile_hl',
             'allow':     ('click',),
             'advance':   lambda gs, ctx: gs.archiv_viewing is not None,
             'hint':      T('tut_hint_archiv_klick'),
             'on_enter':  '_setup_archiv_demo'},

            {'id':        't2_archiv_overlay',
             'text':      T('tut_archiv_overlay_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   lambda gs, ctx: gs.archiv_viewing is None,
             'popup_dismissible': True,
             'hint':      T('tut_hint_archiv_waehlen')},

            # INTERAKTIV: die echte Rundenende-Wahl der Fernen Zukunft. Sie ist
            # im Tutorial sonst abgeschaltet (tutorial_no_ferne_wahl).
            {'id':        't2_ferne_intro',
             'text':      T('tut_ferne_wahl_intro_text'),
             'highlight': 'draw_pile',
             'allow':     ('enter',),
             'advance':   lambda gs, ctx: gs.ferne_wahl is not None,
             'hint':      T('tut_hint_enter_rundenende'),
             'on_enter':  '_setup_ferne_wahl_demo'},

            {'id':        't2_ferne_overlay',
             'text':      T('tut_ferne_wahl_overlay_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   lambda gs, ctx: gs.ferne_wahl is None,
             'popup_dismissible': True,
             'hint':      T('tut_hint_ferne_waehlen')},

            {'id':        't2_speicher',
             'text':      T('tut_s23_text'),
             'highlight': 'storage',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_reveal_storage'},

            {'id':        't2_wissen_req',
             'text':      T('tut_s24_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_activate_real_thresholds'},

            {'id':        't2_speicher_bedienung',
             'text':      T('tut_s25_text'),
             'highlight': 'storage',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        't2_kultopfer_warten',
             'text':      T('tut_s26_text'),
             'highlight': None,
             'allow':     ('space',),
             'advance': lambda gs, ctx: any(
                 sp is not None and not sp.face_down
                 and sp.card.name == 'Großes Kultopfer'
                 for sp in gs.slots),
             'hint':      T('tut_hint_weiterschieben'),
             'on_enter':  '_setup_kultopfer_demo'},

            # Keine Leertaste: sonst rutscht das Kultopfer wieder heraus.
            {'id':        't2_kultopfer_speichern',
             'text':      T('tut_s27_text'),
             'highlight': 'storage',
             'allow':     ('click',),
             'advance': lambda gs, ctx: any(
                 s is not None and s.card.name == 'Großes Kultopfer'
                 for s in gs.storage_slots),
             'hint':      T('tut_hint_kultopfer')},

            {'id':        't2_speicher_leeren',
             'text':      T('tut_s28_text'),
             'highlight': 'storage',
             'allow':     'all',
             'advance':   lambda gs, ctx: all(s is None for s in gs.storage_slots),
             'hint':      T('tut_hint_karte_nutzen')},

            {'id':        't2_ende',
             'text':      T('tut_s29_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_teil3')},

            # ── Kapitel 4: Die Flucht ────────────────────────────────────────
            {'id':        'flucht_intro',
             'text':      T('tut_s30_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_abreise_section'},

            {'id':        'flucht_start',
             'text':      T('tut_s31_text'),
             'highlight': None,
             'allow':     'all',
             'advance':   lambda gs, ctx: gs.abreise_mode == 'packing',
             'popup_dismissible': True,
             'hint':      T('tut_hint_abreise')},

            # Freies Spiel bis zum Sieg
            {'id':        'flucht_frei',
             'silent':    True,
             'allow':     'all',
             'advance':   'game_won_delayed'},

            # ── Kapitel 5: Götteroptionen ────────────────────────────────────
            {'id':        'fork',
             'text':      T('tut_s33_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_fortsetzen')},

            {'id':        'goetter_intro',
             'text':      T('tut_s34_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_post_abreise_section'},

            # INTERAKTIV: Stufe 1 (besonders: kein Umlauf) nutzen
            {'id':        'gott_lv1',
             'text':      T('tut_s35_text'),
             'highlight': 'god_card',
             'allow':     ('space', 'click'),
             'advance':   lambda gs, ctx: gs.god_levels.get('geld', 1) >= 2,
             'hint':      T('tut_hint_gott_klick'),
             'on_enter':  '_setup_god_demo'},

            # INTERAKTIV: Stufen 2–4 (normal: Umlauf) bis Stufe 5 steigern
            {'id':        'gott_lv2_4',
             'text':      T('tut_s36_text'),
             'highlight': 'god_card',
             'allow':     ('space', 'click'),
             'advance':   lambda gs, ctx: gs.god_levels.get('geld', 1) >= 5,
             'hint':      T('tut_hint_gott_steigern')},

            # INTERAKTIV: Stufe 5 (besonders: einmalig) beschwören
            {'id':        'gott_lv5',
             'text':      T('tut_s37_text'),
             'highlight': 'god_card',
             'allow':     ('space', 'click'),
             'advance':   lambda gs, ctx: self._god_lv5_used(gs),
             'hint':      T('tut_hint_gott_klick'),
             'on_enter':  '_arm_god_lv5'},

            # ── Kapitel 6: Gefahren ──────────────────────────────────────────
            {'id':        'gefahr_intro',
             'text':      T('tut_s38_text'),
             'highlight': 'danger_card',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_danger_demo'},

            # INTERAKTIV: Gier abwehren
            {'id':        'gefahr_abwehr',
             'text':      T('tut_s39_text'),
             'highlight': 'danger_card',
             'allow':     ('space', 'click'),
             'advance':   lambda gs, ctx: gs.resources.get('geld', 0) < 5,
             'hint':      T('tut_hint_gier_klick')},

            {'id':        'gefahr_stufen',
             'text':      T('tut_s40_text'),
             'highlight': 'discard_pile',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'gefahr_pfade',
             'text':      T('tut_s41_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'gefahr_enter',
             'text':      T('tut_s42_text'),
             'highlight': 'draw_pile',
             'allow':     ('enter',),
             'advance':   lambda gs, ctx: ctx.get('enter_pressed'),
             'hint':      T('tut_hint_enter_demo'),
             'on_enter':  '_setup_enter_demo'},

            {'id':        'gefahr_langfristig',
             'text':      T('tut_s43_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # Die Polizei tötet in beiden Kampagnen erst auf Stufe 5 – es gibt
            # deshalb nur noch eine Fassung dieses Textes.
            {'id':        'gefahr_verdacht',
             'text':      T('tut_s44_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            # INTERAKTIV: Wunde auskurieren (den Vorrat dafür gibt das Setup)
            {'id':        'kaskade_wunde',
             'text':      T('tut_wunde_text', n=WUNDE_HEIL_VORRAT),
             'highlight': 'wunde_card',
             'allow':     ('click',),
             'advance':   lambda gs, ctx: not gs._wunden_im_spiel(),
             'hint':      T('tut_hint_wunde_heilen'),
             'on_enter':  '_setup_wunden_demo'},

            {'id':        'kaskade_schwaeche',
             'text':      T('tut_schwaeche_text'),
             'highlight': 'demo_cards_all',
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_schwaeche_demo'},

            # ── Lesetafel: alles, was das Tutorial nur nennt ─────────────────
            {'id':        'lesetafel_1',
             'text':      T('tut_lesetafel1_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter'),
             'on_enter':  '_setup_lesetafel'},

            {'id':        'lesetafel_2',
             'text':      T('tut_lesetafel2_text'),
             'highlight': None,
             'advance':   'dismiss',
             'hint':      T('tut_hint_weiter')},

            {'id':        'schluss',
             'text':      T('tut_s45_text'),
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
        """Spielt die Demo-WAHLKARTE (Paar 0 aus TUTORIAL_CHOICE_PAIRS) oben auf
        den Nachziehstapel und kaskadiert sie ins (noch leere) Feld – die erste
        Karte, die der Spieler kennenlernt. Klickt er später eine Hälfte, wird
        daraus die echte Option.

        Der Rest des Startdecks besteht ebenfalls aus Wahlkarten (s.
        gamestate._init_tutorial_deck): eine einzelne Wahlkarte zwischen lauter
        Einzeloptionen sähe aus wie eine Ausnahme, dabei ist sie die Regel."""
        from cards import make_tutorial_choice
        gs.draw_pile.insert(0, make_tutorial_choice(0))
        gs._cascade_draw()

    # ── Kapitel 2: Kartenkunde ───────────────────────────────────────────────
    #
    # Alle Karten dieses Kapitels sind Anschauungsmaterial: sie liegen offen im
    # Feld und werden (bis auf die letzten beiden Schritte) nie benutzt. Jeder
    # Schritt räumt vorher ab, damit immer nur das im Feld liegt, wovon der Text
    # gerade spricht.

    def _kk_karten(self, gs, *karten):
        """Feld leeren und genau diese Karten hineinlegen. Sie kommen über den
        Nachziehstapel herein, damit Einlauf und Flip exakt so laufen wie im
        echten Spiel."""
        self._clear_field_for_bonus(gs)
        gs.draw_pile = list(karten)
        for _ in karten:
            gs._cascade_draw()

    def _kk_setup(self, gs):
        """Kapitelstart: aufgeräumtes Feld, ruhige Ressourcenlage, eine ganz
        gewöhnliche Optionskarte. Die Wissensschwellen der Slots bleiben aus –
        hier geht es um die Karte selbst, nicht um verdeckte Reihen."""
        from cards import Card
        gs.schutz_info_sprite     = None
        gs.tutorial_no_danger     = True
        gs.tutorial_hide_storage  = True
        gs.tutorial_hide_weitere  = True
        gs.tutorial_hide_archiv   = True
        gs.tutorial_hide_abreise  = True
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        gs.resources.update({'geld': 8, 'vorrat': 8, 'kultist': 4, 'wissen': 6,
                             'kontakt': 0, 'verdacht': 0, 'reliquie': 0})
        self._kk_karten(gs, Card(
            CT_OPTION, 'Ritualvorbereitungen',
            [('geld', 2, False)],
            [('kultist', 2, False), ('wissen', 2, False)], uses=1))

    def _kk_recyc(self, gs):
        """Zwei Karten mit Recycling-Kreisen: einmal im Edukt (die Ressource
        kommt als Karte zurück), einmal im Produkt (auf sie muss man warten)."""
        from cards import Card
        self._kk_karten(
            gs,
            Card(CT_OPTION, 'Leihgabe',
                 [('vorrat', 2, True)], [('kontakt', 2, False)], uses=1),
            Card(CT_OPTION, 'Abschrift',
                 [('geld', 2, False)], [('wissen', 2, True)], uses=1))

    def _kk_mittellinie(self, gs):
        """Karte mit Wissens-VORAUSSETZUNG. Wissen steht bewusst zu niedrig –
        der Ring auf der Mittellinie ist rot, die Karte gesperrt."""
        from cards import Card
        gs.resources['wissen'] = 1
        self._kk_karten(gs, Card(
            CT_OPTION, 'Verbotene Handschrift',
            [('wissen', 3, 'req'), ('geld', 2, False)],
            [('reliquie', 1, False)], uses=1))

    def _kk_wissen_erfuellen(self, gs):
        """Dieselbe Karte, nur mehr Wissen: der Ring schließt sich sichtbar.
        Räumt deshalb NICHT ab."""
        gs.resources['wissen'] = 5

    def _kk_ausgaenge(self, gs):
        """Drei Karten, drei Ausgangspaare: gewöhnliche Option (Ablage /
        Archiv), Umlaufkarte (immer Ablage) und einmalige Karte (zerstört).
        Das vierte Symbol – ERSETZT – trägt die Jobkarte am Kapitelende."""
        from cards import Card
        self._kk_karten(
            gs,
            Card(CT_OPTION, 'Marktstand',
                 [('geld', 1, False)], [('vorrat', 2, False)], uses=1),
            Card(CT_OPTION, 'Wachhabender Bruder',
                 [('vorrat', 1, False)], [('kultist', 1, False)], uses=1,
                 flags={'bleibt_im_umlauf'}),
            # 7 Vorrat für 1 Reliquie = Edge 1,10, also der reguläre
            # Reliquienkurs. Die Karten dieses Kapitels werden gelesen, nicht
            # gespielt – sie dürfen deshalb keine Fantasiepreise zeigen.
            Card(CT_OPTION, 'Letzte Rücklage',
                 [('vorrat', 7, False)], [('reliquie', 1, False)], uses=1,
                 flags={'einmalig'}))

    def _kk_zuege(self, gs):
        """Karte, die drei Züge kostet – die Effektzeile unten nennt die Zahl."""
        from cards import Card
        self._kk_karten(gs, Card(
            CT_OPTION, 'Wochenlange Vorarbeit',
            [('geld', 1, False)], [('wissen', 3, False)], uses=1,
            flags={'zuege_3'}))

    def _kk_effekte(self, gs):
        """Die Tutorial-Operation: ihre Folgekarten stehen als Effektzeile
        unten auf der Karte – und deren Kartennamen sind hoverbar
        (Projektionskette)."""
        from cards import make_insert_card
        self._kk_karten(gs, make_insert_card('tut_operation_start'))

    def _kk_dual(self, gs):
        """Zwei Doppelressourcen: eine gewöhnliche (frei aufteilbare Zahlung)
        und eine mit Schwellenseite (besitzen statt zahlen).

        Mengen nach der MIN-Regel gerechnet (der Spieler zahlt in der
        billigeren Seite), damit beide auf dem regulären Reliquienkurs liegen:
        5 × min(Geld, Kontakt) = 5 → Edge 1,00 ·
        7 × min(Schwelle, Vorrat) = 4,55 → Edge 1,10."""
        from cards import Card
        self._kk_karten(
            gs,
            Card(CT_OPTION, 'Schutzgeld',
                 [(('geld', 'kontakt'), 5, False)],
                 [('reliquie', 1, False)], uses=1),
            Card(CT_OPTION, 'Aus dem Gedächtnis',
                 [(('wissensschwelle', 'vorrat'), 7, False)],
                 [('reliquie', 1, False)], uses=1))

    def _kk_tausch(self, gs):
        """Volles Feld + genau EIN Tauschpreis an Kontakten: der Spieler soll
        einen Tauschgriff ziehen. Die Karten sind absichtlich verschieden,
        damit man den Tausch auch sieht."""
        from cards import Card
        namen = [('Botengang',   'geld',     2), ('Feldarbeit',  'vorrat',  3),
                 ('Almosenkorb', 'vorrat',   2), ('Nachtwache',  'wissen',  2),
                 ('Bittgang',    'kontakt',  2), ('Anwerbung',   'kultist', 2),
                 ('Weihgabe',    'reliquie', 1), ('Versammlung', 'kultist', 3),
                 ('Kollekte',    'geld',     3), ('Fundus',      'vorrat',  4),
                 ('Abendgebet',  'wissen',   1), ('Handschlag',  'kontakt', 1)]
        self._kk_karten(gs, *[
            Card(CT_OPTION, n, [('geld', 1, False)], [(res, amt, False)], uses=1)
            for n, res, amt in namen])
        gs.resources['kontakt'] = gs.SWAP_KONTAKT_KOSTEN

    def _kk_job(self, gs):
        """Die echte Jobkarte aus dem Grundstock: sie verwandelt sich per
        Auswahl an Ort und Stelle (WahlWirdZu) – das Ersetzt-Symbol in Aktion."""
        from cards import resolve_choice_option
        card = resolve_choice_option('Mein täglich Brot?')
        if card is None:                      # Karte umbenannt → Kapitel bleibt heil
            return
        self._kk_karten(gs, card)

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
        """Mischt eine ∞×4 Kultist-Karte oben auf und kaskadiert sie.

        Die 4 ist kein Zufall: zusammen mit der Einzelkarte davor ergibt sie
        genau FERNE_BLICK_KULTISTEN – der Blick in die Ferne Zukunft kostet im
        Tutorial dasselbe wie im Spiel (s. gamestate._init_tutorial_deck)."""
        from cards import make_resource_card
        card = make_resource_card('kultist', infinite=True,
                                  amount=gs.FERNE_BLICK_KULTISTEN - 1)
        gs.draw_pile.insert(0, card)
        gs._cascade_draw()

    def _setup_kultopfer_demo(self, gs):
        """Macht den Archiv sichtbar und beschwört 'Großes Kultopfer'
        oben auf den Nachziehstapel. Startet sofort die Cascade, sodass die
        Karte parallel zur erscheinenden Textbox ins Spielfeld wandert."""
        from cards import Card
        gs.tutorial_hide_archiv = False
        gs.schutz_info_sprite = None
        kultopfer = Card(CT_OPTION, 'Großes Kultopfer',
                         [('kultist', 20, False)],
                         [('reliquie', 7, False)],
                         uses=1)
        gs.draw_pile.insert(0, kultopfer)
        gs._cascade_draw()

    def _reveal_weitere(self, gs):
        """Macht die Ferne Zukunft sichtbar und füllt sie mit Demo-Optionen.

        Es müssen mehr als GameState.FERNE_WAHL_ANZAHL sein, sonst sperrt
        `kultisten_blick_moeglich` den Stapel (Mischen könnte dann nichts mehr
        ändern) und das Tutorial käme an Schritt 20 nicht weiter."""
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
            _o('Almosenkorb',       [('geld', 1, False)], [('vorrat', 2, False)]),
            _o('Nachtwache',        [('vorrat', 2, False)], [('wissen', 2, False)]),
            _o('Bittgang',          [('vorrat', 1, False)], [('kontakt', 2, False)]),
            _o('Handschriftenkauf', [('geld', 2, False)], [('wissen', 2, False), ('verdacht', 1, False)]),
            _o('Feldarbeit',        [('kultist', 2, False)], [('vorrat', 3, False)]),
            _o('Botengang',         [('kultist', 1, False)], [('geld', 2, False)]),
            _o('Weihgabe',          [('vorrat', 3, False)], [('reliquie', 1, False)]),
        ]

    def _reveal_archiv(self, gs):
        """Macht das Archiv sichtbar. Es bleibt zunächst leer – gefüllt wird es
        erst für die Archiv-Demo (`_setup_archiv_demo`)."""
        gs.tutorial_hide_archiv = False
        gs.schutz_info_sprite = None

    def _setup_archiv_demo(self, gs):
        """Legt fünf verworfene Optionen ins Archiv und gibt den einen Kontakt,
        den der Blick kostet. Ohne beides täte der Klick auf den Stapel nichts
        und der Schritt käme nie weiter."""
        from cards import Card
        def _o(name, ins, outs):
            return Card(CT_OPTION, name, ins, outs, uses=1)
        gs.archiv_pile = [
            _o('Vergessene Fürsprache', [('geld', 1, False)], [('kontakt', 2, False)]),
            _o('Alte Bittschrift',      [('vorrat', 2, False)], [('wissen', 2, False)]),
            _o('Verschollene Gabe',     [('vorrat', 2, False)], [('reliquie', 1, False)]),
            _o('Stiller Teilhaber',     [('geld', 2, False)], [('geld', 4, False)]),
            _o('Loser Kontakt',         [('kultist', 1, False)], [('kontakt', 1, False)]),
        ] + gs.archiv_pile
        gs.resources['kontakt'] = max(gs.resources.get('kontakt', 0), 1)
        gs.tutorial_hide_archiv = False
        gs.schutz_info_sprite   = None

    def _setup_ferne_wahl_demo(self, gs):
        """Schaltet die Rundenende-Wahl für einen Durchgang frei.

        Im übrigen Tutorial ist sie aus (`tutorial_no_ferne_wahl`), weil sie
        jeden Reshuffle unterbräche. Damit ENTER sie auch wirklich auslöst,
        müssen zwei Dinge stimmen: die Ferne Zukunft hat Karten, und irgendwo
        liegt ein Schließer (Slot oder Nachziehstapel – `reshuffle_manual`
        sucht in beiden)."""
        from cards import make_schließer_card
        gs.tutorial_no_ferne_wahl = False
        if not gs.weitere_optionen_pile:
            self._reveal_weitere(gs)
        hat_schließer = (
            any(sp is not None and getattr(sp.card, 'schließer', False)
                for sp in gs.slots)
            or any(getattr(c, 'schließer', False) for c in gs.draw_pile))
        if not hat_schließer:
            gs.draw_pile.append(make_schließer_card())

    def _reveal_storage(self, gs):
        """Macht die Speicherslots sichtbar – und schließt zugleich die
        Rundenende-Wahl wieder ab: sie war nur für die eine Demo offen und
        würde sonst jeden weiteren Reshuffle des Tutorials unterbrechen."""
        gs.tutorial_hide_storage  = False
        gs.tutorial_no_ferne_wahl = True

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
        from cards import make_schließer_card, make_insert_card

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
        gs.archiv_viewing = None
        gs.discard_pile       = []
        gs.weitere_optionen_pile    = []
        gs.archiv_pile = []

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

        # Deck für die Flucht: dieselben Übungskarten wie in Kapitel 1, hier
        # aber EINZELN statt als Wahlkarten. In diesem Kapitel geht es allein
        # ums Packen – jeder zusätzliche Klick lenkte davon ab.
        from cards import make_tutorial_option
        from carddata import TUTORIAL_CHOICE_PAIRS
        options = [make_tutorial_option(n)
                   for paar in TUTORIAL_CHOICE_PAIRS[1:] for n in paar]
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
        gs.archiv_pile = []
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
        gs.archiv_viewing   = None
        gs.abreise_mode         = None
        gs.abreise_confirm      = None
        gs.abreise_warning_popup = None
        gs.tutorial_hide_abreise = True
        gs.tutorial_hide_weitere = True
        gs.tutorial_hide_archiv = True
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
        gs.archiv_pile = []
        gs.selection            = []
        gs.shuffle_state        = 'idle'
        gs.shuffle_t            = 0.0
        gs._shuffle_bucket      = []
        gs.pending_dual         = None
        gs._dual_queue          = []
        gs._folge_choices       = []
        gs.pending_folge_choice = None
        gs.weitere_viewing      = None
        gs.archiv_viewing   = None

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
        Polizei auf Höchststufe und damit tödlich. Ohne ENTER würde sie als
        nächste in die Slots wandern. Der Spieler soll ENTER drücken; durch
        tutorial_no_danger wird beim Reshuffle keine Gefahr ungewollt
        hochgelevelt."""
        from cards import make_danger_card, make_resource_card, MAX_DANGER_LEVEL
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
        # Tödliche Polizei als allerletzte Karte im Stapel: bleibt zunächst im
        # Nachziehstapel und ist daher noch nicht im Feld zu sehen – würde aber
        # als nächste rauskommen.
        # STUFE 5, nicht 1: die Polizei ist – wie jede Gefahr – erst auf der
        # höchsten Stufe tödlich. Eine handgemacht tödliche Lv1-Karte würde der
        # Regel widersprechen, die der Schritt davor gerade erklärt hat.
        gs.draw_pile.append(make_danger_card('verdacht', level=MAX_DANGER_LEVEL))
        # Nur die vier Füller ins Feld kaskadieren; die Polizei bleibt als
        # einzige (noch unsichtbare) Bedrohung im Nachziehstapel.
        for _ in range(4):
            gs._cascade_draw()

    # ── Verletzungs- und Schwächekaskade ─────────────────────────────────────

    def _kaskaden_buehne(self, gs, fueller=5):
        """Gemeinsamer Aufbau der beiden Kaskaden-Demos: leeres Feld, ein paar
        harmlose Füllkarten (damit man sieht, wie das Leiden dazwischenliegt),
        keine Gefahrenbewegung."""
        from cards import make_resource_card
        self._clear_field_for_bonus(gs)
        for res in ('geld', 'vorrat', 'kultist', 'reliquie', 'verdacht', 'kontakt'):
            gs.resources[res] = 0
        gs.resources['wissen']    = 20
        gs.slot_wissen_thresholds = [0] * len(gs.slots)
        gs.tutorial_no_danger     = True
        for _ in range(fueller):
            gs.draw_pile.append(make_resource_card('geld', infinite=False, amount=1))
        for _ in range(fueller):
            gs._cascade_draw()

    def _setup_wunden_demo(self, gs):
        """Schlägt eine Wunde und legt genau den Vorrat bereit, den ihre
        Heilung kostet – aus WUNDE_HEIL_VORRAT, nicht abgetippt: eine
        Preisänderung ließ den Schritt sonst hängen (der Spieler konnte die
        Wunde nicht mehr bezahlen und kam nie weiter). Die Wunde sucht sich
        ihren Fixplatz selbst – derselbe Weg wie im echten Spiel, inklusive
        Flug vom Wundendeck."""
        self._kaskaden_buehne(gs)
        gs.resources['vorrat'] = WUNDE_HEIL_VORRAT
        gs._spawn_kaskaden_begleiter('verletzung', 1)

    def _setup_schwaeche_demo(self, gs):
        """Legt einen Schwächeanfall ins Feld. Anders als bei der Wunde bleibt
        er hier liegen: sein Preis sind Züge, und die soll der Spieler im
        Tutorial nicht bezahlen müssen."""
        from cards import make_insert_card
        self._kaskaden_buehne(gs, fueller=4)
        gs.draw_pile.insert(0, make_insert_card('schwaecheanfall'))
        gs._cascade_draw()

    def _setup_lesetafel(self, gs):
        """Freie Bühne für die Schlusstafeln: die Texte sind lang, das Feld
        soll nicht davon ablenken.

        Räumt auch den Sieg weg: bei ausgeblendeten Bonuskapiteln hängen die
        Tafeln direkt an der Flucht, und der Siegbildschirm stünde sonst noch
        davor (sonst erledigt das _setup_post_abreise_section)."""
        gs.game_won = False
        self._clear_field_for_bonus(gs)
        gs.tutorial_hide_abreise = True
        gs.tutorial_hide_weitere = True
        gs.tutorial_hide_archiv  = True
        gs.tutorial_hide_storage = True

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
        """Darf der Spieler diese Aktion ('click' | 'space' | 'enter') gerade?

        Die Antwort steht im Schritt selbst (`allow`), nicht in einer
        Nummerntabelle daneben: Lehrschritte lassen nichts durch (das ist der
        Default), interaktive Schritte genau das, worum sie bitten. So bleibt
        ein eingeschobener Schritt folgenlos für alle anderen."""
        if self._showing_op_intro:
            return False
        if self._done:
            return True
        if self._step >= len(self._steps):
            return False
        allow = self._steps[self._step].get('allow')
        if allow is None:
            return False
        if allow == 'all':
            return True
        if callable(allow):
            return bool(allow(self.gs, action))
        return action in allow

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

        # Abreise stuck-Erkennung (freies Spiel bis zum Sieg)
        if self._at('flucht_frei') and not self._stuck_popup_shown:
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

        # Win-Timer: der Sieg bleibt 5 Sekunden stehen
        if self._at('flucht_frei') and not self._showing_stuck_popup:
            if self.gs.game_won:
                self._win_timer += dt
                if self._win_timer >= 5.0:
                    self._advance()
            return

        # Op-Intro-Interrupt nur während der freien Spielphase in Kapitel 1
        if (not self._op_intro_shown
                and not self._showing_op_intro
                and self._at('freies_spiel', 'warte_reliquien')):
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

        # Während der Siegespause: ESC und R blockieren
        if self._at('flucht_frei') and self.gs.game_won:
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

        # "Neues Spiel"-Button im Weichenstellungs-Schritt
        if self._at('fork'):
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
                and self._at('flucht_frei')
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

        # Ambient-Highlight der Erstes-Ritual-Karte während der freien Spielphase
        if self._at('freies_spiel', 'warte_reliquien') and not self._op_intro_shown:
            op_rect = self._find_tut_op_rect()
            if op_rect is not None:
                self._draw_highlight(screen, op_rect, (255, 200, 50), t, pulse=True)

        if self._showing_stuck_popup:
            self._draw_popup(screen, self.STUCK_TEXT, self.STUCK_HINT, fonts)
            self.renderer.draw_resource_bar_tooltip()
            return

        if self._showing_op_intro:
            self._draw_popup(screen, self.OP_INTRO_TEXT, self.OP_INTRO_HINT, fonts)
            self.renderer.draw_resource_bar_tooltip()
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
        elif hl == 'demo_cards_all':
            # Kartenkunde: alles hervorheben, was gerade offen im Feld liegt –
            # dort liegen ausschließlich die Demokarten des Schritts.
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if sp is not None and not sp.face_down:
                    self._draw_highlight(screen, rect, (100, 200, 255), t)
        elif hl == 'wunde_card':
            for rect, idx in self.renderer.slot_rects:
                sp = self.gs.slots[idx]
                if (sp is not None and not sp.face_down
                        and getattr(sp.card, 'fixplatz_slot', None) is not None):
                    self._draw_highlight(screen, rect, (255, 90, 90), t, pulse=True)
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
        elif hl == 'archiv_pile_hl':
            self._draw_highlight(screen,
                pygame.Rect(ARCHIV_X, ARCHIV_Y, CARD_W, CARD_H), (100, 200, 255), t)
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
            if self._at('fork') and popup_rect:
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

        # Der Ressourcen-Steckbrief gehört ÜBER die Textbox: der Renderer hat
        # ihn längst gezeichnet, bevor das Tutorial überhaupt drankommt, und
        # die Box liegt genau darüber. Ohne diesen zweiten Aufruf könnte man
        # ausgerechnet im Ressourcen-Schritt nichts nachlesen.
        self.renderer.draw_resource_bar_tooltip()

    def _draw_highlight(self, screen, rect, color, t, pulse=False):
        pad = 5
        r = pygame.Rect(rect.x - pad, rect.y - pad,
                        rect.w + pad * 2, rect.h + pad * 2)
        alpha = int(140 + 80 * math.sin(t * (3.0 if pulse else 2.5)))
        surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(surf, (*color, alpha),
                         pygame.Rect(0, 0, r.w, r.h), 4, border_radius=10)
        screen.blit(surf, (r.x, r.y))

    def _popup_fonts(self, fonts):
        """Schriftgrößen der Textbox, von groß nach klein. Der erste Grad, in
        dem der Text ins feste Fenster passt, gewinnt (s. _draw_popup); der
        letzte wird notfalls auch dann genommen, wenn er überläuft."""
        if self._popup_font_cache is None:
            gross = fonts.get('tutorial_big', fonts['big'])
            self._popup_font_cache = [gross] + [
                pygame.font.SysFont('arial', s, bold=True) for s in (26, 23, 20)]
        return self._popup_font_cache

    def _wrap_popup(self, text, font, max_w):
        """Text auf max_w umbrechen; Leerzeilen bleiben als '' erhalten."""
        wrapped = []
        for raw in text.split('\n'):
            if not raw.strip():
                wrapped.append('')
                continue
            cur = ''
            for w in raw.split(' '):
                test = (cur + ' ' + w).strip()
                if font.size(test)[0] > max_w:
                    if cur:
                        wrapped.append(cur)
                    cur = w
                else:
                    cur = test
            if cur:
                wrapped.append(cur)
        return wrapped

    def _draw_popup(self, screen, text, hint, fonts):
        # Die Textbox hängt an einer FESTEN Unterkante (TUT_BOX_BOTTOM) und
        # wächst nach oben – aber nie über TUT_BOX_TOP hinaus, das in der Lücke
        # zwischen den beiden Kartenreihen liegt. Damit bleibt die obere Reihe
        # samt ihrer Ausgangssymbole in jedem Schritt vollständig sichtbar.
        # Passt ein langer Text nicht in dieses Fenster, wird er kleiner
        # gesetzt, statt die Karten zuzudecken.
        max_w  = min(1200, WIDTH - 80)
        pad    = 40
        box_w  = max_w + pad * 2
        raum   = TUT_BOX_BOTTOM - TUT_BOX_TOP

        for font in self._popup_fonts(fonts):
            wrapped   = self._wrap_popup(text, font, max_w)
            line_h    = font.get_height() + 6
            n_content = sum(1 for l in wrapped if l)
            n_blank   = sum(1 for l in wrapped if not l)
            box_h = (n_content * line_h
                     + n_blank * (line_h // 2)
                     + (line_h if hint else 0) + 10
                     + pad * 2)
            if box_h <= raum:
                break

        bx = DISC_X - box_w - 10
        by = max(TUT_BOX_TOP, TUT_BOX_BOTTOM - box_h)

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
