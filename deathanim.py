"""Todesanimation: die schuldige Karte fliegt glühend in die Bildmitte, der
Bildschirm zerreißt um sie herum und fliegt auseinander.

Hier steht ausschließlich der Zeitablauf – Geometrie kommt aus shatter.py,
gezeichnet wird in renderer.draw_death_anim(). Der GameState hält genau eine
Instanz (gs.death_anim) und tickt sie; solange input_locked() True ist,
verschluckt die Hauptschleife alle Eingaben.

Ablauf (t = Sekunden seit Spielende):

     0 ───────────4───────────7──────────10.9─11.9─12.8
     │ wachsen+   │   Flug    │Verästelung│Abk.│Expl.│
     │ aufglühen  │           │           │    │
     │ (auf der Ablage)                        │ Schrift steht schon
                                               ▲ danach sind R/ESC frei

Alles nach der Verästelung läuft mit doppeltem Tempo (T_DIM/T_BURST/T_STAGGER).
"""

from config import WIDTH, HEIGHT, CARD_W, CARD_H
from shatter import build_screen_shatter

# Goldgelb: Zielfarbe für Kartenschrift, Kartenrand, Risslinien und Glühen.
GOLD = (255, 212, 74)

# Auf so viel wächst die Karte je Dimension, während sie aufglüht.
CARD_SCALE = 1.5

T_GROW   = 4.0    # 1) auf der Ablage: wachsen und aufglühen, ohne Vorlauf
T_FLIGHT = 3.0    # 2) die vergrößerte Karte fliegt in die Bildmitte
T_CRACK  = 3.85   # 3) Risse bis zum Bildrand (30 % schneller als 5 s)
# Ab hier läuft alles doppelt so schnell: der Ausdruck ist nach der Verästelung
# gesetzt, das Nachspiel soll nicht mehr bremsen.
T_DIM    = 1.0    # 4) alles zurück: Linien → schwarz, Karte → Originalfarbe
T_BURST   = 0.4   # 5) Flugzeit EINES Splitters
T_STAGGER = 0.5   # 5) über diese Zeit verteilt zünden sie nacheinander

T_FLY_START  = T_GROW                      #  4.00 s
T_GLOW_END   = T_GROW                      #  4.00 s – voll golden, voll groß
T_FLIGHT_END = T_GROW + T_FLIGHT           #  7.00 s – Karte zentriert
T_CRACK_END  = T_FLIGHT_END + T_CRACK      # 10.85 s – Risse am Bildrand
T_DIM_END    = T_CRACK_END + T_DIM         # 12.85 s – Ruhe vor dem Knall
# Der zuletzt gezündete Splitter startet erst nach T_STAGGER und braucht dann
# noch seine eigene Flugzeit.
T_BURST_END  = T_DIM_END + T_STAGGER + T_BURST   # 14.65 s – alle draußen
# Punkt 6: Tasten frei, sobald die Schrift unverdeckt dasteht – also wenn die
# letzten Splitter aus dem Bild sind.
T_UNLOCK     = T_BURST_END

# Flugstrecke der Splitter bis zum Ende von T_BURST. Bildschirmdiagonale sind
# ~2200 px; mit 2900 ist auch das äußerste Fragment sicher aus dem Bild.
BURST_DIST = 2900.0


def _clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


class DeathAnimation:
    """Zeitachse + Geometrie einer Niederlage. Die Surfaces (Brett-Schnappschuss,
    Kartenbild, Splitter) füllt der Renderer beim ersten Frame nach."""

    def __init__(self, card, start_pos, hides_discard_top):
        self.card = card
        self.t    = 0.0
        # Gerechnet wird mit MITTELPUNKTEN, nicht mit der linken oberen Ecke:
        # die Karte wächst um ihre eigene Mitte, ihre Ecke wandert dabei.
        self.start_cx = float(start_pos[0]) + CARD_W / 2.0
        self.start_cy = float(start_pos[1]) + CARD_H / 2.0
        self.big_w    = int(round(CARD_W * CARD_SCALE))
        self.big_h    = int(round(CARD_H * CARD_SCALE))
        self.target_x = (WIDTH  - self.big_w) / 2.0   # Ecke der großen Karte
        self.target_y = (HEIGHT - self.big_h) / 2.0
        # True → der Schuldige ist die oberste Ablagekarte und darf beim
        # Brett-Schnappschuss nicht doppelt erscheinen.
        self.hides_discard_top = hides_discard_top

        # Die Risse gehen von der VERGRÖSSERTEN Karte aus – sie ist es, die am
        # Ende in der Mitte stehen bleibt.
        self.geo = build_screen_shatter(
            WIDTH, HEIGHT,
            (self.target_x, self.target_y, self.big_w, self.big_h),
            crack_seconds=T_CRACK)

        # Vom Renderer befüllt (einmalig, beim ersten gezeichneten Frame)
        self.board_snapshot = None   # eingefrorenes Spielbrett
        self.card_snapshot  = None   # die Karte in Originalfarben (1:1)
        self.card_gold      = None   # dieselbe Karte, Schrift/Rand goldgelb
        self.card_big       = None   # beide fertig auf CARD_SCALE skaliert –
        self.card_gold_big  = None   # ab Sekunde 4 ändert sich die Größe nicht
                                     # mehr, dann reicht das Fertigbild
        self.fragments      = None   # [(surf, x, y, dirx, diry)] – fertig
        self.frag_pending   = None   # noch zu bauende Polygone (häppchenweise)
        self.text_cache     = None   # [(surf, x, y)] – Spruch + Tastenhinweis

    # ── Zeit ─────────────────────────────────────────────────────────────────

    def tick(self, dt):
        # Nach dem Splitterflug bleibt das Bild stehen; die Uhr darf ruhen.
        self.t = min(self.t + dt, T_BURST_END + 0.5)

    def input_locked(self):
        """Punkt 6: R/ESC erst, wenn der Text voll sichtbar ist."""
        return self.t < T_UNLOCK

    # ── Karte ────────────────────────────────────────────────────────────────

    def card_scale(self):
        """1.0 → CARD_SCALE über die ersten 4 s, danach konstant groß."""
        return 1.0 + (CARD_SCALE - 1.0) * _clamp01(self.t / T_GROW)

    def card_size(self):
        s = self.card_scale()
        return int(round(CARD_W * s)), int(round(CARD_H * s))

    def card_pos(self):
        """Linke obere Ecke der Karte in ihrer aktuellen Größe. Sie wächst 4 s
        lang um ihre Mitte auf der Ablage, dann fliegt sie 3 s in die Bildmitte."""
        w, h = self.card_size()
        if self.t <= T_FLY_START:
            return self.start_cx - w / 2.0, self.start_cy - h / 2.0
        p  = _clamp01((self.t - T_FLY_START) / T_FLIGHT)
        e  = 1.0 - (1.0 - p) ** 3        # ease-out wie bei CardSprite
        x0 = self.start_cx - w / 2.0
        y0 = self.start_cy - h / 2.0
        return (x0 + (self.target_x - x0) * e,
                y0 + (self.target_y - y0) * e)

    def glow_f(self):
        """0 = Originalfarben/Schwarz, 1 = voll goldgelb.
        Steigt zusammen mit der Karte über die ersten 4 s an, hält bis zum Ende
        der Verästelung und fällt in den 2 s vor der Explosion auf 0 (Punkt 3)."""
        if self.t <= T_GLOW_END:
            return _clamp01(self.t / T_GROW)
        if self.t <= T_CRACK_END:
            return 1.0
        return _clamp01(1.0 - (self.t - T_CRACK_END) / T_DIM)

    # ── Risse ────────────────────────────────────────────────────────────────

    def crack_front(self):
        """Sichtbare Baumdistanz der Rissfront in px, oder None (nichts zu
        zeichnen: vor der Verästelung bzw. nach der Explosion)."""
        if self.t < T_FLIGHT_END or self.t > T_DIM_END:
            return None
        p = _clamp01((self.t - T_FLIGHT_END) / T_CRACK)
        return p * self.geo['max_vis_dist']

    def line_color(self):
        """Risse leuchten goldgelb und verlöschen zu Schwarz."""
        f = self.glow_f()
        return (int(GOLD[0] * f), int(GOLD[1] * f), int(GOLD[2] * f))

    # ── Explosion ────────────────────────────────────────────────────────────

    def exploded(self):
        return self.t > T_DIM_END

    def burst_offset(self, launch=0.0):
        """Zurückgelegte Strecke EINES Splitters in px (beschleunigt).

        `launch` ist sein Anteil an der Staffelzeit: die Splitter zünden nicht
        gemeinsam, sondern reihum über T_STAGGER hinweg, beginnend beim Ast, der
        am weitesten nach links zeigt. 0 heißt: noch nicht losgeflogen, liegt
        also weiter an seinem Platz."""
        bt = self.t - T_DIM_END - launch * T_STAGGER
        if bt <= 0.0:
            return 0.0
        return BURST_DIST * (min(T_BURST, bt) / T_BURST) ** 2

    def burst_over(self):
        """True, sobald die Splitter sicher draußen sind – ihre Surfaces
        dürfen dann freigegeben werden."""
        return self.t >= T_BURST_END

    # ── Text ─────────────────────────────────────────────────────────────────

    def text_visible(self):
        """Punkt 5: Der Spruch ist auf den schwarzen Hintergrund GEDRUCKT, er
        blendet nicht ein. Er steht ab dem Knall fertig da und wird von den
        wegfliegenden Splittern nach und nach freigelegt – vorher ist er
        vollständig hinter dem Spielbrett verborgen."""
        return self.t > T_DIM_END
