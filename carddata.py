"""Kartendaten: Optionen, Gottesoptionen, Spezialreliquien, Gefahren, einfügbare Karten."""

# ─────────────────────────────────────────────────────────────────────────────
# RESSOURCENWERTE  (für Balancierung aller Optionen)
#
#   geld = 1      vorrat = 0.65   kultist = 1.5
#   wissen = 1.5  reliquie = 5    kontakt = 2
#   verdacht = –1  (Negativressource: Gain ist schlecht, Entfernen ist gut)
#
#   Erleuchtung beschwören (Insert):        +2
#   Erleuchtung + Karte entfernen (Insert): +5
#   Rächer der Götter beschwören (Insert):  –5
#   Gefahr ins Deck einfügen:               –5  (Bestrafung für den Spieler)
#
#   Gefahren-LEVEL ändern (danger_mods, Produktseite):
#     –1 Level (reduzieren/bannen):  +8  pro Level   (starker Spielervorteil)
#     +1 Level (erhöhen/anfachen):   –8  pro Level   (Bestrafung)
#   Dieselbe ±8/Level-Bewertung gilt für STARTGEFAHREN bei der
#   Charakter-Stärke-Bilanz (Zielsumme je Charakter ≈ 6).
#
# EDGE-FORMEL:
#   (Summe aller positiven Effekte) / (Summe aller negativen Effekte) ≈ 1.10
#
#   Positive Effekte: gewonnene Ressourcen (nach obigen Werten),
#                     entfernter Verdacht (+1 pro Verdacht)
#   Negative Effekte: ausgegebene Ressourcen, gewonnener Verdacht (–1 pro Verdacht)
#
# RECYCLING-KORREKTUREN (nur für die Edge-Formel):
#   Edukt  recycelbar → Effektivkosten ×  0,30  (70 % Rabatt, da zurückerhalten)
#   Produkt recycelbar → Effektivwert  ×  0,50  (50 % Abzug, da man auf sie warten muss)
#
# BENÖTIGT_BLUTMOND (Optionen mit Blutmond-Voraussetzung):
#   Edge-Ziel ≈ 1.50 statt ≈ 1.10 – der eingeschränkte Zugang
#   (Blutmond muss im Slot liegen oder per Ritual verlängert sein) rechtfertigt
#   eine höhere Effizienz als normale Karten.
#
# INF-RESSOURCE (Unendlichressource, nur für die Edge-Formel):
#   Eine Inf-Ressource darf AUSSCHLIESSLICH im Produkt vorkommen.
#   Effektivwert = Grundwert der Ressource × 2.2
#   (z. B. inf geld = 1×2.2 = 2,2 ; inf vorrat = 0,65×2.2 = 1,43 ; inf reliquie = 5×2.2 = 11)
#   (Früher ×3 angesetzt; auf ×2.2 gesenkt 2026-06-02 – ∞-Erträge realisieren
#    sich nur langsam übers Deck und werden durch Beschlagnahmung besteuert.)
#
# VERDACHT (Negativressource):
#   Verdacht ist eine Negativressource: Gewinn ist schlecht (kostet 1 Edge),
#   Entfernen ist gut (+1 Edge). Er kann allein auf jeder Seite stehen und
#   tritt manchmal als einziger Eintrag auf Edukt- oder Produktseite auf.
#   Sonderfall Gottesoptionen: Verdacht-Gott hat nur Outputs (leeres Edukt).
#
# DOPPELRESSOURCE (Dual) – generisches System, KI-Hinweis:
#   Statt eines Ressourcennamens steht ein 2-Tupel: (('res1','res2'), anzahl, recyc)
#   Bedeutung:
#     • im EDUKT  → der Spieler zahlt `anzahl` Einheiten, frei aufgeteilt auf
#                   res1/res2 (Overlay erscheint). (Bsp. Rächer, Razzia.)
#     • im PRODUKT → der Spieler erhält `anzahl` Einheiten, frei aufgeteilt auf
#                   res1/res2 (Overlay erscheint, Wahl ist PFLICHT; ESC = alles
#                   auf res1).
#   Dual-Einträge sind beliebig mit normalen Einträgen in derselben Liste
#   stapelbar. Normale Einträge laufen normal; Dual-Einträge werden – Edukt vor
#   Produkt – nacheinander per Overlay aufgelöst.
#   EDGE-Bewertung: NICHT der Mittelwert, sondern der für den Spieler günstigste
#   Fall – er entscheidet ja frei und wird optimieren („Rosinen picken"):
#     • im EDUKT  → anzahl × MINIMUM der beiden Grundwerte
#                   (er zahlt in der billigeren Ressource)
#     • im PRODUKT → anzahl × MAXIMUM der beiden Grundwerte
#                   (er nimmt sich die wertvollere Ressource)
#   Beispiele:
#     (('wissen','kultist'),6) im Edukt  = 6 × min(1,5;1,5) = 9    (gleichwertig)
#     (('geld','vorrat'),4)    im Edukt  = 4 × min(1;0,65)  = 2,6  (nicht 3,3)
#     (('kultist','reliquie'),8) im Edukt = 8 × min(1,5;5)  = 12   (nicht 26)
#     (('kultist','kontakt'),12) im Produkt = 12 × max(1,5;2) = 24 (nicht 21)
#   Die teure Seite eines Duals ist damit kein Preisbestandteil, sondern eine
#   Ausweichoption für den Spieler (Bsp. Großes Sühneopfer: real 12 Kultisten,
#   Reliquien nur als Notnagel, wenn Kultisten fehlen). Wer die teure Ressource
#   wirklich abschöpfen will, darf sie nicht in ein Dual packen.
# ─────────────────────────────────────────────────────────────────────────────

# Optionsformat:
#   (name, inputs, outputs, extra, uses, flags, folgekarten, danger_mods, display_tags)
#   inputs / outputs : [(ressource, anzahl, recyc), ...]
#       ressource      → 'name'  ODER  ('res1','res2') für eine Doppelressource
#       recyc = False  → nichts
#       recyc = True   → Karte landet danach auf dem Ablagestapel
#                        (Symbol: Pfeil → Kartensymbol)
#       recyc = 'inf'  → nur im Produkt: statt direkter Gutschrift wird eine
#                        Unendlichressource auf den Ablagestapel gelegt; sie
#                        wird beim Aufdecken autobenutzt, aber nicht zerstört,
#                        sondern kehrt zurück (1 Ressource/Durchgang).
#                        (Symbol: Recyclingpfeil)
#   extra            : None | 'erleuchtung' | 'erleuchtung_discard' |
#                      'boost_usesN' (N∈int: +N Nutzungen für eine vom Spieler
#                          angeklickte Option, dauerhaft) |
#                      'swap_io' (tauscht Edukt⇄Produkt einer angeklickten
#                          Option, übrige Effekte bleiben)
#   uses             : int  – Nutzungszahl (>1 → Karte bleibt nach Nutzung)
#   flags            : set  – z.B. {'einmalig', 'immer_sichtbar'}
#   folgekarten      : list – Karten, die NACH Nutzung der Karte ins Deck kommen.
#                      Jeder Eintrag:
#                        (card_key, ziel)              – genau eine Folgekarte
#                        ('wahl', [card_key, …], ziel) – Auswahl-Overlay (1 aus N)
#                      ziel ∈ {'ablage', 'nachzieh'}. Mehrere Einträge in der
#                      Liste = mehrere Folgekarten gleichzeitig.
#   danger_mods      : list – [(res, delta), …] (optionales 8. Tupelelement)
#                      ändert beim Anwenden danger_levels[res] um delta.
#                      res='max' → höchste aktive Gefahr. Bestehende
#                      Gefahrenkarte (Zieh-/Ablagestapel) wird inplace durch
#                      eine mit neuem Level ersetzt; nur bei Level→0 ganz
#                      entfernt. Edge: s. Header.
#   display_tags     : dict – {label: tooltip} rein visuelle Chips ohne
#                      Gameplay-Effekt (optionales 9. Tupelelement).

# ── Effekt-Konstruktoren: benannte Verben für folgekarten / danger_mods ───────
#
# Statt kryptischer Positions-Tupel (z. B. ('wahl', [...], 'ablage')) schreibt
# man die Effekte als lesbare Verben. Sie erzeugen GENAU dieselben Tupel, die
# die Dispatcher in gamestate.py (_dispatch_folgekarte_entry, _apply_slot_card)
# und der Renderer verstehen – reine Schreibweise, kein neues Verhalten.
#
# folgekarten:
#   Lege(key, ziel='ablage')   – eine Folgekarte platzieren (ziel: 'ablage' | 'nachziehstapel')
#   Wahl([keys], ziel='ablage')– Auswahl-Overlay: Spieler wählt 1 aus N
#   Entferne(key)              – ALLE Vorkommen der Karte aus dem Spiel entfernen
#   EntferneEins(key)          – genau EIN Vorkommen entfernen
#   WirdZu(key)                – diese Karte verwandelt sich in eine andere
# danger_mods:
#   Gefahr(res, delta)         – Gefahr-Level um delta ändern (res='max' = stärkste)
#   GefahrSetze(res, level)    – Gefahr-Level auf festen Wert setzen
#   GefahrHoch(res, n=1)       – Gefahr n-mal hochstufen (Upgrade-Prozedur)
def Lege(key, ziel='ablage'):       return (key, ziel)
def LegeN(key, n, ziel='ablage'):   return ('legen_n', key, n, ziel)
def Wahl(keys, ziel='ablage'):      return ('wahl', list(keys), ziel)
def Entferne(key):                  return ('entfernt', key)
def EntferneEins(key):              return ('entfernt_einen', key)
def WirdZu(key):                    return ('wird_zu', key)
def Gefahr(res, delta):             return (res, delta)
def GefahrSetze(res, level):        return (res, 'set', level)
def GefahrHoch(res, n=1):           return (res, 'upgrade_n', n)

# Display-Tags für Operationen (label → tooltip-Text, kein Gameplay-Effekt)
_TAG_KIRCHENBAU = {
    'Operation: Kirchenbau':
        'Finanziere, errichte und eröffne eine "Freikirche", entweder auf dem ' 'verschlafenen Land oder direkt in der Stadt vor dem Auge des Gesetzes. Eine ' 'Kirche könnte dir Kultisten einbringen oder aber für ganz andere Zwecke ' 'genutzt werden...',
}
_TAG_TRABANT = {
    'Operation: Ritual des Trabanten':
        'Zwinge den Erdtrabanten zum Halt, um den Einfluss des Blutmondes zu verlängern. '
        'Dies macht dich außerdem stärker, könnte aber in einer Katastrophe enden',
}
_TAG_WAECHTER = {
    'Operation: Ritual des Wächters':
        'Erwecke einen steinernen Wächter, der über deinen Leib wacht. ',
}
_TAG_SPIEGEL = {
    'Operation: Ritual des Schwarzen Spiegels':
        'Erschaffe einen magischen Spiegel, der die Verstärkung von Gefahren '
         'umdreht. Dies wird die Götter erzürnen.',
}
_TAG_KETTEN = {
    'Operation: Ritual der Ketten':
        'Lege die todbringenden Rächer der Götter in Ketten und nutze sie als Schutzschild oder als Quelle von Reliquien. Benötigt KEINEN Blutmond.',
}
_TAG_LANGE_HAND = {
    'Operation: Ritual der Langen Hand':
        'Lege einen bindenden Schwur über Optionen deiner Wahl ab. '
        'Gewählte Optionen musst du zwingend jede Runde nutzen, werden aber 50% günstiger.',
}
_TAG_UNTERGRUNDPRESSE = {
    'Operation: Untergrundpresse':
        'Gründe einen Kellerverlag, indem du sowohl die Druckerei errichtest als auch ' 'ein Verteilnetz aufbaust. Solange du druckst, erhältst du günstig reguläres ' 'Geld- und Kontakteinkommen und durch die Bekanntheit mehr Kultisten, aber du ' 'wirst auch von den beschlagnahmenden Behörden verfolgt.' ,
}
_TAG_AUFSTAND = {
    'Operation: Großer Aufstand':
        'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und ' 'lenke sie, um sie in eine von 4 Richtungen enden zu lassen. '
        'Du könntest in Arbeiterrevolutionen Kultisten verdienen, deine Ressourcen ' 'trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ' 'ernennen, für ein paar Stunden wenigstens...',
}
_TAG_ASYL = {
    'Operation: Asyl-Netzwerk':
        'Gewähre Asyl und nimm Schutzsuchende einer Art auf – '
        'Hungerleider, neidende Gelehrte, geächtete Adlige oder Querulanten. Diese ' 'Menschen wollen versorgt werden und machen Probleme, falls du das vernachlässigst. '
        'Richtig versorgt können sie dir dafür günstig dauerhaftes ' 'Einkommen in Form von Vorrat, Wissen, Reliquien oder Kontakten geben.',
}
_TAG_ALTE_FREUNDE = {
    'Operation: Alte Freunde aufspüren':
        'Eine Spur quer durch die alten Zeiten. Spüre entweder deine Freunde in der Nähe auf oder aber suche nach alten und mächtigen Kontakten im Ausland. ',
}

BASE_OPTION_DATA = [

    # ── Blutmond – passive Dauerkarte (5× in Weitere Optionen) ──────────────────────
    # Kein Effekt. Wenn sichtbar: schaltet 'benötigt_blutmond'-Optionen frei.
    ('Blutmond',
     [], [],
     None, 1, {'passiv', 'immer_sichtbar', 'liegt_oben','vergänglich'}, []),

    # ══════════════════════════════════════════════════════════════════════════
    # BASIS-PAARE  (je 2 pro Ressourcenpaar, 40 Karten gesamt)
    # Zielwert: Edge ≈ 1.10  (pos. Effekte / neg. Effekte)
    # ══════════════════════════════════════════════════════════════════════════

    # ── GELD ↔ VORRAT ────────────────────────────────────────────────────────
    ('Großeinkauf',
     [('geld', 4, False)], [('vorrat', 7, False)],
     None, 1, set(), []),                              # 4→7×0.65=4.55, edge=1.14

    ('Marktstand',
     [('vorrat', 8, False)], [('geld', 6, False)],
     None, 1, set(), []),                              # 8×0.65=5.2→6, edge=1.15

    # ── GELD ↔ KULTIST ───────────────────────────────────────────────────────
    ('Söldner anheuern',
     [('geld', 4, False)], [('kultist', 3, False)],
     None, 1, set(), []),                              # 4→4.5, edge=1.13

    ('Beitragserhöhung',
     [('kultist', 3, False)], [('geld', 5, False)],
     None, 1, set(), []),                              # 4.5→5, edge=1.11

    # ── GELD ↔ WISSEN ────────────────────────────────────────────────────────
    ('Buchmesse',
     [('geld', 4, False)], [('wissen', 3, False)],
     None, 1, set(), []),                              # 4→4.5, edge=1.13

    ('Manuskripthandel',
     [('wissen', 3, False)], [('geld', 5, False)],
     None, 1, set(), []),                              # 4.5→5, edge=1.11

    # ── GELD ↔ RELIQUIE ──────────────────────────────────────────────────────
    ('Antiquitätenkauf',
     [('geld', 6, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 6 → 1×5=5, edge=0.83 (Kauf teuer; Rundreise m. Verkauf ans Museum=7/6=1.17)

    ('Verkauf ans Museum',
     [('reliquie', 1, False)], [('geld', 7, False)],
     None, 1, set(), []),                              # 5→7, edge=1.40 (Rundreise 7/6=1.17; Geld grob → kein exaktes 1.1)

    # ── GELD ↔ VERDACHT  (Verdacht-Regel: immer dieselbe Seite + leer ggüber)
    ('Bankraub',
     [], [('geld', 7, False), ('verdacht', 7, False)],
     None, 1, set(), []),                              # +7(pos) –7(neg), edge=1.00 (Rundreise m. Bestechung=1.20)

    ('Bestechung',
     [('geld', 5, False), ('verdacht', 5, False)], [],
     None, 1, set(), []),                              # ben=5(Vd weg), cost=5(G), edge=1.00

    # ── GELD ↔ KONTAKT ───────────────────────────────────────────────────────
    ('Kontaktpflege',
     [('geld', 5, False)], [('kontakt', 2, False)],
     None, 1, set(), []),                              # 5 → 2×2=4, edge=0.80 (Kontakt-Quelle bewusst teuer, <1)

    ('Netzwerk liquidieren',
     [('kontakt', 2, False)], [('geld', 5, False)],
     None, 1, set(), []),                              # 2×2=4 → 5, edge=1.25

    # ── VORRAT ↔ KULTIST ─────────────────────────────────────────────────────
    ('Locktaktik',
     [('vorrat', 6, False)], [('kultist', 3, False)],
     None, 1, set(), []),                              # 6×0.65=3.9→4.5, edge=1.15

    ('Plünderung',
     [('kultist', 3, False)], [('vorrat', 8, False)],
     None, 1, set(), []),                              # 4.5→8×0.65=5.2, edge=1.15

    # ── VORRAT ↔ WISSEN ──────────────────────────────────────────────────────
    ('Kräuterkunde',
     [('vorrat', 6, False)], [('wissen', 3, False)],
     None, 1, set(), []),                              # 6×0.65=3.9→4.5, edge=1.15

    ('Präzisionszugriff',
     [('wissen', 3, False)], [('vorrat', 8, False)],
     None, 1, set(), []),                              # 4.5→8×0.65=5.2, edge=1.15

    # ── VORRAT ↔ RELIQUIE ────────────────────────────────────────────────────
    ('Grabungsexpedition',
     [('vorrat', 9, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 9×0.65=5.85 → 5, edge=0.85 (Kauf teuer; Rundreise 10/9=1.11)

    ('Reliquie einschmelzen',
     [('reliquie', 1, False)], [('vorrat', 10, False)],
     None, 1, set(), []),                              # 5→10×0.65=6.5, edge=1.30 (Rundreise 10/9=1.11)

    # ── VORRAT ↔ VERDACHT  (Verdacht-Regel)
    ('Wilderei',
     [], [('vorrat', 6, False), ('verdacht', 4, False)],
     None, 1, set(), []),                              # +6×0.65=3.9(pos) –4(neg), edge=0.98 (Verdacht-Paar → ~1.0)

    ('Rückzug',
     [('vorrat', 8, False), ('verdacht', 5, False)], [],
     None, 1, set(), []),                              # ben=5(Vd weg), cost=8×0.65=5.2(V), edge=0.96 (Verdacht-Paar → ~1.0)

    # ── VORRAT ↔ KONTAKT ─────────────────────────────────────────────────────
    ('Vorräte teilen',
     [('vorrat', 7, False)], [('kontakt', 2, False)],
     None, 1, set(), []),                              # 7×0.65=4.55 → 2×2=4, edge=0.88 (Kontakt-Quelle bewusst teuer, ~0.84)

    ('Warenumleitung',
     [('kontakt', 2, False)], [('vorrat', 7, False)],
     None, 1, set(), []),                              # 4→7×0.65=4.55, edge=1.14

    # ── KULTIST ↔ WISSEN ─────────────────────────────────────────────────────
    ('Kreuzfragen',
     [('kultist', 4, False)], [('wissen', 5, False)],
     None, 1, set(), []),                              # 4×1.5=6 → 5×1.5=7.5, edge=1.25 (Rundreise m. Fanatiker ausbilden=1.25)

    ('Fanatiker ausbilden',
     [('wissen', 3, False)], [('kultist', 3, False)],
     None, 1, set(), []),                              # 3×1.5=4.5 → 3×1.5=4.5, edge=1.00 (Rundreise m. Kreuzfragen=1.33)

    # ── KULTIST ↔ RELIQUIE ───────────────────────────────────────────────────
    ('Kultopfer',
     [('kultist', 4, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 4×1.5=6 → 5, edge=0.83 (Kauf teuer; Rundreise 4/4=1.00, kultist grob)

    ('Reliquie verteilen',
     [('reliquie', 1, False)], [('kultist', 4, False)],
     None, 1, set(), []),                              # 5 → 4×1.5=6, edge=1.20 (Rundreise m. Kultopfer=4/4=1.00)

    # ── KULTIST ↔ VERDACHT  (Verdacht-Regel)
    ('Straßenpredigt',
     [], [('kultist', 2, False), ('verdacht', 3, False)],
     None, 1, set(), []),                              # +2×1.5=3(pos) –3(neg), edge=1.00 (Verdacht-Paar)

    ('Abtauchen',
     [('kultist', 2, False), ('verdacht', 3, False)], [],
     None, 1, set(), []),                              # ben=3(Vd weg), cost=2×1.5=3(K), edge=1.00 (Verdacht-Paar)

    # ── KULTIST ↔ KONTAKT ────────────────────────────────────────────────────
    ('Vernetzung',
     [('kultist', 5, False)], [('kontakt', 3, False)],
     None, 1, set(), []),                              # 5×1.5=7.5 → 3×2=6, edge=0.80 (Kontakt-Quelle bewusst teuer, <1)

    ('Auftragsrekrutierung',
     [('kontakt', 2, False)], [('kultist', 3, False)],
     None, 1, set(), []),                              # 4→4.5, edge=1.13

    # ── WISSEN ↔ RELIQUIE ────────────────────────────────────────────────────
    ('Okkulte Forschung',
     [('wissen', 4, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 4×1.5=6 → 5, edge=0.83 (Kauf teuer; Rundreise 4/4=1.00, wissen grob)

    ('Artefaktanalyse',
     [('reliquie', 1, False)], [('wissen', 4, False)],
     None, 1, set(), []),                              # 5 → 4×1.5=6, edge=1.20 (Rundreise m. Okkulte Forschung=4/4=1.00)

    # ── WISSEN ↔ VERDACHT  (Verdacht-Regel)
    ('Geheimstudie',
     [], [('wissen', 4, False), ('verdacht', 6, False)],
     None, 1, set(), []),                              # +6(pos) –6(neg), edge=1.00 (Rundreise m. Spuren verwischen=1.11)

    ('Spuren verwischen',
     [('wissen', 4, False), ('verdacht', 6, False)], [],
     None, 1, set(), []),                              # ben=6(Vd weg), cost=4×1.5=6(W), edge=1.00 (Verdacht-Paar)

    # ── WISSEN ↔ KONTAKT ─────────────────────────────────────────────────────
    ('Informationsbörse',
     [('wissen', 5, False)], [('kontakt', 3, False)],
     None, 1, set(), []),                              # 5×1.5=7.5 → 3×2=6, edge=0.80 (Kontakt-Quelle bewusst teuer, <1)

    ('Informantentum',
     [('kontakt', 2, False)], [('wissen', 3, False)],
     None, 1, set(), []),                              # 4→4.5, edge=1.13

    # ── RELIQUIE ↔ VERDACHT  (Verdacht-Regel)
    ('Verbotene Zeremonie',
     [], [('reliquie', 1, False), ('verdacht', 5, False)],
     None, 1, set(), []),                              # +5(pos) –5(neg), edge=1.00 (Rundreise m. Reliquie verstecken=1.20)

    ('Reliquie verstecken',
     [('reliquie', 1, False), ('verdacht', 5, False)], [],
     None, 1, set(), []),                              # ben=5(Vd weg), cost=5(R), edge=1.00 (Verdacht-Paar)

    # ── RELIQUIE ↔ KONTAKT ───────────────────────────────────────────────────
    ('Sammlerverbund',
     [('reliquie', 1, False)], [('kontakt', 2, False)],
     None, 1, set(), []),                              # 5 → 2×2=4, edge=0.80 (Reliquie unteilbar → Kontakt-Ertrag gesenkt statt Edukt erhöht)

    ('Antiquitätenhändler',
     [('kontakt', 3, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 3×2=6 → 5, edge=0.83 (Rundreise m. Sammlerverbund=1.00)

    # ── KONTAKT ↔ VERDACHT  (Verdacht-Regel)
    ('Werbung im Rathaus',
     [], [('kontakt', 2, False), ('verdacht', 5, False)],
     None, 1, set(), []),                              # +2×2=4(pos) –5(neg), edge=0.80 (kein Edukt → Kontakt-Ertrag gesenkt, <1)

    ('Beziehungen spielen lassen',
     [('kontakt', 3, False), ('verdacht', 6, False)], [],
     None, 1, set(), []),                              # ben=6(Vd weg), cost=3×2=6(K), edge=1.00

    # ── Investiere in einen Kirchenbau  (3 Stufen, 4 Pfade) ──────────────────
    #   S1 Investition  [geld10]→[]
    #   S2a Stadtzentrum [geld3]→[verdacht5]   (→ 3a/3b)
    #   S2b Land         [geld1]→[]            (→ 3c/3d)
    #   S3a Großgemeinde []→[inf-kultist×14, inf-verdacht×4]
    #   S3b Brand        [kultist1]→[verdacht10] + alle Gefahren→Lv1 + 1 Rächer entfernen
    #   S3c Dorfgemeinde []→[inf-kultist×7]
    #   S3d Schmugglerring [kontakt3]→[inf-kontakt×9] + Rächer
    #
    #   KETTEN-EDGE (inf ×2.2, Rächer −5; Ziel 1.4²=1.96 pro Pfad):
    #     Stadt→3a:  14×1.5×2.2=46.2 / 26.8 ≈ 1.72   (verdacht∞ drückt runter)
    #     Land→3c:   7×1.5×2.2=23.1 / 11 ≈ 2.10
    #     Land→3d:   9×2×2.2=39.6 / 22 ≈ 1.80    (3b = Gefahren-Reset, Utility)
    ('Investiere in einen Kirchenbau',
     [('geld', 10, False)], [],
     None, 1, {'operation'},
     [Wahl(['kirche_2a', 'kirche_2b'])], [], _TAG_KIRCHENBAU, 1),

    # ── Ein Ritual vorbereiten  (Startpunkt – wählt unter allen Ritual-Operationen) ──
    #   Kostenlos und NICHT einmalig: disposition = bleibend, die Karte kehrt nach
    #   jeder Nutzung in den Umlauf zurück. Zusammen mit den 2 Kopien in Weitere
    #   Optionen (siehe GameState.__init__) sind beliebig viele Ritualstarts
    #   möglich – auch mehrfach dasselbe Ritual. Das ist so gewollt.
    #   Flag 'erstellt_rituale' zeigt Tooltip.
    #   Kein 'operation'-Flag: ist selbst keine Operation, startet nur eine.
    ('Ein Ritual vorbereiten',
     [], [],
     None, 1, {'erstellt_rituale'},
     [Wahl(['ritual_lange_hand', 'ritual_ketten', 'ritual_trabant',
            'ritual_waechter', 'ritual_spiegel'], ziel='nachzieh')], [],
     {}, None),

    # ── Operation: Untergrundpresse  (3 Stufen · AND-Fork: beide Äste) ──────────
    #   S1 Kellerverlag gründen [(geld|kontakt)×5]→[]
    #   S2 AND  Druckerei einrichten [geld5]  +  Verteilungsnetzwerk [kontakt3]
    #   S3 je   Druckerei steht bereit / Netzwerk steht bereit (Im Umlauf, Abnutzung)
    #      → beide einlösen: Beschlagnahmung + Wir kopieren und verbreiten
    ('Kellerverlag gründen',
     [(('geld', 'kontakt'), 5, False)], [],
     None, 1, {'operation'},
     [Lege('kellerverlag_druckerei'), Lege('kellerverlag_netz')], [],
     _TAG_UNTERGRUNDPRESSE, 1),

    # ── Operation: Großer Aufstand  (3 Stufen · linear → 4-Wege-Fächer) ───────
    #   S1 Unruhen anstiften []→[verdacht5]                            kost –
    #   S2 Eskalation [tödliche Gefahr] + Verletzung×2
    #   S3 OR  Rote Diktatur / Bauernaufstand / Bürgerkrieg / Staatsstreich
    ('Unruhen anstiften',
     [], [('verdacht', 5, False)],
     None, 1, {'operation'},
     [Lege('aufstand_eskalation')],
     [], _TAG_AUFSTAND, 1),

    # ── Operation: Asyl-Netzwerk  (Wurzel → Wahl 1 von 4 Aufnahme-Knoten) ──────
    #   S1 Asyl gewähren  []→[]  (kostenlos)  → Wahl 1 von 4 Mittelknoten
    #   S2 je Mittelknoten: uses=10, kostenlos, kein Produkt (Querulant: 1 Verdacht),
    #      jede Nutzung stuft die zugehörige statische Gefahr +1 (bis Max 10).
    ('Asyl gewähren',
     [], [],
     None, 1, {'operation'},
     [Wahl(['asyl_fluechtlinge', 'asyl_gelehrte',
            'asyl_adlige', 'asyl_querulanten'])],
     [], _TAG_ASYL, 1),

    # ══════════════════════════════════════════════════════════════════════════
    # SONDERMECHANIK-KARTEN  (uses>1, Recyc-Fokus, Verdacht-Regel)
    # ══════════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════
    # GROSSTATEN  – sehr hohe Eduktkosten, dafür bewusst HÖHERE Edge (≈1.20–1.30)
    # Schwer zu benutzen (man muss viel horten), aber überdurchschnittlich stark.
    # ══════════════════════════════════════════════════════════════════════════

    # Fackelzug zum Rathaus: epische Karte (Konzept beibehalten, teuer+stark)
    ('Fackelzug zum Rathaus',
     [('kultist', 6, False), ('reliquie', 1, False)], [('kontakt', 10, False)],
     None, 1, set(), []),                              # Kontakt +25% (10→13): Großplay-Kontakt großzügig

    # Speisung der Fünfzehn: Vorräte und Mittel in neue Kultisten umwandeln
    ('Speisung der Fünfzehn',
     [('vorrat', 10, False), ('geld', 10, False)], [('kultist', 15, False)],
     None, 1, {'benötigt_blutmond'}, []),              # 12×0.65+7=14.8 → 15×1.5=22.5, edge=1.52

    # ── GROSSTATEN MIT VERDACHT  (sehr hoher Verdacht-Einsatz, Verdacht-Regel:
    #    3 Einträge auf der vollen Seite → nicht „einfach", Weitere-Pool) ──────

    # Auferweckung der Namenlosen: die Schwelle (3 Reliquien + Blutmond) ist
    # bewusst hoch – das soll keine Karte sein, die einen aus der Patsche holt.
    # Nach der Nutzung ist der Friedhof leergeräumt: WirdZu('leerer_friedhof').
    ('Auferweckung der Namenlosen',
     [('reliquie', 3, False)], [('kultist', 25, False), ('verdacht', 10, False)],
     None, 1, {'benötigt_blutmond'}, [WirdZu('leerer_friedhof')]),
                                                       # 24×1.5=36 → 15+9=24, edge=1.50

    # Schwarze Prozession: öffentlicher Aufzug – viele Kontakte, viel Verdacht
    ('Schwarze Prozession',
     [], [('kontakt', 10, False), ('kultist', 8, False), ('verdacht', 20, False)],
     None, 1, {'benötigt_blutmond'}, []),              # Kontakt +25% (10→13): Großplay-Kontakt großzügig

    # ══════════════════════════════════════════════════════════════════════════
    # GEFAHREN-MANIPULATION  (danger_mods: –1 Level = +8 ; +1 Level = –8)
    # ══════════════════════════════════════════════════════════════════════════

    # Großes Sühneopfer: bannt die höchste aktive Ressourcengefahr um 1 Level
    ('Großes Sühneopfer',
     [(('kultist', 'reliquie'), 8, False)], [],
     None, 1, {'gierig', 'benötigt_blutmond'}, [], [('max_res', -1)]),

    # Polizeihauptmann bestechen: Reliquie → Verdacht-Gefahr (Razzia) -1
    # Flag 'gierig' (allgemein): bei jeder Nutzung steigt JEDE Eduktforderung
    # dauerhaft um +1 (Mutation auf dem Ablagestapel, bleibt über Reshuffle
    # erhalten) – funktioniert für jede Ressourcenkombination. Hier: Stufe 1 =
    # 1 Reliquie, danach 2, 3, … Die wachsenden Kosten sind direkt auf der
    # Karte sichtbar; zusätzlich trägt die Karte den Tag „GIERIG" (Hover zeigt
    # die aktuellen Kosten).
    ('Polizeihauptmann bestechen',
     [('reliquie', 1, False)], [],
     None, 1, {'gierig', 'polizei_bedingung'}, [], [('verdacht', -1)]),  # Start 5 → +8, edge=1.6 (steigt je Nutzung Richtung 1.0)

    # Ablenkungsmanöver: lautes Manöver, lockt die Polizei (Verdacht-Gefahr +1).
    # Nur nutzbar, solange die Verdacht-Gefahr < 3 ist (sonst sehen sie es kommen).
    ('Feuer im Ostflügel',
     [('geld', 1, False)], [('reliquie', 3, False), ('kontakt', 6, False)],
     None, 1, {'ablenkung_bedingung'}, [], [('verdacht', +1)]),  # Kontakt +25% (5→6); Sperre bei Verdacht-Gefahr ≥ 3

    # ══════════════════════════════════════════════════════════════════════════
    # EXTRA- UND KREATIVKARTEN  (Sondermechaniken, Spezialeffekte)
    # ══════════════════════════════════════════════════════════════════════════

    # ── UNENDLICHRESSOURCEN  (6×R → 3 Inf-R ; Inf zählt ×2.2 Grundwert → edge≈1.10)
    ('Investment',
     [('geld', 6, False)], [('geld', 3, 'inf')],
     None, 1, set(), []),                              # 6 → 3×1×2.2=6.6, edge=1.10

    ('Anhängerschaft',
     [('kultist', 6, False)], [('kultist', 3, 'inf')],
     None, 1, set(), []),                              # 6×1.5=9 → 3×1.5×2.2=9.9, edge=1.10

    ('Bauernhof',
     [('vorrat', 6, False)], [('vorrat', 3, 'inf')],
     None, 1, set(), []),                              # 6×0.65=3.9 → 3×0.65×2.2=4.29, edge=1.10

    ('Grabungsstätte',
     [('reliquie', 6, False)], [('reliquie', 3, 'inf')],
     None, 1, {'benötigt_blutmond'}, []),              # 30 → 3×5×2.2=33, edge=1.10

    ('Bibliothek',
     [('wissen', 6, False)], [('wissen', 3, 'inf')],
     None, 1, set(), []),                              # 6×1.5=9 → 3×1.5×2.2=9.9, edge=1.10

    ('Netzwerk',
     [('kontakt', 6, False)], [('kontakt', 3, 'inf')],
     None, 1, set(), []),                              # Kontakt-∞ +25% (3→4): Großplay-Kontakt großzügig

    # Heiligtum plündern: hohe Reliquien-Ausbeute + Rächer der Götter ins Deck
    ('Plündere das Heiligtum',
     [(('wissen', 'kultist'), 6, False)], [('reliquie', 4, False)],
     None, 1, set(), [Lege('raecher_der_goetter')]),  # 6×1.5=9 +Rächer 5=14 → reliquie 4=20, edge=1.43

    # Prophet: legt Erleuchtung oben auf Nachziehstapel
    ('Prophet',
     [('vorrat', 3, False)], [],
     None, 1, {'gierig'}, [('erleuchtung', 'nachzieh')]),

    # Großer Seher: legt Erleuchtung+ oben auf Stapel
    ('Großer Seher',
     [('reliquie', 1, False)], [],
     None, 1, {'gierig'}, [('erleuchtung_plus', 'nachzieh')]),

    ('Geistesblitz beim Gelage',
     [('vorrat', 10, False)], [('wissen', 15, True)],
     None, 1, {'benötigt_blutmond'}, []),              # 4×0.65=2.6 → 5×1.5×0.5=3.75, edge=1.44

    # Götzendienst: recycelte Reliquie leihen, Kultisten opfern → Wissen
    ('Götzendienst',
     [('reliquie', 3, True), ('kultist', 7, True)], [('wissen',25 , True)],
     None, 1, {'benötigt_blutmond'}, []),              # 5×0.2+3×1.5=5.5 → 5×1.5=7.5, edge=1.36

    # ══════════════════════════════════════════════════════════════════════════
    # KARTEN-MANIPULATION  – wirken auf eine ANDERE Optionskarte im Feld.
    # Nach dem Anwenden klickt der Spieler die Zielkarte an (wie Erleuchtung+).
    # Der Effekt bleibt DAUERHAFT auf der getroffenen Karteninstanz.
    # Offene Mechanik (Edge nicht sinnvoll bezifferbar) → bewusst teuer.
    # ══════════════════════════════════════════════════════════════════════════

    # Bewährtes Vorgehen: +1 Nutzung für eine gewählte Option (Budget-Variante)
    ('Bewährtes Vorgehen',
     [('wissen', 1, False)], [],
     'boost_uses1', 1, set(), []),

    # Eingespielter Ablauf: +N Nutzungen einer gewählten Option
    # (Standardfassung +5 wie früher, TESTVERSION +2 – Umschaltung in gamestate.py)
    ('Eingespielter Ablauf',
     [('wissen', 3, False)], [],
     'boost_uses2', 1, set(), []),

    # ══════════════════════════════════════════════════════════════════════════
    # GROSSOPTIONEN 2. WELLE
    # Doppelressourcen sind hier nach der MIN/MAX-Regel bepreist (s. Kopf):
    # Dual im Edukt zum MINIMUM, Dual im Produkt zum MAXIMUM der Grundwerte.
    # ══════════════════════════════════════════════════════════════════════════

    # Lebenswerk: die größte Option des Spiels. Wer sie zieht, hat sein Wissen
    # ein Leben lang gehortet – und löst damit zwangsläufig die Abreise aus
    # (bedingungslos, auch wenn can_start_abreise() sonst nein sagen würde).
    ('Lebenswerk',
     [('wissen', 40, False)], [('reliquie', 15, False)],
     'startet_abreise', 1, {'einmalig'}, []),          # 40×1.5=60 → 15×5=75, edge=1.25

    # Pfründe beim Domkapitel: erste Mehrfach-∞-Karte. Drei Dauerquellen auf
    # einmal – und damit ein fettes Ziel für die Beschlagnahmung.
    ('Pfründe beim Domkapitel',
     [('geld', 20, False), ('wissen', 6, False)],
     [('kontakt', 4, 'inf'), ('vorrat', 5, 'inf'), ('geld', 3, 'inf')],
     None, 1, set(), []),                              # 29 → 17.6+7.15+6.6=31.35, edge=1.08

    # Nachtmarkt am Kai: Dual im EDUKT – der Spieler zahlt, womit er will, und
    # wird Vorrat wählen. Deshalb zum MIN bepreist (34×0.65=22.1, nicht 28.05).
    ('Nachtmarkt am Kai',
     [(('vorrat', 'geld'), 34, False)],
     [('kontakt', 15, False), ('verdacht', 2, False)],
     None, 1, set(), []),                              # 22.1+2=24.1 → 30, edge=1.24

    # Hungerpredigt: Dual im PRODUKT – der Spieler nimmt sich Kontakte (2 > 1.5).
    # Deshalb zum MAX bepreist (12×2=24, nicht 21).
    ('Hungerpredigt',
     [('vorrat', 30, False)],
     [(('kultist', 'kontakt'), 12, False)],
     None, 1, set(), []),                              # 18.2+3=21.2 → 24, edge=1.13

    # Verbring eine Nacht im Sperrarchiv: der bestochene Archivar lässt dich
    # hinein – und du kommst vier Tage später wieder raus. zuege_5 = der eigene
    # Zug plus vier automatisch bestätigte (Anzeige „5 Züge").
    ('Verbring eine Nacht im Sperrarchiv',
     [('kontakt', 5, False), ('geld', 6, False)], [('wissen', 23, False)],
     None, 1, {'zuege_5'}, []),                        # 16+4×4=32 → 34.5, edge=1.08

    # Festmahl für den Kommissar: er isst die Speisekammer leer (Vorratsgefahr
    # +1) und vergisst dabei sehr viel. Reine Verdachtsenke – rührt die
    # Verdacht-GEFAHR bewusst nicht an, nur die Ressource.
    ('Festmahl für den Kommissar',
     [('vorrat', 24, False), ('kontakt', 4, False), ('verdacht', 35, False)], [],
     None, 1, set(), [], [('vorrat', +1)]),            # 35 → 15.6+8+8=31.6, edge=1.11

    # Gib die Heiltümer zurück: Diebesgut als „Fund" melden – Ermittlung
    # versandet, Finderlohn, und die öffentliche Geste macht respektabel.
    ('Gib die Heiltümer zurück',
     [('reliquie', 4, False), ('verdacht', 10, False)],
     [('geld', 8, False), ('kontakt', 4, False)],
     None, 1, set(), []),                              # 10+8+8=26 → 20, edge=1.30

    # Streue Salz auf die Schwelle: Panikknopf in Vorrat-Währung, parallel zum
    # Großen Sühneopfer (das in Kultisten/Reliquien zahlt). Bewusst weit unter
    # Edge 1 – Gefahrensenkung ist im Spiel grundsätzlich teuer.
    ('Streue Salz auf die Schwelle',
     [('vorrat', 30, False)], [],
     None, 1, set(), [], [('max_res', -1)]),           # 8 → 19.5, edge=0.41

    # Lies die Litanei rückwärts: einmaliges Umdrehen+Kaufen einer FREMDEN
    # Option. Die Zielkarte wird dabei NICHT verändert – Edukt/Produkt und die
    # Gefahr-Deltas werden nur bei der Auswertung invertiert gelesen.
    ('Lies die Litanei rückwärts',
     [('wissen', 6, False), ('vorrat', 14, False)], [('verdacht', 6, False)],
     'flip_buy_once', 1, {'benötigt_blutmond', 'ganzer_zug'}, []),
                                                       # offene Mechanik, bewusst teuer

    # Kornkammer der Diözese: liegt nach jedem Mischen wieder oben, stirbt aber,
    # wenn du sie ungenutzt ablegst. Das Angebot kommt wieder – die Ernte nicht.
    ('Kornkammer der Diözese',
     [('geld', 10, False)], [('vorrat', 20, False)],
     None, 1, {'vergänglich', 'liegt_oben'}, []),      # 10 → 13, edge=1.30
]

# ─────────────────────────────────────────────────────────────────────────────
# GROSSE_OPTIONEN – das Großkarten-Segment (Volumen ≳ 20 Wertpunkte).
# Reine Namensliste; einzige Verwendung ist bisher der Debug-Schalter
# DEBUG_GROSSE_OPTIONEN (legt sie alle oben auf den Nachziehstapel), damit man
# sie zum Testen nicht erst zusammensuchen muss. Kein Gameplay-Effekt.
# Beim Anlegen/Umbenennen einer Großoption hier mitpflegen.
# ─────────────────────────────────────────────────────────────────────────────
GROSSE_OPTIONEN = [
    # bestehende
    'Schwarze Prozession',
    'Fackelzug zum Rathaus',
    'Auferweckung der Namenlosen',
    'Speisung der Fünfzehn',
    'Feuer im Ostflügel',
    'Großes Sühneopfer',
    'Plündere das Heiligtum',
    'Götzendienst',
    # 2. Welle
    'Lebenswerk',
    'Pfründe beim Domkapitel',
    'Nachtmarkt am Kai',
    'Hungerpredigt',
    'Verbring eine Nacht im Sperrarchiv',
    'Festmahl für den Kommissar',
    'Gib die Heiltümer zurück',
    'Streue Salz auf die Schwelle',
    'Lies die Litanei rückwärts',
    'Kornkammer der Diözese',
]

# ─────────────────────────────────────────────────────────────────────────────
# GEGENKARTE_PAIRS – einfache Optionspaare (Name → Name der Gegenkarte)
# Nur einfache (1:1) Karten die ein echtes Gegenstück in BASE_OPTION_DATA haben.
# ─────────────────────────────────────────────────────────────────────────────
GEGENKARTE_PAIRS = {
    # GELD ↔ VORRAT
    'Großeinkauf':              'Marktstand',
    'Marktstand':               'Großeinkauf',
    # GELD ↔ KULTIST
    'Söldner anheuern':         'Beitragserhöhung',
    'Beitragserhöhung':         'Söldner anheuern',
    # GELD ↔ WISSEN
    'Buchmesse':                'Manuskripthandel',
    'Manuskripthandel':         'Buchmesse',
    # GELD ↔ RELIQUIE
    'Antiquitätenkauf':         'Verkauf ans Museum',
    'Verkauf ans Museum':       'Antiquitätenkauf',
    # GELD ↔ VERDACHT
    'Bankraub':                 'Bestechung',
    'Bestechung':               'Bankraub',
    # GELD ↔ KONTAKT
    'Kontaktpflege':            'Netzwerk liquidieren',
    'Netzwerk liquidieren':     'Kontaktpflege',
    # VORRAT ↔ KULTIST
    'Locktaktik':               'Plünderung',
    'Plünderung':               'Locktaktik',
    # VORRAT ↔ WISSEN
    'Kräuterkunde':             'Präzisionszugriff',
    'Präzisionszugriff':        'Kräuterkunde',
    # VORRAT ↔ RELIQUIE
    'Grabungsexpedition':       'Reliquie einschmelzen',
    'Reliquie einschmelzen':    'Grabungsexpedition',
    # VORRAT ↔ VERDACHT
    'Wilderei':                 'Rückzug',
    'Rückzug':                  'Wilderei',
    # VORRAT ↔ KONTAKT
    'Vorräte teilen':           'Warenumleitung',
    'Warenumleitung':           'Vorräte teilen',
    # KULTIST ↔ WISSEN
    'Kreuzfragen':              'Fanatiker ausbilden',
    'Fanatiker ausbilden':      'Kreuzfragen',
    # KULTIST ↔ RELIQUIE
    'Kultopfer':                'Reliquie verteilen',
    'Reliquie verteilen':       'Kultopfer',
    # KULTIST ↔ VERDACHT
    'Straßenpredigt':           'Abtauchen',
    'Abtauchen':                'Straßenpredigt',
    # KULTIST ↔ KONTAKT
    'Vernetzung':               'Auftragsrekrutierung',
    'Auftragsrekrutierung':     'Vernetzung',
    # WISSEN ↔ RELIQUIE
    'Okkulte Forschung':        'Artefaktanalyse',
    'Artefaktanalyse':          'Okkulte Forschung',
    # WISSEN ↔ VERDACHT
    'Geheimstudie':             'Spuren verwischen',
    'Spuren verwischen':        'Geheimstudie',
    # WISSEN ↔ KONTAKT
    'Informationsbörse':        'Informantentum',
    'Informantentum':           'Informationsbörse',
    # RELIQUIE ↔ VERDACHT
    'Verbotene Zeremonie':      'Reliquie verstecken',
    'Reliquie verstecken':      'Verbotene Zeremonie',
    # RELIQUIE ↔ KONTAKT
    'Sammlerverbund':           'Antiquitätenhändler',
    'Antiquitätenhändler':      'Sammlerverbund',
    # KONTAKT ↔ VERDACHT
    'Werbung im Rathaus':         'Beziehungen spielen lassen',
    'Beziehungen spielen lassen': 'Werbung im Rathaus',
}

# ─────────────────────────────────────────────────────────────────────────────
# OPERATION_STUFE – Stufe (1/2/3) für jede Operations-Stufenkarte (Insert-Key).
# BASE-Karten (Stufe 1) liegen in BASE_OPTION_DATA und tragen ihre Stufe direkt
# als 10. Tupel-Element; hier nur die Stufen-Karten in INSERT_CARD_DATA.
# Wird in make_insert_card ausgelesen und setzt card.operation + operation_stufe.
# ─────────────────────────────────────────────────────────────────────────────
OPERATION_STUFE = {
    # Tutorial-Operation
    'tut_operation_start': 1, 'tut_operation_b': 2, 'tut_operation_c': 2,
    # Kirchenbau
    'kirche_2a': 2, 'kirche_2b': 2,
    'kirche_3a': 3, 'kirche_3b': 3, 'kirche_3c': 3, 'kirche_3d': 3,
    # Ritual des Trabanten (S1=root, kein benötigt_blutmond)
    'ritual_trabant': 1,
    'trabant_mondblut': 2, 'trabant_sterne': 2,
    'trabant_stillstand': 3,
    # Ritual des Wächters
    'ritual_waechter': 1,
    'waechter_stein': 2, 'waechter_knochen': 2,
    'waechter_erwecken': 3,
    # Ritual des Schwarzen Spiegels
    'ritual_spiegel': 1,
    'spiegel_knochenrahmen': 2,
    'spiegel_schleifen': 3,
    'spiegel_weihen': 4,
    # Ritual der Ketten
    'ritual_ketten': 1,
    'ketten_schmieden': 2,
    # Ritual der Langen Hand
    'ritual_lange_hand': 1,
    'lange_hand_eid': 2,
    # Untergrundpresse (Kellerverlag)
    'kellerverlag_druckerei': 2, 'kellerverlag_netz': 2,
    'kellerverlag_druckerei_bereit': 3, 'kellerverlag_netz_bereit': 3,
    # Aufstand (3b ist Gefahr → keine Operation)
    # aufstand_eskalation und aufstand_3a sind jetzt Gefahren (keine Operationen)
    # 'buergerkrieg_dauert_an' steht BEWUSST nicht hier: es ist keine nutzbare
    # Stufe, sondern eine passive Dauerkarte (die Frucht von 3c). Ein Eintrag
    # hier würde ihr 'operation' aufzwingen, und weil 'operation' in
    # disposition_from_flags vor 'einmalig' greift, würde sie zu ABNUTZUNG –
    # bei einer passiven Karte heißt das „nie zerstört": Ausnahmezustand liefe
    # dauerhaft und ihre Verletzungs-Strafe (danger_mods) könnte nie feuern,
    # denn passive danger_mods laufen nur über _arrive_destroyed_effects.
    'aufstand_3c': 3, 'aufstand_3d': 3,
    'pluendere_palast': 3, 'ich_haue_ab': 3,
    # Asyl (Wurzel 'Asyl gewähren' = Stufe 1 via BASE-Tupel; Mittelknoten = Stufe 2)
    'asyl_fluechtlinge': 2, 'asyl_gelehrte': 2,
    'asyl_adlige': 2, 'asyl_querulanten': 2,
    # Alte Freunde aufspüren (Altganove-Startkette)
    'alte_freunde_aufspuren': 1,
    'orta':           2,
    'titus':          2,
    'titus_sucht':    1,
}

# ─────────────────────────────────────────────────────────────────────────────
# JOSHUA_OPERATIONEN – die vier NICHT-Ritual-Operationen, deren Produkt Joshua
# um +3 Kontakt verbessert: Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl.
# Wurzeln (Stufe 1) sind BASE-Karten → über ihren Namen erfasst; Folgekarten
# über ihren Insert-Key. Rituale, Tutorial und die Altganove-Kette zählen NICHT.
# Wird in make_insert_card / make_option_card als card.joshua_faehig gesetzt.
# ─────────────────────────────────────────────────────────────────────────────
JOSHUA_OPERATIONEN = {
    # Kirchenbau
    'Investiere in einen Kirchenbau',
    'kirche_2a', 'kirche_2b',
    'kirche_3a', 'kirche_3b', 'kirche_3c', 'kirche_3d',
    # Untergrundpresse
    'Kellerverlag gründen',
    'kellerverlag_druckerei', 'kellerverlag_netz',
    'kellerverlag_druckerei_bereit', 'kellerverlag_netz_bereit',
    'kellerverlag_kopieren',
    # Großer Aufstand ('buergerkrieg_dauert_an' fehlt hier absichtlich: passive
    # Karte ohne Produkt – der Renderer zöge sich aus effective_outputs sonst
    # ein Phantom-„+3 Kontakt", das nie einlösbar ist.)
    'Unruhen anstiften',
    'aufstand_3c', 'aufstand_3d',
    'pluendere_palast', 'ich_haue_ab',
    # Asyl
    'Asyl gewähren',
    'asyl_fluechtlinge', 'asyl_gelehrte', 'asyl_adlige', 'asyl_querulanten',
}

# ─────────────────────────────────────────────────────────────────────────────
# KOMBI_GROUPS – „Kombinations"-Gruppen innerhalb von Operationen.
# Deuten X verschiedene Karten auf dasselbe Kind, müssen ALLE X innerhalb eines
# Zuges (vor dem Bestätigen) gleichzeitig ausgewählt werden. Beim Bestätigen
# werden alle Mitglieder verschlungen und die folgekarten EINMAL gespawnt.
# Wählt man nur einen Teil aus, blockt das Bestätigen und die sichtbaren
# Mitglieder flackern rot (siehe gamestate._trigger_kombi_flash).
#   members     – Insert-Keys der zusammengehörigen Karten (das „a + b + …")
#   folgekarten – was beim vollständigen Kombinieren entsteht (das „= d")
#   formel      – kurze Anzeigezeile unten auf der Karte
# ─────────────────────────────────────────────────────────────────────────────
KOMBI_GROUPS = {
    'kellerverlag_fertig': {
        'members': ('kellerverlag_druckerei_bereit', 'kellerverlag_netz_bereit'),
        'folgekarten': (Lege('beschlagnahmung'),
                        Lege('kellerverlag_kopieren')),
        'formel': 'Druckerei + Netzwerk = Verbreiten + Beschlagnahmung',
    },
}
# Reverse-Map: Insert-Key → Gruppen-ID (in make_insert_card auf die Karte gesetzt).
KOMBI_OF = {m: gid for gid, g in KOMBI_GROUPS.items() for m in g['members']}

# ─────────────────────────────────────────────────────────────────────────────
# SPIEGEL_SCHLIFF_BASIS – Basiszahl des Spiegelschliffs („Privat oder öffentlich?").
# Sie ist BEIDES: die Dual-Menge des Edukts (geld/nichts) UND der Minuend der
# Verdachtsformel  Verdacht = BASIS − bezahltes Geld.  Nur so kann volle Zahlung
# in Geld den Verdacht wirklich auf 0 drücken. Vorher standen 20 in den Daten und
# 25 in der Formel – es blieben immer 5 Verdacht übrig.
# EINZIGE Quelle; gelesen von gamestate (preview_after_selection, _apply_slot_card)
# und renderer (draw_spiegel_schliff_product).
# ─────────────────────────────────────────────────────────────────────────────
SPIEGEL_SCHLIFF_BASIS = 25

# ─────────────────────────────────────────────────────────────────────────────
# INSERT_CARD_DATA – Karten, die durch Optionen ins Deck eingefügt werden
# ─────────────────────────────────────────────────────────────────────────────
INSERT_CARD_DATA = {
    # ── Beschlagnahmung – dynamische Bedrohung auf ∞-Einnahmen (Wert: −12) ──────
    # Bestechung: live 2 Geld/Kontakt (Doppelressource) je permanent (∞)
    # produzierter Einheit der häufigsten Ressource (außer Verdacht; gestapelte
    # ∞×N zählen N). Ungenutzt auf Ablage: ALLE ∞-Karten dieses Typs verschwinden
    # aus dem Spiel. Nicht tödlich; kehrt übers Mischen zurück.
    'beschlagnahmung': {
        'type':        'danger',
        'name':        'Beschlagnahmung',
        'inputs':      [],
    },

    'raecher_der_goetter': {
        'type': 'danger',
        'name': 'Rächer der Götter',
        # Basisanzahl Dual-Tokens × Level (je Token: 1 Kultist ODER 1 Reliquie)
        'dual_base': 5,
    },
    'wiederverwertung': {
        'type': 'option',
        'name': 'Wiederverwertung',
        'inputs': [],
        'outputs': [],
        'extra': 'wiederverwertung_langfristig',
        'uses': 1,
        'flags': {'bleibt_im_umlauf', 'liegt_oben', 'wiederverwertung_aktiv'},
        'display_tags': {'Wiederverwertung':
            'Solange sichtbar: alle Vorräte auf Edukten werden recycelt (nicht '
            'verbraucht). Einmal benutzbar: wähle eine sichtbare Option, die '
            '20% RABATT erhält (nicht passive, nicht wenn schon 50% Rabatt). '
            'Danach geht diese Karte auf die Ablage.'},
    },

    'erleuchtung': {
        'type': 'option',
        'name': 'Erleuchtung',
        'inputs': [],
        'outputs': [],
        'extra': 'erleuchtung',
        'uses': 1,
        'flags': {'passiv', 'immer_sichtbar'},
    },
    'erleuchtung_plus': {
        'type': 'option',
        'name': 'Erleuchtung + Karte ablegen',
        'inputs': [],
        'outputs': [],
        'extra': 'erleuchtung_discard',
        'uses': 1,
        'flags': {'immer_sichtbar', 'einmalig'},
    },

    # ── Leergeräumter Friedhof – Nachfolger der Auferweckung der Namenlosen ────
    # Entsteht per WirdZu, sobald die Auferweckung genutzt wurde. Deutlich
    # schwächer (Edge 0.86 statt 1.50) und ohne Blutmond-Gate: der Friedhof ist
    # ausgeplündert, es kommt nur noch nach, was übrig blieb.
    'leerer_friedhof': {
        'type': 'option',
        'name': 'Leergeräumter Friedhof',
        'inputs':  [],
        'outputs': [('vorrat', 1, False)],
        'uses': 1,
        'flags': set(),
    },

    # ── Alternierende Schließer (Charakterspezifisch) ─────────────────────────

    # Eremit-Startkarte: liegt auf Speicher 2, schweigt während Morgengrauen-Phase
    'sie_lauschen_mir': {
        'type': 'option',
        'name': 'Sie lauschen mir…',
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf',
                  'fixplatz_speicher_2', 'predigt'},
        'display_tags': {
            'Fixplatz: Speicher 2':
                'Liegt fest auf Speicher 2 – ohne Geld-Voraussetzung. Sollte '
                'dort schon eine Karte liegen, wird sie weggeschoben.',
            '…Also spreche ich':
                'Solange diese Karte sichtbar liegt, bringt jeder Zug +1 Kultist.',
        },
        'folgekarten': [],
    },

    # Eremit-Schließer 1: Ausgangspunkt des Zyklus, predigt-Phase
    'jucken': {
        'type': 'option',
        'name': 'Ein altbekanntes Jucken',
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schließer'},
        'folgekarten': [Entferne('sie_lauschen_mir'),
                        WirdZu('morgengrauen')],
    },

    # Eremit-Schließer 2: stiller Zyklus, läd Raserei nach
    'morgengrauen': {
        'type': 'option',
        'name': 'Morgengrauen',
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schließer',
                  'alles_zu_seiner_zeit', 'keine_gnade'},
        'display_tags': {
            'Alles zu seiner Zeit':
                'Ich werde einmal mehr Frieden finden. Morgen Früh.',
            'Keine Gnade':
                'Ich würde ja, aber ich kann nicht. Je HUNGRIGER ich bin, desto rasender werde ich.',
        },
        'folgekarten': [Lege('sie_lauschen_mir'),
                        WirdZu('jucken')],
    },

    # Eremit-Raserei: dynamische Gefahr, unsägliches Verlangen
    'raserei': {
        'type':    'danger',
        'name':    'Raserei',
        'inputs':  [],   # dynamisch: (('vorrat','kultist'), max(1,kultisten), False)
        'outputs': [],   # dynamisch: ('verdacht', 5×kultisten_gewählt, False)
        'flags':   {'einmalig', 'raserei_dynamic',
                    'unsägliches_verlangen', 'liegt_unten'},
        'display_tags': {
            'Unsägliches Verlangen':
                'Je mehr Beute ich sehe, desto größer wird mein Hunger',
        },
    },

    # ── Abreise-Karte – erscheint, wenn Reliquien während Packen auf 0 fallen ─
    'abreise': {
        'type':    'option',
        'name':    'Flucht',
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        # bleibt_im_umlauf: geht IMMER auf Ablage (genutzt oder geschoben).
        # immer_sichtbar: keine Wissensschwelle.
        # verschwinde: löst beim Erreichen der Ablage den Sieg aus; suppress'd UMLAUF-Tag.
        'flags':   {'verschwinde', 'immer_sichtbar', 'bleibt_im_umlauf'},
        'display_tags': {'Ich verschwinde':
            'Erreicht dies irgendwie die Ablage, gewinnst du das Spiel mit '
            'deinen gegenwärtigen Punkten.'},
        'folgekarten': [],
    },

    # ── Tutorial-Operation (nur im Tutorial-Modus) ────────────────────────────

    # Startkarte: Investment
    'tut_operation_start': {
        'type': 'option',
        'name': 'Erstes Ritual',
        'inputs':  [('geld', 2, False)],
        'outputs': [('kultist', 2, False)],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['tut_operation_b', 'tut_operation_c'])],
        'display_tags': {'Operation: Erstes Ritual':
            'Schritt 1 von 2. Nach der Nutzung wählst du zwischen zwei Fortsetzungen.'},
    },
    # Folgekarte A: Stille Zeremonie → Reliquie + Wissen
    'tut_operation_b': {
        'type': 'option',
        'name': 'Ritual: Stille Zeremonie',
        'inputs':  [('kultist', 2, False)],
        'outputs': [('reliquie', 1, False), ('wissen', 2, False)],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [],
        'display_tags': {'Operation: Erstes Ritual': 'Schritt 2 von 2 – Weg A'},
    },
    # Folgekarte B: Öffentliche Agitation → Kultisten + Vorrat
    'tut_operation_c': {
        'type': 'option',
        'name': 'Ritual: Öffentliche Agitation',
        'inputs':  [('kultist', 1, False)],
        'outputs': [('kultist', 3, False), ('vorrat', 2, False)],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [],
        'display_tags': {'Operation: Erstes Ritual': 'Schritt 2 von 2 – Weg B'},
    },

    # ── Kirchenbau – Stufen 2–3 ────────────────────────────────────────────────

    # Stufe 2a: Stadtzentrum (→ 3a oder 3b)
    'kirche_2a': {
        'type': 'option',
        'name': 'Konstruktion im Stadtzentrum',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [('geld', 3, False)],
        'outputs': [('verdacht', 5, False)],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['kirche_3a', 'kirche_3b'])],
    },

    # Stufe 2b: Land (→ 3c oder 3d)
    'kirche_2b': {
        'type': 'option',
        'name': 'Konstruktion auf dem Land',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [('geld', 1, False)],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['kirche_3c', 'kirche_3d'])],
    },

    # Stufe 3a: Großgemeinde (viele Kultisten + Dauerverdacht)
    'kirche_3a': {
        'type': 'option',
        'name': 'Großgemeinde',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [],
        'outputs': [('kultist', 14, 'inf'), ('verdacht', 4, 'inf')],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [],
    },

    # Stufe 3b: Brand zur Eröffnung – setzt ALLE Ressourcen-Gefahren (geld,
    #   vorrat, wissen, kontakt, kultist, reliquie, verdacht) fest auf Level 1
    #   (GefahrSetze-Technik); bis zu 1 Rächer der Götter entfernt
    'kirche_3b': {
        'type': 'option',
        'name': 'Brand zur Eröffnung',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [('kultist', 1, False)],
        'outputs': [('verdacht', 10, False)],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [EntferneEins('raecher_der_goetter')],
        'danger_mods': [
            GefahrSetze('geld', 1), GefahrSetze('vorrat', 1), GefahrSetze('wissen', 1),
            GefahrSetze('kontakt', 1), GefahrSetze('kultist', 1), GefahrSetze('reliquie', 1),
            GefahrSetze('verdacht', 1),
        ],
    },

    # Stufe 3c: Dorfgemeinde (weniger Kultisten, kein Verdacht)
    'kirche_3c': {
        'type': 'option',
        'name': 'Dorfgemeinde',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [],
        'outputs': [('kultist', 7, 'inf')],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [],
    },

    # Stufe 3d: Verbrechernest in der Sakristei (Kontakte → dauerhafte Geld+Kontakt, dafür Rächer)
    #   neg: kontakt3(6) + Rächer(5) = 11 ; Kette: 10+1+11=22
    #   pos: kontakt9×inf = 9×2×2.2 = 39.6 →  chain-edge = 39.6/22 ≈ 1.80
    'kirche_3d': {
        'type': 'option',
        'name': 'Schmugglerring in der Sakristei gewähren',
        'display_tags': _TAG_KIRCHENBAU,
        'inputs':  [('kontakt', 3, False)],
        'outputs': [('kontakt', 9, 'inf')],   # Kontakt-∞ +25% (7→9): Operation großzügiger
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Lege('raecher_der_goetter')],
    },

    # ── Ritual des Trabanten – Stufen 2–3 ─────────────────────────────────────
    # S2: Wahl: Im Namen der Blutgötter (reliquie1, Blutmond, Verletzung×1)
    #         | Durch Sternenwissen erzwingen (wissen5 + reliquie1, kein Blutmond)
    # S3 (je): Den Trabanten anhalten (kostenlos)
    #     → blutmond_haelt_an auf Speicher 1  + Mond-Gefahr Lv.1 + Schwäche×5

    # ── Ritual des Trabanten – Stufe 1 (keine benötigt_blutmond!) ──────────────
    'ritual_trabant': {
        'type': 'option',
        'name': 'Ritual des Trabanten',
        'display_tags': _TAG_TRABANT,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'ritual_auftakt'},
        'folgekarten': [Wahl(['trabant_mondblut', 'trabant_sterne'])],
        'ritual_gruppe': 'trabant',
    },
    # Pfad A – Blut und Glaube (Stufe 2, benötigt_blutmond)
    'trabant_mondblut': {
        'type': 'option',
        'name': 'Im Namen der Blutgötter',
        'display_tags': _TAG_TRABANT,
        'inputs':  [('reliquie', 1, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [Lege('trabant_stillstand')],
        'danger_mods':  [GefahrHoch('verletzung', 1)],
        'ritual_gruppe': 'trabant',
    },
    # Pfad B – Sternenwissen (Stufe 2, kein benötigt_blutmond)
    'trabant_sterne': {
        'type': 'option',
        'name': 'Durch Sternenwissen erzwingen',
        'display_tags': _TAG_TRABANT,
        'inputs':  [('wissen', 5, False), ('reliquie', 1, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation'},
        'folgekarten': [Lege('trabant_stillstand')],
        'ritual_gruppe': 'trabant',
    },
    # Abschluss beider Pfade (Stufe 3): hält den Mond an
    'trabant_stillstand': {
        'type': 'option',
        'name': 'Den Trabanten anhalten',
        'display_tags': _TAG_TRABANT,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation'},
        'folgekarten': [Lege('blutmond_haelt_an')],
        'danger_mods':  [GefahrHoch('mond'), GefahrHoch('schwäche', 5)],
        'ritual_gruppe': 'trabant',
    },
    # Resultat: passive Fixplatz-Karte auf Speicher 1
    'blutmond_haelt_an': {
        'type': 'option',
        'name': 'Der Blutmond hält an',
        'display_tags': {
            'Fixplatz: Speicher 1':
                'Liegt fest auf Speicher 1 – ohne Geld-Voraussetzung. '
                'Sollte dort schon eine Karte liegen, wird sie weggeschoben.',
            'Der Blutmond hält an':
                'Solange sichtbar: alle „Benötigt Blutmond"-Optionen und Rituale '
                'sind nutzbar, auch ohne normale Blutmond-Karte im Slot.',
        },
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'fixplatz_speicher_1'},
        'folgekarten': [],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # RITUAL DES WÄCHTERS
    # S1: Ritual des Wächters (kostenlos, kein benötigt_blutmond)
    # S2: WAHL  waechter_stein (Wissen/Vorrat×15, kein Blutmond)
    #         | waechter_knochen (10 Kultist, Blutmond)
    #         | waechter_golem_reste (Geld/Kontakt×10, kein Blutmond)
    # S3: waechter_erwecken → "Ihm Leben einhauchen" (3 Reliquien RECYCELBAR, Blutmond)
    #     (3 recyc ≈ 3×5×0,30 = 4,5 Effektivkosten, also ~1 Reliquie – Absicht)
    # ═══════════════════════════════════════════════════════════════════════════

    'ritual_waechter': {
        'type': 'option',
        'name': 'Ritual des Wächters',
        'display_tags': _TAG_WAECHTER,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'ritual_auftakt'},
        'folgekarten': [Wahl(['waechter_stein', 'waechter_knochen', 'waechter_golem_reste'])],
        'ritual_gruppe': 'waechter',
    },
    'waechter_stein': {
        'type': 'option',
        'name': 'Den Wächter aus altem Stein formen',
        'display_tags': _TAG_WAECHTER,
        'inputs':  [(('wissen', 'vorrat'), 15, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation'},
        'folgekarten': [Lege('waechter_erwecken')],
        'ritual_gruppe': 'waechter',
    },
    'waechter_knochen': {
        'type': 'option',
        'name': 'Den Wächter aus Knochen der Treuen formen',
        'display_tags': {
            **_TAG_WAECHTER,
            'Knochenverwertung':
                'Solange diese Karte sichtbar ist, verringern sich die '
                'Kultistenkosten dieser Karte für jeden anderweitig verbrauchten '
                'Kultisten.',
        },
        'inputs':  [('kultist', 10, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation', 'knochenverwertung'},
        'folgekarten': [Lege('waechter_erwecken')],
        'ritual_gruppe': 'waechter',
    },
    'waechter_golem_reste': {
        'type': 'option',
        'name': 'Reste des Golems ergattern',
        'display_tags': _TAG_WAECHTER,
        'inputs':  [(('geld', 'kontakt'), 10, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation'},
        'folgekarten': [Lege('waechter_erwecken')],
        'ritual_gruppe': 'waechter',
    },
    'waechter_erwecken': {
        'type': 'option',
        'name': 'Ihm Leben einhauchen',
        'display_tags': _TAG_WAECHTER,
        'inputs':  [('reliquie', 3, True)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [WirdZu('waechter_karte')],
        'ritual_gruppe': 'waechter',
    },
    # Resultat: passiver Wächter mit 10 Leben
    'waechter_karte': {
        'type': 'option',
        'name': 'Der Wächter steht',
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    10,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schützt', 'speicherbar'},
        'folgekarten': [],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # RITUAL DES SCHWARZEN SPIEGELS
    # S1: Ritual des Schwarzen Spiegels (kostenlos)
    # S2: Den Knochenrahmen errichten (10 Kultist, knochenverwertung)
    # S3: Spiegelschliff (SPIEGEL_SCHLIFF_BASIS Geld/nichts, dyn. Verdacht, kein Blutmond)
    # S4: Den Spiegel weihen (1 Reliquie, Blutmond) → schwarzer_spiegel + Rächer
    # ═══════════════════════════════════════════════════════════════════════════

    'ritual_spiegel': {
        'type': 'option',
        'name': 'Ritual des Schwarzen Spiegels',
        'display_tags': _TAG_SPIEGEL,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'ritual_auftakt'},
        'folgekarten': [Lege('spiegel_knochenrahmen')],
        'ritual_gruppe': 'spiegel',
    },
    'spiegel_knochenrahmen': {
        'type': 'option',
        'name': 'Den Knochenrahmen errichten',
        'display_tags': {
            **_TAG_SPIEGEL,
            'Knochenverwertung':
                'Solange diese Karte sichtbar ist, verringern sich die '
                'Kultistenkosten dieser Karte für jeden anderweitig verbrauchten '
                'Kultisten – live.',
        },
        'inputs':  [('kultist', 10, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'knochenverwertung'},
        'folgekarten': [Lege('spiegel_schleifen')],
        'ritual_gruppe': 'spiegel',
    },
    'spiegel_schleifen': {
        'type': 'option',
        'name': 'Spiegelschliff: Privat oder öffentlich?',
        'display_tags': _TAG_SPIEGEL,
        'inputs':  [(('geld', 'nichts'), SPIEGEL_SCHLIFF_BASIS, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'spiegel_schliff_dynamic'},
        'folgekarten': [Lege('spiegel_weihen')],
        'ritual_gruppe': 'spiegel',
    },
    'spiegel_weihen': {
        'type': 'option',
        'name': 'Den Spiegel weihen',
        'display_tags': _TAG_SPIEGEL,
        'inputs':  [('reliquie', 1, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [Lege('schwarzer_spiegel'), Lege('raecher_der_goetter')],
        'ritual_gruppe': 'spiegel',
    },
    # Resultat: passiver Spiegel – invertiert Gefahrenänderungen (2× pro Ressource, 9 Res)
    'schwarzer_spiegel': {
        'type': 'option',
        'name': 'Der Schwarze Spiegel',
        'display_tags': {
            'Wandelt Gefahren':
                'Wenn eine Gefahr hoch- oder runtergestuft wird (kein SET), '
                'invertiert der Spiegel die Richtung. Pro Ressource kann er dies '
                'zweimal tun (Leichter Kratzer → Tiefer Riss). Beim dritten Mal '
                'wird er zerstört statt zu invertieren. '
                'Wirkt auf alle 7 Ressourcen sowie Schwäche und Verletzung.',
        },
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schwarzer_spiegel', 'speicherbar'},
        'folgekarten': [],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # RITUAL DER KETTEN  (Gesamtkosten: Geld/Wissen ×10)
    # S1: Ritual der Ketten (kostenlos)
    # S2: Die Ketten schmieden (Geld/Wissen ×10, benötigt_blutmond)
    #     → WirdZu 'Lass die Ketten los' (bleibt im Slot liegen)
    # S3: Lass die Ketten los (kostenlos) – verwandelt alle SICHTBAREN Rächer der
    #     Götter in Rächer in Ketten und legt 'Bringe … zu Fall' ins Deck
    # ═══════════════════════════════════════════════════════════════════════════

    'ritual_ketten': {
        'type': 'option',
        'name': 'Ritual der Ketten',
        'display_tags': _TAG_KETTEN,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'ritual_auftakt'},
        'folgekarten': [Lege('ketten_schmieden')],
        'ritual_gruppe': 'ketten',
    },
    'ketten_schmieden': {
        'type': 'option',
        'name': 'Die Ketten schmieden und beschwören',
        'display_tags': _TAG_KETTEN,
        'inputs':  [(('geld', 'wissen'), 10, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [WirdZu('lass_die_ketten_los')],
        'ritual_gruppe': 'ketten',
    },
    # Folgeeffekt: Lass die Ketten los – Fesselt sichtbare Rächer der Götter
    'lass_die_ketten_los': {
        'type': 'option',
        'name': 'Lass die Ketten los',
        'display_tags': _TAG_KETTEN,
        'inputs':  [],
        'outputs': [],
        'extra':   'lass_die_ketten_los',
        'uses':    1,
        'flags': {'bleibt_im_umlauf', 'abnutzung'},
        'folgekarten': [Lege('bringe_raecher_zu_fall')],
        'ungenutzt_danger_mods': [GefahrHoch('schwäche', 1)],
    },
    # Folge-Option: Bringe einen Rächer der Götter endgültig zu Fall
    # benötigt_raecher_in_ketten: live unaffordable, solange kein Rächer in Ketten
    # offen sichtbar liegt (renderer + commit-guard).
    # Selbst-Auflösung: _refresh_dynamic_cards prüft JEDEN Frame, ob überhaupt noch
    # ein Rächer in Ketten im Spiel ist – wenn nicht, verschwindet diese Karte.
    # (Vorher lief das nur an Ereignisstellen; spielte man „Lass die Ketten los"
    # ohne sichtbaren Rächer, blieb hier eine dauerhaft tote Karte im Umlauf.)
    'bringe_raecher_zu_fall': {
        'type': 'option',
        'name': 'Bringe einen Rächer der Götter endgültig zu Fall',
        'inputs':  [],
        'outputs': [('vorrat', 5, False), ('wissen', 5, False), ('reliquie', 5, False)],
        'extra':   'bringe_raecher_zu_fall',
        'uses':    1,
        'flags': {'bleibt_im_umlauf', 'benötigt_blutmond', 'benötigt_raecher_in_ketten'},
        'folgekarten': [EntferneEins('raecher_in_ketten')],
    },
    # Ergebnis (multiple Instanzen): Rächer in Ketten – passiver Schützer wie
    # der Wächter, aber mit nur 3 Leben statt 10.
    'raecher_in_ketten': {
        'type': 'option',
        'name': 'Rächer in Ketten',
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    3,
        'flags': {'passiv', 'immer_sichtbar', 'bleibt_im_umlauf', 'schützt', 'speicherbar'},
        'folgekarten': [],
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # RITUAL DER LANGEN HAND  (keine Ressourcenkosten – der Preis ist Verletzung×2)
    # S1: Ritual der Langen Hand (kostenlos)
    # S2: Den Eid schwören (kostenlos, benötigt_blutmond, Verletzung×2)
    #     → setzt lange_hand_mode: Spieler wählt Optionen für tödlich + 50% Rabatt
    #       (Operations-/Ritualstufen sind als Ziel ausgenommen, wie bei Egbert)
    # ═══════════════════════════════════════════════════════════════════════════

    'ritual_lange_hand': {
        'type': 'option',
        'name': 'Ritual der Langen Hand',
        'display_tags': _TAG_LANGE_HAND,
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'operation', 'ritual_auftakt'},
        'folgekarten': [Lege('lange_hand_eid')],
        'ritual_gruppe': 'lange_hand',
    },
    'lange_hand_eid': {
        'type': 'option',
        'name': 'Den Eid schwören',
        'display_tags': _TAG_LANGE_HAND,
        'inputs':  [],
        'outputs': [],
        'extra':   'lange_hand_schwur',
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [],
        'danger_mods': [GefahrHoch('verletzung', 2)],
        'ritual_gruppe': 'lange_hand',
    },

    # ── Kellerverlag (Untergrundpresse) – Stufen 2–4 ───────────────────────────

    # Stufe 2a: Druckerei einrichten
    'kellerverlag_druckerei': {
        'type': 'option',
        'name': 'Druckerei einrichten',
        'display_tags': _TAG_UNTERGRUNDPRESSE,
        'inputs':  [('geld', 5, False)],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation','bleibt_im_umlauf'},
        'folgekarten': [Lege('kellerverlag_druckerei_bereit')],
    },
    # Stufe 2b: Verteilungsnetzwerk aufbauen
    'kellerverlag_netz': {
        'type': 'option',
        'name': 'Verteilungsnetzwerk aufbauen',
        'display_tags': _TAG_UNTERGRUNDPRESSE,
        'inputs':  [('kontakt', 3, False)],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation','bleibt_im_umlauf'},
        'folgekarten': [Lege('kellerverlag_netz_bereit')],
    },
    # Stufe 3a: Die Druckerei steht bereit
    # Kombi-Mitglied (Gruppe 'kellerverlag_fertig'): zirkuliert (bleibt_im_umlauf),
    # bis Druckerei UND Netzwerk im selben Zug gemeinsam ausgewählt werden.
    # Beim Kombinieren werden beide verschlungen (abnutzung) und die
    # Gruppen-folgekarten (Beschlagnahmung + Verbreiten) gespawnt – siehe KOMBI_GROUPS.
    'kellerverlag_druckerei_bereit': {
        'type': 'option',
        'name': 'Die Druckerei steht bereit',
        'display_tags': _TAG_UNTERGRUNDPRESSE,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'bleibt_im_umlauf','liegt_oben', 'abnutzung'},
        'folgekarten': [],
    },
    # Stufe 3b: Das Netzwerk steht bereit (zweites Kombi-Mitglied, s.o.)
    'kellerverlag_netz_bereit': {
        'type': 'option',
        'name': 'Das Netzwerk steht bereit',
        'display_tags': _TAG_UNTERGRUNDPRESSE,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'bleibt_im_umlauf','liegt_oben', 'abnutzung'},
        'folgekarten': [],
    },
    # Stufe 4: Wir kopieren und verbreiten
    # bleibt_im_umlauf: zirkuliert nach Benutzung.
    # vergänglich: wird sie ungenutzt geschoben → zerstört (+ entfernt Beschlagnahmung).
    # bunter_hund_aktiv: solange sichtbar → alle Kultisten in Produkten ×2.
    # objekt_der_durchsuchungen: bei Zerstörung → entferne eine Beschlagnahmung.
    'kellerverlag_kopieren': {
        'type': 'option',
        'name': 'Wir kopieren und verbreiten',
        'display_tags': {
            **_TAG_UNTERGRUNDPRESSE,
            'Ein bunter Hund in einer grauen Stadt':
                'Wir werden bekannt. Ist dies sichtbar, sind alle Kultisten '
                'in Produkten verdoppelt.',
            'Objekt der Durchsuchungen':
                'Dies ist, wonach sie her sind. Wird dies zerstört, '
                'entferne eine Beschlagnahmung.',
        },
        'inputs':  [('reliquie', 1, False)],
        'outputs': [('kontakt', 4, 'inf'), ('geld', 5, 'inf')],   # Kontakt-∞ +25% (3→4)
        'extra': None,
        'uses': 1,
        'flags': {
            'bleibt_im_umlauf',
            'vergänglich',
            'bunter_hund_aktiv',
            'objekt_der_durchsuchungen',
            'operation',
        },
        'folgekarten': [],
    },

    # ── Großer Aufstand – Stufen 2–3 ───────────────────────────────────────────

    # Stufe 2: Eskalation der Unruhen → tödliche Gefahr, 4-Wege-Fächer
    'aufstand_eskalation': {
        'type': 'danger',
        'name': 'Eskalation der Unruhen',
        'display_tags': _TAG_AUFSTAND,
        'inputs':  [],
        'outputs': [],
        'flags': {'tödlich', 'einmalig'},
        'danger_for': 'aufstand',
        'folgekarten': [Wahl(['aufstand_3a', 'aufstand_3b',
                          'aufstand_3c', 'aufstand_3d'])],
        'danger_mods': [GefahrHoch('verletzung', 2)],
    },
    # Stufe 3a: Rote Diktatur – tödliche Dauergefahr, gibt Kultisten + Beschlagnahmung
    #   raeterepublik_dynamic: Die 10 Kultisten gibt es nur, solange die
    #   Beschlagnahmung noch ein Ziel hat (mind. eine ∞-Ressource außer Verdacht).
    #   Ohne ∞-Ziel ist das Produkt leer – live über effective_outputs.
    'aufstand_3a': {
        'type': 'danger',
        'name': 'Rote Diktatur',
        'display_tags': _TAG_AUFSTAND,
        'inputs':  [],
        'outputs': [('kultist', 10, False)],
        'flags': {'tödlich', 'raeterepublik_dynamic'},
        'danger_for': 'aufstand',
        'folgekarten': [Lege('beschlagnahmung')],
        'danger_mods': [],
        'leer_text': 'Du könntest aus dieser Karte Kapital schlagen, aber du besitzt keine begehrenswerten Produktionsmittel.',
    },
    # Stufe 3b: Bauernaufstand – tödliche gierige Dauergefahr
    #   CT_DANGER + tödlich: der Mob MUSS jede Runde gefüttert werden – kommt
    #   er ungenutzt auf die Ablage, ist das Spiel verloren. Abwenden: Vorrat
    #   bezahlen → massig Kultisten (14) als Lohn. gierig_step=2: Vorrat-
    #   Kosten +2 pro Nutzung (3→5→7→9→…). Die Revolte frisst immer mehr.
    #   Kein einmalig → kehrt übers Mischen zurück.
    'aufstand_3b': {
        'type':       'danger',
        'name':       'Bauernaufstand',
        'inputs':     [('vorrat', 3, False)],
        'outputs':    [('kultist', 12, False)],
        'flags':      {'gierig', 'tödlich'},
        'danger_for': 'aufstand',
        'gierig_step': 2,
    },
    # Stufe 3c: Bürgerkrieg – keine Beute, 5× Dauerkarte auf Ablagestapel
    'aufstand_3c': {
        'type': 'option',
        'name': 'Bürgerkrieg',
        'display_tags': _TAG_AUFSTAND,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'einmalig'},
        'folgekarten': [LegeN('buergerkrieg_dauert_an', 5, 'ablage')],
        'danger_mods': [],
    },
    # Stufe 3d: Staatsstreich – Machtübernahme; schickt 3 Folgekarten ins Deck
    #   Einfügereihenfolge: pluendere_palast → ich_haue_ab → militaerantwort (ganz oben)
    'aufstand_3d': {
        'type': 'option',
        'name': 'Staatsstreich',
        'display_tags': _TAG_AUFSTAND,
        'inputs':  [(('kultist', 'kontakt'), 10, False)],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'einmalig'},
        'folgekarten': [
            Lege('pluendere_palast', 'nachziehstapel'),
            Lege('ich_haue_ab', 'nachziehstapel'),
            Lege('militaerantwort', 'nachziehstapel'),
        ],
        'danger_mods': [GefahrSetze('verdacht', 5)],
    },

    # ── Asyl-Netzwerk – Mittelknoten (Stufe 2, je 1 von 4 wählbar) ─────────────
    # Alle: uses=10 (bis zu 10 Aufnahmen), kostenlos, kein Produkt
    # (Querulant: 1 Verdacht). einmalig → nach 10 Nutzungen weg.
    # Jede Nutzung stuft die zugehörige statische Gefahr +1 (Max 10) via
    # danger_mods upgrade_n. Die Gefahren selbst stammen aus make_danger_card.
    'asyl_fluechtlinge': {
        'type': 'option',
        'name': 'Mittellose Hungerleider aufnehmen',
        'display_tags': _TAG_ASYL,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 10,
        'flags': {'operation', 'ganzer_zug', 'einmalig'},
        'folgekarten': [],
        'danger_mods': [GefahrHoch('flüchtling')],
    },
    'asyl_gelehrte': {
        'type': 'option',
        'name': 'Neidende Gelehrte aufnehmen',
        'display_tags': _TAG_ASYL,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 10,
        'flags': {'operation', 'ganzer_zug', 'einmalig'},
        'folgekarten': [],
        'danger_mods': [GefahrHoch('gelehrter')],
    },
    'asyl_adlige': {
        'type': 'option',
        'name': 'Geächtete Adlige aufnehmen',
        'display_tags': _TAG_ASYL,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 10,
        'flags': {'operation', 'ganzer_zug', 'einmalig'},
        'folgekarten': [],
        'danger_mods': [GefahrHoch('adliger')],
    },
    'asyl_querulanten': {
        'type': 'option',
        'name': 'Querulanten aufnehmen',
        'display_tags': _TAG_ASYL,
        'inputs':  [],
        'outputs': [('verdacht', 1, False)],
        'extra': None,
        'uses': 10,
        'flags': {'operation', 'ganzer_zug', 'einmalig'},
        'folgekarten': [],
        'danger_mods': [GefahrHoch('querulant')],
    },

    # ── Alte Freunde aufspüren – Altganove-Startkette ──────────────────────────
    # Stufe 1 (BASE-Karte, im Startdeck): kostet nichts, splittet in
    # Orta (Dauervorteile) ODER Titus (Notausgang/Parasit).
    'alte_freunde_aufspuren': {
        'type': 'option',
        'name': 'Alte Freunde aufspüren',
        'display_tags': _TAG_ALTE_FREUNDE,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['orta', 'titus'])],
    },
    # Stufe 2a: Orta, die Familienanwältin – kostenlos, schaltet eine
    # passive Dauerfreundschaft frei (Egbert ODER Joshua).
    'orta': {
        'type': 'option',
        'name': 'Orta, die Familienanwältin',
        'display_tags': _TAG_ALTE_FREUNDE,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['egbert', 'joshua'])],
    },
    # Stufe 2b: Titus, mein Kontakt ins Ausland – kostet 5 Geld; leitet zu
    # Titus' Suche (Intermezzo) über.
    'titus': {
        'type': 'option',
        'name': 'Titus, mein Kontakt ins Ausland',
        'display_tags': _TAG_ALTE_FREUNDE,
        'inputs':  [('geld', 5, False)],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Lege('titus_sucht')],
    },
    # Intermezzo: Titus sucht nach einigen Namen – leerer Effekt, splittet in
    # Gustav (Notausgang) ODER Rabia (Parasit).
    'titus_sucht': {
        'type': 'option',
        'name': 'Titus sucht nach einigen Namen',
        'display_tags': _TAG_ALTE_FREUNDE,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'operation'},
        'folgekarten': [Wahl(['gustav', 'rabia'])],
    },

    # ── Freundschaften (kein Operationsteil; sie sind die Früchte) ────────────
    # Egbert: aktiv. Bei Benutzung wählt der Spieler – egal aus welchem Slot –
    # eine beliebige sichtbare, nicht-passive Option, die 20% Rabatt erhält.
    'egbert': {
        'type': 'option',
        'name': 'Egbert, der Betörer',
        'inputs':  [],
        'outputs': [],
        'extra': 'egbert_betoerer',
        'uses': 1,
        'flags': {'bleibt_im_umlauf'},
        'display_tags': {
            'Freundschaft: Egbert':
                'Bei Benutzung: wähle eine beliebige sichtbare Option – sie '
                'erhält ab jetzt 20% Rabatt.',
            'Alte Freunde warten':
                'Die anderen drei Freundschaften landen ganz unten in Weitere '
                'Optionen.',
        },
        'folgekarten': [],
    },
    # Joshua: passiv. Solange sichtbar bekommt jede Nicht-Ritual-Operation
    # (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl – siehe
    # JOSHUA_OPERATIONEN) flat +3 Kontakt im Produkt.
    'joshua': {
        'type': 'option',
        'name': 'Joshua, mein treuer Buchhalter',
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'passiv', 'bleibt_im_umlauf', 'joshua_aktiv', 'speicherbar'},
        'display_tags': {
            'Freundschaft: Joshua':
                'Solange sichtbar: +3 Kontakt im Produkt jeder Nicht-Ritual-'
                'Operation (Kirchenbau, Untergrundpresse, Großer Aufstand, Asyl).',
            'Alte Freunde warten':
                'Die anderen drei Freundschaften landen ganz unten in Weitere '
                'Optionen.',
        },
        'folgekarten': [],
    },
    # Gustav: aktiv, einmalig. Lebt im Umlauf; bei Klick zahlst du 80% deines
    # aktuellen Verdachts (live berechnet) – kein Produkt. Nach Nutzung wird
    # automatisch der Zug beendet (manuelle Enter-Bestätigung); nicht klickbar,
    # wenn dieses Auto-Commit tödlich wäre.
    'gustav': {
        'type': 'option',
        'name': 'Gustav, der Zeugenschützer',
        'inputs':  [('verdacht', 0, False)],  # Live-Wert: 80% des Verdachts
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'bleibt_im_umlauf', 'abnutzung',
                  'gustav_dynamic', 'nutzung_rundenende'},
        'display_tags': {
            'Freundschaft: Gustav':
                'Gustav setzt mir eine neue Identität auf.',
            'Alte Freunde warten':
                'Die anderen drei Freundschaften landen ganz unten in Weitere '
                'Optionen.',
        },
        'folgekarten': [],
    },
    # Rabia: passiv. Solange sie sichtbar liegt, erhalten ALLE Gottesoptionen
    # live 20% Rabatt (rabatt_20). Wird sie unsichtbar, entfernt der Sync in
    # _refresh_dynamic_cards den Rabatt wieder (Marker rabia_rabatt).
    'rabia': {
        'type': 'option',
        'name': 'Rabia, ein Parasit',
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'passiv', 'bleibt_im_umlauf', 'rabia_aktiv', 'speicherbar'},
        'display_tags': {
            'Freundschaft: Rabia':
                'Solange sichtbar: alle Gottesoptionen erhalten 20% Rabatt. Beim Mischen erhältst du eine Verletzung.',
            'Alte Freunde warten':
                'Die anderen drei Freundschaften landen ganz unten in Weitere '
                'Optionen.',
        },
        'folgekarten': [],
    },
    # ── Großer Aufstand – neue Karten ──────────────────────────────────────────

    # Dauerkarte: Ausnahmezustand – recycelt Standard-Edukte, lenkt Verdacht-Upgrades um
    'buergerkrieg_dauert_an': {
        'type': 'option',
        'name': 'Der Bürgerkrieg dauert an',
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags':   {'passiv', 'immer_sichtbar', 'einmalig', 'ausnahmezustand'},
        'display_tags': {
            'Ausnahmezustand':
                'Solange sichtbar: Ressourcen im Edukt haben Recycling'
                'und du bist vor der Polizei weitestgehend geschützt.',
        },
        'folgekarten': [],
        'danger_mods': [GefahrHoch('verletzung', 3)],
    },

    # Staatsstreich-Folgekarte: Plünderung des Präsidentenpalastes
    'pluendere_palast': {
        'type': 'option',
        'name': 'Plündere den Präsidentenpalast',
        'inputs':  [],
        'outputs': [('geld', 25, False), ('reliquie', 5, False)],
        'extra':   None,
        'uses':    1,
        'flags':   {'bleibt_im_umlauf'},
        'display_tags': {},
        'folgekarten':  [],
    },

    # Staatsstreich-Folgekarte: Flucht – entfernt Militär und Palast, kostet Verletzung+Verdacht
    'ich_haue_ab': {
        'type': 'option',
        'name': 'Ich haue besser ab',
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags':   {'bleibt_im_umlauf', 'abnutzung'},
        'display_tags': {},
        'folgekarten':  [Entferne('militaerantwort'), Entferne('pluendere_palast')],
        'danger_mods':  [GefahrHoch('verletzung', 2)],
    },

    # Staatsstreich-Gefahr: Militär übernimmt – räumt Verdacht-Gefahren auf Ablage
    'militaerantwort': {
        'type':       'danger',
        'name':       'Militärantwort',
        'danger_for': 'militaer',
        'inputs':     [('kultist', 10, False), ('vorrat', 10, False)],
        'outputs':    [],
        'flags':      {'tödlich', 'gierig', 'immer_sichtbar', 'liegt_oben',
                       'militaer_uebernimmt'},
        'display_tags': {
            'Das Militär übernimmt':
                'Bei Erzeugung: alle Verdacht-Gefahren werden direkt auf die Ablage '
                'verlegt (kein Upgrade ausgelöst). Solange diese Karte irgendwo im '
                'Spiel ist: Verdacht-Gefahren bleiben beim Mischen auf der Ablage.',
        },
        'folgekarten': [],
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# GOTTESOPTIONEN (kaskadierende, level-basierte Karten)
# ─────────────────────────────────────────────────────────────────────────────
# Format: res -> (names,  [(res, basis_menge)], [(res, basis_menge)] extra_outputs)
# names: Liste von 5 Level-Titeln, die eine eskalierende Geschichte erzählen
#        und in Stufe 5 in der Beschwörung des Gottes gipfeln.
#        Level 1..5 → names[0..4]; das Level wird bei 5 gedeckelt (Stufe 5
#        bleibt erhalten und kommt erneut zurück).
# Level N: inputs = [(r, n*N, False)]
#          outputs = [(reliquie, N-1, False)] + extras×N      für N < 5
#          Stufe 5 (das Ultimative): outputs = [(reliquie, 6, False)] + extras×5
#          (Mengen werden kaufmännisch gerundet → rationale Basen erlaubt, z. B. kontakt 1.5)
# Verdacht-Gott: leeres Edukt, Produkt enthält Verdacht (Negativressource)
GOD_OPTION_BASES = {
    'geld':    ([
        'Investiere in einen kleinen Teeladen',
        'Eine Kette von Teehäusern wächst',
        'Du importierst Tee aus fernen Ländern',
        'Der Duft zieht in seine Nüstern',
        'Tsaa-Lung ringelt sich aus dem Dampf',
    ], [('geld', 3)], []),
    'vorrat':  ([
        'Kaufe ein sonderbares Ei',
        'Etwas schlüpft, und es hat Hunger',
        'Die Bestie plündert die Speisekammer',
        'Sie wächst über alle Maßen',
        'Vraghul, der Schlund, sprengt den Keller',
    ], [('vorrat', 5)], []),
    'kultist': ([
        'Ein hungriger Gast tritt ein',
        'Er nimmt nur rohes Fleisch',
        'Er frisst sich durch deine Diener',
        'Er ruft nach seinem Meister',
        'Ghaol verlangt das große Festmahl',
    ], [('kultist', 2)], []),
    'kontakt': ([
        'Stelle einen Freund dem Fremden vor',
        'Wer ihn trifft, kehrt nicht wieder',
        'Du bringst ihm einen nach dem andern',
        'Bald verbleibt dir kein Bekannter',
        'Nur noch ein Freund bleibt - Nyarlathotep',
    ], [('kontakt', 1.5)], []),
    'wissen':  ([
        'Flüstere ein Geheimnis in den Spalt',
        'Es nimmt deine Erinnerungen an',
        'Du gibst hin, was du einst wusstest',
        'Dein Wissen schwindet, seins wächst',
        "Xa'thuum quillt aus dem Spalt hervor",
    ], [('wissen', 2)], []),
    'verdacht': ([
        "Antworte der Traumerscheinung",
        'Mache ihn mit unserer Zivilisation bekannt.',
        'So lange her nun schon - wo bleibt er?',
        'Du schreist nach ihm ohne Unterlass',
        "Dein Brüllen holt ihn dir ins Haus",
    ], [], [('verdacht', 3)]),
}
GOD_OPTION_RESOURCES = ['geld', 'vorrat', 'kultist', 'kontakt', 'wissen', 'verdacht']

# ─────────────────────────────────────────────────────────────────────────────
# GEFAHREN (level-basiert, nach jedem Shuffle für die größte Ressource)
# ─────────────────────────────────────────────────────────────────────────────
# Format: res -> (names, [(res, basis_menge_pro_level)])
# names: Liste von 6 Level-Titeln, die eine eskalierende Geschichte erzählen.
#        Level 1..6 → names[0..5]; ab Level 7 wird names[5] (Stufe 6) wiederverwendet.
# Sonderfall 'reliquie': fügt Rächer der Götter ein (kein direkter Ressourcenverbrauch)
# Sonderfall 'verdacht': dynamische Kosten = razzia_cost(verdacht, level)
#   = verdacht × level / 5 (kaufm. gerundet), frei aus Geld+Kontakt zahlbar.
#   Verdachtgefahren sind immer tödlich.
GAME_OVER_TEXTS = {
    'geld': (
        "Die Gier hat dich von innen ausgehöhlt. Das Gold, das du gehäuft hast, "
        "hat deinen Geist zersetzt – und am Ende fraß sich die Gier selbst auf."
    ),
    'vorrat': (
        "Der unstillbare Hunger hat sein Recht gefordert. Was du nicht sättigen konntest, "
        "hat dich aufgefressen – bis von dir nichts blieb als ein hallender Schlund."
    ),
    'wissen': (
        "Das verbotene Wissen hat deinen Verstand zerrissen. Die Wahrheiten, nach denen "
        "du gegriffen hast, waren zu groß für einen menschlichen Geist – sie haben dich ausgelöscht."
    ),
    'kontakt': (
        "Die Einsamkeit ist vollständig. Alle, die dich hätten retten können, "
        "haben sich abgewandt – in dieser totalen Stille endete alles, was du warst."
    ),
    'kultist': (
        "Der Rivale hat gesiegt. Dein Kult löste sich auf, deine Gläubigen fanden "
        "einen neuen Herrn. Nichts bleibt als die Erinnerung an Macht, die vergangen ist."
    ),
    'reliquie': (
        "Der Zorn der Götter hat dich eingeholt. Die Mächte, die du zu bändigen glaubtest, "
        "waren nie gebändigt – ihre Vergeltung war vollständig und ohne Gnade."
    ),
    'verdacht': (
        "Das Netz hat sich geschlossen. Die Häscher des Gesetzes haben alles aufgedeckt, "
        "was du zu verbergen suchtest. Es gab keinen Ausweg – und du hast ihn nicht gefunden."
    ),
    'schwäche': (
        "Die Schwäche hat dich verschluckt. Was du für eine vorübergehende Last hieltest, "
        "fraß sich tiefer und tiefer – bis nichts mehr übrig war, das hätte widerstehen können."
    ),
    'verletzung': (
        "Der Brand hat dich verzehrt. Was als Kratzen begann, ist tief in deinen Leib "
        "gewachsen – am Ende blieb nur das schwarze Fleisch und ein letztes, langes Schweigen."
    ),
    'mond': (
        "Der Aufprall der Götter hat alles hinweggefegt. Was du für Macht hieltest, "
        "war nur geliehene Zeit – der Blutmond forderte am Ende seinen Tribut, "
        "und du hattest ihm nichts mehr entgegenzusetzen."
    ),
    'aufstand': (
        "Die Flammen, die du entfacht hast, ließen sich nicht mehr löschen. "
        "Der Aufstand hat sich verselbstständigt – und du warst das erste Hindernis, "
        "das die neue Ordnung aus dem Weg geräumt hat."
    ),
    'militaer': (
        "Das Militär hat gesprochen – und sein Urteil lautete: Auslöschen. "
        "Alles, was du aufgebaut hast, wurde mit einer einzigen Direktive zu Staub. "
        "Gegen Panzer und Verordnungen ist kein Kult gewachsen."
    ),
    'default': (
        "Dein Schicksal war besiegelt. Die Mächte, die du wachgerufen hast, "
        "haben sich gegen dich gewandt – und das Ende kam unaufhaltsam."
    ),
}

DANGER_BASES = {
    'geld':    ([
        'Ein kleiner Wunsch nach mehr',
        'Das Rechnen hört nicht mehr auf',
        'Nie genug, niemals genug',
        'Der Reichtum frisst seinen Herrn',
        'Die Gier verschlingt auch dich',
        'Am Ende blieb nur die Gier',
    ], [('geld', 3)]),
    'vorrat':  ([
        'Ein leiser Hunger meldet sich',
        'Es muss Fleisch sein',
        'Der Hunger nagt Tag und Nacht',
        'Der Schlund kennt keinen Boden',
        'Der Hunger frisst dich selbst',
        'Nur noch ein hallender Schlund',
    ], [('vorrat', 4.5)]),
    'wissen':  ([
        'Ein Gedanke verrutscht',
        'Namen lösen sich auf',
        'Risse ziehen durch den Verstand',
        'Das Vergessen frisst sich vor',
        'Der Geist erlischt in dir',
        'Nur noch gähnende Leere',
    ], [('wissen', 2)]),
    'kontakt': ([
        'Ein vertrautes Gesicht bleibt fern',
        'Hinter dem Rücken wird geflüstert',
        'Einer nach dem anderen verbraucht',
        'Die Stühle ringsum leeren sich',
        'Niemand mehr, der dich hält',
        'Eine Stille ohne Antwort',
    ], [('kontakt', 1.5)]),
    'kultist': ([
        'Ein fremder Prediger kommt',
        'Deine Gläubigen hören ihm zu',
        'Er spricht von dir, und sie nicken',
        'Er hetzt die Deinen gegen dich',
        'Die Herde zerreißt ihren Hirten',
        'Er betet zu denselben Göttern',
    ], [('kultist', 2)]),
    'reliquie':([
        'Du wurdest wahrgenommen - gleich mehrfach',
        'Sie nennen dich "Gebetsmühle"',
        'Du bist ihrer nicht würdig',
        'Ihr Zorn wächst und wächst',
        'Es stürmt ohne Ende auf dich ein',
        'Die Götter kennen kein Erbarmen',
    ], []),
    'verdacht':([
        'Eine Akte wird angelegt',
        'Ein Wagen steht zu lang vor der Tür',
        'Kennen wir den da überhaupt?',
        'Sie wissen schon zu viel',
        'Die Razzia bricht herein',
        'Alle Türen splittern zugleich',
    ], []),
    'schwäche':([
        'Schwäche',
        'Ermüdung',
        'Entkräftigung',
        'Lähmung',
        'Auflösung',
        'Auflösung',
    ], []),
    'verletzung':([
        'Eine Verletzung',
        'Eine offene Wunde',
        'Eine schwere Blutung',
        'Das Wundfieber',
        'Im Delirium',
        'Der schwarze Brand',
    ], []),
    # Mond-Gefahr (Ritual des Trabanten): Kosten level-spezifisch in make_danger_card
    'mond': ([
        'Der Blutmond kommt näher - und meine Macht wächst',
        'Die Gezeiten gehorchen meinem Willen - oder seinem?',
        'Der Mond berührt den Horizont',
        'Ich fühle mich unverwundbar - doch eines könnte mich vernichten',
        'Der Aufprall der Götter',
        'Der Aufprall der Götter',
    ], []),
    # Statische Asyl-Gefahren: Name wird in make_danger_card via
    # ASYL_DANGER_NAMES berechnet ("Hungerleider" / "2 Hungerleider" …);
    # die names-Liste hier ist ein einziger ungenutzter Platzhalter.
    'flüchtling':  (['Hungerleider'],         [('vorrat', 2)]),
    'gelehrter':   (['Neidender Gelehrter'],  [('vorrat', 3)]),
    'adliger':     (['Adliger'],              [('vorrat', 3), ('reliquie', 1)]),
    'querulant':   (['Querulant'],            [('vorrat', 2), ('geld', 1)]),
}

# Statische Asyl-Gefahren: nie tödlich, Max-Level 10.
# Flag 'statisch': kein Selbst-Upgrade beim ungenutzten Erreichen der Ablage.
# Flag 'schwindend': sinkt um 1 Level wenn abgewendet (genutzt).
# Nur über die Operation „Asyl-Netzwerk" nutzbar.
STATISCHE_GEFAHREN = {'flüchtling', 'gelehrter', 'adliger', 'querulant'}
# Singular/Plural-Paare für die dynamischen Kartennamen (make_danger_card).
# Level 1 → Singular, Level 2–10 → "N× Plural".
ASYL_DANGER_NAMES = {
    'flüchtling': ('Hungerleider',  'Hungerleider'),
    'gelehrter':  ('Neidender Gelehrter',   'Neidende Gelehrte'),
    'adliger':    ('Adliger',     'Adlige'),
    'querulant':  ('Querulant',   'Querulanten'),
}
# ∞-Produkt-Ressource je statischer Gefahr (Menge = 1 × Level; dazu flach
# +1 Kultist, der NICHT mit dem Level skaliert – siehe make_danger_card).
ASYL_DANGER_INF = {
    'flüchtling': 'vorrat',
    'gelehrter':  'wissen',
    'adliger':    'reliquie',
    'querulant':  'kontakt',
}
ALL_DANGER_RESOURCES = ['geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie', 'verdacht', 'schwäche', 'verletzung',
                        'flüchtling', 'gelehrter', 'adliger', 'querulant', 'mond']
# Die 7 klassischen Ressourcengefahren (für 'max_res'-Ziel bei Großes Sühneopfer)
RESSOURCENGEFAHREN = frozenset(['geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie', 'verdacht'])

# ─────────────────────────────────────────────────────────────────────────────
# SPEZIALOPTIONEN  – kommen NUR über Charakterstart ins Spiel, niemals durch
#                   normales Mischen.
# ─────────────────────────────────────────────────────────────────────────────
SPECIAL_CARD_DATA = {
    # Investigativreporter-Startkarte
    'verdeckter_einsatz': {
        'type': 'option',
        'name': 'Agent in Deckung',
        'inputs':  [('verdacht', 6, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags':   {'bleibt_im_umlauf'},  # ungenutzt → Ablage, nie Aufschub-Stapel
        'folgekarten': [],
    },

    # ── Substanzorakel-Startkarten ──────────────────────────────────────────────

    # "Dämmerung": passive Gefahr, die beim Erreichen der Ablage (ungenutzt)
    # die Wissen-Schwellen dauerhaft auf [0,0,2,4,...,20] setzt, sich selbst
    # zerstört und zusätzlich alle künftig erscheinenden Erleuchtungs-Karten
    # sofort auflöst. Startet oben im Deck (liegt_oben).
    'daemmerung': {
        'type':       'danger',
        'name':       'Dämmerung',
        'inputs':     [],
        'outputs':    [],
        'flags':      {'einmalig', 'passiv', 'erblindung',
                       'vertreibt_erleuchtung', 'liegt_oben'},
        'danger_for': None,
        'folgekarten': [],
    },

    # "Mein Pulver": Option im Umlauf. Setzt Wissen auf max(aktuell, 20).
    # Startet unten im Deck (liegt_unten, kurz vor Schließer). Upgraded außerdem die Schwäche-Gefahr.
    'mein_pulver': {
        'type':    'option',
        'name':    'Mein Pulver',
        'inputs':  [],
        'outputs': [],
        'extra':   'wissen_floor_20',
        'uses':    1,
        'flags':   {'bleibt_im_umlauf', 'liegt_unten'},
        'display_tags': {},
        'folgekarten':  [],
        'danger_mods':  [Gefahr('schwäche', 1)],
    },
}

# ─────────────────────────────────────────────────────────────────────────────
# CHARAKTERE  – jeder startet anders (Ressourcen, Gefahren, Sonderkarten)
# ─────────────────────────────────────────────────────────────────────────────
# start_res        : dict  Startwerte der Ressourcen (ergänzt die Standardwerte)
# start_dangers    : list  [(res, level), …]  – geordnete Startgefahren.
#                          Jeder Eintrag: Gefahrenlevel auf `level` setzen UND
#                          Gefahrenkarte sofort einmischen.
# start_deck_prios : list  [res, …]  – optionale geordnete Deck-Priorisierung.
#                          Wenn gesetzt, bestimmt diese Liste welche Optionen
#                          im Startdeck garantiert werden:
#                            1. Ressource: alle passenden einfachen Optionen
#                            2. Ressource: füllt übrige Slots (sofern noch frei) usw.
#                          Die Kartenfarbe im Menü richtet sich nach der ersten
#                          Ressource dieser Liste (sonst main_res).
#                          Wenn nicht gesetzt: Fallback auf main_res (wie bisher).
# start_cards      : list  ('resource', res, infinite)        oder
#                          ('special', key)                    oder
#                          ('raecher_eternal')                 oder
#                          ('raecher_eternal', 'ablage')  → startet auf Ablagestapel
CHARACTERS = [
    {
        'id':      'aspirant',
        'name':    'Aspirant',
        'main_res': None,
        'desc':    'Die Stadt scheint mich nicht zu brauchen. Aber wenn sich die Türen nicht von selbst öffnen, dann muss ich wohl eine eintreten.',
        'start_res':     {'geld': 5, 'vorrat': 5, 'kultist': 5, 'wissen': 5},
        'start_dangers': [],
        'start_cards':   [],
        'unlock_req':    0,
    },
    {
        'id':      'spekulant',
        'name':    'Couponschneider',
        'main_res': 'geld',
        'desc':    'Das Geld arbeitet für mich, nicht umgekehrt – das habe ich früh verstanden. Wenn es an seltenen Tagen zuhause arbeitet, höre ich es manchmal atmen.',
        'start_res':     {},
        'start_dangers': [('geld', 1)],
        'start_cards':   [('resource', 'geld', True, 15, {'liegt_oben'})],
        'unlock_req':    5,
    },
    {
        'id':      'lagerbesitzer',
        'name':    'Krämer',
        'main_res': 'vorrat',
        'desc':    'Ich werfe nichts fort, niemals. Was einmal mir gehört hat, das bleibt, auch wenn ich längst vergessen habe wofür.',
        'start_res':     {'vorrat': 13},
        'start_dangers': [],
        'start_cards':   [('insert', 'wiederverwertung')],
        'unlock_req':    10,
    },
    {
        'id':      'agent',
        'name':    'Agent',
        'main_res': 'verdacht',
        'desc':    'Gestern war ich ein anderer, glaube ich. Heute weiß ich es nicht mehr genau, und das ist wohl auch besser so.',
        'start_res':     {},
        'start_dangers': [],
        'start_cards':   [('special', 'verdeckter_einsatz'),
                          ('runde_ablage', 3)],
        'unlock_req':    15,
    },
    {
        'id':      'altganove',
        'name':    'Altganove',
        'main_res': 'kontakt',
        'desc':    'Wieder draußen, endlich. Was Autoknacker-Joe wohl macht? Ich bin auf Bewährung frei, und Kontakte haben sich immer bewährt.',
        'start_res':     {'kontakt': 20},
        'start_dangers': [('verdacht', 4)],
        'start_cards':   [('insert', 'alte_freunde_aufspuren')],
        'unlock_req':    20,
    },
    {
        'id':      'alte_weise',
        'name':    'Substanzorakel',
        'main_res': 'wissen',
        'desc':    'Seit dem Unfall lässt mich nur das Pulver wieder klar sehen. Es matert mich, aber diesen Preis zahle ich gern.',
        'start_res':     {'wissen': 8},
        'start_dangers': [],
        'start_cards':   [('special', 'daemmerung'), ('special', 'mein_pulver')],
        'unlock_req':    25,
    },
    {
        'id':      'eremit',
        'name':    'Eremit',
        'main_res': 'kultist',
        'desc':    'Wenn ich rede, wird es still, und dann sind sie auf einmal viele. Abends schicke ich sie weg, ich brauche meine Ruhe. Sozusagen.',
        'start_res':     {},
        'start_dangers': [],
        'start_cards':   [('insert', 'sie_lauschen_mir')],
        'schließer_key': 'jucken',
        'unlock_req':    30,
    },
    {
        'id':      'gefallener_engel',
        'name':    'Gefallener Engel',
        'main_res': 'reliquie',
        'desc':    'Ich habe einen Schatz aus dem Paradies gestohlen. Ein Wächter ist mir nach, und er lässt nicht mehr ab.',
        'start_res':        {'reliquie': 5},
        'start_dangers':    [],
        'start_deck_prios': ['reliquie', 'kultist'],
        'start_cards':      [('raecher_eternal', 'ablage')],
        'unlock_req':       40,
    },
    # ── DEBUG-Charakter (nur via DEBUG_CHARAKTER='debug' in config.py erreichbar) ─
    # Nie in der Charakterauswahl sichtbar ('hidden': True).
    {
        'id':       'debug',
        'name':     'DEBUG',
        'main_res': None,           # Aspirant-Hintergrundfarbe
        'desc':     'DEBUG',
        'start_res': {
            'geld': 300, 'vorrat': 300, 'kultist': 300,
            'wissen': 300, 'kontakt': 300, 'reliquie': 300,
            'verdacht': 100,
        },
        'start_dangers': [],
        'start_cards':   [],
        'unlock_req':    0,
        'hidden':        True,      # wird in run_character_select herausgefiltert
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# SPEZIALRELIQUIEN (weiterhin vorhanden, aber nicht mehr durch Götter vergeben)
# ─────────────────────────────────────────────────────────────────────────────
