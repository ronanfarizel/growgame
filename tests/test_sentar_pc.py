"""Ronnie senta na cadeira (virada pro PC) antes de abrir o PC e levanta depois; dica da janela."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import CHAIR_POS, DESK_POS, WINDOW_PIECE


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


def test_com_prensado_na_mao_a_roda_troca_fumar_pelo_pc():
    from game.pc import PCScene
    g = _game()
    gs = g.scenes[0]
    gs.world.inv.prensado = 2
    gs.tool = "prensado"
    gs.player.x, gs.player.y = CHAIR_POS[0] + 0.6, CHAIR_POS[1] + 1.2
    assert gs.options()[0] == "fumar" and DESK_POS in gs.options()
    assert gs.smoke_aim()                                       # de cara: fumar
    while gs.selected() != DESK_POS:
        gs.cycle_target(1)                                      # roda do mouse até o PC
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


def test_barra_slots_fixos_item_so_quando_tem():
    from game import ui
    g = _game()
    gs = g.scenes[0]
    w = gs.world
    w.inv.seeds = {k: 0 for k in w.inv.seeds}
    w.inv.terra = w.inv.super_solo = w.inv.prensado = 0
    w.inv.tesoura = False
    assert ui.visible_tool_ids(w) == ["mao", "regador"]
    w.inv.tesoura = True                                       # a tesoura aparece na barra, na tecla 8
    assert ui.visible_tool_ids(w) == ["mao", "regador", "tesoura"] and ui.barra(w)[7] == "tesoura"
    gs.select_slot(5)                                           # slot vazio funciona como a mão
    assert gs.tool_id == "mao" and gs.slot_na_mao() == 5
    w.inv.seeds["lenta"] = 1
    gs.select_slot(6)
    assert gs.tool_id == "semente:lenta"                       # comprou: aparece no slot dela
    w.inv.seeds["lenta"] = 0                                    # plantou a última: slot vazio de novo
    assert gs.tool_id == "mao"



def test_roda_alterna_entre_dois_vasos():
    from game.world import Pot
    g = _game()
    gs = g.scenes[0]
    w = gs.world
    w.pots.append(Pot(2, 2))
    gs.player.x, gs.player.y = 3.3, 2.0                         # entre os vasos (2,1) e (2,2)
    vasos = [o for o in gs.options() if isinstance(w.object_at(*o), Pot)]
    assert len(vasos) == 2
    first = gs.target()
    gs.cycle_target(1)
    assert gs.target() != first and gs.target() in vasos
    gs.cycle_target(1)
    gs.cycle_target(-1)
    assert gs.target() in vasos


def test_pc_da_boot_so_uma_vez_por_dia():
    from game.pc import PCScene
    g = _game()
    gs = g.scenes[0]
    assert PCScene(g, gs).booting()                             # primeira vez no dia: liga
    assert not PCScene(g, gs).booting()                         # de novo no mesmo dia: já está ligado
    gs.world.clock.day += 1
    assert PCScene(g, gs).booting()                             # dia seguinte: liga de novo


def test_pc_pela_cadeira_e_roda_que_nao_se_perde():
    from main import Game
    from game.config import CHAIR_POS, DESK_POS, REACH
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.player.x, gs.player.y = CHAIR_POS[0] + 1.6, CHAIR_POS[1] + 0.9            # perto da cadeira, longe da mesa
    assert gs.player.dist_to_tile(*DESK_POS) > REACH and DESK_POS in gs.options()
    assert gs.no_pc_pela_cadeira(CHAIR_POS) == DESK_POS
    gs.world.inv.prensado = 1
    gs.tool = "prensado"
    lista = gs.lista_de_acoes()
    assert {"Ligar o PC", "Dichavar e fumar"} <= {nome for _, nome in lista}
    gs.mouse_tile = DESK_POS
    gs.cycle_target(1)
    escolhida = gs.selected()
    assert escolhida != DESK_POS
    gs.tile_under = lambda pos: DESK_POS                                          # tremida no mesmo lugar
    gs.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=(1, 1)))
    assert gs.selected() == escolhida
    gs.draw(g.canvas, g.hud)


def test_aviso_de_mensagem_nova_no_pc():
    from game import contatos
    from game.pc import PCScene
    g = _game()
    w = g.scenes[0].world
    for c in ("vitin", "antonio"):
        contatos.show(w, c)
        contatos.flush(w, c)
        w.contatos[c]["lido"] = len(w.contatos[c]["chat"])
    pc = PCScene(g, g.scenes[0])
    pc.t, pc.app = 99.0, "loja"
    g.push(pc)
    assert pc.nao_lidas() == 0 and pc.aviso is None
    contatos.ele(w, "vitin", "E aí, *mano*!")
    while w.contatos["vitin"]["fila"]:
        pc.update(0.1)
    assert pc.nao_lidas() == 1 and pc.aviso[:3] == ["vitin", "Vitin", "E aí, mano!"]
    g.draw()
    assert pc.aviso_rect and pc.bandeja_rect
    pc.abrir_conversa(pc.aviso[0])
    assert (pc.app, pc.detail, pc.nao_lidas(), pc.aviso) == ("papo", "vitin", 0, None)
    contatos.ele(w, "vitin", "Tá aí?")                     # com a conversa aberta não precisa de aviso
    while w.contatos["vitin"]["fila"]:
        pc.update(0.1)
    assert pc.aviso is None and pc.nao_lidas() == 0
    g.draw()
    assert pc.bandeja_rect is None
