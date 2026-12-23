"""A cara que a fala pede aparece por cima do retrato animado; a fotinha do DarkChat é de quem está falando."""
import pygame

from game import contatos, pc, retratos
from game.config import BUYERS


def _retrato():
    pygame.init()
    pygame.display.set_mode((8, 8))
    quadros = []
    for i in range(len(retratos.ANIM_FRAMES)):
        s = pygame.Surface(retratos.SIZE, pygame.SRCALPHA)
        s.fill((i * 20, 0, 0, 255))
        quadros.append(s)
    a = retratos.AnimPortrait(quadros, retratos.ANIMATIONS)
    caras = []
    for cor in ((0, 255, 0), (0, 0, 255)):
        s = pygame.Surface(retratos.SIZE, pygame.SRCALPHA)
        s.fill(cor, (60, 60, 40, 40))
        caras.append(s)
    a.caras["desconfiado"] = caras
    a.next_blink = 99
    return a


def test_so_o_rosto_muda_e_a_boca_acompanha_a_fala():
    a = _retrato()
    assert a.frame("neutro") is a.frames[0] and a.frame("rindo") is a.frames[0]        # sem a arte da pose, tudo como antes
    parado = a.frame("desconfiado")
    assert parado.get_at((70, 70))[:3] == (0, 255, 0) and parado.get_at((10, 10)) == a.frames[0].get_at((10, 10))
    a.update(0.2, True)
    assert a.index() == 3 and a.frame("desconfiado").get_at((70, 70))[:3] == (0, 0, 255)
    a.play("drag")
    assert a.frame("desconfiado") is a.frames[6]                                       # no trago vale o quadro de sempre


def test_cada_contato_tem_a_sua_fotinha(monkeypatch):
    pedidos = []
    monkeypatch.setattr(pc, "_rosto", lambda n: pedidos.append(n))                     # sem arte: continua a letra
    pygame.init()
    s = pygame.Surface((40, 40))
    for nome in [*(i["nome"] for i in contatos.INFO.values()), *BUYERS, "Alguém"]:
        pc._avatar(s, nome, (0, 0))
    assert pedidos[:3] == ["vitin", "antonio", "atravessador"] and pedidos[-1] == "sombra"
    assert set(pedidos[3:-1]) == {"comprador", "comprador_b", "comprador_c", "comprador_d", "comprador_e"}
    assert s.get_at((9, 1)) != (0, 0, 0, 255)
