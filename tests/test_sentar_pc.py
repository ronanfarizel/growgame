"""Ronnie senta na cadeira (virada pro PC) antes de abrir o PC e levanta depois; dica da janela."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import CHAIR_POS, WINDOW_PIECE


def _game():
    from main import Game
    return Game(headless=True)


def test_senta_antes_do_pc_e_levanta_depois():
    from game.pc import PCScene
    g = _game()
    gs = g.scenes[0]
    if gs.chair_seated is None:                      # sem a arte da cadeira o jogo não senta
        return
    gs.player.x, gs.player.y = CHAIR_POS[0] + 0.6, CHAIR_POS[1] + 1.2
    pos = (gs.player.x, gs.player.y)
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=0, unicode="e", scancode=0)], 1 / 60)
    assert gs.sit and gs.sit[0] == "sentando" and gs.busy()
    assert not isinstance(g.scenes[-1], PCScene)
    for _ in range(60):
        g.step([], 1 / 60)
        if isinstance(g.scenes[-1], PCScene):
            break
    assert isinstance(g.scenes[-1], PCScene) and gs.sit[0] == "no_pc"
    g.pop()                                          # fechou o PC
    g.step([], 1 / 60)
    assert gs.sit and gs.sit[0] == "levantando"
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.sit is None and not gs.busy()
    assert (gs.player.x, gs.player.y) == pos         # levanta onde estava


def test_perto_da_janela_tem_dica():
    g = _game()
    gs = g.scenes[0]
    gs.player.x, gs.player.y = WINDOW_PIECE + 1.2, 0.9
    assert gs.near_window()
    gs.player.x, gs.player.y = CHAIR_POS[0] + 0.6, CHAIR_POS[1] + 1.2
    assert not gs.near_window()


def test_perto_do_vaso_nao_e_perto_da_janela():
    g = _game()
    gs = g.scenes[0]
    gs.player.x, gs.player.y = WINDOW_PIECE + 0.5, 1.9           # na frente do vaso embaixo da janela
    assert not gs.near_window()
    gs.player.x, gs.player.y = WINDOW_PIECE + 1.5, 0.6           # encostado na parede da janela
    assert gs.near_window()


def test_com_prensado_na_mao_ainda_abre_o_pc():
    from game.pc import PCScene
    g = _game()
    gs = g.scenes[0]
    gs.world.inv.prensado = 2
    gs.tool = "prensado"
    gs.player.x, gs.player.y = CHAIR_POS[0] + 0.6, CHAIR_POS[1] + 1.2
    gs.act()
    assert gs.smoke_t < 0                                       # não começou a fumar
    for _ in range(60):
        g.step([], 1 / 60)
    assert isinstance(g.scenes[-1], PCScene)


def test_prensado_longe_de_tudo_fuma():
    g = _game()
    gs = g.scenes[0]
    gs.world.inv.prensado = 2
    gs.tool = "prensado"
    gs.player.x, gs.player.y = 4.5, 4.5
    gs.act()
    assert gs.smoke_t >= 0


def test_barra_so_mostra_o_que_tem():
    from game import ui
    g = _game()
    w = g.scenes[0].world
    w.inv.seeds = {k: 0 for k in w.inv.seeds}
    w.inv.fert = w.inv.fert_premium = w.inv.terra = w.inv.super_solo = w.inv.prensado = 0
    assert ui.visible_tool_ids(w) == ["mao", "regador"]
    w.inv.seeds["lenta"] = 1
    assert ui.visible_tool_ids(w) == ["mao", "regador", "semente:lenta"]
    gs = g.scenes[0]
    gs.select_slot(2)
    assert gs.tool_id == "semente:lenta"
    w.inv.seeds["lenta"] = 0                                    # plantou a última: volta para a mão
    assert gs.tool_id == "mao"
