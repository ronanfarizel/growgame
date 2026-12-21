"""Jogo livre (depois da história): patrimônio, metas livres, site das genéticas e encomendas."""
import random

import pygame
import pytest

from game import guia, orders, patrimonio, roteiro
from game.config import ENCOMENDA_BONUS, GENETICS, LAMPS, SITE_GENES, SITE_VENDAS
from game.economy import buy, gram_price, shop_items
from game.world import World


def _livre() -> World:
    w = World()
    w.roteiro = roteiro.done_state()
    return w


def test_patrimonio_soma_tudo_e_comprar_equipamento_nao_empobrece():
    w = _livre()
    w.inv.money = 1000
    antes = patrimonio.total(w)
    w.inv.money -= LAMPS[1]["preco"]
    w.lamp_level = 1
    assert patrimonio.total(w) == pytest.approx(antes)
    w.divida.update(fechou=4, valor=100.0)
    assert patrimonio.total(w) == pytest.approx(antes - 100)


def test_metas_livres_so_depois_das_da_semana():
    w = _livre()
    w.inv.varal = True
    assert "Comprar o varal de cura" not in guia.check_metas(w)
    w.stats["metas"] = [m[1] for m in guia.METAS]
    assert guia.meta_atual(w)[0] is None
    assert "Comprar o varal de cura" in guia.check_metas(w)
    assert guia.metas_feitas(w) == len(guia.METAS)


def test_site_abre_com_vendas_e_vende_genetica():
    w = _livre()
    assert shop_items(w, "genes") == [] and buy(w, "semente:limao") == "Indisponível."
    w.stats["vendas"] = SITE_VENDAS
    assert any("Sementeca" in m for m in orders.tick(w, w.abs_hour + 1))
    w.inv.money = 5000
    assert {i["id"] for i in shop_items(w, "genes")} == {f"semente:{g}" for g in SITE_GENES}
    for g in SITE_GENES:
        assert "Comprou" in buy(w, f"semente:{g}")


def test_encomenda_da_tempo_de_plantar_e_paga_mais():
    w = _livre()
    w.stats["site_genes"] = True
    for i in range(40):
        for hora in (9, 15, 23):
            now = 10 * 24 + hora
            o = orders.nova_encomenda(w, now, random.Random(i * 100 + hora))
            assert o.price_g == pytest.approx(gram_price(o.genetic, o.min_stars) * ENCOMENDA_BONUS, abs=0.01)
            hs = orders.slots(o, now)
            assert hs and max(h for _, h in hs) - now >= 40        # correio + a genética mais lenta (27 h) + folga
    assert GENETICS[o.genetic]["nome"] in o.chat[0][2]


def test_guia_manda_comprar_a_genetica_da_encomenda():
    w = _livre()
    w.stats["site_genes"] = True
    w.inv.money, w.inv.prensado = 2000, 0
    while len(w.pots) < 1:
        w.add_pot()
    del w.pots[1:]
    w.pots[0].soil = "vegetal"
    o = orders.nova_encomenda(w, w.abs_hour, random.Random(1))
    o.genetic, o.status, o.slot = "roxinha", "aceito", w.abs_hour + 40
    obj = guia.atual(w)
    assert obj.app == "genes" and obj.itens == ("semente:roxinha",)
    w.inv.seeds["roxinha"] = 1
    obj = guia.atual(w)
    assert obj.id == "plantar" and guia.SLOT["semente:roxinha"] in obj.texto


def test_pc_mostra_o_site_e_nenhum_icone_sai_da_tela():
    from main import Game
    from game.pc import BOOT_SECONDS, SCREEN_H, PCScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.stats.update(site_genes=True, colheitas=1)
    w.divida.update(fechou=4, paga=True)
    s = PCScene(g, gs)
    s.t = BOOT_SECONDS
    g.push(s)
    g.draw()
    assert len(s.icon_rects) == 7 and all(r.bottom <= SCREEN_H - 18 for r in s.icon_rects)
    for app in ("genes", "banco"):
        s.app = app
        g.draw()
    g.pop()
    w.inv.seeds["nuvem"] = 2
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_EQUALS, unicode="=", mod=0)], 1 / 60)
    assert gs.tool_id == "semente:nuvem"
    g.draw()
