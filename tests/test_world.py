import random

import pytest

from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game.config import GENETICS, LIGHT_TIER_CAP, START_MONEY, TIER_PRICE, ATRAVESSADOR
from game.economy import buy, sell, shop_items, gram_price
from game.world import World


def _soil(w, pot=None):
    pot = pot or w.pots[0]
    w.inv.terra += 1
    assert w.use_tool("terra", pot).startswith("Encheu")
    return pot


def _grow(w, gen="rapida"):
    """Leva uma planta até a colheita. Devolve (gramas, cor)."""
    pot = w.pots[0]
    if not pot.soil:
        _soil(w, pot)
    w.inv.seeds[gen] = w.inv.seeds.get(gen, 0) + 1
    assert "Plantou" in w.use_tool(f"semente:{gen}", pot)
    for _ in range(24 * 4):
        if pot.plant.thirsty:
            assert w.use_tool("regador", pot) == "Regou."
        w.update(HORA, speed=1)
        if pot.plant.harvestable:
            break
    assert pot.plant.harvestable
    assert w.use_tool("mao", pot).startswith("Colheu")
    return w.inv.harvest[-1]["grams"], w.inv.harvest[-1]["stars"]


@pytest.mark.comeco_real
def test_comeco_pobre():
    w = World()
    assert w.lamp_level == 0 and not w.has_lamp
    assert w.inv.money == START_MONEY == 70 and w.inv.prensado == 0 and sum(w.inv.seeds.values()) == 0
    assert w.inv.terra == 0 and w.pots == [] and not w.inv.tesoura
    assert w.clock.text().startswith("Dia 0 · Sex 19:00")


@pytest.mark.comeco_real
def test_vaso_e_terra_no_cartao_nao_descontam():
    from game import divida
    w = World()
    divida.open_card(w, "vaso", "terra")
    assert "no cartão" in buy(w, "vaso") and "no cartão" in buy(w, "terra")
    assert w.inv.money == START_MONEY and w.divida["fatura"] == 50
    assert "no cartão" not in buy(w, "terra")                      # o cartão só vale pras compras da história


def test_so_colhe_com_tesoura():
    w = World()
    w.inv.tesoura = False
    pot = _soil(w)
    w.inv.seeds["rapida"] = 1
    w.use_tool("semente:rapida", pot)
    pot.plant.stage = "pronta"
    assert w.use_tool("mao", pot) == "Precisa da tesoura de poda (Loja)."
    w.inv.tesoura = True
    assert w.use_tool("mao", pot).startswith("Colheu 10 g")


def test_vaso_precisa_de_terra_e_a_terra_cansa():
    w = World()
    pot = w.pots[0]
    w.inv.seeds["rapida"] = 2
    assert w.use_tool("semente:rapida", pot).startswith("Vaso sem terra")
    assert w.use_tool("terra", pot) == "Encheu o vaso com terra vegetal." and w.inv.terra == 0
    assert w.use_tool("terra", pot).startswith("O vaso já tem terra")
    assert "Plantou" in w.use_tool("semente:rapida", pot)
    pot.plant.stage = "pronta"
    msg = w.use_tool("mao", pot)
    assert "A terra cansou" in msg and pot.soil is None
    assert w.use_tool("semente:rapida", pot).startswith("Vaso sem terra")


def test_super_solo_dura_tres_colheitas():
    w = World()
    pot = w.pots[0]
    w.inv.super_solo, w.inv.seeds["rapida"] = 1, 3
    assert "super solo" in w.use_tool("super_solo", pot) and w.inv.terra == 1   # usa a que está na mão
    for i in range(3):
        w.use_tool("semente:rapida", pot)
        pot.plant.stage = "pronta"
        msg = w.use_tool("mao", pot)
        assert ("A terra cansou" in msg) == (i == 2)


def test_entre_dois_vasos_na_diagonal_da_para_passar():
    """O Ronan não alcançava o gato: dois vasos na diagonal fechavam o caminho (21/12)."""
    from game.player import Player
    from game.world import Pot
    w = World()
    for a, b, inicio, tecla, passou in [((2, 1), (1, 2), (1.35, 1.35), "s", lambda p: p.x > 2.6),
                                        ((1, 1), (2, 2), (1.35, 2.65), "l", lambda p: p.x > 2.6)]:
        w.pots = [Pot(*a), Pot(*b)]
        p = Player(inicio)
        assert not w.bate(p.x, p.y)
        for _ in range(60):
            p.update(1 / 60, {tecla}, w.anda)
            assert not w.bate(p.x, p.y)
        assert passou(p), (a, b, p.x, p.y)


def test_save_com_adubo_devolve_o_dinheiro():
    w = World()
    d = w.to_dict()
    d["inv"].update(fert=1, fert_premium=1)
    assert World.from_dict(d).inv.money == w.inv.money + 70


def test_prensado_solta_sementes():
    w = World()
    w.inv.prensado = 3
    total = 0
    for _ in range(3):
        n, msg = w.crumble_prensado(random.Random(1))
        assert n in (2, 3) and "semente" in msg
        total += n
    assert w.inv.prensado == 0 and w.inv.seeds["prensado"] == total >= 6
    assert w.crumble_prensado()[0] == 0


def test_semente_do_prensado_nao_se_compra():
    w = World()
    _soil(w)
    assert GENETICS["prensado"]["preco_semente"] is None
    assert "semente:prensado" not in [i["id"] for i in shop_items(w)]
    assert "prensado" in w.use_tool("semente:prensado", w.pots[0])


def test_luz_muda_a_cor_e_nao_as_gramas():
    res = []
    for lvl in (0, 1, 2):
        w = World()
        w.lamp_level = lvl
        res.append(_grow(w))
    assert [g for g, _ in res] == [10, 10, 10]
    assert [c for _, c in res] == [LIGHT_TIER_CAP[k] for k in (0, 1, 2)] == [2, 3, 4]


def test_preco_fixo_por_cor_e_genetica():
    assert gram_price("prensado", 2) == TIER_PRICE[2] == 30
    assert gram_price("lenta", 3) == pytest.approx(TIER_PRICE[3] * GENETICS["lenta"]["mult"])


def test_todo_ciclo_na_janela_lucra_ate_no_atravessador():
    from game.config import TERRA_PRICE
    for gen, info in GENETICS.items():
        custo = TERRA_PRICE + (info["preco_semente"] or 0)
        receita = info["gramas"] * gram_price(gen, LIGHT_TIER_CAP[0]) * ATRAVESSADOR
        assert receita >= custo, gen


def test_lampada_chega_e_acende():
    w = World()
    w.inv.money = 300
    assert "chega" in buy(w, "lampada") and not w.has_lamp
    for _ in range(14):
        w.update(HORA)
    from game.economy import receber_entregas
    receber_entregas(w)                          # o Antonio entregou na porta
    assert w.has_lamp and w.lamp_level == 1


def test_ciclo_completo_planta_colhe_vende():
    w = World()
    g, cor = _grow(w, "prensado")
    assert (g, cor) == (10, 2)
    m0 = w.inv.money
    sell(w)
    assert w.inv.money == m0 + 100                  # 10 g verde no atravessador: metade de $ 20/g


def test_vaso_vai_para_o_lugar_escolhido_no_claro_da_janela():
    from game.config import ESCURO_TILES
    w = World()
    w.inv.vasos = 2
    assert (3, 2) in w.lugares_do_vaso() and not set(ESCURO_TILES) & set(w.lugares_do_vaso())
    assert "sol" in w.por_vaso(*ESCURO_TILES[0]) and w.inv.vasos == 2     # no escuro não vai
    w.por_vaso(3, 2)
    assert w.object_at(3, 2) is w.pots[-1] and (3, 2) not in w.lugares_do_vaso()
    w.stats["hps_guardada"] = 1                                           # com lâmpada guardada, o escuro serve
    w.por_vaso(*ESCURO_TILES[0])
    assert w.pots[-1].lamp == 1 and w.inv.vasos == 0


def test_colocar_o_vaso_no_quarto():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.inv.vasos, gs.tool = 1, "vaso"
    gs.player.x, gs.player.y = 3.5, 2.9
    g.draw()
    assert gs.target() == (3, 2) and gs.action_label((3, 2)) == "Pôr o vaso aqui"
    gs.act()
    assert gs.world.object_at(3, 2) is gs.world.pots[-1] and gs.tool != "vaso"
    g.draw()
