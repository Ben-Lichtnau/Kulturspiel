"""CardSprite: visuelle Karte mit Bewegung, Flip- und Zersprengungsanimation."""

import math
import random

from config import ANIM_SHIFT, ANIM_FLIP, CARD_W, CARD_H
from shatter import build_shatter

# Für InfoCardSprite (Runde-1-Info): alter Partikel-Burst bleibt erhalten
DESTROY_DURATION = 0.75
NUM_PARTICLES    = 14
_PARTICLE_COLORS = [
    (255, 220, 50), (255, 180, 20), (255, 255, 150),
    (220, 120, 30), (255, 255, 200),
]

# Phasen-Dauern (Sekunden); Phase-1-Dauer hängt von max. Baumdistanz ab → wird bei
# start_destroy() berechnet. Phase 3 läuft bis alle Scherben aus dem Sichtfeld sind.
_PHASE2_DUR = 0.3    # Orange → Gelb
_PHASE3_DUR = 0.75   # Wegflug: 0.25 s volle Deckkraft + 0.5 s Ausblenden = 0.75 s gesamt

# Teiler für die Ausbreitungsverzögerung in Phase 1 (px/s effektiver Wavefront-Speed)
_SPREAD_DIVISOR = 33.3


def ease_out(t):
    return 1 - (1 - t) ** 3


class CardSprite:
    def __init__(self, card, x, y, face_down=False):
        self.card       = card
        self.x          = x
        self.y          = y
        self.start_x    = x
        self.start_y    = y
        self.target_x   = x
        self.target_y   = y
        self.anim_t     = 1.0
        self.anim_dur   = 1.0
        self.anim_delay = 0.0
        self.face_down  = face_down

        # Flip-Animation
        self.flip_t     = 1.0
        self.flip_delay = 0.0
        self.flipping   = False
        self.flip_to    = face_down   # Zielzustand am Flip-Mittelpunkt

        # Sperrfrist des Wechselpfeils (Sekunden), s. GameState.FLIP_COOLDOWN.
        # Sitzt auf dem Sprite, weil die Karte den Platz wechseln kann – der
        # Slot-Index wäre die falsche Bezugsgröße.
        self.flip_cooldown = 0.0

        self.destroying = False
        self.particles  = []   # Compat-Feld (Scherben-Anim nutzt es nicht)

        # Zersprengungsanimation
        self.shatter_origin   = None   # (ox, oy) – Ursprungspunkt
        self.shatter_segments = []     # [{p0,p1,tree_dist_start,tree_dist_end}, ...]
        self.shatter_polygons = []     # [{verts, centroid}, ...]
        self.shatter_phase    = 0      # 0=Linien erscheinen, 1=orange→gelb, 2=Scherben fliegen
        self.shatter_t        = 0.0    # Zeit innerhalb der aktuellen Phase
        self.shatter_phase1_dur = 1.0  # berechnet in start_destroy()
        self.shatter_snapshot   = None # pygame.Surface – Kartenabbild (Renderer setzt es)
        self.shatter_poly_surfs = None # vorberechnete Scherben-Surfaces (Renderer setzt es)

        # Ankunfts-Flags
        self.dying                = False
        self.discard_on_arrive    = False   # bei Ankunft: Card in Ablagestapel legen
        self.danger_pushed        = False   # geschobene Gefahr (Upgrade/Tod-Check)
        self.collapsed            = False   # bei Ankunft verwerfen (Gefahr-Collapse)
        self.archiv_on_arrive  = False   # bei Ankunft: Card in Unbenutzte-Stapel
        self.storage_on_arrive    = None    # int 0|1: bei Ankunft in Speicherslot ablegen
        self.restore_to_slot      = None    # int: bei Ankunft zurück in Slot idx legen

        # Letzter Render-Zustand (für flying-card-Darstellung)
        self.render_affordable       = True
        self.render_highlight_danger = False

    # ── Bewegung ─────────────────────────────────────────────────────────────

    def move_to(self, x, y, duration=ANIM_SHIFT, delay=0.0):
        if abs(self.x - x) < 0.5 and abs(self.y - y) < 0.5 and delay == 0:
            return
        self.start_x  = self.x
        self.start_y  = self.y
        self.target_x = x
        self.target_y = y
        self.anim_t   = 0.0
        self.anim_dur = duration
        self.anim_delay = delay

    # ── Flip ─────────────────────────────────────────────────────────────────

    def start_flip(self, delay=0.0):
        """Bidirektional: deckt verdeckte Karten auf bzw. offene wieder zu."""
        if not self.flipping:
            self.flipping   = True
            self.flip_t     = 0.0
            self.flip_delay = delay
            self.flip_to    = not self.face_down

    # ── Zersprengung ─────────────────────────────────────────────────────────

    def start_destroy(self, origin=None):
        """origin: optionales (px, py) als Anteil [0,1] der Kartengröße
        für den Zersprengungsursprung; None = zufällig."""
        if self.destroying:
            return
        self.destroying = True
        self.particles  = []   # Compat-Feld (InfoCardSprite nutzt es noch)

        _origin, segments, polygons = build_shatter(CARD_W, CARD_H, origin=origin)
        self.shatter_origin   = _origin
        self.shatter_segments = segments
        self.shatter_polygons = polygons
        self.shatter_phase    = 0
        self.shatter_t        = 0.0
        self.shatter_snapshot   = None
        self.shatter_poly_surfs = None

        max_dist = max((s['tree_dist_end'] for s in segments), default=0.0)
        self.shatter_phase1_dur = max(0.05, max_dist / 500.0)

    # ── Tick ─────────────────────────────────────────────────────────────────

    def tick(self, dt):
        # Zersprengungsanimation läuft parallel zu Bewegung und Flip
        if self.destroying:
            self.shatter_t += dt
            if self.shatter_phase == 0 and self.shatter_t >= self.shatter_phase1_dur:
                self.shatter_t   -= self.shatter_phase1_dur
                self.shatter_phase = 1
            elif self.shatter_phase == 1 and self.shatter_t >= _PHASE2_DUR:
                self.shatter_t   -= _PHASE2_DUR
                self.shatter_phase = 2
                # Superposition nur wenn Karte beim Start von Phase 2 noch fliegt
                if self.has_arrived():
                    self.flight_vx = 0.0
                    self.flight_vy = 0.0

        # Bewegung
        if self.anim_delay > 0:
            self.anim_delay -= dt
            if self.anim_delay <= 0:
                dt_over = -self.anim_delay
                self.anim_delay = 0
                if self.anim_t < 1.0:
                    self.anim_t = min(1.0, dt_over / self.anim_dur)
                    t = ease_out(self.anim_t)
                    self.x = self.start_x + (self.target_x - self.start_x) * t
                    self.y = self.start_y + (self.target_y - self.start_y) * t
        elif self.anim_t < 1.0:
            self.anim_t = min(1.0, self.anim_t + dt / self.anim_dur)
            t = ease_out(self.anim_t)
            self.x = self.start_x + (self.target_x - self.start_x) * t
            self.y = self.start_y + (self.target_y - self.start_y) * t

        # Flip
        if self.flip_delay > 0:
            self.flip_delay -= dt
            if self.flip_delay > 0:
                return
        if self.flipping and self.flip_t < 1.0:
            self.flip_t = min(1.0, self.flip_t + dt / ANIM_FLIP)
            if self.flip_t >= 0.5:
                self.face_down = self.flip_to
            if self.flip_t >= 1.0:
                self.flipping = False

    # ── Abfragen ──────────────────────────────────────────────────────────────

    def is_animating(self):
        return (self.anim_t < 1.0 or self.anim_delay > 0
                or self.flipping or self.flip_delay > 0
                or self.destroying)

    def is_blocking(self):
        """Bewegung blockiert Input – Zersprengung und Flip-Animationen nicht."""
        return self.anim_t < 1.0 or self.anim_delay > 0

    def has_arrived(self):
        return self.anim_t >= 1.0 and self.anim_delay <= 0

    def destroy_done(self):
        return (self.destroying
                and self.shatter_phase == 2
                and self.shatter_t >= _PHASE3_DUR)


class InfoCardSprite:
    """Nicht-interaktive Infokarte über dem Unbenutzt-Stapel; löst sich beim ersten Reshuffle in Licht auf."""

    def __init__(self, x, y):
        self.x                = x
        self.y                = y
        self.destroying       = False
        self.destroy_t        = 0.0
        self.destroy_duration = DESTROY_DURATION
        self.particles        = []

    def start_destroy(self):
        if self.destroying:
            return
        self.destroying = True
        self.destroy_t  = 0.0
        cx = self.x + CARD_W / 2
        cy = self.y + CARD_H / 2
        for _ in range(NUM_PARTICLES + 6):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(60, 220)
            self.particles.append({
                'x':  cx + random.uniform(-CARD_W // 3, CARD_W // 3),
                'y':  cy + random.uniform(-CARD_H // 3, CARD_H // 3),
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed - 40,
                'r':  random.uniform(5, 14),
                'color': random.choice(_PARTICLE_COLORS),
            })

    def tick(self, dt):
        if not self.destroying:
            return
        self.destroy_t = min(1.0, self.destroy_t + dt / self.destroy_duration)
        for p in self.particles:
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            p['vy'] += 60 * dt
            p['vx'] *= max(0.0, 1 - dt * 1.5)

    def destroy_done(self):
        return self.destroying and self.destroy_t >= 1.0
