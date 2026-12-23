"""Regar, plantar e colher: um passo rápido até o lado do vaso, sem travar, sem atravessar vaso e sem trocar de alvo."""
import math

import pytest

from game import casa, despejo, roteiro
from game.config import REACH
from game.plant import Plant
from game.world import VASO_RAIO, Pot
from main import Game

JUNTOS = [(2, 2), (3, 2), (2, 3), (3, 3)]


def _casa(nome):
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    if nome == "quartinho":
        despejo.aplicar(w)
    assert casa.lugar(w) == {"predio": "", "quartinho": "quartinho", "novo": "ape"}[nome]
    w.pots = [Pot(c, r) for c, r in JUNTOS]
    gs.set_world(w)
    gs.chegada = None
    w.inv.regador = True
    return g, gs, w


@pytest.mark.parametrize("nome", ["predio", "quartinho", "novo"])
def test_quatro_vasos_juntos_de_varios_pontos(nome, monkeypatch):
    if nome == "novo":
        monkeypatch.setattr(casa, "morou", lambda w: True)
    g, gs, w = _casa(nome)
    type(gs).tool_id, velho = property(lambda s: s.tool), type(gs).tool_id
    try:
        for pot in w.pots:
            alvo = (pot.col, pot.row)
            for k in range(8):
                for d in (0.6, 1.4):
                    x = pot.col + 0.5 + d * math.cos(k * math.pi / 4)
                    y = pot.row + 0.5 + d * math.sin(k * math.pi / 4)
                    if w.bate(x, y) or math.hypot(x - pot.col - .5, y - pot.row - .5) > REACH:
                        continue
                    pot.soil, pot.soil_cycles, pot.plant = "vegetal", 3, Plant("rapida", stage="vegetativo", water=0.1)
                    w.inv.agua = 5
                    gs.player.x, gs.player.y, gs.pick, gs.tool = x, y, alvo, "regador"
                    gs.act()
                    assert pot.plant.water > 0.1 and gs.action[0] == "regar"      # o efeito é na hora
                    n = 0
                    while gs.busy():
                        g.step([], 1 / 60)
                        n += 1
                        assert not w.bate(gs.player.x, gs.player.y)
                        assert all(math.dist((gs.player.x, gs.player.y), (q.col + .5, q.row + .5)) >= VASO_RAIO - 1e-6 for q in w.pots)
                        assert n < 60 * 1.3
                    assert gs.target() == alvo
    finally:
        type(gs).tool_id = velho


def test_tecla_nova_no_meio_do_passo_nao_prende():
    g, gs, w = _casa("predio")
    pot = w.pots[3]
    pot.soil, pot.soil_cycles, pot.plant = "vegetal", 3, Plant("rapida", stage="vegetativo", water=0.1)
    w.inv.agua = 5
    gs.player.x, gs.player.y, gs.pick = 4.5, 4.4, (3, 3)
    gs.tool = "regador"
    gs.act()
    assert gs.passo is not None
    gs.held.add("l")
    g.step([], 1 / 60)
    g.step([], 1 / 60)
    assert gs.passo is None and gs.action is not None
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.action is None


def test_sem_lugar_dos_lados_age_de_onde_esta(monkeypatch):
    g, gs, w = _casa("predio")
    monkeypatch.setattr(gs, "lado_do_vaso", lambda t: None)
    pot = w.pots[3]
    pot.soil, pot.soil_cycles, pot.plant = "vegetal", 3, Plant("rapida", stage="vegetativo", water=0.1)
    w.inv.agua = 5
    gs.player.x, gs.player.y, gs.pick, gs.tool = 4.5, 4.4, (3, 3), "regador"
    gs.act()
    assert gs.passo is None and gs.action[0] == "regar"
    g.draw()
