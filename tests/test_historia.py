"""O primeiro baseado (missão "Enfim sexta"): o Ronnie anda sozinho até a janela e relaxa vendo a rua."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.config import SMOKE_SECONDS
from game import roteiro
from game.historia import HistoriaScene
from game.janela import WindowScene
from main import Game


def _fuma(g, gs):
    gs.world.inv.prensado = 2
    gs.tool = "prensado"
    gs.player.x, gs.player.y = 4.5, 4.5
    gs.act()
    for _ in range(int(SMOKE_SECONDS * 60) + 5):
        g.step([], 1 / 60)


def test_primeiro_baseado_anda_ate_a_janela_e_relaxa():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro["etapa"] = "fumar"
    _fuma(g, gs)
    assert gs.walk_to is not None and gs.busy()
    start = (gs.player.x, gs.player.y)
    gs.held.add("s")                                    # durante a caminhada as teclas não mexem nele
    for _ in range(int(gs.WALK_MAX * 60) + 10):
        g.step([], 1 / 60)
        if isinstance(g.scenes[-1], WindowScene):
            break
    top = g.scenes[-1]
    assert isinstance(top, WindowScene) and top.fumaca and "descanso" in top.falas[0]
    assert gs.near_window() and (gs.player.x, gs.player.y) != start
    g.step([], 1.0)
    e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
    g.step([e], 1 / 60)                                 # a caixa some, mas ele fica olhando a paisagem
    g.step([e], 1 / 60)                                 # apertou E de novo sem querer: não sai
    for _ in range(600):
        g.step([], 1 / 60)
    g.draw()
    assert g.scenes[-1] is top and not top.falando() and not roteiro.has(gs.world, "janela0")
    g.step([e], 1 / 60)                                 # sai quando quiser
    assert roteiro.has(gs.world, "janela0") and roteiro.etapa(gs.world) == "videos"


def test_segundo_baseado_nao_repete_a_historia():
    g = Game(headless=True)
    gs = g.scenes[0]
    _fuma(g, gs)                                        # fora da missão "fumar": só fuma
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


def test_cartoes_do_roteiro_e_pensamento():
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro["cenas"].append("demissao")
    w.clock.day, w.clock.minutes = 3, 7 * 60
    g.step([], 1 / 60)
    top = g.scenes[-1]
    assert isinstance(top, HistoriaScene) and "despertador" in top.falas[0] and any("gerente" in f for f in top.falas) and not top.overlay
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)], 1 / 60)
    assert w.clock.hour == 13 and roteiro.has(w, "demissao")
    for _ in range(5):                                  # o pensamento depois da demissão (por cima do quarto)
        g.step([], 1 / 60)
        if isinstance(g.scenes[-1], HistoriaScene):
            break
    assert isinstance(g.scenes[-1], HistoriaScene) and g.scenes[-1].overlay
    g.draw()


def test_transicao_com_desenho_cobre_o_quarto_e_faz_a_acao_uma_vez():
    from game.historia import TransicaoScene
    g, feito = Game(headless=True), []
    t = TransicaoScene(g, "1 hora depois...", lambda: feito.append(1))
    assert t.desenho is None and t.SECONDS == 1.6                 # sem número, tela preta como antes
    t.desenho, t.SECONDS = pygame.Surface((640, 360)), t.COM_DESENHO
    t.desenho.fill((200, 30, 30))
    g.push(t)
    while not feito:
        g.step([], 1 / 30)
    assert g.hud.get_at((10, 10)) == (200, 30, 30, 255)           # na hora do pulo o quarto não aparece
    for _ in range(60):
        g.step([], 1 / 30)
    assert feito == [1] and g.scenes[-1] is not t
    p = TransicaoScene(g, "...", lambda: feito.append(2))          # com tecla: faz a ação e já vai saindo
    p.desenho, p.SECONDS = t.desenho, t.COM_DESENHO
    g.push(p)
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, unicode="", mod=0)], 1 / 30)
    assert feito == [1, 2]


def test_passagens_com_o_boneco_cobrem_o_quarto():
    from game.historia import TransicaoScene
    for n, nome in TransicaoScene.BONECO.items():
        g, feito = Game(headless=True), []
        t = TransicaoScene(g, "...", lambda: feito.append(1), n)
        assert t.viva == nome and t.desenho is None and t.SECONDS == t.COM_DESENHO
        g.push(t)
        while not feito:
            g.step([], 1 / 30)
        assert g.hud.get_at((10, 10)).a == 0 and len({tuple(g.canvas.get_at((x, 300))) for x in range(0, 1280, 40)}) > 5
        for _ in range(90):
            g.step([], 1 / 30)
        assert feito == [1] and g.scenes[-1] is not t


def test_o_desenho_da_transicao_nao_desmente_a_hora_nem_a_casa():
    from game.historia import desenho_da_transicao as d
    from game.world import World
    w = World()
    w.clock.minutes = 12 * 60
    assert [d(w, n) for n in range(4)] == [0, None, None, 3]
    w.clock.minutes = 22 * 60
    assert [d(w, n) for n in range(4)] == [None, 1, 2, None]
    w.stats["despejo"] = True                                     # no quartinho a parede é outra
    assert [d(w, n) for n in range(4)] == [None] * 4


def test_entre_o_gesto_e_o_pensamento_ele_respira():
    g = Game(headless=True)
    gs, feito = g.scenes[0], []
    gs.respira(lambda: feito.append(1))
    for _ in range(9):
        g.step([], 1 / 30)
    assert gs.busy() and not feito                                # 0,3 s: ainda parado, sem outra ação
    for _ in range(4):
        g.step([], 1 / 30)
    assert feito == [1] and gs.respiro is None
