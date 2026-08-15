"""Renderer: zeichnet das gesamte Spielbild."""

import math
import random
import re
import numpy as np
import pygame

import settings
import config
import difficulty
from lang import T, TCard
from cards import (razzia_cost, make_insert_card, make_preview_card,
                   FLAG_DISPLAY, FLAG_TIP_BY_KEY,
                   resource_card_title, AUSGANG_SYMBOL, AUSGANG_ERSETZT,
                   AUSGANG_ABLAGE, AUSGANG_ARCHIV, AUSGANG_ZERSTOERT,
                   folge_namen)
from config import (
    WIDTH, HEIGHT,
    BG_COLOR, PANEL_BG, CARD_BG, CARD_BG_SELECTED, CARD_BG_UNAFFORDABLE, CARD_BG_PASSIVE,
    CARD_DANGER_BG, CARD_GOD_BG, CARD_GOD_BG_DARK, CARD_RESOURCE_BG, CARD_BORDER, CARD_BORDER_SELECTED,
    CARD_BG_WUNDE, CARD_BG_SCHWARZE_WUNDE, CARD_BG_SCHWAECHEANFALL,
    CARD_BACK_COLOR, CARD_BACK_BORDER, TEXT_DARK, TEXT_LIGHT, TEXT_DIM, BAR_LINE,
    LOCKED_SLOT_BG, LOCKED_SLOT_BORDER,
    RESOURCE_COLORS, RES_NAMES, RES_ORDER, SCHWELLEN_BASIS,
    CARD_W, CARD_H, RES_R,
    UPPER_ROW_Y, LOWER_ROW_Y,
    SLOT_X, SLOT_Y, DRAW_X, DRAW_Y, DISC_X, DISC_Y,
    WEITERE_X, WEITERE_Y, ARCHIV_X, ARCHIV_Y,
    SLOT_WISSEN_THRESHOLDS, SLOT_COUNT,
    RESOURCE_BAR_Y, RESOURCE_BAR_X, RESOURCE_BAR_SPACING,
    PILE_DIVIDER_X,
    SWAP_GAP_TOP, SWAP_HANDLE_W, SWAP_HANDLE_H,
    CT_OPTION, CT_RESOURCE, CT_DANGER, CT_GOD, CT_CHOICE,
    ABREISE_BTN_X, ABREISE_BTN_Y, ABREISE_BTN_W, ABREISE_BTN_H,
    ACTION_BTN_X, ACTION_BTN_Y, ACTION_BTN_W, ACTION_BTN_H, ACTION_BTN_GAP,
    STORE_X, STORE_Y, STORE_COSTS,
    RESOLUTIONS, RESOLUTION_LABELS,
    RESOLVE_DELAY_MIN, RESOLVE_DELAY_MAX, RESOLVE_DELAY_DEFAULT,
)

# Runden bis zur Komplettierung je Ritual (= Anzahl Stufen NACH dem kostenlosen
# Auftakt; verifiziert an den folgekarten-Ketten in carddata.py):
#   lange_hand: Eid schwören                             → 1
#   ketten:     Ketten schmieden                         → 1
#   trabant:    Blutgötter/Sterne → Trabanten anhalten   → 2
#   waechter:   Stein/Knochen/Golem → Leben einhauchen   → 2
#   spiegel:    Knochenrahmen → Schliff → weihen         → 3
_RITUAL_RUNDEN = {
    'lange_hand': 1, 'ketten': 1, 'trabant': 2, 'waechter': 2, 'spiegel': 3,
}


def _ease_out(t):
    return 1 - (1 - t) ** 3

from carddata import (INSERT_CARD_DATA, GAME_OVER_TEXTS, DANGER_BASES,
                      CHARACTERS, KOMBI_GROUPS, SPIEGEL_SCHLIFF_BASIS,
                      RASEREI_VERDACHT_JE_KULTIST, GEFAHR_FX_NAMEN)
import deathanim

# Schlüsselfarbe der Bildschirmsplitter. Magenta kommt in keiner Spielfarbe vor;
# selbst wenn, wäre nur ein einzelnes Pixel eines wegfliegenden Splitters
# durchsichtig.
_FRAG_COLORKEY = (255, 0, 255)

# Tauschgriffe: helles Neutral für die Pfeile (das Symbol sagt „tauschen"),
# der Kontaktpunkt daneben sagt „kostet 1 Kontakt". Gesperrt wird beides grau.
_SWAP_ARROW = (232, 224, 228)
_SWAP_GREY  = (105, 100, 110)


def _goldify(surf, gold=deathanim.GOLD, thresh=80.0):
    """Kopie von `surf`, in der Schrift, Rand und Symbole goldgelb sind – der
    Kartenhintergrund aber unverändert bleibt.

    Die Hintergrundfarbe muss dabei nicht bekannt sein: sie ist per Definition
    die häufigste Farbe der Karte (draw_card füllt das Rechteck flächig, alles
    Weitere liegt nur darauf). Jedes Pixel wird dann so weit Richtung Gold
    gezogen, wie es sich von dieser Modalfarbe unterscheidet. Damit funktioniert
    derselbe Code für helle Karten (dunkle Schrift) wie für die dunklen Gefahr-
    und Gottkarten (helle Schrift) – bei denen eine reine Helligkeitsformel das
    Ergebnis genau falsch herum drehen würde.

    Der Alphakanal bleibt unangetastet, damit die abgerundeten Ecken abgerundet
    bleiben."""
    out = surf.copy()
    rgb = pygame.surfarray.pixels3d(out)
    arr = rgb.astype(np.int16)

    # Modalfarbe = Kartenhintergrund
    keys = (arr[:, :, 0].astype(np.int32) << 16
            | arr[:, :, 1].astype(np.int32) << 8
            | arr[:, :, 2].astype(np.int32))
    vals, counts = np.unique(keys, return_counts=True)
    bg_key = int(vals[int(np.argmax(counts))])
    bg = np.array([(bg_key >> 16) & 255, (bg_key >> 8) & 255, bg_key & 255],
                  dtype=np.int16)

    dist = np.abs(arr - bg).max(axis=2).astype(np.float32)
    w    = np.clip(dist / thresh, 0.0, 1.0)[:, :, None]
    goal = np.array(gold, dtype=np.float32)

    rgb[:, :, :] = np.clip(arr + (goal - arr) * w, 0, 255).astype(np.uint8)
    del rgb          # Surface wieder entsperren
    return out




class Renderer:
    def __init__(self, screen):
        self.screen        = screen
        self.font_title_size = 18   # Basisgröße Kartentitel (×_export_scale)
        self._title_font_cache = {}  # {pt_size: Font} – dynamische Titelgrößen
        self.font_title    = pygame.font.SysFont('arial', 18, bold=True)
        self.font_small    = pygame.font.SysFont('arial', 14)
        self.font_tiny     = pygame.font.SysFont('arial', 13)
        self.font_micro    = pygame.font.SysFont('arial', 11)  # Effekttext im kompakten Modus
        self.font_label    = pygame.font.SysFont('arial', 16)
        self.font_big           = pygame.font.SysFont('arial', 24, bold=True)
        self.font_tutorial_big  = pygame.font.SysFont('arial', 30, bold=True)
        self.font_huge     = pygame.font.SysFont('arial', 31, bold=True)
        self.font_menu_title = pygame.font.SysFont('arial', 54, bold=True)
        # Todesanimation: der Niederlagenspruch steht groß über der Karte
        self.font_death_title = pygame.font.SysFont('arial', 76, bold=True)
        self.font_death_text  = pygame.font.SysFont('arial', 36, bold=True)
        self.font_death_hint  = pygame.font.SysFont('arial', 26)
        self.font_uses     = pygame.font.SysFont('arial', 22, bold=True)
        self.font_res_num  = pygame.font.SysFont('arial', 60, bold=True)
        self.font_res_name = pygame.font.SysFont('arial', 32)
        self.font_res_diff = pygame.font.SysFont('arial', 35)
        self.font_lv_big   = pygame.font.SysFont('arial', 36, bold=True)
        self.font_lv_tiny  = pygame.font.SysFont('arial', 20, bold=True)
        self.slot_rects         = []
        self.swap_arrow_rects   = []   # [(rect, idx), ...] Tauschgriffe (Kontakt)
        self._swap_hover        = None # (rect, idx, reason) gehoverter Tauschgriff
        self.storage_slot_rects = []   # [(si, rect), ...]
        self.storage_refund_btn_rects = []   # [(si, rect), ...] "Erhalte …"-Knöpfe (aktive leere Slots)
        self.weitere_rect       = None
        self.archiv_rect    = None
        # Kleine Aufklapp-Dreiecke unten rechts auf Ablage- und Archivstapel
        # (Durchblättern der Stapel, s. draw_pile_browse).
        self.disc_browse_rect   = None
        self.archiv_browse_rect = None
        self.options_delay_track = None
        self.abreise_btn_rect   = None
        self._verdacht_now           = 0       # aktueller Verdacht (für Razzia-Kostenanzeige)
        self._verdacht_gefahr_now    = 0       # aktueller Verdacht-Gefahr-Level (für polizei_bedingung)
        self._beschlagnahmung_target = (None, 0)  # (res, count) dynamische Beschlagnahmungskosten
        self._wiederverwertung_active = False  # True wenn Wiederverwertung sichtbar im Slot
        self._gs_ref                 = None    # GameState-Referenz für effective_inputs/outputs
        self._auto_commit_lethal     = False   # Cache: würde commit_turn tödlich sein
        self._flag_tag_rects  = []  # [(rect, flag_key, card)] – für Hover-Tooltips
        self._card_ref_rects  = []  # [(rect, card_key, owner_rect, streng)] – Hover-Projektionen
        self._cur_card_rect   = None  # Rect der gerade gezeichneten Karte (Besitzer der Refs)
        self._reset_chain()
        self._res_bar_rects   = []  # [(rect, res)] – Hover über die Ressourcen-Kreise (unten links)
        self._export_scale    = 1   # PDF-Export: alles ×N nativ zeichnen (Standard 1 = kein Effekt)
        # Display-Skalierung (für Tooltip-Mauskoordinaten-Übersetzung)
        self._display_scale   = 1.0
        self._display_ox      = 0
        self._display_oy      = 0
        self._slot_thresholds = list(SLOT_WISSEN_THRESHOLDS)
        # Charakterauswahl-Wolken-Animation
        self._cs_clouds        = []    # Liste aktiver Wolken
        self._cs_spawn_accum   = {}    # card_idx -> fraktioneller Spawn-Zähler
        self._cs_shape_defs    = None  # 100 Blob-Definitionen (lazy generiert)
        self._cs_glow_t        = 0.0   # globale Glimm-Phase (Sekunden)
        # Cache für Hintergrundanimation (Wolken ticken auch wenn Menü offen)
        self._cs_bg_chars      = None
        self._cs_bg_card_rects = None
        self._cs_bg_gbest      = 0
        self.mouse             = (0, 0)   # aktuelle Mauspos (virtuell) – Hover-Erkennung
        # Kultisten-Blick: Nachrück-Animation, s. draw_weitere_viewing
        self._weitere_anim_ids   = None
        self._weitere_anim_start = {}

    # ── Texthilfen ───────────────────────────────────────────────────────────

    def _wrap_text(self, text, font, max_w, max_lines=2):
        # Nur an echten Leerzeichen umbrechen – geschützte Leerzeichen ( )
        # halten zusammengehörige Teile wie „(2 Runden)" auf einer Zeile.
        words = [w for w in text.split(' ') if w]
        if not words:
            return ['']
        lines = []
        current = words[0]
        for word in words[1:]:
            test = current + ' ' + word
            if font.size(test)[0] <= max_w:
                current = test
            else:
                lines.append(current)
                current = word
                if len(lines) >= max_lines:
                    break
        lines.append(current)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
        # Letzte Zeile kürzen falls sie zu breit ist
        last = lines[-1]
        if font.size(last)[0] > max_w:
            while font.size(last + '..')[0] > max_w and len(last) > 1:
                last = last[:-1]
            lines[-1] = last + '..'
        return lines

    def _title_font(self, size):
        """Gecachte Arial-Bold-Schrift für dynamische Titelgrößen."""
        size = max(8, int(size))
        f = self._title_font_cache.get(size)
        if f is None:
            f = pygame.font.SysFont('arial', size, bold=True)
            self._title_font_cache[size] = f
        return f

    def _title_fits(self, text, font, max_w, max_lines):
        """True, wenn `text` greedy in ≤ max_lines Zeilen passt, ohne dass eine
        Zeile (oder ein einzelnes Wort) breiter als max_w wäre – also ohne dass
        _wrap_text die letzte Zeile mit '..' kürzen müsste."""
        words = text.split()
        if not words:
            return True
        current = words[0]
        if font.size(current)[0] > max_w:
            return False
        n_lines = 1
        for word in words[1:]:
            test = current + ' ' + word
            if font.size(test)[0] <= max_w:
                current = test
            else:
                n_lines += 1
                if n_lines > max_lines:
                    return False
                current = word
                if font.size(current)[0] > max_w:
                    return False
        return True

    def _fit_title_font(self, text, max_w, max_lines=2):
        """Wählt die größte Titelschrift (von Basisgröße abwärts bis ~55%), bei
        der `text` ohne Abschneiden in max_lines passt. Lange Titel werden so
        dynamisch verkleinert statt abgeschnitten."""
        base  = max(9, int(round(self.font_title_size * self._export_scale)))
        floor = max(8, int(round(base * 0.55)))
        for size in range(base, floor - 1, -1):
            font = self._title_font(size)
            if self._title_fits(text, font, max_w, max_lines):
                return font
        return self._title_font(floor)

    # ── Flag-Tooltips ─────────────────────────────────────────────────────────
    # Quelle: FLAG_TIP_BY_KEY aus cards.py (aus FLAG_DISPLAY abgeleitet). Hier
    # KEIN zweites Tooltip-Dict mehr pflegen – nur dynamische Sonderfälle unten.

    # ── Ausgänge: die beiden Ecksymbole + ihre Viertelkreise ─────────────────
    #
    # Unten links = was bei NUTZUNG mit der Karte selbst geschieht,
    # unten rechts = was beim ungenutzten HERAUSSCHIEBEN geschieht.
    # Beide sitzen in einem Viertelkreis, der auf jeder Karte gleich groß ist,
    # damit das Auge sie ohne Suchen findet. Jeder Zusatzeffekt wird per Linie
    # mit dem Viertelkreis seiner Herkunft verbunden – ein Effekt kann nicht
    # aus dem Nichts entstehen, also hat jede Effektbox genau einen Anschluss.

    AUSGANG_R      = 51      # Radius des Viertelkreises (+10 %)
    AUSGANG_SYM_R  = 41      # Bezugsgröße der SYMBOLE (−10 %); bewusst
                             # entkoppelt vom Kreisradius, sonst würde
                             # das Symbol mit dem Kreis mitwachsen.
    AUSGANG_FARBE  = (30, 25, 30)

    # Gemeinsamer Rand als Anteil des Radius. 0,20 empirisch bestimmt: die
    # gemessene Luft zum Bogen und zu den Kartenkanten weicht damit über
    # alle Auflösungen um höchstens ~3 px voneinander ab (s. _dev-Sweep).
    AUSGANG_LUFT = 0.20

    def _ausgang_masse(self, s):
        """(radius, halbe_symbolgröße, strichstärke, mittelpunktabstand).

        Das Symbol ist ein Quadrat mit halber Kantenlänge e, dessen Mittelpunkt
        c von beiden Kartenkanten entfernt sitzt. Gefordert ist GLEICH VIEL LUFT
        nach außen wie nach innen:

            Rand zur Kante:  c − e
            Rand zum Bogen:  R − (c + e)·√2        mit R = r − w/2

        (Das w/2 muss rein, weil pygame die Linie um ihre Mitte zeichnet – sonst
        ragt der halbe Strich über den geometrischen Endpunkt hinaus.)

        Beide gleich m gesetzt und aufgelöst:
            c = e + m
            e = ((R − m)/√2 − m) / 2

        m wählen wir als Anteil des Radius (AUSGANG_LUFT). Dadurch rückt der
        Mittelpunkt näher ans Eck als die früheren 0,46·r und das Symbol sitzt
        mittig im Viertelkreis statt nach innen versetzt."""
        r = int(self.AUSGANG_R * s)
        w = max(3, int(4.5 * s))
        R = r - w / 2.0
        m = r * self.AUSGANG_LUFT
        e = ((R - m) / math.sqrt(2) - m) / 2.0
        e = max(3, int(round(e)))
        c = int(round(e + m))
        return r, e, w, c

    def _ausgang_zentrum(self, ecke, ox, y, eff_w, h, s):
        """Mittelpunkt des Symbols im jeweiligen Viertelkreis."""
        r, _e, _w, c = self._ausgang_masse(s)
        if ecke == 'use':
            return ox + c, y + h - c, r
        return ox + eff_w - c, y + h - c, r

    def _ausgang_zentren(self, ox, y, eff_w, h, s):
        """Nur die Mittelpunkte – ohne zu zeichnen. Wird gebraucht, damit die
        Verbindungslinien VOR den Viertelkreisen gezeichnet werden können und
        dadurch hinter ihnen liegen."""
        return {'use':     self._ausgang_zentrum('use', ox, y, eff_w, h, s)[:2],
                'pushoff': self._ausgang_zentrum('pushoff', ox, y, eff_w, h, s)[:2]}

    def _draw_ausgang_symbol(self, ausgang, cx, cy, r, col, s):
        """Zeichnet das Ausgangssymbol als echte Striche statt als Schriftzeichen.

        Nur so lassen sich Neigung und Strichstärke steuern: die Glyphen von
        / und \\ stehen zu steil und wirken dünn. Die Schräge ist bewusst
        flacher als bei der Schrift (Breite = 0.78 × Höhe)."""
        if ausgang is None:
            return
        # Größe kommt aus _ausgang_masse und ist so bemessen, dass nichts über
        # den Bogen hinausragt – quadratisch, damit die Schrägen symmetrisch
        # bleiben und der Gedankenstrich zur selben Familie gehört.
        _r, e, w, _c = self._ausgang_masse(s)
        b = a = e
        if ausgang == AUSGANG_ABLAGE:                    # /
            striche = [((cx - b, cy + a), (cx + b, cy - a))]
        elif ausgang == AUSGANG_ARCHIV:                  # \
            striche = [((cx - b, cy - a), (cx + b, cy + a))]
        elif ausgang == AUSGANG_ZERSTOERT:               # X = beide Schrägen
            striche = [((cx - b, cy + a), (cx + b, cy - a)),
                       ((cx - b, cy - a), (cx + b, cy + a))]
        elif ausgang == AUSGANG_ERSETZT:                 # → Pfeil nach rechts
            # Früher ein bloßer Gedankenstrich: der sagte DASS etwas geschieht,
            # aber nicht, dass aus dieser Karte eine andere WIRD. Der Pfeil ist
            # derselbe wie bei einer WirdZu-Folgekarte (sym_wirdzu) – gleiche
            # Bedeutung, gleiches Zeichen. Die Spitze sitzt am rechten Ende und
            # ist so flach wie die Schrägen der anderen Symbole.
            _x0, _x1 = cx - int(b * 1.35), cx + int(b * 1.35)
            _sp = max(2, int(b * 0.75))
            striche = [((_x0, cy), (_x1, cy)),
                       ((_x1 - _sp, cy - _sp), (_x1, cy)),
                       ((_x1 - _sp, cy + _sp), (_x1, cy))]
        else:
            return
        for p0, p1 in striche:
            pygame.draw.line(self.screen, col, p0, p1, w)

    @staticmethod
    def _hat_ersatz_zeile(card):
        """Schreibt diese Karte unten mittig den Namen ihrer Ersatzkarte hin?

        Muss exakt die Bedingung in _draw_ausgang_ecken spiegeln – die
        Effektzeilen müssen den Platz dafür freilassen, sonst schreiben beide
        übereinander (sichtbar geworden an der Dämmerung → Mein Pulver)."""
        return any(
            ausgang == AUSGANG_ERSETZT and ersatz
            for ausgang, ersatz in (
                (getattr(card, 'ausgang_use', None), getattr(card, 'ersatz_use', None)),
                (getattr(card, 'ausgang_pushoff', None), getattr(card, 'ersatz_pushoff', None)),
            ))

    def _draw_ausgang_ecken(self, card, ox, y, eff_w, h, s, dark_bg):
        """Zeichnet beide Viertelkreise samt Symbol und registriert die
        Hover-Flächen. Muss NACH den Effektzeilen laufen, damit die
        Verbindungslinien hinter den Kreisen verschwinden."""
        col = (215, 205, 200) if dark_bg else self.AUSGANG_FARBE
        bg  = CARD_BG_SELECTED if False else None
        for ecke, ausgang, ersatz in (
                ('use',     getattr(card, 'ausgang_use', None),
                            getattr(card, 'ersatz_use', None)),
                ('pushoff', getattr(card, 'ausgang_pushoff', None),
                            getattr(card, 'ersatz_pushoff', None))):
            cx, cy, r = self._ausgang_zentrum(ecke, ox, y, eff_w, h, s)
            corner_x = ox if ecke == 'use' else ox + eff_w
            corner_y = y + h
            bogen = pygame.Rect(corner_x - r, corner_y - r, 2 * r, 2 * r)
            start, ende = (0, math.pi / 2) if ecke == 'use' else (math.pi / 2, math.pi)
            try:
                pygame.draw.arc(self.screen, col, bogen, start, ende, max(2, int(3 * s)))
            except Exception:
                pass
            self._draw_ausgang_symbol(ausgang, cx, cy, r, col, s)
            box = pygame.Rect(cx - r // 2, cy - r // 2, r, r)
            self._flag_tag_rects.append((box, f'ausgang:{ecke}', card))
            if ausgang == AUSGANG_ERSETZT and ersatz:
                txt = self.font_tiny.render(
                    T('ausgang_ersetzt_durch', was=TCard(ersatz)), True, col)
                self.screen.blit(txt, (ox + (eff_w - txt.get_width()) // 2,
                                       y + h - int(16 * s)))

    def _ausgang_tooltip(self, ecke, card):
        """Hovertext einer Ausgangs-Ecke."""
        ausgang = getattr(card, 'ausgang_use' if ecke == 'use' else 'ausgang_pushoff', None)
        ersatz  = getattr(card, 'ersatz_use' if ecke == 'use' else 'ersatz_pushoff', None)
        seite   = 'use' if ecke == 'use' else 'push'
        if ausgang is None:
            return T(f'ausgang_{seite}_nie')
        if ausgang == AUSGANG_ERSETZT:
            if ersatz is None and ecke == 'use' and any(
                    isinstance(e, tuple) and e and e[0] == 'wahl_wird_zu'
                    for e in (getattr(card, 'folgekarten', None) or [])):
                return T('ausgang_use_ersetzt_wahl')
            return T(f'ausgang_{seite}_ersetzt', was=TCard(ersatz or '?'))
        return T(f'ausgang_{seite}_{ausgang}')

    def _draw_effekt_zeilen(self, card, ox, y, eff_w, h, s, dark_bg, bottom_line, zentren):
        """Zeichnet die Effektzeilen aus card.effekte und verbindet jede per
        Linie mit dem Viertelkreis ihrer Herkunft. Gibt die neue bottom_line
        zurück."""
        effekte = getattr(card, 'effekte', None) or []
        if not effekte:
            return bottom_line
        gut_col  = (140, 210, 160) if dark_bg else (30, 120, 60)
        bad_col  = (225, 110, 110) if dark_bg else (185, 40, 40)
        neut_col = (200, 195, 205) if dark_bg else (60, 55, 65)
        line_col = (150, 145, 150) if dark_bg else (40, 35, 40)
        # Zentriert zwischen den beiden Viertelkreis-Enden, nicht linksbündig:
        # die Zeilen gehören optisch zwischen die Ecken, an denen sie hängen.
        mitte_x    = ox + eff_w // 2
        freie_breite = self._freie_breite_fn(y, eff_w, h, s)

        # Längster Effekt nach OBEN: von unten nach oben gezeichnet, also die
        # kurzen zuerst. Oben ist am meisten Platz, dort passt der längste Text.
        # Der Rang schlägt die Länge: Nebenwirkungen (rang=-1) sinken unter die
        # Handlungen, egal wie kurz oder lang diese sind.
        effekte = sorted(effekte,
                         key=lambda e: (getattr(e, 'rang', 0),
                                        len(self._effekt_text(e))))
        for eff in effekte:
            text = self._effekt_text(eff)
            if eff.bedingt:
                text += ' ?'
            col  = gut_col if eff.gut else (bad_col if eff.gut is False else neut_col)
            # Wahl-Gruppen („A / B / C") sind bewusst EIN Effekt und sollen als
            # Ganzes hoverbar bleiben – zu breite Zeilen werden deshalb
            # umgebrochen statt aufgeteilt. Die Verbindungslinie hängt an der
            # Mitte des ganzen Blocks, nicht an einer einzelnen Zeile.
            font, zeilen = self._effekt_layout(text, bottom_line, freie_breite)
            zh      = font.get_height()
            block_h = len(zeilen) * zh
            top     = bottom_line - block_h
            breiteste = 0
            for i, zl in enumerate(zeilen):
                zs = font.render(zl, True, col)
                breiteste = max(breiteste, zs.get_width())
                self.screen.blit(zs, (mitte_x - zs.get_width() // 2, top + i * zh))
            tx = mitte_x - breiteste // 2
            ty = top
            # Hover-Fläche für den ganzen Effekt (z.B. die Wahl-Gruppe)
            self._flag_tag_rects.append(
                (pygame.Rect(tx, ty, breiteste, block_h), f'effekt:{eff.key}', card))
            # Genannte Folgekarten einzeln hoverbar machen → Projektionskette.
            self._register_effekt_cardrefs(eff, zeilen, font, mitte_x, top, zh)
            # Verbindungslinie zum Viertelkreis der Herkunft. 'beide' bekommt
            # zwei Linien – der Effekt hängt ja wirklich an beiden Ereignissen.
            # Doppelte Strichstärke; gezeichnet wird VOR den Kreisen, damit sie
            # dort verschwinden statt sie zu durchschneiden.
            ecken = (['use', 'pushoff'] if eff.herkunft == 'beide'
                     else [eff.herkunft])
            anker_y = ty + block_h // 2
            for ecke in ecken:
                if ecke not in zentren:
                    continue
                zx, zy = zentren[ecke]
                start  = (tx - int(4 * s), anker_y) if ecke == 'use' else \
                         (tx + breiteste + int(4 * s), anker_y)
                try:
                    pygame.draw.line(self.screen, line_col, start, (zx, zy),
                                     max(3, int(3 * s)))
                except Exception:
                    pass
            bottom_line -= block_h + int(3 * s)
        return bottom_line

    def _register_effekt_cardrefs(self, eff, zeilen, font, mitte_x, top, zh):
        """Legt für jeden in einer Effektzeile GENANNTEN Kartennamen ein eigenes
        Hover-Rect an (cardref → Projektion der Karte). Ohne das wäre nur die
        ganze Zeile hoverbar und man könnte bei „A / B / C" nicht sagen, welche
        Karte gemeint ist.

        Die Zeile ist zu diesem Zeitpunkt schon umgebrochen und zentriert
        gezeichnet; die Namen werden deshalb im zusammengesetzten Text gesucht
        und pro Zeile in x-Positionen zurückgerechnet. Läuft ein Name über den
        Umbruch, bekommt er je Teilstück ein Rect.

        Zuständig ist allein das Vorhandensein von params['keys'], nicht mehr
        ein bestimmter tag_key: damit ist JEDE Effektzeile, die Karten NENNT,
        automatisch projizierbar (Folgekarten wie Bürgerkriegspool), statt dass
        jede neue Textform hier einzeln nachgetragen werden müsste."""
        keys = list(eff.params.get('keys', []) or [])
        if not keys:
            return
        namen  = [TCard(n) for n in folge_namen(keys)]
        voll   = ' '.join(zeilen)
        starts, pos = [], 0
        for zl in zeilen:
            starts.append(pos)
            pos += len(zl) + 1
        such = 0
        for key, name in zip(keys, namen):
            i = voll.find(name, such)
            if i < 0:
                continue
            such = i + len(name)
            for zi, zl in enumerate(zeilen):
                a = max(i, starts[zi])
                b = min(i + len(name), starts[zi] + len(zl))
                if a >= b:
                    continue
                lx = mitte_x - font.size(zl)[0] // 2
                x0 = lx + font.size(zl[:a - starts[zi]])[0]
                x1 = lx + font.size(zl[:b - starts[zi]])[0]
                rect = pygame.Rect(x0 - 2, top + zi * zh, (x1 - x0) + 4, zh)
                self._card_ref_rects.append(
                    (rect, key, self._cur_card_rect or rect, False))

    def _freie_breite_fn(self, y, eff_w, h, s):
        """Liefert eine Funktion bottom_line → nutzbare Textbreite.

        Der Viertelkreis nimmt nach oben hin weniger Platz weg (Kreisgleichung),
        deshalb passt oben mehr Text hin – genau darum stehen die längsten
        Effekte oben. Als Methode herausgezogen, damit auch die Zeilen außerhalb
        des Effektmodells (Seher, Razzia-Formel, Mond …) dieselbe Geometrie
        benutzen und nicht mehr über den Kartenrand laufen."""
        unterkante = y + h
        R          = self.AUSGANG_R * s

        def freie_breite(bl):
            dy  = max(0.0, unterkante - bl)
            weg = 2 * math.sqrt(max(0.0, R * R - dy * dy)) if dy < R else 0.0
            return max(int(40 * s), int(eff_w - weg - 10 * s))
        return freie_breite

    def _blit_fx_zeile(self, text, col, ox, eff_w, bottom_line, freie_breite):
        """Zeichnet EINE Zusatzzeile (kein Modelleffekt) mit demselben Layout
        wie die Effektzeilen: zentriert, umgebrochen, notfalls kleiner oder
        gekürzt. Gibt die neue bottom_line zurück."""
        font, zeilen = self._effekt_layout(text, bottom_line, freie_breite)
        zh   = font.get_height()
        top  = bottom_line - len(zeilen) * zh
        for i, zl in enumerate(zeilen):
            zs = font.render(zl, True, col)
            self.screen.blit(zs, (ox + (eff_w - zs.get_width()) // 2, top + i * zh))
        return top - max(2, int(2 * (eff_w / 228.0)))

    def _effekt_layout(self, text, bottom_line, freie_breite):
        """Sucht Schrift und Zeilenumbruch für EINE Effektzeile so, dass sie
        garantiert zwischen die Viertelkreise passt.

        Die nutzbare Breite hängt von der Höhe ab (unten schneidet der Kreis
        mehr weg), und die Höhe hängt von der Zeilenzahl ab – deshalb wird
        iteriert: umbrechen, Blockhöhe bestimmen, mit der Breite an der neuen
        Oberkante nochmal umbrechen. Passt es dann immer noch nicht, wird die
        Schrift eine Stufe kleiner gewählt, statt über den Kreis zu laufen.
        """
        def breiten(n, font):
            """Nutzbare Breite je Zeile, wenn der Block n Zeilen hoch ist.

            Gemessen an der UNTERKANTE der Zeile, nicht an ihrer Oberkante:
            der Viertelkreis frisst sich nach unten immer weiter herein, und
            die Glyphen stehen bis zur Unterkante. Mit der Oberkante gemessen
            galt jede Zeile als passend, während ihre untere Hälfte längst im
            Kreis lag – genau so lief der Text bisher in die Ecke."""
            zh   = font.get_height()
            oben = bottom_line - n * zh
            return lambda i: freie_breite(oben + (i + 1) * zh)

        for font in (self.font_tiny, self.font_micro):
            zeilen = self._wrap_effekt(text, freie_breite(bottom_line), font)
            for _ in range(4):                       # Fixpunkt suchen
                neu = self._wrap_effekt_variabel(text, font,
                                                 breiten(len(zeilen), font))
                if neu == zeilen:
                    break
                zeilen = neu
            breite = breiten(len(zeilen), font)
            if all(font.size(z)[0] <= breite(i) for i, z in enumerate(zeilen)):
                return font, zeilen
        # Auch die kleine Schrift reicht nicht: hart kürzen, damit nichts
        # über den Viertelkreis hinausragt – je Zeile mit IHRER eigenen Breite,
        # sonst überlebt die unterste Zeile die Kürzung unbeschadet und ragt
        # weiter heraus (die ist am Kreis die engste, nicht die großzügigste).
        font   = self.font_micro
        zeilen = self._wrap_effekt(text, freie_breite(bottom_line), font)
        breite = breiten(len(zeilen), font)
        zeilen = [self._kuerzen(z, breite(i), font)
                  for i, z in enumerate(zeilen)]
        return font, zeilen

    def _kuerzen(self, text, maxw, font):
        if font.size(text)[0] <= maxw:
            return text
        while text and font.size(text + '…')[0] > maxw:
            text = text[:-1]
        return text + '…'

    def _wrap_effekt(self, text, maxw, font=None):
        """Bricht eine Effektzeile wortweise auf `maxw` um. Gibt mindestens
        eine Zeile zurück."""
        font = font or self.font_tiny
        if font.size(text)[0] <= maxw:
            return [text]
        zeilen, akt = [], ''
        for wort in text.split(' '):
            probe = (akt + ' ' + wort).strip()
            if akt and font.size(probe)[0] > maxw:
                zeilen.append(akt)
                akt = wort
            else:
                akt = probe
        if akt:
            zeilen.append(akt)
        return zeilen or [text]

    def _wrap_effekt_variabel(self, text, font, breite):
        """Wie _wrap_effekt, aber jede Zeile hat ihre eigene nutzbare Breite
        (`breite(i)` für Zeile i). Der Viertelkreis nimmt weiter unten mehr
        weg – eine Zeile, die auf Höhe der Blockoberkante noch passt, ragt
        als UNTERSTE Zeile über den Kreis hinaus. Nur mit dieser Fassung
        umbricht der Text dort früher, wo wirklich weniger Platz ist."""
        zeilen, akt = [], ''
        for wort in text.split(' '):
            probe = (akt + ' ' + wort).strip()
            if akt and font.size(probe)[0] > breite(len(zeilen)):
                zeilen.append(akt)
                akt = wort
            else:
                akt = probe
        if akt:
            zeilen.append(akt)
        return zeilen or [text]

    def _effekt_text(self, eff):
        """Sichtbarer Text eines Effekts. Folgekarten werden hier gebaut, weil
        sie aus mehreren übersetzten Kartennamen plus Zielsymbol bestehen:
        „Name ↓", „3× Name ↑", „A / B / C ↓" (Wahl), „Name ×" (Entfernen)."""
        if eff.tag_key == 'card_fx_folge':
            namen = [TCard(n) for n in folge_namen(eff.params.get('keys', []))]
            txt   = ' / '.join(namen)          # Wahl: alle in EINER Zeile
            n     = eff.params.get('n', 1)
            if n and n > 1:
                txt = f"{n}× {txt}"
            if eff.params.get('einzeln'):
                txt += ' (1×)'
            # Geschütztes Leerzeichen: der Pfeil darf beim Umbruch nie allein
            # auf einer Zeile landen (_wrap_effekt trennt nur an ' ').
            pfeil = eff.params.get('pfeil', '')
            return f"{txt} {pfeil}".strip() if pfeil else txt
        try:
            return T(eff.tag_key, **self._effekt_params(eff))
        except Exception:
            return eff.tag_key

    def _effekt_params(self, eff):
        """Platzhalter eines Effekts auflösen – Ressourcennamen übersetzt."""
        p = dict(eff.params)
        if 'keys' in p:
            # Kartenschlüssel → übersetzte Namen als {namen}. Damit kann eine
            # Effektzeile eine Kartenliste NENNEN, ohne sie im Sprachschlüssel
            # zu duplizieren (Quelle bleibt die Kartendatenliste). Die Wahl-
            # Folgekarten (card_fx_folge) gehen diesen Weg NICHT – sie bauen
            # ihren Text in _effekt_text komplett selbst und kehren vorher um.
            p['namen'] = ' / '.join(TCard(n) for n in folge_namen(p['keys']))
        if 'res' in p:
            r = p['res']
            # {res} ist der RESSOURCEN-Name (Ressourcenertrag „+3 Vorrat"),
            # {name} der GEFAHREN-Name (Effektzeile „Erhöht deine Fresssucht").
            # Früher war beides derselbe String – daher „Gefahr Verdacht" für
            # etwas, das im Spiel überall Razzia heißt.
            p['res']  = TCard(RES_NAMES.get(r, r))
            p['name'] = TCard(GEFAHR_FX_NAMEN.get(r, RES_NAMES.get(r, r)))
        if 'delta' in p:
            d = p['delta']
            p['sign']  = '+' if d > 0 else ''
            p['delta'] = abs(d)
        return p

    def _flag_tooltip_text(self, key, card):
        if key.startswith('ausgang:'):
            return self._ausgang_tooltip(key.split(':', 1)[1], card)
        # Effektzeilen tragen 'effekt:<eff.key>'. Seit die Chips TÖDLICH,
        # GIERIG und „m Züge" entfallen sind, hängen deren Tooltips an der
        # Zeile – der Schlüssel wird deshalb ohne Präfix erneut aufgelöst,
        # statt hier jede Zeile einzeln nachzupflegen.
        if key.startswith('effekt:'):
            return self._flag_tooltip_text(key.split(':', 1)[1], card)
        if key == 'zuege':
            m = getattr(card, 'zuege', 1)
            if m <= 1:
                return T('flagtip_zuege_1')
            return T('flagtip_zuege_n', m=m, extra=m - 1)
        if key == 'gierig':
            parts = []
            for res, cnt, _ in card.inputs:
                if isinstance(res, tuple):
                    nm = '/'.join(TCard(RES_NAMES.get(r, r)) for r in res)
                else:
                    nm = TCard(RES_NAMES.get(res, res))
                parts.append(f"{cnt} {nm}")
            now    = ', '.join(parts) if parts else "–"
            faktor = getattr(card, 'gierig_faktor', 1)
            return T('flagtip_gierig', faktor=faktor, now=now)
        if key.startswith('folge_formula:'):
            parts_str = key[14:]
            lines = [T('flagtip_folge_header')]
            for part in parts_str.split('|'):
                if part.startswith('wahl:'):
                    keys = part[5:].split(',')
                    lines.append(T('flagtip_folge_wahl'))
                    for k in keys:
                        data = INSERT_CARD_DATA.get(k, {})
                        lines.append(f"    • {TCard(data.get('name', k))}")
                elif part.startswith('direct:'):
                    k = part[7:]
                    data = INSERT_CARD_DATA.get(k, {})
                    name = TCard(data.get('name', k))
                    lines.append(f"  → {name}")
                    inp = data.get('inputs', [])
                    out = data.get('outputs', [])
                    if inp:
                        rparts = [f"{cnt} {TCard(RES_NAMES.get(r, r)) if not isinstance(r, tuple) else '/'.join(TCard(RES_NAMES.get(x, x)) for x in r)}" for r, cnt, _ in inp]
                        lines.append(T('flagtip_folge_edukt') + ', '.join(rparts))
                    if out:
                        rparts = [f"{cnt} {TCard(RES_NAMES.get(r, r)) if not isinstance(r, tuple) else '/'.join(TCard(RES_NAMES.get(x, x)) for x in r)}" for r, cnt, _ in out]
                        lines.append(T('flagtip_folge_produkt') + ', '.join(rparts))
            return "\n".join(lines)
        if key.startswith('dtag:'):
            label = key[5:]
            return getattr(card, 'display_tags', {}).get(label, '')
        return FLAG_TIP_BY_KEY.get(key, "")

    def set_display_info(self, scale: float, ox: int, oy: int):
        """Muss nach jeder Auflösungsänderung aufgerufen werden."""
        self._display_scale = max(scale, 0.01)
        self._display_ox    = ox
        self._display_oy    = oy

    def draw_flag_tooltips(self, rects=None, cardrefs=None):
        """Zeigt beim Hovern über einen Flag-Tag eine kurze Erklärung.

        Ohne Argumente gilt das gesammelte Brett/Overlay; mit `rects`/`cardrefs`
        arbeitet dieselbe Mechanik auf einer fremden Rect-Menge – so bekommen
        die Projektionen der Kette exakt die gleichen Tooltips wie echte
        Karten, obwohl ihre Rects nicht im Brett-Satz stehen."""
        eigene = rects is None
        quelle = self._flag_tag_rects if eigene else rects
        refs   = self._card_ref_rects if cardrefs is None else cardrefs
        if not quelle:
            return
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)
        # Über einem Kartennamen gehört die Fläche der Projektion – dann keinen
        # Effekt-Tooltip darüberlegen (die Zeile registriert beides).
        if any(r.collidepoint(mx, my) for r, _k, _o, _s in refs):
            return
        # Projektionen liegen ÜBER dem Brett: darunter verdeckte Flag-Rects
        # dürfen keinen Tooltip mehr auslösen (für die Kette selbst gilt das
        # natürlich nicht – die zeichnet ihre Tooltips genau so).
        if eigene and any(p['rect'] and p['rect'].collidepoint(mx, my)
                          for p in self._chain):
            return
        for trect, key, card in quelle:
            if not trect.collidepoint(mx, my):
                continue
            _raw_tip = self._flag_tooltip_text(key, card)
            text = TCard(_raw_tip) if _raw_tip else ''
            if not text:
                continue
            box_w  = 325
            lines  = self._wrap_text(text, self.font_small, box_w - 16,
                                     max_lines=14)
            line_h = self.font_small.get_height() + 2
            box_h  = len(lines) * line_h + 12
            bx = max(4, min(trect.x, WIDTH - box_w - 6))
            by = trect.bottom + 6
            if by + box_h > HEIGHT:
                by = trect.y - box_h - 6
            bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
            bg.fill((20, 18, 24, 238))
            self.screen.blit(bg, (bx, by))
            pygame.draw.rect(self.screen, (210, 190, 120),
                             (bx, by, box_w, box_h), 1, border_radius=4)
            ty = by + 6
            for ln in lines:
                s = self.font_small.render(ln, True, (236, 230, 220))
                self.screen.blit(s, (bx + 8, ty))
                ty += line_h
            break

    # ── Ressourcen-Kreise ─────────────────────────────────────────────────────

    def draw_circle_resource(self, res, x, y, radius=RES_R):
        pygame.draw.circle(self.screen, RESOURCE_COLORS[res], (x, y), radius)
        pygame.draw.circle(self.screen, CARD_BORDER, (x, y), radius, 1)

    def draw_dual_circle_resource(self, res1, res2, x, y, radius=RES_R):
        """Kreis mit zwei senkrechten Halbkreisen: links = res1, rechts = res2.

        Sonderfall 'nichts': die echte Ressource steht IMMER links, die leere
        Seite rechts wird mit CARD_BG gefüllt, damit sie auf dunklen
        Kartenhintergründen (z.B. Ablagestapel, nicht-leistbar) klar als
        leer erkennbar ist."""
        steps = 32
        # 'nichts' immer nach rechts (echte Ressource links) drehen
        if res1 == 'nichts' and res2 != 'nichts':
            res1, res2 = res2, res1
        left_empty  = res1 == 'nichts'
        right_empty = res2 == 'nichts'

        left_col  = CARD_BG if left_empty  else RESOURCE_COLORS[res1]
        right_col = CARD_BG if right_empty else RESOURCE_COLORS[res2]

        left_pts = [(x, y)]
        for i in range(steps + 1):
            angle = math.pi / 2 + math.pi * i / steps
            left_pts.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        pygame.draw.polygon(self.screen, left_col, left_pts)

        right_pts = [(x, y)]
        for i in range(steps + 1):
            angle = -math.pi / 2 + math.pi * i / steps
            right_pts.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        pygame.draw.polygon(self.screen, right_col, right_pts)

        # Voller Umriss (markiert den Kreisrand auch über die leere Seite hinweg)
        pygame.draw.circle(self.screen, CARD_BORDER, (x, y), radius, 1)

    # Schwellwerte für Darstellungsmodus
    COMPACT_THRESHOLD = 15   # > 15: kompakt (Kreis + ×N)  – normale Kreisgröße
    MEDIUM_THRESHOLD  = 6    # ≤ 6: große Kreise 2×3; 7-15: mittel 3×5
    # Kompakter Ressourcenmodus (small=True): Kreise 20% kleiner, bis 8/Reihe,
    # ×N erst ab > 16. Wird genutzt, wenn sonst der Effekttext abgeschnitten würde.
    COMPACT_THRESHOLD_SMALL = 16

    @staticmethod
    def _small_circle_dims():
        """(radius, zell-gap) für den kompakten Ressourcenmodus – aus dem
        aktuellen (ggf. export-skalierten) RES_R abgeleitet (~20% kleiner)."""
        return max(4, int(RES_R * 0.8)), max(2, int(RES_R * 0.16))

    def _register_res_symbol_hover(self, cx, cy, r, recov, card, side):
        """Registriert ein Hover-Rect für das Recycling-/∞-Symbol auf einem
        Ressourcenkreis. side ∈ {'edukt','produkt'} bestimmt den Tooltip; ohne
        card/side (z.B. Gefahr-Vorschau) passiert nichts."""
        if card is None or side is None:
            return
        if recov == 'inf':
            key = 'res_inf_edukt' if side == 'edukt' else 'res_inf_produkt'
        elif recov:
            key = 'res_recyc_edukt' if side == 'edukt' else 'res_recyc_produkt'
        else:
            return
        pad  = int(6 * self._export_scale)
        rect = pygame.Rect(cx - r - pad, cy - r - pad, 2 * (r + pad), 2 * (r + pad))
        self._flag_tag_rects.append((rect, key, card))

    # Voraussetzungen auf der Mittellinie: bis zu so vielen Einheiten einzeln,
    # darüber kompakt als „○ ×N". Bei r=12 sind 5 Kreise 130 px breit – auf der
    # 212 px langen Linie bleiben damit gut 40 px Luft je Seite.
    REQ_MAX_EINZELN = 5
    REQ_RING_UNMET  = (215, 60, 70)

    def _draw_req_circle(self, res, x, y, r, erfuellt):
        """Ein Voraussetzungskreis. Unerfüllt → roter Ring statt dunklem Rand."""
        if isinstance(res, tuple):
            self.draw_dual_circle_resource(res[0], res[1], x, y, radius=r)
        else:
            self.draw_circle_resource(res, x, y, radius=r)
        if not erfuellt:
            pygame.draw.circle(self.screen, self.REQ_RING_UNMET, (x, y), r, 2)

    def draw_requirement_line(self, card, items, cx, cy, max_w=200, text_col=None):
        """Zeichnet die Voraussetzungen mittig AUF der Trennlinie.

        Die Kreise sind bewusst 20 % kleiner als Edukt/Produkt – so liest sich
        die Zeile als eigene Kategorie und nicht als dritte Edukt-Reihe. Ist die
        Voraussetzung nicht erfüllt, bekommt jeder Kreis einen roten Ring: die
        Karte ist dann gesperrt, obwohl das Edukt bezahlbar wäre."""
        if not items:
            return
        r, gap   = self._small_circle_dims()
        cell     = r * 2 + gap
        erfuellt = (self._gs_ref is None
                    or self._gs_ref.requirements_met(card))
        total    = sum(cnt for _, cnt, _ in items)

        if total <= self.REQ_MAX_EINZELN:
            units = []
            for res, cnt, _ in items:
                units.extend([res] * cnt)
            block_w = max(0, len(units) * cell - gap)
            x = cx - block_w // 2 + r
            for res in units:
                self._draw_req_circle(res, x, cy, r, erfuellt)
                x += cell
        else:
            # Kompakt: je Eintrag ein Kreis + „×N"; die Einträge stehen
            # nebeneinander, weil auf der Linie nur eine Zeile Platz hat.
            txt_gap = int(6 * self._export_scale)
            # Die Kartenschrift, nicht Weiß: die Mittellinie liegt auf hellem
            # Kartengrund, dort wäre weißer Text unlesbar.
            col     = text_col if text_col is not None else TEXT_DARK
            parts   = []
            for res, cnt, _ in items:
                ts = self.font_small.render(f"×{cnt}", True, col)
                parts.append((res, ts, r * 2 + txt_gap + ts.get_width()))
            block_w = sum(w for _, _, w in parts) + gap * (len(parts) - 1)
            x = cx - block_w // 2
            for res, ts, w in parts:
                self._draw_req_circle(res, x + r, cy, r, erfuellt)
                self.screen.blit(ts, (x + r * 2 + txt_gap,
                                      cy - ts.get_height() // 2))
                x += w + gap

        pad  = int(4 * self._export_scale)
        rect = pygame.Rect(cx - block_w // 2 - pad, cy - r - pad,
                           block_w + 2 * pad, 2 * (r + pad))
        self._flag_tag_rects.append((rect, 'res_voraussetzung', card))

    def draw_resource_group(self, items, cx, cy, max_w=120, max_h=None, small=False,
                            card=None, side=None):
        if not items:
            return 0
        total = sum(cnt for _, cnt, _ in items)

        if small:
            r, gap_cell = self._small_circle_dims()
            threshold   = self.COMPACT_THRESHOLD_SMALL
        else:
            r, gap_cell = RES_R, 4
            threshold   = self.COMPACT_THRESHOLD
        cell_sz = r * 2 + gap_cell

        if total > threshold:
            # Kompakt: ein Kreis + großes "×N" pro Item, je eine Zeile
            gap     = 8
            n       = len(items)
            h       = n * cell_sz
            start_y = cy - h // 2 + r
            for i, (res, count, recov) in enumerate(items):
                ts      = self.font_big.render(f"×{count}", True, (255, 255, 255))
                unit_w  = r * 2 + gap + ts.get_width()
                circ_x  = cx - unit_w // 2 + r
                iy      = start_y + i * cell_sz
                if isinstance(res, tuple):
                    self.draw_dual_circle_resource(res[0], res[1], circ_x, iy, radius=r)
                else:
                    self.draw_circle_resource(res, circ_x, iy, radius=r)
                if recov == 'inf':
                    self.draw_recovery_arrow(circ_x, iy, r)
                elif recov:
                    self.draw_card_to_discard(circ_x, iy, r)
                self._register_res_symbol_hover(circ_x, iy, r, recov, card, side)
                self.screen.blit(ts, (circ_x + r + gap,
                                      iy - ts.get_height() // 2))
            return h

        # Alle Kreise einzeln aufbauen
        circles = []
        for res, count, recov in items:
            for _ in range(count):
                circles.append((res, recov))

        if small:
            per_row = 8                 # kompakt: bis 8 pro Reihe → max 2 Reihen
        elif total <= self.MEDIUM_THRESHOLD:
            per_row = 3                 # ≤ 6: 2 Reihen à max 3
        else:
            per_row = 5                 # 7-15: 3 Reihen à max 5

        rows = [circles[i:i + per_row] for i in range(0, len(circles), per_row)]
        h    = len(rows) * cell_sz
        if max_h is not None and h > max_h and not small:
            r       = RES_R - 1
            cell_sz = r * 2 + gap_cell
            rows    = [circles[i:i + per_row] for i in range(0, len(circles), per_row)]
            h       = len(rows) * cell_sz

        start_y = cy - h // 2 + r
        for ri, row in enumerate(rows):
            row_w   = len(row) * cell_sz - gap_cell
            start_x = cx - row_w // 2 + r
            for ci, (res, recov) in enumerate(row):
                x = start_x + ci * cell_sz
                y = start_y + ri * cell_sz
                if isinstance(res, tuple):
                    self.draw_dual_circle_resource(res[0], res[1], x, y, radius=r)
                    continue
                self.draw_circle_resource(res, x, y, radius=r)
                if recov == 'inf':
                    self.draw_recovery_arrow(x, y, r)
                elif recov:
                    self.draw_card_to_discard(x, y, r)
                self._register_res_symbol_hover(x, y, r, recov, card, side)
        return h

    def _raserei_kultist_for(self, card):
        """Liefert (kultisten, ist_konkret).

        ist_konkret=True wenn der Edukt-Dual für diese Karte bereits aufgelöst
        wurde – entweder live im offenen Overlay (Klick-Zeit-Auflösung), oder
        per Auto-Resolve in dual_allocs. Dann steht die konkrete Verdacht-Zahl
        fest (kann 0 sein, wenn keine Kultisten zahlbar sind)."""
        # Live im Overlay (Klick-Zeit-Auflösung für die zuletzt gewählte Karte)
        pd = getattr(self, '_gs_pending_dual_ref', None)
        sel = getattr(self, '_gs_selection_ref', [])
        if pd is not None and pd.get('preview') and sel:
            last = sel[-1]
            if last.get('card') is card:
                if pd.get('res2') == 'kultist':
                    return pd.get('n2', 0), True
                if pd.get('res1') == 'kultist':
                    return pd.get('n1', 0), True
        # Nach Auto-Resolve / Bestätigung: aus dual_allocs lesen
        for entry in sel:
            if entry.get('card') is card and 'dual_allocs' in entry:
                k = sum(amt for res, amt in entry['dual_allocs']
                        if res == 'kultist')
                return k, True
        return 0, False

    def _spiegel_schliff_geld_for(self, card):
        """Liefert (geld_gezahlt, ist_konkret) für Spiegelschliff-Karte."""
        pd = getattr(self, '_gs_pending_dual_ref', None)
        sel = getattr(self, '_gs_selection_ref', [])
        if pd is not None and pd.get('preview') and sel:
            last = sel[-1]
            if last.get('card') is card:
                if pd.get('res1') == 'geld':
                    return pd.get('n1', 0), True
                if pd.get('res2') == 'geld':
                    return pd.get('n2', 0), True
        for entry in sel:
            if entry.get('card') is card and 'dual_allocs' in entry:
                g = sum(amt for res, amt in entry['dual_allocs'] if res == 'geld')
                return g, True
        return 0, False

    def _substitute_dual_allocs(self, card, eff_in_list):
        """Ersetzt Dual-Tupel-Einträge in eff_in_list durch aufgelöste Zuweisungen.

        Wenn der Spieler im Dual-Overlay bereits bestätigt hat (dual_allocs im
        Auswahl-Eintrag), werden die Dual-Tupel durch die konkreten Ressourcen
        ersetzt, damit das Edukt live die tatsächlichen Kosten zeigt."""
        if self._gs_ref is None:
            return eff_in_list
        allocs = None
        for entry in self._gs_ref.selection:
            if entry.get('card') is card and 'dual_allocs' in entry:
                allocs = entry['dual_allocs']
                break
        if not allocs:
            return eff_in_list
        result = []
        alloc_pos = 0
        for res, cnt, recyc in eff_in_list:
            if isinstance(res, tuple) and alloc_pos < len(allocs):
                start = alloc_pos
                assigned = 0
                while assigned < cnt and alloc_pos < len(allocs):
                    _, a = allocs[alloc_pos]
                    assigned += a
                    alloc_pos += 1
                any_real = False
                for r, a in allocs[start:alloc_pos]:
                    if r != 'nichts' and a > 0:
                        result.append((r, a, recyc))
                        any_real = True
                if not any_real:
                    result.append((res[0], cnt, recyc))
            else:
                result.append((res, cnt, recyc))
        return result

    def draw_spiegel_schliff_product(self, card, cx, cy, max_w=120, small=False):
        """Zeigt das dynamische Spiegelschliff-Produkt: Verdacht = BASIS − Geld."""
        geld, is_concrete = self._spiegel_schliff_geld_for(card)
        if is_concrete:
            verdacht = max(0, SPIEGEL_SCHLIFF_BASIS - geld)
            if verdacht > 0:
                self.draw_resource_group(
                    [('verdacht', verdacht, False)], cx, cy, max_w=max_w, small=small)
            return
        # Generische Formel: [Verdacht] = BASIS − [Geld]
        r = self._small_circle_dims()[0] if small else RES_R
        gap = 6
        ts_eq = self.font_big.render(f"= {SPIEGEL_SCHLIFF_BASIS} −", True, (255, 255, 255))
        unit_w = r * 2 + gap + ts_eq.get_width() + gap + r * 2
        x = cx - unit_w // 2 + r
        self.draw_circle_resource('verdacht', x, cy, radius=r)
        x += r + gap
        self.screen.blit(ts_eq, (x, cy - ts_eq.get_height() // 2))
        x += ts_eq.get_width() + gap + r
        self.draw_circle_resource('geld', x, cy, radius=r)

    def draw_raserei_product(self, card, cx, cy, max_w=120, small=False):
        """Anzeige des dynamischen Raserei-Produkts.

        Aufgelöst → konkrete Verdacht-Zahl (×N), oder gar nichts wenn N=0
        (kein Kultist im Edukt gewählt).
        Sonst → generische Formel [Verdacht] × N · #[Kultist]."""
        chosen_k, is_concrete = self._raserei_kultist_for(card)
        if is_concrete:
            amount = chosen_k * RASEREI_VERDACHT_JE_KULTIST
            if amount > 0:
                self.draw_resource_group(
                    [('verdacht', amount, False)], cx, cy, max_w=max_w, small=small)
            return

        r = self._small_circle_dims()[0] if small else RES_R
        gap = 6
        ts_m = self.font_big.render(f"× {RASEREI_VERDACHT_JE_KULTIST} ·", True, (255, 255, 255))
        ts_h = self.font_big.render("#", True, (255, 255, 255))
        unit_w = (r * 2 + gap + ts_m.get_width() + gap
                  + ts_h.get_width() + gap + r * 2)
        start_x = cx - unit_w // 2
        x = start_x + r
        self.draw_circle_resource('verdacht', x, cy, radius=r)
        x += r + gap
        self.screen.blit(ts_m, (x, cy - ts_m.get_height() // 2))
        x += ts_m.get_width() + gap
        self.screen.blit(ts_h, (x, cy - ts_h.get_height() // 2))
        x += ts_h.get_width() + gap + r
        self.draw_circle_resource('kultist', x, cy, radius=r)

    def draw_dual_resource_group(self, count, res1, res2, cx, cy, max_w=120, small=False):
        """Zeichnet 'count' Doppelressourcenkreise (res1 links, res2 rechts).
        Ab Schwelle kompakt mit ×N."""
        if count <= 0:
            return 0
        if small:
            r, gap_cell = self._small_circle_dims()
            threshold   = self.COMPACT_THRESHOLD_SMALL
        else:
            r, gap_cell = RES_R, 4
            threshold   = self.COMPACT_THRESHOLD
        cell_sz = r * 2 + gap_cell
        if count > threshold:
            gap    = 8
            ts     = self.font_big.render(f"×{count}", True, (255, 255, 255))
            unit_w = r * 2 + gap + ts.get_width()
            circ_x = cx - unit_w // 2 + r
            self.draw_dual_circle_resource(res1, res2, circ_x, cy, radius=r)
            self.screen.blit(ts, (circ_x + r + gap, cy - ts.get_height() // 2))
            return cell_sz
        else:
            per_row = 8 if small else max(1, max_w // cell_sz)
            rows    = [list(range(i, min(i + per_row, count)))
                       for i in range(0, count, per_row)]
            h       = len(rows) * cell_sz
            start_y = cy - h // 2 + r
            for ri, row in enumerate(rows):
                row_w   = len(row) * cell_sz - gap_cell
                start_x = cx - row_w // 2 + r
                for ci in range(len(row)):
                    x = start_x + ci * cell_sz
                    y = start_y + ri * cell_sz
                    self.draw_dual_circle_resource(res1, res2, x, y, radius=r)
            return h

    def draw_beschlagnahmung_product(self, cx, cy, max_w, s):
        """Freitext im Produktbereich der Beschlagnahmung: erklärt, dass bei
        Zerstörung (ungenutzt verschoben) ALLE ∞-Karten der aktuellen Ziel-
        Ressource aus dem Spiel verschwinden. Bewusst größer als der übrige
        Effekttext; darunter das ∞-Symbol der betroffenen Ressource (oder ein
        Hinweis, falls aktuell keine ∞-Ressource im Spiel ist)."""
        res, _  = self._beschlagnahmung_target
        font    = pygame.font.SysFont('arial', max(12, int(16 * s)), bold=True)
        col     = (235, 95, 95)           # Gefahren-/Verdachtsrot
        text    = (T('beschlag_push') if res
                   else T('beschlag_kein_effekt'))
        lines   = self._wrap_text(text, font, max_w, max_lines=4)
        line_h  = font.get_height()
        r       = int(RES_R * 0.95)
        sym_h   = (2 * r + int(6 * s)) if res else 0
        total_h = len(lines) * line_h + sym_h
        ty = cy - total_h // 2
        for ln in lines:
            surf = font.render(ln, True, col)
            self.screen.blit(surf, (cx - surf.get_width() // 2, ty))
            ty += line_h
        if res:
            sy = ty + r + int(2 * s)
            self.draw_circle_resource(res, cx, sy, r)
            self.draw_recovery_arrow(cx, sy, r)   # ∞-Markierung

    def draw_polizei_warning_product(self, cx, cy, max_w, s, reason='keine_gefahr', msg=None):
        """Großer Warntext im Produktbereich wenn die Karte gerade gesperrt ist.
        msg überschreibt den Polizei-Standardtext (z.B. für Ablenkungsmanöver)."""
        font  = pygame.font.SysFont('arial', max(12, int(16 * s)), bold=True)
        col   = (235, 95, 95)
        if msg is None:
            # Es gibt nur noch einen Polizei-Sperrgrund ('keine_gefahr'); die
            # Verdacht-≤25-Sperre ist entfallen (s. polizei_block_reason).
            msg = T('polizei_warn_keine_akte')
        lines = self._wrap_text(msg, font, max_w, max_lines=4)
        line_h = font.get_height()
        total_h = len(lines) * line_h
        ty = cy - total_h // 2
        for ln in lines:
            surf = font.render(ln, True, col)
            self.screen.blit(surf, (cx - surf.get_width() // 2, ty))
            ty += line_h

    def draw_recovery_arrow(self, cx, cy, res_r):
        s       = self._export_scale
        color   = (40, 110, 220)
        outer_r = res_r + int(5*s)
        rect    = pygame.Rect(cx - outer_r, cy - outer_r, outer_r * 2, outer_r * 2)
        start_a = math.radians(35)
        end_a   = math.radians(325)
        pygame.draw.arc(self.screen, color, rect, start_a, end_a, max(1, int(2*s)))
        px = cx + outer_r * math.cos(start_a)
        py = cy - outer_r * math.sin(start_a)
        tx = math.sin(start_a)
        ty = math.cos(start_a)
        head  = int(5*s)
        tip   = (int(px + tx * head), int(py + ty * head))
        base1 = (int(px + (-ty) * head * 0.7), int(py + tx * head * 0.7))
        base2 = (int(px - (-ty) * head * 0.7), int(py - tx * head * 0.7))
        pygame.draw.polygon(self.screen, color, [tip, base1, base2])

    def draw_card_to_discard(self, cx, cy, res_r):
        s     = self._export_scale
        dark  = (20, 18, 25)
        light = (255, 255, 255)
        sy   = cy
        x0   = cx - int(7*s)
        x1   = cx - int(1*s)
        tipx = cx + int(2*s)
        head     = [(tipx, sy), (x1, sy - int(4*s)), (x1, sy + int(4*s))]
        head_big = [(tipx + int(2*s), sy), (x1 - int(2*s), sy - int(6*s)), (x1 - int(2*s), sy + int(6*s))]
        cw, ch   = int(5*s), int(9*s)
        rect = pygame.Rect(cx + int(3*s), sy - ch // 2, cw, ch)
        pygame.draw.line(self.screen, dark,  (x0, sy), (x1, sy), max(1, int(5*s)))
        pygame.draw.polygon(self.screen, dark, head_big)
        pygame.draw.rect(self.screen, dark, rect, max(1, int(3*s)))
        pygame.draw.line(self.screen, light, (x0, sy), (x1, sy), max(1, int(2*s)))
        pygame.draw.polygon(self.screen, light, head)
        pygame.draw.rect(self.screen, light, rect, 1)

    # ── Leere Stapel ─────────────────────────────────────────────────────────

    def draw_empty_pile(self, x, y, label):
        rect = pygame.Rect(x, y, CARD_W, CARD_H)
        pygame.draw.rect(self.screen, LOCKED_SLOT_BG, rect, border_radius=8)
        pygame.draw.rect(self.screen, LOCKED_SLOT_BORDER, rect, 2, border_radius=8)
        pygame.draw.line(self.screen, LOCKED_SLOT_BORDER,
                         (x + 20, y + 20), (x + CARD_W - 20, y + CARD_H - 20), 1)
        pygame.draw.line(self.screen, LOCKED_SLOT_BORDER,
                         (x + CARD_W - 20, y + 20), (x + 20, y + CARD_H - 20), 1)
        txt  = self.font_label.render(label, True, TEXT_DIM)
        leer = self.font_small.render(T('pile_empty'), True, TEXT_DIM)
        self.screen.blit(txt,  (x + (CARD_W - txt.get_width())  // 2, y + CARD_H // 2 - 10))
        self.screen.blit(leer, (x + (CARD_W - leer.get_width()) // 2, y + CARD_H // 2 + 12))

    def draw_shuffle_anim(self, gs, x, y):
        t      = gs.shuffle_t / gs.shuffle_duration
        cycles = 3
        within = (t * cycles) % 1.0
        offset = int(within * 2 * 28) if within < 0.5 else int((1 - (within - 0.5) * 2) * 28)
        self.draw_card_back(x - offset, y, count=0, label="")
        self.draw_card_back(x + offset, y, count=0, label="")
        s = self.font_label.render(T('pile_shuffle'), True, TEXT_LIGHT)
        self.screen.blit(s, (x + (CARD_W - s.get_width()) // 2, y - 26))

    # ── Kartenrücken ─────────────────────────────────────────────────────────

    def draw_card_back(self, x, y, w=CARD_W, h=CARD_H, count=0, label="", scale_x=1.0):
        eff_w = max(2, int(w * scale_x))
        ox    = x + (w - eff_w) // 2
        rect  = pygame.Rect(ox, y, eff_w, h)
        pygame.draw.rect(self.screen, CARD_BACK_COLOR, rect, border_radius=8)
        pygame.draw.rect(self.screen, CARD_BACK_BORDER, rect, 3, border_radius=8)
        if scale_x > 0.6:
            cx, cy = ox + eff_w // 2, y + h // 2
            pygame.draw.circle(self.screen, CARD_BACK_BORDER, (cx, cy), 36, 2)
            pygame.draw.circle(self.screen, CARD_BACK_BORDER, (cx, cy), 26, 1)
            if label:
                txt = self.font_label.render(label, True, TEXT_LIGHT)
                self.screen.blit(txt, (ox + 8, y + 8))
            if count > 0:
                txt = self.font_big.render(str(count), True, TEXT_LIGHT)
                self.screen.blit(txt, (ox + eff_w - 40, y + h - 38))

    def draw_auto_push_counter(self, gs):
        """Rundenzeiger: wie viele automatische Zugbestätigungen noch anstehen.

        Sitzt mittig auf dem Nachziehstapel und liest `auto_push_remaining` jeden
        Frame frisch. Die Zahl geht damit auch WIEDER HOCH, wenn die laufende
        Kette unterwegs weitere Züge einsammelt – etwa ein herausgeschobener
        Schwächeanfall (s. GameState.start_auto_push: Züge addieren sich)."""
        n = getattr(gs, 'auto_push_remaining', 0)
        if n <= 0:
            return
        num_surf = self.font_res_num.render(str(n), True, (255, 235, 190))
        lbl_surf = self.font_uses.render(T('auto_push_counter'), True, (235, 190, 120))
        pad_x, pad_y = 22, 12
        box_w = min(CARD_W - 10,
                    max(num_surf.get_width(), lbl_surf.get_width()) + 2 * pad_x)
        box_h = num_surf.get_height() + lbl_surf.get_height() + 2 * pad_y + 2
        box_x = DRAW_X + (CARD_W - box_w) // 2
        box_y = DRAW_Y + (CARD_H - box_h) // 2

        panel = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (22, 14, 8, 230), panel.get_rect(), border_radius=12)
        self.screen.blit(panel, (box_x, box_y))
        pygame.draw.rect(self.screen, (215, 160, 70),
                         (box_x, box_y, box_w, box_h), 3, border_radius=12)
        self.screen.blit(num_surf, (box_x + (box_w - num_surf.get_width()) // 2,
                                    box_y + pad_y))
        self.screen.blit(lbl_surf, (box_x + (box_w - lbl_surf.get_width()) // 2,
                                    box_y + pad_y + num_surf.get_height() + 2))

    # ── Karte ─────────────────────────────────────────────────────────────────

    @staticmethod
    def _danger_mods_collapse_text(danger_mods):
        """≥6 uniforme danger_mods → eine zusammenfassende Zeile, sonst None.
          • alle (res, -5)            → 'Alle Gefahren → 0'  (Banneffekt)
          • alle (res, 'set', L), L gleich → 'Alle Ressourcen-Gefahren → Lv.L'
        Hält die Effektzeile kompakt, statt 6–7 Einzelzeilen zu zeigen."""
        if len(danger_mods) < 6:
            return None
        if all(len(e) == 2 and e[1] == -5 for e in danger_mods):
            return T('card_fx_alle_gefahren_0')
        if all(len(e) == 3 and e[1] == 'set' for e in danger_mods):
            levels = {e[2] for e in danger_mods}
            if len(levels) == 1:
                return T('card_fx_alle_gefahren_set', lv=next(iter(levels)))
        return None

    def _blit_fx_segments(self, segments, x, bottom, font, card, max_w):
        """Rendert eine Effektzeile aus Segmenten links→rechts; Grundlinie unten
        bei `bottom`. Jedes Segment ist (text, color, tip_key|None). Für Segmente
        mit tip_key wird ein Hover-Rect (key = tip_key) in _flag_tag_rects
        registriert → einzeln hoverbares Symbol. Bricht bei max_w mit '…' ab.
        Gibt die Gesamthöhe der Zeile zurück."""
        cx       = x
        line_h   = font.get_height()
        for text, color, tip in segments:
            surf = font.render(text, True, color)
            w    = surf.get_width()
            if w > 0 and (cx + w) - x > max_w:
                ell = font.render('…', True, color)
                self.screen.blit(ell, (cx, bottom - line_h))
                break
            self.screen.blit(surf, (cx, bottom - line_h))
            if tip:
                # Hover-Rect um das Segment (leicht gepolstert für kleine Glyphen).
                pad  = 2
                rect = pygame.Rect(cx - pad, bottom - line_h, w + 2 * pad, line_h)
                if tip.startswith('cardref:'):
                    # Kartenname → Hover-Projektion der referenzierten Karte. Das
                    # Rect der Trägerkarte wandert mit: daran hängt die Kette.
                    owner = self._cur_card_rect or rect
                    self._card_ref_rects.append(
                        (rect, tip[len('cardref:'):], owner, False))
                else:
                    self._flag_tag_rects.append((rect, tip, card))
            cx += w
        return line_h

    def _build_folge_segments(self, card, dark_bg):
        """Baut die Folgekarten-Zeile als Segmentliste [text, color, key].
        Kartennamen tragen einen 'cardref:<key>'-Key (Hover → Zoom-Vorschau der
        referenzierten Karte), Symbole ihren sym_*-Key. Gemeinsame Quelle für
        Zeichnen (draw_card) und Zeilenzählung (_count_effect_lines)."""
        folge_list = getattr(card, 'folgekarten', [])
        if not folge_list or card.card_type == CT_RESOURCE:
            return []
        fol_col    = (200, 140, 240) if dark_bg else (150, 50, 180)
        cross_col  = (235, 110, 110) if dark_bg else (185, 40, 40)
        # Gefahren-Folgekarten: Name in Gefahren-/Verdachtsrot statt Lila.
        danger_col = (235, 95, 95) if dark_bg else (180, 30, 30)
        _UP = ('nachzieh', 'nachziehstapel')

        def _is_danger(k):
            return INSERT_CARD_DATA.get(k, {}).get('type') == 'danger'

        segments = []

        def _nm(txt, ref=None):
            # ref = Insert-Key der referenzierten Karte → Hover-Zoom-Vorschau.
            # Referenziert der Name eine Gefahr, wird er rot dargestellt.
            col = danger_col if (ref and _is_danger(ref)) else fol_col
            segments.append([txt, col, ('cardref:' + ref) if ref else None])

        def _sy(txt, key, col=None):
            segments.append([txt, col or fol_col, key])

        def _ziel_sym(ziel):
            _sy('↑', 'sym_nachzieh') if ziel in _UP else _sy('↓', 'sym_ablage')

        def _iname(k):
            return TCard(INSERT_CARD_DATA.get(k, {}).get('name', k))

        for ei, entry in enumerate(folge_list):
            if ei > 0:
                _sy(' + ', 'sym_und')
            tag = entry[0]
            if tag == 'wahl' and len(entry) == 3:
                _, keys, ziel = entry
                _nm('(')
                for i, k in enumerate(keys):
                    if i > 0:
                        _sy(' / ', 'sym_oder')
                    _nm(_iname(k), ref=k)
                _nm(') ')
                _ziel_sym(ziel)
            elif tag == 'legen_n' and len(entry) == 4:
                _, k, n, ziel = entry
                _nm(_iname(k) + f' ×{n} ', ref=k)
                _ziel_sym(ziel)
            elif tag == 'entfernt' and len(entry) == 2:
                _, k = entry
                _nm(_iname(k) + ' ', ref=k)
                _sy('×', 'sym_entfernen', cross_col)
            elif tag == 'entfernt_einen' and len(entry) == 2:
                _, k = entry
                _nm(_iname(k) + ' (1×) ', ref=k)
                _sy('×', 'sym_entfernen', cross_col)
            elif tag == 'wird_zu' and len(entry) == 2:
                _, k = entry
                _sy('→', 'sym_wirdzu')
                _nm(' ' + _iname(k), ref=k)
            else:
                k, ziel = entry
                _nm(_iname(k) + ' ', ref=k)
                _ziel_sym(ziel)

        return segments

    @staticmethod
    def _expand_fx_words(segments):
        """Zerlegt Text-Segmente in Wort-Segmente (jedes Wort behält Farbe/Key),
        damit der Umbruch an ganzen Wörtern UND an Symbolen erfolgen kann –
        nie mitten im Wort. Symbole (ohne internes Leerzeichen) bleiben ganz."""
        out = []
        for seg in segments:
            text, col, key = seg[0], seg[1], seg[2]
            # Tokens: 'Wort' + folgende Leerzeichen, oder reine Leerzeichen-Blöcke
            for tok in re.findall(r'\S+\s*|\s+', text):
                out.append([tok, col, key])
        return out

    def _wrap_fx_segments(self, segments, font, max_w):
        """Bricht eine (wort-expandierte) Segmentliste in mehrere Zeilen um –
        ausschließlich an Segmentgrenzen (ganze Wörter / Symbole). Gibt eine
        Liste von Zeilen zurück (jede Zeile = Liste von Segmenten)."""
        lines, cur, cur_w = [], [], 0
        for seg in segments:
            w = font.size(seg[0])[0]
            if not cur and seg[0].strip() == '':
                continue                      # kein führendes Leerzeichen
            if cur and cur_w + w > max_w:
                lines.append(cur)
                cur, cur_w = [], 0
                if seg[0].strip() == '':
                    continue
            cur.append(seg)
            cur_w += w
        if cur:
            lines.append(cur)
        return lines

    def _folge_wrapped_lines(self, card, dark_bg, font, max_w):
        """Liefert die umgebrochenen Folgekarten-Zeilen (Liste von Segment-Zeilen)."""
        segs = self._build_folge_segments(card, dark_bg)
        if not segs:
            return []
        return self._wrap_fx_segments(self._expand_fx_words(segs), font, max_w)

    def _build_kombi_segments(self, card, dark_bg):
        """Baut die Kombi-Formel („a + b = d") als Segmentliste [text, color, key].
        ' + ' und ' = ' werden zu einzeln hoverbaren Kombi-Symbolen (sym_kombi),
        der Rest sind Namen. Gemeinsame Quelle für Zeichnen (draw_card) und
        Zeilenzählung (_count_effect_lines). Leer, wenn keine Kombi-Gruppe."""
        gid = getattr(card, 'kombi', None)
        if gid is None or gid not in KOMBI_GROUPS:
            return []
        kombi_col = (255, 170, 120) if dark_bg else (185, 70, 20)
        teile = KOMBI_GROUPS[gid].get('formel_teile')
        if not teile:
            # Fallback ohne Kurznamen: volle Kartennamen, aber ebenfalls mit
            # Kartenverweis – die Zeile bleibt damit auch hier hoverbar.
            teile = []
            for i, k in enumerate(KOMBI_GROUPS[gid]['members']):
                if i:
                    teile.append('+')
                teile.append((INSERT_CARD_DATA.get(k, {}).get('name', k), k))
            teile.append('=')
            for i, e in enumerate([e for e in KOMBI_GROUPS[gid]['folgekarten']
                                   if e and e[0] in INSERT_CARD_DATA]):
                if i:
                    teile.append('+')
                teile.append((INSERT_CARD_DATA[e[0]].get('name', e[0]), e[0]))
        segments = []
        for tok in teile:
            if isinstance(tok, str):
                segments.append([f' {tok} ', kombi_col, 'sym_kombi'])
            else:
                # Kartenverweis: Hover zeigt die gemeinte Karte (Projektion),
                # genau wie ein Kartenname in einer Folgekarten-Zeile.
                label, key = tok
                segments.append([TCard(label), kombi_col, 'cardref:' + key])
        return segments

    def _kombi_wrapped_lines(self, card, dark_bg, font, max_w):
        """Liefert die umgebrochenen Kombi-Formel-Zeilen (Liste von Segment-Zeilen)."""
        segs = self._build_kombi_segments(card, dark_bg)
        if not segs:
            return []
        return self._wrap_fx_segments(self._expand_fx_words(segs), font, max_w)

    def _blit_fx_wrapped(self, lines, x, bottom, font, card, max_w):
        """Zeichnet mehrere Effektzeilen bottom-verankert: die UNTERSTE Zeile
        sitzt auf `bottom`, weitere stapeln nach oben. Gibt die Gesamthöhe zurück."""
        line_h = font.get_height()
        n = len(lines)
        for i, line in enumerate(lines):
            line_bottom = bottom - (n - 1 - i) * line_h
            self._blit_fx_segments(line, x, line_bottom, font, card, max_w)
        return n * line_h

    # Zeilenäquivalent, das der Vorratswechsel-Pfeil unten in der Kartenmitte
    # belegt (Pfeil + Preiskreise, s. draw_slots). Ohne diese Reservierung
    # liefen ihm die Produktkreise hinein: gemessen blieben bei „Bankraub" und
    # „Präzisionszugriff" (7 Produkteinheiten = 2 Kreisreihen) nur 38 px frei,
    # der Pfeil braucht rund 60.
    SWITCH_ARROW_LINES = 3

    def _count_effect_lines(self, card, eff_w=None, s=1):
        """Zählt die Effekt-Textzeilen unten auf der Karte (muss mit dem
        bottom_line-Zeichenblock in draw_card übereinstimmen). Dient nur der
        Kompakt-Entscheidung für die Ressourcenkreise."""
        if card.card_type == CT_RESOURCE:
            return 0
        n = 0
        if getattr(card, 'gegenkarte_key', None) is not None:
            n += self.SWITCH_ARROW_LINES
        # 'erleuchtung' fehlt hier bewusst: „alle Karten sichtbar" ist zum
        # Flag-Chip geworden und belegt unten keine Zeile mehr.
        if getattr(card, 'extra', None) in (
                'erleuchtung_discard', 'swap_io', 'wissen_floor_20'):
            n += 1
        if getattr(card, 'extra', None) is not None and card.extra.startswith('boost_uses'):
            n += 1
        if card.name in ('Prophet', 'Großer Seher'):
            n += 1
        if getattr(card, 'vertreibt_erleuchtung', False):
            n += 2      # „Entfernt Seher" + „Vertreibt … Erleuchtungen"
        if getattr(card, 'verdacht_razzia', False):
            n += 1
        if getattr(card, 'polizei_bedingung', False):
            n += 1
        if (getattr(card, 'danger_for', None) == 'reliquie'
                and not getattr(card, 'is_raecher', False)):
            n += 1
        if getattr(card, 'schwindend', False):
            n += 1
        if getattr(card, 'statisch', False):
            n += 2
        if getattr(card, 'mond_danger', False) and not getattr(card, 'tödlich', False):
            n += 1
        if getattr(card, 'unsägliches_verlangen', False):
            n += 1
        danger_mods = getattr(card, 'danger_mods', [])
        if danger_mods:
            n += 1 if self._danger_mods_collapse_text(danger_mods) else len(danger_mods)
        ungenutzt_mods = getattr(card, 'ungenutzt_danger_mods', [])
        if ungenutzt_mods:
            n += len(ungenutzt_mods)
        if getattr(card, 'folgekarten', []):
            # Folgekarten brechen wort-/symbolweise um und bekommen mind. 4 Zeilen
            # unten reserviert (mehr, wenn der umgebrochene Text länger wird),
            # damit Produktkreise sie nie überlappen.
            if eff_w is not None:
                wrapped = self._folge_wrapped_lines(
                    card, False, self.font_tiny, eff_w - int(10 * s))
                n += max(4, len(wrapped))
            else:
                n += 4
        if getattr(card, 'kombi', None) is not None:
            # Die Kombi-Formel bricht wort-/symbolweise um → so viele Zeilen
            # reservieren, wie der umgebrochene Text tatsächlich braucht.
            if eff_w is not None:
                wrapped = self._kombi_wrapped_lines(
                    card, False, self.font_tiny, eff_w - int(10 * s))
                n += max(1, len(wrapped))
            else:
                n += 1
        return n

    def _draw_res_circle(self, cx, cy, res, amount):
        key = res[0] if isinstance(res, tuple) else res
        col = RESOURCE_COLORS.get(key, (120, 120, 120))
        pygame.draw.circle(self.screen, col, (cx, cy), 15)
        pygame.draw.circle(self.screen, (30, 25, 30), (cx, cy), 15, 1)
        t = self.font_label.render(str(amount), True, (20, 15, 15))
        self.screen.blit(t, (cx - t.get_width() // 2, cy - t.get_height() // 2))

    def _draw_switch_arrow(self, cx, cy, r, col=(50, 80, 200), scale=1.0):
        """Geschwungener Doppelpfeil auf Optionskarten (Switch-Pfeil M4b).
        scale skaliert Radius, Linienstärke und Pfeilspitzen proportional
        (für die Hover-Vergrößerungsanimation)."""
        r  = r * scale
        lw = max(2, int(round(3 * scale)))
        rectarc = pygame.Rect(int(cx - r), int(cy - r), int(2 * r), int(2 * r))
        pygame.draw.arc(self.screen, col, rectarc, 0.35, 2.85, lw)
        pygame.draw.arc(self.screen, col, rectarc, 3.5, 6.0, lw)
        pygame.draw.polygon(self.screen, col,
                            [(cx + r, cy + 2 * scale), (cx + r - 6 * scale, cy - 4 * scale),
                             (cx + r - 1 * scale, cy + 6 * scale)])
        pygame.draw.polygon(self.screen, col,
                            [(cx - r, cy - 2 * scale), (cx - r + 6 * scale, cy + 4 * scale),
                             (cx - r + 1 * scale, cy - 6 * scale)])

    def _draw_swap_handle(self, rect, alpha, arrow_col, dot_col, scale=1.0,
                          kosten=1):
        """Tauschgriff in der Lücke zwischen den Kartenreihen: ▲▼ plus so viele
        Kontaktpunkte, wie der Tausch kostet.

        Der Preis wird gezählt, nicht geschrieben: eine Ziffer in dieser 25px
        hohen Lücke wäre kaum lesbar, drei Punkte sind auf einen Blick von einem
        zu unterscheiden. `kosten` kommt aus GameState.SWAP_KONTAKT_KOSTEN –
        das Preisschild kann damit nicht vom tatsächlichen Preis abdriften.

        Wird auf eine eigene Alphafläche gezeichnet statt direkt auf den
        Bildschirm – nur so lässt sich der Griff im Ruhezustand fast unsichtbar
        halten und beim Hovern aufblenden (pygame.draw kennt keinen globalen
        Alphawert)."""
        surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        cx   = rect.width // 2
        cy   = rect.height // 2
        a    = max(0, min(255, int(alpha)))
        col  = (arrow_col[0], arrow_col[1], arrow_col[2], a)
        h    = max(4, int(round(7 * scale)))    # halbe Pfeilhöhe
        w    = max(3, int(round(5 * scale)))    # halbe Pfeilbreite
        # ▲ links, ▼ rechts – zusammen lesen sie sich als ein Tauschsymbol.
        ax = cx - 14
        pygame.draw.polygon(surf, col,
                            [(ax, cy - h), (ax - w, cy + h), (ax + w, cy + h)])
        bx = cx - 2
        pygame.draw.polygon(surf, col,
                            [(bx, cy + h), (bx - w, cy - h), (bx + w, cy - h)])
        # Preisschild: ein Kontaktpunkt je Kontakt, als Gruppe rechts der Pfeile
        # zentriert. Bei gesperrtem Griff grau wie die Pfeile, damit der Griff
        # nicht fälschlich bezahlbar aussieht.
        r_dot = max(3, int(round(4 * scale)))
        n_dot = max(1, int(kosten))
        step  = 2 * r_dot + max(2, int(round(2 * scale)))
        dx0   = cx + 15 - (n_dot - 1) * step // 2
        for d in range(n_dot):
            pygame.draw.circle(surf, (dot_col[0], dot_col[1], dot_col[2], a),
                               (dx0 + d * step, cy), r_dot)
        self.screen.blit(surf, rect.topleft)

    def draw_swap_handles(self, gs):
        """Die sechs Tauschgriffe. Sammelt zugleich `swap_arrow_rects` für den
        Klick-Handler (analog zu switch_arrow_rects).

        Zeichnet nur, wo ein Griff überhaupt etwas bedeutet: bei leerem Paar
        oder laufender Animation bliebe er ohne Bezug und würde flackern."""
        self.swap_arrow_rects = []
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)
        tsec = pygame.time.get_ticks() / 1000.0

        for i in range(SLOT_COUNT // 2):
            reason = gs.swap_blocked_reason(i)
            if reason in ('busy', 'leer', 'ungueltig'):
                continue
            rect = pygame.Rect(SLOT_X[i] + (CARD_W - SWAP_HANDLE_W) // 2,
                               SWAP_GAP_TOP, SWAP_HANDLE_W, SWAP_HANDLE_H)
            hovered = rect.collidepoint(mx, my)
            frei    = reason is None
            if frei:
                col, dot = _SWAP_ARROW, RESOURCE_COLORS['kontakt']
                alpha = 255 if hovered else 62
                scale = (1.0 + 0.10 * math.sin(tsec * 5.0)) if hovered else 1.0
                self.swap_arrow_rects.append((rect, i))
            else:
                col, dot = _SWAP_GREY, _SWAP_GREY
                alpha = 150 if hovered else 34
                scale = 1.0
            self._draw_swap_handle(rect, alpha, col, dot, scale=scale,
                                   kosten=gs.SWAP_KONTAKT_KOSTEN)
            if hovered:
                self._swap_hover = (rect, i, reason)

    def draw_swap_tooltip(self, gs):
        """Erklärbox zum gehoverten Tauschgriff. Läuft am Ende von draw(),
        damit sie über den Karten liegt."""
        hov = getattr(self, '_swap_hover', None)
        self._swap_hover = None
        if hov is None:
            return
        rect, i, reason = hov
        j = gs.swap_partner(i)
        if reason is None:
            text = T('swap_tip', n=abs(j - i), k=gs.SWAP_KONTAKT_KOSTEN)
            sp   = gs.slots[i]
            if sp is not None and sp.face_down:
                text += ' ' + T('swap_tip_blind')
        else:
            text = {
                'kontakt':   T('swap_no_kontakt', k=gs.SWAP_KONTAKT_KOSTEN),
                'auswahl':   T('swap_no_auswahl'),
                'fixplatz':  T('swap_no_fixplatz'),
                'schließer': T('swap_no_schließer'),
            }.get(reason, '')
        if not text:
            return
        box_w  = 325
        lines  = self._wrap_text(text, self.font_small, box_w - 16, max_lines=8)
        line_h = self.font_small.get_height() + 2
        box_h  = len(lines) * line_h + 12
        bx = max(4, min(rect.centerx - box_w // 2, WIDTH - box_w - 6))
        by = rect.bottom + 8
        if by + box_h > HEIGHT:
            by = rect.y - box_h - 8
        bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        bg.fill((20, 18, 24, 238))
        self.screen.blit(bg, (bx, by))
        pygame.draw.rect(self.screen, (210, 190, 120),
                         (bx, by, box_w, box_h), 1, border_radius=4)
        ty = by + 6
        for ln in lines:
            s = self.font_small.render(ln, True, (236, 230, 220))
            self.screen.blit(s, (bx + 8, ty))
            ty += line_h

    def _draw_choice_resources(self, edukt, ox, cy, area_w, r):
        """Horizontale Reihe reiner Ressourcenkreise ohne Betrag (ct_choice)."""
        if not edukt:
            return
        gap   = r * 2 + 6
        total = len(edukt) * gap - 6
        sx    = ox + (area_w - total) // 2
        for res_type, _, _ in edukt:
            col  = RESOURCE_COLORS.get(res_type, (120, 120, 120))
            cx_c = sx + r
            pygame.draw.circle(self.screen, col,          (cx_c, cy), r)
            pygame.draw.circle(self.screen, (30, 25, 30), (cx_c, cy), r, 2)
            sx += gap

    def _draw_choice_arrows_vert(self, cx, ay, by):
        """Zwei senkrechte Anti-Parallel-Pfeile (↓ links, ↑ rechts) für ct_choice."""
        if by <= ay + 10:
            return
        col  = (80, 115, 200)
        lw   = 4
        head = 11
        lx   = cx - 10
        rx   = cx + 10
        pygame.draw.line(self.screen, col, (lx, ay), (lx, by), lw)
        pygame.draw.polygon(self.screen, col,
                            [(lx, by + head), (lx - 7, by - 3), (lx + 7, by - 3)])
        pygame.draw.line(self.screen, col, (rx, ay), (rx, by), lw)
        pygame.draw.polygon(self.screen, col,
                            [(rx, ay - head), (rx - 7, ay + 3), (rx + 7, ay + 3)])

    def _register_choice_titleref(self, half, tx, ty, surf, card_rect):
        """Eine Titelzeile einer Wahlkarten-Hälfte hoverbar machen (Projektion
        der dahinterliegenden Option). `half` ist choice_top/choice_bottom, der
        Schlüssel ist der Kartenname aus BASE_OPTION_DATA – make_preview_card
        löst ihn auf. Mehrzeilige Titel bekommen je Zeile ein Rect; die
        Kette bleibt trotzdem eine, weil beide auf dieselbe Grundkarte zeigen.

        STRENG (letztes Tupelglied): die Vorschau fällt, sobald der Zeiger den
        Titel verlässt. Auf einer Wahlkarte gehört die ganze Fläche zu einer der
        beiden Hälften – bliebe die Vorschau am Kartenrect hängen, verdeckte die
        Projektion des oberen Titels noch die untere Hälfte, die man gerade
        ansehen will."""
        name = (half or {}).get('name')
        if not name:
            return
        self._card_ref_rects.append(
            (pygame.Rect(tx, ty, surf.get_width(), surf.get_height()),
             name, card_rect, True))

    def _draw_choice_card(self, card, x, y, w, h, scale_x, selected_order, in_overlay=False):
        """ct_choice: große Titel oben/unten, Ressourcenkreise ohne Zahlen links,
        langer Doppelpfeil rechts, Hover-Highlight je Hälfte. Im Stapel-Overlay
        (in_overlay) entfällt das Halbteil-Hover, da dort keine Hälfte gewählt wird."""
        eff_w = max(2, int(w * scale_x))
        ox    = x + (w - eff_w) // 2
        rect  = pygame.Rect(ox, y, eff_w, h)
        bg    = CARD_BG_SELECTED if selected_order else CARD_BG
        pygame.draw.rect(self.screen, bg,   rect, border_radius=6)
        pygame.draw.rect(self.screen,
                         CARD_BORDER_SELECTED if selected_order else CARD_BORDER,
                         rect, 3 if selected_order else 1, border_radius=6)

        # Hover-Highlight je Hälfte (nicht im Stapel-Overlay – dort keine Halbwahl)
        if not in_overlay:
            mx, my = self.mouse
            hover_half = None
            if ox <= mx < ox + eff_w and y <= my < y + h:
                hover_half = 'top' if my < y + h // 2 else 'bottom'
            if hover_half:
                hs = pygame.Surface((eff_w, h // 2), pygame.SRCALPHA)
                hs.fill((190, 215, 255, 70))
                self.screen.blit(hs, (ox, y if hover_half == 'top' else y + h // 2))

        big  = self.font_big                   # 24 pt bold
        r_c  = max(14, int(20 * scale_x))      # Ressourcenkreis-Radius
        midy = y + h // 2

        # ── Oberer Titel ─────────────────────────────────────────────────
        # Beide Titel sind hoverbar und projizieren die Karte, die aus dieser
        # Hälfte würde – eine Wahlkarte hat also ZWEI Vorschauen. Ohne sie
        # müsste man raten, welche Kosten und Erträge hinter dem Namen stecken;
        # die Ressourcenkreise zeigen nur die Edukt-ARTEN, keine Mengen.
        top_lines = self._wrap_text(TCard(card.choice_top.get('name', '')),
                                    big, eff_w - 12, max_lines=2)
        ty = y + 6
        for ln in top_lines:
            s = big.render(ln, True, TEXT_DARK)
            self.screen.blit(s, (ox + 6, ty))
            self._register_choice_titleref(card.choice_top, ox + 6, ty, s, rect)
            ty += s.get_height() + 1
        top_title_bot = ty + 2

        # ── Unterer Titel (am unteren Kartenrand ausgerichtet) ────────────
        bot_lines = self._wrap_text(TCard(card.choice_bottom.get('name', '')),
                                    big, eff_w - 12, max_lines=2)
        lh = big.get_height() + 1
        bot_title_y = y + h - len(bot_lines) * lh - 6
        ty = bot_title_y
        for ln in bot_lines:
            s = big.render(ln, True, TEXT_DARK)
            self.screen.blit(s, (ox + 6, ty))
            self._register_choice_titleref(card.choice_bottom, ox + 6, ty, s, rect)
            ty += lh
        bot_title_top = bot_title_y - 4

        # ── Ressourcenkreise (linke 2/3 der Karte) ───────────────────────
        res_w   = eff_w * 2 // 3
        top_ry  = (top_title_bot + midy) // 2
        bot_ry  = (midy + bot_title_top) // 2
        self._draw_choice_resources(card.choice_top.get('edukt',    []),
                                    ox, top_ry, res_w, r_c)
        self._draw_choice_resources(card.choice_bottom.get('edukt', []),
                                    ox, bot_ry, res_w, r_c)

        # ── Mittelstrich ─────────────────────────────────────────────────
        pygame.draw.line(self.screen, BAR_LINE,
                         (ox + 6, midy), (ox + eff_w - 6, midy), 1)

        # ── Langer Doppelpfeil (rechts, Titel-Ende → Titel-Anfang) ───────
        arrow_cx = ox + eff_w * 5 // 6
        self._draw_choice_arrows_vert(arrow_cx,
                                      top_title_bot + 4,
                                      bot_title_top - 4)

    def draw_card(self, card, x, y, selected_order=0, affordable=True,
                  highlight_danger=False, w=CARD_W, h=CARD_H, scale_x=1.0, bpm=90, pulse_lift=10,
                  in_overlay=False):
        # Besitzer-Rect für alle Hover-Refs dieser Karte (Anker der Projektionskette).
        self._cur_card_rect = pygame.Rect(x + (w - max(2, int(w * scale_x))) // 2,
                                          y, max(2, int(w * scale_x)), h)
        if card.card_type == CT_CHOICE:
            self._draw_choice_card(card, x, y, w, h, scale_x, selected_order,
                                   in_overlay=in_overlay)
            eff_w = max(2, int(w * scale_x))
            return pygame.Rect(x + (w - eff_w) // 2, y, eff_w, h)
        eff_w = max(2, int(w * scale_x))
        ox    = x + (w - eff_w) // 2
        rect  = pygame.Rect(ox, y, eff_w, h)

        dark_bg = False
        if selected_order:
            bg = CARD_BG_SELECTED
        elif card.card_type == CT_DANGER:
            if highlight_danger:
                bg = CARD_DANGER_BG
            else:
                bg = (160, 115, 115)
                dark_bg = True
        elif card.card_type == CT_GOD:
            if in_overlay:
                # In Stapeln/Overlays immer dunkelgelb (Affordability dort egal).
                bg = CARD_GOD_BG_DARK
                dark_bg = True
            elif not affordable:
                # Unnutzbar: kein Grau, sondern etwas dunkleres Gelb.
                bg = CARD_GOD_BG_DARK
                dark_bg = True
            else:
                bg = CARD_GOD_BG
        elif getattr(card, 'schwarzer_spiegel', False):
            bg = (0, 0, 0)
            dark_bg = True
        # Leiden vor der immer_sichtbar-Regel abfangen: Wunden und Anfälle
        # tragen ihre eigene Farbe statt des passiven Grüns.
        elif getattr(card, 'schwarze_wunde', False):
            bg = CARD_BG_SCHWARZE_WUNDE
            dark_bg = True
        elif getattr(card, 'ist_wunde', False):
            bg = CARD_BG_WUNDE
            dark_bg = True
        elif getattr(card, 'insert_key', None) == 'schwaecheanfall':
            bg = CARD_BG_SCHWAECHEANFALL
            dark_bg = True
        elif not affordable and card.card_type != CT_RESOURCE and not getattr(card, 'immer_sichtbar', False):
            bg = CARD_BG_UNAFFORDABLE
            dark_bg = True
        elif card.card_type == CT_RESOURCE:
            bg = CARD_RESOURCE_BG
        elif getattr(card, 'immer_sichtbar', False):
            bg = CARD_BG_PASSIVE
            dark_bg = True
        else:
            bg = CARD_BG

        text_col  = TEXT_LIGHT if dark_bg else TEXT_DARK
        div_col   = (100, 88, 108) if dark_bg else BAR_LINE
        tag_cols  = {
            CT_DANGER:   (220, 130, 130) if dark_bg else (180, 30,  30),
            CT_GOD:      (210, 175,  90) if dark_bg else (130, 90,  20),
            CT_RESOURCE: (130, 210, 130) if dark_bg else (40,  100, 40),
            'passiv':    (130, 210, 160) if dark_bg else (40,  130, 70),
        }
        erl_col    = (130, 210, 160) if dark_bg else (40, 130, 70)


        pygame.draw.rect(self.screen, bg, rect, border_radius=6)

        is_divine = getattr(card, 'divine_option', False)
        if is_divine and not dark_bg:
            margin = 10
            dgs = pygame.Surface((rect.w + margin * 2, rect.h + margin * 2),
                                 pygame.SRCALPHA)
            for i in range(margin, 0, -1):
                a = int(120 * (1 - i / margin) ** 2) + 12
                gr = pygame.Rect(margin - i, margin - i,
                                 rect.w + i * 2, rect.h + i * 2)
                pygame.draw.rect(dgs, (255, 205, 70, a), gr, 2,
                                 border_radius=6 + i)
            self.screen.blit(dgs, (rect.x - margin, rect.y - margin))

        if highlight_danger:
            margin = 9
            dg = pygame.Surface((rect.w + margin * 2, rect.h + margin * 2),
                                pygame.SRCALPHA)
            for i in range(margin, 0, -1):
                a = int(110 * (1 - i / margin) ** 2) + 15
                gr = pygame.Rect(margin - i, margin - i,
                                 rect.w + i * 2, rect.h + i * 2)
                pygame.draw.rect(dg, (220, 40, 40, a), gr, 2,
                                 border_radius=6 + i)
            self.screen.blit(dg, (rect.x - margin, rect.y - margin))

        border_col = CARD_BORDER_SELECTED if selected_order else CARD_BORDER
        bw = 3 if selected_order or highlight_danger else 1
        if highlight_danger:
            border_col = (220, 50, 50)
        elif is_divine and not dark_bg and not selected_order:
            border_col = (255, 215, 90)
            bw = 3
        elif dark_bg and not selected_order:
            border_col = (70, 55, 55)
            bw = 1
        pygame.draw.rect(self.screen, border_col, rect, bw, border_radius=6)

        if scale_x < 0.7:
            return rect

        s           = self._export_scale
        if card.card_type == CT_RESOURCE:
            # Titel aus übersetztem Ressourcennamen + sprachneutralen Symbolen
            # bauen (card.name ist ein zusammengesetzter DE-String, der als
            # ganzer Glossar-Schlüssel nicht existieren würde → sonst 'xxx').
            _res_name   = TCard(RES_NAMES.get(card.resource, card.resource))
            _card_title = resource_card_title(_res_name, card.infinite,
                                              getattr(card, 'amount', 1))
        else:
            _card_title = TCard(card.name)
        if getattr(card, 'ritual_auftakt', False):
            _rnd = _RITUAL_RUNDEN.get(getattr(card, 'ritual_gruppe', None))
            if _rnd:
                # Geschuetztes Leerzeichen (per \u00a0) im Zusatz: bricht intern nie um.
                # Das normale Leerzeichen davor bleibt Umbruchpunkt → Zusatz wandert
                # bei Platzmangel als Ganzes in die zweite Zeile.
                _card_title = f"{_card_title} ({_rnd}\u00a0{T('runde' if _rnd == 1 else 'runden')})"
        title_font  = self._fit_title_font(_card_title, eff_w - 12, max_lines=2)
        LINE_H      = title_font.get_height() + int(1 * s)
        title_lines = self._wrap_text(_card_title, title_font, eff_w - 12, max_lines=2)
        for i, ln in enumerate(title_lines):
            surf = title_font.render(ln, True, text_col)
            self.screen.blit(surf, (ox + int(6*s), y + int(5*s) + i * LINE_H))

        title_block_h = len(title_lines) * LINE_H
        # Tag-Chips aus der zentralen FLAG_DISPLAY-Registry (cards.py) – eine
        # einzige Quelle für Bedingung, Label, Farbe und Tooltip.
        tag_specs = [
            (spec.tag_key, TCard(spec.label), spec.color(dark_bg))
            for spec in FLAG_DISPLAY if spec.active(card)
        ]
        # Schwarzer Spiegel: zusätzlich ein Chip je bereits invertierter Ressource.
        if getattr(card, 'schwarzer_spiegel', False):
            for _spi_res in ('geld', 'vorrat', 'wissen', 'kontakt', 'kultist', 'reliquie', 'verdacht'):
                if getattr(card, f'benutzt_auf_{_spi_res}', False):
                    _sc = RESOURCE_COLORS.get(_spi_res, (150, 150, 150))
                    tag_specs.append((f'benutzt_auf_{_spi_res}',
                                      f"✓ {TCard(RES_NAMES.get(_spi_res, _spi_res))}", _sc))
        # Der frühere Chip „m Zug/Züge" ist entfallen: die Zugkosten stehen als
        # Effektzeile am Nutzungs-Viertelkreis (cards.derive_effekte, Schlüssel
        # card_fx_zug/card_fx_zuege). Zweimal dieselbe Zahl auf einer Karte war
        # eine zu viel; der Tooltip hängt jetzt an der Zeile ('effekt:zuege').
        # Folgekarten werden NICHT als Tag angezeigt, sondern als Textzeile
        # unten auf der Karte (im bottom_line-Bereich, s.u.).
        dtag_col = (170, 195, 235) if dark_bg else (50, 80, 160)
        _dtags = getattr(card, 'display_tags', {})
        for tag_label in (_dtags if isinstance(_dtags, dict) else {}):
            tag_specs.append((f'dtag:{tag_label}', TCard(tag_label), dtag_col))

        if tag_specs:
            tag_x  = ox + int(6*s)
            tag_y  = y + int(5*s) + title_block_h + int(2*s)
            n_rows = 1
            for key, label, col in tag_specs:
                ts = self.font_tiny.render(label, True, col)
                tw = ts.get_width()
                if tag_x + tw > ox + eff_w - int(4*s) and tag_x > ox + int(6*s):
                    tag_x = ox + int(6*s)
                    tag_y += int(16*s)
                    n_rows += 1
                self.screen.blit(ts, (tag_x, tag_y))
                self._flag_tag_rects.append(
                    (pygame.Rect(tag_x, tag_y, tw, ts.get_height()), key, card))
                tag_x += tw + int(8*s)
            header_h = int(5*s) + title_block_h + int(2*s) + n_rows * int(16*s) + int(5*s)
        else:
            header_h = int(5*s) + title_block_h + int(10*s)

        if card.card_type != CT_RESOURCE:
            eff_in_list  = (self._gs_ref.effective_inputs(card)
                            if self._gs_ref is not None else card.inputs)
            eff_in_list  = self._substitute_dual_allocs(card, eff_in_list)
            eff_out_list = (self._gs_ref.effective_outputs(card)
                            if self._gs_ref is not None else card.outputs)
            total_in    = sum(cnt for _, cnt, _ in eff_in_list)
            total_out   = sum(cnt for _, cnt, _ in eff_out_list)
            n_in_items  = len(eff_in_list)
            n_out_items = len(eff_out_list)
            # Sonderfälle: Edukt ist dynamisch (Beschlagnahmung / Razzia)
            if getattr(card, 'beschlagnahmung_dynamic', False):
                _b_res, _b_cnt = self._beschlagnahmung_target
                total_in   = _b_cnt * 2 if _b_res else 0
                n_in_items = 1 if total_in > 0 else 0
            elif getattr(card, 'verdacht_razzia', False):
                total_in   = razzia_cost(self._verdacht_now, getattr(card, 'danger_level', 1))
                n_in_items = 1 if total_in > 0 else 0

            def _io_rows(total, n_items, compact):
                thr = self.COMPACT_THRESHOLD_SMALL if compact else self.COMPACT_THRESHOLD
                if total <= 0:
                    return 0
                if total > thr:
                    return n_items
                per = 8 if compact else (3 if total <= self.MEDIUM_THRESHOLD else 5)
                return max(1, -(-total // per))

            # Kompakt-Modus nur wenn nötig: würden normale Kreise + der Effekttext
            # zusammen die Karte sprengen, schaltet die ganze Edukt-Strich-Produkt-
            # Linie auf kleinere Kreise (8/Reihe, ×N ab >16) um → Platz für Effekte.
            fx_lines   = self._count_effect_lines(card, eff_w, s)
            # Platz für den Effekttext am unteren Kartenrand reservieren, damit
            # die Produkt-Kreise ihn nie überlappen (Hauptursache für „abgeschnitten").
            fx_h       = fx_lines * int(16*s)
            fx_bottom  = y + h - int(20*s) - fx_h
            row_px_n   = RES_R * 2 + 4
            rows_in_n  = _io_rows(total_in,  n_in_items,  False)
            rows_out_n = _io_rows(total_out, n_out_items, False)
            avail      = fx_bottom - (y + header_h)
            # Voraussetzungskreise sitzen MITTIG AUF der Trennlinie und ragen
            # damit je req_r nach oben ins Edukt und nach unten ins Produkt.
            # Beides muss hier eingerechnet werden, sonst überlappen sie (die
            # Klammern unten garantierten bisher nur ~10 px bzw. ~5 px Luft).
            req_list = getattr(card, 'requirements', None) or []
            req_r    = self._small_circle_dims()[0] if req_list else 0
            compact_io = ((rows_in_n + rows_out_n) * row_px_n
                          + 2 * req_r + int(8*s) > avail)

            rows_in  = _io_rows(total_in,  n_in_items,  compact_io)
            rows_out = _io_rows(total_out, n_out_items, compact_io)
            _sr, _sg = self._small_circle_dims()
            row_px   = (_sr * 2 + _sg) if compact_io else row_px_n
            in_h     = rows_in  * row_px
            out_h    = rows_out * row_px
            PAD      = int(10*s)
            default_mid = y + header_h + (fx_bottom - (y + header_h) - int(10*s)) // 2
            mid_y = max(default_mid, y + header_h + in_h + PAD * 2 + req_r)
            mid_y = min(mid_y, fx_bottom - out_h - PAD - req_r)
            mid_y = max(mid_y, y + header_h + PAD + req_r)
        else:
            compact_io = False
            fx_h = 0
            fx_bottom = y + h - 10
            mid_y = y + header_h + (h - header_h - 10) // 2

        if card.card_type != CT_RESOURCE:
            pygame.draw.line(self.screen, div_col,
                             (ox + int(8*s), mid_y), (ox + eff_w - int(8*s), mid_y),
                             max(1, int(2*s)))
            # Voraussetzungen SITZEN auf der Linie (Perlen auf einer Schnur) –
            # sie werden nach dem Strich gezeichnet, damit er hinter ihnen
            # durchläuft und die Zugehörigkeit sofort lesbar ist.
            if req_list:
                self.draw_requirement_line(card, req_list, ox + eff_w // 2, mid_y,
                                           max_w=eff_w - int(16*s),
                                           text_col=text_col)

        if card.card_type == CT_RESOURCE:
            cx = ox + eff_w // 2
            cy = y + h // 2 + int(14*s)
            pygame.draw.circle(self.screen, RESOURCE_COLORS[card.resource], (cx, cy), int(28*s))
            pygame.draw.circle(self.screen, CARD_BORDER, (cx, cy), int(28*s), max(1, int(2*s)))
        else:
            input_cy  = y + header_h + (mid_y - y - header_h) // 2
            output_cy = (mid_y + fx_bottom) // 2
            if getattr(card, 'beschlagnahmung_dynamic', False):
                _b_res, _b_cnt = self._beschlagnahmung_target
                if _b_res and _b_cnt > 0:
                    _b_cost = _b_cnt * 2
                    self.draw_dual_resource_group(
                        _b_cost, 'geld', 'kontakt',
                        ox + eff_w // 2, input_cy, max_w=eff_w - 16, small=compact_io)
                # sonst leer (keine ∞-Karten)
            elif getattr(card, 'verdacht_razzia', False):
                _req = razzia_cost(self._verdacht_now, getattr(card, 'danger_level', 1))
                self.draw_dual_resource_group(_req, 'geld', 'kontakt',
                                              ox + eff_w // 2, input_cy, max_w=eff_w - 16,
                                              small=compact_io)
            else:
                self.draw_resource_group(eff_in_list, ox + eff_w // 2, input_cy,
                                         max_w=eff_w - 16, small=compact_io,
                                         card=card, side='edukt')
            # Verfügbare Höhe für Output-Ressourcen: Mitte bis über dem Effekttext
            output_max_h = fx_bottom - output_cy
            if getattr(card, 'raserei_dynamic', False):
                self.draw_raserei_product(
                    card, ox + eff_w // 2, output_cy, max_w=eff_w - 16, small=compact_io)
            elif getattr(card, 'spiegel_schliff_dynamic', False):
                self.draw_spiegel_schliff_product(
                    card, ox + eff_w // 2, output_cy, max_w=eff_w - 16, small=compact_io)
            elif getattr(card, 'beschlagnahmung_dynamic', False):
                self.draw_beschlagnahmung_product(
                    ox + eff_w // 2, output_cy, eff_w - int(16*s), s)
            elif (getattr(card, 'polizei_bedingung', False) and self._gs_ref is not None
                    and self._gs_ref.polizei_block_reason(card) is not None):
                self.draw_polizei_warning_product(
                    ox + eff_w // 2, output_cy, eff_w - int(16*s), s,
                    reason=self._gs_ref.polizei_block_reason(card))
            elif (getattr(card, 'ablenkung_bedingung', False) and self._gs_ref is not None
                    and self._gs_ref.ablenkung_blocked(card)):
                self.draw_polizei_warning_product(
                    ox + eff_w // 2, output_cy, eff_w - int(16*s), s,
                    msg=T('ablenkung_warn_vorgewarnt'))
            else:
                self.draw_resource_group(eff_out_list, ox + eff_w // 2, output_cy,
                                         max_w=eff_w - 16, max_h=output_max_h * 2,
                                         small=compact_io, card=card, side='produkt')

            # Effekttext: im kompakten Modus kleiner schreiben → mehr Platz,
            # mehr Zeichen passen rein (font_tiny wird für diesen Block ersetzt).
            _fx_saved_tiny = self.font_tiny
            if compact_io:
                self.font_tiny = self.font_micro

            # ── Ausgänge + Effekte (datengetrieben) ──────────────────────────
            # Zuerst die beiden Viertelkreise mit den Ecksymbolen, dann die
            # Effektzeilen aus card.effekte, jede per Linie an den Viertelkreis
            # ihrer Herkunft angebunden. Erst darunter läuft der alte
            # if-Block weiter (Folgekarten-Detailzeile, Razzia-Formel,
            # Knochenverwertung, Seher, Mond) – der deckt Dinge ab, die das
            # Modell noch nicht kennt.
            # Auch in Auswahl-Overlays (Ferne Zukunft, Archiv): dort will man
            # die Folgen einer Karte genauso lesen und weiterverfolgen können
            # wie auf dem Brett – ohne Effektzeilen gäbe es dort keine
            # Kartennamen zum Hovern und damit keine Projektionsketten.
            _ausgaenge_an = (card.card_type != CT_RESOURCE)
            bottom_line   = y + h - int(20*s)
            if _ausgaenge_an:
                # REIHENFOLGE: erst die Effektzeilen MIT ihren Verbindungslinien,
                # danach die Viertelkreise obendrauf. So enden die Linien optisch
                # am Kreisrand, statt ihn zu durchschneiden.
                _zentren    = self._ausgang_zentren(ox, y, eff_w, h, s)
                # Der Block liegt UNTEN an und wächst nach oben; die Breite je
                # Zeile richtet sich danach, wie viel der Viertelkreis auf ihrer
                # Höhe noch wegnimmt. Deshalb hier kein pauschaler Abstand mehr.
                bottom_line  = y + h - int(4 * s)
                # Ein Ersetzt-Ausgang schreibt den Namen der Ersatzkarte unten
                # mittig hin (_draw_ausgang_ecken). Dafür muss hier Platz bleiben.
                if self._hat_ersatz_zeile(card):
                    bottom_line -= self.font_tiny.get_height()
                bottom_line  = self._draw_effekt_zeilen(
                    card, ox, y, eff_w, h, s, dark_bg, bottom_line, _zentren)
                self._draw_ausgang_ecken(card, ox, y, eff_w, h, s, dark_bg)
            # Alle weiteren Zeilen (Kosten, Bedingungen, Sonderblöcke) benutzen
            # dieselbe Geometrie wie die Effektzeilen – sonst laufen sie über die
            # Viertelkreise und den Kartenrand hinaus.
            _fb = self._freie_breite_fn(y, eff_w, h, s)
            # „Vertreibt anatomisch korrekte Erleuchtungen" stand hier früher
            # als freischwebende Zeile ohne Verbindung zu einem Viertelkreis –
            # sie sah aus wie eine Eigenschaft, ist aber eine Folge des
            # Herausschiebens. Jetzt ein regulärer Push-off-Effekt (cards.py).

            if getattr(card, 'verdacht_razzia', False):
                lv  = getattr(card, 'danger_level', 1)
                vd  = self._verdacht_now
                col = (220, 80, 80)
                bottom_line = self._blit_fx_zeile(
                    f"Verdacht {vd} × Lv.{lv} / 5 = {razzia_cost(vd, lv)}",
                    col, ox, eff_w, bottom_line, _fb)

            if getattr(card, 'polizei_bedingung', False):
                cond_col = (140, 200, 140) if dark_bg else (50, 120, 50)
                bottom_line = self._blit_fx_zeile(
                    T('card_fx_polizei_bedingung'), cond_col, ox, eff_w, bottom_line, _fb)

            if getattr(card, 'knochenverwertung', False) and self._gs_ref is not None:
                rabatt = getattr(self._gs_ref, '_knochenverwertung_rabatt', 0)
                knochen_col = (180, 130, 90) if dark_bg else (110, 70, 25)
                basis = next((cnt for res, cnt, _ in card.inputs if res == 'kultist'), 0)
                akt   = max(0, basis - rabatt)
                bottom_line = self._blit_fx_zeile(
                    T('card_fx_knochenverwertung', rabatt=rabatt, akt=akt),
                    knochen_col, ox, eff_w, bottom_line, _fb)

            # Mond-Gefahr: eigene Push-off-Zeile für das sonst unbeschriftete
            # Mond-Upgrade. (Die frühere Schwäche-/Verletzungs-Senkung ist
            # entfallen, deshalb steht hier nur noch eine Zeile.) Wie alle
            # Sonderzeilen über _blit_fx_zeile – der frühere Direkt-Blit wuchs
            # als einziger nach UNTEN und legte sich damit auf den Effektblock.
            # Auf der tödlichen Höchststufe steht diese Zeile NICHT: dort gibt
            # es kein Upgrade mehr, sondern den Aufprall der Götter – und
            # daneben stünde sonst die Niederlage-Effektzeile und widerspräche
            # ihr.
            if (getattr(card, 'mond_danger', False)
                    and not getattr(card, 'tödlich', False)):
                bottom_line = self._blit_fx_zeile(
                    T('card_fx_mond_pushoff'), (220, 60, 60),
                    ox, eff_w, bottom_line, _fb)

            # Raserei (unsägliches Verlangen): Push-off-Folge unten ergänzen –
            # der mystische „Unsägliches Verlangen"-Tag erklärt den Effekt nicht.
            # Seher: erklärt ÜBER dem Insert-Hinweis (Folgekarten-Zeile), was die
            # eingespielte Erleuchtungs-Karte bewirkt. Bottom-verankert wie die
            # Folgekarten-Zeile darunter (Text-Unterkante auf bottom_line), damit
            # es die Folgekarten-Zeile nicht überlappt.
            if card.name in ('Prophet', 'Großer Seher'):
                seher_col = (200, 175, 235) if dark_bg else (110, 60, 165)
                _sk = 'card_fx_seher_gross' if card.name == 'Großer Seher' else 'card_fx_seher_klein'
                bottom_line = self._blit_fx_zeile(
                    T(_sk), seher_col, ox, eff_w, bottom_line, _fb)

            # ── Kombi-Formel („a + b = d") unten auf der Karte ───────────────
            # Bricht – wie die Folgekarten-Zeile – wort-/symbolweise auf mehrere
            # Zeilen um (bottom-verankert), statt mit '…' abgeschnitten zu werden.
            kombi_lines = self._kombi_wrapped_lines(
                card, dark_bg, self.font_tiny, eff_w - int(10*s))
            if kombi_lines:
                kh = self._blit_fx_wrapped(
                    kombi_lines, ox + int(5*s), bottom_line, self.font_tiny,
                    card, eff_w - int(10*s))
                bottom_line -= kh + int(2*s)

            self.font_tiny = _fx_saved_tiny   # Effekttext-Schrift zurücksetzen

        if selected_order:
            badge = pygame.Rect(ox + eff_w - int(34*s), y + int(4*s), int(30*s), int(30*s))
            pygame.draw.circle(self.screen, (40, 100, 180), badge.center, int(15*s))
            num = self.font_label.render(str(selected_order), True, TEXT_LIGHT)
            self.screen.blit(num, (badge.centerx - num.get_width() // 2,
                                   badge.centery - num.get_height() // 2))

        uses = getattr(card, 'uses', 1)
        if getattr(card, 'scalable', False):
            # k/n-Level-Anzeige (TESTVERSION): k = Runden-Rest, n = Level.
            # Das n wird ab Stufe 3 mit einem orangefarbenen Kontaktkreis hinterlegt
            # (Vollnutzung einer Stufe ≥3 zahlt n Kontakt aus).
            n     = getattr(card, 'original_uses', 1)
            right = ox + eff_w - int(6*s)
            top   = y + int(4*s) + (int(30*s) if selected_order else 0)
            surf  = self.font_uses.render(f"{uses}/{n}", True, (30, 20, 5))
            cy    = top + surf.get_height() // 2
            if n >= 3:
                n_surf = self.font_uses.render(str(n), True, (30, 20, 5))
                ncx = right - n_surf.get_width() // 2
                r   = int(13*s)
                pygame.draw.circle(self.screen, (230, 120, 20), (ncx, cy), r)
                pygame.draw.circle(self.screen, (255, 190, 90), (ncx, cy), r, max(1, int(2*s)))
            self.screen.blit(surf, (right - surf.get_width(), top))
        elif uses > 1:
            bx = ox + eff_w - int(34*s)
            by = y + int(4*s) + (int(30*s) if selected_order else 0)
            pygame.draw.circle(self.screen, (220, 140, 20), (bx + int(13*s), by + int(13*s)), int(14*s))
            pygame.draw.circle(self.screen, (255, 200, 60), (bx + int(13*s), by + int(13*s)), int(14*s), max(1, int(2*s)))
            # uses=UNBEGRENZT (float('inf')) → „∞" statt der nutzlosen Zahl 'inf'.
            label = '∞' if uses == float('inf') else str(uses)
            u_surf = self.font_uses.render(label, True, (30, 20, 5))
            self.screen.blit(u_surf, (bx + int(13*s) - u_surf.get_width() // 2,
                                      by + int(13*s) - u_surf.get_height() // 2))

        if getattr(card, 'tödlich', False) and scale_x > 0.7:
            self._draw_deadly_pulse(rect, bg, bpm, pulse_lift)
        # Schützer: Herzschlag-Animation
        if getattr(card, 'schützt', False) and scale_x > 0.7 and self._gs_ref is not None:
            gs = self._gs_ref
            hb_t = getattr(gs, 'waechter_heartbeat_t', 0.0)
            if hb_t > 0.0:
                # Schutz-Herzschlag: 180 BPM, faded in 3s aus
                alpha = min(1.0, hb_t / 3.0) if hb_t < 3.0 else 1.0
                eff_lift = max(1, int(pulse_lift * alpha))
                self._draw_deadly_pulse(rect, bg, 180, eff_lift)
            else:
                # Spiegel: matchende BPM von aktuellen tödlichen Gefahren
                max_bpm = self._waechter_mirror_bpm(gs)
                if max_bpm > 0:
                    self._draw_deadly_pulse(rect, bg, max_bpm, pulse_lift)
        return rect

    def _waechter_mirror_bpm(self, gs):
        """Gibt die maximale BPM aller sichtbaren tödlichen Gefahren zurück (für Wächter-Spiegel)."""
        max_bpm = 0
        for i, sp in enumerate(gs.slots):
            if sp is not None and not sp.face_down and getattr(sp.card, 'tödlich', False):
                slot_bpm = 60 + 120 * (i + 1) / 12
                max_bpm = max(max_bpm, slot_bpm)
        return max_bpm

    def _draw_deadly_pulse(self, rect, bg, bpm=90, pulse_lift=10):
        """Tödliche Gefahr: die ganze Karte wippt kurz im Herzschlag-Rhythmus (lub+dub).
        BPM steuert die Frequenz, pulse_lift die maximale Anhebung in Pixeln."""
        now       = pygame.time.get_ticks()
        period_ms = 60000.0 / max(1, bpm)
        phase     = (now % max(1, int(period_ms))) / period_ms  # 0..1 per beat

        def pulse(phase_start, strength):
            t = (phase - phase_start) % 1.0
            return strength * math.exp(-((t * 8.0) ** 2))

        lift = int((pulse(0.0, 1.0) + pulse(0.12, 0.6)) * pulse_lift)
        if lift == 0:
            return
        self.screen.blit(self.screen, (rect.x, rect.y - lift), rect)
        # Freigewordenen Streifen am unteren Kartenrand mit Slot-Hintergrund füllen
        pygame.draw.rect(self.screen, PANEL_BG,
                         (rect.x, rect.bottom - lift, rect.w, lift))

    # ── Sprite ────────────────────────────────────────────────────────────────

    def draw_sprite(self, sprite, selected_order=0, affordable=True,
                    highlight_danger=False, force_face_up=False, bpm=90, pulse_lift=10):
        if sprite.destroying:
            self._draw_destroy_anim(sprite)
            return
        x       = int(sprite.x)
        y       = int(sprite.y)
        scale_x = 1.0
        if sprite.flipping:
            scale_x = 1 - sprite.flip_t * 2 if sprite.flip_t < 0.5 else (sprite.flip_t - 0.5) * 2
            scale_x = max(0.05, scale_x)
        face_down = sprite.face_down and not force_face_up
        # Flip-Kauf („Lies die Litanei rückwärts"): die Karte rotiert um ihren
        # Mittelpunkt. Sie wird dabei UNVERÄNDERT gezeichnet – der Tausch von
        # Edukt und Produkt entsteht rein geometrisch, weil die Zeilen ihre
        # Plätze tauschen. Text steht dann kopf; genau das ist der Gag.
        flip_angle = self._flip_angle_for(sprite)
        if flip_angle > 0.0 and not face_down:
            sprite.render_affordable       = affordable
            sprite.render_highlight_danger = highlight_danger
            snap = self._capture_card_snapshot(sprite)
            rot  = pygame.transform.rotate(snap, flip_angle)
            self.screen.blit(rot, rot.get_rect(
                center=(x + CARD_W // 2, y + CARD_H // 2)))
            return
        if face_down:
            self.draw_card_back(x, y, scale_x=scale_x)
        else:
            self.draw_card(sprite.card, x, y,
                           selected_order=selected_order,
                           affordable=affordable,
                           highlight_danger=highlight_danger,
                           scale_x=scale_x,
                           bpm=bpm,
                           pulse_lift=pulse_lift)

    def _flip_angle_for(self, sprite):
        """Rotationswinkel dieses Sprites (0 = normal, 180 = auf dem Kopf).
        Der Renderer hält keinen eigenen Zustand – Zeit und Winkel verwaltet
        gamestate._tick_flip, damit die Animation an dt hängt."""
        gs = getattr(self, '_gs_ref', None)
        if gs is None:
            return 0.0
        return gs.flip_angle_of(sprite)

    def _draw_destroy_anim(self, sprite):
        # InfoCardSprite hat keinen Shatter-Baum → alter Partikel-Burst
        if not hasattr(sprite, 'shatter_phase'):
            self._draw_info_destroy_anim(sprite)
            return

        # Snapshot einmalig erfassen (beim ersten Render-Aufruf)
        if sprite.shatter_snapshot is None:
            sprite.shatter_snapshot = self._capture_card_snapshot(sprite)

        sx, sy = int(sprite.x), int(sprite.y)
        phase  = sprite.shatter_phase
        t      = sprite.shatter_t

        if phase == 0:
            # Karte sichtbar + orangene Linien breiten sich aus
            self.screen.blit(sprite.shatter_snapshot, (sx, sy))
            self._draw_shatter_lines(sprite, t, phase=0)

        elif phase == 1:
            # Karte sichtbar + Linien wechseln orange→gleißend gelb
            self.screen.blit(sprite.shatter_snapshot, (sx, sy))
            self._draw_shatter_lines(sprite, t, phase=1)

        elif phase == 2:
            # Scherben fliegen davon; Superposition mit dem Flugvektor der Karte
            if sprite.shatter_poly_surfs is None:
                sprite.shatter_poly_surfs = self._build_poly_surfs(sprite)
            flight_vx = getattr(sprite, 'flight_vx', 0.0)
            flight_vy = getattr(sprite, 'flight_vy', 0.0)
            poly_alpha = 255 if t <= 0.25 else max(0, int(255 * (0.75 - t) / 0.5))
            for surf, rel_x, rel_y, fly_dx, fly_dy in sprite.shatter_poly_surfs:
                dx = fly_dx * 675.0 * t + flight_vx * t
                dy = fly_dy * 675.0 * t + flight_vy * t
                if poly_alpha < 255:
                    draw_surf = surf.copy()
                    fade_mask = pygame.Surface(draw_surf.get_size(), pygame.SRCALPHA)
                    fade_mask.fill((255, 255, 255, poly_alpha))
                    draw_surf.blit(fade_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    self.screen.blit(draw_surf, (sx + rel_x + dx, sy + rel_y + dy))
                else:
                    self.screen.blit(surf, (sx + rel_x + dx, sy + rel_y + dy))

    def _capture_card_snapshot(self, sprite):
        """Rendert die Karte auf eine offscreen-Surface und gibt sie zurück."""
        surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        old_screen  = self.screen
        self.screen = surf
        try:
            if sprite.face_down:
                self.draw_card_back(0, 0)
            else:
                self.draw_card(sprite.card, 0, 0,
                               affordable=sprite.render_affordable,
                               highlight_danger=sprite.render_highlight_danger)
        finally:
            self.screen = old_screen
        return surf

    def _draw_shatter_lines(self, sprite, t, phase):
        """Zeichnet alle Segment-Linien des Baums für Phase 0 (erscheinen) oder 1 (orange→gelb)."""
        if not sprite.shatter_segments:
            return
        sx, sy = int(sprite.x), int(sprite.y)
        line_surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)

        if phase == 0:
            wavefront = t * 500.0   # px vom Ursprung entlang des Baums (500 px/s)
            for seg in sprite.shatter_segments:
                d0 = seg['tree_dist_start']
                d1 = seg['tree_dist_end']
                if wavefront <= d0:
                    continue
                # Wie weit ist die Wellenfront in dieses Segment eingedrungen?
                span = max(d1 - d0, 0.1)
                frac = min(1.0, (wavefront - d0) / span)
                x0, y0 = seg['p0']
                x1, y1 = seg['p1']
                ex = x0 + (x1 - x0) * frac
                ey = y0 + (y1 - y0) * frac
                if abs(ex - x0) < 0.5 and abs(ey - y0) < 0.5:
                    continue
                pygame.draw.line(line_surf, (200, 80, 0, 255),
                                 (int(x0), int(y0)), (int(ex), int(ey)), 3)
        else:  # phase == 1
            f = min(1.0, t / 0.3)   # 0.3 s für den gesamten Übergang
            r = int(200 + 55  * f)
            g = int(80  + 150 * f)
            b = int(0   + 100 * f)
            for seg in sprite.shatter_segments:
                pygame.draw.line(line_surf, (r, g, b, 255),
                                 (int(seg['p0'][0]), int(seg['p0'][1])),
                                 (int(seg['p1'][0]), int(seg['p1'][1])), 3)

        self.screen.blit(line_surf, (sx, sy))

    def _build_poly_surfs(self, sprite):
        """Erstellt vorberechnete Scherben-Surfaces für Phase 3.
        Gibt Liste von (surf, rel_x, rel_y, fly_dx, fly_dy) zurück."""
        snapshot = sprite.shatter_snapshot
        cx, cy   = CARD_W / 2.0, CARD_H / 2.0
        result   = []

        for poly in sprite.shatter_polygons:
            verts = poly['verts']
            if len(verts) < 3:
                continue
            centroid = poly['centroid']

            xs = [v[0] for v in verts]
            ys = [v[1] for v in verts]
            x0 = max(0, int(min(xs)) - 1)
            y0 = max(0, int(min(ys)) - 1)
            x1 = min(CARD_W, math.ceil(max(xs)) + 1)
            y1 = min(CARD_H, math.ceil(max(ys)) + 1)
            w  = max(1, x1 - x0)
            h  = max(1, y1 - y0)

            # Kartenausschnitt des Snapshots
            piece = pygame.Surface((w, h), pygame.SRCALPHA)
            piece.blit(snapshot, (0, 0), (x0, y0, w, h))

            # Polygon als Maske: Pixel außerhalb → transparent
            mask = pygame.Surface((w, h), pygame.SRCALPHA)
            mask.fill((0, 0, 0, 0))
            local_verts = [(v[0] - x0, v[1] - y0) for v in verts]
            pygame.draw.polygon(mask, (255, 255, 255, 255), local_verts)
            piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

            # Flugrichtung: Schwerpunkt → Kartenmitte
            dcx = centroid[0] - cx
            dcy = centroid[1] - cy
            dist = math.hypot(dcx, dcy)
            if dist < 1e-3:
                dcx, dcy = 1.0, 0.0
            else:
                dcx /= dist
                dcy /= dist

            result.append((piece, x0, y0, dcx, dcy))

        return result

    # ── Todesanimation ────────────────────────────────────────────────────────

    def _prepare_death_visuals(self, gs, da):
        """Einmalig, im ersten gezeichneten Frame nach dem Spielende: die
        schuldige Karte in Original- und Goldfassung festhalten. Danach braucht
        die Animation den Renderer-Zustand (draw_card & Co.) nicht mehr."""
        surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        old_screen  = self.screen
        self.screen = surf
        try:
            # pulse_lift=0 schaltet den Herzschlag tödlicher Gefahren ab: der
            # blittet den Bildschirm auf sich selbst und hätte offscreen keinen
            # Sinn. Die Karte pocht ab jetzt nicht mehr, sie glüht.
            self.draw_card(da.card, 0, 0, affordable=False, pulse_lift=0)
        finally:
            self.screen = old_screen
        da.card_snapshot = surf
        da.card_gold     = _goldify(surf)
        # Endgröße einmal vorberechnen: ab Sekunde 4 wächst nichts mehr, und
        # smoothscale zweier Kartenbilder je Frame wäre für den langen Rest der
        # Animation reine Verschwendung.
        big = (da.big_w, da.big_h)
        da.card_big      = pygame.transform.smoothscale(da.card_snapshot, big)
        da.card_gold_big = pygame.transform.smoothscale(da.card_gold, big)
        da.fragments     = []
        da.frag_pending  = list(da.geo['polygons'])
        # Auch den Text jetzt schon setzen, nicht erst beim Knall: sonst fiele
        # das Rendern des 76-pt-Titels samt Schatten ausgerechnet in den Frame
        # der Explosion.
        da.text_cache    = self._build_death_text(gs, da)

    def _build_death_fragments(self, da, budget=4):
        """Baut die Splitter-Surfaces häppchenweise. Alle maskierten Bildschirm-
        ausschnitte in einem Frame wären ein sichtbarer Hänger; bis zur
        Explosion in Sekunde 12,85 bleiben über 750 Frames Zeit."""
        if not da.frag_pending:
            return
        cx, cy = da.geo['origin']
        for _ in range(budget):
            if not da.frag_pending:
                break
            poly  = da.frag_pending.pop()
            verts = poly['verts']
            xs = [v[0] for v in verts]
            ys = [v[1] for v in verts]
            x0 = max(0, int(min(xs)) - 1)
            y0 = max(0, int(min(ys)) - 1)
            x1 = min(WIDTH,  math.ceil(max(xs)) + 1)
            y1 = min(HEIGHT, math.ceil(max(ys)) + 1)
            w, h = x1 - x0, y1 - y0
            if w < 2 or h < 2:
                continue

            # Splitter OHNE Alphakanal, dafür mit Colorkey: die Polygone sind
            # schmale Keile in großen Bounding-Boxen, und ein RLE-beschleunigter
            # Colorkey-Blit überspringt die leeren Bereiche, statt sie Pixel für
            # Pixel durchzumischen. Alphablits kosteten hier das Dreifache.
            # Zwei Masken statt einer, damit reines Schwarz INNERHALB des
            # Splitters (Trennlinie, Schwarzer Spiegel) nicht mit dem Colorkey
            # kollidiert: erst alles außerhalb auf Schwarz multiplizieren, dann
            # außerhalb den Schlüsselton addieren.
            local = [(v[0] - x0, v[1] - y0) for v in verts]
            piece = pygame.Surface((w, h))
            piece.blit(da.board_snapshot, (0, 0), (x0, y0, w, h))
            mask = pygame.Surface((w, h))
            pygame.draw.polygon(mask, (255, 255, 255), local)
            piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            mask.fill(_FRAG_COLORKEY)
            pygame.draw.polygon(mask, (0, 0, 0), local)
            piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            piece.set_colorkey(_FRAG_COLORKEY, pygame.RLEACCEL)
            # SDL baut die RLE-Tabelle erst beim ersten echten Blit, und zwar
            # je Quelle/Ziel-Paar neu (ein Aufwärmen auf einer Nebensurface
            # bringt nichts, das wurde gemessen). Für 200 Splitter sind das
            # zusammen ~30 ms, die ungewärmt ausgerechnet im Frame der Explosion
            # anfielen. Also gleich auf den ECHTEN Zielbildschirm blitten: der
            # Aufrufer malt unmittelbar danach den Brett-Schnappschuss darüber,
            # zu sehen ist von der Vorwärmung nichts.
            self.screen.blit(piece, (x0, y0))

            # Flugrichtung: Bildmitte → Schwerpunkt des Splitters
            dx = poly['centroid'][0] - cx
            dy = poly['centroid'][1] - cy
            d  = math.hypot(dx, dy)
            if d < 1e-3:
                dx, dy = 1.0, 0.0
            else:
                dx, dy = dx / d, dy / d
            da.fragments.append((piece, x0, y0, dx, dy, poly.get('launch', 0.0)))

    def draw_death_anim(self, gs):
        """Zeichnet einen Frame der Niederlagen-Animation. Das Spielbrett ist
        dabei ein eingefrorener Schnappschuss – ab dem Spielende bewegt sich
        nur noch, was hier gezeichnet wird."""
        da = gs.death_anim
        # MUSS vor dem Brett-Blit stehen: die Splitterfertigung wärmt ihre
        # RLE-Tabellen auf self.screen vor, und diese Kritzeleien werden von
        # der nächsten Zeile restlos übermalt.
        self._build_death_fragments(da)

        if not da.exploded():
            self.screen.blit(da.board_snapshot, (0, 0))
            self._draw_death_cracks(da)
        else:
            # Reihenfolge ist hier der ganze Trick: Schwarz, darauf die fertige
            # Schrift, DARÜBER erst die Splitter. Der Text erscheint dadurch
            # nicht – er lag die ganze Zeit hinter dem Brett und wird von den
            # wegfliegenden Scherben freigelegt.
            self.screen.fill((0, 0, 0))
            self._draw_death_text(gs, da)
            if da.burst_over():
                da.fragments = []          # draußen – Speicher freigeben
            else:
                for surf, x0, y0, dx, dy, launch in da.fragments:
                    off = da.burst_offset(launch)
                    self.screen.blit(surf, (int(x0 + dx * off), int(y0 + dy * off)))

        self._draw_death_card(da)

    def _draw_death_cracks(self, da):
        """Die Risse wachsen von der Kartenkante nach außen. Was noch hinter der
        Karte liegt, wird zwar mitgezeichnet, aber gleich darauf von der Karte
        selbst verdeckt – deshalb `vis_*` statt `tree_dist_*`: die Front startet
        bei 0 an der Kartenkante und muss nicht erst dahinter hervorkriechen."""
        front = da.crack_front()
        if front is None:
            return
        col = da.line_color()
        for seg in da.geo['segments']:
            v0, v1 = seg['vis_start'], seg['vis_end']
            if front <= v0:
                continue
            frac   = min(1.0, (front - v0) / max(v1 - v0, 0.1))
            x0, y0 = seg['p0']
            x1, y1 = seg['p1']
            pygame.draw.line(self.screen, col, (int(x0), int(y0)),
                             (int(x0 + (x1 - x0) * frac),
                              int(y0 + (y1 - y0) * frac)), seg['width'])

    def _draw_death_card(self, da):
        x, y = da.card_pos()
        x, y = int(x), int(y)
        w, h = da.card_size()
        f    = da.glow_f()
        if (w, h) == (da.big_w, da.big_h):
            plain, gold = da.card_big, da.card_gold_big
        else:
            plain = pygame.transform.smoothscale(da.card_snapshot, (w, h))
            gold  = pygame.transform.smoothscale(da.card_gold, (w, h))
        if f > 0.01:
            self._draw_death_glow(x, y, w, h, f)
        self.screen.blit(plain, (x, y))
        if f > 0.004:
            # Überblendung Original → Goldfassung; beide haben denselben
            # Alphakanal, das Ergebnis ist eine saubere Farbinterpolation.
            gold.set_alpha(int(255 * f))
            self.screen.blit(gold, (x, y))

    def _draw_death_glow(self, x, y, w, h, f):
        margin = 26
        surf = pygame.Surface((w + margin * 2, h + margin * 2), pygame.SRCALPHA)
        for i in range(margin, 0, -1):
            a  = int((150 * (1 - i / margin) ** 2 + 10) * f)
            gr = pygame.Rect(margin - i, margin - i, w + i * 2, h + i * 2)
            pygame.draw.rect(surf, deathanim.GOLD + (a,), gr, 2,
                             border_radius=6 + i)
        self.screen.blit(surf, (x - margin, y - margin))

    def _draw_death_text(self, gs, da):
        """Niederlagenspruch groß über der Karte, Tastenhinweis darunter."""
        if not da.text_visible():
            return
        for surf, x, y in da.text_cache:
            self.screen.blit(surf, (x, y))

    def _build_death_text(self, gs, da):
        """Textbilder einmalig bauen und fertig positioniert ablegen. Font-
        Rendern, Zeilenumbruch und Schattenwurf jeden Frame neu kosteten 6 ms –
        über die Hälfte des Frame-Budgets für eine Anzeige, die sich nur in
        ihrer Deckkraft ändert."""
        title  = self.font_death_title.render(T('lose_title'), True, (230, 60, 60))
        flavor = TCard(GAME_OVER_TEXTS.get(getattr(gs, 'game_over_danger', None),
                                           GAME_OVER_TEXTS['default']))
        lines  = [self.font_death_text.render(l, True, (240, 200, 200))
                  for l in self._wrap_text(flavor, self.font_death_text,
                                           WIDTH - 300, max_lines=3)]
        gap_title, gap_line = 24, 10
        total = (title.get_height() + gap_title
                 + sum(s.get_height() for s in lines)
                 + gap_line * max(0, len(lines) - 1))

        out = []
        y = max(20, (da.target_y - 40 - total) / 2)
        for i, s in enumerate([title] + lines):
            out.append(self._death_text_item(s, y))
            y += s.get_height() + (gap_title if i == 0 else gap_line)
        out.append(self._death_text_item(
            self.font_death_hint.render(T('lose_hint'), True, TEXT_DIM),
            da.target_y + da.big_h + 56))
        return out

    def _death_text_item(self, surf, y):
        """Zeile mit schwarzem Schlagschatten in EIN Bild backen und zentriert
        positionieren. Der Schatten trägt, solange noch Splitter über der
        Schrift hinwegfliegen."""
        pad = 4
        out = pygame.Surface((surf.get_width() + pad * 2,
                              surf.get_height() + pad * 2), pygame.SRCALPHA)
        shadow = surf.copy()
        shadow.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (3, 3)):
            out.blit(shadow, (pad + dx, pad + dy))
        out.blit(surf, (pad, pad))
        return (out, (WIDTH - out.get_width()) // 2, int(y) - pad)

    def _draw_info_destroy_anim(self, sprite):
        """Partikel-Burst für InfoCardSprite (Runde-1-Infokarte)."""
        t     = sprite.destroy_t
        alpha = max(0, int(255 * (1 - t * 1.8)))
        if alpha > 0:
            surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
            surf.fill((240, 230, 210, alpha))
            self.screen.blit(surf, (int(sprite.x), int(sprite.y)))
        for p in sprite.particles:
            p_alpha = max(0, int(255 * (1 - t)))
            if p_alpha <= 0:
                continue
            r  = max(1, int(p['r'] * (1 - t * 0.4)))
            ps = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(ps, (*p['color'], p_alpha), (r + 1, r + 1), r)
            self.screen.blit(ps, (int(p['x']) - r - 1, int(p['y']) - r - 1))

    # ── Slot-Overlays ─────────────────────────────────────────────────────────

    def draw_locked_overlay(self, slot_idx, x, y):
        n = (self._gs_ref._effective_slot_threshold(slot_idx) if self._gs_ref is not None
             else self._slot_thresholds[slot_idx])
        if n <= 0:
            return
        if n <= 6:
            r, gap, per_row = 18, 8, 3
        else:
            r, gap, per_row = 11, 4, 5
        circles  = list(range(n))
        rows_l   = [circles[i:i + per_row] for i in range(0, n, per_row)]
        total_h  = len(rows_l) * (r * 2 + gap) - gap
        start_y  = y + CARD_H // 2 - total_h // 2 + r
        for ri, row in enumerate(rows_l):
            row_w   = len(row) * (r * 2 + gap) - gap
            start_x = x + CARD_W // 2 - row_w // 2 + r
            for ci in range(len(row)):
                cx = start_x + ci * (r * 2 + gap)
                cy = start_y + ri * (r * 2 + gap)
                pygame.draw.circle(self.screen, RESOURCE_COLORS['wissen'], (cx, cy), r)
                pygame.draw.circle(self.screen, (15, 30, 70), (cx, cy), r, 2)

    def draw_empty_slot(self, slot_idx, x, y):
        rect = pygame.Rect(x, y, CARD_W, CARD_H)
        pygame.draw.rect(self.screen, LOCKED_SLOT_BG, rect, border_radius=6)
        pygame.draw.rect(self.screen, LOCKED_SLOT_BORDER, rect, 1, border_radius=6)

    # ── Neue Sonder-Stapel ────────────────────────────────────────────────────

    def draw_weitere_optionen_pile(self, gs):
        if getattr(gs, 'tutorial_hide_weitere', False):
            self.weitere_rect = None
            return
        x, y = WEITERE_X, WEITERE_Y
        n    = len(gs.weitere_optionen_pile)
        # Der Kultisten-Blick ist gesperrt, sobald Mischen nichts mehr ändern
        # kann (Reststapel ≤ gezeigte Kartenzahl) oder im Morgengrauen.
        gesperrt = not gs.kultisten_blick_moeglich()
        if gs.weitere_viewing is not None or gs.ferne_wahl is not None:
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            pygame.draw.rect(self.screen, (55, 48, 68), rect, border_radius=8)
            pygame.draw.rect(self.screen, (140, 110, 170), rect, 2, border_radius=8)
        elif n > 0:
            self.draw_card_back(x, y, count=n, label=T('pile_weitere'))
            if not gesperrt:
                r, gap = 14, 5
                cy = y + CARD_H - 22
                for i in range(gs.FERNE_BLICK_KULTISTEN):
                    cx = x + 18 + i * (r * 2 + gap)
                    pygame.draw.circle(self.screen, RESOURCE_COLORS['kultist'], (cx, cy), r)
                    pygame.draw.circle(self.screen, CARD_BORDER, (cx, cy), r, 1)
                    self.draw_card_to_discard(cx, cy, r)
            num = self.font_label.render(T('pile_weitere_label', n=n), True, TEXT_LIGHT)
            self.screen.blit(num, (x + 5, y + CARD_H + 4))
            if gesperrt:
                # Ghost-Overlay: der Blick ist gerade nicht zu haben.
                ghost = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                ghost.fill((20, 20, 35, 160))
                self.screen.blit(ghost, (x, y))
                pygame.draw.rect(self.screen, (110, 110, 130),
                                 pygame.Rect(x, y, CARD_W, CARD_H), 2, border_radius=8)
        else:
            self.draw_empty_pile(x, y, T('pile_weitere'))
        self.weitere_rect = pygame.Rect(x, y, CARD_W, CARD_H)

    # ── Aufklapp-Dreieck: Stapel durchblättern ───────────────────────────────
    # Bewusst winzig und halbdurchsichtig: es sitzt auf der Deckkarte und darf
    # sie nicht verdecken. Erst beim Hovern wird es voll sichtbar.

    BROWSE_TRI = 22          # Kantenlänge des Dreiecks
    BROWSE_PAD = 6           # Abstand zur Kartenecke

    def _draw_browse_triangle(self, x, y):
        """Zeichnet unten rechts auf die Karte bei (x, y) ein kleines
        Aufklapp-Dreieck und gibt seine Klickfläche zurück."""
        s   = self.BROWSE_TRI
        pad = self.BROWSE_PAD
        x1  = x + CARD_W - pad - s
        y1  = y + CARD_H - pad - s
        rect = pygame.Rect(x1, y1, s, s)
        hover = rect.collidepoint(*self.mouse) if self.mouse else False
        tri = pygame.Surface((s, s), pygame.SRCALPHA)
        pts = [(0, s), (s, s), (s, 0)]          # rechtwinklig, Spitze nach oben
        pygame.draw.polygon(tri, (235, 228, 245, 235 if hover else 110), pts)
        pygame.draw.polygon(tri, (30, 25, 40, 235 if hover else 120), pts, 2)
        self.screen.blit(tri, (x1, y1))
        return rect

    def draw_archiv_pile(self, gs):
        if getattr(gs, 'tutorial_hide_archiv', False):
            self.archiv_rect = None
            self.archiv_browse_rect = None
            return
        x, y = ARCHIV_X, ARCHIV_Y
        n    = len(gs.archiv_pile)
        info = gs.schutz_info_sprite
        if gs.archiv_viewing is not None:
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            pygame.draw.rect(self.screen, (55, 48, 68), rect, border_radius=8)
            pygame.draw.rect(self.screen, (140, 110, 170), rect, 2, border_radius=8)
        elif info is not None and not info.destroying:
            self._draw_schutz_info_card(x, y, gs)
        else:
            # Untergrund immer zeichnen (sichtbar durch Auflöse-Animation hindurch)
            if n > 0:
                top = gs.archiv_pile[0]
                self.draw_card(top, x, y, selected_order=0, affordable=False, bpm=60)
                num = self.font_label.render(T('pile_archiv_label', n=n), True, TEXT_LIGHT)
                self.screen.blit(num, (x + 5, y + CARD_H + 4))
            else:
                self.draw_empty_pile(x, y, T('pile_archiv'))
            # Auflöse-Animation darüber legen
            if info is not None and info.destroying:
                self._draw_destroy_anim(info)
        self.archiv_rect = pygame.Rect(x, y, CARD_W, CARD_H)
        self.archiv_browse_rect = (
            self._draw_browse_triangle(x, y)
            if (gs.archiv_pile and gs.archiv_viewing is None
                and gs.pile_browse is None) else None)

    def _draw_schutz_info_card(self, x, y, gs=None):
        rect = pygame.Rect(x, y, CARD_W, CARD_H)
        pygame.draw.rect(self.screen, (45, 35, 65), rect, border_radius=8)
        pygame.draw.rect(self.screen, (190, 160, 230), rect, 2, border_radius=8)
        rounds_left = getattr(gs, 'push_off_to_discard_rounds', 1) if gs else 1
        text  = T('schutz_info')
        words = text.split()
        lines = []
        cur   = ""
        for w in words:
            test = (cur + " " + w).strip()
            if self.font_label.size(test)[0] < CARD_W - 18:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        lh      = self.font_label.get_height() + 3
        total_h = len(lines) * lh
        ty      = y + (CARD_H - total_h) // 2
        for i, line in enumerate(lines):
            surf = self.font_label.render(line, True, (210, 190, 255))
            self.screen.blit(surf, (x + (CARD_W - surf.get_width()) // 2, ty + i * lh))
        # Counter-Badge (wie multi-use) wenn mehr als 1 Runde verbleibend
        if rounds_left > 1:
            bx = x + CARD_W - 34
            by = y + 4
            pygame.draw.circle(self.screen, (220, 140, 20), (bx + 13, by + 13), 14)
            pygame.draw.circle(self.screen, (255, 200, 60), (bx + 13, by + 13), 14, 2)
            badge_surf = self.font_uses.render(str(rounds_left), True, (30, 20, 5))
            self.screen.blit(badge_surf, (bx + 13 - badge_surf.get_width() // 2,
                                          by + 13 - badge_surf.get_height() // 2))

    # ── Viewing Overlays ──────────────────────────────────────────────────────

    def _draw_pile_viewing_overlay(self, cards, title_text, instr_text, highlight_set):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))
        n       = len(cards)
        gap     = 24
        total_w = n * CARD_W + (n - 1) * gap
        start_x = (WIDTH - total_w) // 2
        card_y  = (HEIGHT - CARD_H) // 2
        title = self.font_huge.render(title_text, True, TEXT_LIGHT)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, card_y - 64))
        instr = self.font_label.render(instr_text, True, TEXT_LIGHT)
        self.screen.blit(instr, ((WIDTH - instr.get_width()) // 2, card_y + CARD_H + 20))
        rects = []
        for i, c in enumerate(cards):
            cx   = start_x + i * (CARD_W + gap)
            sel  = 1 if i in highlight_set else 0
            r    = self.draw_card(c, cx, card_y, selected_order=sel)
            rects.append((r, i))
        return rects

    # Kartenraster der Ferne-Zukunft-Overlays: höchstens so viele Spalten,
    # danach eine zweite Reihe. Zehn Karten ergeben 2 × 5.
    FERNE_GRID_COLS = 5
    FERNE_GRID_GAP  = 24

    def _ferne_grid(self, n):
        """Positionen eines zentrierten Kartenrasters für n Karten.
        Gibt (positionen, oberkante, gesamthöhe) zurück; eine unvollständige
        letzte Reihe wird für sich zentriert."""
        gap  = self.FERNE_GRID_GAP
        rows = [list(range(i, min(i + self.FERNE_GRID_COLS, n)))
                for i in range(0, n, self.FERNE_GRID_COLS)]
        total_h = len(rows) * CARD_H + (len(rows) - 1) * gap
        top     = (HEIGHT - total_h) // 2
        pos     = [None] * n
        for r, row in enumerate(rows):
            w  = len(row) * CARD_W + (len(row) - 1) * gap
            x0 = (WIDTH - w) // 2
            for k, idx in enumerate(row):
                pos[idx] = (x0 + k * (CARD_W + gap), top + r * (CARD_H + gap))
        return pos, top, total_h

    # ── Schrittleiste der Auswahl-Overlays ───────────────────────────────────
    # Ferne Zukunft und Archiv laufen beide in festen Schritten ab (wählen →
    # zahlen → wählen → …). Statt das irgendwo in Worten zu erklären, steht der
    # ganze Ablauf als Leiste über den Karten, und der Schritt, auf dem der
    # Spieler gerade steht, leuchtet. Das Tutorial muss dazu nichts mehr sagen.

    _LADDER_LABEL = {'wahl':  'ladder_wahl',
                     'opfer': 'ladder_opfer',
                     'rest':  'ladder_rest'}

    def _draw_step_ladder(self, schritte, aktuell, y):
        """Zeichnet die Schrittleiste mittig auf Höhe y (Oberkante)."""
        font   = self.font_big
        pfeil  = '  ›  '
        labels = [T(self._LADDER_LABEL[kind], n=n) for kind, n in schritte]
        pad_x, pad_y = 12, 5
        sep_w  = font.size(pfeil)[0]
        widths = [font.size(t)[0] + pad_x * 2 for t in labels]
        total  = sum(widths) + sep_w * (len(labels) - 1)
        x      = (WIDTH - total) // 2
        h      = font.get_height() + pad_y * 2
        for i, txt in enumerate(labels):
            r   = pygame.Rect(x, y, widths[i], h)
            an  = (i == aktuell)
            bg  = (150, 120, 205) if an else (48, 42, 62)
            fg  = (255, 250, 255) if an else (150, 142, 165)
            pygame.draw.rect(self.screen, bg, r, border_radius=8)
            pygame.draw.rect(self.screen, (200, 175, 245) if an else (85, 78, 100),
                             r, 2, border_radius=8)
            s = font.render(txt, True, fg)
            self.screen.blit(s, (r.x + (r.w - s.get_width()) // 2,
                                 r.y + (r.h - s.get_height()) // 2))
            x += widths[i]
            if i < len(labels) - 1:
                ps = font.render(pfeil, True, (110, 102, 125))
                self.screen.blit(ps, (x, r.y + (r.h - ps.get_height()) // 2))
                x += sep_w

    def _draw_ferne_overlay(self, cards, titel, anweis, opferphase=False,
                            leer_text=None, slide_in=None, ladder=None):
        """Gemeinsamer Unterbau beider Ferne-Zukunft-Overlays: abgedunkelter
        Hintergrund, Titel, Kartenraster, Anweisungszeile. Gibt
        (rects, oberkante, unterkante) zurück.

        slide_in: optional {idx: fortschritt [0,1)} – die Karte an dieser
        Rasterposition fliegt gerade von der Seite ein (Nachrücken im
        Kultisten-Blick, s. draw_weitere_viewing).
        ladder: optional (schritte, aktuell) für die Schrittleiste über dem
        Titel (s. _draw_step_ladder)."""
        slide_in = slide_in or {}
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))
        self._begin_overlay_hovers()

        pos, top, total_h = self._ferne_grid(len(cards))
        bottom = top + total_h

        ts = self.font_huge.render(titel, True, TEXT_LIGHT)
        self.screen.blit(ts, ((WIDTH - ts.get_width()) // 2, top - 58))
        if ladder is not None:
            self._draw_step_ladder(ladder[0], ladder[1], top - 112)
        if anweis:
            ia = self.font_label.render(anweis, True, TEXT_LIGHT)
            self.screen.blit(ia, ((WIDTH - ia.get_width()) // 2, bottom + 16))

        rects = []
        for i, card in enumerate(cards):
            cx, cy = pos[i]
            prog = slide_in.get(i)
            if prog is not None and prog < 1.0:
                t  = 1 - (1 - prog) ** 3   # ease-out, wie sprite.ease_out
                cx = (WIDTH + CARD_W) + (cx - (WIDTH + CARD_W)) * t
            if card is None:
                ph = pygame.Rect(cx, cy, CARD_W, CARD_H)
                pygame.draw.rect(self.screen, (45, 38, 55), ph, border_radius=8)
                pygame.draw.rect(self.screen, (90, 80, 105), ph, 2, border_radius=8)
                if leer_text:
                    leer = self.font_small.render(leer_text, True, TEXT_DIM)
                    self.screen.blit(leer, (cx + (CARD_W - leer.get_width()) // 2,
                                            cy + CARD_H // 2 - leer.get_height() // 2))
            else:
                r = self.draw_card(card, cx, cy, selected_order=0, affordable=False,
                                   in_overlay=True)
                if opferphase:
                    # Rot umrandet: diese Wahl löst die Karte auf.
                    pygame.draw.rect(self.screen, (215, 80, 80),
                                     (cx - 3, cy - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                rects.append((r, i))

        self._end_overlay_hovers()
        return rects, top, bottom

    def draw_ferne_wahl(self, gs):
        """Rundenende-Interface: aus zehn Karten der Fernen Zukunft beliebig oft
        eine ins Deck holen – der Preis steigt je Griff (0, 1, 2, 3 Karten,
        die sich auflösen)."""
        if gs.ferne_wahl is None:
            return []
        wahl  = gs.ferne_wahl
        cards = wahl['cards']
        opfer = wahl['phase'] == 'opfer'

        if opfer:
            titel  = T('ferne_titel_opfer', n=wahl['offen'])
            anweis = T('ferne_instr_opfer')
        else:
            titel  = T('ferne_titel_wahl')
            anweis = T('ferne_instr_wahl')

        rects, _, _ = self._draw_ferne_overlay(
            cards, titel, anweis, opferphase=opfer,
            leer_text=T('viewing_card_drawn'),
            ladder=gs.ferne_wahl_ablauf())
        return rects

    # Dauer der Nachrück-Animation im Kultisten-Blick (ms), s. draw_weitere_viewing.
    _WEITERE_SLIDE_MS = 400

    def draw_weitere_viewing(self, gs):
        """Kultisten-Blick: die obersten zehn Karten der Fernen Zukunft ansehen,
        beliebig oft eine für FERNE_BLICK_ZIEHEN_KULTISTEN direkt ziehen (der
        frei gewordene Platz rückt sofort nach), und am Ende einmal neu
        mischen dürfen oder alles so lassen. Gibt gemischt (rect, idx:int) für
        Kartenklicks und (rect, 'shuffle'|'keep') für die Buttons zurück."""
        if gs.weitere_viewing is None:
            self._weitere_anim_ids   = None
            self._weitere_anim_start = {}
            return []
        cards = gs.weitere_viewing['cards']

        # Nachrück-Animation: erkennt pro Rasterplatz einen Kartenwechsel
        # gegenüber dem letzten Frame (= gerade gezogen und nachgefüllt) und
        # lässt die neue Karte kurz von der Seite einfliegen.
        now = pygame.time.get_ticks()
        ids = [id(c) if c is not None else None for c in cards]
        if self._weitere_anim_ids is None or len(self._weitere_anim_ids) != len(ids):
            self._weitere_anim_ids   = ids
            self._weitere_anim_start = {}
        else:
            for i, cid in enumerate(ids):
                if cid != self._weitere_anim_ids[i]:
                    self._weitere_anim_ids[i] = cid
                    if cid is not None:
                        self._weitere_anim_start[i] = now
                    else:
                        self._weitere_anim_start.pop(i, None)
        slide_in = {}
        for i, start in list(self._weitere_anim_start.items()):
            prog = (now - start) / self._WEITERE_SLIDE_MS
            if prog >= 1.0:
                del self._weitere_anim_start[i]
            else:
                slide_in[i] = max(0.0, prog)

        card_rects, _, bottom = self._draw_ferne_overlay(
            cards, T('ferne_titel_blick'),
            T('ferne_instr_blick', n=gs.FERNE_BLICK_ZIEHEN_KULTISTEN),
            leer_text=T('viewing_card_drawn'), slide_in=slide_in)

        btn_y    = bottom + 52
        shuf_r   = pygame.Rect(WIDTH // 2 - 250, btn_y, 230, 50)
        keep_r   = pygame.Rect(WIDTH // 2 +  20, btn_y, 230, 50)
        pygame.draw.rect(self.screen, (95, 70, 140),  shuf_r,    border_radius=10)
        pygame.draw.rect(self.screen, (160, 130, 215), shuf_r, 2, border_radius=10)
        pygame.draw.rect(self.screen, (60, 60, 75),   keep_r,    border_radius=10)
        pygame.draw.rect(self.screen, (140, 140, 160), keep_r, 2, border_radius=10)
        for rect, key in ((shuf_r, 'ferne_btn_shuffle'), (keep_r, 'ferne_btn_keep')):
            txt = self.font_big.render(T(key), True, TEXT_LIGHT)
            self.screen.blit(txt, (rect.x + (rect.w - txt.get_width()) // 2,
                                   rect.y + (rect.h - txt.get_height()) // 2))
        return card_rects + [(shuf_r, 'shuffle'), (keep_r, 'keep')]

    def draw_pile_browse(self, gs):
        """Nachschlage-Overlay für Ablage/Archiv: eine Seite zu zehn Karten im
        Ferne-Zukunft-Raster, links oben die zuletzt dorthin gelegte. Gibt
        [(rect, 'prev'|'next'|'close')] zurück – die Karten selbst sind hier
        nicht anklickbar, das Overlay ändert nichts am Spiel."""
        if gs.pile_browse is None:
            return []
        cards  = gs.pile_browse_page_cards()
        seiten = gs.pile_browse_pages()
        seite  = gs.pile_browse['page']
        gesamt = len(gs.pile_browse_cards())
        titel  = T('browse_title_disc' if gs.pile_browse['pile'] == 'discard'
                   else 'browse_title_archiv', n=gesamt)

        _, _, bottom = self._draw_ferne_overlay(
            cards, titel, T('browse_instr', s=seite + 1, n=seiten))

        btn_y = bottom + 52
        prev_r  = pygame.Rect(WIDTH // 2 - 385, btn_y, 230, 50)
        next_r  = pygame.Rect(WIDTH // 2 - 115, btn_y, 230, 50)
        close_r = pygame.Rect(WIDTH // 2 + 155, btn_y, 230, 50)
        for rect, key, bg, brd in (
                (prev_r,  'browse_btn_prev',  (70, 62, 88),  (140, 125, 175)),
                (next_r,  'browse_btn_next',  (95, 70, 140), (160, 130, 215)),
                (close_r, 'browse_btn_close', (60, 60, 75),  (140, 140, 160))):
            pygame.draw.rect(self.screen, bg,  rect, border_radius=10)
            pygame.draw.rect(self.screen, brd, rect, 2, border_radius=10)
            txt = self.font_big.render(T(key), True, TEXT_LIGHT)
            self.screen.blit(txt, (rect.x + (rect.w - txt.get_width()) // 2,
                                   rect.y + (rect.h - txt.get_height()) // 2))
        return [(prev_r, 'prev'), (next_r, 'next'), (close_r, 'close')]

    def draw_archiv_viewing(self, gs):
        if gs.archiv_viewing is None:
            return []
        viewing = gs.archiv_viewing
        cards   = viewing['cards']   # Liste, ein Slot kann None sein
        phase   = viewing['phase']

        n       = len(cards)
        gap     = 24
        total_w = n * CARD_W + (n - 1) * gap
        start_x = (WIDTH - total_w) // 2
        card_y  = (HEIGHT - CARD_H) // 2

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))
        self._begin_overlay_hovers()

        if phase == 'opfer':
            titel  = T('viewing_archiv_opfer')
            anweis = T('viewing_instr_archiv_opfer')
        else:
            titel  = T('viewing_archiv_waehlen')
            anweis = T('viewing_instr_archiv_waehlen')

        ts = self.font_huge.render(titel, True, TEXT_LIGHT)
        self.screen.blit(ts, ((WIDTH - ts.get_width()) // 2, card_y - 64))
        self._draw_step_ladder(*gs.archiv_ablauf(), y=card_y - 118)
        ia = self.font_label.render(anweis, True, TEXT_LIGHT)
        self.screen.blit(ia, ((WIDTH - ia.get_width()) // 2, card_y + CARD_H + 20))

        rects = []
        for i, card in enumerate(cards):
            cx = start_x + i * (CARD_W + gap)
            if card is None:
                ph = pygame.Rect(cx, card_y, CARD_W, CARD_H)
                pygame.draw.rect(self.screen, (45, 38, 55), ph, border_radius=8)
                pygame.draw.rect(self.screen, (90, 80, 105), ph, 2, border_radius=8)
                leer = self.font_small.render(T('viewing_card_discarded'), True, TEXT_DIM)
                self.screen.blit(leer, (cx + (CARD_W - leer.get_width()) // 2,
                                        card_y + CARD_H // 2 - leer.get_height() // 2))
            else:
                r = self.draw_card(card, cx, card_y, selected_order=0, affordable=False,
                                   in_overlay=True)
                # Opferphase: rot umranden – diese Wahl vernichtet die Karte.
                if phase == 'opfer':
                    pygame.draw.rect(self.screen, (215, 80, 80),
                                     (cx - 3, card_y - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                rects.append((r, i))

        self._end_overlay_hovers()
        return rects

    # ── Doppelressourcen-Overlay (generisch: Edukt-Zahlung & Produkt-Wahl) ───

    def draw_dual_overlay(self, gs):
        """Generisches Overlay für gs.pending_dual (mode 'pay' | 'gain').
        Gibt (res1_r, res2_r, undo_r, confirm_r) zurück."""
        st       = gs.pending_dual
        is_pay   = st['mode'] == 'pay'
        required = st['required']
        res1     = st['res1']
        res2     = st['res2']
        n1       = st['n1']
        n2       = st['n2']
        total    = n1 + n2

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        self.screen.blit(overlay, (0, 0))

        pw, ph = 1120, 640
        px = (WIDTH  - pw) // 2
        py = (HEIGHT - ph) // 2
        accent = (210, 90, 70) if is_pay else (90, 190, 120)
        pygame.draw.rect(self.screen, (35, 28, 48), (px, py, pw, ph), border_radius=16)
        pygame.draw.rect(self.screen, accent, (px, py, pw, ph), 3, border_radius=16)

        res1_name = RES_NAMES.get(res1, res1)
        res2_name = RES_NAMES.get(res2, res2)
        hat_schwelle = (res1 in SCHWELLEN_BASIS) or (res2 in SCHWELLEN_BASIS)
        if not is_pay:
            title_key = 'dual_title_gain'
        elif hat_schwelle:
            title_key = 'dual_title_deckung'
        else:
            title_key = 'dual_title_pay'
        title = self.font_huge.render(T(title_key), True, accent)
        self.screen.blit(title, (px + (pw - title.get_width()) // 2, py + 28))

        # Schwellenseite im Spiel? Dann wird nicht durchgehend gezahlt, sondern
        # gedeckt – das Verb muss das sagen, sonst verspricht das Overlay einen
        # Abzug, der nie kommt.
        if not is_pay:
            verb = T('dual_verb_gain')
        elif hat_schwelle:
            verb = T('dual_verb_deckung')
        else:
            verb = T('dual_verb_pay')
        info = self.font_big.render(
            T('dual_info', verb=verb, n=required, r1=res1_name, r2=res2_name),
            True, TEXT_LIGHT)
        self.screen.blit(info, (px + (pw - info.get_width()) // 2, py + 124))
        if hat_schwelle:
            hint = self.font_small.render(T('dual_schwelle_hinweis'), True, TEXT_DIM)
            self.screen.blit(hint, (px + (pw - hint.get_width()) // 2, py + 168))

        prog_col = (100, 220, 100) if total >= required else (240, 180, 80)
        if not is_pay:
            prog_str = T('dual_progress_gain', total=total, req=required)
        elif hat_schwelle:
            prog_str = T('dual_progress_deckung', total=total, req=required)
        else:
            prog_str = T('dual_progress_pay', total=total, req=required)
        prog = self.font_big.render(prog_str, True, prog_col)
        self.screen.blit(prog, (px + (pw - prog.get_width()) // 2, py + 200))

        btn_y = py + 300
        btn_h = 128
        btn_w = 260

        preview_res = gs.preview_after_selection() if st.get('preview') else None

        def res_btn(rx, res, assigned):
            r = pygame.Rect(rx, btn_y, btn_w, btn_h)
            if res == 'nichts':
                # Nichts ist immer verfügbar (kostenlos), aber nur bis required
                can = total < required
            elif is_pay:
                # MUSS dieselbe Quelle wie click_dual benutzen: bei einer
                # Schwellenseite steht 'wissensschwelle' nirgends in den
                # Ressourcen, der Knopf sähe sonst gesperrt aus und ließe sich
                # trotzdem drücken.
                quelle = preview_res if preview_res is not None else gs.resources
                avail  = gs._dual_avail(res, quelle)
                can = total < required and avail > assigned
            else:
                can = total < required
            col = RESOURCE_COLORS.get(res, (120, 120, 120))
            pygame.draw.rect(self.screen, col, r, border_radius=14)
            bc  = (255, 255, 100) if can else (100, 100, 60)
            pygame.draw.rect(self.screen, bc, r, 4 if can else 2, border_radius=14)
            nm  = RES_NAMES.get(res, res)
            lbl_text = f"{nm}  +1" if res != 'nichts' else "Nichts +1"
            lbl = self.font_big.render(lbl_text, True, TEXT_LIGHT)
            self.screen.blit(lbl, (r.x + (btn_w - lbl.get_width()) // 2,
                                   r.y + (btn_h - lbl.get_height()) // 2 - 16))
            sub = self.font_small.render(T('dual_assigned', n=assigned), True, TEXT_LIGHT)
            self.screen.blit(sub, (r.x + (btn_w - sub.get_width()) // 2,
                                   r.y + btn_h // 2 + 20))
            return r

        res1_r = res_btn(px + 80,  res1, n1)
        res2_r = res_btn(px + 420, res2, n2)

        undo_r = pygame.Rect(px + 760, btn_y, 200, btn_h)
        pygame.draw.rect(self.screen, (80, 65, 100), undo_r, border_radius=14)
        pygame.draw.rect(self.screen, (160, 140, 190), undo_r, 2, border_radius=14)
        ul = self.font_big.render(T('dual_undo'), True, TEXT_LIGHT)
        self.screen.blit(ul, (undo_r.x + (200 - ul.get_width()) // 2,
                               undo_r.y + (btn_h - ul.get_height()) // 2))

        has_nichts = (res1 == 'nichts' or res2 == 'nichts')
        confirm_r = None
        if total >= required or has_nichts:
            confirm_r = pygame.Rect(px + (pw - 320) // 2, py + 480, 320, 100)
            pygame.draw.rect(self.screen, (50, 150, 70), confirm_r, border_radius=14)
            pygame.draw.rect(self.screen, (100, 220, 120), confirm_r, 2, border_radius=14)
            cf = self.font_big.render(T('confirm'), True, TEXT_LIGHT)
            self.screen.blit(cf, (confirm_r.x + (320 - cf.get_width()) // 2,
                                   confirm_r.y + (100 - cf.get_height()) // 2))

        instr_str = (T('dual_instr_pay') if is_pay
                     else T('dual_instr_gain', r1=res1_name))
        instr = self.font_tiny.render(instr_str, True, TEXT_DIM)
        self.screen.blit(instr, (px + (pw - instr.get_width()) // 2, py + ph - 44))

        return (res1_r, res2_r, undo_r, confirm_r)

    # ── Panels ────────────────────────────────────────────────────────────────

    def draw_resource_bar(self, gs):
        preview    = gs.preview_after_selection()
        r          = 60   # Radius der großen Ressourcenkreise (~20% kleiner)
        target_res = gs.next_danger_target()
        self._res_bar_rects = []   # je Frame neu sammeln (für Hover-Tooltips)
        for i, res in enumerate(RES_ORDER):
            cx = RESOURCE_BAR_X + i * RESOURCE_BAR_SPACING + RESOURCE_BAR_SPACING // 2
            cy = RESOURCE_BAR_Y + 66

            self.draw_circle_resource(res, cx, cy, radius=r)
            self._res_bar_rects.append(
                (pygame.Rect(cx - r, cy - r, 2 * r, 2 * r), res))

            current     = gs.resources[res]
            preview_val = preview.get(res, current)

            num_col = (235, 55, 55) if res == target_res else TEXT_LIGHT
            txt = self.font_res_num.render(str(current), True, num_col)
            tx  = cx - txt.get_width() // 2
            ty  = RESOURCE_BAR_Y + 134
            self.screen.blit(txt, (tx, ty))

            if preview_val != current:
                col  = (100, 220, 100) if preview_val > current else (240, 120, 100)
                diff = preview_val - current
                s    = self.font_res_diff.render(f"({diff:+d})", True, col)
                self.screen.blit(s, (tx + txt.get_width() + 5,
                                     ty + txt.get_height() - s.get_height()))

            s = self.font_res_name.render(TCard(RES_NAMES[res]), True, TEXT_LIGHT)
            self.screen.blit(s, (cx - s.get_width() // 2, RESOURCE_BAR_Y + 192))

            # Gefahr-Level (rot) + Anzahl (×N nur wenn >1) und ggf. Gott-Level
            dlv     = gs.danger_levels.get(res, 0)
            dcnt    = gs.danger_count(res)
            ds_col  = (220, 60, 60) if dlv > 0 else (120, 80, 80)
            ds_txt  = f"{dlv} x{dcnt}" if dcnt > 1 else str(dlv)
            ds      = self.font_lv_tiny.render(ds_txt, True, ds_col)
            bot_y   = RESOURCE_BAR_Y + 222
            if res in gs.god_levels:
                gv      = self.font_lv_tiny.render(str(gs.god_levels[res]),
                                                    True, (255, 255, 255))
                gap     = 8
                total_w = gv.get_width() + gap + ds.get_width()
                lx      = cx - total_w // 2
                self.screen.blit(gv, (lx, bot_y))
                self.screen.blit(ds, (lx + gv.get_width() + gap, bot_y))
            else:
                self.screen.blit(ds, (cx - ds.get_width() // 2, bot_y))

    def draw_resource_bar_tooltip(self):
        """Hover über einen der Ressourcen-Kreise (unten links) → Erklärtext
        mittig auf dem Bildschirm, im Stil der Kartenvorschau. Der Ressourcen-
        name wird hier als Überschrift gesetzt, der Fließtext kommt aus
        T('res_desc_<res>') und darf ihn deshalb nicht wiederholen."""
        if not self._res_bar_rects:
            return
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)
        res = None
        for rect, r in self._res_bar_rects:
            if rect.collidepoint(mx, my):
                res = r
                break
        if res is None:
            return
        title = TCard(RES_NAMES[res])
        body  = T('res_desc_' + res)

        box_w   = 460
        pad     = 16
        line_h  = self.font_small.get_height() + 4
        lines   = self._wrap_text(body, self.font_small, box_w - 2 * pad, max_lines=16)
        title_s = self.font_big.render(title, True, RESOURCE_COLORS[res])
        box_h   = pad + title_s.get_height() + 8 + len(lines) * line_h + pad
        bx      = (WIDTH  - box_w) // 2
        by      = (HEIGHT - box_h) // 2

        shadow = pygame.Surface((box_w + 12, box_h + 12), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 150))
        self.screen.blit(shadow, (bx - 6, by - 6))
        bg = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        bg.fill((20, 18, 24, 245))
        self.screen.blit(bg, (bx, by))
        pygame.draw.rect(self.screen, (210, 190, 120),
                         (bx, by, box_w, box_h), 2, border_radius=6)

        self.screen.blit(title_s, (bx + (box_w - title_s.get_width()) // 2, by + pad))
        ty = by + pad + title_s.get_height() + 8
        for ln in lines:
            s = self.font_small.render(ln, True, (236, 230, 220))
            self.screen.blit(s, (bx + pad, ty))
            ty += line_h

    # ── Folgekarten-Auswahl-Overlay ──────────────────────────────────────────

    def draw_folge_choice_overlay(self, gs):
        """Zeigt Wahlmöglichkeiten für eine Folgekarte; gibt Liste von Rects zurück."""
        state = gs.pending_folge_choice
        if state is None:
            return []
        keys = state['keys']
        ziel = state.get('ziel', 'ablage')
        n    = len(keys)

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        self._begin_overlay_hovers()

        # ziel='wird_zu': die Wahl landet auf keinem Stapel, sie ersetzt die
        # Quellkarte – dafür ein eigener Titel statt „→ Ablage/Nachzieh".
        if ziel == 'wird_zu':
            title_txt = T('folge_title_ersetzt')
        else:
            ziel_str  = T('folge_nachzieh') if ziel == 'nachzieh' else T('folge_ablage')
            title_txt = T('folge_title', ziel=ziel_str)
        title = self.font_huge.render(title_txt, True, TEXT_LIGHT)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, 60))

        gap         = 40
        panel_w     = (WIDTH - gap * (n + 1)) // n
        panel_h     = HEIGHT - 180
        panel_top   = 130
        panel_rects = []

        for i, key in enumerate(keys):
            px = gap + i * (panel_w + gap)
            py = panel_top

            panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            panel_surf.fill((35, 30, 45, 220))
            self.screen.blit(panel_surf, (px, py))
            pygame.draw.rect(self.screen, (140, 180, 140),
                             (px, py, panel_w, panel_h), 2, border_radius=10)

            try:
                c  = make_insert_card(key)
                cw = min(CARD_W, panel_w - 20)
                ch = int(cw * CARD_H / CARD_W)
                cx = px + (panel_w - cw) // 2
                cy = py + 50 + (panel_h - 70 - ch) // 2
                self.draw_card(c, cx, cy, w=cw, h=ch)
            except Exception:
                empty = self.font_label.render(T('folge_unknown'), True, TEXT_DIM)
                self.screen.blit(empty, (px + panel_w // 2 - empty.get_width() // 2, py + 60))

            mx, my = pygame.mouse.get_pos()
            prect = pygame.Rect(px, py, panel_w, panel_h)
            if prect.collidepoint(mx, my):
                hl = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
                hl.fill((255, 255, 255, 18))
                self.screen.blit(hl, (px, py))

            panel_rects.append(prect)

        instr = self.font_label.render(T('folge_instr'), True, TEXT_DIM)
        self.screen.blit(instr, ((WIDTH - instr.get_width()) // 2, HEIGHT - 36))
        self._end_overlay_hovers()
        return panel_rects

    # ── Projektionskette (Karten-Hover-Vorausschau) ──────────────────────────
    #
    # Hovert die Maus über einen Kartennamen AUF einer Karte, wird die genannte
    # Karte neu aufgebaut und direkt an die Trägerkarte angelegt – bündig am
    # rechten Rand, ohne Lücke. Eine so entstandene Karte heißt PROJEKTION, der
    # Verbund aus realer Grundkarte + Projektionen heißt KETTE.
    #
    #   • Projektionen sind selbst wieder hoverbar → Ketten setzen sich fort.
    #   • Die Kette bleibt stehen, solange der Cursor irgendeine Karte der Kette
    #     berührt; verlässt er sie, verschwindet sie ganz.
    #   • Ein Name in Tiefe d erzeugt die Projektion mit Listenindex d. Ist dort
    #     schon dieselbe Karte, bleibt alles stehen; ist es eine andere,
    #     kollabiert die Kette ab dieser Stelle und die neue Karte wird angehängt.
    #   • Richtung: nach rechts – außer die Grundkarte liegt so weit rechts, dass
    #     dort keine CHAIN_MIN_FIT weiteren Karten mehr Platz hätten. Dann läuft
    #     die ganze Kette nach links.

    CHAIN_MIN_FIT = 4              # so viele Projektionen müssen in die Richtung passen
    # Der Rand der Vorschau pulsiert ROT – im selben Takt wie die Wolkenschwaden
    # über gesperrten Charakteren (_CS_GLOW_PERIOD). Das ist die Ansage „das hier
    # liegt gar nicht auf dem Brett": eine Projektion sieht sonst aus wie eine
    # echte Karte, und wer sie anklickt, trifft die verdeckte Karte darunter.
    CHAIN_GLOW_PERIOD = 2.5        # Sekunden pro Puls (= _CS_GLOW_PERIOD)

    def _chain_border_color(self):
        """(r, g, b, a) des pulsierenden Vorschaurands. Zeitquelle sind die
        pygame-Ticks – die Kette hält keinen eigenen Zähler."""
        f = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 1000.0
                                 * 2 * math.pi / self.CHAIN_GLOW_PERIOD)
        return (int(170 + 85 * f), int(20 + 55 * f), int(20 + 55 * f),
                int(180 + 75 * f))

    def _draw_chain_border(self, rect, width):
        """Pulsierenden Rand mit Alpha zeichnen (draw.rect kann kein Alpha)."""
        surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(surf, self._chain_border_color(),
                         pygame.Rect(0, 0, rect.w, rect.h), width,
                         border_radius=8)
        self.screen.blit(surf, (rect.x, rect.y))

    def _reset_chain(self):
        self._chain        = []    # [{'key','rect','refs','flags'}] – die Projektionen
        self._chain_base   = None  # Rect der realen Grundkarte
        self._chain_dir    = 1     # +1 = nach rechts, -1 = nach links
        self._chain_strict = False # True = Kette hängt am Text, nicht an der Karte

    def click_hits_projection(self, mx, my):
        """True, wenn der Klick auf einer Projektion landet (nicht auf der
        realen Grundkarte). Der Aufrufer verwirft ihn dann: sonst würde man
        die verdeckte Brettkarte darunter anklicken. Die Kette fällt dabei."""
        if any(p['rect'] and p['rect'].collidepoint(mx, my) for p in self._chain):
            self._reset_chain()
            return True
        return False

    def _chain_hit(self, mx, my):
        """Sucht den Kartennamen unter der Maus. Gibt (tiefe, key, grund_rect,
        auf_kette, streng) zurück; tiefe 0 = Name auf einer realen Brettkarte,
        n>0 = Name auf der n-ten Projektion. `auf_kette` sagt, ob der Cursor
        überhaupt eine Karte der aktuellen Kette berührt; `streng` gilt nur für
        Tiefe 0 und meldet, ob der getroffene Verweis ein strenger ist."""
        # Projektionen liegen über dem Brett → zuerst prüfen.
        for depth, proj in enumerate(self._chain, start=1):
            if proj['rect'].collidepoint(mx, my):
                for r, k, _o, _s in proj['refs']:
                    if r.collidepoint(mx, my):
                        return depth, k, self._chain_base, True, False
                return None, None, None, True, False
        # Streng gestartete Ketten hängen NICHT an der Grundkarte: sobald der
        # Zeiger den Text verlässt, ist die Vorschau weg.
        on_chain = (self._chain_base is not None
                    and not self._chain_strict
                    and self._chain_base.collidepoint(mx, my))
        for r, k, owner, streng in self._card_ref_rects:
            if r.collidepoint(mx, my):
                return 0, k, owner, on_chain, streng
        return None, None, None, on_chain, False

    def draw_card_hover_preview(self):
        """Zeichnet die Projektionskette (s. Beschreibung oben). Greift auf
        normal offen liegenden Karten UND auf Auswahl-Overlay-Karten."""
        # Maus → logische Bildschirmkoordinaten (wie draw_flag_tooltips).
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)

        # Lebt die Grundkarte noch? Sie muss in diesem Frame unverändert an
        # derselben Stelle liegen (sonst hat sich Brett oder Overlay gewechselt).
        if self._chain_base is not None:
            if not any(self._chain_base.contains(r) for r, _k, _o, _s in self._card_ref_rects):
                self._reset_chain()

        depth, key, base, on_chain, streng = self._chain_hit(mx, my)

        if key is not None:
            if depth == 0 and base != self._chain_base:
                # Anderer Ausgangspunkt → alte Kette fallen lassen, neue beginnen.
                self._reset_chain()
                self._chain_base = base
                self._chain_dir  = (1 if base.right + self.CHAIN_MIN_FIT * CARD_W <= WIDTH
                                    else -1)
            if depth == 0:
                # Zwei Verweise derselben Grundkarte können sich in der Strenge
                # unterscheiden (Wahlkarte: beide Titel streng; Wechselpfeil auf
                # einer Karte, deren Effektzeile daneben lose Verweise trägt).
                self._chain_strict = streng
            if len(self._chain) > depth and self._chain[depth]['key'] == key:
                pass                       # schon projiziert – Kette bleibt stehen
            else:
                del self._chain[depth:]    # kollabiert ab hier …
                self._chain.append({'key': key, 'rect': None,
                                    'refs': [], 'flags': []})
        elif not on_chain:
            self._reset_chain()

        if not self._chain:
            return

        # ── Positionen: bündig an der Grundkarte, dicht an dicht ──────────────
        base = self._chain_base
        keep = 0
        for i, proj in enumerate(self._chain):
            x = (base.right + i * CARD_W if self._chain_dir > 0
                 else base.left - (i + 1) * CARD_W)
            if x < 0 or x + CARD_W > WIDTH:
                break                      # kein Platz mehr → Kette endet hier
            proj['rect'] = pygame.Rect(x, base.top, CARD_W, CARD_H)
            keep = i + 1
        del self._chain[keep:]
        if not self._chain:
            return

        # ── Zeichnen ─────────────────────────────────────────────────────────
        # Projektionen dürfen die Hover-Rects des Bretts nicht verfälschen: ihre
        # eigenen Refs UND Flag-Rects werden separat je Projektion gesammelt
        # (die Flags brauchen sie für ihre eigenen Tooltips, s. unten).
        saved_flag = self._flag_tag_rects
        saved_ref  = self._card_ref_rects
        saved_cur  = self._cur_card_rect

        union = self._chain[0]['rect'].unionall([p['rect'] for p in self._chain[1:]])
        shadow = pygame.Surface((union.w + 16, union.h + 16), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 170))
        self.screen.blit(shadow, (union.x - 8, union.y - 8))

        drawn = 0
        for proj in self._chain:
            card = make_preview_card(proj['key'])
            if card is None:
                break                      # unbekannter Key → Kette endet hier
            r = proj['rect']
            self._flag_tag_rects = []
            self._card_ref_rects = []
            self.draw_card(card, r.x, r.y, pulse_lift=0)
            proj['refs']  = list(self._card_ref_rects)
            proj['flags'] = list(self._flag_tag_rects)
            self._draw_chain_border(r, 2)
            drawn += 1
        del self._chain[drawn:]
        if self._chain:
            union = self._chain[0]['rect'].unionall([p['rect'] for p in self._chain[1:]])
            self._draw_chain_border(union, 3)

        self._flag_tag_rects = saved_flag
        self._card_ref_rects = saved_ref
        self._cur_card_rect  = saved_cur

        # Tooltips der Projektionen ganz zum Schluss: sie gehören über die
        # fertige Kette, und die Brett-Tooltips laufen schon vor ihr.
        self.draw_flag_tooltips(
            rects=[t for p in self._chain for t in p['flags']],
            cardrefs=[t for p in self._chain for t in p['refs']])

    def _begin_overlay_hovers(self):
        """Vor dem Zeichnen von Auswahl-Overlay-Karten: die Hover-Rects des
        (verdeckten) Hauptbretts verwerfen, damit nur die Overlay-Karten
        hovern."""
        self._flag_tag_rects = []
        self._card_ref_rects = []

    def _end_overlay_hovers(self):
        """Nach dem Zeichnen der Overlay-Karten: dieselben Hover-Mechaniken wie
        in normalen Slots – Flags/Symbole/Ressourcen-Tooltips + Projektionskette
        für referenzierte Kartennamen."""
        self.draw_flag_tooltips()
        self.draw_card_hover_preview()

    # ── Flying resources ─────────────────────────────────────────────────────

    def draw_flying_resources(self, gs):
        for fa in gs.flying_resources:
            t     = _ease_out(fa['t'])
            x     = int(fa['sx'] + (fa['tx'] - fa['sx']) * t)
            y     = int(fa['sy'] + (fa['ty'] - fa['sy']) * t)
            r     = max(6, int(RES_R * 1.5 * (1 - fa['t'] * 0.4)))
            alpha = max(0, int(255 * (1 - fa['t'] ** 2)))
            col   = RESOURCE_COLORS.get(fa['res'], (200, 200, 200))
            surf  = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*col, alpha), (r + 1, r + 1), r)
            self.screen.blit(surf, (x - r - 1, y - r - 1))

    # ── Abreise-Panel ────────────────────────────────────────────────────────

    def draw_abreise_panel(self, gs):
        """Zeichnet Abreise-Schaltfläche + Score. Gibt (btn_rect, is_abreisen) zurück."""
        if getattr(gs, 'tutorial_hide_abreise', False):
            self.abreise_btn_rect = None
            return None, False
        mode = gs.abreise_mode
        reliquie = gs.resources.get('reliquie', 0)

        # Schaltfläche nur anzeigen wenn relevant: zum Vorbereiten müssen
        # mind. 1 Geld, 1 Vorrat und 1 Reliquie da sein.
        show = (mode is not None) or gs.can_start_abreise()
        if not show:
            self.abreise_btn_rect = None
            return None, False

        bx, by, bw, bh = ABREISE_BTN_X, ABREISE_BTN_Y, ABREISE_BTN_W, ABREISE_BTN_H
        btn_rect = pygame.Rect(bx, by, bw, bh)

        if mode is None:
            col_bg     = (200, 200, 200)
            col_border = (160, 160, 160)
            label      = T('abreise_prepare')
            is_abreisen = False
        elif mode == 'packing':
            col_bg     = (45, 110, 185)
            col_border = (90, 165, 245)
            label      = T('abreise_packing')
            is_abreisen = False
        elif mode == 'ready':
            col_bg     = (40, 160, 60)
            col_border = (80, 230, 110)
            label      = T('abreise_ready')
            is_abreisen = False
        else:  # failed – hängt fest, gelb, nennt was fehlt
            col_bg     = (210, 170, 30)
            col_border = (255, 225, 70)
            label      = T('abreise_no_geld') if gs.abreise_fail == 'geld' else T('abreise_no_vorrat')
            is_abreisen = False

        pygame.draw.rect(self.screen, col_bg, btn_rect, border_radius=10)
        pygame.draw.rect(self.screen, col_border, btn_rect, 2, border_radius=10)
        dark_text = mode is None or mode == 'failed'
        txt = self.font_label.render(label, True, TEXT_DARK if dark_text else TEXT_LIGHT)
        self.screen.blit(txt, (bx + (bw - txt.get_width()) // 2,
                               by + (bh - txt.get_height()) // 2))

        if mode in ('packing', 'ready', 'failed'):
            score_txt = self.font_big.render(T('abreise_score', n=gs.abreise_score), True, TEXT_LIGHT)
            sx = bx + bw + 18
            self.screen.blit(score_txt, (sx, by + (bh - score_txt.get_height()) // 2))
            # Zeiger-Dreieck nur im aktiven Packen (blau) / Warten (gelb),
            # unter Knopf + Score platziert (kollidiert sonst mit Hinweis)
            if mode in ('packing', 'failed'):
                self._draw_pack_triangle(gs.abreise_step,
                                         bx + bw // 2,
                                         by + bh + 45)

        self.abreise_btn_rect = btn_rect
        return btn_rect, is_abreisen

    # ── Aktionsknöpfe: Leertaste und Enter zum Anklicken ─────────────────────

    def action_button_rects(self):
        """(space_rect, enter_rect) – ohne zu zeichnen, für die Klickprüfung."""
        return (pygame.Rect(ACTION_BTN_X, ACTION_BTN_Y,
                            ACTION_BTN_W, ACTION_BTN_H),
                pygame.Rect(ACTION_BTN_X + ACTION_BTN_W + ACTION_BTN_GAP,
                            ACTION_BTN_Y, ACTION_BTN_W, ACTION_BTN_H))

    def draw_action_buttons(self):
        """Die beiden Knöpfe, die nichts weiter tun, als ihre Taste zu senden.
        Sie sind bewusst KEINE eigene Spiellogik – der Klick landet als
        KEYDOWN in derselben Schleife wie die echte Taste (s. kulturspiel)."""
        for rect, key in zip(self.action_button_rects(),
                             ('action_btn_commit', 'action_btn_round')):
            hov = rect.collidepoint(*self.mouse) if self.mouse else False
            bg  = (92, 87, 110) if hov else (65, 60, 78)
            brd = (155, 145, 178) if hov else (100, 90, 112)
            pygame.draw.rect(self.screen, bg,  rect, border_radius=6)
            pygame.draw.rect(self.screen, brd, rect, 1, border_radius=6)
            txt = self.font_small.render(T(key), True, TEXT_LIGHT)
            self.screen.blit(txt, (rect.centerx - txt.get_width() // 2,
                                   rect.centery - txt.get_height() // 2))

    def _draw_pack_triangle(self, step, cx, cy):
        """Drei Mini-Ressourcen als kleines Dreieck: Geld links,
        Vorrat oben-rechts, Reliquie unten-rechts. Worauf der Zeiger
        gerade zeigt (= wird beim nächsten Space eingepackt), wird größer
        gezeichnet. Verschwindet im grünen 'ready'-Modus."""
        layout = (
            ('geld',     cx - 24, cy),
            ('vorrat',   cx + 20, cy - 22),
            ('reliquie', cx + 20, cy + 22),
        )
        for i, (res, x, y) in enumerate(layout):
            self.draw_circle_resource(res, x, y, radius=20 if i == step else 12)

    def _draw_fat_arrow(self, ax, ay, col=(245, 180, 60)):
        """Dicker Pfeil nach rechts, zentriert um (ax, ay). Gibt Breite zurück."""
        L, sh_h, head_w, head_h = 96, 26, 50, 64
        x0 = ax - L // 2
        x1 = ax + L // 2
        pygame.draw.rect(self.screen, col,
                         (x0, ay - sh_h // 2, (x1 - x0) - head_w, sh_h))
        pygame.draw.polygon(self.screen, col,
                            [(x1 - head_w, ay - head_h // 2),
                             (x1 - head_w, ay + head_h // 2),
                             (x1, ay)])
        return L

    def _draw_danger_cluster(self, card, cx, top_y, count):
        """Bis zu 7 gefächerte Gefahrkarten (count). Ab 8 nur EINE Karte +
        dickes ×N rechts daneben. Gibt die Cluster-Breite zurück."""
        count = max(1, count)
        if count >= 8:
            num     = self.font_huge.render(f"×{count}", True, (255, 225, 225))
            gap     = 16
            total_w = CARD_W + gap + num.get_width()
            x0      = cx - total_w // 2
            self.draw_card(card, x0, top_y, highlight_danger=True)
            self.screen.blit(num, (x0 + CARD_W + gap,
                                   top_y + CARD_H // 2 - num.get_height() // 2))
            return total_w
        off     = 34
        total_w = CARD_W + (count - 1) * off
        x0      = cx - total_w // 2
        for i in range(count):
            self.draw_card(card, x0 + i * off, top_y, highlight_danger=True)
        return total_w

    def draw_all_unlocked_popup(self):
        """Einmaliges 'Alle Charaktere freigeschaltet'-Popup. Gibt Weiter-Rect zurück."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))

        # Kampagnenspezifische Glückwunsch-Zeilen: Samhain (Original) bezwungen
        # bzw. Beltane geschafft mit Hinweis auf das unerbittliche Original.
        # Samhain bekommt eine dritte Zeile: die eigentliche Kür ist die geglückte
        # Flucht mit dem Gefallenen Engel. Beltane bleibt bewusst, wie es war –
        # dort wartet ja noch das Original.
        mode = difficulty.get()
        absaetze = [T(f'all_unlocked_{mode}_line1'), "",
                    T(f'all_unlocked_{mode}_line2')]
        if mode == 'samhain':
            absaetze += ["", T('all_unlocked_samhain_line3')]

        # Umbruch VOR der Geometrie: die Kiste wächst mit dem Text (auch mit den
        # längeren EN/ES-Fassungen), statt ihn unten abzuschneiden.
        box_w  = 680
        line_h = self.font_big.get_height() + 6
        lines  = []
        for absatz in absaetze:
            if not absatz:
                lines.append("")
            else:
                lines += self._wrap_text(absatz, self.font_big, box_w - 60,
                                         max_lines=4)
        text_h = sum(10 if not ln else line_h for ln in lines)
        # 105 = Titelblock darüber, 125 = Abstand + Knopf + Rand darunter.
        box_h = max(300, 105 + text_h + 125)
        box_x = (WIDTH - box_w) // 2
        box_y = (HEIGHT - box_h) // 2
        box_rect = pygame.Rect(box_x, box_y, box_w, box_h)
        pygame.draw.rect(self.screen, (35, 28, 15), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 160, 60), box_rect, 2, border_radius=12)

        title = self.font_huge.render(T('all_unlocked_title'), True, (230, 195, 80))
        self.screen.blit(title, (box_rect.centerx - title.get_width() // 2, box_y + 24))

        ty = box_y + 105
        for line in lines:
            if not line:
                ty += 10
                continue
            surf = self.font_big.render(line, True, (225, 210, 170))
            self.screen.blit(surf, (box_rect.centerx - surf.get_width() // 2, ty))
            ty += line_h

        btn_w, btn_h = 140, 44
        btn_rect = pygame.Rect(box_rect.centerx - btn_w // 2,
                               box_y + box_h - btn_h - 20, btn_w, btn_h)
        pygame.draw.rect(self.screen, (70, 55, 20), btn_rect, border_radius=8)
        pygame.draw.rect(self.screen, (200, 160, 60), btn_rect, 2, border_radius=8)
        btn_surf = self.font_big.render(T('continue'), True, (230, 210, 150))
        self.screen.blit(btn_surf, (btn_rect.centerx - btn_surf.get_width() // 2,
                                    btn_rect.centery - btn_surf.get_height() // 2))
        return btn_rect

    def draw_abreise_warning_overlay(self, gs):
        """Flavor-Popup wenn die Abreise-Karte gespawnt wird. Gibt Weiter-Rect zurück."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        box_w, box_h = 680, 280
        box_x = (WIDTH - box_w) // 2
        box_y = (HEIGHT - box_h) // 2
        box_rect = pygame.Rect(box_x, box_y, box_w, box_h)
        pygame.draw.rect(self.screen, (40, 30, 50), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, (170, 130, 200), box_rect, 2, border_radius=12)

        title = self.font_huge.render(T('abreise_warning_title'), True, (210, 180, 230))
        self.screen.blit(title, (box_rect.centerx - title.get_width() // 2, box_y + 28))

        text = TCard(gs.abreise_warning_popup or "")
        ty = box_y + 100
        for line in text.split('\n'):
            if not line.strip():
                ty += 12
                continue
            surf = self.font_big.render(line, True, (220, 210, 230))
            self.screen.blit(surf, (box_rect.centerx - surf.get_width() // 2, ty))
            ty += surf.get_height() + 6

        btn_w, btn_h = 140, 44
        btn_rect = pygame.Rect(box_rect.centerx - btn_w // 2,
                               box_y + box_h - btn_h - 20, btn_w, btn_h)
        pygame.draw.rect(self.screen, (80, 60, 100), btn_rect, border_radius=8)
        pygame.draw.rect(self.screen, (180, 140, 220), btn_rect, 2, border_radius=8)
        btn_surf = self.font_big.render(T('continue'), True, (230, 220, 240))
        self.screen.blit(btn_surf, (btn_rect.centerx - btn_surf.get_width() // 2,
                                    btn_rect.centery - btn_surf.get_height() // 2))
        return btn_rect

    def draw_kultist_announcement_overlay(self, gs):
        """Zeigt das Kultisten-Flucht-Popup nach dem Mischen. Gibt den Weiter-Rect zurück."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        box_w, box_h = 600, 260
        box_x = (WIDTH - box_w) // 2
        box_y = (HEIGHT - box_h) // 2
        box_rect = pygame.Rect(box_x, box_y, box_w, box_h)
        pygame.draw.rect(self.screen, (50, 30, 20), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, (180, 100, 60), box_rect, 2, border_radius=12)

        title = self.font_huge.render(T('kultist_title'), True, (230, 140, 60))
        self.screen.blit(title, (box_rect.centerx - title.get_width() // 2,
                                 box_y + 24))

        lines = [
            T('kultist_line1'),
            T('kultist_line2'),
            T('kultist_line3'),
        ]
        ty = box_y + 82
        for line in lines:
            surf = self.font_small.render(line, True, (220, 200, 180))
            self.screen.blit(surf, (box_rect.centerx - surf.get_width() // 2, ty))
            ty += surf.get_height() + 4

        btn_w, btn_h = 140, 40
        btn_rect = pygame.Rect(box_rect.centerx - btn_w // 2,
                               box_y + box_h - btn_h - 18, btn_w, btn_h)
        pygame.draw.rect(self.screen, (80, 60, 40), btn_rect, border_radius=8)
        pygame.draw.rect(self.screen, (180, 120, 60), btn_rect, 2, border_radius=8)
        btn_surf = self.font_big.render(T('continue'), True, (230, 210, 180))
        self.screen.blit(btn_surf, (btn_rect.centerx - btn_surf.get_width() // 2,
                                    btn_rect.centery - btn_surf.get_height() // 2))
        return btn_rect

    def draw_danger_announcement_overlay(self, gs):
        """Zeigt die neue/eskalierte Gefahr. Bei Verstärkung: alte Gefahr mit
        damaliger Anzahl → dicker Pfeil → neue Karten mit neuer Anzahl.
        Gibt den Weiter-Rect zurück."""
        ann = gs.danger_announcement
        if ann is None:
            return None

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        old_lv    = ann['old_level']
        new_lv    = ann['new_level']
        card      = ann['card']
        old_card  = ann.get('old_card', card)
        old_count = ann.get('old_count', 1)
        new_count = ann.get('new_count', 1)
        # Richtung explizit aus der Ankündigung (am Max kann old_lv==new_lv sein,
        # während sich nur die Anzahl ändert – dann reicht ein Level-Vergleich nicht).
        direction = ann.get('dir') or ('down' if new_lv < old_lv else 'up')

        if direction == 'down':
            title_text = T('danger_banned') if new_count == 0 else T('danger_weakened')
            title_col  = (90, 200, 110)
        elif old_lv == 0:
            title_text, title_col = T('danger_new'), (230, 80, 80)
        else:
            title_text, title_col = T('danger_intensified'), (230, 140, 50)

        card_y = HEIGHT // 2 - CARD_H // 2 + 20

        title = self.font_huge.render(title_text, True, title_col)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2,
                                 card_y - 120))
        if old_lv != new_lv:
            level_text = T('danger_level_change', old=old_lv, new=new_lv)
        elif old_count != new_count:
            level_text = T('danger_count_change', lv=new_lv, old=old_count, new=new_count)
        else:
            level_text = T('danger_level_max', lv=new_lv)
        level_surf = self.font_big.render(level_text, True, (240, 200, 200))
        self.screen.blit(level_surf, ((WIDTH - level_surf.get_width()) // 2,
                                      card_y - 64))

        # Nur Karten im Overlay sollen hoverbar sein – Rects aus Spielfeld leeren.
        self._flag_tag_rects = []
        self._card_ref_rects = []

        # Einheitlich (Upgrade / Downgrade / Set / Bannen):
        # [alte Karten ×count] → dicker Pfeil → [neue Karten ×count].
        # Leere Seite (count 0) reserviert Platz, damit der Pfeil mittig bleibt.
        mid_y = card_y + CARD_H // 2

        def cluster_w(cnt):
            if max(1, cnt) >= 8:
                n = self.font_huge.render(f"×{cnt}", True, (0, 0, 0))
                return CARD_W + 16 + n.get_width()
            return CARD_W + (max(1, cnt) - 1) * 34

        ow      = cluster_w(old_count) if old_count > 0 else CARD_W
        nw      = cluster_w(new_count) if new_count > 0 else CARD_W
        arrow_w = 96
        gap     = 50
        total   = ow + gap + arrow_w + gap + nw
        sx      = (WIDTH - total) // 2

        if old_count > 0:
            self._draw_danger_cluster(old_card, sx + ow // 2, card_y, old_count)
        self._draw_fat_arrow(sx + ow + gap + arrow_w // 2, mid_y)
        if new_count > 0:
            self._draw_danger_cluster(card,
                                      sx + ow + gap + arrow_w + gap + nw // 2,
                                      card_y, new_count)

        # Hover-Tooltips über dem Overlay zeichnen (nur für Overlay-Karten)
        self.draw_flag_tooltips()
        self.draw_card_hover_preview()

        btn_w, btn_h = 160, 44
        btn_x = WIDTH // 2 - btn_w // 2
        btn_y = card_y + CARD_H + 24
        btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
        pygame.draw.rect(self.screen, (80, 80, 80), btn_rect, border_radius=8)
        pygame.draw.rect(self.screen, (160, 160, 160), btn_rect, 2, border_radius=8)
        btn_surf = self.font_big.render(T('continue'), True, (230, 230, 230))
        self.screen.blit(btn_surf, (btn_rect.centerx - btn_surf.get_width() // 2,
                                    btn_rect.centery - btn_surf.get_height() // 2))
        return btn_rect

    def draw_abreise_confirm_overlay(self, gs):
        """Bestätigungsdialog für Abreise-Start oder Abreise-Ende. Gibt (ok_rect, cancel_rect) zurück."""
        if gs.abreise_confirm is None:
            return None, None
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        if gs.abreise_confirm == 'start':
            title = T('abreise_confirm_start_title')
            desc  = [
                T('abreise_confirm_start_desc1'),
                T('abreise_confirm_start_desc2'),
                T('abreise_confirm_start_desc3'),
                T('abreise_confirm_start_desc4'),
            ]
        else:
            title = T('abreise_confirm_end_title', n=gs.abreise_score)
            desc  = [T('abreise_confirm_end_desc')]

        line_h = self.font_label.get_height() + 4
        pw     = 560
        ph     = 62 + len(desc) * line_h + 30 + 70
        px = (WIDTH  - pw) // 2
        py = (HEIGHT - ph) // 2

        pygame.draw.rect(self.screen, (55, 48, 68), (px, py, pw, ph), border_radius=12)
        pygame.draw.rect(self.screen, (130, 115, 160), (px, py, pw, ph), 2, border_radius=12)

        t = self.font_big.render(title, True, TEXT_LIGHT)
        self.screen.blit(t, (px + (pw - t.get_width()) // 2, py + 22))
        for i, line in enumerate(desc):
            d = self.font_label.render(line, True, TEXT_DIM)
            self.screen.blit(d, (px + (pw - d.get_width()) // 2,
                                 py + 62 + i * line_h))

        btn_y    = py + ph - 70
        ok_r     = pygame.Rect(px + 40,       btn_y, 190, 50)
        cancel_r = pygame.Rect(px + pw - 230, btn_y, 190, 50)

        pygame.draw.rect(self.screen, (50, 150, 70),  ok_r,     border_radius=10)
        pygame.draw.rect(self.screen, (100, 220, 120), ok_r, 2,  border_radius=10)
        pygame.draw.rect(self.screen, (130, 40, 40),  cancel_r, border_radius=10)
        pygame.draw.rect(self.screen, (220, 80, 80),  cancel_r, 2, border_radius=10)

        ok_txt = self.font_big.render(T('confirm'), True, TEXT_LIGHT)
        cn_txt = self.font_big.render(T('cancel'),  True, TEXT_LIGHT)
        self.screen.blit(ok_txt, (ok_r.x     + (ok_r.w     - ok_txt.get_width()) // 2,
                                  ok_r.y     + (ok_r.h     - ok_txt.get_height()) // 2))
        self.screen.blit(cn_txt, (cancel_r.x + (cancel_r.w - cn_txt.get_width()) // 2,
                                  cancel_r.y + (cancel_r.h - cn_txt.get_height()) // 2))
        return ok_r, cancel_r

    def draw_win_screen(self, gs):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        msg  = self.font_huge.render(T('win_title'), True, (80, 230, 110))
        sub  = self.font_big.render(T('win_sub', n=gs.win_score), True, (180, 255, 200))
        hint = self.font_label.render(T('win_hint'), True, TEXT_DIM)
        self.screen.blit(msg,  ((WIDTH - msg.get_width())  // 2, HEIGHT // 2 - 70))
        self.screen.blit(sub,  ((WIDTH - sub.get_width())  // 2, HEIGHT // 2 + 10))
        self.screen.blit(hint, ((WIDTH - hint.get_width()) // 2, HEIGHT // 2 + 60))

    # ── Erleuchtung-Prompt ────────────────────────────────────────────────────

    def draw_erleuchtung_prompt(self, gs):
        if gs.pending_erleuchtung_discard is None:
            return
        surf = pygame.Surface((WIDTH, 50), pygame.SRCALPHA)
        surf.fill((20, 100, 50, 200))
        self.screen.blit(surf, (0, HEIGHT - 50))
        msg = self.font_big.render(T('prompt_erleuchtung'), True, (180, 255, 200))
        self.screen.blit(msg, ((WIDTH - msg.get_width()) // 2, HEIGHT - 40))

    def draw_card_target_prompt(self, gs):
        # Lange-Hand-Modus: eigener Prompt
        if getattr(gs, 'lange_hand_mode', False):
            surf = pygame.Surface((WIDTH, 50), pygame.SRCALPHA)
            surf.fill((80, 50, 130, 200))
            self.screen.blit(surf, (0, HEIGHT - 50))
            msg_text = T('prompt_lange_hand')
            msg = self.font_big.render(msg_text, True, (240, 210, 255))
            self.screen.blit(msg, ((WIDTH - msg.get_width()) // 2, HEIGHT - 40))
            # Lila Rahmen um wählbare Karten (ausgegraut = schon rabatt_50)
            for sp in gs.slots:
                if sp is None or sp.face_down:
                    continue
                card = sp.card
                if (card.card_type == CT_OPTION
                        and not getattr(card, 'passiv', False)
                        and not getattr(card, 'divine_option', False)):
                    if getattr(card, 'rabatt_50', False):
                        pygame.draw.rect(self.screen, (100, 100, 100),
                                         (int(sp.x) - 3, int(sp.y) - 3, CARD_W + 6, CARD_H + 6),
                                         3, border_radius=8)
                    else:
                        pygame.draw.rect(self.screen, (200, 170, 255),
                                         (int(sp.x) - 3, int(sp.y) - 3, CARD_W + 6, CARD_H + 6),
                                         3, border_radius=8)
            return
        if gs.pending_card_target is None:
            return
        mode = gs.pending_card_target.get('mode')
        if mode == 'boost':
            amt = gs.pending_card_target.get('amount', 1)
            msg_text = T('prompt_boost', n=amt)
        elif mode in ('egbert_rabatt', 'wiederverwertung_rabatt'):
            msg_text = T('prompt_rabatt_vergabe')
        elif mode == 'flip_buy':
            msg_text = T('prompt_flip_buy')
        else:
            msg_text = T('prompt_tauschen')
        surf = pygame.Surface((WIDTH, 50), pygame.SRCALPHA)
        surf.fill((110, 90, 20, 200))
        self.screen.blit(surf, (0, HEIGHT - 50))
        msg = self.font_big.render(msg_text, True, (255, 235, 170))
        self.screen.blit(msg, ((WIDTH - msg.get_width()) // 2, HEIGHT - 40))

    # ── Steuerungshinweise ────────────────────────────────────────────────────

    def draw_controls_hint(self):
        right_edge = WIDTH - 10
        y  = LOWER_ROW_Y + CARD_H + 28
        lines = [
            (T('ctrl_header'),       TEXT_LIGHT),
            (T('ctrl_space'),        TEXT_DIM),
            (T('ctrl_enter'),        TEXT_DIM),
            (T('ctrl_esc'),          TEXT_DIM),
            (T('ctrl_r'),            TEXT_DIM),
            ("",                     TEXT_DIM),
            (T('ctrl_pile_header'),  TEXT_LIGHT),
            (T('ctrl_pile_kultist'), TEXT_DIM),
            (T('ctrl_pile_kontakt'), TEXT_DIM),
        ]
        lh = 16
        for i, (text, col) in enumerate(lines):
            if text:
                s = self.font_tiny.render(text, True, col)
                self.screen.blit(s, (right_edge - s.get_width(), y + i * lh))

    # ── Row connector ─────────────────────────────────────────────────────────

    def _draw_row_connector(self):
        mid_x = SLOT_X[5] + CARD_W // 2
        top_y = UPPER_ROW_Y + CARD_H
        bot_y = LOWER_ROW_Y
        color = (90, 80, 110)
        # Gap ist jetzt nur 20px, also sehr kleine Verbindung
        if bot_y - top_y > 4:
            pygame.draw.line(self.screen, color, (mid_x, top_y + 2), (mid_x, bot_y - 2), 2)
        if bot_y - top_y > 8:
            pygame.draw.polygon(self.screen, color, [
                (mid_x,     bot_y - 2),
                (mid_x - 4, bot_y - 7),
                (mid_x + 4, bot_y - 7),
            ])

    # ── Charakterauswahl ─────────────────────────────────────────────────────

    def draw_character_select(self, characters, hover_idx,
                               per_char_best=None, global_best=0, dt=0.0):
        """Zeichnet den Charakterauswahlscreen.

        per_char_best: dict {c4har_name -> max score} – Highscore pro Charakter.
        global_best:   höchster Gesamthighscore (für Freischaltprüfung).
        dt:            Sekunden seit letztem Frame (für Wolken-Animation).
        Gibt eine Liste von (rect, idx, unlocked) zurück.
        """
        per_char_best = per_char_best or {}
        self.screen.fill(BG_COLOR)

        # Titel
        title = self.font_huge.render(T('charselect_title'), True, TEXT_LIGHT)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, 28))
        sub = self.font_label.render(T('charselect_sub'), True, TEXT_DIM)
        self.screen.blit(sub, ((WIDTH - sub.get_width()) // 2, 78))

        n         = len(characters)
        row1_n    = 4
        row2_n    = n - row1_n
        gap       = 32

        avail_w   = WIDTH - 80
        panel_w   = (avail_w - (row1_n - 1) * gap) // row1_n

        title_h   = 110
        avail_h   = HEIGHT - title_h - 60
        panel_h   = (avail_h - gap) // 2

        row1_total = row1_n * panel_w + (row1_n - 1) * gap
        row2_total = row2_n * panel_w + (row2_n - 1) * gap
        row1_x0    = (WIDTH - row1_total) // 2
        row2_x0    = (WIDTH - row2_total) // 2
        row1_y     = title_h
        row2_y     = row1_y + panel_h + gap

        # Dynamisch skalierte Fonts basierend auf Panel-Größe
        name_sz  = max(28, panel_w // 9)      # Charaktername – größer, einzigartig
        info_sz  = max(20, panel_w // 18)     # alles andere einheitlich
        hs_sz    = max(37, int(panel_w / 7 * 1.1))  # Highscore-Eckzahl – dick, prominent
        name_font = pygame.font.SysFont('arial', name_sz, bold=True)
        info_font = pygame.font.SysFont('arial', info_sz)
        hs_font   = pygame.font.SysFont('arial', hs_sz, bold=True)
        name_lh   = name_sz + 8              # Zeilenhöhe Name
        info_lh   = info_sz + 6              # Zeilenhöhe Info
        circ_r    = max(10, info_sz // 2)    # Ressourcenkreis-Radius

        rects = []
        for idx, char in enumerate(characters):
            if idx < row1_n:
                cx = row1_x0 + idx * (panel_w + gap)
                cy = row1_y
            else:
                cx = row2_x0 + (idx - row1_n) * (panel_w + gap)
                cy = row2_y

            unlock_req = difficulty.effective_unlock_req(char)
            unlocked   = global_best >= unlock_req
            hovered    = unlocked and (idx == hover_idx)
            main_res   = char.get('main_res')
            deck_prios = char.get('start_deck_prios')
            # Color: first entry of start_deck_prios if set, else main_res
            color_res  = deck_prios[0] if deck_prios else main_res
            if color_res == 'reliquie':
                bg_n, bg_h   = (105, 105, 118), (128, 128, 142)
                brd_n, brd_h = (155, 155, 178), (200, 200, 230)
                panel_fg     = TEXT_LIGHT
                panel_fg_dim = (190, 185, 200)
            elif color_res and color_res in RESOURCE_COLORS:
                base     = RESOURCE_COLORS[color_res]
                bg_n     = tuple(min(255, int(c * 0.38 + 18)) for c in base)
                bg_h     = tuple(min(255, int(c * 0.50 + 28)) for c in base)
                brd_n    = tuple(min(255, int(c * 0.65)) for c in base)
                brd_h    = base
                panel_fg     = TEXT_LIGHT
                panel_fg_dim = TEXT_DIM
            else:
                bg_n, bg_h   = (55, 48, 68), (80, 68, 100)
                brd_n, brd_h = (110, 95, 140), (200, 170, 240)
                panel_fg     = TEXT_LIGHT
                panel_fg_dim = TEXT_DIM
            bg      = bg_h  if hovered else bg_n
            border  = brd_h if hovered else brd_n
            sep_col = tuple(min(255, c + 30) for c in bg)

            rect = pygame.Rect(cx, cy, panel_w, panel_h)
            pygame.draw.rect(self.screen, bg, rect, border_radius=12)
            pygame.draw.rect(self.screen, border, rect, 3 if hovered else 1,
                             border_radius=12)

            pad   = 12
            inner = panel_w - pad * 2

            # ── Name ─────────────────────────────────────────────────────────
            name_lines = self._wrap_text(TCard(char['name']), name_font, inner, 2)
            name_block_h = len(name_lines) * name_lh + 4
            for li, ln in enumerate(name_lines):
                ns = name_font.render(ln, True, panel_fg)
                self.screen.blit(ns, (cx + (panel_w - ns.get_width()) // 2 - 10,
                                      cy + pad + li * name_lh))

            sep1_y = cy + pad + name_block_h
            pygame.draw.line(self.screen, sep_col,
                             (cx + pad, sep1_y), (cx + panel_w - pad, sep1_y), 1)

            # ── Beschreibung ─────────────────────────────────────────────────
            desc_y = sep1_y + 8
            desc_lines = self._wrap_text(TCard(char['desc']), info_font, inner, 99)
            for li, ln in enumerate(desc_lines):
                ds = info_font.render(ln, True, panel_fg_dim)
                self.screen.blit(ds, (cx + pad, desc_y + li * info_lh))
            desc_y += len(desc_lines) * info_lh + 8

            pygame.draw.line(self.screen, sep_col,
                             (cx + pad, desc_y), (cx + panel_w - pad, desc_y), 1)
            desc_y += 8

            # ── Startressourcen ───────────────────────────────────────────────
            start_res = char.get('start_res', {})
            if main_res and main_res in start_res:
                ordered_res = [(main_res, start_res[main_res])] + [
                    (r, v) for r, v in start_res.items() if r != main_res]
            else:
                ordered_res = list(start_res.items())
            for res, val in ordered_res:
                # TESTVERSION: halbierte Startressourcen anzeigen (aufgerundet)
                if config.TESTVERSION:
                    val = -(-val // 2)
                col = RESOURCE_COLORS.get(res, (180, 180, 180))
                pygame.draw.circle(self.screen, col,
                                   (cx + pad + circ_r, desc_y + info_lh // 2), circ_r)
                pygame.draw.circle(self.screen, CARD_BORDER,
                                   (cx + pad + circ_r, desc_y + info_lh // 2), circ_r, 1)
                lbl = info_font.render(
                    f"{val}× {TCard(RES_NAMES.get(res, res))}", True, panel_fg)
                self.screen.blit(lbl, (cx + pad + circ_r * 2 + 6, desc_y))
                desc_y += info_lh


            # ── Startkarten ───────────────────────────────────────────────────
            for entry in char.get('start_cards', []):
                kind = entry[0]
                if kind == 'resource':
                    res      = entry[1]
                    infinite = entry[2]
                    amount   = entry[3] if len(entry) > 3 else 1
                    # TESTVERSION: halbierte ∞-Startressourcen anzeigen (aufgerundet)
                    if config.TESTVERSION and infinite:
                        amount = -(-amount // 2)
                    prefix = (f"∞×{amount} " if infinite and amount > 1 else
                              "∞ " if infinite else "")
                    col = RESOURCE_COLORS.get(res, (180, 180, 180))
                    pygame.draw.circle(self.screen, col,
                                       (cx + pad + circ_r, desc_y + info_lh // 2), circ_r)
                    pygame.draw.circle(self.screen, CARD_BORDER,
                                       (cx + pad + circ_r, desc_y + info_lh // 2), circ_r, 1)
                    ks = info_font.render(
                        T('charitem_res_card', prefix=prefix,
                          res=TCard(RES_NAMES.get(res, res))), True, panel_fg)
                    self.screen.blit(ks, (cx + pad + circ_r * 2 + 6, desc_y))
                elif kind == 'special':
                    from carddata import SPECIAL_CARD_DATA
                    _, key = entry
                    sname = TCard(SPECIAL_CARD_DATA.get(key, {}).get('name', key))
                    ks = info_font.render(sname, True, (200, 160, 240))
                    self.screen.blit(ks, (cx + pad, desc_y))
                elif kind == 'runde_ablage':
                    _, rounds = entry
                    ks = info_font.render(
                        T('charitem_protected', n=rounds - 1),
                        True, (180, 180, 220))
                    self.screen.blit(ks, (cx + pad, desc_y))
                elif kind == 'insert':
                    from carddata import INSERT_CARD_DATA
                    _, key = entry
                    iname = TCard(INSERT_CARD_DATA.get(key, {}).get('name', key))
                    ks = info_font.render(iname, True, (200, 200, 160))
                    self.screen.blit(ks, (cx + pad, desc_y))
                elif kind == 'raecher_eternal':
                    ks = info_font.render(
                        TCard("Unerbittlicher Rächer der Götter"), True, (230, 100, 100))
                    self.screen.blit(ks, (cx + pad, desc_y))
                desc_y += info_lh

            # ── Startgefahren (unten) ─────────────────────────────────────────
            for res, lv in char.get('start_dangers', []):
                names = DANGER_BASES.get(res, ([], []))[0]
                danger_name = (TCard(names[min(lv, len(names)) - 1]) if names
                               else T('charitem_res_danger', res=TCard(RES_NAMES.get(res, res))))
                ds = info_font.render(danger_name, True, (230, 100, 100))
                self.screen.blit(ds, (cx + pad, desc_y))
                desc_y += info_lh

            rects.append((rect, idx, unlocked))

        # ── Wolken-Animation: Simulation + Render ─────────────────────────────
        card_rects = [r for r, _, _ in rects]
        # Cache für Hintergrundanimation aktualisieren
        self._cs_bg_chars      = characters
        self._cs_bg_card_rects = card_rects
        self._cs_bg_gbest      = global_best
        if dt > 0:
            self._cs_step(characters, card_rects, global_best, dt)
        cloud_punches = self._cs_render(characters, card_rects, global_best)

        # ── Nachpass: Locked-Text + Highscore-Ecke über Wolken/Overlays ───────
        pad    = 12
        v_lift = 16  # px nach oben versetzt
        for rect, idx, unlocked in rects:
            char = characters[idx]
            if not unlocked:
                req     = difficulty.effective_unlock_req(char)
                req_txt = hs_font.render(str(req), True, (240, 240, 245))
                tx = (rect.width  - req_txt.get_width())  // 2
                ty = (rect.height - req_txt.get_height()) // 2 - v_lift
                # Text auf eigene Surface rendern, dann Wolken-Punch anwenden
                punch = cloud_punches.get(idx)
                if punch is not None:
                    ts = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                    ts.blit(req_txt, (tx, ty))
                    ts.blit(punch, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
                    self.screen.blit(ts, (rect.left, rect.top))
                else:
                    self.screen.blit(req_txt, (rect.left + tx, rect.top + ty))
            else:
                best = per_char_best.get(char['name'])
                if best is not None:
                    hs_txt = hs_font.render(str(best), True, (0, 0, 0))
                    self.screen.blit(hs_txt, (
                        rect.left + rect.width - pad - hs_txt.get_width(),
                        rect.top + pad - v_lift))

        return rects

    # ── Charakterauswahl-Wolkenanimation ─────────────────────────────────────

    # Konstanten
    _CS_MAX_CLOUDS    = 1000
    _CS_SPEED         = 10.0        # px/s Wolkengeschwindigkeit
    _CS_SPAWN_BASE    = 0.2      # Wolken/s 
                                    # 0.333 × E[Fläche_alt]/E[Fläche_neu], dann −20%)
    _CS_BORDER_W      = 3           # Breite des orangenen Rands (px)
    _CS_GLOW_PERIOD   = 2.5         # Sekunden pro Glimm-Puls
    _CS_OVERLAY_COLOR = (28, 28, 32)
    _CS_OVERLAY_ALPHA = 255

    def reset_character_select_clouds(self):
        """Rufen wenn eine neue Spielsession beginnt (Spiel laden/starten, Tutorial)."""
        self._cs_clouds        = []
        self._cs_spawn_accum   = {}
        self._cs_bg_chars      = None
        self._cs_bg_card_rects = None
        self._cs_bg_gbest      = 0

    def cs_background_tick(self, dt):
        """Wolkenanimation im Hintergrund weiterrechnen (außerhalb der Charakterauswahl)."""
        if self._cs_bg_card_rects is None or self._cs_bg_chars is None:
            return
        self._cs_step(self._cs_bg_chars, self._cs_bg_card_rects, self._cs_bg_gbest, dt)

    def _ensure_cs_shapes(self):
        if self._cs_shape_defs is not None:
            return
        rng = random.Random(42)
        shapes = []
        for _ in range(100):
            n_blobs = rng.randint(5, 9)          # etwas mehr Lappen → leicht ausgefranster
            blobs = []
            for _ in range(n_blobs):
                ox = rng.uniform(-0.5, 0.5)       # Spannweite unverändert → gleiche Ausdehnung
                oy = rng.uniform(-0.5, 0.5)
                rn = rng.uniform(0.38, 0.85)      # kleinerer Mindestradius → mehr Rand-Fransen
                blobs.append((ox, oy, rn))
            shapes.append(blobs)
        self._cs_shape_defs = shapes

    def _cs_step(self, characters, card_rects, global_best, dt):
        self._ensure_cs_shapes()
        self._cs_glow_t += dt
        hs_eff = max(global_best, 1)

        # ── Spawn-Phase ───────────────────────────────────────────────────────
        for idx, char in enumerate(characters):
            req = difficulty.effective_unlock_req(char)
            if req <= 0 or global_best >= req:
                continue
            rate = self._CS_SPAWN_BASE * 0.87 ** max(0,req - hs_eff)
            self._cs_spawn_accum[idx] = self._cs_spawn_accum.get(idx, 0.0) + dt
            while self._cs_spawn_accum[idx] >= 0.1:
                self._cs_spawn_accum[idx] -= 0.1
                if (random.random() < min(rate * 0.1, 1.0)
                        and len(self._cs_clouds) < self._CS_MAX_CLOUDS):
                    self._cs_spawn_cloud(idx, card_rects[idx])

        # ── Update-Phase ──────────────────────────────────────────────────────
        survivors = []
        bw = self._CS_BORDER_W
        for c in self._cs_clouds:
            c['x'] += c['vx'] * dt
            c['y'] += c['vy'] * dt
            px, py    = c['x'], c['y']
            dest_rect = card_rects[c['dest_idx']]
            # Effektiver Radius inkl. Orangerand
            er   = c['blob_radius'] + bw
            ddx  = max(dest_rect.left - px, 0.0, px - dest_rect.right)
            ddy  = max(dest_rect.top  - py, 0.0, py - dest_rect.bottom)
            # blob_in: irgendein Pixel (inkl. Rand) liegt noch auf der Karte
            blob_in = ddx * ddx + ddy * ddy < er * er
            if c['phase'] == 'approaching':
                if blob_in:
                    c['phase'] = 'inside'
                survivors.append(c)
            else:  # 'inside'
                if not blob_in:
                    continue  # vollständig außerhalb → löschen
                survivors.append(c)
        self._cs_clouds = survivors

    def _cs_spawn_cloud(self, dest_idx, rect):
        shape_idx = random.randint(0, 99)
        blobs     = self._cs_shape_defs[shape_idx]
        # Referenzgröße für die Stufen. Kleinste & mittlere bleiben unverändert
        # (geometrische Flächenreihe Ref/3, Ref/√3); nur die größte wird um
        # 10 % Fläche reduziert (Radius × √0.9).
        ref       = max(24, int(rect.width * 0.25))
        small     = max(14, int(ref / 3 ** 0.5))      # Fläche = Referenz / 3
        medium    = max(18, int(ref / 3 ** 0.25))     # Fläche = Referenz / √3
        large     = max(23, int(ref * 0.9 ** 0.5))    # größte Blase: Fläche −10 %
        size_px   = random.choice((small, medium, large))

        # Weiteste Ausdehnung des Blobs vom Wolkenmittelpunkt aus
        blob_radius = max(
            math.sqrt(ox * ox + oy * oy) * size_px + rn * size_px
            for ox, oy, rn in blobs
        )

        cx = float(rect.centerx)
        cy = float(rect.centery)

        # Zufällige Auswurfsrichtung
        angle_out = random.uniform(0, 2 * math.pi)
        dx = math.cos(angle_out)
        dy = math.sin(angle_out)

        # Abstand vom Kartenmittelpunkt bis zum Kartenrand in Richtung (dx, dy)
        t_cands = []
        if abs(dx) > 1e-9:
            t_cands.append((rect.right - cx) / dx if dx > 0 else (rect.left - cx) / dx)
        if abs(dy) > 1e-9:
            t_cands.append((rect.bottom - cy) / dy if dy > 0 else (rect.top - cy) / dy)
        exit_t = min(t_cands)

        # Effektiver Radius = Blob-Innen + Orangerand (beide müssen außerhalb starten)
        eff_r = blob_radius + self._CS_BORDER_W
        er2   = eff_r * eff_r
        T     = exit_t
        while True:
            px_ = cx + dx * T
            py_ = cy + dy * T
            ddx_ = max(rect.left - px_, 0.0, px_ - rect.right)
            ddy_ = max(rect.top  - py_, 0.0, py_ - rect.bottom)
            if ddx_ * ddx_ + ddy_ * ddy_ >= er2:
                break
            T += 2.0
        start_x = cx + dx * T
        start_y = cy + dy * T

        # Zufälliger Zielpunkt innerhalb der Karte → Rückflugrichtung
        tx    = random.uniform(rect.left, rect.right)
        ty    = random.uniform(rect.top, rect.bottom)
        dir_x = tx - start_x
        dir_y = ty - start_y
        dist  = math.sqrt(dir_x * dir_x + dir_y * dir_y)
        if dist < 1e-6:
            dir_x, dir_y = -dx, -dy
        else:
            dir_x /= dist
            dir_y /= dist

        speed = self._CS_SPEED * random.uniform(0.8, 1.2)
        self._cs_clouds.append({
            'x':           start_x,
            'y':           start_y,
            'vx':          dir_x * speed,
            'vy':          dir_y * speed,
            'shape_idx':   shape_idx,
            'size_px':     size_px,
            'dest_idx':    dest_idx,
            'phase':       'approaching',
            'blob_radius': blob_radius,
        })

    def _cs_render(self, characters, card_rects, global_best):
        """Rendert Overlays + Wolkeneffekte. Gibt {card_idx: punch_surf} zurück
        damit der Aufrufer dieselbe Maske auf überlagernden Text anwenden kann."""
        glow_f       = 0.5 + 0.5 * math.sin(
            self._cs_glow_t * 2 * math.pi / self._CS_GLOW_PERIOD)
        orange_r     = int(200 + 55  * glow_f)
        orange_g     = int(80  + 150 * glow_f)
        orange_b     = int(0   + 100 * glow_f)
        border_alpha = int(180 + 75  * glow_f)

        # Nur 'inside'-Wolken gruppieren (approaching-Wolken sind außerhalb → unsichtbar)
        clouds_by_card = {}
        for c in self._cs_clouds:
            if c['phase'] == 'inside':
                clouds_by_card.setdefault(c['dest_idx'], []).append(c)

        punch_surfs = {}  # card_idx → punch_surf (für Textmaske im Aufrufer)

        for idx, char in enumerate(characters):
            if global_best >= difficulty.effective_unlock_req(char):
                continue

            rect = card_rects[idx]
            w, h = rect.width, rect.height

            ov = pygame.Surface((w, h), pygame.SRCALPHA)
            ov.fill(self._CS_OVERLAY_COLOR + (self._CS_OVERLAY_ALPHA,))

            card_clouds = clouds_by_card.get(idx, [])
            border_surf = None
            if card_clouds:
                bw          = self._CS_BORDER_W
                punch_surf  = pygame.Surface((w, h), pygame.SRCALPHA)
                border_surf = pygame.Surface((w, h), pygame.SRCALPHA)
                border_sub  = pygame.Surface((w, h), pygame.SRCALPHA)

                for c in card_clouds:
                    lx    = int(c['x']) - rect.left
                    ly    = int(c['y']) - rect.top
                    size  = c['size_px']
                    blobs = self._cs_shape_defs[c['shape_idx']]
                    for ox, oy, rn in blobs:
                        bx = lx + int(ox * size)
                        by = ly + int(oy * size)
                        r  = max(2, int(rn * size))
                        pygame.draw.circle(punch_surf, (0, 0, 0, 255), (bx, by), r)
                        pygame.draw.circle(border_surf,
                                           (orange_r, orange_g, orange_b, border_alpha),
                                           (bx, by), r + bw)
                        pygame.draw.circle(border_sub, (0, 0, 0, 255), (bx, by), r)

                ov.blit(punch_surf, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
                border_surf.blit(border_sub, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
                punch_surfs[idx] = punch_surf

            self.screen.blit(ov, (rect.left, rect.top))
            if border_surf is not None:
                self.screen.blit(border_surf, (rect.left, rect.top))

        return punch_surfs

    # ── Speicherslots ────────────────────────────────────────────────────────

    def _draw_storage_cost_text(self, center_x, center_y, text, txt_col):
        """Zeichnet 'text' gefolgt von einer etwas dickeren Geld-Münze, zentriert
        um (center_x, center_y) – z.B. 'Zahle 5 × ⬤' oder 'Erhalte 5 × ⬤'."""
        surf   = self.font_big.render(text, True, txt_col)
        coin_r = 16
        gap    = 10
        total_w = surf.get_width() + gap + coin_r * 2
        start_x = center_x - total_w // 2
        self.screen.blit(surf, (start_x, center_y - surf.get_height() // 2))
        coin_cx = start_x + surf.get_width() + gap + coin_r
        pygame.draw.circle(self.screen, RESOURCE_COLORS['geld'], (coin_cx, center_y), coin_r)
        pygame.draw.circle(self.screen, (80, 60, 10), (coin_cx, center_y), coin_r, 3)

    def _draw_kombi_flash(self, gs, card, x, y):
        """Roter, flackernder Rahmen über einer Kombi-Karte, deren Gruppe nur
        teilweise ausgewählt wurde (Signal: gleichzeitig auswählen)."""
        if gs.kombi_flash_t <= 0.0 or id(card) not in gs.kombi_flash_cards:
            return
        if (pygame.time.get_ticks() // 110) % 2 != 0:
            return
        pygame.draw.rect(self.screen, (235, 45, 45),
                         (x - 4, y - 4, CARD_W + 8, CARD_H + 8),
                         4, border_radius=8)

    def _draw_storage_refund_button(self, gs, si, x, y):
        """Aktiver, leerer Slot: zeichnet den 'Erhalte N × ⬤'-Knopf, der den Slot
        wieder sperrt und das Geld erstattet. Registriert seinen Rect."""
        cost = STORE_COSTS[si]
        btn_w, btn_h = CARD_W - 26, 58
        bx = x + (CARD_W - btn_w) // 2
        by = y + CARD_H // 2 - btn_h // 2
        btn = pygame.Rect(bx, by, btn_w, btn_h)
        pygame.draw.rect(self.screen, (34, 52, 42), btn, border_radius=8)
        pygame.draw.rect(self.screen, (95, 205, 115), btn, 2, border_radius=8)
        self._draw_storage_cost_text(btn.centerx, btn.centery,
                                     T('storage_refund', n=cost), (200, 240, 205))
        self.storage_refund_btn_rects.append((si, btn))

    def draw_storage_slots(self, gs):
        """Zeichnet die beiden Speicherslots und aktualisiert storage_slot_rects.

        Drei Leer-Zustände mit eigener Farbe:
          • aktiv & frei      → grün (Karte ablegbar, 'Erhalte'-Knopf)
          • inaktiv & zahlbar → gold ('Zahle …', anklicken schaltet frei)
          • inaktiv & zu teuer→ rot  ('Zahle …', nicht genug Geld)."""
        if getattr(gs, 'tutorial_hide_storage', False):
            self.storage_slot_rects = []
            self.storage_refund_btn_rects = []
            return
        self.storage_slot_rects = []
        self.storage_refund_btn_rects = []
        pending = gs.pending_storage_select

        for si in range(2):
            x   = STORE_X[si]
            y   = STORE_Y
            sp  = gs.storage_slots[si]
            cost   = STORE_COSTS[si]
            active = gs.storage_active[si]

            rect = pygame.Rect(x, y, CARD_W, CARD_H)

            if sp is None:
                if active:
                    # Aktiv & frei → grün; Karte ablegbar + 'Erhalte'-Knopf
                    pygame.draw.rect(self.screen, (40, 55, 48), rect, border_radius=6)
                    brd = (245, 210, 60) if pending == si else (95, 205, 115)
                    pygame.draw.rect(self.screen, brd, rect, 2, border_radius=6)
                    self._draw_storage_refund_button(gs, si, x, y)
                else:
                    # Inaktiv → freischaltbar (gold) vs. zu wenig Geld (rot)
                    geld_ok = gs.resources.get('geld', 0) >= cost
                    if geld_ok:
                        bg, brd, txt_col = LOCKED_SLOT_BG, (245, 210, 60), (245, 215, 90)
                    else:
                        bg, brd, txt_col = (58, 46, 50), (165, 95, 95), (205, 150, 150)
                    pygame.draw.rect(self.screen, bg, rect, border_radius=6)
                    pygame.draw.rect(self.screen, brd, rect, 2, border_radius=6)
                    self._draw_storage_cost_text(rect.centerx, rect.centery,
                                                 T('storage_pay', n=cost), txt_col)
            else:
                # Karte vorhanden
                landed = (sp.anim_t >= 1.0 and sp.anim_delay <= 0
                          and abs(sp.x - x) < 1.5 and abs(sp.y - y) < 1.5)
                if not landed:
                    pygame.draw.rect(self.screen, LOCKED_SLOT_BG, rect, border_radius=6)
                    pygame.draw.rect(self.screen, LOCKED_SLOT_BORDER, rect, 1, border_radius=6)
                order = gs.is_card_selected('storage', si)
                preview = gs.preview_after_selection()
                affordable = gs.can_pay(gs.effective_inputs(sp.card), preview, card=sp.card)
                if (getattr(sp.card, 'nutzung_rundenende', False)
                        and self._auto_commit_lethal):
                    affordable = False
                if affordable and getattr(sp.card, 'benötigt_blutmond', False):
                    affordable = gs._blutmond_visible()
                if affordable and getattr(sp.card, 'benötigt_raecher_in_ketten', False):
                    affordable = gs._raecher_in_ketten_visible()
                if affordable and sp.card.name in ('Prophet', 'Großer Seher'):
                    affordable = not gs._schließer_visible()
                if gs.polizei_block_reason(sp.card) is not None:
                    affordable = False
                if gs.ablenkung_blocked(sp.card):
                    affordable = False
                # Erleuchtung+: Speicherkarte ist ein gültiges Ablege-Ziel → grün
                # umranden (wie Nicht-Quell-Hauptslots). Schließer ausgenommen.
                if (gs.pending_erleuchtung_discard is not None
                        and gs._erleuchtung_discard_erlaubt(sp.card)):
                    pygame.draw.rect(self.screen, (60, 200, 120),
                                     (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                # Ziel-Highlight (Bewährtes Vorgehen / Rabatt): wählbare Speicher-
                # Optionen gelb umranden – wie bei Hauptslots, Ops/Rituale ausgenommen.
                # Wahlkarten nur für die Rabatt-Modi (Rabatt wird ans Kind vererbt).
                if (gs.pending_card_target is not None
                        and not getattr(sp.card, 'divine_option', False)
                        and not sp.face_down
                        and not gs._is_operation_or_ritual(sp.card)
                        and (sp.card.card_type == CT_OPTION
                             or (sp.card.card_type == CT_CHOICE
                                 and gs.pending_card_target.get('mode')
                                 in ('egbert_rabatt', 'wiederverwertung_rabatt')))):
                    pmode = gs.pending_card_target.get('mode', '')
                    brd = ((100, 100, 100)
                           if pmode in ('egbert_rabatt', 'wiederverwertung_rabatt')
                           and getattr(sp.card, 'rabatt_50', False)
                           else (245, 210, 70))
                    pygame.draw.rect(self.screen, brd,
                                     (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                # Karenz-Karte: gewählt, aber noch ohne Auswahl-Optik (s.
                # gamestate.auto_commit_pending_on).
                self.draw_sprite(sp, affordable=affordable,
                                 selected_order=(0 if gs.auto_commit_pending_on('storage', si)
                                                 else order))
                self._draw_kombi_flash(gs, sp.card, x, y)

            lbl_below = self.font_label.render(T('storage_slot', n=si+1), True, TEXT_LIGHT)
            self.screen.blit(lbl_below, (x + 5, y + CARD_H + 4))
            self.storage_slot_rects.append((si, rect))

    def draw_storage_select_overlay(self, gs):
        """Wenn pending_storage_select gesetzt: hebt wählbare Karten hervor, dunkelt andere ab."""
        target = gs.pending_storage_select
        if target is None:
            return

        # Dunkles Overlay über alles
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 130))
        self.screen.blit(overlay, (0, 0))

        # Wählbare Karten auf Slots 1-12 aufhellen
        for i in range(SLOT_COUNT):
            sp = gs.slots[i]
            if sp is None:
                continue
            card = sp.card
            if gs._card_storable(card, sp):
                x, y = SLOT_X[i], SLOT_Y[i]
                hl = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                hl.fill((255, 255, 255, 30))
                self.screen.blit(hl, (x, y))
                pygame.draw.rect(self.screen, (245, 210, 60),
                                 (x - 3, y - 3, CARD_W + 6, CARD_H + 6), 3, border_radius=8)

        # Anderen Speicherslot aufhellen falls eine Karte drauf liegt
        other = 1 - target
        sp_other = gs.storage_slots[other]
        if sp_other is not None and gs._card_storable(sp_other.card, sp_other):
            x, y = STORE_X[other], STORE_Y
            hl = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
            hl.fill((255, 255, 255, 30))
            self.screen.blit(hl, (x, y))
            pygame.draw.rect(self.screen, (245, 210, 60),
                             (x - 3, y - 3, CARD_W + 6, CARD_H + 6), 3, border_radius=8)

        # Hinweistext
        hint = self.font_big.render(
            T('storage_select_hint', n=target+1),
            True, (245, 210, 60))
        self.screen.blit(hint, ((WIDTH - hint.get_width()) // 2, HEIGHT - 50))

    # ── Master-Draw ───────────────────────────────────────────────────────────

    def draw(self, gs):
        # Todesanimation: ab dem zweiten Frame wird das Brett gar nicht mehr
        # gezeichnet, sondern nur noch sein Schnappschuss von der Sekunde des
        # Spielendes. Der erste Frame läuft normal durch und wird unten
        # (bei gs.game_over) eingefroren.
        da = gs.death_anim
        if da is not None and da.board_snapshot is not None:
            self.draw_death_anim(gs)
            return []

        self.screen.fill(BG_COLOR)

        # Dynamische Wissen-Schwellenwerte vom GameState übernehmen
        self._slot_thresholds = gs.slot_wissen_thresholds
        # Aktueller Verdacht für die konkrete Razzia-Kostenanzeige (Preview-Stand)
        self._verdacht_now = gs.preview_after_selection().get('verdacht', 0)
        # Aktueller Verdacht-Gefahr-Level (für polizei_bedingung-Prüfung)
        self._verdacht_gefahr_now = gs.danger_levels.get('verdacht', 0)
        # Beschlagnahmungs-Zielressource und -Anzahl für die Kostenanzeige
        self._beschlagnahmung_target = gs._beschlagnahmung_target()
        self._gs_ref = gs
        self._auto_commit_lethal = gs._auto_commit_lethal()
        # Flip-Kauf: gehovertes Ziel je Frame melden. gamestate._tick_flip macht
        # daraus die Rotation (Zeitsteuerung gehört dorthin, der Renderer kennt
        # kein dt). Nur gültige Ziele rotieren – s. flip_target_valid.
        gs.flip_hover_id = None
        if (gs.pending_card_target is not None
                and gs.pending_card_target.get('mode') == 'flip_buy'
                and not gs.flip_anim_locked()):
            mx, my = self.mouse
            for _sp in list(gs.slots) + list(gs.storage_slots):
                if _sp is None or not gs.flip_target_valid(_sp):
                    continue
                if pygame.Rect(int(_sp.x), int(_sp.y), CARD_W, CARD_H).collidepoint(mx, my):
                    gs.flip_hover_id = id(_sp)
                    break
        # Raserei-Anzeige braucht Zugriff auf die laufende Auswahl,
        # um pro Karte die gewählten Kultisten zu finden.
        self._gs_selection_ref = list(gs.selection)
        # Live-Wert während eines aktiven Dual-Overlays (Klick-Zeit-Auflösung).
        self._gs_pending_dual_ref = gs.pending_dual
        self._flag_tag_rects = []   # je Frame neu sammeln (für Hover-Tooltips)
        self._card_ref_rects = []   # je Frame neu sammeln (für Hover-Kartenvorschau)

        erleuchtung = gs.erleuchtung_active()

        if erleuchtung:
            left_x  = min(SLOT_X) - 10
            right_x = max(SLOT_X) + CARD_W + 10
            for row_y in (UPPER_ROW_Y, LOWER_ROW_Y):
                glow = pygame.Surface((right_x - left_x, CARD_H + 16), pygame.SRCALPHA)
                glow.fill((255, 220, 60, 30))
                self.screen.blit(glow, (left_x, row_y - 8))
                pygame.draw.rect(self.screen, (220, 190, 40),
                                 (left_x, row_y - 8, right_x - left_x, CARD_H + 16),
                                 2, border_radius=6)

        self._draw_row_connector()

        # Vertical divider between the 12 play slots and the 4 pile columns
        div_top = UPPER_ROW_Y - 8
        div_bot = LOWER_ROW_Y + CARD_H + 8
        pygame.draw.line(self.screen, (0, 0, 0),
                         (PILE_DIVIDER_X, div_top), (PILE_DIVIDER_X, div_bot), 4)

        if gs.shuffle_state == 'shuffle':
            self.draw_shuffle_anim(gs, DRAW_X, DRAW_Y)
        elif gs.draw_pile:
            self.draw_card_back(DRAW_X, DRAW_Y, count=len(gs.draw_pile), label=T('pile_draw'))
            num = self.font_label.render(T('pile_draw_label', n=len(gs.draw_pile)), True, TEXT_LIGHT)
            self.screen.blit(num, (DRAW_X + 5, DRAW_Y + CARD_H + 4))
        else:
            self.draw_empty_pile(DRAW_X, DRAW_Y, T('pile_draw'))

        # Die schuldige Karte der Todesanimation wird hier ausgeblendet: sie
        # fliegt gleich als eigenes Bild von genau dieser Stelle los und darf
        # nicht doppelt im eingefrorenen Brett stehen bleiben.
        _disc = gs.discard_pile
        if da is not None and da.hides_discard_top:
            _disc = _disc[:-1]
        if _disc:
            self.draw_card(_disc[-1], DISC_X, DISC_Y, selected_order=0, affordable=False, bpm=60)
            num = self.font_label.render(T('pile_disc_label', n=len(_disc)), True, TEXT_LIGHT)
            self.screen.blit(num, (DISC_X + 5, DISC_Y + CARD_H + 4))
            self.disc_browse_rect = (self._draw_browse_triangle(DISC_X, DISC_Y)
                                     if gs.pile_browse is None else None)
        else:
            self.draw_empty_pile(DISC_X, DISC_Y, T('pile_disc'))
            self.disc_browse_rect = None

        self.draw_weitere_optionen_pile(gs)
        self.draw_archiv_pile(gs)

        self.slot_rects = []
        self.switch_arrow_rects = []   # (rect, idx) – Switch-Pfeil scalable-Optionen
        preview = gs.preview_after_selection()
        erl_idx = gs.pending_erleuchtung_discard
        for i in range(SLOT_COUNT):
            x  = SLOT_X[i]
            y  = SLOT_Y[i]
            sp = gs.slots[i]
            landed = (sp is not None and sp.anim_t >= 1.0 and sp.anim_delay <= 0
                      and abs(sp.x - SLOT_X[i]) < 1.5 and abs(sp.y - SLOT_Y[i]) < 1.5)
            if not landed:
                self.draw_empty_slot(i, x, y)
            if sp is not None:
                order      = gs.is_card_selected('slot', i)
                affordable = True
                card       = sp.card
                swap_mode  = (gs.pending_card_target is not None
                              and gs.pending_card_target.get('mode') == 'swap')
                flip_mode  = (gs.pending_card_target is not None
                              and gs.pending_card_target.get('mode') == 'flip_buy')
                if swap_mode:
                    # Umkehrung: nur einfache sichtbare Optionen MIT Gegenkarte sind wählbar
                    is_swap_target = (card.card_type == CT_OPTION
                                      and not getattr(card, 'divine_option', False)
                                      and not sp.face_down
                                      and getattr(card, 'gegenkarte_key', None) is not None)
                    affordable = is_swap_target
                elif flip_mode:
                    # Flip-Kauf: wählbar sind offene, nicht-passive Optionen, deren
                    # UMGEDREHTE Kosten (= ihr Produkt) bezahlbar sind. Nur solche
                    # Karten rotieren beim Hovern.
                    affordable = gs.flip_target_valid(sp)
                    if affordable:
                        flipped_cost = gs._swap_sides(card)[0]
                        affordable = gs.can_pay(flipped_cost, preview, card=card)
                elif card.card_type != CT_RESOURCE and not order:
                    affordable = gs.can_pay(gs.effective_inputs(card), preview, card=card)
                    if affordable and getattr(card, 'ganzer_zug', False) and gs.selection:
                        affordable = False
                    if (affordable and getattr(card, 'nutzung_rundenende', False)
                            and self._auto_commit_lethal):
                        affordable = False
                    if affordable and getattr(card, 'benötigt_blutmond', False):
                        affordable = gs._blutmond_visible()
                    if affordable and getattr(card, 'benötigt_raecher_in_ketten', False):
                        affordable = gs._raecher_in_ketten_visible()
                    if affordable and card.name in ('Prophet', 'Großer Seher'):
                        affordable = not gs._schließer_visible()
                    if gs.polizei_block_reason(card) is not None:
                        affordable = False
                    if gs.ablenkung_blocked(card):
                        affordable = False
                unlocked     = erleuchtung or preview['wissen'] >= gs._effective_slot_threshold(i)
                danger_unsel = (card.card_type == CT_DANGER and unlocked and affordable and not order)
                if (erl_idx is not None and i != erl_idx
                        and gs._erleuchtung_discard_erlaubt(card)):
                    pygame.draw.rect(self.screen, (60, 200, 120),
                                     (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                if (swap_mode or flip_mode) and affordable:
                    pygame.draw.rect(self.screen, (245, 210, 70),
                                     (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                     3, border_radius=8)
                elif (gs.pending_card_target is not None
                        and not swap_mode and not flip_mode
                        and not getattr(card, 'divine_option', False)
                        and not sp.face_down
                        and not gs._is_operation_or_ritual(card)
                        and (card.card_type == CT_OPTION
                             or (card.card_type == CT_CHOICE
                                 and gs.pending_card_target.get('mode')
                                 in ('egbert_rabatt', 'wiederverwertung_rabatt')))):
                    pmode = gs.pending_card_target.get('mode', '')
                    if (pmode in ('egbert_rabatt', 'wiederverwertung_rabatt')
                            and getattr(card, 'rabatt_50', False)):
                        pygame.draw.rect(self.screen, (100, 100, 100),
                                         (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                         3, border_radius=8)
                    else:
                        pygame.draw.rect(self.screen, (245, 210, 70),
                                         (x - 3, y - 3, CARD_W + 6, CARD_H + 6),
                                         3, border_radius=8)
                sp.render_affordable       = affordable
                sp.render_highlight_danger = danger_unsel
                slot_bpm  = 60 + 120 * (i + 1) / 12
                slot_lift = 10 + 10 * i / 11
                self.draw_sprite(sp,
                                 # Karenz-Karte ohne Auswahl-Optik, s.o.
                                 selected_order=(0 if gs.auto_commit_pending_on('slot', i)
                                                 else order),
                                 affordable=affordable,
                                 highlight_danger=danger_unsel,
                                 force_face_up=erleuchtung,
                                 bpm=slot_bpm,
                                 pulse_lift=slot_lift)
                self._draw_kombi_flash(gs, sp.card, x, y)
            # Blaue Wissens-Kreise NUR zeigen, wenn der Slot wirklich zugedeckt
            # ist: leer oder eine verdeckte (face_down), nicht gerade flippende
            # Karte. Liegt eine Karte offen, wird die Anforderung zuverlässig
            # ausgeblendet – auch wenn Wissen und Schwelle durch Push-/Flip-
            # Timing kurzzeitig auseinanderlaufen.
            if not erleuchtung and gs.resources['wissen'] < gs._effective_slot_threshold(i):
                covered = sp is None or (sp.face_down and not sp.flipping)
                if covered:
                    self.draw_locked_overlay(i, x, y)
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            self.slot_rects.append((rect, i))
            # Switch-Pfeil unten MITTIG: einfache Option umdrehen → Gegenkarte.
            # Erscheint auf jeder sichtbaren, gelandeten Option mit Gegenkarte –
            # in beiden Spielfassungen. Kosten je Fassung (Standard 5 Vorrat,
            # TESTVERSION 3 Wissen) werden als so viele pulsierende Ressourcen-
            # kreise in der jeweiligen Ressourcenfarbe animiert.
            # Die Mitte ist frei, weil _count_effect_lines für Karten mit
            # gegenkarte_key SWITCH_ARROW_LINES Zeilen reserviert – die
            # Produktkreise rücken dafür nach oben.
            if (sp is not None and not sp.face_down
                    and getattr(sp.card, 'gegenkarte_key', None) is not None):
                # An die TATSÄCHLICHE Kartenposition (sp.x/sp.y) ankern, nicht an
                # den festen Slot – sonst springt der Pfeil bei Förderband-/Flip-
                # Bewegung. Bei gelandeter Karte ist sp.x/sp.y ≈ SLOT_X/SLOT_Y.
                cx0, cy0 = int(sp.x), int(sp.y)
                sax = cx0 + CARD_W // 2
                say = cy0 + CARD_H - 48        # in den reservierten Streifen
                cost_res, cost_amt = gs.switch_cost()
                # Einzige Quelle für „geht das gerade?" – deckt Kosten (während
                # einer Auswahl gegen den Rest gerechnet), die 2-Sekunden-
                # Sperrfrist nach einem Wechsel und die eigene Vorauswahl ab.
                can_flip  = gs.can_flip(i)
                base_col  = RESOURCE_COLORS.get(cost_res, (80, 130, 220))
                grey_col  = (95, 92, 100)
                dot_y     = say + 18           # Ressourcenkreise unter dem Pfeil
                spacing   = 10 if cost_amt > 3 else 13
                half_w    = int(cost_amt * spacing / 2) + 6
                hit_rect  = pygame.Rect(sax - half_w, say - 14, half_w * 2, 42)

                # Hover wirkt NUR, wenn bezahlbar. Sonst ist alles grau und
                # statisch – auch beim Drüberfahren keine Animation/Hervorhebung.
                # Maus in virtuelle 1920×1080-Koordinaten umrechnen (wie der
                # Klick-Handler via dm.get_mouse), sonst stimmt der Hover bei
                # skalierter Auflösung nicht.
                _rmx, _rmy = pygame.mouse.get_pos()
                mx = int((_rmx - self._display_ox) / self._display_scale)
                my = int((_rmy - self._display_oy) / self._display_scale)
                hovered = can_flip and hit_rect.collidepoint(mx, my)
                tsec    = pygame.time.get_ticks() / 1000.0

                def _dots(radius, color_fn):
                    for di in range(cost_amt):
                        dcx = int(sax + (di - (cost_amt - 1) / 2) * spacing)
                        r   = radius(di)
                        pygame.draw.circle(self.screen, color_fn(di), (dcx, dot_y), r)
                        pygame.draw.circle(self.screen, (20, 15, 20), (dcx, dot_y), r, 1)

                if not can_flip:
                    # Nicht bezahlbar → alles grau, statisch.
                    self._draw_switch_arrow(sax, say, 12, col=grey_col)
                    _dots(lambda di: 4, lambda di: grey_col)
                elif not hovered:
                    # Bezahlbar, kein Hover → voll gefärbt, aber statisch.
                    self._draw_switch_arrow(sax, say, 12, col=base_col)
                    _dots(lambda di: 5, lambda di: base_col)
                else:
                    # Hover + bezahlbar → Pfeil pulsiert in der Größe, Kreise als
                    # Welle (Größe + Helligkeit).
                    a_scale = 1.15 + 0.12 * math.sin(tsec * 5.0)
                    self._draw_switch_arrow(sax, say, 12, col=base_col, scale=a_scale)

                    def _puls(di):
                        return 0.5 + 0.5 * math.sin(tsec * 4.0 - di * 0.9)
                    _dots(lambda di: 5 + int(round(_puls(di) * 2)),       # 5 … 7 px
                          lambda di: tuple(min(255, int(c * (0.55 + 0.5 * _puls(di))))
                                           for c in base_col))

                self.switch_arrow_rects.append((hit_rect, i))
                # Hover über dem Pfeil zeigt die Gegenkarte als Projektion an
                # (dieselbe Kette wie bei genannten Kartennamen). Der Schlüssel
                # ist hier ein Kartenname aus BASE_OPTION_DATA statt eines
                # Insert-Keys – make_preview_card löst beides auf.
                # Bewusst UNABHÄNGIG von can_flip: sehen darf man immer, was man
                # bekäme; bezahlbar sein muss es nur zum Klicken.
                # STRENG: verlässt der Zeiger den Pfeil, ist die Gegenkarte
                # sofort wieder weg – sonst klebte sie an der ganzen Karte,
                # obwohl man längst wieder das Original liest.
                self._card_ref_rects.append(
                    (hit_rect, sp.card.gegenkarte_key,
                     pygame.Rect(cx0, cy0, CARD_W, CARD_H), True))

        # Tauschgriffe: NACH den Slots, damit sie über den Kartenrändern liegen,
        # aber VOR den fliegenden Karten – eine Karte im Flug soll den Griff
        # verdecken, nicht umgekehrt.
        self.draw_swap_handles(gs)

        for sp in gs.flying_cards:
            self.draw_sprite(sp,
                             affordable=sp.render_affordable,
                             highlight_danger=sp.render_highlight_danger)

        self.draw_storage_slots(gs)

        self.draw_resource_bar(gs)
        self.draw_abreise_panel(gs)
        self.draw_action_buttons()

        self.draw_flying_resources(gs)
        self.draw_auto_push_counter(gs)
        self.draw_erleuchtung_prompt(gs)
        self.draw_card_target_prompt(gs)
        # Hover-Tooltips/-Vorschau für das Hauptbrett – aber NICHT, wenn gleich
        # ein karten-zeigendes Auswahl-Overlay darüber gezeichnet wird (das
        # sammelt seine eigenen Hover-Rects neu und zeichnet die Hovers selbst).
        _card_overlay_open = (
            gs.pending_dual is not None
            or gs.pending_folge_choice is not None
            or gs.weitere_viewing is not None
            or gs.archiv_viewing is not None
            or gs.pile_browse is not None
            or gs.ferne_wahl is not None)
        if not _card_overlay_open:
            self.draw_flag_tooltips()
            self.draw_card_hover_preview()
            self.draw_resource_bar_tooltip()
            self.draw_swap_tooltip(gs)
        else:
            self._swap_hover = None

        if gs.pending_storage_select is not None:
            self.draw_storage_select_overlay(gs)

        if gs.game_won:
            self.draw_win_screen(gs)
            return []

        if da is not None:
            # Letzter Frame mit lebendigem Brett: samt Systemknöpfen einfrieren,
            # danach übernimmt die Todesanimation den ganzen Bildschirm.
            self.draw_ingame_system_buttons(0.0, True, -1, -1)
            da.board_snapshot = self.screen.copy()
            self._prepare_death_visuals(gs, da)
            self.draw_death_anim(gs)
            return []

        if getattr(gs, 'abreise_warning_popup', None):
            return ('abreise_warning', self.draw_abreise_warning_overlay(gs))

        if gs.kultist_announcement is not None:
            return ('kultist_announcement', self.draw_kultist_announcement_overlay(gs))

        if gs.danger_announcement is not None:
            return ('danger_announcement', self.draw_danger_announcement_overlay(gs))

        if gs.abreise_confirm is not None:
            ok_r, cancel_r = self.draw_abreise_confirm_overlay(gs)
            return (ok_r, cancel_r)

        if gs.pending_dual is not None:
            return self.draw_dual_overlay(gs)
        if gs.pending_folge_choice is not None:
            return self.draw_folge_choice_overlay(gs)
        if gs.ferne_wahl is not None:
            return self.draw_ferne_wahl(gs)
        if gs.weitere_viewing is not None:
            return self.draw_weitere_viewing(gs)
        if gs.archiv_viewing is not None:
            return self.draw_archiv_viewing(gs)
        if gs.pile_browse is not None:
            return self.draw_pile_browse(gs)
        return []

    # ── Hauptmenü & Untermenüs ────────────────────────────────────────────────

    def _draw_menu_header(self, title_text):
        self.screen.fill(BG_COLOR)
        title = self.font_menu_title.render(title_text, True, TEXT_LIGHT)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, 36))

    def _draw_menu_buttons(self, labels, hover_idx, start_y, btn_h=78, gap=25):
        btn_w = min(650, WIDTH - 120)
        x0    = (WIDTH - btn_w) // 2
        rects = []
        for i, label in enumerate(labels):
            y    = start_y + i * (btn_h + gap)
            rect = pygame.Rect(x0, y, btn_w, btn_h)
            hov  = (i == hover_idx)
            bg     = (100, 95, 115) if hov else (65, 60, 78)
            border = (165, 155, 185) if hov else (100, 90, 112)
            pygame.draw.rect(self.screen, bg, rect, border_radius=10)
            pygame.draw.rect(self.screen, border, rect, 2 if hov else 1, border_radius=10)
            txt = self.font_big.render(label, True, TEXT_LIGHT)
            self.screen.blit(txt, (rect.centerx - txt.get_width() // 2,
                                   rect.centery - txt.get_height() // 2))
            rects.append((rect, i))
        return rects

    def _draw_lang_buttons(self, hover_lang=None):
        """Zeichnet DE/EN/ES-Sprachknöpfe oben rechts. Gibt [(rect, lang_code)] zurück."""
        langs   = ['DE', 'EN', 'ES']
        btn_w   = 56
        btn_h   = 38
        gap     = 8
        margin  = 18
        cur     = settings.get('language') or 'DE'
        rects   = []
        for i, lang in enumerate(langs):
            x    = WIDTH - margin - (len(langs) - i) * (btn_w + gap) + gap
            y    = 14
            rect = pygame.Rect(x, y, btn_w, btn_h)
            active = (lang == cur)
            hov    = (lang == hover_lang)
            if active:
                bg  = (50, 85, 140)
                brd = (110, 170, 235)
                bw  = 2
            elif hov:
                bg  = (100, 95, 115)
                brd = (165, 155, 185)
                bw  = 2
            else:
                bg  = (65, 60, 78)
                brd = (100, 90, 112)
                bw  = 1
            pygame.draw.rect(self.screen, bg,  rect, border_radius=7)
            pygame.draw.rect(self.screen, brd, rect, bw, border_radius=7)
            lbl = self.font_label.render(lang, True, (255, 255, 255))
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                                   rect.centery - lbl.get_height() // 2))
            rects.append((rect, lang))
        return rects

    def _draw_diff_toggle(self, hover_diff, left_x, top_y, btn_w, btn_h, gap,
                          desc=True, desc_align='left', label=None):
        """Zeichnet die zwei Kampagnenknöpfe (Beltane | Samhain), die aktive
        hervorgehoben. Optional darüber ein Label und darunter je eine kurze
        Beschreibung beider Kampagnen. Gibt [(rect, mode)] zurück."""
        modes = [(difficulty.EASY, 'diff_beltane_name', 'diff_beltane_desc'),
                 (difficulty.HARD, 'diff_samhain_name', 'diff_samhain_desc')]
        cur     = difficulty.get()
        grp_r   = left_x + 2 * btn_w + gap   # rechter Rand der Knopfgruppe

        if label:
            lsurf = self.font_small.render(label, True, TEXT_DIM)
            lx = (grp_r - lsurf.get_width()) if desc_align == 'right' else left_x
            self.screen.blit(lsurf, (lx, top_y - lsurf.get_height() - 4))

        rects = []
        for i, (mode, nkey, _dkey) in enumerate(modes):
            rect = pygame.Rect(left_x + i * (btn_w + gap), top_y, btn_w, btn_h)
            active = (mode == cur)
            hov    = (mode == hover_diff)
            if active:
                bg, brd, bw = (50, 85, 140), (110, 170, 235), 2
            elif hov:
                bg, brd, bw = (100, 95, 115), (165, 155, 185), 2
            else:
                bg, brd, bw = (65, 60, 78), (100, 90, 112), 1
            pygame.draw.rect(self.screen, bg,  rect, border_radius=8)
            pygame.draw.rect(self.screen, brd, rect, bw, border_radius=8)
            lbl = self.font_label.render(T(nkey), True, TEXT_LIGHT)
            self.screen.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                                   rect.centery - lbl.get_height() // 2))
            rects.append((rect, mode))

        if desc:
            dy = top_y + btn_h + 8
            for mode, nkey, dkey in modes:
                active = (mode == cur)
                col = (215, 210, 225) if active else (140, 135, 150)
                surf = self.font_small.render(f"{T(nkey)} — {T(dkey)}", True, col)
                dx = (grp_r - surf.get_width()) if desc_align == 'right' else left_x
                self.screen.blit(surf, (dx, dy))
                dy += surf.get_height() + 4
        return rects

    def draw_main_menu(self, hover_idx, hover_lang=None, hover_diff=None):
        self._draw_menu_header(T('menu_title'))
        lang_rects = self._draw_lang_buttons(hover_lang)
        # Kampagnen-Umschalter oben rechts, unter den Sprachknöpfen.
        diff_rects = self._draw_diff_toggle(
            hover_diff, WIDTH - 18 - (2 * 120 + 8), 84, 120, 34, 8,
            desc=True, desc_align='right', label=T('diff_label'))
        labels  = [T('menu_new_game'), T('menu_load'), T('menu_tutorial'),
                   T('menu_highscores'), T('menu_options'), T('menu_quit')]
        btn_h, gap = 70, 18
        total_h = len(labels) * btn_h + (len(labels) - 1) * gap
        start_y = max(120, (HEIGHT - total_h) // 2 + 10)
        menu_rects = self._draw_menu_buttons(labels, hover_idx, start_y, btn_h=btn_h, gap=gap)
        return menu_rects, lang_rects, diff_rects

    def draw_tutorial_menu(self, hover_idx):
        self._draw_menu_header(T('tut_kap_titel'))
        # Beschriftungen kommen aus derselben Tabelle wie die Einsprung-IDs –
        # ausgeblendete Bonuskapitel fehlen damit hier automatisch mit.
        from tutorial import CHAPTER_LABEL_KEYS
        labels  = [T(k) for k in CHAPTER_LABEL_KEYS]
        btn_h, gap = 72, 20
        total_h = len(labels) * btn_h + (len(labels) - 1) * gap
        start_y = max(130, (HEIGHT - total_h) // 2 + 20)
        return self._draw_menu_buttons(labels, hover_idx, start_y, btn_h=btn_h, gap=gap)

    def draw_campaign_select(self, hover_mode=None):
        """Einmalige Kampagnen-Auswahl beim ersten 'Neues Spiel'.
        Titel + Hinweis + zwei Panels (Beltane | Samhain). Gibt [(rect, mode)] zurück."""
        self.screen.fill(BG_COLOR)

        title = self.font_menu_title.render(T('campaign_choose_title'), True, TEXT_LIGHT)
        self.screen.blit(title, ((WIDTH - title.get_width()) // 2, 70))
        hint = self.font_big.render(T('campaign_choose_hint'), True, TEXT_DIM)
        self.screen.blit(hint, ((WIDTH - hint.get_width()) // 2, 150))

        modes = [(difficulty.EASY, 'diff_beltane_name', 'diff_beltane_desc'),
                 (difficulty.HARD, 'diff_samhain_name', 'diff_samhain_desc')]
        cur     = difficulty.get()
        panel_w, panel_h = 620, 380
        gap     = 70
        total_w = 2 * panel_w + gap
        x0      = (WIDTH - total_w) // 2
        y0      = 250

        rects = []
        for i, (mode, nkey, dkey) in enumerate(modes):
            rect   = pygame.Rect(x0 + i * (panel_w + gap), y0, panel_w, panel_h)
            active = (mode == cur)
            hov    = (mode == hover_mode)
            if hov:
                bg, brd, bw = (80, 68, 100), (200, 170, 240), 3
            elif active:
                bg, brd, bw = (58, 62, 92), (120, 160, 220), 3
            else:
                bg, brd, bw = (55, 48, 68), (110, 95, 140), 1
            pygame.draw.rect(self.screen, bg,  rect, border_radius=14)
            pygame.draw.rect(self.screen, brd, rect, bw, border_radius=14)

            name = self.font_menu_title.render(T(nkey), True, TEXT_LIGHT)
            self.screen.blit(name, (rect.centerx - name.get_width() // 2, rect.top + 40))

            pygame.draw.line(self.screen, brd,
                             (rect.left + 40, rect.top + 130),
                             (rect.right - 40, rect.top + 130), 1)

            desc_lines = self._wrap_text(T(dkey), self.font_big, panel_w - 80, 6)
            dy = rect.top + 160
            for ln in desc_lines:
                ds = self.font_big.render(ln, True, (225, 218, 232))
                self.screen.blit(ds, (rect.centerx - ds.get_width() // 2, dy))
                dy += ds.get_height() + 8

            if active:
                tag = self.font_label.render('●', True, (120, 200, 255))
                self.screen.blit(tag, (rect.left + 16, rect.top + 16))

            rects.append((rect, mode))
        return rects

    def draw_options(self, hover_key, res_idx: int, fullscreen: bool):
        """Gibt [(rect, key)] zurück.
        key-Werte: 'back', 'fullscreen', ('res', idx), ('lang', code),
                   'beltane'/'samhain' (Kampagnen-Umschalter),
                   ('clear', 'beltane'|'samhain'|'all') (Fortschritt löschen)
        """
        self._draw_menu_header(T('options_title'))

        btn_w = min(650, WIDTH - 120)
        x0    = (WIDTH - btn_w) // 2
        rects = []

        # ── Auflösung ──────────────────────────────────────────────────────────
        section_y = 135
        sec_lbl = self.font_big.render(T('options_resolution'), True, TEXT_DIM)
        self.screen.blit(sec_lbl, (x0, section_y))
        section_y += sec_lbl.get_height() + 10

        n_res    = len(RESOLUTIONS)
        cols     = 3
        col_gap  = 10
        row_gap  = 8
        rbtn_h   = 52
        rbtn_w   = (btn_w - (cols - 1) * col_gap) // cols

        for i, label in enumerate(RESOLUTION_LABELS):
            col  = i % cols
            row  = i // cols
            rx   = x0 + col * (rbtn_w + col_gap)
            ry   = section_y + row * (rbtn_h + row_gap)
            rect = pygame.Rect(rx, ry, rbtn_w, rbtn_h)
            is_cur = (i == res_idx)
            is_hov = (hover_key == ('res', i))
            if is_cur:
                bg  = (50, 85, 140)
                brd = (110, 170, 235)
                bw  = 2
            elif is_hov:
                bg  = (100, 95, 115)
                brd = (165, 155, 185)
                bw  = 2
            else:
                bg  = (65, 60, 78)
                brd = (100,  90, 112)
                bw  = 1
            pygame.draw.rect(self.screen, bg,  rect, border_radius=8)
            pygame.draw.rect(self.screen, brd, rect, bw, border_radius=8)
            txt = self.font_label.render(label, True, TEXT_LIGHT)
            self.screen.blit(txt, (rect.centerx - txt.get_width() // 2,
                                   rect.centery - txt.get_height() // 2))
            rects.append((rect, ('res', i)))

        n_rows     = (n_res + cols - 1) // cols
        section_y += n_rows * (rbtn_h + row_gap) + 24

        # ── Vollbild-Toggle ────────────────────────────────────────────────────
        fs_rect = pygame.Rect(x0, section_y, btn_w, 60)
        is_fs_hov = (hover_key == 'fullscreen')
        if fullscreen:
            fs_bg  = (50, 85, 140)
            fs_brd = (110, 170, 235)
            fs_bw  = 2
            fs_lbl = T('options_fullscreen_on')
        elif is_fs_hov:
            fs_bg  = (100, 95, 115)
            fs_brd = (165, 155, 185)
            fs_bw  = 2
            fs_lbl = T('options_fullscreen_off')
        else:
            fs_bg  = (65, 60, 78)
            fs_brd = (100, 90, 112)
            fs_bw  = 1
            fs_lbl = T('options_fullscreen_off')
        pygame.draw.rect(self.screen, fs_bg,  fs_rect, border_radius=10)
        pygame.draw.rect(self.screen, fs_brd, fs_rect, fs_bw, border_radius=10)
        fs_txt = self.font_big.render(fs_lbl, True, TEXT_LIGHT)
        self.screen.blit(fs_txt, (fs_rect.centerx - fs_txt.get_width() // 2,
                                  fs_rect.centery - fs_txt.get_height() // 2))
        rects.append((fs_rect, 'fullscreen'))

        section_y += 60 + 24

        # ── Sprachauswahl ──────────────────────────────────────────────────────
        lang_lbl = self.font_big.render(T('options_language'), True, TEXT_DIM)
        self.screen.blit(lang_lbl, (x0, section_y))
        section_y += lang_lbl.get_height() + 10

        langs    = ['DE', 'EN', 'ES']
        cur_lang = settings.get('language') or 'DE'
        lang_bw  = (btn_w - 2 * col_gap) // 3
        for i, lang in enumerate(langs):
            lx   = x0 + i * (lang_bw + col_gap)
            rect = pygame.Rect(lx, section_y, lang_bw, rbtn_h)
            is_cur = (lang == cur_lang)
            is_hov = (hover_key == ('lang', lang))
            if is_cur:
                bg  = (50, 85, 140)
                brd = (110, 170, 235)
                bw  = 2
            elif is_hov:
                bg  = (100, 95, 115)
                brd = (165, 155, 185)
                bw  = 2
            else:
                bg  = (65, 60, 78)
                brd = (100, 90, 112)
                bw  = 1
            pygame.draw.rect(self.screen, bg,  rect, border_radius=8)
            pygame.draw.rect(self.screen, brd, rect, bw, border_radius=8)
            lt = self.font_label.render(lang, True, TEXT_LIGHT)
            self.screen.blit(lt, (rect.centerx - lt.get_width() // 2,
                                  rect.centery - lt.get_height() // 2))
            rects.append((rect, ('lang', lang)))

        # ── Kampagne (Beltane | Samhain) ────────────────────────────────────────
        section_y += rbtn_h + 44
        diff_bw = (btn_w - col_gap) // 2
        # hover_key trägt bei Bedarf den bloßen Modus-String → als hover_diff nutzen.
        rects.extend(self._draw_diff_toggle(
            hover_key, x0, section_y, diff_bw, rbtn_h, col_gap,
            desc=True, desc_align='left', label=T('diff_label')))

        # ── Fortschritt löschen ────────────────────────────────────────────────
        # Beschriftung links, die drei Knöpfe rechtsbündig daneben.
        section_y += rbtn_h + 8 + 2 * (self.font_small.get_height() + 4) + 30
        clr_lbl = self.font_big.render(T('options_clear'), True, TEXT_DIM)
        self.screen.blit(clr_lbl, (x0, section_y + (rbtn_h - clr_lbl.get_height()) // 2))

        clr_keys = [('beltane', T('diff_beltane_name')),
                    ('samhain', T('diff_samhain_name')),
                    ('all',     T('options_clear_all'))]
        grp_w  = 420
        cbtn_w = (grp_w - 2 * col_gap) // 3
        grp_x  = x0 + btn_w - grp_w
        for i, (ckey, clabel) in enumerate(clr_keys):
            rect = pygame.Rect(grp_x + i * (cbtn_w + col_gap), section_y, cbtn_w, rbtn_h)
            hov  = (hover_key == ('clear', ckey))
            # Rot statt Blau: das hier löscht etwas.
            bg  = (135, 55, 55) if hov else (78, 52, 58)
            brd = (215, 100, 100) if hov else (120, 78, 84)
            pygame.draw.rect(self.screen, bg,  rect, border_radius=8)
            pygame.draw.rect(self.screen, brd, rect, 2 if hov else 1, border_radius=8)
            ct = self.font_label.render(clabel, True, (250, 215, 215))
            self.screen.blit(ct, (rect.centerx - ct.get_width() // 2,
                                  rect.centery - ct.get_height() // 2))
            rects.append((rect, ('clear', ckey)))

        hint = self.font_small.render(T('options_clear_hint'), True, (140, 135, 150))
        self.screen.blit(hint, (x0, section_y + rbtn_h + 8))

        # ── Auflösungstakt (Regler) ────────────────────────────────────────────
        section_y += rbtn_h + 8 + hint.get_height() + 28
        rects.append((self._draw_delay_slider(x0, section_y, btn_w,
                                              hover_key == 'resolve_delay'),
                      'resolve_delay'))

        # ── Zurück ─────────────────────────────────────────────────────────────
        back_rect = pygame.Rect(x0, HEIGHT - 91, btn_w, 73)
        is_bk_hov = (hover_key == 'back')
        pygame.draw.rect(self.screen,
                         (100, 95, 115) if is_bk_hov else (65, 60, 78),
                         back_rect, border_radius=10)
        pygame.draw.rect(self.screen,
                         (165, 155, 185) if is_bk_hov else (100, 90, 112),
                         back_rect, 2 if is_bk_hov else 1, border_radius=10)
        bt = self.font_big.render(T('options_back'), True, TEXT_LIGHT)
        self.screen.blit(bt, (back_rect.centerx - bt.get_width() // 2,
                               back_rect.centery - bt.get_height() // 2))
        rects.append((back_rect, 'back'))

        return rects

    # ── Regler: Auflösungstakt eines Mehrkarten-Zuges ────────────────────────

    # Höhe der Klickfläche um die Reglerschiene (der Griff ist nur 22 px hoch,
    # getroffen werden soll aber auch knapp daneben).
    DELAY_SLIDER_HIT_H = 40

    @staticmethod
    def delay_slider_value(track_rect, mx):
        """Wert (Sekunden), der an Mausposition `mx` auf der Schiene steht –
        in 0,05-Schritten. EINZIGE Umrechnung Pixel → Sekunden; der Zeichner
        unten benutzt sie rückwärts."""
        w = max(1, track_rect.width)
        frac = min(1.0, max(0.0, (mx - track_rect.x) / w))
        val  = RESOLVE_DELAY_MIN + frac * (RESOLVE_DELAY_MAX - RESOLVE_DELAY_MIN)
        return round(round(val / 0.05) * 0.05, 2)

    def _draw_delay_slider(self, x, y, w, hover):
        """Zeichnet den Regler und gibt seine Klickfläche zurück."""
        cur = settings.get('resolve_delay')
        try:
            cur = float(cur)
        except (TypeError, ValueError):
            cur = RESOLVE_DELAY_DEFAULT
        cur = max(RESOLVE_DELAY_MIN, min(RESOLVE_DELAY_MAX, cur))

        lbl = self.font_big.render(T('options_resolve_delay'), True, TEXT_DIM)
        self.screen.blit(lbl, (x, y))
        # Dezimaltrenner nach Sprache: 0,30 s im Deutschen und Spanischen.
        zahl = f"{cur:.2f}"
        if (settings.get('language') or 'DE') != 'EN':
            zahl = zahl.replace('.', ',')
        val = self.font_big.render(T('options_resolve_delay_value', s=zahl),
                                   True, TEXT_LIGHT)
        self.screen.blit(val, (x + w - val.get_width(), y))

        track_y = y + lbl.get_height() + 18
        track   = pygame.Rect(x, track_y, w, 8)
        pygame.draw.rect(self.screen, (48, 44, 58), track, border_radius=4)
        frac = ((cur - RESOLVE_DELAY_MIN)
                / (RESOLVE_DELAY_MAX - RESOLVE_DELAY_MIN))
        pygame.draw.rect(self.screen, (50, 85, 140),
                         pygame.Rect(x, track_y, int(w * frac), 8),
                         border_radius=4)
        hx = x + int(w * frac)
        pygame.draw.circle(self.screen, (110, 170, 235) if hover else (150, 145, 175),
                           (hx, track_y + 4), 11)
        pygame.draw.circle(self.screen, (20, 18, 28), (hx, track_y + 4), 11, 2)

        hint = self.font_small.render(T('options_resolve_delay_hint'), True,
                                      (140, 135, 150))
        self.screen.blit(hint, (x, track_y + 20))
        # Der Aufrufer braucht die reine Schiene für die Wertumrechnung – die
        # gibt es über das gemerkte Rechteck, geklickt wird die größere Fläche.
        self.options_delay_track = track
        return pygame.Rect(x - 12, track_y + 4 - self.DELAY_SLIDER_HIT_H // 2,
                           w + 24, self.DELAY_SLIDER_HIT_H)

    # ── Scrollbar / Zurück-Hilfen ────────────────────────────────────────────

    def _draw_scrollbar(self, x, y0, y1, total, visible, offset):
        if total <= visible:
            return
        track = pygame.Rect(x, y0, 6, y1 - y0)
        pygame.draw.rect(self.screen, (48, 44, 58), track, border_radius=3)
        thumb_h = max(20, track.height * visible // total)
        max_off = total - visible
        thumb_y = y0 + (track.height - thumb_h) * offset // max(1, max_off)
        pygame.draw.rect(self.screen, (120, 110, 140),
                         pygame.Rect(x, thumb_y, 6, thumb_h), border_radius=3)

    def _back_button(self, hover_key, back_key='back'):
        btn_w     = min(650, WIDTH - 120)
        back_rect = pygame.Rect((WIDTH - btn_w) // 2, HEIGHT - 91, btn_w, 73)
        hov = (hover_key == back_key)
        pygame.draw.rect(self.screen, (100, 95, 115) if hov else (65, 60, 78),
                         back_rect, border_radius=10)
        pygame.draw.rect(self.screen, (165, 155, 185) if hov else (100, 90, 112),
                         back_rect, 2 if hov else 1, border_radius=10)
        bt = self.font_big.render(T('back'), True, TEXT_LIGHT)
        self.screen.blit(bt, (back_rect.centerx - bt.get_width() // 2,
                              back_rect.centery - bt.get_height() // 2))
        return back_rect

    # ── Highscores ────────────────────────────────────────────────────────────

    def _char_res_color(self, char_name):
        """Gibt RESOURCE_COLORS[main_res] des Charakters zurück, oder None (grau)."""
        char = next((c for c in CHARACTERS if c['name'] == char_name), None)
        if char is None:
            return None
        return RESOURCE_COLORS.get(char.get('main_res'))

    @staticmethod
    def _fmt_danger_lvl(level, count):
        """Gefahrenstufen-Format: 1–4 → 'k', 5 → '5xN'."""
        if level < 5:
            return str(level)
        return f"5x{count}"

    def draw_highscores(self, scores, defeats, hover_key, scroll_offset=0, show_debug=False):
        self._draw_menu_header(T('highscores_title'))
        # Kampagnen-Kennung: getrennte Bestenlisten je Kampagne.
        _mode_name = T('diff_beltane_name' if difficulty.is_easy() else 'diff_samhain_name')
        _camp = self.font_label.render(f"{T('diff_label')}: {_mode_name}", True, TEXT_DIM)
        self.screen.blit(_camp, ((WIDTH - _camp.get_width()) // 2, 96))
        btn_w    = min(650, WIDTH - 120)
        entry_w  = min(700, WIDTH - 160)
        entry_h  = 60
        sep_h    = 38
        gap      = 12
        stride   = entry_h + gap
        sep_stride = sep_h + gap
        list_y0  = 118
        extra_h  = (73 + 8) if show_debug else 0
        list_y1  = HEIGHT - 84 - 16 - extra_h
        x0       = (WIDTH - entry_w) // 2
        pad      = 20
        rects    = []

        # ── Zeilen-Liste aufbauen ─────────────────────────────────────────────
        # Jede Row: {'kind': 'win'|'sep'|'loss', ...data, 'h': height}
        rows = []
        if scores:
            for score, char_name, date_str in scores:
                rows.append({'kind': 'win', 'score': score,
                             'char': char_name, 'date': date_str, 'h': entry_h})
        else:
            rows.append({'kind': 'empty_win', 'h': entry_h})

        rows.append({'kind': 'sep', 'label': T('hs_loss_section'), 'h': sep_h})

        if defeats:
            for char_name, date_str, dname, dlevel, dcount, runde in defeats:
                lvl_str = self._fmt_danger_lvl(dlevel, dcount)
                rows.append({'kind': 'loss', 'char': char_name, 'date': date_str,
                             'dname': dname, 'lvl': lvl_str, 'runde': runde, 'h': entry_h})
        else:
            rows.append({'kind': 'empty_loss', 'h': entry_h})

        # ── per_page auf Basis des mittleren entry_h schätzen ─────────────────
        per_page   = max(1, (list_y1 - list_y0) // stride)
        total_rows = len(rows)

        # ── "Scores löschen" – kleiner Knopf oben rechts ─────────────────────
        clr_w, clr_h = 200, 38
        clr_rect = pygame.Rect(WIDTH - clr_w - 14, 68, clr_w, clr_h)
        clr_hov  = (hover_key == 'clear')
        pygame.draw.rect(self.screen,
                         (130, 45, 45) if clr_hov else (90, 30, 30),
                         clr_rect, border_radius=8)
        pygame.draw.rect(self.screen,
                         (220, 80, 80) if clr_hov else (160, 55, 55),
                         clr_rect, 2 if clr_hov else 1, border_radius=8)
        clr_txt = self.font_label.render(T('hs_clear_btn'), True, (255, 200, 200))
        self.screen.blit(clr_txt, (clr_rect.centerx - clr_txt.get_width() // 2,
                                   clr_rect.centery - clr_txt.get_height() // 2))
        rects.append((clr_rect, 'clear'))

        # ── Zeilen rendern ────────────────────────────────────────────────────
        self.screen.set_clip(pygame.Rect(0, list_y0, WIDTH, list_y1 - list_y0))

        # Kumulative Y-Positionen für scrollbare Anzeige berechnen
        cum_y = []
        cy = 0
        for row in rows:
            cum_y.append(cy)
            cy += row['h'] + gap

        # Sichtfenster: zeige ab scroll_offset (in Zeilen) bis per_page Zeilen
        visible_rows = rows[scroll_offset: scroll_offset + per_page]
        base_y_offset = cum_y[scroll_offset] if scroll_offset < len(cum_y) else 0

        for j, row in enumerate(visible_rows):
            abs_row_idx = scroll_offset + j
            y = list_y0 + (cum_y[abs_row_idx] - base_y_offset)

            if row['kind'] == 'empty_win':
                nt = self.font_big.render(T('highscores_empty'), True, TEXT_DIM)
                self.screen.blit(nt, ((WIDTH - nt.get_width()) // 2, y + 16))

            elif row['kind'] == 'empty_loss':
                pass  # kein Text wenn noch keine Niederlagen

            elif row['kind'] == 'sep':
                sep_surf = self.font_big.render(row['label'], True, TEXT_DIM)
                self.screen.blit(sep_surf, ((WIDTH - sep_surf.get_width()) // 2,
                                            y + (row['h'] - sep_surf.get_height()) // 2))

            elif row['kind'] == 'win':
                rect = pygame.Rect(x0, y, entry_w, row['h'])
                rc   = self._char_res_color(row['char'])
                if rc:
                    bar_bg  = tuple(min(255, int(c * 0.22 + 18)) for c in rc)
                    bar_brd = tuple(min(255, int(c * 0.50 + 15)) for c in rc)
                else:
                    bar_bg, bar_brd = (60, 55, 72), (90, 82, 105)
                pygame.draw.rect(self.screen, bar_bg,  rect, border_radius=8)
                pygame.draw.rect(self.screen, bar_brd, rect, 1, border_radius=8)
                st = self.font_big.render(T('highscores_score', n=row['score']), True, TEXT_LIGHT)
                self.screen.blit(st, (rect.x + pad, rect.centery - st.get_height() // 2))
                ct = self.font_label.render(TCard(row['char']), True, TEXT_DIM)
                self.screen.blit(ct, (rect.centerx - ct.get_width() // 2,
                                      rect.centery - ct.get_height() // 2))
                dt_s = self.font_label.render(row['date'], True, TEXT_DIM)
                self.screen.blit(dt_s, (rect.right - pad - dt_s.get_width(),
                                        rect.centery - dt_s.get_height() // 2))

            elif row['kind'] == 'loss':
                rect = pygame.Rect(x0, y, entry_w, row['h'])
                rc   = self._char_res_color(row['char'])
                if rc:
                    bar_bg  = tuple(min(255, int(c * 0.18 + 12)) for c in rc)
                    bar_brd = tuple(min(255, int(c * 0.40 + 10)) for c in rc)
                else:
                    bar_bg, bar_brd = (50, 44, 58), (75, 68, 88)
                pygame.draw.rect(self.screen, bar_bg,  rect, border_radius=8)
                pygame.draw.rect(self.screen, bar_brd, rect, 1, border_radius=8)
                # Zeile 1: Charaktername links, Datum rechts
                ct = self.font_big.render(TCard(row['char']), True, TEXT_LIGHT)
                self.screen.blit(ct, (rect.x + pad, rect.y + 10))
                dt_s = self.font_label.render(row['date'], True, TEXT_DIM)
                self.screen.blit(dt_s, (rect.right - pad - dt_s.get_width(), rect.y + 13))
                # Zeile 2: "Gestoppt durch …" rechts
                sb_txt = T('hs_loss_stopped_by',
                           danger=row['dname'], lvl=row['lvl'], runde=row['runde'])
                sb_s = self.font_label.render(sb_txt, True, (180, 120, 120))
                self.screen.blit(sb_s, (rect.right - pad - sb_s.get_width(), rect.y + 35))

        if total_rows > 0:
            self._draw_scrollbar(x0 + entry_w + 10, list_y0, list_y1,
                                 total_rows, per_page, scroll_offset)
        self.screen.set_clip(None)

        # ── [DEBUG] Highscores modifizieren ───────────────────────────────────
        if show_debug:
            dbg_y    = HEIGHT - 91 - 73 - 8
            dbg_rect = pygame.Rect((WIDTH - btn_w) // 2, dbg_y, btn_w, 73)
            dbg_hov  = (hover_key == 'debug_edit')
            pygame.draw.rect(self.screen,
                             (100, 80, 30) if dbg_hov else (70, 55, 20),
                             dbg_rect, border_radius=10)
            pygame.draw.rect(self.screen,
                             (220, 180, 60) if dbg_hov else (160, 130, 40),
                             dbg_rect, 2 if dbg_hov else 1, border_radius=10)
            dbg_txt = self.font_big.render(T('dbg_hs_modify'), True,
                                           (255, 230, 120))
            self.screen.blit(dbg_txt, (dbg_rect.centerx - dbg_txt.get_width() // 2,
                                       dbg_rect.centery - dbg_txt.get_height() // 2))
            rects.append((dbg_rect, 'debug_edit'))

        back_rect = self._back_button(hover_key)
        rects.append((back_rect, 'back'))
        return rects, per_page, total_rows

    def draw_hs_clear_confirm(self, hover_key, title=None, desc=None):
        """Halbdurchsichtiges Bestätigungs-Overlay für 'Scores löschen'.

        `title`/`desc` überschreiben die Standardtexte – so nutzt auch das
        Optionen-Menü („Fortschritt löschen") denselben Dialog. `desc` darf
        mehrere Zeilen brauchen; der Dialog wächst dann mit."""
        title = title or T('hs_confirm_title')
        desc  = desc  or T('hs_confirm_desc')

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        dlg_w  = 420
        lines  = self._wrap_text(desc, self.font_label, dlg_w - 48, max_lines=3)
        dlg_h  = 200 + max(0, len(lines) - 1) * (self.font_label.get_height() + 4)
        dlg_x = (WIDTH - dlg_w) // 2
        dlg_y = (HEIGHT - dlg_h) // 2
        dlg   = pygame.Rect(dlg_x, dlg_y, dlg_w, dlg_h)
        pygame.draw.rect(self.screen, (55, 48, 68), dlg, border_radius=14)
        pygame.draw.rect(self.screen, (140, 60, 60), dlg, 2, border_radius=14)

        ts = self.font_big.render(title, True, (255, 180, 180))
        self.screen.blit(ts, (dlg.centerx - ts.get_width() // 2, dlg_y + 28))
        ly = dlg_y + 76
        for line in lines:
            ds = self.font_label.render(line, True, TEXT_DIM)
            self.screen.blit(ds, (dlg.centerx - ds.get_width() // 2, ly))
            ly += self.font_label.get_height() + 4

        btn_w, btn_h = 160, 52
        gap          = 20
        total_bw     = btn_w * 2 + gap
        bx           = dlg.centerx - total_bw // 2
        by           = dlg_y + dlg_h - btn_h - 22

        yes_rect = pygame.Rect(bx, by, btn_w, btn_h)
        no_rect  = pygame.Rect(bx + btn_w + gap, by, btn_w, btn_h)

        yes_hov  = (hover_key == 'confirm_yes')
        no_hov   = (hover_key == 'confirm_no')

        pygame.draw.rect(self.screen,
                         (160, 50, 50) if yes_hov else (110, 35, 35),
                         yes_rect, border_radius=8)
        pygame.draw.rect(self.screen,
                         (230, 90, 90) if yes_hov else (180, 60, 60),
                         yes_rect, 2 if yes_hov else 1, border_radius=8)
        yt = self.font_label.render(T('hs_confirm_yes'), True, (255, 200, 200))
        self.screen.blit(yt, (yes_rect.centerx - yt.get_width() // 2,
                              yes_rect.centery - yt.get_height() // 2))

        pygame.draw.rect(self.screen,
                         (100, 95, 115) if no_hov else (65, 60, 78),
                         no_rect, border_radius=8)
        pygame.draw.rect(self.screen,
                         (165, 155, 185) if no_hov else (100, 90, 112),
                         no_rect, 2 if no_hov else 1, border_radius=8)
        nt = self.font_label.render(T('hs_confirm_no'), True, TEXT_LIGHT)
        self.screen.blit(nt, (no_rect.centerx - nt.get_width() // 2,
                              no_rect.centery - nt.get_height() // 2))

        return [(yes_rect, 'confirm_yes'), (no_rect, 'confirm_no')]

    def draw_hs_editor(self, scores, hover_key, scroll_offset=0):
        """Debug-Editor: Score-Liste mit Bearbeiten/Löschen-Buttons."""
        self._draw_menu_header(T('dbg_hs_edit'))
        btn_w    = min(650, WIDTH - 120)
        entry_h  = 56
        gap      = 10
        stride   = entry_h + gap
        list_y0  = 118
        list_y1  = HEIGHT - 91 - 73 - 8 - 16
        x0       = (WIDTH - btn_w) // 2
        pad      = 14
        per_page = max(1, (list_y1 - list_y0) // stride)
        rects    = []

        act_w = 58   # Breite Edit/Del-Buttons
        row_w = btn_w - 2 * act_w - 2 * 6

        self.screen.set_clip(pygame.Rect(0, list_y0, WIDTH, list_y1 - list_y0))
        if not scores:
            nt = self.font_big.render(T('dbg_hs_empty'), True, TEXT_DIM)
            self.screen.blit(nt, ((WIDTH - nt.get_width()) // 2, list_y0 + 40))
        else:
            visible = scores[scroll_offset: scroll_offset + per_page]
            for i, (score, char_name, date_str) in enumerate(visible):
                abs_idx = scroll_offset + i
                y       = list_y0 + i * stride
                row     = pygame.Rect(x0, y, row_w, entry_h)
                rc      = self._char_res_color(char_name)
                if rc:
                    bg  = tuple(min(255, int(c * 0.22 + 18)) for c in rc)
                    brd = tuple(min(255, int(c * 0.50 + 15)) for c in rc)
                else:
                    bg, brd = (60, 55, 72), (90, 82, 105)
                pygame.draw.rect(self.screen, bg,  row, border_radius=8)
                pygame.draw.rect(self.screen, brd, row, 1, border_radius=8)

                st = self.font_label.render(T('dbg_hs_points', n=abs_idx+1, score=score), True, TEXT_LIGHT)
                self.screen.blit(st, (row.x + pad, row.centery - st.get_height() // 2))
                ct = self.font_label.render(TCard(char_name), True, TEXT_DIM)
                self.screen.blit(ct, (row.centerx - ct.get_width() // 2,
                                      row.centery - ct.get_height() // 2))
                dt_s = self.font_label.render(date_str, True, TEXT_DIM)
                self.screen.blit(dt_s, (row.right - pad - dt_s.get_width(),
                                        row.centery - dt_s.get_height() // 2))

                edit_rect = pygame.Rect(x0 + row_w + 6, y, act_w, entry_h)
                del_rect  = pygame.Rect(x0 + row_w + 6 + act_w + 6, y, act_w, entry_h)

                for rect, key, lbl, base_c, hov_c in [
                    (edit_rect, ('edit', abs_idx), 'Edit', (50, 80, 130), (80, 120, 200)),
                    (del_rect,  ('delete', abs_idx), 'Del', (100, 35, 35), (160, 55, 55)),
                ]:
                    hov = (hover_key == key)
                    pygame.draw.rect(self.screen, hov_c if hov else base_c,
                                     rect, border_radius=6)
                    t = self.font_label.render(lbl, True, TEXT_LIGHT)
                    self.screen.blit(t, (rect.centerx - t.get_width() // 2,
                                        rect.centery - t.get_height() // 2))
                    rects.append((rect, key))

            self._draw_scrollbar(x0 + btn_w + 10, list_y0, list_y1,
                                 len(scores), per_page, scroll_offset)
        self.screen.set_clip(None)

        # "Eintrag hinzufügen" – direkt über dem Zurück-Knopf
        add_y    = HEIGHT - 91 - 73 - 8
        add_rect = pygame.Rect((WIDTH - btn_w) // 2, add_y, btn_w, 73)
        add_hov  = (hover_key == 'add')
        pygame.draw.rect(self.screen,
                         (40, 90, 55) if add_hov else (28, 65, 38),
                         add_rect, border_radius=10)
        pygame.draw.rect(self.screen,
                         (80, 200, 110) if add_hov else (55, 145, 75),
                         add_rect, 2 if add_hov else 1, border_radius=10)
        at = self.font_big.render(T('dbg_hs_add'), True, (160, 240, 180))
        self.screen.blit(at, (add_rect.centerx - at.get_width() // 2,
                              add_rect.centery - at.get_height() // 2))
        rects.append((add_rect, 'add'))

        back_rect = self._back_button(hover_key)
        rects.append((back_rect, 'back'))
        return rects, per_page

    def draw_hs_entry_dialog(self, fields, focus, dropdown_open=False, mouse_pos=(-1, -1)):
        """Modal-Overlay: Eingabemaske fuer einen Highscore-Eintrag.
        fields = [score_str, char_str, date_str]
        focus = 0 (Score) / 1 (Charakter-Dropdown) / 2 (Datum)
        dropdown_open: True wenn das Charakter-Dropdown ausgeklappt ist.
        mouse_pos: aktuelle Mausposition für Hover-Hervorhebung im Dropdown."""
        char_names = [c['name'] for c in CHARACTERS if not c.get('hidden')]

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))

        dlg_w, dlg_h = 1000, 620
        dlg_x = (WIDTH  - dlg_w) // 2
        dlg_y = (HEIGHT - dlg_h) // 2
        dlg   = pygame.Rect(dlg_x, dlg_y, dlg_w, dlg_h)
        pygame.draw.rect(self.screen, (55, 48, 68), dlg, border_radius=18)
        pygame.draw.rect(self.screen, (100, 90, 120), dlg, 2, border_radius=18)

        title = self.font_huge.render(T('dbg_hs_entry'), True, TEXT_LIGHT)
        self.screen.blit(title, (dlg.centerx - title.get_width() // 2, dlg_y + 30))

        pad      = 50          # seitlicher Innenabstand
        field_w  = dlg_w - 2 * pad
        field_h  = 66
        lbl_gap  = 8           # Abstand Label → Feld
        unit_gap = 32          # Abstand Feld-Ende → nächstes Label
        lbl_h    = self.font_big.get_height()
        stride   = lbl_h + lbl_gap + field_h + unit_gap
        fy_start = dlg_y + 100  # y des ersten Labels

        rects             = []
        char_field_bottom = 0   # für Dropdown-Positionierung

        field_defs = [
            (0, T('dbg_hs_f_score'), fields[0], False),
            (1, T('dbg_hs_f_char'),  fields[1], True),
            (2, T('dbg_hs_f_date'),  fields[2], False),
        ]

        for i, lbl, val, is_dropdown in field_defs:
            label_y  = fy_start + i * stride
            field_y  = label_y + lbl_h + lbl_gap
            is_focus = (i == focus)

            lbl_surf = self.font_big.render(lbl, True, TEXT_DIM)
            self.screen.blit(lbl_surf, (dlg_x + pad, label_y))
            frect = pygame.Rect(dlg_x + pad, field_y, field_w, field_h)

            if is_dropdown:
                char_field_bottom = field_y + field_h
                is_open = dropdown_open and is_focus
                brd_col = (140, 170, 230) if is_focus else (90, 82, 105)
                bg_col  = (70, 65, 90) if is_open else ((70, 65, 85) if is_focus else (55, 50, 68))
                pygame.draw.rect(self.screen, bg_col, frect, border_radius=9)
                pygame.draw.rect(self.screen, brd_col, frect, 2 if is_focus else 1, border_radius=9)
                display = val if val else '(auswaehlen)'
                vt = self.font_big.render(display, True, TEXT_LIGHT if val else TEXT_DIM)
                self.screen.blit(vt, (frect.x + 14, frect.centery - vt.get_height() // 2))
                hint = self.font_label.render('[klicken]', True, TEXT_DIM)
                self.screen.blit(hint, (frect.right - hint.get_width() - 14,
                                        frect.centery - hint.get_height() // 2))
                rects.append((frect, ('focus', i)))
            else:
                pygame.draw.rect(self.screen,
                                 (70, 65, 85) if is_focus else (55, 50, 68),
                                 frect, border_radius=9)
                pygame.draw.rect(self.screen,
                                 (140, 170, 230) if is_focus else (90, 82, 105),
                                 frect, 2 if is_focus else 1, border_radius=9)
                display_val = val + ('|' if is_focus else '')
                vt = self.font_big.render(display_val, True, TEXT_LIGHT)
                self.screen.blit(vt, (frect.x + 14, frect.centery - vt.get_height() // 2))
                rects.append((frect, ('focus', i)))

        # ── Buttons ───────────────────────────────────────────────────────────
        btn_w_d, btn_h_d = 300, 68
        gap_d   = 30
        bx      = dlg.centerx - (btn_w_d * 2 + gap_d) // 2
        by      = dlg_y + dlg_h - btn_h_d - 28

        save_rect   = pygame.Rect(bx, by, btn_w_d, btn_h_d)
        cancel_rect = pygame.Rect(bx + btn_w_d + gap_d, by, btn_w_d, btn_h_d)

        for rect, key, lbl, base_c, txt_c in [
            (save_rect,   'save',   'Speichern', (40, 90, 55), (160, 240, 180)),
            (cancel_rect, 'cancel', 'Abbrechen', (65, 60, 78), TEXT_LIGHT),
        ]:
            pygame.draw.rect(self.screen, base_c, rect, border_radius=10)
            t = self.font_big.render(lbl, True, txt_c)
            self.screen.blit(t, (rect.centerx - t.get_width() // 2,
                                 rect.centery - t.get_height() // 2))
            rects.append((rect, key))

        # ── Charakter-Dropdown zuletzt → liegt immer ganz vorne ──────────────
        if dropdown_open and focus == 1:
            item_h  = 46
            gap_dp  = 4
            dp_w    = field_w
            dp_x    = dlg_x + pad
            dp_y    = char_field_bottom + 6
            total_h = len(char_names) * (item_h + gap_dp) - gap_dp
            # Falls nicht genug Platz nach unten: nach oben klappen
            if dp_y + total_h > HEIGHT - 20:
                char_field_top = fy_start + stride + lbl_h + lbl_gap
                dp_y = char_field_top - 6 - total_h
            bg_rect = pygame.Rect(dp_x - 3, dp_y - 3, dp_w + 6, total_h + 6)
            pygame.draw.rect(self.screen, (35, 29, 46), bg_rect, border_radius=10)
            pygame.draw.rect(self.screen, (130, 118, 158), bg_rect, 2, border_radius=10)
            for j, name in enumerate(char_names):
                iy      = dp_y + j * (item_h + gap_dp)
                irect   = pygame.Rect(dp_x, iy, dp_w, item_h)
                is_cur  = (name == fields[1])
                is_hov  = irect.collidepoint(mouse_pos)
                rc      = self._char_res_color(name)
                if rc:
                    mult    = 0.55 if is_hov else 0.32
                    item_bg = tuple(min(255, int(c * mult + 22)) for c in rc)
                else:
                    if is_hov:
                        item_bg = (92, 86, 112)
                    else:
                        item_bg = (72, 66, 88) if is_cur else (55, 50, 68)
                pygame.draw.rect(self.screen, item_bg, irect, border_radius=7)
                if is_hov:
                    pygame.draw.rect(self.screen, (210, 220, 255), irect, 3, border_radius=7)
                elif is_cur:
                    pygame.draw.rect(self.screen, (140, 170, 230), irect, 2, border_radius=7)
                nt = self.font_big.render(name, True, TEXT_LIGHT)
                self.screen.blit(nt, (irect.x + 14, irect.centery - nt.get_height() // 2))
                rects.append((irect, ('char', name)))

        return rects

    # ── Spielstand laden ──────────────────────────────────────────────────────

    def draw_load_screen(self, saves_list, hover_key, scroll_offset=0):
        """saves_list = [(path, meta), ...] sortiert nach Datum desc."""
        self._draw_menu_header(T('load_title'))
        entry_w  = min(660, WIDTH - 160)
        entry_h  = 76
        gap      = 12
        stride   = entry_h + gap
        list_y0  = 118
        list_y1  = HEIGHT - 84 - 16
        x0       = (WIDTH - entry_w) // 2
        per_page = max(1, (list_y1 - list_y0) // stride)
        rects    = []

        self.screen.set_clip(pygame.Rect(0, list_y0, WIDTH, list_y1 - list_y0))
        if not saves_list:
            nt = self.font_big.render(T('load_empty'), True, TEXT_DIM)
            self.screen.blit(nt, ((WIDTH - nt.get_width()) // 2, list_y0 + 40))
        else:
            for i, (path, meta) in enumerate(
                    saves_list[scroll_offset: scroll_offset + per_page]):
                y    = list_y0 + i * stride
                rect = pygame.Rect(x0, y, entry_w, entry_h)
                hov  = (hover_key == path)
                rc   = self._char_res_color(meta.get('char_name', ''))
                if rc:
                    if hov:
                        bg  = tuple(min(255, int(c * 0.40 + 25)) for c in rc)
                        brd = tuple(min(255, int(c * 0.75 + 15)) for c in rc)
                    else:
                        bg  = tuple(min(255, int(c * 0.22 + 18)) for c in rc)
                        brd = tuple(min(255, int(c * 0.50 + 15)) for c in rc)
                else:
                    bg  = (100, 95, 115) if hov else (65, 60, 78)
                    brd = (165, 155, 185) if hov else (100, 90, 112)
                pygame.draw.rect(self.screen, bg, rect, border_radius=10)
                pygame.draw.rect(self.screen, brd, rect, 2 if hov else 1, border_radius=10)
                lbl = self.font_big.render(meta['char_name'], True, TEXT_LIGHT)
                dt  = self.font_label.render(meta['datetime'], True, TEXT_DIM)
                self.screen.blit(lbl, (rect.x + 20, rect.y + 10))
                self.screen.blit(dt,  (rect.x + 20, rect.y + 46))
                rects.append((rect, path))
            self._draw_scrollbar(x0 + entry_w + 10, list_y0, list_y1,
                                 len(saves_list), per_page, scroll_offset)
        self.screen.set_clip(None)
        back_rect = self._back_button(hover_key)
        rects.append((back_rect, 'back'))
        return rects, per_page

    # ── In-Game System-Buttons ────────────────────────────────────────────────

    def draw_ingame_system_buttons(self, save_flash_t, save_blocked, mx, my, hide_save=False):
        # Klein, unten links
        btn_h      = 36
        btn_y      = HEIGHT - btn_h - 8
        if hide_save:
            save_rect  = None
            leave_rect = pygame.Rect(8, btn_y, 152, btn_h)
        else:
            save_rect  = pygame.Rect(8,   btn_y, 160, btn_h)
            leave_rect = pygame.Rect(176, btn_y, 152, btn_h)
        leave_hov  = leave_rect.collidepoint(mx, my)

        if save_rect is not None:
            save_hov = save_rect.collidepoint(mx, my) and not save_blocked
            if save_flash_t > 0:
                t   = min(1.0, save_flash_t * 2.5)
                bg  = (int(65*(1-t) + 30*t), int(60*(1-t) + 170*t), int(78*(1-t) + 55*t))
                brd = (80, 220, 80)
            elif save_blocked:
                bg  = (42, 40, 52)
                brd = (66, 62, 78)
            elif save_hov:
                bg  = (92, 87, 110)
                brd = (155, 145, 178)
            else:
                bg  = (65, 60, 78)
                brd = (100, 90, 112)
            pygame.draw.rect(self.screen, bg, save_rect, border_radius=6)
            pygame.draw.rect(self.screen, brd, save_rect, 1, border_radius=6)
            sc  = TEXT_DIM if (save_blocked and save_flash_t == 0) else TEXT_LIGHT
            stx = self.font_small.render(T('ingame_save'), True, sc)
            self.screen.blit(stx, (save_rect.centerx - stx.get_width() // 2,
                                    save_rect.centery - stx.get_height() // 2))

        bg_l  = (110, 50, 50) if leave_hov else (80, 38, 38)
        brd_l = (200, 85, 85) if leave_hov else (130, 62, 62)
        pygame.draw.rect(self.screen, bg_l, leave_rect, border_radius=6)
        pygame.draw.rect(self.screen, brd_l, leave_rect, 1, border_radius=6)
        ltx = self.font_small.render(T('ingame_leave'), True, TEXT_LIGHT)
        self.screen.blit(ltx, (leave_rect.centerx - ltx.get_width() // 2,
                                leave_rect.centery - ltx.get_height() // 2))

        # „?" – Spielzug-Übersicht. Klein und quadratisch direkt rechts daneben.
        help_rect = pygame.Rect(leave_rect.right + 8, btn_y, btn_h, btn_h)
        help_hov  = help_rect.collidepoint(mx, my)
        bg_h  = (92, 87, 110) if help_hov else (65, 60, 78)
        brd_h = (155, 145, 178) if help_hov else (100, 90, 112)
        pygame.draw.rect(self.screen, bg_h,  help_rect, border_radius=6)
        pygame.draw.rect(self.screen, brd_h, help_rect, 1, border_radius=6)
        htx = self.font_big.render('?', True, TEXT_LIGHT)
        self.screen.blit(htx, (help_rect.centerx - htx.get_width() // 2,
                               help_rect.centery - htx.get_height() // 2))
        return save_rect, leave_rect, help_rect

    # ── Spielzug-Übersicht („?") ─────────────────────────────────────────────
    #
    # Legt sich OHNE Abdunklung übers laufende Brett: der Spieler soll sehen,
    # worauf gezeigt wird. Je anklickbarer Fläche ein Strich und ein kurzer
    # Satz – die genauen Abläufe stehen anderswo (Schrittleiste, Tooltips),
    # hier geht es nur um „was kann ich anklicken und was kostet es".
    #
    # Einträge: (ankerpunkte, kastenmitte, textschlüssel, kosten, sichtbar).
    # ankerpunkte: Liste – ein Kasten darf auf mehrere gleichartige Flächen
    # zeigen (die zwei Speicherslots).
    # kosten: [(ressource, beschriftung, zurueck)] – zurueck=True zeichnet das
    # Recycling-Symbol, die Ressource kommt also als KARTE wieder.
    # sichtbar: Name eines tutorial_hide_-Gates; ist es gesetzt, fehlt das Ziel
    # gerade auf dem Brett und der Kasten zeigte ins Leere.
    def _help_callouts(self, gs):
        space_r, enter_r = self.action_button_rects()
        alle = [
            ([(SLOT_X[2] + CARD_W // 2, UPPER_ROW_Y + CARD_H - 40)],
             (560, 430), 'help_slots', [], None),
            ([(SLOT_X[3] + CARD_W // 2, SWAP_GAP_TOP + SWAP_HANDLE_H // 2)],
             (620, 190), 'help_swap', [('kontakt', '1', False)], None),
            ([(WEITERE_X + CARD_W // 2, WEITERE_Y + CARD_H // 2)],
             (1520, 250), 'help_ferne', [('kultist', '5', True)],
             'tutorial_hide_weitere'),
            ([(ARCHIV_X + CARD_W // 2, ARCHIV_Y + CARD_H // 2)],
             (1520, 600), 'help_archiv', [('kontakt', '1', False)],
             'tutorial_hide_archiv'),
            # Beide Speicherslots: ein Kasten, zwei Striche. Das Geld ist NICHT
            # recycelt – es kommt nur beim Wieder-Sperren zurück, nicht als
            # Karte über die Ablage.
            ([(x + CARD_W // 2, STORE_Y + CARD_H - 30) for x in STORE_X],
             (1690, 1010), 'help_storage', [('geld', '5/10', False)],
             'tutorial_hide_storage'),
            ([space_r.midbottom], (1090, 1010), 'help_space', [], None),
            ([enter_r.midbottom], (1370, 1010), 'help_enter', [], None),
        ]
        return [e for e in alle
                if e[4] is None or not getattr(gs, e[4], False)]

    def draw_help_overlay(self, gs):
        for anker, mitte, key, kosten, _ in self._help_callouts(gs):
            self._draw_help_callout(anker, mitte, T(key), kosten)

    _HELP_R = 13          # Radius der Kostenkreise im Kasten

    def _draw_help_callout(self, anker_liste, mitte, text, kosten):
        pad   = 10
        font  = self.font_label
        ts    = font.render(text, True, TEXT_LIGHT)
        kw    = 0
        if kosten:
            kw = sum(self._HELP_R * 2 + 8 + font.size(lbl)[0] + 12
                     for _, lbl, _ in kosten)
        w = ts.get_width() + kw + pad * 2
        h = max(ts.get_height(), self._HELP_R * 2) + pad * 2
        box = pygame.Rect(mitte[0] - w // 2, mitte[1] - h // 2, w, h)
        box.clamp_ip(pygame.Rect(6, 6, WIDTH - 12, HEIGHT - 12))

        # Striche zuerst: sie sollen unter dem Kasten enden, nicht auf ihm.
        for anker in anker_liste:
            start = self._rect_edge_point(box, anker)
            pygame.draw.line(self.screen, (240, 225, 140), start, anker, 2)
            pygame.draw.circle(self.screen, (240, 225, 140), anker, 5)

        bg = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
        bg.fill((22, 18, 30, 250))
        self.screen.blit(bg, box.topleft)
        pygame.draw.rect(self.screen, (240, 225, 140), box, 2, border_radius=8)

        x = box.x + pad
        self.screen.blit(ts, (x, box.centery - ts.get_height() // 2))
        x += ts.get_width() + (12 if kosten else 0)
        for res, lbl, zurueck in kosten:
            cx = x + self._HELP_R
            self.draw_circle_resource(res, cx, box.centery, radius=self._HELP_R)
            if zurueck:
                self.draw_card_to_discard(cx, box.centery, self._HELP_R)
            ls = font.render(lbl, True, TEXT_LIGHT)
            self.screen.blit(ls, (cx + self._HELP_R + 6,
                                  box.centery - ls.get_height() // 2))
            x = cx + self._HELP_R + 6 + ls.get_width() + 12

    @staticmethod
    def _rect_edge_point(box, ziel):
        """Punkt auf dem Kastenrand in Richtung ziel – Startpunkt des Strichs."""
        cx, cy = box.center
        dx, dy = ziel[0] - cx, ziel[1] - cy
        if dx == 0 and dy == 0:
            return box.center
        sx = (box.w / 2) / abs(dx) if dx else float('inf')
        sy = (box.h / 2) / abs(dy) if dy else float('inf')
        s  = min(sx, sy)
        return int(cx + dx * s), int(cy + dy * s)

    # ── Quit-Bestätigung ──────────────────────────────────────────────────────

    def draw_quit_confirm_overlay(self, hover_btn):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 185))
        self.screen.blit(ov, (0, 0))
        bw, bh = 580, 230
        bx = (WIDTH  - bw) // 2
        by = (HEIGHT - bh) // 2
        box = pygame.Rect(bx, by, bw, bh)
        pygame.draw.rect(self.screen, (55, 48, 68), box, border_radius=14)
        pygame.draw.rect(self.screen, (120, 100, 140), box, 2, border_radius=14)
        title = self.font_big.render(T('quit_title'), True, TEXT_LIGHT)
        sub   = self.font_label.render(T('quit_sub'), True, TEXT_DIM)
        self.screen.blit(title, (box.centerx - title.get_width() // 2, by + 28))
        self.screen.blit(sub,   (box.centerx - sub.get_width()   // 2, by + 72))
        bw2, bh2 = 200, 50
        gap = 22
        ok_rect     = pygame.Rect(box.centerx - bw2 - gap // 2, by + 142, bw2, bh2)
        cancel_rect = pygame.Rect(box.centerx + gap // 2,       by + 142, bw2, bh2)
        ok_hov  = (hover_btn == 'ok')
        can_hov = (hover_btn == 'cancel')
        pygame.draw.rect(self.screen, (115, 48, 48) if ok_hov else (82, 35, 35),
                         ok_rect, border_radius=8)
        pygame.draw.rect(self.screen, (210, 80, 80) if ok_hov else (145, 58, 58),
                         ok_rect, 2, border_radius=8)
        ot = self.font_big.render(T('quit_yes'), True, TEXT_LIGHT)
        self.screen.blit(ot, (ok_rect.centerx - ot.get_width() // 2,
                              ok_rect.centery - ot.get_height() // 2))
        pygame.draw.rect(self.screen, (100, 95, 115) if can_hov else (65, 60, 78),
                         cancel_rect, border_radius=8)
        pygame.draw.rect(self.screen, (165, 155, 185) if can_hov else (100, 90, 112),
                         cancel_rect, 2 if can_hov else 1, border_radius=8)
        ct = self.font_big.render(T('quit_cancel'), True, TEXT_LIGHT)
        self.screen.blit(ct, (cancel_rect.centerx - ct.get_width() // 2,
                              cancel_rect.centery - ct.get_height() // 2))
        return ok_rect, cancel_rect
