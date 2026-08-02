"""GameState: Spiellogik, Auswahl, Zugausführung, Mischen, Reliquien-Effekte."""

import random

import config
from config import (
    WIDTH, HEIGHT,
    CT_OPTION, CT_RESOURCE, CT_GOD, CT_DANGER, CT_CHOICE,
    SLOT_COUNT, SLOT_X, SLOT_Y, SLOT_WISSEN_THRESHOLDS,
    DRAW_X, DRAW_Y, DISC_X, DISC_Y,
    WEITERE_X, WEITERE_Y, ARCHIV_X, ARCHIV_Y,
    ANIM_SHIFT, ANIM_TO_DISC, ANIM_FROM_DRAW,
    RES_NAMES, RES_ORDER,
    CARD_W, CARD_H,
    RESOURCE_BAR_X, RESOURCE_BAR_Y, RESOURCE_BAR_SPACING,
    ABREISE_BTN_X, ABREISE_BTN_Y, ABREISE_BTN_W, ABREISE_BTN_H,
    STORE_X, STORE_Y, STORE_COSTS,
)
from carddata import (
    BASE_OPTION_DATA, GOD_OPTION_RESOURCES, ALL_DANGER_RESOURCES,
    STATISCHE_GEFAHREN, KOMBI_GROUPS, RESSOURCENGEFAHREN,
    SPIEGEL_SCHLIFF_BASIS,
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
    make_option_card, make_divine_option_card,
    make_danger_card, make_raecher_card, make_raecher_eternal_card,
    make_resource_card, make_insert_card, make_special_card, make_schließer_card,
    make_gegenkarte,
    razzia_cost, MAX_DANGER_LEVEL, danger_max_level, kfm_round,
    DISP_KEEP, DISP_EINMALIG, DISP_ABNUTZUNG, DISP_VERGAENGLICH,
    SIMPLE_FLAG_ATTRS,
)
from sprite import CardSprite, InfoCardSprite

# Ausnahmezustand (Bürgerkrieg): diese Standard-Edukte werden recycelt, solange
# eine sichtbare Karte mit dem Flag im Spiel ist. Verdacht/Schwäche/Verletzung
# bleiben außen vor. Quelle für effective_inputs (Anzeige) UND Commit (Wirkung).
AUSNAHMEZUSTAND_RECYC_RES = {'geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie'}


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
        self.flying_resources            = []
        self.game_over                   = False
        self.game_over_danger            = None  # welche Ressource hat game_over ausgelöst
        self.game_over_card_name         = None  # Name der tödlichen Gefahrkarte
        self.game_over_card_level        = 1     # danger_level der tödlichen Karte
        self.game_over_card_count        = 1     # Cluster-Größe (für Lv.5: 1/2/4/8…)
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
        # ── Flip-Kauf („Lies die Litanei rückwärts") ──────────────────────────
        # _flip_cards enthält die id() der Karten, die in DIESEM Zug verdreht
        # gelesen werden. Die Kartendaten selbst bleiben unangetastet – getauscht
        # wird ausschließlich beim Auslesen (effective_inputs/-outputs) und beim
        # Anwenden der Gefahr-Deltas (_apply_danger_mods).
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

        # ── Lange-Hand-Modus ──────────────────────────────────────────────────
        self.lange_hand_mode = False   # Spieler wählt Karten für LANGFRISTIG TÖDLICH

        # ── Spiegel: Rekursions-Guard ──────────────────────────────────────────
        self._spiegel_intercepting = False  # verhindert Re-Eintreten in _spiegel_intercept

        # ── Knochenverwertung: laufender Kultisten-Rabatt ──────────────────────
        self._knochenverwertung_rabatt = 0  # Anzahl verbrauchter Kultisten bei sichtbarer Karte

        # ── Speicherslots ─────────────────────────────────────────────────────
        self.storage_slots          = [None, None]   # CardSprite oder None
        self.pending_storage_select = None           # None | 0 | 1 (welcher Slot wartet auf Karten-Wahl)
        self._storage_last_action   = None           # {'target':int, 'from_kind':str, 'from_idx':int}
        # Aktivierungs-Zustand je Slot: Inaktiv (False, Start) oder Aktiv (True).
        # Aktivieren kostet temporäres Geld (STORE_COSTS), Deaktivieren erstattet es
        # zurück. Nur aktive Slots können Karten aufnehmen. Fixplatz-Karten ignorieren
        # den Zustand (landen immer) und lassen storage_active unangetastet.
        self.storage_active         = [False, False]

        self.push_off_to_discard_rounds  = 1   # nach N Reshuffles gehen Optionen normal auf Unbenutzt
        self.first_reshuffle_done        = False
        self.runde1_info_sprite          = InfoCardSprite(ARCHIV_X, ARCHIV_Y)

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

    # Startanzahl Basis-Optionen (ohne Gottesoptionen und Gefahren)
    START_OPTION_COUNT = 28

    # Gesamtgröße der Starthand (Nachziehstapel) der Standardversion, ohne die
    # separat angehängten Gottesoptionen. Garantiert sind darin die prio-
    # passenden Choices (meist ~6); der Rest wird frei aus dem Gesamtpool
    # (übrige Choices + Einzeloptionen) gezogen.
    START_COUNT = 20

    # Sondermechanik-/Spezialkarten, die der Reserve (Weitere Optionen) mit
    # eigener Platzierung/Verdopplung vorbehalten bleiben und nie in den freien
    # Start-Zug geraten.
    _START_POOL_EXCLUDE = {'Blutmond', 'Ein Ritual vorbereiten', 'Bewährtes Vorgehen'}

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
        individual = [make_option_card(d) for d in effective_base_option_data()
                      if d[0] not in paired and d[0] not in self._START_POOL_EXCLUDE]
        special    = [make_option_card(d) for d in effective_base_option_data()
                      if d[0] in self._START_POOL_EXCLUDE]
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

        prio_ids = {id(c) for c in prio_choices}
        pool = [c for c in (all_choices + individual) if id(c) not in prio_ids]
        random.shuffle(pool)
        n_fill   = max(0, self.START_COUNT - len(prio_choices))
        start    = list(prio_choices) + pool[:n_fill]
        leftover = pool[n_fill:]

        weitere = leftover + special
        # Blutmond 3× zusätzlich in Weitere Optionen mischen (wie bisher; die
        # natürliche Kopie steckt bereits in `special`).
        for data in BASE_OPTION_DATA:
            if data[0] == 'Blutmond':
                for _ in range(3):
                    weitere.append(make_option_card(data))
                break
        random.shuffle(weitere)
        self.weitere_optionen_pile = weitere
        self.draw_pile = start + god_cards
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
        """Baut ein festes Tutorial-Deck: starke Optionen + eine Operation + Schließer.

        Keine Gottesoptionen, keine Gefahren, keine Wissensvoraussetzungen.
        Alle Hide-Flags werden gesetzt, sodass der Renderer nur Kern-UI zeigt.
        """
        from cards import Card
        from config import CT_OPTION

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

        # Render-Gates
        self.tutorial_hide_storage    = True
        self.tutorial_hide_weitere    = True
        self.tutorial_hide_archiv = True
        self.tutorial_hide_abreise    = True

        def _topt(name, inputs, outputs):
            return Card(CT_OPTION, name, inputs, outputs, uses=1)

        options = [
            _topt('Günstige Lieferung',  [('geld',    1, False)], [('vorrat',  2, False)]),
            _topt('Anwerbung',           [('geld',    1, False)], [('kultist', 2, False)]),
            _topt('Kultpredigt',         [('vorrat',  2, False)], [('kultist', 3, False)]),
            _topt('Ritualvorbereitungen',[('geld',    2, False)], [('kultist', 2, False), ('wissen', 2, False)]),
            _topt('Verborgene Gabe',     [('vorrat',  2, False)], [('reliquie',1, False)]),
            _topt('Kultopfer',           [('kultist', 2, False)], [('reliquie',1, False)]),
            _topt('Reichliches Kultopfer',[('kultist', 3, False)], [('reliquie',2, False)]),
            _topt('Fundus auffüllen',    [('geld',    1, False)], [('vorrat',  1, False), ('kultist', 1, False)]),
        ]

        # Tutorial-Operation (aus INSERT_CARD_DATA)
        op_card = make_insert_card('tut_operation_start')

        random.shuffle(options)
        # Op-Karte deterministisch an Position 5 (Index 4) – schön mittig im Stapel.
        self.draw_pile = options[:4] + [op_card] + options[4:] + [make_schließer_card()]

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
        self.runde1_info_sprite   = None
        self.shuffle_state        = 'idle'
        self.shuffle_t            = 0.0
        self._shuffle_bucket      = []
        self.pending_dual         = None
        self._dual_queue          = []
        self._folge_choices       = []
        self.pending_folge_choice = None
        self.weitere_viewing      = None
        self.archiv_viewing   = None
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
            _o('Ritualfond',      [('geld', 2, False)], [('reliquie', 1, False)]),
        ]
        import random as _random
        _random.shuffle(options)
        self.draw_pile = options + [make_schließer_card()]

    def _apply_character(self, char):
        """Wendet Startressourcen, Startgefahren und Startkarten eines Charakters an."""
        if char.get('id') == 'agent':
            self.push_off_to_discard_rounds = 2

        # Einfache Kampagne (Beltane): Startschutz flach um 1 Runde höher.
        import difficulty
        self.push_off_to_discard_rounds += difficulty.start_protection_bonus()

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
                if ziel == 'ablage':
                    self.discard_pile.append(card)
                else:
                    idx = random.randint(0, len(self.draw_pile))
                    self.draw_pile.insert(idx, card)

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

    def _erleuchtung_discard_target(self, target_sp, clear_target_slot):
        """Erleuchtung+: legt die Zielkarte (target_sp) UND die Erleuchtungskarte
        (im Hauptslot `pending_erleuchtung_discard`) auf die Ablage und zieht nach.
        `clear_target_slot()` leert den Slot der Zielkarte – Haupt- ODER
        Speicherslot, damit auch gespeicherte Karten abgelegt werden können."""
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
        könnte eine Folgekarten-Wahl mitten in der Sequenz das Spiel verklemmen."""
        return (self.pending_dual is not None
                or self.pending_folge_choice is not None
                or self.pending_card_target is not None
                or self.pending_storage_select is not None
                or self.pending_erleuchtung_discard is not None
                or self.weitere_viewing is not None
                or self.archiv_viewing is not None
                or self.abreise_confirm is not None)

    def auto_push_active(self):
        """True, solange die Sequenz läuft UND keine Spielereingabe erwartet wird
        → Eingaben in der Hauptschleife sperren."""
        return self.auto_push_remaining > 0 and not self._awaiting_player_input()

    def start_auto_push(self, n):
        """Startet N zusätzliche Zugbestätigungen im Abstand AUTO_PUSH_INTERVAL.

        KASKADENBREMSE: Läuft bereits eine Sequenz, wird NICHT verlängert. Ohne
        das könnte sich das Spiel aufhängen – ein Schwächeanfall feuert beim
        Rausschieben, seine Pushes schieben weitere Anfälle raus, die wieder
        feuern. So terminiert jede Sequenz garantiert; die übrigen Anfälle
        kommen im nächsten regulären Zug zum Zug."""
        if n <= 0:
            return
        if self.auto_push_remaining > 0:
            return
        self.auto_push_remaining = n
        self.auto_push_timer     = self.AUTO_PUSH_INTERVAL
        self.auto_push_flush     = True   # Hauptschleife leert die Event-Queue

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
        if self.commit_turn():
            self.auto_push_remaining -= 1
            self.do_pack_step()
        # commit_turn == False → blockiert (z.B. Schützer-Flug); nächster
        # Intervall-Tick versucht es erneut, remaining bleibt stehen.

    def tick(self, dt):
        self._tick_flip(dt)
        self._tick_auto_push(dt)
        if self.waechter_heartbeat_t > 0.0:
            self.waechter_heartbeat_t = max(0.0, self.waechter_heartbeat_t - dt)
        if self.kombi_flash_t > 0.0:
            self.kombi_flash_t = max(0.0, self.kombi_flash_t - dt)
            if self.kombi_flash_t == 0.0:
                self.kombi_flash_cards = set()
        self._refresh_dynamic_cards()
        for i, sp in enumerate(self.slots):
            if sp:
                sp.tick(dt)

        for sp in self.storage_slots:
            if sp:
                sp.tick(dt)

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
                        self._downgrade_danger(sp.schützer_downgrade_res, announce=True)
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
                        # Ursprungsplatz belegt → Schützer landet auf der Ablage.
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
        if self.runde1_info_sprite is not None:
            self.runde1_info_sprite.tick(dt)
            if self.runde1_info_sprite.destroy_done():
                self.runde1_info_sprite = None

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

    def _arrive_pushed_danger(self, sp, still_flying):
        """UNGENUTZT geschobene Gefahr (danger_pushed) erreicht die Ablage:
        tödlich → Tod/Schutz/Mond-Downgrade; sonst Sondereffekt je Gefahrtyp
        (Beschlagnahmung, Erblindung, Raserei, Mond, statische Asyl-Gefahr)
        oder regulärer Upgrade-Collapse."""
        if getattr(sp.card, 'tödlich', False):
            is_mond = getattr(sp.card, 'mond_danger', False)
            if is_mond:
                # Mond-Gefahr: Schwäche+Verletzung downgraden (auch Lv.5), dann Tod.
                lv = getattr(sp.card, 'danger_level', 1)
                for _ in range(lv):
                    self._downgrade_danger('schwäche', announce=True)
                for _ in range(lv):
                    self._downgrade_danger('verletzung', announce=True)
                self.game_over             = True
                self.game_over_danger      = sp.card.danger_for
                self.game_over_card_name   = sp.card.name
                self.game_over_card_level  = getattr(sp.card, 'danger_level', 1)
                self.discard_pile.append(sp.card)
                self.game_over_card_count  = self.danger_count(sp.card.danger_for)
            elif self._macht_unverwundbar_active():
                self.discard_pile.append(sp.card)
            else:
                # Schützer-Abfang: der dichteste Wächter fliegt zur Ablage und
                # verhindert die Niederlage. Bei tödlicher S/V-Gefahr wird zudem
                # die Kaskade einmal herabgestuft.
                is_sv = sp.card.danger_for in ('schwäche', 'verletzung')
                if self._try_launch_schützer(
                        sp.card, downgrade_res=(sp.card.danger_for if is_sv else None)):
                    return
                self.game_over             = True
                self.game_over_danger      = sp.card.danger_for
                self.game_over_card_name   = sp.card.name
                self.game_over_card_level  = getattr(sp.card, 'danger_level', 1)
                self.discard_pile.append(sp.card)
                self.game_over_card_count  = self.danger_count(sp.card.danger_for)
        elif getattr(sp.card, 'beschlagnahmung_dynamic', False):
            # Beschlagnahmung ungenutzt → ALLE ∞-Karten des Zieltyps entfernen.
            res_target, _ = self._beschlagnahmung_target()
            self.discard_pile.append(sp.card)
            self._confiscate_all_infinite(res_target)
        elif getattr(sp.card, 'erblindung', False):
            self.slot_wissen_thresholds = [20, 18, 16, 14, 12, 10, 8, 6, 4, 2, 0, 0]
            self.trigger_unlock_flips()
            if getattr(sp.card, 'vertreibt_erleuchtung', False):
                self.vertreibt_erleuchtung_active = True
            sp.start_destroy()
            still_flying.append(sp)
        elif getattr(sp.card, 'unsägliches_verlangen', False):
            # Raserei ungenutzt → Verletzung-Upgrade, dann Karte zerstören.
            self._upgrade_danger('verletzung', announce=True)
            sp.start_destroy()
            still_flying.append(sp)
        elif getattr(sp.card, 'mond_danger', False):
            # Mond ungenutzt: Schwäche+Verletzung downgraden, dann Mond upgraden.
            lv = getattr(sp.card, 'danger_level', 1)
            for _ in range(lv):
                self._downgrade_danger('schwäche', announce=True)
            for _ in range(lv):
                self._downgrade_danger('verletzung', announce=True)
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
                for _ in range(lvl):
                    self._upgrade_danger('verletzung', announce=True)
        elif sp.card.danger_for in ('schwäche', 'verletzung'):
            # Nicht-tödliche Schwäche/Verletzungs-Kaskadengefahr erreicht die
            # Ablage: der dichteste Wächter fängt sie ab (statt des regulären
            # Upgrades). Ohne Wächter läuft das normale Upgrade.
            if self._try_launch_schützer(sp.card, downgrade_res=sp.card.danger_for):
                return
            self.discard_pile.append(sp.card)
            self._upgrade_danger(sp.card.danger_for, announce=True)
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
            raecher = make_raecher_card(1)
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

    def is_animating(self):
        """Input-Gate: blockiert bei Bewegung/Zerstörung/Mischen, aber NICHT
        bei reinen Flip-Animationen (z.B. Erleuchtungs-Kaskade)."""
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

    def is_shuffling(self):
        return self.shuffle_state != 'idle'

    # ── Slot-Hilfsmethoden ────────────────────────────────────────────────────

    def slot_unlocked(self, idx, wissen=None):
        if wissen is None:
            wissen = self.resources['wissen']
        return wissen >= self.slot_wissen_thresholds[idx]

    def trigger_slot_flips(self):
        """Dreht Karten auf (Wissen genug) oder zu (Wissen verloren) — bidirektional.
        Bei aktiver Erleuchtung gelten alle Schwellenwerte als 0."""
        wissen      = self.resources['wissen']
        erleuchtung = self.erleuchtung_active()
        delay       = 0.0
        for i, sp in enumerate(self.slots):
            if sp and not sp.flipping and not getattr(sp.card, 'immer_sichtbar', False):
                threshold = 0 if erleuchtung else self.slot_wissen_thresholds[i]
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
                if res == 'nichts':
                    continue
                r[res] = r.get(res, 0) - amt
            # Raserei: dynamisches Verdacht-Produkt = 5×(gewählte Kultisten)
            if getattr(entry.get('card'), 'raserei_dynamic', False):
                k = sum(amt for res, amt in entry.get('dual_allocs', [])
                        if res == 'kultist')
                if k:
                    r['verdacht'] = r.get('verdacht', 0) + 5 * k
            # Spiegelschliff: dynamisches Verdacht-Produkt = BASIS − bezahltes Geld
            if getattr(entry.get('card'), 'spiegel_schliff_dynamic', False):
                geld = sum(amt for res, amt in entry.get('dual_allocs', [])
                           if res == 'geld')
                r['verdacht'] = r.get('verdacht', 0) + max(0, SPIEGEL_SCHLIFF_BASIS - geld)
        return r

    def can_pay(self, inputs, res_dict, card=None):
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
        for res, count, recov in inputs:
            if isinstance(res, tuple):
                r1, r2 = res
                # 'nichts' als eine Seite → immer bezahlbar (Spieler kann alles auf nichts setzen)
                if r1 == 'nichts' or r2 == 'nichts':
                    continue
                if res_dict.get(r1, 0) + res_dict.get(r2, 0) < count:
                    return False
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
        return True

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
        eff_threshold = 0 if self.erleuchtung_active() else self.slot_wissen_thresholds[idx]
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
        # Gustav-Sondercheck: nutzung_rundenende erzwingt sofortiges commit_turn –
        # wenn dieses Auto-Commit eine tödliche Gefahr schöbe, lassen wir den
        # Klick gar nicht zu (analog zur Affordable-Anzeige im Renderer).
        if getattr(card, 'benötigt_blutmond', False) and not self._blutmond_visible():
            return
        if getattr(card, 'benötigt_raecher_in_ketten', False) and not self._raecher_in_ketten_visible():
            return
        _pol = self.polizei_block_reason(card)
        if _pol == 'keine_gefahr':
            return
        if _pol == 'zu_viel_verdacht':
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
            self.commit_turn()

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
        opt  = resolve_choice_option(info['name'])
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

    def flip_option(self, idx):
        """Switch-Pfeil: tauscht eine einfache Option INPLACE gegen ihre Gegenkarte.
        Die Gegenkarte erscheint im selben Slot, die alte Karte zerschellt darüber
        (kein Ablage-Umweg). Kein Flip, wenn andere Karten vorausgewählt sind.

        Kosten: Standardversion 5 Vorrat; TESTVERSION 3 Wissen (scalable-Gegenkarte,
        Level-Reset n→1)."""
        if self.is_animating() or self.is_shuffling():
            return
        if self.selection:                           # andere Karten vorausgewählt
            return
        sp = self.slots[idx]
        if sp is None or sp.face_down:
            return
        card = sp.card
        if getattr(card, 'gegenkarte_key', None) is None:
            return
        if config.TESTVERSION and not getattr(card, 'scalable', False):
            return
        cost_res, cost_amt = self.switch_cost()
        if self.resources.get(cost_res, 0) < cost_amt:
            return
        from cards import make_gegenkarte
        gegen = make_gegenkarte(card)
        if gegen is None:
            return
        self.resources[cost_res] -= cost_amt
        # Inplace: Gegenkarte in den Slot, alte Karte zerschellt darüber (gibt die
        # neue darunter frei).
        ghost = CardSprite(card, sp.x, sp.y)
        ghost.start_destroy()
        self.flying_cards.append(ghost)
        sp.card = gegen

    def undo_last(self):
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
            avail = max(0, preview_res.get(real_res, 0))
            if avail == 0:
                # Kein echtes Geld → alles nichts, automatisch auflösen
                return True, []  # keine Deduktion nötig, nichts = kostenlos
            return False, None  # Spieler soll wählen wie viel er zahlt
        a1 = max(0, preview_res.get(res1, 0))
        a2 = max(0, preview_res.get(res2, 0))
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
            if st.get('preview'):
                avail = max(0, self.preview_after_selection().get(res, 0))
            else:
                avail = self.resources.get(res, 0)
            if avail <= st[key]:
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

    # ── Weitere Optionen ──────────────────────────────────────────────────────

    def click_weitere_optionen(self):
        if self.weitere_viewing is not None or self.archiv_viewing is not None:
            return
        if not self.weitere_optionen_pile:
            return
        if self.morgengrauen_phase():
            return
        if self.resources.get('kultist', 0) < 3:
            return
        self.resources['kultist'] -= 3
        self.discard_pile.append(make_resource_card('kultist', amount=3))
        n     = min(5, len(self.weitere_optionen_pile))
        cards = [self.weitere_optionen_pile.pop(0) for _ in range(n)]
        self.weitere_viewing = {'cards': cards, 'phase': 'auswahl', 'behalten': set()}

    def commit_weitere_viewing(self, chosen):
        if self.weitere_viewing is None:
            return
        viewing  = self.weitere_viewing
        cards    = viewing['cards']
        phase    = viewing['phase']
        behalten = viewing.get('behalten', set())

        if phase == 'auswahl':
            if isinstance(chosen, int) and 0 <= chosen < len(cards) and cards[chosen] is not None:
                c = cards[chosen]
                if self._schließer_visible():
                    self.discard_pile.append(c)
                else:
                    self.draw_pile.insert(0, c)
                cards[chosen] = None
            viewing['phase'] = 'behalten'
            return

        if isinstance(chosen, int):
            if 0 <= chosen < len(cards) and cards[chosen] is not None:
                if chosen in behalten:
                    behalten.discard(chosen)
                else:
                    behalten.add(chosen)
                viewing['behalten'] = behalten
            return

        if chosen == 'cancel':
            behalten = set()

        verbleibend = [(i, c) for i, c in enumerate(cards) if c is not None]
        oben  = [c for i, c in verbleibend if i in behalten]
        unten = [c for i, c in verbleibend if i not in behalten]
        for c in reversed(oben):
            self.weitere_optionen_pile.insert(0, c)
        self.weitere_optionen_pile.extend(unten)
        if oben:
            pass
        else:
            pass
        self.weitere_viewing = None

    # ── Unbenutzte Optionen ───────────────────────────────────────────────────

    def click_archiv(self):
        if self.runde1_info_sprite is not None:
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
        if self._schließer_visible():
            self.discard_pile.append(c)
        else:
            self.draw_pile.insert(0, c)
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

    def commit_turn(self):
        if self.game_over:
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

        incomplete = self._incomplete_kombi_groups()
        if incomplete:
            self._trigger_kombi_flash(incomplete)
            return False

        pay_steps = self._build_pay_steps()
        if pay_steps:
            self._dual_paid = []
            self._start_dual_queue(pay_steps, self._execute_commit)
            return False

        self._dual_paid = []
        self._execute_commit()
        return True

    def _refresh_dynamic_cards(self):
        """Aktualisiert Edukt von Raserei-Karten (dual vorrat/kultist, Menge =
        max(1, aktuelle Kultisten)) und synchronisiert Rabias Live-Rabatt: solange
        Rabia sichtbar liegt, tragen ALLE Gottesoptionen 20% Rabatt (rabatt_20);
        wird Rabia unsichtbar, entfernt der Sync das Flag wieder – auch von
        Gottesoptionen, die selbst nicht mehr sichtbar sind (Marker rabia_rabatt).

        Außerdem: 'Bringe einen Rächer der Götter endgültig zu Fall' löst sich
        auf, sobald KEIN Rächer in Ketten mehr im Spiel ist. Das lief früher nur
        an drei Ereignisstellen (Schützer erschöpft, Karte benutzt) – wurde
        „Lass die Ketten los" ohne sichtbaren Rächer gespielt, entstand die Karte
        gar nicht erst mit einem Ziel und blieb dauerhaft unbenutzbar im Umlauf
        hängen. Der Existenz-Check ist an den ohnehin laufenden Durchlauf über
        alle Stapel gehängt (kein zusätzlicher Scan)."""
        cnt = max(1, self.resources.get('kultist', 0))
        new_inputs = [(('vorrat', 'kultist'), cnt, False)]
        rabia_vis = self._rabia_visible()
        hat_bringe_karte = False

        def _patch(c):
            nonlocal hat_bringe_karte
            if c is None:
                return
            if getattr(c, 'extra', None) == 'bringe_raecher_zu_fall':
                hat_bringe_karte = True
            if getattr(c, 'raserei_dynamic', False):
                c.inputs = list(new_inputs)
            if getattr(c, 'divine_option', False):
                if rabia_vis and not getattr(c, 'rabatt_50', False):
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

        if hat_bringe_karte:
            self._on_geketteter_raecher_removed()

    def morgengrauen_phase(self):
        """True während des Morgengrauen-Zyklus (zweite Phase des Eremiten:
        keine Predigt, keine 'Weitere Optionen'-Rekrutierung). Wird über die
        'alles_zu_seiner_zeit'-Flag des aktuellen Schließers erkannt –
        unabhängig davon, ob der Schließer im Slot oder im Deck liegt."""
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

    def _flag_visible(self, attr):
        """True, wenn irgendeine sichtbare Karte (Slot/Speicher) das Attribut
        attr (z.B. 'joshua_aktiv') auf True hat."""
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

    def _macht_unverwundbar_active(self):
        """True wenn eine sichtbare Karte mit macht_unverwundbar-Flag in Slot
        oder Speicher liegt (schützt gegen fremde tödliche Gefahren)."""
        for sp in self.slots:
            if (sp is not None and not sp.face_down
                    and getattr(sp.card, 'macht_unverwundbar', False)):
                return True
        for sp in self.storage_slots:
            if sp is not None and getattr(sp.card, 'macht_unverwundbar', False):
                return True
        return False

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

    def _find_waechter_sprite(self):
        """Findet den ersten sichtbaren Schützer für den Schwäche/Verletzung-Block
        (CardSprite, slot_idx). slot_idx ist der Slot-Index oder None für Speicher;
        (None, None) wenn nicht gefunden."""
        for i, sp in enumerate(self.slots):
            if sp is not None and not sp.face_down and getattr(sp.card, 'schützt', False):
                return sp, i
        for sp in self.storage_slots:
            if sp is not None and getattr(sp.card, 'schützt', False):
                return sp, None
        return None, None

    def _find_schützt_vor_tod_sprite(self):
        """Sucht einen Schützer (schützt) in Slots und Speicher.
        Reihenfolge: Slot 11 → 0, dann Speicher. Gibt (CardSprite, slot_idx) zurück.
        Zählt auch Karten, die sich gerade sichtbar drehen (flipping to face_up)."""
        for i in range(SLOT_COUNT - 1, -1, -1):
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
        verfügbar ist. Der dichteste Schützer fliegt zur Ablage, verliert dort
        Leben (= Gefahr-Level, Rächer pauschal 3, nie unter 0), stuft optional
        die S/V-Kaskade einmal herab und kehrt – falls noch Leben übrig – an
        seinen Platz zurück. Während des Fluges sind Eingaben gesperrt.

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
        if getattr(danger_card, 'is_raecher', False):
            loss = 3
        else:
            loss = max(1, getattr(danger_card, 'danger_level', 1))
        prot_sp.schützer_origin        = origin
        prot_sp.schützer_uses_loss     = loss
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

    def polizei_block_reason(self, card):
        """Grund, warum eine polizei_bedingung-Karte ('Polizeihauptmann bestechen')
        gerade nicht nutzbar ist, oder None wenn nutzbar.
        - 'keine_gefahr':     keine Verdacht-Gefahr aktiv (nichts zu bestechen)
        - 'zu_viel_verdacht': Bei so viel Trubel kann ich nichts für sie tun
        """
        if not getattr(card, 'polizei_bedingung', False):
            return None
        if self.danger_levels.get('verdacht', 0) == 0:
            return 'keine_gefahr'
        if self.resources.get('verdacht', 0) > 25:
            return 'zu_viel_verdacht'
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

    _SPIEGEL_RESOURCES = frozenset({
        'geld', 'vorrat', 'wissen', 'kontakt', 'kultist',
        'reliquie', 'verdacht', 'schwäche', 'verletzung',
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
        has_rabatt_20 = (getattr(card, 'rabatt_20', False)
                         or (card.card_type == CT_OPTION
                             and self._ausnahmezustand_visible()))
        if has_rabatt_50:
            inputs = [(res, kfm_round(count * 0.5) if res != 'verdacht' else count, recyc)
                      for res, count, recyc in inputs]
        elif has_rabatt_20:
            inputs = [(res, kfm_round(count * 0.8) if res != 'verdacht' else count, recyc)
                      for res, count, recyc in inputs]
        # Ausnahmezustand (Bürgerkrieg): Standard-Edukte werden recycelt – live als
        # Recyc markieren, damit die Anzeige es zeigt (Commit nutzt dieselbe Liste).
        if self._ausnahmezustand_visible():
            inputs = [
                (res, count, True)
                if (not isinstance(res, tuple) and not recyc
                    and res in AUSNAHMEZUSTAND_RECYC_RES)
                else (res, count, recyc)
                for res, count, recyc in inputs
            ]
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
        if getattr(card, 'raeterepublik_dynamic', False):
            # Kultisten-Beute nur, solange die Beschlagnahmung noch ein ∞-Ziel hat
            # (mind. eine ∞-Ressource außer Verdacht). Sonst leeres Produkt – live.
            res_target, _ = self._beschlagnahmung_target()
            if res_target is None:
                outputs = [(r, c, rec) for r, c, rec in outputs if r != 'kultist']
        if getattr(card, 'joshua_faehig', False) and self._joshua_visible():
            outputs.append(('kontakt', 3, False))
        has_rabatt_50 = getattr(card, 'rabatt_50', False)
        has_rabatt_20 = (getattr(card, 'rabatt_20', False)
                         or (card.card_type == CT_OPTION
                             and self._ausnahmezustand_visible()))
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

    def _apply_predigt(self):
        if self.abreise_mode is not None:
            return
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
        pushed_sprite = None
        if self.draw_pile:
            placeholder = object()
            incoming = placeholder
            for i in range(SLOT_COUNT):
                cur = sim_slots[i]
                if cur is None:
                    sim_slots[i] = incoming
                    incoming = None
                    break
                sim_slots[i] = incoming
                incoming = cur
            if incoming is not None and incoming is not placeholder:
                pushed_sprite = incoming
        else:
            leftmost = next((i for i in range(SLOT_COUNT)
                             if sim_slots[i] is not None), None)
            if leftmost is None:
                return False
            incoming = sim_slots[leftmost]
            sim_slots[leftmost] = None
            for i in range(leftmost + 1, SLOT_COUNT):
                cur = sim_slots[i]
                if cur is None:
                    incoming = None
                    break
                sim_slots[i] = incoming
                incoming = cur
            if incoming is not None:
                pushed_sprite = incoming
        if pushed_sprite is None:
            return False
        card = getattr(pushed_sprite, 'card', None)
        if card is None:
            return False
        return (card.card_type == CT_DANGER
                and getattr(card, 'tödlich', False))

    def _execute_commit(self):
        """Wendet die Karten an; bei Produkt-Dual erst Wahl-Overlays, dann Finalize."""
        # Predigt: solange "…Also spreche ich" sichtbar liegt und kein
        # Pack-Modus aktiv ist, gibt jede Zug-Bestätigung +1 Kultist.
        self._apply_predigt()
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
        # Live-Effekte (Ausnahmezustand, Wiederverwertung) wirken erst HIER auf
        # die tatsächlich gewählte Konstellation: was effective_inputs bei einem
        # einfachen Edukt recyceln würde, wird auch beim Dual-Anteil recycelt.
        ausnahme         = self._ausnahmezustand_visible()
        wiederverwertung = self._wiederverwertung_visible()
        recyc_by_card = {}
        for entry in self.selection:
            card = entry.get('card')
            for res, amt in entry.get('dual_allocs', []):
                if res == 'nichts':
                    continue  # nichts = kostenlos, kein Abzug
                self.resources[res] = max(0, self.resources.get(res, 0) - amt)
                recycelt = ((ausnahme and res in AUSNAHMEZUSTAND_RECYC_RES)
                            or (wiederverwertung and res == 'vorrat'))
                if recycelt and amt > 0 and card is not None:
                    for _ in range(amt):
                        recyc_by_card.setdefault(id(card), []).append(make_resource_card(res))

        self._gain_steps    = []
        self._folge_choices = []
        for entry in self.selection:
            rc = self._apply_slot_card(entry['card'])
            if rc:
                recyc_by_card.setdefault(id(entry['card']), []).extend(rc)
        # Vollständig ausgewählte Kombi-Gruppen: Kind EINMAL spawnen (die
        # Mitglieder selbst werden über den normalen Benutzt-Pfad verschlungen).
        for gid in self._complete_kombi_groups():
            grp = KOMBI_GROUPS[gid]
            for fentry in grp['folgekarten']:
                self._dispatch_folgekarte_entry(fentry, source_card=None)
        self._commit_recyc = recyc_by_card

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

    def _finalize_commit(self):
        """Abschluss-Animationen, Ablage, Zugwechsel, Nachziehen."""
        recyc_by_card = self._commit_recyc
        used_indices = sorted(set(
            e['idx'] for e in self.selection if e['kind'] == 'slot'
        ))
        for i in used_indices:
            sp = self.slots[i]
            if sp is None:
                continue
            card = sp.card
            rc   = recyc_by_card.pop(id(card), [])

            # Inplace-Verwandlung (WirdZu): die neue Identität bleibt frisch
            # nutzbar im Slot liegen (z.B. Wächter, Lass die Ketten los) statt
            # zur Ablage zu fliegen.
            if getattr(card, '_just_transformed', False):
                card._just_transformed = False
                card.used_this_round   = False
                self.discard_pile.extend(rc)
                continue

            if getattr(card, 'divine_option', False):
                next_level = min(card.level + 1, 5)
                self.god_levels[card.god] = next_level
                if card.level < 5:
                    next_card = make_divine_option_card(card.god, next_level)
                    self.discard_pile.append(next_card)
                else:
                    pass
                # Wie Operationen/Rituale: zur Ablage fliegen und schon im Flug
                # shattern. Die neue Gottesoption (next_card) liegt bereits oben
                # auf der Ablage und erscheint so unter der zersplitternden Karte.
                # recyc-Ressourcen werden bei Ankunft nachgereicht.
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
                sp.flight_vx = (sp.target_x - sp.start_x) / ANIM_TO_DISC
                sp.flight_vy = (sp.target_y - sp.start_y) / ANIM_TO_DISC
                sp.recyc_resources = rc
                sp.start_destroy()
                sp.pending_arrive_destroyed = True
                self.flying_cards.append(sp)
                self.slots[i] = None
                continue

            if (card.card_type == CT_OPTION and getattr(card, 'scalable', False)):
                if card.uses > 0:
                    # k > 0: noch Aktivierungen übrig – Karte bleibt im Slot
                    card.used_this_round = False
                    self.discard_pile.extend(rc)
                    continue
                # k == 0: vollständig genutzt → fällt durch zur Ablage-Logik

            if (card.card_type == CT_OPTION and card.uses > 1
                    and not getattr(card, 'scalable', False)):
                # Mehrfach-Uses: Karte bleibt im Slot, Uses wird dekrementiert.
                # Beim Herausschieben via _push_off geht sie auf Ablage (weil
                # used_this_round=True), nicht auf Unbenutzt.
                card.uses -= 1
                card.used_this_round = True
                self.discard_pile.extend(rc)
                continue

            orig_uses = getattr(card, 'original_uses', 1)
            if card.card_type == CT_DANGER and orig_uses > 1:
                # Gefahrenkarte mit mehreren Uses (z.B. Schwäche): bleibt im Slot
                # solange uses > 1. Bei letzter Nutzung (uses=1) wird sie besiegt:
                # Danger-Level auf 0 zurücksetzen, Karte geht auf Ablage.
                # Kein Upgrade – nur wenn sie ungenutzt herausgeschoben wird.
                card.uses -= 1
                card.used_this_round = True
                if card.uses > 0:
                    self.discard_pile.extend(rc)
                    continue
                # uses == 0: Gefahr besiegt
                if card.danger_for in self.danger_levels:
                    self.danger_levels[card.danger_for] = 0
                card.uses = orig_uses  # für eventuelle Wiederverwendung zurücksetzen
                # fällt durch → card.used_this_round schon True, geht auf Ablage

            card.used_this_round = True
            sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
            sp.discard_on_arrive = card.card_type in (CT_OPTION, CT_DANGER)
            sp.recyc_resources = rc
            self._maybe_early_shatter(sp)
            self.flying_cards.append(sp)
            self.slots[i] = None

        # Storage-Slot-Selektionen abarbeiten
        storage_used = sorted(set(
            e['idx'] for e in self.selection if e['kind'] == 'storage'
        ))
        for si in storage_used:
            sp = self.storage_slots[si]
            if sp is None:
                continue
            card = sp.card
            rc   = recyc_by_card.pop(id(card), [])
            if getattr(card, '_just_transformed', False):
                card._just_transformed = False
                card.used_this_round   = False
                self.discard_pile.extend(rc)
                continue
            if (card.card_type == CT_OPTION and getattr(card, 'scalable', False)):
                if card.uses > 0:
                    card.used_this_round = False
                    self.discard_pile.extend(rc)
                    continue

            if (card.card_type == CT_OPTION and card.uses > 1
                    and not getattr(card, 'scalable', False)):
                card.uses -= 1
                card.used_this_round = True
                self.discard_pile.extend(rc)
                continue
            _orig_uses_s = getattr(card, 'original_uses', 1)
            if card.card_type == CT_DANGER and _orig_uses_s > 1:
                card.uses -= 1
                card.used_this_round = True
                if card.uses > 0:
                    self.discard_pile.extend(rc)
                    continue
                if card.danger_for in self.danger_levels:
                    self.danger_levels[card.danger_for] = 0
                card.uses = _orig_uses_s
            card.used_this_round = True
            sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC)
            sp.discard_on_arrive = card.card_type in (CT_OPTION, CT_DANGER)
            sp.recyc_resources   = rc
            self._maybe_early_shatter(sp)
            self.flying_cards.append(sp)
            self.storage_slots[si] = None
            self._storage_last_action = None

        for leftover in recyc_by_card.values():
            self.discard_pile.extend(leftover)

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

    def _place_folgekarte(self, card_key, ziel):
        """Legt eine einzelne Folgekarte an ihr Ziel ('ablage' | 'nachzieh').
        Solange der Schließer sichtbar ist, geht 'nachzieh' oben auf die Ablage.
        Fixplatz-Karten werden direkt auf den vorgesehenen Speicherslot platziert."""
        card = make_insert_card(card_key)
        if getattr(card, 'fixplatz_speicher_1', False):
            self._place_on_storage_1(card)
            return
        if getattr(card, 'fixplatz_speicher_2', False):
            self._place_on_storage_2(card)
            return
        if ziel in ('nachzieh', 'nachziehstapel') and not self._schließer_visible():
            self.draw_pile.insert(0, card)
        else:  # 'ablage' oder Schließer aktiv
            self.discard_pile.append(card)
            if ziel in ('nachzieh', 'nachziehstapel'):
                pass
            else:
                pass

    def _place_on_storage_1(self, card):
        """Legt eine Fixplatz-Karte auf Speicher 1 (Index 0). Eventuell
        bereits dort liegende Karte wird per _push_off zur Ablage geschoben."""
        existing = self.storage_slots[0]
        if existing is not None:
            self.storage_slots[0] = None
            self._push_off(existing)
        sp = CardSprite(card, STORE_X[0], STORE_Y, face_down=False)
        self.storage_slots[0] = sp

    def _place_on_storage_2(self, card):
        """Legt eine Fixplatz-Karte auf Speicher 2 (Index 1). Eine eventuell
        bereits dort liegende Karte wird per _push_off zur Ablage geschoben."""
        existing = self.storage_slots[1]
        if existing is not None:
            self.storage_slots[1] = None
            self._push_off(existing)
        sp = CardSprite(card, STORE_X[1], STORE_Y, face_down=False)
        self.storage_slots[1] = sp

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

    def _dispatch_folgekarte_entry(self, entry, source_card=None):
        """Verarbeitet einen einzelnen folgekarten-Eintrag.

        Formen:
          ('wahl', [keys], ziel)      – Auswahl-Overlay (Spieler wählt 1)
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
        """Verwandelt eine Karten-Instanz in eine andere (laut INSERT_CARD_DATA).
        Mutiert die Instanz, damit Sprites, Stapel-Verweise usw. erhalten bleiben."""
        new_card = make_insert_card(new_key)
        # Kern-Attribute übernehmen
        card.name        = new_card.name
        card.card_type   = new_card.card_type
        card.inputs      = list(new_card.inputs)
        card.outputs     = list(new_card.outputs)
        card.extra       = new_card.extra
        card.uses        = new_card.uses
        card.original_uses = new_card.original_uses
        card.flags       = set(new_card.flags)
        card.folgekarten = list(new_card.folgekarten)
        card.danger_mods = list(new_card.danger_mods)
        card.display_tags = dict(new_card.display_tags)
        # Abgeleitete Flag-Attribute neu rechnen: ALLE einfachen Flags aus der
        # neuen Identität übernehmen. (Eine fest verdrahtete Teilliste driftete
        # früher aus SIMPLE_FLAG_ATTRS heraus – z.B. fehlten keine_gnade und
        # alles_zu_seiner_zeit, sodass Morgengrauen keine Raserei nachlud.)
        for attr in SIMPLE_FLAG_ATTRS:
            setattr(card, attr, getattr(new_card, attr, False))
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
        # Karten-spezifische Erzeugungs-Effekte (z.B. Morgengrauen → Raserei laden)
        self._fire_card_creation_effects(card)

    def _ausnahmezustand_visible(self):
        """True wenn eine sichtbare (nicht verdeckte) Karte mit ausnahmezustand-Flag im Slot liegt."""
        return any(
            sp is not None and not sp.face_down
            and getattr(sp.card, 'ausnahmezustand', False)
            for sp in self.slots
        )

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
            hunger_lvl = self.danger_levels.get('vorrat', 0)
            n_raserei  = hunger_lvl + 5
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

        # Raserei: dynamisches Produkt = 5 × Anzahl gewählter Kultisten im Edukt.
        # Dual-Zahlung wurde bereits im Overlay abgezogen (dual_allocs); wir
        # entnehmen daraus die Kultisten-Zahl, geben 5×N Verdacht.
        if getattr(card, 'raserei_dynamic', False):
            chosen_kultisten = 0
            for entry in self.selection:
                if entry.get('card') is not card:
                    continue
                for res, amt in entry.get('dual_allocs', []):
                    if res == 'kultist':
                        chosen_kultisten += amt
            verdacht_gain = chosen_kultisten * 5
            if verdacht_gain > 0:
                self.resources['verdacht'] = self.resources.get('verdacht', 0) + verdacht_gain
            # einmalig greift; keine Folgekarten, keine danger_mods.
            return recyc_cards

        # Ausnahmezustand-Recycling steckt bereits in effective_inputs (recyc=True);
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
            # Lebenswerk: löst die Abreise bedingungslos aus – can_start_abreise()
            # wird bewusst NICHT geprüft, sonst könnte ausgerechnet der Zustand
            # nach der teuersten Karte des Spiels das Packen verhindern.
            if self.abreise_mode is None:
                self.abreise_mode  = 'packing'
                self.abreise_step  = 0
                self.abreise_score = 0
                self.abreise_fail  = None

        elif card.extra == 'wissen_floor_20':
            old_w = self.resources.get('wissen', 0)
            new_w = max(old_w, 20)
            if new_w > old_w:
                self.resources['wissen'] = new_w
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
                raecher = make_raecher_card(1)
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
                # Mond abgewendet: Umlaufbahn wiederhergestellt → Level zurücksetzen
                self.danger_levels['mond'] = 0
                # folgekarten entfernt 'Der Blutmond hält an' (via 'entfernt'-Eintrag)
            else:
                if danger_for == 'reliquie':
                    # Stufe X → X Rächer der Götter oben auf Ablage
                    n_raecher = max(1, card_level)
                    for _ in range(n_raecher):
                        raecher = make_raecher_card(card_level)
                        self.discard_pile.append(raecher)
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
        _raeterepublik = getattr(card, 'raeterepublik_dynamic', False)
        for entry in getattr(card, 'folgekarten', []):
            # Rote Diktatur: Beschlagnahmung nur spawnen wenn noch ein ∞-Ziel da ist.
            if (_raeterepublik and isinstance(entry, tuple)
                    and entry and entry[0] == 'beschlagnahmung'
                    and self._beschlagnahmung_target()[0] is None):
                continue
            self._dispatch_folgekarte_entry(entry, source_card=card)

        if getattr(card, 'extra', None) == 'bringe_raecher_zu_fall':
            self._on_geketteter_raecher_removed()

        # Passive Karten: danger_mods feuern ausschließlich via _arrive_destroyed
        # (Push-off), nicht beim aktiven Commit – sonst Doppeltrigger.
        if not getattr(card, 'passiv', False):
            self._apply_danger_mods(card)
        return self._bundle_recyc_cards(recyc_cards)

    def _apply_danger_mod_list(self, entries):
        """Wendet eine Liste von Gefahr-Mod-Einträgen an (intern genutzt von
        _apply_danger_mods und dem ungenutzt_danger_mods-Pfad)."""
        for entry in entries:
            if len(entry) == 3 and entry[1] == 'set':
                dres, _, target_level = entry
                tgt = self._resolve_danger_target(dres)
                if tgt is not None:
                    self._set_danger(tgt, target_level, announce=True)
            elif len(entry) == 3 and entry[1] == 'upgrade_n':
                dres, _, n = entry
                tgt = self._resolve_danger_target(dres)
                if tgt is not None:
                    for _ in range(n):
                        self._upgrade_danger(tgt, announce=True)
            else:
                dres, delta = entry[0], entry[1]
                tgt = self._resolve_danger_target(dres)
                if tgt is None or delta == 0:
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
        raw_danger_mods = [] if getattr(card, 'mond_danger', False) else getattr(card, 'danger_mods', [])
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

        Ausnahmezustand: wenn res=='verdacht', Verdacht bereits ≥ Lv.1 und
        eine Ausnahmezustand-Karte sichtbar ist, wird das Upgrade auf die
        stärkste andere aktive Gefahr umgelenkt.

        Wächter: wenn Schwäche oder Verletzung hochgestuft werden soll und
        der Wächter sichtbar und mit Uses > 0 ist, wird das Upgrade blockiert.

        Schwarzer Spiegel: wenn sichtbar und diese Ressource noch nicht benutzt,
        wird das Upgrade zu einem Downgrade (einmalig pro Ressource)."""
        if res not in self.danger_levels:
            return
        # Wächter-Interception für Schwäche/Verletzung
        if res in ('schwäche', 'verletzung'):
            wsp, widx = self._find_waechter_sprite()
            if wsp is not None and wsp.card.uses > 0:
                wsp.card.uses = wsp.card.uses - 1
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
                return  # Upgrade NICHT durchführen
        # Spiegel-Interception (delta > 0 → invertieren zu downgrade)
        if self._spiegel_intercept(res, +1):
            self._downgrade_danger(res, announce=announce)
            self._spiegel_intercepting = False
            return
        if (res == 'verdacht'
                and self.danger_levels.get('verdacht', 0) >= 1
                and self._ausnahmezustand_visible()):
            others = {r: lv for r, lv in self.danger_levels.items()
                      if r != 'verdacht' and lv > 0}
            if others:
                res = max(others, key=others.get)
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
        if new > 0:
            pass
        else:
            pass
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
        if (self.vertreibt_erleuchtung_active
                and (getattr(new_card, 'extra', None) in ('erleuchtung', 'erleuchtung_discard')
                     or new_card.name in ('Großer Seher', 'Prophet'))):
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
        new_sprite     = CardSprite(new_card, DRAW_X, DRAW_Y, face_down=True)
        incoming       = new_sprite
        wissen         = self.resources['wissen']
        erleuchtung    = self.erleuchtung_active()
        always_visible = getattr(new_card, 'immer_sichtbar', False)
        for i in range(SLOT_COUNT):
            current = self.slots[i]
            if current is None:
                self.slots[i] = incoming
                incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_FROM_DRAW, delay=delay)
                eff_thr = 0 if erleuchtung else self.slot_wissen_thresholds[i]
                if incoming is new_sprite and (always_visible or wissen >= eff_thr):
                    incoming.start_flip(delay=delay + ANIM_FROM_DRAW * 0.6)
                return
            self.slots[i] = incoming
            incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT, delay=delay)
            eff_thr = 0 if erleuchtung else self.slot_wissen_thresholds[i]
            if incoming is new_sprite and (always_visible or wissen >= eff_thr):
                incoming.start_flip(delay=delay + ANIM_SHIFT * 0.6)
            incoming = current
        self._push_off(incoming, delay)

    def _push_off(self, sp, delay=0.0):
        used = getattr(sp.card, 'used_this_round', False)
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

        # Macht-unverwundbar-Check: beim Herausschieben, bevor die tödliche
        # Gefahr zur Ablage fliegt. (Der Schützer-Abfang läuft erst, wenn die
        # Gefahr die Ablage erreicht – siehe _arrive_pushed_danger.)
        if (sp.card.card_type == CT_DANGER
                and getattr(sp.card, 'tödlich', False)
                and not used
                and not getattr(sp.card, 'mond_danger', False)):
            if self._macht_unverwundbar_active():
                # Macht unverwundbar: einfach zur Ablage, kein Tod
                self.discard_pile.append(sp.card)
                sp.move_to(DISC_X, DISC_Y, duration=ANIM_TO_DISC, delay=delay)
                sp.discard_on_arrive = False
                sp.collapsed         = True
                self.flying_cards.append(sp)
                return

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
        # Vor erstem Reshuffle ODER wenn diese Runde genutzt ODER einmalig: → Ablage
        if (_routable
                and not eff_umlauf
                and (not self.first_reshuffle_done or used or _consumed)):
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

    def _begin_schließer_reshuffle(self):
        """Pusht nicht-tödliche Gefahren aus sichtbaren Slots (löst Upgrade aus),
        dann startet das normale Reshuffle. Entspricht dem alten reshuffle_manual-Body."""
        nontödlich = [
            i for i, sp in enumerate(self.slots)
            if sp is not None
            and sp.card.card_type == CT_DANGER
            and not sp.face_down
            and not getattr(sp.card, 'tödlich', False)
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

        self.reshuffle_count += 1

        # Erster Schritt: Gefahr-Upgrade für die größte Ressource. Unterhalb
        # des Maximallevels werden alle bestehenden Exemplare dieses Typs durch
        # EINE Karte des nächsthöheren Levels ersetzt; auf Max verdoppelt sich
        # stattdessen die Anzahl. Die neuen Karten landen auf der Ablage und
        # werden gleich mit eingemischt (Reshuffle ist der LETZTE Schritt).
        # Solange die Runde-1-Infokarte liegt, kein Gefahrenzuwachs.
        # Erst danach die Karte downgraden (uses reduzieren).
        runde1_card_active = self.runde1_info_sprite is not None
        if not getattr(self, 'tutorial_no_danger', False) and not runde1_card_active:
            max_res = self.next_danger_target()
            self._upgrade_danger(max_res, announce=True, deferred=True)

        if self.push_off_to_discard_rounds > 0:
            self.push_off_to_discard_rounds -= 1
            if self.push_off_to_discard_rounds == 0:
                self.first_reshuffle_done = True
                if self.runde1_info_sprite is not None:
                    self.runde1_info_sprite.start_destroy()

        # (Kultisten-Flucht beim Reshuffle während Packen entfernt – siehe
        # neue Abreise-Karten-Mechanik unten in do_pack_step.)

        self._shuffle_bucket = []

        # Speicherslots: Gefahren rausschieben, Normalkarten bleiben
        for si in range(2):
            sp = self.storage_slots[si]
            if sp is not None and sp.card.card_type == CT_DANGER:
                self._push_storage_to_discard(si, _clear_last_action=True)

        for i, sp in enumerate(self.slots):
            if sp:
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

        n_weitere     = min(4, len(self.weitere_optionen_pile))
        weitere_start = (disc_start + disc_window + 0.05) if n_discard > 0 else 0.10
        for j in range(n_weitere):
            card = self.weitere_optionen_pile.pop(0)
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
        self._cascade_draw()

    def _shift_left_to_right(self, delay=0.0):
        leftmost = None
        for i in range(SLOT_COUNT):
            if self.slots[i] is not None:
                leftmost = i
                break
        if leftmost is None:
            return
        incoming = self.slots[leftmost]
        self.slots[leftmost] = None
        for i in range(leftmost + 1, SLOT_COUNT):
            current = self.slots[i]
            if current is None:
                self.slots[i] = incoming
                incoming.move_to(SLOT_X[i], SLOT_Y[i], duration=ANIM_SHIFT, delay=delay)
                eff_thr = 0 if self.erleuchtung_active() else self.slot_wissen_thresholds[i]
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
            if not self.can_pay(self.effective_inputs(card), preview, card=card):
                return
            if getattr(card, 'benötigt_blutmond', False) and not self._blutmond_visible():
                return
            if getattr(card, 'benötigt_raecher_in_ketten', False) and not self._raecher_in_ketten_visible():
                return
            if card.name in ('Prophet', 'Großer Seher') and self._schließer_visible():
                return
            self.selection.append({'kind': 'storage', 'idx': idx, 'card': card})
            self._resolve_card_duals(card)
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
                if getattr(sp.card, 'scalable', False):
                    sp.card.uses = sp.card.original_uses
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
        self._push_storage_to_discard(idx, _clear_last_action=True)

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
