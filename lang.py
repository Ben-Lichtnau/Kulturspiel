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
    'pile_shuffle':      {'DE': 'Mischen…',          'EN': 'Shuffling…',    'ES': 'Barajando…'},
    'pile_weitere':      {'DE': 'Weitere Opt.',      'EN': 'Further Opt.',  'ES': 'Más opc.'},
    'pile_weitere_label':{'DE': 'Weitere Opt.: {n}', 'EN': 'Further Opt.: {n}', 'ES': 'Más opc.: {n}'},
    'pile_archiv': {'DE': 'Archiv',            'EN': 'Forsaken-outdated', 'ES': 'Relegadas-outdated'},
    'pile_archiv_label': {'DE': 'Archiv: {n}', 'EN': 'Forsaken: {n}-outdated', 'ES': 'Relegadas: {n}-outdated'},
    'storage_slot':      {'DE': 'Speicher {n}',      'EN': 'Vault {n}',     'ES': 'Bóveda {n}'},

    # ── Ressourcen-Kreise (unten links) – Hover-Erklärtexte ──────────────────
    # PLATZHALTER: aktuell nur der Ressourcenname; echte Erklärtexte folgen.
    'res_desc_geld':     {'DE': 'Geld',     'EN': 'Funds',     'ES': 'Dinero'},
    'res_desc_kultist':  {'DE': 'Kultist',  'EN': 'Cultist',   'ES': 'Adepto'},
    'res_desc_vorrat':   {'DE': 'Vorrat',   'EN': 'Supplies',  'ES': 'Provisión'},
    'res_desc_wissen':   {'DE': 'Wissen',   'EN': 'Knowledge', 'ES': 'Saber'},
    'res_desc_kontakt':  {'DE': 'Kontakt',  'EN': 'Contact',   'ES': 'Contacto'},
    'res_desc_verdacht': {'DE': 'Verdacht', 'EN': 'Suspicion', 'ES': 'Sospecha'},
    'res_desc_reliquie': {'DE': 'Reliquie', 'EN': 'Relic',     'ES': 'Reliquia'},

    # ── Runde-1-Infokarte ────────────────────────────────────────────────────
    'runde1_info': {'DE': 'Diese Runde: alle Optionen auf den Ablagestapel. Kein Gefahrenzuwachs.',
                    'EN': 'This round: all options go to the Discard. Perils do not grow.', 'ES': 'Esta ronda: todas las opciones van al descarte. Los peligros no crecen.'},

    # ── Dual-Overlay ─────────────────────────────────────────────────────────
    'dual_title_pay':    {'DE': 'Zahlung',          'EN': 'Payment',         'ES': 'Pago'},
    'dual_title_gain':   {'DE': 'Ressourcen wählen','EN': 'Choose Resources','ES': 'Elegir recursos'},
    'dual_verb_pay':     {'DE': 'Zahle',            'EN': 'Pay',             'ES': 'Paga'},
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
    'viewing_weitere_auswahl':
        {'DE': 'Wähle eine Karte für den Nachziehstapel', 'EN': 'Choose a card for the Draw pile', 'ES': 'Elige una carta para el montón de robo'},
    'viewing_weitere_behalten':
        {'DE': 'Welche Karten sollen oben im Stapel bleiben?', 'EN': 'Which cards should stay on top of the pile?', 'ES': '¿Qué cartas deben quedar encima del montón?'},
    'viewing_instr_auswahl':
        {'DE': 'Klick: Karte oben auf Nachziehstapel legen   SPACE/ESC: Überspringen',
         'EN': 'Click: place a card on top of the Draw pile   SPACE/ESC: Skip', 'ES': 'Clic: poner una carta encima del montón de robo   ESPACIO/ESC: Omitir'},
    'viewing_instr_behalten':
        {'DE': 'Klick: Markieren/Abwählen   SPACE: Bestätigen   ESC: Alle nach unten',
         'EN': 'Click: Mark/Unmark   SPACE: Confirm   ESC: All to the bottom', 'ES': 'Clic: marcar/desmarcar   ESPACIO: Confirmar   ESC: Todas al fondo'},
    'viewing_archiv_waehlen':
        {'DE': 'Hole eine Karte zurück  –  Leertaste beendet',
         'EN': 'Choose a card to reclaim-outdated', 'ES': 'Elige una carta para recuperar-outdated'},
    'viewing_archiv_opfer':
        {'DE': 'Wähle eine Karte, die sich auflöst',
         'EN': 'xxx', 'ES': 'xxx'},
    'viewing_instr_archiv_waehlen':
        {'DE': 'Karte anklicken = zurückholen  ·  Leertaste = fertig',
         'EN': 'xxx', 'ES': 'xxx'},
    'viewing_instr_archiv_opfer':
        {'DE': 'Der Preis: eine dieser Karten verlässt das Spiel für immer',
         'EN': 'xxx', 'ES': 'xxx'},
    'viewing_archiv_opfer_auto':
        {'DE': 'Die letzten beiden Karten lösen sich auf',
         'EN': 'xxx', 'ES': 'xxx'},
    'viewing_card_drawn':    {'DE': 'gezogen',  'EN': 'drawn',     'ES': 'robada'},
    'viewing_card_discarded':{'DE': 'abgelegt', 'EN': 'discarded', 'ES': 'descartada'},

    # ── Folgekarten-Overlay ──────────────────────────────────────────────────
    'folge_title':   {'DE': 'Wähle eine Folgekarte → {ziel}:', 'EN': 'Choose a follow-up card → {ziel}:', 'ES': 'Elige una carta sucesora → {ziel}:'},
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
    'diff_beltane_desc': {'DE': '+1 Runde Startphase, schnelleres Voranschreiten in der Kampagne.',
                          'EN': '+1 round of grace at the start, faster progress through the campaign.',
                          'ES': '+1 ronda de fase inicial, avance más rápido en la campaña.'},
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
         'EN': 'xxx', 'ES': 'xxx'},

    # ── Steuerungshinweise ───────────────────────────────────────────────────
    'ctrl_header':    {'DE': 'Steuerung:',                          'EN': 'Controls:',                  'ES': 'Controles:'},
    'ctrl_space':     {'DE': 'SPACE  – Zug bestätigen / Vorrücken', 'EN': 'SPACE  – Confirm turn / Advance', 'ES': 'ESPACIO – Confirmar jugada / Avanzar'},
    'ctrl_enter':     {'DE': 'ENTER  – Neu mischen',                'EN': 'ENTER  – Reshuffle',         'ES': 'INTRO – Volver a barajar'},
    'ctrl_esc':       {'DE': 'ESC    – Rückgängig',                 'EN': 'ESC    – Undo',              'ES': 'ESC – Deshacer'},
    'ctrl_r':         {'DE': 'R      – Neustart (nach Niederlage)', 'EN': 'R      – Restart (after defeat)', 'ES': 'R – Reiniciar (tras la derrota)'},
    'ctrl_pile_header':   {'DE': 'Stapel-Klick:',                          'EN': 'Pile click:',                'ES': 'Clic en montón:'},
    'ctrl_pile_kultist':  {'DE': '3× Kultist → Weitere Optionen',          'EN': '3× Cultist → Further Options', 'ES': '3× Adepto → Más opciones'},
    'ctrl_pile_kontakt':  {'DE': '1× Kontakt → Aufgeschobene Optionen',    'EN': '1× Contact → Forsaken Options', 'ES': '1× Contacto → Opciones relegadas'},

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
    'card_fx_erleuchtung':
        {'DE': 'Alle Karten sichtbar', 'EN': 'All cards visible', 'ES': 'Todas las cartas visibles'},
    'card_fx_erleuchtung_discard':
        {'DE': 'Karte ablegen (Klick)', 'EN': 'Discard a card (click)', 'ES': 'Descartar una carta (clic)'},
    'card_fx_wissen_floor':
        {'DE': 'Erhöhe dein Wissen auf 20', 'EN': 'Raise your Knowledge to 20', 'ES': 'Eleva tu Saber a 20'},
    'card_fx_vertreibt_erl':
        {'DE': 'Vertreibt fremdinduzierte Erleuchtungen', 'EN': 'Dispels foreign-induced Enlightenments', 'ES': 'Disipa las iluminaciones ajenas'},
    'card_fx_raecher_spawn':
        {'DE': 'Spawnt {lv}× Rächer der Götter (Lv.{lv}) ins Deck', 'EN': 'Spawns {lv}× Scourge of the Gods (Lv.{lv}) into the deck', 'ES': 'Engendra {lv}× Azote de los Dioses (Niv.{lv}) en el mazo'},
    'card_fx_genutzt_gefahr':
        {'DE': 'Genutzt: Gefahr −1', 'EN': 'Used: Peril −1', 'ES': 'Usada: Peligro −1'},
    'card_fx_ungenutzt_verdacht_lv':
        {'DE': 'Unbenutzt: +{lv} Verdacht, +{lv}× Verletzung', 'EN': 'Unused: +{lv} Suspicion, +{lv}× Wound', 'ES': 'Sin usar: +{lv} Sospecha, +{lv}× Herida'},
    'card_fx_ungenutzt_verdacht':
        {'DE': 'Unbenutzt: +{lv} Verdacht', 'EN': 'Unused: +{lv} Suspicion', 'ES': 'Sin usar: +{lv} Sospecha'},
    'card_fx_steigt_nicht':
        {'DE': 'Steigt nicht von selbst', 'EN': 'Does not rise on its own', 'ES': 'No crece por sí sola'},
    'card_fx_mond_pushoff_1':
        {'DE': 'Unbenutzt: −{lv} Schwäche & Verletzung,', 'EN': 'Unused: −{lv} Weakness & Wound,', 'ES': 'Sin usar: −{lv} Flaqueza y Herida,'},
    'card_fx_mond_pushoff_2':
        {'DE': 'danach Upgrade', 'EN': 'then upgrade', 'ES': 'luego mejora'},
    'card_fx_raserei_pushoff':
        {'DE': 'Unbenutzt: Verletzung ↑', 'EN': 'Unused: Wound ↑', 'ES': 'Sin usar: Herida ↑'},
    'card_fx_alle_gefahren_0':
        {'DE': 'Alle Gefahren → 0', 'EN': 'All Perils → 0', 'ES': 'Todos los peligros → 0'},
    'card_fx_alle_gefahren_set':
        {'DE': 'Alle Ressourcen-Gefahren → Lv.{lv}', 'EN': 'All resource Perils → Lv.{lv}', 'ES': 'Todos los peligros de recurso → Niv.{lv}'},
    'card_fx_pushoff_prefix':
        {'DE': 'Unbenutzt:', 'EN': 'Unused:', 'ES': 'Sin usar:'},
    'card_fx_gefahr_upgrade':
        {'DE': 'Gefahr {name} ×{n}', 'EN': 'Peril {name} ×{n}', 'ES': 'Peligro {name} ×{n}'},
    'card_fx_gefahr_set':
        {'DE': 'Gefahr {name} → Lv.{lv}', 'EN': 'Peril {name} → Lv.{lv}', 'ES': 'Peligro {name} → Niv.{lv}'},
    'card_fx_gefahr_delta':
        {'DE': 'Gefahr {name} {sign}{delta}Lv', 'EN': 'Peril {name} {sign}{delta}Lv', 'ES': 'Peligro {name} {sign}{delta}Niv'},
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
        {'DE': 'Nur bei aktiver Verdacht-Gefahr und Verdacht ≤ 25',
         'EN': 'Only with an active Suspicion peril and Suspicion ≤ 25', 'ES': 'Solo con un peligro de Sospecha activo y Sospecha ≤ 25'},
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
    'polizei_warn_trubel':
        {'DE': 'Bei so viel Trubel kann ich nichts für sie tun.',
         'EN': 'With all this commotion, I can do nothing for them.', 'ES': 'Con tanto alboroto, nada puedo hacer por ellos.'},
    'polizei_warn_keine_akte':
        {'DE': 'Wir haben nicht mal eine Akte über Sie.',
         'EN': "We don't even have a file on you.", 'ES': 'Ni siquiera tenemos un expediente sobre usted.'},
    'ablenkung_warn_vorgewarnt':
        {'DE': 'Sie sehen es kommen. Hat sie jemand vorgewarnt?',
         'EN': 'They see it coming. Did someone warn them?', 'ES': 'Lo ven venir. ¿Alguien les ha avisado?'},

    # ── Dynamische Flag-Tooltips (Renderer) ───────────────────────────────────
    'zug_singular': {'DE': 'Zug',   'EN': 'xxx', 'ES': 'xxx'},
    'zug_plural':   {'DE': 'Züge',  'EN': 'xxx', 'ES': 'xxx'},

    'flagtip_zuege_1':
        {'DE': 'Diese Karte verbraucht deinen ganzen Zug – sie ist nicht mit '
               'anderen Karten kombinierbar.',
         'EN': 'xxx', 'ES': 'xxx'},

    'flagtip_zuege_n':
        {'DE': 'Diese Karte kostet dich {m} Züge: den laufenden (nicht mit '
               'anderen Karten kombinierbar) und danach {extra} automatisch '
               'bestätigte im Abstand von 0,8 Sekunden. Währenddessen sind '
               'Eingaben gesperrt.',
         'EN': 'xxx', 'ES': 'xxx'},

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
    'tut_hint_teil2':      {'DE': 'Leertaste / Enter  →  weiter zu Teil 2', 'EN': 'Space / Enter  →  on to Part 2', 'ES': 'Espacio / Intro  →  seguir a la Parte 2'},
    'tut_hint_teil3':      {'DE': 'Leertaste / Enter  →  weiter zu Teil 3', 'EN': 'Space / Enter  →  on to Part 3', 'ES': 'Espacio / Intro  →  seguir a la Parte 3'},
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

    'tut_s1_text': {'DE': (
        "Hier unten siehst du deine 7 Ressourcen:\n\n"
        "Geld, Kultist, Vorrat, Wissen, Kontakt, Verdacht, Reliquie.\n\n"
        "Du kannst über jede Ressource hovern, um genauere Informationen zu erhalten.\n\n"
        "dein Ziel: nur mit Reliquien im Gepäck kannst du "
        "am Ende gewinnen."
    ), 'EN': "Down here you see your 7 resources:\n\n"
             "Funds, Cultist, Supplies, Knowledge, Contact, Suspicion, Relic.\n\n"
             "You can hover over any resource to get more detailed "
             "information.\n\n"
             "Your goal: only with Relics in your baggage can you win in the "
             "end.", 'ES': 'Aquí abajo ves tus 7 recursos:\n\nDineros, Adepto, Provisiones, Saber, Contacto, Sospecha, Reliquia.\n\nPuedes pasar el cursor sobre cualquier recurso para obtener información más detallada.\n\nTu meta: solo con reliquias en el equipaje podrás vencer al final.'},

    'tut_s2_text': {'DE': (
        "Das ist dein Nachziehstapel.\n\n"
        "Von hier kommen Karten in die Slots."
    ), 'EN': "This is your Draw pile.\n\n"
             "From here, cards come into the slots.", 'ES': 'Este es tu montón de robo.\n\nDe aquí pasan las cartas a las casillas.'},

    'tut_s3_text': {'DE': (
        "Karten landen in den 12 Slots.\n\n"
        "Die obere Reihe füllt sich von rechts nach links, "
        "die untere dann wieder zurück nach rechts."
    ), 'EN': "Cards land in the 12 slots.\n\n"
             "The upper row fills from right to left, the lower one then "
             "back again to the right.", 'ES': 'Las cartas caen en las 12 casillas.\n\nLa fila superior se llena de derecha a izquierda; la inferior, de vuelta hacia la derecha.'},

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
        "Teil 1 abgeschlossen!\n\n"
        "Du kennst jetzt die Grundlagen: Karten ziehen, "
        "Optionen nutzen, eine Runde abschließen.\n\n"
        "Aber wir sind noch nicht fertig – es gibt noch "
        "Ressourcenkarten, weitere Stapel und Speicherslots zu lernen."
    ), 'EN': "Part 1 complete!\n\n"
             "You now know the basics: drawing cards, using options, finishing "
             "a round.\n\n"
             "But we're not done yet — there are still resource cards, further "
             "piles and Vaults to learn.", 'ES': '¡Parte 1 completada!\n\nYa conoces los fundamentos: robar cartas, usar opciones, completar una ronda.\n\nPero aún no hemos terminado: quedan por aprender las cartas de recurso, más montones y las bóvedas.'},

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

    'tut_s14_text': {'DE': (
        "Auf jeder Karte siehst du kleine farbige Banner – das sind Flags. "
        "Sie zeigen Eigenschaften der Karte:\n\n"
        "• PASSIV  →  nicht anklickbar\n"
        "• RESSOURCE  →  gibt Ressource bei Ablage\n"
        "• UMLAUF  →  geht auch ungenutzt auf Ablage\n"
        "• … und einige mehr.\n\n"
        "Fahre mit der Maus über ein Flag, um die Erklärung zu lesen."
    ), 'EN': "On every card you see small coloured banners — these are flags. "
             "They show a card's properties:\n\n"
             "• PASSIVE  →  not clickable\n"
             "• RESOURCE  →  gives a resource on discard\n"
             "• RECURRING  →  goes to Discard even when unused\n"
             "• … and a few more.\n\n"
             "Hover the mouse over a flag to read its explanation.", 'ES': 'En cada carta ves pequeños estandartes de color: son los distintivos. Muestran las propiedades de la carta:\n\n• PASIVA  →  no se puede pulsar\n• RECURSO  →  entrega recurso al descartarse\n• RECURRENTE  →  va al descarte aun sin usar\n• … y algunos más.\n\nPasa el ratón sobre un distintivo para leer su explicación.'},

    'tut_s15_text': {'DE': (
        "Hier kommt eine weitere Ressourcenkarte: ∞×2 Kultist.\n\n"
        "Wichtig: Ressourcenkarten können verschiedene Wertigkeiten haben. "
        "Die Zahl hinter dem ×-Symbol zeigt, wie viele Einheiten sie pro "
        "Ablage-Ankunft geben – diese hier liefert also 2 Kultisten "
        "auf einmal.\n\n"
        "Das ∞-Zeichen bedeutet: die Karte verschwindet bei der Ablage "
        "nicht, sondern liegt in der nächsten Runde wieder im Stapel.\n\n"
        "Beim Mischen werden gleichartige ∞-Karten gebündelt."
    ), 'EN': "Here comes another resource card: ∞×2 Cultist.\n\n"
             "Important: resource cards can have different values. The number "
             "after the ×-symbol shows how many units they give per arrival at "
             "the Discard — so this one delivers 2 Cultists at once.\n\n"
             "The ∞ sign means: the card does not vanish on discard, but lies "
             "in the pile again next round.\n\n"
             "When shuffling, matching ∞ cards are bundled.", 'ES': 'Aquí llega otra carta de recurso: ∞×2 Adepto.\n\nImportante: las cartas de recurso pueden tener distintos valores. El número tras el símbolo × indica cuántas unidades entregan en cada llegada al descarte; esta, pues, aporta 2 Adeptos de golpe.\n\nEl signo ∞ significa que la carta no desaparece al descartarse, sino que vuelve a estar en el montón en la ronda siguiente.\n\nAl barajar, las cartas ∞ del mismo tipo se agrupan.'},

    'tut_s16_text': {'DE': (
        "Schau – hier kommt ein neuer Stapel: Weitere Optionen.\n\n"
        "Auf ihm liegen Karten, die noch nicht in deinem Deck sind.\n\n"
        "Bei jedem Mischen werden die 4 obersten Karten dieses "
        "Stapels automatisch mit in den Nachziehstapel gemischt – "
        "ganz von alleine.\n\n"
        "Wenn du nicht warten willst: Mit 3 Kultisten kannst du "
        "die 5 obersten Karten jetzt sofort ansehen und eine "
        "in dein Deck holen. Die Kultisten bekommst du in der "
        "nächsten Runde zurück, also gehst du sie nur temporär los."
    ), 'EN': "Look — here comes a new pile: Further Options.\n\n"
             "Upon it lie cards not yet in your deck.\n\n"
             "At every shuffle, the top 4 cards of this pile are mixed into the "
             "Draw pile automatically — all on their own.\n\n"
             "If you don't want to wait: with 3 Cultists you can view the top 5 "
             "cards right now and pull one into your deck. You get the Cultists "
             "back next round, so you only part with them for a while.", 'ES': 'Mira: aquí llega un montón nuevo: Más opciones.\n\nEn él reposan cartas que aún no están en tu mazo.\n\nEn cada barajada, las 4 cartas superiores de este montón se mezclan automáticamente con el montón de robo, por sí solas.\n\nSi no quieres esperar: con 3 Adeptos puedes ver ahora mismo las 5 cartas superiores y llevarte una a tu mazo. Los Adeptos los recuperas en la ronda siguiente, así que solo te desprendes de ellos un tiempo.'},

    'tut_s17_text': {'DE': (
        "Du brauchst 3 Kultisten, um den Weiteren-Stapel anzusehen.\n\n"
        "Im Moment hast du keine, aber auf dem Spielfeld liegen "
        "deine beiden Kultist-Ressourcenkarten (Wert 1 + ∞×2). "
        "Sobald sie den Ablagestapel erreichen, geben sie zusammen "
        "genug.\n\n"
        "Drücke also Leertaste, um die Karten weiterzuschieben, "
        "bis sie rechts hinausfallen und Kultisten liefern."
    ), 'EN': "You need 3 Cultists to view the Further pile.\n\n"
             "Right now you have none, but on the field lie your two Cultist "
             "resource cards (value 1 + ∞×2). Once they reach the Discard pile, "
             "together they give enough.\n\n"
             "So press Space to push the cards along until they fall out to the "
             "right and deliver Cultists.", 'ES': 'Necesitas 3 Adeptos para mirar el montón de Más opciones.\n\nAhora mismo no tienes ninguno, pero en el tablero están tus dos cartas de recurso de Adepto (valor 1 + ∞×2). En cuanto lleguen al montón de descarte, juntas darán suficiente.\n\nAsí que pulsa Espacio para empujar las cartas hasta que caigan por la derecha y entreguen Adeptos.'},

    'tut_s18_text': {'DE': (
        "Klicke auf den Weiteren-Stapel, sobald du 3 Kultisten "
        "hast.\n\n"
        "Falls noch nicht genug: drücke weiter Leertaste, um "
        "Karten durchs Spielfeld zu schieben."
    ), 'EN': "Click the Further pile once you have 3 Cultists.\n\n"
             "If not enough yet: keep pressing Space to push cards across the "
             "field.", 'ES': 'Pulsa el montón de Más opciones en cuanto tengas 3 Adeptos.\n\nSi aún no bastan: sigue pulsando Espacio para empujar cartas por el tablero.'},

    'tut_s19_text': {'DE': (
        "Die Auswahl läuft in zwei Phasen:\n\n"
        "Phase 1: Klicke EINE Karte an, um sie ganz oben "
        "auf den Nachziehstapel zu legen – sie kommt als "
        "nächste ins Spiel. Diese Phase kannst du auch "
        "überspringen.\n\n"
        "Phase 2: Aus den verbleibenden Karten markierst du "
        "per Klick, welche OBEN auf den Weiteren-Stapel "
        "wandern (rufst sie damit leichter wieder ab). "
        "Unmarkierte Karten rutschen UNTER den Stapel.\n\n"
        "In der Auswahl beendet Leertaste / Enter die Wahl."
    ), 'EN': "The selection runs in two phases:\n\n"
             "Phase 1: Click ONE card to place it on top of the Draw pile — it "
             "comes into play next. You may also skip this phase.\n\n"
             "Phase 2: From the remaining cards, click to mark which ones go to "
             "the TOP of the Further pile (making them easier to recall later). "
             "Unmarked cards slip to the BOTTOM of the pile.\n\n"
             "In the selection, Space / Enter ends the choice.", 'ES': 'La selección transcurre en dos fases:\n\nFase 1: pulsa UNA carta para colocarla en lo más alto del montón de robo; será la próxima en entrar en juego. Esta fase también puedes omitirla.\n\nFase 2: de las cartas restantes, marca con un clic cuáles van a la CIMA del montón de Más opciones (así las recuperas más fácilmente). Las cartas sin marcar se deslizan al FONDO del montón.\n\nEn la selección, Espacio / Intro finaliza la elección.'},

    'tut_s20_text': {'DE': (
        "Deine 3 Kultisten kommen mit der nächsten Runde zurück.\n\n"
        "Schau auf dem Ablagestapel: dort liegt jetzt eine "
        "\"Kultist ×3\"-Karte. Wenn sie wieder durchläuft, "
        "bekommst du die 3 Kultisten zurück."
    ), 'EN': "Your 3 Cultists come back with the next round.\n\n"
             "Look at the Discard pile: a \"Cultist ×3\" card now lies there. "
             "When it passes through again, you get the 3 Cultists back.", 'ES': 'Tus 3 Adeptos vuelven con la siguiente ronda.\n\nMira el montón de descarte: ahí hay ahora una carta "Adepto ×3". Cuando pase de nuevo, recuperarás los 3 Adeptos.'},

    'tut_s21_text': {'DE': (
        "Hier kommt das Archiv.\n\n"
        "Schiebst du eine normale Optionskarte ungenutzt aus "
        "deinen Slots, landet sie nicht auf der Ablage, "
        "sondern hier – und ist damit erstmal aus deinem "
        "Deck verschwunden. Wenn du Optionen nicht pflegst, "
        "schrumpfen mit der Zeit deine Möglichkeiten.\n\n"
        "(Gottesoptionen und Gefahren, die du später "
        "kennenlernst, gehen NICHT ins Archiv.)"
    ), 'EN': "Here comes the Forsaken Options pile.\n\n"
             "If you push an ordinary option card off your slots unused, it "
             "does not land on the Discard but here — and is thus gone from "
             "your deck for now. If you neglect your options, your "
             "possibilities shrink over time.\n\n"
             "(Divine Options and Perils, which you'll meet later, do NOT go "
             "to the Forsaken pile.)", 'ES': 'Aquí llega el montón de Opciones relegadas.\n\nSi empujas una carta de opción normal fuera de tus casillas sin usarla, no acaba en el descarte, sino aquí, y queda así, de momento, fuera de tu mazo. Si no cuidas tus opciones, con el tiempo menguan tus posibilidades.\n\n(Las opciones divinas y los peligros, que conocerás más adelante, NO van al montón de relegadas.)-outdated'},

    'tut_s22_text': {'DE': (
        "Für 1 Kontakt siehst du die obersten 5 Karten des "
        "Archivs – und kannst sie zurückholen. Aber das Archiv "
        "gibt nichts umsonst her.\n\n"
        "Holst du eine Karte hoch, musst du danach eine der "
        "übrigen bestimmen, die sich auflöst und für immer "
        "verschwindet. Willst du eine zweite, zerfallen dafür "
        "die letzten beiden. Wer nichts nimmt, drückt "
        "Leertaste – dann bleibt alles, wie es war.\n\n"
        "Das musst du jetzt nicht ausprobieren – merk es dir einfach."
    ), 'EN': "With Contacts you can view the Forsaken pile and pull cards back "
             "into play.\n\n"
             "The selection works just like the Further pile: first one card "
             "on top of the Draw pile, then mark the rest top/bottom.\n\n"
             "You needn't try this now — just keep it in mind.", 'ES': 'Con Contactos puedes mirar el montón de relegadas y traer cartas de vuelta al juego.\n\nLa selección funciona igual que en el montón de Más opciones: primero una carta a la cima del montón de robo, luego marcar el resto cima/fondo.\n\nNo hace falta que lo pruebes ahora; basta con que lo recuerdes.-outdated'},

    'tut_s23_text': {'DE': (
        "Die zwei Speicherslots erscheinen jetzt unterhalb der Stapel.\n\n"
        "Hier kannst du Optionskarten zwischenlagern, "
        "damit du sie später benutzt – sie überleben sogar das Rundenende."
    ), 'EN': "The two Vaults now appear beneath the piles.\n\n"
             "Here you can store option cards for later use — they even survive "
             "the end of a round.", 'ES': 'Las dos bóvedas aparecen ahora bajo los montones.\n\nAquí puedes guardar cartas de opción para usarlas más tarde; sobreviven incluso al final de la ronda.'},

    'tut_s24_text': {'DE': (
        "Die obere Reihe und die Speicherslots musst du erst freischalten.\n\n"
        "Normale Slots öffnen sich von vorne nach hinten, sobald du "
        "genug Wissen hast – ohne Wissen siehst du die obere Reihe "
        "ab jetzt nicht mehr.\n\n"
        "Die Speicherslots sind anfangs inaktiv. Du schaltest sie mit "
        "etwas Geld frei: Slot 1 kostet 5, Slot 2 kostet 10. Das Geld "
        "wird sofort abgezogen.\n\n"
        "Brauchst du einen leeren Slot nicht mehr, sperrst du ihn "
        "wieder und bekommst das Geld zurück."
    ), 'EN': "You must first unlock the upper row and the Vaults.\n\n"
             "Ordinary slots open from front to back once you have enough "
             "Knowledge — without Knowledge you can no longer see the upper "
             "row from now on.\n\n"
             "The Vaults are inactive at first. You unlock them with a little "
             "Funds: Vault 1 costs 5, Vault 2 costs 10. The Funds are deducted "
             "at once.\n\n"
             "If you no longer need an empty Vault, lock it again and get the "
             "Funds back.", 'ES': 'Primero debes desbloquear la fila superior y las bóvedas.\n\nLas casillas normales se abren de delante hacia atrás en cuanto tienes suficiente Saber; sin Saber, a partir de ahora ya no ves la fila superior.\n\nLas bóvedas están inactivas al principio. Las desbloqueas con algo de dineros: la bóveda 1 cuesta 5, la bóveda 2 cuesta 10. Los dineros se descuentan al instante.\n\nSi ya no necesitas una bóveda vacía, vuelves a cerrarla y recuperas los dineros.'},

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
        "Hast du gerade VERSEHENTLICH eine Karte abgelegt? Solange "
        "du keine weitere Speicher-Aktion machst, kannst du den "
        "letzten Zug per Doppelklick direkt rückgängig machen – "
        "auch ohne sichtbaren Schließer.\n\n"
        "Mach eins von beiden, um diesen Slot wieder zu leeren."
    ), 'EN': "Great! The card now survives the ends of rounds.\n\n"
             "You can use it normally (click + Space) or — once the Warden is "
             "on the field — push the stored card to the Discard by "
             "double-clicking it.\n\n"
             "Did you just discard a card BY ACCIDENT? As long as you make no "
             "further Vault action, you can undo your last move directly with "
             "a double-click — even without a visible Warden.\n\n"
             "Do one of the two to empty this Vault again.", 'ES': '¡Estupendo! La carta sobrevive ahora a los finales de ronda.\n\nPuedes usarla con normalidad (pulsarla + Espacio) o, en cuanto el Carcelero esté en el tablero, empujarla al descarte con doble clic sobre la carta guardada.\n\n¿Acabas de descartar una carta SIN QUERER? Mientras no hagas otra acción de bóveda, puedes deshacer tu última jugada directamente con doble clic, incluso sin un Carcelero visible.\n\nHaz una de las dos cosas para vaciar de nuevo esta bóveda.'},

    'tut_s29_text': {'DE': (
        "Teil 2 abgeschlossen!\n\n"
        "Du kennst jetzt:\n"
        "• Ressourcenkarten (normal + ∞)\n"
        "• Flags\n"
        "• Weitere-Optionen-Stapel\n"
        "• Archiv\n"
        "• Speicherslots\n\n"
        "Weiter zu Teil 3 – die Flucht."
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

    'tut_s44_text': {'DE': (
        "Eine Gefahr verdient besondere Beachtung: "
        "die Polizei.\n\n"
        "Sie hängt nicht an einer normalen Ressource, "
        "sondern an Verdacht – einer Negativressource. "
        "Verdacht erhältst du als Nebeneffekt vieler "
        "lukrativer Optionen; viel Verdacht lenkt schnell "
        "die Aufmerksamkeit der Polizei auf dich.\n\n"
        "Die Polizeigefahr ist auf JEDEM Level tödlich – "
        "nicht nur auf Stufe 5. Du kannst sie nur durch "
        "Bestechung loswerden, und die nötige Summe steigt "
        "mit deinem Verdacht sowie mit dem Level der Polizei"
    ), 'EN': "One peril deserves special attention: the Police.\n\n"
             "It hangs not on an ordinary resource but on Suspicion — a "
             "negative resource. You gain Suspicion as a side effect of many "
             "lucrative options; much Suspicion quickly draws the Police's "
             "attention to you.\n\n"
             "The Police peril is lethal at EVERY level — not only at level 5. "
             "You can be rid of it only through bribery, and the sum required "
             "rises with your Suspicion as well as with the Police's level", 'ES': 'Un peligro merece atención especial: la Policía.\n\nNo pende de un recurso normal, sino de la Sospecha, un recurso negativo. La Sospecha la ganas como efecto secundario de muchas opciones lucrativas; mucha Sospecha atrae pronto sobre ti la atención de la Policía.\n\nEl peligro de la Policía es mortal en CUALQUIER nivel, no solo en el 5. Solo puedes librarte de él mediante el soborno, y la suma necesaria crece con tu Sospecha y con el nivel de la Policía'},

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
    'tut_op_intro_hint': {'DE': 'Leertaste / Enter  →  weiter', 'EN': 'Space / Enter  →  continue-outdated-outdated', 'ES': 'Espacio / Intro  →  continuar'},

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
    'TÖDLICH':          {'EN': 'LETHAL',            'ES': 'MORTAL'},
    'SCHWINDEND':       {'EN': 'WANING',            'ES': 'MENGUANTE'},
    'BESCHLAGNAHMT':    {'EN': 'SEIZED',            'ES': 'INCAUTADA'},
    'GIERIG':           {'EN': 'GREEDY',            'ES': 'AVARA'},
    '20% RABATT':       {'EN': '20% OFF',           'ES': '20% DESC.'},
    '50% RABATT':       {'EN': '50% OFF',           'ES': '50% DESC.'},
    'RITUALE':          {'EN': 'RITES',             'ES': 'RITOS'},
    'SCHÜTZT':          {'EN': 'WARDS',             'ES': 'AMPARA'},
    'SPIEGEL':          {'EN': 'MIRROR',            'ES': 'ESPEJO'},
    'UMLAUF':           {'EN': 'RECURRING',         'ES': 'RECURRENTE'},
    'UNTEN':            {'EN': 'BOTTOM',            'ES': 'FONDO'},
    'OBEN':             {'EN': 'TOP',               'ES': 'CIMA'},
    'ERBLINDUNG':       {'EN': 'BLINDNESS',         'ES': 'CEGUERA'},
    'GANZER ZUG':       {'EN': 'FULL TURN',         'ES': 'TURNO ENTERO'},
    'SCHLIESS.':        {'EN': 'WARDEN',            'ES': 'CIERRE'},
    'EINMALIG':         {'EN': 'SINGLE USE',        'ES': 'UN USO'},
    'BLUTMOND':         {'EN': 'BLOOD MOON',        'ES': 'LUNA DE SANGRE'},
    'RÄCHER IN KETTEN': {'EN': 'SCOURGE IN CHAINS', 'ES': 'AZOTE EN CADENAS'},
    'RITUAL':           {'EN': 'RITE',              'ES': 'RITO'},
    'UNVERWUNDBAR':     {'EN': 'INVULNERABLE',      'ES': 'INVULNERABLE'},
    'ABNUTZUNG':        {'EN': 'WEARS OUT',         'ES': 'DESGASTE'},
    'VERGÄNGLICH':      {'EN': 'PERISHABLE',        'ES': 'PERECEDERA'},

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
_SPIEGEL_RES = ['Geld', 'Vorrat', 'Wissen', 'Kontakt', 'Kultist',
                'Reliquie', 'Verdacht', 'Schwäche', 'Verletzung']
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
for _n in range(1, 13):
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
    'Benutzen verbraucht den ganzen Zug – nicht kombinierbar mit anderen Karten.':
        {'EN': 'Using it consumes the whole turn — not combinable with other cards.', 'ES': 'Usarla consume el turno entero – no combinable con otras cartas.'},
    'Bleibt im Umlauf – geht nach der Nutzung immer auf den Ablagestapel, wird also nie aussortiert.':
        {'EN': 'Stays in circulation — after use it always goes to the Discard pile, so it is never sorted out.', 'ES': 'Permanece en circulación – tras usarla siempre va al montón de descarte, así que nunca se retira.'},
    'Diese Karte wird bei Benutzung zerstört.':
        {'EN': 'This card is destroyed when used.', 'ES': 'Esta carta se destruye al usarla.'},
    'Diese Karte wird bei ungenutztem Ablegen zerstört.':
        {'EN': 'This card is destroyed when discarded unused.', 'ES': 'Esta carta se destruye si se descarta sin usar.'},
    'Diese Option ist nur während eines Blutmondes verfügbar.':
        {'EN': 'This option is available only during a Blood Moon.', 'ES': 'Esta opción solo está disponible durante una Luna de Sangre.'},
    'Einmalig – verschwindet aus dem Spiel, sobald sie irgendwie abgelegt wird.':
        {'EN': 'Single use — vanishes from the game as soon as it is discarded in any way.', 'ES': 'Un solo uso – desaparece del juego en cuanto se descarta de cualquier modo.'},
    'Es wird schwarz um mich. Nur ein spezielles Pulver kann mich jetzt retten.':
        {'EN': 'All goes black around me. Only a special powder can save me now.', 'ES': 'Todo se vuelve negro a mi alrededor. Solo un polvo especial puede salvarme ahora.'},
    'Gierig – bei jeder Nutzung steigen die Kosten um den Basiswert.':
        {'EN': 'Greedy — with each use the cost rises by the base value.', 'ES': 'Avara – con cada uso, el coste sube en el valor base.'},
    'Immer sichtbar – liegt immer offen, unabhängig vom Wissensstand.':
        {'EN': 'Always visible — always lies face-up, regardless of your Knowledge.', 'ES': 'Siempre visible – yace siempre boca arriba, sea cual sea tu nivel de Saber.'},
    'Liegt oben – diese Karte landet nach jedem Mischen ganz oben im Nachziehstapel.':
        {'EN': 'Lies on top — after each shuffle this card lands at the very top of the Draw pile.', 'ES': 'Yace en la cima – tras cada barajada, esta carta acaba en lo más alto del montón de robo.'},
    'Liegt unten – diese Karte landet nach jedem Mischen ganz unten im Nachziehstapel.':
        {'EN': 'Lies at the bottom — after each shuffle this card lands at the very bottom of the Draw pile.', 'ES': 'Yace en el fondo – tras cada barajada, esta carta acaba en lo más bajo del montón de robo.'},
    'Passiv – kann nicht angeklickt oder genutzt werden.':
        {'EN': 'Passive — cannot be clicked or used.', 'ES': 'Pasiva – no se puede pulsar ni usar.'},
    'Ressourcenkarte – gibt automatisch die Ressource, sobald sie den Ablagestapel erreicht.':
        {'EN': 'Resource card — gives its resource automatically as soon as it reaches the Discard pile.', 'ES': 'Carta de recurso – entrega su recurso automáticamente en cuanto llega al montón de descarte.'},
    'Rituale sind mächtige, mehrstufige Ketten. Die letzte Stufe jedes Rituals erfordert einen Blutmond. Kommt eine Ritual-Karte ungenutzt auf die Ablage, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet. Ausnahme: Die Startkarte jedes Rituals fällt bei Nichtnutzung folgenlos weg – erst die Folgestufen sind bindend.':
        {'EN': 'Rites are powerful, multi-stage chains. The final stage of every Rite requires a Blood Moon. If a Rite card reaches the Discard unused, a Scourge of the Gods arises and all cards of that Rite are destroyed. Exception: the starting card of each Rite falls away without consequence if unused — only the following stages are binding.', 'ES': 'Los Ritos son cadenas poderosas de varias etapas. La última etapa de cada Rito exige una Luna de Sangre. Si una carta de Rito llega sin usar al descarte, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas. Excepción: la carta inicial de cada Rito desaparece sin consecuencias si no se usa; solo las etapas siguientes son vinculantes.'},
    'Ritualkarte: Rituale sind spezielle Operationen. Wird eine Karte ungenutzt abgelegt, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet.':
        {'EN': 'Rite card: Rites are special Schemes. If a card is discarded unused, a Scourge of the Gods arises and all cards of that Rite are destroyed.', 'ES': 'Carta de Rito: los Ritos son Ardides especiales. Si una carta se descarta sin usar, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas.'},
    'Schwindend – wenn diese Gefahr abgewendet (genutzt) wird, sinkt sie um 1 Level.':
        {'EN': 'Waning — when this peril is fended off (used), it sinks by 1 level.', 'ES': 'Menguante – cuando este peligro se repele (se usa), baja 1 nivel.'},
    'Schützt – blockiert Schwäche-/Verletzungs-Upgrades (je 1 Leben) und fängt tödliche Gefahren ab, statt dass du verlierst. Das Abfangen kostet Leben je nach Gefahrstärke; bei 0 Leben löst er sich auf.':
        {'EN': 'Wards — blocks Weakness/Wound upgrades (1 life each) and intercepts lethal perils instead of you losing. The interception costs lives according to the peril\'s strength; at 0 lives it dissolves.', 'ES': 'Ampara – bloquea las mejoras de Flaqueza/Herida (1 vida cada una) e intercepta los peligros mortales en lugar de que pierdas. La intercepción cuesta vidas según la fuerza del peligro; con 0 vidas se disuelve.'},
    'Speicherbar – kann trotz Passivität auf einen Speicherslot abgelegt und wieder herausgenommen werden.':
        {'EN': 'Storable — despite being passive, it can be placed in a Vault and taken out again.', 'ES': 'Guardable – pese a ser pasiva, puede depositarse en una bóveda y retirarse de nuevo.'},
    'Tödlich – erreicht diese Karte UNGENUTZT den Ablagestapel, ist das Spiel verloren.':
        {'EN': 'Lethal — if this card reaches the Discard pile UNUSED, the game is lost.', 'ES': 'Mortal – si esta carta llega SIN USAR al montón de descarte, la partida está perdida.'},
    'Der Schwarze Spiegel invertiert Gefahrenänderungen nach oben und unten. Pro Ressource kann er dies zweimal tun, die dritte Änderung bricht ihn.':
        {'EN': 'While visible, the Black Mirror inverts peril changes, upward and downward alike. Per resource it can do this twice; the third change breaks it.', 'ES': 'El Espejo Negro invierte los cambios de peligro, tanto al alza como a la baja. Por recurso puede hacerlo dos veces; el tercer cambio lo rompe.'},
    'Verschwindet, sobald kein Rächer in Ketten mehr im Spiel ist.':
        {'EN': 'Vanishes as soon as no Scourge in Chains remains in play.', 'ES': 'Desaparece en cuanto ya no queda ningún Azote en Cadenas en juego.'},
    'Solange sichtbar: Ungenutzte Gefahren bringt keine Niederlage, außer in einem speziellen Fall...':
        {'EN': 'While visible: unused perils bring no defeat, except in one special case...', 'ES': 'Mientras esté visible: los peligros sin usar no traen la derrota, salvo en un caso especial...'},
    'Wenn eine Gefahr hoch- oder runtergestuft wird (kein SET), invertiert der Spiegel die Richtung. Pro Ressource kann er dies zweimal tun (Leichter Kratzer → Tiefer Riss). Beim dritten Mal wird er zerstört statt zu invertieren. Wirkt auf alle 7 Ressourcen sowie Schwäche und Verletzung.':
        {'EN': 'When a peril is raised or lowered (not SET), the Mirror inverts the direction. Per resource it can do this twice (Faint Scratch → Deep Crack). On the third time it is destroyed instead of inverting. Works on all 7 resources as well as Weakness and Wound.', 'ES': 'Cuando un peligro sube o baja de nivel (no un SET), el Espejo invierte la dirección. Por recurso puede hacerlo dos veces (Leve Rasguño → Grieta Profunda). A la tercera, se destruye en vez de invertir. Afecta a los 7 recursos, además de a la Flaqueza y la Herida.'},
})


# Karten-Inhalte A–G (Namen, Kurzbeschreibungen, Flavour).
_CARD_STRINGS.update({
    'Feuer im Ostflügel': {'EN': 'xxx', 'ES': 'xxx'},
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
    'Auflösung': {'EN': 'Dissolution', 'ES': 'Disolución'},
    'Auftragsrekrutierung': {'EN': 'Contract Recruitment', 'ES': 'Reclutamiento por encargo'},
    'Ausnahmezustand': {'EN': 'State of Emergency', 'ES': 'Estado de excepción'},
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
    'Das Wundfieber': {'EN': 'The Wound-Fever', 'ES': 'La fiebre de la herida'},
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
    'Die anderen drei Freundschaften landen ganz unten in Weitere Optionen.': {'EN': 'The other three Friendships land at the very bottom of Further Options.', 'ES': 'Las otras tres Amistades van a parar al fondo de Más opciones.'},
    'Dies ist, wonach sie her sind. Wird dies zerstört, entferne eine Beschlagnahmung.': {'EN': 'This is what they are after. If this is destroyed, remove a Seizure.', 'ES': 'Esto es lo que andan buscando. Si esto se destruye, elimina una Incautación.'},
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
    'Ein bunter Hund in einer grauen Stadt': {'EN': 'A Colourful Dog in a Grey City', 'ES': 'Un perro de colores en una ciudad gris'},
    'Ein fremder Prediger kommt': {'EN': 'A Foreign Preacher Comes', 'ES': 'Llega un predicador forastero'},
    'Ein hungriger Gast tritt ein': {'EN': 'A Hungry Guest Enters', 'ES': 'Entra un huésped hambriento'},
    'Ein kleiner Wunsch nach mehr': {'EN': 'A Small Wish for More', 'ES': 'Un pequeño deseo de más'},
    'Ein leiser Hunger meldet sich': {'EN': 'A Quiet Hunger Stirs', 'ES': 'Un hambre callada se hace notar'},
    'Ein vertrautes Gesicht bleibt fern': {'EN': 'A Familiar Face Stays Away', 'ES': 'Un rostro familiar permanece ausente'},
    'Eine Akte wird angelegt': {'EN': 'A File Is Opened', 'ES': 'Se abre un expediente'},
    'Eine Kette von Teehäusern wächst': {'EN': 'A Chain of Tea Houses Grows', 'ES': 'Crece una cadena de casas de té'},
    'Eine Spur quer durch die alten Zeiten. Spüre entweder deine Freunde in der Nähe auf oder aber suche nach alten und mächtigen Kontakten im Ausland. ': {'EN': 'A trail right across the old days. Either track down your friends nearby, or seek out old and powerful contacts abroad. ', 'ES': 'Un rastro que atraviesa los viejos tiempos. Rastrea a tus amigos cercanos, o bien busca contactos antiguos y poderosos en el extranjero. '},
    'Eine Verletzung': {'EN': 'An Injury', 'ES': 'Una herida'},
    'Eine offene Wunde': {'EN': 'An Open Wound', 'ES': 'Una herida abierta'},
    'Eine schwere Blutung': {'EN': 'A Grave Bleeding', 'ES': 'Una hemorragia grave'},
    'Einer nach dem anderen verbraucht': {'EN': 'Used Up One After Another', 'ES': 'Consumidos uno tras otro'},
    'Eingespielter Ablauf': {'EN': 'A Well-Rehearsed Routine', 'ES': 'Una Rutina bien ensayada'},
    'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und lenke sie, um sie in eine von 4 Richtungen enden zu lassen. Du könntest in Arbeiterrevolutionen Kultisten verdienen, deine Ressourcen trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ernennen, für ein paar Stunden wenigstens...': {'EN': "Kindle risky unrest, perilous to you personally; escalate and steer it to end in one of 4 directions. You might earn Cultists in workers' revolutions, use your resources cunningly in civil war, or name yourself ruler for life — for a few hours at least...", 'ES': 'Desata disturbios arriesgados, peligrosos para ti en persona; escálalos y dirígelos para que terminen en una de 4 direcciones. Podrías ganar Adeptos en revoluciones obreras, usar con astucia tus recursos en la guerra civil o proclamarte gobernante vitalicio, al menos por unas horas...'},
    'Entkräftigung': {'EN': 'Enervation', 'ES': 'Extenuación'},
    'Er frisst sich durch deine Diener': {'EN': 'He Eats His Way Through Your Servants', 'ES': 'Se abre camino devorando a tus siervos'},
    'Er hetzt die Deinen gegen dich': {'EN': 'He Turns Your Own Against You', 'ES': 'Azuza a los tuyos contra ti'},
    'Er nimmt nur rohes Fleisch': {'EN': 'He Takes Only Raw Flesh', 'ES': 'Solo toma carne cruda'},
    'Er ruft nach seinem Meister': {'EN': 'He Calls for His Master', 'ES': 'Llama a su amo'},
    'Er spricht von dir, und sie nicken': {'EN': 'He Speaks of You, and They Nod', 'ES': 'Habla de ti, y ellos asienten'},
    'Erleuchtung': {'EN': 'Enlightenment', 'ES': 'Iluminación'},
    'Erleuchtung + Karte ablegen': {'EN': 'Enlightenment + Discard a Card', 'ES': 'Iluminación + descartar carta'},
    'Ermüdung': {'EN': 'Fatigue', 'ES': 'Fatiga'},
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
    'Flüstere ein Geheimnis in den Spalt': {'EN': 'Whisper a Secret into the Cleft', 'ES': 'Susurra un secreto en la hendidura'},
    'Freundschaft: Egbert': {'EN': 'Friendship: Egbert', 'ES': 'Amistad: Egbert'},
    'Freundschaft: Gustav': {'EN': 'Friendship: Gustav', 'ES': 'Amistad: Gustav'},
    'Freundschaft: Joshua': {'EN': 'Friendship: Joshua', 'ES': 'Amistad: Joshua'},
    'Freundschaft: Rabia': {'EN': 'Friendship: Rabia', 'ES': 'Amistad: Rabia'},
    'Geheimbund': {'EN': 'Secret Society', 'ES': 'Sociedad secreta'},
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
    'Im Delirium': {'EN': 'In Delirium', 'ES': 'En el delirio'},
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
    'Lähmung': {'EN': 'Paralysis', 'ES': 'Parálisis'},
    'Mache ihn mit unserer Zivilisation bekannt.': {'EN': 'Acquaint him with our civilisation.', 'ES': 'Familiarízalo con nuestra civilización.'},
    'Fackelzug zum Rathaus': {'EN': 'xxx', 'ES': 'xxx'},
    'Manuskripthandel': {'EN': 'Manuscript Trade', 'ES': 'Comercio de manuscritos'},
    'Marktstand': {'EN': 'Market Stall', 'ES': 'Puesto de mercado'},
    'Mein Pulver': {'EN': 'My Powder', 'ES': 'Mi polvo'},
    'Militärantwort': {'EN': 'Military Response', 'ES': 'Respuesta militar'},
    'Mittellose Hungerleider aufnehmen': {'EN': 'Take In Penniless Starvelings', 'ES': 'Acoger a hambrientos indigentes'},
    'Morgengrauen': {'EN': 'Daybreak', 'ES': 'Amanecer'},
    'Namen lösen sich auf': {'EN': 'Names Dissolve', 'ES': 'Los nombres se disuelven'},
    'Neidende Gelehrte aufnehmen': {'EN': 'Take In Envious Scholars', 'ES': 'Acoger a eruditos envidiosos'},
    'Neidender Gelehrter': {'EN': 'Envious Scholar', 'ES': 'Erudito Envidioso'},
    'Auferweckung der Namenlosen': {'EN': 'xxx', 'ES': 'xxx'},
    'Netzwerk': {'EN': 'Network', 'ES': 'Red'},
    'Netzwerk liquidieren': {'EN': 'Liquidate the Network', 'ES': 'Liquidar la red'},
    'Nie genug, niemals genug': {'EN': 'Never Enough, Never Enough', 'ES': 'Nunca basta, nunca es suficiente'},
    'Niemand mehr, der dich hält': {'EN': 'No One Left to Hold You', 'ES': 'Ya no queda nadie que te sostenga'},
    'Nur noch ein Freund bleibt - Nyarlathotep': {'EN': 'Only One Friend Remains — Nyarlathotep', 'ES': 'Solo queda un amigo — Nyarlathotep'},
    'Objekt der Durchsuchungen': {'EN': 'Object of the Searches', 'ES': 'Objeto de los registros'},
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
    'Polizeihauptmann bestechen': {'EN': 'Bribe the Police Captain', 'ES': 'Sobornar al capitán de policía'},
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
    'Rote Diktatur': {'EN': 'Red Dictatorship', 'ES': 'Dictadura roja'},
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
    'Schwarze Prozession': {'EN': 'xxx', 'ES': 'xxx'},
    'Lebenswerk': {'EN': 'xxx', 'ES': 'xxx'},
    'Pfründe beim Domkapitel': {'EN': 'xxx', 'ES': 'xxx'},
    'Nachtmarkt am Kai': {'EN': 'xxx', 'ES': 'xxx'},
    'Hungerpredigt': {'EN': 'xxx', 'ES': 'xxx'},
    'Verbring eine Nacht im Sperrarchiv': {'EN': 'xxx', 'ES': 'xxx'},
    'Festmahl für den Kommissar': {'EN': 'xxx', 'ES': 'xxx'},
    'Gib die Heiltümer zurück': {'EN': 'xxx', 'ES': 'xxx'},
    'Streue Salz auf die Schwelle': {'EN': 'xxx', 'ES': 'xxx'},
    'Lies die Litanei rückwärts': {'EN': 'xxx', 'ES': 'xxx'},
    'Kornkammer der Diözese': {'EN': 'xxx', 'ES': 'xxx'},
    'Leergeräumter Friedhof': {'EN': 'xxx', 'ES': 'xxx'},
    'Sie lauschen mir…': {'EN': 'They Listen to Me…', 'ES': 'Me prestan oído…'},
    'Sie nennen dich "Gebetsmühle"': {'EN': 'They Call You "Prayer-Wheel"', 'ES': 'Te llaman "molinillo de rezos"'},
    'Sie wissen schon zu viel': {'EN': 'They Already Know Too Much', 'ES': 'Ya saben demasiado'},
    'Sie wächst über alle Maßen': {'EN': 'It Grows Beyond All Measure', 'ES': 'Crece más allá de toda medida'},
    'So lange her nun schon - wo bleibt er?': {'EN': 'So Long Ago Now — Where Is He?', 'ES': 'Cuánto tiempo ha pasado ya — ¿dónde se ha metido?'},
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten – live.': {'EN': 'While this card is visible, its Cultist cost drops for every Cultist spent elsewhere — live.', 'ES': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte – en vivo.'},
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten.': {'EN': 'While this card is visible, its Cultist cost drops for every Cultist spent elsewhere.', 'ES': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte.'},
    'Solange diese Karte sichtbar liegt, bringt jeder Zug +1 Kultist.': {'EN': 'While this card lies visible, every turn brings +1 Cultist.', 'ES': 'Mientras esta carta yazca visible, cada turno aporta +1 Adepto.'},
    'Solange sichtbar: +3 Kontakt im Produkt jeder Nicht-Ritual-Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl).': {'EN': 'While visible: +3 Contact in the Product of every non-Rite Scheme (Church-Building, Underground Press, Great Uprising, Asylum).', 'ES': 'Mientras esté visible: +3 Contacto en el Producto de todo Ardid que no sea Rito (Construcción de iglesia, Prensa clandestina, Gran Levantamiento, Asilo).'},
    'Solange sichtbar: Ressourcen im Edukt haben Recyclingund du bist vor der Polizei weitestgehend geschützt.': {'EN': 'While visible: resources in the Reagent recycle, and you are largely protected from the Police.', 'ES': 'Mientras esté visible: los recursos del Reactivo se reciclan y estás en gran medida protegido de la Policía.'},
    'Solange sichtbar: alle Gottesoptionen erhalten 20% Rabatt. Beim Mischen erhältst du eine Verletzung.': {'EN': 'While visible: all Divine Options receive 20% off. At each shuffle you gain a Wound.', 'ES': 'Mientras esté visible: todas las opciones divinas reciben un 20% de descuento. Al barajar, recibes una Herida.'},
    'Solange sichtbar: alle Vorräte auf Edukten werden recycelt (nicht verbraucht). Einmal benutzbar: wähle eine sichtbare Option, die 20% RABATT erhält (nicht passive, nicht wenn schon 50% Rabatt). Danach geht diese Karte auf die Ablage.': {'EN': 'While visible: all Supplies in Reagents are recycled (not consumed). Usable once: choose a visible option to receive 20% OFF (not passive, not if already at 50% off). Afterwards this card goes to the Discard.', 'ES': 'Mientras esté visible: todas las Provisiones en Reactivos se reciclan (no se consumen). Usable una vez: elige una opción visible que reciba un 20% DESC. (no pasiva, no si ya tiene 50% de descuento). Después, esta carta va al descarte.'},
    'Solange sichtbar: alle „Benötigt Blutmond"-Optionen und Rituale sind nutzbar, auch ohne normale Blutmond-Karte im Slot.': {'EN': 'While visible: all "Requires Blood Moon" options and Rites are usable, even without a normal Blood Moon card in a slot.', 'ES': 'Mientras esté visible: todas las opciones y Ritos que «Necesitan Luna de Sangre» pueden usarse, incluso sin una carta normal de Luna de Sangre en una casilla.'},
    'Spiegelschliff: Privat oder öffentlich?': {'EN': 'Mirror-Grinding: Private or Public?', 'ES': 'Tallado del espejo: ¿privado o público?'},
    'Spuren verwischen': {'EN': 'Cover Your Tracks', 'ES': 'Borrar las huellas'},
    'Staatsstreich': {'EN': "Coup d'État", 'ES': 'Golpe de Estado'},
    'Stelle einen Freund dem Fremden vor': {'EN': 'Introduce a Friend to the Stranger', 'ES': 'Presenta a un amigo al Forastero'},
    'Speisung der Fünfzehn': {'EN': 'xxx', 'ES': 'xxx'},
    'Straßenpredigt': {'EN': 'Street Sermon', 'ES': 'Sermón callejero'},
    'Söldner anheuern': {'EN': 'Hire Mercenaries', 'ES': 'Contratar mercenarios'},
    'Titus sucht nach einigen Namen': {'EN': 'Titus Searches for a Few Names', 'ES': 'Titus busca algunos nombres'},
    'Titus, mein Kontakt ins Ausland': {'EN': 'Titus, My Contact Abroad', 'ES': 'Titus, mi contacto en el extranjero'},
    'Tsaa-Lung ringelt sich aus dem Dampf': {'EN': 'Tsaa-Lung Coils Out of the Steam', 'ES': 'Tsaa-Lung se enrosca saliendo del vapor'},
    'Umkehrung der Verhältnisse': {'EN': 'A Reversal of the Order', 'ES': 'La inversión del orden'},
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
    'Max-Gefahr': {'EN': 'Highest Peril', 'ES': 'Peligro máximo'},
    'Max-Ressourcengefahr': {'EN': 'Highest Resource Peril', 'ES': 'Peligro de recurso máximo'},
    'Druckerei + Netzwerk = Verbreiten + Beschlagnahmung':
        {'EN': 'Printworks + Network = Distribute + Seizure', 'ES': 'Imprenta + Red = Difundir + Incautación'},
    'Du könntest aus dieser Karte Kapital schlagen, aber du besitzt keine begehrenswerten Produktionsmittel.':
        {'EN': 'You could turn this card to profit, but you possess no desirable means of production.', 'ES': 'Podrías sacar provecho de esta carta, pero no posees medios de producción codiciables.'},
    'Bei Benutzung: wähle eine beliebige sichtbare Option – sie erhält ab jetzt 20% Rabatt.':
        {'EN': 'When used: choose any visible option — it receives 20% off from now on.', 'ES': 'Al usarla: elige cualquier opción visible – recibirá desde ahora un 20% de descuento.'},
    'Bei Erzeugung: alle Verdacht-Gefahren werden direkt auf die Ablage verlegt (kein Upgrade ausgelöst). Solange diese Karte irgendwo im Spiel ist: Verdacht-Gefahren bleiben beim Mischen auf der Ablage.':
        {'EN': 'On creation: all Suspicion perils are moved directly to the Discard (no upgrade triggered). While this card is anywhere in play: Suspicion perils stay on the Discard at each shuffle.', 'ES': 'Al generarse: todos los peligros de Sospecha se trasladan directamente al descarte (sin desencadenar mejora). Mientras esta carta esté en cualquier lugar del juego: los peligros de Sospecha permanecen en el descarte al barajar.'},
})


# Niederlage-Flavour (carddata.GAME_OVER_TEXTS) + Flucht-Popup – über TCard gezeigt.
_CARD_STRINGS.update({
    'Die Gier hat dich von innen ausgehöhlt. Das Gold, das du gehäuft hast, hat deinen Geist zersetzt – und am Ende fraß sich die Gier selbst auf.':
        {'EN': 'Greed has hollowed you out from within. The gold you heaped up corroded your mind — and in the end, Greed devoured even itself.', 'ES': 'La Avaricia te ha vaciado por dentro. El oro que amontonaste corroyó tu mente — y al final, la Avaricia se devoró a sí misma.'},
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
    'Die Schwäche hat dich verschluckt. Was du für eine vorübergehende Last hieltest, fraß sich tiefer und tiefer – bis nichts mehr übrig war, das hätte widerstehen können.':
        {'EN': 'Weakness has swallowed you. What you took for a passing burden ate deeper and deeper — until nothing remained that could resist.', 'ES': 'La Flaqueza te ha engullido. Lo que tomabas por una carga pasajera se hundió cada vez más hondo — hasta que no quedó nada capaz de resistir.'},
    'Der Brand hat dich verzehrt. Was als Kratzen begann, ist tief in deinen Leib gewachsen – am Ende blieb nur das schwarze Fleisch und ein letztes, langes Schweigen.':
        {'EN': 'The festering has consumed you. What began as a scratch grew deep into your body — in the end there remained only the black flesh and one last, long silence.', 'ES': 'La gangrena te ha consumido. Lo que empezó como un rasguño creció hondo en tu cuerpo — al final solo quedó la carne negra y un último y largo silencio.'},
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
