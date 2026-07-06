# -*- coding: utf-8 -*-
"""Füllt spanische Übersetzungen ('ES': 'xxx') in lang.py schlüsselbasiert auf.

Robust gegen Spaltenausrichtung: scannt zeilenweise, merkt sich den aktuellen
dict-Schlüssel (Schlüssel-zuerst), und ersetzt 'ES': 'xxx' durch die
hinterlegte Übersetzung, sobald der Schlüssel in TRANSLATIONS steht.
Idempotent: bereits übersetzte Zeilen enthalten kein 'xxx' mehr.

Die dynamisch erzeugten Loop-Strings (Spiegel-Flags, Asyl-Mengen) werden NICHT
hier behandelt – pending wird in diesen Regionen auf None gehalten.
"""
import re
import pathlib

LANG = pathlib.Path(__file__).resolve().parent.parent / "lang.py"

# DE-Schlüssel  ->  ES-Übersetzung. Wird batchweise erweitert.
TRANSLATIONS: dict[str, str] = {

    # ── Hauptmenü ────────────────────────────────────────────────────────────
    'menu_title':      'Juego de Culto del Año',
    'menu_new_game':   'Comenzar nueva partida',
    'menu_load':       'Cargar partida',
    'menu_tutorial':   'Tutorial',
    'menu_highscores': 'Mejores marcas',
    'menu_options':    'Opciones',
    'menu_quit':       'Salir',

    # ── Tutorial-Untermenü ───────────────────────────────────────────────────
    'tutorial_title':   'Tutorial',
    'tutorial_intro':   'Introducción',
    'tutorial_gods':    'Dioses',
    'tutorial_dangers': 'Peligros',
    'tutorial_back':    'Atrás',

    # ── Tutorial-Kapitelauswahl ──────────────────────────────────────────────
    'tut_kap_titel': 'Elegir capítulo',
    'tut_kap1':      'Fundamentos',
    'tut_kap2':      'Recursos y bóvedas',
    'tut_kap3':      'La Huida',
    'tut_kap4':      'Opciones divinas',
    'tut_kap5':      'Peligros',

    # ── Optionen-Menü ────────────────────────────────────────────────────────
    'options_title':         'Opciones',
    'options_resolution':    'Resolución',
    'options_fullscreen_on': '● Pantalla completa activa  (F11)',
    'options_fullscreen_off':'○ Pantalla completa  (F11)',
    'options_language':      'Idioma',
    'options_back':          'Atrás',

    # ── Allgemein ────────────────────────────────────────────────────────────
    'back':     'Atrás',
    'confirm':  '✓ Confirmar',
    'cancel':   '✗ Cancelar',
    'continue': 'Continuar',

    # ── Charakterauswahl ─────────────────────────────────────────────────────
    'charselect_title':  'Elige tu personaje',
    'charselect_sub':    'Pulsa en un personaje para comenzar la partida',
    'charitem_res_card': '{prefix}carta de {res} en el mazo',
    'charitem_protected':'+{n} rondas protegido',
    'charitem_res_danger':'Peligro de {res}',

    # ── Spielfeld – Stapel & Slots ───────────────────────────────────────────
    'pile_draw':         'Robo',
    'pile_draw_label':   'Robo: {n}',
    'pile_disc':         'Descarte',
    'pile_disc_label':   'Descarte: {n}',
    'pile_empty':        '(vacío)',
    'pile_shuffle':      'Barajando…',
    'pile_weitere':      'Más opc.',
    'pile_weitere_label':'Más opc.: {n}',
    'pile_aufgeschoben': 'Relegadas',
    'pile_aufgeschoben_label':'Relegadas: {n}',
    'storage_slot':      'Bóveda {n}',

    # ── Runde-1-Infokarte ────────────────────────────────────────────────────
    'runde1_info': 'Esta ronda: todas las opciones van al descarte. Los peligros no crecen.',

    # ── Dual-Overlay ─────────────────────────────────────────────────────────
    'dual_title_pay':    'Pago',
    'dual_title_gain':   'Elegir recursos',
    'dual_verb_pay':     'Paga',
    'dual_verb_gain':    'Recibe',
    'dual_info':         '{verb} {n} de {r1} + {r2} (a tu elección)',
    'dual_progress_pay': '{total} / {req} pagado',
    'dual_progress_gain':'{total} / {req} elegido',
    'dual_assigned':     '({n} asignado)',
    'dual_undo':         '↩ Deshacer',
    'dual_instr_pay':    'ESPACIO: Confirmar (cuando esté lleno)   ESC: Cancelar',
    'dual_instr_gain':   'ESPACIO: Confirmar (cuando esté lleno)   ESC: Resto a {r1}',

    # ── Pile-Viewing-Overlays ────────────────────────────────────────────────
    'viewing_weitere_auswahl':  'Elige una carta para el montón de robo',
    'viewing_weitere_behalten': '¿Qué cartas deben quedar encima del montón?',
    'viewing_instr_auswahl':    'Clic: poner una carta encima del montón de robo   ESPACIO/ESC: Omitir',
    'viewing_instr_behalten':   'Clic: marcar/desmarcar   ESPACIO: Confirmar   ESC: Todas al fondo',
    'viewing_unbenutzte_ablage':'Elige una carta para recuperar',
    'viewing_card_drawn':       'robada',
    'viewing_card_discarded':   'descartada',

    # ── Folgekarten-Overlay ──────────────────────────────────────────────────
    'folge_title':   'Elige una carta sucesora → {ziel}:',
    'folge_instr':   'Pulsa en una carta para elegirla',
    'folge_unknown': '(desconocida)',
    'folge_nachzieh':'Robo',
    'folge_ablage':  'Descarte',
    'runde':         'ronda',
    'runden':        'rondas',

    # ── Abreise-Panel ────────────────────────────────────────────────────────
    'abreise_prepare':  'Preparar la Huida',
    'abreise_packing':  'Haciendo las maletas...',
    'abreise_ready':    'Huyendo...',
    'abreise_no_geld':  '¡Faltan dineros!',
    'abreise_no_vorrat':'¡Faltan provisiones!',
    'abreise_score':    'Puntuación: {n}',

    # ── Abreise-Confirm-Overlay ──────────────────────────────────────────────
    'abreise_confirm_start_title':'¿Preparar la Huida?',
    'abreise_confirm_start_desc1':'Empacarás por turnos dineros, provisiones y reliquias,',
    'abreise_confirm_start_desc2':'hasta que no quede ninguna reliquia.',
    'abreise_confirm_start_desc3':'En la ronda siguiente vences',
    'abreise_confirm_start_desc4':'al esfumarte.',
    'abreise_confirm_end_title':  '¿Huir? (Puntuación: {n})',
    'abreise_confirm_end_desc':   'La partida termina. No hay vuelta atrás.',

    # ── Achievement-Popup ────────────────────────────────────────────────────
    'all_unlocked_title':'¡Logrado!',
    'all_unlocked_line1':'Has desbloqueado ya todos los personajes.',
    'all_unlocked_line2':'Gracias por jugar.',

    # ── Vorahnung-Popup ──────────────────────────────────────────────────────
    'abreise_warning_title':'Un presagio…',

    # ── Kultist-Announcement ─────────────────────────────────────────────────
    'kultist_title':'¡Lealtad quebrantada!',
    'kultist_line1':'Tus fieles hallan sospechosas tu ausencia y las',
    'kultist_line2':'carretas de mudanza. Ya no puedes',
    'kultist_line3':'contar con su lealtad.',

    # ── Gefahr-Announcement ──────────────────────────────────────────────────
    'danger_banned':      '¡PELIGRO CONJURADO!',
    'danger_weakened':    '¡PELIGRO DEBILITADO!',
    'danger_new':         '¡HA SURGIDO UN NUEVO PELIGRO!',
    'danger_intensified': '¡EL PELIGRO HA CRECIDO!',
    'danger_level_change':'Niv. {old}  →  Niv. {new}',
    'danger_level_max':   'Niv. {lv}  (Máx)',
    'danger_count_change':'Niv. {lv}  (×{old} → ×{new})',

    # ── Win-Screen ───────────────────────────────────────────────────────────
    'win_title':'¡VICTORIA!',
    'win_sub':  'Has puesto a salvo {n} reliquia(s).',
    'win_hint': 'R – Reiniciar con el mismo personaje    |    ESC – Menú principal',

    # ── Niederlage-Screen ────────────────────────────────────────────────────
    'lose_title':'DERROTA',
    'lose_hint': 'R – Reiniciar con el mismo personaje    |    ESC – Menú principal',

    # ── Aktions-Prompts ──────────────────────────────────────────────────────
    'prompt_erleuchtung':   'ILUMINACIÓN+: Pulsa una carta para descartar  (ESC = Cancelar)',
    'prompt_lange_hand':    'MANO LARGA: Pulsa opciones para MORTAL + 50% DESC.   (ESC = sellar el juramento)',
    'prompt_boost':         'REFORZAR: Pulsa una opción (+{n} uso)   (ESC = renunciar)',
    'prompt_rabatt_vergabe':'DESCUENTO: Pulsa una opción (recibe 20% de descuento)   (ESC = renunciar)',
    'prompt_tauschen':      'INTERCAMBIAR: Pulsa una opción (Reactivo ⇄ Producto)   (ESC = renunciar)',

    # ── Steuerungshinweise ───────────────────────────────────────────────────
    'ctrl_header':      'Controles:',
    'ctrl_space':       'ESPACIO – Confirmar jugada / Avanzar',
    'ctrl_enter':       'INTRO – Volver a barajar',
    'ctrl_esc':         'ESC – Deshacer',
    'ctrl_r':           'R – Reiniciar (tras la derrota)',
    'ctrl_pile_header': 'Clic en montón:',
    'ctrl_pile_kultist':'3× Adepto → Más opciones',
    'ctrl_pile_kontakt':'1× Contacto → Opciones relegadas',

    # ── Highscores ───────────────────────────────────────────────────────────
    'highscores_title':  'Mejores marcas',
    'highscores_empty':  'Aún no hay marcas.',
    'highscores_score':  '{n} reliquias',
    'hs_clear_btn':      'Borrar marcas',
    'hs_confirm_title':  '¿Borrar todas las marcas?',
    'hs_confirm_desc':   'Esta acción no se puede deshacer.',
    'hs_confirm_yes':    'Sí, borrar',
    'hs_confirm_no':     'Cancelar',
    'hs_loss_section':   'Intentos fallidos',
    'hs_loss_stopped_by':'Detenido por {danger} {lvl} en la ronda {runde}',

    # ── Spielstand laden ─────────────────────────────────────────────────────
    'load_title':'Cargar partida',
    'load_empty':'No hay partidas guardadas.',

    # ── In-Game System-Buttons ───────────────────────────────────────────────
    'ingame_save': 'Guardar partida',
    'ingame_leave':'Abandonar partida',

    # ── Quit-Dialog ──────────────────────────────────────────────────────────
    'quit_title': '¿Abandonar la partida?',
    'quit_sub':   'Se perderá el progreso no guardado.',
    'quit_yes':   'Sí',
    'quit_cancel':'Cancelar',

    # ── Speicherslot-Overlay ─────────────────────────────────────────────────
    'storage_select_hint':'Bóveda {n}: Elige una carta  (ESC = Cancelar)',
    'storage_pay':        'Paga {n} ×',
    'storage_refund':     'Recibe {n} ×',

    # ── Karten-Effekttexte ───────────────────────────────────────────────────
    'card_fx_erleuchtung':         'Todas las cartas visibles',
    'card_fx_erleuchtung_discard': 'Descartar una carta (clic)',
    'card_fx_wissen_floor':        'Eleva tu Saber a 20',
    'card_fx_vertreibt_erl':       'Disipa las iluminaciones ajenas',
    'card_fx_raecher_spawn':       'Engendra {lv}× Azote de los Dioses (Niv.{lv}) en el mazo',
    'card_fx_genutzt_gefahr':      'Usada: Peligro −1',
    'card_fx_ungenutzt_verdacht_lv':'Sin usar: +{lv} Sospecha, +{lv}× Herida',
    'card_fx_ungenutzt_verdacht':  'Sin usar: +{lv} Sospecha',
    'card_fx_steigt_nicht':        'No crece por sí sola',

    # ── Karten-Effekttexte (Forts.) ──────────────────────────────────────────
    'card_fx_mond_pushoff_1':  'Sin usar: −{lv} Flaqueza y Herida,',
    'card_fx_mond_pushoff_2':  'luego mejora',
    'card_fx_raserei_pushoff': 'Sin usar: Herida ↑',
    'card_fx_alle_gefahren_0': 'Todos los peligros → 0',
    'card_fx_alle_gefahren_set':'Todos los peligros de recurso → Niv.{lv}',
    'card_fx_pushoff_prefix':  'Sin usar:',
    'card_fx_gefahr_upgrade':  'Peligro {name} ×{n}',
    'card_fx_gefahr_set':      'Peligro {name} → Niv.{lv}',
    'card_fx_gefahr_delta':    'Peligro {name} {sign}{delta}Niv',
    'card_fx_folgekarte_prefix':'Carta sucesora: ',
    'card_fx_swap_io':         'Invierte la dirección de una opción simple (1:1).',
    'card_fx_polizei_bedingung':'Solo con un peligro de Sospecha activo y Sospecha ≤ 25',
    'card_fx_knochenverwertung':'Aprovechamiento de huesos: {rabatt} de descuento → quedan {akt} Adeptos',

    # ── Produkt-Bereich-Warntexte (Renderer) ─────────────────────────────────
    'beschlag_push':            'Empuje al descarte: elimina todas',
    'beschlag_kein_effekt':     'Sin efecto, pues no tienes medios de producción',
    'polizei_warn_trubel':      'Con tanto alboroto, nada puedo hacer por ellos.',
    'polizei_warn_keine_akte':  'Ni siquiera tenemos un expediente sobre usted.',
    'ablenkung_warn_vorgewarnt':'Lo ven venir. ¿Alguien les ha avisado?',

    # ── Dynamische Flag-Tooltips (Renderer) ──────────────────────────────────
    'flagtip_gierig':       'Avara – multiplicador ×{faktor}. Con cada uso, el factor sube en 1 y multiplica todos los costes base (es permanente). Coste actual: {now}.',
    'flagtip_folge_header': 'Cartas sucesoras tras el uso:',
    'flagtip_folge_wahl':   '  Elige una:',
    'flagtip_folge_edukt':  '    Reactivo: ',
    'flagtip_folge_produkt':'    Producto: ',

    # ── Debug-Highscore-Editor ───────────────────────────────────────────────
    'dbg_hs_modify': '[DEBUG] Modificar mejores marcas',
    'dbg_hs_edit':   '[DEBUG] Editar mejores marcas',
    'dbg_hs_empty':  '(sin entradas)',
    'dbg_hs_add':    '+ Añadir entrada',
    'dbg_hs_entry':  'Editar entrada',
    'dbg_hs_points': '#{n}  {score} pts.',
    'dbg_hs_f_score':'Puntuación',
    'dbg_hs_f_char': 'Personaje',
    'dbg_hs_f_date': 'Fecha (DD/MM/AAAA)',

    # ── Tutorial-Hints ───────────────────────────────────────────────────────
    'tut_hint_weiter':          'Espacio / Intro  →  continuar',
    'tut_hint_schliessen':      'Espacio / Intro  →  cerrar',
    'tut_hint_teil2':           'Espacio / Intro  →  seguir a la Parte 2',
    'tut_hint_teil3':           'Espacio / Intro  →  seguir a la Parte 3',
    'tut_hint_verlassen':       'Espacio / Intro  →  salir del tutorial',
    'tut_hint_karten_ziehen':   'Espacio  →  robar cartas',
    'tut_hint_runde_beenden':   'Intro  →  terminar la ronda',
    'tut_hint_op_klick':        'Pulsa una carta de opción',
    'tut_hint_choice_klick':    'Pulsa la mitad superior o inferior',
    'tut_hint_zug_best':        'Espacio  →  confirmar la jugada',
    'tut_hint_weitere_schieben':'Espacio para empujar  ·  clic en Más opc.',
    'tut_hint_popup_blendet':   'Espacio oculta este aviso',
    'tut_hint_weiterschieben':  'Espacio  →  empujar las cartas',
    'tut_hint_kultopfer':       'Desbloquea una bóveda, luego deposita la ofrenda de culto',
    'tut_hint_karte_nutzen':    'Usa la carta o apártala',
    'tut_hint_gott_klick':      'Clic + Espacio  →  usar la opción divina',
    'tut_hint_gott_steigern':   'Clic + Espacio  →  subir al dios hasta el nivel 5',
    'tut_hint_gier_klick':      'Clic + Espacio  →  repeler la Avaricia',
    'tut_hint_enter_demo':      'INTRO  →  terminar la ronda al instante',
    'tut_hint_abreise':         "Pulsa 'Preparar la Huida'",
    'tut_hint_fortsetzen':      'Espacio / Intro  →  continuar  ·  o Nueva partida',

    # ── Tutorial-Schritttexte ────────────────────────────────────────────────
    'tut_s0_text': "¡Bienvenido al tutorial!\n\nJuegas como el Aspirante: un novicio del culto en busca de poder arcano.\n\nTu meta: reunir reliquias.",
    'tut_s1_text': "Aquí abajo ves tus 7 recursos:\n\nDineros, Adepto, Provisiones, Saber, Contacto, Sospecha, Reliquia.\n\nImportante: la Sospecha es un recurso NEGATIVO: NO quieres acumularla. Las reliquias, en cambio, son tu meta: solo con reliquias en el equipaje podrás vencer al final.",
    'tut_s2_text': "Este es tu montón de robo.\n\nDe aquí pasan las cartas a las casillas.",
    'tut_s3_text': "Las cartas caen en las 12 casillas.\n\nLa fila superior se llena de derecha a izquierda; la inferior, de vuelta hacia la derecha.",
    'tut_s4_text': "El montón de descarte.\n\nLas cartas usadas y sin usar acaban aquí. Cuando el montón de robo se vacía, todas las cartas se barajan y se apilan de nuevo: eso es una ronda.\n\nEn el tutorial, todas las cartas sin usar van al montón de descarte.",
    'tut_s_choice1_text': "La mayoría de las opciones entran en juego como CARTAS DE ELECCIÓN.\n\nUna carta de elección muestra dos opciones: arriba y abajo, cada una con su nombre. Los círculos de color a su lado son el REACTIVO: lo que cuesta cada lado. La doble flecha representa la elección de uno u otro.\n\nTomas exactamente UNO de los dos lados.",
    'tut_s_choice2_text': "Ahora tú: pulsa la mitad superior O la inferior.\n\nLa carta de elección se rompe y la opción elegida aparece en su lugar, ahora con sus valores completos (Reactivo arriba, Producto abajo).",
    'tut_s5_text': "Pulsa ESPACIO para robar cartas.\n\nSigue robando hasta que aparezca la última carta del montón: el Carcelero.",
    'tut_s6_text': "Pulsa INTRO para terminar la ronda al instante, en vez de esperar a que el Carcelero llegue al descarte por sí solo.\n\nEl Carcelero pasa al descarte, el montón se baraja y robas de nuevo.\n\nTerminar una ronda antes de tiempo tiene la ventaja de que ciertas cartas dañinas quizá aún no hayan aparecido, pero a eso llegaremos más tarde.",
    'tut_s7_text': "Las cartas de opción muestran arriba los Reactivos (lo que gastas) y abajo los Productos (lo que ganas).\n\n¡Pulsa una carta de opción para seleccionarla!",
    'tut_s8_text': "Has seleccionado una carta.\n\nPulsa ESPACIO para confirmar la jugada. Pueden seleccionarse varias cartas a la vez antes de confirmar.",
    'tut_s9_text': "¡Bien! Ahora te toca a ti.\n\nReúne reliquias: esa es tu meta.\n\nMeta de la Parte 1: 2 reliquias.",
    'tut_s11_text': "¡Parte 1 completada!\n\nYa conoces los fundamentos: robar cartas, usar opciones, completar una ronda.\n\nPero aún no hemos terminado: quedan por aprender las cartas de recurso, más montones y las bóvedas.",
    'tut_s12_text': "Reconstruimos un momento el tablero para mostrar las siguientes mecánicas.",
    'tut_s13_text': "Las cartas con fondo verde son cartas de recurso. Son pasivas: no puedes pulsarlas.\n\nEn cuanto llegan al montón de descarte, entregan su recurso automáticamente y desaparecen.\n\nMira: entra una carta de Adepto normal. Vale 1 Adepto.",
    'tut_s14_text': "En cada carta ves pequeños estandartes de color: son los distintivos. Muestran las propiedades de la carta:\n\n• PASIVA  →  no se puede pulsar\n• RECURSO  →  entrega recurso al descartarse\n• RECURRENTE  →  va al descarte aun sin usar\n• … y algunos más.\n\nPasa el ratón sobre un distintivo para leer su explicación.",
    'tut_s15_text': "Aquí llega otra carta de recurso: ∞×2 Adepto.\n\nImportante: las cartas de recurso pueden tener distintos valores. El número tras el símbolo × indica cuántas unidades entregan en cada llegada al descarte; esta, pues, aporta 2 Adeptos de golpe.\n\nEl signo ∞ significa que la carta no desaparece al descartarse, sino que vuelve a estar en el montón en la ronda siguiente.\n\nAl barajar, las cartas ∞ del mismo tipo se agrupan.",
    'tut_s16_text': "Mira: aquí llega un montón nuevo: Más opciones.\n\nEn él reposan cartas que aún no están en tu mazo.\n\nEn cada barajada, las 4 cartas superiores de este montón se mezclan automáticamente con el montón de robo, por sí solas.\n\nSi no quieres esperar: con 3 Adeptos puedes ver ahora mismo las 5 cartas superiores y llevarte una a tu mazo. Los Adeptos los recuperas en la ronda siguiente, así que solo te desprendes de ellos un tiempo.",
    'tut_s17_text': "Necesitas 3 Adeptos para mirar el montón de Más opciones.\n\nAhora mismo no tienes ninguno, pero en el tablero están tus dos cartas de recurso de Adepto (valor 1 + ∞×2). En cuanto lleguen al montón de descarte, juntas darán suficiente.\n\nAsí que pulsa Espacio para empujar las cartas hasta que caigan por la derecha y entreguen Adeptos.",
    'tut_s18_text': "Pulsa el montón de Más opciones en cuanto tengas 3 Adeptos.\n\nSi aún no bastan: sigue pulsando Espacio para empujar cartas por el tablero.",
    'tut_s19_text': "La selección transcurre en dos fases:\n\nFase 1: pulsa UNA carta para colocarla en lo más alto del montón de robo; será la próxima en entrar en juego. Esta fase también puedes omitirla.\n\nFase 2: de las cartas restantes, marca con un clic cuáles van a la CIMA del montón de Más opciones (así las recuperas más fácilmente). Las cartas sin marcar se deslizan al FONDO del montón.\n\nEn la selección, Espacio / Intro finaliza la elección.",
    'tut_s20_text': 'Tus 3 Adeptos vuelven con la siguiente ronda.\n\nMira el montón de descarte: ahí hay ahora una carta "Adepto ×3". Cuando pase de nuevo, recuperarás los 3 Adeptos.',
    'tut_s21_text': "Aquí llega el montón de Opciones relegadas.\n\nSi empujas una carta de opción normal fuera de tus casillas sin usarla, no acaba en el descarte, sino aquí, y queda así, de momento, fuera de tu mazo. Si no cuidas tus opciones, con el tiempo menguan tus posibilidades.\n\n(Las opciones divinas y los peligros, que conocerás más adelante, NO van al montón de relegadas.)",
    'tut_s22_text': "Con Contactos puedes mirar el montón de relegadas y traer cartas de vuelta al juego.\n\nLa selección funciona igual que en el montón de Más opciones: primero una carta a la cima del montón de robo, luego marcar el resto cima/fondo.\n\nNo hace falta que lo pruebes ahora; basta con que lo recuerdes.",
    'tut_s23_text': "Las dos bóvedas aparecen ahora bajo los montones.\n\nAquí puedes guardar cartas de opción para usarlas más tarde; sobreviven incluso al final de la ronda.",
    'tut_s24_text': "Primero debes desbloquear la fila superior y las bóvedas.\n\nLas casillas normales se abren de delante hacia atrás en cuanto tienes suficiente Saber; sin Saber, a partir de ahora ya no ves la fila superior.\n\nLas bóvedas están inactivas al principio. Las desbloqueas con algo de dineros: la bóveda 1 cuesta 5, la bóveda 2 cuesta 10. Los dineros se descuentan al instante.\n\nSi ya no necesitas una bóveda vacía, vuelves a cerrarla y recuperas los dineros.",
    'tut_s25_text': "Pulsa una bóveda inactiva para desbloquearla (los dineros se descuentan al instante).\n\nDespués pulsas la bóveda de nuevo y eliges la carta que quieres guardar, o la depositas directamente con doble clic.\n\nSolo pueden guardarse cartas de opción visibles y no pasivas; por tanto, no las cartas boca abajo de la fila superior.",
    'tut_s26_text': "Mira, justo ahora entra en juego una carta especial.\n\nPero, por tu bajo Saber, todavía yace boca abajo en la fila superior: aún no ves qué es.\n\nPulsa Espacio para empujar cartas hasta que la nueva carta se haga visible abajo.",
    'tut_s27_text': 'Ahí está: "Gran ofrenda de culto": 20 Adeptos por 7 reliquias.\n\n¡Un balance de ensueño! Pero ahora mismo no puedes permitirte 20 Adeptos. No dejes que la carta se deslice sin usar al montón de relegadas: sería una lástima. ¡Guárdala para más tarde!\n\nDesbloquea una bóveda (púlsala) y deposita la carta en ella, con otro clic + elección de carta o directamente con doble clic sobre la carta.',
    'tut_s28_text': "¡Estupendo! La carta sobrevive ahora a los finales de ronda.\n\nPuedes usarla con normalidad (pulsarla + Espacio) o, en cuanto el Carcelero esté en el tablero, empujarla al descarte con doble clic sobre la carta guardada.\n\n¿Acabas de descartar una carta SIN QUERER? Mientras no hagas otra acción de bóveda, puedes deshacer tu última jugada directamente con doble clic, incluso sin un Carcelero visible.\n\nHaz una de las dos cosas para vaciar de nuevo esta bóveda.",
    'tut_s29_text': "¡Parte 2 completada!\n\nYa conoces:\n• las cartas de recurso (normales + ∞)\n• los distintivos\n• el montón de Más opciones\n• el montón de Opciones relegadas\n• las bóvedas\n\nSeguimos con la Parte 3: la Huida.",
    'tut_s30_text': "Pasamos a la última parte: la Huida.\n\nCuando estés listo para huir con tus reliquias, pulsa 'Preparar la Huida'.\n\nEntonces empacarás por turnos dineros, provisiones y reliquias, hasta que no quede ninguna reliquia.\n\nEn la ronda siguiente vences al esfumarte.",
    'tut_s31_text': "Tienes 5 dineros, 5 provisiones y 5 reliquias, además de tu mazo completo.\n\n¡Pulsa ahora 'Preparar la Huida' para comenzar la Huida!",
    'tut_s33_text': "¡Ya has aprendido lo esencial!\n\nPuedes continuar el tutorial para conocer las opciones divinas y los peligros, o empezar directamente una nueva partida y descubrir el resto por ti mismo.\n\nEspacio / Intro → continuar el tutorial",
    'tut_s34_text': "¡Has superado el tutorial básico, enhorabuena!\n\nAntes de volver al menú principal, dos temas importantes con los que te toparás enseguida en el juego de verdad: las opciones divinas y los peligros.",
    'tut_s35_text': "Las opciones divinas son cartas especiales: tu fuente más importante de reliquias. Para casi cada recurso hay un dios, y cada uno tiene cinco niveles. USAR una opción divina despierta al dios: sube al siguiente nivel y, después, regresa su versión más poderosa.\n\nEl nivel 1 es especial: NO es recurrente. Si lo empujas fuera del campo sin usarlo, va al montón de relegadas y solo se recupera con Contactos. Hay que despertar primero el interés del dios.\n\nAquí ves al dios de los Dineros en el nivel 1. Cuesta 3 dineros y aún no da reliquia, pero despierta. Úsalo ahora: púlsalo y Espacio.",
    'tut_s36_text': "El dios ha despertado: ahora en el nivel 2.\n\nLos niveles 2 a 4 son los niveles normales: son RECURRENTES. Si no los usas, van al montón de descarte y vuelven por sí solos en la siguiente barajada. Aquí puedes tomarte tu tiempo.\n\nCada nivel cuesta más dineros, pero a cambio te regala más reliquias. Sigue usando al dios: tras cada uso, el siguiente nivel se baraja de vuelta al campo. Súbelo así hasta el nivel 5.",
    'tut_s37_text': "Nivel 5: el nivel más alto. Se invoca al dios mismo y te regala 6 reliquias de un solo golpe.\n\nEl nivel 5 también es especial: es de UN USO. Si llega al montón de descarte por cualquier vía —usado o empujado sin usar—, desaparece para siempre del juego. Aquí debes golpear deprisa.\n\nInvoca al dios una última vez: púlsalo y Espacio.",
    'tut_s38_text': "Peligros\n\nLos peligros son el único antagonista del juego; solo por ellos puede fracasar una partida. Hay peligros de toda índole por dominar, pero los más importantes están asociados cada uno a un recurso. Así, por ejemplo, los Dineros traen consigo el peligro de la Avaricia.\n\nAquí ves la Avaricia, nivel 1. Recorre tu campo como una carta de opción, pero solo exige y no da nada.",
    'tut_s39_text': "Tienes 5 dineros; la Avaricia exige 3.\n\nPuedes empujarla primero por tus casillas con tranquilidad (Espacio) y observar cómo se desplaza; en el tutorial no pasa nada si llega del todo al fondo. ¡Pero en el juego de verdad NO deberías dejar que se deslice hasta el descarte, o subirá de nivel!\n\nRepélela cuando quieras deshacerte de ella: pulsa la carta y pulsa Espacio.",
    'tut_s40_text': "Bien. El peligro repelido va al descarte y queda fuera de juego esta ronda.\n\nLos peligros tienen niveles del 1 al 5. En los peligros que suben de nivel, el nivel 5 es MORTAL: si una carta así llega sin usar a tu montón de descarte, la partida termina.\n\n",
    'tut_s41_text': "Hay dos vías importantes por las que los peligros suben de nivel:\n\n1) Tras cada rebarajada, sube de nivel automáticamente aquel peligro cuyo recurso asociado más posees: si acumulas muchos dineros, por ejemplo, llega la Avaricia. Si atesoras Adeptos, un predicador rival amenaza con azuzar a tus fieles.\n\n2) Si dejas que una carta de peligro se deslice sin usar al montón de descarte, sube de nivel justo esa clase de peligro.",
    'tut_s42_text': "¿Recuerdas el INTRO de la Parte 1? Con él podías terminar una ronda al instante.\n\nAquí ves por qué es útil: los soplones informan de una Policía mortal que llega como próxima carta del montón de robo, y el montón está casi vacío.\n\nPulsa ahora INTRO para terminar la ronda al instante (el Carcelero pasa al descarte, todo se baraja de nuevo). Así la carta mortal ya no aparece en esta ronda.",
    'tut_s43_text': "Puedes repeler una carta de peligro concreta de forma temporal, como acabas de hacer con la Avaricia. Pero de la mayoría de los peligros no puedes librarte para siempre: regresan, cada vez más fuertes.\n\nCon ello, la dificultad de una partida crece sin remedio. Por eso planea tu Huida a tiempo: una partida que se eterniza ya no logra grandes triunfos.",
    'tut_s44_text': "Un peligro merece atención especial: la Policía.\n\nNo pende de un recurso normal, sino de la Sospecha, un recurso negativo. La Sospecha la ganas como efecto secundario de muchas opciones lucrativas; mucha Sospecha atrae pronto sobre ti la atención de la Policía.\n\nEl peligro de la Policía es mortal en CUALQUIER nivel, no solo en el 5. Solo puedes librarte de él mediante el soborno, y la suma necesaria crece con tu Sospecha y con el nivel de la Policía",
    'tut_s45_text': "¡Eso es todo!\n\nYa conoces las mecánicas más importantes. Mucha suerte en tu primera partida de verdad.",
    'tut_op_intro_text': "Esta es la primera etapa de un Ardid.\n\nLos Ardides son planes de varias etapas: inviertes ahora para obtener más después.\n\nTras usarlo, eliges entre dos continuaciones; verás el campo de elección en cuanto hayas usado la carta.",
    'tut_op_intro_hint': 'Espacio / Intro  →  continuar',
    'tut_stuck_text': "Fuiste demasiado avaricioso, al parecer.\n\nSe te retiran las reliquias que te quedan; quizá basten para un último intento.",
    'tut_stuck_hint': 'Espacio / Intro  →  entendido',
    'tut_new_game_btn': 'Comenzar nueva partida',

    # ══ _CARD_STRINGS ════════════════════════════════════════════════════════
    # ── Ressourcen ───────────────────────────────────────────────────────────
    'Geld':       'Dineros',
    'Kultist':    'Adepto',
    'Vorrat':     'Provisiones',
    'Wissen':     'Saber',
    'Kontakt':    'Contacto',
    'Verdacht':   'Sospecha',
    'Reliquie':   'Reliquia',
    'Schwäche':   'Flaqueza',
    'Verletzung': 'Herida',
    'Nichts':     'Nada',
    'Mond':       'Luna',
    'Flüchtling': 'Refugiado',
    'Gelehrter':  'Erudito',
    'Adliger':    'Noble',
    'Querulant':  'Descontento',

    # ── Flag-Chips ───────────────────────────────────────────────────────────
    'RESSOURCE':        'RECURSO',
    'SICHTBAR':         'VISIBLE',
    'PASSIV':           'PASIVA',
    'SPEICHERBAR':      'GUARDABLE',
    'TÖDLICH':          'MORTAL',
    'SCHWINDEND':       'MENGUANTE',
    'BESCHLAGNAHMT':    'INCAUTADA',
    'GIERIG':           'AVARA',
    '20% RABATT':       '20% DESC.',
    '50% RABATT':       '50% DESC.',
    'RITUALE':          'RITOS',
    'SCHÜTZT':          'AMPARA',
    'SPIEGEL':          'ESPEJO',
    'UMLAUF':           'RECURRENTE',
    'UNTEN':            'FONDO',
    'OBEN':             'CIMA',
    'ERBLINDUNG':       'CEGUERA',
    'GANZER ZUG':       'TURNO ENTERO',
    'SCHLIESS.':        'CIERRE',
    'EINMALIG':         'UN USO',
    'BLUTMOND':         'LUNA DE SANGRE',
    'RÄCHER IN KETTEN': 'AZOTE EN CADENAS',
    'RITUAL':           'RITO',
    'UNVERWUNDBAR':     'INVULNERABLE',
    'ABNUTZUNG':        'DESGASTE',
    'VERGÄNGLICH':      'PERECEDERA',

    # ── Konzept-Kartennamen & Flavor ─────────────────────────────────────────
    'Rächer der Götter': 'Azote de los Dioses',
    'Rächer in Ketten':  'Azote en Cadenas',
    'Flucht':            'la Huida',
    'Dieser Stapel war nur für dich bestimmt. Ich gehe jetzt und schließe ihn.':
        'Este montón estaba destinado solo a ti. Ahora me voy y lo cierro.',

    # ── Charaktere: Namen ────────────────────────────────────────────────────
    'Aspirant':         'Aspirante',
    'Couponschneider':  'Recortacupones',
    'Spekulant':        'Recortacupones',
    'Krämer':           'Acaparador',
    'Agent':            'Agente',
    'Altganove':        'Viejo Maleante',
    'Substanzorakel':   'Oráculo de las Sustancias',
    'Eremit':           'Ermitaño',
    'Gefallener Engel': 'Ángel Caído',

    # ── Charaktere: Flavour-Texte ────────────────────────────────────────────
    'Die Stadt scheint mich nicht zu brauchen. Aber wenn sich die Türen nicht von selbst öffnen, dann muss ich wohl eine eintreten.':
        'La ciudad no parece necesitarme. Pero si las puertas no se abren por sí solas, habré de derribar una a patadas.',
    'Das Geld arbeitet für mich, nicht umgekehrt – das habe ich früh verstanden. Wenn es an seltenen Tagen zuhause arbeitet, höre ich es manchmal atmen.':
        'El dinero trabaja para mí, no al revés; lo comprendí pronto. Y en los raros días en que se queda en casa trabajando, a veces lo oigo respirar.',
    'Ich werfe nichts fort, niemals. Was einmal mir gehört hat, das bleibt, auch wenn ich längst vergessen habe wofür.':
        'No tiro nada, nunca. Lo que una vez fue mío, mío se queda, aunque hace ya mucho que olvidé para qué.',
    'Gestern war ich ein anderer, glaube ich. Heute weiß ich es nicht mehr genau, und das ist wohl auch besser so.':
        'Ayer era otro, creo. Hoy ya no lo sé con certeza, y acaso sea mejor así.',
    'Wieder draußen, endlich. Was Autoknacker-Joe wohl macht? Ich bin auf Bewährung frei, und Kontakte haben sich immer bewährt.':
        'Otra vez fuera, por fin. ¿Qué será de Joe el Revientacoches? Salí por buena conducta, y mis contactos siempre se han portado igual de bien.',
    'Seit dem Unfall lässt mich nur das Pulver wieder klar sehen. Es matert mich, aber diesen Preis zahle ich gern.':
        'Desde el accidente, solo el polvo me devuelve la visión clara. Me martiriza, pero ese precio lo pago de buen grado.',
    'Wenn ich rede, wird es still, und dann sind sie auf einmal viele. Abends schicke ich sie weg, ich brauche meine Ruhe. Sozusagen.':
        'Cuando hablo, se hace el silencio, y entonces, de pronto, son muchos. Al caer la tarde los despido; necesito mi sosiego. Por así decirlo.',
    'Ich habe einen Schatz aus dem Paradies gestohlen. Ein Wächter ist mir nach, und er lässt nicht mehr ab.':
        'Robé un tesoro del Paraíso. Un Guardián me sigue el rastro, y ya no ceja.',

    # ── Flag-Tooltips (Hover-Erklärungen) ────────────────────────────────────
    '20% Rabatt – alle Eduktkosten außer Verdacht sind um 20% reduziert. Verdacht im Produkt ist ebenfalls um 20% reduziert.':
        '20% de descuento – todos los costes de Reactivo salvo la Sospecha se reducen un 20%. La Sospecha en el Producto también se reduce un 20%.',
    '50% Rabatt – alle Eduktkosten außer Verdacht sind um 50% reduziert. Verdacht im Produkt ist ebenfalls um 50% reduziert. Stapel nicht mit anderen Rabatten.':
        '50% de descuento – todos los costes de Reactivo salvo la Sospecha se reducen un 50%. La Sospecha en el Producto también se reduce un 50%. No se acumula con otros descuentos.',
    'Beschlagnahmung – Bestechung: 2 Geld/Kontakt je permanent (∞) produzierter Einheit der häufigsten ∞-Ressource (gestapelte ∞×N zählen N). Nicht bezahlt: ALLE ∞-Karten dieses Typs verschwinden aus dem Spiel. Kehrt übers Mischen zurück.':
        'Incautación – soborno: 2 Dineros/Contacto por cada unidad producida de forma permanente (∞) del recurso ∞ más frecuente (las ∞×N apiladas cuentan como N). Sin pagar: TODAS las cartas ∞ de ese tipo desaparecen del juego. Regresa al barajar.',
    'Benutzen verbraucht den ganzen Zug – nicht kombinierbar mit anderen Karten.':
        'Usarla consume el turno entero – no combinable con otras cartas.',
    'Bleibt im Umlauf – geht nach der Nutzung immer auf den Ablagestapel, wird also nie aussortiert.':
        'Permanece en circulación – tras usarla siempre va al montón de descarte, así que nunca se retira.',
    'Diese Karte wird bei Benutzung zerstört.':
        'Esta carta se destruye al usarla.',
    'Diese Karte wird bei ungenutztem Ablegen zerstört.':
        'Esta carta se destruye si se descarta sin usar.',
    'Diese Option ist nur während eines Blutmondes verfügbar.':
        'Esta opción solo está disponible durante una Luna de Sangre.',
    'Einmalig – verschwindet aus dem Spiel, sobald sie irgendwie abgelegt wird.':
        'Un solo uso – desaparece del juego en cuanto se descarta de cualquier modo.',
    'Es wird schwarz um mich. Nur ein spezielles Pulver kann mich jetzt retten.':
        'Todo se vuelve negro a mi alrededor. Solo un polvo especial puede salvarme ahora.',
    'Gierig – bei jeder Nutzung steigen die Kosten um den Basiswert.':
        'Avara – con cada uso, el coste sube en el valor base.',
    'Immer sichtbar – liegt immer offen, unabhängig vom Wissensstand.':
        'Siempre visible – yace siempre boca arriba, sea cual sea tu nivel de Saber.',
    'Liegt oben – diese Karte landet nach jedem Mischen ganz oben im Nachziehstapel.':
        'Yace en la cima – tras cada barajada, esta carta acaba en lo más alto del montón de robo.',
    'Liegt unten – diese Karte landet nach jedem Mischen ganz unten im Nachziehstapel.':
        'Yace en el fondo – tras cada barajada, esta carta acaba en lo más bajo del montón de robo.',
    'Passiv – kann nicht angeklickt oder genutzt werden.':
        'Pasiva – no se puede pulsar ni usar.',
    'Ressourcenkarte – gibt automatisch die Ressource, sobald sie den Ablagestapel erreicht.':
        'Carta de recurso – entrega su recurso automáticamente en cuanto llega al montón de descarte.',
    'Rituale sind mächtige, mehrstufige Ketten. Die letzte Stufe jedes Rituals erfordert einen Blutmond. Kommt eine Ritual-Karte ungenutzt auf die Ablage, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet. Ausnahme: Die Startkarte jedes Rituals fällt bei Nichtnutzung folgenlos weg – erst die Folgestufen sind bindend.':
        'Los Ritos son cadenas poderosas de varias etapas. La última etapa de cada Rito exige una Luna de Sangre. Si una carta de Rito llega sin usar al descarte, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas. Excepción: la carta inicial de cada Rito desaparece sin consecuencias si no se usa; solo las etapas siguientes son vinculantes.',
    'Ritualkarte: Rituale sind spezielle Operationen. Wird eine Karte ungenutzt abgelegt, entsteht ein Rächer der Götter und alle Karten dieses Rituals werden vernichtet.':
        'Carta de Rito: los Ritos son Ardides especiales. Si una carta se descarta sin usar, surge un Azote de los Dioses y todas las cartas de ese Rito quedan destruidas.',
    'Schwindend – wenn diese Gefahr abgewendet (genutzt) wird, sinkt sie um 1 Level.':
        'Menguante – cuando este peligro se repele (se usa), baja 1 nivel.',
    'Schützt – blockiert Schwäche-/Verletzungs-Upgrades (je 1 Leben) und fängt tödliche Gefahren ab, statt dass du verlierst. Das Abfangen kostet Leben je nach Gefahrstärke; bei 0 Leben löst er sich auf.':
        'Ampara – bloquea las mejoras de Flaqueza/Herida (1 vida cada una) e intercepta los peligros mortales en lugar de que pierdas. La intercepción cuesta vidas según la fuerza del peligro; con 0 vidas se disuelve.',
    'Speicherbar – kann trotz Passivität auf einen Speicherslot abgelegt und wieder herausgenommen werden.':
        'Guardable – pese a ser pasiva, puede depositarse en una bóveda y retirarse de nuevo.',
    'Tödlich – erreicht diese Karte UNGENUTZT den Ablagestapel, ist das Spiel verloren.':
        'Mortal – si esta carta llega SIN USAR al montón de descarte, la partida está perdida.',
    'Der Schwarze Spiegel invertiert Gefahrenänderungen nach oben und unten. Pro Ressource kann er dies zweimal tun, die dritte Änderung bricht ihn.':
        'El Espejo Negro invierte los cambios de peligro, tanto al alza como a la baja. Por recurso puede hacerlo dos veces; el tercer cambio lo rompe.',
    'Verschwindet, sobald kein Rächer in Ketten mehr im Spiel ist.':
        'Desaparece en cuanto ya no queda ningún Azote en Cadenas en juego.',
    'Solange sichtbar: Ungenutzte Gefahren bringt keine Niederlage, außer in einem speziellen Fall...':
        'Mientras esté visible: los peligros sin usar no traen la derrota, salvo en un caso especial...',
    'Wenn eine Gefahr hoch- oder runtergestuft wird (kein SET), invertiert der Spiegel die Richtung. Pro Ressource kann er dies zweimal tun (Leichter Kratzer → Tiefer Riss). Beim dritten Mal wird er zerstört statt zu invertieren. Wirkt auf alle 7 Ressourcen sowie Schwäche und Verletzung.':
        'Cuando un peligro sube o baja de nivel (no un SET), el Espejo invierte la dirección. Por recurso puede hacerlo dos veces (Leve Rasguño → Grieta Profunda). A la tercera, se destruye en vez de invertir. Afecta a los 7 recursos, además de a la Flaqueza y la Herida.',

    # ── Karteninhalte A–G ────────────────────────────────────────────────────
    'Ablenkungsmanöver': 'Maniobra de distracción',
    'Abtauchen': 'Ocultarse',
    'Agent in Deckung': 'Agente encubierto',
    'Alles zu seiner Zeit': 'Cada cosa a su tiempo',
    'Alte Freunde aufspüren': 'Rastrear a viejos amigos',
    'Alte Freunde warten': 'Los viejos amigos esperan',
    'Anhängerschaft': 'Feligresía',
    'Antiquitätenhändler': 'Anticuario',
    'Antiquitätenkauf': 'Compra de antigüedades',
    'Antworte der Traumerscheinung': 'Responde a la aparición del sueño',
    'Artefaktanalyse': 'Análisis del artefacto',
    'Asyl gewähren': 'Conceder asilo',
    'Auflösung': 'Disolución',
    'Auftragsrekrutierung': 'Reclutamiento por encargo',
    'Ausnahmezustand': 'Estado de excepción',
    'Bald verbleibt dir kein Bekannter': 'Pronto no te quedará conocido alguno',
    'Bankraub': 'Atraco al banco',
    'Bauernaufstand': 'Revuelta campesina',
    'Bauernhof': 'Granja',
    'Beitragserhöhung': 'Subida de las cuotas',
    'Beschlagnahmung': 'Incautación',
    'Bestechung': 'Soborno',
    'Bewährtes Vorgehen': 'Un método probado',
    'Beziehungen spielen lassen': 'Mover los hilos',
    'Bibliothek': 'Biblioteca',
    'Brand zur Eröffnung': 'Un incendio para la inauguración',
    'Bringe einen Rächer der Götter endgültig zu Fall': 'Derriba para siempre a un Azote de los Dioses',
    'Buchmesse': 'Feria del libro',
    'Bürgerkrieg': 'Guerra civil',
    'Das Militär übernimmt': 'El ejército toma el mando',
    'Das Netzwerk steht bereit': 'La red está lista',
    'Das Rechnen hört nicht mehr auf': 'Las cuentas ya no cesan',
    'Das Vergessen frisst sich vor': 'El olvido se abre camino devorando',
    'Das Wundfieber': 'La fiebre de la herida',
    'Dein Brüllen holt ihn dir ins Haus': 'Tu bramido lo trae a tu casa',
    'Dein Wissen schwindet, seins wächst': 'Tu Saber mengua, el suyo crece',
    'Deine Gläubigen hören ihm zu': 'Tus fieles le escuchan',
    'Den Eid schwören': 'Prestar el juramento',
    'Den Knochenrahmen errichten': 'Erigir el armazón de huesos',
    'Den Spiegel weihen': 'Consagrar el espejo',
    'Den Trabanten anhalten': 'Detener el satélite',
    'Den Wächter aus Knochen der Treuen formen': 'Formar al Guardián con los huesos de los fieles',
    'Den Wächter aus altem Stein formen': 'Formar al Guardián con piedra antigua',
    'Der Aufprall der Götter': 'El Impacto de los Dioses',
    'Der Blutmond hält an': 'La Luna de Sangre persiste',
    'Der Blutmond kommt näher - und meine Macht wächst': 'La Luna de Sangre se acerca — y mi poder crece',
    'Der Bürgerkrieg dauert an': 'La guerra civil se prolonga',
    'Der Duft zieht in seine Nüstern': 'El aroma penetra en sus ollares',
    'Der Geist erlischt in dir': 'La mente se apaga en ti',
    'Der Hunger frisst dich selbst': 'El hambre te devora a ti mismo',
    'Der Hunger nagt Tag und Nacht': 'El hambre roe día y noche',
    'Der Mond berührt den Horizont': 'La Luna toca el horizonte',
    'Der Reichtum frisst seinen Herrn': 'La riqueza devora a su señor',
    'Der Schlund kennt keinen Boden': 'Las fauces no conocen fondo',
    'Der Schwarze Spiegel': 'El Espejo Negro',
    'Der Wächter steht': 'El Guardián se yergue',
    'Die Bestie plündert die Speisekammer': 'La bestia saquea la despensa',
    'Die Druckerei steht bereit': 'La imprenta está lista',
    'Die Gezeiten gehorchen meinem Willen - oder seinem?': 'Las mareas obedecen a mi voluntad — ¿o a la suya?',
    'Die Gier verschlingt auch dich': 'La Avaricia te devora también a ti',
    'Die Herde zerreißt ihren Hirten': 'El rebaño despedaza a su pastor',
    'Die Ketten schmieden und beschwören': 'Forjar e invocar las cadenas',
    'Die Razzia bricht herein': 'La redada irrumpe',
    'Die Stühle ringsum leeren sich': 'Las sillas de alrededor se vacían',
    'Die anderen drei Freundschaften landen ganz unten in Weitere Optionen.': 'Las otras tres Amistades van a parar al fondo de Más opciones.',
    'Dies ist, wonach sie her sind. Wird dies zerstört, entferne eine Beschlagnahmung.': 'Esto es lo que andan buscando. Si esto se destruye, elimina una Incautación.',
    'Dorfgemeinde': 'Congregación rural',
    'Druckerei einrichten': 'Instalar la imprenta',
    'Du bist ihrer nicht würdig': 'No eres digno de ellos',
    'Du bringst ihm einen nach dem andern': 'Le llevas uno tras otro',
    'Du gibst hin, was du einst wusstest': 'Entregas lo que antaño supiste',
    'Du importierst Tee aus fernen Ländern': 'Importas té de tierras lejanas',
    'Du schreist nach ihm ohne Unterlass': 'Clamas por él sin cesar',
    'Du wurdest wahrgenommen - gleich mehrfach': 'Repararon en ti — y más de una vez',
    'Durch Sternenwissen erzwingen': 'Forzarlo mediante el saber de las estrellas',
    'Dämmerung': 'Crepúsculo',
    'Egbert, der Betörer': 'Egbert, el Embaucador',
    'Ein Gedanke verrutscht': 'Un pensamiento resbala',
    'Ein Ritual vorbereiten': 'Preparar un Rito',
    'Ein Wagen steht zu lang vor der Tür': 'Un carruaje lleva demasiado tiempo ante la puerta',
    'Ein altbekanntes Jucken': 'Un viejo y conocido picor',
    'Ein bunter Hund in einer grauen Stadt': 'Un perro de colores en una ciudad gris',
    'Ein fremder Prediger kommt': 'Llega un predicador forastero',
    'Ein hungriger Gast tritt ein': 'Entra un huésped hambriento',
    'Ein kleiner Wunsch nach mehr': 'Un pequeño deseo de más',
    'Ein leiser Hunger meldet sich': 'Un hambre callada se hace notar',
    'Ein vertrautes Gesicht bleibt fern': 'Un rostro familiar permanece ausente',
    'Eine Akte wird angelegt': 'Se abre un expediente',
    'Eine Kette von Teehäusern wächst': 'Crece una cadena de casas de té',
    'Eine Spur quer durch die alten Zeiten. Spüre entweder deine Freunde in der Nähe auf oder aber suche nach alten und mächtigen Kontakten im Ausland. ': 'Un rastro que atraviesa los viejos tiempos. Rastrea a tus amigos cercanos, o bien busca contactos antiguos y poderosos en el extranjero. ',
    'Eine Verletzung': 'Una herida',
    'Eine offene Wunde': 'Una herida abierta',
    'Eine schwere Blutung': 'Una hemorragia grave',
    'Einer nach dem anderen verbraucht': 'Consumidos uno tras otro',
    'Eingespielter Ablauf': 'Una Rutina bien ensayada',
    'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und lenke sie, um sie in eine von 4 Richtungen enden zu lassen. Du könntest in Arbeiterrevolutionen Kultisten verdienen, deine Ressourcen trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ernennen, für ein paar Stunden wenigstens...': 'Desata disturbios arriesgados, peligrosos para ti en persona; escálalos y dirígelos para que terminen en una de 4 direcciones. Podrías ganar Adeptos en revoluciones obreras, usar con astucia tus recursos en la guerra civil o proclamarte gobernante vitalicio, al menos por unas horas...',
    'Entkräftigung': 'Extenuación',
    'Er frisst sich durch deine Diener': 'Se abre camino devorando a tus siervos',
    'Er hetzt die Deinen gegen dich': 'Azuza a los tuyos contra ti',
    'Er nimmt nur rohes Fleisch': 'Solo toma carne cruda',
    'Er ruft nach seinem Meister': 'Llama a su amo',
    'Er spricht von dir, und sie nicken': 'Habla de ti, y ellos asienten',
    'Erleuchtung': 'Iluminación',
    'Erleuchtung + Karte ablegen': 'Iluminación + descartar carta',
    'Ermüdung': 'Fatiga',
    'Erreicht dies irgendwie die Ablage, gewinnst du das Spiel mit deinen gegenwärtigen Punkten.': 'Si esto llega de algún modo al descarte, ganas la partida con tus puntos actuales.',
    'Erschaffe einen magischen Spiegel, der die Verstärkung von Gefahren umdreht. Dies wird die Götter erzürnen.': 'Crea un espejo mágico que invierta el fortalecimiento de los peligros. Esto enfurecerá a los dioses.',
    'Erstes Ritual': 'Primer Rito',
    'Erwecke einen steinernen Wächter, der über deinen Leib wacht. ': 'Despierta a un Guardián de piedra que vele por tu cuerpo. ',
    'Es muss Fleisch sein': 'Ha de ser carne',
    'Es nimmt deine Erinnerungen an': 'Se queda con tus recuerdos',
    'Es stürmt ohne Ende auf dich ein': 'Arremete contra ti sin fin',
    'Eskalation der Unruhen': 'Escalada de los disturbios',
    'Etwas schlüpft, und es hat Hunger': 'Algo eclosiona, y tiene hambre',
    'Fanatiker ausbilden': 'Adiestrar fanáticos',
    'Finanziere, errichte und eröffne eine "Freikirche", entweder auf dem verschlafenen Land oder direkt in der Stadt vor dem Auge des Gesetzes. Eine Kirche könnte dir Kultisten einbringen oder aber für ganz andere Zwecke genutzt werden...': 'Financia, levanta y abre una "iglesia libre", ya sea en el campo adormecido o en plena ciudad, ante el ojo de la ley. Una iglesia podría reportarte Adeptos, o bien servir para fines muy distintos...',
    'Fixplatz: Speicher 1': 'Lugar fijo: Bóveda 1',
    'Fixplatz: Speicher 2': 'Lugar fijo: Bóveda 2',
    'Flüstere ein Geheimnis in den Spalt': 'Susurra un secreto en la hendidura',
    'Freundschaft: Egbert': 'Amistad: Egbert',
    'Freundschaft: Gustav': 'Amistad: Gustav',
    'Freundschaft: Joshua': 'Amistad: Joshua',
    'Freundschaft: Rabia': 'Amistad: Rabia',
    'Frühjahrsputz': 'Limpieza de primavera',
    'Geheimbund': 'Sociedad secreta',
    'Geheimstudie': 'Estudio secreto',
    'Geistesblitz beim Gelage': 'Un destello de lucidez en el festín',
    'Generalamnestie': 'Amnistía general',
    'Gewähre Asyl und nimm Schutzsuchende einer Art auf – Hungerleider, neidende Gelehrte, geächtete Adlige oder Querulanten. Diese Menschen wollen versorgt werden und machen Probleme, falls du das vernachlässigst. Richtig versorgt können sie dir dafür günstig dauerhaftes Einkommen in Form von Vorrat, Wissen, Reliquien oder Kontakten geben.': 'Concede asilo y acoge a una clase de solicitantes de refugio: hambrientos, eruditos envidiosos, nobles proscritos o descontentos. Esta gente quiere ser mantenida y dará problemas si lo descuidas. Bien atendida, a cambio puede darte a bajo coste un ingreso duradero en forma de Provisiones, Saber, Reliquias o Contactos.',
    'Geächtete Adlige aufnehmen': 'Acoger a nobles proscritos',
    'Ghaol verlangt das große Festmahl': 'Ghaol exige el gran banquete',
    'Grabungsexpedition': 'Expedición de excavación',
    'Grabungsstätte': 'Yacimiento',
    'Großeinkauf': 'Compra al por mayor',
    'Großer Seher': 'Gran Vidente',
    'Großes Sühneopfer': 'Gran sacrificio expiatorio',
    'Großgemeinde': 'Gran congregación',
    'Gründe einen Kellerverlag, indem du sowohl die Druckerei errichtest als auch ein Verteilnetz aufbaust. Solange du druckst, erhältst du günstig reguläres Geld- und Kontakteinkommen und durch die Bekanntheit mehr Kultisten, aber du wirst auch von den beschlagnahmenden Behörden verfolgt.': 'Funda una editorial clandestina levantando tanto la imprenta como una red de distribución. Mientras imprimas, recibirás a bajo coste un ingreso regular de Dineros y Contactos, y más Adeptos por tu renombre, pero también te perseguirán las autoridades incautadoras.',
    'Gustav setzt mir eine neue Identität auf.': 'Gustav me coloca una nueva identidad.',
    'Gustav, der Zeugenschützer': 'Gustav, el protector de testigos',
    'Götzendienst': 'Idolatría',

    # ── Karteninhalte H–R ────────────────────────────────────────────────────
    'Hinter dem Rücken wird geflüstert': 'Se susurra a tus espaldas',
    'Hungerleider': 'Hambriento',
    'Ich fühle mich unverwundbar - doch eines könnte mich vernichten': 'Me siento invulnerable — pero una sola cosa podría aniquilarme',
    'Ich haue besser ab': 'Mejor me largo',
    'Ich verschwinde': 'Desaparezco',
    'Ich werde einmal mehr Frieden finden. Morgen Früh.': 'Hallaré la paz una vez más. Mañana por la mañana.',
    'Ich würde ja, aber ich kann nicht. Je HUNGRIGER ich bin, desto rasender werde ich.': 'Querría, pero no puedo. Cuanto más HAMBRIENTO estoy, más frenético me vuelvo.',
    'Ihm Leben einhauchen': 'Insuflarle vida',
    'Ihr Zorn wächst und wächst': 'Su ira crece y crece',
    'Im Delirium': 'En el delirio',
    'Im Namen der Blutgötter': 'En nombre de los Dioses de Sangre',
    'Informantentum': 'Red de informantes',
    'Informationsbörse': 'Lonja de información',
    'Investiere in einen Kirchenbau': 'Invierte en la construcción de una iglesia',
    'Investiere in einen kleinen Teeladen': 'Invierte en una pequeña tienda de té',
    'Investment': 'Inversión',
    'Je mehr Beute ich sehe, desto größer wird mein Hunger': 'Cuanta más presa veo, mayor se hace mi hambre',
    'Joshua, mein treuer Buchhalter': 'Joshua, mi fiel contable',
    'Kaufe ein sonderbares Ei': 'Compra un huevo extraño',
    'Keine Gnade': 'Sin piedad',
    'Kellerverlag gründen': 'Fundar una editorial clandestina',
    'Kennen wir den da überhaupt?': '¿Acaso conocemos a ese?',
    'Knochenverwertung': 'Aprovechamiento de huesos',
    'Konstruktion auf dem Land': 'Construcción en el campo',
    'Konstruktion im Stadtzentrum': 'Construcción en el centro de la ciudad',
    'Kontaktpflege': 'Cultivo de contactos',
    'Kreuzfragen': 'Interrogatorio cruzado',
    'Kräuterkunde': 'Herbología',
    'Kultopfer': 'Ofrenda de culto',
    'Lass die Ketten los': 'Suelta las cadenas',
    'Lege die todbringenden Rächer der Götter in Ketten und nutze sie als Schutzschild oder als Quelle von Reliquien. Benötigt KEINEN Blutmond.': 'Encadena a los letales Azotes de los Dioses y úsalos como escudo o como fuente de reliquias. NO necesita Luna de Sangre.',
    'Lege einen bindenden Schwur über Optionen deiner Wahl ab. Gewählte Optionen musst du zwingend jede Runde nutzen, werden aber 50% günstiger.': 'Presta un juramento vinculante sobre las opciones que elijas. Las opciones elegidas tendrás que usarlas obligatoriamente cada ronda, pero serán un 50% más baratas.',
    'Liegt fest auf Speicher 1 – ohne Geld-Voraussetzung. Sollte dort schon eine Karte liegen, wird sie weggeschoben.': 'Queda fija en la Bóveda 1 – sin requisito de Dineros. Si ya hubiera allí una carta, esta es apartada.',
    'Liegt fest auf Speicher 2 – ohne Geld-Voraussetzung. Sollte dort schon eine Karte liegen, wird sie weggeschoben.': 'Queda fija en la Bóveda 2 – sin requisito de Dineros. Si ya hubiera allí una carta, esta es apartada.',
    'Locktaktik': 'Táctica de señuelo',
    'Lähmung': 'Parálisis',
    'Mache ihn mit unserer Zivilisation bekannt.': 'Familiarízalo con nuestra civilización.',
    'Machtdemonstration': 'Demostración de fuerza',
    'Manuskripthandel': 'Comercio de manuscritos',
    'Marktstand': 'Puesto de mercado',
    'Mein Pulver': 'Mi polvo',
    'Militärantwort': 'Respuesta militar',
    'Mittellose Hungerleider aufnehmen': 'Acoger a hambrientos indigentes',
    'Morgengrauen': 'Amanecer',
    'Namen lösen sich auf': 'Los nombres se disuelven',
    'Neidende Gelehrte aufnehmen': 'Acoger a eruditos envidiosos',
    'Neidender Gelehrter': 'Erudito Envidioso',
    'Nekromantie auf dem Stadtfriedhof': 'Nigromancia en el cementerio de la ciudad',
    'Netzwerk': 'Red',
    'Netzwerk liquidieren': 'Liquidar la red',
    'Nie genug, niemals genug': 'Nunca basta, nunca es suficiente',
    'Niemand mehr, der dich hält': 'Ya no queda nadie que te sostenga',
    'Nur noch ein Freund bleibt - Nyarlathotep': 'Solo queda un amigo — Nyarlathotep',
    'Objekt der Durchsuchungen': 'Objeto de los registros',
    'Okkulte Forschung': 'Investigación oculta',
    'Operation: Alte Freunde aufspüren': 'Ardid: Rastrear a viejos amigos',
    'Operation: Asyl-Netzwerk': 'Ardid: Red de asilo',
    'Operation: Erstes Ritual': 'Ardid: Primer Rito',
    'Operation: Großer Aufstand': 'Ardid: Gran Levantamiento',
    'Operation: Kirchenbau': 'Ardid: Construcción de iglesia',
    'Operation: Ritual der Ketten': 'Ardid: Rito de las Cadenas',
    'Operation: Ritual der Langen Hand': 'Ardid: Rito de la Mano Larga',
    'Operation: Ritual des Schwarzen Spiegels': 'Ardid: Rito del Espejo Negro',
    'Operation: Ritual des Trabanten': 'Ardid: Rito del Satélite',
    'Operation: Ritual des Wächters': 'Ardid: Rito del Guardián',
    'Operation: Untergrundpresse': 'Ardid: Prensa clandestina',
    'Orta, die Familienanwältin': 'Orta, la abogada de familia',
    'Plündere das Heiligtum': 'Saquea el santuario',
    'Plündere den Präsidentenpalast': 'Saquea el palacio presidencial',
    'Plünderung': 'Pillaje',
    'Polizeihauptmann bestechen': 'Sobornar al capitán de policía',
    'Prophet': 'Profeta',
    'Präzisionszugriff': 'Golpe de precisión',
    'Querulanten aufnehmen': 'Acoger a descontentos',
    'Rabia, ein Parasit': 'Rabia, un parásito',
    'Raserei': 'Frenesí',
    'Reliquie einschmelzen': 'Fundir una reliquia',
    'Reliquie verstecken': 'Esconder una reliquia',
    'Reliquie verteilen': 'Repartir una reliquia',
    'Reste des Golems ergattern': 'Hacerse con los restos del gólem',
    'Risse ziehen durch den Verstand': 'Las grietas recorren la mente',
    'Ritual der Ketten': 'Rito de las Cadenas',
    'Ritual der Langen Hand': 'Rito de la Mano Larga',
    'Ritual des Schwarzen Spiegels': 'Rito del Espejo Negro',
    'Ritual des Trabanten': 'Rito del Satélite',
    'Ritual des Wächters': 'Rito del Guardián',
    'Ritual: Stille Zeremonie': 'Rito: Ceremonia silenciosa',
    'Ritual: Öffentliche Agitation': 'Rito: Agitación pública',
    'Rote Diktatur': 'Dictadura roja',
    'Rückzug': 'Retirada',

    # ── Karteninhalte S–Z ────────────────────────────────────────────────────
    'Sammlerverbund': 'Liga de coleccionistas',
    'Schattentransaktion': 'Transacción en la sombra',
    'Schließer': 'Carcelero',
    'Schmugglerring in der Sakristei gewähren': 'Permitir una red de contrabando en la sacristía',
    'Schritt 1 von 2. Nach der Nutzung wählst du zwischen zwei Fortsetzungen.': 'Paso 1 de 2. Tras usarla, eliges entre dos continuaciones.',
    'Schritt 2 von 2 – Weg A': 'Paso 2 de 2 – Vía A',
    'Schritt 2 von 2 – Weg B': 'Paso 2 de 2 – Vía B',
    'Schwarze Prozession in der Innenstadt': 'Procesión negra en el centro de la ciudad',
    'Sie lauschen mir…': 'Me prestan oído…',
    'Sie nennen dich "Gebetsmühle"': 'Te llaman "molinillo de rezos"',
    'Sie wissen schon zu viel': 'Ya saben demasiado',
    'Sie wächst über alle Maßen': 'Crece más allá de toda medida',
    'So lange her nun schon - wo bleibt er?': 'Cuánto tiempo ha pasado ya — ¿dónde se ha metido?',
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten – live.': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte – en vivo.',
    'Solange diese Karte sichtbar ist, verringern sich die Kultistenkosten dieser Karte für jeden anderweitig verbrauchten Kultisten.': 'Mientras esta carta esté visible, su coste en Adeptos disminuye por cada Adepto gastado en otra parte.',
    'Solange diese Karte sichtbar liegt, bringt jeder Zug +1 Kultist.': 'Mientras esta carta yazca visible, cada turno aporta +1 Adepto.',
    'Solange sichtbar: +3 Kontakt im Produkt jeder Nicht-Ritual-Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl).': 'Mientras esté visible: +3 Contacto en el Producto de todo Ardid que no sea Rito (Construcción de iglesia, Prensa clandestina, Gran Levantamiento, Asilo).',
    'Solange sichtbar: Ressourcen im Edukt haben Recyclingund du bist vor der Polizei weitestgehend geschützt.': 'Mientras esté visible: los recursos del Reactivo se reciclan y estás en gran medida protegido de la Policía.',
    'Solange sichtbar: alle Gottesoptionen erhalten 20% Rabatt. Beim Mischen erhältst du eine Verletzung.': 'Mientras esté visible: todas las opciones divinas reciben un 20% de descuento. Al barajar, recibes una Herida.',
    'Solange sichtbar: alle Vorräte auf Edukten werden recycelt (nicht verbraucht). Einmal benutzbar: wähle eine sichtbare Option, die 20% RABATT erhält (nicht passive, nicht wenn schon 50% Rabatt). Danach geht diese Karte auf die Ablage.': 'Mientras esté visible: todas las Provisiones en Reactivos se reciclan (no se consumen). Usable una vez: elige una opción visible que reciba un 20% DESC. (no pasiva, no si ya tiene 50% de descuento). Después, esta carta va al descarte.',
    'Solange sichtbar: alle „Benötigt Blutmond"-Optionen und Rituale sind nutzbar, auch ohne normale Blutmond-Karte im Slot.': 'Mientras esté visible: todas las opciones y Ritos que «Necesitan Luna de Sangre» pueden usarse, incluso sin una carta normal de Luna de Sangre en una casilla.',
    'Spiegelschliff: Privat oder öffentlich?': 'Tallado del espejo: ¿privado o público?',
    'Spuren verwischen': 'Borrar las huellas',
    'Staatsstreich': 'Golpe de Estado',
    'Stelle einen Freund dem Fremden vor': 'Presenta a un amigo al Forastero',
    'Stille Mobilisierung': 'Movilización silenciosa',
    'Straßenpredigt': 'Sermón callejero',
    'Söldner anheuern': 'Contratar mercenarios',
    'Titus sucht nach einigen Namen': 'Titus busca algunos nombres',
    'Titus, mein Kontakt ins Ausland': 'Titus, mi contacto en el extranjero',
    'Tsaa-Lung ringelt sich aus dem Dampf': 'Tsaa-Lung se enrosca saliendo del vapor',
    'Umkehrung der Verhältnisse': 'La inversión del orden',
    'Unerbittlicher Rächer der Götter': 'Azote implacable de los Dioses',
    'Unruhen anstiften': 'Instigar disturbios',
    'Unsägliches Verlangen': 'Ansia indecible',
    'Verbotene Zeremonie': 'Ceremonia prohibida',
    'Verkauf ans Museum': 'Venta al museo',
    'Vernetzung': 'Interconexión',
    'Verteilungsnetzwerk aufbauen': 'Construir una red de distribución',
    'Vorräte teilen': 'Compartir provisiones',
    'Vraghul, der Schlund, sprengt den Keller': 'Vraghul, las Fauces, revienta el sótano',
    'Wandelt Gefahren': 'Transmuta peligros',
    'Warenumleitung': 'Desvío de mercancías',
    'Wer ihn trifft, kehrt nicht wieder': 'Quien se cruza con él no vuelve jamás',
    'Werbung im Rathaus': 'Reclutamiento en el ayuntamiento',
    'Wiederverwertung': 'Reciclaje',
    'Wilderei': 'Caza furtiva',
    'Wir kopieren und verbreiten': 'Copiamos y difundimos',
    'Wir werden bekannt. Ist dies sichtbar, sind alle Kultisten in Produkten verdoppelt.': 'Ganamos renombre. Si esto está visible, todos los Adeptos en los Productos se duplican.',
    'Wissensopfer': 'Ofrenda de Saber',
    "Xa'thuum quillt aus dem Spalt hervor": "Xa'thuum brota de la hendidura",
    'Zwinge den Erdtrabanten zum Halt, um den Einfluss des Blutmondes zu verlängern. Dies macht dich außerdem stärker, könnte aber in einer Katastrophe enden': 'Obliga al satélite de la Tierra a detenerse para prolongar la influencia de la Luna de Sangre. Esto además te hace más fuerte, pero podría acabar en catástrofe',
    '…Also spreche ich': '…Así hablo yo',

    # ── Nachzügler (auch dynamisch im Renderer) ──────────────────────────────
    'Blutmond': 'Luna de Sangre',
    'Max-Gefahr': 'Peligro máximo',
    'Max-Ressourcengefahr': 'Peligro de recurso máximo',
    'Druckerei + Netzwerk = Verbreiten + Beschlagnahmung': 'Imprenta + Red = Difundir + Incautación',
    'Du könntest aus dieser Karte Kapital schlagen, aber du besitzt keine begehrenswerten Produktionsmittel.': 'Podrías sacar provecho de esta carta, pero no posees medios de producción codiciables.',
    'Bei Benutzung: wähle eine beliebige sichtbare Option – sie erhält ab jetzt 20% Rabatt.': 'Al usarla: elige cualquier opción visible – recibirá desde ahora un 20% de descuento.',
    'Bei Erzeugung: alle Verdacht-Gefahren werden direkt auf die Ablage verlegt (kein Upgrade ausgelöst). Solange diese Karte irgendwo im Spiel ist: Verdacht-Gefahren bleiben beim Mischen auf der Ablage.': 'Al generarse: todos los peligros de Sospecha se trasladan directamente al descarte (sin desencadenar mejora). Mientras esta carta esté en cualquier lugar del juego: los peligros de Sospecha permanecen en el descarte al barajar.',

    # ── Niederlage-Flavour (Game Over) ───────────────────────────────────────
    'Die Gier hat dich von innen ausgehöhlt. Das Gold, das du gehäuft hast, hat deinen Geist zersetzt – und am Ende fraß sich die Gier selbst auf.': 'La Avaricia te ha vaciado por dentro. El oro que amontonaste corroyó tu mente — y al final, la Avaricia se devoró a sí misma.',
    'Der unstillbare Hunger hat sein Recht gefordert. Was du nicht sättigen konntest, hat dich aufgefressen – bis von dir nichts blieb als ein hallender Schlund.': 'El hambre insaciable ha reclamado lo suyo. Lo que no pudiste saciar te devoró — hasta que de ti no quedó más que unas fauces que resuenan.',
    'Das verbotene Wissen hat deinen Verstand zerrissen. Die Wahrheiten, nach denen du gegriffen hast, waren zu groß für einen menschlichen Geist – sie haben dich ausgelöscht.': 'El Saber prohibido ha desgarrado tu mente. Las verdades que ansiaste asir eran demasiado vastas para un espíritu humano — te han borrado por completo.',
    'Die Einsamkeit ist vollständig. Alle, die dich hätten retten können, haben sich abgewandt – in dieser totalen Stille endete alles, was du warst.': 'La soledad es absoluta. Todos los que habrían podido salvarte te dieron la espalda — en aquel silencio total terminó todo lo que fuiste.',
    'Der Rivale hat gesiegt. Dein Kult löste sich auf, deine Gläubigen fanden einen neuen Herrn. Nichts bleibt als die Erinnerung an Macht, die vergangen ist.': 'El rival ha vencido. Tu culto se disolvió, tus fieles hallaron un nuevo amo. Nada queda salvo el recuerdo de un poder ya pasado.',
    'Der Zorn der Götter hat dich eingeholt. Die Mächte, die du zu bändigen glaubtest, waren nie gebändigt – ihre Vergeltung war vollständig und ohne Gnade.': 'La ira de los dioses te ha alcanzado. Los poderes que creías haber domado nunca lo estuvieron — su represalia fue total y sin piedad.',
    'Das Netz hat sich geschlossen. Die Häscher des Gesetzes haben alles aufgedeckt, was du zu verbergen suchtest. Es gab keinen Ausweg – und du hast ihn nicht gefunden.': 'La red se ha cerrado. Los esbirros de la ley han descubierto todo lo que tratabas de ocultar. No había salida — y tú no la encontraste.',
    'Die Schwäche hat dich verschluckt. Was du für eine vorübergehende Last hieltest, fraß sich tiefer und tiefer – bis nichts mehr übrig war, das hätte widerstehen können.': 'La Flaqueza te ha engullido. Lo que tomabas por una carga pasajera se hundió cada vez más hondo — hasta que no quedó nada capaz de resistir.',
    'Der Brand hat dich verzehrt. Was als Kratzen begann, ist tief in deinen Leib gewachsen – am Ende blieb nur das schwarze Fleisch und ein letztes, langes Schweigen.': 'La gangrena te ha consumido. Lo que empezó como un rasguño creció hondo en tu cuerpo — al final solo quedó la carne negra y un último y largo silencio.',
    'Der Aufprall der Götter hat alles hinweggefegt. Was du für Macht hieltest, war nur geliehene Zeit – der Blutmond forderte am Ende seinen Tribut, und du hattest ihm nichts mehr entgegenzusetzen.': 'El Impacto de los Dioses lo ha arrasado todo. Lo que tomabas por poder no era más que tiempo prestado — al final la Luna de Sangre reclamó su tributo, y ya no tenías nada que oponerle.',
    'Die Flammen, die du entfacht hast, ließen sich nicht mehr löschen. Der Aufstand hat sich verselbstständigt – und du warst das erste Hindernis, das die neue Ordnung aus dem Weg geräumt hat.': 'Las llamas que prendiste ya no pudieron apagarse. El levantamiento cobró vida propia — y tú fuiste el primer obstáculo que el nuevo orden apartó de su camino.',
    'Das Militär hat gesprochen – und sein Urteil lautete: Auslöschen. Alles, was du aufgebaut hast, wurde mit einer einzigen Direktive zu Staub. Gegen Panzer und Verordnungen ist kein Kult gewachsen.': 'El ejército ha hablado — y su veredicto fue: exterminio. Todo lo que edificaste se redujo a polvo con una sola directiva. Contra tanques y decretos no hay culto que valga.',
    'Dein Schicksal war besiegelt. Die Mächte, die du wachgerufen hast, haben sich gegen dich gewandt – und das Ende kam unaufhaltsam.': 'Tu destino estaba sellado. Los poderes que despertaste se han vuelto contra ti — y el final llegó imparable.',
    'Deine Flucht steht kurz bevor.': 'Tu Huida es inminente.',

    # === END_TRANSLATIONS ===
}


def esc(s: str) -> str:
    s2 = s.replace("\\", "\\\\").replace("\n", "\\n")
    if "'" in s2 and '"' not in s2:
        return '"' + s2 + '"'
    return "'" + s2.replace("'", "\\'") + "'"


def main() -> None:
    text = LANG.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    # Schlüssel können einfach- ODER doppelt-gequotet sein (z.B. "Xa'thuum…").
    key_re = re.compile(r"""^\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")\s*:""")
    pending = None
    made = 0
    out = []
    for line in lines:
        stripped = line.lstrip()
        # 1) Schlüssel-zuerst: aktuellen Schlüssel feststellen / zurücksetzen
        m = key_re.match(line)
        key = (m.group(1) if m and m.group(1) is not None else
               m.group(2) if m else None)
        if key is not None and key not in ('DE', 'EN', 'ES'):
            pending = key
        elif stripped[:1] in ('}', '_') or stripped.startswith(('for ', 'def ')):
            pending = None
        # 2) ES-Platzhalter ersetzen
        if "'ES': 'xxx'" in line and pending in TRANSLATIONS:
            line = line.replace("'ES': 'xxx'", "'ES': " + esc(TRANSLATIONS[pending]), 1)
            made += 1
        out.append(line)

    result = "".join(out)
    LANG.write_text(result, encoding="utf-8")
    print(f"replaced {made}, remaining 'ES': 'xxx' in lang.py: {result.count(chr(39) + 'ES' + chr(39) + ': ' + chr(39) + 'xxx' + chr(39))}")


if __name__ == "__main__":
    main()
