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
from cards import (razzia_cost, make_insert_card, FLAG_DISPLAY, FLAG_TIP_BY_KEY,
                   resource_card_title)
from config import (
    WIDTH, HEIGHT,
    BG_COLOR, PANEL_BG, CARD_BG, CARD_BG_SELECTED, CARD_BG_UNAFFORDABLE, CARD_BG_PASSIVE,
    CARD_DANGER_BG, CARD_GOD_BG, CARD_GOD_BG_DARK, CARD_RESOURCE_BG, CARD_BORDER, CARD_BORDER_SELECTED,
    CARD_BACK_COLOR, CARD_BACK_BORDER, TEXT_DARK, TEXT_LIGHT, TEXT_DIM, BAR_LINE,
    LOCKED_SLOT_BG, LOCKED_SLOT_BORDER,
    RESOURCE_COLORS, RES_NAMES, RES_ORDER,
    CARD_W, CARD_H, RES_R,
    UPPER_ROW_Y, LOWER_ROW_Y,
    SLOT_X, SLOT_Y, DRAW_X, DRAW_Y, DISC_X, DISC_Y,
    WEITERE_X, WEITERE_Y, ARCHIV_X, ARCHIV_Y,
    SLOT_WISSEN_THRESHOLDS, SLOT_COUNT,
    RESOURCE_BAR_Y, RESOURCE_BAR_X, RESOURCE_BAR_SPACING,
    PILE_DIVIDER_X,
    CT_OPTION, CT_RESOURCE, CT_DANGER, CT_GOD, CT_CHOICE,
    ABREISE_BTN_X, ABREISE_BTN_Y, ABREISE_BTN_W, ABREISE_BTN_H,
    STORE_X, STORE_Y, STORE_COSTS,
    RESOLUTIONS, RESOLUTION_LABELS,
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
                      CHARACTERS, KOMBI_GROUPS, SPIEGEL_SCHLIFF_BASIS)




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
        self.font_uses     = pygame.font.SysFont('arial', 22, bold=True)
        self.font_res_num  = pygame.font.SysFont('arial', 60, bold=True)
        self.font_res_name = pygame.font.SysFont('arial', 32)
        self.font_res_diff = pygame.font.SysFont('arial', 35)
        self.font_lv_big   = pygame.font.SysFont('arial', 36, bold=True)
        self.font_lv_tiny  = pygame.font.SysFont('arial', 20, bold=True)
        self.slot_rects         = []
        self.storage_slot_rects = []   # [(si, rect), ...]
        self.storage_refund_btn_rects = []   # [(si, rect), ...] "Erhalte …"-Knöpfe (aktive leere Slots)
        self.weitere_rect       = None
        self.archiv_rect    = None
        self.abreise_btn_rect   = None
        self._verdacht_now           = 0       # aktueller Verdacht (für Razzia-Kostenanzeige)
        self._verdacht_gefahr_now    = 0       # aktueller Verdacht-Gefahr-Level (für polizei_bedingung)
        self._beschlagnahmung_target = (None, 0)  # (res, count) dynamische Beschlagnahmungskosten
        self._wiederverwertung_active = False  # True wenn Wiederverwertung sichtbar im Slot
        self._gs_ref                 = None    # GameState-Referenz für effective_inputs/outputs
        self._auto_commit_lethal     = False   # Cache: würde commit_turn tödlich sein
        self._flag_tag_rects  = []  # [(rect, flag_key, card)] – für Hover-Tooltips
        self._card_ref_rects  = []  # [(rect, card_key)] – Hover-Vorschau für Kartennamen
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

    def _flag_tooltip_text(self, key, card):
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

    def draw_flag_tooltips(self):
        """Zeigt beim Hovern über einen Flag-Tag eine kurze Erklärung."""
        if not self._flag_tag_rects:
            return
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)
        for trect, key, card in self._flag_tag_rects:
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
        Sonst → generische Formel [Verdacht] × 5 · #[Kultist]."""
        chosen_k, is_concrete = self._raserei_kultist_for(card)
        if is_concrete:
            amount = chosen_k * 5
            if amount > 0:
                self.draw_resource_group(
                    [('verdacht', amount, False)], cx, cy, max_w=max_w, small=small)
            return

        r = self._small_circle_dims()[0] if small else RES_R
        gap = 6
        ts_m = self.font_big.render("× 5 ·", True, (255, 255, 255))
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
            if reason == 'zu_viel_verdacht':
                msg = T('polizei_warn_trubel')
            else:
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
                    # Kartenname → Hover-Zoom-Vorschau der referenzierten Karte.
                    self._card_ref_rects.append((rect, tip[len('cardref:'):]))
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
        # Rote Diktatur: Beschlagnahmung-Eintrag live ausblenden wenn kein ∞-Ziel.
        if getattr(card, 'raeterepublik_dynamic', False) and self._gs_ref is not None:
            if self._gs_ref._beschlagnahmung_target()[0] is None:
                folge_list = [e for e in folge_list
                              if not (isinstance(e, tuple) and e and e[0] == 'beschlagnahmung')]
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
        formel = KOMBI_GROUPS[gid].get('formel')
        if not formel:
            mnames = [TCard(INSERT_CARD_DATA.get(k, {}).get('name', k))
                      for k in KOMBI_GROUPS[gid]['members']]
            dnames = [TCard(INSERT_CARD_DATA.get(e[0], {}).get('name', e[0]))
                      for e in KOMBI_GROUPS[gid]['folgekarten']
                      if e and e[0] in INSERT_CARD_DATA]
            formel = " + ".join(mnames) + " = " + " + ".join(dnames)
        formel = TCard(formel)
        segments = []
        for tok in re.split(r'(\s\+\s|\s=\s)', formel):
            if tok in (' + ', ' = '):
                segments.append([tok, kombi_col, 'sym_kombi'])
            elif tok:
                segments.append([tok, kombi_col, None])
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

    def _count_effect_lines(self, card, eff_w=None, s=1):
        """Zählt die Effekt-Textzeilen unten auf der Karte (muss mit dem
        bottom_line-Zeichenblock in draw_card übereinstimmen). Dient nur der
        Kompakt-Entscheidung für die Ressourcenkreise."""
        if card.card_type == CT_RESOURCE:
            return 0
        n = 0
        if getattr(card, 'extra', None) in (
                'erleuchtung', 'erleuchtung_discard', 'swap_io', 'wissen_floor_20'):
            n += 1
        if getattr(card, 'extra', None) is not None and card.extra.startswith('boost_uses'):
            n += 1
        if card.name in ('Prophet', 'Großer Seher'):
            n += 1
        if getattr(card, 'vertreibt_erleuchtung', False):
            n += 1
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
        if getattr(card, 'mond_danger', False):
            n += 2
        if getattr(card, 'unsägliches_verlangen', False):
            n += 1
        danger_mods = getattr(card, 'danger_mods', [])
        if danger_mods and not getattr(card, 'mond_danger', False):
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
        top_lines = self._wrap_text(TCard(card.choice_top.get('name', '')),
                                    big, eff_w - 12, max_lines=2)
        ty = y + 6
        for ln in top_lines:
            s = big.render(ln, True, TEXT_DARK)
            self.screen.blit(s, (ox + 6, ty))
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
        # „m Zug/Züge": ersetzt die früheren zwei Chips GANZER ZUG und push(N+1).
        # m = eigener Zug + automatische Zusatzbestätigungen. Parametrisch,
        # deshalb hier gebaut statt über FLAG_DISPLAY.
        _zuege = getattr(card, 'zuege', 0)
        if _zuege >= 1:
            _zcol = (210, 160, 90) if dark_bg else (160, 100, 20)
            _wort = T('zug_singular') if _zuege == 1 else T('zug_plural')
            tag_specs.append(('zuege', f"{_zuege} {_wort}", _zcol))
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
            compact_io = (rows_in_n + rows_out_n) * row_px_n + int(8*s) > avail

            rows_in  = _io_rows(total_in,  n_in_items,  compact_io)
            rows_out = _io_rows(total_out, n_out_items, compact_io)
            _sr, _sg = self._small_circle_dims()
            row_px   = (_sr * 2 + _sg) if compact_io else row_px_n
            in_h     = rows_in  * row_px
            out_h    = rows_out * row_px
            PAD      = int(10*s)
            default_mid = y + header_h + (fx_bottom - (y + header_h) - int(10*s)) // 2
            mid_y = max(default_mid, y + header_h + in_h + PAD * 2)
            mid_y = min(mid_y, fx_bottom - out_h - PAD)
            mid_y = max(mid_y, y + header_h + PAD)
        else:
            compact_io = False
            fx_h = 0
            fx_bottom = y + h - 10
            mid_y = y + header_h + (h - header_h - 10) // 2

        if card.card_type != CT_RESOURCE:
            pygame.draw.line(self.screen, div_col,
                             (ox + int(8*s), mid_y), (ox + eff_w - int(8*s), mid_y),
                             max(1, int(2*s)))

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
                if (getattr(card, 'raeterepublik_dynamic', False)
                        and not eff_out_list and self._gs_ref is not None):
                    _lt = getattr(card, 'leer_text', '')
                    if _lt:
                        _lt_lines = self._wrap_text(TCard(_lt), self.font_tiny,
                                                    eff_w - int(16*s), max_lines=4)
                        _lt_col = (155, 140, 140)
                        _lt_y = output_cy - (len(_lt_lines) * int(14*s)) // 2
                        for _ll in _lt_lines:
                            _ls = self.font_tiny.render(_ll, True, _lt_col)
                            self.screen.blit(_ls, (ox + int(8*s), _lt_y))
                            _lt_y += int(14*s)

            # Effekttext: im kompakten Modus kleiner schreiben → mehr Platz,
            # mehr Zeichen passen rein (font_tiny wird für diesen Block ersetzt).
            _fx_saved_tiny = self.font_tiny
            if compact_io:
                self.font_tiny = self.font_micro

            bottom_line = y + h - int(20*s)
            if card.extra == 'erleuchtung':
                surf = self.font_tiny.render(T('card_fx_erleuchtung'), True, erl_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)
            elif card.extra == 'erleuchtung_discard':
                surf = self.font_tiny.render(T('card_fx_erleuchtung_discard'), True, erl_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)
            elif card.extra == 'swap_io':
                swap_col = (160, 200, 240) if dark_bg else (30, 80, 160)
                surf = self.font_tiny.render(
                    T('card_fx_swap_io'), True, swap_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)
            elif card.extra == 'wissen_floor_20':
                wis_col = (100, 180, 255) if dark_bg else (30, 80, 200)
                surf = self.font_tiny.render(T('card_fx_wissen_floor'), True, wis_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)
            elif card.extra is not None and card.extra.startswith('boost_uses'):
                # Eingespielter Ablauf / Bewährtes Vorgehen: +N Nutzungen für eine
                # gewählte Option (N spiegelt die tatsächliche Boost-Menge, siehe
                # gamestate: boost_uses2 = +5 in der Standardfassung, +2 in TEST).
                try:
                    _bn = int(card.extra[len('boost_uses'):])
                except ValueError:
                    _bn = 1
                if not config.TESTVERSION and card.extra == 'boost_uses2':
                    _bn = 5
                boost_col = (150, 210, 170) if dark_bg else (30, 110, 60)
                _bk = 'card_fx_boost_use' if _bn == 1 else 'card_fx_boost_uses'
                surf = self.font_tiny.render(T(_bk, n=_bn), True, boost_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)

            if getattr(card, 'vertreibt_erleuchtung', False):
                vert_col = (160, 120, 200) if dark_bg else (90, 50, 160)
                surf = self.font_tiny.render(T('card_fx_vertreibt_erl'), True, vert_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(16*s)

            if getattr(card, 'verdacht_razzia', False):
                lv  = getattr(card, 'danger_level', 1)
                vd  = self._verdacht_now
                col = (220, 80, 80)
                formula = self.font_tiny.render(
                    f"Verdacht {vd} × Lv.{lv} / 5 = {razzia_cost(vd, lv)}", True, col)
                self.screen.blit(formula, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(14*s)

            if getattr(card, 'polizei_bedingung', False):
                cond_col = (140, 200, 140) if dark_bg else (50, 120, 50)
                surf = self.font_tiny.render(T('card_fx_polizei_bedingung'), True, cond_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(14*s)

            if getattr(card, 'knochenverwertung', False) and self._gs_ref is not None:
                rabatt = getattr(self._gs_ref, '_knochenverwertung_rabatt', 0)
                knochen_col = (180, 130, 90) if dark_bg else (110, 70, 25)
                basis = next((cnt for res, cnt, _ in card.inputs if res == 'kultist'), 0)
                akt   = max(0, basis - rabatt)
                surf = self.font_tiny.render(
                    T('card_fx_knochenverwertung', rabatt=rabatt, akt=akt),
                    True, knochen_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(14*s)

            if (getattr(card, 'danger_for', None) == 'reliquie'
                    and not getattr(card, 'is_raecher', False)):
                lv = getattr(card, 'danger_level', 1)
                rel_col = (210, 130, 220) if dark_bg else (140, 50, 170)
                surf = self.font_tiny.render(
                    T('card_fx_raecher_spawn', lv=lv), True, rel_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(14*s)

            if getattr(card, 'statisch', False) or getattr(card, 'schwindend', False):
                lv = getattr(card, 'danger_level', 1)
                lines = []
                if getattr(card, 'schwindend', False):
                    schw_col = (140, 210, 160) if dark_bg else (30, 120, 60)
                    lines.append((T('card_fx_genutzt_gefahr'), schw_col))
                if getattr(card, 'statisch', False):
                    st_col = (215, 185, 125) if dark_bg else (130, 80, 20)
                    if getattr(card, 'danger_for', None) == 'querulant':
                        lines.append((T('card_fx_ungenutzt_verdacht_lv', lv=lv), st_col))
                    else:
                        lines.append((T('card_fx_ungenutzt_verdacht', lv=lv), st_col))
                    lines.append((T('card_fx_steigt_nicht'), st_col))
                for ln, col in reversed(lines):
                    surf = self.font_tiny.render(ln, True, col)
                    self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                    bottom_line -= int(13*s)

            # Mond-Gefahr: eigener Push-off-Block statt der generischen (ohne
            # Präfix irreführenden) danger_mods-Zeile. Nennt beide Effekte –
            # die Schwäche/Verletzung-Senkung UND das sonst unbeschriftete
            # Mond-Upgrade – jeweils als „Ungenutzt:"-Folge.
            if getattr(card, 'mond_danger', False):
                lv        = getattr(card, 'danger_level', 1)
                mond_good = (140, 210, 160) if dark_bg else (30, 120, 60)
                mond_bad  = (220, 60, 60)
                for ln, col in reversed([
                        (T('card_fx_mond_pushoff_1', lv=lv), mond_good),
                        (T('card_fx_mond_pushoff_2'),        mond_bad)]):
                    surf = self.font_tiny.render(ln, True, col)
                    self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                    bottom_line -= int(13*s)

            # Raserei (unsägliches Verlangen): Push-off-Folge unten ergänzen –
            # der mystische „Unsägliches Verlangen"-Tag erklärt den Effekt nicht.
            if getattr(card, 'unsägliches_verlangen', False):
                rsr_col = (225, 130, 95) if dark_bg else (170, 60, 20)
                surf = self.font_tiny.render(T('card_fx_raserei_pushoff'), True, rsr_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                bottom_line -= int(13*s)

            danger_mods = getattr(card, 'danger_mods', [])
            if danger_mods and not getattr(card, 'mond_danger', False):
                dmods_col    = (200, 160, 100) if dark_bg else (140, 80, 20)
                dmods_red    = (220, 60,  60)
                collapse = self._danger_mods_collapse_text(danger_mods)
                if collapse:
                    surf  = self.font_tiny.render(collapse, True, dmods_col)
                    self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                    bottom_line -= int(14*s)
                else:
                    pushoff_prefix = (T('card_fx_pushoff_prefix') + ' '
                                      if getattr(card, 'passiv', False) else '')
                    for entry in danger_mods:
                        if len(entry) == 3 and entry[1] == 'upgrade_n':
                            dres, _, n = entry
                            name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                            label = pushoff_prefix + T('card_fx_gefahr_upgrade', name=name_str, n=n)
                            col   = dmods_red
                        elif len(entry) == 3 and entry[1] == 'set':
                            dres, _, lv = entry
                            name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                            label = pushoff_prefix + T('card_fx_gefahr_set', name=name_str, lv=lv)
                            col   = dmods_col
                        else:
                            dres, delta = entry[0], entry[1]
                            name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                            sign  = '+' if delta > 0 else ''
                            label = pushoff_prefix + T('card_fx_gefahr_delta', name=name_str, sign=sign, delta=abs(delta))
                            col   = dmods_red if delta > 0 else dmods_col
                        surf = self.font_tiny.render(label, True, col)
                        self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                        bottom_line -= int(14*s)

            ungenutzt_mods = getattr(card, 'ungenutzt_danger_mods', [])
            if ungenutzt_mods:
                dmods_red = (220, 60, 60)
                prefix    = T('card_fx_pushoff_prefix') + ' '
                for entry in ungenutzt_mods:
                    if len(entry) == 3 and entry[1] == 'upgrade_n':
                        dres, _, n = entry
                        name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                        label = prefix + T('card_fx_gefahr_upgrade', name=name_str, n=n)
                    elif len(entry) == 3 and entry[1] == 'set':
                        dres, _, lv = entry
                        name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                        label = prefix + T('card_fx_gefahr_set', name=name_str, lv=lv)
                    else:
                        dres, delta = entry[0], entry[1]
                        name_str = (TCard(RES_NAMES.get(dres, dres)) if dres not in ('max', 'max_res')
                                            else TCard('Max-Ressourcengefahr' if dres == 'max_res' else 'Max-Gefahr'))
                        sign  = '+' if delta > 0 else ''
                        label = prefix + T('card_fx_gefahr_delta', name=name_str, sign=sign, delta=abs(delta))
                    surf = self.font_tiny.render(label, True, dmods_red)
                    self.screen.blit(surf, (ox + int(5*s), bottom_line - int(2*s)))
                    bottom_line -= int(14*s)

            # ── Folgekarten-Zeile(n) unten auf der Karte (Segment-basiert) ───
            # Kein „Folgekarte:"-Prefix; jedes Symbol (↑ ↓ → × / +) ist einzeln
            # hoverbar (sym_*-Keys), Kartennamen zeigen die Folgekarten-Detail-
            # liste (folge_formula:-Key). × (U+00D7) statt ✕ (rendert in arial).
            # Bricht wort-/symbolweise auf mehrere Zeilen um (bottom-verankert);
            # mind. 4 Zeilen sind über _count_effect_lines reserviert.
            if getattr(card, 'folgekarten', []) and card.card_type != CT_RESOURCE:
                folge_lines = self._folge_wrapped_lines(
                    card, dark_bg, self.font_tiny, eff_w - int(10*s))
                if folge_lines:
                    fh = self._blit_fx_wrapped(
                        folge_lines, ox + int(5*s), bottom_line, self.font_tiny,
                        card, eff_w - int(10*s))
                    bottom_line -= fh + int(2*s)

            # Seher: erklärt ÜBER dem Insert-Hinweis (Folgekarten-Zeile), was die
            # eingespielte Erleuchtungs-Karte bewirkt. Bottom-verankert wie die
            # Folgekarten-Zeile darunter (Text-Unterkante auf bottom_line), damit
            # es die Folgekarten-Zeile nicht überlappt.
            if card.name in ('Prophet', 'Großer Seher'):
                seher_col = (200, 175, 235) if dark_bg else (110, 60, 165)
                _sk = 'card_fx_seher_gross' if card.name == 'Großer Seher' else 'card_fx_seher_klein'
                _sh = self.font_tiny.get_height()
                surf = self.font_tiny.render(T(_sk), True, seher_col)
                self.screen.blit(surf, (ox + int(5*s), bottom_line - _sh))
                bottom_line -= _sh + int(2*s)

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
            label = str(uses)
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
        n = self._slot_thresholds[slot_idx]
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
        morgengrauen = gs.morgengrauen_phase()
        if gs.weitere_viewing is not None:
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            pygame.draw.rect(self.screen, (55, 48, 68), rect, border_radius=8)
            pygame.draw.rect(self.screen, (140, 110, 170), rect, 2, border_radius=8)
        elif n > 0:
            self.draw_card_back(x, y, count=n, label=T('pile_weitere'))
            if not morgengrauen:
                r, gap = 14, 5
                cy = y + CARD_H - 22
                for i in range(3):
                    cx = x + 18 + i * (r * 2 + gap)
                    pygame.draw.circle(self.screen, RESOURCE_COLORS['kultist'], (cx, cy), r)
                    pygame.draw.circle(self.screen, CARD_BORDER, (cx, cy), r, 1)
                    self.draw_card_to_discard(cx, cy, r)
            num = self.font_label.render(T('pile_weitere_label', n=n), True, TEXT_LIGHT)
            self.screen.blit(num, (x + 5, y + CARD_H + 4))
            if morgengrauen:
                # Ghost-Overlay: Stapel ist während Morgengrauen unzugänglich.
                ghost = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                ghost.fill((20, 20, 35, 160))
                self.screen.blit(ghost, (x, y))
                pygame.draw.rect(self.screen, (110, 110, 130),
                                 pygame.Rect(x, y, CARD_W, CARD_H), 2, border_radius=8)
        else:
            self.draw_empty_pile(x, y, T('pile_weitere'))
        self.weitere_rect = pygame.Rect(x, y, CARD_W, CARD_H)

    def draw_archiv_pile(self, gs):
        if getattr(gs, 'tutorial_hide_archiv', False):
            self.archiv_rect = None
            return
        x, y = ARCHIV_X, ARCHIV_Y
        n    = len(gs.archiv_pile)
        info = gs.runde1_info_sprite
        if gs.archiv_viewing is not None:
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            pygame.draw.rect(self.screen, (55, 48, 68), rect, border_radius=8)
            pygame.draw.rect(self.screen, (140, 110, 170), rect, 2, border_radius=8)
        elif info is not None and not info.destroying:
            self._draw_runde1_info_card(x, y, gs)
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

    def _draw_runde1_info_card(self, x, y, gs=None):
        rect = pygame.Rect(x, y, CARD_W, CARD_H)
        pygame.draw.rect(self.screen, (45, 35, 65), rect, border_radius=8)
        pygame.draw.rect(self.screen, (190, 160, 230), rect, 2, border_radius=8)
        rounds_left = getattr(gs, 'push_off_to_discard_rounds', 1) if gs else 1
        text  = T('runde1_info')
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

    def draw_weitere_viewing(self, gs):
        if gs.weitere_viewing is None:
            return []
        viewing  = gs.weitere_viewing
        cards    = viewing['cards']
        phase    = viewing['phase']
        behalten = viewing.get('behalten', set())

        n       = len(cards)
        gap     = 24
        total_w = n * CARD_W + (n - 1) * gap
        start_x = (WIDTH - total_w) // 2
        card_y  = (HEIGHT - CARD_H) // 2

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))
        self._begin_overlay_hovers()

        if phase == 'auswahl':
            titel  = T('viewing_weitere_auswahl')
            anweis = T('viewing_instr_auswahl')
        else:
            titel  = T('viewing_weitere_behalten')
            anweis = T('viewing_instr_behalten')

        ts = self.font_huge.render(titel, True, TEXT_LIGHT)
        self.screen.blit(ts, ((WIDTH - ts.get_width()) // 2, card_y - 64))
        ia = self.font_label.render(anweis, True, TEXT_LIGHT)
        self.screen.blit(ia, ((WIDTH - ia.get_width()) // 2, card_y + CARD_H + 20))

        rects = []
        for i, card in enumerate(cards):
            cx = start_x + i * (CARD_W + gap)
            if card is None:
                ph = pygame.Rect(cx, card_y, CARD_W, CARD_H)
                pygame.draw.rect(self.screen, (45, 38, 55), ph, border_radius=8)
                pygame.draw.rect(self.screen, (90, 80, 105), ph, 2, border_radius=8)
                leer = self.font_small.render(T('viewing_card_drawn'), True, TEXT_DIM)
                self.screen.blit(leer, (cx + (CARD_W - leer.get_width()) // 2,
                                        card_y + CARD_H // 2 - leer.get_height() // 2))
            else:
                sel = (1 if i in behalten else 0) if phase == 'behalten' else 0
                r = self.draw_card(card, cx, card_y, selected_order=sel, affordable=False,
                                   in_overlay=True)
                rects.append((r, i))

        self._end_overlay_hovers()
        return rects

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
        title = self.font_huge.render(
            T('dual_title_pay') if is_pay else T('dual_title_gain'), True, accent)
        self.screen.blit(title, (px + (pw - title.get_width()) // 2, py + 28))

        verb = T('dual_verb_pay') if is_pay else T('dual_verb_gain')
        info = self.font_big.render(
            T('dual_info', verb=verb, n=required, r1=res1_name, r2=res2_name),
            True, TEXT_LIGHT)
        self.screen.blit(info, (px + (pw - info.get_width()) // 2, py + 124))

        prog_col = (100, 220, 100) if total >= required else (240, 180, 80)
        prog_str = (T('dual_progress_pay', total=total, req=required) if is_pay
                    else T('dual_progress_gain', total=total, req=required))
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
                avail = (preview_res.get(res, 0) if preview_res is not None
                         else gs.resources.get(res, 0))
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
        mittig auf dem Bildschirm, im Stil der Kartenvorschau. Der Text kommt
        über T('res_desc_<res>') (aktuell Platzhalter = Ressourcenname)."""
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

        ziel_str = T('folge_nachzieh') if ziel == 'nachzieh' else T('folge_ablage')
        title = self.font_huge.render(T('folge_title', ziel=ziel_str), True, TEXT_LIGHT)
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

    # ── Karten-Hover-Vorschau (1,5×, scharf neu aufgebaut) ───────────────────

    PREVIEW_SCALE = 1.5

    def _ensure_preview_fonts(self):
        """Baut einmalig den 1,5×-Fontsatz für die scharfe Vorschau (gleiche
        Größen wie der PDF-Export, nur mit PREVIEW_SCALE)."""
        if getattr(self, '_preview_fonts', None) is not None:
            return
        s = self.PREVIEW_SCALE
        self._preview_fonts = {
            'font_title':    pygame.font.SysFont('arial', int(18*s), bold=True),
            'font_small':    pygame.font.SysFont('arial', int(14*s)),
            'font_tiny':     pygame.font.SysFont('arial', int(13*s)),
            'font_micro':    pygame.font.SysFont('arial', int(11*s)),
            'font_label':    pygame.font.SysFont('arial', int(16*s)),
            'font_big':      pygame.font.SysFont('arial', int(24*s), bold=True),
            'font_huge':     pygame.font.SysFont('arial', int(31*s), bold=True),
            'font_uses':     pygame.font.SysFont('arial', int(22*s), bold=True),
            'font_res_num':  pygame.font.SysFont('arial', int(60*s), bold=True),
            'font_res_name': pygame.font.SysFont('arial', int(32*s)),
            'font_res_diff': pygame.font.SysFont('arial', int(35*s)),
            'font_lv_big':   pygame.font.SysFont('arial', int(36*s), bold=True),
            'font_lv_tiny':  pygame.font.SysFont('arial', int(20*s), bold=True),
        }

    def draw_card_hover_preview(self):
        """Zeigt die referenzierte Karte (cardref unter der Maus) 1,5× groß und
        SCHARF (komplett neu aufgebaut, kein Hochskalieren) – grundsätzlich in
        der Bildschirmmitte. Würde der Mauscursor hinter der mittigen Karte
        verschwinden, wird sie um eine Kartenbreite nach rechts geschoben, damit
        der Cursor nie verdeckt ist. Greift auf normal offen liegenden Karten
        UND auf Auswahl-Overlay-Karten."""
        if not self._card_ref_rects:
            return
        # Maus → logische Bildschirmkoordinaten (wie draw_flag_tooltips).
        raw_mx, raw_my = pygame.mouse.get_pos()
        mx = int((raw_mx - self._display_ox) / self._display_scale)
        my = int((raw_my - self._display_oy) / self._display_scale)
        key = None
        for rect, card_key in self._card_ref_rects:
            if rect.collidepoint(mx, my):
                key = card_key
                break
        if key is None:
            return
        try:
            card = make_insert_card(key)
        except Exception:
            return

        scale = self.PREVIEW_SCALE
        pw = int(CARD_W * scale)
        ph = int(CARD_H * scale)
        bx = (WIDTH  - pw) // 2
        by = (HEIGHT - ph) // 2
        # Würde der Cursor hinter der mittigen Karte liegen → eine Kartenbreite
        # nach rechts auf einen festen Punkt schieben (Cursor bleibt frei).
        if pygame.Rect(bx, by, pw, ph).collidepoint(mx, my):
            bx = min(bx + pw, WIDTH - pw - 8)

        self._ensure_preview_fonts()
        # Scharf: RES_R, _export_scale UND Fonts gemeinsam auf 1,5× setzen und die
        # Karte direkt in Zielgröße zeichnen (gleiches Rezept wie der PDF-Export).
        g           = globals()
        saved_res_r = g['RES_R']
        saved_scale = self._export_scale
        saved_fonts = {a: getattr(self, a) for a in self._preview_fonts}
        # Vorschau-Karte darf KEINE Hover-Rects hinterlassen (kein Fortpflanzen).
        saved_flag  = self._flag_tag_rects
        saved_ref   = self._card_ref_rects

        g['RES_R']           = int(saved_res_r * scale)
        self._export_scale   = scale
        for a, f in self._preview_fonts.items():
            setattr(self, a, f)
        self._flag_tag_rects = []
        self._card_ref_rects = []

        shadow = pygame.Surface((pw + 12, ph + 12), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 160))
        self.screen.blit(shadow, (bx - 6, by - 6))
        self.draw_card(card, bx, by, w=pw, h=ph, pulse_lift=0)
        pygame.draw.rect(self.screen, (200, 190, 140), (bx, by, pw, ph), 3, border_radius=8)

        g['RES_R']           = saved_res_r
        self._export_scale   = saved_scale
        for a, f in saved_fonts.items():
            setattr(self, a, f)
        self._flag_tag_rects = saved_flag
        self._card_ref_rects = saved_ref

    def _begin_overlay_hovers(self):
        """Vor dem Zeichnen von Auswahl-Overlay-Karten: die Hover-Rects des
        (verdeckten) Hauptbretts verwerfen, damit nur die Overlay-Karten
        hovern."""
        self._flag_tag_rects = []
        self._card_ref_rects = []

    def _end_overlay_hovers(self):
        """Nach dem Zeichnen der Overlay-Karten: dieselben Hover-Mechaniken wie
        in normalen Slots – Flags/Symbole/Ressourcen-Tooltips + Karten-Zoom-
        Vorschau für referenzierte Kartennamen."""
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

        box_w, box_h = 680, 300
        box_x = (WIDTH - box_w) // 2
        box_y = (HEIGHT - box_h) // 2
        box_rect = pygame.Rect(box_x, box_y, box_w, box_h)
        pygame.draw.rect(self.screen, (35, 28, 15), box_rect, border_radius=12)
        pygame.draw.rect(self.screen, (200, 160, 60), box_rect, 2, border_radius=12)

        title = self.font_huge.render(T('all_unlocked_title'), True, (230, 195, 80))
        self.screen.blit(title, (box_rect.centerx - title.get_width() // 2, box_y + 24))

        # Kampagnenspezifische Glückwunsch-Zeilen: Samhain (Original) bezwungen
        # bzw. Beltane geschafft mit Hinweis auf das unerbittliche Original.
        mode = difficulty.get()
        lines = [
            T(f'all_unlocked_{mode}_line1'),
            "",
            T(f'all_unlocked_{mode}_line2'),
        ]
        ty = box_y + 105
        for line in lines:
            if not line:
                ty += 10
                continue
            surf = self.font_big.render(line, True, (225, 210, 170))
            self.screen.blit(surf, (box_rect.centerx - surf.get_width() // 2, ty))
            ty += surf.get_height() + 6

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
                # umranden (wie Nicht-Quell-Hauptslots).
                if gs.pending_erleuchtung_discard is not None:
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
                self.draw_sprite(sp, selected_order=order, affordable=affordable)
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

        if gs.discard_pile:
            top = gs.discard_pile[-1]
            self.draw_card(top, DISC_X, DISC_Y, selected_order=0, affordable=False, bpm=60)
            num = self.font_label.render(T('pile_disc_label', n=len(gs.discard_pile)), True, TEXT_LIGHT)
            self.screen.blit(num, (DISC_X + 5, DISC_Y + CARD_H + 4))
        else:
            self.draw_empty_pile(DISC_X, DISC_Y, T('pile_disc'))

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
                unlocked     = erleuchtung or preview['wissen'] >= self._slot_thresholds[i]
                danger_unsel = (card.card_type == CT_DANGER and unlocked and affordable and not order)
                if erl_idx is not None and i != erl_idx:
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
                                 selected_order=order,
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
            if not erleuchtung and gs.resources['wissen'] < self._slot_thresholds[i]:
                covered = sp is None or (sp.face_down and not sp.flipping)
                if covered:
                    self.draw_locked_overlay(i, x, y)
            rect = pygame.Rect(x, y, CARD_W, CARD_H)
            self.slot_rects.append((rect, i))
            # Switch-Pfeil unten rechts: einfache Option umdrehen → Gegenkarte.
            # Erscheint auf jeder sichtbaren, gelandeten Option mit Gegenkarte –
            # in beiden Spielfassungen. Kosten je Fassung (Standard 5 Vorrat,
            # TESTVERSION 3 Wissen) werden als so viele pulsierende Ressourcen-
            # kreise in der jeweiligen Ressourcenfarbe animiert.
            if (sp is not None and not sp.face_down
                    and getattr(sp.card, 'gegenkarte_key', None) is not None):
                # An die TATSÄCHLICHE Kartenposition (sp.x/sp.y) ankern, nicht an
                # den festen Slot – sonst springt der Pfeil bei Förderband-/Flip-
                # Bewegung. Bei gelandeter Karte ist sp.x/sp.y ≈ SLOT_X/SLOT_Y.
                cx0, cy0 = int(sp.x), int(sp.y)
                sax = cx0 + CARD_W - 22
                say = cy0 + CARD_H - 42        # etwas hochgesetzt
                cost_res, cost_amt = gs.switch_cost()
                can_flip  = gs.resources.get(cost_res, 0) >= cost_amt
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

        for sp in gs.flying_cards:
            self.draw_sprite(sp,
                             affordable=sp.render_affordable,
                             highlight_danger=sp.render_highlight_danger)

        self.draw_storage_slots(gs)

        self.draw_resource_bar(gs)
        self.draw_abreise_panel(gs)

        self.draw_flying_resources(gs)
        self.draw_erleuchtung_prompt(gs)
        self.draw_card_target_prompt(gs)
        # Hover-Tooltips/-Vorschau für das Hauptbrett – aber NICHT, wenn gleich
        # ein karten-zeigendes Auswahl-Overlay darüber gezeichnet wird (das
        # sammelt seine eigenen Hover-Rects neu und zeichnet die Hovers selbst).
        _card_overlay_open = (
            gs.pending_dual is not None
            or gs.pending_folge_choice is not None
            or gs.weitere_viewing is not None
            or gs.archiv_viewing is not None)
        if not _card_overlay_open:
            self.draw_flag_tooltips()
            self.draw_card_hover_preview()
            self.draw_resource_bar_tooltip()

        if gs.pending_storage_select is not None:
            self.draw_storage_select_overlay(gs)

        if gs.game_won:
            self.draw_win_screen(gs)
            return []

        if gs.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            msg          = self.font_huge.render(T('lose_title'), True, (230, 60, 60))
            danger_res   = getattr(gs, 'game_over_danger', None)
            flavor       = TCard(GAME_OVER_TEXTS.get(danger_res, GAME_OVER_TEXTS['default']))
            flavor_lines = self._wrap_text(flavor, self.font_big, WIDTH - 240, max_lines=3)
            hint         = self.font_label.render(T('lose_hint'), True, TEXT_DIM)
            self.screen.blit(msg, ((WIDTH - msg.get_width()) // 2, HEIGHT // 2 - 90))
            text_y = HEIGHT // 2 - 22
            for line in flavor_lines:
                ls = self.font_big.render(line, True, (240, 200, 200))
                self.screen.blit(ls, ((WIDTH - ls.get_width()) // 2, text_y))
                text_y += ls.get_height() + 4
            self.screen.blit(hint, ((WIDTH - hint.get_width()) // 2, text_y + 14))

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
        if gs.weitere_viewing is not None:
            return self.draw_weitere_viewing(gs)
        if gs.archiv_viewing is not None:
            return self.draw_archiv_viewing(gs)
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
        labels  = [T('tut_kap1'), T('tut_kap2'), T('tut_kap3'),
                   T('tut_kap4'), T('tut_kap5')]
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
                   'beltane'/'samhain' (Kampagnen-Umschalter)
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

    def draw_hs_clear_confirm(self, hover_key):
        """Halbdurchsichtiges Bestätigungs-Overlay für 'Scores löschen'."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        dlg_w, dlg_h = 420, 200
        dlg_x = (WIDTH - dlg_w) // 2
        dlg_y = (HEIGHT - dlg_h) // 2
        dlg   = pygame.Rect(dlg_x, dlg_y, dlg_w, dlg_h)
        pygame.draw.rect(self.screen, (55, 48, 68), dlg, border_radius=14)
        pygame.draw.rect(self.screen, (140, 60, 60), dlg, 2, border_radius=14)

        title = self.font_big.render(T('hs_confirm_title'), True, (255, 180, 180))
        self.screen.blit(title, (dlg.centerx - title.get_width() // 2, dlg_y + 28))
        desc  = self.font_label.render(T('hs_confirm_desc'), True, TEXT_DIM)
        self.screen.blit(desc,  (dlg.centerx - desc.get_width() // 2,  dlg_y + 76))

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
        return save_rect, leave_rect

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
