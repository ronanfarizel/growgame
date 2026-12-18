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


def test_cena_animada_usa_os_quadros(tmp_path, monkeypatch):
    from game import historia
    Game(headless=True)                                 # display pronto para o convert()
    cenas = tmp_path / "png" / "cenas"
    cenas.mkdir(parents=True)
    for k, cor in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255)]):
        s = pygame.Surface((640, 360))
        s.fill(cor)
        pygame.image.save(s, str(cenas / f"intro_0_{k}.png"))
    s.fill((9, 9, 9))
    pygame.image.save(s, str(cenas / "intro_1.png"))
    monkeypatch.setattr(historia, "ASSETS", tmp_path)
    assert len(historia.load_scene(0)) == 3            # animada: 3 quadros
    assert len(historia.load_scene(1)) == 1            # parada: a imagem única
    assert historia.load_scene(2) == []                # sem arte
