"""A primeira colheita jogada (game/poda.py) e o peso do corpo nos gestos (game/gestos.py)."""
import pygame

from game import gestos, poda, roteiro, sons
from game.plant import Plant
from main import Game


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def _pronta(monkeypatch, gen="prensado"):
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    gs.set_world(w)
    gs.chegada = None
    w.inv.tesoura = True
    pot = w.pots[0] if w.pots else None
    if pot is None:
        w.inv.vasos = 1
        w.por_vaso(3, 3)
        pot = w.pots[0]
    pot.plant = Plant(gen)
    monkeypatch.setattr(Plant, "harvestable", property(lambda self: True))
    monkeypatch.setattr(Plant, "stage", property(lambda self: "pronta"))
    gs.player.x, gs.player.y = pot.col + 0.5, pot.row + 1.4
    monkeypatch.setattr(gs, "target", lambda: (pot.col, pot.row))
    gs.tool = "tesoura"
    return g, gs, w, pot


def test_dez_tesouradas_dao_dez_gramas_com_o_tom_subindo(monkeypatch):
    tons = []
    monkeypatch.setattr(sons, "nota", lambda n, f: tons.append(f))
    g, gs, w, pot = _pronta(monkeypatch)
    gs.act()
    cena = g.scenes[-1]
    assert isinstance(cena, poda.PodaScene) and w.stats["colheitas"] == 0
    for _ in range(12):
        g.step([], 1 / 30)
    for k in range(len(poda.BUDS)):
        g.step([_tecla(pygame.K_e)], 1 / 30)
        assert cena.cortes == k + 1 and w.stats["colheitas"] == 0          # só colhe de verdade no fim
        g.draw()
    g.step([_tecla(pygame.K_e)], 1 / 30)                                   # apertar a mais não faz nada
    for _ in range(80):
        g.step([], 1 / 30)
        if cena not in g.scenes:
            break
    assert w.stats["colheitas"] == 1 and pot.plant is None and w.inv.harvest_grams() == 10
    assert tons == sorted(tons) and len(set(tons)) == len(poda.BUDS) == 10
    assert cena not in g.scenes and gs.action[0] == "colher"


def test_esc_volta_sem_colher_e_so_acontece_na_primeira(monkeypatch):
    g, gs, w, pot = _pronta(monkeypatch)
    gs.act()
    g.step([_tecla(pygame.K_ESCAPE)], 1 / 30)
    assert g.scenes[-1] is gs and pot.plant is not None and w.stats["colheitas"] == 0
    w.stats["colheitas"] = 3
    gs.act()
    assert not any(isinstance(s, poda.PodaScene) for s in g.scenes) and pot.plant is None


def test_nenhum_pixel_da_planta_some_ate_ser_cortado():
    Game(headless=True)
    from game import inspect_art as art
    planta = art.plant_png("prensado", "pronta")
    resto, galhos, buds = poda._separa(planta)
    junta = resto.copy()
    for im, x, y in galhos:
        junta.blit(im, (x, y))
    a, b = pygame.mask.from_surface(planta), pygame.mask.from_surface(junta)
    assert a.overlap_area(b, (0, 0)) == a.count()
    assert all(im.get_width() <= poda.BANDEJA.w // 4 for im in buds)


def test_o_corpo_mexe_e_os_pes_ficam():
    s = Game(headless=True).scenes[0].sprites
    for nome in ("regar", "plantar", "colher", "adubar"):
        quadros, tabela = s.gesto[nome], gestos.GESTOS[nome]
        assert len(quadros) == len(tabela)
        for q, b in zip(quadros, tabela):
            base = s.actions[nome][int(b.quadro[-1])]
            pe = pygame.Rect(0, 84, 96, 12)
            if b.quadro != "regar_2":                                      # ali a água corre
                assert q.subsurface(pe).get_view("2").raw == base.subsurface(pe).get_view("2").raw
        assert any(b.dx or b.dy for b in tabela)
