"""Zieht die mit '-outdated' markierten EN/ES-Übersetzungen in lang.py nach.

Gegenstück zu _fill_translations.py: dort wurden Platzhalter ('xxx') gefüllt,
hier werden VORHANDENE, aber veraltete Übersetzungen ersetzt – der DE-Text war
seit ihrer Entstehung geändert worden (Regel: memory/translation_outdated_rule).

Arbeitsweise: Schlüssel suchen → ab dort das erste 'EN': bis zum Eintragsende
('},' am Zeilenende) komplett durch die neuen Literale ersetzen. Damit fällt
das '-outdated'-Suffix automatisch weg.

    python _dev/_fix_outdated.py
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

LANG = Path(__file__).resolve().parent.parent / 'lang.py'

# Trennzeichen der Ressourcen-Steckbriefe: GESCHÜTZTES Leerzeichen + '·' +
# normales Leerzeichen (damit _wrap_text den Punkt nie allein auf eine neue
# Zeile setzt). Muss in EN/ES identisch sein.
S = ' · '

TRANSLATIONS: dict[str, tuple[str, str]] = {

    # ── Stapelnamen: DE heißt längst „Ferne Zukunft" und „Archiv" ────────────
    'pile_weitere':       ('Distant Future',      'Futuro Lejano'),
    'pile_weitere_label': ('Distant Future: {n}', 'Futuro Lejano: {n}'),
    'pile_archiv':        ('Archive',             'Archivo'),
    'pile_archiv_label':  ('Archive: {n}',        'Archivo: {n}'),

    # ── Ressourcen-Steckbriefe (Hover an den Kreisen) ────────────────────────
    # Standen in EN/ES nur noch als nacktes Ressourcenwort da.
    'res_desc_geld': (
        'Value: 1 Funds – the base currency' + S +
        'Buys Vault slots' + S +
        'Bribes for the Police and the Seizers' + S +
        'Matters for the Flight ',
        'Valor: 1 Dinero – la moneda básica' + S +
        'Compra bóvedas' + S +
        'Soborno para la Policía y los incautadores' + S +
        'Cuenta para la Huida '),
    'res_desc_kultist': (
        'Your little flock' + S +
        'They yield a glimpse of future options ',
        'Tus ovejitas' + S +
        'Procuran una ojeada a las opciones futuras '),
    'res_desc_vorrat': (
        'Cheap goods' + S +
        'Reverses basic options' + S +
        'Tends your Wounds' + S +
        'Matters for the Flight',
        'Mercancía barata' + S +
        'Invierte las opciones simples' + S +
        'Cura tus Heridas' + S +
        'Cuenta para la Huida'),
    'res_desc_wissen': (
        'No currency, but a level' + S +
        'Hardly ever a means of payment, mostly the threshold that decides '
        'whether an option can be carried out' + S +
        'Reveals the upper row to you' + S +
        'sink below it and the row shuts again' + S +
        'It decays: the Warden eats half of it every circuit',
        'No es moneda, sino un nivel' + S +
        'Casi nunca sirve de pago; suele ser el umbral que decide si una '
        'opción puede llevarse a cabo' + S +
        'Te revela la fila superior' + S +
        'si bajas de ahí, vuelve a cerrarse' + S +
        'Se echa a perder: el Carcelero devora la mitad en cada vuelta'),
    'res_desc_kontakt': (
        'Grease, solver of problems' + S +
        'Hard to come by – every standard rate of exchange buys it at a '
        'loss' + S +
        'Use great coups instead to make Contacts' + S +
        'Opener of the Archive – fetch unused cards back out of oblivion' + S +
        'Opportunist – swap cards vertically in the grid' + S +
        'Bribes for the Police and the Seizers',
        'Lubricante, solucionador de problemas' + S +
        'Difícil de obtener: todo cambio estándar lo compra con pérdida' + S +
        'Sírvete más bien de grandes golpes para hacer Contactos' + S +
        'Abridor del Archivo: rescata del olvido las cartas sin usar' + S +
        'Oportunista: intercambia cartas en vertical dentro de la '
        'retícula' + S +
        'Soborno para la Policía y los incautadores'),
    'res_desc_verdacht': (
        'A negative resource' + S +
        'A springboard' + S +
        'But beware the Police! ',
        'Recurso negativo' + S +
        'Trampolín' + S +
        '¡Pero cuidado con la Policía! '),
    'res_desc_reliquie': (
        'The great resource' + S +
        'Goal of the game: flight with Relics' + S +
        'You gain them above all through the gods ',
        'Recurso mayor' + S +
        'Meta del juego: huir con reliquias' + S +
        'Las obtienes sobre todo por medio de los dioses '),

    # ── Einzelne UI-Texte ────────────────────────────────────────────────────
    'runde1_info': (
        'The Archive is still shut. Until then, unused options go to the '
        'Discard pile.',
        'El Archivo sigue cerrado. Hasta entonces, las opciones sin usar van '
        'al montón de descarte.'),
    'viewing_archiv_waehlen': (
        'Reclaim a card  –  Space ends it',
        'Recupera una carta  –  Espacio termina'),
    'ctrl_pile_kultist': (
        '5× Cultist → Distant Future',
        '5× Adepto → Futuro Lejano'),

    # ── Effektzeilen (Deltas stehen jetzt als Verb, ohne „Gefahr"-Präfix) ────
    'card_fx_genutzt_gefahr': (
        'Weaken this peril',
        'Debilita este peligro'),
    'card_fx_ungenutzt_verdacht_lv': (
        '+{lv} Suspicion, +{lv}× Wound',
        '+{lv} Sospecha, +{lv}× Herida'),
    'card_fx_ungenutzt_verdacht': (
        '+{lv} Suspicion',
        '+{lv} Sospecha'),
    'card_fx_alle_gefahren_set': (
        'All Perils → Lv.{lv}',
        'Todos los peligros → Niv.{lv}'),
    'card_fx_gefahr_upgrade': (
        '{name} ×{n}',
        '{name} ×{n}'),
    'card_fx_gefahr_set': (
        '{name} → Lv.{lv}',
        '{name} → Niv.{lv}'),
    'card_fx_polizei_bedingung': (
        'Only with an active Raid peril',
        'Solo con un peligro de Redada activo'),

    # ── Tutorial ─────────────────────────────────────────────────────────────
    'tut_hint_teil2': (
        'Space / Enter  →  on to the piles',
        'Espacio / Intro  →  seguir a los montones'),
    'tut_hint_teil3': (
        'Space / Enter  →  on to the Flight',
        'Espacio / Intro  →  seguir a la Huida'),
    'tut_op_intro_hint': (
        'Space / Enter  →  continue',
        'Espacio / Intro  →  continuar'),

    'tut_s1_text': (
        "Down here lie your 7 resources:\n\n"
        "Funds, Cultist, Supplies, Knowledge, Contact, Suspicion, Relic.\n\n"
        "Hover over a circle with the mouse — there it says briefly what the "
        "resource can do. Each has its own role; reading up on them pays.\n\n"
        "Two fall out of line: Relics are your goal — only with them in your "
        "baggage do you win. Suspicion is the one resource you do NOT want "
        "to have.",

        "Aquí abajo yacen tus 7 recursos:\n\n"
        "Dinero, Adepto, Provisiones, Saber, Contacto, Sospecha, Reliquia.\n\n"
        "Pasa el cursor sobre un círculo: ahí se dice en breve qué puede "
        "hacer ese recurso. Cada uno tiene su papel propio, y merece la pena "
        "leerlos.\n\n"
        "Dos se salen de la fila: las reliquias son tu meta — solo con ellas "
        "en el equipaje vences. La Sospecha es el único recurso que NO "
        "quieres tener."),

    'tut_s3_text': (
        "Cards land in the 12 slots.\n\n"
        "The upper row fills from right to left, the lower one then back "
        "again to the right.\n\n"
        "The twelve places are a conveyor belt: new cards come in at the top "
        "right, each one pushes all the others one place along, and at the "
        "bottom right they drop out again. A card's place thus tells you how "
        "much time you have left with it.",

        "Las cartas caen en las 12 casillas.\n\n"
        "La fila superior se llena de derecha a izquierda; la inferior, de "
        "vuelta hacia la derecha.\n\n"
        "Las doce casillas son una cinta transportadora: las cartas nuevas "
        "entran arriba a la derecha, cada una empuja a todas las demás un "
        "lugar, y abajo a la derecha vuelven a caer fuera. La casilla de una "
        "carta te dice, pues, cuánto tiempo te queda con ella."),

    'tut_s11_text': (
        "Basics complete!\n\n"
        "You now know the basics: drawing cards, using options, finishing a "
        "round.\n\n"
        "Next we shall look closely at a single card. It tells you far more "
        "than you have read off it so far — and whoever can read it hardly "
        "needs the rest explained.",

        "¡Fundamentos completados!\n\n"
        "Ya conoces los fundamentos: robar cartas, usar opciones, completar "
        "una ronda.\n\n"
        "Acto seguido examinaremos de cerca una sola carta. Te dice mucho más "
        "de lo que hasta ahora le has leído, y quien sabe leerla apenas "
        "necesita que le expliquen el resto."),

    'tut_s16_text': (
        "Look — here comes a new pile: the Distant Future.\n\n"
        "Upon it lie cards not yet in your deck.\n\n"
        "At the end of every round, ten of them are laid before you. Every "
        "one you fetch into your deck costs two others: those wander into "
        "the Archive.\n\n"
        "Beforehand you may take a look: with Cultists you see the ten cards "
        "already now, and may reshuffle if none of them please you. You get "
        "the Cultists back next round; you part with them only for a while.",

        "Mira: aquí llega un montón nuevo, el Futuro Lejano.\n\n"
        "En él reposan cartas que aún no están en tu mazo.\n\n"
        "Al final de cada ronda se te presentan diez de ellas. Cada una que "
        "te lleves al mazo cuesta otras dos: esas se marchan al Archivo.\n\n"
        "Antes puedes echar un vistazo: con Adeptos ves ya las diez cartas y "
        "puedes volver a barajar si ninguna te gusta. Los Adeptos los "
        "recuperas en la ronda siguiente; solo te desprendes de ellos un "
        "tiempo."),

    'tut_s17_text': (
        "You need 3 Cultists to look into the Distant Future. (In the real "
        "game it is 5 — in the tutorial we make it easier for you.)\n\n"
        "At the moment you have none, but on the field lie your two Cultist "
        "resource cards (value 1 + ∞×2). Once they reach the Discard pile, "
        "together they give enough.\n\n"
        "So press Space to push the cards along until they fall out to the "
        "right and deliver Cultists.",

        "Necesitas 3 Adeptos para mirar el Futuro Lejano. (En la partida de "
        "verdad son 5; en el tutorial te lo ponemos más fácil.)\n\n"
        "Ahora mismo no tienes ninguno, pero en el tablero están tus dos "
        "cartas de recurso de Adepto (valor 1 + ∞×2). En cuanto lleguen al "
        "montón de descarte, juntas darán suficiente.\n\n"
        "Así que pulsa Espacio para empujar las cartas hasta que caigan por "
        "la derecha y entreguen Adeptos."),

    'tut_s18_text': (
        "Click the Distant Future once you have 3 Cultists.\n\n"
        "If not enough yet: keep pressing Space to push cards across the "
        "field.",

        "Pulsa el Futuro Lejano en cuanto tengas 3 Adeptos.\n\n"
        "Si aún no bastan: sigue pulsando Espacio para empujar cartas por el "
        "tablero."),

    'tut_s19_text': (
        "These are the ten cards that will be laid before you at the end of "
        "this round.\n\n"
        "Here you may also, as often as you like, click a card directly for "
        "3 Cultists each and draw it at once — the empty place then fills up "
        "straight away with the next card. (In the tutorial you have no "
        "Cultists left just now; in the real game you would.)\n\n"
        "Besides that, you may press 'Reshuffle' once if none of them please "
        "you. Then the Distant Future is shuffled through, and at the end of "
        "the round ten different cards lie there.\n\n"
        "Mind you: the shuffling is blind. What you have brought upon "
        "yourself you will not see until the end of the round.\n\n"
        "'Leave as is' closes the view without any change.",

        "Estas son las diez cartas que se te presentarán a elegir al final de "
        "esta ronda.\n\n"
        "Aquí puedes además, cuantas veces quieras, pulsar directamente una "
        "carta por 3 Adeptos cada una y robarla al instante; el hueco se "
        "rellena enseguida con la carta siguiente. (En el tutorial no te "
        "quedan Adeptos ahora mismo; en la partida de verdad, sí.)\n\n"
        "Además puedes pulsar una vez «Volver a barajar» si ninguna te gusta. "
        "Entonces el Futuro Lejano se baraja y, al final de la ronda, habrá "
        "ahí diez cartas distintas.\n\n"
        "Atención: barajar es a ciegas. Lo que te hayas buscado no lo verás "
        "hasta el final de la ronda.\n\n"
        "«Dejarlo así» cierra la ojeada sin cambio alguno."),

    'tut_s21_text': (
        "Here comes the Archive.\n\n"
        "If you push an ordinary option card out of your slots unused, it "
        "does not land on the Discard but here — and is thus gone from your "
        "deck for now. If you do not tend your options, your possibilities "
        "shrink over time.\n\n"
        "In a real game a card lies here at the start: \"The Archive is still "
        "shut\". As long as it lies there, unused options go to the Discard "
        "pile as well — so your first rounds are still forgiving.\n\n"
        "(Divine Options and Perils, which you will meet later, do NOT go "
        "into the Archive.)",

        "Aquí llega el Archivo.\n\n"
        "Si empujas una carta de opción normal fuera de tus casillas sin "
        "usarla, no acaba en el descarte, sino aquí, y queda así, de momento, "
        "fuera de tu mazo. Si no cuidas tus opciones, con el tiempo menguan "
        "tus posibilidades.\n\n"
        "En una partida de verdad hay aquí una carta al principio: «El "
        "Archivo sigue cerrado». Mientras esté ahí, también las opciones sin "
        "usar van al montón de descarte: tus primeras rondas aún "
        "perdonan.\n\n"
        "(Las opciones divinas y los peligros, que conocerás más adelante, NO "
        "van al Archivo.)"),

    'tut_s22_text': (
        "For 1 Contact you see the topmost 5 cards of the Archive — and can "
        "fetch them back. But the Archive gives nothing away for free.\n\n"
        "If you bring a card up, you must afterwards appoint one of the rest, "
        "which dissolves and vanishes for ever. If you want a second, the "
        "last two crumble for it. Whoever takes nothing presses Space — then "
        "everything stays as it was.",

        "Por 1 Contacto ves las 5 cartas más altas del Archivo, y puedes "
        "recuperarlas. Pero el Archivo no da nada de balde.\n\n"
        "Si te llevas una carta, después habrás de señalar una de las "
        "restantes, que se disolverá y desaparecerá para siempre. Si quieres "
        "una segunda, se deshacen a cambio las dos últimas. Quien no toma "
        "nada pulsa Espacio, y entonces todo queda como estaba."),

    'tut_s24_text': (
        "The upper row and the Vaults you must first unlock.\n\n"
        "Knowledge opens the upper row, place by place: the left-hand place "
        "demands 1, the right-hand one — where the cards come in — 10. From "
        "now on that holds for you too, and your Knowledge stands at 0: the "
        "upper row is shut. Should you sink below a threshold again, that "
        "place folds shut anew.\n\n"
        "The Vaults are inactive at first. You unlock them with a little "
        "Funds: Vault 1 costs 5, Vault 2 costs 10. The Funds are deducted at "
        "once.\n\n"
        "If you no longer need an empty Vault, you lock it again and get the "
        "Funds back.",

        "La fila superior y las bóvedas has de desbloquearlas primero.\n\n"
        "El Saber abre la fila superior, casilla a casilla: la casilla "
        "izquierda exige 1; la derecha, por donde entran las cartas, 10. A "
        "partir de ahora eso vale también para ti, y tu Saber está en 0: la "
        "fila superior está cerrada. Si vuelves a bajar de un umbral, la "
        "casilla se cierra de nuevo.\n\n"
        "Las bóvedas están inactivas al principio. Las desbloqueas con algo "
        "de dinero: la bóveda 1 cuesta 5, la bóveda 2 cuesta 10. El dinero se "
        "descuenta al instante.\n\n"
        "Si ya no necesitas una bóveda vacía, vuelves a cerrarla y recuperas "
        "el dinero."),

    'tut_s44_text': (
        "One peril deserves special heed: the Police.\n\n"
        "It hangs not on an ordinary resource but on Suspicion — a negative "
        "resource. You gain Suspicion as a side effect of many lucrative "
        "options; much Suspicion quickly draws the Police's attention to "
        "you.\n\n"
        "Like every peril, it turns lethal only at level 5. Its peculiarity "
        "is the price: you can be rid of it only through bribery, and the sum "
        "required rises with your Suspicion as well as with the Police's "
        "level. It is thus the one peril that grows dearer the more of its "
        "resource you carry about with you.",

        "Un peligro merece atención especial: la Policía.\n\n"
        "No pende de un recurso normal, sino de la Sospecha, un recurso "
        "negativo. La Sospecha la ganas como efecto secundario de muchas "
        "opciones lucrativas; mucha Sospecha atrae pronto sobre ti la "
        "atención de la Policía.\n\n"
        "Como todo peligro, solo se vuelve mortal en el nivel 5. Su "
        "particularidad es el precio: únicamente puedes librarte de ella "
        "mediante el soborno, y la suma necesaria crece con tu Sospecha y con "
        "el nivel de la Policía. Es, pues, el único peligro que se encarece "
        "cuanto más llevas encima de su recurso."),

    # ── Karteninhalte ────────────────────────────────────────────────────────
    'Schützt – es springt immer nur EIN Schützer an: der äußerste (kleinster Slot, Speicher zuletzt). Er blockiert Schwäche-/Verletzungs-Zuwachs für je 1 Leben und fängt tödliche Gefahren ab, statt dass du verlierst – das kostet pauschal 5 Leben. Bei 0 Leben löst er sich auf.': (
        'Wards — only ONE protector ever springs into action: the outermost '
        '(lowest slot, Vaults last). It blocks Weakness/Wound growth for '
        '1 life each and intercepts lethal perils instead of you losing — '
        'that costs a flat 5 lives. At 0 lives it dissolves.',
        'Ampara – solo entra en acción UN protector: el más exterior (la '
        'casilla más baja, las bóvedas al final). Bloquea el aumento de '
        'Flaqueza/Herida por 1 vida cada uno e intercepta los peligros '
        'mortales en lugar de que pierdas: eso cuesta 5 vidas fijas. Con '
        '0 vidas se disuelve.'),
    'Die anderen drei Freundschaften landen ganz unten in der Fernen Zukunft.': (
        'The other three Friendships land at the very bottom of the Distant '
        'Future.',
        'Las otras tres Amistades van a parar al fondo del Futuro Lejano.'),
    'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und lenke sie, um sie in eine von 3 Richtungen enden zu lassen. Du könntest in einem Bauernaufstand Kultisten verdienen, deine Ressourcen trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ernennen, für ein paar Stunden wenigstens...': (
        "Kindle risky unrest, perilous to you personally; escalate and steer "
        "it so that it ends in one of 3 directions. You might earn Cultists "
        "in a peasants' revolt, use your resources cunningly in a civil war, "
        "or name yourself ruler for life — for a few hours at least...",
        'Desata disturbios arriesgados, peligrosos para ti en persona; '
        'escálalos y dirígelos para que terminen en una de 3 direcciones. '
        'Podrías ganar Adeptos en una revuelta campesina, usar con astucia '
        'tus recursos en la guerra civil o proclamarte gobernante vitalicio, '
        'al menos por unas horas...'),
    'Trophäe für den Kommissar': (
        'A Trophy for the Commissioner',
        'Trofeo para el comisario'),
    'Aus Übersee kommen seltsame Kisten, und nicht alles, was aus einer zerbrochenen fällt, wird vermisst.': (
        'Strange crates come from overseas, and not everything that falls out '
        'of a broken one is ever missed.',
        'De ultramar llegan cajas extrañas, y no todo lo que cae de una rota '
        'se echa en falta.'),
    'Eine Heuer, eine Fahrt. Wenn ich wiederkomme, liegt hoffentlich ein Stein noch auf dem anderen.': (
        'One wage, one voyage. When I come back, let us hope one stone still '
        'stands upon another.',
        'Una soldada, una singladura. Cuando vuelva, ojalá quede aún piedra '
        'sobre piedra.'),
    'Solange diese Karte sichtbar liegt, bringt jeder Zug +1 Kultist. Die automatischen Züge einer Zug-Karte zählen mit – eine „5 Züge"-Karte predigt fünfmal.': (
        'While this card lies visible, every turn brings +1 Cultist. The '
        'automatic turns of a turn-card count too — a "5 turns" card preaches '
        'five times.',
        'Mientras esta carta yazca visible, cada turno aporta +1 Adepto. Los '
        'turnos automáticos de una carta de turnos también cuentan: una carta '
        'de «5 turnos» predica cinco veces.'),
    'höchste Gefahr': (
        'the highest Peril',
        'el peligro máximo'),
}


# ── Werkzeug ─────────────────────────────────────────────────────────────────

_ENDE = re.compile(r"['\"]\},\s*\n")


def esc(value: str) -> str:
    body = value.replace('\\', '\\\\').replace('\n', '\\n')
    if "'" in value and '"' not in value:
        return '"' + body.replace('"', '\\"') + '"'
    return "'" + body.replace("'", "\\'") + "'"


def main() -> int:
    src = LANG.read_text(encoding='utf-8')
    done, fehler = [], []

    for key, (en, es) in TRANSLATIONS.items():
        key_re = re.compile(r"['\"]" + re.escape(key) + r"['\"]\s*:")
        hit = key_re.search(src)
        if not hit:
            fehler.append(('Schlüssel fehlt', key))
            continue
        en_pos = src.find("'EN':", hit.end())
        if en_pos < 0:
            fehler.append(("kein 'EN'", key))
            continue
        ende = _ENDE.search(src, en_pos)
        if not ende:
            fehler.append(('kein Eintragsende', key))
            continue
        neu = "'EN': " + esc(en) + ", 'ES': " + esc(es) + '},\n'
        src = src[:en_pos] + neu + src[ende.end():]
        done.append(key)

    LANG.write_text(src, encoding='utf-8')

    print(f'NACHGEZOGEN: {len(done)}')
    for art, key in fehler:
        print(f'  ! {art}: {key[:70]}')
    rest = src.count('-outdated')
    print(f"VERBLEIBENDE '-outdated'-Marker: {rest}")
    return 1 if fehler else 0


if __name__ == '__main__':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    raise SystemExit(main())
