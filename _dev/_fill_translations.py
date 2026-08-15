"""Schlüsselbasierter, idempotenter Füller für EN UND ES in lang.py.

Schwester von _es_fill.py (das nur ES konnte). TRANSLATIONS bildet den
Dict-Schlüssel (bei _STRINGS) bzw. das deutsche Original (bei _CARD_STRINGS)
auf das Paar (EN, ES) ab. Gefüllt wird nur, wo BEIDE noch auf 'xxx' stehen –
fertige Übersetzungen und '-outdated'-Marker bleiben unangetastet.

    python _dev/_fill_translations.py
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

LANG = Path(__file__).resolve().parent.parent / 'lang.py'

# ── Übersetzungen ────────────────────────────────────────────────────────────
# Stil EN: nüchtern-literarisch, britische Schreibung (colour, memorise) – wie
#          der bestehende Bestand.
# Stil ES: peninsular, leicht archaisch aber verständlich; «…» und —.
TRANSLATIONS: dict[str, tuple[str, str]] = {

    # ══ _STRINGS ═════════════════════════════════════════════════════════════

    # Tutorial-Kapitelauswahl
    'tut_kap_karten': (
        'Reading the Cards',
        'Lectura de cartas'),

    # Tauschgriffe (Kontakt)
    'swap_tip': (
        'For {k} Contacts these two cards trade places. The lower one gains '
        '{n} steps on the conveyor belt, the upper one loses just as many.',
        'Por {k} Contactos, estas dos cartas intercambian su sitio. La de '
        'abajo gana {n} pasos en la cinta transportadora; la de arriba pierde '
        'otros tantos.'),
    'swap_tip_blind': (
        'The upper card lies face-down — what comes down you will only see '
        'afterwards.',
        'La carta de arriba yace boca abajo: lo que baje no lo verás hasta '
        'después.'),
    'swap_no_kontakt': (
        'Too few Contacts — the swap costs {k}.',
        'Contactos insuficientes: el intercambio cuesta {k}.'),
    'swap_no_auswahl': (
        'Not while cards are selected for the turn.',
        'No mientras haya cartas elegidas para la jugada.'),
    'swap_no_fixplatz': (
        'One of the two cards is nailed to its place.',
        'Una de las dos cartas está clavada en su sitio.'),
    'swap_no_schließer': (
        'The Warden stays where he is.',
        'El Carcelero se queda donde está.'),

    # Ferne Zukunft / Archiv-Overlays
    'ferne_titel_wahl': (
        '"To decide is to walk through one door and let the other fall shut"',
        '«Decidir es cruzar una puerta y dejar que la otra se cierre de golpe»'),
    'ferne_instr_wahl': (
        'Click a card = shuffle it into the deck (price: {n} cards dissolve)'
        '  ·  Space = done',
        'Pulsar una carta = barajarla en el mazo (precio: {n} cartas se '
        'disuelven)  ·  Espacio = listo'),
    'ferne_titel_opfer': (
        'The price: choose {n} cards that dissolve',
        'El precio: elige {n} cartas que se disolverán'),
    'ferne_instr_opfer': (
        'Obligatory — these cards leave the game for ever',
        'Obligatorio: estas cartas abandonan el juego para siempre'),
    'ferne_titel_blick': (
        'Distant Future — these are the cards of the next choice',
        'Futuro Lejano: estas son las cartas de la próxima elección'),
    'ferne_instr_blick': (
        'Click a card = draw it at once for {n} Cultists  ·  Reshuffling is '
        'blind: you will not see the new hand until the end of the round',
        'Pulsar una carta = robarla al instante por {n} Adeptos  ·  Volver a '
        'barajar es a ciegas: la nueva mano no la verás hasta el final de la '
        'ronda'),
    'ferne_btn_shuffle': (
        'Reshuffle',
        'Volver a barajar'),
    'ferne_btn_keep': (
        'Leave as is',
        'Dejarlo así'),
    'viewing_archiv_opfer': (
        'Choose a card that dissolves',
        'Elige una carta que se disolverá'),
    'viewing_instr_archiv_waehlen': (
        'Click a card = reclaim it  ·  Space = done',
        'Pulsar una carta = recuperarla  ·  Espacio = listo'),
    'viewing_instr_archiv_opfer': (
        'The price: one of these cards leaves the game for ever',
        'El precio: una de estas cartas abandona el juego para siempre'),
    'viewing_archiv_opfer_auto': (
        'The last two cards dissolve',
        'Las dos últimas cartas se disuelven'),

    # Prompt
    'prompt_flip_buy': (
        'Turn a card around and buy it   (ESC = forfeit)',
        'Invierte una carta y cómprala   (ESC = renunciar)'),

    # Karten-Effekttexte
    'card_fx_entfernt_seher': (
        'Removes Seers',
        'Elimina a los videntes'),
    'card_fx_gefahr_senken': (
        'Lowers {name}',
        'Reduce {name}'),
    'card_fx_gefahr_senken_n': (
        'Lowers {name} ×{delta}',
        'Reduce {name} ×{delta}'),
    'card_fx_gefahr_steigern': (
        'Raises {name}',
        'Aumenta {name}'),
    'card_fx_gefahr_steigern_n': (
        'Raises {name} ×{delta}',
        'Aumenta {name} ×{delta}'),

    # Ausgänge (Ecksymbole)
    'ausgang_use_ablage': (
        'When used, it goes to the Discard pile.',
        'Al usarla, va al montón de descarte.'),
    'ausgang_use_archiv': (
        'When used, it goes to the Archive.',
        'Al usarla, va al Archivo.'),
    'ausgang_use_zerstoert': (
        'When used, it is destroyed.',
        'Al usarla, queda destruida.'),
    'ausgang_use_ersetzt': (
        'When used, it is replaced by: {was}',
        'Al usarla, es reemplazada por: {was}'),
    'ausgang_use_nie': (
        'This card cannot be used.',
        'Esta carta no puede usarse.'),
    'ausgang_push_ablage': (
        'If it is pushed out unused, it goes to the Discard pile.',
        'Si sale empujada sin usar, va al montón de descarte.'),
    'ausgang_push_archiv': (
        'If it is pushed out unused, it goes to the Archive.',
        'Si sale empujada sin usar, va al Archivo.'),
    'ausgang_push_zerstoert': (
        'If it is pushed out unused, it is destroyed.',
        'Si sale empujada sin usar, queda destruida.'),
    'ausgang_push_ersetzt': (
        'If it is pushed out unused, it is replaced by: {was}',
        'Si sale empujada sin usar, es reemplazada por: {was}'),
    'ausgang_push_nie': (
        'This card cannot be pushed out.',
        'Esta carta no puede ser empujada fuera.'),
    'ausgang_ersetzt_durch': (
        '→ {was}',
        '→ {was}'),

    # Effekt-Tags
    'card_fx_zuege': ('{m} turns', '{m} turnos'),
    'card_fx_zug':   ('{m} turn',  '{m} turno'),
    'card_fx_niederlage': ('Defeat', 'Derrota'),
    'card_fx_lange_hand': (
        'Choose options: 50% off, but lethal',
        'Elige opciones: 50% de descuento, pero mortales'),
    'card_fx_schwarze_wunde': (
        'Inflicts a Black Wound on you',
        'Te inflige una Herida Negra'),
    'card_fx_sieg': ('Victory', 'Victoria'),
    'card_fx_ritualabbruch': ('Rite broken', 'Rito roto'),
    'card_fx_mischen': ('Shuffles + new cards', 'Baraja + cartas nuevas'),
    'card_fx_wissen_halbiert': ('Halves Knowledge', 'Parte el Saber en dos'),
    'card_fx_buergerkrieg_ende': (
        '{n}× chosen at random from: {namen}',
        '{n}× al azar de entre: {namen}'),
    'card_fx_dieb_verlust': (
        '−3 Funds, −3 Supplies, −3 Relic',
        '−3 Dinero, −3 Provisión, −3 Reliquia'),
    'card_fx_schwarzassasin_wunde': ('1 Black Wound', '1 Herida Negra'),
    'card_fx_blender_reset': ('Knowledge to 0', 'Saber a 0'),
    'card_fx_folgekarten': ('Follow-ups: {n}', 'Cartas sucesoras: {n}'),
    'card_fx_ressourcenertrag': ('+{n} {res}', '+{n} {res}'),
    'card_fx_gierig_wachstum': (
        'Greedy: costs rise by the base value',
        'Avara: los costes suben en su valor base'),
    'card_fx_flip_buy': (
        'Turn a card around and buy it',
        'Invertir una carta y comprarla'),
    'card_fx_startet_abreise': (
        'Begins the Departure',
        'Inicia la marcha'),

    # Flag-Tooltips
    'flagtip_zuege_1': (
        'This card consumes your whole turn — it cannot be combined with '
        'other cards.',
        'Esta carta consume tu turno entero: no puede combinarse con otras '
        'cartas.'),
    'flagtip_zuege_n': (
        'This card costs you {m} turns: the current one (not combinable with '
        'other cards) and thereafter {extra} automatically confirmed ones at '
        'intervals of 0.8 seconds. Input is locked throughout.',
        'Esta carta te cuesta {m} turnos: el actual (no combinable con otras '
        'cartas) y luego {extra} confirmados automáticamente cada 0,8 '
        'segundos. Mientras tanto, la entrada queda bloqueada.'),

    # Tutorial-Hints
    'tut_hint_kartenkunde': (
        'Space / Enter  →  on to Reading the Cards',
        'Espacio / Intro  →  seguir a Lectura de cartas'),
    'tut_hint_tausch_klick': (
        'Click a handle between the rows',
        'Pulsa un asa entre las filas'),
    'tut_hint_job_klick': (
        'Click + Space  →  then choose a trade',
        'Clic + Espacio  →  luego elige oficio'),
    'tut_hint_archiv_klick': (
        'Click on the Archive',
        'Pulsa en el Archivo'),
    'tut_hint_archiv_waehlen': (
        'Reclaim a card  ·  Space  →  stop',
        'Recupera una carta  ·  Espacio  →  parar'),
    'tut_hint_enter_rundenende': (
        'ENTER  →  end the round',
        'INTRO  →  terminar la ronda'),
    'tut_hint_ferne_waehlen': (
        'Choose a card  ·  Space  →  take none',
        'Elige una carta  ·  Espacio  →  no tomar ninguna'),
    'tut_hint_wunde_heilen': (
        'Click the Wound  →  heal it',
        'Pulsa la Herida  →  curarla'),

    # ── Tutorial-Kapitel „Kartenkunde" ───────────────────────────────────────
    'tut_kk_intro_text': (
        "Reading the Cards.\n\n"
        "Every card in the game answers the same four questions:\n\n"
        "• What does it cost?  →  top\n"
        "• What does it yield?  →  bottom\n"
        "• What does it require?  →  on the centre line\n"
        "• Where does it go afterwards?  →  in the two lower corners\n\n"
        "Here lies a perfectly ordinary option. Let us go through it.",

        "Lectura de cartas.\n\n"
        "Toda carta del juego responde a las mismas cuatro preguntas:\n\n"
        "• ¿Qué cuesta?  →  arriba\n"
        "• ¿Qué aporta?  →  abajo\n"
        "• ¿Qué exige?  →  en la línea central\n"
        "• ¿Adónde va después?  →  en las dos esquinas inferiores\n\n"
        "Aquí yace una opción del todo corriente. Repasémosla."),

    'tut_kk_edukt_text': (
        "Up top the REAGENT: what the card costs. Below the PRODUCT: what it "
        "brings in.\n\n"
        "Every circle is a resource — the colour says which, the number how "
        "much. This card takes 2 Funds and gives 2 Cultists and 2 Knowledge "
        "in return.\n\n"
        "If you cannot pay the Reagent just now, the card lies there dimmed "
        "and cannot be clicked.",

        "Arriba, el REACTIVO: lo que cuesta la carta. Abajo, el PRODUCTO: lo "
        "que reporta.\n\n"
        "Cada círculo es un recurso: el color dice cuál, y la cifra, cuánto. "
        "Esta carta toma 2 de Dinero y entrega a cambio 2 Adeptos y 2 de "
        "Saber.\n\n"
        "Si de momento no puedes pagar el Reactivo, la carta yace atenuada y "
        "no se deja pulsar."),

    'tut_kk_recyc_text': (
        "Some circles bear a small card symbol. Then the resource does not "
        "flow at once, but as a CARD by way of the Discard pile.\n\n"
        "On the left, in the Reagent: you lay it down instead of losing it — "
        "it comes back to you with the next round. That is why such a price "
        "is far milder than it looks.\n\n"
        "On the right, in the Product: you do not receive the resource at "
        "once, but must wait until the card has run through one full circuit.",

        "Algunos círculos llevan un pequeño símbolo de carta. Entonces el "
        "recurso no fluye al instante, sino como CARTA a través del montón de "
        "descarte.\n\n"
        "A la izquierda, en el Reactivo: la depositas en vez de perderla; "
        "vuelve a ti con la siguiente ronda. Por eso semejante precio es "
        "mucho más benigno de lo que aparenta.\n\n"
        "A la derecha, en el Producto: no recibes el recurso al instante, "
        "sino que has de esperar a que la carta haya dado una vuelta entera."),

    'tut_kk_mittellinie_text': (
        "On the centre line sit smaller circles — those are REQUIREMENTS, not "
        "a price.\n\n"
        "This card demands 3 Knowledge. You must possess it; nothing is "
        "deducted from you. Right now you have only 1, and so the ring is red "
        "and the card locked.\n\n"
        "Remember: being able to afford a thing and being allowed to use it "
        "are two different matters.",

        "En la línea central se asientan círculos más pequeños: son "
        "REQUISITOS, no un precio.\n\n"
        "Esta carta exige 3 de Saber. Debes poseerlo; no se te descuenta "
        "nada. Ahora mismo solo tienes 1, y por eso el anillo está rojo y la "
        "carta, bloqueada.\n\n"
        "Recuerda: poder costear algo y tener derecho a usarlo son dos cosas "
        "distintas."),

    'tut_kk_wissen_text': (
        "Now you have 5 Knowledge — the ring is closed, the card free.\n\n"
        "That is why Knowledge is no currency but a LEVEL: you hold it, you "
        "hardly ever spend it. It also opens the upper row of cards to you.\n\n"
        "In return it is the only thing that decays of itself: at the end of "
        "the round the Warden eats half of your Knowledge. To hold a level "
        "therefore means to keep topping it up.",

        "Ahora tienes 5 de Saber: el anillo se cierra y la carta queda "
        "libre.\n\n"
        "Por eso el Saber no es moneda, sino NIVEL: lo mantienes, casi nunca "
        "lo gastas. Además te abre la fila superior de cartas.\n\n"
        "A cambio, es lo único que se echa a perder por sí solo: al final de "
        "la ronda, el Carcelero devora la mitad de tu Saber. Mantener un "
        "nivel significa, pues, reponerlo sin descanso."),

    'tut_kk_ausgaenge_text': (
        "The two corners at the bottom tell you where the card goes.\n\n"
        "Left: when you USE it. Right: when it is pushed out unused at the "
        "back.\n\n"
        "/  →  Discard pile – it returns with the next shuffle\n"
        "\\  →  Archive – out of your deck\n"
        "X  →  destroyed – gone for ever\n"
        "—  →  replaced – it turns into another card\n\n"
        "The three cards here: an ordinary option (used to the Discard, "
        "unused to the Archive), a recurring card (always to the Discard, it "
        "waits patiently) and a one-use card (destroyed either way). The "
        "fourth symbol you will see in a moment.",

        "Las dos esquinas de abajo te dicen adónde va la carta.\n\n"
        "Izquierda: cuando la USAS. Derecha: cuando sale empujada sin usar "
        "por detrás.\n\n"
        "/  →  montón de descarte – vuelve con la siguiente barajada\n"
        "\\  →  Archivo – fuera de tu mazo\n"
        "X  →  destruida – perdida para siempre\n"
        "—  →  reemplazada – se transforma en otra carta\n\n"
        "Las tres cartas de aquí: una opción corriente (usada, al descarte; "
        "sin usar, al Archivo), una carta recurrente (siempre al descarte, "
        "espera con paciencia) y una de un solo uso (destruida en ambos "
        "casos). El cuarto símbolo lo verás enseguida."),

    'tut_kk_chips_text': (
        "The coloured bands atop the card are CHIPS. They name everything "
        "that cannot be put in numbers:\n\n"
        "• PASSIVE  →  not clickable\n"
        "• RESOURCE  →  gives its resource on reaching the Discard\n"
        "• LETHAL  →  if it reaches the Discard unused, you lose\n"
        "• … and many more.\n\n"
        "You need memorise none of them: hover over a chip and the "
        "explanation is there.",

        "Las bandas de color en lo alto de la carta son los DISTINTIVOS. "
        "Nombran todo aquello que no se deja poner en cifras:\n\n"
        "• PASIVA  →  no se puede pulsar\n"
        "• RECURSO  →  entrega su recurso al llegar al descarte\n"
        "• MORTAL  →  si llega sin usar al descarte, pierdes\n"
        "• … y muchos más.\n\n"
        "No hace falta que memorices ninguno: pasa el cursor sobre un "
        "distintivo y ahí estará la explicación."),

    'tut_kk_zuege_text': (
        "Normally a card costs you no time: you may select several and "
        "confirm them all together with one press of Space.\n\n"
        "This one says \"3 turns\" at the bottom. Such cards you use alone — "
        "and on confirming, the conveyor belt advances three times at once.\n\n"
        "Time is thus a currency of its own. Some cards cost you nothing but "
        "that.",

        "Normalmente una carta no te cuesta tiempo: puedes seleccionar varias "
        "y confirmarlas todas juntas con un toque de Espacio.\n\n"
        "Esta de aquí pone abajo «3 turnos». Tales cartas se usan a solas, y "
        "al confirmar la cinta transportadora avanza tres veces de golpe.\n\n"
        "El tiempo es, pues, una moneda propia. Algunas cartas no te cuestan "
        "otra cosa."),

    'tut_kk_effekte_text': (
        "At the foot of the card its EFFECTS are set down in words — "
        "everything that goes beyond Reagent and Product: follow-up cards, "
        "perils, turns.\n\n"
        "This Scheme lays down one of two follow-up cards after being used; "
        "you choose which.\n\n"
        "And every card name in there can be touched: hover over it and the "
        "named card attaches itself to this one for inspection. If that one "
        "names another in its turn, it goes on — so you see a whole chain "
        "ahead before you decide.",

        "Al pie de la carta figuran sus EFECTOS en palabras: todo cuanto va "
        "más allá del Reactivo y el Producto — cartas sucesoras, peligros, "
        "turnos.\n\n"
        "Este Ardid, tras su uso, deja una de dos cartas sucesoras; tú eliges "
        "cuál.\n\n"
        "Y todo nombre de carta que allí aparezca se puede palpar: pasa el "
        "cursor por encima y la carta nombrada se engancha a esta para que la "
        "veas. Si en aquella figura otro nombre, la cosa continúa: así ves "
        "toda una cadena por adelantado, antes de decidirte."),

    'tut_kk_dual_text': (
        "Two resources in one circle — a DUAL RESOURCE. On confirming, a "
        "window asks you how you split the amount between the two. On the "
        "left: 5 units, freely from Funds and Contact.\n\n"
        "On the right, in place of a resource, stands a THRESHOLD (the pale "
        "blue). What you lay upon it you need only possess — it is not "
        "deducted. An offer for all who keep their Knowledge high anyway.",

        "Dos recursos en un mismo círculo: un RECURSO DOBLE. Al confirmar, "
        "una ventana te pregunta cómo repartes la cantidad entre ambos. A la "
        "izquierda: 5 unidades, libremente de Dinero y Contacto.\n\n"
        "A la derecha, en lugar de un recurso, hay un UMBRAL (el azul "
        "pálido). Lo que pongas sobre él solo debes poseerlo: no se te "
        "descuenta. Una oferta para cuantos mantienen alto su Saber de todos "
        "modos."),

    'tut_kk_tausch_text': (
        "In the gap between the rows sit six handles. For {k} Contacts a "
        "handle swaps the vertical pair of cards in its column — as many "
        "points as cling to the handle.\n\n"
        "The column decides how great the leap in time is: at the far right "
        "it is 11 steps — the lower card, all but out already, is granted "
        "almost a whole circuit. At the far left it is 1 step.\n\n"
        "The strongest handle is at the same time the blindest: at the top "
        "right the cards mostly still lie face-down. You have exactly {k} "
        "Contacts — try a handle out.",

        "En el hueco entre las filas se asientan seis asas. Por {k} "
        "Contactos, un asa intercambia el par vertical de cartas de su "
        "columna: tantos puntos como lleve pegados el asa.\n\n"
        "La columna decide cuán grande es el salto en el tiempo: en el "
        "extremo derecho son 11 pasos — a la carta de abajo, que ya casi "
        "estaba fuera, se le regala casi una vuelta entera. En el extremo "
        "izquierdo es 1 paso.\n\n"
        "El asa más poderosa es a la vez la más ciega: arriba a la derecha "
        "las cartas suelen yacer aún boca abajo. Tienes exactamente {k} "
        "Contactos: prueba un asa."),

    'tut_kk_job_text': (
        "Last of all the card with which every game begins: \"My Daily "
        "Bread?\" is guaranteed to lie in your starting deck.\n\n"
        "It costs nothing and brings nothing — until you click it and choose "
        "a trade. That trade then replaces it on the spot: this is the fourth "
        "exit symbol, REPLACED.\n\n"
        "Trades demand no resources, only turns. They are your floor when "
        "nothing else is left to you.\n\n"
        "Click the card and confirm with Space — then you may choose.",

        "Por último, la carta con que empieza toda partida: «¿Mi pan de cada "
        "día?» está garantizada en tu mazo inicial.\n\n"
        "No cuesta nada ni aporta nada, hasta que la pulsas y eliges un "
        "oficio. Este la reemplaza allí mismo: ese es el cuarto símbolo de "
        "salida, REEMPLAZADA.\n\n"
        "Los oficios no exigen recursos, sino solo turnos. Son tu suelo "
        "cuando no te queda ninguna otra cosa.\n\n"
        "Pulsa la carta y confirma con Espacio: entonces podrás elegir."),

    'tut_kk_ende_text': (
        "Reading the Cards complete!\n\n"
        "You can now read every card in the game: cost, yield, requirement, "
        "exits, chips, effects.\n\n"
        "On to the piles beside the playing field — and to what becomes of "
        "the cards you leave lying.",

        "¡Lectura de cartas completada!\n\n"
        "Ya sabes leer cualquier carta del juego: coste, rendimiento, "
        "requisito, salidas, distintivos, efectos.\n\n"
        "Sigamos con los montones que hay junto al tablero, y con lo que "
        "ocurre a las cartas que dejas ahí."),

    # ── Tutorial: Archiv- und Ferne-Zukunft-Demos, Wunde/Schwäche, Lesetafeln ─
    'tut_archiv_demo_text': (
        "Let us try it out. I have laid five discarded options into the "
        "Archive and slipped you 1 Contact.\n\n"
        "Click on the Archive.",

        "Probémoslo. He metido cinco opciones desechadas en el Archivo y te "
        "he deslizado 1 Contacto.\n\n"
        "Pulsa en el Archivo."),

    'tut_archiv_overlay_text': (
        "These are the topmost five cards of the Archive.\n\n"
        "Click one to fetch it back into your deck — thereafter you must "
        "appoint one of the rest, which then dissolves.\n\n"
        "Or press Space, and everything stays as it is. Free it was not, all "
        "the same: the Contact is gone.",

        "Estas son las cinco cartas más altas del Archivo.\n\n"
        "Pulsa una para devolverla a tu mazo; después habrás de señalar una "
        "de las restantes, que se disolverá.\n\n"
        "O pulsa Espacio, y todo quedará como está. Gratis no ha sido, con "
        "todo: el Contacto se ha ido."),

    'tut_ferne_wahl_intro_text': (
        "The other half of the Distant Future is still missing: the paid "
        "glimpse was only the preview — the choice proper comes of itself, at "
        "the end of every round.\n\n"
        "So let us end the round: press ENTER.",

        "Falta aún la otra mitad del Futuro Lejano: la ojeada pagada era solo "
        "el anticipo; la elección propiamente dicha llega por sí sola, al "
        "final de cada ronda.\n\n"
        "Terminemos, pues, la ronda: pulsa INTRO."),

    'tut_ferne_wahl_overlay_text': (
        "Ten cards out of the Distant Future, and you may help yourself.\n\n"
        "Every card you fetch into your deck costs two others from this "
        "display: those you pick yourself afterwards, and they wander into "
        "the Archive.\n\n"
        "You need take nothing — Space ends the selection. Whatever is left "
        "lying goes back into the Distant Future.",

        "Diez cartas del Futuro Lejano, y puedes servirte.\n\n"
        "Cada carta que te lleves al mazo cuesta otras dos de esta "
        "exposición: esas las eliges tú después, y se marchan al Archivo.\n\n"
        "No estás obligado a tomar nada: Espacio termina la selección. Lo que "
        "quede ahí vuelve al Futuro Lejano."),

    'tut_wunde_text': (
        "Not every threat is a peril card. Some cards strike WOUNDS upon "
        "you.\n\n"
        "A Wound flies to a fixed place and stays lying there — no shuffle "
        "takes it away, incoming cards simply skip its slot. One place fewer, "
        "and for good.\n\n"
        "Healing it costs 7 Supplies and a whole turn. You have exactly those "
        "7 — click the Wound.\n\n"
        "There are also BLACK WOUNDS. Those are passive and nothing can heal "
        "them: their place is lost for the rest of the game. Some adversaries "
        "even turn your ordinary Wounds black as they pass them by.",

        "No toda amenaza es una carta de peligro. Algunas cartas te abren "
        "HERIDAS.\n\n"
        "Una Herida vuela a un lugar fijo y ahí se queda: ninguna barajada la "
        "retira, y las cartas entrantes se saltan sin más su casilla. Una "
        "casilla menos, y para siempre.\n\n"
        "Curarla cuesta 7 de Provisiones y un turno entero. Tienes justo esas "
        "7: pulsa la Herida.\n\n"
        "También hay HERIDAS NEGRAS. Son pasivas y nada puede sanarlas: su "
        "casilla queda perdida el resto de la partida. Ciertos adversarios "
        "convierten incluso tus Heridas corrientes en negras al pasar junto a "
        "ellas."),

    'tut_schwaeche_text': (
        "Its counterpart is the FAINTING SPELL. It costs no Supplies, but "
        "time.\n\n"
        "Sleeping it off (click it) costs 5 turns, and in return it is gone "
        "for ever. Leaving it lying is cheaper — 3 turns — but that anew with "
        "every circuit.\n\n"
        "Thus the two cascades share the bill between them: Wounds cost you "
        "material and space, fainting spells cost you time.",

        "Su contrapartida es el DESFALLECIMIENTO. No cuesta Provisiones, sino "
        "tiempo.\n\n"
        "Dormirlo (pulsándolo) cuesta 5 turnos, y a cambio desaparece para "
        "siempre. Dejarlo estar sale más barato —3 turnos—, pero de nuevo en "
        "cada vuelta.\n\n"
        "Así se reparten la cuenta las dos cascadas: las Heridas te cuestan "
        "material y sitio; los desfallecimientos, tiempo."),

    'tut_lesetafel1_text': (
        "What else awaits you (1 of 2):\n\n"
        "SCHEMES – multi-stage chains. Each stage lays down the next, "
        "sometimes as a choice.\n\n"
        "COMBOS – two cards that together yield a third. You must select them "
        "jointly in the same turn; the formula stands written on them.\n\n"
        "RITES – the mightiest chains. Their last stage demands a BLOOD MOON. "
        "If you let a Rite card run unused to the Discard, the whole Rite "
        "shatters and a Scourge of the Gods appears.\n\n"
        "PROTECTORS – Guardians and Scourges in Chains place themselves "
        "before you. They intercept lethal perils and pay for it in lives; in "
        "return they occupy a place for good.",

        "Lo que aún te aguarda (1 de 2):\n\n"
        "ARDIDES – cadenas de varias etapas. Cada etapa deja la siguiente, a "
        "veces a elegir.\n\n"
        "COMBINACIONES – dos cartas que juntas dan una tercera. Has de "
        "seleccionarlas a la vez en el mismo turno; la fórmula está escrita "
        "en ellas.\n\n"
        "RITOS – las cadenas más poderosas. Su última etapa exige una LUNA DE "
        "SANGRE. Si dejas que una carta de Rito llegue sin usar al descarte, "
        "el Rito entero se quiebra y aparece un Azote de los Dioses.\n\n"
        "PROTECTORES – los Guardianes y los Azotes en Cadenas se plantan ante "
        "ti. Interceptan los peligros mortales y lo pagan con vidas; a cambio "
        "ocupan una casilla de modo permanente."),

    'tut_lesetafel2_text': (
        "What else awaits you (2 of 2):\n\n"
        "SHELTER-SEEKERS – four perils that do not rise of themselves. You "
        "pump them up on purpose and reap lasting yields by providing for "
        "them.\n\n"
        "FRIENDSHIPS – single figures who work for you for good, as long as "
        "they lie in the field.\n\n"
        "SEIZURE – the state reaches for your ∞ cards. Bribery saves them; "
        "doing nothing costs you all of that type.\n\n"
        "THE BLACK MIRROR – turns peril changes about. Twice per peril, then "
        "it breaks.\n\n"
        "CHARACTERS AND CAMPAIGNS – every character starts differently and is "
        "unlocked by points. Beltane is the mild campaign, Samhain the "
        "unforgiving one; you can switch in the main menu.",

        "Lo que aún te aguarda (2 de 2):\n\n"
        "LOS QUE BUSCAN AMPARO – cuatro peligros que no crecen por sí solos. "
        "Los inflas a propósito y, al atenderlos, cosechas ganancias "
        "duraderas.\n\n"
        "AMISTADES – figuras sueltas que trabajan para ti de modo permanente, "
        "mientras yazcan en el tablero.\n\n"
        "INCAUTACIÓN – el Estado echa mano a tus cartas ∞. El soborno las "
        "salva; no hacer nada te cuesta todas las de ese tipo.\n\n"
        "EL ESPEJO NEGRO – invierte los cambios de peligro. Dos veces por "
        "peligro, y luego se rompe.\n\n"
        "PERSONAJES Y CAMPAÑAS – cada personaje empieza de otro modo y se "
        "desbloquea con puntos. Beltane es la campaña benévola; Samhain, la "
        "implacable. Puedes cambiarlas en el menú principal."),

    # ══ _CARD_STRINGS ════════════════════════════════════════════════════════

    # Flag-Chip
    'ALLE SICHTBAR': ('ALL VISIBLE', 'TODO VISIBLE'),

    # Tag-lose Tooltips an Effektzeilen
    'Solange diese Karte im Feld liegt, liegen ALLE Karten offen – unabhängig vom Wissensstand.': (
        'While this card lies in the field, ALL cards lie face-up — '
        'regardless of your Knowledge.',
        'Mientras esta carta yazca en el tablero, TODAS las cartas quedan '
        'boca arriba, sea cual sea tu nivel de Saber.'),
    'So viele Züge kostet es, wenn diese Karte UNGENUTZT herausgeschoben wird.': (
        'That is how many turns it costs if this card is pushed out UNUSED.',
        'Tantos turnos cuesta si esta carta sale empujada SIN USAR.'),
    'Prophet und Großer Seher verschwinden vollständig aus dem Spiel – aus allen Stapeln und aus dem Feld.': (
        'Prophet and Great Seer vanish from the game entirely — from every '
        'pile and from the field.',
        'El Profeta y el Gran Vidente desaparecen por completo del juego: de '
        'todos los montones y del tablero.'),

    # Bürgerkriegs-Pool
    'Feuer im Ostflügel': ('Fire in the East Wing', 'Fuego en el ala este'),
    'Schläger': ('Bruiser', 'Matón'),
    'Dieb': ('Thief', 'Ladrón'),
    'Schwarzassasin': ('Black Assassin', 'Asesino Negro'),
    'Vergiftet Wunden': ('Poisons Wounds', 'Envenena heridas'),
    'Passiert diese Karte eine Wunde, wird sie zu einer schwarzen Wunde konvertiert.': (
        'If this card passes a Wound, that Wound is converted into a Black '
        'Wound.',
        'Si esta carta pasa junto a una Herida, esta se convierte en una '
        'Herida Negra.'),
    'Blender': ('Dazzler', 'Deslumbrador'),
    'Unheilige Güter': ('Unholy Goods', 'Bienes impíos'),
    'Schattenspender': ('Shade-Giver', 'Dador de sombra'),
    'Karten hinter dieser Karte haben ein Wissensthreshold von +10.': (
        'Cards behind this card have a Knowledge threshold of +10.',
        'Las cartas situadas tras esta tienen un umbral de Saber de +10.'),
    'Kosten (Kultisten + Wissensschwelle) sinken, je näher er der Ablage kommt.': (
        'The costs (Cultists + Knowledge threshold) fall the nearer he comes '
        'to the Discard.',
        'Los costes (Adeptos + umbral de Saber) bajan cuanto más se acerca al '
        'descarte.'),

    # Kartennamen
    'Auferweckung der Namenlosen': (
        'Raising of the Nameless', 'Resurrección de los Sin Nombre'),
    'Schwarze Prozession': ('Black Procession', 'Procesión Negra'),
    'Stürme die Stadtkasse': (
        'Storm the City Treasury', 'Asalta el arca municipal'),
    'Erschleiche dir ein Kanonikat': (
        'Wangle Yourself a Canonry', 'Agénciate una canonjía'),
    'Durchwache die Nacht am Kai': (
        'Keep Vigil the Night Through on the Quay',
        'Vela la noche entera en el muelle'),
    'Hungerpredigt': ('Sermon of Hunger', 'Sermón del hambre'),
    'Verbring eine Nacht im Sperrarchiv': (
        'Spend a Night in the Restricted Archive',
        'Pasa una noche en el archivo vedado'),
    'Festmahl für den Kommissar': (
        'A Feast for the Commissioner', 'Festín para el comisario'),
    'Gib die Heiltümer zurück': (
        'Give Back the Hallows', 'Devuelve los santos tesoros'),
    'Streue Salz auf die Schwelle': (
        'Scatter Salt on the Threshold', 'Esparce sal en el umbral'),
    'Lies die Litanei rückwärts': (
        'Read the Litany Backwards', 'Lee la letanía al revés'),
    'Kornkammer der Diözese': (
        'Granary of the Diocese', 'Granero de la diócesis'),
    'Leergeräumter Friedhof': ('Emptied Graveyard', 'Cementerio vaciado'),
    'Speisung der Zehn bis Fünfzehn': (
        'Feeding of the Ten to Fifteen', 'Los panes para diez o quince'),
    'Ein Schwächeanfall': ('A Fainting Spell', 'Un desfallecimiento'),
    'Meine Wunde': ('My Wound', 'Mi herida'),
    'Schwächeanfall': ('Fainting Spell', 'Desfallecimiento'),

    # Abreise-Karte und Kartenbeschreibungen
    'Beginnt die Abreise': ('Begins the Departure', 'Inicia la marcha'),
    'Sobald du diese Karte nutzt, beginnt das Packen – auch wenn du die üblichen Voraussetzungen (je 1 Geld, Vorrat, Reliquie) nicht erfüllst. Ab dann zählt jeder Zug.': (
        'As soon as you use this card the packing begins — even if you do not '
        'meet the usual requirements (1 each of Funds, Supplies, Relic). From '
        'then on every turn counts.',
        'En cuanto uses esta carta comienza el empaque, aunque no cumplas los '
        'requisitos habituales (1 de Dinero, 1 de Provisión y 1 de Reliquia). '
        'Desde entonces, cada turno cuenta.'),
    'Nutzen = ausschlafen: kostet 5 Züge, dann ist der Anfall für immer weg. Liegen lassen kostet nur 3 Züge – aber bei jedem Umlauf aufs Neue.': (
        'Using it = sleeping it off: costs 5 turns, and then the spell is '
        'gone for ever. Leaving it lying costs only 3 turns — but anew with '
        'every circuit.',
        'Usarla = dormirla: cuesta 5 turnos, y entonces el desfallecimiento '
        'desaparece para siempre. Dejarla estar cuesta solo 3 turnos, pero de '
        'nuevo en cada vuelta.'),
    'Blockiert dauerhaft ihren Slot – andere Karten überspringen ihn. Auskurieren kostet 7 Vorrat und 1 Zug, danach ist der Platz wieder frei und die Wunde geht zurück ins Deck.': (
        'Permanently blocks its slot — other cards skip it. Healing costs '
        '7 Supplies and 1 turn; afterwards the place is free again and the '
        'Wound goes back into the deck.',
        'Bloquea de modo permanente su casilla: las demás cartas la saltan. '
        'Curarla cuesta 7 de Provisiones y 1 turno; después la casilla vuelve '
        'a quedar libre y la Herida regresa al mazo.'),

    # Gefahrennamen in Effektzeilen
    'Razzia-Gefahr': ('Raid Peril', 'Peligro de Redada'),
    'deine Fresssucht': ('your Gluttony', 'tu gula'),

    # Symbole der Folgekarten-/Kombizeilen
    '↑ – Diese Folgekarte wird oben auf den Nachziehstapel gelegt.': (
        '↑ — This follow-up card is laid on top of the Draw pile.',
        '↑ – Esta carta sucesora se coloca en lo alto del montón de robo.'),
    '↓ – Diese Folgekarte wird auf den Ablagestapel gelegt.': (
        '↓ — This follow-up card is laid on the Discard pile.',
        '↓ – Esta carta sucesora se coloca en el montón de descarte.'),
    '→ – Diese Karte verwandelt sich nach der Nutzung in die genannte Karte.': (
        '→ — After use, this card turns into the card named.',
        '→ – Tras su uso, esta carta se transforma en la carta nombrada.'),
    '× – Die genannte Karte wird aus dem Spiel entfernt (bei „(1×)“ nur ein einzelnes Exemplar, sonst alle).': (
        '× — The card named is removed from the game (with “(1×)” only a '
        'single copy, otherwise all of them).',
        '× – La carta nombrada se retira del juego (con «(1×)», solo un '
        'ejemplar; en otro caso, todos).'),
    '+ – UND: alle genannten Folgekarten entstehen gemeinsam.': (
        '+ — AND: all the follow-up cards named arise together.',
        '+ – Y: todas las cartas sucesoras nombradas surgen juntas.'),
    '/ – ODER: du wählst genau eine der genannten Karten aus.': (
        '/ — OR: you choose exactly one of the cards named.',
        '/ – O: eliges exactamente una de las cartas nombradas.'),
    '+ / = – Diese Karten werden zusammengeführt: wählst du sie im selben Zug gemeinsam aus, verschmelzen sie zum Ergebnis rechts vom =.': (
        '+ / = — These cards are brought together: if you select them jointly '
        'in the same turn, they merge into the result to the right of the =.',
        '+ / = – Estas cartas se juntan: si las seleccionas a la vez en el '
        'mismo turno, se funden en el resultado a la derecha del =.'),

    # Recycling-/Unendlich-Symbole auf den Ressourcenkreisen
    'Lege für jedes Symbol eine verbrauchbare Ressource dieses Typs auf den Ablagestapel.': (
        'For each symbol, lay one consumable resource of this type on the '
        'Discard pile.',
        'Por cada símbolo, deposita en el montón de descarte un recurso '
        'consumible de este tipo.'),
    'Verbrauche für jedes Symbol eine wiederkehrende Ressource dieses Typs aus deinem Deck.': (
        'For each symbol, consume one recurring resource of this type out of '
        'your deck.',
        'Por cada símbolo, consume de tu mazo un recurso recurrente de este '
        'tipo.'),
    'Lege für jedes Symbol eine verbrauchbare Ressource dieses Typs auf den Ablagestapel, anstatt die Ressource direkt zu erhalten.': (
        'For each symbol, lay one consumable resource of this type on the '
        'Discard pile instead of receiving the resource directly.',
        'Por cada símbolo, deposita en el montón de descarte un recurso '
        'consumible de este tipo, en vez de recibir el recurso directamente.'),
    'Lege für jedes Symbol eine unverbrauchbare Ressource dieses Typs auf den Ablagestapel.': (
        'For each symbol, lay one unconsumable resource of this type on the '
        'Discard pile.',
        'Por cada símbolo, deposita en el montón de descarte un recurso '
        'inconsumible de este tipo.'),

    # Freundschaften und Einzelfälle
    'Egbert, der Betörer – aktive Freundschaft.': (
        'Egbert, the Beguiler — an active friendship.',
        'Egbert, el Embaucador – amistad activa.'),
    'Solange sichtbar: jede Nicht-Ritual-Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl) produziert +3 Kontakt zusätzlich.': (
        'While visible: every non-Rite Scheme (Church-Building, Underground '
        'Press, Great Uprising, Asylum) produces +3 Contact on top.',
        'Mientras esté visible: todo Ardid que no sea Rito (Construcción de '
        'iglesia, Prensa clandestina, Gran Levantamiento, Asilo) produce '
        'además +3 Contacto.'),
    'Solange sichtbar: alle Gottesoptionen erhalten 20% Rabatt.': (
        'While visible: all Divine Options receive 20% off.',
        'Mientras esté visible: todas las opciones divinas reciben un 20% de '
        'descuento.'),
    'Kosten: 80% deines aktuellen Verdachts (live berechnet).': (
        'Cost: 80% of your current Suspicion (reckoned live).',
        'Coste: el 80% de tu Sospecha actual (calculado en vivo).'),
    'Diese Karte legt nach der Nutzung eine oder mehrere Karten in den Nachzieh- oder Ablagestapel.': (
        'After use, this card lays one or more cards into the Draw or Discard '
        'pile.',
        'Tras su uso, esta carta deposita una o más cartas en el montón de '
        'robo o en el de descarte.'),
    'Teil einer Operation – Stufenkarte einer mehrstufigen Kette.': (
        'Part of a Scheme — a stage card of a multi-stage chain.',
        'Parte de un Ardid: carta de etapa de una cadena de varias etapas.'),
    'Nach Nutzung wird sofort der Zug beendet – nicht klickbar, wenn dieses Auto-Commit eine tödliche Gefahr schöbe.': (
        'After use the turn ends at once — not clickable if this auto-commit '
        'would push out a lethal peril.',
        'Tras su uso, el turno termina de inmediato: no se puede pulsar si '
        'esa confirmación automática empujara un peligro mortal.'),

    # Ressourcenname und Debug-Charakter
    'Wissensschwelle': ('Knowledge threshold', 'Umbral de Saber'),
    'DEBUG': ('DEBUG', 'DEBUG'),
}


# ── Werkzeug ─────────────────────────────────────────────────────────────────

_XXX = re.compile(r"'EN':\s*'xxx',(\s*)'ES':\s*'xxx'")


def esc(value: str) -> str:
    """Python-Literal für value – Wrapper je nach enthaltenen Anführungszeichen."""
    body = value.replace('\\', '\\\\').replace('\n', '\\n')
    if "'" in value and '"' not in value:
        return '"' + body.replace('"', '\\"') + '"'
    return "'" + body.replace("'", "\\'") + "'"


def main() -> int:
    src = LANG.read_text(encoding='utf-8')
    filled, missing_key, already = [], [], []

    for key, (en, es) in TRANSLATIONS.items():
        key_re = re.compile(r"['\"]" + re.escape(key) + r"['\"]\s*:")
        hit = key_re.search(src)
        if not hit:
            missing_key.append(key)
            continue
        xxx = _XXX.search(src, hit.end())
        if not xxx:
            already.append(key)
            continue
        # Plausibilität: der Treffer muss NOCH IM Eintrag des Schlüssels liegen.
        # Eintragsgrenze ist '},' am Zeilenende – liegt das xxx dahinter, gehört
        # es einem fremden Eintrag (der eigene ist also schon übersetzt).
        ende = re.search(r'\},\s*\n', src[hit.end():])
        if ende and xxx.start() > hit.end() + ende.start():
            already.append(key)
            continue
        neu = "'EN': " + esc(en) + ',' + xxx.group(1) + "'ES': " + esc(es)
        src = src[:xxx.start()] + neu + src[xxx.end():]
        filled.append(key)

    LANG.write_text(src, encoding='utf-8')

    print(f'GEFÜLLT:        {len(filled)}')
    if already:
        print(f'SCHON ÜBERSETZT/ÜBERSPRUNGEN ({len(already)}):')
        for k in already:
            print('  ·', k[:70])
    if missing_key:
        print(f'SCHLÜSSEL NICHT GEFUNDEN ({len(missing_key)}):')
        for k in missing_key:
            print('  ·', k[:70])
    rest = len(re.findall(r"'(?:EN|ES)': 'xxx'", src))
    print(f"VERBLEIBENDE 'xxx'-Werte in lang.py: {rest}")
    return 0


if __name__ == '__main__':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    raise SystemExit(main())
