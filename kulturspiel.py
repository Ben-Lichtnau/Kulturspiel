"""Kulturspiel - Cthulhu Kultisten Kartenspiel (Solo). Entry-Point."""

import sys
import os
import json
import pickle
import datetime
import hmac
import hashlib
import pygame

# Tell Windows not to DPI-scale this window (fixes blurry/zoomed look at 125%/150%)
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import settings
import difficulty
from lang import T
from config import (WIDTH, HEIGHT, FPS, CT_CHOICE, DEBUG_CHARAKTER, BG_COLOR, RESOLUTIONS,
                    DEBUG_HIGHSCORE_EDITOR, DBLCLICK_MS)
from carddata import CHARACTERS
from gamestate import GameState
from renderer import Renderer
from paths import user_data_dir


# ── Display-Manager ───────────────────────────────────────────────────────────

class DisplayManager:
    """Verwaltet das virtuelle 1920×1080-Surface und skaliert es auf den echten Bildschirm.

    Alles wird auf self.vsurf (1920×1080) gezeichnet.  flip() skaliert + blit auf
    den echten Bildschirm.  get_mouse() übersetzt Bildschirm-Koordinaten in
    virtuelle Koordinaten.
    """
    NATIVE_W = WIDTH   # 1920
    NATIVE_H = HEIGHT  # 1080

    def __init__(self):
        self.vsurf  = pygame.Surface((self.NATIVE_W, self.NATIVE_H))
        self.screen = None
        self._scale = 1.0
        self._ox    = 0
        self._oy    = 0
        self._rw    = self.NATIVE_W
        self._rh    = self.NATIVE_H
        self._rebuild()

    def _rebuild(self):
        ridx = settings.get('resolution_idx')
        ridx = max(0, min(ridx, len(RESOLUTIONS) - 1))
        fs   = settings.get('fullscreen')

        if fs:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            w, h = RESOLUTIONS[ridx]
            # pygame.RESIZABLE stellt sicher, dass nach einem Vollbild-Wechsel
            # auf Windows die Fenster-Dekoration (Titelleiste, Buttons) korrekt
            # wiederhergestellt wird – ohne dieses Flag kann SDL2 ein randloses
            # Fenster erzeugen.
            self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)

        sw, sh = self.screen.get_size()
        scale  = min(sw / self.NATIVE_W, sh / self.NATIVE_H)
        self._scale = scale
        self._rw    = int(self.NATIVE_W * scale)
        self._rh    = int(self.NATIVE_H * scale)
        self._ox    = (sw - self._rw) // 2
        self._oy    = (sh - self._rh) // 2

    def get_display_info(self):
        """Gibt (scale, ox, oy) zurück – für renderer.set_display_info()."""
        return self._scale, self._ox, self._oy

    def get_mouse(self):
        """Mausposition in virtuellen 1920×1080-Koordinaten."""
        mx, my = pygame.mouse.get_pos()
        vx = int((mx - self._ox) / max(self._scale, 0.001))
        vy = int((my - self._oy) / max(self._scale, 0.001))
        vx = max(0, min(vx, self.NATIVE_W - 1))
        vy = max(0, min(vy, self.NATIVE_H - 1))
        return vx, vy

    def flip(self):
        """Skaliert das virtuelle Surface auf den echten Bildschirm und flippt."""
        if self._rw == self.NATIVE_W and self._rh == self.NATIVE_H and self._ox == 0 and self._oy == 0:
            self.screen.blit(self.vsurf, (0, 0))
        else:
            scaled = pygame.transform.smoothscale(self.vsurf, (self._rw, self._rh))
            self.screen.fill(BG_COLOR)
            self.screen.blit(scaled, (self._ox, self._oy))
        pygame.display.flip()

    def set_resolution(self, idx: int):
        settings.set('resolution_idx', idx)
        self._rebuild()

    def toggle_fullscreen(self):
        settings.set('fullscreen', not settings.get('fullscreen'))
        self._rebuild()

    def reload_settings(self):
        """Baut das Fenster aus den aktuellen settings.json-Werten neu auf –
        nötig, wenn die Einstellungen von außen geändert wurden (Reset)."""
        self._rebuild()

    def is_fullscreen(self):
        """Prüft den tatsächlichen Display-Zustand (nicht nur die gespeicherte Einstellung)."""
        if self.screen is not None:
            return bool(self.screen.get_flags() & pygame.FULLSCREEN)
        return settings.get('fullscreen')


# ── Pfade ─────────────────────────────────────────────────────────────────────

_DIR             = user_data_dir()
SEEN_POPUPS_FILE = os.path.join(_DIR, 'seen_popups.txt')
SAVES_DIR        = os.path.join(_DIR, 'saves')

# Highscores/Niederlagen werden je Kampagne getrennt abgelegt. Samhain (das
# Original) behält die bestehenden Dateinamen, damit alte Bestwerte erhalten
# bleiben; Beltane bekommt eigene Dateien. `mode=None` meint die gerade
# eingestellte Kampagne.
def _campaign_suffix(mode=None):
    return '' if (mode or difficulty.get()) == difficulty.HARD else '_beltane'

def _highscores_file(mode=None):
    return os.path.join(_DIR, f'highscores{_campaign_suffix(mode)}.txt')

def _defeats_file(mode=None):
    return os.path.join(_DIR, f'defeats{_campaign_suffix(mode)}.txt')


# ── Fortschritt löschen ───────────────────────────────────────────────────────

def _unlink(path):
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def clear_campaign_progress(mode):
    """Löscht Bestenliste und Niederlagen genau EINER Kampagne."""
    _unlink(_highscores_file(mode))
    _unlink(_defeats_file(mode))


def clear_everything():
    """Auslieferungszustand: beide Kampagnen, alle Spielstände, die Merkliste
    einmaliger Popups (Kampagnenwahl, Tutorial-Erstaufruf, Freischalt-Hinweise)
    und sämtliche Einstellungen."""
    for mode in (difficulty.EASY, difficulty.HARD):
        clear_campaign_progress(mode)
    _unlink(SEEN_POPUPS_FILE)
    if os.path.isdir(SAVES_DIR):
        for fname in os.listdir(SAVES_DIR):
            _unlink(os.path.join(SAVES_DIR, fname))
    settings.reset()


# ── Highscore-I/O ─────────────────────────────────────────────────────────────
#
# Jede Zeile trägt am Ende eine HMAC-SHA256-Signatur über "score|name|datum".
# Wer eine Zeile von Hand editiert, kann die passende Signatur ohne sauna
# nicht neu berechnen -> die Zeile wird beim Laden verworfen. Voll wirksam erst
# in der exportierten .exe, wo sauna im Binary steckt statt im Klartext.

sauna = b'kulturspiel-hs-v1::9f2a7c41be8045d6a3e1c0fb6d2e8a14-do-not-share'

def _hs_sign(payload):
    return hmac.new(sauna, payload.encode('utf-8'), hashlib.sha256).hexdigest()


def load_highscores():
    scores = []
    path = _highscores_file()
    if not os.path.exists(path):
        return scores
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            payload, sep, sig = line.rpartition('|')
            if not sep or not hmac.compare_digest(sig, _hs_sign(payload)):
                continue  # fehlende/falsche Signatur -> manipuliert -> verwerfen
            parts = payload.split('|')
            if len(parts) == 3:
                try:
                    scores.append((int(parts[0]), parts[1], parts[2]))
                except ValueError:
                    pass
    scores.sort(key=lambda x: x[0], reverse=True)
    return scores


def save_highscore(score, char_name):
    date_str = datetime.date.today().strftime('%d/%m/%Y')
    payload  = f"{score}|{char_name}|{date_str}"
    with open(_highscores_file(), 'a', encoding='utf-8') as f:
        f.write(f"{payload}|{_hs_sign(payload)}\n")


def save_all_highscores(scores):
    """Überschreibt die Highscore-Datei vollständig (für den Debug-Editor)."""
    with open(_highscores_file(), 'w', encoding='utf-8') as f:
        for score, char_name, date_str in scores:
            payload = f"{score}|{char_name}|{date_str}"
            f.write(f"{payload}|{_hs_sign(payload)}\n")


def load_defeats():
    """Lädt Niederlagen-Einträge: [(char_name, date_str, danger_name, danger_level, danger_count, round_num)]"""
    defeats = []
    path = _defeats_file()
    if not os.path.exists(path):
        return defeats
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            payload, sep, sig = line.rpartition('|')
            if not sep or not hmac.compare_digest(sig, _hs_sign(payload)):
                continue
            parts = payload.split('|')
            if len(parts) == 6:
                try:
                    defeats.append((parts[0], parts[1], parts[2],
                                    int(parts[3]), int(parts[4]), int(parts[5])))
                except ValueError:
                    pass

    def _date_sort_key(date_str):
        try:
            d, m, y = date_str.split('/')
            return (int(y), int(m), int(d))
        except (ValueError, AttributeError):
            return (0, 0, 0)

    defeats.sort(key=lambda e: (e[5], _date_sort_key(e[1])), reverse=True)
    return defeats


def save_defeat(char_name, danger_name, danger_level, danger_count, round_num):
    date_str = datetime.date.today().strftime('%d/%m/%Y')
    payload  = f"{char_name}|{date_str}|{danger_name}|{danger_level}|{danger_count}|{round_num}"
    with open(_defeats_file(), 'a', encoding='utf-8') as f:
        f.write(f"{payload}|{_hs_sign(payload)}\n")


def per_character_best(highscores):
    """Gibt {char_name: max_score} zurück."""
    best = {}
    for score, char, _ in highscores:
        if char not in best or score > best[char]:
            best[char] = score
    return best


def global_best(highscores):
    """Höchster Score über alle Charaktere (0 wenn keiner existiert)."""
    return max((s for s, _, _ in highscores), default=0)


def has_seen_popup(name):
    if not os.path.exists(SEEN_POPUPS_FILE):
        return False
    with open(SEEN_POPUPS_FILE, encoding='utf-8') as f:
        return name in {line.strip() for line in f}

def mark_popup_seen(name):
    with open(SEEN_POPUPS_FILE, 'a', encoding='utf-8') as f:
        f.write(name + '\n')


# ── Spielstand-I/O ────────────────────────────────────────────────────────────

def _save_json_path(pkl_path):
    return pkl_path.replace('.pkl', '.json')


def load_save_list():
    """Gibt [(pkl_path, meta_dict)] nach Datum absteigend sortiert zurück."""
    if not os.path.exists(SAVES_DIR):
        return []
    entries = []
    for fname in os.listdir(SAVES_DIR):
        if not fname.endswith('.json'):
            continue
        json_path = os.path.join(SAVES_DIR, fname)
        pkl_path  = json_path.replace('.json', '.pkl')
        if not os.path.exists(pkl_path):
            continue
        try:
            with open(json_path, encoding='utf-8') as f:
                meta = json.load(f)
            entries.append((pkl_path, meta))
        except Exception:
            pass
    entries.sort(key=lambda e: e[1].get('sort_key', ''), reverse=True)
    return entries


def save_game(gs):
    """Speichert GameState als neuen Spielstand. Gibt den Pfad zurück."""
    os.makedirs(SAVES_DIR, exist_ok=True)
    ts       = datetime.datetime.now()
    fname    = ts.strftime('save_%Y%m%d_%H%M%S')
    pkl_path = os.path.join(SAVES_DIR, fname + '.pkl')
    meta     = {
        'char_name': gs.char_name,
        'datetime':  ts.strftime('%d.%m.%Y %H:%M'),
        'sort_key':  ts.strftime('%Y%m%d%H%M%S'),
    }
    with open(_save_json_path(pkl_path), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False)
    with open(pkl_path, 'wb') as f:
        pickle.dump(gs, f)
    return pkl_path


def load_game_from_file(pkl_path):
    """Lädt GameState aus Datei und bereinigt Animations-Zustand."""
    with open(pkl_path, 'rb') as f:
        gs = pickle.load(f)
    gs.flying_cards           = []
    gs.flying_resources       = []
    gs.shuffle_state          = 'idle'
    gs.shuffle_t              = 0.0
    gs._shuffle_bucket        = []
    gs.pending_storage_select = None
    gs._storage_last_action   = None
    # Ältere Spielstände kennen das Feld nicht; gespeichert wird ohnehin nie
    # während einer laufenden Todesanimation (save_blocked bei game_over).
    gs.death_anim             = None
    # Doppelklick-Karenz einer Zug-Karte: ein halb ausgeführter Klick wird beim
    # Laden nicht fortgesetzt. Die Zuweisung deckt zugleich ältere Spielstände
    # ab, die die Felder noch gar nicht kennen (tick() liest sie jeden Frame).
    gs._auto_commit_pending   = None
    gs._auto_commit_timer     = 0.0
    if not hasattr(gs, 'AUTO_COMMIT_DELAY'):
        gs.AUTO_COMMIT_DELAY = DBLCLICK_MS / 1000.0 + 0.05
    # Getaktete Kartenauflösung, Wundenschlange und Stapel-Nachschlagen: leer
    # laden. Gespeichert wird nie mittendrin (save_blocked bei laufender
    # Animation); die Zuweisung deckt zugleich ältere Spielstände ab, die die
    # Felder noch gar nicht kennen (tick() liest sie jeden Frame).
    gs._resolve_queue         = []
    gs._resolve_timer         = 0.0
    gs._resolve_finish        = None
    gs._wunden_queue          = []
    gs._wunden_timer          = 0.0
    gs.pile_browse            = None
    # storage_slots bleibt erhalten (Karten behalten Position)
    if not hasattr(gs, 'storage_slots'):
        gs.storage_slots = [None, None]
    if not hasattr(gs, 'storage_active'):
        gs.storage_active = [False, False]
    return gs


# ── Hilfe: Scroll-Handling ────────────────────────────────────────────────────

def _clamp_scroll(offset, total, per_page):
    return max(0, min(offset, max(0, total - per_page)))


# ── Menü-Screens ──────────────────────────────────────────────────────────────

def run_main_menu(dm, clock, renderer):
    """Gibt 'start'|'load'|'tutorial'|'highscores'|'options'|'quit' zurück."""
    hover_idx  = None
    hover_lang = None
    hover_diff = None
    actions    = ['start', 'load', 'tutorial', 'highscores', 'options', 'quit']
    while True:
        dt        = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my    = dm.get_mouse()
        btn_rects, lang_rects, diff_rects = renderer.draw_main_menu(
            hover_idx, hover_lang, hover_diff)
        dm.flip()

        hover_idx  = None
        hover_lang = None
        hover_diff = None
        for rect, idx in btn_rects:
            if rect.collidepoint(mx, my):
                hover_idx = idx
                break
        for rect, lang in lang_rects:
            if rect.collidepoint(mx, my):
                hover_lang = lang
                break
        for rect, mode in diff_rects:
            if rect.collidepoint(mx, my):
                hover_diff = mode
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 'quit'
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                dm.toggle_fullscreen()
                renderer.set_display_info(*dm.get_display_info())
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Sprach- und Kampagnenknöpfe zuerst prüfen
                for rect, lang in lang_rects:
                    if rect.collidepoint(mx, my):
                        settings.set('language', lang)
                        break
                else:
                    for rect, mode in diff_rects:
                        if rect.collidepoint(mx, my):
                            difficulty.set(mode)
                            break
                    else:
                        for rect, idx in btn_rects:
                            if rect.collidepoint(mx, my):
                                return actions[idx]


def run_campaign_select(dm, clock, renderer):
    """Einmalige Kampagnen-Auswahl beim ersten 'Neues Spiel'. Setzt die gewählte
    Kampagne und gibt sie zurück; None bei ESC (Abbruch zurück ins Menü)."""
    hover_mode = None
    while True:
        clock.tick(FPS)
        mx, my = dm.get_mouse()
        rects  = renderer.draw_campaign_select(hover_mode)
        dm.flip()

        hover_mode = None
        for rect, mode in rects:
            if rect.collidepoint(mx, my):
                hover_mode = mode
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return None
                elif event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, mode in rects:
                    if rect.collidepoint(mx, my):
                        difficulty.set(mode)
                        return mode


def run_tutorial_chapter_select(dm, clock, renderer):
    """Kapitel-Auswahl. Gibt die Start-Schritt-ID zurück oder None bei ESC."""
    hover_idx = None
    while True:
        dt = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my = dm.get_mouse()
        btn_rects = renderer.draw_tutorial_menu(hover_idx)
        dm.flip()

        hover_idx = None
        for rect, idx in btn_rects:
            if rect.collidepoint(mx, my):
                hover_idx = idx
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return None
                elif event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, idx in btn_rects:
                    if rect.collidepoint(mx, my):
                        from tutorial import CHAPTER_IDS
                        return CHAPTER_IDS[idx]


def run_tutorial_einfuehrung(dm, clock, renderer, start_step=0):
    """Spielschleife für das gesamte Tutorial (alle Kapitel)."""
    from tutorial import TutorialController

    aspirant = next(c for c in CHARACTERS if c['id'] == 'aspirant')
    gs   = GameState(character=aspirant, tutorial_mode=True)
    tut  = TutorialController(gs, renderer, start_step=start_step)
    fonts = {'big': renderer.font_big, 'label': renderer.font_label,
             'tutorial_big': renderer.font_tutorial_big}

    done_timer = 0.0
    show_help  = False
    _dblclick_slot         = None
    _dblclick_slot_time    = 0
    _dblclick_storage      = None
    _dblclick_storage_time = 0

    while True:
        dt = clock.tick(FPS) / 1000.0
        gs.tick(dt)
        tut.update(dt)

        if tut.is_done():
            done_timer += dt
            if done_timer >= 0.6:
                return 'new_game' if tut._new_game_requested else None

        mx, my = dm.get_mouse()
        renderer.mouse = (mx, my)

        modal_rects = renderer.draw(gs)
        tut.draw(dm.vsurf, fonts)
        _, leave_rect, help_rect = renderer.draw_ingame_system_buttons(
            0.0, True, mx, my, hide_save=True)
        if show_help:
            renderer.draw_help_overlay(gs)
        dm.flip()

        animating = gs.is_animating()
        shuffling = gs.is_shuffling()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                dm.toggle_fullscreen()
                renderer.set_display_info(*dm.get_display_info())
                continue

            # Spielzug-Übersicht (modal – noch vor dem Tutorial-Controller,
            # sonst schaltete die Leertaste zum Schließen den Schritt weiter)
            if show_help:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                     pygame.K_ESCAPE):
                        show_help = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if help_rect.collidepoint(mx, my):
                        show_help = False
                continue

            # Abreise-Flavor-Popup (modal – vor Tutorial-Controller verarbeiten)
            if getattr(gs, 'abreise_warning_popup', None):
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        gs.abreise_warning_popup = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if (isinstance(modal_rects, tuple) and len(modal_rects) == 2
                            and modal_rects[0] == 'abreise_warning'):
                        btn_r = modal_rects[1]
                        if btn_r and btn_r.collidepoint(mx, my):
                            gs.abreise_warning_popup = None
                    continue

            # Abreise-Bestätigungsdialog (modal)
            if gs.abreise_confirm is not None:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        gs.confirm_abreise()
                    elif event.key == pygame.K_ESCAPE:
                        gs.cancel_abreise_confirm()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if (isinstance(modal_rects, tuple) and len(modal_rects) == 2
                            and isinstance(modal_rects[0], pygame.Rect)):
                        ok_r, cancel_r = modal_rects
                        if ok_r and ok_r.collidepoint(mx, my):
                            gs.confirm_abreise()
                        elif cancel_r and cancel_r.collidepoint(mx, my):
                            gs.cancel_abreise_confirm()
                continue

            if tut.handle_event(event):
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return

            if gs.game_won or gs.game_over:
                continue

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                now_ms = pygame.time.get_ticks()
                if leave_rect.collidepoint(mx, my):
                    return
                if help_rect.collidepoint(mx, my):
                    show_help = True
                    continue

                # Aktionsknöpfe: nur die Taste senden. Die Tutorial-Sperren
                # (allows_action) greifen dann am KEYDOWN wie bei der echten
                # Taste – der Knopf umgeht also keinen einzigen Schritt.
                _space_r, _enter_r = renderer.action_button_rects()
                if _space_r.collidepoint(mx, my):
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=' '))
                    continue
                if _enter_r.collidepoint(mx, my):
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode='\r'))
                    continue

                # Projektionen sind reine Vorausschau (Kapitel Kartenkunde):
                # ein Klick darauf darf nicht die Karte darunter treffen.
                if renderer.click_hits_projection(mx, my):
                    continue

                # Dual-Overlay
                if gs.pending_dual is not None:
                    if modal_rects:
                        res1_r, res2_r, undo_r, confirm_r = modal_rects
                        if res1_r and res1_r.collidepoint(mx, my):
                            gs.click_dual(1)
                        elif res2_r and res2_r.collidepoint(mx, my):
                            gs.click_dual(2)
                        elif undo_r and undo_r.collidepoint(mx, my):
                            gs.dual_undo_alloc()
                        elif confirm_r and confirm_r.collidepoint(mx, my):
                            gs.confirm_dual()
                    continue

                # Folgekartenwahl-Overlay
                if gs.pending_folge_choice is not None:
                    if modal_rects:
                        for i, rect in enumerate(modal_rects):
                            if rect and rect.collidepoint(mx, my):
                                gs.confirm_folge_choice(i)
                                break
                    continue

                # Rundenende-Wahl aus der Fernen Zukunft
                if gs.ferne_wahl is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            gs.commit_ferne_wahl(idx)
                            break
                    continue

                # Kultisten-Blick in die Ferne Zukunft
                if gs.weitere_viewing is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            if isinstance(idx, int):
                                gs.click_weitere_viewing_ziehen(idx)
                            else:
                                gs.commit_weitere_viewing(idx)
                            break
                    continue

                # Unbenutzte-Viewing-Overlay
                if gs.archiv_viewing is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            gs.commit_archiv_viewing(idx)
                            break
                    continue

                # Nachschlage-Overlay (Ablage/Archiv durchblättern)
                if gs.pile_browse is not None:
                    for rect, key in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            if key == 'prev':
                                gs.pile_browse_step(-1)
                            elif key == 'next':
                                gs.pile_browse_step(1)
                            else:
                                gs.close_pile_browse()
                            break
                    continue

                # Storage-Select-Modus: Karte zum Speichern wählen
                if gs.pending_storage_select is not None:
                    handled = False
                    for rect, slot_idx in renderer.slot_rects:
                        if rect.collidepoint(mx, my):
                            gs.commit_storage_select('slot', slot_idx)
                            handled = True
                            break
                    if not handled:
                        for si, srect in renderer.storage_slot_rects:
                            if srect.collidepoint(mx, my) and si != gs.pending_storage_select:
                                gs.commit_storage_select('storage', si)
                                handled = True
                                break
                    if not handled:
                        gs.pending_storage_select = None
                    continue

                # Aufklapp-Dreiecke auf Ablage und Archiv (nur Nachschlagen) –
                # vor dem Archiv-Klick, das Dreieck liegt auf der Deckkarte.
                if (renderer.disc_browse_rect
                        and renderer.disc_browse_rect.collidepoint(mx, my)
                        and tut.allows_action('click')):
                    gs.open_pile_browse('discard')
                    continue
                if (renderer.archiv_browse_rect
                        and renderer.archiv_browse_rect.collidepoint(mx, my)
                        and tut.allows_action('click')):
                    gs.open_pile_browse('archiv')
                    continue

                # Klicks auf die Sonder-Stapel
                if (renderer.weitere_rect
                        and renderer.weitere_rect.collidepoint(mx, my)
                        and tut.allows_action('click')):
                    gs.click_weitere_optionen()
                    continue
                if (renderer.archiv_rect
                        and renderer.archiv_rect.collidepoint(mx, my)
                        and tut.allows_action('click')):
                    gs.click_archiv()
                    continue

                # Abreise-Button
                if (renderer.abreise_btn_rect
                        and renderer.abreise_btn_rect.collidepoint(mx, my)
                        and tut.allows_action('click')):
                    if gs.abreise_mode is None:
                        gs.click_abreise_button()
                    continue

                # "Erhalte …"-Knopf aktiver leerer Slots (vor dem Slot-Klick prüfen)
                refund_clicked = False
                if tut.allows_action('click'):
                    for si, brect in renderer.storage_refund_btn_rects:
                        if brect.collidepoint(mx, my):
                            gs.deactivate_storage(si)
                            refund_clicked = True
                            break
                if refund_clicked:
                    continue

                # Storage-Slot-Klick (Doppelklick vor Einfachklick)
                storage_clicked = False
                if tut.allows_action('click'):
                    for si, srect in renderer.storage_slot_rects:
                        if srect.collidepoint(mx, my):
                            if (_dblclick_storage == si
                                    and (now_ms - _dblclick_storage_time) < DBLCLICK_MS):
                                _dblclick_storage = None
                                gs.double_click_storage(si)
                            else:
                                _dblclick_storage      = si
                                _dblclick_storage_time = now_ms
                                gs.click_storage_slot(si)
                            storage_clicked = True
                            break
                if storage_clicked:
                    continue

                # Switch-Pfeil-Klick (scalable-Option umdrehen) – vor Slot-Klick
                switch_clicked = False
                if not animating and tut.allows_action('click'):
                    for srect, sidx in getattr(renderer, 'switch_arrow_rects', []):
                        if srect.collidepoint(mx, my):
                            gs.flip_option(sidx)
                            switch_clicked = True
                            break
                if switch_clicked:
                    continue

                # Tauschgriff (Kontakt): senkrechtes Kartenpaar tauschen.
                # Wie im Hauptspiel VOR den Slots – die Griffe liegen in der
                # Lücke zwischen den Reihen, die Reihenfolge macht die Absicht
                # eindeutig.
                swap_clicked = False
                if tut.allows_action('click'):
                    for srect, sidx in getattr(renderer, 'swap_arrow_rects', []):
                        if srect.collidepoint(mx, my):
                            gs.swap_slots(sidx)
                            swap_clicked = True
                            break
                if swap_clicked:
                    continue

                # Slot-Klicks (Doppelklick = auf Speicher)
                if not animating and tut.allows_action('click'):
                    for rect, idx in renderer.slot_rects:
                        if rect.collidepoint(mx, my):
                            _sp = gs.slots[idx]
                            if (_sp is not None and _sp.card.card_type == CT_CHOICE
                                    and not _sp.face_down):
                                # ct_choice: obere/untere Hälfte wählen
                                _crel = ((mx - rect.x) / rect.width,
                                         (my - rect.y) / rect.height)
                                gs.click_choice_half(idx,
                                    'top' if my < rect.centery else 'bottom',
                                    click_rel=_crel)
                            elif (_dblclick_slot == idx
                                    and (now_ms - _dblclick_slot_time) < DBLCLICK_MS):
                                _dblclick_slot = None
                                gs.double_click_slot_to_storage(idx)
                            else:
                                _dblclick_slot      = idx
                                _dblclick_slot_time = now_ms
                                gs.click_slot(idx)
                            break

            elif event.type == pygame.KEYDOWN:
                # Modal-Overlays: eigene Tastenbehandlung
                if gs.pending_dual is not None:
                    if event.key == pygame.K_SPACE:
                        gs.confirm_dual()
                    elif event.key == pygame.K_ESCAPE:
                        gs.dual_escape()
                    continue
                if gs.pending_folge_choice is not None:
                    continue
                if gs.ferne_wahl is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                     pygame.K_ESCAPE):
                        gs.commit_ferne_wahl(None)
                    continue
                if gs.weitere_viewing is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        gs.commit_weitere_viewing(None)
                    elif event.key == pygame.K_ESCAPE:
                        gs.commit_weitere_viewing('cancel')
                    continue
                if gs.archiv_viewing is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        gs.commit_archiv_viewing(None)
                    elif event.key == pygame.K_ESCAPE:
                        gs.commit_archiv_viewing('cancel')
                    continue
                if gs.pile_browse is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                     pygame.K_ESCAPE):
                        gs.close_pile_browse()
                    elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                        gs.pile_browse_step(1)
                    elif event.key in (pygame.K_LEFT, pygame.K_UP):
                        gs.pile_browse_step(-1)
                    continue
                if gs.pending_storage_select is not None:
                    if event.key == pygame.K_ESCAPE:
                        gs.pending_storage_select = None
                    continue

                if gs.game_won or gs.game_over:
                    continue

                if event.key == pygame.K_SPACE:
                    if not shuffling and tut.allows_action('space'):
                        gs.commit_turn()
                        gs.do_pack_step()
                        tut.notify_space_commit()
                elif event.key == pygame.K_RETURN:
                    if not shuffling and not animating and tut.allows_action('enter'):
                        if gs.selection:
                            gs.commit_turn()
                        else:
                            gs.reshuffle_manual()
                        tut.notify_enter()


def run_highscores_screen(dm, clock, renderer, highscores, defeats):
    hover_key     = None
    scroll_offset = 0
    show_confirm  = False

    while True:
        dt     = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my = dm.get_mouse()
        btn_rects, per_page, total_rows = renderer.draw_highscores(
            highscores, defeats, hover_key, scroll_offset, DEBUG_HIGHSCORE_EDITOR)
        confirm_rects = renderer.draw_hs_clear_confirm(hover_key) if show_confirm else []
        dm.flip()

        hover_key = None
        for rect, key in (confirm_rects if show_confirm else btn_rects):
            if rect.collidepoint(mx, my):
                hover_key = key
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
                elif event.key == pygame.K_ESCAPE:
                    if show_confirm:
                        show_confirm = False
                    else:
                        return
                elif not show_confirm:
                    if event.key == pygame.K_DOWN:
                        scroll_offset = _clamp_scroll(
                            scroll_offset + 1, total_rows, per_page)
                    elif event.key == pygame.K_UP:
                        scroll_offset = _clamp_scroll(
                            scroll_offset - 1, total_rows, per_page)
            elif event.type == pygame.MOUSEWHEEL and not show_confirm:
                scroll_offset = _clamp_scroll(
                    scroll_offset - event.y, total_rows, per_page)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if show_confirm:
                    for rect, key in confirm_rects:
                        if rect.collidepoint(mx, my):
                            if key == 'confirm_yes':
                                clear_campaign_progress(difficulty.get())
                                highscores[:] = []
                                defeats[:] = []
                                scroll_offset  = 0
                            show_confirm = False
                            break
                else:
                    for rect, key in btn_rects:
                        if rect.collidepoint(mx, my):
                            if key == 'back':
                                return
                            elif key == 'clear':
                                show_confirm = True
                            elif key == 'debug_edit':
                                _run_debug_hs_editor(dm, clock, renderer, highscores)
                                scroll_offset = _clamp_scroll(
                                    scroll_offset, total_rows, per_page)
                            break


# ── Debug-Highscore-Editor ────────────────────────────────────────────────────

def _run_hs_entry_dialog(dm, clock, renderer, entry):
    """Modales Eingabedialog für einen Highscore-Eintrag.
    entry = (score, char, date) zum Bearbeiten, oder None für Neueintrag.
    Gibt (score, char, date) zurück oder None bei Abbrechen."""
    if entry:
        fields = [str(entry[0]), entry[1], entry[2]]
    else:
        fields = ['0', '', datetime.date.today().strftime('%d/%m/%Y')]
    focus         = 0
    dropdown_open = False

    while True:
        clock.tick(FPS)
        renderer.cs_background_tick(0)
        mx, my    = dm.get_mouse()
        btn_rects = renderer.draw_hs_entry_dialog(fields, focus, dropdown_open, (mx, my))
        dm.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if dropdown_open:
                        dropdown_open = False
                    else:
                        return None
                elif event.key == pygame.K_TAB:
                    dropdown_open = False
                    focus = (focus + 1) % 3
                elif event.key == pygame.K_RETURN:
                    if dropdown_open:
                        dropdown_open = False
                    else:
                        try:
                            score = int(fields[0])
                        except ValueError:
                            continue
                        char = fields[1].strip()
                        date = fields[2].strip()
                        if char and date:
                            return (score, char, date)
                elif focus != 1:
                    # Feld 1 ist Dropdown → kein Freitext-Tippen
                    if event.key == pygame.K_BACKSPACE:
                        fields[focus] = fields[focus][:-1]
                    else:
                        ch = event.unicode
                        if ch and ch.isprintable():
                            fields[focus] += ch
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                handled = False
                # Zuletzt gezeichnete Rechtecke (z. B. Dropdown-Einträge) liegen
                # oben → von hinten nach vorne treffersuchen.
                for rect, key in reversed(btn_rects):
                    if rect.collidepoint(mx, my):
                        if key == 'save':
                            try:
                                score = int(fields[0])
                            except ValueError:
                                score = 0
                            char = fields[1].strip()
                            date = fields[2].strip()
                            if char and date:
                                return (score, char, date)
                        elif key == 'cancel':
                            return None
                        elif isinstance(key, tuple) and key[0] == 'char':
                            fields[1]     = key[1]
                            dropdown_open = False
                        elif isinstance(key, tuple) and key[0] == 'focus':
                            new_focus = key[1]
                            if new_focus == 1:
                                # Charakter-Feld: Dropdown umschalten
                                dropdown_open = (not dropdown_open) or (focus != 1)
                            else:
                                dropdown_open = False
                            focus = new_focus
                        handled = True
                        break
                if not handled and dropdown_open:
                    # Klick außerhalb → Dropdown schließen
                    dropdown_open = False


def _run_debug_hs_editor(dm, clock, renderer, highscores):
    hover_key     = None
    scroll_offset = 0

    while True:
        dt     = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my = dm.get_mouse()
        btn_rects, per_page = renderer.draw_hs_editor(highscores, hover_key, scroll_offset)
        dm.flip()

        hover_key = None
        for rect, key in btn_rects:
            if rect.collidepoint(mx, my):
                hover_key = key
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
                elif event.key == pygame.K_ESCAPE:
                    return
                elif event.key == pygame.K_DOWN:
                    scroll_offset = _clamp_scroll(
                        scroll_offset + 1, len(highscores), per_page)
                elif event.key == pygame.K_UP:
                    scroll_offset = _clamp_scroll(
                        scroll_offset - 1, len(highscores), per_page)
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset = _clamp_scroll(
                    scroll_offset - event.y, len(highscores), per_page)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, key in btn_rects:
                    if rect.collidepoint(mx, my):
                        if key == 'back':
                            return
                        elif key == 'add':
                            result = _run_hs_entry_dialog(dm, clock, renderer, None)
                            if result is not None:
                                highscores.append(result)
                                highscores.sort(key=lambda x: x[0], reverse=True)
                                save_all_highscores(highscores)
                        elif isinstance(key, tuple) and key[0] == 'edit':
                            idx    = key[1]
                            result = _run_hs_entry_dialog(dm, clock, renderer, highscores[idx])
                            if result is not None:
                                highscores[idx] = result
                                highscores.sort(key=lambda x: x[0], reverse=True)
                                save_all_highscores(highscores)
                                scroll_offset = _clamp_scroll(
                                    scroll_offset, len(highscores), per_page)
                        elif isinstance(key, tuple) and key[0] == 'delete':
                            idx = key[1]
                            highscores.pop(idx)
                            save_all_highscores(highscores)
                            scroll_offset = _clamp_scroll(
                                scroll_offset, len(highscores), per_page)
                        break


def run_options(dm, clock, renderer):
    """Optionen-Menü. Gibt 'reset' zurück, wenn „Alles löschen" ausgeführt
    wurde (dann soll der Aufrufer in den Startbildschirm zurückfallen),
    sonst None."""
    hover_key = None
    confirm   = None   # None | 'beltane' | 'samhain' | 'all'
    dragging_delay = False   # Regler „Takt der Kartenauflösung" wird gezogen
    while True:
        dt         = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my     = dm.get_mouse()
        res_idx    = settings.get('resolution_idx')
        fullscreen = dm.is_fullscreen()
        btn_rects  = renderer.draw_options(hover_key, res_idx, fullscreen)
        confirm_rects = []
        if confirm is not None:
            if confirm == 'all':
                desc = T('options_clear_confirm_all')
            else:
                name = T('diff_beltane_name' if confirm == difficulty.EASY
                         else 'diff_samhain_name')
                desc = T('options_clear_confirm_campaign', name=name)
            confirm_rects = renderer.draw_hs_clear_confirm(
                hover_key, title=T('options_clear_confirm_title'), desc=desc)
        dm.flip()

        # Bei offenem Dialog zählen nur dessen Knöpfe – der Rest ist gesperrt.
        active_rects = confirm_rects if confirm is not None else btn_rects
        hover_key = None
        for rect, key in active_rects:
            if rect.collidepoint(mx, my):
                hover_key = key
                break

        # Regler ziehen: solange die Taste hält, folgt der Wert der Maus.
        if dragging_delay and renderer.options_delay_track is not None:
            settings.set('resolve_delay',
                         renderer.delay_slider_value(renderer.options_delay_track, mx))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging_delay = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if confirm is not None:
                        confirm = None
                    else:
                        return None
                elif event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if confirm is not None:
                    for rect, key in confirm_rects:
                        if rect.collidepoint(mx, my):
                            if key == 'confirm_yes':
                                if confirm == 'all':
                                    clear_everything()
                                    # Auflösung/Vollbild stehen jetzt wieder auf
                                    # den Auslieferungswerten – Fenster neu bauen.
                                    dm.reload_settings()
                                    renderer.set_display_info(*dm.get_display_info())
                                    return 'reset'
                                clear_campaign_progress(confirm)
                            confirm = None
                            break
                    continue
                for rect, key in btn_rects:
                    if rect.collidepoint(mx, my):
                        if key == 'back':
                            return None
                        elif key == 'fullscreen':
                            dm.toggle_fullscreen()
                            renderer.set_display_info(*dm.get_display_info())
                        elif isinstance(key, tuple) and key[0] == 'res':
                            dm.set_resolution(key[1])
                            renderer.set_display_info(*dm.get_display_info())
                        elif isinstance(key, tuple) and key[0] == 'lang':
                            settings.set('language', key[1])
                        elif key == 'resolve_delay':
                            if renderer.options_delay_track is not None:
                                settings.set('resolve_delay',
                                             renderer.delay_slider_value(
                                                 renderer.options_delay_track, mx))
                                dragging_delay = True
                        elif isinstance(key, tuple) and key[0] == 'clear':
                            confirm = ('all' if key[1] == 'all'
                                       else difficulty.EASY if key[1] == 'beltane'
                                       else difficulty.HARD)
                        elif key in (difficulty.EASY, difficulty.HARD):
                            difficulty.set(key)
                        break


def run_load_screen(dm, clock, renderer):
    """Ladescreen. Gibt geladenen GameState oder None zurück."""
    saves_list    = load_save_list()
    hover_key     = None
    scroll_offset = 0
    while True:
        dt     = clock.tick(FPS) / 1000.0
        renderer.cs_background_tick(dt)
        mx, my = dm.get_mouse()
        rects, per_page = renderer.draw_load_screen(saves_list, hover_key, scroll_offset)
        dm.flip()

        hover_key = None
        for rect, key in rects:
            if rect.collidepoint(mx, my):
                hover_key = key
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key == pygame.K_DOWN:
                    scroll_offset = _clamp_scroll(
                        scroll_offset + 1, len(saves_list), per_page)
                elif event.key == pygame.K_UP:
                    scroll_offset = _clamp_scroll(
                        scroll_offset - 1, len(saves_list), per_page)
            elif event.type == pygame.MOUSEWHEEL:
                scroll_offset = _clamp_scroll(
                    scroll_offset - event.y, len(saves_list), per_page)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, key in rects:
                    if rect.collidepoint(mx, my):
                        if key == 'back':
                            return None
                        # key is a pkl file path
                        try:
                            return load_game_from_file(key)
                        except Exception as e:
                            print(f"Laden fehlgeschlagen: {e}")


def run_character_select(dm, clock, renderer, highscores):
    """Charakterauswahl. Gibt den gewählten Charakter oder None (ESC) zurück.

    Nicht freigeschaltete Charaktere (unlock_req > global_best) sind nicht
    klickbar und werden vom Renderer abgedunkelt.
    Versteckte Charaktere ('hidden': True) sind nie sichtbar oder wählbar.
    """
    visible   = [c for c in CHARACTERS if not c.get('hidden')]
    hover_idx = None
    per_char  = per_character_best(highscores)
    gbest     = global_best(highscores)

    # Einmaliges "Alle freigeschaltet"-Popup – je Kampagne getrennt.
    max_req    = max(difficulty.effective_unlock_req(c) for c in visible)
    popup_name = f'all_unlocked_{difficulty.get()}'
    if gbest >= max_req and not has_seen_popup(popup_name):
        mark_popup_seen(popup_name)
        dismissed  = False
        weiter_rect = None
        while not dismissed:
            clock.tick(FPS)
            mx, my = dm.get_mouse()
            renderer.draw_character_select(visible, None, per_char, gbest, 0)
            weiter_rect = renderer.draw_all_unlocked_popup()
            dm.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if (event.type == pygame.KEYDOWN
                        and event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE)):
                    dismissed = True
                elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                        and weiter_rect and weiter_rect.collidepoint(mx, my)):
                    dismissed = True

    while True:
        dt         = clock.tick(FPS) / 1000.0
        mx, my     = dm.get_mouse()
        char_rects = renderer.draw_character_select(
            visible, hover_idx, per_char, gbest, dt)
        dm.flip()

        hover_idx = None
        for rect, idx, unlocked in char_rects:
            if unlocked and rect.collidepoint(mx, my):
                hover_idx = idx
                break

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
                elif event.key == pygame.K_ESCAPE:
                    return None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, idx, unlocked in char_rects:
                    if unlocked and rect.collidepoint(mx, my):
                        return visible[idx]


# ── Haupt-Spielschleife ───────────────────────────────────────────────────────

def run_game(dm, clock, renderer, gs, highscores):
    """
    Spiel-Loop.
    Gibt ('restart', gs.char) oder ('menu', None) zurück.
    """
    score_saved       = False
    defeat_saved      = False
    save_flash_t      = 0.0
    show_quit_confirm = False
    quit_hover        = None
    show_help         = False

    # Doppelklick-Tracking für Slots 1-12 und Speicherslots
    _dblclick_slot         = None
    _dblclick_slot_time    = 0
    _dblclick_storage      = None
    _dblclick_storage_time = 0

    while True:
        dt = clock.tick(FPS) / 1000.0
        gs.tick(dt)
        if save_flash_t > 0:
            save_flash_t = max(0.0, save_flash_t - dt)

        # Sieg → Highscore einmalig speichern
        if gs.game_won and not score_saved:
            save_highscore(gs.win_score, gs.char_name)
            highscores[:] = load_highscores()
            score_saved = True

        # Niederlage → Defeat-Eintrag einmalig speichern
        if gs.game_over and not defeat_saved:
            card_name = getattr(gs, 'game_over_card_name', None)
            if card_name is not None:
                save_defeat(
                    gs.char_name,
                    card_name,
                    getattr(gs, 'game_over_card_level', 1),
                    getattr(gs, 'game_over_card_count', 1),
                    getattr(gs, 'reshuffle_count', 0) + 1,
                )
            defeat_saved = True

        save_blocked = (
            gs.game_over or gs.game_won
            or gs.is_animating() or gs.is_shuffling()
            or gs.pending_dual is not None
            or gs.pending_folge_choice is not None
            or gs.pending_storage_select is not None
        )

        mx, my      = dm.get_mouse()
        renderer.mouse = (mx, my)
        modal_rects = renderer.draw(gs)
        if gs.death_anim is not None:
            # Während der Todesanimation gehört der Bildschirm ihr allein. Die
            # Systemknöpfe stecken im eingefrorenen Brett-Schnappschuss und
            # fliegen mit den Splittern davon; live gezeichnet würden sie
            # danach auf dem Schwarz stehen bleiben. Anklickbar sind sie bei
            # Spielende ohnehin nicht (s. game_over-Zweig unten).
            save_rect = leave_rect = help_rect = pygame.Rect(-100, -100, 1, 1)
        else:
            save_rect, leave_rect, help_rect = renderer.draw_ingame_system_buttons(
                save_flash_t, save_blocked, mx, my)
            if show_help:
                renderer.draw_help_overlay(gs)

        quit_overlay_rects = None
        if show_quit_confirm:
            quit_overlay_rects = renderer.draw_quit_confirm_overlay(quit_hover)

        dm.flip()

        animating = gs.is_animating()
        shuffling = gs.is_shuffling()

        # ── push(N) / Flip-Rückrotation: Eingaben sperren ─────────────────────
        # auto_push_flush wird EINMALIG gesetzt, wenn eine gesperrte Sequenz
        # startet: bereits gepufferte Tasten- und Klick-Events müssen weg, sonst
        # schlägt ein doppelter Leertasten-Tipp nach dem Entsperren als
        # ungewollter Extra-Zug durch.
        if gs.auto_push_flush:
            pygame.event.clear(pygame.KEYDOWN)
            pygame.event.clear(pygame.MOUSEBUTTONDOWN)
            pygame.event.clear(pygame.MOUSEBUTTONUP)
            gs.auto_push_flush = False
        if gs.auto_push_active() or gs.flip_anim_locked() or gs.death_input_locked():
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    dm.toggle_fullscreen()
                    renderer.set_display_info(*dm.get_display_info())
            continue

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                dm.toggle_fullscreen()
                renderer.set_display_info(*dm.get_display_info())
                continue

            # ── Spielzug-Übersicht (modal, ändert nichts am Spiel) ────────
            # Sie schluckt alle Klicks: wer die Übersicht liest, soll nicht
            # nebenbei versehentlich einen Zug auslösen.
            elif show_help:
                if (event.type == pygame.KEYDOWN
                        and event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                          pygame.K_ESCAPE)):
                    show_help = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if help_rect.collidepoint(mx, my):
                        show_help = False

            # ── Quit-Bestätigung (modal) ──────────────────────────────────
            elif show_quit_confirm:
                # Wurde show_quit_confirm erst in diesem Frame (durch ein früheres
                # Event) gesetzt, ist das Overlay noch nicht gezeichnet und
                # quit_overlay_rects noch None → dieses Event nächsten Frame behandeln.
                if quit_overlay_rects is None:
                    continue
                ok_r, cancel_r = quit_overlay_rects
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if ok_r.collidepoint(mx, my):
                        return ('menu', None)
                    elif cancel_r.collidepoint(mx, my):
                        show_quit_confirm = False
                        quit_hover        = None
                elif event.type == pygame.MOUSEMOTION:
                    if ok_r.collidepoint(mx, my):
                        quit_hover = 'ok'
                    elif cancel_r.collidepoint(mx, my):
                        quit_hover = 'cancel'
                    else:
                        quit_hover = None
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        return ('menu', None)
                    elif event.key == pygame.K_ESCAPE:
                        show_quit_confirm = False
                        quit_hover        = None

            # ── Reguläre Events ───────────────────────────────────────────
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                now_ms = pygame.time.get_ticks()

                # Win/Loss-Screen: Klick auf Save/Leave ignorieren
                if gs.game_over or gs.game_won:
                    continue

                # System-Buttons zuerst prüfen
                if leave_rect.collidepoint(mx, my):
                    show_quit_confirm = True
                    quit_hover        = None
                    continue
                if save_rect.collidepoint(mx, my) and not save_blocked:
                    save_game(gs)
                    save_flash_t = 0.7
                    continue
                if help_rect.collidepoint(mx, my):
                    show_help = True
                    continue

                # Die beiden Aktionsknöpfe senden nur ihre Taste – die ganze
                # Logik (samt Sperren) hängt weiter am KEYDOWN-Zweig unten.
                _space_r, _enter_r = renderer.action_button_rects()
                if _space_r.collidepoint(mx, my):
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=' '))
                    continue
                if _enter_r.collidepoint(mx, my):
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode='\r'))
                    continue

                # Projektionen sind reine Vorausschau: ein Klick darauf darf
                # nicht die verdeckte Brettkarte treffen. Er löst die Kette auf.
                if renderer.click_hits_projection(mx, my):
                    continue

                # Spielmodale
                if getattr(gs, 'abreise_warning_popup', None):
                    if (modal_rects and isinstance(modal_rects, tuple)
                            and modal_rects[0] == 'abreise_warning'):
                        btn_r = modal_rects[1]
                        if btn_r and btn_r.collidepoint(mx, my):
                            gs.abreise_warning_popup = None
                    continue

                if gs.kultist_announcement is not None:
                    if (modal_rects and isinstance(modal_rects, tuple)
                            and modal_rects[0] == 'kultist_announcement'):
                        btn_r = modal_rects[1]
                        if btn_r and btn_r.collidepoint(mx, my):
                            gs.kultist_announcement = None
                    continue

                if gs.danger_announcement is not None:
                    if (modal_rects and isinstance(modal_rects, tuple)
                            and modal_rects[0] == 'danger_announcement'):
                        btn_r = modal_rects[1]
                        if btn_r and btn_r.collidepoint(mx, my):
                            gs.dismiss_danger_announcement()
                    continue

                if gs.abreise_confirm is not None:
                    if modal_rects and len(modal_rects) == 2:
                        ok_r, cancel_r = modal_rects
                        if ok_r and ok_r.collidepoint(mx, my):
                            gs.confirm_abreise()
                        elif cancel_r and cancel_r.collidepoint(mx, my):
                            gs.cancel_abreise_confirm()
                    continue

                if gs.pending_dual is not None:
                    if modal_rects:
                        res1_r, res2_r, undo_r, confirm_r = modal_rects
                        if res1_r and res1_r.collidepoint(mx, my):
                            gs.click_dual(1)
                        elif res2_r and res2_r.collidepoint(mx, my):
                            gs.click_dual(2)
                        elif undo_r and undo_r.collidepoint(mx, my):
                            gs.dual_undo_alloc()
                        elif confirm_r and confirm_r.collidepoint(mx, my):
                            gs.confirm_dual()
                    continue

                if gs.pending_folge_choice is not None:
                    if modal_rects:
                        for i, rect in enumerate(modal_rects):
                            if rect and rect.collidepoint(mx, my):
                                gs.confirm_folge_choice(i)
                                break
                    continue

                if gs.ferne_wahl is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            gs.commit_ferne_wahl(idx)
                            break
                    continue

                if gs.weitere_viewing is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            if isinstance(idx, int):
                                gs.click_weitere_viewing_ziehen(idx)
                            else:
                                gs.commit_weitere_viewing(idx)
                            break
                    continue

                if gs.archiv_viewing is not None:
                    for rect, idx in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            gs.commit_archiv_viewing(idx)
                            break
                    continue

                # Nachschlage-Overlay (Ablage/Archiv durchblättern)
                if gs.pile_browse is not None:
                    for rect, key in (modal_rects or []):
                        if rect and rect.collidepoint(mx, my):
                            if key == 'prev':
                                gs.pile_browse_step(-1)
                            elif key == 'next':
                                gs.pile_browse_step(1)
                            else:
                                gs.close_pile_browse()
                            break
                    continue

                if gs.pending_card_target is not None:
                    hit = False
                    for rect, idx in renderer.slot_rects:
                        if rect.collidepoint(mx, my):
                            gs.click_slot(idx)
                            hit = True
                            break
                    if not hit:
                        # Auch Speicher-Karten dürfen Ziel sein (Bewährtes Vorgehen usw.)
                        for si, srect in renderer.storage_slot_rects:
                            if srect.collidepoint(mx, my):
                                gs.click_storage_slot(si)
                                break
                    continue

                if animating:
                    # Ausnahme: Klicks auf "ganzer_zug"-Karten (z.B. Schwäche,
                    # Verletzung) dürfen während laufender Animation passieren –
                    # analog zur Spacebar, damit kaskadierte uses>1-Gefahren
                    # ohne Wartezeit weggeklickt werden können.
                    ganzer_zug_click = False
                    for rect, idx in renderer.slot_rects:
                        if rect.collidepoint(mx, my):
                            sp = gs.slots[idx]
                            if (sp is not None and not sp.face_down
                                    and getattr(sp.card, 'ganzer_zug', False)):
                                ganzer_zug_click = True
                            break
                    if not ganzer_zug_click:
                        continue

                # ── Speicherslot-Auswahlmodus: Karte wählen ──────────────────
                if gs.pending_storage_select is not None:
                    handled = False
                    for rect, slot_idx in renderer.slot_rects:
                        if rect.collidepoint(mx, my):
                            gs.commit_storage_select('slot', slot_idx)
                            handled = True
                            break
                    if not handled:
                        for si, srect in renderer.storage_slot_rects:
                            if srect.collidepoint(mx, my) and si != gs.pending_storage_select:
                                gs.commit_storage_select('storage', si)
                                handled = True
                                break
                    if not handled:
                        gs.pending_storage_select = None
                    continue

                # Aufklapp-Dreiecke auf Ablage und Archiv: müssen VOR dem
                # Archiv-Klick geprüft werden, sie liegen auf der Deckkarte.
                if (renderer.disc_browse_rect
                        and renderer.disc_browse_rect.collidepoint(mx, my)):
                    gs.open_pile_browse('discard')
                    continue
                if (renderer.archiv_browse_rect
                        and renderer.archiv_browse_rect.collidepoint(mx, my)):
                    gs.open_pile_browse('archiv')
                    continue

                if renderer.weitere_rect and renderer.weitere_rect.collidepoint(mx, my):
                    gs.click_weitere_optionen()
                    continue
                if renderer.archiv_rect and renderer.archiv_rect.collidepoint(mx, my):
                    gs.click_archiv()
                    continue

                if renderer.abreise_btn_rect and renderer.abreise_btn_rect.collidepoint(mx, my):
                    if gs.abreise_mode is None:
                        gs.click_abreise_button()
                    continue

                # ── "Erhalte …"-Knopf aktiver leerer Slots ───────────────────
                refund_clicked = False
                for si, brect in renderer.storage_refund_btn_rects:
                    if brect.collidepoint(mx, my):
                        gs.deactivate_storage(si)
                        refund_clicked = True
                        break
                if refund_clicked:
                    continue

                # ── Speicherslot-Klick (Doppelklick vor Einfachklick) ────────
                storage_clicked = False
                for si, srect in renderer.storage_slot_rects:
                    if srect.collidepoint(mx, my):
                        if (_dblclick_storage == si
                                and (now_ms - _dblclick_storage_time) < DBLCLICK_MS):
                            _dblclick_storage = None
                            gs.double_click_storage(si)
                        else:
                            _dblclick_storage      = si
                            _dblclick_storage_time = now_ms
                            gs.click_storage_slot(si)
                        storage_clicked = True
                        break
                if storage_clicked:
                    continue

                # ── Switch-Pfeil (scalable-Option umdrehen) ──────────────────
                switch_clicked = False
                for srect, sidx in getattr(renderer, 'switch_arrow_rects', []):
                    if srect.collidepoint(mx, my):
                        gs.flip_option(sidx)
                        switch_clicked = True
                        break
                if switch_clicked:
                    continue

                # ── Tauschgriff (Kontakt): senkrechtes Kartenpaar tauschen ────
                # Muss VOR den Slots stehen; die Griffe liegen zwar in der Lücke
                # zwischen den Reihen, aber die Reihenfolge macht die Absicht
                # eindeutig (wie beim Switch-Pfeil).
                swap_clicked = False
                for srect, sidx in getattr(renderer, 'swap_arrow_rects', []):
                    if srect.collidepoint(mx, my):
                        gs.swap_slots(sidx)
                        swap_clicked = True
                        break
                if swap_clicked:
                    continue

                # ── Slot 1-12 (CT_CHOICE direkt; sonst Doppelklick-Priorität) ──
                for rect, idx in renderer.slot_rects:
                    if rect.collidepoint(mx, my):
                        _sp = gs.slots[idx]
                        if (_sp is not None and _sp.card.card_type == CT_CHOICE
                                and not _sp.face_down):
                            _crel = ((mx - rect.x) / rect.width,
                                     (my - rect.y) / rect.height)
                            gs.click_choice_half(idx,
                                'top' if my < rect.centery else 'bottom',
                                click_rel=_crel)
                        elif (_dblclick_slot == idx
                                and (now_ms - _dblclick_slot_time) < DBLCLICK_MS):
                            _dblclick_slot = None
                            gs.double_click_slot_to_storage(idx)
                        else:
                            _dblclick_slot      = idx
                            _dblclick_slot_time = now_ms
                            gs.click_slot(idx)
                        break

            elif event.type == pygame.KEYDOWN:
                # Win/Loss: R = gleicher Charakter, ESC = Menü
                if gs.game_over or gs.game_won:
                    if event.key == pygame.K_r:
                        return ('restart', gs.char_name)
                    elif event.key == pygame.K_ESCAPE:
                        return ('menu', None)
                    continue

                if getattr(gs, 'abreise_warning_popup', None):
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        gs.abreise_warning_popup = None
                    continue

                if gs.kultist_announcement is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        gs.kultist_announcement = None
                    continue

                if gs.danger_announcement is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        gs.dismiss_danger_announcement()
                    continue

                if gs.abreise_confirm is not None:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        gs.confirm_abreise()
                    elif event.key == pygame.K_ESCAPE:
                        gs.cancel_abreise_confirm()
                    continue

                if gs.pending_dual is not None:
                    if event.key == pygame.K_SPACE:
                        gs.confirm_dual()
                    elif event.key == pygame.K_ESCAPE:
                        gs.dual_escape()
                    continue

                if gs.pending_storage_select is not None:
                    if event.key == pygame.K_ESCAPE:
                        gs.pending_storage_select = None
                    continue

                if gs.pending_folge_choice is not None:
                    continue  # Leertaste/Enter während Kartenauswahl unterdrücken

                if gs.pending_card_target is not None:
                    if event.key == pygame.K_ESCAPE:
                        gs.pending_card_target = None
                    continue  # Leertaste/Enter während Kartenauswahl unterdrücken

                if gs.lange_hand_mode:
                    if event.key == pygame.K_ESCAPE:
                        gs.lange_hand_mode = False
                    continue

                if gs.ferne_wahl is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                     pygame.K_ESCAPE):
                        gs.commit_ferne_wahl(None)
                    continue

                if gs.weitere_viewing is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        gs.commit_weitere_viewing(None)
                    elif event.key == pygame.K_ESCAPE:
                        gs.commit_weitere_viewing('cancel')
                    continue
                if gs.archiv_viewing is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        gs.commit_archiv_viewing(None)
                    elif event.key == pygame.K_ESCAPE:
                        gs.commit_archiv_viewing('cancel')
                    continue
                if gs.pile_browse is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                     pygame.K_ESCAPE):
                        gs.close_pile_browse()
                    elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                        gs.pile_browse_step(1)
                    elif event.key in (pygame.K_LEFT, pygame.K_UP):
                        gs.pile_browse_step(-1)
                    continue

                if event.key == pygame.K_ESCAPE:
                    if not shuffling:
                        gs.undo_last()
                elif event.key == pygame.K_SPACE:
                    if not shuffling:
                        gs.commit_turn()
                        gs.do_pack_step()
                elif event.key == pygame.K_RETURN:
                    if not shuffling and not animating:
                        if not gs.selection:
                            if not gs.enter_mischen_gesperrt():
                                gs.reshuffle_manual()
                        else:
                            gs.commit_turn()


# ── Einstiegspunkt ────────────────────────────────────────────────────────────

def main():
    pygame.init()
    pygame.display.set_caption("Kultspiel des Jahres")
    clock = pygame.time.Clock()

    dm         = DisplayManager()
    renderer   = Renderer(dm.vsurf)
    renderer.set_display_info(*dm.get_display_info())
    highscores = load_highscores()
    defeats    = load_defeats()

    # DEBUG-Modus: Charakterauswahl überspringen
    if DEBUG_CHARAKTER not in (None, 'None'):
        debug_char = next(
            (c for c in CHARACTERS if c['id'] == DEBUG_CHARAKTER), CHARACTERS[0])
        gs = GameState(character=debug_char)
        action, _ = run_game(dm, clock, renderer, gs, highscores)
        while action == 'restart':
            gs = GameState(character=debug_char)
            action, _ = run_game(dm, clock, renderer, gs, highscores)
        pygame.quit(); sys.exit()

    # Hauptmenü-State-Machine
    while True:
        result = run_main_menu(dm, clock, renderer)

        if result == 'quit':
            break

        elif result == 'start':
            # Beim allerersten "Neues Spiel" die Kampagne wählen lassen.
            if not has_seen_popup('campaign_chosen'):
                if run_campaign_select(dm, clock, renderer) is None:
                    continue
                mark_popup_seen('campaign_chosen')
            # Highscores der aktuellen Kampagne laden (kann per Umschalter gewechselt sein).
            highscores[:] = load_highscores()
            chosen = run_character_select(dm, clock, renderer, highscores)
            if chosen is None:
                continue
            renderer.reset_character_select_clouds()
            gs = GameState(character=chosen)
            action, char_name = run_game(dm, clock, renderer, gs, highscores)
            while action == 'restart':
                char = next((c for c in CHARACTERS if c['name'] == char_name), chosen)
                gs = GameState(character=char)
                action, char_name = run_game(dm, clock, renderer, gs, highscores)
            highscores[:] = load_highscores()
            defeats[:] = load_defeats()
            renderer.reset_character_select_clouds()

        elif result == 'load':
            gs = run_load_screen(dm, clock, renderer)
            if gs is None:
                continue
            renderer.reset_character_select_clouds()
            action, char_name = run_game(dm, clock, renderer, gs, highscores)
            while action == 'restart':
                char = next((c for c in CHARACTERS if c['name'] == char_name), CHARACTERS[0])
                gs = GameState(character=char)
                action, char_name = run_game(dm, clock, renderer, gs, highscores)
            highscores[:] = load_highscores()
            defeats[:] = load_defeats()
            renderer.reset_character_select_clouds()

        elif result == 'tutorial':
            renderer.reset_character_select_clouds()
            if not has_seen_popup('tutorial_opened'):
                mark_popup_seen('tutorial_opened')
                start_step = 0
            else:
                start_step = run_tutorial_chapter_select(dm, clock, renderer)
                if start_step is None:
                    continue
            tut_result = run_tutorial_einfuehrung(dm, clock, renderer, start_step)
            if tut_result == 'new_game':
                highscores[:] = load_highscores()
                chosen = run_character_select(dm, clock, renderer, highscores)
                if chosen is None:
                    continue
                renderer.reset_character_select_clouds()
                gs = GameState(character=chosen)
                action, char_name = run_game(dm, clock, renderer, gs, highscores)
                while action == 'restart':
                    char = next((c for c in CHARACTERS if c['name'] == char_name), chosen)
                    gs = GameState(character=char)
                    action, char_name = run_game(dm, clock, renderer, gs, highscores)
                highscores[:] = load_highscores()
                defeats[:] = load_defeats()
                renderer.reset_character_select_clouds()

        elif result == 'highscores':
            highscores[:] = load_highscores()
            defeats[:]    = load_defeats()
            run_highscores_screen(dm, clock, renderer, highscores, defeats)

        elif result == 'options':
            if run_options(dm, clock, renderer) == 'reset':
                # „Alles löschen": Listen leeren und zurück ins Hauptmenü –
                # die Kampagnenwahl und das Tutorial fragen wieder von vorn.
                highscores[:] = []
                defeats[:]    = []
                renderer.reset_character_select_clouds()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
