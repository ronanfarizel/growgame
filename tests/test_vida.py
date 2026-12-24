"""A vida do quarto: o vento na cortina e as manias do Ronnie parado (game/vida.py)."""
import pygame

from game import roteiro, ui, vida
from main import Game


def _quarto():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    gs.set_world(gs.world)
    gs.chegada = None
    gs.player.facing = "s"
    return g, gs


def test_mania_vem_sozinha_e_qualquer_tecla_corta():
    g, gs = _quarto()
    vistas = set()
    for _ in range(30 * 70):
        gs.manias.update(1 / 30, True)
        if gs.manias.nome:
            vistas.add(gs.manias.nome)
            assert gs.manias.quadro(gs.sprites.idle, gs.t) is not None
    assert vistas == set(vida.MANIAS)
    gs.manias.nome, gs.manias.t = "olha", 0.1
    g.step([], 1 / 60)
    onde = gs.player.facing
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h, mod=0, unicode="")], 1 / 60)
    assert gs.manias.nome is None and gs.player.facing == onde           # só desenho: ele não vira de verdade
    gs.manias.nome = "pe"
    gs.manias.update(1 / 60, False)
    assert gs.manias.nome is None


def test_movimento_reduzido_deixa_tudo_quieto(monkeypatch):
    _g, gs = _quarto()
    monkeypatch.setattr(ui, "MOVIMENTO", False)
    for _ in range(30 * 30):
        gs.manias.update(1 / 30, True)
        assert gs.manias.nome is None
    s = pygame.Surface((1280, 720))
    antes = s.get_view("2").raw
    vida.cortina(s, gs.bg, gs.bg, (242, 34), 1.0)
    assert s.get_view("2").raw == antes


def test_o_vento_so_mexe_no_pano():
    _g, gs = _quarto()
    s = pygame.Surface((1280, 720))
    t = max((k / 10 for k in range(400)), key=vida.sopro)
    vida.cortina(s, gs.bg, gs.bg, (242, 34), t)
    r = pygame.mask.from_threshold(s, (0, 0, 0), (1, 1, 1, 255))
    r.invert()
    area = r.get_bounding_rects()
    assert area
    junto = area[0].unionall(area[1:])
    assert pygame.Rect(766, 142, vida.CORTINA.w + vida.VENTO + 4, vida.CORTINA.h).contains(junto)
