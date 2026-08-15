"""Edge-Prüfung für die TESTVERSION-Overrides (carddata_test.OPTION_OVERRIDES …).

Rechnet pro Override die Edge (Summe positiver / Summe negativer Effekte) nach der
TESTVERSION-Doktrin und meldet Ausreißer. Kein Spielcode – reines Prüfwerkzeug.

Doktrin:  geld 1, vorrat 0,65, kultist 1,5, wissen 4, reliquie 5, kontakt 3,
          verdacht ±1 (Gewinn negativ, Entfernen positiv).
          Edukt recyc=True ×0,30 ; Produkt recyc=True ×0,50 ; Produkt 'inf' ×2,2.
          Edukt recyc='req' (Voraussetzung, Mittellinie): n^1,3 × Wert × 0,40.
          ZÜGE (Flag zuege_N): 0,40 × 1,3^N für N GANZE Züge – exponentiell,
          also fast gratis bei ein paar Zügen und erst bei langen Karten teuer.
          Gefahrenstufe: +1 Level = −8 (Strafe), −1 Level = +8 (Vorteil).
          Ziel-Edge 1,20 (Band 1,05–1,35) ; Blutmond 1,40 (Band 1,25–1,55).
          Reliquien-KAUF (einfache Option, reliquie nur im Produkt) darf nah/unter 1.

Dieses Werkzeug rechnet die Zugkosten NICHT mit – es prüft nur die
TESTVERSION-Overrides, und die tragen keine zuege_-Flags. Die betroffenen
Karten (fünf in BASE_OPTION_DATA plus die sechs Berufe) sind in carddata
einzeln durchgerechnet kommentiert.

Start:  python _dev/_edge_check.py
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
config.TESTVERSION = True
import carddata
from carddata_test import OPTION_OVERRIDES, GOD_OVERRIDES, INSERT_OVERRIDES, SPECIAL_OVERRIDES

VAL = {'geld': 1, 'vorrat': 0.65, 'kultist': 1.5, 'wissen': 4,
       'reliquie': 5, 'kontakt': 3, 'verdacht': 1}


def _rval(r):
    if isinstance(r, tuple):
        return sum(VAL[x] for x in r) / len(r)
    return VAL[r]


def edge(inputs, outputs):
    """(edge, pos, neg, hat_reliquie_im_produkt). edge=None wenn einseitig."""
    pos = neg = 0.0
    rel_out = False
    for r, n, rc in inputs:
        if r == 'verdacht':
            pos += n                      # Verdacht entfernen = positiv
        else:
            if rc == 'req':
                # Voraussetzung: kein Preis, sondern eine Schwelle. Überlinear,
                # weil das Wissenseinkommen gedeckelt ist und das Zeitfenster
                # der Nutzbarkeit mit der Höhe schrumpft (s. carddata-Kopf).
                v = (n ** 1.3) * _rval(r) * 0.40
                neg += v
                continue
            v = _rval(r) * n
            if rc is True:
                v *= 0.30
            neg += v
    for r, n, rc in outputs:
        if r == 'verdacht':
            neg += n                      # Verdacht gewinnen = negativ
        else:
            if r == 'reliquie':
                rel_out = True
            base = _rval(r)
            if rc == 'inf':
                v = base * 2.2 * n
            elif rc is True:
                v = base * 0.5 * n
            else:
                v = base * n
            pos += v
    if pos == 0 or neg == 0:
        return None, pos, neg, rel_out
    return pos / neg, pos, neg, rel_out


def _base_of(name):
    for d in carddata.BASE_OPTION_DATA:
        if d[0] == name:
            return d
    return None


def _danger_value(name):
    """Wert der danger_mods (8. Tupelelement): +1 Level = −8 (Strafe, neg),
    −1 Level = +8 (Vorteil, pos). Gibt (pos_add, neg_add)."""
    d = _base_of(name)
    mods = d[7] if d and len(d) > 7 else []
    pos = neg = 0.0
    for entry in mods or []:
        # entry kann (res, delta) oder ein Verb-Tupel sein; nur (res, int) zählt
        if isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[1], int):
            delta = entry[1]
            if delta > 0:
                neg += 8 * delta
            else:
                pos += 8 * (-delta)
    return pos, neg


def check_options():
    print("== OPTION_OVERRIDES ==")
    warn = 0
    for name, (ins, outs) in sorted(OPTION_OVERRIDES.items()):
        base = _base_of(name)
        flags = base[5] if base and len(base) > 5 else set()
        extra = base[3] if base and len(base) > 3 else None
        blut = 'benötigt_blutmond' in flags
        # Mechanik-Karten (gierig/operation/ritual/boost) tragen ihren Wert nicht
        # in der Trade-Edge → nur Kosten halbiert, keine Bandprüfung.
        mechanik = bool(flags & {'gierig', 'operation', 'ritual'}) or extra is not None
        e, pos, neg, rel = edge(ins, outs)
        dpos, dneg = _danger_value(name)
        pos += dpos
        neg += dneg
        if mechanik or pos == 0 or neg == 0:
            print(f"  [Mechanik ] {name:34s} pos={pos:5.2f} neg={neg:5.2f}")
            continue
        e = pos / neg
        lo, hi = (1.25, 1.55) if blut else (1.05, 1.35)
        # Reliquien-Kauf darf nah/unter 1 (teuer)
        ok = lo <= e <= hi or (rel and not blut and 0.80 <= e < lo)
        tag = "ok  " if ok else "WARN"
        if not ok:
            warn += 1
        bt = " [Blutmond]" if blut else (" [Rel-Kauf]" if rel else "")
        print(f"  [{tag}] {name:34s} edge={e:4.2f}{bt}")
    print(f"  → {warn} Ausreißer")


if __name__ == '__main__':
    check_options()
