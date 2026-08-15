"""GameState: Spiellogik, Auswahl, Zugausführung, Mischen, Reliquien-Effekte."""

import random

import config
import settings
from config import (
    WIDTH, HEIGHT,
    CT_OPTION, CT_RESOURCE, CT_GOD, CT_DANGER, CT_CHOICE,
    SLOT_COUNT, SLOT_X, SLOT_Y, SLOT_WISSEN_THRESHOLDS,
    DRAW_X, DRAW_Y, DISC_X, DISC_Y,
    WEITERE_X, WEITERE_Y, ARCHIV_X, ARCHIV_Y,
    ANIM_SHIFT, ANIM_TO_DISC, ANIM_FROM_DRAW,
    RES_NAMES, RES_ORDER,
    DUAL_PSEUDO_RES, SCHWELLEN_BASIS,
    CARD_W, CARD_H,
    RESOURCE_BAR_X, RESOURCE_BAR_Y, RESOURCE_BAR_SPACING,
    ABREISE_BTN_X, ABREISE_BTN_Y, ABREISE_BTN_W, ABREISE_BTN_H,
    STORE_X, STORE_Y, STORE_COSTS,
    WUNDEN_DECK_X, WUNDEN_DECK_Y,
    DBLCLICK_MS,
)
from deathanim import DeathAnimation
from carddata import (
    BASE_OPTION_DATA, GOD_OPTION_RESOURCES, ALL_DANGER_RESOURCES,
    STATISCHE_GEFAHREN, KOMBI_GROUPS, RESSOURCENGEFAHREN,
    KASKADEN_BEGLEIT_GEFAHREN, WUNDE_COUNT, SCHWARZE_WUNDE_NAME,
    SCHWARZE_WUNDE_TIP,
    INSERT_CARD_DATA,
    SPIEGEL_SCHLIFF_BASIS,
    RASEREI_BASIS, RASEREI_VERDACHT_JE_KULTIST,
    BUERGERKRIEG_START,
)


def effective_base_option_data():
    """BASE_OPTION_DATA – in der TESTVERSION ohne die entfernten Karten
    (carddata_test.ENTFERNEN). Mit ausgeschaltetem Schalter unverändert."""
    if not config.TESTVERSION:
        return BASE_OPTION_DATA
    from carddata_test import ENTFERNEN
    return [d for d in BASE_OPTION_DATA if d[0] not in ENTFERNEN]


def _entry_resources(entries):
    res = set()
    for r, _, _ in entries:
        if isinstance(r, tuple):
            res.update(r)
        else:
            res.add(r)
    return res


def choice_pairs(include_kontakt=False):
    """Die Optionspaare (name_a, name_b, res) für die ct_choices.

    include_kontakt=False (TESTVERSION-Default): die 15 Nicht-Kontakt-Paare;
    Kontakt-Paare entfallen, weil Kontakt dort einseitig/passiv ist.
    include_kontakt=True (Standardversion): alle 21 Paare – beide Richtungen
    existieren weiter, also werden auch die Kontakt-Paare zu Choices."""
    from carddata import GEGENKARTE_PAIRS
    by_name = {d[0]: d for d in BASE_OPTION_DATA}
    seen, pairs = set(), []
    for a, b in GEGENKARTE_PAIRS.items():
        key = frozenset((a, b))
        if key in seen:
            continue
        seen.add(key)
        da, db = by_name.get(a), by_name.get(b)
        if da is None or db is None:
            continue
        res = _entry_resources(da[1] + da[2] + db[1] + db[2])
        if 'kontakt' in res and not include_kontakt:
            continue   # Kontakt-Paar → keine Choice (nur TESTVERSION)
        pairs.append((a, b, frozenset(res)))
    return pairs


def _involves_res(card, res):
    """True wenn die Karte die Ressource `res` in Inputs oder Outputs enthält."""
    for r, _, _ in card.inputs + card.outputs:
        if isinstance(r, tuple):
            if res in r:
                return True
        elif r == res:
            return True
    return False
from cards import (
    make_wunde_card,
    make_option_card, make_divine_option_card,
    make_danger_card, make_raecher_card, make_raecher_eternal_card,
    make_resource_card, make_insert_card, make_special_card, make_schließer_card,
    make_gegenkarte,
    razzia_cost, MAX_DANGER_LEVEL, danger_max_level, kfm_round, wissen_floor_wert,
    DISP_KEEP, DISP_EINMALIG, DISP_ABNUTZUNG, DISP_VERGAENGLICH,
    SIMPLE_FLAG_ATTRS, unerbittlich_display_tags, set_schützer_fixplatz,
)
from sprite import CardSprite, InfoCardSprite


def start_deck_prio_counts(character):
    """Returns [(res, n_options)] for each resource in the deck priority list.

    Priority order comes from start_deck_prios if set, else [main_res].
    First resource: all matching einfach options (guaranteed).
    Each subsequent resource: fills remaining slots.
    """
    from carddata import BASE_OPTION_DATA
    START_OPTION_COUNT = GameState.START_OPTION_COUNT
    all_base = [make_option_card(data) for data in BASE_OPTION_DATA]
    einfach  = [c for c in all_base if c.gegenkarte_key is not None]

    main_res   = character.get('main_res') if character else None
    deck_prios = character.get('start_deck_prios') or ([main_res] if main_res else [])

    result     = []
    taken      = set()
    slots_left = START_OPTION_COUNT

    for i, res in enumerate(deck_prios):
        if slots_left <= 0:
            break
        res_cards = [c for c in einfach if _involves_res(c, res) and id(c) not in taken]
        n = len(res_cards) if i == 0 else min(slots_left, len(res_cards))
        if n > 0:
            result.append((res, n))
            taken.update(id(c) for c in res_cards[:n])
            slots_left -= n

    return result


class GameState:
    def __init__(self, character=None, tutorial_mode=False):
        self.resources = {
            'geld': 0, 'kultist': 0, 'vorrat': 0,
            'reliquie': 0, 'wissen': 0, 'verdacht': 0,
            'kontakt': 0,
        }
        self.draw_pile                   = []
        self.discard_pile                = []
        self.weitere_optionen_pile       = []
        self.archiv_pile    = []
        self.slots                       = [None] * SLOT_COUNT
        self.slot_wissen_thresholds      = list(SLOT_WISSEN_THRESHOLDS)
        self.flying_cards                = []
        self.selection                   = []
        # Kombi-Flash: ids der Karten, die rot flackern sollen (unvollständige
        # Kombi-Auswahl beim Bestätigen) + Restdauer in Sekunden.
        self.kombi_flash_cards           = set()
        self.kombi_flash_t               = 0.0
        self.pending_erleuchtung_discard = None
        # pending_card_target: gesetzt durch Optionen, die eine ANDERE Karte
        #   im Slot beeinflussen (uses-Boost / Edukt-Produkt-Tausch). Der
        #   Spieler klickt danach die Zielkarte an.
        #   {'mode': 'boost'|'swap', 'amount': int}
        self.pending_card_target         = None
        self.weitere_viewing             = None
        self.archiv_viewing          = None
        # Nachschlage-Overlay für Ablage und Archiv (reines Ansehen, ändert
        # nichts): {'pile': 'discard'|'archiv', 'page': int}
        self.pile_browse                 = None
        # ferne_wahl: das Rundenende-Auswahlinterface der Fernen Zukunft.
        #   {'cards': [Karte|None ×10], 'phase': 'wahl'|'opfer', 'offen': int}
        # _ferne_picks: None = für diesen Reshuffle noch nicht gefragt,
        #   Liste = fertig gewählt (wird im Reshuffle eingemischt und geleert).
        self.ferne_wahl                  = None
        self._ferne_picks                = None
        self.flying_resources            = []
        self.game_over                   = False
        self.game_over_danger            = None  # welche Ressource hat game_over ausgelöst
        self.game_over_card_name         = None  # Name der tödlichen Gefahrkarte
        self.game_over_card_level        = 1     # danger_level der tödlichen Karte
        self.game_over_card_count        = 1     # Cluster-Größe (für Lv.5: 1/2/4/8…)
        self.death_anim                  = None  # DeathAnimation, s. _start_death_anim
        self.game_won                    = False
        self.win_score                   = 0
        self.char_name = character.get('name', 'Unbekannt') if character else 'Unbekannt'
        # Abreise-Mechanismus
        self.abreise_mode    = None   # None | 'packing' | 'ready' | 'failed'
        self.abreise_confirm = None   # None | 'start' | 'end'
        self.abreise_score   = 0
        self.abreise_step    = 0      # 0=geld  1=vorrat  2=reliquie
        self.abreise_fail    = None   # None | 'geld' | 'vorrat'
        self._abreise_card_spawned = False  # einmal Abreise-Karte ausgelöst?
        # Schritte, die der Unerbittliche Rächer nach diesem Commit vorrückt
        # (zwischen _execute_commit und _finalize_commit gemerkt).
        self._schergen_schritte = 0
        self.abreise_warning_popup = None   # Flavor-Popup-Text (oder None)
        # ── push(N): automatische Zusatz-Zugbestätigungen ─────────────────────
        # Eine Karte mit Flag 'push_N' löst nach ihrem Zug N WEITERE Commits aus
        # (Anzeige „push(N+1)" – das +1 ist der reguläre Push). Während der
        # Sequenz sind Eingaben gesperrt; auto_push_flush signalisiert der
        # Hauptschleife einmalig, die Event-Queue zu leeren, damit gepufferte
        # Leertasten (Doppel-Tipp) nicht nach dem Entsperren durchschlagen.
        self.auto_push_remaining         = 0
        self.auto_push_timer             = 0.0
        self.auto_push_flush             = False
        self.AUTO_PUSH_INTERVAL          = 0.8
        # Reine Aufhäng-Sicherung, s. start_auto_push.
        self.AUTO_PUSH_MAX               = 50
        # ── Doppelklick-Karenz vor dem Auto-Commit ───────────────────────────
        # Eine „X Züge"-Karte (ganzer_zug) bestätigt den Zug von selbst, sobald
        # man sie anklickt. Genau das machte sie unspeicherbar: der zweite Klick
        # eines Doppelklicks kam immer zu spät, der Zug war schon durch. Deshalb
        # wird der Auto-Commit jetzt nur noch VORGEMERKT und feuert erst nach
        # AUTO_COMMIT_DELAY – lange genug, dass ein Doppelklick (Slot ⇄ Speicher)
        # ihn abfangen kann. Der Wert muss über dem Doppelklick-Fenster der
        # Hauptschleife (DBLCLICK_MS) liegen, sonst gewinnt der Timer das Rennen.
        self._auto_commit_pending        = None   # None | {'kind','idx'}
        self._auto_commit_timer          = 0.0
        self.AUTO_COMMIT_DELAY           = DBLCLICK_MS / 1000.0 + 0.05
        # ── Flip-Kauf („Lies die Litanei rückwärts") ──────────────────────────
        # _flip_cards enthält die id() der Karten, die in DIESEM Zug verdreht
        # gelesen werden. Die Kartendaten selbst bleiben unangetastet – getauscht
        # wird ausschließlich beim Auslesen (effective_inputs/-outputs) und beim
        # Anwenden der Gefahr-Deltas (_apply_danger_mods).
        # ── Wunden-Pool (Verletzungs-Kaskade) ─────────────────────────────────
        # Die 12 Fixplätze, die noch NICHT als Wunde im Spiel liegen. Der Pool
        # liegt außerhalb des Spiels (WUNDEN_DECK_X/Y, links neben dem Bild).
        # Jede Verletzungsstufe nimmt einen Platz heraus, jedes Auskurieren legt
        # alle zurück – mehr als 12 Wunden kann es damit nie geben.
        self.wunden_pool                 = list(range(1, WUNDE_COUNT + 1))
        self._flip_cards                 = set()
        self.flip_hover_id               = None   # vom Renderer je Frame gesetzt
        self.flip_angles                 = {}     # id(sprite) → Winkel in Grad
        self.flip_return_sp              = None   # rotiert gerade zurück
        self.flip_return_angle           = 0.0
        self.FLIP_DURATION               = 0.5
        self.turn_no                     = 1
        self.reshuffle_count             = 0     # Anzahl abgeschlossener Reshuffles
        self.shuffle_state               = 'idle'
        self.shuffle_t                   = 0.0
        self.shuffle_duration            = 1.2
        self._shuffle_bucket             = []
        self._pending_danger_announcement = None  # nach Mischen anzuzeigende Eskalation
        self.danger_announcement         = None  # {'card': Card, 'old_level': int, 'new_level': int}
        self._danger_announcement_queue  = []    # weitere Ankündigungen, die noch angezeigt werden sollen
        self.kultist_announcement        = None  # Meldung wenn Kultisten beim Mischen fliehen
        self._erleuchtung_was_active       = False
        self._pending_manual_reshuffle     = False
        self.vertreibt_erleuchtung_active  = False

        # ── Wächter-Animation ─────────────────────────────────────────────────
        self.waechter_heartbeat_t   = 0.0   # Countdown (5→0) für Schutz-Herzschlag
        self.waechter_heartbeat_bpm = 180   # BPM der Herzschlag-Animation
        self._schützer_busy_count   = 0     # >0: Schützer-Abfang-Flug läuft (Input gesperrt)
        # Ausfall des Unerbittlichen gegen einen verankerten Schützer
        # (s. _raecher_ausfall): {'sp','heim','opfer','phase','rest'} oder None.
        self._raecher_lunge         = None

        # ── Lange-Hand-Modus ──────────────────────────────────────────────────
        self.lange_hand_mode = False   # Spieler wählt Karten für LANGFRISTIG TÖDLICH

        # ── Spiegel: Rekursions-Guard ──────────────────────────────────────────
        self._spiegel_intercepting = False  # verhindert Re-Eintreten in _spiegel_intercept

        # ── Knochenverwertung: laufender Kultisten-Rabatt ──────────────────────
        self._knochenverwertung_rabatt = 0  # Anzahl verbrauchter Kultisten bei sichtbarer Karte

        # ── Raserei: Wasserstände für den Live-Nachschub (s. _tick_raserei_live)
        self._raserei_kultist_watermark = 0
        self._raserei_vorrat_watermark  = 0

        # ── Speicherslots ─────────────────────────────────────────────────────
        self.storage_slots          = [None, None]   # CardSprite oder None
        self.pending_storage_select = None           # None | 0 | 1 (welcher Slot wartet auf Karten-Wahl)
        self._storage_last_action   = None           # {'target':int, 'from_kind':str, 'from_idx':int}
        # Aktivierungs-Zustand je Slot: Inaktiv (False, Start) oder Aktiv (True).
        # Aktivieren kostet temporäres Geld (STORE_COSTS), Deaktivieren erstattet es
        # zurück. Nur aktive Slots können Karten aufnehmen. Fixplatz-Karten ignorieren
        # den Zustand (landen immer) und lassen storage_active unangetastet.
        self.storage_active         = [False, False]

        # Startschutz: so viele Reshuffles lang gehen ungenutzte Optionen noch
        # auf die Ablage statt ins Archiv. Standard 0 – das frühere „Archiv noch
        # geschlossen" der ersten Runde ist ersatzlos entfallen; einzig der
        # Agent bringt Schutz mit (s. _apply_character), und nur dann liegt auch
        # die Infokarte auf dem Archiv.
        self.push_off_to_discard_rounds  = 0
        self.schutz_info_sprite          = None

        # Gottesoptionen-Level: aktuell angezeigtes Level je Ressource
        self.god_levels  = {r: 1 for r in GOD_OPTION_RESOURCES}
        # Gefahren-Level: eskaliert bei jedem Shuffle (max-Ressource) und bei Benutzung
        self.danger_levels = {r: 0 for r in ALL_DANGER_RESOURCES}
        # Generisches Doppelressourcen-System (Edukt-Zahlung UND Produkt-Wahl).
        # pending_dual = aktueller Schritt:
        #   {'mode':'pay'|'gain','res1','res2','required','n1','n2','log':[]}
        self.pending_dual  = None
        self._dual_queue   = []     # noch offene Schritte
        self._dual_finish  = None   # Callback wenn Queue leer
        self._dual_paid    = []     # [(res, menge)] bereits abgezogen → Rückerstattung bei Abbruch
        self._dual_for_selection = False  # True: aktueller Queue ist Klick-Zeit-Auflösung
        self._gain_steps   = []     # während _apply_slot_card gesammelte Produkt-Wahlen
        self._commit_recyc = {}
        # ── Getaktete Auflösung eines Mehrkarten-Commits ─────────────────────
        # Bestätigt der Spieler mehrere Karten auf einmal, werden sie NICHT
        # mehr in einem Frame abgearbeitet, sondern der Reihe nach im Abstand
        # von resolve_delay Sekunden (Optionen: 0,1–1,0 s). Nur so ist zu
        # sehen, WELCHE Karte welchen Effekt ausgelöst hat.
        self._resolve_queue  = []    # noch offene Auswahl-Einträge dieses Commits
        self._resolve_timer  = 0.0
        self._resolve_finish = None  # Callback, wenn die Queue leer ist
        self._retired_any    = False # hat mindestens eine Karte ihren Platz verlassen?
        self._aura_snapshot  = None  # eingefrorene Auren für die Dauer eines Zuges
        # Nachgelagerte Wunden: erst den ganzen Push abwickeln, dann einfliegen
        # (s. _ziehe_wunde / _tick_wunden_queue).
        self._wunden_queue   = []
        self._wunden_timer   = 0.0
        # Folgekarten-Auswahl: ('wahl', …)-Einträge erzeugen ein Auswahloverlay.
        self.pending_folge_choice = None  # {'keys': [...], 'ziel': str, 'card': card} oder None
        self._folge_choices = []   # gesammelte 'wahl'-Schritte pro Commit
        self._folge_finish  = None

        # ── Tutorial-Render-Gates (vom Renderer abgelesen) ───────────────────
        # Auf True gesetzt → jeweilige UI-Komponente wird nicht gerendert/geklickt.
        self.tutorial_hide_storage    = False
        self.tutorial_hide_weitere    = False
        self.tutorial_hide_archiv = False
        self.tutorial_hide_abreise    = False

        if tutorial_mode:
            self._init_tutorial_deck()
        else:
            self._init_deck(character)

            # "Ein Ritual vorbereiten": genau 2 Kopien in Weitere Optionen mischen
            # (nicht im Startziehstapel). Die natürliche Einzelkopie entfällt dafür.
            # (Bei aktivem DEBUG_ALLE_OPERATIONEN legt
            # der Debug-Block unten noch eine 3. Kopie oben auf den Stapel.)
            ritual_entry = next((e for e in BASE_OPTION_DATA
                                 if e[0] == 'Ein Ritual vorbereiten'), None)
            if ritual_entry is not None:
                self.weitere_optionen_pile = [
                    c for c in self.weitere_optionen_pile
                    if c.name != 'Ein Ritual vorbereiten'
                ]
                for _ in range(2):
                    card = make_option_card(ritual_entry)
                    self.weitere_optionen_pile.insert(
                        random.randint(0, len(self.weitere_optionen_pile)), card)

            # "Bewährtes Vorgehen": genau 2 Kopien in Weitere Optionen mischen
            # (natürliche Einzelkopie entfällt dafür).
            for _double_name in ('Bewährtes Vorgehen',):
                _entry = next((e for e in BASE_OPTION_DATA if e[0] == _double_name), None)
                if _entry is not None:
                    self.weitere_optionen_pile = [
                        c for c in self.weitere_optionen_pile
                        if c.name != _double_name
                    ]
                    for _ in range(2):
                        card = make_option_card(_entry)
                        self.weitere_optionen_pile.insert(
                            random.randint(0, len(self.weitere_optionen_pile)), card)

            # Charakter anwenden (nach _init_deck, damit Startkarten ins Deck kommen)
            if character is not None:
                self._apply_character(character)

            # Schließerkarte ans allerletzte Ende des Decks.
            # Charakter kann 'schließer_key' setzen um alternierende Schließer zu nutzen.
            schließer_key = character.get('schließer_key') if character else None
            if schließer_key:
                self.draw_pile.append(make_insert_card(schließer_key))
            else:
                self.draw_pile.append(make_schließer_card())

            # liegt_unten-Karten einmalig ans Ende sortieren (Schließer kommt danach)
            self._sort_liegt_unten()

            # DEBUG: alle Operationskarten + "Ein Ritual vorbereiten" obendrauf legen
            from config import DEBUG_ALLE_OPERATIONEN
            if DEBUG_ALLE_OPERATIONEN:
                debug_ops = []
                ritual_vorbereiten = None
                for entry in BASE_OPTION_DATA:
                    name = entry[0]; flags = entry[5]
                    if name == 'Ein Ritual vorbereiten':
                        ritual_vorbereiten = make_option_card(entry)
                    if 'operation' not in flags:
                        continue
                    card = make_option_card(entry)
                    card.bleibt_im_umlauf = True
                    debug_ops.append(card)
                if ritual_vorbereiten:
                    debug_ops.append(ritual_vorbereiten)
                    # Weitere-Kopie entfernen, damit keine Duplikate entstehen
                    self.weitere_optionen_pile = [
                        c for c in self.weitere_optionen_pile
                        if c.name != 'Ein Ritual vorbereiten'
                    ]
                self.draw_pile = debug_ops + self.draw_pile

            # DEBUG: alle Großoptionen obendrauf – zum Testen des Großkarten-
            # Segments, ohne sie erst zusammensuchen zu müssen. Ein Blutmond
            # kommt mit, sonst sind die blutmondgebundenen Großkarten tot.
            from config import DEBUG_GROSSE_OPTIONEN
            if DEBUG_GROSSE_OPTIONEN:
                from carddata import GROSSE_OPTIONEN
                gross_set = set(GROSSE_OPTIONEN)
                # Vorhandene Exemplare entfernen, damit keine Dubletten entstehen
                self.draw_pile = [c for c in self.draw_pile
                                  if c.name not in gross_set and c.name != 'Blutmond']
                self.weitere_optionen_pile = [
                    c for c in self.weitere_optionen_pile
                    if c.name not in gross_set and c.name != 'Blutmond'
                ]
                by_name = {e[0]: e for e in BASE_OPTION_DATA}
                debug_gross = [make_option_card(by_name[n])
                               for n in GROSSE_OPTIONEN if n in by_name]
                if 'Blutmond' in by_name:
                    debug_gross.insert(0, make_option_card(by_name['Blutmond']))
                self.draw_pile = debug_gross + self.draw_pile

            # DEBUG: "Der Bürgerkrieg dauert an" sofort oben auf den Startstapel –
            # zum Testen des Bürgerkrieg-Umbaus ohne die Aufstand-Operation
            # (Unruhen anstiften → Eskalation → Bürgerkrieg) erst durchzuspielen.
            from config import DEBUG_BUERGERKRIEG
            if DEBUG_BUERGERKRIEG:
                self.draw_pile.insert(0, make_insert_card('buergerkrieg_dauert_an'))

    # Startanzahl Basis-Optionen (ohne Gottesoptionen und Gefahren)
    START_OPTION_COUNT = 28

    # Gesamtgröße der Starthand (Nachziehstapel) der Standardversion, ohne die
    # separat angehängten Gottesoptionen. Garantiert sind darin die prio-
    # passenden Choices (meist ~6); der Rest wird frei aus dem Gesamtpool
    # (übrige Choices + Einzeloptionen) gezogen.
    START_COUNT = 20

    # Sondermechanik-/Spezialkarten, die der Reserve (Ferne Zukunft) mit
    # eigener Platzierung/Verdopplung vorbehalten bleiben und nie in den freien
    # Start-Zug geraten.
    _START_POOL_SPECIAL = {'Blutmond', 'Ein Ritual vorbereiten', 'Bewährtes Vorgehen'}

    @classmethod
    def _start_pool_exclude(cls):
        """Namen, die NIE frei in die Starthand gezogen werden dürfen.

        Neben den Sondermechanik-Karten sind das seit jeher auch alle
        GROSSE_OPTIONEN: sie sind allesamt ungepaarte Einzelkarten und landeten
        deshalb ungefiltert im freien Zufallspool – im Schnitt waren 4–7 der 20
        Startkarten Großoptionen (Spitzenwert 11). Die Starthand soll aus
        Basisoptionen bestehen; die Großkarten holt man sich über die Ferne
        Zukunft. Karten mit 'in_starthand' (Jobkarte) sind ausgenommen, deren
        Flag ginge sonst ins Leere."""
        from carddata import GROSSE_OPTIONEN
        namen = set(cls._START_POOL_SPECIAL) | set(GROSSE_OPTIONEN)
        return {d[0] for d in BASE_OPTION_DATA
                if d[0] in namen and 'in_starthand' not in d[5]}

    def _init_deck(self, character=None):
        if config.TESTVERSION:
            self._init_deck_testversion(character)
            return
        # Standardversion mit ct_choices: statt einzelner einfacher Optionen
        # bündelt jede Choice ein Optionspaar (Wahl 1 von 2). Nur die einfachen
        # 1:1-Optionen werden gebündelt; Großoptionen, ∞-Karten, Operationen
        # usw. bleiben einzelne Optionen.
        from cards import make_choice_card
        pairs = choice_pairs(include_kontakt=True)               # alle 21 Paare
        choice_entries = [(make_choice_card(a, b), res) for a, b, res in pairs]
        paired = {n for a, b, _ in pairs for n in (a, b)}
        exclude    = self._start_pool_exclude()
        individual = [make_option_card(d) for d in effective_base_option_data()
                      if d[0] not in paired and d[0] not in exclude]
        special    = [make_option_card(d) for d in effective_base_option_data()
                      if d[0] in exclude]
        god_cards   = [make_divine_option_card(res, 1) for res in GOD_OPTION_RESOURCES]
        all_choices = [c for c, _ in choice_entries]

        main_res   = character.get('main_res') if character else None
        deck_prios = character.get('start_deck_prios') if character else None

        # Prio: die Choices, deren Paar eine Prio-Ressource des Charakters
        # berührt (meist ~6), kommen garantiert in die Starthand. Aspirant
        # (kein main_res) hat keine Prio – die ganze Hand wird frei gezogen.
        if main_res is None:
            prio_choices = []
        else:
            target = set(deck_prios) if deck_prios else {main_res}
            prio_choices = [c for c, res in choice_entries if res & target]

        # Gesetzte Karten der Starthand: die Prio-Choices des Charakters PLUS
        # alles mit 'in_starthand' (die Jobkarte). Beide dürfen nie in der
        # Reserve landen und zählen gegen START_COUNT, damit die Deckgröße
        # gleich bleibt.
        prio_ids  = {id(c) for c in prio_choices}
        forced    = [c for c in individual
                     if getattr(c, 'in_starthand', False) and id(c) not in prio_ids]
        fixed     = list(prio_choices) + forced
        fixed_ids = {id(c) for c in fixed}
        pool = [c for c in (all_choices + individual) if id(c) not in fixed_ids]
        random.shuffle(pool)
        n_fill   = max(0, self.START_COUNT - len(fixed))
        start    = fixed + pool[:n_fill]
        leftover = pool[n_fill:]

        # Die Gottesoptionen treten nicht mehr zum Start an, sondern liegen in
        # der Fernen Zukunft: man muss sie sich dort erst aussuchen.
        weitere = leftover + special + god_cards
        # Blutmond 3× zusätzlich in die Ferne Zukunft mischen (wie bisher; die
        # natürliche Kopie steckt bereits in `special`).
        for data in BASE_OPTION_DATA:
            if data[0] == 'Blutmond':
                for _ in range(3):
                    weitere.append(make_option_card(data))
                break
        random.shuffle(weitere)
        self.weitere_optionen_pile = weitere
        self.draw_pile = list(start)
        random.shuffle(self.draw_pile)

    def _init_deck_testversion(self, character=None):
        """(TESTVERSION) Deck aus ct_choices statt einzelner Optionspaare.
        Starthand = charakter-assoziierte Choices (Altganove: die 6 Kontakt-Senken;
        Aspirant: 5 zufällige). Rest (übrige Choices, nicht-paarige Optionen, Senken,
        Gottesoptionen, Blutmond) in Weitere Optionen. Schließer hängt __init__ an."""
        from cards import make_choice_card
        pairs = choice_pairs()                                   # (a, b, res) × 15
        choice_entries = [(make_choice_card(a, b), res) for a, b, res in pairs]
        paired = {n for a, b, _ in pairs for n in (a, b)}
        individual = [make_option_card(d) for d in effective_base_option_data()
                      if d[0] not in paired]

        # Kontakt-Senke = Option, deren Paar-Partner eine entfernte Kontakt-QUELLE
        # ist (genau die 6 Umkehrungen der entfernten Quellen).
        from carddata import GEGENKARTE_PAIRS
        from carddata_test import ENTFERNEN
        kontakt_sinks = [c for c in individual
                         if GEGENKARTE_PAIRS.get(c.name) in ENTFERNEN]
        other_indiv   = [c for c in individual if c not in kontakt_sinks]
        god_cards     = [make_divine_option_card(res, 1) for res in GOD_OPTION_RESOURCES]
        all_choices   = [c for c, _ in choice_entries]

        main_res   = character.get('main_res') if character else None
        deck_prios = character.get('start_deck_prios') if character else None

        if main_res == 'kontakt':                # Altganove: 6 Kontakt-Senken
            start        = list(kontakt_sinks)
            rest_choices = all_choices
            rest_indiv   = other_indiv
        elif main_res is None:                   # Aspirant: 5 zufällige Choices
            random.shuffle(all_choices)
            start        = all_choices[:5]
            rest_choices = all_choices[5:]
            rest_indiv   = other_indiv + kontakt_sinks
        else:                                    # nach main_res / start_deck_prios
            target       = set(deck_prios) if deck_prios else {main_res}
            start        = [c for c, res in choice_entries if res & target]
            rest_choices = [c for c, res in choice_entries if not (res & target)]
            rest_indiv   = other_indiv + kontakt_sinks

        # 'in_starthand' (Jobkarte) gilt auch hier: aus der Reserve heraus und
        # fest in die Starthand.
        forced     = [c for c in rest_indiv if getattr(c, 'in_starthand', False)]
        rest_indiv = [c for c in rest_indiv if not getattr(c, 'in_starthand', False)]
        start      = list(start) + forced

        weitere = rest_choices + rest_indiv + god_cards
        for data in BASE_OPTION_DATA:            # Blutmond 3× zusätzlich (wie normal)
            if data[0] == 'Blutmond':
                for _ in range(3):
                    weitere.append(make_option_card(data))
                break
        random.shuffle(weitere)
        self.weitere_optionen_pile = weitere
        self.draw_pile = list(start)
        random.shuffle(self.draw_pile)

    def _init_tutorial_deck(self):
        """Baut ein festes Tutorial-Deck: Wahlkarten + eine Operation + Schließer.

        Keine Gottesoptionen, keine Gefahren, keine Wissensvoraussetzungen.
        Alle Hide-Flags werden gesetzt, sodass der Renderer nur Kern-UI zeigt.
        """
        # Startressourcen
        self.resources['geld']    = 5
        self.resources['vorrat']  = 4
        self.resources['kultist'] = 3
        self.resources['wissen']  = 0   # spielt keine Rolle, da alle Schwellen = 0

        # Alle Wissensvoraussetzungen deaktivieren
        self.slot_wissen_thresholds = [0] * SLOT_COUNT

        # Weitere/Unbenutzte leer halten
        self.weitere_optionen_pile    = []
        self.archiv_pile = []

        # Alle Karten landen stets auf dem Ablagestapel (keine Unbenutzte-Pile)
        self.push_off_to_discard_rounds = 9999

        # Gefahren-Upgrade-System komplett deaktiviert
        self.tutorial_no_danger = True

        # Das Rundenende-Interface der Fernen Zukunft bleibt zunächst aus (es
        # unterbräche jeden Reshuffle) und wird für seine eigene Demo einmal
        # freigeschaltet. Der Kultisten-Blick kostet im Tutorial GENAU so viel
        # wie im Spiel – ein Sonderpreis verwirrt mehr, als er erspart; das
        # Tutorial legt stattdessen genug Kultisten bereit.
        self.tutorial_no_ferne_wahl  = True

        # Render-Gates
        self.tutorial_hide_storage    = True
        self.tutorial_hide_weitere    = True
        self.tutorial_hide_archiv = True
        self.tutorial_hide_abreise    = True

        # Das Startdeck besteht aus WAHLKARTEN, nicht aus Einzeloptionen – so
        # kommen Optionen auch im echten Spiel herein. Das erste Paar ist die
        # Demokarte des Wahlkarten-Schritts und liegt hier deshalb nicht mit
        # im Stapel (tutorial._demo_choice legt es einzeln oben auf).
        from cards import make_tutorial_choice
        from carddata import TUTORIAL_CHOICE_PAIRS
        choices = [make_tutorial_choice(i)
                   for i in range(1, len(TUTORIAL_CHOICE_PAIRS))]

        # Tutorial-Operation (aus INSERT_CARD_DATA)
        op_card = make_insert_card('tut_operation_start')

        random.shuffle(choices)
        # Op-Karte deterministisch in die Mitte des Stapels.
        mitte = len(choices) // 2
        self.draw_pile = (choices[:mitte] + [op_card] + choices[mitte:]
                          + [make_schließer_card()])

    def rebuild_for_tutorial_teil2(self):
        """Setzt das Tutorial-Spielfeld für Teil 2 zurück: neues Deck, alle Slots leer.

        Wird aus dem TutorialController beim Übergang nach Teil 1 aufgerufen.
        Die Hide-Flags bleiben initial auf True – Teil 2 deckt sie Schritt für
        Schritt auf.
        """
        from cards import Card, make_schließer_card
        from config import CT_OPTION

        self.slots                = [None] * SLOT_COUNT
        self.flying_cards         = []
        self.flying_resources     = []
        self.draw_pile            = []
        self.discard_pile         = []
        self.storage_slots        = [None, None]
        self.storage_active       = [False, False]
        self.selection            = []
        self.kombi_flash_cards    = set()
        self.kombi_flash_t        = 0.0
        self.schutz_info_sprite   = None
        self.shuffle_state        = 'idle'
        self.shuffle_t            = 0.0
        self._shuffle_bucket      = []
        self.pending_dual         = None
        self._dual_queue          = []
        self._resolve_queue       = []
        self._resolve_finish      = None
        self._wunden_queue        = []
        self._folge_choices       = []
        self.pending_folge_choice = None
        self.pile_browse          = None
        self.weitere_viewing      = None
        self.archiv_viewing   = None
        self.ferne_wahl           = None
        self._ferne_picks         = None
        self.weitere_optionen_pile    = []
        self.archiv_pile = []

        # Ressourcen für Teil 2 (genug für Speicherslots und Demos)
        self.resources['geld']     = 10
        self.resources['vorrat']   = 3
        self.resources['kultist']  = 0    # bekommt 3 in Step 16
        self.resources['wissen']   = 20   # alle Slot-Schwellen aufgedeckt
        self.resources['kontakt']  = 2
        self.resources['reliquie'] = 0
        self.resources['verdacht'] = 0

        # Alle Wissensvoraussetzungen weiterhin 0
        self.slot_wissen_thresholds = [0] * SLOT_COUNT

        # Render-Gates: bleiben verborgen, werden Schritt-für-Schritt aufgedeckt
        self.tutorial_hide_storage    = True
        self.tutorial_hide_weitere    = True
        self.tutorial_hide_archiv = True
        self.tutorial_hide_abreise    = True

        # Karten für freies Spiel (kein Verbrauch von Kultisten!)
        def _o(name, ins, outs):
            return Card(CT_OPTION, name, ins, outs, uses=1)
        options = [
            _o('Anwerbung',       [('geld', 1, False)], [('kultist', 2, False)]),
            _o('Geheimes Wissen', [('geld', 1, False)], [('wissen',  2, False)]),
            _o('Verborgene Gabe', [('vorrat', 1, False)], [('reliquie', 1, False)]),
            # Regulärer Reliquienkurs (5 Geld = 1 Reliquie). Die übrigen Karten
            # dieses Decks bleiben bewusst zu billig: Teil 1 soll seine zwei
            # Reliquien in wenigen Zügen erreichen, hier hängt kein Ziel dran.
            _o('Ritualfond',      [('geld', 5, False)], [('reliquie', 1, False)]),
        ]
        import random as _random
        _random.shuffle(options)
        self.draw_pile = options + [make_schließer_card()]

    def _apply_character(self, char):
        """Wendet Startressourcen, Startgefahren und Startkarten eines Charakters an."""
        if char.get('id') == 'agent':
            self.push_off_to_discard_rounds = 2
        # Nur wer wirklich Schutz mitbringt, bekommt die Infokarte aufs Archiv.
        if self.push_off_to_discard_rounds > 0:
            self.schutz_info_sprite = InfoCardSprite(ARCHIV_X, ARCHIV_Y)

        # TESTVERSION: Startressourcen halbieren (aufgerundet, z.B. 5→3, 13→7)
        def _maybe_halve(v):
            return -(-v // 2) if config.TESTVERSION else v

        # Startressourcen überschreiben die Standardwerte
        for res, val in char.get('start_res', {}).items():
            self.resources[res] = _maybe_halve(val)

        # Startgefahren: Level setzen und Gefahrenkarte sofort einmischen
        for res, level in char.get('start_dangers', []):
            self.danger_levels[res] = level
            danger_card = make_danger_card(res, level)
            idx = random.randint(0, len(self.draw_pile))
            self.draw_pile.insert(idx, danger_card)

        # Startkarten: ins Deck mischen
        for entry in char.get('start_cards', []):
            kind = entry[0]
            if kind == 'resource':
                res         = entry[1]
                infinite    = entry[2]
                amount      = entry[3] if len(entry) > 3 else 1
                if infinite:
                    amount = _maybe_halve(amount)
                extra_flags = entry[4] if len(entry) > 4 else set()
                card = make_resource_card(res, infinite=infinite, amount=amount)
                for _f in extra_flags:
                    setattr(card, _f, True)
                idx  = random.randint(0, len(self.draw_pile))
                self.draw_pile.insert(idx, card)
                prefix = (f'∞×{amount} ' if infinite and amount > 1 else
                          '∞ ' if infinite else '')
            elif kind == 'special':
                _, key = entry
                card = make_special_card(key)
                idx  = random.randint(0, len(self.draw_pile))
                self.draw_pile.insert(idx, card)
            elif kind == 'insert':
                _, key = entry
                card = make_insert_card(key)
                if getattr(card, 'fixplatz_speicher_2', False):
                    # Fixplatz: direkt auf Speicher 2 (bypass Geld-Voraussetzung)
                    sp = CardSprite(card, STORE_X[1], STORE_Y, face_down=False)
                    self.storage_slots[1] = sp
                else:
                    idx = random.randint(0, len(self.draw_pile))
                    self.draw_pile.insert(idx, card)
            elif kind == 'raecher_eternal':
                card = make_raecher_eternal_card(1)
                ziel = entry[1] if len(entry) > 1 else 'nachzieh'
                if ziel == 'fixplatz':
                    # Er beginnt sichtbar auf seinem Fixplatz (Slot 1) – die
                    # Uhr läuft ab dem ersten Zug, nicht erst, wenn er zufällig
                    # gezogen wird.
                    fx = getattr(card, 'fixplatz_slot', 1) - 1
                    self.slots[fx] = CardSprite(card, SLOT_X[fx], SLOT_Y[fx],
                                                face_down=False)
                elif ziel == 'ablage':
                    self.discard_pile.append(card)
                else:
                    idx = random.randint(0, len(self.draw_pile))
                    self.draw_pile.insert(idx, card)

        # Gefallener Engel: die Abreise läuft von der ersten Sekunde an – das
        # ist sein ganzes Spiel. Bewusst OHNE can_start_abreise(): er hat zu
        # Beginn weder Geld noch Vorrat, der Packer hängt also erst einmal fest
        # und wird gelb. Genau das erzählt die Karte „Euch geb' ich nimmer her".
        if char.get('id') == 'gefallener_engel':
            self.abreise_mode  = 'packing'
            self.abreise_step  = 0
            self.abreise_score = 0
            self.abreise_fail  = None

    def _sort_liegt_unten(self):
        schließer  = [c for c in self.draw_pile if getattr(c, 'schließer', False)]
        oben_cards = [c for c in self.draw_pile
                      if getattr(c, 'liegt_oben', False) and not getattr(c, 'schließer', False)]
        bottom     = [c for c in self.draw_pile
                      if getattr(c, 'liegt_unten', False) and not getattr(c, 'schließer', False)
                      and not getattr(c, 'liegt_oben', False)]
        middle     = [c for c in self.draw_pile
                      if not getattr(c, 'liegt_unten', False) and not getattr(c, 'liegt_oben', False)
                      and not getattr(c, 'schließer', False)]
        random.shuffle(oben_cards)
        random.shuffle(bottom)
        self.draw_pile = oben_cards + middle + bottom + schließer

    @staticmethod
    def _is_operation_or_ritual(card):
        """True für Operations-/Ritual-(Stufen-)Karten. Solche Karten dürfen NICHT
        Ziel von Bewährtes Vorgehen, Egbert-/Wiederverwertungs-Rabatt o.ä. sein."""
        return (getattr(card, 'operation', False)
                or getattr(card, 'ritual', False)
                or getattr(card, 'ritual_auftakt', False)
                or getattr(card, 'operation_stufe', None) is not None)

    def _apply_pending_target(self, sp):
        """Wendet ein aktives pending_card_target (Bewährtes Vorgehen / Egbert- bzw.
        Wiederverwertungs-Rabatt / swap) auf die Karte des Sprites `sp` an.
        Funktioniert für HAUPT- und SPEICHERSLOTS gleichermaßen. Erfolg löscht
        pending_card_target; Fehlklicks lassen es aktiv (Spieler kann erneut
        wählen). Reine Logik – die Aufrufer geben nach dem Aufruf zurück.

        Wahlkarten (CT_CHOICE) sind NUR für die Rabatt-Modi gültige Ziele – der
        Rabatt wird beim Auflösen ans Kind vererbt (siehe click_choice_half)."""
        tgt = sp.card
        mode = self.pending_card_target['mode']
        if mode == 'flip_buy':
            # Eigene Gültigkeitsregeln (s. flip_target_valid) – die Prüfkette
            # unten passt hier nicht, weil ein Flip-Ziel auch einseitig sein darf.
            if self.flip_target_valid(sp):
                self._flip_buy(sp)
            return
        rabatt_mode = mode in ('egbert_rabatt', 'wiederverwertung_rabatt')
        if tgt.card_type == CT_CHOICE:
            if not rabatt_mode:
                return
            if sp.face_down:
                return
        else:
            if tgt.card_type != CT_OPTION or getattr(tgt, 'divine_option', False):
                return
            if sp.face_down:
                return
            if self._is_operation_or_ritual(tgt):
                return
        if mode == 'boost':
            amt = self.pending_card_target.get('amount', 1)
            tgt.uses += amt
            if getattr(tgt, 'scalable', False):
                tgt.original_uses += amt   # n dauerhaft anheben (k folgt)
        elif mode == 'egbert_rabatt':
            if getattr(tgt, 'passiv', False):
                return
            if getattr(tgt, 'rabatt_50', False):
                return
            tgt.rabatt_20 = True
            tgt.flags.add('rabatt_20')
        elif mode == 'wiederverwertung_rabatt':
            if getattr(tgt, 'passiv', False):
                return
            if getattr(tgt, 'rabatt_50', False):
                return
            tgt.rabatt_20 = True
            tgt.flags.add('rabatt_20')
        else:  # swap → Karte durch ihre Gegenkarte ersetzen
            if tgt.gegenkarte_key is None:
                return
            gegenkarte = make_gegenkarte(tgt)
            if gegenkarte is None:
                return
            sp.card = gegenkarte
        self.pending_card_target = None

    @staticmethod
    def _erleuchtung_discard_erlaubt(card):
        """Schließer sind als Erleuchtung+-Ziel gesperrt. Sie erreichen die Ablage
        sonst ohne `schließer_trigger_reshuffle`, landen also über
        _arrive_normal_landing statt über _fire_schließer_discard: ihre
        Folgekarten (Entferne/WirdZu) blieben aus und der Zyklus fröre ein. Beim
        Eremiten wäre das fatal – ein abgelegtes Morgengrauen hält
        `morgengrauen_phase()` dauerhaft wahr, während _play_zeit_feint_anim die
        Karte weder im Slot noch im Nachziehstapel findet: Enter tut dann gar
        nichts mehr."""
        return not getattr(card, 'schließer', False)

    def _erleuchtung_discard_target(self, target_sp, clear_target_slot):
        """Erleuchtung+: legt die Zielkarte (target_sp) UND die Erleuchtungskarte
        (im Hauptslot `pending_erleuchtung_discard`) auf die Ablage und zieht nach.
        `clear_target_slot()` leert den Slot der Zielkarte – Haupt- ODER
        Speicherslot, damit auch gespeicherte Karten abgelegt werden können."""
        if not self._erleuchtung_discard_erlaubt(target_sp.card):
            return                      # Klick verpufft, Auswahlmodus bleibt offen
        target_sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
        target_sp.discard_on_arrive = target_sp.card.card_type in (CT_OPTION, CT_DANGER)
        self.flying_cards.append(target_sp)
        clear_target_slot()
        src    = self.pending_erleuchtung_discard
        src_sp = self.slots[src] if src is not None else None
        if src_sp is not None:
            self.slots[src] = None
            src_sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
            src_sp.discard_on_arrive = src_sp.card.card_type in (CT_OPTION, CT_DANGER)
            self.flying_cards.append(src_sp)
        self.pending_erleuchtung_discard = None
        if self.draw_pile:
            self._cascade_draw()

    def _apply_lange_hand_click_if_valid(self, sp):
        """Lange-Hand-Schwur auf eine sichtbare, nicht-passive Nicht-Götter-Option
        (Haupt- ODER Speicherslot) vergeben.

        Operations- und Ritualstufen sind ausgenommen – dieselbe Regel wie bei
        Bewährtes Vorgehen / Egbert / Wiederverwertung (_apply_pending_target).
        Sonst würde eine Operationsstufe zu CT_DANGER: sie liefe nicht mehr über
        _arrive_normal_landing, der Ritual-Abbruch fiele aus, und die Kette wäre
        beim ersten ungenutzten Schieben tödlich statt nur verloren."""
        card = sp.card
        if (card.card_type == CT_OPTION
                and not getattr(card, 'passiv', False)
                and not getattr(card, 'divine_option', False)
                and not self._is_operation_or_ritual(card)
                and not sp.face_down):
            self._apply_lange_hand_click(card)

    # ── Gefahrenziel ──────────────────────────────────────────────────────────

    def next_danger_target(self):
        """Ressource, die beim nächsten Shuffle betroffen wäre (meiste Einheiten, linkeste bei Gleichstand)."""
        max_val = max(self.resources.get(r, 0) for r in RES_ORDER)
        return next(r for r in RES_ORDER if self.resources.get(r, 0) == max_val)

    # ── Erleuchtung ───────────────────────────────────────────────────────────

    def erleuchtung_active(self):
        return any(
            sp is not None and sp.card.extra in ('erleuchtung', 'erleuchtung_discard')
            for sp in self.slots
        )

    # ── Animation-Tick ────────────────────────────────────────────────────────

    # ── Flip-Kauf: „Lies die Litanei rückwärts" ──────────────────────────────

    def is_flipped(self, card):
        return id(card) in self._flip_cards

    @staticmethod
    def _swap_sides(card):
        """Die getauschten Seiten – reine Leseoperation, `card` bleibt unberührt."""
        return list(card.outputs), list(card.inputs)

    def flip_target_valid(self, sp):
        """Gültiges Ziel für den Flip-Kauf? Die Karte muss eine echte, offene,
        nicht-passive Option sein. Rituale/Operationen bleiben außen vor, weil
        ihre Stufenlogik einen verdrehten Kauf nicht kennt."""
        if sp is None or sp.face_down:
            return False
        card = sp.card
        if card.card_type != CT_OPTION:
            return False
        if getattr(card, 'passiv', False) or getattr(card, 'divine_option', False):
            return False
        if self._is_operation_or_ritual(card):
            return False
        if getattr(card, 'extra', None) == 'flip_buy_once':
            return False          # nicht sich selbst / keine zweite Litanei
        return True

    def flip_anim_locked(self):
        """True, während eine gekaufte Karte zurückrotiert – Eingaben sperren."""
        return self.flip_return_sp is not None

    def _tick_flip(self, dt):
        step = 180.0 * (dt / self.FLIP_DURATION)

        # Rückrotation der gekauften Karte: erst zurückdrehen, dann committen
        # (der Commit lässt sie regulär auf den Ablagestapel fliegen).
        if self.flip_return_sp is not None:
            self.flip_return_angle = max(0.0, self.flip_return_angle - step)
            if self.flip_return_angle <= 0.0:
                self.flip_angles.pop(id(self.flip_return_sp), None)
                self.flip_return_sp = None
                self.commit_turn()
                self.do_pack_step()
            return

        # Hover-Rotation: das gehoverte Ziel dreht auf 180°, alles andere zurück.
        if self.pending_card_target is None or \
                self.pending_card_target.get('mode') != 'flip_buy':
            self.flip_angles.clear()
            self.flip_hover_id = None
            return
        for key in list(self.flip_angles):
            if key != self.flip_hover_id:
                a = self.flip_angles[key] - step
                if a <= 0.0:
                    del self.flip_angles[key]
                else:
                    self.flip_angles[key] = a
        if self.flip_hover_id is not None:
            a = self.flip_angles.get(self.flip_hover_id, 0.0)
            self.flip_angles[self.flip_hover_id] = min(180.0, a + step)

    def flip_angle_of(self, sp):
        if self.flip_return_sp is sp:
            return self.flip_return_angle
        return self.flip_angles.get(id(sp), 0.0)

    def _flip_buy(self, sp):
        """Löst den Flip-Kauf aus: Zielkarte verdreht in die Auswahl legen und
        die Rückrotation starten. Bezahlt/angewendet wird sie danach über den
        normalen Commit-Pfad – mit getauschten Seiten und invertierten
        Gefahr-Deltas, beides nur beim Auslesen."""
        card = sp.card
        self._flip_cards.add(id(card))
        flipped_in, _ = self._swap_sides(card)
        if not self.can_pay(flipped_in, self.preview_after_selection(), card=card):
            self._flip_cards.discard(id(card))
            return False
        idx = next((i for i, s in enumerate(self.slots) if s is sp), None)
        if idx is None:
            self._flip_cards.discard(id(card))
            return False
        self.selection.append({'kind': 'slot', 'idx': idx, 'card': card})
        self._resolve_card_duals(card)
        self.pending_card_target = None
        # Zurückdrehen (inputgesperrt), danach schließt _tick_flip den Zug ab.
        self.flip_return_sp    = sp
        self.flip_return_angle = self.flip_angles.get(id(sp), 180.0) or 180.0
        self.auto_push_flush   = True
        return True

    # ── push(N): Auto-Commit-Sequenz ─────────────────────────────────────────

    def _awaiting_player_input(self):
        """True, wenn das Spiel gerade auf eine Spielerentscheidung wartet. Die
        Auto-Push-Sequenz pausiert dann UND gibt die Eingaben frei – sonst
        könnte eine Folgekarten-Wahl mitten in der Sequenz das Spiel verklemmen.

        Dazu zählen ausdrücklich auch die reinen QUITTIER-Overlays (Gefahren-
        Eskalation, Kultistenflucht, Abreise-Warnung). Die standen früher nicht
        in dieser Liste: löste ein Auto-Commit ein Gefahrenupgrade aus, blieb das
        Overlay stehen, während die Kette im Hintergrund weiterlief – und weil
        auto_push_active() die Eingaben gesperrt hielt, ließ es sich nicht einmal
        wegklicken. Jetzt hält die Kette an, bis quittiert ist. Nur das Overlay
        selbst bleibt bedienbar: die Hauptschleife behandelt diese Modale ganz
        vorn und verschluckt (`continue`) jeden anderen Klick."""
        return (self.pending_dual is not None
                or self.pending_folge_choice is not None
                or self.pending_card_target is not None
                or self.pending_storage_select is not None
                or self.pending_erleuchtung_discard is not None
                or self.weitere_viewing is not None
                or self.archiv_viewing is not None
                or self.pile_browse is not None
                or self.ferne_wahl is not None
                or self.abreise_confirm is not None
                or self.danger_announcement is not None
                or self.kultist_announcement is not None
                or bool(getattr(self, 'abreise_warning_popup', None)))

    def auto_push_active(self):
        """True, solange die Sequenz läuft UND keine Spielereingabe erwartet wird
        → Eingaben in der Hauptschleife sperren."""
        return self.auto_push_remaining > 0 and not self._awaiting_player_input()

    def start_auto_push(self, n):
        """Fordert N zusätzliche Zugbestätigungen an (Abstand AUTO_PUSH_INTERVAL).

        ALLGEMEINE REGEL: offene Züge und neu hinzukommende ADDIEREN sich, egal
        woher sie stammen. Das gilt für jede Quelle gleichermaßen – eine benutzte
        Zug-Karte (Sperrarchiv, Schwäche-/Verletzungsgefahr) genauso wie ein
        Schwächeanfall, der während einer laufenden Sequenz herausgeschoben wird.
        Zuweisen statt addieren wäre falsch: es würde die Restzüge verkürzen,
        statt sie zu verlängern.

        Takt und Event-Queue-Flush werden nur beim START einer Sequenz gesetzt.
        Nachschläge dürfen den laufenden 0,8-s-Takt nicht neu anwerfen und nicht
        mittendrin die Eingabe-Queue leeren.

        AUTO_PUSH_MAX ist eine reine Aufhäng-Sicherung, keine Design-Grenze:
        schiebt ein Push im Mittel k/N Anfälle heraus (k Anfälle bei N
        Deckkarten), liegt der Wachstumsfaktor bei 2k/N und die Kaskade läuft
        sich normalerweise von selbst tot. Erst bei sehr kleinem, fast nur aus
        Anfällen bestehendem Deck kippt sie – dafür der Deckel."""
        if n <= 0:
            return
        if self.auto_push_remaining <= 0:
            # Neue Sequenz: Takt setzen und die Hauptschleife die Event-Queue
            # leeren lassen. Bei einer laufenden Sequenz beides NICHT anfassen.
            self.auto_push_timer = self.AUTO_PUSH_INTERVAL
            self.auto_push_flush = True
        self.auto_push_remaining = min(self.AUTO_PUSH_MAX,
                                       self.auto_push_remaining + n)

    def _tick_auto_push(self, dt):
        if self.auto_push_remaining <= 0:
            return
        if self._awaiting_player_input():
            return                      # wartet auf den Spieler – Uhr steht
        if self.is_animating() or self.is_shuffling():
            return                      # erst auslaufen lassen, dann weiter
        self.auto_push_timer -= dt
        if self.auto_push_timer > 0.0:
            return
        self.auto_push_timer = self.AUTO_PUSH_INTERVAL
        if self.commit_turn(auto=True):
            self.auto_push_remaining -= 1
            self.do_pack_step()
        # commit_turn == False → blockiert (z.B. Schützer-Flug); nächster
        # Intervall-Tick versucht es erneut, remaining bleibt stehen.

    # ── Auto-Commit einer Zug-Karte (mit Doppelklick-Karenz) ─────────────────

    def _schedule_auto_commit(self, kind, idx):
        """Merkt den Auto-Commit einer eben angeklickten „X Züge"-Karte vor.
        `kind`/`idx` = Herkunft der Karte ('slot' 0–11 bzw. 'storage' 0–1);
        nur Klicks auf genau diese Karte dürfen während der Karenz noch durch,
        damit der Doppelklick zum Speichern eine Chance hat."""
        self._auto_commit_pending = {'kind': kind, 'idx': idx}
        self._auto_commit_timer   = self.AUTO_COMMIT_DELAY

    def cancel_auto_commit(self):
        """Nimmt einen vorgemerkten Auto-Commit zurück – der Doppelklick hat ihn
        abgefangen (Karte wandert in den bzw. aus dem Speicher)."""
        self._auto_commit_pending = None
        self._auto_commit_timer   = 0.0

    def auto_commit_blocked(self):
        """True, solange ein Auto-Commit auf seine Karenz wartet: EINFACHklicks
        auf Karten sind dann tot.

        Bewusst pauschal, nicht nur für andere Karten. Zum einen ließe sich sonst
        in den 0,35 s eine zweite Karte dazuwählen, die dann unbeabsichtigt mit
        bestätigt würde. Zum anderen ist die Karenz um 50 ms LÄNGER als das
        Doppelklick-Fenster – ein Klick in dieser Lücke käme als Einfachklick auf
        die schon gewählte Karte an, nähme sie wieder aus der Auswahl, und der
        Timer bestätigte gleich darauf einen leeren Zug. Die einzige Eingabe, die
        während der Karenz zählen soll, ist der Doppelklick, und der läuft an
        click_slot/click_storage_slot vorbei über double_click_*."""
        return self._auto_commit_pending is not None

    def _tick_auto_commit(self, dt):
        if self._auto_commit_pending is None:
            return
        if self._awaiting_player_input():
            return                      # wartet auf den Spieler – Uhr steht
        self._auto_commit_timer -= dt
        if self._auto_commit_timer > 0.0:
            return
        self._auto_commit_timer = 0.0
        # commit_turn räumt die Vormerkung selbst ab, sobald der Zug wirklich
        # durchgeht. Blockiert er (z.B. Schützer-Flug), bleibt sie stehen und
        # der nächste Frame versucht es erneut – wie bei _tick_auto_push.
        self.commit_turn()

    def tick(self, dt):
        if self.death_anim is not None:
            # Ab dem Spielende steht das Brett still – nur noch die
            # Todesanimation läuft, alles andere ist eingefroren.
            self.death_anim.tick(dt)
            return
        self._tick_flip(dt)
        self._tick_flip_cooldown(dt)
        # Vor den Auto-Takten: solange ein Commit noch Karten abarbeitet oder
        # eine Wunde auf ihren Einflug wartet, meldet is_animating() „busy" und
        # die beiden Auto-Takte halten von selbst an.
        self._tick_resolve(dt)
        self._tick_wunden_queue(dt)
        self._tick_auto_commit(dt)
        self._tick_auto_push(dt)
        if self.waechter_heartbeat_t > 0.0:
            self.waechter_heartbeat_t = max(0.0, self.waechter_heartbeat_t - dt)
        if self.kombi_flash_t > 0.0:
            self.kombi_flash_t = max(0.0, self.kombi_flash_t - dt)
            if self.kombi_flash_t == 0.0:
                self.kombi_flash_cards = set()
        self._refresh_dynamic_cards()
        self._tick_raserei_live()
        for i, sp in enumerate(self.slots):
            if sp:
                sp.tick(dt)

        for sp in self.storage_slots:
            if sp:
                sp.tick(dt)

        self._tick_raecher_lunge()

        next_fa = []
        for fa in self.flying_resources:
            fa['t'] = min(1.0, fa['t'] + dt / fa['dur'])
            if fa['t'] < 1.0:
                next_fa.append(fa)
        self.flying_resources = next_fa

        still_flying = []
        for sp in self.flying_cards:
            sp.tick(dt)
            if sp.destroying:
                # Früh-Shatter: Karte ist während des Flugs zerstört worden →
                # Ankunftseffekte nachholen, sobald sie die Ablage erreicht.
                if getattr(sp, 'pending_arrive_destroyed', False) and sp.has_arrived():
                    sp.pending_arrive_destroyed = False
                    self._arrive_destroyed_effects(sp)
                if not sp.destroy_done():
                    still_flying.append(sp)
            elif sp.has_arrived():
                # Schützer (Wächter / Rächer in Ketten) hat die Ablage erreicht
                if getattr(sp, 'schützer_phase', None) == 'to_discard':
                    # Schützer an der Ablage angekommen: Leben abziehen (= Level
                    # der Gefahr, Rächer pauschal 3), danach ggf. die S/V-Kaskade
                    # einmal herabstufen.
                    sp.schützer_phase = None
                    sp.card.uses = max(0, sp.card.uses - getattr(sp, 'schützer_uses_loss', 0))
                    if getattr(sp, 'schützer_downgrade_res', None):
                        # Zielte auf die alte S/V-Kaskade. Über _begleiter_delta
                        # entfernt es jetzt ein Hindernis statt eine Stufe.
                        self._begleiter_delta(sp.schützer_downgrade_res, -1)
                    if sp.card.uses > 0:
                        # Noch Leben übrig → zurück an den Ursprungsplatz fliegen.
                        _, _, ox, oy = sp.schützer_origin
                        sp.schützer_phase = 'back'
                        sp.move_to(ox, oy, duration=ANIM_TO_DISC * 0.7)
                        still_flying.append(sp)
                    else:
                        # Erschöpft → auflösen.
                        sp.start_destroy()
                        still_flying.append(sp)
                        self._schützer_busy_count = max(0, self._schützer_busy_count - 1)
                        if getattr(sp.card, 'insert_key', None) == 'raecher_in_ketten':
                            self._on_geketteter_raecher_removed()
                        if self._ist_mond_schützer(sp.card):
                            self._on_mond_schützer_zerstört()
                    continue
                if getattr(sp, 'schützer_phase', None) == 'back':
                    # Rückflug beendet → an den Ursprungsplatz einrasten.
                    sp.schützer_phase = None
                    kind, idx, ox, oy = sp.schützer_origin
                    placed = False
                    if kind == 'slot' and self.slots[idx] is None:
                        sp.x, sp.y = ox, oy
                        self.slots[idx] = sp
                        placed = True
                    elif kind == 'storage' and self.storage_slots[idx] is None:
                        sp.x, sp.y = ox, oy
                        self.storage_slots[idx] = sp
                        placed = True
                    if not placed:
                        # Ursprungsplatz belegt → Schützer landet auf der Ablage
                        # und verliert dabei seine Verankerung (sonst würde er
                        # sich beim nächsten Ziehen an einen fremden Slot nageln).
                        self._entanker_schützer(sp.card)
                        self.discard_pile.append(sp.card)
                    self._schützer_busy_count = max(0, self._schützer_busy_count - 1)
                    continue
                if getattr(sp, 'feint_return_to_slot', None) is not None:
                    # Morgengrauen-Finte: erste Etappe (zur Ablage) ist beendet
                    # – jetzt zurück in den ursprünglichen Slot fliegen.
                    slot_idx = sp.feint_return_to_slot
                    sp.feint_return_to_slot = None
                    if self.slots[slot_idx] is None:
                        sp.move_to(SLOT_X[slot_idx], SLOT_Y[slot_idx],
                                   duration=ANIM_TO_DISC)
                        sp.feint_landing_slot = slot_idx
                        still_flying.append(sp)
                    # Slot belegt → einfach verfallen lassen (passiert nicht im Normalfall)
                    continue
                if getattr(sp, 'feint_landing_slot', None) is not None:
                    # Zweite Etappe (zurück zum Slot) beendet → einrasten.
                    slot_idx = sp.feint_landing_slot
                    sp.feint_landing_slot = None
                    if self.slots[slot_idx] is None:
                        sp.x = SLOT_X[slot_idx]
                        sp.y = SLOT_Y[slot_idx]
                        self.slots[slot_idx] = sp
                    continue
                if getattr(sp, 'feint_return_to_draw', False):
                    # Erste Etappe (zur Ablage) beendet – jetzt zurück zum
                    # Nachziehstapel fliegen.
                    sp.feint_return_to_draw = False
                    sp.move_to(DRAW_X, DRAW_Y, duration=ANIM_TO_DISC)
                    sp.feint_landing_draw = True
                    still_flying.append(sp)
                    continue
                if getattr(sp, 'feint_landing_draw', False):
                    # Zweite Etappe (zurück zum Stapel) beendet → ans Ende
                    # einsortieren, _sort_liegt_unten setzt den Schließer wieder
                    # ganz ans Ende.
                    sp.feint_landing_draw = False
                    self.draw_pile.append(sp.card)
                    self._sort_liegt_unten()
                    continue
                if getattr(sp, 'collapsed', False):
                    # Gefahr ist während des Flugs kollabiert (durch ein
                    # Upgrade ersetzt) → ersatzlos verwerfen.
                    pass
                elif getattr(sp, 'storage_on_arrive', None) is not None:
                    si = sp.storage_on_arrive
                    sp.storage_on_arrive = None
                    sp.x = STORE_X[si]
                    sp.y = STORE_Y
                    self.storage_slots[si] = sp
                elif getattr(sp, 'restore_to_slot', None) is not None:
                    slot_idx = sp.restore_to_slot
                    sp.restore_to_slot = None
                    if self.slots[slot_idx] is None:
                        sp.x = SLOT_X[slot_idx]
                        sp.y = SLOT_Y[slot_idx]
                        self.slots[slot_idx] = sp
                    else:
                        # Slot belegt → auf Ablage
                        sp.discard_on_arrive = sp.card.card_type in (CT_OPTION, CT_DANGER)
                        self.discard_pile.append(sp.card) if sp.discard_on_arrive else None
                elif getattr(sp, 'archiv_on_arrive', False):
                    sp.card.used_this_round = False
                    self.archiv_pile.insert(0, sp.card)
                elif getattr(sp, 'to_shuffle_bucket', False):
                    self._shuffle_bucket.append(sp.card)
                elif sp.discard_on_arrive:
                    if getattr(sp, 'schließer_trigger_reshuffle', False):
                        self._fire_schließer_discard(sp.card)
                    elif (getattr(sp, 'danger_pushed', False)
                            and sp.card.card_type == CT_DANGER):
                        # Geschobene (NICHT genutzte) Gefahr erreicht die Ablage.
                        self._arrive_pushed_danger(sp, still_flying)
                    elif self._destroyed_on_discard(sp.card):
                        self._arrive_destroyed(sp, still_flying)
                    else:
                        self._arrive_normal_landing(sp, still_flying)
            else:
                still_flying.append(sp)
        self.flying_cards = still_flying
        if self.schutz_info_sprite is not None:
            self.schutz_info_sprite.tick(dt)
            if self.schutz_info_sprite.destroy_done():
                self.schutz_info_sprite = None

        # Speicherslots haben keine laufende Geld-Bedingung mehr: einmal aktiviert
        # bleibt eine gelegte Karte liegen, egal wie das Geld schwankt. Sie wird nur
        # verdrängt, wenn eine Fixplatz-Karte denselben Slot einnimmt.

        now_erleuchtung = self.erleuchtung_active()
        if now_erleuchtung != self._erleuchtung_was_active:
            self._erleuchtung_was_active = now_erleuchtung
            self.trigger_slot_flips()

        # Robuste Wissens-Synchronisation: Durch Push-/Flip-Timing kann eine
        # Karte in einem Zustand hängenbleiben, der nicht zur Wissensschwelle
        # passt – z.B. eine Karte, die gerade von zugedeckt zu aufgedeckt
        # flippt, während das Wissen unter die Schwelle fällt: trigger_slot_flips
        # überspringt laufende Flips, und nach Abschluss des Flips prüft niemand
        # mehr nach → der Slot bleibt fälschlich offen. Sobald nichts mehr
        # fliegt/mischt, gleichen wir den Flip-Zustand aller Slots verlässlich an
        # die aktuelle Schwelle an. trigger_slot_flips ist idempotent (lässt
        # bereits korrekte oder laufende Karten unangetastet), daher pro Frame
        # gefahrlos.
        if not self.is_animating() and not self.game_over and not self.game_won:
            self.trigger_slot_flips()

        if self.shuffle_state == 'gather':
            self.shuffle_t += dt
            if not self.flying_cards and self.shuffle_t >= 0.2:
                self.shuffle_state = 'shuffle'
                self.shuffle_t     = 0.0
        elif self.shuffle_state == 'shuffle':
            self.shuffle_t += dt
            if self.shuffle_t >= self.shuffle_duration:
                self._finalize_shuffle()
                self.shuffle_state = 'idle'
                self.shuffle_t     = 0.0

        # Auto-Reshuffle: sobald nach einem Zug (z.B. Spacebar) sowohl der
        # Nachziehstapel als auch alle Slots leer sind und nichts mehr fliegt,
        # wird automatisch gemischt. Der Flug-Check fehlte im _finalize_commit,
        # weshalb das vorher hängenblieb, bis manuell ENTER gedrückt wurde.
        if (self.shuffle_state == 'idle'
                and not self.game_over and not self.game_won
                and not self.flying_cards
                and not self.draw_pile
                and all(s is None for s in self.slots)
                and self.pending_dual is None
                and self.pending_folge_choice is None
                and self.danger_announcement is None
                and self.pending_erleuchtung_discard is None
                and self.ferne_wahl is None
                and self.pending_card_target is None):
            self._pending_manual_reshuffle = False
            self.reshuffle_with_consumption()
        elif (self._pending_manual_reshuffle
                and self.shuffle_state == 'idle'
                and not self.game_over and not self.game_won
                and not self.flying_cards
                and self.pending_dual is None
                and self.pending_folge_choice is None
                and self.danger_announcement is None):
            self._pending_manual_reshuffle = False
            self.reshuffle_with_consumption()

    # ── Ablage-Ankunft (aus tick extrahiert; verhaltensgleich) ───────────────
    # Eine fliegende Karte erreicht den Ablagestapel. Reihenfolge der Fälle ist
    # bedeutsam und entspricht 1:1 der früheren Inline-if/elif-Kette in tick().

    def _destroyed_on_discard(self, card):
        """True, wenn die Karte beim Erreichen der Ablage zerstört wird – gemäß
        ihrer disposition und ihrem Benutzt-Status dieser Runde."""
        d = getattr(card, 'disposition', DISP_KEEP)
        if d == DISP_EINMALIG:
            return True
        if d == DISP_ABNUTZUNG:
            return getattr(card, 'used_this_round', False)
        if d == DISP_VERGAENGLICH:
            return not getattr(card, 'used_this_round', False)
        return False

    def _maybe_early_shatter(self, sp):
        """Startet die Zersprengung schon im Flug (statt erst bei Ankunft), wenn
        die Karte zur Ablage fliegt und dort zerstört wird. Die Scherben erben die
        Fluggeschwindigkeit; die logischen Ankunftseffekte werden über
        pending_arrive_destroyed nachgeholt, sobald sie die Ablage erreicht.
        Idempotent: ein zweiter Aufruf tut nichts (Karte shattert bereits)."""
        if (sp.discard_on_arrive
                and not sp.destroying
                and not sp.has_arrived()
                and not getattr(sp, 'danger_pushed', False)
                and not getattr(sp, 'schließer_trigger_reshuffle', False)
                and self._destroyed_on_discard(sp.card)):
            dur = sp.anim_dur if sp.anim_dur > 0 else ANIM_TO_DISC
            sp.flight_vx = (sp.target_x - sp.start_x) / dur
            sp.flight_vy = (sp.target_y - sp.start_y) / dur
            sp.start_destroy()
            sp.pending_arrive_destroyed = True

    def _arrive_destroyed_effects(self, sp):
        """Logische Ankunftseffekte für zerstörte Karten (ohne start_destroy/still_flying).
        Wird direkt aus _arrive_destroyed und – bei Früh-Shatter – aus dem Flug-Loop gerufen."""
        card = sp.card
        d = getattr(card, 'disposition', DISP_KEEP)
        if d == DISP_EINMALIG and card.effekt_bei_ablage:
            res = card.resource
            amt = getattr(card, 'amount', 1)
            self.resources[res] = self.resources.get(res, 0) + amt
            if res == 'wissen':
                self.trigger_unlock_flips()
            res_idx = RES_ORDER.index(res) if res in RES_ORDER else 0
            self.flying_resources.append({
                'sx': DISC_X + CARD_W // 2,
                'sy': DISC_Y + CARD_H // 2,
                'tx': RESOURCE_BAR_X + res_idx * RESOURCE_BAR_SPACING + 25,
                'ty': RESOURCE_BAR_Y + 66,
                'res': res, 't': 0.0, 'dur': 0.45,
            })
        if d == DISP_VERGAENGLICH and getattr(card, 'objekt_der_durchsuchungen', False):
            self._remove_one_card_from_play('beschlagnahmung')
        if getattr(card, 'passiv', False):
            self._apply_danger_mods(card)
            # Passive Zug-Karten (Schwächeanfall) können nie benutzt werden –
            # ihre Züge feuern ausschließlich hier, beim Rausschieben.
            if getattr(card, 'push_extra', 0):
                self.start_auto_push(card.push_extra)
        self.discard_pile.extend(getattr(sp, 'recyc_resources', []))
        sp.recyc_resources = []

    def _arrive_destroyed(self, sp, still_flying):
        """Karte wird beim Erreichen der Ablage zerstört (disposition)."""
        self._arrive_destroyed_effects(sp)
        sp.start_destroy()
        still_flying.append(sp)

    # ── Todesanimation ────────────────────────────────────────────────────────

    def _start_death_anim(self, card, from_discard=True):
        """Startet die Niederlagen-Animation mit `card` als Schuldigem.

        Losgelegt wird immer am Ablagestapel: dort wächst die Karte auf und
        fliegt von dort in die Bildmitte.

        `from_discard=True` heißt zusätzlich, dass sie in genau diesem Moment
        auch WIRKLICH oben auf der Ablage liegt und im eingefrorenen Brett
        weggelassen werden muss – sonst stünde sie doppelt da. Das ist der
        Regelfall: eine tödliche Gefahr wird immer erst abgelegt und beendet
        dann das Spiel. Die dreizehnte Wunde ist die Ausnahme, sie erreicht die
        Ablage nie (sie kann ja gar nicht mehr gezogen werden) – sie erscheint
        auf dem Stapel und hebt beim Losfliegen wieder von ihm ab."""
        if self.death_anim is not None:
            return
        self.death_anim = DeathAnimation(card, (DISC_X, DISC_Y),
                                         hides_discard_top=from_discard)
        # Offene Zwangszüge verfallen. Ab jetzt tickt nur noch die Animation –
        # eine stehengebliebene push(N)-Sequenz käme nie zum Ende und hielte
        # die Eingabesperre der Hauptschleife für immer geschlossen.
        self.auto_push_remaining = 0
        self.cancel_auto_commit()
        # Gepufferte Tasten/Klicks verwerfen, sonst quittiert ein noch
        # nachhallender Leertasten-Anschlag die Animation sofort wieder.
        self.auto_push_flush = True

    def _arrive_pushed_danger(self, sp, still_flying):
        """UNGENUTZT geschobene Gefahr (danger_pushed) erreicht die Ablage:
        tödlich → Tod/Schutz/Mond-Downgrade; sonst Sondereffekt je Gefahrtyp
        (Beschlagnahmung, Erblindung, Raserei, Mond, statische Asyl-Gefahr)
        oder regulärer Upgrade-Collapse."""
        if getattr(sp.card, 'tödlich', False):
            is_mond = getattr(sp.card, 'mond_danger', False)
            if is_mond:
                # Mond-Gefahr auf Lv.5: Tod. Kein Schützer-Abfang – der Mond
                # ist der einzige tödliche Ausgang, gegen den kein Wächter hilft.
                self.game_over             = True
                self.game_over_danger      = sp.card.danger_for
                self.game_over_card_name   = sp.card.name
                self.game_over_card_level  = getattr(sp.card, 'danger_level', 1)
                self.discard_pile.append(sp.card)
                self.game_over_card_count  = self.danger_count(sp.card.danger_for)
                self._start_death_anim(sp.card)
            else:
                # Schützer-Abfang: der dichteste Wächter fliegt zur Ablage und
                # verhindert die Niederlage. Der frühere S/V-Sonderfall ist
                # entfallen – Schwäche und Verletzung sind keine (und schon gar
                # keine tödlichen) Gefahren mehr.
                if self._try_launch_schützer(sp.card):
                    return
                self.game_over             = True
                self.game_over_danger      = sp.card.danger_for
                self.game_over_card_name   = sp.card.name
                self.game_over_card_level  = getattr(sp.card, 'danger_level', 1)
                self.discard_pile.append(sp.card)
                self.game_over_card_count  = self.danger_count(sp.card.danger_for)
                self._start_death_anim(sp.card)
        elif getattr(sp.card, 'schwarze_wunden', 0):
            # Unerbittlicher Rächer ungenutzt auf der Ablage: er tötet nicht
            # selbst, er zeichnet. Drei Schwarze Wunden, drei Slots, die nie
            # wieder frei werden – und drei Karten weniger im Wundendeck.
            self.discard_pile.append(sp.card)
            self._spawn_schwarze_wunden(sp.card.schwarze_wunden)
        elif getattr(sp.card, 'beschlagnahmung_dynamic', False):
            # Beschlagnahmung ungenutzt → ALLE ∞-Karten des Zieltyps entfernen.
            res_target, _ = self._beschlagnahmung_target()
            self.discard_pile.append(sp.card)
            self._confiscate_all_infinite(res_target)
        elif getattr(sp.card, 'erblindung', False):
            # Die Nacht bricht herein: die Karte bringt ihre Schwellenleiter
            # selbst mit (carddata), hier steht keine Zahl mehr.
            leiter = getattr(sp.card, 'slot_schwellen', None)
            if leiter:
                self.slot_wissen_thresholds = list(leiter)
                self.trigger_unlock_flips()
            if getattr(sp.card, 'vertreibt_erleuchtung', False):
                self.vertreibt_erleuchtung_active = True
                self._entferne_seher()
            # ungenutzt_folgekarten mit wird_zu: die Karte wird beim Herausschieben
            # ERSETZT statt zerstört (Dämmerung → Mein Pulver) und läuft dann als
            # ihre neue Identität ganz normal auf die Ablage.
            if self._apply_ungenutzt_folgekarten(sp.card):
                sp.discard_on_arrive = True
                self._arrive_normal_landing(sp, still_flying)
            else:
                sp.start_destroy()
                still_flying.append(sp)
        elif getattr(sp.card, 'unsägliches_verlangen', False):
            # Raserei ungenutzt → eine Wunde, dann Karte zerstören.
            self._begleiter_delta('verletzung', 1)
            sp.start_destroy()
            still_flying.append(sp)
        elif getattr(sp.card, 'mond_danger', False):
            # Mond ungenutzt: nur noch das Mond-Upgrade. Die frühere
            # Schwäche-/Verletzungs-Senkung ist entfallen.
            self.discard_pile.append(sp.card)
            self._upgrade_danger('mond', announce=True)
        elif getattr(sp.card, 'statisch', False):
            # Statische Asyl-Gefahr ungenutzt: kein Selbst-Upgrade, +Level Verdacht
            # (Querulant zusätzlich Level-mal Verletzung-Upgrade).
            self.discard_pile.append(sp.card)
            lvl = getattr(sp.card, 'danger_level', 1)
            self.resources['verdacht'] = self.resources.get('verdacht', 0) + lvl
            res_idx = RES_ORDER.index('verdacht')
            self.flying_resources.append({
                'sx': DISC_X + CARD_W // 2,
                'sy': DISC_Y + CARD_H // 2,
                'tx': RESOURCE_BAR_X + res_idx * RESOURCE_BAR_SPACING + 25,
                'ty': RESOURCE_BAR_Y + 66,
                'res': 'verdacht', 't': 0.0, 'dur': 0.45,
            })
            if sp.card.danger_for == 'querulant':
                # Über _begleiter_delta, NICHT über _upgrade_danger: sonst würde
                # hier wieder eine Gefahrkarte „Eine Verletzung" entstehen, die
                # es seit dem Kaskaden-Ausbau gar nicht mehr geben darf. Der
                # Querulant erzeugt jetzt Wunden – und der Wächter kann sie
                # abfangen.
                self._begleiter_delta('verletzung', lvl)
        elif sp.card.danger_for == 'buergerkrieg':
            # Übeltäter ungenutzt geschoben: Karte landet auf der Ablage
            # (kehrt übers Mischen zurück, solange sie nicht bezahlt wird),
            # dazu ihr individueller Pushoff-Effekt – flaggengesteuert, dieselbe
            # Quelle wie die Effektzeile (cards.derive_effekte). Schläger nutzt
            # dafür das generische ungenutzt_danger_mods (Gefahr('verletzung',3)
            # → _begleiter_delta via _apply_danger_mod_list); für die anderen
            # drei gibt es keinen passenden Gefahr-Verb (Ressourcenbestand
            # direkt betroffen, keine Gefahrstufe).
            self.discard_pile.append(sp.card)
            self._apply_danger_mod_list(getattr(sp.card, 'ungenutzt_danger_mods', []))
            if getattr(sp.card, 'dieb_verlust', False):
                for res in ('geld', 'vorrat', 'reliquie'):
                    self.resources[res] = max(0, self.resources.get(res, 0) - 3)
            if getattr(sp.card, 'schwarzassasin_wunde', False):
                self._spawn_schwarze_wunden(1)
            if getattr(sp.card, 'blender_reset', False):
                self.resources['wissen'] = 0
        else:
            self.discard_pile.append(sp.card)
            self._upgrade_danger(sp.card.danger_for, announce=True)

    def _scalable_on_discard(self, card):
        """scalable-Karte erreicht die Ablage: Level n (=original_uses) anpassen.
        k (=uses) ist der Runden-Rest bei Ankunft:
          • k==0: vollständig genutzt → n+1 ; bei n≥3 zusätzlich +n Kontakt.
          • k==n: gar nicht genutzt  → n−1 (nur n≥2).
          • 0<k<n: teilgenutzt       → n unverändert.
        Danach k auf das (neue) n zurücksetzen."""
        n = card.original_uses
        k = card.uses
        if k == 0:
            if n >= 3:
                self.resources['kontakt'] = self.resources.get('kontakt', 0) + n
            n += 1
        elif k == n and n >= 2:
            n -= 1
        card.original_uses = n
        card.uses          = n

    def _arrive_normal_landing(self, sp, still_flying):
        """Reguläre Landung auf der Ablage (keine Gefahr-Schiebung, keine
        Zerstörungs-Disposition): Karte ablegen + Folge-Effekte (Uses-Reset,
        gierig, rabatt-Flags, Ritual-Abbruch, schwindend, verschwinde,
        effekt_bei_ablage, Recycling)."""
        # Erst die Option / Karte auf die Ablage …
        self.discard_pile.append(sp.card)
        was_used = getattr(sp.card, 'used_this_round', False)
        # scalable (TESTVERSION): Level n anpassen + Kontakt-Auszahlung
        if getattr(sp.card, 'scalable', False):
            self._scalable_on_discard(sp.card)
        # Mehrfach-Uses landen auf Ablage: Uses auf Original zurücksetzen
        elif (sp.card.card_type == CT_OPTION
                and 1 < getattr(sp.card, 'original_uses', 1)):
            sp.card.uses = getattr(sp.card, 'original_uses', 1)
        sp.card.used_this_round = False
        if getattr(sp.card, 'gierig', False) and was_used:
            self._grow_cost(sp.card)
        # Ritual ungenutzt auf Ablage: Rächer + Ritualgruppe vernichten
        # Ausnahme: ritual_auftakt (Startkarte) – fällt still weg ohne Strafe
        if getattr(sp.card, 'ritual', False) and not was_used and not getattr(sp.card, 'ritual_auftakt', False):
            if sp.card in self.discard_pile:
                self.discard_pile.remove(sp.card)
            raecher = make_raecher_card()
            self.discard_pile.append(raecher)
            ritual_gruppe = getattr(sp.card, 'ritual_gruppe', None)
            if ritual_gruppe:
                self._remove_ritual_gruppe(ritual_gruppe)
            sp.discard_on_arrive   = False
            sp.archiv_on_arrive = False
            sp.start_destroy()
            still_flying.append(sp)
        # Option ungenutzt auf Ablage: ungenutzt_danger_mods anwenden
        if (not was_used and sp.card.card_type == CT_OPTION
                and getattr(sp.card, 'ungenutzt_danger_mods', None)):
            self._apply_danger_mod_list(sp.card.ungenutzt_danger_mods)
        # Bürgerkrieg dauert an, ungenutzt geschoben (Bailout nicht bezahlt):
        # Verdacht→Lv.0 lief bereits über ungenutzt_danger_mods oben, die
        # Beschlagnahmung-Entfernung steht datengetrieben in
        # ungenutzt_folgekarten (EntferneEins) – nur der 5×-Zufallsmix hat
        # keinen Folgekarten-Verb und bleibt bespoke.
        if not was_used and sp.card.card_type == CT_OPTION:
            for entry in getattr(sp.card, 'ungenutzt_folgekarten', []):
                self._dispatch_folgekarte_entry(entry, source_card=sp.card)
        if not was_used and getattr(sp.card, 'buergerkrieg_ende', False):
            # Die Zahl wächst mit jedem ungenutzten Push-off um 1. Die Karte
            # trägt ihren Zähler selbst (sie bleibt im Umlauf, es ist immer
            # dasselbe Objekt); refresh_ausgaenge schreibt den neuen Wert in
            # die Effektzeile, damit die Karte beim nächsten Auftritt die
            # richtige Zahl zeigt.
            n = getattr(sp.card, 'buergerkrieg_n', BUERGERKRIEG_START)
            self._mische_buergerkrieg_pool_ein(n)
            sp.card.buergerkrieg_n = n + 1
            sp.card.refresh_ausgaenge()
        # Abgewendete (genutzte) schwindende Asyl-Gefahr: Level −1.
        if (was_used and sp.card.card_type == CT_DANGER
                and getattr(sp.card, 'schwindend', False)):
            self._downgrade_danger(sp.card.danger_for, announce=True)
        # Verschwinde-Karte (Abreise) erreicht Ablage → Sieg
        if getattr(sp.card, 'verschwinde', False):
            self.game_won  = True
            self.win_score = self.abreise_score
        # … danach direkt die Recycling-Ressource(n) → ganz oben.
        self.discard_pile.extend(getattr(sp, 'recyc_resources', []))
        # Karten mit effekt_bei_ablage lösen ihren Ressourceneffekt aus.
        if sp.card.effekt_bei_ablage:
            res = sp.card.resource
            amt = getattr(sp.card, 'amount', 1)
            self.resources[res] = self.resources.get(res, 0) + amt
            if res == 'wissen':
                self.trigger_unlock_flips()
            res_idx = RES_ORDER.index(res) if res in RES_ORDER else 0
            self.flying_resources.append({
                'sx': DISC_X + CARD_W // 2,
                'sy': DISC_Y + CARD_H // 2,
                'tx': RESOURCE_BAR_X + res_idx * RESOURCE_BAR_SPACING + 25,
                'ty': RESOURCE_BAR_Y + 66,
                'res': res, 't': 0.0, 'dur': 0.45,
            })

    def _board_busy(self):
        """True, solange auf dem Brett noch etwas fliegt, zerspringt oder
        gemischt wird. EINZIGE Quelle für „der Push ist noch nicht durch" –
        die nachgelagerten Wunden warten genau darauf (s. _tick_wunden_queue)
        und dürfen deshalb NICHT selbst mitzählen."""
        for sp in self.slots:
            if sp and sp.is_blocking():
                return True
        for sp in self.storage_slots:
            if sp and sp.is_blocking():
                return True
        if any(sp.is_blocking() for sp in self.flying_cards):
            return True
        if self.shuffle_state != 'idle':
            return True
        if self._schützer_busy_count > 0:
            return True
        return False

    def is_animating(self):
        """Input-Gate: blockiert bei Bewegung/Zerstörung/Mischen, aber NICHT
        bei reinen Flip-Animationen (z.B. Erleuchtungs-Kaskade)."""
        # Ein Mehrkarten-Zug wird getaktet aufgelöst, und Wunden fliegen erst
        # nach dem Push ein: solange davon etwas offen ist, ist der Zug noch
        # nicht fertig und darf nicht angefasst werden.
        if self.resolve_active() or self._wunden_queue:
            return True
        return self._board_busy()

    def is_shuffling(self):
        return self.shuffle_state != 'idle'

    def death_input_locked(self):
        """True, solange die Todesanimation die Eingaben verschluckt (die ersten
        6 Sekunden, bis der Niederlagentext voll eingeblendet ist)."""
        return self.death_anim is not None and self.death_anim.input_locked()

    # ── Slot-Hilfsmethoden ────────────────────────────────────────────────────

    def _effective_slot_threshold(self, idx):
        """slot_wissen_thresholds[idx], live +10 wenn ein sichtbarer Blender
        (Flag schattenspender) an einer SPÄTEREN Slot-Position sitzt (höherer
        Index = weiter auf dem Förderband gewandert). Er wirft seinen Schatten
        auf alles, was noch hinter ihm liegt (niedrigerer Index, frischer
        gezogen, hat ihn auf dem Band noch nicht erreicht). Einzige Quelle für
        den Schattenspender-Aufschlag – EINZIGE Stelle, die slot_wissen_
        thresholds direkt indiziert, ist diese Methode selbst."""
        base = self.slot_wissen_thresholds[idx]
        for i, sp in enumerate(self.slots):
            if (i > idx and sp is not None and not sp.face_down
                    and getattr(sp.card, 'schattenspender', False)):
                return base + 10
        return base

    def slot_unlocked(self, idx, wissen=None):
        if wissen is None:
            wissen = self.resources['wissen']
        return wissen >= self._effective_slot_threshold(idx)

    def trigger_slot_flips(self):
        """Dreht Karten auf (Wissen genug) oder zu (Wissen verloren) — bidirektional.
        Bei aktiver Erleuchtung gelten alle Schwellenwerte als 0."""
        wissen      = self.resources['wissen']
        erleuchtung = self.erleuchtung_active()
        delay       = 0.0
        for i, sp in enumerate(self.slots):
            if sp and not sp.flipping and not getattr(sp.card, 'immer_sichtbar', False):
                threshold = 0 if erleuchtung else self._effective_slot_threshold(i)
                if sp.face_down and wissen >= threshold:
                    sp.start_flip(delay=delay)
                    delay += 0.1
                elif not sp.face_down and wissen < threshold:
                    sp.start_flip(delay=delay)
                    delay += 0.1

    def trigger_unlock_flips(self):
        self.trigger_slot_flips()

    # ── Vorschau ──────────────────────────────────────────────────────────────

    def preview_after_selection(self):
        r = dict(self.resources)
        for entry in self.selection:
            card = entry['card']
            if card.card_type == CT_RESOURCE:
                r[card.resource] = r.get(card.resource, 0) + 1
            else:
                # Beschlagnahmung zahlt – wie die Verdacht-Razzia – via dual_allocs
                # (Geld/Kontakt); kein Sonderzweig hier nötig.
                for res, cnt, recov in self.effective_inputs(card):
                    if isinstance(res, tuple):
                        continue  # Dual: via dual_allocs verrechnet
                    if recov == 'inf':
                        continue  # ∞-Edukt verbraucht ∞-KARTEN, nicht die Leiste
                    if res == 'verdacht':
                        r[res] = max(0, r.get(res, 0) - cnt)
                    else:
                        r[res] = r.get(res, 0) - cnt
                for res, cnt, recov in self.effective_outputs(card):
                    if recov or isinstance(res, tuple):
                        continue
                    r[res] = r.get(res, 0) + cnt
            for res, amt in entry.get('dual_allocs', []):
                if res in DUAL_PSEUDO_RES:
                    continue  # nichts = kostenlos, Schwelle = nur vorausgesetzt
                r[res] = r.get(res, 0) - amt
            # Raserei: dynamisches Verdacht-Produkt je gewähltem Kultisten
            if getattr(entry.get('card'), 'raserei_dynamic', False):
                k = sum(amt for res, amt in entry.get('dual_allocs', [])
                        if res == 'kultist')
                if k:
                    r['verdacht'] = (r.get('verdacht', 0)
                                     + RASEREI_VERDACHT_JE_KULTIST * k)
            # Spiegelschliff: dynamisches Verdacht-Produkt = BASIS − bezahltes Geld
            if getattr(entry.get('card'), 'spiegel_schliff_dynamic', False):
                geld = sum(amt for res, amt in entry.get('dual_allocs', [])
                           if res == 'geld')
                r['verdacht'] = r.get('verdacht', 0) + max(0, SPIEGEL_SCHLIFF_BASIS - geld)
        return r

    def requirements_met(self, card, res_dict=None):
        """Prüft die Mittellinien-Voraussetzungen: Ressourcen, die du HABEN musst,
        um die Option überhaupt nutzen zu dürfen. Sie werden nie abgezogen.
        Ohne res_dict wird gegen die Vorschau nach der laufenden Auswahl geprüft –
        wer sein Wissen im selben Zug ausgibt, verliert damit auch den Zugang."""
        reqs = getattr(card, 'requirements', None)
        if not reqs:
            return True
        if res_dict is None:
            res_dict = self.preview_after_selection()
        return all(res_dict.get(res, 0) >= count for res, count, _ in reqs)

    def _selection_reqs_survive(self, neue_inputs):
        """Erfüllen die BEREITS gewählten Karten ihre Voraussetzungen noch, wenn
        zusätzlich `neue_inputs` bezahlt werden?

        Nötig, weil Auswahlen nur beim Anklicken geprüft werden: wer erst eine
        Karte mit Wissensschwelle wählt und danach die Bibliothek (die echtes
        Wissen zahlt), würde die Schwelle der ersten Karte nachträglich
        unterschreiten. Die umgekehrte Reihenfolge fängt can_pay bereits ab."""
        nachher = dict(self.preview_after_selection())
        for res, cnt, recov in neue_inputs:
            if isinstance(res, tuple) or recov == 'inf':
                continue
            nachher[res] = nachher.get(res, 0) - cnt
        for entry in self.selection:
            c = entry.get('card')
            if c is not None and not self.requirements_met(c, nachher):
                return False
            # Bereits gewählte Dual-Schwellen zählen genauso: wer 4 auf die
            # Wissensschwelle gelegt hat, braucht die 4 auch noch beim Commit.
            for res, amt in entry.get('dual_allocs', []):
                basis = SCHWELLEN_BASIS.get(res)
                if basis is not None and nachher.get(basis, 0) < amt:
                    return False
        return True

    def can_pay(self, inputs, res_dict, card=None):
        # Voraussetzungen gehen der Zahlung voraus: eine Option kann leistbar und
        # trotzdem gesperrt sein.
        if card is not None and not self.requirements_met(card, res_dict):
            return False
        if card is not None and getattr(card, 'beschlagnahmung_dynamic', False):
            res_target, units = self._beschlagnahmung_target()
            cost = units * 2
            if cost == 0 or res_target is None:
                return True  # keine ∞-Karten → Razzia verpufft, nichts zu zahlen
            # Bestechung in Doppelressource Geld/Kontakt (wie die Verdacht-Razzia).
            return res_dict.get('geld', 0) + res_dict.get('kontakt', 0) >= cost
        if card is not None and getattr(card, 'verdacht_razzia', False):
            required = razzia_cost(res_dict.get('verdacht', 0), card.danger_level)
            return res_dict.get('geld', 0) + res_dict.get('kontakt', 0) >= required
        needs     = {}
        inf_needs = {}
        duals     = []
        for res, count, recov in inputs:
            if isinstance(res, tuple):
                r1, r2 = res
                # 'nichts' als eine Seite → immer bezahlbar (Spieler kann alles auf nichts setzen)
                if r1 == 'nichts' or r2 == 'nichts':
                    continue
                # Erst sammeln: geprüft wird unten gegen das, was nach den
                # FESTEN Posten übrig bleibt. Sonst würde eine Karte mit
                # „Dual 6 Vorrat + fest 9 Vorrat" denselben Vorrat zweimal
                # verrechnen und als bezahlbar gelten, obwohl 15 nötig sind.
                duals.append((r1, r2, count))
                continue
            if recov == 'inf':
                # ∞-Edukt wird NICHT aus der Ressourcenleiste bezahlt, sondern
                # durch Vernichtung wiederkehrender (∞) Ressourcenkarten. Ohne
                # diesen Zweig prüfte can_pay gegen den falschen Topf und ließ
                # den Kauf gratis durchgehen (_consume_infinite entfernt nur
                # „bis zu n" Karten und meldet Fehlmengen nicht zurück).
                inf_needs[res] = inf_needs.get(res, 0) + count
                continue
            needs[res] = needs.get(res, 0) + count
        for res, count in inf_needs.items():
            verfuegbar = self._count_infinite(res) - self._infinite_reserved(res)
            if verfuegbar < count:
                return False
        for res, count in needs.items():
            if res == 'verdacht':
                continue  # verdacht-Kosten blockieren nie; Abzug wird auf 0 geclampt
            if res_dict.get(res, 0) - count < 0:
                return False
        # Duals gegen den Rest nach den festen Posten. Eine Schwellenseite
        # steuert ihren Wissensbestand als Deckung bei, ohne verbraucht zu werden.
        if duals:
            rest = dict(res_dict)
            for res, count in needs.items():
                if res != 'verdacht':
                    rest[res] = rest.get(res, 0) - count
            for r1, r2, count in duals:
                if (self._dual_avail(r1, rest) + self._dual_avail(r2, rest)) < count:
                    return False
        return True

    def auto_commit_pending_on(self, kind, idx):
        """True, solange GENAU diese Karte in ihrer Doppelklick-Karenz steht
        (s. _schedule_auto_commit). Reine Anzeige-Auskunft: der Renderer
        unterdrückt für sie die Auswahl-Optik. Die Karte IST gewählt – aber ihr
        Zug läuft ohnehin gleich von selbst los, und das kurze Aufblitzen von
        blauem Kartengrund und Auswahlnummer sah aus wie ein Hänger. Nur die
        Optik hängt daran, nicht die Auswahl selbst (is_card_selected bleibt
        wahrheitsgemäß – sonst kippte die Bezahlbarkeits-Anzeige mit)."""
        p = self._auto_commit_pending
        return p is not None and p['kind'] == kind and p['idx'] == idx

    def is_card_selected(self, kind, idx):
        for i, entry in enumerate(self.selection):
            if entry['kind'] == kind and entry['idx'] == idx:
                return i + 1
        return 0

    # ── Kombi-Gruppen (mehrere Karten → ein Kind, gleichzeitig auswählen) ──────

    def _kombi_selected_members(self):
        """Pro Kombi-Gruppe die Menge der aktuell ausgewählten Mitglieds-Keys."""
        sel = {}
        for entry in self.selection:
            card = entry.get('card')
            gid  = getattr(card, 'kombi', None)
            if gid is not None:
                sel.setdefault(gid, set()).add(getattr(card, 'kombi_member', None))
        return sel

    def _complete_kombi_groups(self):
        """Gruppen-IDs, deren sämtliche Mitglieder in der Auswahl liegen."""
        sel = self._kombi_selected_members()
        return [gid for gid, members in sel.items()
                if members >= set(KOMBI_GROUPS[gid]['members'])]

    def _incomplete_kombi_groups(self):
        """Gruppen-IDs, von denen ein Teil – aber nicht alle – ausgewählt ist."""
        sel = self._kombi_selected_members()
        return [gid for gid, members in sel.items()
                if not members >= set(KOMBI_GROUPS[gid]['members'])]

    def _trigger_kombi_flash(self, gids, dur=1.1):
        """Lässt alle sichtbaren Mitglieder der genannten Gruppen rot flackern,
        um zu signalisieren: gleichzeitig auswählen."""
        member_keys = set()
        for gid in gids:
            member_keys.update(KOMBI_GROUPS[gid]['members'])
        flash = set()
        for sp in self.slots:
            if sp is not None and not sp.face_down \
                    and getattr(sp.card, 'kombi_member', None) in member_keys:
                flash.add(id(sp.card))
        for sp in self.storage_slots:
            if sp is not None and not sp.face_down \
                    and getattr(sp.card, 'kombi_member', None) in member_keys:
                flash.add(id(sp.card))
        self.kombi_flash_cards = flash
        self.kombi_flash_t = dur

    # ── Eingabe ───────────────────────────────────────────────────────────────

    def click_slot(self, idx):
        if idx < 0 or idx >= SLOT_COUNT:
            return
        if self.auto_commit_blocked():
            return
        sp = self.slots[idx]
        if sp is None:
            if (self.pending_erleuchtung_discard is not None
                    or self.pending_card_target is not None):
                pass
            return

        if self.pending_card_target is not None:
            self._apply_pending_target(sp)
            return

        if self.pending_erleuchtung_discard is not None:
            if idx == self.pending_erleuchtung_discard:
                self.pending_erleuchtung_discard = None
                return
            self._erleuchtung_discard_target(sp, lambda: self.slots.__setitem__(idx, None))
            return

        card = sp.card

        # Lange-Hand-Modus: Klick auf Karte → LANGFRISTIG TÖDLICH vergeben
        if self.lange_hand_mode:
            self._apply_lange_hand_click_if_valid(sp)
            return

        # Passive Karten können nicht interagiert werden
        if card.passiv:
            return

        if card.extra == 'erleuchtung_discard' and not sp.face_down:
            if self.pending_erleuchtung_discard == idx:
                self.pending_erleuchtung_discard = None
            else:
                self.pending_erleuchtung_discard = idx
            return

        preview = self.preview_after_selection()
        eff_threshold = 0 if self.erleuchtung_active() else self._effective_slot_threshold(idx)
        if (not getattr(card, 'immer_sichtbar', False)
                and sp.face_down
                and preview['wissen'] < eff_threshold):
            return

        # scalable (TESTVERSION): erneuter Klick = weitere Aktivierung dieser Runde
        # (k−1), bis k=0 (alle n Aktivierungen verbraucht); ein weiterer Klick
        # nimmt dann ALLE Aktivierungen dieses Slots zurück (Reset auf k=n).
        if getattr(card, 'scalable', False) \
                and any(e['kind'] == 'slot' and e['idx'] == idx for e in self.selection):
            if card.uses <= 0:
                self.selection = [e for e in self.selection
                                  if not (e['kind'] == 'slot' and e['idx'] == idx)]
                card.uses = card.original_uses
                return
            # sonst: unten als weitere Aktivierung anhängen (durch can_pay/append)
        else:
            for i, entry in enumerate(self.selection):
                if entry['kind'] == 'slot' and entry['idx'] == idx:
                    if i == len(self.selection) - 1:
                        self.selection.pop()
                    else:
                        pass
                    return

        if card.card_type == CT_RESOURCE:
            return
        if getattr(card, 'ganzer_zug', False) and self.selection:
            return
        eff_in = self.effective_inputs(card)
        if not self.can_pay(eff_in, preview, card=card):
            if getattr(card, 'scalable', False) and any(
                    e['kind'] == 'slot' and e['idx'] == idx
                    for e in self.selection):
                self.selection = [e for e in self.selection
                                  if not (e['kind'] == 'slot' and e['idx'] == idx)]
                card.uses = card.original_uses
            return
        # Diese Karte darf keiner bereits gewählten die Schwelle wegnehmen.
        if not self._selection_reqs_survive(eff_in):
            return
        # Gustav-Sondercheck: nutzung_rundenende erzwingt sofortiges commit_turn –
        # wenn dieses Auto-Commit eine tödliche Gefahr schöbe, lassen wir den
        # Klick gar nicht zu (analog zur Affordable-Anzeige im Renderer).
        if getattr(card, 'benötigt_blutmond', False) and not self._blutmond_visible():
            return
        if getattr(card, 'benötigt_raecher_in_ketten', False) and not self._raecher_in_ketten_visible():
            return
        if self.polizei_block_reason(card) is not None:
            return
        if self.ablenkung_blocked(card):
            return
        if card.name in ('Prophet', 'Großer Seher') and self._schließer_visible():
            return
        if getattr(card, 'nutzung_rundenende', False):
            if self._auto_commit_lethal():
                return
        self.selection.append({'kind': 'slot', 'idx': idx, 'card': card})
        if getattr(card, 'scalable', False):
            card.uses = max(0, card.uses - 1)   # k−1 je Aktivierung (Anzeige k/n)
        self._resolve_card_duals(card)
        if getattr(card, 'ganzer_zug', False) or getattr(card, 'nutzung_rundenende', False):
            # Nicht sofort: erst die Doppelklick-Karenz abwarten (s.
            # _schedule_auto_commit) – sonst ließe sich eine „X Züge"-Karte
            # nie in den Speicher legen.
            self._schedule_auto_commit('slot', idx)

    def click_choice_half(self, idx, half, click_rel=None):
        """ct_choice (TESTVERSION): ersetzt die Choice-Karte in Slot idx inplace
        durch die gewählte Option (half='top'/'bottom'); die Choice zerschellt.
        click_rel: optionales (px, py) als Anteil [0,1] der Kartengröße für
        den Shatter-Ursprung; None = zufällig."""
        if self.is_animating() or self.is_shuffling():
            return
        sp = self.slots[idx]
        if sp is None or sp.card.card_type != CT_CHOICE or sp.face_down:
            return
        from cards import resolve_choice_option
        info = sp.card.choice_top if half == 'top' else sp.card.choice_bottom
        opt  = resolve_choice_option(info['name'], info)
        if opt is None:
            return
        # Erworbene Flags der Wahlkarte ans Kind vererben (z.B. 20%/50%-Rabatt,
        # der über Wiederverwertung/Egbert auf die Wahlkarte gelegt wurde).
        for _f in ('rabatt_20', 'rabatt_50'):
            if getattr(sp.card, _f, False):
                setattr(opt, _f, True)
                opt.flags.add(_f)
        # Shatter-Geist der Choice am Slot (zerspringt über der neuen Option)
        ghost = CardSprite(sp.card, sp.x, sp.y)
        ghost.start_destroy(origin=click_rel)
        self.flying_cards.append(ghost)
        sp.card = opt                       # Slot zeigt jetzt die gewählte Option

    # Switch-Pfeil-Kosten je Spielfassung: (Ressource, Menge).
    SWITCH_COST = ('vorrat', 5)              # Standardversion
    SWITCH_COST_TEST = ('wissen', 3)         # TESTVERSION

    def switch_cost(self):
        return self.SWITCH_COST_TEST if config.TESTVERSION else self.SWITCH_COST

    # Sperrfrist des Wechselpfeils nach einem Wechsel – auf DER KARTE, nicht auf
    # dem Slot (sie wandert mit und vergeht mit ihr). Der Pfeil ist klein und
    # lädt zum Doppelklick ein; die Zersprengung der alten Karte blockiert den
    # Input NICHT (sprite.is_blocking deckt nur Bewegung ab), also drehte der
    # zweite Klick die Karte prompt wieder zurück – zweimal bezahlt, nichts
    # gewonnen. Die Frist läuft nur, während das Brett spielbar ist (s. tick).
    FLIP_COOLDOWN = 2.0

    def flip_cooldown_left(self, idx):
        """Restliche Sperrfrist des Wechselpfeils in Slot idx (0.0 = frei)."""
        sp = self.slots[idx] if 0 <= idx < SLOT_COUNT else None
        return 0.0 if sp is None else getattr(sp, 'flip_cooldown', 0.0)

    def flip_blocked_reason(self, idx):
        """None = Wechsel erlaubt, sonst ein Grund-Schlüssel. EINZIGE Quelle:
        flip_option UND der Renderer (Pfeilfarbe, Puls) fragen hier – wie bei
        swap_blocked_reason darf sich der Renderer nicht auf die Wächter der
        Eingabeschleife verlassen."""
        if self.is_animating() or self.is_shuffling():
            return 'busy'
        if self.auto_commit_blocked():
            return 'busy'          # in der Doppelklick-Karenz zählt nur der Doppelklick
        sp = self.slots[idx] if 0 <= idx < SLOT_COUNT else None
        if sp is None or sp.face_down:
            return 'leer'
        card = sp.card
        if getattr(card, 'gegenkarte_key', None) is None:
            return 'kein_ziel'
        if config.TESTVERSION and not getattr(card, 'scalable', False):
            return 'kein_ziel'
        if getattr(sp, 'flip_cooldown', 0.0) > 0.0:
            return 'cooldown'
        # Eine laufende Zug-Auswahl steht dem Wechsel NICHT mehr im Weg: man
        # soll sein Brett noch umbauen dürfen, während man den Zug plant.
        # Ausgenommen ist genau die Karte, die selbst gewählt ist – ihr
        # Auswahleintrag zeigte danach auf eine Karte, die es nicht mehr gibt.
        if any(e['kind'] == 'slot' and e['idx'] == idx for e in self.selection):
            return 'auswahl'
        cost_res, cost_amt = self.switch_cost()
        # Bezahlt wird aus dem, was NACH der Auswahl übrig bleibt – sonst gäbe
        # man dieselbe Ressource zweimal aus und der Commit ginge ins Minus.
        if self.preview_after_selection().get(cost_res, 0) < cost_amt:
            return 'kosten'
        # Und die schon gewählten Karten müssen ihre Schwellen behalten (die
        # TESTVERSION zahlt den Wechsel in Wissen).
        if not self._selection_reqs_survive([(cost_res, cost_amt, False)]):
            return 'kosten'
        return None

    def can_flip(self, idx):
        return self.flip_blocked_reason(idx) is None

    def flip_option(self, idx):
        """Switch-Pfeil: tauscht eine einfache Option INPLACE gegen ihre Gegenkarte.
        Die Gegenkarte erscheint im selben Slot, die alte Karte zerschellt darüber
        (kein Ablage-Umweg). Erlaubt/verboten entscheidet flip_blocked_reason.

        Kosten: Standardversion 5 Vorrat; TESTVERSION 3 Wissen (scalable-Gegenkarte,
        Level-Reset n→1)."""
        if self.flip_blocked_reason(idx) is not None:
            return
        sp   = self.slots[idx]
        card = sp.card
        from cards import make_gegenkarte
        gegen = make_gegenkarte(card)
        if gegen is None:
            return
        cost_res, cost_amt = self.switch_cost()
        self.resources[cost_res] -= cost_amt
        # Inplace: Gegenkarte in den Slot, alte Karte zerschellt darüber (gibt die
        # neue darunter frei).
        ghost = CardSprite(card, sp.x, sp.y)
        ghost.start_destroy()
        self.flying_cards.append(ghost)
        sp.card          = gegen
        sp.flip_cooldown = self.FLIP_COOLDOWN

    def _tick_flip_cooldown(self, dt):
        """Zählt die Wechsel-Sperrfristen herunter. Wie der Auto-Commit steht die
        Uhr, solange ein Overlay auf den Spieler wartet – sonst verstriche die
        Frist unbemerkt hinter einem Fenster."""
        if self._awaiting_player_input():
            return
        for sp in self.slots:
            if sp is not None and getattr(sp, 'flip_cooldown', 0.0) > 0.0:
                sp.flip_cooldown = max(0.0, sp.flip_cooldown - dt)

    # ── Tauschgriffe (Kontakt) ────────────────────────────────────────────────
    # Sechs senkrechte Kartenpaare, je Spalte einer. Gegen Kontakte tauschen die
    # beiden Karten einer Spalte ihre Plätze. Weil der Slot-Index zugleich die
    # Position auf dem Förderband ist, ist das ein Zeitsprung von 11-2i
    # Schritten: rechts rettet man eine Karte kurz vor dem Rauswurf um fast
    # einen ganzen Umlauf, links verschiebt man nur die Reihenfolge zweier
    # Nachbarn. Preis überall gleich – die Wahl der Spalte ist die Entscheidung.
    # Geometrie und Begründung: config.SWAP_GAP_TOP ff.
    #
    # EINZIGE Preisquelle: der Renderer zeichnet genau so viele Kontaktpunkte
    # ans Preisschild und setzt die Zahl in den Hover-Text ein. Wer hier ändert,
    # ändert Kosten, Sperrgrund und Anzeige in einem.
    SWAP_KONTAKT_KOSTEN = 3

    @staticmethod
    def swap_partner(idx):
        """Der senkrecht gegenüberliegende Slot derselben Spalte."""
        return SLOT_COUNT - 1 - idx

    def swap_blocked_reason(self, idx):
        """None = Tausch erlaubt. Sonst ein Schlüssel, den Renderer und Tooltip
        anzeigen. Bewusst vollständig selbsttragend: der Renderer ruft das jeden
        Frame auf und darf sich nicht auf die Wächter der Eingabeschleife
        verlassen."""
        if not (0 <= idx < SLOT_COUNT):
            return 'ungueltig'
        j = self.swap_partner(idx)
        if self.game_over or self.game_won:
            return 'busy'
        if self.is_animating() or self.is_shuffling():
            return 'busy'
        # Offene Overlays / Zielmodi: ein Tausch mittendrin wäre nicht
        # nachvollziehbar (und würde dem Zielmodus die Karte wegziehen).
        if (self.pending_dual is not None
                or self.pending_folge_choice is not None
                or self.pending_card_target is not None
                or self.pending_storage_select is not None
                or self.pending_erleuchtung_discard is not None
                or self.weitere_viewing is not None
                or self.archiv_viewing is not None
                or self.pile_browse is not None
                or self.lange_hand_mode):
            return 'busy'
        # Wie beim Switch-Pfeil: nicht mitten in einer laufenden Zug-Auswahl.
        if self.selection:
            return 'auswahl'
        a, b = self.slots[idx], self.slots[j]
        if a is None or b is None:
            # Ein echter Tausch, kein Verschieben: sonst wäre das Retten einer
            # Karte auf einen leeren Platz eine Aktion ganz ohne Gegenleistung.
            return 'leer'
        if self._is_fixplatz(a) or self._is_fixplatz(b):
            return 'fixplatz'
        if getattr(a.card, 'schließer', False) or getattr(b.card, 'schließer', False):
            return 'schließer'
        if self.resources.get('kontakt', 0) < self.SWAP_KONTAKT_KOSTEN:
            return 'kontakt'
        return None

    def can_swap(self, idx):
        return self.swap_blocked_reason(idx) is None

    def swap_slots(self, idx):
        """Tauscht das senkrechte Kartenpaar der Spalte gegen
        SWAP_KONTAKT_KOSTEN Kontakte."""
        if self.swap_blocked_reason(idx) is not None:
            return False
        j    = self.swap_partner(idx)
        a, b = self.slots[idx], self.slots[j]
        self.resources['kontakt'] -= self.SWAP_KONTAKT_KOSTEN
        self.slots[idx], self.slots[j] = b, a
        a.move_to(SLOT_X[j],   SLOT_Y[j],   duration=ANIM_SHIFT)
        b.move_to(SLOT_X[idx], SLOT_Y[idx], duration=ANIM_SHIFT)
        # Die beiden Slots haben verschiedene Wissensschwellen: was nach oben
        # wandert, kann zuklappen, was herunterkommt, sich öffnen.
        # trigger_slot_flips arbeitet bidirektional und liest die bereits
        # getauschte Liste.
        self.trigger_slot_flips()
        return True

    def undo_last(self):
        # Ein Zug, der schon läuft, lässt sich nicht mehr zurücknehmen: seit die
        # Karten getaktet aufgelöst werden, steht die Auswahl noch da, während
        # die ersten Karten längst gewirkt haben. Ein ESC in dieser Lücke
        # verschluckte sonst die letzte Karte des laufenden Zuges.
        if self.resolve_active():
            return
        if self.pending_erleuchtung_discard is not None:
            self.pending_erleuchtung_discard = None
            return
        if self.pending_card_target is not None:
            self.pending_card_target = None
            return
        if self.pending_dual is not None:
            self.dual_escape()
            return
        if self.selection:
            entry = self.selection.pop()
            _c = entry['card']
            if getattr(_c, 'scalable', False):
                _c.uses = min(_c.original_uses, _c.uses + 1)   # k zurück

    # ── Generisches Doppelressourcen-System ──────────────────────────────────

    @staticmethod
    def _dual_avail(res, res_dict):
        """Wie viele Einheiten dieser Dual-Seite stehen zur Verfügung?

        None = unbegrenzt ('nichts'). Für eine Schwellen-Pseudoressource zählt
        der Bestand der zugrundeliegenden echten Ressource: Wissen begrenzt, wie
        hoch du die Wissensschwelle treiben kannst – abgezogen wird es nicht."""
        if res == 'nichts':
            return None
        basis = SCHWELLEN_BASIS.get(res)
        return max(0, res_dict.get(basis or res, 0))

    @staticmethod
    def _dual_step(mode, res1, res2, required):
        return {'mode': mode, 'res1': res1, 'res2': res2,
                'required': required, 'n1': 0, 'n2': 0, 'log': []}

    def _build_pay_steps(self):
        """Sammelt alle Edukt-Dual-Schritte der aktuellen Auswahl (Reihenfolge).
        Karten mit bereits aufgelösten dual_allocs werden übersprungen."""
        steps = []
        for entry in self.selection:
            if entry['kind'] not in ('slot', 'storage'):
                continue
            if 'dual_allocs' in entry:
                continue  # bereits beim Klicken aufgelöst
            card = entry['card']
            if getattr(card, 'verdacht_razzia', False):
                req = razzia_cost(self.resources.get('verdacht', 0), getattr(card, 'danger_level', 1))
                if req > 0:
                    steps.append(self._dual_step('pay', 'geld', 'kontakt', req))
            if getattr(card, 'beschlagnahmung_dynamic', False):
                _res, units = self._beschlagnahmung_target()
                cost = units * 2 if _res else 0
                if cost > 0:
                    steps.append(self._dual_step('pay', 'geld', 'kontakt', cost))
            for res, cnt, _ in self.effective_inputs(card):
                if isinstance(res, tuple) and cnt > 0:
                    steps.append(self._dual_step('pay', res[0], res[1], cnt))
        return steps

    def _auto_resolve_dual(self, res1, res2, required, preview_res):
        """Prüft ob Dual-Aufteilung eindeutig ist (keine echte Wahl).
        Gibt (True, [(res, amt)]) zurück wenn auto-aufgelöst, sonst (False, None).
        'nichts' als Ressource ist stets verfügbar; Overlay wird nur unterdrückt
        wenn die echte Ressource 0 ist (kein Geld → alles nichts = voller Verdacht)."""
        if res1 == 'nichts' or res2 == 'nichts':
            real_res = res2 if res1 == 'nichts' else res1
            avail = self._dual_avail(real_res, preview_res)
            if avail == 0:
                # Kein echtes Geld → alles nichts, automatisch auflösen
                return True, []  # keine Deduktion nötig, nichts = kostenlos
            return False, None  # Spieler soll wählen wie viel er zahlt
        a1 = self._dual_avail(res1, preview_res)
        a2 = self._dual_avail(res2, preview_res)
        if a1 == 0:
            return True, [(res2, required)]
        if a2 == 0:
            return True, [(res1, required)]
        if a1 + a2 == required:
            allocs = []
            if a1:
                allocs.append((res1, a1))
            if a2:
                allocs.append((res2, a2))
            return True, allocs
        return False, None

    def _resolve_card_duals(self, card):
        """Löst Dual-Zahlungen einer Karte sofort beim Klicken auf.
        Eindeutige Fälle werden auto-aufgelöst; echte Wahlen öffnen sofort das Overlay."""
        if not self.selection:
            return
        entry = self.selection[-1]
        entry.setdefault('dual_allocs', [])

        steps = []

        if getattr(card, 'verdacht_razzia', False):
            preview = self.preview_after_selection()
            req = razzia_cost(preview.get('verdacht', 0), getattr(card, 'danger_level', 1))
            if req > 0:
                resolved, allocs = self._auto_resolve_dual('geld', 'kontakt', req, preview)
                if resolved:
                    entry['dual_allocs'].extend(allocs)
                else:
                    step = self._dual_step('pay', 'geld', 'kontakt', req)
                    step['preview'] = True
                    steps.append(step)

        if getattr(card, 'beschlagnahmung_dynamic', False):
            _res, units = self._beschlagnahmung_target()
            cost = units * 2 if _res else 0
            if cost > 0:
                preview = self.preview_after_selection()
                resolved, allocs = self._auto_resolve_dual('geld', 'kontakt', cost, preview)
                if resolved:
                    entry['dual_allocs'].extend(allocs)
                else:
                    step = self._dual_step('pay', 'geld', 'kontakt', cost)
                    step['preview'] = True
                    steps.append(step)

        for res_tuple, cnt, _ in self.effective_inputs(card):
            if not isinstance(res_tuple, tuple) or cnt <= 0:
                continue
            preview = self.preview_after_selection()
            resolved, allocs = self._auto_resolve_dual(res_tuple[0], res_tuple[1], cnt, preview)
            if resolved:
                entry['dual_allocs'].extend(allocs)
            else:
                step = self._dual_step('pay', res_tuple[0], res_tuple[1], cnt)
                step['preview'] = True
                steps.append(step)

        if steps:
            self._dual_for_selection = True
            self._start_dual_queue(steps, None)

    def _start_dual_queue(self, steps, finish):
        self._dual_queue  = list(steps)
        self._dual_finish = finish
        return self._advance_dual()

    def _advance_dual(self):
        """Zeigt den nächsten Schritt oder ruft den Finish-Callback."""
        if self._dual_queue:
            self.pending_dual = self._dual_queue.pop(0)
            return False
        self.pending_dual = None
        self._dual_for_selection = False
        cb = self._dual_finish
        self._dual_finish = None
        if cb is not None:
            cb()
        return True

    def click_dual(self, which):
        """which = 1|2: weist dem aktuellen Schritt 1 Einheit res1/res2 zu."""
        st = self.pending_dual
        if st is None or which not in (1, 2):
            return
        if st['n1'] + st['n2'] >= st['required']:
            return
        res = st['res1'] if which == 1 else st['res2']
        key = 'n1' if which == 1 else 'n2'
        if st['mode'] == 'pay' and res != 'nichts':
            quelle = (self.preview_after_selection() if st.get('preview')
                      else self.resources)
            avail = self._dual_avail(res, quelle)
            # Schwellenseite: die Schwelle darf nie über den eigenen Bestand
            # steigen – sonst könnte man sie im Overlay gar nicht mehr erfüllen.
            if avail is not None and avail <= st[key]:
                return
        st[key] += 1
        st['log'].append(key)
        verb = "zahlen" if st['mode'] == 'pay' else "erhalten"

    def dual_undo_alloc(self):
        """Macht die letzte Zuweisung im aktuellen Schritt rückgängig."""
        st = self.pending_dual
        if st is None or not st['log']:
            return
        key = st['log'].pop()
        st[key] -= 1

    def confirm_dual(self):
        """Bestätigt den aktuellen Schritt (Abzug bzw. Gutschrift) und fährt fort."""
        st = self.pending_dual
        if st is None:
            return
        if st['n1'] + st['n2'] < st['required']:
            remaining = st['required'] - st['n1'] - st['n2']
            if st['res1'] == 'nichts':
                st['n1'] += remaining
            elif st['res2'] == 'nichts':
                st['n2'] += remaining
            else:
                return
        if st.get('preview'):
            # Klick-Zeit-Auflösung: Zuweisung im Auswahl-Eintrag speichern
            if self.selection:
                allocs = self.selection[-1].setdefault('dual_allocs', [])
                for key, res in (('n1', st['res1']), ('n2', st['res2'])):
                    if st[key]:
                        allocs.append((res, st[key]))
            self._advance_dual()
            return
        sign = -1 if st['mode'] == 'pay' else +1
        for key, res in (('n1', st['res1']), ('n2', st['res2'])):
            amt = st[key]
            if not amt:
                continue
            if res in DUAL_PSEUDO_RES:
                continue  # weder Abzug noch Gutschrift – und nichts zu erstatten
            self.resources[res] = max(0, self.resources.get(res, 0) + sign * amt)
            if st['mode'] == 'pay':
                self._dual_paid.append((res, amt))
            else:
                pass
        self._advance_dual()

    def dual_escape(self):
        """ESC: Edukt-Zahlung → ganzen Zug abbrechen (mit Rückerstattung).
        Produkt-Wahl → Rest auf res1 legen und fortfahren (Pflichtwahl)."""
        st = self.pending_dual
        if st is None:
            return
        if st.get('preview'):
            # Klick-Zeit-Zahlung: Karte aus Auswahl entfernen
            if self.selection:
                removed = self.selection.pop()
                if getattr(removed['card'], 'scalable', False):
                    removed['card'].uses = min(removed['card'].original_uses,
                                               removed['card'].uses + 1)
            self._dual_queue         = []
            self._dual_finish        = None
            self.pending_dual        = None
            self._dual_for_selection = False
            return
        if st['mode'] == 'gain':
            st['n1'] += st['required'] - st['n1'] - st['n2']
            self.confirm_dual()
            return
        # Edukt: kompletten Zug abbrechen, bereits Gezahltes erstatten
        for res, amt in self._dual_paid:
            self.resources[res] = self.resources.get(res, 0) + amt
        self._dual_paid    = []
        self._dual_queue   = []
        self._dual_finish  = None
        self.pending_dual  = None
        self._gain_steps   = []

    # ── Ferne Zukunft ─────────────────────────────────────────────────────────
    # Zwei Zugänge auf denselben Stapel:
    #   • Kultisten-Blick (click_weitere_optionen): kostet FERNE_BLICK_KULTISTEN
    #     recycelte Kultisten und zeigt die obersten FERNE_WAHL_ANZAHL Karten –
    #     genau die, die am Rundenende zur Wahl stehen. Während der Blick offen
    #     ist, kann man beliebig oft für FERNE_BLICK_ZIEHEN_KULTISTEN eine der
    #     gezeigten Karten sofort ziehen (click_weitere_viewing_ziehen); der
    #     frei gewordene Platz füllt sich sofort nach. Am Ende: neu mischen
    #     oder so lassen – der Reroll ist blind, das neue Blatt sieht man erst
    #     am Rundenende.
    #   • Rundenende-Wahl (ferne_wahl, s. unten): das eigentliche Interface.

    FERNE_WAHL_ANZAHL       = 10   # gezeigte Karten (2 Reihen à 5)
    # Preis je Wahlrunde (0-indiziert, Karten die shattern/für immer aus dem
    # Spiel verschwinden): der erste Griff ist gratis, jeder weitere kostet
    # eine Karte mehr. Bei FERNE_WAHL_ANZAHL=10 und vier Griffen macht das
    # genau 0+1+2+3=6 Opfer + 4 Griffe = 10.
    FERNE_OPFER_SCHEDULE    = (0, 1, 2, 3)
    FERNE_BLICK_KULTISTEN         = 5   # Preis des Kultisten-Blicks (Overlay öffnen)
    FERNE_BLICK_ZIEHEN_KULTISTEN  = 3   # Preis, im Blick eine Karte direkt zu ziehen

    def kultisten_blick_moeglich(self):
        """Der Blick lohnt nur, solange Mischen das Blatt überhaupt ändern kann:
        bei ≤ FERNE_WAHL_ANZAHL Restkarten sieht man ohnehin den ganzen Stapel."""
        return (len(self.weitere_optionen_pile) > self.FERNE_WAHL_ANZAHL
                and not self.morgengrauen_phase())

    def click_weitere_optionen(self):
        if (self.weitere_viewing is not None or self.archiv_viewing is not None
                or self.ferne_wahl is not None):
            return
        if not self.kultisten_blick_moeglich():
            return
        if self.resources.get('kultist', 0) < self.FERNE_BLICK_KULTISTEN:
            return
        self.resources['kultist'] -= self.FERNE_BLICK_KULTISTEN
        self.discard_pile.append(
            make_resource_card('kultist', amount=self.FERNE_BLICK_KULTISTEN))
        # Abgehoben (nicht nur angesehen): während des Blicks kann man Karten
        # einzeln direkt ziehen (click_weitere_viewing_ziehen), daher müssen
        # sie kurzzeitig aus dem Stapel raus. Der Rest kommt beim Schließen
        # (commit_weitere_viewing) an derselben Stelle zurück.
        n     = min(self.FERNE_WAHL_ANZAHL, len(self.weitere_optionen_pile))
        cards = [self.weitere_optionen_pile.pop(0) for _ in range(n)]
        self.weitere_viewing = {'cards': cards, 'phase': 'blick'}

    def commit_weitere_viewing(self, chosen):
        """Kultisten-Blick abschließen: 'shuffle' mischt, alles andere lässt.
        Was noch im Blatt liegt (nicht direkt gezogen wurde), kommt zurück an
        die Spitze der Fernen Zukunft."""
        if self.weitere_viewing is None:
            return
        rest = [c for c in self.weitere_viewing['cards'] if c is not None]
        self.weitere_optionen_pile[0:0] = rest
        if chosen == 'shuffle':
            random.shuffle(self.weitere_optionen_pile)
        self.weitere_viewing = None

    def click_weitere_viewing_ziehen(self, idx):
        """Im Kultisten-Blick: für FERNE_BLICK_ZIEHEN_KULTISTEN eine der
        gezeigten Karten sofort ziehen – wie der Archiv-Wahlgriff (oben auf den
        Nachziehstapel, bei geschlossenem Umlauf auf die Ablage). Beliebig oft
        wiederholbar. Der freie Platz füllt sich sofort mit der nächsten
        Karte aus der Fernen Zukunft nach, falls noch eine da ist."""
        if self.weitere_viewing is None or self.weitere_viewing['phase'] != 'blick':
            return
        if self.resources.get('kultist', 0) < self.FERNE_BLICK_ZIEHEN_KULTISTEN:
            return
        cards = self.weitere_viewing['cards']
        if not (0 <= idx < len(cards) and cards[idx] is not None):
            return
        self.resources['kultist'] -= self.FERNE_BLICK_ZIEHEN_KULTISTEN
        self.discard_pile.append(
            make_resource_card('kultist', amount=self.FERNE_BLICK_ZIEHEN_KULTISTEN))
        self._lege_oben_auf_nachziehstapel(cards[idx])
        cards[idx] = (self.weitere_optionen_pile.pop(0)
                      if self.weitere_optionen_pile else None)

    # ── Ablage/Archiv durchblättern (reines Nachschlagen) ─────────────────────
    # Beide Stapel wachsen im Lauf einer Partie auf Dutzende Karten, und bisher
    # war nur die oberste zu sehen. Das Overlay zeigt sie seitenweise zu je
    # PILE_BROWSE_PER_PAGE – links oben die zuletzt dorthin gelegte. Es ändert
    # nichts am Spiel: kein Griff, kein Preis, nur Ansehen.

    PILE_BROWSE_PER_PAGE = 10

    def pile_browse_cards(self):
        """Der durchgeblätterte Stapel, NEUESTE ZUERST.

        Die beiden Stapel wachsen an entgegengesetzten Enden – die Ablage per
        append, das Archiv per insert(0) – also dreht nur die Ablage um. Genau
        so zeichnet der Renderer auch ihre Deckkarte."""
        if self.pile_browse is None:
            return []
        if self.pile_browse['pile'] == 'discard':
            return list(reversed(self.discard_pile))
        return list(self.archiv_pile)

    def open_pile_browse(self, which):
        """Öffnet das Nachschlage-Overlay für 'discard' oder 'archiv'."""
        if self.pile_browse is not None or self._awaiting_player_input():
            return
        self.pile_browse = {'pile': which, 'page': 0}
        if not self.pile_browse_cards():
            self.pile_browse = None          # leerer Stapel – nichts zu sehen

    def close_pile_browse(self):
        self.pile_browse = None

    def pile_browse_pages(self):
        n = self.PILE_BROWSE_PER_PAGE
        return max(1, (len(self.pile_browse_cards()) + n - 1) // n)

    def pile_browse_page_cards(self):
        if self.pile_browse is None:
            return []
        n = self.PILE_BROWSE_PER_PAGE
        # Der Stapel wächst weiter, während man blättert (auf der Ablage landen
        # laufend Karten) – die Seite deshalb jedes Mal nachklemmen.
        p = min(self.pile_browse['page'], self.pile_browse_pages() - 1)
        self.pile_browse['page'] = p
        return self.pile_browse_cards()[p * n:(p + 1) * n]

    def pile_browse_step(self, delta):
        """Eine Seite weiter/zurück, umlaufend."""
        if self.pile_browse is None:
            return
        self.pile_browse['page'] = ((self.pile_browse['page'] + delta)
                                    % self.pile_browse_pages())

    # ── Rundenende-Wahl aus der Fernen Zukunft ────────────────────────────────

    def _ferne_wahl_faellig(self):
        """True, wenn der Reshuffle das Auswahlinterface öffnen soll.

        Der Eremit ist hier kein Sonderfall mehr: früher sperrte
        `morgengrauen_phase()` die Wahl, aber die Sperre traf den falschen
        Umlauf. `_fire_schließer_discard` verwandelt den Schließer über seine
        Folgekarten (WirdZu), BEVOR es den Reshuffle startet – zur Prüfzeit trug
        die Karte also längst ihre neue Identität. Ergebnis: der Predigt-Umlauf
        (Jucken → Morgengrauen) schob blind nach, ausgerechnet der stille
        Morgengrauen-Umlauf (Morgengrauen → Jucken) bekam die Wahl. Beide
        Umläufe öffnen sie jetzt.

        Nicht betroffen: `kultisten_blick_moeglich()` sperrt den bezahlten
        Vorab-Blick weiterhin während des Morgengrauens."""
        return (bool(self.weitere_optionen_pile)
                and not getattr(self, 'tutorial_no_ferne_wahl', False)
                and not getattr(self, 'tutorial_hide_weitere', False))

    def _open_ferne_wahl(self):
        n = min(self.FERNE_WAHL_ANZAHL, len(self.weitere_optionen_pile))
        cards = [self.weitere_optionen_pile.pop(0) for _ in range(n)]
        self.ferne_wahl   = {'cards': cards, 'phase': 'wahl', 'offen': 0, 'griff': 0}
        self._ferne_picks = []

    def _ferne_rest(self):
        return [c for c in self.ferne_wahl['cards'] if c is not None]

    def _ferne_naechster_preis(self):
        """Preis (Karten ins Archiv) des Griffs, der als Nächstes gewählt wird –
        für die Anzeige in der Wahlphase, bevor der Griff passiert."""
        idx      = min(self.ferne_wahl['griff'], len(self.FERNE_OPFER_SCHEDULE) - 1)
        preis    = self.FERNE_OPFER_SCHEDULE[idx]
        nach_wahl = len(self._ferne_rest()) - 1
        return max(0, min(preis, nach_wahl))

    def ferne_wahl_ablauf(self):
        """Der ganze Ablauf der Rundenende-Wahl als Liste von Schritten, plus
        der Index des Schritts, auf dem der Spieler gerade steht:
        ([(kind, n), …], aktueller_index).

        kind ist 'wahl' oder 'opfer'. Der Renderer macht daraus die Leiste über
        den Karten – so muss der Ablauf nirgends mehr in Worten erklärt werden
        (weder im Overlay noch im Tutorial), man sieht ihn.
        """
        sched    = self.FERNE_OPFER_SCHEDULE
        schritte = []
        starts   = []                     # Index des Wahl-Schritts je Griff
        for preis in sched:
            starts.append(len(schritte))
            schritte.append(('wahl', 1))
            # Auch der Gratis-Griff bekommt seinen Preis-Schritt („0 zerstören").
            # Er leuchtet nie – aber ohne ihn stünden zwei gleiche Wahl-Felder
            # nebeneinander und das Muster wäre nicht mehr zu erkennen.
            schritte.append(('opfer', preis))

        wahl  = self.ferne_wahl
        griff = wahl['griff'] if wahl else 0
        if wahl and wahl['phase'] == 'opfer':
            # Der Griff ist getan, sein Preis läuft gerade.
            g   = min(max(griff - 1, 0), len(sched) - 1)
            idx = starts[g] + 1
        else:
            # Ab dem letzten Eintrag wiederholt sich der Preis – dann steht der
            # Zeiger dauerhaft auf dem letzten Griff.
            idx = starts[min(griff, len(sched) - 1)]
        return schritte, idx

    def _ferne_shatter(self, idx):
        """Löst die Karte an Position idx sichtbar auf und entfernt sie aus dem
        Spiel – wie _archiv_shatter, aber im (ggf. zweizeiligen) Ferne-Raster.
        Kein Stapel bekommt sie zurück."""
        cards = self.ferne_wahl['cards']
        card  = cards[idx]
        if card is None:
            return
        cards[idx] = None
        x, y = self._ferne_overlay_pos(idx, len(cards))
        sp = CardSprite(card, x, y, face_down=False)
        sp.render_affordable       = False
        sp.render_highlight_danger = False
        sp.start_destroy()
        self.flying_cards.append(sp)

    @staticmethod
    def _ferne_overlay_pos(idx, n):
        """Bildschirmposition der idx-ten Karte im Ferne-Zukunft-Raster (bis
        zu 5 Spalten, danach zweite Reihe) – muss mit renderer._ferne_grid
        übereinstimmen, damit der Shatter dort zerspringt, wo die Karte lag."""
        cols    = 5
        gap     = 24
        rows    = [list(range(i, min(i + cols, n))) for i in range(0, n, cols)]
        total_h = len(rows) * CARD_H + (len(rows) - 1) * gap
        top     = (HEIGHT - total_h) // 2
        for r, row in enumerate(rows):
            if idx in row:
                k  = row.index(idx)
                w  = len(row) * CARD_W + (len(row) - 1) * gap
                x0 = (WIDTH - w) // 2
                return x0 + k * (CARD_W + gap), top + r * (CARD_H + gap)
        return (WIDTH - CARD_W) // 2, (HEIGHT - CARD_H) // 2   # Fallback

    def _ferne_finish(self):
        """Auswahl beenden: der Rest geht zurück in die Ferne Zukunft, die
        danach gemischt wird (damit der nächste Blick ein neues Blatt zeigt).
        Anschließend läuft der eigentliche Reshuffle los."""
        self.weitere_optionen_pile.extend(self._ferne_rest())
        random.shuffle(self.weitere_optionen_pile)
        self.ferne_wahl = None
        self.reshuffle_with_consumption()

    def commit_ferne_wahl(self, chosen):
        if self.ferne_wahl is None:
            return
        wahl  = self.ferne_wahl
        cards = wahl['cards']

        # ── Opferphase: PFLICHT, Leertaste/ESC helfen hier nicht ──────────────
        if wahl['phase'] == 'opfer':
            if not isinstance(chosen, int):
                return
            if not (0 <= chosen < len(cards) and cards[chosen] is not None):
                return
            self._ferne_shatter(chosen)
            wahl['offen'] -= 1
            if wahl['offen'] <= 0:
                wahl['phase'] = 'wahl'
                if not self._ferne_rest():
                    self._ferne_finish()
            return

        # ── Wahlphase: hochholen oder aufhören ───────────────────────────────
        if not isinstance(chosen, int):
            self._ferne_finish()
            return
        if not (0 <= chosen < len(cards) and cards[chosen] is not None):
            return

        self._ferne_picks.append(cards[chosen])
        cards[chosen] = None

        # Preis steigt Griff für Griff: der erste ist gratis (0), dann
        # 1, 2, 3 Karten, die sich auflösen – oder was noch da ist, falls der
        # Stapel vorher zur Neige geht.
        idx   = min(wahl['griff'], len(self.FERNE_OPFER_SCHEDULE) - 1)
        offen = min(self.FERNE_OPFER_SCHEDULE[idx], len(self._ferne_rest()))
        wahl['griff'] += 1
        if not self._ferne_rest():
            self._ferne_finish()
            return
        if offen <= 0:
            # Gratis-Griff: zurück in die Wahlphase, ohne Pflicht-Opfer – der
            # Spieler kann weiterwählen oder mit Leertaste aufhören.
            wahl['phase'] = 'wahl'
            return
        wahl['phase'] = 'opfer'
        wahl['offen'] = offen

    # ── Unbenutzte Optionen ───────────────────────────────────────────────────

    def click_archiv(self):
        if self.schutz_info_sprite is not None:
            return
        if self.weitere_viewing is not None or self.archiv_viewing is not None:
            return
        if not self.archiv_pile:
            return
        if self.resources.get('kontakt', 0) < 1:
            return
        self.resources['kontakt'] -= 1
        n     = min(5, len(self.archiv_pile))
        cards = [self.archiv_pile.pop(0) for _ in range(n)]
        # phase 'waehlen': Karte hochholen (oder mit Leertaste aufhören)
        # phase 'opfer'  : PFLICHT – eine Karte wählen, die sich auflöst
        self.archiv_viewing = {'cards': cards, 'phase': 'waehlen', 'runde': 0}

    # Preis je Hochhol-Runde: die erste kostet EINE Karte (Spielerwahl), die
    # zweite ZWEI (automatisch, weil dann nur noch zwei übrig sind).
    ARCHIV_OPFER_PRO_RUNDE = (1, 2)

    def _archiv_rest(self):
        return [c for c in self.archiv_viewing['cards'] if c is not None]

    def archiv_ablauf(self):
        """Ablauf des Archivblicks als Schrittliste + aktueller Index –
        dasselbe Prinzip wie ferne_wahl_ablauf, nur kürzer: fünf Karten geben
        genau zwei Griffe her, der zweite räumt den Rest ab.

        kind: 'wahl' | 'opfer' | 'rest'.
        """
        schritte = [('wahl', 1), ('opfer', self.ARCHIV_OPFER_PRO_RUNDE[0]),
                    ('wahl', 1), ('rest', 0)]
        v = self.archiv_viewing
        if v is None:
            return schritte, 0
        if v['phase'] == 'opfer':
            return schritte, 1
        return schritte, 2 if v['runde'] >= 1 else 0

    def _archiv_shatter(self, idx):
        """Löst die Karte an Position idx sichtbar auf und entfernt sie aus dem
        Spiel. Der Shatter läuft als fliegendes Sprite an der Overlay-Position –
        die Karte selbst ist danach endgültig weg (kein Stapel bekommt sie)."""
        cards = self.archiv_viewing['cards']
        card  = cards[idx]
        if card is None:
            return
        cards[idx] = None
        x, y = self._archiv_overlay_pos(idx, len(cards))
        sp = CardSprite(card, x, y, face_down=False)
        sp.render_affordable       = False
        sp.render_highlight_danger = False
        sp.start_destroy()
        self.flying_cards.append(sp)

    @staticmethod
    def _archiv_overlay_pos(idx, n):
        """Bildschirmposition der idx-ten Overlay-Karte – muss mit
        renderer.draw_archiv_viewing übereinstimmen, damit der Shatter dort
        zerspringt, wo die Karte lag."""
        gap     = 24
        total_w = n * CARD_W + (n - 1) * gap
        start_x = (WIDTH - total_w) // 2
        return start_x + idx * (CARD_W + gap), (HEIGHT - CARD_H) // 2

    def _archiv_finish(self):
        """Beendet das Archiv-Overlay: was übrig ist, kommt oben zurück."""
        for c in reversed(self._archiv_rest()):
            self.archiv_pile.insert(0, c)
        self.archiv_viewing = None

    def commit_archiv_viewing(self, chosen):
        if self.archiv_viewing is None:
            return
        viewing = self.archiv_viewing
        cards   = viewing['cards']
        phase   = viewing['phase']

        # ── Pflichtphase: eine Karte muss sich auflösen ───────────────────────
        if phase == 'opfer':
            if not isinstance(chosen, int):
                return            # Leertaste/ESC hilft hier nicht – Pflicht
            if not (0 <= chosen < len(cards) and cards[chosen] is not None):
                return
            self._archiv_shatter(chosen)
            viewing['phase'] = 'waehlen'
            if not self._archiv_rest():
                self._archiv_finish()
            return

        # ── Wahlphase: hochholen oder aufhören ────────────────────────────────
        if not isinstance(chosen, int):
            self._archiv_finish()          # Leertaste/ESC = fertig
            return
        if not (0 <= chosen < len(cards) and cards[chosen] is not None):
            return

        c = cards[chosen]
        cards[chosen] = None
        self._lege_oben_auf_nachziehstapel(c)
        viewing['runde'] += 1

        # Wie viele Karten kostet diese Runde?
        r     = viewing['runde']
        opfer = self.ARCHIV_OPFER_PRO_RUNDE[min(r, len(self.ARCHIV_OPFER_PRO_RUNDE)) - 1]
        rest  = [i for i, x in enumerate(cards) if x is not None]

        if not rest:
            self._archiv_finish()          # nichts mehr da → übersprungen
            return
        if opfer <= 1:
            viewing['phase'] = 'opfer'     # Spieler wählt das Opfer
            return
        # Ab der zweiten Runde lösen sich ALLE verbliebenen automatisch auf.
        for i in list(rest):
            self._archiv_shatter(i)
        self._archiv_finish()

    # ── Zug ausführen ─────────────────────────────────────────────────────────

    def commit_turn(self, auto=False):
        """Bestätigt den Zug. `auto=True` markiert eine AUTOMATISCHE Bestätigung
        aus einer laufenden Zug-Sequenz (_tick_auto_push) – nur der Hirte
        unterscheidet das bisher (siehe _apply_predigt)."""
        if self.game_over:
            return False
        if self.resolve_active() or self._wunden_queue:
            # Der vorige Zug arbeitet noch seine Karten ab bzw. eine Wunde wartet
            # auf ihren Einflug. Ein zweiter Commit würde die laufende Queue
            # überschreiben und den Rest des Zuges verschlucken.
            return False
        if self._schützer_busy_count > 0:
            # Während des Schützer-Abfang-Fluges sind Eingaben (auch Multi-Space) gesperrt.
            return False
        if self.pending_erleuchtung_discard is not None:
            return False
        if self.pending_card_target is not None:
            return False
        if self.pending_dual is not None:
            return False
        if self.pending_folge_choice is not None:
            return False

        # Ab hier geht der Zug durch (auch der Dual-Umweg endet in
        # _execute_commit). Eine noch laufende Doppelklick-Karenz ist damit
        # erledigt – sonst schöbe der Timer nach einer Leertaste einen zweiten
        # Commit hinterher.
        self.cancel_auto_commit()

        incomplete = self._incomplete_kombi_groups()
        if incomplete:
            self._trigger_kombi_flash(incomplete)
            return False

        pay_steps = self._build_pay_steps()
        if pay_steps:
            self._dual_paid = []
            self._start_dual_queue(pay_steps, lambda: self._execute_commit(auto))
            return False

        self._dual_paid = []
        self._execute_commit(auto)
        return True

    @staticmethod
    def _rabia_ziel(c):
        """Worauf Rabias Rabatt wirkt.

        Zwei Familien, bewusst dieselbe Zahl: die Gottesoptionen (der Parasit
        sitzt den Göttern am nächsten) UND jede abkaufbare Gefahr. Passive
        Gefahren und solche ohne Edukt lassen sich nicht abkaufen – ein
        Rabattchip auf ihnen wäre ein Versprechen ohne Gegenwert."""
        if getattr(c, 'divine_option', False):
            return True
        return (c.card_type == CT_DANGER
                and not getattr(c, 'passiv', False)
                and bool(getattr(c, 'inputs', None)))

    def _refresh_dynamic_cards(self):
        """Synchronisiert Rabias Live-Rabatt: solange Rabia sichtbar liegt,
        tragen ALLE Gottesoptionen UND alle abkaufbaren Gefahren 20% Rabatt
        (rabatt_20, s. _rabia_ziel); wird Rabia unsichtbar, entfernt der Sync
        das Flag wieder – auch von Karten, die selbst nicht mehr sichtbar sind
        (Marker rabia_rabatt).

        Außerdem: 'Bringe einen Rächer der Götter endgültig zu Fall' löst sich
        auf, sobald KEIN Rächer in Ketten mehr im Spiel ist. Das lief früher nur
        an drei Ereignisstellen (Schützer erschöpft, Karte benutzt) – wurde
        „Lass die Ketten los" ohne sichtbaren Rächer gespielt, entstand die Karte
        gar nicht erst mit einem Ziel und blieb dauerhaft unbenutzbar im Umlauf
        hängen. Der Existenz-Check ist an den ohnehin laufenden Durchlauf über
        alle Stapel gehängt (kein zusätzlicher Scan)."""
        rabia_vis = self._rabia_visible()
        hat_bringe_karte = False

        # Raserei wird hier NICHT mehr angefasst: ihr Edukt ist seit dem Umbau
        # fest (RASEREI_KOSTEN Dual vorrat/kultist), nur ihr Produkt bleibt
        # dynamisch (s. _apply_slot_card).
        def _patch(c):
            nonlocal hat_bringe_karte
            if c is None:
                return
            if getattr(c, 'extra', None) == 'bringe_raecher_zu_fall':
                hat_bringe_karte = True
            # Das Entziehen steht bewusst AUSSERHALB der Ziel-Prüfung: verliert
            # eine Karte ihre Ziel-Eigenschaft (die Lange Hand macht aus einer
            # Option eine Gefahr), muss der Marker trotzdem aufgeräumt werden.
            if (self._rabia_ziel(c) and rabia_vis
                    and not getattr(c, 'rabatt_50', False)):
                if not getattr(c, 'rabia_rabatt', False):
                    c.rabatt_20 = True
                    c.flags.add('rabatt_20')
                    c.rabia_rabatt = True
            elif getattr(c, 'rabia_rabatt', False):
                c.rabatt_20 = False
                c.flags.discard('rabatt_20')
                c.rabia_rabatt = False

        for c in self.draw_pile:
            _patch(c)
        for c in self.discard_pile:
            _patch(c)
        for sp in self.slots:
            if sp is not None:
                _patch(sp.card)
        for sp in self.storage_slots:
            if sp is not None:
                _patch(sp.card)
        for sp in self.flying_cards:
            _patch(sp.card)
        for c in self.weitere_optionen_pile:
            _patch(c)
        for c in self.archiv_pile:
            _patch(c)

        # Blender: Kultisten-Edukt + Wissensschwelle live an den aktuellen
        # Slot gekoppelt (X = 11 − Index, 0-basiert) – je näher der Ablage,
        # desto günstiger. Nur relevant, solange er wirklich in einem Slot
        # liegt (sonst zeigt/verlangt eine Karte im Zieh-/Ablagestapel nichts).
        for i, sp in enumerate(self.slots):
            if sp is not None and getattr(sp.card, 'blender_dynamic', False):
                x = max(0, 11 - i)
                sp.card.inputs       = [('kultist', x, False)]
                sp.card.requirements = [('wissen', x, 'req')]

        if hat_bringe_karte:
            self._on_geketteter_raecher_removed()

        # Schattenspender (Blender) ändert Slot-Schwellen live über
        # Kartenbewegung hinweg – hier reicht ein Resync pro Tick statt jede
        # Bewegungsstelle (_cascade_draw, _shift_left_to_right, …) einzeln zu
        # treffen. trigger_slot_flips ist idempotent (no-op ohne Mismatch).
        self.trigger_slot_flips()

    def morgengrauen_phase(self):
        """True während des Morgengrauen-Zyklus (zweite Phase des Eremiten:
        keine Predigt, kein bezahlter Kultisten-Blick, kein Mischen per Enter).
        Wird über die 'alles_zu_seiner_zeit'-Flag des aktuellen Schließers
        erkannt – unabhängig davon, ob der Schließer im Slot oder im Deck liegt.
        Die Rundenende-Wahl aus der Fernen Zukunft hängt NICHT mehr daran, s.
        _ferne_wahl_faellig."""
        def _is_morgengrauen_schließer(c):
            return (c is not None
                    and getattr(c, 'schließer', False)
                    and getattr(c, 'alles_zu_seiner_zeit', False))
        for sp in self.slots:
            if sp is not None and _is_morgengrauen_schließer(sp.card):
                return True
        for sp in self.storage_slots:
            if sp is not None and _is_morgengrauen_schließer(sp.card):
                return True
        for c in self.draw_pile:
            if _is_morgengrauen_schließer(c):
                return True
        for c in self.discard_pile:
            if _is_morgengrauen_schließer(c):
                return True
        return False

    def _predigt_visible(self):
        """True, wenn eine 'predigt'-Karte (sie_lauschen_mir) sichtbar liegt
        (in einem Slot oder Speicher)."""
        for sp in self.slots:
            if sp is not None and not sp.face_down and getattr(sp.card, 'predigt', False):
                return True
        for sp in self.storage_slots:
            if sp is not None and not sp.face_down and getattr(sp.card, 'predigt', False):
                return True
        return False

    # ── Raserei: Live-Nachschub, solange Morgengrauen noch im Deck liegt ──────
    def _morgengrauen_im_nachziehstapel(self):
        """True, solange der Morgengrauen-Schließer noch im Nachziehstapel liegt,
        also noch nicht auf dem Spielfeld angekommen ist. Sobald er in einem Slot
        (oder Speicher) liegt, ist die Nacht da und der Nachschub hört auf –
        es gäbe dann auch kein „über Morgengrauen" mehr im Stapel."""
        for c in self.draw_pile:
            if (getattr(c, 'schließer', False)
                    and getattr(c, 'alles_zu_seiner_zeit', False)):
                return True
        return False

    def _raserei_live_insert(self, n):
        """Legt n Raserei ganz unten in den Nachziehstapel – direkt ÜBER den
        Schließer. Sie kommen damit noch im laufenden Umlauf, kurz bevor
        Morgengrauen den Stapel schließt."""
        idx = len(self.draw_pile)
        for i, c in enumerate(self.draw_pile):
            if getattr(c, 'schließer', False):
                idx = i
                break
        for _ in range(n):
            self.draw_pile.insert(idx, make_insert_card('raserei'))

    def _tick_raserei_live(self):
        """Unsägliches Verlangen: Nachschub, solange Morgengrauen noch im Deck
        liegt. Zwei Quellen, beide gleich behandelt und beide unten über den
        Schließer gelegt:
          • jeder neu gewonnene Kultist  → 1 Raserei
          • jede Stufe, um die die VORRAT-Gefahr STEIGT → 1 Raserei
        Nur nach oben: sinkt eine der beiden Zahlen, zieht der Wasserstand
        stillschweigend nach (kein Nachschub, aber ein erneuter Anstieg füttert
        wieder).

        Bewusst als Wasserstands-Vergleich statt als Hook an jeder Quelle: so
        zählt wirklich JEDE Gewinnung bzw. JEDE Eskalation – Predigt, Option,
        Operation, Freundschaft, Overlay-Wahl, Reshuffle-Upgrade, danger_mods –
        ohne dass eine neue Quelle das je vergessen könnte."""
        n_neu = 0

        kult = max(0, self.resources.get('kultist', 0))
        if kult > self._raserei_kultist_watermark:
            n_neu += kult - self._raserei_kultist_watermark
        self._raserei_kultist_watermark = kult

        hunger = max(0, self.danger_levels.get('vorrat', 0))
        if hunger > self._raserei_vorrat_watermark:
            n_neu += hunger - self._raserei_vorrat_watermark
        self._raserei_vorrat_watermark = hunger

        if n_neu and self._morgengrauen_im_nachziehstapel():
            self._raserei_live_insert(n_neu)

    def _flag_visible(self, attr):
        """True, wenn irgendeine sichtbare Karte (Slot/Speicher) das Attribut
        attr (z.B. 'joshua_aktiv') auf True hat.

        Während ein Zug abgearbeitet wird, antwortet stattdessen die Momentauf-
        nahme vom Zugbeginn (_aura_snapshot). Sonst hinge das Ergebnis eines
        Zuges an der Klickreihenfolge: seit die Karten EINZELN wegfliegen, wäre
        eine Aura (Bunter Hund, Joshua, Wiederverwertung) für alle Karten
        erloschen, die nach ihrer eigenen Karte an der Reihe sind."""
        snap = getattr(self, '_aura_snapshot', None)
        if snap is not None and attr in snap:
            return snap[attr]
        for sp in self.slots:
            if sp is not None and not sp.face_down and getattr(sp.card, attr, False):
                return True
        for sp in self.storage_slots:
            if sp is not None and not sp.face_down and getattr(sp.card, attr, False):
                return True
        return False

    def _joshua_visible(self):
        return self._flag_visible('joshua_aktiv')

    def _bunter_hund_visible(self):
        return self._flag_visible('bunter_hund_aktiv')

    def _blutmond_visible(self):
        BLUTMOND_NAMES = {'Blutmond', 'Der Blutmond hält an'}
        for sp in self.slots:
            if sp is not None and sp.card.name in BLUTMOND_NAMES:
                return True
        for sp in self.storage_slots:
            if sp is not None and sp.card.name in BLUTMOND_NAMES:
                return True
        return False

    def _on_mond_schützer_zerstört(self):
        """„Bei Zerstörung: Der Blutmond zieht weiter."

        Läuft, sobald die Leben der Mond-Gefahr ab Lv.4 aufgebraucht sind und
        die Karte sich auflöst. Das ist der EINZIGE Ausgang, der den Blutmond
        beendet – abwenden lässt sich die Mond-Gefahr nicht mehr (sie ist auf
        allen Stufen passiv).

        Zwei Dinge gehören untrennbar zusammen und stehen deshalb hier an einer
        Stelle: die Fixplatzkarte „Der Blutmond hält an" verschwindet, UND der
        Mond-Gefahrzähler fällt auf 0. Ohne das zweite bliebe der Zähler auf 4
        bzw. 5 stehen, obwohl keine Mond-Karte mehr im Spiel ist – und die
        Anzeige behauptete eine Gefahr, die niemand mehr abwenden könnte."""
        self.danger_levels['mond'] = 0
        self._remove_card_from_play('blutmond_haelt_an')

    def _ist_mond_schützer(self, card):
        """True für die Mond-Gefahr ab Lv.4 – Schützer und Gefahr in einem."""
        return getattr(card, 'mond_schützer', False)

    def _remove_ritual_gruppe(self, gruppe):
        """Entfernt alle Karten einer Ritual-Gruppe aus Stapeln, Slots und Speicher."""
        def _is_gruppe(c):
            return getattr(c, 'ritual_gruppe', None) == gruppe

        self.draw_pile             = [c for c in self.draw_pile             if not _is_gruppe(c)]
        self.discard_pile          = [c for c in self.discard_pile          if not _is_gruppe(c)]
        self.weitere_optionen_pile = [c for c in self.weitere_optionen_pile if not _is_gruppe(c)]
        self.archiv_pile = [c for c in self.archiv_pile
                                         if not _is_gruppe(c)]
        for i, sp2 in enumerate(self.slots):
            if sp2 is not None and _is_gruppe(sp2.card):
                sp2.start_destroy()
                self.flying_cards.append(sp2)
                self.slots[i] = None
        for si, sp2 in enumerate(self.storage_slots):
            if sp2 is not None and _is_gruppe(sp2.card):
                sp2.start_destroy()
                self.flying_cards.append(sp2)
                self.storage_slots[si] = None
        for sp2 in self.flying_cards:
            if _is_gruppe(sp2.card) and not sp2.collapsed and not sp2.destroying:
                sp2.collapsed = True

    # ── Neue Hilfs-Methoden ───────────────────────────────────────────────────

    def _has_any_rabatt(self, card):
        """True wenn die Karte rabatt_20 oder rabatt_50 trägt."""
        return getattr(card, 'rabatt_20', False) or getattr(card, 'rabatt_50', False)

    # Leben, die ein Schützer für das Abfangen EINER tödlichen Gefahr bezahlt.
    # Pauschal – unabhängig von Gefahrtyp, Level oder Rächer-Herkunft. Vorher
    # kostete es das Gefahr-Level (bzw. 3 beim Rächer); damit war ein Wächter
    # gegen die eine tödliche Gefahr billig und gegen die nächste teuer, ohne
    # dass man das der Karte ansah.
    SCHUETZER_TOD_KOSTEN = 5

    def _find_schützt_vor_tod_sprite(self):
        """Sucht DEN Schützer (schützt), der als nächster anspringt – in Slots
        und Speicher.

        EINZIGE Quelle der Reihenfolge. Sie gilt gleichermaßen für den Abfang
        tödlicher Gefahren UND für den Schwäche-/Verletzungs-Block; beide
        springen damit immer beim selben, dem ÄUSSERSTEN Schützer an:

            Slot 0 → 1 → … → 11, danach Speicher 1 → Speicher 2.

        Slot 0 ist der von der Ablage am WEITESTEN entfernte Platz – der
        Schützer, der dort liegt, hätte noch am längsten Zeit. Er geht zuerst;
        die vorderen bleiben als letzte Reserve liegen. Die beiden Speicher
        kommen ganz zum Schluss: was man dort geparkt hat, ist bewusst aus dem
        Förderband genommen und wird erst angetastet, wenn auf dem Brett kein
        Schützer mehr liegt.

        Zählt auch Karten, die sich gerade sichtbar drehen (flipping to
        face_up). Rückgabe: (Sprite, idx) mit idx ≥ 0 = Slot-Index,
        idx < 0 = Speicherslot −(si+1); (None, None) wenn keiner da ist."""
        for i in range(SLOT_COUNT):
            sp = self.slots[i]
            if sp is None:
                continue
            # Karte zählt als sichtbar wenn face_up ODER gerade in Richtung face_up flippend
            is_visible = not sp.face_down or (sp.flipping and not sp.flip_to)
            if is_visible and getattr(sp.card, 'schützt', False):
                return sp, i
        for si, sp in enumerate(self.storage_slots):
            if sp is not None and getattr(sp.card, 'schützt', False):
                return sp, -(si + 1)  # negativer Index → Speicherslot
        return None, None

    def _try_launch_schützer(self, danger_card, downgrade_res=None):
        """Startet die Schützer-Flugroutine, wenn ein Wächter/Rächer in Ketten
        verfügbar ist. Der äußerste Schützer fliegt zur Ablage, verliert dort
        SCHUETZER_TOD_KOSTEN Leben, stuft optional die S/V-Kaskade einmal herab
        und kehrt – falls noch Leben übrig – an seinen Platz zurück. Während
        des Fluges sind Eingaben gesperrt.

        Legt die Gefahrkarte selbst auf die Ablage (keine Niederlage) und gibt
        True zurück, wenn ein Schützer gestartet wurde, sonst False."""
        prot_sp, prot_idx = self._find_schützt_vor_tod_sprite()
        if prot_sp is None:
            return False
        # Gefahr landet auf der Ablage – sie löst diesmal KEINE Niederlage / kein
        # Upgrade aus.
        self.discard_pile.append(danger_card)
        # Schützer aus seinem Platz lösen und Ursprung merken (für den Rückflug).
        if prot_idx is not None and prot_idx >= 0:
            self.slots[prot_idx] = None
            origin = ('slot', prot_idx, SLOT_X[prot_idx], SLOT_Y[prot_idx])
        elif prot_idx is not None and prot_idx < 0:
            si = -(prot_idx + 1)
            self.storage_slots[si] = None
            origin = ('storage', si, STORE_X[si], STORE_Y)
        else:
            origin = ('none', None, prot_sp.x, prot_sp.y)
        prot_sp.schützer_origin        = origin
        prot_sp.schützer_uses_loss     = self.SCHUETZER_TOD_KOSTEN
        prot_sp.schützer_downgrade_res = downgrade_res
        prot_sp.schützer_phase         = 'to_discard'
        prot_sp.discard_on_arrive      = False
        prot_sp.archiv_on_arrive    = False
        prot_sp.collapsed              = False
        prot_sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC * 0.7)
        self.flying_cards.append(prot_sp)
        self._schützer_busy_count += 1
        return True

    def _remove_all_raecher(self):
        """Entfernt alle Rächer der Götter aus dem Spiel; gibt Anzahl zurück."""
        def _is_raecher(c):
            return getattr(c, 'is_raecher', False)
        n = 0
        n += sum(1 for c in self.draw_pile    if _is_raecher(c))
        n += sum(1 for c in self.discard_pile if _is_raecher(c))
        self.draw_pile    = [c for c in self.draw_pile    if not _is_raecher(c)]
        self.discard_pile = [c for c in self.discard_pile if not _is_raecher(c)]
        for i, sp in enumerate(self.slots):
            if sp is not None and _is_raecher(sp.card):
                n += 1
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
        for si, sp in enumerate(self.storage_slots):
            if sp is not None and _is_raecher(sp.card):
                n += 1
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None
        for sp in self.flying_cards:
            if _is_raecher(sp.card) and not sp.collapsed and not sp.destroying:
                n += 1
                sp.collapsed = True
        return n

    # Die beiden Karten, die Erleuchtungen ins Deck legen. Sie sind BASE-
    # Optionen (kein Insert-Key), deshalb werden sie über ihren Namen erkannt –
    # dieselbe Quelle wie die Schließer-Sperre in click_slot.
    SEHER_NAMEN = ('Prophet', 'Großer Seher')

    def _entferne_seher(self):
        """Entfernt beide Sehertypen restlos aus dem Spiel (Effekt „Entfernt
        Seher" der Dämmerung, feuert beim Herausschieben).

        Vorher löste die Dämmerung nur nachgezogene Seher/Erleuchtungen einzeln
        beim Ziehen auf; die Karten blieben also im Kreislauf und tauchten
        immer wieder als Blitzanimation auf. Jetzt sind sie einmal weg – die
        Nacht nimmt dem Orakel die fremden Augen, nicht bloß deren Auftritte."""
        def _ist_seher(c):
            return getattr(c, 'name', None) in self.SEHER_NAMEN
        self.draw_pile    = [c for c in self.draw_pile    if not _ist_seher(c)]
        self.discard_pile = [c for c in self.discard_pile if not _ist_seher(c)]
        self.weitere_optionen_pile = [c for c in self.weitere_optionen_pile
                                      if not _ist_seher(c)]
        self.archiv_pile  = [c for c in self.archiv_pile  if not _ist_seher(c)]
        for i, sp in enumerate(self.slots):
            if sp is not None and _ist_seher(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
        for si, sp in enumerate(self.storage_slots):
            if sp is not None and _ist_seher(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None

    def polizei_block_reason(self, card):
        """Grund, warum eine polizei_bedingung-Karte („Trophäe für den
        Kommissar") gerade nicht nutzbar ist, oder None wenn nutzbar.
        - 'keine_gefahr': keine Razzia-Gefahr aktiv (nichts zu bestechen)

        Die frühere zweite Sperre (Verdacht ≤ 25, „Bei so viel Trubel kann ich
        nichts für sie tun") ist entfallen: sie nahm die Karte ausgerechnet
        dann aus dem Spiel, wenn man sie am dringendsten brauchte.
        """
        if not getattr(card, 'polizei_bedingung', False):
            return None
        if self.danger_levels.get('verdacht', 0) == 0:
            return 'keine_gefahr'
        return None

    def ablenkung_blocked(self, card):
        """True wenn eine ablenkung_bedingung-Karte ('Ablenkungsmanöver') gerade
        gesperrt ist: ab Verdacht-Gefahr ≥ 3 sehen sie das Manöver kommen."""
        return (getattr(card, 'ablenkung_bedingung', False)
                and self.danger_levels.get('verdacht', 0) >= 3)

    def _raecher_in_ketten_visible(self):
        """True wenn mindestens ein Rächer in Ketten sichtbar (nicht face_down) ist."""
        for sp in self.slots:
            if sp is not None and not sp.face_down and getattr(sp.card, 'insert_key', None) == 'raecher_in_ketten':
                return True
        return False

    def _any_geketteter_raecher_exists(self):
        """True wenn mindestens ein Rächer in Ketten noch irgendwo im Spiel ist.

        Muss WIRKLICH alle Aufenthaltsorte abdecken, weil die Prüfung laufend
        (jeden Frame, siehe _refresh_dynamic_cards) über die Existenz von
        'Bringe einen Rächer der Götter endgültig zu Fall' entscheidet:
          • flying_cards – ein Rächer in Ketten ist als Schützer unterwegs zur
            Ablage und gehört noch keinem Slot an. Karten, die bereits
            zerstört/kollabiert sind, zählen NICHT (das sind die gerade
            entfernten – genau darauf verlassen sich die Aufrufer, die direkt
            nach start_destroy() prüfen).
          • _shuffle_bucket – während des Mischens liegen die Karten weder im
            Zieh- noch im Ablagestapel."""
        def _is(c):
            return getattr(c, 'insert_key', None) == 'raecher_in_ketten'
        if any(_is(c) for c in self.draw_pile):
            return True
        if any(_is(c) for c in self.discard_pile):
            return True
        if any(_is(c) for c in self._shuffle_bucket):
            return True
        for sp in self.slots:
            if sp is not None and _is(sp.card) and not sp.destroying:
                return True
        for sp in self.storage_slots:
            if sp is not None and _is(sp.card):
                return True
        for sp in self.flying_cards:
            if _is(sp.card) and not sp.destroying and not sp.collapsed:
                return True
        if any(_is(c) for c in self.weitere_optionen_pile):
            return True
        if any(_is(c) for c in self.archiv_pile):
            return True
        return False

    def _on_geketteter_raecher_removed(self):
        """Prüft ob noch Rächer in Ketten im Spiel sind; entfernt sonst alle
        'Bringe einen Rächer der Götter endgültig zu Fall'-Karten."""
        if not self._any_geketteter_raecher_exists():
            self._remove_all_bringe_raecher_zu_fall()

    def _remove_all_bringe_raecher_zu_fall(self):
        """Entfernt alle 'Bringe einen Rächer der Götter endgültig zu Fall' aus dem Spiel."""
        def _is(c):
            return getattr(c, 'extra', None) == 'bringe_raecher_zu_fall'
        before = sum(1 for c in self.draw_pile if _is(c))
        before += sum(1 for c in self.discard_pile if _is(c))
        before += sum(1 for c in self.weitere_optionen_pile if _is(c))
        before += sum(1 for c in self.archiv_pile if _is(c))
        self.draw_pile                = [c for c in self.draw_pile                if not _is(c)]
        self.discard_pile             = [c for c in self.discard_pile             if not _is(c)]
        self.weitere_optionen_pile    = [c for c in self.weitere_optionen_pile    if not _is(c)]
        self.archiv_pile = [c for c in self.archiv_pile if not _is(c)]
        for i, sp in enumerate(self.slots):
            if sp is not None and _is(sp.card):
                before += 1
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
        for si, sp in enumerate(self.storage_slots):
            if sp is not None and _is(sp.card):
                before += 1
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None
        if before > 0:
            pass

    def _remove_one_geketteter_raecher(self):
        """Entfernt den vordersten sichtbaren Rächer in Ketten aus einem Slot."""
        for i, sp in enumerate(self.slots):
            if sp is not None and not sp.face_down and getattr(sp.card, 'insert_key', None) == 'raecher_in_ketten':
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                self._on_geketteter_raecher_removed()
                return

    def _destroy_newest_dangers(self, res, n):
        """Zerstört n der 'neuesten' Gefahrkarten des Typs res.
        Priorität: höchster Slot → höchstes im Nachziehstapel → niedrigstes im Ablagestapel."""
        destroyed = 0
        # 1. Slots (höchster Index zuerst)
        for i in range(SLOT_COUNT - 1, -1, -1):
            if destroyed >= n:
                break
            sp = self.slots[i]
            if sp is not None and self._is_typed_danger(sp.card, res):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                destroyed += 1
        # 2. Nachziehstapel (vorne = oben = neuster)
        new_draw = []
        for c in self.draw_pile:
            if destroyed < n and self._is_typed_danger(c, res):
                destroyed += 1
            else:
                new_draw.append(c)
        self.draw_pile = new_draw
        # 3. Ablagestapel (hinten = index 0 = ältester; wir nehmen vorne = neueste zuerst)
        new_disc = []
        for c in reversed(self.discard_pile):
            if destroyed < n and self._is_typed_danger(c, res):
                destroyed += 1
            else:
                new_disc.append(c)
        self.discard_pile = list(reversed(new_disc))

    def _find_schwarzer_spiegel(self):
        """Gibt die Karte des Schwarzen Spiegels zurück, wenn sichtbar; sonst None."""
        for sp in self.slots:
            if sp is not None and not sp.face_down and getattr(sp.card, 'schwarzer_spiegel', False):
                return sp.card
        for sp in self.storage_slots:
            if sp is not None and getattr(sp.card, 'schwarzer_spiegel', False):
                return sp.card
        return None

    def _find_knochenrahmen(self):
        """Gibt die sichtbare Knochenrahmen-Karte zurück (knochenverwertung-Flag), sonst None."""
        for sp in self.slots:
            if sp is not None and not sp.face_down and getattr(sp.card, 'knochenverwertung', False):
                return sp.card
        return None

    # Schwäche und Verletzung stehen hier BEWUSST NICHT mehr drin: sie sind
    # seit dem Kaskaden-Ausbau keine Gefahren mit Stufen mehr, sondern
    # Hinderniskarten. Gegen sie hilft der Wächter (bzw. der Rächer in Ketten),
    # nicht der Spiegel.
    _SPIEGEL_RESOURCES = frozenset({
        'geld', 'vorrat', 'wissen', 'kontakt', 'kultist',
        'reliquie', 'verdacht',
    })

    def _spiegel_intercept(self, res, direction):
        """Prüft ob der Schwarze Spiegel eine Gefahrenänderung für `res` intercepten soll.
        Pro Ressource bis zu 2× invertieren (Leichter Kratzer → Tiefer Riss).
        Beim dritten Versuch wird der Spiegel zerstört."""
        if self._spiegel_intercepting:
            return False
        spiegel = self._find_schwarzer_spiegel()
        if spiegel is None:
            return False
        if res not in self._SPIEGEL_RESOURCES:
            return False
        kratzer = f'spiegel_kratzer_{res}'
        riss    = f'spiegel_riss_{res}'
        if riss in spiegel.flags:
            # Bereits 2× invertiert → Spiegel zerstören
            self._destroy_spiegel(spiegel)
            return False
        if kratzer in spiegel.flags:
            spiegel.flags.add(riss)
            spiegel.flags.discard(kratzer)
        else:
            spiegel.flags.add(kratzer)
        self._spiegel_intercepting = True
        return True

    def _destroy_spiegel(self, spiegel_card):
        """Zerstört den Schwarzen Spiegel (Animation)."""
        # In Slots
        for i, sp in enumerate(self.slots):
            if sp is not None and sp.card is spiegel_card:
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                return
        for si, sp in enumerate(self.storage_slots):
            if sp is not None and sp.card is spiegel_card:
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None
                return

    def _apply_lange_hand_click(self, card):
        """Wandelt eine ct_option zur Gefahr um und gibt ihr tödlich + 50% Rabatt."""
        if getattr(card, 'rabatt_50', False):
            return
        if card.card_type != CT_OPTION or getattr(card, 'passiv', False):
            return
        card.card_type = CT_DANGER
        card.tödlich = True
        card.flags.add('tödlich')
        if getattr(card, 'rabatt_20', False):
            card.rabatt_20 = False
            card.flags.discard('rabatt_20')
        card.rabatt_50 = True
        card.flags.add('rabatt_50')

    def _rabia_visible(self):
        return self._flag_visible('rabia_aktiv')

    def _wiederverwertung_visible(self):
        return self._flag_visible('wiederverwertung_aktiv')

    def _schließer_visible(self):
        return self._flag_visible('schließer')

    def effective_inputs(self, card):
        """Liefert die Edukt-Liste, wie sie aktuell wirken soll – live unter
        Einfluss sichtbarer Freundschaften (Rabia/Verdacht-Gott) und
        dynamischer Sonderkosten (Gustav 80% Verdacht, Knochenverwertung)."""
        if self.is_flipped(card):
            # Flip-Kauf: das Produkt der Karte ist jetzt ihr Preis. Bewusst OHNE
            # die übrigen Live-Modifikatoren – der verdrehte Kauf ist ein
            # Ausnahmefall, kein regulärer Handel.
            return self._swap_sides(card)[0]
        if getattr(card, 'gustav_dynamic', False):
            cur = self.resources.get('verdacht', 0)
            cost = kfm_round(cur * 0.9)
            return [('verdacht', cost, False)]
        if getattr(card, 'knochenverwertung', False):
            rabatt = self._knochenverwertung_rabatt
            new_inputs = []
            for res, count, recyc in card.inputs:
                if res == 'kultist':
                    count = max(0, count - rabatt)
                new_inputs.append((res, count, recyc))
            return new_inputs
        inputs = list(card.inputs)
        # Rabatt auf Edukte (außer Verdacht)
        has_rabatt_50 = getattr(card, 'rabatt_50', False)
        has_rabatt_20 = getattr(card, 'rabatt_20', False)
        if has_rabatt_50:
            inputs = [(res, kfm_round(count * 0.5) if res != 'verdacht' else count, recyc)
                      for res, count, recyc in inputs]
        elif has_rabatt_20:
            inputs = [(res, kfm_round(count * 0.8) if res != 'verdacht' else count, recyc)
                      for res, count, recyc in inputs]
        # Wiederverwertung: alle Vorrat-Edukte werden recycelt (nicht verbraucht).
        if self._wiederverwertung_visible():
            inputs = [
                (res, count, True)
                if (res == 'vorrat' and not recyc)
                else (res, count, recyc)
                for res, count, recyc in inputs
            ]
        return inputs

    def effective_outputs(self, card):
        """Liefert die Produkt-Liste live unter Einfluss sichtbarer
        Freundschaften (Joshua, Rabia auf Gottesoptionen)."""
        if self.is_flipped(card):
            # Flip-Kauf: das Edukt der Karte ist jetzt ihr Ertrag.
            return self._swap_sides(card)[1]
        outputs = list(card.outputs)
        if getattr(card, 'joshua_faehig', False) and self._joshua_visible():
            outputs.append(('kontakt', 3, False))
        has_rabatt_50 = getattr(card, 'rabatt_50', False)
        has_rabatt_20 = getattr(card, 'rabatt_20', False)
        if has_rabatt_50:
            outputs = [(res, kfm_round(count * 0.5) if res == 'verdacht' else count, recyc)
                       for res, count, recyc in outputs]
        elif has_rabatt_20:
            outputs = [(res, kfm_round(count * 0.8) if res == 'verdacht' else count, recyc)
                       for res, count, recyc in outputs]
        if self._bunter_hund_visible():
            outputs = [
                (res, count * 2 if res == 'kultist' else count, recyc)
                for res, count, recyc in outputs
            ]
        return outputs

    def _apply_predigt(self, auto=False):
        """+1 Kultist je Zugbestätigung, solange „…Also spreche ich" liegt.

        Ohne Ausnahme: JEDER Zug zählt. `auto=True` (die automatischen
        Zugbestätigungen einer Zug-Karte – zuege_N, Schwächeanfall …) predigt
        genauso wie die eigene Bestätigung, eine „5 Züge"-Karte bringt also
        fünf Kultisten statt einem. Vorher schwieg die Karte bei Autocommits,
        obwohl sie sichtbar lag – das war für den Spieler nicht erkennbar.

        Auch der Pack-Modus predigt (das war früher eine zweite, stumme
        Ausnahme, und sie traf ausgerechnet „Der Einfall meines Lebens": die
        Karte startet die Abreise bedingungslos, also riss sie mit ihrem eigenen
        Zug die Predigt ab, während „Sie lauschen mir…" sichtbar liegen blieb).
        Auf die Wertung wirkt das nicht – gezählt werden allein die eingepackten
        Reliquien (abreise_score)."""
        if self._predigt_visible():
            self.resources['kultist'] = self.resources.get('kultist', 0) + 1

    def _auto_commit_lethal(self):
        """Simuliert das Förderband nach dem aktuellen Commit und meldet True,
        wenn eine tödliche Gefahr durch das Push-off würde. Wird für die Gustav-
        Klick-Prüfung (nutzung_rundenende) und die Renderer-Darkness benutzt."""
        will_clear = set(e['idx'] for e in self.selection
                         if e['kind'] == 'slot')
        sim_slots = [None if i in will_clear else self.slots[i]
                     for i in range(SLOT_COUNT)]
        # Fixplatzkarten überspringt das echte Förderband (s. _cascade_draw /
        # _shift_left_to_right) – die Simulation muss das genauso tun, sonst
        # warnt sie ständig vor einem Tod, der gar nicht eintritt. Dasselbe gilt
        # für Schützer: die verankern sich beim Push, statt zu fallen, und
        # schieben damit eine ANDERE Karte heraus (s. _push_verlierer).
        idx = self._push_verlierer(sim_slots, bool(self.draw_pile))
        if idx is None:
            return False
        pushed_sprite = sim_slots[idx]
        card = getattr(pushed_sprite, 'card', None)
        if card is None:
            return False
        return (card.card_type == CT_DANGER
                and getattr(card, 'tödlich', False))

    def _execute_commit(self, auto=False):
        """Wendet die Karten an; bei Produkt-Dual erst Wahl-Overlays, dann Finalize."""
        # Predigt: solange "…Also spreche ich" sichtbar liegt, gibt jede EIGENE
        # Zug-Bestätigung +1 Kultist – auch im Pack-Modus.
        self._apply_predigt(auto)
        # Knochenverwertung: nur den tatsächlichen Kultisten-VERBRAUCH dieser
        # Runde zählen (Produktion wird ignoriert). Es werden alle negativen
        # Kultisten-Posten summiert, nicht die Netto-Bilanz des Trades: -3 und +3
        # im selben Zug ergeben +3 Rabatt, nicht 0. effective_inputs wird hier
        # gelesen, BEVOR Ressourcen abgezogen werden (reiner Lese-Zugriff).
        knochenrahmen = self._find_knochenrahmen()
        knochen_wird_gespielt = (knochenrahmen is not None and
                                 any(e.get('card') is knochenrahmen for e in self.selection))
        kultist_verbraucht = 0
        if knochenrahmen is not None and not knochen_wird_gespielt:
            for entry in self.selection:
                sel_card = entry.get('card')
                if sel_card is None:
                    continue
                for res, cnt, recov in self.effective_inputs(sel_card):
                    if res == 'kultist' and recov != 'inf':
                        kultist_verbraucht += cnt
                for res, amt in entry.get('dual_allocs', []):
                    if res == 'kultist':
                        kultist_verbraucht += amt

        # Beim Klicken aufgelöste Dual-Zahlungen jetzt wirklich abziehen.
        # Live-Effekte (Wiederverwertung) wirken erst HIER auf die tatsächlich
        # gewählte Konstellation: was effective_inputs bei einem einfachen
        # Edukt recyceln würde, wird auch beim Dual-Anteil recycelt.
        wiederverwertung = self._wiederverwertung_visible()
        recyc_by_card = {}
        for entry in self.selection:
            card = entry.get('card')
            for res, amt in entry.get('dual_allocs', []):
                if res in DUAL_PSEUDO_RES:
                    continue  # nichts = kostenlos, Schwelle = nur vorausgesetzt
                self.resources[res] = max(0, self.resources.get(res, 0) - amt)
                recycelt = (wiederverwertung and res == 'vorrat')
                if recycelt and amt > 0 and card is not None:
                    for _ in range(amt):
                        recyc_by_card.setdefault(id(card), []).append(make_resource_card(res))

        # Schergen des Unerbittlichen Rächers: JETZT zählen, solange die Auswahl
        # noch vollständig dasteht und die Dual-Aufteilungen aufgelöst sind.
        # Vorgerückt wird erst am Ende von _finalize_commit – zu diesem Zeitpunkt
        # liegen die benutzten Karten noch in ihren Slots, und ein Platztausch
        # würde sie mit dem Rächer verwechseln.
        self._schergen_schritte = self._zaehle_schergen_schritte()

        self._gain_steps    = []
        self._folge_choices = []
        self._commit_recyc  = recyc_by_card
        self._retired_any   = False
        # Auren einfrieren, solange dieser Zug läuft (s. _flag_visible). Die
        # Karten fliegen jetzt einzeln weg – ohne die Momentaufnahme bekäme die
        # zuerst geklickte Karte eine Aura, die der zuletzt geklickten fehlt.
        self._aura_snapshot = {
            attr: self._flag_visible(attr)
            for attr in ('joshua_aktiv', 'bunter_hund_aktiv',
                         'wiederverwertung_aktiv')
        }
        # Die Karten der Reihe nach auflösen – bei mehr als einer Karte mit
        # resolve_delay Abstand (s. _start_resolve_queue). Alles, was erst nach
        # der letzten Karte passieren darf, steckt in _execute_commit_rest.
        self._start_resolve_queue(
            list(self.selection),
            lambda: self._execute_commit_rest(kultist_verbraucht))

    # ── Getaktete Auflösung: eine Karte nach der anderen ─────────────────────

    def resolve_delay(self):
        """Abstand zwischen zwei Karten eines Mehrkarten-Zuges (Sekunden),
        auf die in config festgelegten Grenzen geklemmt."""
        try:
            v = float(settings.get('resolve_delay'))
        except (TypeError, ValueError):
            v = config.RESOLVE_DELAY_DEFAULT
        return max(config.RESOLVE_DELAY_MIN, min(config.RESOLVE_DELAY_MAX, v))

    def resolve_active(self):
        """True, solange dieser Commit noch Karten abarbeitet.

        Auch dann noch True, wenn die Warteschlange leer ist, die letzte Karte
        aber noch in einem ihrer Overlays hängt – `_resolve_finish` ist gesetzt,
        bis wirklich alles durch ist."""
        return self._resolve_finish is not None or bool(self._resolve_queue)

    def _start_resolve_queue(self, entries, finish):
        """Arbeitet die Auswahl-Einträge der Reihe nach ab und ruft danach
        `finish`.

        Die ERSTE Karte läuft sofort – ein Einkartenzug bleibt damit exakt so
        synchron, wie er es immer war (commit_turn darf True zurückgeben, ohne
        dass irgendwo eine halbe Runde offen hängt). Erst ab der zweiten Karte
        tickt der Takt."""
        self._resolve_queue  = list(entries)
        self._resolve_finish = finish
        self._resolve_timer  = self.resolve_delay()
        if self._resolve_queue:
            self._resolve_step()
        else:
            self._finish_resolve_queue()

    def _resolve_step(self):
        """Eine Auswahl-Position vollständig abarbeiten: Karte wirken lassen,
        IHRE Wahl-Overlays zeigen und danach die Karte selbst wegräumen.

        Die Overlays gehören mit in den Schritt – sonst wären die Produktwahlen
        aller Karten eine anonyme Kette am Ende des Zuges, und man wüsste bei
        keiner mehr, zu welcher Karte sie gehört."""
        entry = self._resolve_queue.pop(0)
        card  = entry.get('card')
        rc = self._apply_slot_card(card) if card is not None else []
        if rc:
            self._commit_recyc.setdefault(id(card), []).extend(rc)

        gains  = self._gain_steps
        folges = self._folge_choices
        self._gain_steps    = []
        self._folge_choices = []

        def _fertig():
            self._retire_entry(entry)
            self._resolve_timer = self.resolve_delay()
            if not self._resolve_queue:
                self._finish_resolve_queue()

        def _nach_dual():
            if folges:
                self._start_folge_queue(folges, _fertig)
            else:
                _fertig()

        if gains:
            self._start_dual_queue(gains, _nach_dual)
        else:
            _nach_dual()

    def _retire_entry(self, entry):
        """Die Karte dieses Eintrags wegräumen – aber nur, wenn sie in diesem
        Zug nicht noch einmal drankommt. Eine scalable Karte steht mit jeder
        Aktivierung einzeln in der Auswahl; sie darf erst nach der letzten
        fliegen."""
        kind, idx = entry.get('kind'), entry.get('idx')
        if kind is None or idx is None:
            return
        if any(e.get('kind') == kind and e.get('idx') == idx
               for e in self._resolve_queue):
            return
        if self._retire_used_card(kind, idx):
            self._retired_any = True

    def _finish_resolve_queue(self):
        finish = self._resolve_finish
        self._resolve_finish = None
        self._resolve_queue  = []
        if finish is not None:
            finish()

    def _tick_resolve(self, dt):
        if not self._resolve_queue:
            return
        if self._awaiting_player_input():
            return          # Quittier-/Wahl-Overlay offen – die Uhr steht
        if self.game_over or self.game_won:
            # Kein Takt mehr über einem beendeten Spiel: den Rest in einem
            # Rutsch abarbeiten, damit _finalize_commit nicht offen hängt.
            while self._resolve_queue and not self._awaiting_player_input():
                self._resolve_step()
            return
        self._resolve_timer -= dt
        if self._resolve_timer > 0.0:
            return
        self._resolve_step()

    def _execute_commit_rest(self, kultist_verbraucht):
        """Alles, was erst NACH der letzten aufgelösten Karte gelten darf.

        Die Wahl-Overlays der einzelnen Karten sind hier längst durch (sie
        laufen in _resolve_step mit ihrer Karte). Übrig bleiben nur die
        Kombi-Gruppen: die gehören keiner einzelnen Karte, sondern erst der
        vollständigen Auswahl."""
        # Vollständig ausgewählte Kombi-Gruppen: Kind EINMAL spawnen (die
        # Mitglieder selbst werden über den normalen Benutzt-Pfad verschlungen).
        for gid in self._complete_kombi_groups():
            grp = KOMBI_GROUPS[gid]
            for fentry in grp['folgekarten']:
                self._dispatch_folgekarte_entry(fentry, source_card=None)

        # Knochenverwertung: den gezählten Kultisten-Verbrauch als Rabatt buchen
        if kultist_verbraucht > 0:
            self._knochenverwertung_rabatt = min(
                self._knochenverwertung_rabatt + kultist_verbraucht, 15)

        folge_choices = list(self._folge_choices)
        self._folge_choices = []

        def _after_dual():
            if folge_choices:
                self._start_folge_queue(folge_choices, self._finalize_commit)
            else:
                self._finalize_commit()

        if self._gain_steps:
            steps = self._gain_steps
            self._gain_steps = []
            self._start_dual_queue(steps, _after_dual)
            return
        _after_dual()

    def _zaehle_schergen_schritte(self):
        """Wie viele Schritte der Unerbittliche Rächer durch diesen Commit macht.

        „Meine Schergen werden ihn aufspüren": ein Schritt je benutztem Rächer
        der Götter (es können mehrere in einem Zug sein) und ein Schritt je
        Reliquie in einem Edukt einer benutzten Karte. Bei Doppelressourcen
        zählt die KONKRETE Wahl des Spielers (dual_allocs) – ein mit Kultisten
        bezahlter Rächer kostet also keine Reliquienschritte, wohl aber den
        einen Schritt für den Rächer selbst.

        Liegt kein Unerbittlicher im Spiel (alle Charaktere außer dem Gefallenen
        Engel), wird gar nicht erst gezählt."""
        if self._unerbittlicher()[1] is None:
            return 0
        schritte = 0
        for entry in self.selection:
            card = entry.get('card')
            if card is None:
                continue
            if getattr(card, 'is_raecher', False) and not getattr(card, 'unerbittlich', False):
                schritte += 1
            for res, cnt, _recyc in self.effective_inputs(card):
                if res == 'reliquie':
                    schritte += cnt
            for res, amt in entry.get('dual_allocs', []):
                if res == 'reliquie':
                    schritte += amt
        return schritte

    def _retire_used_card(self, kind, idx):
        """Räumt EINE benutzte Karte weg: entweder bleibt sie liegen (Rest-Uses,
        Inplace-Verwandlung) oder sie fliegt zur Ablage.

        Aus _finalize_commit herausgelöst, damit das getaktete Auflösen die
        Karte SOFORT wegfliegen lassen kann, statt bis zum Ende des Zuges zu
        warten. Vorher liefen erst alle Effekte und danach flogen alle Karten
        gemeinsam los – man sah die Ressourcenzähler ticken, aber nicht, welche
        Karte dahintersteckte.

        Gibt True zurück, wenn die Karte ihren Platz verlassen hat."""
        sp = self.slots[idx] if kind == 'slot' else self.storage_slots[idx]
        if sp is None:
            return False
        card = sp.card
        rc   = self._commit_recyc.pop(id(card), [])

        def _bleibt(used):
            card.used_this_round = used
            self.discard_pile.extend(rc)
            return False

        # Inplace-Verwandlung (WirdZu): die neue Identität bleibt frisch
        # nutzbar im Slot liegen (z.B. Wächter, Lass die Ketten los) statt
        # zur Ablage zu fliegen.
        if getattr(card, '_just_transformed', False):
            card._just_transformed = False
            return _bleibt(False)

        if kind == 'slot' and getattr(card, 'divine_option', False):
            next_level = min(card.level + 1, 5)
            self.god_levels[card.god] = next_level
            if card.level < 5:
                self.discard_pile.append(
                    make_divine_option_card(card.god, next_level))
            # Wie Operationen/Rituale: zur Ablage fliegen und schon im Flug
            # shattern. Die neue Gottesoption liegt bereits oben auf der Ablage
            # und erscheint so unter der zersplitternden Karte. recyc-Ressourcen
            # werden bei Ankunft nachgereicht.
            sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
            sp.flight_vx = (sp.target_x - sp.start_x) / ANIM_TO_DISC
            sp.flight_vy = (sp.target_y - sp.start_y) / ANIM_TO_DISC
            sp.recyc_resources = rc
            sp.start_destroy()
            sp.pending_arrive_destroyed = True
            self.flying_cards.append(sp)
            self.slots[idx] = None
            return True

        if card.card_type == CT_OPTION and getattr(card, 'scalable', False):
            if card.uses > 0:
                return _bleibt(False)   # k > 0: noch Aktivierungen übrig
            # k == 0: vollständig genutzt → fällt durch zur Ablage-Logik

        if (card.card_type == CT_OPTION and card.uses > 1
                and not getattr(card, 'scalable', False)):
            # Mehrfach-Uses: Karte bleibt im Slot, Uses wird dekrementiert.
            # Beim Herausschieben via _push_off geht sie auf Ablage (weil
            # used_this_round=True), nicht auf Unbenutzt.
            card.uses -= 1
            return _bleibt(True)

        orig_uses = getattr(card, 'original_uses', 1)
        if card.card_type == CT_DANGER and orig_uses > 1:
            # Gefahrenkarte mit mehreren Uses (z.B. Schwäche): bleibt im Slot
            # solange uses > 1. Bei letzter Nutzung (uses=1) wird sie besiegt:
            # Danger-Level auf 0 zurücksetzen, Karte geht auf Ablage.
            # Kein Upgrade – nur wenn sie ungenutzt herausgeschoben wird.
            card.uses -= 1
            if card.uses > 0:
                return _bleibt(True)
            card.used_this_round = True
            if card.danger_for in self.danger_levels:
                self.danger_levels[card.danger_for] = 0
            card.uses = orig_uses   # für eventuelle Wiederverwendung zurücksetzen
            # fällt durch → geht auf Ablage

        # Auskurierte Wunde kehrt in ihr Deck zurück (Pool), damit sie später
        # wieder gezogen werden kann. Nur DIESE eine Karte – es gibt keine
        # Kaskade mehr, die mit aufgeräumt würde.
        if kind == 'slot' and getattr(card, 'ist_wunde', False):
            self.wunden_pool.append(getattr(card, 'fixplatz_slot', 1))
            self.wunden_pool.sort()

        card.used_this_round = True
        sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
        sp.discard_on_arrive = card.card_type in (CT_OPTION, CT_DANGER)
        sp.recyc_resources   = rc
        self._maybe_early_shatter(sp)
        self.flying_cards.append(sp)
        if kind == 'slot':
            self.slots[idx] = None
        else:
            self.storage_slots[idx] = None
            self._storage_last_action = None
        return True

    def _finalize_commit(self):
        """Abschluss des Zuges: Zugwechsel, Nachziehen, Rächerschritte.

        Die benutzten Karten sind hier bereits weg – sie werden einzeln beim
        getakteten Auflösen weggeräumt (_retire_used_card)."""
        recyc_by_card = self._commit_recyc
        used_indices  = self._retired_any

        for leftover in recyc_by_card.values():
            self.discard_pile.extend(leftover)
        self._commit_recyc  = {}
        self._retired_any   = False
        self._aura_snapshot = None      # Auren wieder live ablesen

        self.selection = []
        # Flip-Markierungen gelten nur für den Zug, in dem umgedreht wurde –
        # sonst bliebe eine Karte mit disposition KEEP dauerhaft verdreht.
        self._flip_cards.clear()
        self.turn_no  += 1

        delay = ANIM_TO_DISC * 0.5 if used_indices else 0.0
        if self.draw_pile:
            self._cascade_draw(delay=delay)
        else:
            self._shift_left_to_right(delay=delay)

        # Erst jetzt, wo die benutzten Karten ihre Slots verlassen haben und
        # nachgezogen ist, rückt der Unerbittliche vor (s. _zaehle_schergen_schritte).
        if getattr(self, '_schergen_schritte', 0):
            self._unerbittlicher_schritt(self._schergen_schritte)
        self._schergen_schritte = 0

        if all(s is None for s in self.slots) and not self.draw_pile and not self.flying_cards:
            self.reshuffle_with_consumption()
        else:
            self.trigger_unlock_flips()

    # ── Folgekarten-System ────────────────────────────────────────────────────

    def _schließer_visible(self):
        return any(
            sp is not None and not sp.face_down
            and getattr(sp.card, 'schließer', False)
            for sp in self.slots
        )

    def _nachziehstapel_offen(self):
        """True, solange der Schließer noch IM Nachziehstapel liegt.

        Die EINZIGE Bedingung dafür, dass etwas oben auf den Nachziehstapel
        gelegt werden darf. Sobald der Schließer den Stapel verlassen hat – er
        liegt in einem Slot, fliegt zur Ablage oder der Reshuffle läuft schon –
        ist der Umlauf zu Ende, und was jetzt noch oben aufgelegt würde, käme
        NACH dem Schließer herein.

        Genau so entkam bisher der Zorn der Reliquiengefahr: sie legt ihre
        Rächer direkt in den Nachziehstapel und prüfte gar nichts. Der frühere
        Test `_schließer_visible()` (Schließer liegt in einem Slot) hätte sie
        auch nicht gefasst, sobald der Schließer schon unterwegs zur Ablage
        war."""
        return any(getattr(c, 'schließer', False) for c in self.draw_pile)

    def _lege_oben_auf_nachziehstapel(self, card):
        """Legt `card` oben auf den Nachziehstapel – oder auf die Ablage, wenn
        der Umlauf bereits geschlossen ist (s. _nachziehstapel_offen).
        EINZIGE Stelle, an der Spielmechaniken den Stapel von oben füttern."""
        if self._nachziehstapel_offen():
            self.draw_pile.insert(0, card)
        else:
            self.discard_pile.append(card)

    def _place_folgekarte(self, card_key, ziel):
        """Legt eine einzelne Folgekarte an ihr Ziel ('ablage' | 'nachzieh').
        Ist der Umlauf schon geschlossen, geht 'nachzieh' oben auf die Ablage.
        Fixplatz-Karten werden direkt auf den vorgesehenen Speicherslot platziert."""
        card = make_insert_card(card_key)
        if getattr(card, 'fixplatz_speicher_1', False):
            self._place_on_storage_1(card)
            return
        if getattr(card, 'fixplatz_speicher_2', False):
            self._place_on_storage_2(card)
            return
        if ziel in ('nachzieh', 'nachziehstapel'):
            self._lege_oben_auf_nachziehstapel(card)
        else:
            self.discard_pile.append(card)

    def _place_on_storage(self, idx, card):
        """Legt eine Fixplatz-Karte auf Speicherslot `idx`. Eine dort liegende
        gewöhnliche Karte wird per _push_off zur Ablage geschoben.

        Liegt dort schon eine ANDERE Fixplatz-Karte, bleibt die liegen und die
        neue geht auf die Ablage: Fixplatzkarten verdrängen einander nie – dieselbe
        Regel wie bei den Slots (s. _slot_fixplatz_frei). Betrifft in der Praxis
        nur ein zweites „Der Blutmond hält an" aus einem wiederholten Ritual."""
        existing = self.storage_slots[idx]
        if existing is not None:
            if getattr(existing.card, 'fixplatz_speicher_1', False) or \
               getattr(existing.card, 'fixplatz_speicher_2', False):
                self.discard_pile.append(card)
                return
            self.storage_slots[idx] = None
            self._push_off(existing)
        self.storage_slots[idx] = CardSprite(card, STORE_X[idx], STORE_Y,
                                             face_down=False)

    def _place_on_storage_1(self, card):
        """Legt eine Fixplatz-Karte auf Speicher 1 (Index 0)."""
        self._place_on_storage(0, card)

    def _place_on_storage_2(self, card):
        """Legt eine Fixplatz-Karte auf Speicher 2 (Index 1)."""
        self._place_on_storage(1, card)

    def _remove_card_from_play(self, card_key):
        """Sucht alle Vorkommen einer benannten Karte im gesamten Deck und
        entfernt sie. Sichtbar liegende Exemplare bekommen eine Auflöse-Anim."""
        from carddata import INSERT_CARD_DATA
        target_name = INSERT_CARD_DATA.get(card_key, {}).get('name')
        if target_name is None:
            return
        n_removed = 0

        def _is_match(c):
            return c is not None and c.name == target_name

        before = len(self.draw_pile)
        self.draw_pile = [c for c in self.draw_pile if not _is_match(c)]
        n_removed += before - len(self.draw_pile)

        before = len(self.discard_pile)
        self.discard_pile = [c for c in self.discard_pile if not _is_match(c)]
        n_removed += before - len(self.discard_pile)

        before = len(self.weitere_optionen_pile)
        self.weitere_optionen_pile = [c for c in self.weitere_optionen_pile if not _is_match(c)]
        n_removed += before - len(self.weitere_optionen_pile)

        before = len(self.archiv_pile)
        self.archiv_pile = [c for c in self.archiv_pile if not _is_match(c)]
        n_removed += before - len(self.archiv_pile)

        for i, sp in enumerate(self.slots):
            if sp is not None and _is_match(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                n_removed += 1

        for si, sp in enumerate(self.storage_slots):
            if sp is not None and _is_match(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None
                n_removed += 1

        if n_removed:
            pass

    def _remove_one_card_from_play(self, card_key):
        """Entfernt genau ein Exemplar der benannten Karte.
        Suchordnung: Slots → Speicher-Slots → Nachziehstapel (oben) → Ablagestapel (oben).
        Gibt True zurück wenn etwas entfernt wurde."""
        from carddata import INSERT_CARD_DATA
        target_name = INSERT_CARD_DATA.get(card_key, {}).get('name')
        if target_name is None:
            return False

        def _is_match(c):
            return c is not None and c.name == target_name

        for i, sp in enumerate(self.slots):
            if sp is not None and _is_match(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                return True

        for si, sp in enumerate(self.storage_slots):
            if sp is not None and _is_match(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.storage_slots[si] = None
                return True

        for i, c in enumerate(self.draw_pile):
            if _is_match(c):
                del self.draw_pile[i]
                return True

        for i in range(len(self.discard_pile) - 1, -1, -1):
            if _is_match(self.discard_pile[i]):
                del self.discard_pile[i]
                return True

        return False

    def _mische_buergerkrieg_pool_ein(self, n):
        """Mischt n mal zufällig eine Karte aus BUERGERKRIEG_POOL (mit
        Zurücklegen, also Wiederholungen möglich) an eine zufällige Position
        in den Nachziehstapel – für "Der Bürgerkrieg dauert an". Der Pool
        enthält die vier Übeltäter UND die Beutekarte 'unheilige_gueter';
        ob eine Ziehung Bedrohung oder Fund ist, entscheidet der Zufall."""
        from carddata import BUERGERKRIEG_POOL
        # Ist der Umlauf schon geschlossen (der Schließer hat den Stapel
        # verlassen), gehen sie auf die Ablage: von dort mischt sie der gleich
        # folgende Reshuffle ein. „Einmischen" bleibt Einmischen – nur nicht
        # mehr in einen Stapel, der eigentlich zu ist.
        offen = self._nachziehstapel_offen()
        for _ in range(n):
            card = make_insert_card(random.choice(BUERGERKRIEG_POOL))
            if offen:
                self.draw_pile.insert(random.randint(0, len(self.draw_pile)), card)
            else:
                self.discard_pile.append(card)

    def _dispatch_folgekarte_entry(self, entry, source_card=None):
        """Verarbeitet einen einzelnen folgekarten-Eintrag.

        Formen:
          ('wahl', [keys], ziel)      – Auswahl-Overlay (Spieler wählt 1)
          ('wahl_wird_zu', [keys])    – Auswahl-Overlay; das Gewählte ersetzt
                                        source_card in-place (kein Abwurf)
          ('legen_n', key, n, ziel)   – legt n Exemplare (kompakte Variante)
          ('entfernt', key)           – sucht und entfernt benannte Karte
          ('wird_zu',  key)           – verwandelt source_card in andere Karte
                                        (in-place: mutiert source_card)
          (card_key, ziel)            – normale Folgekarte (insert)
        """
        if not entry:
            return
        tag = entry[0]
        if tag == 'wahl' and len(entry) == 3:
            _, keys, ziel = entry
            self._folge_choices.append(
                {'keys': list(keys), 'ziel': ziel, 'card': source_card})
        elif tag == 'wahl_wird_zu' and len(entry) == 2:
            _, keys = entry
            self._folge_choices.append(
                {'keys': list(keys), 'ziel': 'wird_zu', 'card': source_card})
        elif tag == 'legen_n' and len(entry) == 4:
            _, folge_key, n, ziel = entry
            for _ in range(n):
                self._place_folgekarte(folge_key, ziel)
        elif tag == 'entfernt' and len(entry) == 2:
            _, target_key = entry
            self._remove_card_from_play(target_key)
        elif tag == 'entfernt_einen' and len(entry) == 2:
            _, target_key = entry
            self._remove_one_card_from_play(target_key)
        elif tag == 'wird_zu' and len(entry) == 2:
            _, new_key = entry
            if source_card is not None:
                self._transform_card_inplace(source_card, new_key)
                # Markierung: die neue Identität soll im Slot liegen bleiben
                # (wie der Wächter), statt nach dem Zug zur Ablage zu fliegen.
                source_card._just_transformed = True
        else:
            folge_key, ziel = entry
            self._place_folgekarte(folge_key, ziel)

    def _transform_card_inplace(self, card, new_key):
        """Verwandelt eine Karten-Instanz in eine andere (laut INSERT_CARD_DATA
        oder SPECIAL_CARD_DATA – Charakterkarten wie „Mein Pulver" stehen dort).
        Mutiert die Instanz, damit Sprites, Stapel-Verweise usw. erhalten bleiben."""
        new_card = (make_insert_card(new_key) if new_key in INSERT_CARD_DATA
                    else make_special_card(new_key))
        # Kern-Attribute übernehmen
        card.name        = new_card.name
        card.card_type   = new_card.card_type
        card.inputs      = list(new_card.inputs)
        # Voraussetzungen gehören zur Identität der Karte und müssen mitwandern –
        # sonst behielte die verwandelte Karte die Schwelle ihrer alten Identität.
        card.requirements = list(getattr(new_card, 'requirements', []))
        card.outputs     = list(new_card.outputs)
        card.extra       = new_card.extra
        card.uses        = new_card.uses
        card.original_uses = new_card.original_uses
        card.flags       = set(new_card.flags)
        card.folgekarten = list(new_card.folgekarten)
        card.danger_mods = list(new_card.danger_mods)
        card.display_tags = dict(new_card.display_tags)
        # Weitere identitätsbestimmende Felder, die NICHT über SIMPLE_FLAG_ATTRS
        # laufen (eigene Attribute, keine reinen Set-Flags) – müssen genauso
        # explizit mitgezogen werden wie 'requirements' oben, sonst behält die
        # verwandelte Karte die alten Werte (oder 0/None/leer, wenn die alte
        # Identität das Feld nie gesetzt hatte).
        card.schwarze_wunden       = getattr(new_card, 'schwarze_wunden', 0)
        card.ungenutzt_danger_mods = list(getattr(new_card, 'ungenutzt_danger_mods', []))
        card.ungenutzt_folgekarten = list(getattr(new_card, 'ungenutzt_folgekarten', []))
        _neue_leiter = getattr(new_card, 'slot_schwellen', None)
        card.slot_schwellen = list(_neue_leiter) if _neue_leiter else None
        # Abgeleitete Flag-Attribute neu rechnen: ALLE einfachen Flags aus der
        # neuen Identität übernehmen. (Eine fest verdrahtete Teilliste driftete
        # früher aus SIMPLE_FLAG_ATTRS heraus – z.B. fehlten keine_gnade und
        # alles_zu_seiner_zeit, sodass Morgengrauen keine Raserei nachlud.)
        for attr in SIMPLE_FLAG_ATTRS:
            setattr(card, attr, getattr(new_card, attr, False))
        # zuege/push_extra sind parametrisch (zuege_N), stehen also NICHT in
        # SIMPLE_FLAG_ATTRS und müssen aus den neuen Flags nachgerechnet werden –
        # sonst behielte der frisch gewählte Beruf die Zugzahl der Jobkarte (0).
        card.derive_zuege()
        card.effekt_bei_ablage = getattr(new_card, 'effekt_bei_ablage', False)
        card.disposition = getattr(new_card, 'disposition', DISP_KEEP)
        card.gegenkarte_key = getattr(new_card, 'gegenkarte_key', None)
        # ritual_gruppe MUSS mitgezogen werden (i.d.R. auf None): sonst behält das
        # fertige Ergebnis die Gruppe seiner Ritualkette. „Der Wächter steht" bliebe
        # dann Gruppe 'waechter', „Lass die Ketten los" Gruppe 'ketten' – und ein
        # zweiter, abgebrochener Anlauf desselben Rituals (es gibt 2 Kopien von
        # „Ein Ritual vorbereiten") würde das bereits fertige Ergebnis per
        # _remove_ritual_gruppe mitlöschen, auch aus dem Speicherslot.
        card.ritual_gruppe = getattr(new_card, 'ritual_gruppe', None)
        # Ausgänge und Effektzeilen neu ableiten: sie hängen an folgekarten,
        # disposition und den Flags, die gerade alle ausgetauscht wurden. Ohne
        # das trüge die verwandelte Karte weiter die Symbole und Effektzeilen
        # ihrer alten Identität – der frisch gewählte Beruf behielte z.B. das
        # „—" (wird ersetzt) der Jobkarte.
        card.refresh_ausgaenge()
        # Karten-spezifische Erzeugungs-Effekte (z.B. Morgengrauen → Raserei laden)
        self._fire_card_creation_effects(card)

    def _militaer_uebernimmt_present(self):
        """True wenn eine Karte mit dem militaer_uebernimmt-Flag irgendwo im Spiel
        liegt (Slots, Speicher, Stapel, Ablage)."""
        def _check(it):
            for c in it:
                card = getattr(c, 'card', c)
                if card is not None and getattr(card, 'militaer_uebernimmt', False):
                    return True
            return False
        return (_check(self.slots) or _check(self.storage_slots)
                or _check(self.draw_pile) or _check(self.discard_pile))

    def _militaer_verdacht_to_discard(self):
        """Verschiebt alle (echten Kaskaden-)Verdacht-Gefahrenkarten direkt auf
        die Ablage (kein Upgrade). Skriptgefahren wie Raserei sind keine
        Verdacht-Kaskadengefahren und bleiben unangetastet (siehe _is_typed_danger)."""
        def _is_verdacht_danger(card):
            return self._is_typed_danger(card, 'verdacht')

        moved = 0
        # Slots leeren
        for i, sp in enumerate(self.slots):
            if sp is not None and _is_verdacht_danger(sp.card):
                self.discard_pile.insert(0, sp.card)
                self.slots[i] = None
                moved += 1
        # Speicherslots
        for i, sp in enumerate(self.storage_slots):
            if sp is not None and _is_verdacht_danger(sp.card):
                self.discard_pile.insert(0, sp.card)
                self.storage_slots[i] = None
                moved += 1
        # Nachziehstapel
        to_keep = []
        for card in self.draw_pile:
            if _is_verdacht_danger(card):
                self.discard_pile.insert(0, card)
                moved += 1
            else:
                to_keep.append(card)
        self.draw_pile = to_keep
        if moved:
            pass

    def _fire_card_creation_effects(self, card):
        """Effekte, die bei der Erzeugung/Verwandlung einer Karte ausgelöst werden."""
        if getattr(card, 'keine_gnade', False):
            # Morgengrauen entsteht direkt vor dem Mischen (_fire_schließer_discard
            # → _begin_schließer_reshuffle), „zum Zeitpunkt des Reshuffles" ist
            # also genau hier. Die Karten gehen auf die Ablage und werden vom
            # Reshuffle regulär im ganzen Nachziehstapel verteilt.
            hunger_lvl = self.danger_levels.get('vorrat', 0)
            kultisten  = max(0, self.resources.get('kultist', 0))
            n_raserei  = RASEREI_BASIS + hunger_lvl + kultisten
            for _ in range(n_raserei):
                raserei = make_insert_card('raserei')
                self.discard_pile.append(raserei)
        if getattr(card, 'militaer_uebernimmt', False):
            self._militaer_verdacht_to_discard()

    def _start_folge_queue(self, choices, finish):
        """Arbeitet die gesammelten ('wahl', …)-Schritte per Overlay ab."""
        self._folge_choices = list(choices)
        self._folge_finish  = finish
        self._process_next_folge_choice()

    def _process_next_folge_choice(self):
        if not self._folge_choices:
            cb = self._folge_finish
            self._folge_finish = None
            if cb is not None:
                cb()
            return
        self.pending_folge_choice = self._folge_choices.pop(0)

    def confirm_folge_choice(self, idx):
        """Spieler hat eine Folgekarte gewählt; legt sie ab und setzt fort."""
        if self.pending_folge_choice is None:
            return
        keys = self.pending_folge_choice['keys']
        ziel = self.pending_folge_choice['ziel']
        if 0 <= idx < len(keys):
            chosen = keys[idx]
            src    = self.pending_folge_choice.get('card')
            # ziel='wird_zu': die gewählte Karte wird nicht platziert, sie
            # ERSETZT die Quellkarte an Ort und Stelle (Jobkarte → Beruf).
            if ziel == 'wird_zu':
                self.pending_folge_choice = None
                if src is not None:
                    self._transform_card_inplace(src, chosen)
                    src._just_transformed = True
                self._process_next_folge_choice()
                return
            self.pending_folge_choice = None
            self._place_folgekarte(chosen, ziel)
            # Freundschaft-Wahl: die anderen 3 nicht gewählten Freundschaften
            # werden – unter sich zufällig gemischt – ganz unten an Weitere
            # Optionen angehängt (gezogen wird von vorne, sie liegen also zuletzt).
            _ALL_FREUNDSCHAFTEN = ['egbert', 'joshua', 'gustav', 'rabia']
            if chosen in _ALL_FREUNDSCHAFTEN:
                rejected = [k for k in _ALL_FREUNDSCHAFTEN if k != chosen]
                random.shuffle(rejected)
                for k in rejected:
                    self.weitere_optionen_pile.append(make_insert_card(k))
            self._process_next_folge_choice()

    def _grow_cost(self, card):
        """Gierig: erhöht gierig_faktor um +gierig_step und multipliziert alle
        Eduktforderungen mit dem neuen Faktor (relativ zu den Basiskosten).

        Beispiel: Basis 5 Kultist, Faktor 1→2 → 10 Kultist; dann 2→3 → 15.
        Mutation in-place; die Karteninstanz überlebt Reshuffle (gleiche Instanz)."""
        step = getattr(card, 'gierig_step', 1)
        card.gierig_faktor = getattr(card, 'gierig_faktor', 1) + step
        faktor = card.gierig_faktor
        base   = getattr(card, 'gierig_base_inputs', card.inputs)
        card.inputs = [(res, kfm_round(cnt * faktor), recyc) for res, cnt, recyc in base]
        parts = []
        for res, cnt, _ in card.inputs:
            label = '/'.join(res) if isinstance(res, tuple) else res
            parts.append(f"{cnt} {RES_NAMES.get(label, label)}"
                         if not isinstance(res, tuple) else f"{cnt} {label}")

    # ── Karte anwenden ────────────────────────────────────────────────────────

    @staticmethod
    def _bundle_recyc_cards(recyc_cards):
        """Bündelt gleichartige Ressourcenkarten (> 2 desselben Typs) zu einer
        gestapelten Karte. Einzel- und Zweierkarten bleiben ungrupiert.

        Reihenfolge: sortiert nach (infinite DESC, resource-Reihenfolge) damit
        ∞-Karten vor normalen Recyc-Karten liegen (Ablage-Lesbarkeit)."""
        from collections import defaultdict
        groups = defaultdict(list)
        for c in recyc_cards:
            groups[(c.resource, c.infinite)].append(c)
        result = []
        for (res, infinite), cards in groups.items():
            n = len(cards)
            if n >= 2:
                result.append(make_resource_card(res, infinite=infinite, amount=n))
            else:
                result.extend(cards)
        return result

    def _apply_slot_card(self, card):
        """Wendet die Karte an. Gibt Recycling-Ressourcenkarten zurück."""
        if card.card_type == CT_RESOURCE:
            amt = getattr(card, 'amount', 1)
            self.resources[card.resource] = self.resources.get(card.resource, 0) + amt
            return []

        recyc_cards = []

        if getattr(card, 'beschlagnahmung_dynamic', False):
            # Bestechung (2× ∞-Einheiten, in Geld/Kontakt) wird bereits über die
            # Dual-Zahlung abgewickelt – hier ist nichts mehr abzuziehen.
            return recyc_cards

        # Spiegelschliff: Verdacht = SPIEGEL_SCHLIFF_BASIS − bezahltes Geld
        # (Dual geld/nichts). Bezahltes Geld steckt in dual_allocs; nichts-Anteile
        # produzieren Verdacht. Basis == Dual-Menge des Edukts, damit volle
        # Geldzahlung den Verdacht auf 0 drückt (siehe carddata).
        if getattr(card, 'spiegel_schliff_dynamic', False):
            geld_gezahlt = 0
            for entry in self.selection:
                if entry.get('card') is not card:
                    continue
                for res, amt in entry.get('dual_allocs', []):
                    if res == 'geld':
                        geld_gezahlt += amt
            verdacht_gain = SPIEGEL_SCHLIFF_BASIS - geld_gezahlt
            if verdacht_gain > 0:
                self.resources['verdacht'] = self.resources.get('verdacht', 0) + verdacht_gain

        # Raserei: dynamisches Produkt = RASEREI_VERDACHT_JE_KULTIST × Anzahl
        # gewählter Kultisten im Edukt. Dual-Zahlung wurde bereits im Overlay
        # abgezogen (dual_allocs); wir entnehmen daraus die Kultisten-Zahl.
        if getattr(card, 'raserei_dynamic', False):
            chosen_kultisten = 0
            for entry in self.selection:
                if entry.get('card') is not card:
                    continue
                for res, amt in entry.get('dual_allocs', []):
                    if res == 'kultist':
                        chosen_kultisten += amt
            verdacht_gain = chosen_kultisten * RASEREI_VERDACHT_JE_KULTIST
            if verdacht_gain > 0:
                self.resources['verdacht'] = self.resources.get('verdacht', 0) + verdacht_gain
            # einmalig greift; keine Folgekarten, keine danger_mods.
            return recyc_cards

        # Wiederverwertung-Recycling steckt bereits in effective_inputs (recyc=True);
        # hier genügt der normale recov-Pfad.
        for res, count, recov in self.effective_inputs(card):
            if isinstance(res, tuple):
                continue  # Dual-Edukt wurde bereits per Overlay abgezogen
            if recov == 'inf':
                # ∞-Edukt: verbrauche `count` wiederkehrende (∞) Ressourcenkarten
                # dieses Typs aus dem Spiel – KEIN Ressourcen-Abzug, keine Recyc-
                # Karten. (Vorher wurde 'inf' fälschlich wie Recyc behandelt.)
                self._consume_infinite(res, count)
                continue
            self.resources[res] = max(0, self.resources.get(res, 0) - count)
            if recov:
                for _ in range(count):
                    recyc_cards.append(make_resource_card(res))

        # Knochenverwertung-Karte gespielt: der angesammelte Rabatt wurde gerade
        # oben in effective_inputs auf ihre Kultisten-Kosten angewandt → jetzt
        # verbraucht und zurücksetzen. (Früher lief der Reset VOR dem Abzug, womit
        # der Rabatt wirkungslos war und voller Preis abgezogen wurde.)
        if getattr(card, 'knochenverwertung', False):
            self._knochenverwertung_rabatt = 0

        for res, count, recov in self.effective_outputs(card):
            if isinstance(res, tuple):
                # Dual-Produkt: Aufteilung wählt der Spieler im Overlay
                self._gain_steps.append(
                    self._dual_step('gain', res[0], res[1], count))
                continue
            if recov == 'inf':
                for _ in range(count):
                    recyc_cards.append(make_resource_card(res, infinite=True))
                continue
            if recov:
                for _ in range(count):
                    recyc_cards.append(make_resource_card(res))
            else:
                self.resources[res] = self.resources.get(res, 0) + count

        if card.extra is not None and card.extra.startswith('boost_uses'):
            # extra = 'boost_usesN' → N zusätzliche Nutzungen für eine
            # vom Spieler gewählte Option (dauerhaft auf der Karteninstanz).
            try:
                amount = int(card.extra[len('boost_uses'):])
            except ValueError:
                amount = 1
            # Eingespielter Ablauf: in der Standardfassung +5 Nutzungen (wie früher),
            # nur in der TESTVERSION auf +2 reduziert.
            if not config.TESTVERSION and card.extra == 'boost_uses2':
                amount = 5
            self.pending_card_target = {'mode': 'boost', 'amount': amount}
        elif card.extra == 'swap_io':
            self.pending_card_target = {'mode': 'swap'}
        elif card.extra == 'wiederverwertung_langfristig':
            self.pending_card_target = {'mode': 'wiederverwertung_rabatt'}
        elif card.extra == 'egbert_betoerer':
            # Egal aus welchem Slot: Spieler wählt eine beliebige sichtbare,
            # nicht-passive Option, die 20% Rabatt erhält.
            self.pending_card_target = {'mode': 'egbert_rabatt'}
        elif card.extra == 'flip_buy_once':
            # Lies die Litanei rückwärts: Spieler dreht EINE fremde Option um
            # und kauft sie in dieser Richtung. Kartendaten bleiben unberührt –
            # der Tausch passiert nur bei der Auswertung (s. _flip_buy_resolve).
            self.pending_card_target = {'mode': 'flip_buy'}
        elif card.extra == 'startet_abreise':
            # Der Einfall meines Lebens: löst die Abreise bedingungslos aus – can_start_abreise()
            # wird bewusst NICHT geprüft, sonst könnte ausgerechnet der Zustand
            # nach der teuersten Karte des Spiels das Packen verhindern.
            if self.abreise_mode is None:
                self.abreise_mode  = 'packing'
                self.abreise_step  = 0
                self.abreise_score = 0
                self.abreise_fail  = None

        elif str(card.extra or '').startswith('wissen_floor_'):
            # Die Höhe steht im extra-Namen (wissen_floor_N) – eine Quelle für
            # Wirkung und Anzeige, s. cards.wissen_floor_wert.
            floor = wissen_floor_wert(card.extra)
            old_w = self.resources.get('wissen', 0)
            if floor > old_w:
                self.resources['wissen'] = floor
                self.trigger_slot_flips()
        elif card.extra == 'lass_die_ketten_los':
            # Ersetze alle sichtbaren (nicht wiederkehrenden) Rächer der Götter
            # inplace durch Rächer in Ketten. Wiederkehrende Rächer ("Unerbittlicher
            # Rächer") tragen kein einmalig-Flag und bleiben unberührt.
            n = 0
            for sp in self.slots:
                if (sp is not None and not sp.face_down
                        and getattr(sp.card, 'is_raecher', False)
                        and getattr(sp.card, 'einmalig', False)):
                    self._transform_card_inplace(sp.card, 'raecher_in_ketten')
                    # insert_key/is_raecher sind nicht Teil des generischen
                    # Transforms; hier nötig, damit der gefesselte Rächer von
                    # _raecher_in_ketten_visible()/_any_geketteter_raecher_exists()
                    # erkannt wird und nicht mehr als Gefahr-Rächer zählt.
                    sp.card.insert_key = 'raecher_in_ketten'
                    sp.card.is_raecher = False
                    n += 1
            if n > 0:
                pass
            else:
                pass
        elif card.extra == 'bringe_raecher_zu_fall':
            for _ in range(2):
                raecher = make_raecher_card()
                self.discard_pile.append(raecher)
        elif card.extra == 'lange_hand_schwur':
            self.lange_hand_mode = True

        if card.card_type == CT_GOD and getattr(card, 'divine_option', False):
            pass

        elif card.card_type == CT_DANGER:
            danger_for = card.danger_for
            card_level = getattr(card, 'danger_level', 1)

            if getattr(card, 'is_raecher', False):
                pass  # Rächer sind selbst die Strafe; danger_levels bleibt unverändert
            elif getattr(card, 'mond_danger', False):
                # Unerreichbar: die Mond-Gefahr ist auf JEDER Stufe passiv und
                # damit nie „genutzt". Der Blutmond endet allein über die
                # Zerstörung des Mond-Schützers (_on_mond_schützer_zerstört) –
                # es soll genau EINE Stelle geben, die danger_levels['mond']
                # zurücksetzt und „Der Blutmond hält an" wegräumt.
                pass
            else:
                if danger_for == 'reliquie':
                    # Stufe X → X Rächer der Götter oben auf den NACHZIEHSTAPEL
                    # (Pfeil ↑ auf der Karte). Über die Ablage kamen sie erst
                    # nach dem nächsten Mischen zurück – der Zorn der Götter
                    # soll aber noch in diesem Umlauf hereinlaufen. Die Stufe
                    # steckt allein in der ANZAHL: jeder einzelne Rächer kostet
                    # unverändert 5 (siehe make_raecher_card).
                    # …aber nur, solange der Umlauf überhaupt noch läuft: ist
                    # der Schließer schon aus dem Stapel heraus, gehen sie auf
                    # die Ablage und kommen mit dem nächsten Mischen wieder.
                    n_raecher = max(1, card_level)
                    for _ in range(n_raecher):
                        self._lege_oben_auf_nachziehstapel(make_raecher_card())
                # Eine GENUTZTE (abgewendete) Gefahr verstärkt sich NICHT mehr
                # – Upgrades passieren nur noch beim Schieben oder Reshuffle.

        # push(N): N zusätzliche Zugbestätigungen nach diesem Zug. Bewusst NACH
        # der extra-Kette und als eigenständiges if – push_extra ist ein Flag,
        # kein extra-Wert, und muss zusätzlich zu jedem extra feuern können.
        if getattr(card, 'push_extra', 0):
            self.start_auto_push(card.push_extra)

        # Folgekarten: ('wahl', …) sammelt fürs Overlay; sonst direkt platzieren.
        # Neu: ('entfernt', key) entfernt Karte aus dem Spiel; ('wird_zu', key)
        # verwandelt diese Karte in eine andere (in-place Replace).
        for entry in getattr(card, 'folgekarten', []):
            self._dispatch_folgekarte_entry(entry, source_card=card)

        if getattr(card, 'extra', None) == 'bringe_raecher_zu_fall':
            self._on_geketteter_raecher_removed()

        # Passive Karten: danger_mods feuern ausschließlich via _arrive_destroyed
        # (Push-off), nicht beim aktiven Commit – sonst Doppeltrigger. Dasselbe
        # gilt für Schwarze Wunden: bei aktiven Karten („Den Spiegel weihen")
        # schlagen sie hier zu, beim passiven Unerbittlichen Rächer erst beim
        # Herausschieben (_arrive_pushed_danger).
        if not getattr(card, 'passiv', False):
            self._apply_danger_mods(card)
            if getattr(card, 'schwarze_wunden', 0):
                self._spawn_schwarze_wunden(card.schwarze_wunden)
        return self._bundle_recyc_cards(recyc_cards)

    # ── Kaskaden-Begleitkarten: Schwächeanfälle und Wunden ───────────────────
    #
    # Schwäche und Verletzung sind die einzigen Gefahren, die pro STUFE eine
    # Begleitkarte ins Spiel bringen. Die Gefahrkarte selbst ist dafür leicht
    # abzuwenden (ein Klick, kostet 2×Level+1 Züge); der eigentliche Druck kommt
    # von den Begleitkarten. Abwenden räumt sie restlos weg.

    def _waechter_blockt(self, res, n=1):
        """Der ÄUSSERSTE Schützer fängt bis zu `n` Schwäche-/Verletzungs-Stufen
        ab und bezahlt je Stufe ein Leben. Gibt die Zahl der abgefangenen
        Stufen zurück (0 = nichts abgefangen).

        Es springt IMMER nur dieser eine an – derselbe, den auch eine tödliche
        Gefahr losschicken würde (s. _find_schützt_vor_tod_sprite). Reichen
        seine Leben nicht für alle Stufen, kommt der Rest durch; der nächste
        Schützer rückt NICHT nach. Früher lief das über eine Schleife, die
        reihum bei jedem Schützer ein Leben abzog – eine große Schwäche-Welle
        entkräftete damit den gesamten Bestand auf einmal.

        Aus _upgrade_danger herausgelöst, weil Schwäche und Verletzung seit dem
        Kaskaden-Ausbau nicht mehr dort durchlaufen – ohne diese Methode hätte
        der Wächter sie stillschweigend nicht mehr abgewehrt, obwohl sein
        Tooltip genau das verspricht."""
        if res not in KASKADEN_BEGLEIT_GEFAHREN or n <= 0:
            return 0
        wsp, widx = self._find_schützt_vor_tod_sprite()
        if wsp is None or wsp.card.uses <= 0:
            return 0
        geblockt       = min(n, wsp.card.uses)
        wsp.card.uses -= geblockt
        self.waechter_heartbeat_t   = 5.0
        self.waechter_heartbeat_bpm = 180
        if wsp.card.uses <= 0:
            # Schützer erschöpft → zerstören
            wsp.start_destroy()
            self.flying_cards.append(wsp)
            if widx is not None and widx >= 0:
                self.slots[widx] = None
            else:
                for si, s in enumerate(self.storage_slots):
                    if s is wsp:
                        self.storage_slots[si] = None
            if getattr(wsp.card, 'insert_key', None) == 'raecher_in_ketten':
                self._on_geketteter_raecher_removed()
            if self._ist_mond_schützer(wsp.card):
                self._on_mond_schützer_zerstört()
        return geblockt

    def _begleiter_delta(self, res, delta):
        """Eine Schwäche-/Verletzungsänderung anwenden.

        Der Wächter (und der Rächer in Ketten) fängt Zunahmen ab – je Stufe ein
        Leben, wie vor dem Kaskaden-Ausbau. Es springt aber nur der äußerste
        Schützer an, nicht die ganze Reihe (s. _waechter_blockt). Der Schwarze
        Spiegel greift hier bewusst NICHT: Schwäche und Verletzung sind keine
        Gefahren mehr, er invertiert nur noch echte Gefahrenstufen."""
        if delta == 0:
            return
        if delta < 0:
            self._remove_kaskaden_begleiter(res, -delta)
            return
        rest = delta - self._waechter_blockt(res, delta)
        if rest > 0:
            self._spawn_kaskaden_begleiter(res, rest)

    def _spawn_kaskaden_begleiter(self, res, n=1):
        """n Begleitkarten zur Gefahr `res` ins Spiel bringen (eine je Stufe)."""
        for _ in range(max(0, n)):
            if res == 'schwäche':
                self.discard_pile.append(make_insert_card('schwaecheanfall'))
            elif res == 'verletzung':
                self._ziehe_wunde()

    def _spawn_schwarze_wunden(self, n=1):
        """n Schwarze Wunden schlagen – unheilbar, ihr Poolplatz ist verbraucht.
        Kein Wächter fängt sie ab: sie sind keine Gefahrenstufe, sondern eine
        Wunde, die einfach da ist (deshalb NICHT über _begleiter_delta)."""
        for _ in range(max(0, n)):
            self._ziehe_wunde(schwarz=True)

    def _ziehe_wunde(self, schwarz=False):
        """Meldet eine Wunde an. Sie fliegt NICHT sofort ein, sondern reiht
        sich in die Wundenschlange ein (s. _tick_wunden_queue): erst wenn der
        laufende Push komplett abgewickelt ist und das Brett stillsteht, sucht
        sie sich ihren Platz und kommt herein. Löst ein Zug mehrere Wunden aus,
        kommen sie nacheinander – jede sichtbar für sich.

        Sofort und synchron passiert hier nur eines: die Prüfung auf die
        dreizehnte Wunde. Sie hängt allein am Wundendeck, nicht am Brett –
        eingerechnet sind dabei die bereits angemeldeten Wunden, sonst
        griffen zwei Wunden in einem Zug nach demselben letzten Platz."""
        if len(self.wunden_pool) <= len(self._wunden_queue):
            self._tod_durch_wunde(schwarz)
            return
        self._wunden_queue.append(bool(schwarz))
        if self._wunden_timer <= 0.0:
            self._wunden_timer = self.resolve_delay()

    def _waehle_wunden_slot(self):
        """Slot-Nummer (1-basiert), auf die die nächste Wunde geht – oder None.

        In Rängen, innerhalb eines Rangs zufällig:
          Rang 0 – alles außer Gefahren (leerer Slot oder gewöhnliche Karte)
          Rang 1 – Gefahrenkarten

        Der zweite Rang ist der Grund für diese Funktion: früher wurde blind
        aus allen erlaubten Plätzen gelost, und eine Wunde schob regelmäßig
        eine Gefahr heraus – die sich dafür prompt hochstufte. Eine Wunde ist
        Hindernis genug; sie soll nicht nebenbei die Gefahrenuhr weiterdrehen.

        Ausgeschlossen bleiben nur die beiden Fälle aus _slot_wunde_erlaubt:
        andere Fixplatzkarten (die verdrängt keine Wunde) und TÖDLICHE
        Gefahren (die Wunde schöbe sie hinaus und beendete das Spiel). Wirklich
        gar kein Platz bleibt damit nur, wenn das ganze Brett aus Fixplätzen
        besteht – oder in dem Grenzfall, dass jeder übrige Slot eine tödliche
        Gefahr trägt; dann verlierst du ohnehin beim nächsten Push, und die
        Wunde soll dich nicht vorzeitig hinrichten."""
        kandidaten = [s for s in self.wunden_pool
                      if self._slot_wunde_erlaubt(s - 1)]
        if not kandidaten:
            return None

        def _rang(s):
            sp = self.slots[s - 1]
            return 1 if (sp is not None and sp.card.card_type == CT_DANGER) else 0

        bester = min(_rang(s) for s in kandidaten)
        return random.choice([s for s in kandidaten if _rang(s) == bester])

    def _tick_wunden_queue(self, dt):
        """Angemeldete Wunden nacheinander einfliegen lassen.

        Wartet auf drei Dinge, in dieser Reihenfolge: keine offene
        Spielerentscheidung, alle Karten des Zuges aufgelöst, und das Brett
        steht still (der Push ist durch – _board_busy, nicht is_animating, sonst
        wartete die Schlange auf sich selbst). Erst dann tickt der Takt."""
        if not self._wunden_queue:
            self._wunden_timer = 0.0
            return
        if self._awaiting_player_input() or self.resolve_active():
            return
        if self._board_busy():
            return
        self._wunden_timer -= dt
        if self._wunden_timer > 0.0:
            return
        self._wunden_timer = self.resolve_delay()
        self._platziere_naechste_wunde()

    def _platziere_naechste_wunde(self):
        """Nimmt die vorderste angemeldete Wunde und legt sie hin."""
        schwarz = self._wunden_queue.pop(0)
        slot    = self._waehle_wunden_slot()
        if slot is None:
            return          # kein brauchbarer Platz – überspringen, kein Tod
        self.wunden_pool.remove(slot)
        if not self._place_wunde(slot, schwarz=schwarz):
            self.wunden_pool.append(slot)
            self.wunden_pool.sort()

    def flush_wunden_queue(self):
        """Alle angemeldeten Wunden sofort hinlegen, ohne Takt und ohne auf das
        Brett zu warten. Für Tests und Tutorial-Aufbauten, die einen fertigen
        Zustand brauchen statt einer Animation."""
        while self._wunden_queue:
            self._platziere_naechste_wunde()
        self._wunden_timer = 0.0

    def _vergifte_wunde(self, card):
        """Vergiftet Wunden (Schwarzassasin): wandelt eine bereits platzierte
        NORMALE Wunde in eine Schwarze Wunde um – ausgelöst, wenn eine Karte
        mit dem Flag `vergiftet_wunden` sie auf dem Förderband passiert (s.
        _cascade_draw/_shift_left_to_right, wo Fixplatzkarten übersprungen
        werden). Nur die konkret passierte Wunde, keine Aura auf alle Wunden."""
        if not getattr(card, 'ist_wunde', False) or getattr(card, 'schwarze_wunde', False):
            return
        card.name = SCHWARZE_WUNDE_NAME
        card.flags.discard('zuege_1')
        card.inputs = []
        card.flags.add('passiv')
        card.passiv          = True
        card.zuege            = 0
        card.push_extra       = 0
        card.display_tags     = {SCHWARZE_WUNDE_NAME: SCHWARZE_WUNDE_TIP}
        card.schwarze_wunde   = True
        card.refresh_ausgaenge()

    def _slot_wunde_erlaubt(self, idx):
        """True, wenn auf Slot `idx` (0-basiert) eine Wunde landen darf.

        Zwei Ausschlussgründe, beide zum Schutz des Spielers:
        • dort liegt schon eine Fixplatzkarte (die verdrängt keine andere)
        • dort liegt eine TÖDLICHE Gefahr – die Wunde würde sie herausschieben
          und damit das Spiel beenden. Eine Verletzung ist ein Hindernis, keine
          Hinrichtung; sie sucht sich stattdessen einen anderen Platz."""
        if not self._slot_fixplatz_frei(idx):
            return False
        sp = self.slots[idx]
        return not (sp is not None
                    and sp.card.card_type == CT_DANGER
                    and getattr(sp.card, 'tödlich', False))

    def _tod_durch_wunde(self, schwarz=False):
        """Die dreizehnte Wunde: das Wundendeck ist leer, es gibt keine Karte
        mehr, die sie tragen könnte. Spielende."""
        if self.game_over:
            return
        self.game_over            = True
        self.game_over_danger     = 'wunde'
        self.game_over_card_name  = (SCHWARZE_WUNDE_NAME if schwarz
                                     else INSERT_CARD_DATA['meine_wunde']['name'])
        self.game_over_card_level = 1
        self.game_over_card_count = WUNDE_COUNT + 1
        # Der Schuldige ist die Wunde selbst, nicht die Karte, die sie geschlagen
        # hat – und sie liegt nirgends im Spiel. Für die Animation wird sie
        # eigens erzeugt (der Fixplatz ist dabei belanglos, alle Wunden sind
        # gleich); sie fliegt aus dem Wundendeck herein statt von der Ablage.
        self._start_death_anim(make_wunde_card(1, schwarz=schwarz),
                               from_discard=False)

    def _slot_fixplatz_frei(self, idx):
        """True, wenn Slot `idx` (0-basiert) von einer NEUEN Fixplatzkarte belegt
        werden darf – also leer ist oder eine gewöhnliche, verdrängbare Karte
        trägt. Eine Fixplatzkarte verdrängt nie eine andere: sonst könnte eine
        Verletzung den Unerbittlichen Rächer von seinem Weg kicken."""
        return 0 <= idx < len(self.slots) and not self._is_fixplatz(self.slots[idx])

    @staticmethod
    def _is_fixplatz(sp):
        """True, wenn dieses Sprite eine an ihren Slot genagelte Karte trägt
        (Wunden, der Unerbittliche Rächer und verankerte Schützer). Solche
        Karten werden von hereinkommenden Karten übersprungen, vom Mischen
        nicht eingesammelt und von keiner anderen Fixplatzkarte verdrängt."""
        return sp is not None and getattr(sp.card, 'fixplatz_slot', None) is not None

    # ── Schützer-Verankerung ──────────────────────────────────────────────────
    # Ein Wächter / Rächer in Ketten wird nie auf die Ablage geschoben. Würde
    # der Push ihn hinten herausdrängen, nagelt er sich stattdessen an seinem
    # aktuellen Platz fest und ist ab da eine ganz gewöhnliche Fixplatzkarte.
    # Weil er passiv ist, bleibt er dort liegen, bis seine Leben aufgebraucht
    # sind – er kann also nicht mehr verlorengehen, kostet dafür aber dauerhaft
    # einen Slot. Liegen mehrere auf den letzten Plätzen, verankern sie sich
    # nacheinander (jeder verankerte macht den nächsten zum Verlierer des
    # Pushes), bis im Extremfall das ganze Brett festliegt.

    @staticmethod
    def _ist_schützer(sp):
        """True, wenn dieses Sprite einen Wächter / Rächer in Ketten trägt –
        also einen Schützer, der sich beim Push VERANKERT statt zu fallen.

        Die Mond-Gefahr ab Lv.4 ist bewusst ausgenommen, obwohl sie `schützt`
        trägt: sie ist Schützer UND Gefahr in einer Karte, und ein verankerter
        Blutmond verteidigte sich vor sich selbst. Er bliebe für immer auf
        seiner Stufe liegen, könnte nie zum „Aufprall der Götter" hochlaufen
        und wäre damit ein Schild ganz ohne Frist. Er wandert deshalb wie jede
        andere Gefahr über das Förderband: verbrauchst du seine Leben nicht
        rechtzeitig, stuft er sich hoch."""
        return (sp is not None and getattr(sp.card, 'schützt', False)
                and not getattr(sp.card, 'mond_schützer', False))

    def _push_kandidat(self, slots, fix, mit_nachziehen):
        """Index des Slots, dessen Karte der nächste Push hinten heraus auf die
        Ablage schöbe – oder None, wenn niemand herausfällt (das Band hat noch
        eine Lücke, in der die Kette hängen bleibt).

        `fix` ist die Menge der Slots, die als Fixplatz gelten (real belegt ODER
        in einer Simulation als verankert angenommen). `mit_nachziehen` bildet
        die beiden Förderband-Varianten ab: _cascade_draw schiebt eine neue
        Karte von links herein, _shift_left_to_right lässt die linkeste Karte
        selbst wandern."""
        frei = [i for i in range(SLOT_COUNT) if i not in fix]
        if not frei:
            return None                     # alles genagelt – nichts rutscht
        if mit_nachziehen:
            region = frei
        else:
            first = next((i for i in frei if slots[i] is not None), None)
            if first is None:
                return None                 # keine wandernde Karte vorhanden
            # Rechts von ihr ist kein freier Slot mehr? Dann fällt sie selbst.
            region = [i for i in frei if i > first] or [first]
        if any(slots[i] is None for i in region):
            return None                     # Lücke: die Kette endet dort
        return region[-1]

    def _push_verlierer(self, slots, mit_nachziehen):
        """Wie _push_kandidat, aber mit eingerechneter Schützer-Verankerung:
        gibt den Slot der Karte zurück, die WIRKLICH auf der Ablage landet.
        Für Simulationen (s. _auto_commit_lethal) – verändert nichts."""
        fix = set(i for i in range(SLOT_COUNT) if self._is_fixplatz(slots[i]))
        while True:
            idx = self._push_kandidat(slots, fix, mit_nachziehen)
            if idx is None or not self._ist_schützer(slots[idx]):
                return idx
            fix.add(idx)                    # dieser Schützer bliebe liegen

    def _verankere_schützer_vor_push(self, mit_nachziehen):
        """Vorlauf VOR jedem Push: nagelt jeden Schützer fest, den das
        Förderband sonst auf die Ablage schöbe.

        Muss vorher laufen und darf nicht in _push_off nachgeholt werden: dort
        ist der alte Platz der Karte längst von ihrem linken Nachbarn
        überschrieben (s. _cascade_draw), „ihr aktueller Platz" existiert dann
        nicht mehr. Danach läuft der Push unverändert – er überspringt die neue
        Fixplatzkarte und schiebt die nächste heraus."""
        fix = set(i for i in range(SLOT_COUNT) if self._is_fixplatz(self.slots[i]))
        while True:
            idx = self._push_kandidat(self.slots, fix, mit_nachziehen)
            if idx is None or not self._ist_schützer(self.slots[idx]):
                return
            self._verankere_schützer(self.slots[idx].card, idx)
            fix.add(idx)

    def _verankere_schützer(self, card, idx):
        """Nagelt den Schützer an Slot `idx` (0-basiert) fest – inkl. Chip."""
        set_schützer_fixplatz(card, idx + 1)

    def _entanker_schützer(self, card):
        """Löst die Verankerung wieder. Nötig, sobald ein Schützer seinen Slot
        doch verlässt (verdrängt durch eine Wunde, vom Spieler in den Speicher
        gelegt, oder nach einem Abfangflug ohne freien Rückweg): er setzt sich
        beim nächsten Mal an einer anderen Stelle hin, und eine Karte mit
        veraltetem Fixplatz würde sich im Umlauf an einen fremden Slot nageln."""
        if getattr(card, 'schützt', False) and getattr(card, 'fixplatz_slot', None) is not None:
            set_schützer_fixplatz(card, None)

    def _place_wunde(self, slot, schwarz=False):
        """Legt die Wunde für `slot` (1-basiert) auf ihren Fixplatz. Eine dort
        liegende gewöhnliche Karte wird per _push_off verdrängt – genauso, wie es
        die Fixplatz-Speicherkarten schon handhaben. Liegt dort eine andere
        Fixplatzkarte oder eine tödliche Gefahr, passiert gar nichts (der
        Aufrufer filtert das vorher aus, s. _slot_wunde_erlaubt; die Prüfung
        steht hier trotzdem noch einmal, damit kein künftiger Aufrufer den
        Spieler versehentlich umbringt).
        Die Wunde fliegt dabei vom Wunden-Deck links außerhalb des Bildes herein.

        Trifft es ausgerechnet den Schließer, wird auch der ganz normal
        herausgeschoben – und löst bei Ankunft auf der Ablage seinen Reshuffle
        aus. Das ist Absicht: die Wunde reißt die Runde mit ab.

        Gibt True zurück, wenn die Wunde wirklich liegt – der Aufrufer gibt den
        Platz sonst ins Wundendeck zurück."""
        idx = slot - 1
        if not self._slot_wunde_erlaubt(idx):
            return False
        existing = self.slots[idx]
        if existing is not None:
            self.slots[idx] = None
            self._push_off(existing)
        card = make_wunde_card(slot, schwarz=schwarz)
        sp   = CardSprite(card, WUNDEN_DECK_X, WUNDEN_DECK_Y, face_down=False)
        sp.move_to(SLOT_X[idx], SLOT_Y[idx], duration=ANIM_FROM_DRAW)
        self.slots[idx] = sp
        return True

    # ── Unerbittlicher Rächer der Götter ──────────────────────────────────────

    def _unerbittlicher(self):
        """(Index, Sprite) des Unerbittlichen Rächers, oder (None, None)."""
        for i, sp in enumerate(self.slots):
            if sp is not None and getattr(sp.card, 'unerbittlich', False):
                return i, sp
        return None, None

    def _unerbittlicher_schritt(self, n=1):
        """Rückt den Unerbittlichen Rächer n Slots Richtung Ablage vor.

        Ausgelöst zu jedem Rundenstart (ein Schritt, s. _finalize_shuffle) und
        von seinen Schergen (ein Schritt je ausgegebener Reliquie und je
        benutztem Rächer der Götter, s. _finalize_commit).

        Fixplatzkarten auf dem Weg – also Wunden – werden ÜBERSPRUNGEN, nicht
        verdrängt: nichts hält ihn auf, eine Verletzung macht ihn nur schneller.
        Eine gewöhnliche Karte auf dem Zielslot tauscht mit ihm den Platz.
        Findet sich rechts von ihm überhaupt kein Slot mehr, ist er am Ende
        angekommen → „Alles ist verloren".

        AUSNAHME Schützer: einen verankerten Wächter / Rächer in Ketten kann er
        weder verdrängen (Fixplatz) noch übergehen – er fällt ihn an, s.
        _raecher_ausfall. Das kostet ihn den Schritt."""
        rest = max(0, n)
        while rest > 0:
            if self._raecher_lunge is not None:
                # Ausfall läuft noch: die restlichen Schritte holt er nach,
                # sobald der Schützer zersprungen ist (s. _tick_raecher_lunge).
                self._raecher_lunge['rest'] += rest
                return
            rest -= 1
            i, sp = self._unerbittlicher()
            if sp is None or getattr(sp.card, 'alles_ist_verloren', False):
                return
            ziel = None
            for j in range(i + 1, SLOT_COUNT):
                if self._is_fixplatz(self.slots[j]):
                    if self._ist_schützer(self.slots[j]):
                        self._raecher_ausfall(sp, i, j, rest)
                        return
                    continue          # Wunde: überspringen
                ziel = j
                break
            if ziel is None:
                self._alles_ist_verloren(sp.card)
                return
            weichende = self.slots[ziel]
            self.slots[ziel] = sp
            sp.move_to(SLOT_X[ziel], SLOT_Y[ziel], duration=ANIM_SHIFT)
            self.slots[i] = weichende
            if weichende is not None:
                weichende.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT)
            sp.card.fixplatz_slot  = ziel + 1
            sp.card.display_tags   = unerbittlich_display_tags(ziel + 1)

    def _raecher_ausfall(self, sp, heim, opfer, rest=0):
        """Der Unerbittliche will auf einen Slot, den ein verankerter Schützer
        hält. Verdrängen kann er ihn nicht (Fixplatz verdrängt nie Fixplatz),
        also fällt er ihn an: er fliegt kurz hinüber, kehrt zurück, und danach
        zerspringt der Schützer. Der Schritt ist damit verbraucht – jeder
        Schützer hält ihn genau eine Runde auf und stirbt dafür.

        Wichtig: er bleibt dabei LOGISCH in seinem Slot, nur das Sprite fliegt.
        Ihn wie die Morgengrauen-Finte aus self.slots zu nehmen wäre fatal –
        _finalize_shuffle zieht unmittelbar nach seinem Schritt nach
        (_cascade_draw), eine neue Karte fiele in seinen leeren Slot, und der
        Rächer hätte bei der Rückkehr keinen Platz mehr."""
        # Etwas links vom Opfer stehenbleiben: die Slots werden in Indexreihen-
        # folge gezeichnet, direkt übereinander verschwände er hinter der Karte.
        sp.move_to(SLOT_X[opfer] - 18, SLOT_Y[opfer] - 10, duration=ANIM_SHIFT)
        self._raecher_lunge = {'sp': sp, 'heim': heim, 'opfer': opfer,
                               'phase': 'hin', 'rest': rest}

    def _tick_raecher_lunge(self):
        """Zweiphasiger Ausfall des Unerbittlichen: hin, zurück, dann zerspringt
        der Schützer. Läuft über die Slot-Sprites (die werden getickt und an
        sp.x/sp.y gezeichnet), damit beide Slots die ganze Zeit belegt bleiben."""
        lu = self._raecher_lunge
        if lu is None:
            return
        sp = lu['sp']
        if not sp.has_arrived():
            return
        if lu['phase'] == 'hin':
            lu['phase'] = 'zurueck'
            sp.move_to(SLOT_X[lu['heim']], SLOT_Y[lu['heim']], duration=ANIM_SHIFT)
            return
        self._raecher_lunge = None
        opfer = self.slots[lu['opfer']]
        # Der Schützer kann zwischenzeitlich weg sein (Abfangflug einer tödlichen
        # Gefahr) – dann war der Ausfall umsonst, aber nichts geht kaputt.
        if self._ist_schützer(opfer):
            self.slots[lu['opfer']] = None
            opfer.start_destroy()
            self.flying_cards.append(opfer)
            if getattr(opfer.card, 'insert_key', None) == 'raecher_in_ketten':
                self._on_geketteter_raecher_removed()
        if lu['rest'] > 0:
            self._unerbittlicher_schritt(lu['rest'])

    def _alles_ist_verloren(self, card):
        """Endzustand: der Unerbittliche verliert seinen Fixplatz und damit den
        Schutz des Förderbands – die nächste hereinkommende Karte schiebt ihn in
        die Ablage. Gleichzeitig sperrt er ab jetzt das Mischen per Enter
        (s. kulturspiel.py), sodass dem Spieler kein Ausweg mehr bleibt."""
        if getattr(card, 'alles_ist_verloren', False):
            return
        card.fixplatz_slot      = None
        card.alles_ist_verloren = True
        card.flags.add('alles_ist_verloren')
        card.display_tags       = unerbittlich_display_tags(None)

    def _remove_kaskaden_begleiter(self, res, n=1):
        """Nimmt n Begleitkarten zurück (Gegenstück zum Herabstufen)."""
        for _ in range(max(0, n)):
            if res == 'schwäche':
                self._remove_one_card_from_play('schwaecheanfall')
            elif res == 'verletzung':
                self._recall_eine_wunde()

    def _wunden_im_spiel(self):
        """Alle ZURÜCKHOLBAREN Wunden-Sprites auf den Slots.

        Schwarze Wunden stehen bewusst NICHT darin: sie heilen nie, weder durch
        Auskurieren noch durch das Abwenden der Verletzung. Ihr Platz im
        Wundendeck bleibt verbraucht – genau das macht sie zur Uhr."""
        return [(i, sp) for i, sp in enumerate(self.slots)
                if sp is not None and getattr(sp.card, 'ist_wunde', False)
                and not getattr(sp.card, 'schwarze_wunde', False)]

    def _recall_eine_wunde(self):
        wunden = self._wunden_im_spiel()
        if not wunden:
            return
        i, sp = wunden[-1]
        self.slots[i] = None
        self.wunden_pool.append(getattr(sp.card, 'fixplatz_slot', i + 1))
        self.wunden_pool.sort()
        sp.move_to(WUNDEN_DECK_X, WUNDEN_DECK_Y, duration=ANIM_TO_DISC)
        self.flying_cards.append(sp)

    def _clear_kaskaden_begleiter(self, res):
        """Räumt ALLE Begleitkarten einer Gefahr weg – nach dem Abwenden.
        Schwächeanfälle zerspringen (aus dem Spiel), Wunden kehren geschlossen
        in ihr Deck zurück und stehen später wieder zur Verfügung."""
        if res == 'schwäche':
            self._remove_card_from_play('schwaecheanfall')
        elif res == 'verletzung':
            while self._wunden_im_spiel():
                self._recall_eine_wunde()

    def _apply_ungenutzt_folgekarten(self, card):
        """Folgekarten-Effekte, die erst beim Herausschieben feuern.

        Gibt True zurück, wenn die Karte dabei ihre Identität gewechselt hat
        (wird_zu) – der Aufrufer darf sie dann nicht zerstören, sondern muss sie
        als ihre neue Identität weiterlaufen lassen."""
        verwandelt = False
        for entry in (getattr(card, 'ungenutzt_folgekarten', None) or []):
            if isinstance(entry, tuple) and len(entry) == 2 and entry[0] == 'wird_zu':
                self._transform_card_inplace(card, entry[1])
                card._just_transformed = False
                verwandelt = True
            else:
                self._dispatch_folgekarte_entry(entry, source_card=card)
        return verwandelt

    def _apply_danger_mod_list(self, entries):
        """Wendet eine Liste von Gefahr-Mod-Einträgen an (intern genutzt von
        _apply_danger_mods und dem ungenutzt_danger_mods-Pfad)."""
        for entry in entries:
            if len(entry) == 3 and entry[1] == 'set':
                dres, _, target_level = entry
                tgt = self._resolve_danger_target(dres)
                # Schwäche und Verletzung dürfen NICHT gesetzt werden. Ihre
                # Begleitkarten (Anfälle/Wunden) hängen an den einzelnen
                # Stufenschritten; ein Sprung auf einen Festwert würde sie
                # stillschweigend übergehen und Pool und Level auseinanderlaufen
                # lassen. Aktuell erzeugt kein Kartendatum so einen Eintrag –
                # diese Sperre hält es so.
                if tgt in KASKADEN_BEGLEIT_GEFAHREN:
                    continue
                if tgt is not None:
                    self._set_danger(tgt, target_level, announce=True)
            elif len(entry) == 3 and entry[1] == 'upgrade_n':
                dres, _, n = entry
                tgt = self._resolve_danger_target(dres)
                if tgt in KASKADEN_BEGLEIT_GEFAHREN:
                    # Über _begleiter_delta, NICHT direkt über
                    # _spawn_kaskaden_begleiter: sonst liefe der Schützer-Abfang
                    # ins Leere. Genau das war der Fall – der Wächter wehrte
                    # zwar jedes Delta ab (Zweig unten), aber kein einziges
                    # GefahrHoch(). Und ausgerechnet die Schwäche kommt fast nur
                    # über GefahrHoch herein („Schwäche 5" der Blutmond-Karte),
                    # während die Wunden mehrheitlich über Deltas laufen – der
                    # Wächter sah deshalb so aus, als schütze er nur vor Wunden.
                    self._begleiter_delta(tgt, n)
                elif tgt is not None:
                    for _ in range(n):
                        self._upgrade_danger(tgt, announce=True)
            else:
                dres, delta = entry[0], entry[1]
                tgt = self._resolve_danger_target(dres)
                if tgt is None or delta == 0:
                    continue
                # Schwäche/Verletzung haben KEINE Gefahrenkaskade mehr. Ein
                # Delta erzeugt bzw. entfernt direkt Hinderniskarten; es gibt
                # kein danger_level, keine Gefahrkarte und damit auch keine
                # Tödlichkeit. Bewusst ohne Obergrenze – das darf eskalieren.
                if tgt in KASKADEN_BEGLEIT_GEFAHREN:
                    self._begleiter_delta(tgt, delta)
                    continue
                if delta > 0:
                    for _ in range(delta):
                        self._upgrade_danger(tgt, announce=True)
                else:
                    for _ in range(-delta):
                        self._downgrade_danger(tgt, announce=True)

    def _apply_danger_mods(self, card):
        """Wendet danger_mods der Karte an. Wird beim Aktivieren nicht-passiver
        Karten und beim push-off-Zerstören passiver Karten aufgerufen."""
        raw_danger_mods = getattr(card, 'danger_mods', [])
        if self.is_flipped(card):
            raw_danger_mods = self._invert_danger_mods(raw_danger_mods)
        self._apply_danger_mod_list(raw_danger_mods)

    @staticmethod
    def _invert_danger_mods(mods):
        """Kehrt die Vorzeichen von (res, delta)-Gefahrmods um – für den
        Flip-Kauf. Ohne das behielte eine umgedrehte Senke ihren Vorteil,
        während ihre Kosten wegfallen (z.B. „Streue Salz auf die Schwelle"
        → 30 Vorrat geschenkt UND Gefahrsenkung obendrauf).

        Nur reine Deltas sind invertierbar. Verb-Formen (GefahrSetze,
        GefahrHoch) haben keine sinnvolle Umkehrung und bleiben unverändert."""
        out = []
        for entry in mods or []:
            if (isinstance(entry, tuple) and len(entry) == 2
                    and isinstance(entry[1], int)):
                out.append((entry[0], -entry[1]))
            else:
                out.append(entry)
        return out

    # ── Gefahr-Upgrade (einheitlich) ──────────────────────────────────────────

    @staticmethod
    def _is_typed_danger(card, res):
        """Echte (von make_danger_card erzeugte) KASKADEN-Gefahrkarte für die
        Ressource `res`. Einzige Grundlage für danger_count und ALLE Kaskaden-
        Operationen (Upgrade/Downgrade/Set/Cluster/Remove/Replace).

        Ausgeschlossen sind Rächer (`is_raecher`) UND die skriptgesteuerten
        Sondergefahren (Raserei, Aufstands-/Militär-/Beschlagnahmungs-/
        Dämmerungs-Gefahren …). Diese tragen teils per Default
        `danger_for='verdacht'` (siehe make_insert_card), gehören aber keiner
        Level-Kaskade an. Erkennungsmerkmal einer echten Kaskadengefahr:
        `kaskaden_gefahr` wird AUSSCHLIESSLICH in make_danger_card gesetzt
        (Card-Konstruktor: False). Ohne diese Bedingung würde z.B. eine einzelne
        Raserei den Verdacht-Zähler fälschlich auf 2 treiben („zwei Lv.1-Verdacht-
        gefahren") und ein Verdacht-Upgrade die Raserei via _replace_danger_inplace
        in eine gewöhnliche Verdachtgefahr verwandeln."""
        return (card.card_type == CT_DANGER
                and getattr(card, 'kaskaden_gefahr', False)
                and getattr(card, 'danger_for', None) == res
                and not getattr(card, 'is_raecher', False))

    def danger_count(self, res):
        """Anzahl der (Nicht-Rächer-)Gefahrkarten dieses Typs im Spiel –
        über alle Stapel, Slots und fliegenden Karten hinweg."""
        n  = sum(1 for c in self.draw_pile    if self._is_typed_danger(c, res))
        n += sum(1 for c in self.discard_pile if self._is_typed_danger(c, res))
        n += sum(1 for sp in self.slots
                 if sp is not None and self._is_typed_danger(sp.card, res))
        # Ein fliegendes Sprite, das bereits angekommen / kollabiert / in
        # Auflösung ist, ist NICHT mehr die maßgebliche Instanz: seine Karte
        # wurde im selben Frame schon in einen Stapel gelegt (oder verschwindet
        # gerade). Mitzählen würde dieselbe Karte doppelt erfassen.
        n += sum(1 for sp in self.flying_cards
                 if self._is_typed_danger(sp.card, res)
                 and not sp.collapsed and not sp.destroying
                 and not sp.has_arrived())
        return n

    def _remove_danger_type(self, res):
        """Entfernt ALLE (Nicht-Rächer-)Gefahrkarten dieses Typs (egal Level)
        aus Zieh-/Ablagestapel, löst sie in Slots auf und markiert noch
        fliegende Exemplare als kollabiert (sie verschwinden bei Ankunft)."""
        self.draw_pile = [c for c in self.draw_pile
                          if not self._is_typed_danger(c, res)]
        self.discard_pile = [c for c in self.discard_pile
                             if not self._is_typed_danger(c, res)]
        for i, sp in enumerate(self.slots):
            if sp is not None and self._is_typed_danger(sp.card, res):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
        for sp in self.flying_cards:
            if self._is_typed_danger(sp.card, res):
                sp.collapsed = True

    def _resolve_danger_target(self, dres):
        """Löst 'max'/'max_res' zur stärksten aktiven Gefahr auf.
        'max_res' berücksichtigt nur die 7 Ressourcengefahren.
        Gibt None zurück, wenn kein passender aktiver Gefahr existiert."""
        if dres == 'max':
            active = {r: lv for r, lv in self.danger_levels.items() if lv > 0}
            if not active:
                return None
            return max(active, key=active.get)
        if dres == 'max_res':
            active = {r: lv for r, lv in self.danger_levels.items()
                      if lv > 0 and r in RESSOURCENGEFAHREN}
            if not active:
                return None
            return max(active, key=active.get)
        return dres

    def _replace_danger_inplace(self, res, new_level):
        """Ersetzt ALLE bestehenden (Nicht-Rächer-)Gefahrkarten des Typs `res`
        *in place* durch make_danger_card(res, new_level) – über Zieh-/Ablage-
        stapel, Slots und Speicherslots. Die Karten bleiben an ihrem Platz; ein
        Slot wird hierbei NIE geräumt. Voraussetzung: new_level > 0."""
        def is_t(c):
            return self._is_typed_danger(c, res)
        self.draw_pile    = [make_danger_card(res, new_level) if is_t(c) else c
                             for c in self.draw_pile]
        self.discard_pile = [make_danger_card(res, new_level) if is_t(c) else c
                             for c in self.discard_pile]
        for sp in self.slots:
            if sp is not None and is_t(sp.card):
                sp.card = make_danger_card(res, new_level)
        for sp in self.storage_slots:
            if sp is not None and is_t(sp.card):
                sp.card = make_danger_card(res, new_level)
        # Fliegende Live-Instanzen (zählen in danger_count) mitziehen, damit
        # Karte und danger_levels nicht auseinanderlaufen.
        for sp in self.flying_cards:
            if (is_t(sp.card) and not sp.collapsed and not sp.destroying
                    and not sp.has_arrived()):
                sp.card = make_danger_card(res, new_level)

    def _beschlagnahmung_target(self):
        """Berechnet live den Beschlagnahmungs-Ziel-Ressourcentyp und die Anzahl
        permanent (∞) produzierter EINHEITEN davon – amount-gewichtet, d.h.
        eine gestapelte ∞×N-Karte zählt N. Verdacht ist ausgenommen. Gibt
        (res, units) oder (None, 0) zurück. `units` bestimmt sowohl die
        Bestechungskosten (2× units, zahlbar in Geld/Kontakt) als auch, welcher
        ∞-Typ bei Nichtzahlung konfisziert wird (der mit den meisten Einheiten)."""
        def _is_inf(c):
            return c.card_type == CT_RESOURCE and getattr(c, 'infinite', False)

        tally = {}
        for c in self.draw_pile + self.discard_pile:
            if _is_inf(c) and c.resource != 'verdacht':
                tally[c.resource] = tally.get(c.resource, 0) + getattr(c, 'amount', 1)
        for sp in self.slots:
            if sp is not None and _is_inf(sp.card) and sp.card.resource != 'verdacht':
                tally[sp.card.resource] = tally.get(sp.card.resource, 0) + getattr(sp.card, 'amount', 1)

        if not tally:
            return None, 0
        max_n = max(tally.values())
        res = next(r for r in RES_ORDER if tally.get(r, 0) == max_n)
        return res, max_n

    def _confiscate_all_infinite(self, res):
        """Beschlagnahmung (nicht bezahlt): entfernt ALLE ∞-Karten des
        angegebenen Ressourcentyps aus Ziehstapel, Ablagestapel und Slots."""
        if res is None:
            return

        def _is_target(c):
            return (c.card_type == CT_RESOURCE
                    and getattr(c, 'infinite', False)
                    and c.resource == res)

        removed = 0
        # Slots mit Animation entfernen
        for i, sp in enumerate(self.slots):
            if sp is not None and _is_target(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                removed += 1

        def _strip(pile):
            result = []
            nonlocal removed
            for c in pile:
                if _is_target(c):
                    removed += 1
                    continue
                result.append(c)
            return result

        self.discard_pile = _strip(self.discard_pile)
        self.draw_pile    = _strip(self.draw_pile)

        res_name = RES_NAMES.get(res, res)
        if removed:
            pass
        else:
            pass

    @staticmethod
    def _is_infinite_res_card(c, res):
        return (c.card_type == CT_RESOURCE
                and getattr(c, 'infinite', False)
                and c.resource == res)

    def _count_infinite(self, res):
        """Zahl der wiederkehrenden (∞) Ressourcenkarten des Typs `res`, die für
        ein ∞-Edukt verfügbar sind. Durchsucht GENAU dieselben Orte wie
        _consume_infinite (Slots, Ablage-, Ziehstapel) – beide müssen synchron
        bleiben, sonst prüft can_pay gegen einen anderen Topf als bezahlt wird."""
        n = sum(1 for sp in self.slots
                if sp is not None and self._is_infinite_res_card(sp.card, res))
        n += sum(1 for c in self.discard_pile if self._is_infinite_res_card(c, res))
        n += sum(1 for c in self.draw_pile    if self._is_infinite_res_card(c, res))
        return n

    def _infinite_reserved(self, res):
        """∞-Karten des Typs `res`, die bereits von der laufenden Auswahl gebunden
        sind. Verhindert, dass zwei Karten im selben Zug dieselbe ∞-Karte
        verplanen (can_pay prüft je Karte einzeln)."""
        total = 0
        for entry in self.selection:
            card = entry.get('card')
            if card is None or card.card_type == CT_RESOURCE:
                continue
            for r, cnt, recov in self.effective_inputs(card):
                if recov == 'inf' and r == res:
                    total += cnt
        return total

    def _consume_infinite(self, res, n):
        """∞-Edukt: entfernt bis zu `n` wiederkehrende (∞) Ressourcenkarten des
        Typs `res` aus Slots (mit Animation), Ablage- und Ziehstapel. Sucht nur
        ∞-Ressourcenkarten. Gibt die Zahl tatsächlich entfernter Karten zurück.
        Die Deckung ist vorab durch can_pay/_count_infinite garantiert."""
        if n <= 0:
            return 0

        def _is_target(c):
            return self._is_infinite_res_card(c, res)

        removed = 0
        # Slots zuerst (mit Zerstör-Animation)
        for i, sp in enumerate(self.slots):
            if removed >= n:
                break
            if sp is not None and _is_target(sp.card):
                sp.start_destroy()
                self.flying_cards.append(sp)
                self.slots[i] = None
                removed += 1

        def _strip_limited(pile):
            nonlocal removed
            result = []
            for c in pile:
                if removed < n and _is_target(c):
                    removed += 1
                    continue
                result.append(c)
            return result

        self.discard_pile = _strip_limited(self.discard_pile)
        self.draw_pile    = _strip_limited(self.draw_pile)

        res_name = RES_NAMES.get(res, res)
        if removed:
            pass
        else:
            pass
        return removed

    def _upgrade_danger(self, res, announce=False, deferred=False):
        """Neues Gefahr-Upgrade.

        Unterhalb des Maximallevels (MAX_DANGER_LEVEL): ALLE bestehenden
        Gefahren dieses Typs (egal welches Level) werden durch GENAU EINE
        Gefahr des nächsthöheren Levels ersetzt (Collapse). Bei Level 0→1
        wird einfach eine Karte auf die Ablage gelegt.

        Auf dem Maximallevel: pro existierender Karte kommt eine NEUE Karte
        oben auf den Ablagestapel (Verdopplung) – das Level bleibt MAX.

        Rächer (`is_raecher`) laufen über ihre eigene Mechanik, nie hier.

        Wächter: wenn Schwäche oder Verletzung hochgestuft werden soll und
        der Wächter sichtbar und mit Uses > 0 ist, wird das Upgrade blockiert.

        Schwarzer Spiegel: wenn sichtbar und diese Ressource noch nicht benutzt,
        wird das Upgrade zu einem Downgrade (einmalig pro Ressource)."""
        if res not in self.danger_levels:
            return
        # Wächter-Interception für Schwäche/Verletzung. Regulär laufen die
        # beiden seit dem Kaskaden-Ausbau über _begleiter_delta; dieser Zweig
        # bleibt für etwaige direkte Aufrufe erhalten.
        if self._waechter_blockt(res):
            return  # Upgrade NICHT durchführen
        # Spiegel-Interception (delta > 0 → invertieren zu downgrade)
        if self._spiegel_intercept(res, +1):
            self._downgrade_danger(res, announce=announce)
            self._spiegel_intercepting = False
            return
        maxlv     = danger_max_level(res)
        old       = self.danger_levels.get(res, 0)
        old_count = self.danger_count(res)

        if old >= maxlv:
            # Statische Asyl-Gefahr am Max (10): Einzelkarte, kein Cluster → cappt.
            if res in STATISCHE_GEFAHREN:
                return
            # Cluster-Verdopplung: pro vorhandener Lv.5-Karte eine NEUE oben auf
            # die Ablage (2^n → 2^(n+1)). Slots bleiben unberührt – beim Upgrade
            # wird NIE eine Gefahr aus ihrem Slot genommen.
            new   = maxlv
            n_new = max(1, old_count)
            for _ in range(n_new):
                self.discard_pile.insert(0,
                                         make_danger_card(res, maxlv))
            new_count = old_count + n_new
        else:
            # Unterhalb Max: die (genau eine) bestehende Karte inplace anheben –
            # nie aus dem Slot nehmen. Bei Level 0 existiert noch keine, dann
            # kommt eine neue auf die Ablage.
            new = old + 1
            if old_count > 0:
                self._replace_danger_inplace(res, new)
            else:
                self.discard_pile.insert(0, make_danger_card(res, new))
            new_count = max(1, old_count)
        # Danger-Level sofort setzen, außer bei deferred – dann erst wenn Popup erscheint.
        if not deferred:
            self.danger_levels[res] = new

        if announce:
            ann = {
                'res':       res,
                'dir':       'up',
                'card':      make_danger_card(res, new),
                'old_card':  make_danger_card(res, old if old > 0 else 1),
                'old_level': old, 'new_level': new,
                'old_count': old_count, 'new_count': new_count,
            }
            if deferred:
                ann['_pending_level'] = (res, new)
                self._pending_danger_announcement = ann
            else:
                self._push_danger_announcement(ann)

    def _downgrade_danger(self, res, announce=False):
        """Senkt eine Gefahr um genau EINEN Schritt (Spiegel zu _upgrade_danger).

        Nicht-statisch am Max (5) mit Cluster (>1 Karte): Anzahl HALBIEREN –
        floor(count/2) der neuesten Karten werden via search/remove entfernt
        (von vorne nach hinten), die übrigen bleiben auf Level 5. So geht
        2^k → 2^(k-1), ohne die Stufe zu ändern.

        Sonst (Level 1–4, statische Gefahren oder Lv.5-Einzelkarte): die genau
        eine Karte wird inplace um ein Level gesenkt; bei Level 0 wird sie aus
        dem Spiel genommen. Anders als beim Upgrade darf hier ein Slot geräumt
        werden.

        Spiegel-Interception: downgrade → invertiert zu upgrade (einmalig pro Ressource)."""
        if res not in self.danger_levels:
            return
        old = self.danger_levels.get(res, 0)
        if old <= 0:
            return
        # Spiegel-Interception (delta < 0 → invertieren zu upgrade)
        if self._spiegel_intercept(res, -1):
            self._upgrade_danger(res, announce=announce)
            self._spiegel_intercepting = False
            return
        count = self.danger_count(res)

        # Cluster-Halbierung: nur nicht-statisch, am Max, mehr als eine Karte.
        if res not in STATISCHE_GEFAHREN and old >= MAX_DANGER_LEVEL and count > 1:
            remove_n  = count // 2
            self._destroy_newest_dangers(res, remove_n)
            new_count = count - remove_n
            if announce:
                self._push_danger_announcement({
                    'res':       res,
                    'dir':       'down',
                    'card':      make_danger_card(res, old),
                    'old_card':  make_danger_card(res, old),
                    'old_level': old, 'new_level': old,
                    'old_count': count, 'new_count': new_count,
                })
            return

        # Regulärer −1-Schritt: einzige Karte inplace senken bzw. (Level 0) bannen.
        new = old - 1
        if new > 0:
            self._replace_danger_inplace(res, new)
        else:
            self._remove_danger_type(res)
        self.danger_levels[res] = new
        if announce:
            self._push_danger_announcement({
                'res':       res,
                'dir':       'down',
                'card':      make_danger_card(res, new if new > 0 else old),
                'old_card':  make_danger_card(res, old),
                'old_level': old, 'new_level': new,
                'old_count': count, 'new_count': 1 if new > 0 else 0,
            })

    def _set_danger(self, res, target_level, announce=False):
        """Setzt eine Gefahr DIREKT auf `target_level` (NICHT über Deltas).

        Ist die aktuelle Stufe gleich target_level, wird der Set komplett
        abgefangen – keine Karten-Änderung, kein Overlay (auch bei einem
        Lv.5-Cluster: 4×Lv.5 + Set auf 5 ⇒ nichts passiert).

        Sonst wird auf GENAU EINE Karte normalisiert: count-1 der neuesten Karten
        werden via search/remove entfernt, die verbleibende Karte wird inplace
        auf target_level gesetzt (target_level 0 entfernt sie ganz)."""
        if res not in self.danger_levels:
            return
        old = self.danger_levels.get(res, 0)
        if old == target_level:
            return  # gleiche Stufe → abgefangen
        old_count = self.danger_count(res)
        # Auf genau eine Karte normalisieren (neueste zuerst entfernen).
        if old_count > 1:
            self._destroy_newest_dangers(res, old_count - 1)
        # Verbleibende (bzw. bei old==0 keine) Karte auf target_level setzen.
        if target_level > 0:
            if old_count > 0:
                self._replace_danger_inplace(res, target_level)
            else:
                self.discard_pile.insert(0, make_danger_card(res, target_level))
        else:
            self._remove_danger_type(res)
        self.danger_levels[res] = target_level
        arrow = "⇪" if target_level > old else "⇩"
        if announce:
            self._push_danger_announcement({
                'res':       res,
                'dir':       'up' if target_level > old else 'down',
                'card':      make_danger_card(res, target_level if target_level > 0 else old),
                'old_card':  make_danger_card(res, old if old > 0 else 1),
                'old_level': old, 'new_level': target_level,
                'old_count': old_count, 'new_count': 1 if target_level > 0 else 0,
            })

    # ── Ankündigungs-Queue ────────────────────────────────────────────────────

    def _push_danger_announcement(self, ann):
        """Reiht eine Gefahren-Ankündigung ein.
        Wenn aktuell keine aktiv ist, wird sie sofort gesetzt; sonst in die Queue."""
        if self.danger_announcement is None:
            self.danger_announcement = ann
        else:
            self._danger_announcement_queue.append(ann)

    def dismiss_danger_announcement(self):
        """Schließt die aktuelle Ankündigung und zeigt die nächste aus der Queue."""
        if self._danger_announcement_queue:
            self.danger_announcement = self._danger_announcement_queue.pop(0)
        else:
            self.danger_announcement = None

    # ── Kaskade ───────────────────────────────────────────────────────────────

    def _cascade_draw(self, delay=0.0):
        if not self.draw_pile:
            return
        new_card = self.draw_pile.pop(0)
        # Nur noch die ERLEUCHTUNGEN selbst lösen sich hier auf. Die beiden
        # Seher sind schon beim Herausschieben der Dämmerung restlos aus dem
        # Spiel genommen worden (_entferne_seher) – sie können gar nicht mehr
        # nachgezogen werden. Erleuchtungen dagegen liegen zu diesem Zeitpunkt
        # womöglich schon im Stapel und müssen weiterhin abgefangen werden.
        if (self.vertreibt_erleuchtung_active
                and getattr(new_card, 'extra', None) in ('erleuchtung',
                                                         'erleuchtung_discard')):
            vert_sprite = CardSprite(new_card, DRAW_X, DRAW_Y, face_down=False)
            vert_sprite.start_destroy()
            self.flying_cards.append(vert_sprite)
            self._cascade_draw(delay=delay + ANIM_FROM_DRAW * 0.5)
            return
        if getattr(new_card, 'fixplatz_speicher_1', False):
            self._place_on_storage_1(new_card)
            return
        if getattr(new_card, 'fixplatz_speicher_2', False):
            self._place_on_storage_2(new_card)
            return
        # Schützer, die dieser Push sonst auf die Ablage schöbe, nageln sich
        # jetzt an ihrem Platz fest – VOR der Schiebekette (s. Methode).
        self._verankere_schützer_vor_push(mit_nachziehen=True)
        new_sprite     = CardSprite(new_card, DRAW_X, DRAW_Y, face_down=True)
        incoming       = new_sprite
        wissen         = self.resources['wissen']
        erleuchtung    = self.erleuchtung_active()
        always_visible = getattr(new_card, 'immer_sichtbar', False)
        for i in range(SLOT_COUNT):
            current = self.slots[i]
            # Fixplatzkarten (Wunden, Unerbittlicher Rächer) sind an ihren Slot
            # genagelt: eine hereinkommende Karte tauscht NICHT mit ihnen,
            # sondern überspringt den Platz und versucht es beim nächsten.
            if self._is_fixplatz(current):
                if getattr(incoming.card, 'vergiftet_wunden', False) and current is not None:
                    self._vergifte_wunde(current.card)
                continue
            if current is None:
                self.slots[i] = incoming
                incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_FROM_DRAW, delay=delay)
                eff_thr = 0 if erleuchtung else self._effective_slot_threshold(i)
                if incoming is new_sprite and (always_visible or wissen >= eff_thr):
                    incoming.start_flip(delay=delay + ANIM_FROM_DRAW * 0.6)
                return
            self.slots[i] = incoming
            incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT, delay=delay)
            eff_thr = 0 if erleuchtung else self._effective_slot_threshold(i)
            if incoming is new_sprite and (always_visible or wissen >= eff_thr):
                incoming.start_flip(delay=delay + ANIM_SHIFT * 0.6)
            incoming = current
        self._push_off(incoming, delay)

    def _push_off(self, sp, delay=0.0):
        # Ein Schützer verlässt seinen Slot hier nur noch, wenn ihn etwas
        # anderes als das Förderband verdrängt hat (eine Wunde, eine
        # Fixplatz-Speicherkarte). Dann verliert er seine Verankerung – beim
        # nächsten Umlauf setzt er sich woanders hin.
        self._entanker_schützer(sp.card)
        used = getattr(sp.card, 'used_this_round', False)
        # Ungenutzt-Züge (Schwächeanfall): die Karte kostet dich Zeit, WEIL du
        # sie liegen gelassen hast. Billiger als das Entfernen, aber es kommt
        # bei jedem Umlauf wieder. Siehe card.zuege_ungenutzt.
        if not used and getattr(sp.card, 'zuege_ungenutzt', 0):
            self.start_auto_push(sp.card.zuege_ungenutzt)
        # Tutorial-Demo-Schutz: ungenutzte Gefahrkarten dürfen nicht auf die
        # Ablage geschoben werden (würde sonst ungewollt ein Upgrade auslösen).
        # Die Karte bleibt am rechten Rand verankert, damit der Spieler sie
        # weiter beobachten oder abwehren kann.
        if (getattr(self, 'tutorial_no_danger', False)
                and sp.card.card_type == CT_DANGER
                and not used):
            for slot_i in range(SLOT_COUNT - 1, -1, -1):
                if self.slots[slot_i] is None:
                    self.slots[slot_i] = sp
                    sp.move_to(SLOT_X[slot_i], SLOT_Y[slot_i],
                               duration=ANIM_SHIFT, delay=delay)
                    return

        # Hier stand früher der Macht-unverwundbar-Check: eine sichtbare
        # Mond-Gefahr ab Lv.4 ließ jede fremde tödliche Gefahr folgenlos zur
        # Ablage durch. Das Flag gibt es nicht mehr – der Blutmond schützt
        # jetzt über den ganz gewöhnlichen Schützer-Abfang, der erst greift,
        # wenn die Gefahr die Ablage erreicht (s. _arrive_pushed_danger), und
        # der Leben kostet statt nichts.

        # Ritualkarten zirkulieren wie umlauf-Karten (→ Ablage), damit die
        # Ritual-Abbruch-Logik (Rächer + Gruppe vernichten) bei UNGENUTZTEM
        # Schieben auch nach dem ersten Reshuffle greift. (Das ritual-Flag
        # ersetzt damit das frühere explizite bleibt_im_umlauf auf Ritualen.)
        eff_umlauf = sp.card.bleibt_im_umlauf or getattr(sp.card, 'ritual', False)
        # DISP_EINMALIG und DISP_VERGAENGLICH: IMMER zur Ablage, nie auf den Unbenutzt-Stapel
        # (der zerstört nie). einmalig feuert egal über welchen Stapel; vergänglich wird
        # ungenutzt auf der Ablage zerstört – daher muss auch vergänglich immer dorthin.
        _consumed = getattr(sp.card, 'disposition', DISP_KEEP) in (DISP_EINMALIG, DISP_VERGAENGLICH)
        # CT_OPTION, CT_GOD und CT_CHOICE unterliegen derselben Unbenutzt-Routing-
        # Logik. (Wahlkarten sollen ungenutzt ebenso auf den Unbenutzt-Stapel gehen
        # und über Kontakte zurückholbar sein – nicht direkt auf die Ablage.)
        _routable = sp.card.card_type in (CT_OPTION, CT_GOD, CT_CHOICE)
        # Während des Startschutzes ODER wenn diese Runde genutzt ODER einmalig:
        # → Ablage. Der Startschutz steht ALLEIN in push_off_to_discard_rounds
        # (Standard 0 = kein Schutz, nur der Agent bringt welchen mit). Ein
        # zweites Flag daneben („first_reshuffle_done") gab es hier schon –
        # es wurde nur im Countdown gesetzt und blieb bei 0 Schutzrunden für
        # immer falsch, sodass gar nichts mehr ins Archiv ging.
        if (_routable
                and not eff_umlauf
                and (self.push_off_to_discard_rounds > 0 or used or _consumed)):
            sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC, delay=delay)
            sp.discard_on_arrive  = True
            sp.archiv_on_arrive = False
        elif _routable and not eff_umlauf:
            if getattr(sp.card, 'scalable', False) and sp.card.original_uses >= 2:
                # Ungenutzte scalable-Karte (n≥2) → Ablage, damit n um 1 sinkt
                # (_arrive_normal_landing → _scalable_on_discard). n==1 → Unbenutzt.
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC, delay=delay)
                sp.discard_on_arrive   = True
                sp.archiv_on_arrive = False
            else:
                sp.move_to(ARCHIV_X, ARCHIV_Y, duration=ANIM_TO_DISC, delay=delay)
                sp.archiv_on_arrive = True
                sp.discard_on_arrive   = False
        else:
            sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC, delay=delay)
            sp.discard_on_arrive = True
            if sp.card.card_type == CT_DANGER:
                sp.danger_pushed = True
            if getattr(sp.card, 'schließer', False):
                sp.schließer_trigger_reshuffle = True
        # Früh-Shatter: Karte weiß schon während des Flugs, dass sie zerstört wird.
        self._maybe_early_shatter(sp)
        self.flying_cards.append(sp)

    # ── Mischen ───────────────────────────────────────────────────────────────

    def enter_mischen_gesperrt(self):
        """True, wenn Enter gerade nicht mischen darf.

        Zwei Gründe: eine offene tödliche Gefahr liegt im Slot (der Spieler soll
        sie erst abwenden) – oder der Unerbittliche Rächer ist am Ende seines
        Weges angekommen und trägt „Alles ist verloren". Letzteres ist seine
        eigentliche Waffe: ohne Mischen kann der Spieler das Förderband nicht
        mehr zurücksetzen, und es schiebt ihn unweigerlich in die Ablage."""
        for sp in self.slots:
            if sp is None or sp.face_down:
                continue
            card = sp.card
            if getattr(card, 'alles_ist_verloren', False):
                return True
            if card.card_type == CT_DANGER and getattr(card, 'tödlich', False):
                return True
        return False

    def reshuffle_manual(self):
        """Manuelles Reshuffle (Enter): Schließerkarte zur Ablage schicken.
        Der Schließer triggert bei Ankunft den restlichen Reshuffle-Prozess.
        Während der Morgengrauen-Phase: visueller Flug Ablage → zurück
        (kein Mischen). Inputs sind währenddessen blockiert."""
        if self.shuffle_state != 'idle':
            return
        if self.is_animating():
            return
        if self.morgengrauen_phase():
            self._play_zeit_feint_anim()
            return
        self._launch_schließer_to_discard()

    def _play_zeit_feint_anim(self):
        """Visuelle Finte: Morgengrauen-Schließer fliegt Richtung Ablage und
        kehrt zurück. Funktioniert für beide Standorte des Schließers:
        sichtbar im Slot ODER noch im Nachziehstapel."""
        # 1) Schließer in einem Slot? Flug Slot → Ablage → zurück in den Slot.
        for i, sp in enumerate(self.slots):
            if (sp is not None and not sp.face_down
                    and getattr(sp.card, 'schließer', False)
                    and getattr(sp.card, 'alles_zu_seiner_zeit', False)):
                self.slots[i] = None
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive    = False
                sp.feint_return_to_slot = i
                self.flying_cards.append(sp)
                return
        # 2) Schließer noch im Nachziehstapel? Temporär entnehmen, von DRAW
        #    Richtung Ablage fliegen und anschließend zurück in den Stapel.
        for i, card in enumerate(self.draw_pile):
            if (getattr(card, 'schließer', False)
                    and getattr(card, 'alles_zu_seiner_zeit', False)):
                self.draw_pile.pop(i)
                sp = CardSprite(card, DRAW_X, DRAW_Y, face_down=False)
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive    = False
                sp.feint_return_to_draw = True
                self.flying_cards.append(sp)
                return

    def _launch_schließer_to_discard(self):
        """Sucht die Schließerkarte (Slot oder Nachziehstapel) und schickt sie
        zur Ablage. Falls sie bereits auf der Ablage liegt, wird der Reshuffle
        direkt gestartet."""
        # Schließer in einem Slot?
        for i, sp in enumerate(self.slots):
            if sp is not None and getattr(sp.card, 'schließer', False):
                self.slots[i] = None
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive          = True
                sp.schließer_trigger_reshuffle = True
                self.flying_cards.append(sp)
                return
        # Schließer im Nachziehstapel?
        for i, card in enumerate(self.draw_pile):
            if getattr(card, 'schließer', False):
                self.draw_pile.pop(i)
                face_down = not getattr(card, 'immer_sichtbar', False)
                sp = CardSprite(card, DRAW_X, DRAW_Y, face_down=face_down)
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive          = True
                sp.schließer_trigger_reshuffle = True
                if face_down:
                    sp.start_flip()
                self.flying_cards.append(sp)
                return
        # Schließer bereits auf Ablage oder nicht im Spiel → direkt starten
        self._begin_schließer_reshuffle()

    def _fire_schließer_discard(self, card):
        """Schließerkarte hat die Ablage erreicht: erst alle Folgekarten-
        Effekte ausführen (entfernt/wird_zu/Inserts), DANN Karte (ggf. nach
        Verwandlung) auf den Ablagestapel legen, DANN Reshuffle starten.
        So sind alle Effekte abgeschlossen, bevor Mischen beginnt."""
        for entry in getattr(card, 'folgekarten', []):
            self._dispatch_folgekarte_entry(entry, source_card=card)
        # Nach evtl. wird_zu trägt `card` jetzt die neue Identität. Die
        # Slot-Bleibt-Markierung gilt nur für aktiv gespielte Karten – hier
        # (Schließer-Zyklus) fliegt die Karte regulär zur Ablage.
        card._just_transformed = False
        self.discard_pile.append(card)
        self._begin_schließer_reshuffle()

    # Anteil des Wissens, den der Schließer am Ende jedes Umlaufs frisst.
    # Abgerundet, damit 1 Wissen nie zerfällt (floor(0.5) = 0) – die unterste
    # Slot-Schwelle bleibt also erreichbar und stabil.
    WISSENS_VERSCHLEISS = 0.5

    def _apply_wissens_verschleiss(self):
        """Ressourcen veralten: der Schließer frisst die Hälfte deines Wissens.

        Das ist die einzige laufende Wissenssenke und damit der Grund, warum
        Wissen eine Stufe und keine Währung ist: bei Einkommen I pro Umlauf
        pendelt es zwischen Tal ≈ I und Spitze ≈ 2I. Welche Schwelle du dir
        dauerhaft leisten willst, ist damit deine Entscheidung."""
        alt = self.resources.get('wissen', 0)
        verlust = int(alt * self.WISSENS_VERSCHLEISS)   # abgerundet
        if verlust <= 0:
            return
        self.resources['wissen'] = alt - verlust
        # Slots, deren Schwelle jetzt unterschritten ist, klappen wieder zu –
        # trigger_slot_flips arbeitet bidirektional.
        self.trigger_slot_flips()

    def _begin_schließer_reshuffle(self):
        """Pusht nicht-tödliche Gefahren aus sichtbaren Slots (löst Upgrade aus),
        dann startet das normale Reshuffle. Entspricht dem alten reshuffle_manual-Body."""
        # Verschleiß VOR dem Mischen: ein Umlauf ist zu Ende.
        self._apply_wissens_verschleiss()
        nontödlich = [
            i for i, sp in enumerate(self.slots)
            if sp is not None
            and sp.card.card_type == CT_DANGER
            and not sp.face_down
            and not getattr(sp.card, 'tödlich', False)
            # Fixplatzkarten verlassen ihren Slot nie von selbst. Ohne diese
            # Ausnahme flöge der Unerbittliche Rächer – als sichtbare, nicht
            # tödliche Gefahr – bei JEDEM Mischen heraus und löste sofort seine
            # Rächerflut aus.
            and not self._is_fixplatz(sp)
        ]
        if nontödlich:
            delay = 0.0
            for i in nontödlich:
                sp = self.slots[i]
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC, delay=delay)
                sp.discard_on_arrive = True
                sp.danger_pushed     = True
                self.flying_cards.append(sp)
                self.slots[i] = None
                delay += ANIM_TO_DISC * 0.5
            self._pending_manual_reshuffle = True
        else:
            self.reshuffle_with_consumption()

    def reshuffle_with_consumption(self):
        if self.shuffle_state != 'idle':
            return
        if self.pending_card_target is not None:
            return
        if self.ferne_wahl is not None:
            return                       # Auswahl läuft – tick ruft gleich wieder an
        # Vor dem Mischen die Ferne Zukunft anbieten. _open_ferne_wahl setzt
        # _ferne_picks auf [], daher fragt der zweite Anlauf (aus
        # _ferne_finish) nicht noch einmal.
        if self._ferne_picks is None and self._ferne_wahl_faellig():
            self._open_ferne_wahl()
            return
        ferne_picks       = self._ferne_picks
        self._ferne_picks = None

        self.reshuffle_count += 1

        # Erster Schritt: Gefahr-Upgrade für die größte Ressource. Unterhalb
        # des Maximallevels werden alle bestehenden Exemplare dieses Typs durch
        # EINE Karte des nächsthöheren Levels ersetzt; auf Max verdoppelt sich
        # stattdessen die Anzahl. Die neuen Karten landen auf der Ablage und
        # werden gleich mit eingemischt (Reshuffle ist der LETZTE Schritt).
        if not getattr(self, 'tutorial_no_danger', False):
            max_res = self.next_danger_target()
            self._upgrade_danger(max_res, announce=True, deferred=True)

        if self.push_off_to_discard_rounds > 0:
            self.push_off_to_discard_rounds -= 1
            if self.push_off_to_discard_rounds == 0 and self.schutz_info_sprite is not None:
                self.schutz_info_sprite.start_destroy()

        # (Kultisten-Flucht beim Reshuffle während Packen entfernt – siehe
        # neue Abreise-Karten-Mechanik unten in do_pack_step.)

        self._shuffle_bucket = []

        # Speicherslots: Gefahren rausschieben, Normalkarten bleiben
        for si in range(2):
            sp = self.storage_slots[si]
            if sp is not None and sp.card.card_type == CT_DANGER:
                self._push_storage_to_discard(si, _clear_last_action=True)

        for i, sp in enumerate(self.slots):
            # Fixplatzkarten werden NICHT eingesammelt: sie sind an ihren Slot
            # genagelt und überstehen das Mischen dort. Nur so bleibt die Wunde
            # das, was ihr Tooltip verspricht („blockiert dauerhaft ihren Slot"),
            # und nur so kann der Unerbittliche Rächer überhaupt Runde um Runde
            # weiterrücken, statt im Nachziehstapel zu verschwinden.
            if sp and not self._is_fixplatz(sp):
                sp.move_to(DRAW_X, DRAW_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive = False
                sp.to_shuffle_bucket = True
                self.flying_cards.append(sp)
                self.slots[i] = None

        militaer_present = self._militaer_uebernimmt_present()

        def _is_verdacht_danger(card):
            # Nur echte Verdacht-Kaskadengefahren bleiben unter Militärantwort auf
            # der Ablage; skriptgesteuerte Gefahren (Raserei, Militärantwort selbst)
            # zirkulieren normal weiter (siehe _is_typed_danger).
            return self._is_typed_danger(card, 'verdacht')

        if militaer_present:
            kept_on_disc  = [c for c in self.discard_pile if _is_verdacht_danger(c)]
            shuffle_cards = [c for c in self.discard_pile if not _is_verdacht_danger(c)]
        else:
            kept_on_disc  = []
            shuffle_cards = self.discard_pile

        n_discard      = len(shuffle_cards)
        disc_start     = 0.15
        disc_window    = 0.5
        per_disc_delay = (disc_window / n_discard) if n_discard > 0 else 0.0
        for j, card in enumerate(shuffle_cards):
            sp = CardSprite(card, DISC_X, DISC_Y, face_down=False)
            sp.move_to(DRAW_X, DRAW_Y, duration=ANIM_FROM_DRAW,
                       delay=disc_start + j * per_disc_delay)
            sp.discard_on_arrive = False
            sp.to_shuffle_bucket = True
            self.flying_cards.append(sp)
        self.discard_pile = kept_on_disc
        if n_discard > 0:
            pass
        if kept_on_disc:
            pass

        # Zufluss aus der Fernen Zukunft: normalerweise die am Rundenende selbst
        # gewählten Karten (ferne_picks). Nur wo das Interface nicht aufging –
        # Tutorial, leerer Stapel – werden wie früher blind vier Karten
        # nachgeschoben.
        if ferne_picks is None:
            n = min(4, len(self.weitere_optionen_pile))
            ferne_picks = [self.weitere_optionen_pile.pop(0) for _ in range(n)]
        n_weitere     = len(ferne_picks)
        weitere_start = (disc_start + disc_window + 0.05) if n_discard > 0 else 0.10
        for j, card in enumerate(ferne_picks):
            sp = CardSprite(card, WEITERE_X, WEITERE_Y, face_down=True)
            sp.move_to(DRAW_X, DRAW_Y, duration=ANIM_FROM_DRAW,
                       delay=weitere_start + j * 0.10)
            sp.discard_on_arrive = False
            sp.to_shuffle_bucket = True
            self.flying_cards.append(sp)
        if n_weitere > 0:
            pass

        self.shuffle_state = 'gather'
        self.shuffle_t     = 0.0
        self.turn_no      += 1

    @staticmethod
    def _bundle_infinite_cards(cards):
        """Fasst ∞-Ressourcenkarten gleicher Ressource UND gleicher Flags zu
        einer gestapelten Karte zusammen (amount = Summe). Karten mit
        unterschiedlichen Flags werden NICHT zusammengefasst, damit z.B.
        liegt_oben-∞-Karten separat von normalen ∞-Karten desselben Typs
        bleiben. Reguläre (nicht-∞) Ressourcenkarten und alles andere sind
        unberührt. Wird in `_finalize_shuffle` vor random.shuffle aufgerufen."""
        from collections import defaultdict
        groups = defaultdict(int)
        rest   = []
        for c in cards:
            if c.card_type == CT_RESOURCE and getattr(c, 'infinite', False):
                flag_key = frozenset(f for f in SIMPLE_FLAG_ATTRS if getattr(c, f, False))
                groups[(c.resource, flag_key)] += getattr(c, 'amount', 1)
            else:
                rest.append(c)
        for (res, flag_key), total in groups.items():
            card = make_resource_card(res, infinite=True, amount=total)
            for f in flag_key:
                setattr(card, f, True)
            rest.append(card)
        return rest

    def _finalize_shuffle(self):
        # Reshuffle ist der LETZTE Schritt: das in reshuffle_with_consumption
        # gespawnte Gefahr-Exemplar liegt bereits im _shuffle_bucket (kam über
        # den Ablagestapel) und wird hier ganz normal mit eingemischt. Keine
        # Kollaps-/Inplace-Logik mehr – Gefahren akkumulieren.
        combined             = self.draw_pile + self._shuffle_bucket
        self._shuffle_bucket = []

        # ∞-Ressourcenkarten je Ressource zu einer gestapelten Karte bündeln –
        # erst jetzt, wo alles verdeckt im Nachziehstapel liegt (unsichtbar).
        combined = self._bundle_infinite_cards(combined)

        if self._pending_danger_announcement is not None:
            ann = self._pending_danger_announcement
            if '_pending_level' in ann:
                res_key, new_lv = ann.pop('_pending_level')
                self.danger_levels[res_key] = new_lv
            self._push_danger_announcement(ann)
            self._pending_danger_announcement = None

        random.shuffle(combined)
        self.draw_pile = combined
        self._sort_liegt_unten()
        # Rundenstart: der Unerbittliche rückt einen Schritt vor – VOR dem
        # Nachziehen, damit die neuen Karten sich schon an seiner neuen
        # Position vorbeischieben.
        self._unerbittlicher_schritt(1)
        self._cascade_draw()

    def _shift_left_to_right(self, delay=0.0):
        self._verankere_schützer_vor_push(mit_nachziehen=False)
        leftmost = None
        for i in range(SLOT_COUNT):
            sp = self.slots[i]
            # Eine Fixplatzkarte wird nie zur wandernden Karte – sie bleibt auf
            # ihrem Slot (die Wunde, bis der Spieler sie auskuriert; der
            # Unerbittliche Rächer, bis er von selbst weiterrückt).
            if sp is not None and not self._is_fixplatz(sp):
                leftmost = i
                break
        if leftmost is None:
            return
        incoming = self.slots[leftmost]
        self.slots[leftmost] = None
        for i in range(leftmost + 1, SLOT_COUNT):
            current = self.slots[i]
            if self._is_fixplatz(current):
                # Fixplatzkarte überspringen, nicht verschieben – Vergiftet
                # Wunden: die passierte Wunde wird schwarz.
                if getattr(incoming.card, 'vergiftet_wunden', False) and current is not None:
                    self._vergifte_wunde(current.card)
                continue
            if current is None:
                self.slots[i] = incoming
                incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT, delay=delay)
                eff_thr = 0 if self.erleuchtung_active() else self._effective_slot_threshold(i)
                if self.resources['wissen'] >= eff_thr and incoming.face_down:
                    incoming.start_flip(delay=delay + ANIM_SHIFT * 0.6)
                return
            self.slots[i] = incoming
            incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT, delay=delay)
            incoming = current
        self._push_off(incoming, delay)

    # ── Speicherslots ─────────────────────────────────────────────────────────

    @staticmethod
    def _card_storable(card, sp):
        """True wenn die Karte auf einen Speicherslot darf (nicht Gefahr, sichtbar).
        Ressourcen und speicherbar-Karten sind immer erlaubt (ungeachtet passiv/immer_sichtbar)."""
        if sp is None or sp.face_down:
            return False
        if card.card_type == CT_DANGER:
            return False
        if card.card_type == CT_RESOURCE:
            return True
        if getattr(card, 'speicherbar', False):
            return True
        return (not getattr(card, 'passiv', False)
                and not getattr(card, 'immer_sichtbar', False))

    def _push_storage_to_discard(self, idx, _clear_last_action=False):
        """Schiebt die Karte auf Speicherslot idx auf die Ablage (wie _push_off)."""
        sp = self.storage_slots[idx]
        if sp is None:
            return
        self.storage_slots[idx] = None
        if _clear_last_action:
            self._storage_last_action = None
        self._push_off(sp)

    def click_storage_slot(self, idx):
        """Einfachklick auf Speicherslot: Karte benutzen oder Auswahlmodus starten."""
        if self.is_animating():
            return
        if self.auto_commit_blocked():
            return
        sp  = self.storage_slots[idx]

        # Ziel-Modi dürfen auch Speicher-Karten anvisieren (sonst sind gespeicherte
        # Optionen unerreichbar): Bewährtes Vorgehen / Egbert- / Wiederverwertungs-
        # Rabatt, Erleuchtung+ (ablegen) und Lange-Hand (Schwur).
        if self.pending_card_target is not None:
            if sp is None:
                pass
            else:
                self._apply_pending_target(sp)
            return
        if self.pending_erleuchtung_discard is not None:
            if sp is None:
                pass
            else:
                self._erleuchtung_discard_target(
                    sp, lambda: self.storage_slots.__setitem__(idx, None))
            return
        if self.lange_hand_mode:
            if sp is not None:
                self._apply_lange_hand_click_if_valid(sp)
            return

        if sp is not None:
            # Karte im Slot: wie normale Slot-Karte benutzen
            card = sp.card
            if getattr(card, 'passiv', False) or getattr(card, 'immer_sichtbar', False):
                return
            preview = self.preview_after_selection()
            for i, entry in enumerate(self.selection):
                if entry['kind'] == 'storage' and entry['idx'] == idx:
                    if i == len(self.selection) - 1:
                        self.selection.pop()
                    else:
                        pass
                    return
            if card.card_type == CT_RESOURCE:
                return
            # Eine Zug-Karte belegt den ganzen Zug – sie duldet keine Mitwähler
            # (identisch zu click_slot).
            if getattr(card, 'ganzer_zug', False) and self.selection:
                return
            if not self.can_pay(self.effective_inputs(card), preview, card=card):
                return
            if getattr(card, 'benötigt_blutmond', False) and not self._blutmond_visible():
                return
            if getattr(card, 'benötigt_raecher_in_ketten', False) and not self._raecher_in_ketten_visible():
                return
            if card.name in ('Prophet', 'Großer Seher') and self._schließer_visible():
                return
            if getattr(card, 'nutzung_rundenende', False):
                if self._auto_commit_lethal():
                    return
            self.selection.append({'kind': 'storage', 'idx': idx, 'card': card})
            self._resolve_card_duals(card)
            # „X Züge" bestätigt den Zug von selbst – im Speicher genau wie im
            # normalen Slot. Dass das hier fehlte, war der Grund, warum eine
            # gespeicherte Zug-Karte nur noch per Leertaste zu spielen war.
            if getattr(card, 'ganzer_zug', False) or getattr(card, 'nutzung_rundenende', False):
                self._schedule_auto_commit('storage', idx)
        elif self.storage_active[idx]:
            # Leerer aktiver Slot: Auswahlmodus starten (Karte ablegen)
            self.pending_storage_select = idx
        else:
            # Leerer inaktiver Slot: gegen temporäres Geld aktivieren
            self.activate_storage(idx)

    def activate_storage(self, idx):
        """Schaltet einen inaktiven Speicherslot frei: zieht die Aktivierungskosten
        (STORE_COSTS) sofort vom Geld ab und setzt ihn auf Aktiv. Danach kann der
        Slot ohne weitere Voraussetzungen Karten aufnehmen."""
        if idx not in (0, 1) or self.storage_active[idx]:
            return
        cost = STORE_COSTS[idx]
        if self.resources.get('geld', 0) < cost:
            return
        self.resources['geld'] -= cost
        self.storage_active[idx] = True

    def deactivate_storage(self, idx):
        """Sperrt einen leeren aktiven Speicherslot wieder und erstattet die
        Aktivierungskosten als Geld zurück. Nur erlaubt, solange der Slot frei ist
        (eine liegende Karte muss zuerst weg)."""
        if idx not in (0, 1) or not self.storage_active[idx]:
            return
        if self.storage_slots[idx] is not None:
            return
        cost = STORE_COSTS[idx]
        self.storage_active[idx] = False
        self.resources['geld'] = self.resources.get('geld', 0) + cost

    def commit_storage_select(self, source_kind, source_idx):
        """Bewegt eine Karte von source (slot/storage) auf den pending Speicherslot."""
        target = self.pending_storage_select
        if target is None:
            return
        self.pending_storage_select = None
        # Die Karte verlässt ihren Platz – ein für sie vorgemerkter Auto-Commit
        # ist damit hinfällig (s. _schedule_auto_commit).
        p = self._auto_commit_pending
        if p is not None and p['kind'] == source_kind and p['idx'] == source_idx:
            self.cancel_auto_commit()

        if source_kind == 'slot':
            sp = self.slots[source_idx]
            if sp is None or not self._card_storable(sp.card, sp):
                return
            # Aus Auswahl entfernen falls selektiert (scalable: k zurücksetzen)
            if getattr(sp.card, 'scalable', False):
                sp.card.uses = sp.card.original_uses
            self.selection = [e for e in self.selection
                              if not (e['kind'] == 'slot' and e['idx'] == source_idx)]
            self.slots[source_idx] = None
        elif source_kind == 'storage':
            sp = self.storage_slots[source_idx]
            if sp is None or not self._card_storable(sp.card, sp):
                return
            self.selection = [e for e in self.selection
                              if not (e['kind'] == 'storage' and e['idx'] == source_idx)]
            self.storage_slots[source_idx] = None
        else:
            return

        sp.move_to(STORE_X[target], STORE_Y, duration=ANIM_TO_DISC)
        sp.discard_on_arrive  = False
        sp.storage_on_arrive  = target
        sp.restore_to_slot    = None
        self.flying_cards.append(sp)
        self._storage_last_action = {
            'target':    target,
            'from_kind': source_kind,
            'from_idx':  source_idx,
            'turn':      self.turn_no,
        }

    def double_click_slot_to_storage(self, idx):
        """Doppelklick auf Slot idx (1-12): sichtbare Karte auf freien Speicherslot."""
        if self.is_animating():
            return
        sp = self.slots[idx]
        if sp is None or not self._card_storable(sp.card, sp):
            return
        # Ersten freien, aktiven Speicherslot finden (0 vor 1)
        for si in range(2):
            if self.storage_slots[si] is None and self.storage_active[si]:
                # Der Doppelklick hat den vorgemerkten Auto-Commit eingeholt:
                # die Karte wandert in den Speicher, statt den Zug zu bestätigen.
                # Findet sich KEIN freier Slot, bleibt die Vormerkung stehen und
                # der Zug geht wie gehabt durch.
                self.cancel_auto_commit()
                if getattr(sp.card, 'scalable', False):
                    sp.card.uses = sp.card.original_uses
                # Ein verankerter Schützer, den der Spieler in den Speicher legt,
                # gibt seinen Fixplatz zurück – er beginnt danach wieder als
                # gewöhnliche Umlaufkarte.
                self._entanker_schützer(sp.card)
                self.selection = [e for e in self.selection
                                  if not (e['kind'] == 'slot' and e['idx'] == idx)]
                self.slots[idx] = None
                sp.move_to(STORE_X[si], STORE_Y, duration=ANIM_TO_DISC)
                sp.discard_on_arrive = False
                sp.storage_on_arrive = si
                sp.restore_to_slot   = None
                self.flying_cards.append(sp)
                self._storage_last_action = {
                    'target':    si,
                    'from_kind': 'slot',
                    'from_idx':  idx,
                    'turn':      self.turn_no,
                }
                return

    def double_click_storage(self, idx):
        """Doppelklick auf Speicherslot idx:
          - Wenn die LETZTE Aktion eine Bewegung auf diesen Slot war und der
            Quellslot noch frei ist → Rückgängig (jederzeit, auch ohne Schließer).
          - Andernfalls → Karte auf Ablage schieben (NUR während Schließer sichtbar).
        """
        sp = self.storage_slots[idx]
        if sp is None:
            return
        last = self._storage_last_action
        # Rückgängig: letzte Aktion war Bewegen AUF diesen Slot, noch im gleichen Zug,
        # und Quellslot noch frei. Nur innerhalb des gleichen Zuges möglich.
        if (last is not None and last['target'] == idx
                and last.get('turn') == self.turn_no):
            fk  = last['from_kind']
            fi  = last['from_idx']
            can_undo = False
            if fk == 'slot' and 0 <= fi < SLOT_COUNT and self.slots[fi] is None:
                can_undo = True
            elif fk == 'storage' and self.storage_slots[fi] is None:
                can_undo = True
            if can_undo:
                self._release_storage_selection(idx)
                self.storage_slots[idx] = None
                self._storage_last_action = None
                if fk == 'slot':
                    sp.move_to(SLOT_X[fi], SLOT_Y[fi], duration=ANIM_FROM_DRAW)
                    sp.restore_to_slot   = fi
                    sp.storage_on_arrive = None
                    sp.discard_on_arrive = False
                else:
                    sp.move_to(STORE_X[fi], STORE_Y, duration=ANIM_TO_DISC)
                    sp.storage_on_arrive = fi
                    sp.restore_to_slot   = None
                    sp.discard_on_arrive = False
                self.flying_cards.append(sp)
                return
        # Normales Schieben auf Ablage – braucht Schließer-Sichtbarkeit
        if not self._schließer_visible():
            return
        self._release_storage_selection(idx)
        self._push_storage_to_discard(idx, _clear_last_action=True)

    def _release_storage_selection(self, idx):
        """Nimmt die Karte auf Speicherslot idx aus der laufenden Auswahl und
        stoppt einen für sie vorgemerkten Auto-Commit.

        Nötig, seit eine „X Züge"-Karte im Speicher den Zug selbst bestätigt: der
        Doppelklick trägt sie fort, während sie schon in `selection` steht – ohne
        diesen Rückbau bestätigte der Zug gleich darauf eine Karte, die gar nicht
        mehr auf dem Slot liegt."""
        if self._auto_commit_pending is not None \
                and self._auto_commit_pending.get('kind') == 'storage' \
                and self._auto_commit_pending.get('idx') == idx:
            self.cancel_auto_commit()
        self.selection = [e for e in self.selection
                          if not (e['kind'] == 'storage' and e['idx'] == idx)]

    # ── Abreise ───────────────────────────────────────────────────────────────

    def can_start_abreise(self):
        """Packen kann starten, sobald mind. 1 Geld, 1 Vorrat und 1 Reliquie da ist."""
        return (self.resources.get('geld', 0) > 0
                and self.resources.get('vorrat', 0) > 0
                and self.resources.get('reliquie', 0) > 0)

    def click_abreise_button(self):
        if self.abreise_mode is None and self.can_start_abreise():
            self.abreise_confirm = 'start'

    def click_abreisen_button(self):
        if self.abreise_mode == 'ready':
            self.abreise_confirm = 'end'

    def confirm_abreise(self):
        if self.abreise_confirm == 'start':
            self.abreise_mode  = 'packing'
            self.abreise_step  = 0
            self.abreise_score = 0
            self.abreise_fail  = None
        elif self.abreise_confirm == 'end':
            self.game_won  = True
            self.win_score = self.abreise_score
        self.abreise_confirm = None

    def cancel_abreise_confirm(self):
        self.abreise_confirm = None

    def _pack_fly(self, res):
        """Flug-Animation einer eingepackten Ressource zur Abreise-Schaltfläche."""
        btn_cx = ABREISE_BTN_X + ABREISE_BTN_W // 2
        btn_cy = ABREISE_BTN_Y + ABREISE_BTN_H // 2
        res_i  = RES_ORDER.index(res)
        sx = RESOURCE_BAR_X + res_i * RESOURCE_BAR_SPACING + RESOURCE_BAR_SPACING // 2
        sy = RESOURCE_BAR_Y + 66
        self.flying_resources.append(
            {'sx': sx, 'sy': sy, 'tx': btn_cx, 'ty': btn_cy,
             'res': res, 't': 0.0, 'dur': 0.5})

    def do_pack_step(self):
        """Einen dynamischen Pack-Schritt durchführen (pro Space-Druck).

        Der Packer läuft im Kreis Geld → Vorrat → Reliquie → Geld … und
        packt pro Druck genau eine Ressource ein. Fehlt die aktuell fällige
        Ressource, hängt er fest: bei Geld/Vorrat wird er gelb ('failed')
        und nennt, was fehlt; bei der Reliquie wird er stattdessen grün
        ('ready'). Aus jedem Hänge-Modus springt er beim nächsten Druck
        zurück in den Zyklus, sobald die Ressource wieder da ist – der
        Spieler ist greedy und packt, bis keine Reliquien mehr da sind."""
        if self.abreise_mode not in ('packing', 'failed', 'ready'):
            return
        # Gepackt wird ausschließlich, solange noch mind. eine Reliquie da
        # ist. Sonst grün ('ready') und kein weiteres Packen – springt aber
        # zurück in den Zyklus, sobald wieder eine Reliquie auftaucht.
        if self.resources.get('reliquie', 0) <= 0:
            self.abreise_mode = 'ready'
            self.abreise_fail = None
            return
        if self.abreise_step == 0:          # Geld
            if self.resources.get('geld', 0) > 0:
                self.resources['geld'] -= 1
                self._pack_fly('geld')
                self.abreise_step = 1
                self.abreise_mode = 'packing'
                self.abreise_fail = None
            else:
                self.abreise_mode = 'failed'
                self.abreise_fail = 'geld'
        elif self.abreise_step == 1:        # Vorrat
            if self.resources.get('vorrat', 0) > 0:
                self.resources['vorrat'] -= 1
                self._pack_fly('vorrat')
                self.abreise_step = 2
                self.abreise_mode = 'packing'
                self.abreise_fail = None
            else:
                self.abreise_mode = 'failed'
                self.abreise_fail = 'vorrat'
        elif self.abreise_step == 2:        # Reliquie
            if self.resources.get('reliquie', 0) > 0:
                self.resources['reliquie'] -= 1
                self.abreise_score += 1
                self._pack_fly('reliquie')
                self.abreise_step = 0
                if self.resources['reliquie'] == 0:
                    # Letzte Reliquie eingepackt – grün, Counter zählt weiter
                    self.abreise_mode = 'ready'
                    self._maybe_spawn_abreise_card()
                else:
                    self.abreise_mode = 'packing'
                    self.abreise_fail = None
            else:
                # Hängt bei der Reliquie → grün statt gelb
                self.abreise_mode = 'ready'
                self.abreise_fail = None
                self._maybe_spawn_abreise_card()

    def _maybe_spawn_abreise_card(self):
        """Einmalig: Abreise-Karte auf Ablage legen + Flavor-Popup."""
        if self._abreise_card_spawned:
            return
        self._abreise_card_spawned = True
        card = make_insert_card('abreise')
        self.discard_pile.append(card)
        self.abreise_warning_popup = (
            "Deine Flucht steht kurz bevor."
        )
