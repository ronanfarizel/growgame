"""O primeiro baseado: o Ronnie anda sozinho até a janela e a história aparece (game/historia.py)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import SMOKE_SECONDS
from game.historia import FALAS, HistoriaScene
from main import Game


def _fuma(g, gs):
    gs.world.inv.prensado = 2
    gs.tool = "prensado"
    gs.player.x, gs.player.y = 4.5, 4.5
    gs.act()
    for _ in range(int(SMOKE_SECONDS * 60) + 5):
        g.step([], 1 / 60)


def test_primeiro_baseado_anda_ate_a_janela_e_conta_a_historia():
    g = Game(headless=True)
    gs = g.scenes[0]
    _fuma(g, gs)
    assert gs.walk_to is not None and gs.busy()
    start = (gs.player.x, gs.player.y)
    gs.held.add("s")                                    # durante a caminhada as teclas não mexem nele
    for _ in range(int(gs.WALK_MAX * 60) + 10):
        g.step([], 1 / 60)
        if isinstance(g.scenes[-1], HistoriaScene):
            break
    assert isinstance(g.scenes[-1], HistoriaScene)
    assert gs.near_window() and (gs.player.x, gs.player.y) != start
    e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
    for _ in range(len(FALAS)):
        g.step([], 1.0)                                 # deixa o quadro entrar
        g.step([e], 1 / 60)
    assert g.scenes[-1] is gs and gs.world.stats["historia"] and "Loja" in gs.banner + "".join(gs.banner_queue)


def test_segundo_baseado_nao_repete_a_historia():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.stats["historia"] = True
    _fuma(g, gs)
    assert gs.walk_to is None and g.scenes[-1] is gs
