"""Affen-Turnier: N zufällige Partien je Charakter in der Samhain-Kampagne.

Regeln des Affen (wie vom Nutzer vorgegeben):
  • echte Ressourcen – er kann sterben, nichts wird nachgefüllt
  • ct_choice-Karten: mit CHOICE_EDUKT_BIAS die Hälfte, die Verdacht oder
    Kontakt im EDUKT trägt (als Produkt taugen beide nichts); tragen beide oder
    keine eine davon, entscheidet der Münzwurf
  • Speicherslots 1 und 2 werden ignoriert (nie kaufen, nie belegen)
  • Gefahren werden IMMER angeklickt, wenn sie bezahlbar sind – auch der
    Kostenvoranschlag (pending_dual) wird dafür bedient
  • danach zufällig weiter anklicken, bis nichts mehr klickbar ist → committen
  • kein Stöbern im Archiv oder in „Weitere Optionen"
  • Abreise starten, sobald ≥ ABREISE_AB Reliquien da sind; sobald der Packer
    grün ist, abreisen

Aufruf:
    python affen.py [N]                 – alle Charaktere nacheinander
    python affen.py --char <id> N       – ein Charakter, maschinenlesbar (ERG-Zeile)
    ... --ab N                          – Abreise erst ab N Reliquien starten

Alle Charaktere parallel (deutlich schneller, ein Kern je Charakter):
    for id in aspirant spekulant lagerbesitzer agent altganove alte_weise               eremit gefallener_engel; do
        python _dev/_affen.py --char $id 500 > erg_$id.txt &
    done
"""
import os
import sys
import random
import time
import zlib
from collections import Counter

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.stdout.reconfigure(encoding='utf-8')

PROJEKT = r'C:\Users\benhg\Documents\Python\Kulturspiel'
sys.path.insert(0, PROJEKT)

import pygame
pygame.init()
pygame.display.set_mode((1, 1))

import settings
settings._data['difficulty'] = 'samhain'      # NUR im Prozess, nichts speichern

from config import SLOT_COUNT, CT_DANGER, CT_CHOICE
from carddata import CHARACTERS, KOMBI_GROUPS
from gamestate import GameState

ABREISE_AB   = 5        # ab so vielen Reliquien wird gepackt (CLI: --ab N)
MAX_COMMITS  = 1000     # Reißleine gegen Partien, die nie enden
DECK_LIMIT   = 1200     # Reißleine gegen die Gefahren-Verdopplung
SETTLE_MAX   = 300

# Wahlkarten-Politik: Verdacht und Kontakt sind auf der EDUKT-Seite willkommen
# (man wird sie los), auf der Produktseite nicht (Verdacht ist gefährlich,
# Kontakt bringt wenig). Trägt genau eine Hälfte eine davon im Edukt, nimmt der
# Affe sie mit dieser Wahrscheinlichkeit; tragen beide oder keine, entscheidet
# er 50/50.
CHOICE_EDUKT_BIAS = 0.80
_GUTE_EDUKTE = ('verdacht', 'kontakt')


def settle(gs):
    for _ in range(SETTLE_MAX):
        gs.tick(0.05)
        if gs.game_over or gs.game_won:
            return
        if (not gs.is_animating() and not gs.is_shuffling()
                and not gs.flying_cards and gs.shuffle_state == 'idle'):
            return


def overlays(gs, rng):
    """Beantwortet ein wartendes Overlay. True, wenn etwas getan wurde."""
    if gs.danger_announcement is not None:
        gs.dismiss_danger_announcement(); return True
    if gs.abreise_confirm is not None:
        gs.confirm_abreise(); return True
    if gs.pending_dual is not None:
        st = gs.pending_dual
        # Kostenvoranschlag bedienen: solange zuteilen, bis voll oder blockiert.
        while st['n1'] + st['n2'] < st['required']:
            vorher = (st['n1'], st['n2'])
            gs.click_dual(rng.choice((1, 2)))
            if (st['n1'], st['n2']) == vorher:
                gs.click_dual(1)
                gs.click_dual(2)
                if (st['n1'], st['n2']) == vorher:
                    break          # keine Ressource mehr zuteilbar
        gs.confirm_dual()
        if gs.pending_dual is not None:
            gs.dual_escape()
        return True
    if gs.pending_folge_choice is not None:
        gs.confirm_folge_choice(0); return True
    if gs.pending_card_target is not None:
        sichtbar = [i for i, sp in enumerate(gs.slots)
                    if sp is not None and not sp.face_down]
        if sichtbar:
            gs.click_slot(rng.choice(sichtbar))
        gs.pending_card_target = None
        return True
    if getattr(gs, 'pending_erleuchtung_discard', None) is not None:
        gs.pending_erleuchtung_discard = None; return True
    if getattr(gs, 'ferne_wahl', None) is not None:
        ferne_wahl(gs, rng); return True
    return False


# Wie gierig der Affe die Ferne Zukunft plündert: mit dieser Wahrscheinlichkeit
# holt er sich pro Griff eine weitere Karte (und zahlt zwei ins Archiv).
FERNE_GIER = 0.7


def ferne_wahl(gs, rng):
    """Rundenende-Wahl aus der Fernen Zukunft bedienen. Der Affe greift zufällig
    zu und bezahlt danach pflichtgemäß, bis die Wahlphase wieder offen ist."""
    while gs.ferne_wahl is not None:
        wahl = gs.ferne_wahl
        frei = [i for i, c in enumerate(wahl['cards']) if c is not None]
        if not frei:
            gs.commit_ferne_wahl(None)          # nichts mehr da → beenden
            break
        if wahl['phase'] == 'opfer':
            gs.commit_ferne_wahl(rng.choice(frei))
            continue
        if rng.random() < FERNE_GIER:
            gs.commit_ferne_wahl(rng.choice(frei))
        else:
            gs.commit_ferne_wahl(None)          # Leertaste = fertig
            break


def _hat_gutes_edukt(info):
    """Trägt diese Wahlhälfte Verdacht oder Kontakt in ihrem Edukt?"""
    for eintrag in (info or {}).get('edukt', []) or []:
        res = eintrag[0]
        namen = res if isinstance(res, tuple) else (res,)
        if any(r in _GUTE_EDUKTE for r in namen):
            return True
    return False


def waehle_choices(gs, rng):
    """ct_choice-Karten auflösen – mit Vorliebe für Verdacht/Kontakt im Edukt."""
    for i, sp in enumerate(gs.slots):
        if sp is None or sp.face_down or sp.card.card_type != CT_CHOICE:
            continue
        oben  = _hat_gutes_edukt(getattr(sp.card, 'choice_top', None))
        unten = _hat_gutes_edukt(getattr(sp.card, 'choice_bottom', None))
        if oben == unten:                       # beide oder keine → Münzwurf
            half = rng.choice(('top', 'bottom'))
        else:
            bevorzugt = 'top' if oben else 'bottom'
            anders    = 'bottom' if oben else 'top'
            half = bevorzugt if rng.random() < CHOICE_EDUKT_BIAS else anders
        gs.click_choice_half(i, half)


def kombi_vollstaendig_greifbar(gs, i):
    """Darf der Affe Slot i anklicken, ohne sich festzufahren?

    Nein, wenn dort ein EINSAMES Kombi-Mitglied liegt („Die Druckerei steht
    bereit" ohne „Das Netzwerk steht bereit"). Solche Karten kosten nichts, sind
    also immer anklickbar – aber commit_turn verweigert den Zug, solange die
    Gruppe unvollständig ist (es flackert nur die Kombi-Warnung). Der Affe würde
    die Karte in jedem Zug neu wählen, jeder Commit schlüge fehl, und die Partie
    stünde bis zur Zugreißleine still.

    Gezählt werden nur offene Karten in den zwölf Spielslots: die Speicherslots
    rührt dieser Affe nicht an, ein Gegenstück von dort könnte er also gar nicht
    dazuwählen."""
    card = gs.slots[i].card
    gid  = getattr(card, 'kombi', None)
    if gid is None:
        return True
    offen = {getattr(sp.card, 'kombi_member', None)
             for sp in gs.slots if sp is not None and not sp.face_down}
    return set(KOMBI_GROUPS[gid]['members']) <= offen


def loese_kombi_sackgasse(gs):
    """Notbremse nach dem Commit: bleibt eine unvollständige Kombi-Gruppe in der
    Auswahl liegen, hat commit_turn den Zug verweigert (er flackert nur die
    Warnung). Ohne Auflösen probierte der Affe im nächsten Durchlauf exakt
    dasselbe – bis zur Zugreißleine. Ein wartender Kostenvoranschlag ist etwas
    anderes: der lässt die Auswahl absichtlich stehen und wird gleich bedient."""
    if gs.pending_dual is not None:
        return
    while gs.selection and gs._incomplete_kombi_groups():
        gs.undo_last()


def klicke_alles(gs, rng):
    """Erst alle bezahlbaren Gefahren, dann zufällig weiter, bis nichts mehr geht.

    Ob eine Karte klickbar ist, entscheidet click_slot selbst (es prüft
    Bezahlbarkeit inklusive der schon getroffenen Auswahl). Wir erkennen den
    Erfolg daran, dass die Auswahl gewachsen ist."""
    def versuche(reihenfolge):
        erfolg = False
        for i in reihenfolge:
            vorher = len(gs.selection)
            gs.click_slot(i)
            if len(gs.selection) > vorher:
                erfolg = True
                while overlays(gs, rng):
                    pass
        return erfolg

    gefahren = [i for i, sp in enumerate(gs.slots)
                if sp is not None and not sp.face_down
                and sp.card.card_type == CT_DANGER
                and not getattr(sp.card, 'passiv', False)]
    versuche(gefahren)

    for _ in range(SLOT_COUNT):
        rest = [i for i, sp in enumerate(gs.slots)
                if sp is not None and not sp.face_down
                and not getattr(sp.card, 'passiv', False)
                and kombi_vollstaendig_greifbar(gs, i)
                and not any(e.get('kind') == 'slot' and e.get('idx') == i
                            for e in gs.selection)]
        if not rest:
            break
        rng.shuffle(rest)
        if not versuche(rest):
            break


def _seed(char_id, k):
    """Reproduzierbarer Startwert. NICHT hash(): Pythons String-Hash ist pro
    Prozess zufällig gesalzen (PYTHONHASHSEED), zwei Läufe hätten sonst
    verschiedene Partien gespielt und wären nicht mehr vergleichbar."""
    return zlib.crc32(f"{char_id}#{k}".encode('utf-8'))


def eine_partie(char, seed):
    rng = random.Random(seed)
    random.seed(seed)                 # gamestate benutzt das globale random
    gs = GameState(character=char)
    settle(gs)
    commits = 0
    while commits < MAX_COMMITS:
        if gs.game_over or gs.game_won:
            break
        if overlays(gs, rng):
            settle(gs); continue
        if gs.is_animating() or gs.is_shuffling() or gs.flying_cards:
            gs.tick(0.05); continue
        if len(gs.draw_pile) + len(gs.discard_pile) > DECK_LIMIT:
            return ('abbruch_deck', gs.turn_no, 0)

        # Abreise: starten bzw. abschließen
        if gs.abreise_mode == 'ready':
            gs.click_abreisen_button()
            if overlays(gs, rng):
                settle(gs)
            continue
        if (gs.abreise_mode is None
                and gs.resources.get('reliquie', 0) >= ABREISE_AB
                and gs.can_start_abreise()):
            gs.click_abreise_button()
            if overlays(gs, rng):
                settle(gs)
            continue

        waehle_choices(gs, rng)
        klicke_alles(gs, rng)
        gs.commit_turn()
        gs.do_pack_step()
        loese_kombi_sackgasse(gs)
        commits += 1
        settle(gs)

    if gs.game_won:
        return ('sieg', gs.turn_no, gs.win_score)
    if gs.game_over:
        return ('tod', gs.turn_no, 0)
    return ('abbruch_zuege', gs.turn_no, 0)


def einer(char_id, n):
    """Ein Charakter, maschinenlesbare Ausgabe – für den Parallelbetrieb."""
    char = next(c for c in CHARACTERS if c['id'] == char_id)
    z = Counter()
    punkte, zuege, tod_zuege = [], [], []
    for k in range(n):
        art, turn, score = eine_partie(char, _seed(char['id'], k))
        z[art] += 1
        zuege.append(turn)
        if art == 'sieg':
            punkte.append(score)
            if score >= 5:
                z['sieg5'] += 1
        elif art == 'tod':
            tod_zuege.append(turn)
    m_pkt = sum(punkte) / len(punkte) if punkte else 0.0
    m_zug = sum(zuege) / len(zuege) if zuege else 0.0
    m_tod = sum(tod_zuege) / len(tod_zuege) if tod_zuege else 0.0
    print("ERG\t" + "\t".join(str(x) for x in [
        char['name'], n, z['sieg'], z['sieg5'], z['tod'],
        z['abbruch_zuege'], z['abbruch_deck'],
        f"{m_pkt:.2f}", f"{m_zug:.1f}", f"{m_tod:.1f}",
    ]), flush=True)


def main():
    global ABREISE_AB
    argv = list(sys.argv[1:])
    if '--ab' in argv:
        k = argv.index('--ab')
        ABREISE_AB = int(argv[k + 1])
        del argv[k:k + 2]
    if len(argv) > 1 and argv[0] == '--char':
        einer(argv[1], int(argv[2]) if len(argv) > 2 else 1000)
        return
    sys.argv = [sys.argv[0]] + argv
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    chars = [c for c in CHARACTERS if not c.get('hidden')]
    print(f"Samhain · {n} Affen je Charakter · Abreise ab {ABREISE_AB} Reliquien\n")
    kopf = (f"{'Charakter':<18}{'Siege':>7}{'≥5 Pkt':>8}{'Tode':>7}"
            f"{'Abbr.':>7}{'ØPunkte':>9}{'ØZüge':>7}{'ØZüge†':>8}")
    print(kopf); print('─' * len(kopf))
    ergebnis = {}
    for char in chars:
        t0 = time.time()
        zaehler = Counter()
        punkte, zuege, tod_zuege = [], [], []
        for k in range(n):
            art, turn, score = eine_partie(char, _seed(char['id'], k))
            zaehler[art] += 1
            zuege.append(turn)
            if art == 'sieg':
                punkte.append(score)
                if score >= 5:
                    zaehler['sieg5'] += 1
            elif art == 'tod':
                tod_zuege.append(turn)
        siege  = zaehler['sieg']
        m_pkt  = sum(punkte) / len(punkte) if punkte else 0.0
        m_zug  = sum(zuege) / len(zuege) if zuege else 0.0
        m_tod  = sum(tod_zuege) / len(tod_zuege) if tod_zuege else 0.0
        ergebnis[char['name']] = (siege, zaehler['sieg5'], zaehler['tod'], m_pkt)
        print(f"{char['name']:<18}{siege:>7}{zaehler['sieg5']:>8}{zaehler['tod']:>7}"
              f"{zaehler['abbruch_deck'] + zaehler['abbruch_zuege']:>7}"
              f"{m_pkt:>9.1f}{m_zug:>7.0f}{m_tod:>8.0f}"
              f"   ({time.time()-t0:.0f}s)")
    print()
    rang = sorted(ergebnis.items(), key=lambda kv: -kv[1][1])
    print("Rangliste nach Siegen mit ≥5 Punkten:")
    for i, (name, (s, s5, t, p)) in enumerate(rang, 1):
        print(f"  {i}. {name:<18} {s5:>4} / {n}   ({100*s5/n:.1f} %)")


if __name__ == '__main__':
    main()
