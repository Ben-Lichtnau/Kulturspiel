"""Kartendaten: Optionen, Gottesoptionen, Spezialreliquien, Gefahren, einfügbare Karten."""

# ─────────────────────────────────────────────────────────────────────────────
# RESSOURCENWERTE  (für Balancierung aller Optionen)
#
#   geld = 1      vorrat = 0.65   kultist = 1.5
#   wissen = 4    reliquie = 5    kontakt = 2
#   verdacht = –1  (Negativressource: Gain ist schlecht, Entfernen ist gut)
#
# WISSEN IST EINE STUFE, KEINE WÄHRUNG (seit dem Mittellinien-Umbau):
#   Wissen wird fast nirgends mehr bezahlt, sondern nur noch VORAUSGESETZT
#   (s. VORAUSSETZUNG unten). Dafür ist es von 1,5 auf 4 gestiegen und der
#   Schließer frisst am Ende jedes Umlaufs 50 % (abgerundet).
#   Daraus folgt für die Balance alles Weitere:
#     • Bei Einkommen I pro Umlauf pendelt Wissen zwischen Tal ≈ I und
#       Spitze ≈ 2I. Eine Schwelle T ist ab I ≈ T/2 zeitweise, ab I ≈ T
#       durchgehend erfüllt. (1 Wissen zerfällt nie: floor(1/2) = 0.)
#     • Produkt-Wissen musste dadurch etwa ÷2,7 herunterskaliert werden.
#     • Echte Wissenskosten gibt es nur noch an drei Stellen: Bibliothek,
#       Gottesoption und Gefahr. Das sind die einzigen Wissenssenken neben
#       dem Verschleiß.
#
#   Erleuchtung beschwören (Insert):        +2
#   Erleuchtung + Karte entfernen (Insert): +5
#   Rächer der Götter beschwören (Insert):  –5
#   Gefahr ins Deck einfügen:               –5  (Bestrafung für den Spieler)
#
#   Gefahren-LEVEL ändern (danger_mods, Produktseite):
#     –1 Level (reduzieren/bannen): +10  pro Level   (starker Spielervorteil)
#     +1 Level (erhöhen/anfachen):  –10  pro Level   (Bestrafung)
#   ACHTUNG: Für schwäche/verletzung gilt das NICHT mehr – seit dem
#   Kaskadenumbau kosten sie Züge und Slots statt Edge-Punkte.
#   Dieselbe ±10/Level-Bewertung gilt für STARTGEFAHREN bei der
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
# VORAUSSETZUNG (recyc='req', Anzeige auf der MITTELLINIE):
#   Ein Eintrag (res, n, 'req') ist KEIN Preis, sondern eine Schwelle: du musst
#   n davon HABEN, um die Option überhaupt nutzen zu dürfen. Abgezogen wird
#   nichts. Geprüft wird vor der Zahlung – eine Option kann also leistbar und
#   trotzdem gesperrt sein.
#   Effektivkosten für die Edge-Formel = n^1,3 × Grundwert × 0,40
#   Grundmiete: Schwelle n halten kostet bei 50 % Verschleiß n/2 Wissen pro
#   Umlauf, also n × 4 × 0,50 an Wert – das wäre der Faktor 0,50 für EINE
#   Umlaufmiete. Die 0,40 sind der Abschlag dafür, dass sich mehrere Optionen
#   dieselbe Schwelle teilen.
#   ÜBERLINEAR (Exponent 1,3): die reine Miete wächst linear, die tatsächliche
#   Härte nicht. Zum einen ist das Wissenseinkommen durch die Zahl der
#   Wissenskarten im Deck gedeckelt – doppeltes Einkommen heißt, doppelt so viel
#   Deck dafür herzugeben. Zum anderen ist die Spitze flüchtig: je näher n an 2I
#   liegt, desto kleiner das Zeitfenster im Umlauf, in dem die Karte überhaupt
#   nutzbar ist. Geeicht am Lebenswerk – Schwelle 10 ergibt damit wieder genau
#   dessen alte Edge von 0,74.
#     n    2     3     4     5     6     7     10
#   Wert  3,9   6,7   9,7  13,0  16,4  20,1   31,9
#   Erlebt: 3–4 angenehm, 5 spürbar, ab 6 schwer, 10 = Maximum des Spiels.
#   Portfolio-Effekt: der Faktor gilt pro Karte, die Miete zahlst du aber nur
#   EINMAL für alle. Doppelte Schwellen sind bewusst erlaubt (sie bilden
#   Stufen, die man gemeinsam freischaltet), die Leiter soll aber gespreizt
#   bleiben – leichte Stufen unten, wenige teure oben.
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
#
#   SCHWELLENSEITE ('wissensschwelle', s. config.DUAL_PSEUDO_RES):
#   Statt zu zahlen, HEBT jede zugewiesene Einheit eine Wissensschwelle – du
#   musst so viel Wissen besitzen, verlierst aber nichts. Im Overlay ist die
#   Seite deshalb nur bis zur Höhe deines Wissens klickbar.
#   Edge-Grundwert = 4 × 0,40 = 1,60 (dieselbe Rechnung wie bei der
#   Mittellinien-Voraussetzung). Damit ist die Schwellenseite in der MIN-Regel
#   fast immer die TEURERE – sie ist ein Spezialisten-Bypass für Spieler, die
#   ihr Wissen ohnehin hochhalten, kein billiger Normalweg.
# ─────────────────────────────────────────────────────────────────────────────

# Optionsformat:
#   (name, inputs, outputs, extra, uses, flags, folgekarten, danger_mods, display_tags)
#   inputs / outputs : [(ressource, anzahl, recyc), ...]
#       ressource      → 'name'  ODER  ('res1','res2') für eine Doppelressource
#       recyc = False  → nichts
#       recyc = True   → Karte landet danach auf dem Ablagestapel
#                        (Symbol: Pfeil → Kartensymbol)
#       recyc = 'req'  → nur im Edukt: VORAUSSETZUNG statt Kosten. Wird beim
#                        Kartenbau aus inputs herausgelöst (Card.requirements)
#                        und auf der Mittellinie gezeichnet; kein Zahlungs-,
#                        Rabatt- oder Recyc-Pfad sieht den Eintrag je.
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
#                        ('wahl_wird_zu', [card_key, …]) – Auswahl-Overlay, das
#                            Gewählte ERSETZT diese Karte in-place (kein Abwurf)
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
#   WahlWirdZu([keys])         – Auswahl-Overlay, und die GEWÄHLTE Karte ersetzt
#                                diese hier in-place (WirdZu mit Auswahl). Die
#                                Karte fliegt dabei NICHT auf die Ablage, sie
#                                bleibt als neue Identität in ihrem Slot liegen.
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
def WahlWirdZu(keys):               return ('wahl_wird_zu', list(keys))
def Gefahr(res, delta):             return (res, delta)
def GefahrSetze(res, level):        return (res, 'set', level)
def GefahrHoch(res, n=1):           return (res, 'upgrade_n', n)

# 'uses': UNBEGRENZT – die Karte nutzt sich nie ab. Mechanisch ein ganz
# normaler Mehrfach-Uses-Wert (uses > 1 → Karte bleibt nach der Nutzung im
# Slot), nur eben ohne Ende: das Dekrement in _finalize_commit läuft gegen
# unendlich und ändert nichts. Der Renderer zeigt „∞" statt einer Zahl.
# Die Karte verlässt das Feld trotzdem irgendwann – nämlich wenn das
# Förderband sie hinausschiebt; wohin, sagt wie immer ihr Ausgang.
UNBEGRENZT = float('inf')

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
        'Entfache riskante, für dich persönlich gefährliche Unruhen, eskaliere und ' 'lenke sie, um sie in eine von 3 Richtungen enden zu lassen. '
        'Du könntest in einem Bauernaufstand Kultisten verdienen, deine Ressourcen ' 'trickreich im Bürgerkrieg nutzen oder dich zum Herrscher auf Lebenszeit ' 'ernennen, für ein paar Stunden wenigstens...',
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
# display_tags ist IMMER {label: tooltip}. Ein bloßes Set wird vom Renderer
# stillschweigend übersprungen (renderer.py: isinstance(..., dict)) – die Karte
# hätte dann gar keinen Chip mehr.
_TAG_JOB = {
    'Der Broterwerb':
        'Ich habe so viel Zeit, was fange ich damit an?',
}

BASE_OPTION_DATA = [

    # ── Blutmond – passive Dauerkarte (5× in Weitere Optionen) ──────────────────────
    # Kein Effekt. Wenn sichtbar: schaltet 'benötigt_blutmond'-Optionen frei.
    ('Blutmond',
     [], [],
     None, 1, {'passiv', 'immer_sichtbar','vergänglich'}, []),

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
     [('geld', 7, False)], [('wissen', 2, False)],
     None, 1, set(), []),                              # 7 → 2×4=8, edge=1.14

    # Schwelle 3 – Wissen verkauft man, ohne es zu verlieren (Abschriften).
    ('Manuskripthandel',
     [('wissen', 3, 'req')], [('geld', 7, False)],
     None, 1, set(), []),                              # 3^1.3×1.6=6.67 → 7, edge=1.05

    # ── GELD ↔ RELIQUIE ──────────────────────────────────────────────────────
    ('Antiquitätenkauf',
     [('geld', 5, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 5 → 1×5=5, edge=1.00 (Rel-Kauf-Zielband 1.0-1.1; Rundreise m. Verkauf ans Museum=7/5=1.40)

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
     [('vorrat', 11, False)], [('wissen', 2, False)],
     None, 1, set(), []),                              # 11×0.65=7.15 → 8, edge=1.12

    # Schwelle 3
    ('Präzisionszugriff',
     [('wissen', 3, 'req')], [('vorrat', 11, False)],
     None, 1, set(), []),                              # 3^1.3×1.6=6.67 → 11×0.65=7.15, edge=1.07

    # ── VORRAT ↔ RELIQUIE ────────────────────────────────────────────────────
    ('Grabungsexpedition',
     [('vorrat', 7, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 7×0.65=4.55 → 5, edge=1.10 (Rel-Kauf-Zielband 1.0-1.1; Rundreise 10/7=1.43)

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
     [('kultist', 5, False)], [('wissen', 2, False)],
     None, 1, set(), []),                              # 5×1.5=7.5 → 2×4=8, edge=1.07

    # Schwelle 2 – die niedrigste Schwelle des Spiels (1 wäre gratis: sie
    # zerfällt nie und wäre damit gar keine Bedingung).
    ('Fanatiker ausbilden',
     [('wissen', 2, 'req')], [('kultist', 3, False)],
     None, 1, set(), []),                              # 2^1.3×1.6=3.94 → 3×1.5=4.5, edge=1.14

    # ── KULTIST ↔ RELIQUIE ───────────────────────────────────────────────────
    ('Kultopfer',
     [('kultist', 3, False)], [('reliquie', 1, False)],
     None, 1, set(), []),                              # 3×1.5=4.5 → 5, edge=1.11 (Rel-Kauf-Zielband 1.0-1.1; Rundreise 4/3=1.33)

    ('Reliquie verteilen',
     [('reliquie', 1, False)], [('kultist', 4, False)],
     None, 1, set(), []),                              # 5 → 4×1.5=6, edge=1.20 (Rundreise m. Kultopfer=4.5/5=1.11)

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
    # Schwelle 5 – höchste Basisschwelle; Reliquienkauf bleibt bewusst <1.
    ('Okkulte Forschung',
     [('wissen', 5, 'req')], [('reliquie', 2, False)],
     None, 1, set(), []),                              # 5^1.3×1.6=12.96 → 2×5=10, edge=0.77

    ('Artefaktanalyse',
     [('reliquie', 2, False)], [('wissen', 3, False)],
     None, 1, set(), []),                              # 2×5=10 → 3×4=12, edge=1.20

    # ── WISSEN ↔ VERDACHT  (Verdacht-Regel)
    ('Geheimstudie',
     [], [('wissen', 2, False), ('verdacht', 7, False)],
     None, 1, set(), []),                              # +2×4=8(pos) –7(neg), edge=1.14

    # Schwelle 4 – Verdacht steht regelkonform allein im Edukt.
    ('Spuren verwischen',
     [('wissen', 4, 'req'), ('verdacht', 11, False)], [],
     None, 1, set(), []),                              # ben=11(Vd weg), cost=4^1.3×1.6=9.69, edge=1.14

    # ── WISSEN ↔ KONTAKT ─────────────────────────────────────────────────────
    # Schwelle 4 – Kontakt-Quelle bleibt bewusst <1.
    ('Informationsbörse',
     [('wissen', 4, 'req')], [('kontakt', 4, False)],
     None, 1, set(), []),                              # 4^1.3×1.6=9.69 → 4×2=8, edge=0.83

    ('Informantentum',
     [('kontakt', 3, False)], [('wissen', 2, False)],
     None, 1, set(), []),                              # 3×2=6 → 2×4=8, edge=1.33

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
     None, 1, set(), []),                              # 5 → 2×2=4, edge=0.80 (Kontakt-Quelle bewusst teuer, <1; reliquie hier im EDUKT, Rel-Kauf-Regel gilt nicht)

    ('Antiquitätenhändler',
     [('kontakt', 5, False)], [('reliquie', 2, False)],
     None, 1, set(), []),                              # 5×2=10 → 2×5=10, edge=1.00 (Rel-Kauf-Zielband 1.0-1.1; Menge statt Preis angepasst, da 1 Reliquie sich mit Kontakt-Schritten nicht ins Band trifft)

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

    # ── Operation: Großer Aufstand  (3 Stufen · linear → 3-Wege-Fächer) ───────
    #   S1 Unruhen anstiften []→[verdacht5]                            kost –
    #   S2 Eskalation [tödliche Gefahr] + Verletzung×2
    #   S3 OR  Bauernaufstand / Bürgerkrieg / Staatsstreich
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

    # Stürme die Stadtkasse: der Mob geht wirklich hinein und leert sie. Wer
    # vorneweg läuft, kommt nicht heil heraus (Verletzung +1) und der Aufruhr
    # zieht sich über mehrere Tage (zuege_3). Erste Option, die eine Infliktion
    # bewusst als PREIS nimmt statt sie als Strafe zu erleiden.
    # (Früher „Stürme das Rathaus" – der Name kollidierte mit „Werbung im
    # Rathaus"; beide Karten haben mechanisch nichts miteinander zu tun.)
    ('Stürme die Stadtkasse',
     [('kultist', 10, False)], [('geld', 20, False), ('kontakt', 5, False)],
     None, 1, {'zuege_3'}, [], [('verletzung', +1)]),   # 10×1.5=15 +Zug 0.88 +Wunde 8 = 23.88 → 20+5×3=35, edge=1.47 (über Band)

    # Speisung der Fünfzehn: Vorräte und Mittel in neue Kultisten umwandeln
    ('Speisung der Zehn bis Fünfzehn',
     [('vorrat', 10, False), ('geld', 5, False)], [('kultist', 10, False)],
     None, 1, {'benötigt_blutmond'}, []),              # 12×0.65+7=14.8 → 15×1.5=22.5, edge=1.52

    # ── GROSSTATEN MIT VERDACHT  (sehr hoher Verdacht-Einsatz, Verdacht-Regel:
    #    3 Einträge auf der vollen Seite → nicht „einfach", Weitere-Pool) ──────

    # Auferweckung der Namenlosen: die Schwelle (3 Reliquien + Blutmond) ist
    # bewusst hoch – das soll keine Karte sein, die einen aus der Patsche holt.
    # Nach der Nutzung ist der Friedhof leergeräumt: WirdZu('leerer_friedhof').
    ('Auferweckung der Namenlosen',
     [('reliquie', 2, False)], [('kultist', 17, False), ('verdacht', 7, False)],
     None, 1, {'benötigt_blutmond'}, [WirdZu('leerer_friedhof')]),
                                                       # 24×1.5=36 → 15+9=24, edge=1.50

    # Schwarze Prozession: öffentlicher Aufzug – viele Kontakte, viel Verdacht
    ('Schwarze Prozession',
     [], [('kontakt', 7, False), ('kultist', 5, False), ('verdacht', 13, False)],
     None, 1, {'benötigt_blutmond'}, []),              # Kontakt +25% (10→13): Großplay-Kontakt großzügig

    # ══════════════════════════════════════════════════════════════════════════
    # GEFAHREN-MANIPULATION  (danger_mods: –1 Level = +8 ; +1 Level = –8)
    # ══════════════════════════════════════════════════════════════════════════

    # Großes Sühneopfer: bannt die höchste aktive Ressourcengefahr um 1 Level
    ('Großes Sühneopfer',
     [(('kultist', 'reliquie'), 8, False)], [],
     None, 1, {'gierig', 'benötigt_blutmond'}, [], [('max_res', -1)]),

    # Trophäe für den Kommissar: Reliquie → Razzia-Gefahr -1
    # Flag 'gierig' (allgemein): bei jeder Nutzung steigt JEDE Eduktforderung
    # dauerhaft um +1 (Mutation auf dem Ablagestapel, bleibt über Reshuffle
    # erhalten) – funktioniert für jede Ressourcenkombination. Hier: Stufe 1 =
    # 1 Reliquie, danach 2, 3, … Die wachsenden Kosten sind direkt auf der
    # Karte sichtbar; die Effektzeile „Gierig: …" erklärt sie (Hover zeigt die
    # aktuellen Kosten).
    ('Trophäe für den Kommissar',
     [('reliquie', 1, False)], [],
     None, 1, {'gierig', 'polizei_bedingung'}, [], [('verdacht', -1)]),  # Start 5 → +8, edge=1.6 (steigt je Nutzung Richtung 1.0)

    # Ablenkungsmanöver: lautes Manöver, lockt die Polizei (Verdacht-Gefahr +1).
    # Nur nutzbar, solange die Verdacht-Gefahr < 3 ist (sonst sehen sie es kommen).
    ('Feuer im Ostflügel',
     [('geld', 1, False)], [('reliquie', 2, False), ('kontakt', 4, False)],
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
    # Dual mit Schwellenseite: Kultisten schleppen – oder du weißt, wo es steht.
    ('Plündere das Heiligtum',
     [(('wissensschwelle', 'kultist'), 4, False)], [('reliquie', 3, False)],
     None, 1, set(), [Lege('raecher_der_goetter')]),  # 4×min(1.6;1.5)=6 +Rächer 5=11 → 3×5=15, edge=1.36

    # Prophet: legt Erleuchtung oben auf Nachziehstapel
    ('Prophet',
     [('vorrat', 3, False)], [],
     None, 1, {'gierig'}, [('erleuchtung', 'nachzieh')]),

    # Großer Seher: legt Erleuchtung+ oben auf Stapel
    ('Großer Seher',
     [('reliquie', 1, False)], [],
     None, 1, {'gierig'}, [('erleuchtung_plus', 'nachzieh')]),

    ('Geistesblitz beim Gelage',
     [('vorrat', 10, False)], [('wissen', 4, True)],
     None, 1, {'benötigt_blutmond'}, []),              # 10×0.65=6.5 → 4×4×0.5=8, edge=1.23

    # Götzendienst: recycelte Reliquie leihen, Kultisten opfern → Wissen
    ('Götzendienst',
     [('reliquie', 2, True), ('kultist', 5, True)], [('wissen', 4, True)],
     None, 1, {'benötigt_blutmond'}, []),              # 2×5×0.3+5×1.5×0.3=5.25 → 4×4×0.5=8, edge=1.52

    # ══════════════════════════════════════════════════════════════════════════
    # KARTEN-MANIPULATION  – wirken auf eine ANDERE Optionskarte im Feld.
    # Nach dem Anwenden klickt der Spieler die Zielkarte an (wie Erleuchtung+).
    # Der Effekt bleibt DAUERHAFT auf der getroffenen Karteninstanz.
    # Offene Mechanik (Edge nicht sinnvoll bezifferbar) → bewusst teuer.
    # ══════════════════════════════════════════════════════════════════════════

    # Die beiden Boost-Karten zahlen als einzige Mechanik-Karten Wissen als
    # echtes EDUKT (abgezogen), nicht als Mittellinien-Schwelle: Routine baut
    # man aus dem auf, was man weiß – man verbraucht es dabei. Dafür kleine
    # Zahlen (1 / 3), die Kostenhöhe bleibt damit fast dieselbe wie unter den
    # alten Schwellen 2 (=3,9) und 5 (=13,0).

    # Bewährtes Vorgehen: +1 Nutzung für eine gewählte Option (Budget-Variante)
    ('Bewährtes Vorgehen',
     [('wissen', 1, False)], [],
     'boost_uses1', 1, set(), []),                     # 1×4=4

    # Eingespielter Ablauf: +N Nutzungen einer gewählten Option
    # (Standardfassung +5 wie früher, TESTVERSION +2 – Umschaltung in gamestate.py)
    ('Eingespielter Ablauf',
     [('wissen', 3, False)], [],
     'boost_uses2', 1, set(), []),                     # 3×4=12

    # ══════════════════════════════════════════════════════════════════════════
    # GROSSOPTIONEN 2. WELLE
    # Doppelressourcen sind hier nach der MIN/MAX-Regel bepreist (s. Kopf):
    # Dual im Edukt zum MINIMUM, Dual im Produkt zum MAXIMUM der Grundwerte.
    # ══════════════════════════════════════════════════════════════════════════

    # Der Einfall meines Lebens: die größte Option des Spiels. Wer sie zieht, hat
    # sein Wissen ein Leben lang gehortet – und löst damit zwangsläufig die
    # Abreise aus (bedingungslos, auch wenn can_start_abreise() sonst nein sagte).
    # zuege_10: der Einfall kommt nicht in einem Nachmittag. Zehn Züge am Stück,
    # der eigene plus neun automatische – die längste Zug-Karte des Spiels.
    # Schwelle 10 – sein Lebenswerk gibt man nicht aus, man muss es HABEN.
    # Die höchste Schwelle des Spiels; alles andere liegt deutlich darunter.
    ('Der Einfall meines Lebens',
     [('wissen', 10, 'req')], [('reliquie', 10, False)],
     'startet_abreise', 1, {'verbraucht', 'zuege_10'}, [], [],
     {'Beginnt die Abreise':
          'Sobald du diese Karte nutzt, beginnt das Packen – auch wenn du die '
          'üblichen Voraussetzungen (je 1 Geld, Vorrat, Reliquie) nicht '
          'erfüllst. Ab dann zählt jeder Zug.'}),
    # 10^1.3×1.6=31.92 +Zug 5.51 = 37.44 → Produkt 10×5=50, edge=1.34

    # Pfründe beim Domkapitel: erste Mehrfach-∞-Karte. Drei Dauerquellen auf
    # einmal – und damit ein fettes Ziel für die Beschlagnahmung.
    # Erschleiche dir ein Kanonikat: nicht das Einkommen ist der Witz, sondern
    # die TARNUNG – als Kleriker stehst du über Verdacht. Deshalb nur zwei
    # Einkommensquellen statt drei bunter, dafür eine dauerhafte Senkung der
    # Verdachtgefahr, die sonst keine reguläre Option kann. Preis: Bürokratie –
    # und 'gierig': jede weitere Pfründe kostet, was die vorige gekostet hat,
    # noch einmal obendrauf (14 → 28 → 42). Die erste ist ein Schnäppchen, die
    # zweite ein Investment, die dritte kauft man nicht mehr.
    ('Erschleiche dir ein Kanonikat',
     [('geld', 14, False)],
     [('geld', 3, 'inf'), ('kontakt', 2, 'inf')],
     None, 1, {'zuege_3', 'gierig'}, [], [('verdacht', -1)]),
                                                       # 14 +Zug 0.88 = 14.88 → 6.6+13.2=19.80, edge=1.33 (mit +8 für Verdachtgefahr −1: 1.87; gierig → sinkt je Nutzung)

    # Nachtmarkt am Kai: Dual im EDUKT – der Spieler zahlt, womit er will, und
    # wird Vorrat wählen. Deshalb zum MIN bepreist (34×0.65=22.1, nicht 28.05).
    # Durchwache die Nacht am Kai: stärkste Kontaktquelle des Spiels, und der
    # Preis ist genau der richtige – du hast NICHT GESCHLAFEN. Schwäche +1 heißt
    # ein Schwächeanfall im Deck, der dich immer wieder Züge kostet. Die Nacht
    # holt dich später ein.
    ('Durchwache die Nacht am Kai',
     [(('vorrat', 'geld'), 10, False)], [('kontakt', 10, False)],
     None, 1, {'zuege_3'}, [], [('schwäche', +3)]),     # 8.25(Dual Ø) +Zug 0.88 +Schwäche 3×8=24 = 33.13 → 10×3=30, edge=0.91 (unter Band)

    # Hungerpredigt: Dual im PRODUKT – der Spieler nimmt sich Kontakte (2 > 1.5).
    # Deshalb zum MAX bepreist (12×2=24, nicht 21).
    ('Hungerpredigt',
     [('vorrat', 20, False)],
     [(('kultist', 'kontakt'), 8, False)],
     None, 1, set(), []),                              # 18.2+3=21.2 → 24, edge=1.13

    # Verbring eine Nacht im Sperrarchiv: der bestochene Archivar lässt dich
    # hinein – und du kommst vier Tage später wieder raus. zuege_5 = der eigene
    # Zug plus vier automatisch bestätigte (Anzeige „5 Züge").
    ('Verbring eine Nacht im Sperrarchiv',
     [('kontakt', 5, False), ('geld', 5, False)], [('wissen', 6, False)],
     None, 1, {'zuege_5'}, []),                        # 5×3+5=20 +Zug 1.49 = 21.49 → 6×4=24, edge=1.12

    # Festmahl für den Kommissar: er isst die Speisekammer leer (Vorratsgefahr
    # +1) und vergisst dabei sehr viel. Reine Verdachtsenke – rührt die
    # Verdacht-GEFAHR bewusst nicht an, nur die Ressource.
    ('Festmahl für den Kommissar',
     [('vorrat', 16, False), ('kontakt', 3, False), ('verdacht', 23, False)], [],
     None, 1, set(), [], [('vorrat', +1)]),            # 35 → 15.6+8+8=31.6, edge=1.11

    # Gib die Heiltümer zurück: Diebesgut als „Fund" melden – Ermittlung
    # versandet, Finderlohn, und die öffentliche Geste macht respektabel.
    ('Gib die Heiltümer zurück',
     [('reliquie', 3, False), ('verdacht', 7, False)],
     [('geld', 5, False), ('kontakt', 3, False)],
     None, 1, set(), []),                              # 10+8+8=26 → 20, edge=1.30

    # Streue Salz auf die Schwelle: Panikknopf in Vorrat-Währung, parallel zum
    # Großen Sühneopfer (das in Kultisten/Reliquien zahlt). Bewusst weit unter
    # Edge 1 – Gefahrensenkung ist im Spiel grundsätzlich teuer. 'gierig': das
    # Salz wirkt beim ersten Mal, danach kennt die Schwelle den Trick
    # (30 → 60 → 90) – kein Dauer-Panikknopf.
    ('Streue Salz auf die Schwelle',
     [('vorrat', 30, False)], [],
     None, 1, {'gierig'}, [], [('max_res', -1)]),      # 8 → 19.5, edge=0.41 (sinkt je Nutzung)

    # Lies die Litanei rückwärts: einmaliges Umdrehen+Kaufen einer FREMDEN
    # Option. Die Zielkarte wird dabei NICHT verändert – Edukt/Produkt und die
    # Gefahr-Deltas werden nur bei der Auswertung invertiert gelesen.
    # Schwelle 7 – rückwärts lesen kann nur, wer die Litanei kennt.
    ('Lies die Litanei rückwärts',
     [('wissen', 7, 'req')], [],
     'flip_buy_once', 1, {'benötigt_blutmond', 'ganzer_zug'}, []),
                                                       # offene Mechanik, bewusst teuer

    # Kornkammer der Diözese: liegt nach jedem Mischen wieder oben, stirbt aber,
    # wenn du sie ungenutzt ablegst. Das Angebot kommt wieder – die Ernte nicht.
    ('Kornkammer der Diözese',
     [('geld', 10, False)], [('vorrat', 20, False)],
     None, 1, {'vergänglich', 'liegt_oben'}, []),      # 10 → 13, edge=1.30

    # ══════════════════════════════════════════════════════════════════════════
    # DER BROTERWERB – die Jobkarte
    # ══════════════════════════════════════════════════════════════════════════
    # Die einzige Karte mit 'in_starthand': sie liegt garantiert im Startdeck
    # und dank 'liegt_oben' nach jedem Mischen ganz vorne. Sie hat weder Edukt
    # noch Produkt – ihr ganzer Inhalt ist die Wahl: einer von sechs Berufen
    # ERSETZT sie in-place (kein Abwurf), und der Beruf bleibt danach für immer
    # im Umlauf. Bis der Spieler wählt, kommt das Angebot bei jedem Mischen
    # wieder ('bleibt_im_umlauf' + 'liegt_oben').
    #
    # Edge-Bewertung: keine. Die Karte selbst tauscht nichts – die Bilanz steckt
    # in den sechs Berufen (siehe INSERT_CARD_DATA, Abschnitt BERUFE).
    ('Mein täglich Brot?',
     [], [],
     None, 1, {'bleibt_im_umlauf', 'liegt_oben', 'in_starthand'},
     [WahlWirdZu(['job_tageloehner', 'job_matrose','job_selbstversorger', 'job_grube',
                  'job_dockarbeiter', 'job_horcher'])], [],
     _TAG_JOB),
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
    'Stürme die Stadtkasse',
    'Auferweckung der Namenlosen',
    'Speisung der Fünfzehn',
    'Feuer im Ostflügel',
    'Großes Sühneopfer',
    'Plündere das Heiligtum',
    'Götzendienst',
    # 2. Welle
    'Der Einfall meines Lebens',
    'Erschleiche dir ein Kanonikat',
    'Durchwache die Nacht am Kai',
    'Hungerpredigt',
    'Verbring eine Nacht im Sperrarchiv',
    'Festmahl für den Kommissar',
    'Gib die Heiltümer zurück',
    'Streue Salz auf die Schwelle',
    'Lies die Litanei rückwärts',
    'Kornkammer der Diözese',
]

# ─────────────────────────────────────────────────────────────────────────────
# TUTORIAL_OPTION_DATA – die Übungskarten des Tutorials
#
# Bewusst eigene, sehr billige Karten: Teil 1 des Tutorials soll seine zwei
# Reliquien in wenigen Zügen erreichen, dafür taugt keine Karte aus dem echten
# Kurs. Sie stehen HIER statt inline im Tutorialcode, damit sie eine Quelle
# haben, die auch das Übersetzungs-Audit findet (_dev/_check_translations.py).
#
# TUTORIAL_CHOICE_PAIRS bündelt sie zu Wahlkarten – genau wie im echten Spiel,
# wo fast jede einfache Option als Hälfte einer Wahlkarte hereinkommt. Das
# erste Paar (Index 0) ist die Demokarte des Wahlkarten-Kapitels; die übrigen
# vier bilden das Startdeck.
# ─────────────────────────────────────────────────────────────────────────────
TUTORIAL_OPTION_DATA = {
    # Demo-Paar: die allererste Karte, die der Spieler zu Gesicht bekommt.
    # Beide Hälften kosten 1 und geben 2 – der Unterschied ist allein die
    # Ressource, damit die Wahl auf einen Blick lesbar ist.
    'Tagesmarkt':           ([('geld',    1, False)], [('vorrat',  2, False)]),
    'Kanzelrede':           ([('vorrat',  1, False)], [('kultist', 2, False)]),
    # Startdeck
    'Günstige Lieferung':   ([('geld',    1, False)], [('vorrat',  2, False)]),
    'Anwerbung':            ([('geld',    1, False)], [('kultist', 2, False)]),
    'Kultpredigt':          ([('vorrat',  2, False)], [('kultist', 3, False)]),
    'Fundus auffüllen':     ([('geld',    1, False)], [('vorrat',  1, False),
                                                       ('kultist', 1, False)]),
    'Verborgene Gabe':      ([('vorrat',  2, False)], [('reliquie', 1, False)]),
    'Kultopfer':            ([('kultist', 2, False)], [('reliquie', 1, False)]),
    'Ritualvorbereitungen': ([('geld',    2, False)], [('kultist', 2, False),
                                                       ('wissen',  2, False)]),
    'Reichliches Kultopfer':([('kultist', 3, False)], [('reliquie', 2, False)]),
}

TUTORIAL_CHOICE_PAIRS = [
    ('Tagesmarkt',           'Kanzelrede'),            # Demokarte
    ('Günstige Lieferung',   'Anwerbung'),             # gleicher Preis, andere Ware
    ('Kultpredigt',          'Fundus auffüllen'),      # viel auf einmal vs. breit
    ('Verborgene Gabe',      'Kultopfer'),             # dieselbe Reliquie, zwei Wege
    ('Ritualvorbereitungen', 'Reichliches Kultopfer'), # aufbauen vs. abkassieren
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
    # Aufstand (aufstand_eskalation und 3b sind Gefahren → keine Operationen)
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
#   formel_teile– die Anzeigezeile als TOKEN-Liste statt als fertiger Satz:
#                 ein String ist ein Operator ('+', '='), ein Paar
#                 (kurzname, insert_key) ist ein Kartenverweis. Nur so kann der
#                 Renderer jeden Namen einzeln hoverbar machen (Hover zeigt die
#                 gemeinte Karte) – als ein einziger übersetzter Satz war die
#                 Zeile stumm: „Verbreiten" und „Beschlagnahmung" nannten
#                 Karten, die man nirgends nachschlagen konnte.
#                 Die Kurznamen sind absichtlich kurz (die vollen Kartennamen
#                 sprengen die Kartenbreite) und werden einzeln übersetzt.
# ─────────────────────────────────────────────────────────────────────────────
KOMBI_GROUPS = {
    'kellerverlag_fertig': {
        'members': ('kellerverlag_druckerei_bereit', 'kellerverlag_netz_bereit'),
        'folgekarten': (Lege('beschlagnahmung'),
                        Lege('kellerverlag_kopieren')),
        'formel_teile': (('Druckerei',      'kellerverlag_druckerei_bereit'),
                         '+',
                         ('Netzwerk',       'kellerverlag_netz_bereit'),
                         '=',
                         ('Verbreiten',     'kellerverlag_kopieren'),
                         '+',
                         ('Beschlagnahmung', 'beschlagnahmung')),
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
# RASEREI – Eremiten-Sondergefahr. Drei Zahlen, eine Quelle:
#   RASEREI_KOSTEN            = feste Dual-Menge vorrat/kultist im Edukt.
#                               (Früher dynamisch = aktuelle Kultistenzahl; das
#                               machte die Karte bei vollem Stall unbezahlbar.)
#   RASEREI_VERDACHT_JE_KULTIST = Verdacht je Kultist, den man statt Vorrat wirft.
#   RASEREI_BASIS             = Grundzahl der beim Reshuffle eingemischten
#                               Raserei; dazu kommen Vorrat-Gefahrenlevel und
#                               die Kultistenzahl zum Zeitpunkt des Reshuffles.
# Gelesen von gamestate (_fire_card_creation_effects, _apply_slot_card,
# preview_after_selection) und renderer (draw_raserei_product).
# ─────────────────────────────────────────────────────────────────────────────
RASEREI_KOSTEN              = 3
RASEREI_VERDACHT_JE_KULTIST = 10
RASEREI_BASIS               = 2

# Was das Auskurieren EINER Wunde kostet (plus einen ganzen Zug, s. Flag
# zuege_1 auf 'meine_wunde'). EINZIGE Quelle: das Edukt der Wundenkarte, ihr
# Tooltip und der Tutorialtext lesen alle von hier.
WUNDE_HEIL_VORRAT = 10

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

    # 'vergänglich': die Erleuchtung überdauert ihren Durchlauf nicht. Sie ist
    # passiv, kann also nie genutzt werden – der Push-off ist ihr einziger
    # Ausgang, und dort wird sie zerstört (X) statt ins Archiv zu wandern. Ein
    # Archiv voller abgebrannter Erleuchtungen ergab keinen Sinn: dort holt man
    # Karten zurück, und zurückholen lässt sich ein Augenblick nicht.
    'erleuchtung': {
        'type': 'option',
        'name': 'Erleuchtung',
        'inputs': [],
        'outputs': [],
        'extra': 'erleuchtung',
        'uses': 1,
        'flags': {'passiv', 'immer_sichtbar', 'vergänglich'},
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

    # ── BERUFE – die sechs Ergebnisse von „Mein täglich Brot?" ────────────────
    # Alle sechs sind gleich gebaut: kein Edukt, Ertrag aus dem Nichts, bezahlt
    # allein in ZÜGEN (zuege_N = der eigene Zug plus N−1 automatische). Alle
    # bleiben_im_umlauf – also / (Nutzung) und / (ungenutzt): der Beruf geht nie
    # verloren, er kommt jeden Deckumlauf wieder.
    # uses = UNBEGRENZT: ein Beruf nutzt sich nicht ab. Er bleibt nach der
    # Nutzung im Slot und lässt sich in jeder Runde erneut ausüben, solange das
    # Förderband ihn nicht hinausgeschoben hat. Wie oft das pro Auftritt gelingt,
    # regelt allein seine Zugzahl: ein 8-Züge-Beruf rückt je Nutzung um acht
    # Slots weiter, ein 3-Züge-Beruf nur um drei.
    #
    # Die Wahl ist EINMALIG und ENDGÜLTIG (WahlWirdZu ersetzt die Jobkarte
    # in-place) – der gewählte Beruf begleitet die ganze Partie.
    #
    # BEWERTUNG (Edge-Formel; ZUGPREIS = 0,40 · 1,3^n für n GANZE Züge, also
    # fast gratis bei ein paar Zügen und erst bei langen Karten wirklich teuer;
    # eine Wunde zählt wie eine Gefahrenstufe mit −8). Stand 2026-08-09,
    # nachgerechnet mit dem Faktor 0,40 (vorher 0,50). Gegenprobe der Formel an
    # den geeichten zuege_-Karten: Sperrarchiv 1.12, Kanonikat 1.33, Einfall
    # meines Lebens 1.34 – alle im Zielband 1.05–1.35. Der kleinere Faktor
    # verschiebt diese Karten kaum (ihre Kosten stecken in Ressourcen), die
    # Berufe dagegen um rund ein Viertel: sie zahlen ja NUR in Zügen.
    #
    #   Beruf             n  Zugpreis  Sonst.  Kosten  Ertrag              Edge  Pkt/Zug
    #   Grube             1     0.52    −8 Wunde  8.52  3 kontakt  = 9.00   1.06    9.00
    #   Selbstversorger   2     0.68      –      0.68  1 vorrat∞  = 1.43   2.12    0.72
    #   Tagelöhner        3     0.88      –      0.88  2 geld     = 2.00   2.28    0.67
    #   Dockarbeiter      4     1.14    −1 Verd.  2.14  1 reliquie = 5.00   2.33    1.25
    #   Matrose           8     3.26      –      3.26  8 geld     = 8.00   2.45    1.00
    #   Horcher           4     1.14      –      1.14  1 wissen   = 4.00   3.50    1.00
    #
    # Wollte man jeden Beruf aufs Zielband 1,10 zwingen, dürften die Erträge nur
    # wert sein: Grube 9,37 · Selbstversorger 0,74 · Tagelöhner 0,97 ·
    # Dockarbeiter 2,35 · Matrose 3,59 · Horcher 1,26.
    # Im Beltane-Modus verdoppelt cards.make_insert_card alle Erträge; dort
    # verdoppeln sich auch diese Edges (s. difficulty.job_output_factor).
    #
    # Nach dem Ausgleich vom 2026-08-09 (Selbstversorger 3→2 Züge, Horcher
    # 3→4 Züge, Dockarbeiter +1 Verdacht ins Produkt) liegen fünf der sechs
    # eng beieinander (1,06–2,45). Einziger verbliebener AUSREISSER ist der
    # HORCHER mit 3,50 – und der Grund ist nicht die Zahl, sondern die Ressource:
    # Wissen ist keine Währung, sondern eine Stufe, die der Schließer jeden
    # Umlauf halbiert. Ein dauerhafter Hahn hält den Wissensstand allein schon
    # auf der Höhe der Slot-Schwellenleiter.
    #
    # Der zweite, ehrlichere Vergleich steht in der letzten Spalte: Ertrag JE
    # ZUG. Daran gemessen liegen alle sechs zwischen 0,67 und 1,25 (die Grube
    # außen vor, sie zahlt ja nicht in Zügen) – ein Zug in einer echten Option
    # ist deutlich mehr wert. Das ist die Bremse, die die Edge-Spalte nicht
    # zeigt: der Beruf bleibt der Notnagel für die tote Hand.
    #
    # Zwei weitere Stellen, an denen die Zahl das Bild verfehlt – bewusst so
    # stehengelassen, nicht vergessen:
    #
    # DIE GRUBE ist die einzige, deren Kosten nicht aus Zügen bestehen, und
    # sieht mit 1.06 deshalb am zahmsten aus. Sie zahlt aber in KONTAKT, laut
    # Ressourcen-Profil der strukturell knappsten Ressource (Kaufkurse
    # 0.80–0.88), und ist die einzige bestandsunabhängige Quelle davon: kein
    # Edukt, nur eine Wunde. Rechnet man deren Heilung mit (WUNDE_HEIL_VORRAT
    # + 1 Zug), steht ein dauerhafter Wechselkurs Vorrat→Kontakt. Dazu läuft
    # ihre Wunde über _begleiter_delta, wird also von einem Wächter abgefangen
    # – mit Wächter im Feld ist sie zehnmal ein reiner Gewinn ohne Nachteil.
    #
    # DER SELBSTVERSORGER sieht je Zug am schwächsten aus (0,72) und ist doch
    # der einzige Beruf, der KOMPOUNDIERT: jede Nutzung legt dauerhaft eine
    # ∞-Vorratskarte ins Deck, die ab dann jeden Umlauf zahlt. Der ×2.2-Faktor
    # der Formel ist für einmalige Anschaffungen geeicht, nicht für einen
    # unbegrenzten Hahn. Gegengewicht ist die Deckverstopfung.
    #
    # MATROSE vs. TAGELÖHNER – dieselbe Ressource, zwei Rhythmen. Der
    # Durchsatz auf dem 12-Slot-Band: der Tagelöhner kostet 3 Bandplätze je
    # Auszahlung, arbeitet also pro Auftritt bis zu viermal (≈8 Geld je Umlauf),
    # der Matrose 8 – er kommt auf zwei Heuern (≈16 Geld), braucht dafür aber
    # auch mehr Züge. Je Zug liegt er damit vorn (1,00 zu 0,67). Sein Preis ist
    # die Blindzeit: sieben automatische Zugbestätigungen ohne Eingriffs-
    # möglichkeit schieben fast die gesamte sichtbare Hand ungenutzt hinaus und
    # lassen die Gefahren weiterlaufen. Er ist damit kein besserer Tagelöhner,
    # sondern ein anderes Werkzeug: der Klumpen für den einen großen Kauf.
    'job_tageloehner': {
        'type':    'option',
        'name':    'Tagelöhner',
        'inputs':  [],
        'outputs': [('geld', 2, False)],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_3'},
        'display_tags': {
            'Beruf':
                'Habe ich heute ein paar Stunden? Ich könnte mich ausbeuten lassen.',
        },
    },
    
    # Der Matrose ist der Gegenentwurf zum Tagelöhner: dieselbe Ressource, aber
    # als KLUMPEN statt als Rinnsal. Er ist der einzige Beruf, dessen Zugzahl
    # (10) fast die ganze Bandlänge (SLOT_COUNT = 12) frisst – eine Heuer, und
    # das Band ist durchgelaufen. Genau das ist sein Charakter: man ist eben weg.
    'job_matrose': {
        'type':    'option',
        'name':    'Matrose',
        'inputs':  [],
        'outputs': [('geld', 8, False)],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_8'},
        'display_tags': {
            'Beruf':
                'Eine Heuer, eine Fahrt. Wenn ich wiederkomme, liegt hoffentlich '
                'ein Stein noch auf dem anderen.',
        },
    },

    'job_selbstversorger': {
        'type':    'option',
        'name':    'Selbstversorger',
        'inputs':  [],
        'outputs': [('vorrat', 1, 'inf')],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_2'},
        'display_tags': {
            'Beruf':
                'Man erntet, was man sät. Immer wieder.',
        },
    },

    'job_grube': {
        'type':    'option',
        'name':    'Aufpasser in der Grube',
        'inputs':  [],
        'outputs': [('kontakt', 3, False)],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_1'},
        'danger_mods': [Gefahr('verletzung', +1)],
        'display_tags': {
            'Beruf':
                'Hier treffen Fäuste auf Fäuste, manchmal auf Nasen, alles gegen Geld oder Bier. Tja, man lernt hier so einiges Gesindel kennen. Ich soll den Laden zusammenhalten und notfalls eine ausbrechende Faust gewaltsam stoppen.',
        },
    },

    'job_dockarbeiter': {
        'type':    'option',
        'name':    'Dockarbeiter',
        'inputs':  [],
        # Der Verdacht steht im PRODUKT, nicht im Edukt: du BEKOMMST ihn.
        # Diebesgut aus zerbrochenen Kisten bleibt nicht unbemerkt.
        'outputs': [('reliquie', 1, False), ('verdacht', 1, False)],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_4'},
        'display_tags': {
            'Beruf':
                'Aus Übersee kommen seltsame Kisten, und '
                'nicht alles, was aus einer zerbrochenen fällt, wird vermisst.',
        },
    },

    'job_horcher': {
        'type':    'option',
        'name':    'Horcher auf eigene Faust',
        'inputs':  [],
        'outputs': [('wissen', 1, False)],
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_4'},
        'display_tags': {
            'Beruf':
                'Der Horcher an der Wand - '
                'Hält bald den Hebel in der Hand.',
        },
    },

    # ── Schwächeanfall – Begleitkarte der Schwäche-Kaskade ────────────────────
    # Entsteht bei JEDER Schwäche-Stufe einmal. Passiv, also nie benutzbar –
    # ihre Züge feuern ausschließlich beim ungenutzten Rausschieben (siehe
    # gamestate._arrive_destroyed_effects). Bleibt im Umlauf, bis die
    # Schwäche-Gefahr einmal abgewendet wird; dann zerspringen alle Anfälle.
    'schwaecheanfall': {
        'type':    'option',
        'name':    'Ein Schwächeanfall',
        'inputs':  [],
        'outputs': [],
        'uses':    1,
        # NICHT passiv: der Anfall lässt sich ausschlafen. abnutzung = verbraucht
        # sich nur bei Nutzung; ungenutzt bleibt er im Umlauf und kostet dort
        # weniger (zuege_ungenutzt_3), dafür bei jedem Durchlauf erneut.
        'flags':   {'bleibt_im_umlauf', 'abnutzung', 'zuege_6',
                    'zuege_ungenutzt_3', 'immer_sichtbar'},
        'display_tags': {
            'Schwächeanfall':
                'Nutzen = ausschlafen: kostet 5 Züge, dann ist der Anfall für '
                'immer weg. Liegen lassen kostet nur 3 Züge – aber bei jedem '
                'Umlauf aufs Neue.',
        },
    },

    # ── Meine Wunde – Vorlage für den 12er-Wundenpool ─────────────────────────
    # EINE Datenquelle für Name und Tooltip; cards.make_wunde_card baut daraus
    # die 12 Exemplare und stempelt nur den Fixplatz (1–12) auf. Nie direkt per
    # Folgekarte platziert – gamestate._place_wunde ist der einzige Erzeuger.
    #
    # Der Heilpreis steht in WUNDE_HEIL_VORRAT (oben) und wird von dort in das
    # Edukt UND in den Tooltip eingesetzt. Er stand früher dreifach im Klartext
    # – im Edukt, im Tooltip und im Tutorialtext – und lief prompt auseinander:
    # das Edukt sagte 10, die beiden Texte 7, und das Tutorial legte 7 Vorrat
    # bereit, mit denen sich die Wunde gar nicht heilen ließ.
    'meine_wunde': {
        'type':    'option',
        'name':    'Meine Wunde',
        'inputs':  [('vorrat', WUNDE_HEIL_VORRAT, False)],
        'outputs': [],
        'uses':    1,
        # NICHT passiv: die Wunde lässt sich auskurieren (WUNDE_HEIL_VORRAT + 1 Zug,
        # danach kehrt sie ins Wunden-Deck zurück – s. gamestate._finalize_commit).
        # Der Preis liegt bewusst im MATERIAL statt in der Zeit: so kostet die
        # Verletzungskaskade Vorrat und die Schwächekaskade Züge, und die beiden
        # bleiben unterscheidbar. Fester Preis, absichtlich nicht mit der Zahl
        # der Wunden skalierend.
        # abnutzung = verbraucht sich nur bei Nutzung. immer_sichtbar, weil sie
        # nie verdeckt liegen soll – sie blockiert ja sichtbar einen Platz.
        'flags':   {'bleibt_im_umlauf', 'abnutzung', 'zuege_1', 'immer_sichtbar'},
        'display_tags': {
            'Meine Wunde':
                'Blockiert dauerhaft ihren Slot – andere Karten überspringen '
                f'ihn. Auskurieren kostet {WUNDE_HEIL_VORRAT} Vorrat und 1 Zug, '
                'danach ist der Platz wieder frei und die Wunde geht zurück '
                'ins Deck.',
        },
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
                'Solange diese Karte sichtbar liegt, bringt jeder Zug '
                '+1 Kultist. Die automatischen Züge einer Zug-Karte zählen '
                'mit – eine „5 Züge"-Karte predigt fünfmal.',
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
        'display_tags': {
            'Eine Vorahnung':
                'Keine meiner Schäfchen sollten sich heute Nacht im Stall '
                'befinden.',
        },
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
        # Edukt ist FEST: 3 Einheiten Dual vorrat/kultist. Wer mit Vorrat
        # bezahlt, kommt sauber davon; wer Kultisten wirft, zahlt im Produkt.
        'inputs':  [(('vorrat', 'kultist'), RASEREI_KOSTEN, False)],
        'outputs': [],   # dynamisch: ('verdacht', 10×kultisten_gewählt, False)
        'flags':   {'einmalig', 'raserei_dynamic',
                    'unsägliches_verlangen'},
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

    # ── Startkarte Gefallener Engel – „die Abreise läuft bereits" ─────────────
    # Rein deklarativ: sie hat keinen Effekt und keine Kosten. Ihr einziger
    # Zweck ist, dem Spieler die schon zu Spielbeginn gestartete Abreise zu
    # erklären (die Abreise selbst schaltet gamestate._apply_character an).
    # liegt_oben, damit sie im ersten Zug erscheint; immer_sichtbar, weil sie
    # sonst hinter der Wissensschwelle von Slot 1 verdeckt läge und ihre
    # einzige Aufgabe gar nicht erfüllen könnte. einmalig: sie ist eine
    # Ansage, keine Dauerkarte – nach dem ersten Herausschieben ist sie weg.
    'euch_geb_ich_nimmer_her': {
        'type':    'option',
        'name':    "Euch geb' ich nimmer her",
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags':   {'passiv', 'immer_sichtbar', 'liegt_oben', 'einmalig'},
        'display_tags': {
            'Mein Los': 'Etwas ist mir auf der Spur. Ich sollte aufbrechen.',
        },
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
        'outputs': [('reliquie', 1, False), ('wissen', 1, False)],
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
        'outputs': [('kultist', 12, 'inf')],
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
    #
    # Was die Mond-Gefahr danach tut, steht in cards.make_danger_card: sie ist
    # auf JEDER Stufe passiv (nicht abwendbar) und läuft hoch, bis sie ab Lv.4
    # zum Schützer wird. Verbrauchst du dessen Leben, zieht der Blutmond weiter
    # und blutmond_haelt_an verschwindet – der einzige Ausgang. Lv.5 ist tödlich.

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
        'inputs':  [],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags': {'ritual', 'benötigt_blutmond', 'operation'},
        'folgekarten': [Lege('trabant_stillstand')],
        'danger_mods':  [GefahrHoch('verletzung', 2)],
        'ritual_gruppe': 'trabant',
    },
    # Pfad B – Sternenwissen (Stufe 2, kein benötigt_blutmond)
    'trabant_sterne': {
        'type': 'option',
        'name': 'Durch Sternenwissen erzwingen',
        'display_tags': _TAG_TRABANT,
        # Schwelle 6 – Sternenwissen besitzt man, man gibt es nicht aus. Teurer
        # als Pfad A (1 Reliquie), dafür ohne Blutmond-Gate und ohne Verletzung.
        'inputs':  [('wissen', 6, 'req'), ('reliquie', 1, False)],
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
        # Steinmaterial schleppen – oder wissen, wie man ihn formt. Volle 15 über
        # die Schwelle deckbar: Wissen türmt sich im Spiel deutlich höher auf,
        # als die Gleichgewichtsrechnung (Spitze ≈ 2×Einkommen) nahelegt – 30+
        # sind erreichbar, also ist 15 ein echtes Angebot und keine Zierde.
        'inputs':  [(('wissensschwelle', 'vorrat'), 15, False)],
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
    # Letzte Stufe: der Spiegel entsteht – und zeichnet den, der ihn weiht.
    # Zwei Schwarze Wunden, also zwei Slots, die für immer belegt bleiben.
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
        'schwarze_wunden': 2,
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
        # Schmiedelohn zahlen – oder wissen, wie man sie selbst schmiedet.
        'inputs':  [(('geld', 'wissensschwelle'), 10, False)],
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
        'outputs': [('vorrat', 5, False), ('wissen', 2, False), ('reliquie', 5, False)],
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
            # „Objekt der Durchsuchungen" steht NICHT mehr als Flag hier: das
            # Entfernen der Beschlagnahmung passiert beim Push-off (vergänglich
            # → zerstört, s. gamestate._arrive_destroyed_effects) und gehört
            # damit nach der Leitregel in die Effektzeile unten, nicht nach oben.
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
        'folgekarten': [Wahl(['aufstand_3b',
                          'aufstand_3c', 'aufstand_3d'])],
        'danger_mods': [GefahrHoch('verletzung', 2)],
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
    # Stufe 3c: Bürgerkrieg anzetteln – keine Beute, legt die Dauerkarte
    # "Der Bürgerkrieg dauert an" oben auf den Nachziehstapel.
    'aufstand_3c': {
        'type': 'option',
        'name': 'Bürgerkrieg',
        'display_tags': _TAG_AUFSTAND,
        'inputs':  [],
        'outputs': [],
        'extra': None,
        'uses': 1,
        'flags': {'einmalig'},
        'folgekarten': [Lege('buergerkrieg_dauert_an', 'nachziehstapel')],
        'danger_mods': [],
    },
    # Stufe 3d: Staatsstreich – Machtübernahme; schickt 3 Folgekarten ins Deck
    #   Einfügereihenfolge: pluendere_palast → ich_haue_ab → militaerantwort (ganz oben)
    #   Die Gefahrenzeile („Razzia-Gefahr → Lv.5") steht bewusst ZULETZT: die
    #   drei Folgekarten sind die eigentliche Handlung, der Verdacht ist ihr
    #   Nachhall. Das erledigt der Rang der Setz-Effekte (s. _gefahr_effekte).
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
    # (Querulant: 1 Verdacht). einmalig → nach 10 Nutzungen weg – und ebenso
    # ungenutzt: die Aufnahmestelle wandert NICHT ins Archiv, sondern vergeht
    # (Ausgänge X / X). Dafür schlägt 'einmalig' in disposition_from_flags das
    # 'operation' dieser Karten.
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
                'Die anderen drei Freundschaften landen ganz unten in der '
                'Fernen Zukunft.',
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
                'Die anderen drei Freundschaften landen ganz unten in der '
                'Fernen Zukunft.',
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
                'Die anderen drei Freundschaften landen ganz unten in der '
                'Fernen Zukunft.',
        },
        'folgekarten': [],
    },
    # Rabia: passiv. Solange sie sichtbar liegt, erhalten ALLE Gottesoptionen
    # UND alle abkaufbaren Gefahren live 20% Rabatt (rabatt_20, Ziele s.
    # gamestate._rabia_ziel). Wird sie unsichtbar, entfernt der Sync in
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
                'Solange sichtbar: alle Gottesoptionen und alle abwendbaren Gefahren erhalten 20% Rabatt. Beim Mischen erhältst du eine Verletzung.',
            'Alte Freunde warten':
                'Die anderen drei Freundschaften landen ganz unten in der '
                'Fernen Zukunft.',
        },
        'folgekarten': [],
    },
    # ── Großer Aufstand – neue Karten ──────────────────────────────────────────

    # Dauerkarte, aktiv: kein Passiv mehr. Edukt 10 Kultist + 10 Kontakt sind
    # die "Bailout"-Kosten – wer zahlt, löscht die Karte einfach aus (Ausgang
    # X, disposition 'abnutzung'). Wer sie stattdessen ungenutzt schiebt
    # (Ausgang /, 'bleibt_im_umlauf' routet auf Ablage statt Archiv): DREI
    # eigene Effektzeilen, alle bei Pushoff, alle übers Effektsystem (nicht
    # als Chip oben):
    #   1) Verdacht-Gefahr → Lv.0            (ungenutzt_danger_mods, generisch)
    #   2) Beschlagnahmung-Karte zerstört    (ungenutzt_folgekarten, generisch)
    #   3) N× zufällig ein Übeltäter ins Deck (buergerkrieg_ende-Flag, eigene
    #      Effektzeile in cards.derive_effekte – kein Verb für "zufällig
    #      mischen" vorhanden, daher wie schwarze_wunden/statisch_verdacht:
    #      Flag steuert Wirkung UND Anzeige). N startet bei BUERGERKRIEG_START
    #      und wächst mit JEDEM Push-off um 1 (Zähler card.buergerkrieg_n).
    #      Die Effektzeile zeigt nur die aktuelle Zahl, ohne das Wachstum zu
    #      erklären – wer die Karte ein zweites Mal sieht, sieht es selbst.
    # Dispatch für 1+2+3 gemeinsam in gamestate._arrive_normal_landing
    # (ungenutzt-Zweig).
    'buergerkrieg_dauert_an': {
        'type': 'option',
        'name': 'Der Bürgerkrieg dauert an',
        'inputs':  [('kultist', 10, False), ('kontakt', 10, False)],
        'outputs': [],
        'extra':   None,
        'uses':    1,
        'flags':   {'abnutzung', 'bleibt_im_umlauf', 'immer_sichtbar',
                    'liegt_oben', 'buergerkrieg_ende'},
        'folgekarten': [],
        'ungenutzt_folgekarten': [EntferneEins('beschlagnahmung')],
        'danger_mods': [],
        'ungenutzt_danger_mods': [GefahrSetze('verdacht', 0)],
    },

    # ── Übeltäter – vier Sondergefahren, die "Der Bürgerkrieg dauert an" oben
    # ins Deck mischt. Alle: CT_DANGER, 'abnutzung' (bezahlt → zerstört (X),
    # ungenutzt geschoben → Ablage (/) mit Sonder-Pushoff-Effekt, s.
    # gamestate._arrive_pushed_danger). immer_sichtbar, damit die Bedrohung nie
    # unbemerkt bleibt. danger_for='buergerkrieg' (kein Kaskadentyp, wie
    # 'aufstand'/'militaer' – kaskaden_gefahr wird hier nie gesetzt).
    # Pushoff-Schaden läuft NICHT über display_tags (die sind für Auren/
    # Dauereigenschaften, oben als Chip), sondern übers Effektsystem (unten als
    # Effektzeile, wie jede andere Gefahr): Schläger nutzt dafür das
    # bestehende `ungenutzt_danger_mods` (generisch über _gefahr_effekte
    # angezeigt + generisch in gamestate._arrive_pushed_danger dispatcht).
    # Dieb/Schwarzassasin/Blender haben keinen passenden Gefahr-Verb (sie
    # verändern Ressourcenbestand direkt, keine Gefahrstufe) – dafür je ein
    # eigenes Flag, das sowohl die Effektzeile (cards.derive_effekte) als auch
    # den Dispatch (gamestate._arrive_pushed_danger) steuert – dieselbe Bauart
    # wie buergerkrieg_ende/schwarze_wunden/statisch_verdacht. ───────────────

    'schlaeger': {
        'type': 'danger',
        'name': 'Schläger',
        'danger_for': 'buergerkrieg',
        'inputs':  [('kultist', 5, False)],
        'outputs': [],
        'flags': {'abnutzung'},
        'folgekarten': [],
        'ungenutzt_danger_mods': [Gefahr('verletzung', 3)],
    },
    'dieb': {
        'type': 'danger',
        'name': 'Dieb',
        'danger_for': 'buergerkrieg',
        'inputs':  [('kultist', 5, True)],
        'outputs': [],
        'flags': {'abnutzung', 'dieb_verlust'},
        'folgekarten': [],
    },
    'schwarzassasin': {
        'type': 'danger',
        'name': 'Schwarzassasin',
        'danger_for': 'buergerkrieg',
        'inputs':  [('kultist', 3, False)],
        'outputs': [],
        'flags': {'abnutzung', 'vergiftet_wunden',
                   'schwarzassasin_wunde'},
        'display_tags': {
            'Vergiftet Wunden':
                'Passiert diese Karte eine Wunde, wird sie zu einer '
                'schwarzen Wunde konvertiert.',
        },
        'folgekarten': [],
    },
    'blender': {
        'type': 'danger',
        'name': 'Blender',
        'danger_for': 'buergerkrieg',
        # Live-Wert: X = 11 − Slot-Index (0-basiert), s. gamestate.
        # _refresh_dynamic_cards; Platzhalter hier nur bis zum ersten Tick.
        'inputs':  [('kultist', 11, False), ('wissen', 11, 'req')],
        'outputs': [],
        'flags': {'abnutzung', 'schattenspender',
                   'blender_dynamic', 'blender_reset'},
        'display_tags': {
            'Schattenspender':
                'Karten hinter dieser Karte haben ein Wissensthreshold von '
                '+10.',
            'Blender':
                'Kosten (Kultisten + Wissensschwelle) sinken, je näher er '
                'der Ablage kommt.',
        },
        'folgekarten': [],
    },

    # ── Unheilige Güter – die fünfte Karte im Bürgerkriegs-Pool und die
    # einzige, die KEIN Übeltäter ist: im Chaos wird nicht nur geraubt, es
    # lässt sich auch etwas mitnehmen. CT_OPTION statt CT_DANGER, deshalb
    # ohne danger_for/abnutzung. 'einmalig' ⇒ Ausgänge X X: ob bezahlt oder
    # ungenutzt vorbeigeschoben, die Karte verlässt das Spiel – die
    # Gelegenheit kommt kein zweites Mal.
    # Edge bewusst weit über 1 (3×1,5=4,5 → 3×5=15, edge=3,33): das ist kein
    # Handelsangebot, sondern der zweite Gewinn des Bürgerkriegs neben der
    # entmachteten Polizei – nur eben einer, den man mit 1/5 je Ziehung
    # ANSTELLE einer Bedrohung erwischt.
    'unheilige_gueter': {
        'type':    'option',
        'name':    'Unheilige Güter',
        'inputs':  [('kultist', 3, False)],
        'outputs': [('reliquie', 3, False)],
        'extra':   None,
        'uses':    1,
        'flags':   {'einmalig'},
        'display_tags': {},
        'folgekarten':  [],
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

# Ziehungspool für "Der Bürgerkrieg dauert an" (gleich gewichtet, mit
# Zurücklegen – s. gamestate._mische_buergerkrieg_pool_ein). Vier Übeltäter
# und ein Fund: der Bürgerkrieg bringt nicht nur Gesindel hervor. Deshalb
# BUERGERKRIEG_POOL und nicht mehr UEBELTAETER_KEYS – nicht jeder Eintrag
# ist eine Bedrohung.
# Wie viele Übeltäter der ERSTE ungenutzte Push-off von „Der Bürgerkrieg dauert
# an" einmischt. Jeder weitere Push-off erhöht die Zahl um 1 (Zähler
# card.buergerkrieg_n, s. cards.Card.__init__ und
# gamestate._arrive_normal_landing): wer den Bailout nicht bezahlt, bekommt den
# Krieg jede Runde schlimmer zurück.
BUERGERKRIEG_START = 5

BUERGERKRIEG_POOL = ['schlaeger', 'dieb', 'schwarzassasin', 'blender',
                     'unheilige_gueter']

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
    ], [('wissen', 0.75)], []),   # 0.75×4 = 3/Level, wie alle anderen Götter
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
#   Verdachtgefahren sind in Samhain auf JEDER Stufe tödlich; in Beltane erst
#   ab Stufe 5 (wie jede andere Gefahr) – siehe cards.make_danger_card.
GAME_OVER_TEXTS = {
    'geld': (
        "Die Gier hat dich oberflächlich gemacht. Deinen Drang nach Größerem hast du gegen sinnbefreiten Konsum getauscht. Und selbst diesen konntest du nicht stillen."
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
    # Wundentod: das Wundendeck ist leer, es lässt sich keine Wunde mehr legen.
    'wunde': (
        "Die dreizehnte Wunde war tödlich. Zwölf hat dein Leib getragen, jede "
        "an ihrem Platz – für die dreizehnte war keiner mehr frei, und so nahm "
        "sie sich alles übrige."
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
    ], [('wissen', 0.75)]),   # 0.75×4 = 3/Level, wie alle anderen Gefahren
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

# ─────────────────────────────────────────────────────────────────────────────
# UNERBITTLICHER RÄCHER DER GÖTTER – Startgefahr des Gefallenen Engels
#
# Keine Gefahr im üblichen Sinn: unbezahlbar (passiv) und selbst NICHT tödlich –
# sonst pochte er die ganze Partie über rot, obwohl er ein Dutzend Runden lang
# nur wandert. Erreicht er ungenutzt die Ablage, zeichnet er stattdessen:
# UNERBITTLICH_WUNDEN Schwarze Wunden, drei Slots, die nie wieder frei werden.
# Getötet hat er damit niemanden – aber das Wundendeck ist endlich.
#
# Er liegt auf einem FIXPLATZ – Slot 1 ist der erste Slot nach dem Nachzieh-
# stapel – und rückt zu jedem Rundenstart einen Slot Richtung Ablage vor;
# schneller, wenn der Spieler Reliquien ausgibt oder Rächer der Götter benutzt.
# Kommt er nicht weiter, verliert er seinen Fixplatz und trägt nur noch
# „Alles ist verloren": ab da sperrt er das Mischen per Enter und wird vom
# Förderband unweigerlich in die Ablage geschoben.
#
# Gebaut wird die Karte in cards.make_raecher_eternal_card; hier stehen nur ihre
# Texte, damit es (wie bei allen Karten) genau EINE Textquelle gibt.
# ─────────────────────────────────────────────────────────────────────────────
# Label-Liste 1..12 = config.SLOT_COUNT. Der Fixplatz wandert, deshalb braucht
# jeder Slot seinen eigenen (übersetzbaren) Chiptext; der Tooltip ist für alle
# derselbe. Der Übersetzungsprüfer liest diese Liste direkt.
FIXPLATZ_SLOT_LABELS = [f'Fixplatz: Slot {i}' for i in range(1, 13)]
FIXPLATZ_SLOT_TIP = (
    'Liegt fest auf diesem Slot – hereinkommende Karten überspringen ihn, '
    'und keine andere Karte kann ihn von hier verdrängen.'
)
TAG_KOMMT_NAEHER   = 'Kommt näher'
TIP_KOMMT_NAEHER   = 'Kommt zu Rundenstart einen Schritt näher.'
TAG_SCHERGEN       = 'Meine Schergen werden ihn aufspüren'
TIP_SCHERGEN       = ('Benutzt du Rächer der Götter oder gibst du Reliquien '
                      'aus, komme ich näher.')
# Endzustand: bewusst OHNE Tooltip – es gibt nichts mehr zu erklären.
TAG_ALLES_VERLOREN = 'Alles ist verloren'
# So viele Schwarze Wunden schlägt er, wenn er ungenutzt die Ablage erreicht.
UNERBITTLICH_WUNDEN = 2

# ─────────────────────────────────────────────────────────────────────────────
# WUNDEN-POOL – Begleitkarten der Verletzungs-Kaskade
# 12 identische passive Karten, die sich NUR durch ihren Fixplatz (Slot 1–12)
# unterscheiden. Der Pool liegt außerhalb des Spiels (gedanklich links neben
# dem Bildschirm, s. WUNDEN_DECK_X/Y in config) und wird nicht gemischt: jede
# Verletzungsstufe zieht eine Wunde heraus, jedes Abwenden der Verletzung legt
# alle zurück. Mehr als 12 Wunden kann es deshalb nie geben.
# ─────────────────────────────────────────────────────────────────────────────
# Die beiden Gefahren, die pro Stufe eine Begleitkarte ins Spiel bringen
# (Schwaecheanfall bzw. Meine Wunde). Nur fuer sie ist GefahrSetze gesperrt.
KASKADEN_BEGLEIT_GEFAHREN = frozenset({'schwäche', 'verletzung'})

WUNDE_COUNT = 12

# ── Schwarze Wunde ───────────────────────────────────────────────────────────
# Dieselbe Karte aus demselben Pool, nur mutiert: umbenannt, ohne die 5 Züge
# zum Auskurieren und dafür passiv. Eine Wunde also, die nie wieder heilt –
# ihr Platz im Wundenpool ist für den Rest der Partie verbraucht. Damit ist sie
# die eigentliche Uhr: WUNDE_COUNT Wunden passen ins Spiel, die dreizehnte
# findet keine Karte mehr im Deck und tötet (s. GAME_OVER_TEXTS['wunde']).
SCHWARZE_WUNDE_NAME = 'Schwarze Wunde'
SCHWARZE_WUNDE_TIP = (
    'Blockiert ihren Slot für immer – sie lässt sich nicht auskurieren und '
    'kehrt nie ins Wundendeck zurück. Ist das Wundendeck leer, endet das Spiel.'
)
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
# schwäche/verletzung stehen hier NICHT mehr: sie sind seit dem Kaskaden-Ausbau
# keine Gefahren mehr, sondern Hinderniskarten (Schwächeanfall / Meine Wunde).
ALL_DANGER_RESOURCES = ['geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie', 'verdacht',
                        'flüchtling', 'gelehrter', 'adliger', 'querulant', 'mond']
# Die 7 klassischen Ressourcengefahren (für 'max_res'-Ziel bei Großes Sühneopfer)
RESSOURCENGEFAHREN = frozenset(['geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie', 'verdacht'])

# ─────────────────────────────────────────────────────────────────────────────
# GEFAHR_FX_NAMEN – wie eine Gefahr in einer EFFEKTZEILE heißt.
#
# Nicht dasselbe wie RES_NAMES: dort steht die Ressource („Verdacht"), hier die
# Gefahr, die aus ihr erwächst („Razzia-Gefahr"). Eine Zeile „Verringert
# Verdacht" wäre schlicht falsch – die Ressource Verdacht sinkt dabei nicht,
# nur die Razzia rückt ferner. Alles, was hier NICHT steht, benutzt weiter
# seinen Ressourcennamen.
#
#   verdacht  – die Verdachtsgefahr ist im ganzen Spiel die Razzia.
#   vorrat    – nur EINE Karte ändert die Vorratsgefahr per Delta („Festmahl
#               für den Kommissar"), und dort ist sie wörtlich die Fresssucht
#               des Kommissars. Kommt je eine zweite dazu, gehört der Name
#               hier heraus und an die Karte.
#   max/max_res – kein Ressourcenname, sondern ein Ziel: die höchste Gefahr.
# ─────────────────────────────────────────────────────────────────────────────
GEFAHR_FX_NAMEN = {
    'verdacht': 'Razzia-Gefahr',
    'vorrat':   'deine Fresssucht',
    'max':      'höchste Gefahr',
    'max_res':  'höchste Gefahr',
}

# ─────────────────────────────────────────────────────────────────────────────
# SPEZIALOPTIONEN  – kommen NUR über Charakterstart ins Spiel, niemals durch
#                   normales Mischen.
# ─────────────────────────────────────────────────────────────────────────────
SPECIAL_CARD_DATA = {
    # Investigativreporter-Startkarte
    'verdeckter_einsatz': {
        'type': 'option',
        'name': 'Agent in Deckung',
        # Nur noch 1 Verdacht – dafür kostet das Abtauchen einen ganzen Zug
        # (zuege_1). Unterm Strich deutlich stärker: der Zug ist die eigentliche
        # Währung, und die Karte bleibt im Umlauf.
        # uses = UNBEGRENZT: das Abtauchen nutzt sich nicht ab. Solange die Karte
        # im Slot liegt, lässt sie sich Zug um Zug wieder nutzen – bezahlt wird
        # jedes Mal mit dem ganzen Zug. Das Förderband holt sie trotzdem ein.
        'inputs':  [('verdacht', 1, False)],
        'outputs': [],
        'extra':   None,
        'uses':    UNBEGRENZT,
        'flags':   {'bleibt_im_umlauf', 'zuege_1'},  # ungenutzt → Ablage, nie Aufschub-Stapel
        'folgekarten': [],
    },

    # ── Substanzorakel-Startkarten ──────────────────────────────────────────────

    # "Dämmerung": passive Gefahr und einzige Startkarte des Substanzorakels.
    # Sie ist nie nutzbar – der Push-off ist ihr einziger Auslöser, und dort
    # tut sie beides auf einmal: die Nacht bricht herein (slot_schwellen) UND
    # sie wird zu „Mein Pulver". Das Pulver kommt also NICHT im Startdeck, es
    # entsteht erst aus der Dämmerung – ab Umlauf 2. Beide Wirkungen laufen
    # über das normale Effektsystem und stehen damit auch auf der Karte.
    #
    # Die Leiter ist die alte, halbiert: Wissen halbiert sich seit dem
    # Mittellinien-Umbau an jedem Schließer, also halbieren sich alle
    # Wissenszahlen mit. Verhältnisse bleiben dadurch exakt erhalten –
    # Startwissen 4 deckt genau die untere Reihe (Slots 6–11), das Pulver
    # (Boden 10) deckt alle zwölf.
    'daemmerung': {
        'type':       'danger',
        'name':       'Dämmerung',
        'inputs':     [],
        'outputs':    [],
        'flags':      {'einmalig', 'passiv', 'erblindung',
                       'vertreibt_erleuchtung', 'liegt_oben'},
        'danger_for': None,
        'folgekarten': [],
        'slot_schwellen':       [10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 0],
        'ungenutzt_folgekarten': [WirdZu('mein_pulver')],
    },

    # "Mein Pulver": Option im Umlauf, entsteht aus der Dämmerung. Hebt das
    # Wissen auf mindestens 10 – gegen den 50-%-Verschleiß am Schließer ist das
    # keine Ratsche mehr, sondern eine Dosis, die jeden Umlauf neu fällig wird.
    # liegt_oben: die Morgendosis. Nach dem Schließer steht das Orakel bei 5 und
    # sieht die halbe Auslage; das Pulver kommt früh und macht sie wieder ganz.
    # Genau dieses Fenster ist der Entzug.
    # Schwäche +3: eine einzelne Schwäche ist zu leicht wieder herauszunehmen –
    # erst zu dritt ist die Dosis ein echter Preis, jeden Umlauf.
    # schwarze_wunden 1: die Dosis trifft den Kern, nicht nur die Kraft – eine
    # unheilbare Wunde bei JEDER Nutzung, jeden Umlauf. Feuert automatisch bei
    # aktiver Nutzung (gamestate._apply_slot_card), wie bei „Den Spiegel weihen".
    'mein_pulver': {
        'type':    'option',
        'name':    'Mein Pulver',
        'inputs':  [],
        'outputs': [],
        'extra':   'wissen_floor_10',
        'uses':    1,
        'flags':   {'bleibt_im_umlauf', 'liegt_oben'},
        'display_tags': {},
        'folgekarten':  [],
        'danger_mods':  [Gefahr('schwäche', 3)],
        'schwarze_wunden': 1,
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
#                          ('insert', key)                     oder
#                          ('raecher_eternal')                 oder
#                          ('raecher_eternal', 'ablage')    → startet auf Ablagestapel
#                          ('raecher_eternal', 'fixplatz')  → startet auf seinem
#                              Fixplatz (Slot 1) und wandert von dort los
CHARACTERS = [
    {
        'id':      'aspirant',
        'name':    'Aspirant',
        'main_res': None,
        'desc':    'Die Stadt scheint mich nicht zu brauchen. Aber wenn sich die Türen nicht von selbst öffnen, dann muss ich wohl eine eintreten.',
        'start_res':     {'geld': 7, 'vorrat': 7, 'kultist': 7, 'wissen': 2},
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
        # Wissen 4 = nach dem Hereinbrechen der Nacht bleibt genau die untere
        # Reihe hell. Das Pulver liegt bewusst NICHT im Startdeck: es entsteht
        # erst, wenn die Dämmerung herausgeschoben wird.
        'start_res':     {'wissen': 4},
        'start_dangers': [],
        'start_cards':   [('special', 'daemmerung')],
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
        # 30 Reliquien = Punktevorrat UND Fluch zugleich: eingepackt sind sie
        # Punkte, ausgegeben rufen sie den Unerbittlichen einen Schritt näher.
        # Die Abreise läuft ab Zug 1 (siehe gamestate._apply_character), der
        # Unerbittliche startet auf seinem Fixplatz Slot 1.
        'start_res':        {'reliquie': 30},
        'start_dangers':    [],
        'start_deck_prios': ['reliquie', 'kultist'],
        'start_cards':      [('insert', 'euch_geb_ich_nimmer_her'),
                             ('raecher_eternal', 'fixplatz')],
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
