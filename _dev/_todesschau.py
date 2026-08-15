"""Todesschau: acht Todesanimationen am Stück, eine je Charakter.

Je Charakter spielt ein Affe aus `_affen.py` – im Zeitraffer, aber sichtbar –
bis er stirbt; dann läuft die Todesanimation in Echtzeit ab. Danach der
nächste Charakter.

Damit auch wirklich gestorben wird, reist dieser Affe NIE ab (ABREISE_AB wird
hochgesetzt). Endet eine Partie trotzdem ohne Tod (Deckexplosion, Zugreißleine),
wird sofort mit dem nächsten Startwert weitergewürfelt.

    python _dev/_todesschau.py            – alle Charaktere
    python _dev/_todesschau.py aspirant   – nur diese (mehrere Namen erlaubt)

Tasten:  Leertaste – Charakter überspringen
         + / -     – Zeitraffer schneller/langsamer
         ESC       – Schluss
"""
import os
import sys

# MUSS vor dem _affen-Import stehen: dort steht ein setdefault auf den
# Dummy-Treiber, und ohne Fenster gäbe es nichts zu sehen. setdefault statt
# Zuweisung, damit ein Aufrufer für einen Rauchtest weiter 'dummy' erzwingen kann.
os.environ.setdefault('SDL_VIDEODRIVER', 'windows')

_DEV     = os.path.dirname(os.path.abspath(__file__))
_PROJEKT = os.path.dirname(_DEV)
sys.path.insert(0, _DEV)
sys.path.insert(0, _PROJEKT)

import random

import _affen                     # bringt pygame, settings, GameState mit
import pygame

from config import FPS, WIDTH, HEIGHT
from carddata import CHARACTERS
from gamestate import GameState
from kulturspiel import DisplayManager
from renderer import Renderer

# Affenschritte je gezeichnetem Bild. 1 = Echtzeit, 10 ≈ 30-facher Zeitraffer.
TEMPO_START = 10
TEMPO_MAX   = 40
PAUSE_NACH  = 1.5     # Sekunden Standbild, bevor der nächste Charakter dran ist
# Reißleine gegen Partien, die sich festfahren (typisch sind ~2000 Schritte).
SCHRITT_LIMIT = 60000

_affen.ABREISE_AB = 999      # dieser Affe reist nicht ab, dieser Affe stirbt


def _schritt(gs, rng):
    """Ein einzelner Affenschritt (der Rumpf von _affen.eine_partie, aber ohne
    das blockierende settle() – hier muss zwischendurch gezeichnet werden).
    Gibt zurück, ob ein Zug bestätigt wurde."""
    if gs.game_over or gs.game_won:
        return False
    if _affen.overlays(gs, rng):
        return False
    if gs.is_animating() or gs.is_shuffling() or gs.flying_cards:
        gs.tick(0.05)
        return False
    if gs.abreise_mode == 'ready':
        gs.click_abreisen_button()
        return False
    _affen.waehle_choices(gs, rng)
    _affen.klicke_alles(gs, rng)
    gs.commit_turn()
    gs.do_pack_step()
    _affen.loese_kombi_sackgasse(gs)
    return True


def _hud(renderer, zeile):
    txt = renderer.font_label.render(zeile, True, (255, 235, 160))
    pad = 8
    bg  = pygame.Surface((txt.get_width() + pad * 2, txt.get_height() + pad * 2),
                         pygame.SRCALPHA)
    bg.fill((0, 0, 0, 170))
    renderer.screen.blit(bg, (WIDTH // 2 - bg.get_width() // 2, HEIGHT - 46))
    renderer.screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT - 46 + pad))


def _events(dm, renderer, tempo):
    """Gibt (tempo, aktion) zurück; aktion ∈ {None, 'skip', 'quit'}."""
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            return tempo, 'quit'
        if ev.type != pygame.KEYDOWN:
            continue
        if ev.key == pygame.K_ESCAPE:
            return tempo, 'quit'
        if ev.key == pygame.K_SPACE:
            return tempo, 'skip'
        if ev.key == pygame.K_F11:
            dm.toggle_fullscreen()
            renderer.set_display_info(*dm.get_display_info())
        elif ev.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            tempo = min(TEMPO_MAX, tempo + 2)
        elif ev.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            tempo = max(1, tempo - 2)
    return tempo, None


def eine_partie(dm, renderer, clock, char, versuch, nr, gesamt, tempo):
    """Spielt EINE Partie sichtbar. Gibt (ergebnis, tempo) zurück,
    ergebnis ∈ {'tod', 'kein_tod', 'skip', 'quit'}."""
    seed = _affen._seed(char['id'], versuch)
    rng  = random.Random(seed)
    random.seed(seed)                     # gamestate benutzt das globale random
    gs   = GameState(character=char)
    renderer.mouse = (-1, -1)
    commits = 0
    schritte = 0
    nach     = 0.0        # Standbildzeit nach dem letzten Splitter

    while True:
        dt = clock.tick(FPS) / 1000.0

        if gs.death_anim is not None:
            gs.tick(dt)                   # die Animation läuft in ECHTZEIT
            # NICHT an death_anim.t hängen: die Uhr wird dort gedeckelt, sobald
            # die Splitter draußen sind, und liefe nie über PAUSE_NACH hinaus.
            if gs.death_anim.burst_over():
                nach += dt
            fertig = nach >= PAUSE_NACH
        else:
            fertig = False
            for _ in range(tempo):
                if gs.death_anim is not None or gs.game_won:
                    break
                schritte += 1
                if _schritt(gs, rng):
                    commits += 1
            if (gs.game_won or commits > _affen.MAX_COMMITS
                    or schritte > SCHRITT_LIMIT
                    or len(gs.draw_pile) + len(gs.discard_pile) > _affen.DECK_LIMIT):
                return 'kein_tod', tempo

        renderer.draw(gs)
        if gs.death_anim is None:
            _hud(renderer, f"{nr}/{gesamt}  {char['name']}   ·   Zug {gs.turn_no}"
                           f"   ·   Tempo ×{tempo}   ·   "
                           f"Leertaste = weiter, +/− = Tempo, ESC = Ende")
        dm.flip()

        tempo, aktion = _events(dm, renderer, tempo)
        if aktion == 'quit':
            return 'quit', tempo
        if aktion == 'skip':
            return 'skip', tempo
        if fertig:
            return 'tod', tempo


def main():
    wunsch = [a.lower() for a in sys.argv[1:]]
    chars  = [c for c in CHARACTERS if not c.get('hidden')]
    if wunsch:
        chars = [c for c in chars if c['id'].lower() in wunsch]
    if not chars:
        print('Kein passender Charakter. Bekannt:',
              ', '.join(c['id'] for c in CHARACTERS if not c.get('hidden')))
        return

    pygame.display.set_caption('Todesschau')
    dm       = DisplayManager()
    renderer = Renderer(dm.vsurf)
    renderer.set_display_info(*dm.get_display_info())
    clock    = pygame.time.Clock()
    tempo    = TEMPO_START

    for nr, char in enumerate(chars, 1):
        versuch = 0
        while True:
            print(f"{nr}/{len(chars)}  {char['name']} – Versuch {versuch + 1} …",
                  flush=True)
            ergebnis, tempo = eine_partie(dm, renderer, clock, char, versuch,
                                          nr, len(chars), tempo)
            if ergebnis == 'quit':
                pygame.quit()
                return
            if ergebnis in ('tod', 'skip'):
                print(f"    → {ergebnis}", flush=True)
                break
            print('    → ohne Tod beendet, nächster Startwert', flush=True)
            versuch += 1

    print('Fertig.')
    pygame.quit()


if __name__ == '__main__':
    main()
