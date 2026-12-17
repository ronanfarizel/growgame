"""Ronnie do quarto: gestos das ferramentas, fumar em 4 tempos e reações (venda e calor)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from main import Game  # noqa: E402
from game import ui  # noqa: E402
from game.config import SMOKE_SECONDS  # noqa: E402


def _game():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.show_help = False
    gs.world.inv.prensado = 3
    gs.world.pots[0].soil, gs.world.pots[0].soil_cycles = "vegetal", 1
    return g, gs


def _use(gs, tool: str):
    pot = gs.world.pots[0]
    gs.target = lambda: (pot.col, pot.row)
    gs.tool = next(i for i, t in enumerate(ui.TOOLS) if t[0] == tool)
    gs.act()
    return pot


def test_arte_nova_carregada():
    _, gs = _game()
    s = gs.sprites
    for name in ("regar", "adubar", "plantar", "colher", "dichavar", "comemora", "ansioso"):
        assert name in s.actions
    assert s.smoke_custom and len(s.smoke) == 4
    assert s.player_idle["o"][0].get_size() == (64, 96)


def test_plantar_e_regar_tocam_gesto_e_param_o_boneco():
    g, gs = _game()
    gs.world.inv.seeds["rapida"] = 1
    pot = _use(gs, "semente:rapida")
    assert pot.plant is not None and gs.action[0] == "plantar"
    x = gs.player.x
    gs.held.add("l")
    for _ in range(10):
        g.step([], 1 / 60)
    assert gs.player.x == x                      # durante o gesto não anda
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.action is None
    pot.plant.water = 0.1                        # entrou na vega: pede água
    _use(gs, "regador")
    assert gs.action[0] == "regar"


def test_ferramenta_que_falha_nao_toca_gesto():
    _, gs = _game()
    _use(gs, "regador")                          # vaso vazio: "Vaso vazio..."
    assert gs.action is None


def test_fumar_passa_pelos_quadros_e_solta_sementes():
    g, gs = _game()
    gs.tool = next(i for i, t in enumerate(ui.TOOLS) if t[0] == "prensado")
    before = gs.world.inv.prensado
    gs.act()
    seen = set()
    for _ in range(int(SMOKE_SECONDS * 60) + 5):
        if gs.smoke_t >= 0:
            seen.add(id(gs._smoke_frame()))
        g.step([], 1 / 60)
    s = gs.sprites
    assert {id(f) for f in s.smoke} <= seen and {id(f) for f in s.actions["dichavar"]} <= seen
    assert gs.smoke_t < 0 and gs.world.inv.prensado == before - 1


def test_reacoes_venda_e_calor():
    g, gs = _game()
    gs.world.events.append("Magrão recebeu e pagou $ 40.")
    g.step([], 1 / 60)
    assert gs.action and gs.action[0] == "comemora"
    gs.action = None
    gs.world.market.heat = 45                    # cruzou 40
    g.step([], 1 / 60)
    assert gs.action and gs.action[0] == "ansioso"
    gs.action = None
    g.step([], 1 / 60)
    assert gs.action is None                     # só na hora que cruza
