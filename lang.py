"""Mehrsprachensupport: T(key) gibt den String in der aktuellen Sprache zurück.

Sprachen: DE (Deutsch), EN (Englisch), ES (Spanisch)
EN und ES sind mit 'xxx' als Platzhalter markiert – Übersetzungen folgen später.
"""

import settings

# ── Übersetzungstabelle ───────────────────────────────────────────────────────

_STRINGS: dict[str, dict[str, str]] = {

    # ── Hauptmenü ────────────────────────────────────────────────────────────
    'menu_title':             {'DE': 'Kultspiel des Jahres', 'EN': 'Cult Game of the Year', 'ES': 'Juego de Culto del Año'},
    'menu_new_game':          {'DE': 'Neues Spiel starten',  'EN': 'Start New Game', 'ES': 'Comenzar nueva partida'},
    'menu_load':              {'DE': 'Spiel laden',          'EN': 'Load Game',      'ES': 'Cargar partida'},
    'menu_tutorial':          {'DE': 'Tutorial',             'EN': 'Tutorial',       'ES': 'Tutorial'},
    'menu_highscores':        {'DE': 'Highscores',           'EN': 'High Scores',    'ES': 'Mejores marcas'},
    'menu_options':           {'DE': 'Optionen',             'EN': 'Options',        'ES': 'Opciones'},
    'menu_quit':              {'DE': 'Beenden',              'EN': 'Quit',           'ES': 'Salir'},

    # ── Tutorial-Untermenü ───────────────────────────────────────────────────
    'tutorial_title':         {'DE': 'Tutorial',   'EN': 'Tutorial',     'ES': 'Tutorial'},
    'tutorial_intro':         {'DE': 'Einführung', 'EN': 'Introduction', 'ES': 'Introducción'},
    'tutorial_gods':          {'DE': 'Götter',     'EN': 'Gods',         'ES': 'Dioses'},
    'tutorial_dangers':       {'DE': 'Gefahren',   'EN': 'Perils',       'ES': 'Peligros'},
    'tutorial_back':          {'DE': 'Zurück',     'EN': 'Back',         'ES': 'Atrás'},

    # ── Tutorial-Kapitelauswahl ──────────────────────────────────────────────
    'tut_kap_titel': {'DE': 'Kapitel wählen',                'EN': 'Choose a Chapter',  'ES': 'Elegir capítulo'},
    'tut_kap1':      {'DE': 'Grundlagen',            'EN': 'Basics',                    'ES': 'Fundamentos'},
    'tut_kap_karten':{'DE': 'Kartenkunde',           'EN': 'Reading the Cards',                       'ES': 'Lectura de cartas'},
    'tut_kap2':      {'DE': 'Ressourcen & Speicher', 'EN': 'Resources & Vaults',        'ES': 'Recursos y bóvedas'},
    'tut_kap3':      {'DE': 'Flucht',           'EN': 'The Flight',                     'ES': 'La Huida'},
    'tut_kap4':      {'DE': 'Götteroptionen',                'EN': 'Divine Options',    'ES': 'Opciones divinas'},
    'tut_kap5':      {'DE': 'Gefahren',                    'EN': 'Perils',              'ES': 'Peligros'},

    # ── Optionen-Menü ────────────────────────────────────────────────────────
    'options_title':          {'DE': 'Optionen',                  'EN': 'Options',           'ES': 'Opciones'},
    'options_resolution':     {'DE': 'Auflösung',                 'EN': 'Resolution',        'ES': 'Resolución'},
    'options_fullscreen_on':  {'DE': '● Vollbild aktiv  (F11)',   'EN': '● Fullscreen on  (F11)', 'ES': '● Pantalla completa activa  (F11)'},
    'options_fullscreen_off': {'DE': '○ Vollbild  (F11)',         'EN': '○ Fullscreen  (F11)', 'ES': '○ Pantalla completa  (F11)'},
    'options_language':       {'DE': 'Sprache',                   'EN': 'Language',          'ES': 'Idioma'},
    'options_back':           {'DE': 'Zurück',                    'EN': 'Back',              'ES': 'Atrás'},
    'options_clear':          {'DE': 'Fortschritt löschen',       'EN': 'Clear progress',    'ES': 'Borrar progreso'},
    'options_clear_all':      {'DE': 'Alles',                     'EN': 'Everything',        'ES': 'Todo'},
    'options_clear_hint':     {'DE': 'Kampagne = deren Bestenliste und Niederlagen. Alles = zusätzlich Spielstände und Einstellungen.',
                               'EN': 'Campaign = its high scores and defeats. Everything = plus saved games and settings.',
                               'ES': 'Campaña = sus mejores marcas y derrotas. Todo = además partidas guardadas y ajustes.'},
    'options_clear_confirm_title': {'DE': 'Fortschritt löschen?',
                                    'EN': 'Clear progress?',
                                    'ES': '¿Borrar el progreso?'},
    'options_clear_confirm_campaign': {'DE': 'Bestenliste und Niederlagen von {name} gehen unwiderruflich verloren.',
                                       'EN': 'The high scores and defeats of {name} will be lost for good.',
                                       'ES': 'Las mejores marcas y derrotas de {name} se perderán para siempre.'},
    'options_clear_confirm_all':      {'DE': 'Bestenlisten, Niederlagen, Spielstände und alle Einstellungen gehen unwiderruflich verloren.',
                                       'EN': 'High scores, defeats, saved games and all settings will be lost for good.',
                                       'ES': 'Las mejores marcas, las derrotas, las partidas guardadas y todos los ajustes se perderán para siempre.'},
    'options_resolve_delay':  {'DE': 'Takt der Kartenauflösung',
                               'EN': 'Card resolution pacing',
                               'ES': 'Ritmo de resolución de cartas'},
    'options_resolve_delay_value': {'DE': '{s} s', 'EN': '{s} s', 'ES': '{s} s'},
    'options_resolve_delay_hint': {'DE': 'Bestätigst du mehrere Karten auf einmal, wirkt eine nach der anderen in diesem Abstand und fliegt einzeln auf den Ablagestapel.',
                                   'EN': 'When you confirm several cards at once, they take effect one after another at this interval, each flying to the Discard pile on its own.',
                                   'ES': 'Si confirmas varias cartas a la vez, surten efecto una tras otra con este intervalo, y cada una vuela al montón de descarte por separado.'},

    # ── Allgemein ────────────────────────────────────────────────────────────
    'back':                   {'DE': 'Zurück',      'EN': 'Back',        'ES': 'Atrás'},
    'confirm':                {'DE': '✓ Bestätigen','EN': '✓ Confirm',   'ES': '✓ Confirmar'},
    'cancel':                 {'DE': '✗ Abbrechen', 'EN': '✗ Cancel',    'ES': '✗ Cancelar'},
    'continue':               {'DE': 'Weiter',      'EN': 'Continue',    'ES': 'Continuar'},

    # ── Charakterauswahl ─────────────────────────────────────────────────────
    'charselect_title':  {'DE': 'Wähle deinen Charakter',                   'EN': 'Choose Your Character', 'ES': 'Elige tu personaje'},
    'charselect_sub':    {'DE': 'Klicke auf einen Charakter, um das Spiel zu starten',
                          'EN': 'Click a character to begin', 'ES': 'Pulsa en un personaje para comenzar la partida'},
    # Charakterauswahl – auto-generierte Item-Zeilen ({res} = bereits übersetzt eingesetzt)
    'charitem_res_card':   {'DE': '{prefix}{res}-Karte im Deck', 'EN': '{prefix}{res} card in deck', 'ES': '{prefix}carta de {res} en el mazo'},
    'charitem_protected':  {'DE': '+{n} Runden geschützt',       'EN': '+{n} rounds protected',      'ES': '+{n} rondas protegido'},
    'charitem_res_danger': {'DE': '{res}-Gefahr',                'EN': '{res} peril',                'ES': 'Peligro de {res}'},

    # ── Spielfeld – Stapel & Slots ───────────────────────────────────────────
    'pile_draw':         {'DE': 'Nachzieh',         'EN': 'Draw',           'ES': 'Robo'},
    'pile_draw_label':   {'DE': 'Nachzieh: {n}',    'EN': 'Draw: {n}',      'ES': 'Robo: {n}'},
    'pile_disc':         {'DE': 'Ablage',            'EN': 'Discard',       'ES': 'Descarte'},
    'pile_disc_label':   {'DE': 'Ablage: {n}',       'EN': 'Discard: {n}',  'ES': 'Descarte: {n}'},
    'pile_empty':        {'DE': '(leer)',            'EN': '(empty)',       'ES': '(vacío)'},
    # Rundenzeiger auf dem Nachziehstapel: noch ausstehende Zwangsbestätigungen.
    'auto_push_counter': {'DE': 'Zwangszüge',        'EN': 'Forced turns',  'ES': 'Turnos forzosos'},
    'pile_shuffle':      {'DE': 'Mischen…',          'EN': 'Shuffling…',    'ES': 'Barajando…'},
    'pile_weitere':      {'DE': 'Ferne Zukunft',      'EN': 'Distant Future', 'ES': 'Futuro Lejano'},
    'pile_weitere_label':{'DE': 'Ferne Zukunft: {n}', 'EN': 'Distant Future: {n}', 'ES': 'Futuro Lejano: {n}'},
    'pile_archiv': {'DE': 'Archiv',            'EN': 'Archive', 'ES': 'Archivo'},
    'pile_archiv_label': {'DE': 'Archiv: {n}', 'EN': 'Archive: {n}', 'ES': 'Archivo: {n}'},
    'storage_slot':      {'DE': 'Speicher {n}',      'EN': 'Vault {n}',     'ES': 'Bóveda {n}'},

    # ── Tauschgriffe (Kontakt) – Lücke zwischen den Kartenreihen ─────────────
    'swap_tip': {'DE': 'Für {k} Kontakte tauschen diese beiden Karten ihre Plätze. '
                       'Die untere gewinnt {n} Schritte auf dem Förderband, '
                       'die obere verliert ebenso viele.',
                 'EN': 'For {k} Contacts these two cards trade places. The lower one gains {n} steps on the conveyor belt, the upper one loses just as many.', 'ES': 'Por {k} Contactos, estas dos cartas intercambian su sitio. La de abajo gana {n} pasos en la cinta transportadora; la de arriba pierde otros tantos.'},
    'swap_tip_blind': {'DE': 'Die obere Karte liegt verdeckt – was herunterkommt, '
                             'siehst du erst danach.',
                       'EN': 'The upper card lies face-down — what comes down you will only see afterwards.', 'ES': 'La carta de arriba yace boca abajo: lo que baje no lo verás hasta después.'},
    'swap_no_kontakt':  {'DE': 'Zu wenig Kontakte – der Tausch kostet {k}.',
                         'EN': 'Too few Contacts — the swap costs {k}.', 'ES': 'Contactos insuficientes: el intercambio cuesta {k}.'},
    'swap_no_auswahl':  {'DE': 'Nicht, solange Karten für den Zug gewählt sind.',
                         'EN': 'Not while cards are selected for the turn.', 'ES': 'No mientras haya cartas elegidas para la jugada.'},
    'swap_no_fixplatz': {'DE': 'Eine der beiden Karten ist an ihren Platz genagelt.',
                         'EN': 'One of the two cards is nailed to its place.', 'ES': 'Una de las dos cartas está clavada en su sitio.'},
    'swap_no_schließer':{'DE': 'Der Schließer bleibt, wo er ist.', 'EN': 'The Warden stays where he is.', 'ES': 'El Carcelero se queda donde está.'},

    # ── Ressourcen-Kreise (unten links) – Hover-Erklärtexte ──────────────────
    # Der Ressourcenname steht bereits als Überschrift über der Box
    # (renderer.draw_resource_bar_tooltip) – hier NICHT wiederholen.
    #
    # STIL: keine Fließtexte, sondern kurze Stichpunkte, getrennt durch ' · '.
    # Erster Punkt = was die Ressource ist, danach je ein Unterscheidungsmerkmal.
    #
    # Vor jedem Trennpunkt steht ein GESCHÜTZTES Leerzeichen ( ), damit das
    # '·' beim Umbruch am vorigen Wort klebt und keine Zeile mit einem einsamen
    # Punkt beginnt (_wrap_text bricht nur an echten Leerzeichen um).
    # Kein '\n' verwenden – _wrap_text kennt keine Zeilenumbrüche.
    'res_desc_geld': {
        'DE': 'Wert: 1 Geld - die Grundwährung · '
              'Kauft Speicherplätze · '
              'Bestechung der Polizei und Beschlagnahmer · '
              'Fluchtrelevant ',
        'EN': 'Value: 1 Funds – the base currency · Buys Vault slots · Bribes for the Police and the Seizers · Matters for the Flight ', 'ES': 'Valor: 1 Dinero – la moneda básica · Compra bóvedas · Soborno para la Policía y los incautadores · Cuenta para la Huida '},
    'res_desc_kultist': {
        'DE': 'Deine Schäfchen · '
              'Bergen Einblick in zukünftige Optionen ',
        'EN': 'Your little flock · They yield a glimpse of future options ', 'ES': 'Tus ovejitas · Procuran una ojeada a las opciones futuras '},
    'res_desc_vorrat': {
        'DE': 'Billigware · '
              'Dreht Basic Optionen um · '
              'Versorgt Wunden · '
              'Fluchtrelevant',
        'EN': 'Cheap goods · Reverses basic options · Tends your Wounds · Matters for the Flight', 'ES': 'Mercancía barata · Invierte las opciones simples · Cura tus Heridas · Cuenta para la Huida'},
    'res_desc_wissen': {
        'DE': 'Keine Währung, sondern eine Stufe · '
              'Kaum Zahlungsmittel, meist Schwelle für die Umsetzbarkeit der Option · '
              'Offenbart dir die obere Reihe · '
              'sinkst du darunter, klappt sie wieder zu · '
              'Verfällt: Der Schließer frisst jeden Umlauf '
              'die Hälfte',
        'EN': 'No currency, but a level · Hardly ever a means of payment, mostly the threshold that decides whether an option can be carried out · Reveals the upper row to you · sink below it and the row shuts again · It decays: the Warden eats half of it every circuit', 'ES': 'No es moneda, sino un nivel · Casi nunca sirve de pago; suele ser el umbral que decide si una opción puede llevarse a cabo · Te revela la fila superior · si bajas de ahí, vuelve a cerrarse · Se echa a perder: el Carcelero devora la mitad en cada vuelta'},
    'res_desc_kontakt': {
        'DE': 'Schmiermittel, Problemlöser · '
              'Schwer zu erhalten – jeder Standardtauschkurs kauft ihn mit Verlust '
              'ein · '
              'Nutze stattdessen große Coups, um Kontakte zu machen · '
              'Archivöffner - Hole ungenutzte Karten aus der Vergessenheit · '
              'Opportunist - Tausche Karten vertikal im Raster · '
              'Bestechung der Polizei und Beschlagnahmer',
        'EN': 'Grease, solver of problems · Hard to come by – every standard rate of exchange buys it at a loss · Use great coups instead to make Contacts · Opener of the Archive – fetch unused cards back out of oblivion · Opportunist – swap cards vertically in the grid · Bribes for the Police and the Seizers', 'ES': 'Lubricante, solucionador de problemas · Difícil de obtener: todo cambio estándar lo compra con pérdida · Sírvete más bien de grandes golpes para hacer Contactos · Abridor del Archivo: rescata del olvido las cartas sin usar · Oportunista: intercambia cartas en vertical dentro de la retícula · Soborno para la Policía y los incautadores'},
    'res_desc_verdacht': {
        'DE': 'Negativressource · '
              'Sprungbrett · '
              'Doch Obacht vor der Polizei! ',
        'EN': 'A negative resource · A springboard · But beware the Police! ', 'ES': 'Recurso negativo · Trampolín · ¡Pero cuidado con la Policía! '},
    'res_desc_reliquie': {
        'DE': 'Großressource · '
              'Spielziel: Flucht mit Reliquien · '
              'Erhalte sie vor allem über Götter ',
        'EN': 'The great resource · Goal of the game: flight with Relics · You gain them above all through the gods ', 'ES': 'Recurso mayor · Meta del juego: huir con reliquias · Las obtienes sobre todo por medio de los dioses '},
    # ── Startschutz-Karte auf dem Archiv ─────────────────────────────────────
    # Liegt nur noch dort, wenn ein Charakter Startschutz mitbringt (Agent).
    # Das frühere „Archiv noch geschlossen" der ersten Runde ist entfallen.
    'schutz_info': {'DE': 'Noch gedeckt. Ungenutzte Optionen gehen bis dahin auf den Ablagestapel.',
                    'EN': 'Still covered. Until then, unused options go to the Discard pile.',
                    'ES': 'Aún a cubierto. Hasta entonces, las opciones sin usar van al montón de descarte.'},
    # ── Dual-Overlay ─────────────────────────────────────────────────────────
    'dual_title_pay':    {'DE': 'Zahlung',          'EN': 'Payment',         'ES': 'Pago'},
    'dual_title_gain':   {'DE': 'Ressourcen wählen','EN': 'Choose Resources','ES': 'Elegir recursos'},
    'dual_verb_pay':     {'DE': 'Zahle',            'EN': 'Pay',             'ES': 'Paga'},
    # Deckung statt Zahlung: sobald eine Seite eine Schwelle ist, wird nicht
    # alles bezahlt – „Decke" ist dann das ehrlichere Verb.
    'dual_verb_deckung': {'DE': 'Decke',            'EN': 'Cover',           'ES': 'Cubre'},
    'dual_title_deckung':{'DE': 'Deckung',          'EN': 'Coverage',        'ES': 'Cobertura'},
    'dual_progress_deckung': {'DE': '{total} / {req} gedeckt',
                          'EN': '{total} / {req} covered', 'ES': '{total} / {req} cubierto'},
    'dual_schwelle_hinweis': {
        'DE': 'Was du auf die Schwelle legst, musst du nur BESITZEN – es wird nicht abgezogen.',
        'EN': 'Whatever you place on the threshold you need only POSSESS — it is not deducted.',
        'ES': 'Lo que pongas en el umbral solo debes POSEERLO — no se te descuenta.'},
    'dual_verb_gain':    {'DE': 'Erhalte',          'EN': 'Gain',            'ES': 'Recibe'},
    'dual_info':         {'DE': '{verb} {n} aus {r1} + {r2} (frei wählbar)',
                          'EN': '{verb} {n} from {r1} + {r2} (your choice)', 'ES': '{verb} {n} de {r1} + {r2} (a tu elección)'},
    'dual_progress_pay': {'DE': '{total} / {req} gezahlt',  'EN': '{total} / {req} paid',   'ES': '{total} / {req} pagado'},
    'dual_progress_gain':{'DE': '{total} / {req} gewählt',  'EN': '{total} / {req} chosen', 'ES': '{total} / {req} elegido'},
    'dual_assigned':     {'DE': '({n} zugewiesen)',         'EN': '({n} assigned)',         'ES': '({n} asignado)'},
    'dual_undo':         {'DE': '↩ Zurück',                'EN': '↩ Undo',                'ES': '↩ Deshacer'},
    'dual_instr_pay':    {'DE': 'SPACE: Bestätigen (wenn voll)   ESC: Abbrechen',
                          'EN': 'SPACE: Confirm (when full)   ESC: Cancel', 'ES': 'ESPACIO: Confirmar (cuando esté lleno)   ESC: Cancelar'},
    'dual_instr_gain':   {'DE': 'SPACE: Bestätigen (wenn voll)   ESC: Rest auf {r1}',
                          'EN': 'SPACE: Confirm (when full)   ESC: Remainder to {r1}', 'ES': 'ESPACIO: Confirmar (cuando esté lleno)   ESC: Resto a {r1}'},

    # ── Pile-Viewing-Overlays ────────────────────────────────────────────────
    # Ferne Zukunft: Rundenende-Wahl (ferne_wahl) und Kultisten-Blick.
    'ferne_titel_wahl':
        {'DE': '"Entscheiden heißt eine Tür durchschreiten und die andere ins Schloss fallen lassen"',
         'EN': '"To decide is to walk through one door and let the other fall shut"', 'ES': '«Decidir es cruzar una puerta y dejar que la otra se cierre de golpe»'},
    'ferne_instr_wahl':
        {'DE': 'Karte anklicken = ins Deck mischen  ·  Leertaste = fertig',
         'EN': 'Click a card = shuffle it into the deck  ·  Space = done',
         'ES': 'Pulsar una carta = barajarla en el mazo  ·  Espacio = listo'},
    'ferne_titel_opfer':
        {'DE': 'Der Preis: wähle {n} Karten, die sich auflösen',
         'EN': 'The price: choose {n} cards that dissolve', 'ES': 'El precio: elige {n} cartas que se disolverán'},
    'ferne_instr_opfer':
        {'DE': 'Pflicht – diese Karten verlassen das Spiel für immer',
         'EN': 'Obligatory — these cards leave the game for ever', 'ES': 'Obligatorio: estas cartas abandonan el juego para siempre'},
    'ferne_titel_blick':
        {'DE': 'Ferne Zukunft – das sind die Karten der nächsten Wahl',
         'EN': 'Distant Future — these are the cards of the next choice', 'ES': 'Futuro Lejano: estas son las cartas de la próxima elección'},
    'ferne_instr_blick':
        {'DE': 'Karte anklicken = für {n} Kultisten sofort ziehen  ·  Neu mischen gilt blind: das neue Blatt siehst du erst am Rundenende',
         'EN': 'Click a card = draw it at once for {n} Cultists  ·  Reshuffling is blind: you will not see the new hand until the end of the round', 'ES': 'Pulsar una carta = robarla al instante por {n} Adeptos  ·  Volver a barajar es a ciegas: la nueva mano no la verás hasta el final de la ronda'},
    'ferne_btn_shuffle':
        {'DE': 'Neu mischen', 'EN': 'Reshuffle', 'ES': 'Volver a barajar'},
    'ferne_btn_keep':
        {'DE': 'So lassen',   'EN': 'Leave as is', 'ES': 'Dejarlo así'},
    # Nachschlagen in Ablage und Archiv (kleines Dreieck auf dem Stapel)
    'browse_title_disc':
        {'DE': 'Ablagestapel – {n} Karten, zuletzt gelegte zuerst',
         'EN': 'Discard pile — {n} cards, most recently placed first',
         'ES': 'Montón de descarte: {n} cartas, la más reciente primero'},
    'browse_title_archiv':
        {'DE': 'Archiv – {n} Karten, zuletzt gelegte zuerst',
         'EN': 'Archive — {n} cards, most recently placed first',
         'ES': 'Archivo: {n} cartas, la más reciente primero'},
    'browse_instr':
        {'DE': 'Seite {s} von {n}  ·  reines Nachschlagen, nichts ändert sich  ·  Leertaste/ESC schließt',
         'EN': 'Page {s} of {n}  ·  merely looking, nothing changes  ·  Space/ESC closes',
         'ES': 'Página {s} de {n}  ·  solo consulta, nada cambia  ·  Espacio/ESC cierra'},
    'browse_btn_prev':
        {'DE': '‹ Zurück',   'EN': '‹ Back',    'ES': '‹ Atrás'},
    'browse_btn_next':
        {'DE': 'Weiter ›',   'EN': 'Next ›',    'ES': 'Siguiente ›'},
    'browse_btn_close':
        {'DE': 'Schließen',  'EN': 'Close',     'ES': 'Cerrar'},
    'viewing_archiv_waehlen':
        {'DE': 'Hole eine Karte zurück  –  Leertaste beendet',
         'EN': 'Reclaim a card  –  Space ends it', 'ES': 'Recupera una carta  –  Espacio termina'},
    'viewing_archiv_opfer':
        {'DE': 'Wähle eine Karte, die sich auflöst',
         'EN': 'Choose a card that dissolves', 'ES': 'Elige una carta que se disolverá'},
    'viewing_instr_archiv_waehlen':
        {'DE': 'Karte anklicken = zurück ins Deck  ·  Leertaste = fertig',
         'EN': 'Click a card = back into the deck  ·  Space = done',
         'ES': 'Pulsar una carta = de vuelta al mazo  ·  Espacio = listo'},
    'viewing_instr_archiv_opfer':
        {'DE': 'Der Preis: eine dieser Karten verlässt das Spiel für immer',
         'EN': 'The price: one of these cards leaves the game for ever', 'ES': 'El precio: una de estas cartas abandona el juego para siempre'},
    'viewing_archiv_opfer_auto':
        {'DE': 'Die letzten beiden Karten lösen sich auf',
         'EN': 'The last two cards dissolve', 'ES': 'Las dos últimas cartas se disuelven'},
    # ── Aktionsknöpfe + Spielzug-Übersicht („?") ─────────────────────────────
    'action_btn_commit': {'DE': 'Zug bestätigen [SPACE]',
                          'EN': 'Confirm turn [SPACE]',
                          'ES': 'Confirmar jugada [ESPACIO]'},
    'action_btn_round':  {'DE': 'Runde beenden [ENTER]',
                          'EN': 'End round [ENTER]',
                          'ES': 'Terminar ronda [INTRO]'},
    'help_slots':   {'DE': 'Karte anklicken = auswählen',
                     'EN': 'Click a card = select it',
                     'ES': 'Pulsar una carta = seleccionarla'},
    'help_swap':    {'DE': 'Kartenpaar der Spalte tauschen',
                     'EN': "Swap the column's pair of cards",
                     'ES': 'Intercambiar el par de la columna'},
    'help_ferne':   {'DE': 'Vorschau auf kommende Karten',
                     'EN': 'Preview of the cards to come',
                     'ES': 'Vista previa de las cartas por venir'},
    'help_archiv':  {'DE': 'Verworfene Option zurückholen',
                     'EN': 'Reclaim a discarded option',
                     'ES': 'Recuperar una opción desechada'},
    'help_storage': {'DE': 'Karte für später aufheben',
                     'EN': 'Keep a card for later',
                     'ES': 'Guardar una carta para después'},
    'help_space':   {'DE': 'Ausgewählte Karten ausführen',
                     'EN': 'Play the selected cards',
                     'ES': 'Ejecutar las cartas elegidas'},
    'help_enter':   {'DE': 'Runde beenden, alles mischen',
                     'EN': 'End the round, shuffle it all',
                     'ES': 'Terminar la ronda, barajar todo'},

    # Schrittleiste über den Auswahl-Overlays (renderer._draw_step_ladder).
    # Sie ersetzt jede Erklärung des Ablaufs – auch im Tutorial.
    'ladder_wahl':  {'DE': '{n} wählen / Abbruch', 'EN': 'Take {n} / stop',
                     'ES': 'Tomar {n} / parar'},
    'ladder_opfer': {'DE': '{n} zerstören',        'EN': 'Destroy {n}',
                     'ES': 'Destruir {n}'},
    'ladder_rest':  {'DE': 'Rest zerfällt',        'EN': 'The rest crumbles',
                     'ES': 'El resto se deshace'},
    'viewing_card_drawn':    {'DE': 'gezogen',  'EN': 'drawn',     'ES': 'robada'},
    'viewing_card_discarded':{'DE': 'abgelegt', 'EN': 'discarded', 'ES': 'descartada'},

    # ── Folgekarten-Overlay ──────────────────────────────────────────────────
    'folge_title':   {'DE': 'Wähle eine Folgekarte → {ziel}:', 'EN': 'Choose a follow-up card → {ziel}:', 'ES': 'Elige una carta sucesora → {ziel}:'},
    'folge_title_ersetzt': {'DE': 'Wähle – sie ersetzt die gespielte Karte:',
                            'EN': 'Choose — it replaces the card you played:',
                            'ES': 'Elige: reemplazará a la carta que jugaste:'},
    'folge_instr':   {'DE': 'Klick auf eine Karte, um sie zu wählen', 'EN': 'Click a card to choose it', 'ES': 'Pulsa en una carta para elegirla'},
    'folge_unknown': {'DE': '(unbekannt)', 'EN': '(unknown)', 'ES': '(desconocida)'},
    'folge_nachzieh':{'DE': 'Nachzieh', 'EN': 'Draw',    'ES': 'Robo'},
    'folge_ablage':  {'DE': 'Ablage',   'EN': 'Discard', 'ES': 'Descarte'},
    'runde':         {'DE': 'Runde',    'EN': 'round',   'ES': 'ronda'},
    'runden':        {'DE': 'Runden',   'EN': 'rounds',  'ES': 'rondas'},

    # ── Abreise-Panel ────────────────────────────────────────────────────────
    'abreise_prepare':  {'DE': 'Flucht vorbereiten', 'EN': 'Prepare the Flight', 'ES': 'Preparar la Huida'},
    'abreise_packing':  {'DE': 'Ich packe...',         'EN': 'Packing...',       'ES': 'Haciendo las maletas...'},
    'abreise_ready':    {'DE': 'Fliehen...',           'EN': 'Flee...',          'ES': 'Huyendo...'},
    'abreise_no_geld':  {'DE': 'Geld fehlt!',           'EN': 'Funds missing!',    'ES': '¡Faltan dineros!'},
    'abreise_no_vorrat':{'DE': 'Vorrat fehlt!',         'EN': 'Supplies missing!', 'ES': '¡Faltan provisiones!'},
    'abreise_score':    {'DE': 'Score: {n}',            'EN': 'Score: {n}',        'ES': 'Puntuación: {n}'},

    # ── Abreise-Confirm-Overlay ──────────────────────────────────────────────
    'abreise_confirm_start_title':
        {'DE': 'Flucht vorbereiten?', 'EN': 'Prepare the Flight?', 'ES': '¿Preparar la Huida?'},
    'abreise_confirm_start_desc1':
        {'DE': 'Du wirst abwechselnd Geld, Vorrat und Reliquien', 'EN': 'You will pack away Funds, Supplies and Relics in turn,', 'ES': 'Empacarás por turnos dineros, provisiones y reliquias,'},
    'abreise_confirm_start_desc2':
        {'DE': 'einpacken, bis keine Reliquien mehr übrig sind.', 'EN': 'until no Relics are left.', 'ES': 'hasta que no quede ninguna reliquia.'},
    'abreise_confirm_start_desc3':
        {'DE': 'In der Runde danach gewinnst du,', 'EN': 'In the round that follows, you win', 'ES': 'En la ronda siguiente vences'},
    'abreise_confirm_start_desc4':
        {'DE': 'indem du untertauchst.', 'EN': 'by vanishing.', 'ES': 'al esfumarte.'},
    'abreise_confirm_end_title':
        {'DE': 'Fliehen? (Score: {n})', 'EN': 'Flee? (Score: {n})', 'ES': '¿Huir? (Puntuación: {n})'},
    'abreise_confirm_end_desc':
        {'DE': 'Das Spiel endet. Kein Zurück.', 'EN': 'The game ends. No turning back.', 'ES': 'La partida termina. No hay vuelta atrás.'},

    # ── Achievement-Popup ────────────────────────────────────────────────────
    'all_unlocked_title': {'DE': 'Geschafft!',                            'EN': 'You did it!', 'ES': '¡Logrado!'},
    'all_unlocked_line1': {'DE': 'Du hast nun alle Charaktere freigeschaltet.', 'EN': 'You have now unlocked every character.', 'ES': 'Has desbloqueado ya todos los personajes.'},
    'all_unlocked_line2': {'DE': 'Danke fürs Spielen.',                   'EN': 'Thank you for playing.', 'ES': 'Gracias por jugar.'},
    # Samhain (das Original) abgeschlossen
    'all_unlocked_samhain_line1': {'DE': 'Du hast in Samhain alle Charaktere freigeschaltet.',
                                   'EN': 'You have unlocked every character in Samhain.',
                                   'ES': 'Has desbloqueado todos los personajes en Samhain.'},
    'all_unlocked_samhain_line2': {'DE': 'Das Original ist bezwungen. Danke fürs Spielen.',
                                   'EN': 'The original stands conquered. Thank you for playing.',
                                   'ES': 'El original ha sido vencido. Gracias por jugar.'},
    # Nur Samhain: der letzte Hinweis schickt den Spieler auf die eigentliche Kür.
    'all_unlocked_samhain_line3': {'DE': 'Probiere doch noch, mit dem Gefallenen Engel erfolgreich zu flüchten – dies sollte eine echte Herausforderung darstellen.',
                                   'EN': 'And do try to escape successfully with the Fallen Angel — that should prove a real challenge.',
                                   'ES': 'Y prueba aún a huir con éxito con el Ángel Caído: eso debería suponer un verdadero desafío.'},
    # Beltane (einfach) abgeschlossen – Hinweis auf Samhain
    'all_unlocked_beltane_line1': {'DE': 'Du hast in Beltane alle Charaktere freigeschaltet.',
                                   'EN': 'You have unlocked every character in Beltane.',
                                   'ES': 'Has desbloqueado todos los personajes en Beltane.'},
    'all_unlocked_beltane_line2': {'DE': 'Doch Samhain, das Original, wartet noch – unerbittlich.',
                                   'EN': 'But Samhain, the original, still awaits — unforgiving.',
                                   'ES': 'Pero Samhain, el original, aún aguarda — implacable.'},

    # ── Kampagne / Schwierigkeit ─────────────────────────────────────────────
    'diff_label':        {'DE': 'Kampagne',   'EN': 'Campaign',  'ES': 'Campaña'},
    'diff_beltane_name': {'DE': 'Beltane',    'EN': 'Beltane',   'ES': 'Beltane'},
    'diff_samhain_name': {'DE': 'Samhain',    'EN': 'Samhain',   'ES': 'Samhain'},
    'diff_beltane_desc': {'DE': 'Berufe bringen das Doppelte, schnelleres Voranschreiten in der Kampagne.',
                          'EN': 'Trades yield double, faster progress through the campaign.',
                          'ES': 'Los oficios rinden el doble, avance más rápido en la campaña.'},
    'diff_samhain_desc': {'DE': 'Das Original. Unerbittlich.',
                          'EN': 'The original. Unforgiving.',
                          'ES': 'El original. Implacable.'},
    'campaign_choose_title': {'DE': 'Wähle deine Kampagne',
                              'EN': 'Choose Your Campaign',
                              'ES': 'Elige tu campaña'},
    'campaign_choose_hint':  {'DE': 'Du kannst die andere Kampagne jederzeit parallel beginnen.',
                              'EN': 'You can start the other campaign in parallel at any time.',
                              'ES': 'Puedes empezar la otra campaña en paralelo en cualquier momento.'},

    # ── Vorahnung-Popup ──────────────────────────────────────────────────────
    'abreise_warning_title': {'DE': 'Eine Vorahnung…', 'EN': 'A premonition…', 'ES': 'Un presagio…'},

    # ── Kultist-Announcement ─────────────────────────────────────────────────
    'kultist_title': {'DE': 'Loyalität erschüttert!', 'EN': 'Loyalty shaken!', 'ES': '¡Lealtad quebrantada!'},
    'kultist_line1': {'DE': 'Deine Anhänger finden deine Abwesenheit und die', 'EN': 'Your followers find your absence and the', 'ES': 'Tus fieles hallan sospechosas tu ausencia y las'},
    'kultist_line2': {'DE': 'Umzugswagen verdächtig. Du kannst nicht mehr',    'EN': 'removal vans suspicious. You can no longer', 'ES': 'carretas de mudanza. Ya no puedes'},
    'kultist_line3': {'DE': 'mit ihrer Loyalität rechnen.',                    'EN': 'count on their loyalty.', 'ES': 'contar con su lealtad.'},

    # ── Gefahr-Announcement ──────────────────────────────────────────────────
    'danger_banned':      {'DE': 'GEFAHR GEBANNT!',            'EN': 'PERIL BANISHED!',         'ES': '¡PELIGRO CONJURADO!'},
    'danger_weakened':    {'DE': 'GEFAHR GESCHWÄCHT!',         'EN': 'PERIL WEAKENED!',         'ES': '¡PELIGRO DEBILITADO!'},
    'danger_new':         {'DE': 'NEUE GEFAHR AUFGETAUCHT!',   'EN': 'A NEW PERIL HAS ARISEN!', 'ES': '¡HA SURGIDO UN NUEVO PELIGRO!'},
    'danger_intensified': {'DE': 'GEFAHR HAT SICH VERSTÄRKT!', 'EN': 'THE PERIL HAS GROWN!',    'ES': '¡EL PELIGRO HA CRECIDO!'},
    'danger_level_change':{'DE': 'Lv. {old}  →  Lv. {new}',  'EN': 'Lv. {old}  →  Lv. {new}', 'ES': 'Niv. {old}  →  Niv. {new}'},
    'danger_level_max':   {'DE': 'Lv. {lv}  (Max)',          'EN': 'Lv. {lv}  (Max)',         'ES': 'Niv. {lv}  (Máx)'},
    'danger_count_change':{'DE': 'Lv. {lv}  (×{old} → ×{new})', 'EN': 'Lv. {lv}  (×{old} → ×{new})', 'ES': 'Niv. {lv}  (×{old} → ×{new})'},

    # ── Win-Screen ───────────────────────────────────────────────────────────
    'win_title':  {'DE': 'GEWONNEN!', 'EN': 'VICTORY!', 'ES': '¡VICTORIA!'},
    'win_sub':    {'DE': 'Du hast {n} Reliquie(n) in Sicherheit gebracht.', 'EN': 'You carried {n} Relic(s) to safety.', 'ES': 'Has puesto a salvo {n} reliquia(s).'},
    'win_hint':   {'DE': 'R – Neustart mit gleichem Charakter    |    ESC – Hauptmenü',
                   'EN': 'R – Restart with the same character    |    ESC – Main menu', 'ES': 'R – Reiniciar con el mismo personaje    |    ESC – Menú principal'},

    # ── Niederlage-Screen ────────────────────────────────────────────────────
    'lose_title': {'DE': 'NIEDERLAGE', 'EN': 'DEFEAT', 'ES': 'DERROTA'},
    'lose_hint':  {'DE': 'R – Neustart mit gleichem Charakter    |    ESC – Hauptmenü',
                   'EN': 'R – Restart with the same character    |    ESC – Main menu', 'ES': 'R – Reiniciar con el mismo personaje    |    ESC – Menú principal'},

    # ── Aktions-Prompts ──────────────────────────────────────────────────────
    'prompt_erleuchtung':
        {'DE': 'ERLEUCHTUNG+: Klicke eine Karte zum Ablegen  (ESC = Abbrechen)',
         'EN': 'ENLIGHTENMENT+: Click a card to discard  (ESC = Cancel)', 'ES': 'ILUMINACIÓN+: Pulsa una carta para descartar  (ESC = Cancelar)'},
    'prompt_lange_hand':
        {'DE': 'LANGE HAND: Klicke Optionen für TÖDLICH + 50% RABATT   (ESC = Schwur abschließen)',
         'EN': 'LONG HAND: Click options for LETHAL + 50% OFF   (ESC = seal the oath)', 'ES': 'MANO LARGA: Pulsa opciones para MORTAL + 50% DESC.   (ESC = sellar el juramento)'},
    'prompt_boost':
        {'DE': 'VERSTÄRKEN: Klicke eine Option (+{n} Nutzung)   (ESC = verfallen)',
         'EN': 'BOOST: Click an option (+{n} use)   (ESC = forfeit)', 'ES': 'REFORZAR: Pulsa una opción (+{n} uso)   (ESC = renunciar)'},
    'prompt_rabatt_vergabe':
        {'DE': 'RABATT: Klicke eine Option (erhält 20% Rabatt)   (ESC = verfallen)',
         'EN': 'DISCOUNT: Click an option (gains 20% off)   (ESC = forfeit)', 'ES': 'DESCUENTO: Pulsa una opción (recibe 20% de descuento)   (ESC = renunciar)'},
    'prompt_tauschen':
        {'DE': 'TAUSCHEN: Klicke eine Option (Edukt ⇄ Produkt)   (ESC = verfallen)',
         'EN': 'SWAP: Click an option (Reagent ⇄ Product)   (ESC = forfeit)', 'ES': 'INTERCAMBIAR: Pulsa una opción (Reactivo ⇄ Producto)   (ESC = renunciar)'},

    'prompt_flip_buy':
        {'DE': 'Drehe eine Karte um und kaufe sie   (ESC = verfallen)',
         'EN': 'Turn a card around and buy it   (ESC = forfeit)', 'ES': 'Invierte una carta y cómprala   (ESC = renunciar)'},

    # ── Steuerungshinweise ───────────────────────────────────────────────────
    'ctrl_header':    {'DE': 'Steuerung:',                          'EN': 'Controls:',                  'ES': 'Controles:'},
    'ctrl_space':     {'DE': 'SPACE  – Zug bestätigen / Vorrücken', 'EN': 'SPACE  – Confirm turn / Advance', 'ES': 'ESPACIO – Confirmar jugada / Avanzar'},
    'ctrl_enter':     {'DE': 'ENTER  – Neu mischen',                'EN': 'ENTER  – Reshuffle',         'ES': 'INTRO – Volver a barajar'},
    'ctrl_esc':       {'DE': 'ESC    – Rückgängig',                 'EN': 'ESC    – Undo',              'ES': 'ESC – Deshacer'},
    'ctrl_r':         {'DE': 'R      – Neustart (nach Niederlage)', 'EN': 'R      – Restart (after defeat)', 'ES': 'R – Reiniciar (tras la derrota)'},
    'ctrl_pile_header':   {'DE': 'Stapel-Klick:',                          'EN': 'Pile click:',                'ES': 'Clic en montón:'},
    'ctrl_pile_kultist':  {'DE': '5× Kultist → Ferne Zukunft',             'EN': '5× Cultist → Distant Future', 'ES': '5× Adepto → Futuro Lejano'},
    'ctrl_pile_kontakt':  {'DE': '1× Kontakt → Archiv',                   'EN': '1× Contact → Archive', 'ES': '1× Contacto → Archivo'},

    # ── Highscores ───────────────────────────────────────────────────────────
    'highscores_title':  {'DE': 'Highscores',                       'EN': 'High Scores',          'ES': 'Mejores marcas'},
    'highscores_empty':  {'DE': 'Noch keine Highscores vorhanden.',  'EN': 'No high scores yet.', 'ES': 'Aún no hay marcas.'},
    'highscores_score':  {'DE': '{n} Reliquien',                    'EN': '{n} Relics',           'ES': '{n} reliquias'},
    'hs_clear_btn':      {'DE': 'Scores löschen',                   'EN': 'Clear Scores',         'ES': 'Borrar marcas'},
    'hs_confirm_title':  {'DE': 'Alle Scores löschen?',             'EN': 'Clear all scores?',    'ES': '¿Borrar todas las marcas?'},
    'hs_confirm_desc':   {'DE': 'Diese Aktion kann nicht rückgängig gemacht werden.',
                          'EN': 'This action cannot be undone.', 'ES': 'Esta acción no se puede deshacer.'},
    'hs_confirm_yes':    {'DE': 'Ja, löschen',                      'EN': 'Yes, clear',           'ES': 'Sí, borrar'},
    'hs_confirm_no':     {'DE': 'Abbrechen',                        'EN': 'Cancel',               'ES': 'Cancelar'},
    'hs_loss_section':   {'DE': 'Fehlgeschlagene Versuche',         'EN': 'Failed Attempts',      'ES': 'Intentos fallidos'},
    'hs_loss_stopped_by':{'DE': 'Gestoppt durch {danger} {lvl} in Runde {runde}',
                          'EN': 'Stopped by {danger} {lvl} in Round {runde}',  'ES': 'Detenido por {danger} {lvl} en la ronda {runde}'},

    # ── Spielstand laden ─────────────────────────────────────────────────────
    'load_title': {'DE': 'Spiel laden',                  'EN': 'Load Game',       'ES': 'Cargar partida'},
    'load_empty': {'DE': 'Keine Spielstände vorhanden.', 'EN': 'No saved games.', 'ES': 'No hay partidas guardadas.'},

    # ── In-Game System-Buttons ───────────────────────────────────────────────
    'ingame_save':  {'DE': 'Spiel speichern', 'EN': 'Save Game',  'ES': 'Guardar partida'},
    'ingame_leave': {'DE': 'Spiel verlassen', 'EN': 'Leave Game', 'ES': 'Abandonar partida'},

    # ── Quit-Dialog ──────────────────────────────────────────────────────────
    'quit_title':  {'DE': 'Spiel verlassen?',                        'EN': 'Leave the game?',           'ES': '¿Abandonar la partida?'},
    'quit_sub':    {'DE': 'Ungespeicherter Fortschritt geht verloren.','EN': 'Unsaved progress will be lost.', 'ES': 'Se perderá el progreso no guardado.'},
    'quit_yes':    {'DE': 'Ja',        'EN': 'Yes',    'ES': 'Sí'},
    'quit_cancel': {'DE': 'Abbrechen', 'EN': 'Cancel', 'ES': 'Cancelar'},

    # ── Speicherslot-Overlay ─────────────────────────────────────────────────
    'storage_select_hint':
        {'DE': 'Speicherslot {n}: Wähle eine Karte  (ESC = Abbrechen)',
         'EN': 'Vault {n}: Choose a card  (ESC = Cancel)', 'ES': 'Bóveda {n}: Elige una carta  (ESC = Cancelar)'},
    'storage_pay':
        {'DE': 'Zahle {n} ×', 'EN': 'Pay {n} ×', 'ES': 'Paga {n} ×'},
    'storage_refund':
        {'DE': 'Erhalte {n} ×', 'EN': 'Refund {n} ×', 'ES': 'Recibe {n} ×'},

    # ── Karten-Effekttexte (auf Karten sichtbar) ─────────────────────────────
    # card_fx_erleuchtung ist entfallen: „alle Karten sichtbar" ist keine Folge
    # von Nutzung oder Push-off (die Erleuchtung ist passiv, sie lässt sich gar
    # nicht nutzen), sondern eine Eigenschaft, solange sie im Feld liegt – also
    # der Chip ALLE SICHTBAR statt einer Effektzeile.
    'card_fx_erleuchtung_discard':
        {'DE': 'Karte ablegen (Klick)', 'EN': 'Discard a card (click)', 'ES': 'Descartar una carta (clic)'},
    'card_fx_wissen_floor':
        {'DE': 'Erhöhe dein Wissen auf {n}', 'EN': 'Raise your Knowledge to {n}', 'ES': 'Eleva tu Saber a {n}'},
    # card_fx_erblindung ist entfallen: die Zeile „Nacht: Plätze fordern bis N
    # Wissen" nannte eine Zahl, aber keine Handlung – die neuen Schwellen
    # stehen nach dem Herausschieben ohnehin an jedem Slot.
    'card_fx_vertreibt_erl':
        {'DE': 'Vertreibt anatomisch korrekte Erleuchtungen', 'EN': 'Dispels anatomically correct Enlightenments', 'ES': 'Disipa las iluminaciones anatómicamente correctas'},
    'card_fx_entfernt_seher':
        {'DE': 'Entfernt Seher', 'EN': 'Removes Seers', 'ES': 'Elimina a los videntes'},
    'card_fx_genutzt_gefahr':
        {'DE': 'Schwäche diese Gefahr', 'EN': 'Weaken this peril', 'ES': 'Debilita este peligro'},
    'card_fx_ungenutzt_verdacht_lv':
        {'DE': '+{lv} Verdacht, +{lv}× Verletzung', 'EN': '+{lv} Suspicion, +{lv}× Wound', 'ES': '+{lv} Sospecha, +{lv}× Herida'},
    'card_fx_ungenutzt_verdacht':
        {'DE': '+{lv} Verdacht', 'EN': '+{lv} Suspicion', 'ES': '+{lv} Sospecha'},
    'card_fx_steigt_nicht':
        {'DE': 'Steigt nicht von selbst', 'EN': 'Does not rise on its own', 'ES': 'No crece por sí sola'},
    'card_fx_mond_pushoff':
        {'DE': 'Unbenutzt: Upgrade', 'EN': 'Unused: upgrade', 'ES': 'Sin usar: mejora'},
    'card_fx_blutmond_weiter':
        {'DE': 'Bei Zerstörung: Der Blutmond zieht weiter',
         'EN': 'On destruction: the Blood Moon moves on',
         'ES': 'Al ser destruida: la Luna de Sangre sigue su curso'},
    'card_fx_raserei_pushoff':
        {'DE': 'Unbenutzt: Verletzung ↑', 'EN': 'Unused: Wound ↑', 'ES': 'Sin usar: Herida ↑'},
    'card_fx_alle_gefahren_0':
        {'DE': 'Alle Gefahren → 0', 'EN': 'All Perils → 0', 'ES': 'Todos los peligros → 0'},
    'card_fx_alle_gefahren_set':
        {'DE': 'Alle Gefahren → Lv.{lv}', 'EN': 'All Perils → Lv.{lv}', 'ES': 'Todos los peligros → Niv.{lv}'},
    'card_fx_pushoff_prefix':
        {'DE': 'Unbenutzt:', 'EN': 'Unused:', 'ES': 'Sin usar:'},
    # Gefahrenzeilen ohne „Gefahr"-Präfix: {name} IST schon der Gefahrenname
    # (carddata.GEFAHR_FX_NAMEN – „Razzia-Gefahr", „höchste Gefahr" …), das
    # Präfix sagte dasselbe ein zweites Mal. Deltas stehen als Verb da, statt
    # als Rechenausdruck („−1Lv").
    'card_fx_gefahr_upgrade':
        {'DE': '{name} ×{n}', 'EN': '{name} ×{n}', 'ES': '{name} ×{n}'},
    'card_fx_gefahr_set':
        {'DE': '{name} → Lv.{lv}', 'EN': '{name} → Lv.{lv}', 'ES': '{name} → Niv.{lv}'},
    'card_fx_gefahr_senken':
        {'DE': 'Verringert {name}', 'EN': 'Lowers {name}', 'ES': 'Reduce {name}'},
    'card_fx_gefahr_senken_n':
        {'DE': 'Verringert {name} ×{delta}', 'EN': 'Lowers {name} ×{delta}', 'ES': 'Reduce {name} ×{delta}'},
    'card_fx_gefahr_steigern':
        {'DE': 'Erhöht {name}', 'EN': 'Raises {name}', 'ES': 'Aumenta {name}'},
    'card_fx_gefahr_steigern_n':
        {'DE': 'Erhöht {name} ×{delta}', 'EN': 'Raises {name} ×{delta}', 'ES': 'Aumenta {name} ×{delta}'},
    'card_fx_folgekarte_prefix':
        {'DE': 'Folgekarte: ', 'EN': 'Follow-up: ', 'ES': 'Carta sucesora: '},
    'card_fx_swap_io':
        {'DE': 'Drehe die Richtung einer einfachen (1:1) Option um.',
         'EN': 'Reverse the direction of a simple (1:1) option.', 'ES': 'Invierte la dirección de una opción simple (1:1).'},
    'card_fx_boost_uses':
        {'DE': '+{n} Nutzungen für eine gewählte Option',
         'EN': '+{n} uses for a chosen option', 'ES': '+{n} usos para una opción elegida'},
    'card_fx_boost_use':
        {'DE': '+{n} Nutzung für eine gewählte Option',
         'EN': '+{n} use for a chosen option', 'ES': '+{n} uso para una opción elegida'},
    'card_fx_seher_klein':
        {'DE': 'Erleuchtung: alle Karten sichtbar',
         'EN': 'Enlightenment: all cards visible', 'ES': 'Iluminación: todas las cartas visibles'},
    'card_fx_seher_gross':
        {'DE': 'Erleuchtung+: alle sichtbar, dann Karte ablegen',
         'EN': 'Enlightenment+: all visible, then discard', 'ES': 'Iluminación+: todo visible, luego descartar'},
    'card_fx_polizei_bedingung':
        {'DE': 'Nur bei aktiver Razzia-Gefahr',
         'EN': 'Only with an active Raid peril', 'ES': 'Solo con un peligro de Redada activo'},
    'card_fx_knochenverwertung':
        {'DE': 'Knochenverwertung: {rabatt} Rabatt → noch {akt} Kultisten',
         'EN': 'Bone Harvest: {rabatt} discount → {akt} Cultists left', 'ES': 'Aprovechamiento de huesos: {rabatt} de descuento → quedan {akt} Adeptos'},

    # ── Produkt-Bereich-Warntexte (Renderer) ──────────────────────────────────
    'beschlag_push':
        {'DE': 'Push auf Ablage: Entfernt alle',
         'EN': 'Push to Discard: removes all', 'ES': 'Empuje al descarte: elimina todas'},
    'beschlag_kein_effekt':
        {'DE': 'Kein Effekt, da du keine Produktionsmittel hast',
         'EN': 'No effect — you have no means of production', 'ES': 'Sin efecto, pues no tienes medios de producción'},
    # 'polizei_warn_trubel' ist entfallen: die Verdacht-≤25-Sperre gibt es
    # nicht mehr, also auch keinen Text dafür.
    'polizei_warn_keine_akte':
        {'DE': 'Wir haben nicht mal eine Akte über Sie.',
         'EN': "We don't even have a file on you.", 'ES': 'Ni siquiera tenemos un expediente sobre usted.'},
    'ablenkung_warn_vorgewarnt':
        {'DE': 'Sie sehen es kommen. Hat sie jemand vorgewarnt?',
         'EN': 'They see it coming. Did someone warn them?', 'ES': 'Lo ven venir. ¿Alguien les ha avisado?'},

    # ── Dynamische Flag-Tooltips (Renderer) ───────────────────────────────────
    # zug_singular/zug_plural sind entfallen: den Chip „m Zug/Züge" gibt es
    # nicht mehr, die Effektzeile bringt ihren Singular/Plural selbst mit
    # (card_fx_zug / card_fx_zuege).

    # ── Ausgänge (die beiden Ecksymbole) ─────────────────────────────────────
    'ausgang_use_ablage':      {'DE': 'Wird sie benutzt, kommt sie auf den Ablagestapel.',
                                'EN': 'When used, it goes to the Discard pile.', 'ES': 'Al usarla, va al montón de descarte.'},
    'ausgang_use_archiv':      {'DE': 'Wird sie benutzt, kommt sie ins Archiv.',
                                'EN': 'When used, it goes to the Archive.', 'ES': 'Al usarla, va al Archivo.'},
    'ausgang_use_zerstoert':   {'DE': 'Wird sie benutzt, wird sie zerstört.',
                                'EN': 'When used, it is destroyed.', 'ES': 'Al usarla, queda destruida.'},
    'ausgang_use_ersetzt':     {'DE': 'Wird sie benutzt, wird sie ersetzt durch: {was}',
                                'EN': 'When used, it is replaced by: {was}', 'ES': 'Al usarla, es reemplazada por: {was}'},
    # Ersetzt-Ausgang mit Auswahl (wahl_wird_zu): welche Karte es wird, steht
    # erst nach der Wahl fest – der Tooltip darf hier keinen Namen behaupten.
    'ausgang_use_ersetzt_wahl': {'DE': 'Wird sie benutzt, wird sie ersetzt – du wählst wodurch.',
                                 'EN': 'When used, it is replaced — you choose by what.',
                                 'ES': 'Al usarla, es reemplazada: tú eliges por cuál.'},
    'ausgang_use_nie':         {'DE': 'Diese Karte kann nicht benutzt werden.',
                                'EN': 'This card cannot be used.', 'ES': 'Esta carta no puede usarse.'},
    'ausgang_push_ablage':     {'DE': 'Wird sie ungenutzt herausgeschoben, kommt sie auf den Ablagestapel.',
                                'EN': 'If it is pushed out unused, it goes to the Discard pile.', 'ES': 'Si sale empujada sin usar, va al montón de descarte.'},
    'ausgang_push_archiv':     {'DE': 'Wird sie ungenutzt herausgeschoben, kommt sie ins Archiv.',
                                'EN': 'If it is pushed out unused, it goes to the Archive.', 'ES': 'Si sale empujada sin usar, va al Archivo.'},
    'ausgang_push_zerstoert':  {'DE': 'Wird sie ungenutzt herausgeschoben, wird sie zerstört.',
                                'EN': 'If it is pushed out unused, it is destroyed.', 'ES': 'Si sale empujada sin usar, queda destruida.'},
    'ausgang_push_ersetzt':    {'DE': 'Wird sie ungenutzt herausgeschoben, wird sie ersetzt durch: {was}',
                                'EN': 'If it is pushed out unused, it is replaced by: {was}', 'ES': 'Si sale empujada sin usar, es reemplazada por: {was}'},
    'ausgang_push_nie':        {'DE': 'Diese Karte kann nicht herausgeschoben werden.',
                                'EN': 'This card cannot be pushed out.', 'ES': 'Esta carta no puede ser empujada fuera.'},
    'ausgang_ersetzt_durch':   {'DE': '→ {was}', 'EN': '→ {was}', 'ES': '→ {was}'},

    # ── Effekt-Tags (Herkunft steckt in der Verbindungslinie, nicht im Text) ──
    'card_fx_zuege':           {'DE': '{m} Züge', 'EN': '{m} turns', 'ES': '{m} turnos'},
    'card_fx_zug':             {'DE': '{m} Zug', 'EN': '{m} turn', 'ES': '{m} turno'},
    'card_fx_niederlage':      {'DE': 'Niederlage', 'EN': 'Defeat', 'ES': 'Derrota'},
    'card_fx_lange_hand':
        {'DE': 'Wähle Optionen: 50% Rabatt, dafür tödlich',
         'EN': 'Choose options: 50% off, but lethal', 'ES': 'Elige opciones: 50% de descuento, pero mortales'},
    'card_fx_schwarze_wunden':
        {'DE': 'Fügt dir {n} Schwarze Wunden zu',
         'EN': 'Inflicts {n} Black Wounds on you',
         'ES': 'Te inflige {n} Heridas Negras'},
    'card_fx_schwarze_wunde':
        {'DE': 'Fügt dir eine Schwarze Wunde zu',
         'EN': 'Inflicts a Black Wound on you', 'ES': 'Te inflige una Herida Negra'},
    'card_fx_sieg':            {'DE': 'Sieg', 'EN': 'Victory', 'ES': 'Victoria'},
    'card_fx_ritualabbruch':   {'DE': 'Ritualabbruch', 'EN': 'Rite broken', 'ES': 'Rito roto'},
    'card_fx_mischen':         {'DE': 'Mischt + neue Karten', 'EN': 'Shuffles + new cards', 'ES': 'Baraja + cartas nuevas'},
    'card_fx_wissen_halbiert': {'DE': 'Halbiert Wissen', 'EN': 'Halves Knowledge', 'ES': 'Parte el Saber en dos'},
    'card_fx_buergerkrieg_ende':
        {'DE': '{n}× wähle zufällig aus: {namen}', 'EN': '{n}× chosen at random from: {namen}', 'ES': '{n}× al azar de entre: {namen}'},
    'card_fx_dieb_verlust':
        {'DE': '−3 Geld, −3 Vorrat, −3 Reliquie', 'EN': '−3 Funds, −3 Supplies, −3 Relic', 'ES': '−3 Dinero, −3 Provisión, −3 Reliquia'},
    'card_fx_schwarzassasin_wunde':
        {'DE': '1 Schwarze Wunde', 'EN': '1 Black Wound', 'ES': '1 Herida Negra'},
    'card_fx_blender_reset':
        {'DE': 'Wissen auf 0', 'EN': 'Knowledge to 0', 'ES': 'Saber a 0'},
    'card_fx_objekt_durchsuchungen':
        {'DE': 'Entfernt eine Beschlagnahmung',
         'EN': 'Removes one Confiscation', 'ES': 'Elimina una Confiscación'},
    'card_fx_folgekarten':     {'DE': 'Folgekarten: {n}', 'EN': 'Follow-ups: {n}', 'ES': 'Cartas sucesoras: {n}'},
    'card_fx_ressourcenertrag':{'DE': '+{n} {res}', 'EN': '+{n} {res}', 'ES': '+{n} {res}'},
    'card_fx_gierig_wachstum': {'DE': 'Gierig: Kosten steigen um Basiswert',
                                'EN': 'Greedy: costs rise by the base value', 'ES': 'Avara: los costes suben en su valor base'},
    'card_fx_flip_buy':        {'DE': 'Karte umdrehen und kaufen', 'EN': 'Turn a card around and buy it', 'ES': 'Invertir una carta y comprarla'},
    'card_fx_startet_abreise': {'DE': 'Beginnt die Abreise', 'EN': 'Begins the Departure', 'ES': 'Inicia la marcha'},

    'flagtip_zuege_1':
        {'DE': 'Diese Karte verbraucht deinen ganzen Zug – sie ist nicht mit '
               'anderen Karten kombinierbar.',
         'EN': 'This card consumes your whole turn — it cannot be combined with other cards.', 'ES': 'Esta carta consume tu turno entero: no puede combinarse con otras cartas.'},

    'flagtip_zuege_n':
        {'DE': 'Diese Karte kostet dich {m} Züge: den laufenden (nicht mit '
               'anderen Karten kombinierbar) und danach {extra} automatisch '
               'bestätigte im Abstand von 0,8 Sekunden. Währenddessen sind '
               'Eingaben gesperrt.',
         'EN': 'This card costs you {m} turns: the current one (not combinable with other cards) and thereafter {extra} automatically confirmed ones at intervals of 0.8 seconds. Input is locked throughout.', 'ES': 'Esta carta te cuesta {m} turnos: el actual (no combinable con otras cartas) y luego {extra} confirmados automáticamente cada 0,8 segundos. Mientras tanto, la entrada queda bloqueada.'},

    'flagtip_gierig':
        {'DE': 'Gierig – Multiplikator ×{faktor}. Bei jeder Nutzung steigt der '
               'Faktor um 1 und multipliziert alle Basiskosten (bleibt dauerhaft). '
               'Aktuelle Kosten: {now}.',
         'EN': 'Greedy — multiplier ×{faktor}. Each use raises the factor by 1 and '
               'multiplies all base costs (permanent). Current cost: {now}.', 'ES': 'Avara – multiplicador ×{faktor}. Con cada uso, el factor sube en 1 y multiplica todos los costes base (es permanente). Coste actual: {now}.'},
    'flagtip_folge_header':
        {'DE': 'Folgekarten nach Nutzung:', 'EN': 'Follow-up cards after use:', 'ES': 'Cartas sucesoras tras el uso:'},
    'flagtip_folge_wahl':
        {'DE': '  Wahl einer:', 'EN': '  Choose one:', 'ES': '  Elige una:'},
    'flagtip_folge_edukt':
        {'DE': '    Edukt: ', 'EN': '    Reagent: ', 'ES': '    Reactivo: '},
    'flagtip_folge_produkt':
        {'DE': '    Produkt: ', 'EN': '    Product: ', 'ES': '    Producto: '},

    # ── Debug-Highscore-Editor (Dev-Tool) ─────────────────────────────────────
    'dbg_hs_modify': {'DE': '[DEBUG] Highscores modifizieren', 'EN': '[DEBUG] Modify high scores', 'ES': '[DEBUG] Modificar mejores marcas'},
    'dbg_hs_edit':   {'DE': '[DEBUG] Highscores bearbeiten',   'EN': '[DEBUG] Edit high scores',   'ES': '[DEBUG] Editar mejores marcas'},
    'dbg_hs_empty':  {'DE': '(keine Einträge)',                'EN': '(no entries)',               'ES': '(sin entradas)'},
    'dbg_hs_add':    {'DE': '+ Eintrag hinzufügen',            'EN': '+ Add entry',                'ES': '+ Añadir entrada'},
    'dbg_hs_entry':  {'DE': 'Eintrag bearbeiten',              'EN': 'Edit entry',                 'ES': 'Editar entrada'},
    'dbg_hs_points': {'DE': '#{n}  {score} Pkt.',              'EN': '#{n}  {score} pts',          'ES': '#{n}  {score} pts.'},
    'dbg_hs_f_score':{'DE': 'Score',                           'EN': 'Score',                      'ES': 'Puntuación'},
    'dbg_hs_f_char': {'DE': 'Charakter',                       'EN': 'Character',                  'ES': 'Personaje'},
    'dbg_hs_f_date': {'DE': 'Datum (TT/MM/JJJJ)',              'EN': 'Date (DD/MM/YYYY)',          'ES': 'Fecha (DD/MM/AAAA)'},

    # ── Tutorial-Schritte ─────────────────────────────────────────────────────
    # Hints
    'tut_hint_weiter':     {'DE': 'Leertaste / Enter  →  weiter', 'EN': 'Space / Enter  →  continue', 'ES': 'Espacio / Intro  →  continuar'},
    'tut_hint_schliessen': {'DE': 'Leertaste / Enter  →  schließen', 'EN': 'Space / Enter  →  close', 'ES': 'Espacio / Intro  →  cerrar'},
    # Kapitel werden benannt, nicht nummeriert: seit die Kartenkunde
    # dazwischensteht, würde jede Zahl im Text gegen das Kapitelmenü stehen.
    'tut_hint_teil2':      {'DE': 'Leertaste / Enter  →  weiter zu den Stapeln', 'EN': 'Space / Enter  →  on to the piles', 'ES': 'Espacio / Intro  →  seguir a los montones'},
    'tut_hint_teil3':      {'DE': 'Leertaste / Enter  →  weiter zur Flucht', 'EN': 'Space / Enter  →  on to the Flight', 'ES': 'Espacio / Intro  →  seguir a la Huida'},
    'tut_hint_verlassen':  {'DE': 'Leertaste / Enter  →  Tutorial verlassen', 'EN': 'Space / Enter  →  leave the tutorial', 'ES': 'Espacio / Intro  →  salir del tutorial'},
    'tut_hint_karten_ziehen':  {'DE': 'Leertaste  →  Karten ziehen', 'EN': 'Space  →  draw cards', 'ES': 'Espacio  →  robar cartas'},
    'tut_hint_runde_beenden':  {'DE': 'Enter  →  Runde beenden', 'EN': 'Enter  →  end the round', 'ES': 'Intro  →  terminar la ronda'},
    'tut_hint_op_klick':   {'DE': 'Klicke eine Optionskarte', 'EN': 'Click an option card', 'ES': 'Pulsa una carta de opción'},
    'tut_hint_choice_klick': {'DE': 'Klicke die obere oder untere Hälfte', 'EN': 'Click the upper or lower half', 'ES': 'Pulsa la mitad superior o inferior'},
    'tut_hint_zug_best':   {'DE': 'Leertaste  →  Zug bestätigen', 'EN': 'Space  →  confirm the turn', 'ES': 'Espacio  →  confirmar la jugada'},
    'tut_hint_weitere_schieben': {'DE': 'Leertaste schieben  ·  Klick auf Weitere', 'EN': 'Space to push  ·  click Further', 'ES': 'Espacio para empujar  ·  clic en Más opc.'},
    'tut_hint_popup_blendet': {'DE': 'Leertaste blendet diesen Hinweis aus', 'EN': 'Space hides this hint', 'ES': 'Espacio oculta este aviso'},
    'tut_hint_weiterschieben':  {'DE': 'Leertaste  →  Karten weiterschieben', 'EN': 'Space  →  push the cards along', 'ES': 'Espacio  →  empujar las cartas'},
    'tut_hint_kultopfer':  {'DE': 'Speicherslot freischalten, dann Kultopfer ablegen', 'EN': 'Unlock a Vault, then store the cult offering', 'ES': 'Desbloquea una bóveda, luego deposita la ofrenda de culto'},
    'tut_hint_karte_nutzen':    {'DE': 'Karte nutzen oder wegschieben', 'EN': 'Use the card or push it away', 'ES': 'Usa la carta o apártala'},
    'tut_hint_gott_klick': {'DE': 'Klick + Leertaste  →  Götteroption nutzen', 'EN': 'Click + Space  →  use the Divine Option', 'ES': 'Clic + Espacio  →  usar la opción divina'},
    'tut_hint_gott_steigern': {'DE': 'Klick + Leertaste  →  Gott bis Stufe 5 steigern', 'EN': 'Click + Space  →  raise the god to level 5', 'ES': 'Clic + Espacio  →  subir al dios hasta el nivel 5'},
    'tut_hint_gier_klick': {'DE': 'Klick + Leertaste  →  Gier abwehren', 'EN': 'Click + Space  →  fend off Greed', 'ES': 'Clic + Espacio  →  repeler la Avaricia'},
    'tut_hint_enter_demo': {'DE': 'ENTER  →  Runde sofort beenden', 'EN': 'ENTER  →  end the round at once', 'ES': 'INTRO  →  terminar la ronda al instante'},
    'tut_hint_abreise':    {'DE': "Klicke 'Flucht vorbereiten'", 'EN': "Click 'Prepare the Flight'", 'ES': "Pulsa 'Preparar la Huida'"},
    'tut_hint_fortsetzen': {'DE': 'Leertaste / Enter  →  weiter  ·  oder Neues Spiel', 'EN': 'Space / Enter  →  continue  ·  or New Game', 'ES': 'Espacio / Intro  →  continuar  ·  o Nueva partida'},
    'tut_hint_kartenkunde': {'DE': 'Leertaste / Enter  →  weiter zur Kartenkunde', 'EN': 'Space / Enter  →  on to Reading the Cards', 'ES': 'Espacio / Intro  →  seguir a Lectura de cartas'},
    'tut_hint_tausch_klick': {'DE': 'Klicke einen Griff zwischen den Reihen', 'EN': 'Click a handle between the rows', 'ES': 'Pulsa un asa entre las filas'},
    'tut_hint_job_klick':  {'DE': 'Klick + Leertaste  →  dann Beruf wählen', 'EN': 'Click + Space  →  then choose a trade', 'ES': 'Clic + Espacio  →  luego elige oficio'},
    'tut_hint_archiv_klick': {'DE': 'Klicke auf das Archiv', 'EN': 'Click on the Archive', 'ES': 'Pulsa en el Archivo'},
    'tut_hint_archiv_waehlen': {'DE': 'Karte holen  ·  Leertaste  →  aufhören', 'EN': 'Reclaim a card  ·  Space  →  stop', 'ES': 'Recupera una carta  ·  Espacio  →  parar'},
    'tut_hint_enter_rundenende': {'DE': 'ENTER  →  Runde beenden', 'EN': 'ENTER  →  end the round', 'ES': 'INTRO  →  terminar la ronda'},
    'tut_hint_ferne_waehlen': {'DE': 'Karte wählen  ·  Leertaste  →  keine nehmen', 'EN': 'Choose a card  ·  Space  →  take none', 'ES': 'Elige una carta  ·  Espacio  →  no tomar ninguna'},
    'tut_hint_wunde_heilen': {'DE': 'Klicke die Wunde  →  auskurieren', 'EN': 'Click the Wound  →  heal it', 'ES': 'Pulsa la Herida  →  curarla'},

    # Schritt-Texte
    'tut_s0_text': {'DE': (
        "Willkommen im Tutorial!\n\n"
        "Du spielst in diesem Spiel einen Kultanführer, der nach gängiger Praxis einen möglichst großen Reichtum anhäufen will und dann abhaut, wenn es ihm zu heiß wird.\n\n"
        "Eine 70-Zimmer-Villa wäre schön, aber dein eigentliches Ziel ist es, Reliquien zu sammeln."
    ), 'EN': "Welcome to the tutorial!\n\n"
             "In this game you play a cult leader who — as is common practice — "
             "wants to amass as great a fortune as possible and then bolts when "
             "things get too hot.\n\n"
             "A 70-room villa would be nice, but your true goal is to gather "
             "Relics.", 'ES': '¡Bienvenido al tutorial!\n\nEn este juego encarnas a un líder de culto que, como suele ser costumbre, quiere amasar la mayor riqueza posible y se larga cuando la cosa se pone fea.\n\nUna villa de 70 habitaciones estaría bien, pero tu verdadera meta es reunir reliquias.'},

    # Bewusst KURZ: was die einzelnen Ressourcen können, steht im Hover-
    # Steckbrief am Kreis (res_desc_*) – hier nur die zwei Sonderrollen, die
    # man nicht erraten kann.
    'tut_s1_text': {'DE': (
        "Hier unten liegen deine 7 Ressourcen:\n\n"
        "Geld, Kultist, Vorrat, Wissen, Kontakt, Verdacht, Reliquie.\n\n"
        "Fahre mit der Maus über einen Kreis – dort steht kurz, was die "
        "Ressource ausmacht. Jede hat ihre eigene Rolle, das Nachlesen lohnt sich.\n\n"
        "Zwei fallen aus der Reihe: Reliquien sind dein Ziel – nur mit ihnen "
        "im Gepäck gewinnst du. Verdacht ist die einzige Ressource, die du "
        "NICHT haben willst."
    ), 'EN': 'Down here lie your 7 resources:\n\nFunds, Cultist, Supplies, Knowledge, Contact, Suspicion, Relic.\n\nHover over a circle with the mouse — there it says briefly what the resource can do. Each has its own role; reading up on them pays.\n\nTwo fall out of line: Relics are your goal — only with them in your baggage do you win. Suspicion is the one resource you do NOT want to have.', 'ES': 'Aquí abajo yacen tus 7 recursos:\n\nDinero, Adepto, Provisiones, Saber, Contacto, Sospecha, Reliquia.\n\nPasa el cursor sobre un círculo: ahí se dice en breve qué puede hacer ese recurso. Cada uno tiene su papel propio, y merece la pena leerlos.\n\nDos se salen de la fila: las reliquias son tu meta — solo con ellas en el equipaje vences. La Sospecha es el único recurso que NO quieres tener.'},
    'tut_s2_text': {'DE': (
        "Das ist dein Nachziehstapel.\n\n"
        "Von hier kommen Karten in die Slots."
    ), 'EN': "This is your Draw pile.\n\n"
             "From here, cards come into the slots.", 'ES': 'Este es tu montón de robo.\n\nDe aquí pasan las cartas a las casillas.'},

    'tut_s3_text': {'DE': (
        "Karten landen in den 12 Slots.\n\n"
        "Die obere Reihe füllt sich von rechts nach links, "
        "die untere dann wieder zurück nach rechts.\n\n"
        "Die zwölf Plätze sind ein Förderband: Neue Karten kommen oben rechts "
        "herein, jede schiebt alle anderen einen Platz weiter, und unten "
        "rechts fallen sie wieder heraus. Der Platz einer Karte sagt dir also, "
        "wie viel Zeit dir mit ihr noch bleibt."
    ), 'EN': "Cards land in the 12 slots.\n\nThe upper row fills from right to left, the lower one then back again to the right.\n\nThe twelve places are a conveyor belt: new cards come in at the top right, each one pushes all the others one place along, and at the bottom right they drop out again. A card's place thus tells you how much time you have left with it.", 'ES': 'Las cartas caen en las 12 casillas.\n\nLa fila superior se llena de derecha a izquierda; la inferior, de vuelta hacia la derecha.\n\nLas doce casillas son una cinta transportadora: las cartas nuevas entran arriba a la derecha, cada una empuja a todas las demás un lugar, y abajo a la derecha vuelven a caer fuera. La casilla de una carta te dice, pues, cuánto tiempo te queda con ella.'},
    'tut_s4_text': {'DE': (
        "Der Ablagestapel.\n\n"
        "Genutzte und ungenutzte Karten landen hier. "
        "Wenn der Nachziehstapel leer ist, werden alle "
        "Karten gemischt und neu aufgestapelt – "
        "das ist eine Runde.\n\n"
        "Im Tutorial kommen alle unbenutzten Karten auf "
        "den Ablagestapel."
    ), 'EN': "The Discard pile.\n\n"
             "Used and unused cards land here. When the Draw pile is empty, all "
             "cards are shuffled and stacked anew — that is one round.\n\n"
             "In the tutorial, all unused cards go to the Discard pile.", 'ES': 'El montón de descarte.\n\nLas cartas usadas y sin usar acaban aquí. Cuando el montón de robo se vacía, todas las cartas se barajan y se apilan de nuevo: eso es una ronda.\n\nEn el tutorial, todas las cartas sin usar van al montón de descarte.'},

    'tut_s_choice1_text': {'DE': (
        "Die meisten Optionen kommen als WAHLKARTEN ins Spiel.\n\n"
        "Eine Wahlkarte zeigt zwei Optionen – oben und unten, je mit ihrem "
        "Namen. Die farbigen Kreise daneben sind das EDUKT: was die jeweilige "
        "Seite kostet. Der Doppelpfeil steht für die Entweder-oder-Wahl.\n\n"
        "Du nimmst genau EINE der beiden Seiten."
    ), 'EN': "Most options enter play as CHOICE cards.\n\n"
             "A choice card shows two options — top and bottom, each with its "
             "name. The coloured circles beside them are the Reagent: what each "
             "side costs. The double arrow stands for the either-or pick.\n\n"
             "You take exactly ONE of the two sides.", 'ES': 'La mayoría de las opciones entran en juego como CARTAS DE ELECCIÓN.\n\nUna carta de elección muestra dos opciones: arriba y abajo, cada una con su nombre. Los círculos de color a su lado son el REACTIVO: lo que cuesta cada lado. La doble flecha representa la elección de uno u otro.\n\nTomas exactamente UNO de los dos lados.'},

    'tut_s_choice2_text': {'DE': (
        "Jetzt du: Klicke die obere ODER die untere Hälfte an.\n\n"
        "Die Wahlkarte zerspringt, und die gewählte Option erscheint an ihrer "
        "Stelle – jetzt mit ihren vollen Werten (Edukt oben, Produkt unten)."
    ), 'EN': "Your turn: click the upper OR the lower half.\n\n"
             "The choice card shatters and the chosen option appears in its "
             "place — now with its full values (Reagent on top, Product below).",
       'ES': 'Ahora tú: pulsa la mitad superior O la inferior.\n\nLa carta de elección se rompe y la opción elegida aparece en su lugar, ahora con sus valores completos (Reactivo arriba, Producto abajo).'},

    'tut_s5_text': {'DE': (
        "Drücke LEERTASTE, um Karten zu ziehen.\n\n"
        "Ziehe weiter, bis die letzte Karte des Stapels – "
        "der Schließer – auftaucht."
    ), 'EN': "Press SPACE to draw cards.\n\n"
             "Keep drawing until the last card of the pile — the Warden — "
             "appears.", 'ES': 'Pulsa ESPACIO para robar cartas.\n\nSigue robando hasta que aparezca la última carta del montón: el Carcelero.'},

    'tut_s6_text': {'DE': (
        "Drücke ENTER, um die Runde sofort zu beenden, anstatt zu warten, bis der Schließer von selbst die Ablage erreicht.\n\n"
        "Der Schließer wandert zur Ablage, der Stapel "
        "wird gemischt und du ziehst neu.\n\n"
        "Das vorzeitige Beenden einer Runde hat den Vorteil, dass bestimmte negative Karten womöglich noch nicht aufgetaucht sind, aber dazu kommen wir später."
    ), 'EN': "Press ENTER to end the round at once, instead of waiting until the "
             "Warden reaches the Discard on its own.\n\n"
             "The Warden travels to the Discard, the pile is shuffled and you "
             "draw anew.\n\n"
             "Ending a round early has the advantage that certain harmful cards "
             "may not have appeared yet — but we'll come to that later.", 'ES': 'Pulsa INTRO para terminar la ronda al instante, en vez de esperar a que el Carcelero llegue al descarte por sí solo.\n\nEl Carcelero pasa al descarte, el montón se baraja y robas de nuevo.\n\nTerminar una ronda antes de tiempo tiene la ventaja de que ciertas cartas dañinas quizá aún no hayan aparecido, pero a eso llegaremos más tarde.'},

    'tut_s7_text': {'DE': (
        "Optionskarten zeigen oben Edukte (die Ausgabe) "
        "und unten Produkte (die Einnahme).\n\n"
        "Klicke eine Optionskarte an, um sie auszuwählen!"
    ), 'EN': "Option cards show Reagents up top (what you spend) and Products "
             "below (what you gain).\n\n"
             "Click an option card to select it!", 'ES': 'Las cartas de opción muestran arriba los Reactivos (lo que gastas) y abajo los Productos (lo que ganas).\n\n¡Pulsa una carta de opción para seleccionarla!'},

    'tut_s8_text': {'DE': (
        "Du hast eine Karte ausgewählt.\n\n"
        "Drücke LEERTASTE, um den Zug zu bestätigen. "
        "Mehrere Karten können gleichzeitig ausgewählt "
        "werden, bevor du bestätigst."
    ), 'EN': "You have selected a card.\n\n"
             "Press SPACE to confirm the turn. Several cards can be selected "
             "at once before you confirm.", 'ES': 'Has seleccionado una carta.\n\nPulsa ESPACIO para confirmar la jugada. Pueden seleccionarse varias cartas a la vez antes de confirmar.'},

    'tut_s9_text': {'DE': (
        "Gut! Jetzt bist du dran.\n\n"
        "Sammle Reliquien – das ist dein Ziel.\n\n"
        "Ziel für Teil 1: 2 Reliquien."
    ), 'EN': "Good! Now it's your turn.\n\n"
             "Gather Relics — that is your goal.\n\n"
             "Goal for Part 1: 2 Relics.", 'ES': '¡Bien! Ahora te toca a ti.\n\nReúne reliquias: esa es tu meta.\n\nMeta de la Parte 1: 2 reliquias.'},

    'tut_s11_text': {'DE': (
        "Grundlagen abgeschlossen!\n\n"
        "Du kennst jetzt die Grundlagen: Karten ziehen, "
        "Optionen nutzen, eine Runde abschließen.\n\n"
        "Als Nächstes sehen wir uns eine einzelne Karte genau an. Sie sagt dir "
        "weit mehr, als du bisher von ihr abgelesen hast – und wer sie lesen "
        "kann, braucht den Rest kaum noch erklärt."
    ), 'EN': 'Basics complete!\n\nYou now know the basics: drawing cards, using options, finishing a round.\n\nNext we shall look closely at a single card. It tells you far more than you have read off it so far — and whoever can read it hardly needs the rest explained.', 'ES': '¡Fundamentos completados!\n\nYa conoces los fundamentos: robar cartas, usar opciones, completar una ronda.\n\nActo seguido examinaremos de cerca una sola carta. Te dice mucho más de lo que hasta ahora le has leído, y quien sabe leerla apenas necesita que le expliquen el resto.'},
    # ── Kapitel 2: Kartenkunde ───────────────────────────────────────────────
    # Reihenfolge = Schrittreihenfolge in tutorial._build_steps.
    'tut_kk_intro_text': {'DE': (
        "Kartenkunde.\n\n"
        "Jede Karte im Spiel beantwortet dieselben vier Fragen:\n\n"
        "• Was kostet sie?  →  oben\n"
        "• Was bringt sie?  →  unten\n"
        "• Was setzt sie voraus?  →  auf der Mittellinie\n"
        "• Wohin geht sie danach?  →  in den beiden unteren Ecken\n\n"
        "Hier liegt eine ganz gewöhnliche Option. Gehen wir sie durch."
    ), 'EN': 'Reading the Cards.\n\nEvery card in the game answers the same four questions:\n\n• What does it cost?  →  top\n• What does it yield?  →  bottom\n• What does it require?  →  on the centre line\n• Where does it go afterwards?  →  in the two lower corners\n\nHere lies a perfectly ordinary option. Let us go through it.', 'ES': 'Lectura de cartas.\n\nToda carta del juego responde a las mismas cuatro preguntas:\n\n• ¿Qué cuesta?  →  arriba\n• ¿Qué aporta?  →  abajo\n• ¿Qué exige?  →  en la línea central\n• ¿Adónde va después?  →  en las dos esquinas inferiores\n\nAquí yace una opción del todo corriente. Repasémosla.'},

    'tut_kk_edukt_text': {'DE': (
        "Oben das EDUKT: was die Karte kostet. Unten das PRODUKT: was sie "
        "einbringt.\n\n"
        "Jeder Kreis ist eine Ressource – die Farbe sagt welche, die Zahl wie "
        "viel. Diese Karte nimmt 2 Geld und gibt dafür 2 Kultisten und "
        "2 Wissen.\n\n"
        "Kannst du das Edukt gerade nicht bezahlen, liegt die Karte gedämpft "
        "da und lässt sich nicht anklicken."
    ), 'EN': 'Up top the REAGENT: what the card costs. Below the PRODUCT: what it brings in.\n\nEvery circle is a resource — the colour says which, the number how much. This card takes 2 Funds and gives 2 Cultists and 2 Knowledge in return.\n\nIf you cannot pay the Reagent just now, the card lies there dimmed and cannot be clicked.', 'ES': 'Arriba, el REACTIVO: lo que cuesta la carta. Abajo, el PRODUCTO: lo que reporta.\n\nCada círculo es un recurso: el color dice cuál, y la cifra, cuánto. Esta carta toma 2 de Dinero y entrega a cambio 2 Adeptos y 2 de Saber.\n\nSi de momento no puedes pagar el Reactivo, la carta yace atenuada y no se deja pulsar.'},

    'tut_kk_recyc_text': {'DE': (
        "Manche Kreise tragen ein kleines Kartensymbol. Dann fließt die "
        "Ressource nicht sofort, sondern als KARTE über den Ablagestapel.\n\n"
        "Links im Edukt: du legst sie hin, statt sie zu verlieren – sie "
        "kommt mit der nächsten Runde zu dir zurück. Deshalb ist so ein "
        "Preis viel milder als er aussieht.\n\n"
        "Rechts im Produkt: du bekommst die Ressource nicht sofort, sondern "
        "musst warten, bis die Karte einmal durchgelaufen ist."
    ), 'EN': 'Some circles bear a small card symbol. Then the resource does not flow at once, but as a CARD by way of the Discard pile.\n\nOn the left, in the Reagent: you lay it down instead of losing it — it comes back to you with the next round. That is why such a price is far milder than it looks.\n\nOn the right, in the Product: you do not receive the resource at once, but must wait until the card has run through one full circuit.', 'ES': 'Algunos círculos llevan un pequeño símbolo de carta. Entonces el recurso no fluye al instante, sino como CARTA a través del montón de descarte.\n\nA la izquierda, en el Reactivo: la depositas en vez de perderla; vuelve a ti con la siguiente ronda. Por eso semejante precio es mucho más benigno de lo que aparenta.\n\nA la derecha, en el Producto: no recibes el recurso al instante, sino que has de esperar a que la carta haya dado una vuelta entera.'},

    'tut_kk_mittellinie_text': {'DE': (
        "Auf der Mittellinie stehen kleinere Kreise – das sind "
        "VORAUSSETZUNGEN, kein Preis.\n\n"
        "Diese Karte verlangt 3 Wissen. Du musst sie besitzen; abgezogen wird "
        "dir nichts. Du hast gerade nur 1, deshalb ist der Ring rot und die "
        "Karte gesperrt."
    ), 'EN': 'On the centre line sit smaller circles — those are REQUIREMENTS, not a price.\n\nThis card demands 3 Knowledge. You must possess it; nothing is deducted from you. Right now you have only 1, and so the ring is red and the card locked.\n\nRemember: being able to afford a thing and being allowed to use it are two different matters.', 'ES': 'En la línea central se asientan círculos más pequeños: son REQUISITOS, no un precio.\n\nEsta carta exige 3 de Saber. Debes poseerlo; no se te descuenta nada. Ahora mismo solo tienes 1, y por eso el anillo está rojo y la carta, bloqueada.\n\nRecuerda: poder costear algo y tener derecho a usarlo son dos cosas distintas.'},

    'tut_kk_wissen_text': {'DE': (
        "Jetzt hast du 5 Wissen – der Ring ist zu, die Karte frei.\n\n"
        "Wissen solltest du als Voraussetzung sehen, nicht als Währung: du hältst es, "
        "du gibst es fast nie aus. Es öffnet dir außerdem die obere "
        "Kartenreihe.\n\n"
        "Dafür ist es das Einzige, was von selbst verfällt: Der Schließer "
        "frisst am Rundenende die Hälfte deines Wissens. Eine Stufe zu "
        "halten heißt also, ständig nachzulegen."
    ), 'EN': 'Now you have 5 Knowledge — the ring is closed, the card free.\n\nThat is why Knowledge is no currency but a LEVEL: you hold it, you hardly ever spend it. It also opens the upper row of cards to you.\n\nIn return it is the only thing that decays of itself: at the end of the round the Warden eats half of your Knowledge. To hold a level therefore means to keep topping it up.', 'ES': 'Ahora tienes 5 de Saber: el anillo se cierra y la carta queda libre.\n\nPor eso el Saber no es moneda, sino NIVEL: lo mantienes, casi nunca lo gastas. Además te abre la fila superior de cartas.\n\nA cambio, es lo único que se echa a perder por sí solo: al final de la ronda, el Carcelero devora la mitad de tu Saber. Mantener un nivel significa, pues, reponerlo sin descanso.'},

    'tut_kk_ausgaenge_text': {'DE': (
        "Die beiden Ecken unten sagen dir, wohin die Karte geht.\n\n"
        "Links: wenn du sie BENUTZT. Rechts: wenn sie ungenutzt hinten "
        "herausgeschoben wird.\n\n"
        "/  →  Ablagestapel – sie kommt beim Mischen zurück\n"
        "\\  →  Archiv – raus aus deinem Deck (Archiv wird noch erklärt)\n"
        "X  →  zerstört – für immer weg\n"
        "—  →  ersetzt – sie verwandelt sich direkt in eine andere Karte\n\n"
        "Die drei Karten hier: eine gewöhnliche Option (benutzt zur Ablage, "
        "ungenutzt ins Archiv), eine Umlaufkarte (immer zur Ablage, sie "
        "wartet geduldig) und eine einmalige (so oder so zerstört). Das "
        "vierte Symbol siehst du gleich noch."
    ), 'EN': 'The two corners at the bottom tell you where the card goes.\n\nLeft: when you USE it. Right: when it is pushed out unused at the back.\n\n/  →  Discard pile – it returns with the next shuffle\n\\  →  Archive – out of your deck\nX  →  destroyed – gone for ever\n—  →  replaced – it turns into another card\n\nThe three cards here: an ordinary option (used to the Discard, unused to the Archive), a recurring card (always to the Discard, it waits patiently) and a one-use card (destroyed either way). The fourth symbol you will see in a moment.', 'ES': 'Las dos esquinas de abajo te dicen adónde va la carta.\n\nIzquierda: cuando la USAS. Derecha: cuando sale empujada sin usar por detrás.\n\n/  →  montón de descarte – vuelve con la siguiente barajada\n\\  →  Archivo – fuera de tu mazo\nX  →  destruida – perdida para siempre\n—  →  reemplazada – se transforma en otra carta\n\nLas tres cartas de aquí: una opción corriente (usada, al descarte; sin usar, al Archivo), una carta recurrente (siempre al descarte, espera con paciencia) y una de un solo uso (destruida en ambos casos). El cuarto símbolo lo verás enseguida.'},

    'tut_kk_chips_text': {'DE': (
        "Die farbigen Bänder oben auf der Karte sind CHIPS. Sie nennen alles, "
        "was sich nicht in Zahlen ausdrücken lässt:\n\n"
        "• PASSIV  →  nicht anklickbar\n"
        "• RESSOURCE  →  gibt ihre Ressource bei der Ablage\n"
        "• TÖDLICH  →  erreicht sie ungenutzt die Ablage, verlierst du\n"
        "• … und viele mehr.\n\n"
        "Du musst dir keinen davon merken: Fahre mit der Maus über einen "
        "Chip, dann steht die Erklärung da."
    ), 'EN': 'The coloured bands atop the card are CHIPS. They name everything that cannot be put in numbers:\n\n• PASSIVE  →  not clickable\n• RESOURCE  →  gives its resource on reaching the Discard\n• LETHAL  →  if it reaches the Discard unused, you lose\n• … and many more.\n\nYou need memorise none of them: hover over a chip and the explanation is there.', 'ES': 'Las bandas de color en lo alto de la carta son los DISTINTIVOS. Nombran todo aquello que no se deja poner en cifras:\n\n• PASIVA  →  no se puede pulsar\n• RECURSO  →  entrega su recurso al llegar al descarte\n• MORTAL  →  si llega sin usar al descarte, pierdes\n• … y muchos más.\n\nNo hace falta que memorices ninguno: pasa el cursor sobre un distintivo y ahí estará la explicación.'},

    'tut_kk_zuege_text': {'DE': (
        "Normalerweise kostet dich eine Karte keine Zeit: Du darfst mehrere "
        "auswählen und alle mit einer Leertaste zusammen bestätigen.\n\n"
        "Bei dieser hier steht unten „3 Züge\". Solche Karten nutzt du allein – "
        "und beim Bestätigen rückt das Förderband gleich dreimal vor.\n\n"
        "Zeit ist damit eine eigene Währung. Manche Karten kosten dich nichts "
        "als sie."
    ), 'EN': 'Normally a card costs you no time: you may select several and confirm them all together with one press of Space.\n\nThis one says "3 turns" at the bottom. Such cards you use alone — and on confirming, the conveyor belt advances three times at once.\n\nTime is thus a currency of its own. Some cards cost you nothing but that.', 'ES': 'Normalmente una carta no te cuesta tiempo: puedes seleccionar varias y confirmarlas todas juntas con un toque de Espacio.\n\nEsta de aquí pone abajo «3 turnos». Tales cartas se usan a solas, y al confirmar la cinta transportadora avanza tres veces de golpe.\n\nEl tiempo es, pues, una moneda propia. Algunas cartas no te cuestan otra cosa.'},

    'tut_kk_effekte_text': {'DE': (
        "Unten auf der Karte stehen ihre EFFEKTE in Worten – alles, was über "
        "Edukt und Produkt hinausgeht: Folgekarten, Gefahren, Züge.\n\n"
        "Diese Operation legt nach ihrer Nutzung eine von zwei Folgekarten "
        "nach, du wählst welche.\n\n"
        "Und jeder Kartenname darin ist anfassbar: Fahre mit der Maus "
        "darüber, und die genannte Karte hängt sich zum Ansehen an diese hier "
        "an. Steht auf jener wieder ein Name, geht es weiter – so siehst du "
        "eine ganze Kette voraus, bevor du dich entscheidest."
    ), 'EN': 'At the foot of the card its EFFECTS are set down in words — everything that goes beyond Reagent and Product: follow-up cards, perils, turns.\n\nThis Scheme lays down one of two follow-up cards after being used; you choose which.\n\nAnd every card name in there can be touched: hover over it and the named card attaches itself to this one for inspection. If that one names another in its turn, it goes on — so you see a whole chain ahead before you decide.', 'ES': 'Al pie de la carta figuran sus EFECTOS en palabras: todo cuanto va más allá del Reactivo y el Producto — cartas sucesoras, peligros, turnos.\n\nEste Ardid, tras su uso, deja una de dos cartas sucesoras; tú eliges cuál.\n\nY todo nombre de carta que allí aparezca se puede palpar: pasa el cursor por encima y la carta nombrada se engancha a esta para que la veas. Si en aquella figura otro nombre, la cosa continúa: así ves toda una cadena por adelantado, antes de decidirte.'},

    'tut_kk_dual_text': {'DE': (
        "Zwei Ressourcen in einem Kreis – eine DOPPELRESSOURCE. Beim "
        "Bestätigen fragt dich ein Fenster, wie du die Menge auf die beiden "
        "aufteilst. Links: 5 Einheiten, frei aus Geld und Kontakt.\n\n"
        "Rechts steht statt einer Ressource eine SCHWELLE (das blasse Blau). "
        "Was du darauf legst, musst du nur besitzen – abgezogen wird es "
        "nicht. Ein Angebot für alle, die ihr Wissen ohnehin hochhalten."
    ), 'EN': 'Two resources in one circle — a DUAL RESOURCE. On confirming, a window asks you how you split the amount between the two. On the left: 5 units, freely from Funds and Contact.\n\nOn the right, in place of a resource, stands a THRESHOLD (the pale blue). What you lay upon it you need only possess — it is not deducted. An offer for all who keep their Knowledge high anyway.', 'ES': 'Dos recursos en un mismo círculo: un RECURSO DOBLE. Al confirmar, una ventana te pregunta cómo repartes la cantidad entre ambos. A la izquierda: 5 unidades, libremente de Dinero y Contacto.\n\nA la derecha, en lugar de un recurso, hay un UMBRAL (el azul pálido). Lo que pongas sobre él solo debes poseerlo: no se te descuenta. Una oferta para cuantos mantienen alto su Saber de todos modos.'},

    'tut_kk_tausch_text': {'DE': (
        "In der Lücke zwischen den Reihen sitzen sechs Griffe. Für {k} Kontakte "
        "tauscht ein Griff das senkrechte Kartenpaar seiner Spalte – so viele "
        "Punkte, wie am Griff kleben.\n\n"
        "Die Spalte entscheidet, wie groß der Zeitsprung ist: ganz rechts "
        "sind es 11 Schritte – die untere Karte, die schon fast heraus wäre, "
        "bekommt fast einen ganzen Umlauf geschenkt. Ganz links ist es "
        "1 Schritt.\n\n"
        "Der stärkste Griff ist zugleich der blindeste: oben rechts liegen "
        "die Karten meist noch verdeckt. Du hast genau {k} Kontakte – probier "
        "einen Griff aus."
    ), 'EN': 'In the gap between the rows sit six handles. For {k} Contacts a handle swaps the vertical pair of cards in its column — as many points as cling to the handle.\n\nThe column decides how great the leap in time is: at the far right it is 11 steps — the lower card, all but out already, is granted almost a whole circuit. At the far left it is 1 step.\n\nThe strongest handle is at the same time the blindest: at the top right the cards mostly still lie face-down. You have exactly {k} Contacts — try a handle out.', 'ES': 'En el hueco entre las filas se asientan seis asas. Por {k} Contactos, un asa intercambia el par vertical de cartas de su columna: tantos puntos como lleve pegados el asa.\n\nLa columna decide cuán grande es el salto en el tiempo: en el extremo derecho son 11 pasos — a la carta de abajo, que ya casi estaba fuera, se le regala casi una vuelta entera. En el extremo izquierdo es 1 paso.\n\nEl asa más poderosa es a la vez la más ciega: arriba a la derecha las cartas suelen yacer aún boca abajo. Tienes exactamente {k} Contactos: prueba un asa.'},

    'tut_kk_job_text': {'DE': (
        "Zum Schluss die Karte, mit der jede Partie beginnt: „Mein täglich "
        "Brot?\" liegt garantiert in deinem Startdeck.\n\n"
        "Sie kostet nichts und bringt nichts – bis du sie anklickst und einen "
        "Beruf wählst. Der ersetzt sie dann an Ort und Stelle: Das ist das "
        "vierte Ausgangssymbol, das ERSETZT.\n\n"
        "Berufe verlangen keine Ressourcen, sondern nur Züge. Sie sind dein "
        "Boden, wenn dir sonst nichts bleibt.\n\n"
        "Klicke die Karte an und bestätige mit der Leertaste – dann darfst du "
        "wählen."
    ), 'EN': 'Last of all the card with which every game begins: "My Daily Bread?" is guaranteed to lie in your starting deck.\n\nIt costs nothing and brings nothing — until you click it and choose a trade. That trade then replaces it on the spot: this is the fourth exit symbol, REPLACED.\n\nTrades demand no resources, only turns. They are your floor when nothing else is left to you.\n\nClick the card and confirm with Space — then you may choose.', 'ES': 'Por último, la carta con que empieza toda partida: «¿Mi pan de cada día?» está garantizada en tu mazo inicial.\n\nNo cuesta nada ni aporta nada, hasta que la pulsas y eliges un oficio. Este la reemplaza allí mismo: ese es el cuarto símbolo de salida, REEMPLAZADA.\n\nLos oficios no exigen recursos, sino solo turnos. Son tu suelo cuando no te queda ninguna otra cosa.\n\nPulsa la carta y confirma con Espacio: entonces podrás elegir.'},

    'tut_kk_ende_text': {'DE': (
        "Kartenkunde abgeschlossen!\n\n"
        "Du kannst jetzt jede Karte des Spiels lesen: Kosten, Ertrag, "
        "Voraussetzung, Ausgänge, Chips, Effekte.\n\n"
        "Weiter zu den Stapeln neben dem Spielfeld – und zu dem, was mit "
        "Karten geschieht, die du liegen lässt."
    ), 'EN': 'Reading the Cards complete!\n\nYou can now read every card in the game: cost, yield, requirement, exits, chips, effects.\n\nOn to the piles beside the playing field — and to what becomes of the cards you leave lying.', 'ES': '¡Lectura de cartas completada!\n\nYa sabes leer cualquier carta del juego: coste, rendimiento, requisito, salidas, distintivos, efectos.\n\nSigamos con los montones que hay junto al tablero, y con lo que ocurre a las cartas que dejas ahí.'},

    'tut_s12_text': {'DE': (
        "Wir bauen das Spielfeld kurz neu auf, um die "
        "nächsten Mechaniken zu zeigen."
    ), 'EN': "We'll briefly rebuild the playing field to show the next "
             "mechanics.", 'ES': 'Reconstruimos un momento el tablero para mostrar las siguientes mecánicas.'},

    'tut_s13_text': {'DE': (
        "Karten mit grünem Hintergrund sind Ressourcenkarten. "
        "Sie sind passiv – du kannst sie nicht anklicken.\n\n"
        "Sobald sie den Ablagestapel erreichen, geben sie "
        "automatisch ihre Ressource und verschwinden.\n\n"
        "Schau – eine normale Kultist-Karte kommt herein. "
        "Sie ist 1 Kultist wert."
    ), 'EN': "Cards with a green background are resource cards. They are "
             "passive — you cannot click them.\n\n"
             "As soon as they reach the Discard pile, they give their resource "
             "automatically and vanish.\n\n"
             "Look — an ordinary Cultist card comes in. It is worth 1 Cultist.", 'ES': 'Las cartas con fondo verde son cartas de recurso. Son pasivas: no puedes pulsarlas.\n\nEn cuanto llegan al montón de descarte, entregan su recurso automáticamente y desaparecen.\n\nMira: entra una carta de Adepto normal. Vale 1 Adepto.'},

    # Der frühere Flag-Schritt (tut_s14_text) ist entfallen: Chips erklärt
    # jetzt die Kartenkunde (tut_kk_chips_text), und zwar am vollständigen
    # Chip-Bestand statt an einer veralteten Dreierliste.

    'tut_s15_text': {'DE': (
        "Hier kommt eine weitere Ressourcenkarte: ∞×4 Kultist.\n\n"
        "Wichtig: Ressourcenkarten können verschiedene Wertigkeiten haben. "
        "Die Zahl hinter dem ×-Symbol zeigt, wie viele Einheiten sie pro "
        "Ablage-Ankunft geben – diese hier liefert also 4 Kultisten "
        "auf einmal.\n\n"
        "Das ∞-Zeichen bedeutet: die Karte verschwindet bei der Ablage "
        "nicht, sondern liegt in der nächsten Runde wieder im Stapel.\n\n"
        "Beim Mischen werden gleichartige ∞-Karten gebündelt."
    ), 'EN': "Here comes another resource card: ∞×4 Cultist.\n\n"
             "Important: resource cards can have different values. The number "
             "after the ×-symbol shows how many units they give per arrival at "
             "the Discard — so this one delivers 4 Cultists at once.\n\n"
             "The ∞ sign means: the card does not vanish on discard, but lies "
             "in the pile again next round.\n\n"
             "When shuffling, matching ∞ cards are bundled.", 'ES': 'Aquí llega otra carta de recurso: ∞×4 Adepto.\n\nImportante: las cartas de recurso pueden tener distintos valores. El número tras el símbolo × indica cuántas unidades entregan en cada llegada al descarte; esta, pues, aporta 4 Adeptos de golpe.\n\nEl signo ∞ significa que la carta no desaparece al descartarse, sino que vuelve a estar en el montón en la ronda siguiente.\n\nAl barajar, las cartas ∞ del mismo tipo se agrupan.'},

    'tut_s16_text': {'DE': (
        "Schau – hier kommt ein neuer Stapel: die Ferne Zukunft.\n\n"
        "Auf ihm liegen Karten, die noch nicht in deinem Deck sind.\n\n"
        "Am Ende jeder Runde werden dir daraus zehn Karten "
        "vorgelegt. Jede, die du dir ins Deck holst, kostet "
        "zwei andere: die wandern ins Archiv.\n\n"
        "Vorher darfst du reinschauen: Mit Kultisten siehst du "
        "die zehn Karten schon jetzt und darfst neu mischen, "
        "wenn dir nichts gefällt. Die Kultisten bekommst du in "
        "der nächsten Runde zurück, du gehst sie nur temporär los."
    ), 'EN': 'Look — here comes a new pile: the Distant Future.\n\nUpon it lie cards not yet in your deck.\n\nAt the end of every round, ten of them are laid before you. Every one you fetch into your deck costs two others: those wander into the Archive.\n\nBeforehand you may take a look: with Cultists you see the ten cards already now, and may reshuffle if none of them please you. You get the Cultists back next round; you part with them only for a while.', 'ES': 'Mira: aquí llega un montón nuevo, el Futuro Lejano.\n\nEn él reposan cartas que aún no están en tu mazo.\n\nAl final de cada ronda se te presentan diez de ellas. Cada una que te lleves al mazo cuesta otras dos: esas se marchan al Archivo.\n\nAntes puedes echar un vistazo: con Adeptos ves ya las diez cartas y puedes volver a barajar si ninguna te gusta. Los Adeptos los recuperas en la ronda siguiente; solo te desprendes de ellos un tiempo.'},
    'tut_s17_text': {'DE': (
        "Der Blick kostet 5 Kultisten. Drin darfst du dann für je 3 weitere "
        "Kultisten eine der Karten sofort an dich nehmen – du musst also nicht "
        "bis zum Rundenende warten.\n\n"
        "Im Moment hast du keine, aber auf dem Spielfeld liegen deine beiden "
        "Kultist-Ressourcenkarten (Wert 1 + ∞×4). Sobald sie den Ablagestapel "
        "erreichen, geben sie zusammen genug.\n\n"
        "Drücke also Leertaste, um die Karten weiterzuschieben, "
        "bis sie rechts hinausfallen und Kultisten liefern."
    ), 'EN': 'The glimpse costs 5 Cultists. Once inside, for 3 further Cultists each you may take one of the cards to yourself at once — so you need not wait for the end of the round.\n\nAt the moment you have none, but on the field lie your two Cultist resource cards (value 1 + ∞×4). Once they reach the Discard pile, together they give enough.\n\nSo press Space to push the cards along until they fall out to the right and deliver Cultists.', 'ES': 'La ojeada cuesta 5 Adeptos. Ya dentro, por otros 3 Adeptos cada una puedes quedarte al instante con una de las cartas: no hace falta esperar al final de la ronda.\n\nAhora mismo no tienes ninguno, pero en el tablero están tus dos cartas de recurso de Adepto (valor 1 + ∞×4). En cuanto lleguen al montón de descarte, juntas darán suficiente.\n\nAsí que pulsa Espacio para empujar las cartas hasta que caigan por la derecha y entreguen Adeptos.'},
    'tut_s18_text': {'DE': (
        "Klicke auf die Ferne Zukunft, sobald du 5 Kultisten "
        "hast.\n\n"
        "Falls noch nicht genug: drücke weiter Leertaste, um "
        "Karten durchs Spielfeld zu schieben."
    ), 'EN': 'Click the Distant Future once you have 5 Cultists.\n\nIf not enough yet: keep pressing Space to push cards across the field.', 'ES': 'Pulsa el Futuro Lejano en cuanto tengas 5 Adeptos.\n\nSi aún no bastan: sigue pulsando Espacio para empujar cartas por el tablero.'},
    'tut_s19_text': {'DE': (
        "Das sind die zehn Karten, die dir am Ende dieser "
        "Runde zur Wahl vorgelegt werden.\n\n"
        "Für je 3 Kultisten kannst du eine davon sofort ziehen, so oft du "
        "willst. (Deine sind gerade alle weg – im richtigen Spiel hättest "
        "du hier noch welche.)\n\n"
        "'Neu mischen' wirft das ganze Blatt weg und lässt am Rundenende zehn "
        "andere Karten kommen. Achtung: blind – was du dir eingehandelt hast, "
        "siehst du erst dann.\n\n"
        "'So lassen' schließt den Blick ohne Änderung."
    ), 'EN': "These are the ten cards that will be laid before you at the end of this round.\n\nFor 3 Cultists each you can draw one of them at once, as often as you like. (Yours are all gone just now — in the real game you would still have some here.)\n\n'Reshuffle' throws the whole hand away and lets ten different cards come at the end of the round. Mind you: blind — what you have brought upon yourself you will not see until then.\n\n'Leave as is' closes the view without any change.", 'ES': 'Estas son las diez cartas que se te presentarán a elegir al final de esta ronda.\n\nPor 3 Adeptos cada una puedes robar una de ellas al instante, cuantas veces quieras. (Los tuyos se han ido ya; en la partida de verdad aún te quedarían algunos aquí.)\n\n«Volver a barajar» tira la mano entera y hace venir diez cartas distintas al final de la ronda. Atención: a ciegas; lo que te hayas buscado no lo verás hasta entonces.\n\n«Dejarlo así» cierra la ojeada sin cambio alguno.'},
    'tut_s20_text': {'DE': (
        "Deine 5 Kultisten kommen mit der nächsten Runde zurück.\n\n"
        "Schau auf dem Ablagestapel: dort liegt jetzt eine "
        "\"Kultist ×5\"-Karte. Wenn sie wieder durchläuft, "
        "bekommst du die 5 Kultisten zurück."
    ), 'EN': "Your 5 Cultists come back with the next round.\n\n"
             "Look at the Discard pile: a \"Cultist ×5\" card now lies there. "
             "When it passes through again, you get the 5 Cultists back.", 'ES': 'Tus 5 Adeptos vuelven con la siguiente ronda.\n\nMira el montón de descarte: ahí hay ahora una carta "Adepto ×5". Cuando pase de nuevo, recuperarás los 5 Adeptos.'},

    'tut_s21_text': {'DE': (
        "Hier kommt das Archiv.\n\n"
        "Schiebst du eine normale Optionskarte ungenutzt aus "
        "deinen Slots, landet sie nicht auf der Ablage, "
        "sondern hier – und ist damit erstmal aus deinem "
        "Deck verschwunden. Wenn du Optionen nicht pflegst, "
        "schrumpfen mit der Zeit deine Möglichkeiten."
    ), 'EN': 'Here comes the Archive.\n\nIf you push an ordinary option card out of your slots unused, it does not land on the Discard but here — and is thus gone from your deck for now. If you do not tend your options, your possibilities shrink over time.', 'ES': 'Aquí llega el Archivo.\n\nSi empujas una carta de opción normal fuera de tus casillas sin usarla, no acaba en el descarte, sino aquí, y queda así, de momento, fuera de tu mazo. Si no cuidas tus opciones, con el tiempo menguan tus posibilidades.'},
    'tut_s22_text': {'DE': (
        "Für 1 Kontakt siehst du die obersten 5 Karten des "
        "Archivs – und kannst sie zurückholen. Aber das Archiv "
        "gibt nichts umsonst her: für jede Karte, die du "
        "heraufholst, zerfallen andere.\n\n"
        "Wie viele, sagt dir die Leiste über den Karten. Du musst sie nicht "
        "auswendig können – sie steht dort, solange du wählst."
    ), 'EN': 'For 1 Contact you see the topmost 5 cards of the Archive — and can fetch them back. But the Archive gives nothing away for free: for every card you bring up, others crumble.\n\nHow many, the ladder above the cards will tell you. You need not learn it by heart — it stands there as long as you are choosing.', 'ES': 'Por 1 Contacto ves las 5 cartas más altas del Archivo, y puedes recuperarlas. Pero el Archivo no da nada de balde: por cada carta que subas, otras se deshacen.\n\nCuántas, te lo dice la escalera sobre las cartas. No hace falta que te la aprendas de memoria: ahí queda mientras eliges.'},
    'tut_archiv_demo_text': {'DE': (
        "Probieren wir es aus. Ich habe fünf verworfene Optionen ins Archiv "
        "gelegt und dir 1 Kontakt zugesteckt.\n\n"
        "Klicke auf das Archiv."
    ), 'EN': 'Let us try it out. I have laid five discarded options into the Archive and slipped you 1 Contact.\n\nClick on the Archive.', 'ES': 'Probémoslo. He metido cinco opciones desechadas en el Archivo y te he deslizado 1 Contacto.\n\nPulsa en el Archivo.'},

    'tut_archiv_overlay_text': {'DE': (
        "Das sind die obersten fünf Karten des Archivs.\n\n"
        "Oben steht der ganze Ablauf; der leuchtende Schritt ist der, an dem "
        "du gerade stehst. Probier ihn einmal durch.\n\n"
        "Leertaste bricht ab. Kostenlos war dann trotzdem nichts: der Kontakt "
        "ist weg."
    ), 'EN': 'These are the topmost five cards of the Archive.\n\nAbove stands the whole course of it; the glowing step is the one you are on. Try it through once.\n\nSpace breaks it off. Free it was not, all the same: the Contact is gone.', 'ES': 'Estas son las cinco cartas más altas del Archivo.\n\nArriba está todo el recorrido; el paso que brilla es aquel en el que te encuentras. Pruébalo una vez de principio a fin.\n\nEspacio lo interrumpe. Gratis no ha sido, con todo: el Contacto se ha ido.'},

    'tut_ferne_wahl_intro_text': {'DE': (
        "Fehlt noch die andere Hälfte der Fernen Zukunft: Der bezahlte Blick "
        "war nur die Vorschau – die eigentliche Wahl kommt von selbst, am "
        "Ende jeder Runde.\n\n"
        "Beenden wir also die Runde: Drücke ENTER."
    ), 'EN': 'The other half of the Distant Future is still missing: the paid glimpse was only the preview — the choice proper comes of itself, at the end of every round.\n\nSo let us end the round: press ENTER.', 'ES': 'Falta aún la otra mitad del Futuro Lejano: la ojeada pagada era solo el anticipo; la elección propiamente dicha llega por sí sola, al final de cada ronda.\n\nTerminemos, pues, la ronda: pulsa INTRO.'},

    'tut_ferne_wahl_overlay_text': {'DE': (
        "Zehn Karten aus der Fernen Zukunft, und du darfst zugreifen.\n\n"
        "Der erste Griff ist frei; jeder weitere kostet mehr Karten, die du "
        "selbst zur Zerstörung bestimmst. Die Leiste oben zeigt dir die ganze "
        "Kette und wo du gerade stehst.\n\n"
        "Du musst nichts nehmen – Leertaste beendet die Auswahl. Was liegen "
        "bleibt, geht zurück in die Ferne Zukunft."
    ), 'EN': 'Ten cards out of the Distant Future, and you may help yourself.\n\nThe first grasp is free; every further one costs more cards, which you appoint for destruction yourself. The ladder above shows you the whole chain and where you now stand.\n\nYou need take nothing — Space ends the selection. Whatever is left lying goes back into the Distant Future.', 'ES': 'Diez cartas del Futuro Lejano, y puedes servirte.\n\nLa primera toma es libre; cada una más cuesta más cartas, que tú mismo señalas para la destrucción. La escalera de arriba te muestra toda la cadena y dónde te encuentras.\n\nNo estás obligado a tomar nada: Espacio termina la selección. Lo que quede ahí vuelve al Futuro Lejano.'},

    'tut_s23_text': {'DE': (
        "Die zwei Speicherslots erscheinen jetzt unterhalb der Stapel.\n\n"
        "Hier kannst du Optionskarten zwischenlagern, "
        "damit du sie später benutzt – sie überleben sogar das Rundenende."
    ), 'EN': "The two Vaults now appear beneath the piles.\n\n"
             "Here you can store option cards for later use — they even survive "
             "the end of a round.", 'ES': 'Las dos bóvedas aparecen ahora bajo los montones.\n\nAquí puedes guardar cartas de opción para usarlas más tarde; sobreviven incluso al final de la ronda.'},

    'tut_s24_text': {'DE': (
        "Die obere Reihe und die Speicherslots musst du erst freischalten.\n\n"
        "Die obere Reihe öffnet Wissen, Platz für Platz: der linke Platz "
        "verlangt 1, der rechte – wo die Karten hereinkommen – 10. Ab jetzt "
        "gilt das auch für dich, und dein Wissen steht auf 0: die obere Reihe "
        "ist zu. Sinkst du wieder unter eine Schwelle, klappt der Platz "
        "erneut zu.\n\n"
        "Die Speicherslots sind anfangs inaktiv. Du schaltest sie mit "
        "etwas Geld frei: Slot 1 kostet 5, Slot 2 kostet 10. Das Geld "
        "wird sofort abgezogen.\n\n"
        "Brauchst du einen leeren Slot nicht mehr, sperrst du ihn "
        "wieder und bekommst das Geld zurück."
    ), 'EN': 'The upper row and the Vaults you must first unlock.\n\nKnowledge opens the upper row, place by place: the left-hand place demands 1, the right-hand one — where the cards come in — 10. From now on that holds for you too, and your Knowledge stands at 0: the upper row is shut. Should you sink below a threshold again, that place folds shut anew.\n\nThe Vaults are inactive at first. You unlock them with a little Funds: Vault 1 costs 5, Vault 2 costs 10. The Funds are deducted at once.\n\nIf you no longer need an empty Vault, you lock it again and get the Funds back.', 'ES': 'La fila superior y las bóvedas has de desbloquearlas primero.\n\nEl Saber abre la fila superior, casilla a casilla: la casilla izquierda exige 1; la derecha, por donde entran las cartas, 10. A partir de ahora eso vale también para ti, y tu Saber está en 0: la fila superior está cerrada. Si vuelves a bajar de un umbral, la casilla se cierra de nuevo.\n\nLas bóvedas están inactivas al principio. Las desbloqueas con algo de dinero: la bóveda 1 cuesta 5, la bóveda 2 cuesta 10. El dinero se descuenta al instante.\n\nSi ya no necesitas una bóveda vacía, vuelves a cerrarla y recuperas el dinero.'},
    'tut_s25_text': {'DE': (
        "Klicke einen inaktiven Speicherslot an, um ihn freizuschalten "
        "(das Geld wird sofort abgezogen).\n\n"
        "Danach klickst du den Slot erneut an und wählst die Karte, die "
        "du speichern willst – oder legst sie per Doppelklick direkt ab.\n\n"
        "Nur sichtbare, nicht-passive Optionskarten lassen sich "
        "speichern – verdeckte Karten der oberen Reihe also nicht."
    ), 'EN': "Click an inactive Vault to unlock it (the Funds are deducted at "
             "once).\n\n"
             "Then click the Vault again and choose the card you want to store "
             "— or place it directly with a double-click.\n\n"
             "Only visible, non-passive option cards can be stored — so not "
             "the face-down cards of the upper row.", 'ES': 'Pulsa una bóveda inactiva para desbloquearla (los dineros se descuentan al instante).\n\nDespués pulsas la bóveda de nuevo y eliges la carta que quieres guardar, o la depositas directamente con doble clic.\n\nSolo pueden guardarse cartas de opción visibles y no pasivas; por tanto, no las cartas boca abajo de la fila superior.'},

    'tut_s26_text': {'DE': (
        "Schau, gerade kommt eine besondere Karte ins Spiel.\n\n"
        "Aber: durch dein niedriges Wissen liegt sie noch "
        "verdeckt in der oberen Reihe – du siehst noch nicht, "
        "was es ist.\n\n"
        "Drücke Leertaste, um Karten weiterzuschieben, bis "
        "die neue Karte unten sichtbar wird."
    ), 'EN': "Look, a special card is just now coming into play.\n\n"
             "But: because of your low Knowledge it still lies face-down in "
             "the upper row — you cannot yet see what it is.\n\n"
             "Press Space to push the cards along until the new card becomes "
             "visible below.", 'ES': 'Mira, justo ahora entra en juego una carta especial.\n\nPero, por tu bajo Saber, todavía yace boca abajo en la fila superior: aún no ves qué es.\n\nPulsa Espacio para empujar cartas hasta que la nueva carta se haga visible abajo.'},

    'tut_s27_text': {'DE': (
        "Da ist sie: \"Großes Kultopfer\" – 20 Kultisten für "
        "7 Reliquien.\n\n"
        "Traumhafte Bilanz! Aber 20 Kultisten kannst du dir "
        "gerade nicht leisten. Lass die Karte nicht ungenutzt "
        "ins Archiv rutschen – das wäre eine "
        "Schande. Speichere sie für später!\n\n"
        "Schalte einen Speicherslot frei (anklicken) und lege die Karte "
        "darauf – per erneutem Klick + Kartenwahl oder direkt per "
        "Doppelklick auf die Karte."
    ), 'EN': "There it is: \"Great Cult Offering\" — 20 Cultists for 7 Relics."
             "\n\n"
             "A dreamlike return! But you can't afford 20 Cultists right now. "
             "Don't let the card slip unused onto the Forsaken pile — that "
             "would be a shame. Save it for later!\n\n"
             "Unlock a Vault (click it) and place the card on it — by clicking "
             "again + choosing the card, or directly by double-clicking the "
             "card.", 'ES': 'Ahí está: "Gran ofrenda de culto": 20 Adeptos por 7 reliquias.\n\n¡Un balance de ensueño! Pero ahora mismo no puedes permitirte 20 Adeptos. No dejes que la carta se deslice sin usar al montón de relegadas: sería una lástima. ¡Guárdala para más tarde!\n\nDesbloquea una bóveda (púlsala) y deposita la carta en ella, con otro clic + elección de carta o directamente con doble clic sobre la carta.'},

    'tut_s28_text': {'DE': (
        "Super! Die Karte überlebt nun Rundenenden.\n\n"
        "Du kannst sie normal benutzen (anklicken + Leertaste) "
        "oder – sobald der Schließer im Spielfeld ist – per "
        "Doppelklick auf die gespeicherte Karte auf die Ablage "
        "schieben.\n\n"
        "(Verklickt? Ein weiterer Doppelklick nimmt die letzte "
        "Speicher-Aktion zurück.)\n\n"
        "Mach eins von beiden, um diesen Slot wieder zu leeren."
    ), 'EN': "Great! The card now survives the ends of rounds.\n\n"
             "You can use it normally (click + Space) or — once the Warden is "
             "on the field — push the stored card to the Discard by "
             "double-clicking it.\n\n"
             "(Misclicked? A further double-click undoes the last Vault "
             "action.)\n\n"
             "Do one of the two to empty this Vault again.", 'ES': '¡Estupendo! La carta sobrevive ahora a los finales de ronda.\n\nPuedes usarla con normalidad (pulsarla + Espacio) o, en cuanto el Carcelero esté en el tablero, empujarla al descarte con doble clic sobre la carta guardada.\n\n(¿Te has equivocado de clic? Otro doble clic deshace la última acción de bóveda.)\n\nHaz una de las dos cosas para vaciar de nuevo esta bóveda.'},

    'tut_s29_text': {'DE': (
        "Stapel und Speicher abgeschlossen!\n\n"
        "Du kennst jetzt:\n"
        "• Ressourcenkarten (normal + ∞)\n"
        "• die Ferne Zukunft – Blick und Rundenende-Wahl\n"
        "• das Archiv und den Weg zurück\n"
        "• die Speicherslots\n"
        "• Wissensschwellen der oberen Reihe\n\n"
        "Weiter zur Flucht."
    ), 'EN': "Part 2 complete!\n\n"
             "You now know:\n"
             "• resource cards (normal + ∞)\n"
             "• flags\n"
             "• the Further Options pile\n"
             "• the Forsaken Options pile\n"
             "• Vaults\n\n"
             "On to Part 3 — the Flight.", 'ES': '¡Parte 2 completada!\n\nYa conoces:\n• las cartas de recurso (normales + ∞)\n• los distintivos\n• el montón de Más opciones\n• el montón de Opciones relegadas\n• las bóvedas\n\nSeguimos con la Parte 3: la Huida.'},

    'tut_s30_text': {'DE': (
        "Nun zum letzten Teil: die Flucht.\n\n"
        "Wenn du bereit bist, mit deinen Reliquien zu fliehen, klicke auf "
        "'Flucht vorbereiten'.\n\n"
        "Du wirst dann abwechselnd Geld, Vorrat und "
        "Reliquien einpacken, bis keine Reliquien mehr "
        "übrig sind.\n\n"
        "In der Runde danach gewinnst du, indem du "
        "untertauchst."
    ), 'EN': "Now to the last part: the Flight.\n\n"
             "When you are ready to flee with your Relics, click 'Prepare the "
             "Flight'.\n\n"
             "You will then pack away Funds, Supplies and Relics in turn, "
             "until no Relics remain.\n\n"
             "In the round that follows, you win by vanishing.", 'ES': "Pasamos a la última parte: la Huida.\n\nCuando estés listo para huir con tus reliquias, pulsa 'Preparar la Huida'.\n\nEntonces empacarás por turnos dineros, provisiones y reliquias, hasta que no quede ninguna reliquia.\n\nEn la ronda siguiente vences al esfumarte."},

    'tut_s31_text': {'DE': (
        "Du hast 5 Geld, 5 Vorrat und 5 Reliquien "
        "sowie dein volles Deck.\n\n"
        "Klicke nun auf 'Flucht vorbereiten', um die "
        "Flucht zu starten!"
    ), 'EN': "You have 5 Funds, 5 Supplies and 5 Relics, plus your full "
             "deck.\n\n"
             "Now click 'Prepare the Flight' to begin the Flight!", 'ES': "Tienes 5 dineros, 5 provisiones y 5 reliquias, además de tu mazo completo.\n\n¡Pulsa ahora 'Preparar la Huida' para comenzar la Huida!"},

    'tut_s33_text': {'DE': (
        "Du hast das Wichtigste kennengelernt!\n\n"
        "Du kannst das Tutorial fortsetzen, um "
        "Götteroptionen und Gefahren kennenzulernen – "
        "oder du startest direkt ein neues Spiel und "
        "entdeckst den Rest selbst.\n\n"
        "Leertaste / Enter → Tutorial fortsetzen"
    ), 'EN': "You have learned the essentials!\n\n"
             "You can continue the tutorial to learn about Divine Options and "
             "Perils — or start a new game right away and discover the rest "
             "yourself.\n\n"
             "Space / Enter → continue the tutorial", 'ES': '¡Ya has aprendido lo esencial!\n\nPuedes continuar el tutorial para conocer las opciones divinas y los peligros, o empezar directamente una nueva partida y descubrir el resto por ti mismo.\n\nEspacio / Intro → continuar el tutorial'},

    'tut_s34_text': {'DE': (
        "Du hast das Basistutorial geschafft – Glückwunsch!\n\n"
        "Bevor du ins Hauptmenü zurückkehrst, noch zwei "
        "wichtige Themen, die du im echten Spiel sofort "
        "antriffst: Götteroptionen und Gefahren."
    ), 'EN': "You've completed the basic tutorial — congratulations!\n\n"
             "Before you return to the main menu, two more important topics "
             "you'll meet at once in the real game: Divine Options and "
             "Perils.", 'ES': '¡Has superado el tutorial básico, enhorabuena!\n\nAntes de volver al menú principal, dos temas importantes con los que te toparás enseguida en el juego de verdad: las opciones divinas y los peligros.'},

    'tut_s35_text': {'DE': (
        "Götteroptionen sind besondere Karten – deine wichtigste "
        "Reliquienquelle. Für fast jede Ressource gibt es einen Gott, und "
        "jeder hat fünf Stufen. Eine Götteroption zu NUTZEN weckt den Gott: "
        "Er steigt auf die nächste Stufe, die stärkere Version kehrt danach "
        "zurück.\n\n"
        "Stufe 1 ist besonders – sie hat KEINEN Umlauf. Schiebst du sie "
        "ungenutzt vom Feld, wandert sie ins Archiv und ist "
        "nur über Kontakte zurückzuholen. Das Interesse des Gottes muss "
        "also erst geweckt werden.\n\n"
        "Hier siehst du den Geld-Gott auf Stufe 1. Er kostet 3 Geld und "
        "gibt noch keine Reliquie – aber er erwacht. Nutze ihn jetzt: "
        "anklicken und Leertaste."
    ), 'EN': "Divine Options are special cards — your most important source "
             "of Relics. For almost every resource there is a god, and each "
             "has five levels. To USE a Divine Option wakes the god: it rises "
             "to the next level, and the stronger version returns "
             "afterwards.\n\n"
             "Level 1 is special — it has NO recurrence. If you push it off "
             "the field unused, it travels to the Forsaken pile and can only "
             "be recovered through Contacts. The god's interest must first be "
             "awoken.\n\n"
             "Here you see the Funds god at level 1. It costs 3 Funds and "
             "gives no Relic yet — but it awakens. Use it now: click and "
             "Space.", 'ES': 'Las opciones divinas son cartas especiales: tu fuente más importante de reliquias. Para casi cada recurso hay un dios, y cada uno tiene cinco niveles. USAR una opción divina despierta al dios: sube al siguiente nivel y, después, regresa su versión más poderosa.\n\nEl nivel 1 es especial: NO es recurrente. Si lo empujas fuera del campo sin usarlo, va al montón de relegadas y solo se recupera con Contactos. Hay que despertar primero el interés del dios.\n\nAquí ves al dios de los Dineros en el nivel 1. Cuesta 3 dineros y aún no da reliquia, pero despierta. Úsalo ahora: púlsalo y Espacio.'},

    'tut_s36_text': {'DE': (
        "Der Gott ist erwacht – jetzt auf Stufe 2.\n\n"
        "Die Stufen 2 bis 4 sind die normalen Stufen: Sie haben UMLAUF. "
        "Nutzt du sie nicht, gehen sie auf den Ablagestapel und kommen beim "
        "nächsten Mischen von selbst zurück. Hier darfst du dir Zeit "
        "lassen.\n\n"
        "Jede Stufe kostet mehr Geld, schenkt dir dafür aber mehr "
        "Reliquien. Nutze den Gott weiter – nach jeder Nutzung mischt sich "
        "die nächste Stufe zurück ins Feld. Steigere ihn so bis auf "
        "Stufe 5."
    ), 'EN': "The god has awoken — now at level 2.\n\n"
             "Levels 2 to 4 are the ordinary levels: they have RECURRENCE. If "
             "you don't use them, they go to the Discard pile and come back on "
             "their own at the next shuffle. Here you may take your time.\n\n"
             "Each level costs more Funds, but grants you more Relics in "
             "return. Keep using the god — after each use, the next level "
             "shuffles back into the field. Raise it this way up to level "
             "5.", 'ES': 'El dios ha despertado: ahora en el nivel 2.\n\nLos niveles 2 a 4 son los niveles normales: son RECURRENTES. Si no los usas, van al montón de descarte y vuelven por sí solos en la siguiente barajada. Aquí puedes tomarte tu tiempo.\n\nCada nivel cuesta más dineros, pero a cambio te regala más reliquias. Sigue usando al dios: tras cada uso, el siguiente nivel se baraja de vuelta al campo. Súbelo así hasta el nivel 5.'},

    'tut_s37_text': {'DE': (
        "Stufe 5 – die Höchststufe. Der Gott selbst wird beschworen und "
        "schenkt dir auf einen Schlag 6 Reliquien.\n\n"
        "Auch Stufe 5 ist besonders: Sie ist EINMALIG. Erreicht sie auf "
        "irgendeinem Weg den Ablagestapel – ob genutzt oder ungenutzt "
        "weggeschoben – verschwindet sie für immer aus dem Spiel. Hier "
        "musst du schnell zuschlagen.\n\n"
        "Beschwöre den Gott ein letztes Mal: anklicken und Leertaste."
    ), 'EN': "Level 5 — the highest level. The god itself is summoned and "
             "grants you 6 Relics in one stroke.\n\n"
             "Level 5 is special too: it is SINGLE USE. If it reaches the "
             "Discard pile by any path — whether used or pushed off unused — "
             "it vanishes from the game forever. Here you must strike "
             "quickly.\n\n"
             "Summon the god one last time: click and Space.", 'ES': 'Nivel 5: el nivel más alto. Se invoca al dios mismo y te regala 6 reliquias de un solo golpe.\n\nEl nivel 5 también es especial: es de UN USO. Si llega al montón de descarte por cualquier vía —usado o empujado sin usar—, desaparece para siempre del juego. Aquí debes golpear deprisa.\n\nInvoca al dios una última vez: púlsalo y Espacio.'},

    'tut_s38_text': {'DE': (
        "Gefahren\n\n"
        "Gefahren sind der einzige Antagonist im Spiel, nur über sie kann ein Lauf scheitern. Es gibt verschiedenste Gefahren zu meistern, aber die wichtigsten sind jeweils zu einer Ressource assoziiert. So z.B. bringt das Geld auch die Gefahr der Gier mit sich.\n\n"
        "Hier siehst du die Gier, Stufe 1. Sie wandert "
        "wie eine Optionskarte durch dein Feld, verlangt "
        "aber nur und gibt nicht."
    ), 'EN': "Perils\n\n"
             "Perils are the only antagonist in the game; only through them "
             "can a run fail. There are all manner of perils to master, but "
             "the most important are each tied to a resource. Funds, for "
             "instance, brings with it the peril of Greed.\n\n"
             "Here you see Greed, level 1. It travels through your field like "
             "an option card, but only demands and gives nothing.", 'ES': 'Peligros\n\nLos peligros son el único antagonista del juego; solo por ellos puede fracasar una partida. Hay peligros de toda índole por dominar, pero los más importantes están asociados cada uno a un recurso. Así, por ejemplo, los Dineros traen consigo el peligro de la Avaricia.\n\nAquí ves la Avaricia, nivel 1. Recorre tu campo como una carta de opción, pero solo exige y no da nada.'},

    'tut_s39_text': {'DE': (
        "Du hast 5 Geld; die Gier verlangt 3.\n\n"
        "Du kannst sie ruhig erst durch deine Slots schieben "
        "(Leertaste) und beobachten, wie sie wandert – im "
        "Tutorial passiert nichts, wenn sie ganz hinten "
        "ankommt. Im echten Spiel solltest du sie aber NICHT "
        "bis zur Ablage durchrutschen lassen, sonst levelt "
        "sie sich!\n\n"
        "Wehre sie ab, wenn du sie loswerden willst: "
        "klicke die Karte an und drücke Leertaste."
    ), 'EN': "You have 5 Funds; Greed demands 3.\n\n"
             "You may push it through your slots first (Space) and watch how "
             "it travels — in the tutorial nothing happens when it reaches the "
             "very back. In the real game, however, you should NOT let it slip "
             "all the way to the Discard, or it levels up!\n\n"
             "Fend it off when you want to be rid of it: click the card and "
             "press Space.", 'ES': 'Tienes 5 dineros; la Avaricia exige 3.\n\nPuedes empujarla primero por tus casillas con tranquilidad (Espacio) y observar cómo se desplaza; en el tutorial no pasa nada si llega del todo al fondo. ¡Pero en el juego de verdad NO deberías dejar que se deslice hasta el descarte, o subirá de nivel!\n\nRepélela cuando quieras deshacerte de ella: pulsa la carta y pulsa Espacio.'},

    'tut_s40_text': {'DE': (
        "Gut. Die abgewendete Gefahr geht auf die Ablage "
        "und ist diese Runde vom Tisch.\n\n"
        "Gefahren haben Stufen von 1 bis 5. Bei levelbaren "
        "Gefahren ist Stufe 5 TÖDLICH – erreicht so eine "
        "Karte ungenutzt deinen Ablagestapel, ist der Lauf "
        "vorbei.\n\n"
    ), 'EN': "Good. The fended-off peril goes to the Discard and is off the "
             "table this round.\n\n"
             "Perils have levels from 1 to 5. For levelling perils, level 5 "
             "is LETHAL — if such a card reaches your Discard pile unused, the "
             "run is over.\n\n", 'ES': 'Bien. El peligro repelido va al descarte y queda fuera de juego esta ronda.\n\nLos peligros tienen niveles del 1 al 5. En los peligros que suben de nivel, el nivel 5 es MORTAL: si una carta así llega sin usar a tu montón de descarte, la partida termina.\n\n'},

    'tut_s41_text': {'DE': (
        "Es gibt zwei wichtige Wege, wie Gefahren "
        "hochleveln:\n\n"
        "1) Nach jedem Reshuffle wird automatisch diejenige "
        "Gefahr hochgelevelt, deren zugehörige Ressource "
        "du am meisten besitzt: Sammelst du z.B. viel Geld, "
        "kommt die Gier. Hortest du Kultisten, droht "
        "ein fremder Prediger deine Anhänger aufzuhetzen.\n\n"
        "2) Lässt du eine Gefahrkarte ungenutzt auf den "
        "Ablagestapel durchrutschen, levelt sich genau "
        "diese Gefahrenart."
    ), 'EN': "There are two important ways perils level up:\n\n"
             "1) After every reshuffle, the peril whose resource you hold the "
             "most of is levelled up automatically: gather a lot of Funds, for "
             "example, and Greed comes. Hoard Cultists, and a rival preacher "
             "threatens to turn your followers against you.\n\n"
             "2) If you let a peril card slip unused onto the Discard pile, "
             "that very kind of peril levels up.", 'ES': 'Hay dos vías importantes por las que los peligros suben de nivel:\n\n1) Tras cada rebarajada, sube de nivel automáticamente aquel peligro cuyo recurso asociado más posees: si acumulas muchos dineros, por ejemplo, llega la Avaricia. Si atesoras Adeptos, un predicador rival amenaza con azuzar a tus fieles.\n\n2) Si dejas que una carta de peligro se deslice sin usar al montón de descarte, sube de nivel justo esa clase de peligro.'},

    'tut_s42_text': {'DE': (
        "Erinnerst du dich an ENTER aus Teil 1? Damit konntest "
        "du eine Runde sofort beenden.\n\n"
        "Hier siehst du, warum das nützlich ist: Spitzel "
        "berichten von einer tödlichen Polizei, die als "
        "nächste Karte aus dem Nachziehstapel kommt – und "
        "der Stapel ist fast leer.\n\n"
        "Drücke jetzt ENTER, um die Runde sofort zu beenden "
        "(der Schließer wandert zur Ablage, alles wird neu "
        "gemischt). So taucht die tödliche Karte in dieser "
        "Runde nicht mehr auf."
    ), 'EN': "Remember ENTER from Part 1? With it you could end a round at "
             "once.\n\n"
             "Here you see why that's useful: informers report a lethal Police "
             "coming as the next card from the Draw pile — and the pile is "
             "nearly empty.\n\n"
             "Press ENTER now to end the round at once (the Warden travels to "
             "the Discard, everything is shuffled anew). That way the lethal "
             "card no longer appears this round.", 'ES': '¿Recuerdas el INTRO de la Parte 1? Con él podías terminar una ronda al instante.\n\nAquí ves por qué es útil: los soplones informan de una Policía mortal que llega como próxima carta del montón de robo, y el montón está casi vacío.\n\nPulsa ahora INTRO para terminar la ronda al instante (el Carcelero pasa al descarte, todo se baraja de nuevo). Así la carta mortal ya no aparece en esta ronda.'},

    'tut_s43_text': {'DE': (
        "Du kannst eine konkrete Gefahrkarte temporär abwehren – "
        "wie eben die Gier. Aber dauerhaft loswerden "
        "kannst du die meisten Gefahren nicht: sie kommen "
        "wieder, immer stärker.\n\n"
        "Damit steigt die Schwierigkeit eines Laufes "
        "unaufhaltsam. Plane deshalb deine Flucht "
        "rechtzeitig – ein Lauf, der ewig dauert, "
        "gewinnt nicht mehr hoch."
    ), 'EN': "You can fend off a particular peril card temporarily — as you "
             "just did with Greed. But most perils you cannot be rid of for "
             "good: they return, ever stronger.\n\n"
             "With that, a run's difficulty climbs unstoppably. So plan your "
             "Flight in good time — a run that drags on forever no longer wins "
             "big.", 'ES': 'Puedes repeler una carta de peligro concreta de forma temporal, como acabas de hacer con la Avaricia. Pero de la mayoría de los peligros no puedes librarte para siempre: regresan, cada vez más fuertes.\n\nCon ello, la dificultad de una partida crece sin remedio. Por eso planea tu Huida a tiempo: una partida que se eterniza ya no logra grandes triunfos.'},

    # Die Polizei tötet auf Stufe 5 wie jede andere Gefahr auch – in BEIDEN
    # Kampagnen. Die frühere Beltane-Sonderfassung 'tut_s44_text_beltane' ist
    # damit entfallen, ebenso die difficulty-Verzweigung in tutorial.py.
    'tut_s44_text': {'DE': (
        "Eine Gefahr verdient besondere Beachtung: "
        "die Polizei.\n\n"
        "Sie hängt nicht an einer normalen Ressource, "
        "sondern an Verdacht – einer Negativressource. "
        "Verdacht erhältst du als Nebeneffekt vieler "
        "lukrativer Optionen; viel Verdacht lenkt schnell "
        "die Aufmerksamkeit der Polizei auf dich.\n\n"
        "Tödlich wird sie – wie jede Gefahr – erst auf Stufe 5. "
        "Ihre Besonderheit ist der Preis: Loswerden kannst du "
        "sie nur durch Bestechung, und die nötige Summe steigt "
        "mit deinem Verdacht sowie mit dem Level der Polizei. "
        "Sie ist damit die einzige Gefahr, die teurer wird, je "
        "mehr du von ihrer Ressource mit dir herumträgst."
    ), 'EN': "One peril deserves special heed: the Police.\n\nIt hangs not on an ordinary resource but on Suspicion — a negative resource. You gain Suspicion as a side effect of many lucrative options; much Suspicion quickly draws the Police's attention to you.\n\nLike every peril, it turns lethal only at level 5. Its peculiarity is the price: you can be rid of it only through bribery, and the sum required rises with your Suspicion as well as with the Police's level. It is thus the one peril that grows dearer the more of its resource you carry about with you.", 'ES': 'Un peligro merece atención especial: la Policía.\n\nNo pende de un recurso normal, sino de la Sospecha, un recurso negativo. La Sospecha la ganas como efecto secundario de muchas opciones lucrativas; mucha Sospecha atrae pronto sobre ti la atención de la Policía.\n\nComo todo peligro, solo se vuelve mortal en el nivel 5. Su particularidad es el precio: únicamente puedes librarte de ella mediante el soborno, y la suma necesaria crece con tu Sospecha y con el nivel de la Policía. Es, pues, el único peligro que se encarece cuanto más llevas encima de su recurso.'},
    # ── Verletzungs- und Schwächekaskade ─────────────────────────────────────
    'tut_wunde_text': {'DE': (
        "Nicht jede Bedrohung ist eine Gefahrenkarte. Manche Karten schlagen "
        "dir WUNDEN.\n\n"
        "Eine Wunde fliegt auf einen festen Platz und bleibt dort liegen – "
        "kein Mischen holt sie weg, hereinkommende Karten überspringen ihren "
        "Slot einfach. Ein Platz weniger, dauerhaft.\n\n"
        "Auskurieren kostet {n} Vorrat und einen ganzen Zug. Du hast genau "
        "diese {n} – klicke die Wunde an.\n\n"
        "Es gibt auch SCHWARZE WUNDEN. Die sind passiv und lassen sich mit "
        "nichts heilen: ihr Platz ist für den Rest der Partie verloren. "
        "Manche Widersacher verwandeln sogar deine gewöhnlichen Wunden in "
        "schwarze, wenn sie an ihnen vorbeiziehen."
    ), 'EN': 'Not every threat is a peril card. Some cards strike WOUNDS upon you.\n\nA Wound flies to a fixed place and stays lying there — no shuffle takes it away, incoming cards simply skip its slot. One place fewer, and for good.\n\nHealing it costs {n} Supplies and a whole turn. You have exactly those {n} — click the Wound.\n\nThere are also BLACK WOUNDS. Those are passive and nothing can heal them: their place is lost for the rest of the game. Some adversaries even turn your ordinary Wounds black as they pass them by.', 'ES': 'No toda amenaza es una carta de peligro. Algunas cartas te abren HERIDAS.\n\nUna Herida vuela a un lugar fijo y ahí se queda: ninguna barajada la retira, y las cartas entrantes se saltan sin más su casilla. Una casilla menos, y para siempre.\n\nCurarla cuesta {n} de Provisiones y un turno entero. Tienes justo esas {n}: pulsa la Herida.\n\nTambién hay HERIDAS NEGRAS. Son pasivas y nada puede sanarlas: su casilla queda perdida el resto de la partida. Ciertos adversarios convierten incluso tus Heridas corrientes en negras al pasar junto a ellas.'},

    'tut_schwaeche_text': {'DE': (
        "Ihr Gegenstück ist der SCHWÄCHEANFALL. Er kostet keinen Vorrat, "
        "sondern Zeit.\n\n"
        "Ausschlafen (anklicken) kostet 5 Züge, dafür ist er für immer weg. "
        "Liegen lassen ist billiger – 3 Züge –, aber das bei jedem Umlauf "
        "aufs Neue.\n\n"
        "So teilen sich die beiden Kaskaden die Rechnung: Wunden kosten dich "
        "Material und Platz, Schwächeanfälle kosten dich Zeit."
    ), 'EN': 'Its counterpart is the FAINTING SPELL. It costs no Supplies, but time.\n\nSleeping it off (click it) costs 5 turns, and in return it is gone for ever. Leaving it lying is cheaper — 3 turns — but that anew with every circuit.\n\nThus the two cascades share the bill between them: Wounds cost you material and space, fainting spells cost you time.', 'ES': 'Su contrapartida es el DESFALLECIMIENTO. No cuesta Provisiones, sino tiempo.\n\nDormirlo (pulsándolo) cuesta 5 turnos, y a cambio desaparece para siempre. Dejarlo estar sale más barato —3 turnos—, pero de nuevo en cada vuelta.\n\nAsí se reparten la cuenta las dos cascadas: las Heridas te cuestan material y sitio; los desfallecimientos, tiempo.'},

    # ── Lesetafeln: was das Spiel noch bereithält ────────────────────────────
    # Bewusst nur genannt, nicht vorgeführt: diese Systeme erklären sich beim
    # ersten Auftreten selbst (Chips, Effektzeilen, Tooltips) – hier soll der
    # Spieler nur wissen, dass es sie gibt.
    'tut_lesetafel1_text': {'DE': (
        "Was dich sonst noch erwartet (1 von 2):\n\n"
        "OPERATIONEN – mehrstufige Ketten. Jede Stufe legt die nächste nach, "
        "manchmal zur Wahl.\n\n"
        "KOMBIS – zwei Karten, die zusammen etwas Drittes ergeben. Du musst "
        "sie im selben Zug gemeinsam auswählen; die Formel steht auf ihnen.\n\n"
        "RITUALE – die stärksten Ketten. Ihre letzte Stufe verlangt einen "
        "BLUTMOND. Lässt du eine Ritualkarte ungenutzt zur Ablage laufen, "
        "zerbricht das ganze Ritual und ein Rächer der Götter erscheint.\n\n"
        "SCHÜTZER – Wächter und Rächer in Ketten stellen sich vor dich. Sie "
        "fangen tödliche Gefahren ab und kosten dabei Leben; dafür belegen "
        "sie dauerhaft einen Platz."
    ), 'EN': 'What else awaits you (1 of 2):\n\nSCHEMES – multi-stage chains. Each stage lays down the next, sometimes as a choice.\n\nCOMBOS – two cards that together yield a third. You must select them jointly in the same turn; the formula stands written on them.\n\nRITES – the mightiest chains. Their last stage demands a BLOOD MOON. If you let a Rite card run unused to the Discard, the whole Rite shatters and a Scourge of the Gods appears.\n\nPROTECTORS – Guardians and Scourges in Chains place themselves before you. They intercept lethal perils and pay for it in lives; in return they occupy a place for good.', 'ES': 'Lo que aún te aguarda (1 de 2):\n\nARDIDES – cadenas de varias etapas. Cada etapa deja la siguiente, a veces a elegir.\n\nCOMBINACIONES – dos cartas que juntas dan una tercera. Has de seleccionarlas a la vez en el mismo turno; la fórmula está escrita en ellas.\n\nRITOS – las cadenas más poderosas. Su última etapa exige una LUNA DE SANGRE. Si dejas que una carta de Rito llegue sin usar al descarte, el Rito entero se quiebra y aparece un Azote de los Dioses.\n\nPROTECTORES – los Guardianes y los Azotes en Cadenas se plantan ante ti. Interceptan los peligros mortales y lo pagan con vidas; a cambio ocupan una casilla de modo permanente.'},

    'tut_lesetafel2_text': {'DE': (
        "Was dich sonst noch erwartet (2 von 2):\n\n"
        "SCHUTZSUCHENDE – vier Gefahren, die nicht von selbst steigen. Du "
        "pumpst sie absichtlich hoch und erntest beim Versorgen dauerhafte "
        "Erträge.\n\n"
        "FREUNDSCHAFTEN – einzelne Gestalten, die dir dauerhaft zuarbeiten, "
        "solange sie im Feld liegen.\n\n"
        "BESCHLAGNAHMUNG – der Staat greift nach deinen ∞-Karten. Bestechung "
        "rettet sie, Nichtstun kostet dich alle dieses Typs.\n\n"
        "DER SCHWARZE SPIEGEL – dreht Gefahrenänderungen um. Zweimal je "
        "Gefahr, dann bricht er.\n\n"
        "CHARAKTERE UND KAMPAGNEN – jeder Charakter startet anders und wird "
        "durch Punkte freigeschaltet. Beltane ist die milde Kampagne, "
        "Samhain die unerbittliche; umstellen kannst du im Hauptmenü."
    ), 'EN': 'What else awaits you (2 of 2):\n\nSHELTER-SEEKERS – four perils that do not rise of themselves. You pump them up on purpose and reap lasting yields by providing for them.\n\nFRIENDSHIPS – single figures who work for you for good, as long as they lie in the field.\n\nSEIZURE – the state reaches for your ∞ cards. Bribery saves them; doing nothing costs you all of that type.\n\nTHE BLACK MIRROR – turns peril changes about. Twice per peril, then it breaks.\n\nCHARACTERS AND CAMPAIGNS – every character starts differently and is unlocked by points. Beltane is the mild campaign, Samhain the unforgiving one; you can switch in the main menu.', 'ES': 'Lo que aún te aguarda (2 de 2):\n\nLOS QUE BUSCAN AMPARO – cuatro peligros que no crecen por sí solos. Los inflas a propósito y, al atenderlos, cosechas ganancias duraderas.\n\nAMISTADES – figuras sueltas que trabajan para ti de modo permanente, mientras yazcan en el tablero.\n\nINCAUTACIÓN – el Estado echa mano a tus cartas ∞. El soborno las salva; no hacer nada te cuesta todas las de ese tipo.\n\nEL ESPEJO NEGRO – invierte los cambios de peligro. Dos veces por peligro, y luego se rompe.\n\nPERSONAJES Y CAMPAÑAS – cada personaje empieza de otro modo y se desbloquea con puntos. Beltane es la campaña benévola; Samhain, la implacable. Puedes cambiarlas en el menú principal.'},

    'tut_s45_text': {'DE': (
        "Das war alles!\n\n"
        "Du kennst jetzt die wichtigsten Mechaniken. "
        "Viel Erfolg in deinem ersten echten Lauf."
    ), 'EN': "That was everything!\n\n"
             "You now know the most important mechanics. Good luck in your "
             "first real run.", 'ES': '¡Eso es todo!\n\nYa conoces las mecánicas más importantes. Mucha suerte en tu primera partida de verdad.'},

    # Tutorial: Sonderboxen
    'tut_op_intro_text': {'DE': (
        "Das ist die erste Stufe einer Operation.\n\n"
        "Operationen sind mehrstufige Pläne: du investierst jetzt, "
        "um später mehr zu bekommen.\n\n"
        "Nach der Nutzung wählst du aus zwei Fortsetzungen – "
        "du siehst das Auswahlfeld, sobald du die Karte benutzt hast."
    ), 'EN': "This is the first stage of a Scheme.\n\n"
             "Schemes are multi-stage plans: you invest now to gain more "
             "later.\n\n"
             "After using it, you choose between two continuations — you'll "
             "see the selection field once you've used the card.", 'ES': 'Esta es la primera etapa de un Ardid.\n\nLos Ardides son planes de varias etapas: inviertes ahora para obtener más después.\n\nTras usarlo, eliges entre dos continuaciones; verás el campo de elección en cuanto hayas usado la carta.'},
    'tut_op_intro_hint': {'DE': 'Leertaste / Enter  →  weiter', 'EN': 'Space / Enter  →  continue', 'ES': 'Espacio / Intro  →  continuar'},
    'tut_stuck_text': {'DE': (
        "Du warst wohl zu gierig.\n\n"
        "Deine restlichen Reliquien werden dir entzogen – "
        "vielleicht reicht das für einen letzten Versuch."
    ), 'EN': "You were too greedy, it seems.\n\n"
             "Your remaining Relics are taken from you — perhaps that is "
             "enough for one last attempt.", 'ES': 'Fuiste demasiado avaricioso, al parecer.\n\nSe te retiran las reliquias que te quedan; quizá basten para un último intento.'},
    'tut_stuck_hint': {'DE': 'Leertaste / Enter  →  verstanden', 'EN': 'Space / Enter  →  understood', 'ES': 'Espacio / Intro  →  entendido'},

    # Tutorial: "Neues Spiel starten"-Button
    'tut_new_game_btn': {'DE': 'Neues Spiel starten', 'EN': 'Start New Game', 'ES': 'Comenzar nueva partida'},
}

# ── Karteninhalte (Glossar) ───────────────────────────────────────────────────
# Übersetzung der über TCard() laufenden Spielinhalte: Ressourcennamen, Flag-Chips
# und einzelne Konzept-Kartennamen/Flavor. Key = deutsches Original. Was hier
# (noch) nicht steht, bleibt in EN/ES vorerst 'xxx' – also unübersetzt sichtbar.
_CARD_STRINGS: dict[str, dict[str, str]] = {

    # ── Übungskarten des Tutorials (carddata.TUTORIAL_OPTION_DATA) ───────────
    'Tagesmarkt':            {'EN': 'Day Market',          'ES': 'Mercado del día'},
    'Kanzelrede':            {'EN': 'Pulpit Speech',       'ES': 'Sermón de púlpito'},
    'Günstige Lieferung':    {'EN': 'A Cheap Delivery',    'ES': 'Entrega barata'},
    'Anwerbung':             {'EN': 'Recruitment',         'ES': 'Reclutamiento'},
    'Kultpredigt':           {'EN': 'Cult Sermon',         'ES': 'Prédica del culto'},
    'Fundus auffüllen':      {'EN': 'Restock the Stores',  'ES': 'Reponer el fondo'},
    'Verborgene Gabe':       {'EN': 'A Hidden Gift',       'ES': 'Dádiva oculta'},
    'Reichliches Kultopfer': {'EN': 'Ample Cult Offering', 'ES': 'Ofrenda de culto copiosa'},
    'Ritualvorbereitungen':  {'EN': 'Ritual Preparations', 'ES': 'Preparativos del rito'},

    # ── Ressourcen ────────────────────────────────────────────────────────────
    'Geld':       {'EN': 'Funds',       'ES': 'Dinero'},
    'Kultist':    {'EN': 'Cultist',    'ES': 'Adepto'},
    'Vorrat':     {'EN': 'Supplies',  'ES': 'Provisión'},
    'Wissen':     {'EN': 'Knowledge',       'ES': 'Saber'},
    'Kontakt':    {'EN': 'Contact',    'ES': 'Contacto'},
    'Verdacht':   {'EN': 'Suspicion',  'ES': 'Sospecha'},
    'Reliquie':   {'EN': 'Relic',      'ES': 'Reliquia'},
    'Schwäche':   {'EN': 'Weakness',    'ES': 'Flaqueza'},
    'Verletzung': {'EN': 'Wound',      'ES': 'Herida'},
    'Nichts':     {'EN': 'Naught',     'ES': 'Nada'},
    'Mond':       {'EN': 'Moon',       'ES': 'Luna'},
    'Flüchtling': {'EN': 'Refugee',    'ES': 'Refugiado'},
    'Gelehrter':  {'EN': 'Scholar',    'ES': 'Erudito'},
    'Adliger':    {'EN': 'Noble',      'ES': 'Noble'},
    'Querulant':  {'EN': 'Malcontent', 'ES': 'Descontento'},

    # ── Flag-Chips (sichtbare Karten-Flags) ───────────────────────────────────
    'RESSOURCE':        {'EN': 'RESOURCE',          'ES': 'RECURSO'},
    'SICHTBAR':         {'EN': 'VISIBLE',           'ES': 'VISIBLE'},
    'PASSIV':           {'EN': 'PASSIVE',           'ES': 'PASIVA'},
    'SPEICHERBAR':      {'EN': 'STORABLE',          'ES': 'GUARDABLE'},
    'ALLE SICHTBAR':    {'EN': 'ALL VISIBLE',               'ES': 'TODO VISIBLE'},
    # Die Chips TÖDLICH und GIERIG sind entfallen – ihre Aussage steht als
    # Effektzeile unten auf der Karte („Niederlage" bzw. „Gierig: Kosten
    # steigen um Basiswert").
    'SCHWINDEND':       {'EN': 'WANING',            'ES': 'MENGUANTE'},
    'BESCHLAGNAHMT':    {'EN': 'SEIZED',            'ES': 'INCAUTADA'},
    '20% RABATT':       {'EN': '20% OFF',           'ES': '20% DESC.'},
    '50% RABATT':       {'EN': '50% OFF',           'ES': '50% DESC.'},
    'RITUALE':          {'EN': 'RITES',             'ES': 'RITOS'},
    'SCHÜTZT':          {'EN': 'WARDS',             'ES': 'AMPARA'},
    'SPIEGEL':          {'EN': 'MIRROR',            'ES': 'ESPEJO'},
    'UNTEN':            {'EN': 'BOTTOM',            'ES': 'FONDO'},
    'OBEN':             {'EN': 'TOP',               'ES': 'CIMA'},
    'STARTHAND':        {'EN': 'START HAND',        'ES': 'MANO INICIAL'},
    'ERBLINDUNG':       {'EN': 'BLINDNESS',         'ES': 'CEGUERA'},

    # ── Konzept-Kartennamen & Flavor ──────────────────────────────────────────
    'Rächer der Götter': {'EN': 'Scourge of the Gods', 'ES': 'Azote de los Dioses'},
    'Rächer in Ketten':  {'EN': 'Scourge in Chains',   'ES': 'Azote en Cadenas'},
    'Flucht':            {'EN': 'the Flight',           'ES': 'la Huida'},
    # Schließer-Flavor – angepasstes Kafka-Zitat ("Vor dem Gesetz"); EN nach Muir.
    'Dieser Stapel war nur für dich bestimmt. Ich gehe jetzt und schließe ihn.':
        {'EN': 'This stack was meant only for you. I am now going to shut it.',
         'ES': 'Este montón estaba destinado solo a ti. Ahora me voy y lo cierro.'},

    # ── Charaktere: Namen (Charakterauswahl) ──────────────────────────────────
    'Aspirant':         {'EN': 'Aspirant',         'ES': 'Aspirante'},
    'Couponschneider':  {'EN': 'Coupon-Clipper',   'ES': 'Recortacupones'},
    'Spekulant':        {'EN': 'Coupon-Clipper',   'ES': 'Recortacupones'},  # Legacy: alter Name vor Umbenennung (alte Highscore-Einträge)
    'Krämer':           {'EN': 'Hoarder',          'ES': 'Acaparador'},
    'Agent':            {'EN': 'Agent',            'ES': 'Agente'},
    'Altganove':        {'EN': 'Old Lag',          'ES': 'Viejo Maleante'},
    'Substanzorakel':   {'EN': 'Substance Oracle', 'ES': 'Oráculo de las Sustancias'},
    'Eremit':           {'EN': 'Hermit',           'ES': 'Ermitaño'},
    'Gefallener Engel': {'EN': 'Fallen Angel',     'ES': 'Ángel Caído'},

    # ── Charaktere: Flavour-Texte (britisches Englisch) ───────────────────────
    'Die Stadt scheint mich nicht zu brauchen. Aber wenn sich die Türen nicht von selbst öffnen, dann muss ich wohl eine eintreten.':
        {'EN': 'The city seems not to need me. But if the doors will not open of themselves, '
               'then I suppose I must kick one in.', 'ES': 'La ciudad no parece necesitarme. Pero si las puertas no se abren por sí solas, habré de derribar una a patadas.'},
    'Das Geld arbeitet für mich, nicht umgekehrt – das habe ich früh verstanden. Wenn es an seltenen Tagen zuhause arbeitet, höre ich es manchmal atmen.':
        {'EN': 'Money works for me, not the other way round — I grasped that early. And on the '
               'rare days it stays home to work, I sometimes hear it breathing.', 'ES': 'El dinero trabaja para mí, no al revés; lo comprendí pronto. Y en los raros días en que se queda en casa trabajando, a veces lo oigo respirar.'},
    'Ich werfe nichts fort, niemals. Was einmal mir gehört hat, das bleibt, auch wenn ich längst vergessen habe wofür.':
        {'EN': 'I throw nothing away, ever. What once was mine remains mine — even when I have '
               'long since forgotten what for.', 'ES': 'No tiro nada, nunca. Lo que una vez fue mío, mío se queda, aunque hace ya mucho que olvidé para qué.'},
    'Gestern war ich ein anderer, glaube ich. Heute weiß ich es nicht mehr genau, und das ist wohl auch besser so.':
        {'EN': 'Yesterday I was someone else, I believe. Today I am no longer quite sure — and '
               'that, perhaps, is for the best.', 'ES': 'Ayer era otro, creo. Hoy ya no lo sé con certeza, y acaso sea mejor así.'},
    'Wieder draußen, endlich. Was Autoknacker-Joe wohl macht? Ich bin auf Bewährung frei, und Kontakte haben sich immer bewährt.':
        {'EN': "Out again, at last. I wonder what Joe the Car-Cracker is up to these days? I'm out "
               "on good behaviour — and my contacts have always behaved.", 'ES': 'Otra vez fuera, por fin. ¿Qué será de Joe el Revientacoches? Salí por buena conducta, y mis contactos siempre se han portado igual de bien.'},
    'Seit dem Unfall lässt mich nur das Pulver wieder klar sehen. Es matert mich, aber diesen Preis zahle ich gern.':
        {'EN': 'Since the accident, only the powder lets me see clearly again. It racks me — but '
               'that is a price I pay gladly.', 'ES': 'Desde el accidente, solo el polvo me devuelve la visión clara. Me martiriza, pero ese precio lo pago de buen grado.'},
    'Wenn ich rede, wird es still, und dann sind sie auf einmal viele. Abends schicke ich sie weg, ich brauche meine Ruhe. Sozusagen.':
        {'EN': 'When I speak, it goes quiet — and then, all at once, they are many. Come evening '
               'I send them away; I need my peace. In a manner of speaking.', 'ES': 'Cuando hablo, se hace el silencio, y entonces, de pronto, son muchos. Al caer la tarde los despido; necesito mi sosiego. Por así decirlo.'},
    'Ich habe einen Schatz aus dem Paradies gestohlen. Ein Wächter ist mir nach, und er lässt nicht mehr ab.':
        {'EN': 'I stole a treasure out of Paradise. A Guardian is on my trail, and he will not '
               'relent.', 'ES': 'Robé un tesoro del Paraíso. Un Guardián me sigue el rastro, y ya no ceja.'},
}

# Schwarzer-Spiegel-Flags (dynamisch generiert, spiegelt cards.FLAG_DISPLAY).
# EN-Ressourcennamen direkt aus dem Ressourcen-Block oben ableiten – EINE Quelle,
# damit die Spiegel-Flags nie von den Ressourcennamen abweichen (kein Doppelpflegen).
# Schwäche und Verletzung stehen hier NICHT mehr: der Spiegel wirkt nur noch auf
# echte Ressourcengefahren. Muss mit gamestate._SPIEGEL_RESOURCES und der
# Chip-Liste in cards.FLAG_DISPLAY übereinstimmen.
_SPIEGEL_RES = ['Geld', 'Vorrat', 'Wissen', 'Kontakt', 'Kultist',
                'Reliquie', 'Verdacht']
for _de in _SPIEGEL_RES:
    _en = _CARD_STRINGS[_de]['EN']
    _es = _CARD_STRINGS[_de]['ES']
    _CARD_STRINGS[f'{_de}: Ein leichter Kratzer'] = {
        'EN': f'{_en}: A Faint Scratch', 'ES': f'{_es}: Un leve rasguño'}
    _CARD_STRINGS[f'{_de.upper()}: EIN TIEFER RISS'] = {
        'EN': f'{_en.upper()}: A DEEP CRACK', 'ES': f'{_es.upper()}: UNA GRIETA PROFUNDA'}
    _CARD_STRINGS[f'Die {_de}-Gefahr wurde bereits einmal vom Spiegel invertiert.'] = {
        'EN': f'The {_en} peril has already been inverted once by the Mirror.',
        'ES': f'El peligro de {_es} ya ha sido invertido una vez por el Espejo.'}
    _CARD_STRINGS[f'Die {_de}-Gefahr wurde zweimal invertiert – der Spiegel bricht beim nächsten Mal.'] = {
        'EN': f'The {_en} peril has been inverted twice — the Mirror breaks next time.',
        'ES': f'El peligro de {_es} ha sido invertido dos veces — el Espejo se romperá la próxima vez.'}


# Asyl-Schutzsuchende: Mengen-Labels (dynamisch generiert).
# Bereich 2..10 = exakt das, was make_danger_card erzeugen kann: Level 1 trägt
# den SINGULAR ("Hungerleider", eigener Eintrag weiter unten), und statische
# Asyl-Gefahren reichen nur bis danger_max_level = 10. Alles darüber oder
# darunter wären Übersetzungen für Karten, die es nicht gibt.
for _n in range(2, 11):
    _CARD_STRINGS[f'{_n} Hungerleider']       = {'EN': f'{_n} Starvelings',      'ES': f'{_n} Hambrientos'}
    _CARD_STRINGS[f'{_n} Neidende Gelehrte']  = {'EN': f'{_n} Envious Scholars', 'ES': f'{_n} Eruditos Envidiosos'}
    _CARD_STRINGS[f'{_n} Adlige']             = {'EN': f'{_n} Nobles',           'ES': f'{_n} Nobles'}
    _CARD_STRINGS[f'{_n} Querulanten']        = {'EN': f'{_n} Malcontents',      'ES': f'{_n} Descontentos'}

# Flag-Tooltips (Hover-Erklärungen der Karten-Flags) + Mirror-Beschreibungen.
_CARD_STRINGS.update({
    '20% Rabatt – alle Eduktkosten außer Verdacht sind um 20% reduziert. Verdacht im Produkt ist ebenfalls um 20% reduziert.':
        {'EN': '20% off — all Reagent costs except Suspicion are reduced by 20%. Suspicion in the Product is reduced by 20% as well.', 'ES': '20% de descuento – todos los costes de Reactivo salvo la Sospecha se reducen un 20%. La Sospecha en el Producto también se reduce un 20%.'},
    '50% Rabatt – alle Eduktkosten außer Verdacht sind um 50% reduziert. Verdacht im Produkt ist ebenfalls um 50% reduziert. Stapel nicht mit anderen Rabatten.':
        {'EN': '50% off — all Reagent costs except Suspicion are reduced by 50%. Suspicion in the Product is reduced by 50% as well. Does not stack with other discounts.', 'ES': '50% de descuento – todos los costes de Reactivo salvo la Sospecha se reducen un 50%. La Sospecha en el Producto también se reduce un 50%. No se acumula con otros descuentos.'},
    'Beschlagnahmung – Bestechung: 2 Geld/Kontakt je permanent (∞) produzierter Einheit der häufigsten ∞-Ressource (gestapelte ∞×N zählen N). Nicht bezahlt: ALLE ∞-Karten dieses Typs verschwinden aus dem Spiel. Kehrt übers Mischen zurück.':
        {'EN': 'Seizure — bribery: 2 Funds/Contact per permanently (∞) produced unit of the most common ∞-resource (stacked ∞×N count as N). Unpaid: ALL ∞-cards of this type vanish from the game. Returns through shuffling.', 'ES': 'Incautación – soborno: 2 Dineros/Contacto por cada unidad producida de forma permanente (∞) del recurso ∞ más frecuente (las ∞×N apiladas cuentan como N). Sin pagar: TODAS las cartas ∞ de ese tipo desaparecen del juego. Regresa al barajar.'},
    'BLUTMOND':         {'EN': 'BLOOD MOON',        'ES': 'LUNA DE SANGRE'},
    'RITUAL':           {'EN': 'RITE',              'ES': 'RITO'},
    'RÄCHER IN KETTEN': {'EN': 'SCOURGE IN CHAINS', 'ES': 'AZOTE EN CADENAS'},
    'SCHLIESS.':        {'EN': 'WARDEN',            'ES': 'CIERRE'},
    'Diese Option ist nur während eines Blutmondes verfügbar.':
        {'EN': 'This option is available only during a Blood Moon.', 'ES': 'Esta opción solo está disponible durante una Luna de Sangre.'},
    'Es wird schwarz um mich. Nur ein spezielles Pulver kann mich jetzt retten.':
        {'EN': 'All goes black around me. Only a special powder can save me now.', 'ES': 'Todo se vuelve negro a mi alrededor. Solo un polvo especial puede salvarme ahora.'},
    # Der statische GIERIG-Tooltip ist entfallen: Der Chip gibt es nicht mehr,
    # und die Effektzeile „Gierig: Kosten steigen um Basiswert" zeigt beim
    # Hovern den DYNAMISCHEN Text (flagtip_gierig) mit den aktuellen Kosten.
    'Immer sichtbar – liegt immer offen, unabhängig vom Wissensstand.':
        {'EN': 'Always visible — always lies face-up, regardless of your Knowledge.', 'ES': 'Siempre visible – yace siempre boca arriba, sea cual sea tu nivel de Saber.'},
    'Liegt oben – diese Karte landet nach jedem Mischen ganz oben im Nachziehstapel.':
        {'EN': 'Lies on top — after each shuffle this card lands at the very top of the Draw pile.', 'ES': 'Yace en la cima – tras cada barajada, esta carta acaba en lo más alto del montón de robo.'},
    'Liegt unten – diese Karte landet nach jedem Mischen ganz unten im Nachziehstapel.':
        {'EN': 'Lies at the bottom — after each shuffle this card lands at the very bottom of the Draw pile.', 'ES': 'Yace en el fondo – tras cada barajada, esta carta acaba en lo más bajo del montón de robo.'},
    'In der Starthand – diese Karte ist zu Spielbeginn garantiert im Deck und landet nie in der Fernen Zukunft.':
        {'EN': 'In the starting hand — at the start of the game this card is guaranteed to be in the deck and never ends up in the Distant Future.', 'ES': 'En la mano inicial – al comenzar la partida, esta carta está garantizada en el mazo y jamás acaba en el Futuro Lejano.'},
    'Passiv – kann nicht angeklickt oder genutzt werden.':
        {'EN': 'Passive — cannot be clicked or used.', 'ES': 'Pasiva – no se puede pulsar ni usar.'},
    # Tooltips, die seit dem Chip-Abbau an EFFEKTZEILEN hängen (cards.py,
    # FLAG_TIP_BY_KEY) bzw. am neuen Chip ALLE SICHTBAR.
    'Solange diese Karte im Feld liegt, liegen ALLE Karten offen – unabhängig vom Wissensstand.':
        {'EN': 'While this card lies in the field, ALL cards lie face-up — regardless of your Knowledge.', 'ES': 'Mientras esta carta yazca en el tablero, TODAS las cartas quedan boca arriba, sea cual sea tu nivel de Saber.'},
    'So viele Züge kostet es, wenn diese Karte UNGENUTZT herausgeschoben wird.':
        {'EN': 'That is how many turns it costs if this card is pushed out UNUSED.', 'ES': 'Tantos turnos cuesta si esta carta sale empujada SIN USAR.'},
    'Sind die Leben dieses Schützers aufgebraucht, vergeht er – und der Blutmond zieht weiter: „Der Blutmond hält an“ verschwindet und die Mond-Gefahr fällt auf 0. Es ist der einzige Weg, den Blutmond wieder loszuwerden.':
        {'EN': 'Once this protector\'s lives are spent, it perishes — and the Blood Moon moves on: “The Blood Moon Lingers” vanishes and the Moon peril drops to 0. It is the only way to be rid of the Blood Moon.',
         'ES': 'Cuando se agotan las vidas de este protector, perece — y la Luna de Sangre sigue su curso: «La Luna de Sangre se detiene» desaparece y el peligro de la Luna cae a 0. Es el único modo de librarse de la Luna de Sangre.'},
    'Prophet und Großer Seher verschwinden vollständig aus dem Spiel – aus allen Stapeln und aus dem Feld.':
        {'EN': 'Prophet and Great Seer vanish from the game entirely — from every pile and from the field.', 'ES': 'El Profeta y el Gran Vidente desaparecen por completo del juego: de todos los montones y del tablero.'},
    'Ressourcenkarte – gibt automatisch die Ressource, sobald sie den Ablagestapel erreicht.':
        {'EN': 'Resource card — gives its resource automatically as soon as it reaches the Discard pile.', 'ES': 'Carta de recurso – entrega su recurso automáticamente en cuanto llega al montón de descarte.'},
    'Rituale sind mächtige, mehrstufige Ketten. Die letzte Stufe jedes Rituals erfordert einen Blutmond. Kommt eine Ritual-Karte ungenutzt auf die Ablage, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet. Ausnahme: Die Startkarte jedes Rituals fällt bei Nichtnutzung folgenlos weg – erst die Folgestufen sind bindend.':
        {'EN': 'Rites are powerful, multi-stage chains. The final stage of every Rite requires a Blood Moon. If a Rite card reaches the Discard unused, a Scourge of the Gods arises and all cards of that Rite are destroyed. Exception: the starting card of each Rite falls away without consequence if unused — only the following stages are binding.', 'ES': 'Los Ritos son cadenas poderosas de varias etapas. La última etapa de cada Rito exige una Luna de Sangre. Si una carta de Rito llega sin usar al descarte, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas. Excepción: la carta inicial de cada Rito desaparece sin consecuencias si no se usa; solo las etapas siguientes son vinculantes.'},
    'Ritualkarte: Rituale sind spezielle Operationen. Wird eine Karte ungenutzt abgelegt, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet.':
        {'EN': 'Rite card: Rites are special Schemes. If a card is discarded unused, a Scourge of the Gods arises and all cards of that Rite are destroyed.', 'ES': 'Carta de Rito: los Ritos son Ardides especiales. Si una carta se descarta sin usar, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas.'},
    'Schwindend – wenn diese Gefahr abgewendet (genutzt) wird, sinkt sie um 1 Level.':
        {'EN': 'Waning — when this peril is fended off (used), it sinks by 1 level.', 'ES': 'Menguante – cuando este peligro se repele (se usa), baja 1 nivel.'},
    'Schützt – es springt immer nur EIN Schützer an: der äußerste (kleinster Slot, Speicher zuletzt). Er blockiert Schwäche-/Verletzungs-Zuwachs für je 1 Leben und fängt tödliche Gefahren ab, statt dass du verlierst – das kostet pauschal 5 Leben. Bei 0 Leben löst er sich auf.':
        {'EN': 'Wards — only ONE protector ever springs into action: the outermost (lowest slot, Vaults last). It blocks Weakness/Wound growth for 1 life each and intercepts lethal perils instead of you losing — that costs a flat 5 lives. At 0 lives it dissolves.', 'ES': 'Ampara – solo entra en acción UN protector: el más exterior (la casilla más baja, las bóvedas al final). Bloquea el aumento de Flaqueza/Herida por 1 vida cada uno e intercepta los peligros mortales en lugar de que pierdas: eso cuesta 5 vidas fijas. Con 0 vidas se disuelve.'},
    'Speicherbar – kann trotz Passivität auf einen Speicherslot abgelegt und wieder herausgenommen werden.':
        {'EN': 'Storable — despite being passive, it can be placed in a Vault and taken out again.', 'ES': 'Guardable – pese a ser pasiva, puede depositarse en una bóveda y retirarse de nuevo.'},
    'Tödlich – erreicht diese Karte UNGENUTZT den Ablagestapel, ist das Spiel verloren.':
        {'EN': 'Lethal — if this card reaches the Discard pile UNUSED, the game is lost.', 'ES': 'Mortal – si esta carta llega SIN USAR al montón de descarte, la partida está perdida.'},
    'Der Schwarze Spiegel invertiert Gefahrenänderungen nach oben und unten. Pro Gefahr kann er dies zweimal tun, die dritte Änderung bricht ihn.':
        {'EN': 'While visible, the Black Mirror inverts peril changes, upward and downward alike. Per resource it can do this twice; the third change breaks it.', 'ES': 'El Espejo Negro invierte los cambios de peligro, tanto al alza como a la baja. Por recurso puede hacerlo dos veces; el tercer cambio lo rompe.'},
    'Verschwindet, sobald kein Rächer in Ketten mehr im Spiel ist.':
        {'EN': 'Vanishes as soon as no Scourge in Chains remains in play.', 'ES': 'Desaparece en cuanto ya no queda ningún Azote en Cadenas en juego.'},
    'Wenn eine Gefahr hoch- oder runtergestuft wird (kein SET), invertiert der Spiegel die Richtung. Pro Ressource kann er dies zweimal tun (Leichter Kratzer → Tiefer Riss). Beim dritten Mal wird er zerstört statt zu invertieren. Wirkt auf alle 7 Ressourcen sowie Schwäche und Verletzung.':
        {'EN': 'When a peril is raised or lowered (not SET), the Mirror inverts the direction. Per resource it can do this twice (Faint Scratch → Deep Crack). On the third time it is destroyed instead of inverting. Works on all 7 resources as well as Weakness and Wound.', 'ES': 'Cuando un peligro sube o baja de nivel (no un SET), el Espejo invierte la dirección. Por recurso puede hacerlo dos veces (Leve Rasguño → Grieta Profunda). A la tercera, se destruye en vez de invertir. Afecta a los 7 recursos, además de a la Flaqueza y la Herida.'},
})


# Karten-Inhalte A–G (Namen, Kurzbeschreibungen, Flavour).
_CARD_STRINGS.update({
    'Feuer im Ostflügel': {'EN': 'Fire in the East Wing', 'ES': 'Fuego en el ala este'},
    'Abtauchen': {'EN': 'Going to Ground', 'ES': 'Ocultarse'},
    'Agent in Deckung': {'EN': 'Agent Under Cover', 'ES': 'Agente encubierto'},
    'Alles zu seiner Zeit': {'EN': 'All in Good Time', 'ES': 'Cada cosa a su tiempo'},
    'Alte Freunde aufspüren': {'EN': 'Track Down Old Friends', 'ES': 'Rastrear a viejos amigos'},
    'Alte Freunde warten': {'EN': 'Old Friends Are Waiting', 'ES': 'Los viejos amigos esperan'},
    'Anhängerschaft': {'EN': 'A Following', 'ES': 'Feligresía'},
    'Antiquitätenhändler': {'EN': 'Antiques Dealer', 'ES': 'Anticuario'},
    'Antiquitätenkauf': {'EN': 'Antiques Purchase', 'ES': 'Compra de antigüedades'},
    'Antworte der Traumerscheinung': {'EN': 'Answer the Dream-Apparition', 'ES': 'Responde a la aparición del sueño'},
    'Artefaktanalyse': {'EN': 'Artefact Analysis', 'ES': 'Análisis del artefacto'},
    'Asyl gewähren': {'EN': 'Grant Asylum', 'ES': 'Conceder asilo'},
    'Auftragsrekrutierung': {'EN': 'Contract Recruitment', 'ES': 'Reclutamiento por encargo'},
    'Bald verbleibt dir kein Bekannter': {'EN': 'Soon No Acquaintance Remains', 'ES': 'Pronto no te quedará conocido alguno'},
    'Bankraub': {'EN': 'Bank Robbery', 'ES': 'Atraco al banco'},
    'Bauernaufstand': {'EN': "Peasants' Revolt", 'ES': 'Revuelta campesina'},
    'Bauernhof': {'EN': 'Farm', 'ES': 'Granja'},
    'Beitragserhöhung': {'EN': 'Raising the Dues', 'ES': 'Subida de las cuotas'},
    'Beschlagnahmung': {'EN': 'Seizure', 'ES': 'Incautación'},
    'Bestechung': {'EN': 'Bribery', 'ES': 'Soborno'},
    'Bewährtes Vorgehen': {'EN': 'A Proven Method', 'ES': 'Un método probado'},
    'Beziehungen spielen lassen': {'EN': 'Pulling Strings', 'ES': 'Mover los hilos'},
    'Bibliothek': {'EN': 'Library', 'ES': 'Biblioteca'},
    'Brand zur Eröffnung': {'EN': 'A Blaze for the Opening', 'ES': 'Un incendio para la inauguración'},
    'Bringe einen Rächer der Götter endgültig zu Fall': {'EN': 'Bring a Scourge of the Gods Down for Good', 'ES': 'Derriba para siempre a un Azote de los Dioses'},
    'Buchmesse': {'EN': 'Book Fair', 'ES': 'Feria del libro'},
    'Bürgerkrieg': {'EN': 'Civil War', 'ES': 'Guerra civil'},
    'Das Militär übernimmt': {'EN': 'The Military Takes Over', 'ES': 'El ejército toma el mando'},
    'Das Netzwerk steht bereit': {'EN': 'The Network Stands Ready', 'ES': 'La red está lista'},
    'Das Rechnen hört nicht mehr auf': {'EN': 'The Counting Never Stops', 'ES': 'Las cuentas ya no cesan'},
    'Das Vergessen frisst sich vor': {'EN': 'The Forgetting Eats Its Way Forward', 'ES': 'El olvido se abre camino devorando'},
    'Dein Brüllen holt ihn dir ins Haus': {'EN': 'Your Roaring Brings Him into Your House', 'ES': 'Tu bramido lo trae a tu casa'},
    'Dein Wissen schwindet, seins wächst': {'EN': 'Your Knowledge Wanes, His Grows', 'ES': 'Tu Saber mengua, el suyo crece'},
    'Deine Gläubigen hören ihm zu': {'EN': 'Your Faithful Listen to Him', 'ES': 'Tus fieles le escuchan'},
    'Den Eid schwören': {'EN': 'Swear the Oath', 'ES': 'Prestar el juramento'},
    'Den Knochenrahmen errichten': {'EN': 'Raise the Bone Frame', 'ES': 'Erigir el armazón de huesos'},
    'Den Spiegel weihen': {'EN': 'Consecrate the Mirror', 'ES': 'Consagrar el espejo'},
    'Den Trabanten anhalten': {'EN': 'Halt the Satellite', 'ES': 'Detener el satélite'},
    'Den Wächter aus Knochen der Treuen formen': {'EN': 'Form the Guardian from the Bones of the Faithful', 'ES': 'Formar al Guardián con los huesos de los fieles'},
    'Den Wächter aus altem Stein formen': {'EN': 'Form the Guardian from Ancient Stone', 'ES': 'Formar al Guardián con piedra antigua'},
    'Der Aufprall der Götter': {'EN': 'The Impact of the Gods', 'ES': 'El Impacto de los Dioses'},
    'Der Blutmond hält an': {'EN': 'The Blood Moon Persists', 'ES': 'La Luna de Sangre persiste'},
    'Der Blutmond kommt näher - und meine Macht wächst': {'EN': 'The Blood Moon Draws Nearer — and My Power Grows', 'ES': 'La Luna de Sangre se acerca — y mi poder crece'},
    'Der Bürgerkrieg dauert an': {'EN': 'The Civil War Drags On', 'ES': 'La guerra civil se prolonga'},
    'Schläger': {'EN': 'Bruiser', 'ES': 'Matón'},
    'Dieb': {'EN': 'Thief', 'ES': 'Ladrón'},
    'Schwarzassasin': {'EN': 'Black Assassin', 'ES': 'Asesino Negro'},
    'Vergiftet Wunden': {'EN': 'Poisons Wounds', 'ES': 'Envenena heridas'},
    'Passiert diese Karte eine Wunde, wird sie zu einer schwarzen Wunde konvertiert.': {'EN': 'If this card passes a Wound, that Wound is converted into a Black Wound.', 'ES': 'Si esta carta pasa junto a una Herida, esta se convierte en una Herida Negra.'},
    'Blender': {'EN': 'Dazzler', 'ES': 'Deslumbrador'},
    'Unheilige Güter': {'EN': 'Unholy Goods', 'ES': 'Bienes impíos'},
    'Schattenspender': {'EN': 'Shade-Giver', 'ES': 'Dador de sombra'},
    'Karten hinter dieser Karte haben ein Wissensthreshold von +10.': {'EN': 'Cards behind this card have a Knowledge threshold of +10.', 'ES': 'Las cartas situadas tras esta tienen un umbral de Saber de +10.'},
    'Kosten (Kultisten + Wissensschwelle) sinken, je näher er der Ablage kommt.':
        {'EN': 'The costs (Cultists + Knowledge threshold) fall the nearer he comes to the Discard.', 'ES': 'Los costes (Adeptos + umbral de Saber) bajan cuanto más se acerca al descarte.'},
    'Der Duft zieht in seine Nüstern': {'EN': 'The Scent Enters His Nostrils', 'ES': 'El aroma penetra en sus ollares'},
    'Der Geist erlischt in dir': {'EN': 'The Mind Goes Dark within You', 'ES': 'La mente se apaga en ti'},
    'Der Hunger frisst dich selbst': {'EN': 'The Hunger Devours You Yourself', 'ES': 'El hambre te devora a ti mismo'},
    'Der Hunger nagt Tag und Nacht': {'EN': 'The Hunger Gnaws Day and Night', 'ES': 'El hambre roe día y noche'},
    'Der Mond berührt den Horizont': {'EN': 'The Moon Touches the Horizon', 'ES': 'La Luna toca el horizonte'},
    'Der Reichtum frisst seinen Herrn': {'EN': 'The Riches Devour Their Master', 'ES': 'La riqueza devora a su señor'},
    'Der Schlund kennt keinen Boden': {'EN': 'The Maw Knows No Bottom', 'ES': 'Las fauces no conocen fondo'},
    'Der Schwarze Spiegel': {'EN': 'The Black Mirror', 'ES': 'El Espejo Negro'},
    'Der Wächter steht': {'EN': 'The Guardian Stands', 'ES': 'El Guardián se yergue'},
    'Die Bestie plündert die Speisekammer': {'EN': 'The Beast Plunders the Pantry', 'ES': 'La bestia saquea la despensa'},
    'Die Druckerei steht bereit': {'EN': 'The Printworks Stand Ready', 'ES': 'La imprenta está lista'},
    'Die Gezeiten gehorchen meinem Willen - oder seinem?': {'EN': 'The Tides Obey My Will — or His?', 'ES': 'Las mareas obedecen a mi voluntad — ¿o a la suya?'},
    'Die Gier verschlingt auch dich': {'EN': 'Greed Devours You Too', 'ES': 'La Avaricia te devora también a ti'},
    'Die Herde zerreißt ihren Hirten': {'EN': 'The Flock Tears Apart Its Shepherd', 'ES': 'El rebaño despedaza a su pastor'},
    'Die Ketten schmieden und beschwören': {'EN': 'Forge and Summon the Chains', 'ES': 'Forjar e invocar las cadenas'},
    'Die Razzia bricht herein': {'EN': 'The Raid Breaks In', 'ES': 'La redada irrumpe'},
    'Die Stühle ringsum leeren sich': {'EN': 'The Chairs All Around Empty', 'ES': 'Las sillas de alrededor se vacían'},
    'Die anderen drei Freundschaften landen ganz unten in der Fernen Zukunft.': {'EN': 'The other three Friendships land at the very bottom of the Distant Future.', 'ES': 'Las otras tres Amistades van a parar al fondo del Futuro Lejano.'},
    'Dies ist, wonach sie her sind. Wird diese Karte ungenutzt herausgeschoben, vergeht sie – und nimmt eine Beschlagnahmung mit.': {'EN': 'This is what they are after. If this card is pushed out unused, it perishes — and takes a Seizure with it.', 'ES': 'Esto es lo que andan buscando. Si esta carta sale empujada sin usar, perece, y se lleva una Incautación consigo.'},
    'Dorfgemeinde': {'EN': 'Village Congregation', 'ES': 'Congregación rural'},
    'Druckerei einrichten': {'EN': 'Set Up the Printworks', 'ES': 'Instalar la imprenta'},
    'Du bist ihrer nicht würdig': {'EN': 'You Are Not Worthy of Them', 'ES': 'No eres digno de ellos'},
    'Du bringst ihm einen nach dem andern': {'EN': 'You Bring Him One After Another', 'ES': 'Le llevas uno tras otro'},
    'Du gibst hin, was du einst wusstest': {'EN': 'You Give Up What You Once Knew', 'ES': 'Entregas lo que antaño supiste'},
    'Du importierst Tee aus fernen Ländern': {'EN': 'You Import Tea from Distant Lands', 'ES': 'Importas té de tierras lejanas'},
    'Du schreist nach ihm ohne Unterlass': {'EN': 'You Cry Out for Him Without Cease', 'ES': 'Clamas por él sin cesar'},
    'Du wurdest wahrgenommen - gleich mehrfach': {'EN': 'You Were Noticed — Several Times Over', 'ES': 'Repararon en ti — y más de una vez'},
    'Durch Sternenwissen erzwingen': {'EN': 'Force It Through Star-Knowledge', 'ES': 'Forzarlo mediante el saber de las estrellas'},
    'Dämmerung': {'EN': 'Twilight', 'ES': 'Crepúsculo'},
    'Egbert, der Betörer': {'EN': 'Egbert, the Beguiler', 'ES': 'Egbert, el Embaucador'},
    'Ein Gedanke verrutscht': {'EN': 'A Thought Slips', 'ES': 'Un pensamiento resbala'},
    'Ein Ritual vorbereiten': {'EN': 'Prepare a Rite', 'ES': 'Preparar un Rito'},
    'Ein Wagen steht zu lang vor der Tür': {'EN': 'A Vehicle Stands Too Long at the Door', 'ES': 'Un carruaje lleva demasiado tiempo ante la puerta'},
    'Ein altbekanntes Jucken': {'EN': 'A Familiar Old Itch', 'ES': 'Un viejo y conocido picor'},
    'Eine Vorahnung': {'EN': 'A Foreboding', 'ES': 'Un presentimiento'},
    'Keine meiner Schäfchen sollten sich heute Nacht im Stall befinden.': {'EN': 'None of my little lambs should be in the fold tonight.', 'ES': 'Ninguna de mis ovejitas debería hallarse esta noche en el redil.'},
    'Ein bunter Hund in einer grauen Stadt': {'EN': 'A Colourful Dog in a Grey City', 'ES': 'Un perro de colores en una ciudad gris'},
    'Ein fremder Prediger kommt': {'EN': 'A Foreign Preacher Comes', 'ES': 'Llega un predicador forastero'},
    'Ein hungriger Gast tritt ein': {'EN': 'A Hungry Guest Enters', 'ES': 'Entra un huésped hambriento'},
    'Ein kleiner Wunsch nach mehr': {'EN': 'A Small Wish for More', 'ES': 'Un pequeño deseo de más'},
    'Ein leiser Hunger meldet sich': {'EN': 'A Quiet Hunger Stirs', 'ES': 'Un hambre callada se hace notar'},
    'Ein vertrautes Gesicht bleibt fern': {'EN': 'A Familiar Face Stays Away', 'ES': 'Un rostro familiar permanece ausente'},
    'Eine Akte wird angelegt': {'EN': 'A File Is Opened', 'ES': 'Se abre un expediente'},
    'Eine Kette von Teehäusern wächst': {'EN': 'A Chain of Tea Houses Grows', 'ES': 'Crece una cadena de casas de té'},
    'Eine Spur quer durch die alten Zeiten. Spüre entweder deine Freunde in der Nähe auf oder aber suche nach alten und mächtigen Kontakten im Ausland. ': {'EN': 'A trail right across the old days. Either track down your friends nearby, or seek out old and powerful contacts abroad. ', 'ES': 'Un rastro que atraviesa los viejos tiempos. Rastrea a tus amigos cercanos, o bien busca contactos antiguos y poderosos en el extranjero. '},
    'Einer nach dem anderen verbraucht': {'EN': 'Used Up One After Another', 'ES': 'Consumidos uno tras otro'},
    'Eingespielter Ablauf': {'EN': 'A Well-Rehearsed Routine', 'ES': 'Una Rutina bien ensayada'},
    'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und lenke sie, um sie in eine von 3 Richtungen enden zu lassen. Du könntest in einem Bauernaufstand Kultisten verdienen, deine Ressourcen trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ernennen, für ein paar Stunden wenigstens...': {'EN': "Kindle risky unrest, perilous to you personally; escalate and steer it so that it ends in one of 3 directions. You might earn Cultists in a peasants' revolt, use your resources cunningly in a civil war, or name yourself ruler for life — for a few hours at least...", 'ES': 'Desata disturbios arriesgados, peligrosos para ti en persona; escálalos y dirígelos para que terminen en una de 3 direcciones. Podrías ganar Adeptos en una revuelta campesina, usar con astucia tus recursos en la guerra civil o proclamarte gobernante vitalicio, al menos por unas horas...'},
    'Er frisst sich durch deine Diener': {'EN': 'He Eats His Way Through Your Servants', 'ES': 'Se abre camino devorando a tus siervos'},
    'Er hetzt die Deinen gegen dich': {'EN': 'He Turns Your Own Against You', 'ES': 'Azuza a los tuyos contra ti'},
    'Er nimmt nur rohes Fleisch': {'EN': 'He Takes Only Raw Flesh', 'ES': 'Solo toma carne cruda'},
    'Er ruft nach seinem Meister': {'EN': 'He Calls for His Master', 'ES': 'Llama a su amo'},
    'Er spricht von dir, und sie nicken': {'EN': 'He Speaks of You, and They Nod', 'ES': 'Habla de ti, y ellos asienten'},
    'Erleuchtung': {'EN': 'Enlightenment', 'ES': 'Iluminación'},
    'Erleuchtung + Karte ablegen': {'EN': 'Enlightenment + Discard a Card', 'ES': 'Iluminación + descartar carta'},
    'Erreicht dies irgendwie die Ablage, gewinnst du das Spiel mit deinen gegenwärtigen Punkten.': {'EN': 'If this reaches the Discard somehow, you win the game with your current points.', 'ES': 'Si esto llega de algún modo al descarte, ganas la partida con tus puntos actuales.'},
    'Erschaffe einen magischen Spiegel, der die Verstärkung von Gefahren umdreht. Dies wird die Götter erzürnen.': {'EN': 'Create a magical mirror that reverses the strengthening of perils. This will enrage the gods.', 'ES': 'Crea un espejo mágico que invierta el fortalecimiento de los peligros. Esto enfurecerá a los dioses.'},
    'Erstes Ritual': {'EN': 'First Rite', 'ES': 'Primer Rito'},
    'Erwecke einen steinernen Wächter, der über deinen Leib wacht. ': {'EN': 'Awaken a stone Guardian to watch over your body. ', 'ES': 'Despierta a un Guardián de piedra que vele por tu cuerpo. '},
    'Es muss Fleisch sein': {'EN': 'It Must Be Flesh', 'ES': 'Ha de ser carne'},
    'Es nimmt deine Erinnerungen an': {'EN': 'It Takes Your Memories', 'ES': 'Se queda con tus recuerdos'},
    'Es stürmt ohne Ende auf dich ein': {'EN': 'It Storms upon You Without End', 'ES': 'Arremete contra ti sin fin'},
    'Eskalation der Unruhen': {'EN': 'Escalation of the Unrest', 'ES': 'Escalada de los disturbios'},
    'Etwas schlüpft, und es hat Hunger': {'EN': 'Something Hatches, and It Is Hungry', 'ES': 'Algo eclosiona, y tiene hambre'},
    'Fanatiker ausbilden': {'EN': 'Train Fanatics', 'ES': 'Adiestrar fanáticos'},
    'Finanziere, errichte und eröffne eine "Freikirche", entweder auf dem verschlafenen Land oder direkt in der Stadt vor dem Auge des Gesetzes. Eine Kirche könnte dir Kultisten einbringen oder aber für ganz andere Zwecke genutzt werden...': {'EN': 'Finance, build and open a "Free Church", either in the sleepy countryside or right in the city before the eye of the law. A church might bring you Cultists — or be put to quite other purposes...', 'ES': 'Financia, levanta y abre una "iglesia libre", ya sea en el campo adormecido o en plena ciudad, ante el ojo de la ley. Una iglesia podría reportarte Adeptos, o bien servir para fines muy distintos...'},
    'Fixplatz: Speicher 1': {'EN': 'Fixed Place: Vault 1', 'ES': 'Lugar fijo: Bóveda 1'},
    'Fixplatz: Speicher 2': {'EN': 'Fixed Place: Vault 2', 'ES': 'Lugar fijo: Bóveda 2'},
    # Wandernder Fixplatz des Unerbittlichen Rächers (carddata.FIXPLATZ_SLOT_LABELS).
    # Jeder Slot braucht einen eigenen Chiptext, der Tooltip gilt für alle.
    'Fixplatz: Slot 1':  {'EN': 'Fixed Place: Slot 1',  'ES': 'Lugar fijo: casilla 1'},
    'Fixplatz: Slot 2':  {'EN': 'Fixed Place: Slot 2',  'ES': 'Lugar fijo: casilla 2'},
    'Fixplatz: Slot 3':  {'EN': 'Fixed Place: Slot 3',  'ES': 'Lugar fijo: casilla 3'},
    'Fixplatz: Slot 4':  {'EN': 'Fixed Place: Slot 4',  'ES': 'Lugar fijo: casilla 4'},
    'Fixplatz: Slot 5':  {'EN': 'Fixed Place: Slot 5',  'ES': 'Lugar fijo: casilla 5'},
    'Fixplatz: Slot 6':  {'EN': 'Fixed Place: Slot 6',  'ES': 'Lugar fijo: casilla 6'},
    'Fixplatz: Slot 7':  {'EN': 'Fixed Place: Slot 7',  'ES': 'Lugar fijo: casilla 7'},
    'Fixplatz: Slot 8':  {'EN': 'Fixed Place: Slot 8',  'ES': 'Lugar fijo: casilla 8'},
    'Fixplatz: Slot 9':  {'EN': 'Fixed Place: Slot 9',  'ES': 'Lugar fijo: casilla 9'},
    'Fixplatz: Slot 10': {'EN': 'Fixed Place: Slot 10', 'ES': 'Lugar fijo: casilla 10'},
    'Fixplatz: Slot 11': {'EN': 'Fixed Place: Slot 11', 'ES': 'Lugar fijo: casilla 11'},
    'Fixplatz: Slot 12': {'EN': 'Fixed Place: Slot 12', 'ES': 'Lugar fijo: casilla 12'},
    'Liegt fest auf diesem Slot – hereinkommende Karten überspringen ihn, und keine andere Karte kann ihn von hier verdrängen.':
        {'EN': 'Nailed to this slot — incoming cards skip past it, and no other card can displace it from here.',
         'ES': 'Yace fijo en esta casilla — las cartas entrantes la saltan y ninguna otra carta puede desalojarla de aquí.'},
    'Kommt näher': {'EN': 'Draws Nearer', 'ES': 'Se acerca'},
    'Kommt zu Rundenstart einen Schritt näher.':
        {'EN': 'Comes one step closer at the start of every round.',
         'ES': 'Al comienzo de cada ronda se acerca un paso.'},
    'Meine Schergen werden ihn aufspüren':
        {'EN': 'My Henchmen Will Track Him Down', 'ES': 'Mis esbirros darán con él'},
    'Benutzt du Rächer der Götter oder gibst du Reliquien aus, komme ich näher.':
        {'EN': 'Use Scourges of the Gods or spend Relics, and I draw nearer.',
         'ES': 'Si usas Azotes de los Dioses o gastas Reliquias, me acerco.'},
    'Alles ist verloren': {'EN': 'All Is Lost', 'ES': 'Todo está perdido'},
    'Schwarze Wunde': {'EN': 'Black Wound', 'ES': 'Herida Negra'},
    'Blockiert ihren Slot für immer – sie lässt sich nicht auskurieren und kehrt nie ins Wundendeck zurück. Ist das Wundendeck leer, endet das Spiel.':
        {'EN': 'Blocks its slot forever — it cannot be nursed and never returns to the wound deck. Once the wound deck is empty, the game ends.',
         'ES': 'Bloquea su casilla para siempre — no puede curarse y jamás vuelve al mazo de heridas. Si el mazo de heridas se agota, la partida termina.'},
    'Die dreizehnte Wunde war tödlich. Zwölf hat dein Leib getragen, jede an ihrem Platz – für die dreizehnte war keiner mehr frei, und so nahm sie sich alles übrige.':
        {'EN': 'The thirteenth wound was the fatal one. Twelve your body bore, each in its place — for the thirteenth none was left, and so it took all the rest.',
         'ES': 'La decimotercera herida fue mortal. Doce soportó tu cuerpo, cada una en su sitio — para la decimotercera no quedaba ninguno, y así se llevó todo lo demás.'},
    "Euch geb' ich nimmer her": {'EN': 'You I Shall Never Surrender', 'ES': 'Jamás os entregaré'},
    'Mein Los': {'EN': 'My Lot', 'ES': 'Mi suerte'},
    'Etwas ist mir auf der Spur. Ich sollte aufbrechen.':
        {'EN': 'Something is on my trail. I ought to set off.',
         'ES': 'Algo me sigue el rastro. Debería ponerme en marcha.'},
    'Flüstere ein Geheimnis in den Spalt': {'EN': 'Whisper a Secret into the Cleft', 'ES': 'Susurra un secreto en la hendidura'},
    'Freundschaft: Egbert': {'EN': 'Friendship: Egbert', 'ES': 'Amistad: Egbert'},
    'Freundschaft: Gustav': {'EN': 'Friendship: Gustav', 'ES': 'Amistad: Gustav'},
    'Freundschaft: Joshua': {'EN': 'Friendship: Joshua', 'ES': 'Amistad: Joshua'},
    'Freundschaft: Rabia': {'EN': 'Friendship: Rabia', 'ES': 'Amistad: Rabia'},
    'Geheimstudie': {'EN': 'Secret Study', 'ES': 'Estudio secreto'},
    'Geistesblitz beim Gelage': {'EN': 'A Flash of Insight at the Feast', 'ES': 'Un destello de lucidez en el festín'},
    'Gewähre Asyl und nimm Schutzsuchende einer Art auf – Hungerleider, neidende Gelehrte, geächtete Adlige oder Querulanten. Diese Menschen wollen versorgt werden und machen Probleme, falls du das vernachlässigst. Richtig versorgt können sie dir dafür günstig dauerhaftes Einkommen in Form von Vorrat, Wissen, Reliquien oder Kontakten geben.': {'EN': 'Grant asylum and take in seekers of refuge of one kind — Starvelings, envious Scholars, outcast Nobles or Malcontents. These people want to be provided for and cause trouble if you neglect that. Properly provided for, they can give you cheap, lasting income in the form of Supplies, Knowledge, Relics or Contacts.', 'ES': 'Concede asilo y acoge a una clase de solicitantes de refugio: hambrientos, eruditos envidiosos, nobles proscritos o descontentos. Esta gente quiere ser mantenida y dará problemas si lo descuidas. Bien atendida, a cambio puede darte a bajo coste un ingreso duradero en forma de Provisiones, Saber, Reliquias o Contactos.'},
    'Geächtete Adlige aufnehmen': {'EN': 'Take In Outcast Nobles', 'ES': 'Acoger a nobles proscritos'},
    'Ghaol verlangt das große Festmahl': {'EN': 'Ghaol Demands the Great Feast', 'ES': 'Ghaol exige el gran banquete'},
    'Grabungsexpedition': {'EN': 'Excavation Expedition', 'ES': 'Expedición de excavación'},
    'Grabungsstätte': {'EN': 'Excavation Site', 'ES': 'Yacimiento'},
    'Großeinkauf': {'EN': 'Bulk Purchase', 'ES': 'Compra al por mayor'},
    'Großer Seher': {'EN': 'Great Seer', 'ES': 'Gran Vidente'},
    'Großes Sühneopfer': {'EN': 'Great Atonement Offering', 'ES': 'Gran sacrificio expiatorio'},
    'Großgemeinde': {'EN': 'Great Congregation', 'ES': 'Gran congregación'},
    'Gründe einen Kellerverlag, indem du sowohl die Druckerei errichtest als auch ein Verteilnetz aufbaust. Solange du druckst, erhältst du günstig reguläres Geld- und Kontakteinkommen und durch die Bekanntheit mehr Kultisten, aber du wirst auch von den beschlagnahmenden Behörden verfolgt.': {'EN': 'Found a cellar press by both setting up the printworks and building a distribution network. As long as you print, you receive cheap, regular income of Funds and Contacts, and more Cultists through your renown — but you are also pursued by the confiscating authorities.', 'ES': 'Funda una editorial clandestina levantando tanto la imprenta como una red de distribución. Mientras imprimas, recibirás a bajo coste un ingreso regular de Dineros y Contactos, y más Adeptos por tu renombre, pero también te perseguirán las autoridades incautadoras.'},
    'Gustav setzt mir eine neue Identität auf.': {'EN': 'Gustav fits me with a new identity.', 'ES': 'Gustav me coloca una nueva identidad.'},
    'Gustav, der Zeugenschützer': {'EN': 'Gustav, the Witness-Protector', 'ES': 'Gustav, el protector de testigos'},
    'Götzendienst': {'EN': 'Idolatry', 'ES': 'Idolatría'},
})


# Karten-Inhalte H–R (Namen, Beschreibungen, Flavour).
_CARD_STRINGS.update({
    'Hinter dem Rücken wird geflüstert': {'EN': 'Whispers Behind Your Back', 'ES': 'Se susurra a tus espaldas'},
    'Hungerleider': {'EN': 'Starveling', 'ES': 'Hambriento'},
    'Ich fühle mich unverwundbar - doch eines könnte mich vernichten': {'EN': 'I Feel Invulnerable — yet One Thing Could Destroy Me', 'ES': 'Me siento invulnerable — pero una sola cosa podría aniquilarme'},
    'Ich haue besser ab': {'EN': "I'd Best Clear Off", 'ES': 'Mejor me largo'},
    'Ich verschwinde': {'EN': 'I Vanish', 'ES': 'Desaparezco'},
    'Ich werde einmal mehr Frieden finden. Morgen Früh.': {'EN': 'I shall find peace once more. Tomorrow morning.', 'ES': 'Hallaré la paz una vez más. Mañana por la mañana.'},
    'Ich würde ja, aber ich kann nicht. Je HUNGRIGER ich bin, desto rasender werde ich.': {'EN': 'I would, but I cannot. The HUNGRIER I am, the more frenzied I become.', 'ES': 'Querría, pero no puedo. Cuanto más HAMBRIENTO estoy, más frenético me vuelvo.'},
    'Ihm Leben einhauchen': {'EN': 'Breathe Life into It', 'ES': 'Insuflarle vida'},
    'Ihr Zorn wächst und wächst': {'EN': 'Their Wrath Grows and Grows', 'ES': 'Su ira crece y crece'},
    'Im Namen der Blutgötter': {'EN': 'In the Name of the Blood Gods', 'ES': 'En nombre de los Dioses de Sangre'},
    'Informantentum': {'EN': 'Informant Ring', 'ES': 'Red de informantes'},
    'Informationsbörse': {'EN': 'Information Exchange', 'ES': 'Lonja de información'},
    'Investiere in einen Kirchenbau': {'EN': 'Invest in Building a Church', 'ES': 'Invierte en la construcción de una iglesia'},
    'Investiere in einen kleinen Teeladen': {'EN': 'Invest in a Small Tea Shop', 'ES': 'Invierte en una pequeña tienda de té'},
    'Investment': {'EN': 'Investment', 'ES': 'Inversión'},
    'Je mehr Beute ich sehe, desto größer wird mein Hunger': {'EN': 'The More Plunder I See, the Greater My Hunger Grows', 'ES': 'Cuanta más presa veo, mayor se hace mi hambre'},
    'Joshua, mein treuer Buchhalter': {'EN': 'Joshua, My Loyal Bookkeeper', 'ES': 'Joshua, mi fiel contable'},
    'Kaufe ein sonderbares Ei': {'EN': 'Buy a Curious Egg', 'ES': 'Compra un huevo extraño'},
    'Keine Gnade': {'EN': 'No Mercy', 'ES': 'Sin piedad'},
    'Kellerverlag gründen': {'EN': 'Found a Cellar Press', 'ES': 'Fundar una editorial clandestina'},
    'Kennen wir den da überhaupt?': {'EN': 'Do We Even Know That One?', 'ES': '¿Acaso conocemos a ese?'},
    'Knochenverwertung': {'EN': 'Bone Salvage', 'ES': 'Aprovechamiento de huesos'},
    'Konstruktion auf dem Land': {'EN': 'Construction in the Country', 'ES': 'Construcción en el campo'},
    'Konstruktion im Stadtzentrum': {'EN': 'Construction in the City Centre', 'ES': 'Construcción en el centro de la ciudad'},
    'Kontaktpflege': {'EN': 'Cultivating Contacts', 'ES': 'Cultivo de contactos'},
    'Kreuzfragen': {'EN': 'Cross-Questioning', 'ES': 'Interrogatorio cruzado'},
    'Kräuterkunde': {'EN': 'Herblore', 'ES': 'Herbología'},
    'Kultopfer': {'EN': 'Sacrifice', 'ES': 'Ofrenda de culto'},
    'Lass die Ketten los': {'EN': 'Loose the Chains', 'ES': 'Suelta las cadenas'},
    'Lege die todbringenden Rächer der Götter in Ketten und nutze sie als Schutzschild oder als Quelle von Reliquien. Benötigt KEINEN Blutmond.': {'EN': 'Lay the death-bringing Scourges of the Gods in chains and use them as a shield or a source of Relics. Requires NO Blood Moon.', 'ES': 'Encadena a los letales Azotes de los Dioses y úsalos como escudo o como fuente de reliquias. NO necesita Luna de Sangre.'},
    'Lege einen bindenden Schwur über Optionen deiner Wahl ab. Gewählte Optionen musst du zwingend jede Runde nutzen, werden aber 50% günstiger.': {'EN': 'Swear a binding oath over options of your choice. Chosen options you must use every round without fail, but they become 50% cheaper.', 'ES': 'Presta un juramento vinculante sobre las opciones que elijas. Las opciones elegidas tendrás que usarlas obligatoriamente cada ronda, pero serán un 50% más baratas.'},
    'Liegt fest auf Speicher 1 – ohne Geld-Voraussetzung. Sollte dort schon eine Karte liegen, wird sie weggeschoben.': {'EN': 'Fixed in Vault 1 — without a Funds requirement. If a card already lies there, it is pushed away.', 'ES': 'Queda fija en la Bóveda 1 – sin requisito de Dineros. Si ya hubiera allí una carta, esta es apartada.'},
    'Liegt fest auf Speicher 2 – ohne Geld-Voraussetzung. Sollte dort schon eine Karte liegen, wird sie weggeschoben.': {'EN': 'Fixed in Vault 2 — without a Funds requirement. If a card already lies there, it is pushed away.', 'ES': 'Queda fija en la Bóveda 2 – sin requisito de Dineros. Si ya hubiera allí una carta, esta es apartada.'},
    'Locktaktik': {'EN': 'Bait Tactic', 'ES': 'Táctica de señuelo'},
    'Mache ihn mit unserer Zivilisation bekannt.': {'EN': 'Acquaint him with our civilisation.', 'ES': 'Familiarízalo con nuestra civilización.'},
    'Manuskripthandel': {'EN': 'Manuscript Trade', 'ES': 'Comercio de manuscritos'},
    'Marktstand': {'EN': 'Market Stall', 'ES': 'Puesto de mercado'},
    'Mein Pulver': {'EN': 'My Powder', 'ES': 'Mi polvo'},
    'Militärantwort': {'EN': 'Military Response', 'ES': 'Respuesta militar'},
    'Mittellose Hungerleider aufnehmen': {'EN': 'Take In Penniless Starvelings', 'ES': 'Acoger a hambrientos indigentes'},
    'Morgengrauen': {'EN': 'Daybreak', 'ES': 'Amanecer'},
    'Namen lösen sich auf': {'EN': 'Names Dissolve', 'ES': 'Los nombres se disuelven'},
    'Neidende Gelehrte aufnehmen': {'EN': 'Take In Envious Scholars', 'ES': 'Acoger a eruditos envidiosos'},
    'Neidender Gelehrter': {'EN': 'Envious Scholar', 'ES': 'Erudito Envidioso'},
    'Auferweckung der Namenlosen': {'EN': 'Raising of the Nameless', 'ES': 'Resurrección de los Sin Nombre'},
    'Netzwerk': {'EN': 'Network', 'ES': 'Red'},
    'Netzwerk liquidieren': {'EN': 'Liquidate the Network', 'ES': 'Liquidar la red'},
    'Nie genug, niemals genug': {'EN': 'Never Enough, Never Enough', 'ES': 'Nunca basta, nunca es suficiente'},
    'Niemand mehr, der dich hält': {'EN': 'No One Left to Hold You', 'ES': 'Ya no queda nadie que te sostenga'},
    'Nur noch ein Freund bleibt - Nyarlathotep': {'EN': 'Only One Friend Remains — Nyarlathotep', 'ES': 'Solo queda un amigo — Nyarlathotep'},
    'Okkulte Forschung': {'EN': 'Occult Research', 'ES': 'Investigación oculta'},
    'Operation: Alte Freunde aufspüren': {'EN': 'Scheme: Track Down Old Friends', 'ES': 'Ardid: Rastrear a viejos amigos'},
    'Operation: Asyl-Netzwerk': {'EN': 'Scheme: Asylum Network', 'ES': 'Ardid: Red de asilo'},
    'Operation: Erstes Ritual': {'EN': 'Scheme: First Rite', 'ES': 'Ardid: Primer Rito'},
    'Operation: Großer Aufstand': {'EN': 'Scheme: Great Uprising', 'ES': 'Ardid: Gran Levantamiento'},
    'Operation: Kirchenbau': {'EN': 'Scheme: Church-Building', 'ES': 'Ardid: Construcción de iglesia'},
    'Operation: Ritual der Ketten': {'EN': 'Scheme: Rite of Chains', 'ES': 'Ardid: Rito de las Cadenas'},
    'Operation: Ritual der Langen Hand': {'EN': 'Scheme: Rite of the Long Hand', 'ES': 'Ardid: Rito de la Mano Larga'},
    'Operation: Ritual des Schwarzen Spiegels': {'EN': 'Scheme: Rite of the Black Mirror', 'ES': 'Ardid: Rito del Espejo Negro'},
    'Operation: Ritual des Trabanten': {'EN': 'Scheme: Rite of the Satellite', 'ES': 'Ardid: Rito del Satélite'},
    'Operation: Ritual des Wächters': {'EN': 'Scheme: Rite of the Guardian', 'ES': 'Ardid: Rito del Guardián'},
    'Operation: Untergrundpresse': {'EN': 'Scheme: Underground Press', 'ES': 'Ardid: Prensa clandestina'},
    'Orta, die Familienanwältin': {'EN': 'Orta, the Family Lawyer', 'ES': 'Orta, la abogada de familia'},
    'Plündere das Heiligtum': {'EN': 'Plunder the Sanctuary', 'ES': 'Saquea el santuario'},
    'Plündere den Präsidentenpalast': {'EN': 'Plunder the Presidential Palace', 'ES': 'Saquea el palacio presidencial'},
    'Plünderung': {'EN': 'Pillage', 'ES': 'Pillaje'},
    'Trophäe für den Kommissar': {'EN': 'A Trophy for the Commissioner', 'ES': 'Trofeo para el comisario'},
    'Prophet': {'EN': 'Prophet', 'ES': 'Profeta'},
    'Präzisionszugriff': {'EN': 'Precision Strike', 'ES': 'Golpe de precisión'},
    'Querulanten aufnehmen': {'EN': 'Take In Malcontents', 'ES': 'Acoger a descontentos'},
    'Rabia, ein Parasit': {'EN': 'Rabia, a Parasite', 'ES': 'Rabia, un parásito'},
    'Raserei': {'EN': 'Frenzy', 'ES': 'Frenesí'},
    'Reliquie einschmelzen': {'EN': 'Melt Down a Relic', 'ES': 'Fundir una reliquia'},
    'Reliquie verstecken': {'EN': 'Hide a Relic', 'ES': 'Esconder una reliquia'},
    'Reliquie verteilen': {'EN': 'Distribute a Relic', 'ES': 'Repartir una reliquia'},
    'Reste des Golems ergattern': {'EN': "Snatch the Golem's Remains", 'ES': 'Hacerse con los restos del gólem'},
    'Risse ziehen durch den Verstand': {'EN': 'Cracks Run Through the Mind', 'ES': 'Las grietas recorren la mente'},
    'Ritual der Ketten': {'EN': 'Rite of Chains', 'ES': 'Rito de las Cadenas'},
    'Ritual der Langen Hand': {'EN': 'Rite of the Long Hand', 'ES': 'Rito de la Mano Larga'},
    'Ritual des Schwarzen Spiegels': {'EN': 'Rite of the Black Mirror', 'ES': 'Rito del Espejo Negro'},
    'Ritual des Trabanten': {'EN': 'Rite of the Satellite', 'ES': 'Rito del Satélite'},
    'Ritual des Wächters': {'EN': 'Rite of the Guardian', 'ES': 'Rito del Guardián'},
    'Ritual: Stille Zeremonie': {'EN': 'Rite: Silent Ceremony', 'ES': 'Rito: Ceremonia silenciosa'},
    'Ritual: Öffentliche Agitation': {'EN': 'Rite: Public Agitation', 'ES': 'Rito: Agitación pública'},
    'Rückzug': {'EN': 'Retreat', 'ES': 'Retirada'},
})


# Karten-Inhalte S–Z (Namen, Beschreibungen, Flavour).
_CARD_STRINGS.update({
    'Sammlerverbund': {'EN': "Collectors' League", 'ES': 'Liga de coleccionistas'},
    'Schließer': {'EN': 'Warden', 'ES': 'Carcelero'},
    'Schmugglerring in der Sakristei gewähren': {'EN': 'Allow a Smuggling Ring in the Sacristy', 'ES': 'Permitir una red de contrabando en la sacristía'},
    'Schritt 1 von 2. Nach der Nutzung wählst du zwischen zwei Fortsetzungen.': {'EN': 'Step 1 of 2. After using it, you choose between two continuations.', 'ES': 'Paso 1 de 2. Tras usarla, eliges entre dos continuaciones.'},
    'Schritt 2 von 2 – Weg A': {'EN': 'Step 2 of 2 — Path A', 'ES': 'Paso 2 de 2 – Vía A'},
    'Schritt 2 von 2 – Weg B': {'EN': 'Step 2 of 2 — Path B', 'ES': 'Paso 2 de 2 – Vía B'},
    'Schwarze Prozession': {'EN': 'Black Procession', 'ES': 'Procesión Negra'},
    'Der Einfall meines Lebens': {'EN': 'The Idea of My Life', 'ES': 'La idea de mi vida'},

    # ── Jobkarte „Mein täglich Brot?" und ihre sechs Berufe ───────────────────
    'Mein täglich Brot?': {'EN': 'My Daily Bread?', 'ES': '¿Mi pan de cada día?'},
    'Der Broterwerb': {'EN': 'Making a Living', 'ES': 'El sustento'},
    'Ich habe so viel Zeit, was fange ich damit an?':
        {'EN': 'I have so much time on my hands — what am I to do with it?',
         'ES': 'Tengo tanto tiempo… ¿qué hago con él?'},
    'Beruf': {'EN': 'Trade', 'ES': 'Oficio'},
    'Tagelöhner': {'EN': 'Day Labourer', 'ES': 'Jornalero'},
    'Habe ich heute ein paar Stunden? Ich könnte mich ausbeuten lassen.':
        {'EN': 'Have I got a few hours today? I could let myself be worked to the bone.',
         'ES': '¿Me sobran unas horas hoy? Podría dejar que me explotaran.'},
    'Selbstversorger': {'EN': 'Subsistence Farmer', 'ES': 'Hortelano'},
    'Man erntet, was man sät. Immer wieder.':
        {'EN': 'You reap what you sow. Again and again.',
         'ES': 'Se cosecha lo que se siembra. Una y otra vez.'},
    'Aufpasser in der Grube': {'EN': 'Minder at the Pit', 'ES': 'Guardián del foso'},
    'Hier treffen Fäuste auf Fäuste, manchmal auf Nasen, alles gegen Geld oder Bier. Tja, man lernt hier so einiges Gesindel kennen. Ich soll den Laden zusammenhalten und notfalls eine ausbrechende Faust gewaltsam stoppen.':
        {'EN': 'Here fists meet fists, sometimes noses, all of it for money or '
               'beer. Well — one gets to know a fair bit of riffraff down here. '
               'My job is to hold the place together and, if need be, to stop a '
               'stray fist by force.',
         'ES': 'Aquí los puños topan con puños, a veces con narices, y todo por '
               'dinero o por cerveza. En fin, uno llega a conocer a bastante '
               'gentuza. Lo mío es que el local no se venga abajo y, si hace '
               'falta, parar por la fuerza un puño que se desmande.'},
    'Dockarbeiter': {'EN': 'Dockhand', 'ES': 'Estibador'},
    # DE gekürzt (der Satz „Der Zoll merkt sich Gesichter." ist entfallen);
    # EN/ES 2026-08-08 nachgezogen.
    'Aus Übersee kommen seltsame Kisten, und nicht alles, was aus einer zerbrochenen fällt, wird vermisst.':
        {'EN': 'Strange crates come from overseas, and not everything that falls out of a broken one is ever missed.', 'ES': 'De ultramar llegan cajas extrañas, y no todo lo que cae de una rota se echa en falta.'},
    'Horcher auf eigene Faust': {'EN': 'Listener on My Own Account', 'ES': 'Escucha por cuenta propia'},
    'Der Horcher an der Wand - Hält bald den Hebel in der Hand.':
        {'EN': 'The listener at the wall — soon holds the leverage after all.',
         'ES': 'El que escucha tras la pared, pronto tendrá la llave del poder.'},
    'Matrose': {'EN': 'Sailor', 'ES': 'Marinero'},
    # DE neu geschrieben (vorher: „… ist die Stadt dieselbe und ich habe Geld
    # in der Tasche.") – EN/ES 2026-08-08 nachgezogen.
    'Eine Heuer, eine Fahrt. Wenn ich wiederkomme, liegt hoffentlich ein Stein noch auf dem anderen.':
        {'EN': 'One wage, one voyage. When I come back, let us hope one stone still stands upon another.', 'ES': 'Una soldada, una singladura. Cuando vuelva, ojalá quede aún piedra sobre piedra.'},
    'Stürme die Stadtkasse': {'EN': 'Storm the City Treasury', 'ES': 'Asalta el arca municipal'},
    'Erschleiche dir ein Kanonikat': {'EN': 'Wangle Yourself a Canonry', 'ES': 'Agénciate una canonjía'},
    'Durchwache die Nacht am Kai': {'EN': 'Keep Vigil the Night Through on the Quay', 'ES': 'Vela la noche entera en el muelle'},
    'Beginnt die Abreise': {'EN': 'Begins the Departure', 'ES': 'Inicia la marcha'},
    'Sobald du diese Karte nutzt, beginnt das Packen – auch wenn du die üblichen Voraussetzungen (je 1 Geld, Vorrat, Reliquie) nicht erfüllst. Ab dann zählt jeder Zug.':
        {'EN': 'As soon as you use this card the packing begins — even if you do not meet the usual requirements (1 each of Funds, Supplies, Relic). From then on every turn counts.', 'ES': 'En cuanto uses esta carta comienza el empaque, aunque no cumplas los requisitos habituales (1 de Dinero, 1 de Provisión y 1 de Reliquia). Desde entonces, cada turno cuenta.'},
    'Hungerpredigt': {'EN': 'Sermon of Hunger', 'ES': 'Sermón del hambre'},
    'Verbring eine Nacht im Sperrarchiv': {'EN': 'Spend a Night in the Restricted Archive', 'ES': 'Pasa una noche en el archivo vedado'},
    'Festmahl für den Kommissar': {'EN': 'A Feast for the Commissioner', 'ES': 'Festín para el comisario'},
    'Gib die Heiltümer zurück': {'EN': 'Give Back the Hallows', 'ES': 'Devuelve los santos tesoros'},
    'Streue Salz auf die Schwelle': {'EN': 'Scatter Salt on the Threshold', 'ES': 'Esparce sal en el umbral'},
    'Lies die Litanei rückwärts': {'EN': 'Read the Litany Backwards', 'ES': 'Lee la letanía al revés'},
    'Kornkammer der Diözese': {'EN': 'Granary of the Diocese', 'ES': 'Granero de la diócesis'},
    'Leergeräumter Friedhof': {'EN': 'Emptied Graveyard', 'ES': 'Cementerio vaciado'},
    'Ein Schwächeanfall': {'EN': 'A Fainting Spell', 'ES': 'Un desfallecimiento'},
    'Meine Wunde': {'EN': 'My Wound', 'ES': 'Mi herida'},
    'Schwächeanfall': {'EN': 'Fainting Spell', 'ES': 'Desfallecimiento'},
    'Nutzen = ausschlafen: kostet 5 Züge, dann ist der Anfall für immer weg. Liegen lassen kostet nur 3 Züge – aber bei jedem Umlauf aufs Neue.':
        {'EN': 'Using it = sleeping it off: costs 5 turns, and then the spell is gone for ever. Leaving it lying costs only 3 turns — but anew with every circuit.', 'ES': 'Usarla = dormirla: cuesta 5 turnos, y entonces el desfallecimiento desaparece para siempre. Dejarla estar cuesta solo 3 turnos, pero de nuevo en cada vuelta.'},
    'Blockiert dauerhaft ihren Slot – andere Karten überspringen ihn. Auskurieren kostet 10 Vorrat und 1 Zug, danach ist der Platz wieder frei und die Wunde geht zurück ins Deck.':
        {'EN': 'Permanently blocks its slot — other cards skip it. Healing costs 10 Supplies and 1 turn; afterwards the place is free again and the Wound goes back into the deck.', 'ES': 'Bloquea de modo permanente su casilla: las demás cartas la saltan. Curarla cuesta 10 de Provisiones y 1 turno; después la casilla vuelve a quedar libre y la Herida regresa al mazo.'},
    'Sie lauschen mir…': {'EN': 'They Listen to Me…', 'ES': 'Me prestan oído…'},
    'Sie nennen dich "Gebetsmühle"': {'EN': 'They Call You "Prayer-Wheel"', 'ES': 'Te llaman "molinillo de rezos"'},
    'Sie wissen schon zu viel': {'EN': 'They Already Know Too Much', 'ES': 'Ya saben demasiado'},
    'Sie wächst über alle Maßen': {'EN': 'It Grows Beyond All Measure', 'ES': 'Crece más allá de toda medida'},
    'So lange her nun schon - wo bleibt er?': {'EN': 'So Long Ago Now — Where Is He?', 'ES': 'Cuánto tiempo ha pasado ya — ¿dónde se ha metido?'},
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten – live.': {'EN': 'While this card is visible, its Cultist cost drops for every Cultist spent elsewhere — live.', 'ES': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte – en vivo.'},
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten.': {'EN': 'While this card is visible, its Cultist cost drops for every Cultist spent elsewhere.', 'ES': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte.'},
    'Solange diese Karte sichtbar liegt, bringt jeder Zug +1 Kultist. Die automatischen Züge einer Zug-Karte zählen mit – eine „5 Züge"-Karte predigt fünfmal.': {'EN': 'While this card lies visible, every turn brings +1 Cultist. The automatic turns of a turn-card count too — a "5 turns" card preaches five times.', 'ES': 'Mientras esta carta yazca visible, cada turno aporta +1 Adepto. Los turnos automáticos de una carta de turnos también cuentan: una carta de «5 turnos» predica cinco veces.'},
    'Solange sichtbar: +3 Kontakt im Produkt jeder Nicht-Ritual-Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl).': {'EN': 'While visible: +3 Contact in the Product of every non-Rite Scheme (Church-Building, Underground Press, Great Uprising, Asylum).', 'ES': 'Mientras esté visible: +3 Contacto en el Producto de todo Ardid que no sea Rito (Construcción de iglesia, Prensa clandestina, Gran Levantamiento, Asilo).'},
    'Solange sichtbar: alle Gottesoptionen und alle abwendbaren Gefahren erhalten 20% Rabatt. Beim Mischen erhältst du eine Verletzung.': {'EN': 'While visible: all Divine Options and all perils that can be fended off receive 20% off. At each shuffle you gain a Wound.', 'ES': 'Mientras esté visible: todas las opciones divinas y todos los peligros que pueden repelerse reciben un 20% de descuento. Al barajar, recibes una Herida.'},
    'Solange sichtbar: alle Vorräte auf Edukten werden recycelt (nicht verbraucht). Einmal benutzbar: wähle eine sichtbare Option, die 20% RABATT erhält (nicht passive, nicht wenn schon 50% Rabatt). Danach geht diese Karte auf die Ablage.': {'EN': 'While visible: all Supplies in Reagents are recycled (not consumed). Usable once: choose a visible option to receive 20% OFF (not passive, not if already at 50% off). Afterwards this card goes to the Discard.', 'ES': 'Mientras esté visible: todas las Provisiones en Reactivos se reciclan (no se consumen). Usable una vez: elige una opción visible que reciba un 20% DESC. (no pasiva, no si ya tiene 50% de descuento). Después, esta carta va al descarte.'},
    'Solange sichtbar: alle „Benötigt Blutmond"-Optionen und Rituale sind nutzbar, auch ohne normale Blutmond-Karte im Slot.': {'EN': 'While visible: all "Requires Blood Moon" options and Rites are usable, even without a normal Blood Moon card in a slot.', 'ES': 'Mientras esté visible: todas las opciones y Ritos que «Necesitan Luna de Sangre» pueden usarse, incluso sin una carta normal de Luna de Sangre en una casilla.'},
    'Spiegelschliff: Privat oder öffentlich?': {'EN': 'Mirror-Grinding: Private or Public?', 'ES': 'Tallado del espejo: ¿privado o público?'},
    'Spuren verwischen': {'EN': 'Cover Your Tracks', 'ES': 'Borrar las huellas'},
    'Staatsstreich': {'EN': "Coup d'État", 'ES': 'Golpe de Estado'},
    'Stelle einen Freund dem Fremden vor': {'EN': 'Introduce a Friend to the Stranger', 'ES': 'Presenta a un amigo al Forastero'},
    'Speisung der Zehn bis Fünfzehn': {'EN': 'Feeding of the Ten to Fifteen', 'ES': 'Los panes para diez o quince'},
    'Straßenpredigt': {'EN': 'Street Sermon', 'ES': 'Sermón callejero'},
    'Söldner anheuern': {'EN': 'Hire Mercenaries', 'ES': 'Contratar mercenarios'},
    'Titus sucht nach einigen Namen': {'EN': 'Titus Searches for a Few Names', 'ES': 'Titus busca algunos nombres'},
    'Titus, mein Kontakt ins Ausland': {'EN': 'Titus, My Contact Abroad', 'ES': 'Titus, mi contacto en el extranjero'},
    'Tsaa-Lung ringelt sich aus dem Dampf': {'EN': 'Tsaa-Lung Coils Out of the Steam', 'ES': 'Tsaa-Lung se enrosca saliendo del vapor'},
    'Unerbittlicher Rächer der Götter': {'EN': 'Relentless Scourge of the Gods', 'ES': 'Azote implacable de los Dioses'},
    'Unruhen anstiften': {'EN': 'Stir Up Unrest', 'ES': 'Instigar disturbios'},
    'Unsägliches Verlangen': {'EN': 'Unspeakable Craving', 'ES': 'Ansia indecible'},
    'Verbotene Zeremonie': {'EN': 'Forbidden Ceremony', 'ES': 'Ceremonia prohibida'},
    'Verkauf ans Museum': {'EN': 'Sale to the Museum', 'ES': 'Venta al museo'},
    'Vernetzung': {'EN': 'Networking', 'ES': 'Interconexión'},
    'Verteilungsnetzwerk aufbauen': {'EN': 'Build a Distribution Network', 'ES': 'Construir una red de distribución'},
    'Vorräte teilen': {'EN': 'Share Supplies', 'ES': 'Compartir provisiones'},
    'Vraghul, der Schlund, sprengt den Keller': {'EN': 'Vraghul, the Maw, Bursts the Cellar', 'ES': 'Vraghul, las Fauces, revienta el sótano'},
    'Wandelt Gefahren': {'EN': 'Transmutes Perils', 'ES': 'Transmuta peligros'},
    'Warenumleitung': {'EN': 'Goods Diversion', 'ES': 'Desvío de mercancías'},
    'Wer ihn trifft, kehrt nicht wieder': {'EN': 'Whoever Meets Him Returns No More', 'ES': 'Quien se cruza con él no vuelve jamás'},
    'Werbung im Rathaus': {'EN': 'Recruitment at the Town Hall', 'ES': 'Reclutamiento en el ayuntamiento'},
    'Wiederverwertung': {'EN': 'Recycling', 'ES': 'Reciclaje'},
    'Wilderei': {'EN': 'Poaching', 'ES': 'Caza furtiva'},
    'Wir kopieren und verbreiten': {'EN': 'We Copy and Distribute', 'ES': 'Copiamos y difundimos'},
    'Wir werden bekannt. Ist dies sichtbar, sind alle Kultisten in Produkten verdoppelt.': {'EN': 'We grow renowned. While this is visible, all Cultists in Products are doubled.', 'ES': 'Ganamos renombre. Si esto está visible, todos los Adeptos en los Productos se duplican.'},
    "Xa'thuum quillt aus dem Spalt hervor": {'EN': "Xa'thuum Wells Up from the Cleft", 'ES': "Xa'thuum brota de la hendidura"},
    'Zwinge den Erdtrabanten zum Halt, um den Einfluss des Blutmondes zu verlängern. Dies macht dich außerdem stärker, könnte aber in einer Katastrophe enden': {'EN': "Force the earth's satellite to halt, to prolong the Blood Moon's influence. This also makes you stronger, but could end in catastrophe.", 'ES': 'Obliga al satélite de la Tierra a detenerse para prolongar la influencia de la Luna de Sangre. Esto además te hace más fuerte, pero podría acabar en catástrofe'},
    '…Also spreche ich': {'EN': '…So I Speak', 'ES': '…Así hablo yo'},
})


# Karten-Inhalte: Nachzügler (auch dynamisch im Renderer gebaut: Kombi-Formel,
# Max-Gefahr-Ziele, leer_text).
_CARD_STRINGS.update({
    'Blutmond': {'EN': 'Blood Moon', 'ES': 'Luna de Sangre'},
    # Gefahrennamen in Effektzeilen (carddata.GEFAHR_FX_NAMEN) – die Gefahr,
    # nicht die Ressource: die Razzia sinkt, der Verdachtsvorrat nicht.
    'höchste Gefahr': {'EN': 'the highest Peril', 'ES': 'el peligro máximo'},
    'Razzia-Gefahr': {'EN': 'Raid Peril', 'ES': 'Peligro de Redada'},
    'deine Fresssucht': {'EN': 'your Gluttony', 'ES': 'tu gula'},
    # Kombi-Formel: seit dem Umbau auf formel_teile (carddata.KOMBI_GROUPS)
    # wird jedes Wort EINZELN übersetzt und ist einzeln hoverbar. Der frühere
    # Gesamtsatz ist deshalb entfallen; 'Netzwerk' und 'Beschlagnahmung' stehen
    # schon weiter oben.
    'Druckerei': {'EN': 'Printworks', 'ES': 'Imprenta'},
    'Verbreiten': {'EN': 'Distribute', 'ES': 'Difundir'},
    'Bei Benutzung: wähle eine beliebige sichtbare Option – sie erhält ab jetzt 20% Rabatt.':
        {'EN': 'When used: choose any visible option — it receives 20% off from now on.', 'ES': 'Al usarla: elige cualquier opción visible – recibirá desde ahora un 20% de descuento.'},
    'Bei Erzeugung: alle Verdacht-Gefahren werden direkt auf die Ablage verlegt (kein Upgrade ausgelöst). Solange diese Karte irgendwo im Spiel ist: Verdacht-Gefahren bleiben beim Mischen auf der Ablage.':
        {'EN': 'On creation: all Suspicion perils are moved directly to the Discard (no upgrade triggered). While this card is anywhere in play: Suspicion perils stay on the Discard at each shuffle.', 'ES': 'Al generarse: todos los peligros de Sospecha se trasladan directamente al descarte (sin desencadenar mejora). Mientras esta carta esté en cualquier lugar del juego: los peligros de Sospecha permanecen en el descarte al barajar.'},
})


# Niederlage-Flavour (carddata.GAME_OVER_TEXTS) + Flucht-Popup – über TCard gezeigt.
_CARD_STRINGS.update({
    # Voraussetzungen auf der Mittellinie (Hover über die Kreise)
    'Diese Ressourcen benötigst du, um diese Option überhaupt nutzen zu können. Sie werden dir nicht abgezogen.':
        {'EN': 'You need these resources merely to be able to use this option at all. They are not deducted from you.', 'ES': 'Necesitas estos recursos solo para poder utilizar esta opción. No se te descuentan.'},
})

# ─────────────────────────────────────────────────────────────────────────────
# TAG-LOSE TOOLTIPS (cards.FLAG_TIP_BY_KEY, zweite Hälfte)
#
# Tooltips ohne eigenen Chip: die Symbole der Folgekarten- und Kombizeilen, die
# Recycling-Symbole auf den Ressourcenkreisen, die Freundschafts-Flags und ein
# paar Einzelfälle. Sie laufen wie jeder Kartentext durch TCard, standen aber
# bis 2026-08-08 in keinem Glossar – der Prüfer sammelte sie nicht ein
# (Blindfleck, siehe _dev/_check_translations.py). Jetzt sind sie erfasst;
# EN/ES stehen bewusst auf 'xxx' und warten auf den Übersetzungsdurchgang.
# ─────────────────────────────────────────────────────────────────────────────
_CARD_STRINGS.update({
    # Symbole der Folgekarten-/Kombizeilen
    '↑ – Diese Folgekarte wird oben auf den Nachziehstapel gelegt.':
        {'EN': '↑ — This follow-up card is laid on top of the Draw pile.', 'ES': '↑ – Esta carta sucesora se coloca en lo alto del montón de robo.'},
    '↓ – Diese Folgekarte wird auf den Ablagestapel gelegt.':
        {'EN': '↓ — This follow-up card is laid on the Discard pile.', 'ES': '↓ – Esta carta sucesora se coloca en el montón de descarte.'},
    '→ – Diese Karte verwandelt sich nach der Nutzung in die genannte Karte.':
        {'EN': '→ — After use, this card turns into the card named.', 'ES': '→ – Tras su uso, esta carta se transforma en la carta nombrada.'},
    '× – Die genannte Karte wird aus dem Spiel entfernt (bei „(1×)“ nur ein einzelnes Exemplar, sonst alle).':
        {'EN': '× — The card named is removed from the game (with “(1×)” only a single copy, otherwise all of them).', 'ES': '× – La carta nombrada se retira del juego (con «(1×)», solo un ejemplar; en otro caso, todos).'},
    '+ – UND: alle genannten Folgekarten entstehen gemeinsam.':
        {'EN': '+ — AND: all the follow-up cards named arise together.', 'ES': '+ – Y: todas las cartas sucesoras nombradas surgen juntas.'},
    '/ – ODER: du wählst genau eine der genannten Karten aus.':
        {'EN': '/ — OR: you choose exactly one of the cards named.', 'ES': '/ – O: eliges exactamente una de las cartas nombradas.'},
    '+ / = – Diese Karten werden zusammengeführt: wählst du sie im selben Zug gemeinsam aus, verschmelzen sie zum Ergebnis rechts vom =.':
        {'EN': '+ / = — These cards are brought together: if you select them jointly in the same turn, they merge into the result to the right of the =.', 'ES': '+ / = – Estas cartas se juntan: si las seleccionas a la vez en el mismo turno, se funden en el resultado a la derecha del =.'},
    # Recycling-/Unendlich-Symbole auf den Ressourcenkreisen
    'Lege für jedes Symbol eine verbrauchbare Ressource dieses Typs auf den Ablagestapel.':
        {'EN': 'For each symbol, lay one consumable resource of this type on the Discard pile.', 'ES': 'Por cada símbolo, deposita en el montón de descarte un recurso consumible de este tipo.'},
    'Verbrauche für jedes Symbol eine wiederkehrende Ressource dieses Typs aus deinem Deck.':
        {'EN': 'For each symbol, consume one recurring resource of this type out of your deck.', 'ES': 'Por cada símbolo, consume de tu mazo un recurso recurrente de este tipo.'},
    'Lege für jedes Symbol eine verbrauchbare Ressource dieses Typs auf den Ablagestapel, anstatt die Ressource direkt zu erhalten.':
        {'EN': 'For each symbol, lay one consumable resource of this type on the Discard pile instead of receiving the resource directly.', 'ES': 'Por cada símbolo, deposita en el montón de descarte un recurso consumible de este tipo, en vez de recibir el recurso directamente.'},
    'Lege für jedes Symbol eine unverbrauchbare Ressource dieses Typs auf den Ablagestapel.':
        {'EN': 'For each symbol, lay one unconsumable resource of this type on the Discard pile.', 'ES': 'Por cada símbolo, deposita en el montón de descarte un recurso inconsumible de este tipo.'},
    # Freundschaften und Einzelfälle
    'Egbert, der Betörer – aktive Freundschaft.':
        {'EN': 'Egbert, the Beguiler — an active friendship.', 'ES': 'Egbert, el Embaucador – amistad activa.'},
    'Solange sichtbar: jede Nicht-Ritual-Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl) produziert +3 Kontakt zusätzlich.':
        {'EN': 'While visible: every non-Rite Scheme (Church-Building, Underground Press, Great Uprising, Asylum) produces +3 Contact on top.', 'ES': 'Mientras esté visible: todo Ardid que no sea Rito (Construcción de iglesia, Prensa clandestina, Gran Levantamiento, Asilo) produce además +3 Contacto.'},
    'Solange sichtbar: alle Gottesoptionen und alle abwendbaren Gefahren erhalten 20% Rabatt.':
        {'EN': 'While visible: all Divine Options and all perils that can be fended off receive 20% off.', 'ES': 'Mientras esté visible: todas las opciones divinas y todos los peligros que pueden repelerse reciben un 20% de descuento.'},
    'Kosten: 80% deines aktuellen Verdachts (live berechnet).':
        {'EN': 'Cost: 80% of your current Suspicion (reckoned live).', 'ES': 'Coste: el 80% de tu Sospecha actual (calculado en vivo).'},
    'Diese Karte legt nach der Nutzung eine oder mehrere Karten in den Nachzieh- oder Ablagestapel.':
        {'EN': 'After use, this card lays one or more cards into the Draw or Discard pile.', 'ES': 'Tras su uso, esta carta deposita una o más cartas en el montón de robo o en el de descarte.'},
    'Teil einer Operation – Stufenkarte einer mehrstufigen Kette.':
        {'EN': 'Part of a Scheme — a stage card of a multi-stage chain.', 'ES': 'Parte de un Ardid: carta de etapa de una cadena de varias etapas.'},
    'Nach Nutzung wird sofort der Zug beendet – nicht klickbar, wenn dieses Auto-Commit eine tödliche Gefahr schöbe.':
        {'EN': 'After use the turn ends at once — not clickable if this auto-commit would push out a lethal peril.', 'ES': 'Tras su uso, el turno termina de inmediato: no se puede pulsar si esa confirmación automática empujara un peligro mortal.'},
    # Ressourcenname und Debug-Charakter, die der Prüfer ebenfalls nie sah
    'Wissensschwelle': {'EN': 'Knowledge threshold', 'ES': 'Umbral de Saber'},
    'DEBUG':           {'EN': 'DEBUG', 'ES': 'DEBUG'},
})

_CARD_STRINGS.update({
    'Die Gier hat dich oberflächlich gemacht. Deinen Drang nach Größerem hast du gegen sinnbefreiten Konsum getauscht. Und selbst diesen konntest du nicht stillen.':
        {'EN': 'Greed has made you shallow. You traded your yearning for something greater against senseless consumption. And even that you could not sate.', 'ES': 'La Avaricia te ha vuelto superficial. Cambiaste tu anhelo de algo mayor por un consumo sin sentido. Y ni siquiera eso pudiste saciar.'},
    'Der unstillbare Hunger hat sein Recht gefordert. Was du nicht sättigen konntest, hat dich aufgefressen – bis von dir nichts blieb als ein hallender Schlund.':
        {'EN': 'The unquenchable hunger has claimed its due. What you could not sate devoured you — until nothing remained of you but an echoing maw.', 'ES': 'El hambre insaciable ha reclamado lo suyo. Lo que no pudiste saciar te devoró — hasta que de ti no quedó más que unas fauces que resuenan.'},
    'Das verbotene Wissen hat deinen Verstand zerrissen. Die Wahrheiten, nach denen du gegriffen hast, waren zu groß für einen menschlichen Geist – sie haben dich ausgelöscht.':
        {'EN': 'The forbidden Knowledge has torn your mind apart. The truths you reached for were too vast for a human spirit — they have blotted you out.', 'ES': 'El Saber prohibido ha desgarrado tu mente. Las verdades que ansiaste asir eran demasiado vastas para un espíritu humano — te han borrado por completo.'},
    'Die Einsamkeit ist vollständig. Alle, die dich hätten retten können, haben sich abgewandt – in dieser totalen Stille endete alles, was du warst.':
        {'EN': 'The solitude is complete. All who might have saved you have turned away — in that utter silence ended everything you were.', 'ES': 'La soledad es absoluta. Todos los que habrían podido salvarte te dieron la espalda — en aquel silencio total terminó todo lo que fuiste.'},
    'Der Rivale hat gesiegt. Dein Kult löste sich auf, deine Gläubigen fanden einen neuen Herrn. Nichts bleibt als die Erinnerung an Macht, die vergangen ist.':
        {'EN': 'The rival has triumphed. Your cult dissolved, your faithful found a new master. Nothing remains but the memory of power now passed.', 'ES': 'El rival ha vencido. Tu culto se disolvió, tus fieles hallaron un nuevo amo. Nada queda salvo el recuerdo de un poder ya pasado.'},
    'Der Zorn der Götter hat dich eingeholt. Die Mächte, die du zu bändigen glaubtest, waren nie gebändigt – ihre Vergeltung war vollständig und ohne Gnade.':
        {'EN': 'The wrath of the gods has caught up with you. The powers you believed yourself to have tamed were never tamed — their retribution was complete and without mercy.', 'ES': 'La ira de los dioses te ha alcanzado. Los poderes que creías haber domado nunca lo estuvieron — su represalia fue total y sin piedad.'},
    'Das Netz hat sich geschlossen. Die Häscher des Gesetzes haben alles aufgedeckt, was du zu verbergen suchtest. Es gab keinen Ausweg – und du hast ihn nicht gefunden.':
        {'EN': "The net has closed. The law's pursuers have uncovered all you sought to hide. There was no way out — and you did not find one.", 'ES': 'La red se ha cerrado. Los esbirros de la ley han descubierto todo lo que tratabas de ocultar. No había salida — y tú no la encontraste.'},
    'Der Aufprall der Götter hat alles hinweggefegt. Was du für Macht hieltest, war nur geliehene Zeit – der Blutmond forderte am Ende seinen Tribut, und du hattest ihm nichts mehr entgegenzusetzen.':
        {'EN': 'The impact of the gods has swept everything away. What you took for power was only borrowed time — in the end the Blood Moon claimed its tribute, and you had nothing left to set against it.', 'ES': 'El Impacto de los Dioses lo ha arrasado todo. Lo que tomabas por poder no era más que tiempo prestado — al final la Luna de Sangre reclamó su tributo, y ya no tenías nada que oponerle.'},
    'Die Flammen, die du entfacht hast, ließen sich nicht mehr löschen. Der Aufstand hat sich verselbstständigt – und du warst das erste Hindernis, das die neue Ordnung aus dem Weg geräumt hat.':
        {'EN': 'The flames you kindled could no longer be quenched. The uprising took on a life of its own — and you were the first obstacle the new order cleared from its path.', 'ES': 'Las llamas que prendiste ya no pudieron apagarse. El levantamiento cobró vida propia — y tú fuiste el primer obstáculo que el nuevo orden apartó de su camino.'},
    'Das Militär hat gesprochen – und sein Urteil lautete: Auslöschen. Alles, was du aufgebaut hast, wurde mit einer einzigen Direktive zu Staub. Gegen Panzer und Verordnungen ist kein Kult gewachsen.':
        {'EN': 'The military has spoken — and its verdict was: annihilation. All you built was turned to dust by a single directive. No cult is a match for tanks and ordinances.', 'ES': 'El ejército ha hablado — y su veredicto fue: exterminio. Todo lo que edificaste se redujo a polvo con una sola directiva. Contra tanques y decretos no hay culto que valga.'},
    'Dein Schicksal war besiegelt. Die Mächte, die du wachgerufen hast, haben sich gegen dich gewandt – und das Ende kam unaufhaltsam.':
        {'EN': 'Your fate was sealed. The powers you roused have turned against you — and the end came unstoppably.', 'ES': 'Tu destino estaba sellado. Los poderes que despertaste se han vuelto contra ti — y el final llegó imparable.'},
    'Deine Flucht steht kurz bevor.':
        {'EN': 'Your Flight is close at hand.', 'ES': 'Tu Huida es inminente.'},
})


# ── Lookup-Funktion ───────────────────────────────────────────────────────────

def TCard(text: str) -> str:
    """Für alle sichtbaren Spielinhalte (Kartennamen, Beschreibungen, Flags,
    Ressourcennamen, Charakter-Infos): gibt den deutschen Originaltext zurück
    wenn Sprache DE ist. Für EN/ES wird das Glossar _CARD_STRINGS befragt; fehlt
    dort ein Eintrag, ist die Übersetzung noch offen → 'xxx'.
    Leere Strings bleiben leer.
    """
    if not text:
        return text
    lang = settings.get('language') or 'DE'
    if lang == 'DE':
        return text
    entry = _CARD_STRINGS.get(text)
    if entry:
        return entry.get(lang) or 'xxx'
    return 'xxx'


def T(key: str, **fmt) -> str:
    """Gibt den übersetzten String für key in der aktuellen Sprache zurück.
    Optionale Format-Argumente werden via str.format(**fmt) eingesetzt.
    Fehlt der Key, wird der Key selbst zurückgegeben (sicherer Fallback).
    """
    lang = settings.get('language') or 'DE'
    entry = _STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry.get('DE') or key
    if fmt:
        try:
            text = text.format(**fmt)
        except (KeyError, IndexError):
            pass
    return text
