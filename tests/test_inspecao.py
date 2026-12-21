import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from game import diagnose, inspect_art  # noqa: E402
from game.artspec import LEAF_STATES, BUD_STATES  # noqa: E402
from game.plant import Plant  # noqa: E402


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_folha_mostra_o_problema_mais_grave():
    p = Plant("rapida", stage="vegetativo")
    assert diagnose.leaf_state(p) == "saudavel"
    p.water = 0.05
    assert diagnose.leaf_state(p) == "sede" and diagnose.advice(p) == "Regue agora."
    p.water, p.nutrients = 0.6, 0.05
    assert diagnose.leaf_state(p) == "fome" and diagnose.advice(p) == "Adube agora."
    p.nutrients = 1.2
    assert diagnose.leaf_state(p) == "queimada"
    p.water = 1.2
    assert diagnose.leaf_state(p) == "encharcada"
    p.stage = "morta"
    assert diagnose.leaf_state(p) == "morta"


def test_tricomas_seguem_a_fase():
    p = Plant("rapida", stage="vegetativo")
    assert diagnose.bud_state(p) is None
    p.stage = "floracao"
    assert diagnose.bud_state(p) == "cedo"
    p.hours_in_stage = p.stage_hours() * 0.5
    assert "transparente" in diagnose.advice(p).lower() or "ainda" in diagnose.advice(p).lower()
    assert diagnose.bud_state(p) == "transparente"
    p.hours_in_stage = p.stage_hours() * 0.8
    assert diagnose.bud_state(p) == "leitoso" and not p.harvestable and "âmbar" in diagnose.advice(p)
    p.stage = "pronta"
    assert diagnose.bud_state(p) == "ambar" and "colha" in diagnose.advice(p)
    p.stage = "passou"
    assert diagnose.bud_state(p) == "ambar"


def test_todos_os_estados_tem_texto_e_arte_provisoria():
    pygame.init()
    for st in LEAF_STATES:
        assert st in diagnose.LEAF_TEXT
        assert inspect_art.leaf(st).get_size() == (160, 160)
    for st in BUD_STATES:
        assert st in diagnose.BUD_TEXT
        for gen in ("rapida", "lenta"):
            assert inspect_art.bud(st, gen).get_size() == (160, 160)
    assert inspect_art.lupa().get_size() == inspect_art.LUPA_SIZE
    assert inspect_art.background().get_size() == (640, 360)
    assert inspect_art.lupa().get_at(inspect_art.LENS_CENTER).a == 0      # vidro vazado


def test_tela_abre_com_q_troca_e_volta():
    from main import Game
    from game.inspecao import InspectScene
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.show_help = False
    pot = gs.world.pots[0]
    pot.plant = Plant("rapida", stage="pronta")
    gs.player.x, gs.player.y = pot.col + 0.5, pot.row + 1.4
    g.step([key(pygame.K_q)], 1 / 60)
    sc = g.scenes[-1]
    assert isinstance(sc, InspectScene) and sc.plant is pot.plant
    day, minutes = gs.world.clock.day, gs.world.clock.minutes
    for _ in range(40):
        g.step([], 1 / 60)
    assert (gs.world.clock.day, gs.world.clock.minutes) == (day, minutes)    # tempo parado
    assert sc.mode == "bud"                                   # planta com flor: a lupa mostra a flor
    for _ in range(30):
        g.step([], 1 / 60)
    g.screenshot("fumaca_inspecao.png")
    g.step([key(pygame.K_q)], 1 / 60)
    assert g.scenes[-1] is gs
    pot.plant = None
    g.step([key(pygame.K_q)], 1 / 60)
    from game.inspecao import InspectScene
    assert not isinstance(g.scenes[-1], InspectScene)                        # sem planta não abre a planta


def test_lupa_mostra_folha_no_vegetativo_e_flor_na_flora():
    from game.inspecao import InspectScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    pot = gs.world.pots[0]
    for fase, modo in (("muda", "folha"), ("vegetativo", "folha"), ("floracao", "bud"), ("pronta", "bud")):
        for agua in (1.0, 0.0):                               # com sede na flora ela continua mostrando a flor
            pot.plant = Plant("rapida", stage=fase, water=agua)
            sc = InspectScene(g, gs, pot)
            assert sc.mode == modo, (fase, agua)
            g.push(sc)
            g.draw()
            g.pop()


def test_q_perto_da_janela_abre_a_janela():
    from game.janela import WindowScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.show_help = False
    gs.player.x, gs.player.y = 2.5, 0.9                                      # embaixo da janela, vaso vazio
    g.step([key(pygame.K_q)], 1 / 60)
    sc = g.scenes[-1]
    assert isinstance(sc, WindowScene)
    minutes = gs.world.clock.minutes
    for _ in range(40):
        g.step([], 1 / 60)
    assert gs.world.clock.minutes == minutes                                 # tempo parado
    g.screenshot("janela_inspecao.png")
    g.step([key(pygame.K_q)], 1 / 60)
    assert g.scenes[-1] is gs
    gs.player.x, gs.player.y = 4.3, 4.5                                      # longe de tudo
    g.step([key(pygame.K_q)], 1 / 60)
    assert g.scenes[-1] is gs
    pygame.quit()
