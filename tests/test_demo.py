"""Demo: estatísticas no save, corte no dia 8 e tela de fim (só com a chave ligada)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game import config, demo  # noqa: E402
from game.world import World  # noqa: E402


def test_stats_salvam_e_save_antigo_carrega():
    w = World()
    w.note_sale(5, 40.0)
    w.note_sale(2, 12.5)
    assert w.stats["vendas"] == 2 and w.stats["vendido_g"] == 7 and w.stats["faturado"] == 52.5
    back = World.from_dict(w.to_dict())
    assert back.stats == w.stats
    old = w.to_dict()
    del old["stats"]
    assert World.from_dict(old).stats["vendas"] == 0


def test_corte_so_com_a_chave(monkeypatch):
    w = World()
    w.clock.day = config.DEMO_DAYS + 1
    monkeypatch.setattr(config, "DEMO", False)
    assert not demo.over(w)
    monkeypatch.setattr(config, "DEMO", True)
    assert demo.over(w)
    w.clock.day = config.DEMO_DAYS
    assert not demo.over(w)


def test_resumo_e_veredito():
    w = World()
    rows = dict(demo.summary(w))
    assert rows["Vendas"].startswith("0") and "Nenhuma venda" in demo.verdict(w)
    w.note_sale(5, 300.0)
    w.inv.money = config.START_MONEY * 3
    assert "mão" in demo.verdict(w) or "crescendo" in demo.verdict(w)
    w.market.heat = 80
    assert "bairro inteiro" in demo.verdict(w)


def test_fim_da_demo_aparece_no_dia_8(monkeypatch):
    import pygame
    from main import Game
    monkeypatch.setattr(config, "DEMO", True)
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.clock.day = config.DEMO_DAYS
    g.step([], 1 / 60)
    assert len(g.scenes) == 1
    gs.world.clock.day = config.DEMO_DAYS + 1
    g.step([], 1 / 60)
    cena = g.scenes[-1]
    assert cena.cena == "olho" and isinstance(g.scenes[-2], demo.DemoEndScene)      # o síndico no olho mágico; o resumo espera embaixo
    day = gs.world.clock.day
    for _ in range(90):                       # o tempo para por baixo
        g.step([], 1 / 60)
    assert gs.world.clock.day == day and g.running
    tecla = lambda k: pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")
    g.step([tecla(pygame.K_ESCAPE)], 1 / 60)  # pula a cena sem fechar o jogo
    assert isinstance(g.scenes[-1], demo.DemoEndScene) and g.running
    g.step([tecla(pygame.K_RETURN)], 1 / 60)  # a mesma pressa não pula o resumo
    assert g.running
    for _ in range(70):
        g.step([], 1 / 60)
    g.step([tecla(pygame.K_RETURN)], 1 / 60)
    assert not g.running
