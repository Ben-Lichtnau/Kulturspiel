"""TESTVERSION-Overrides (nur aktiv, wenn config.TESTVERSION = True).

EINZIGE Datenquelle für die alternative Spielfassung. Enthält ausschließlich
*Deltas* gegenüber carddata.py – keine Vollkopie. Karten, die hier NICHT
auftauchen, laufen unverändert mit ihren Originalwerten.

Wert-Overrides (Edukt/Produkt) je Kartenart, Schlüssel:
    OPTION_OVERRIDES   – Basisoption        : name (data[0])      → (inputs, outputs)
    GOD_OVERRIDES      – Gottesoption        : res                → (base_inputs, base_extras)
                         (Level-Skalierung + Reliquien-Logik bleiben in make_divine_option_card)
    INSERT_OVERRIDES   – Insert-Karte        : key                → (inputs, outputs)
    SPECIAL_OVERRIDES  – Spezialkarte        : key                → (inputs, outputs)

inputs/outputs sind Listen wie in carddata: [(res, anzahl, recyc), …];
res darf ein Doppelressourcen-Tupel ('res1','res2') sein.

ENTFERNEN – Karten, die in der TESTVERSION gar nicht ins Deck kommen
            (Basisoptions-Namen bzw. Insert/Special-Keys).

Balancing-Doktrin der TESTVERSION (siehe Header carddata.py, hier abweichend):
    kontakt = 3   (statt 2) ;   reliquie = 5   (bis 5,5 bei Edge-Not)
    Einfache Optionen/Paare ~50 % kleiner ; Edge-Ziel ≈ 1,20 (Band 1,05–1,35) ;
    Reliquien-KAUF darf bei einfachen Optionen nah/knapp unter Edge 1 liegen.
    Großoptionen, Blutmond, Verdacht-Großtilgung, Mechanik-Karten: Originalwerte.
"""

# ── Wert-Overrides (Edukt/Produkt halbiert, Edge ~1,20; Prüfung: _dev/_edge_check.py) ──
OPTION_OVERRIDES = {
    # ── Saubere 1:1-Tauschpaare (Kauf-der-chunky-Ressource ≈1,0 ; Verkauf ≈1,3) ──
    'Großeinkauf':        ([('geld', 2, False)],   [('vorrat', 4, False)]),   # 1.30
    'Marktstand':         ([('vorrat', 4, False)], [('geld', 3, False)]),     # 1.15
    'Söldner anheuern':   ([('geld', 3, False)],   [('kultist', 2, False)]),  # 1.00
    'Beitragserhöhung':   ([('kultist', 2, False)],[('geld', 4, False)]),     # 1.33
    'Buchmesse':          ([('geld', 3, False)],   [('wissen', 2, False)]),   # 1.00
    'Manuskripthandel':   ([('wissen', 2, False)], [('geld', 4, False)]),     # 1.33
    'Locktaktik':         ([('vorrat', 4, False)], [('kultist', 2, False)]),  # 1.15
    'Plünderung':         ([('kultist', 1, False)],[('vorrat', 3, False)]),   # 1.30
    'Kräuterkunde':       ([('vorrat', 4, False)], [('wissen', 2, False)]),   # 1.15
    'Präzisionszugriff':  ([('wissen', 1, False)], [('vorrat', 3, False)]),   # 1.30
    'Kreuzfragen':        ([('kultist', 3, False)],[('wissen', 4, False)]),   # 1.33
    'Fanatiker ausbilden':([('wissen', 2, False)], [('kultist', 2, False)]),  # 1.00

    # ── Reliquien-Paare (Kauf nah/unter 1 – teuer; Verkauf ≈1,2 ; reliquie unteilbar) ──
    'Antiquitätenkauf':   ([('geld', 5, False)],   [('reliquie', 1, False)]), # 1.00
    'Verkauf ans Museum': ([('reliquie', 1, False)],[('geld', 6, False)]),    # 1.20
    'Grabungsexpedition': ([('vorrat', 8, False)], [('reliquie', 1, False)]), # 0.96
    'Reliquie einschmelzen':([('reliquie', 1, False)],[('vorrat', 9, False)]),# 1.17
    'Kultopfer':          ([('kultist', 3, False)],[('reliquie', 1, False)]), # 1.11
    'Reliquie verteilen': ([('reliquie', 1, False)],[('kultist', 4, False)]), # 1.20
    'Okkulte Forschung':  ([('wissen', 3, False)], [('reliquie', 1, False)]), # 1.11
    'Artefaktanalyse':    ([('reliquie', 1, False)],[('wissen', 4, False)]),  # 1.20

    # ── Verdacht-Paare (Gewinn-Seite vs. Entfern-Seite, Verdacht-Regel) ──
    'Bankraub':           ([], [('geld', 4, False), ('verdacht', 3, False)]),       # 1.33
    'Bestechung':         ([('geld', 3, False), ('verdacht', 4, False)], []),       # 1.33
    'Wilderei':           ([], [('vorrat', 4, False), ('verdacht', 2, False)]),     # 1.30
    'Rückzug':            ([('vorrat', 4, False), ('verdacht', 3, False)], []),     # 1.15
    'Straßenpredigt':     ([], [('kultist', 2, False), ('verdacht', 3, False)]),    # 1.00
    'Abtauchen':          ([('kultist', 1, False), ('verdacht', 2, False)], []),    # 1.33
    'Geheimstudie':       ([], [('wissen', 2, False), ('verdacht', 3, False)]),     # 1.00
    'Spuren verwischen':  ([('wissen', 1, False), ('verdacht', 2, False)], []),     # 1.33
    'Verbotene Zeremonie':([], [('reliquie', 1, False), ('verdacht', 4, False)]),   # 1.25
    'Reliquie verstecken':([('reliquie', 1, False), ('verdacht', 6, False)], []),   # 1.20

    # ── Kontakt-SENKEN (kontakt=3; Ausgeben des knappen Kontakts lohnt sich) ──
    'Netzwerk liquidieren':   ([('kontakt', 1, False)], [('geld', 4, False)]),      # 1.33
    'Warenumleitung':         ([('kontakt', 1, False)], [('vorrat', 6, False)]),    # 1.30
    'Auftragsrekrutierung':   ([('kontakt', 1, False)], [('kultist', 3, False)]),   # 1.50 (Kontakt knapp → großzügig)
    'Informantentum':         ([('kontakt', 1, False)], [('wissen', 3, False)]),    # 1.50 (Kontakt knapp → großzügig)
    'Antiquitätenhändler':    ([('kontakt', 2, False)], [('reliquie', 1, False)]),  # 0.83 (Rel-Kauf)
    'Beziehungen spielen lassen':([('kontakt', 1, False), ('verdacht', 4, False)], []), # 1.33

    # ── ∞-Karten ([X]→[∞-X]; ×2,2-Bewertung, langsame Realisierung) ──
    'Investment':         ([('geld', 4, False)],    [('geld', 2, 'inf')]),    # 1.10
    'Anhängerschaft':     ([('kultist', 4, False)], [('kultist', 2, 'inf')]), # 1.10
    'Bauernhof':          ([('vorrat', 4, False)],  [('vorrat', 2, 'inf')]),  # 1.10
    'Bibliothek':         ([('wissen', 4, False)],  [('wissen', 2, 'inf')]),  # 1.10
    'Netzwerk':           ([('kontakt', 4, False)], [('kontakt', 2, 'inf')]), # 1.10

}

GOD_OVERRIDES = {
    # 'geld': ([('geld', 2)], []),
}

INSERT_OVERRIDES = {
    # 'key': ([...], [...]),
}

SPECIAL_OVERRIDES = {
    # 'key': ([...], [...]),
}

# ── Karten, die in der TESTVERSION nicht ins Deck kommen ─────────────────────
#   Basisoptions-Namen (BASE_OPTION_DATA) und Insert/Special-Keys.
ENTFERNEN = {
    # Sondermechanik-Karten mit Start-Mehrfach-Uses (kollidieren mit scalable)
    'Geheimbund',
    # Richtungs-Umkehrung wird durch den Switch-Pfeil auf Basisoptionen ersetzt
    'Umkehrung der Verhältnisse',
    # Die 6 Kontakt-QUELLEN (Kontakt ist jetzt rein passiv über scalable)
    'Kontaktpflege', 'Vorräte teilen', 'Vernetzung',
    'Informationsbörse', 'Sammlerverbund', 'Werbung im Rathaus',
}


def check_overrides():
    """Dev-Hinweise beim Start (nur TESTVERSION). Warnt vor Tippfehlern in den
    Override-Schlüsseln und listet auf, welche Basisoptionen noch KEIN Override
    haben – damit man beim Hand-Tunen sieht, was offen ist. Reiner stdout-Print,
    keine Spielwirkung."""
    from carddata import BASE_OPTION_DATA, INSERT_CARD_DATA, SPECIAL_CARD_DATA, GOD_OPTION_BASES

    base_names   = {d[0] for d in BASE_OPTION_DATA}
    insert_keys  = set(INSERT_CARD_DATA)
    special_keys = set(SPECIAL_CARD_DATA)
    god_keys     = set(GOD_OPTION_BASES)

    def _unknown(label, keys, valid):
        bad = [k for k in keys if k not in valid]
        if bad:
            print(f"[TESTVERSION] WARNUNG: {label}-Override-Schlüssel ohne Karte: {bad}")

    _unknown('OPTION',  OPTION_OVERRIDES,  base_names)
    _unknown('GOD',     GOD_OVERRIDES,     god_keys)
    _unknown('INSERT',  INSERT_OVERRIDES,  insert_keys)
    _unknown('SPECIAL', SPECIAL_OVERRIDES, special_keys)
    _unknown('ENTFERNEN', ENTFERNEN, base_names | insert_keys | special_keys)

    offen = sorted(base_names - set(OPTION_OVERRIDES) - ENTFERNEN)
    if offen:
        print(f"[TESTVERSION] {len(offen)} Basisoption(en) noch ohne Wert-Override: {offen}")
