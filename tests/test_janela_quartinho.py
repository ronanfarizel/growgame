"""A janela e a lupa do quartinho mostram o quartinho; no apartamento continua a janela de madeira."""
import pygame

from game import despejo, janela, roteiro
from main import Game


def _jogo(quartinho: bool):
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    if quartinho:
        despejo.aplicar(gs.world)
        despejo.estado(gs.world)["chama"] = True
        gs.set_world(gs.world)
    gs.chegada = None
    return g, gs


def _vista(g, gs, hora):
    s = janela.WindowScene(g, gs, None, minutos=hora * 60)
    g.push(s)
    g.draw()
    img = pygame.image.tobytes(g.canvas, "RGB")
    g.pop()
    return s, img


def test_quartinho_tem_a_janela_dele():
    g, gs = _jogo(True)
    dia, foto_dia = _vista(g, gs, 12)
    assert dia.quartinho is not None and not dia.curtain
    assert _vista(g, gs, 23)[1] == _vista(g, gs, 3)[1] != foto_dia            # a noite é uma só, até de madrugada
    gs.world.stats["janela_fechada"] = True
    assert _vista(g, gs, 12)[1] != foto_dia


def test_apartamento_continua_com_a_cortina():
    g, gs = _jogo(False)
    s, _ = _vista(g, gs, 12)
    assert s.quartinho is None and s.scene_img is not None and len(s.curtain) == janela.FRAMES


def test_passaro_so_aparece_no_vidro():
    g, gs = _jogo(True)
    s = janela.WindowScene(g, gs, None, minutos=720)
    vidro = pygame.Rect(364, 122, 552, 464)
    fotos = []
    for t in (0.0, 5.0, 7.0, 9.0):                                              # antes e durante a passagem
        s.t = t
        c, h = pygame.Surface((1280, 720)), pygame.Surface((640, 360), pygame.SRCALPHA)
        s.draw(c, h)
        fotos.append(c)
    assert len({pygame.image.tobytes(f, "RGB") for f in fotos}) == 4
    for f in fotos:
        f.fill((0, 0, 0), vidro)
        f.fill((0, 0, 0), (624, 0, 32, 720))
    assert len({pygame.image.tobytes(f, "RGB") for f in fotos}) == 1


def test_barra_do_meio_fica_na_frente():
    for v in janela.VIDROS:
        assert not v.colliderect((626, 0, 28, 720))
