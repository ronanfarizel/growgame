"""Jogo livre (depois da história): patrimônio, metas livres, site das genéticas e encomendas."""
import random

import pygame
import pytest

from game import guia, orders, patrimonio, roteiro
from game.config import ENCOMENDA_BONUS, GENETICS, LAMPS, SITE_GENES, SITE_VENDAS
from game.economy import buy, gram_price, receive, shop_items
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
    w.instala_lampada(1)
    assert patrimonio.total(w) == pytest.approx(antes)
    w.divida.update(fechou=4, valor=100.0)
    assert patrimonio.total(w) == pytest.approx(antes - 100)


def test_uma_lampada_para_cada_planta():
    """Pedido do Ronan (21/12): é sempre um para um. A LED troca a HPS, que vai para um vaso sem lâmpada."""
    w = _livre()
    while len(w.pots) < 3:
        w.add_pot()
    ids = lambda: {i["id"]: i for i in shop_items(w, "grow")}
    assert "lampada_led" not in ids()                                    # a LED aparece depois da 1ª HPS
    w.inv.money = 10_000
    for _ in range(3):
        assert "Comprou" in buy(w, "lampada")
    assert "lampada" in ids() and not ids()["lampada"]["ok"]            # 3 a caminho para 3 vasos
    receive(w, "lampada")
    assert sorted(p.lamp for p in w.pots) == [0, 0, 1] and w.luz_garantida == 0
    receive(w, "lampada_led")
    assert sorted(p.lamp for p in w.pots) == [0, 1, 2]                   # a HPS mudou de vaso
    receive(w, "lampada"), receive(w, "lampada")
    w.instala_lampada(2)
    assert sorted(p.lamp for p in w.pots) == [1, 2, 2] and w.stats["hps_guardada"] == 1
    antes = patrimonio.total(w)
    w.add_pot()                                                          # o vaso novo já ganha a HPS guardada
    assert w.pots[-1].lamp == 1 and w.stats["hps_guardada"] == 0
    assert patrimonio.total(w) == pytest.approx(antes + 80)
    assert [p.lamp for p in World.from_dict(w.to_dict()).pots] == [p.lamp for p in w.pots]
    velho = w.to_dict()
    velho["lamp_level"] = 1
    assert all(p.lamp == 1 for p in World.from_dict(velho).pots)         # save de antes: uma lâmpada valia para todos


def test_cor_da_colheita_vem_da_lampada_do_proprio_vaso():
    from game.plant import Plant
    w = _livre()
    while len(w.pots) < 2:
        w.add_pot()
    w.pots[1].lamp = 2
    for p in w.pots:
        p.plant = Plant("rapida", stage="floracao")
    for h in range(3):
        w.tick_hour(w.abs_hour + h)
    assert [p.plant.main_light() for p in w.pots] == [0, 2]


def test_resposta_do_darkchat_cabe_no_botao():
    from game import contatos, pixfont
    w = World()
    for etapa, cid in (("pc_vitin", "vitin"), ("pc_antonio", "antonio"), ("atrav_intro", "atravessador")):
        w.roteiro["etapa"] = roteiro.INDEX[etapa] if hasattr(roteiro, "INDEX") else etapa
        for op in roteiro.opcoes(w, cid):
            assert pixfont.width(op["curto"]) <= 150 and len(op["label"]) >= len(op["curto"])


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
    assert shop_items(w, "genes") == [] and buy(w, "semente:og_kush") == "Indisponível."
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
    o.genetic, o.status, o.slot = "purple_haze", "aceito", w.abs_hour + 40
    obj = guia.atual(w)
    assert obj.app == "genes" and obj.itens == ("semente:purple_haze",)
    w.inv.seeds["purple_haze"] = 1
    obj = guia.atual(w)
    assert obj.id == "plantar" and "(tecla 0)" in obj.texto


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
    w.inv.seeds.update({"green_crack": 1, "og_kush": 1, "sour_diesel": 1, "colombian_gold": 2, "purple_haze": 1})
    for _ in range(5):                                       # a última tecla alterna até chegar nela
        g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_EQUALS, unicode="=", mod=0)], 1 / 60)
        if gs.tool_id == "semente:purple_haze":
            break
    assert gs.tool_id == "semente:purple_haze"
    g.draw()


def test_primeira_venda_nao_da_para_perder():
    """Recusar o Atravessador no dia 2 deixava um dia inteiro sem nada (achado pelos bots distraído, curioso e do contra)."""
    from game import atravessador
    from game.economy import merge_lot
    w = World()
    merge_lot(w.inv, {"genetic": "prensado", "stars": 2, "grams": 10.0})
    ops = lambda: next(st["choices"] for st in atravessador.encounter(w).steps if "choices" in st)
    ops()[1]["do"](w)
    assert w.stats["atrav_vendas"] == 1 and w.inv.money == 170 and not w.inv.harvest
    merge_lot(w.inv, {"genetic": "prensado", "stars": 2, "grams": 10.0})
    assert ops()[1]["label"] == "Deixa pra outro dia"                    # depois da 1ª, recusar volta a valer


def test_barra_com_todas_as_sementes_do_site():
    """São mais genéticas que teclas livres: a última tecla alterna entre as que sobram, e todas são alcançáveis."""
    from game import ui
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    for gen in SITE_GENES:
        gs.world.inv.seeds[gen] = 1
    assert len(ui.barra(gs.world)) == len(ui.TECLAS)
    vistas = set()
    for i in (9, 10, *[11] * 8):
        gs.select_slot(i)
        assert gs.tool_id in ui.barra(gs.world, gs.tool)
        vistas.add(gs.tool_id)
    assert vistas == {f"semente:{x}" for x in SITE_GENES}
    assert "até ela" in guia.tecla(gs.world, f"semente:{SITE_GENES[-1]}")


def test_adubar_de_novo_quando_o_nutriente_acaba():
    """Genética longa gasta o adubo antes do fim: o guia pedia mais e o jogo recusava (bot curioso, semente 5)."""
    from game.plant import Plant
    w = World()
    w.add_pot()
    pot = w.pots[-1]
    pot.soil = "terra"
    pot.plant = Plant("colombian_gold", stage="floracao", adubada=True, nutrients=0.9)
    w.inv.fert = 1
    assert "já está adubada" in w._fertilize(pot) and w.inv.fert == 1
    pot.plant.nutrients = 0.05
    assert w._fertilize(pot).startswith("Adubou") and w.inv.fert == 0 and pot.plant.nutrients > 0.5
