import random

from game.config import GENETICS
from game.economy import buy, sell, market_factor
from game.world import World


def _grow(w, gen="rapida"):
    """Leva uma planta até a colheita cuidando bem dela. Devolve (gramas, estrelas)."""
    pot = w.pots[0]
    w.inv.seeds[gen] = w.inv.seeds.get(gen, 0) + 1
    w.inv.fert = 99
    assert "Plantou" in w.use_tool(f"semente:{gen}", pot)
    for _ in range(24 * 40):
        if pot.plant.water < 0.4:
            w.use_tool("regador", pot)
        if pot.plant.nutrients < 0.4 and pot.plant.stage in ("vegetativo", "pre_floracao", "floracao"):
            w.use_tool("adubo", pot)
        if pot.plant.stage == "vegetativo" and pot.plant.progress() >= 1 and w.has_timer and w.photoperiod == 18:
            w.toggle_timer()
        w.update(60, speed=1)
        if pot.plant.harvestable:
            break
    assert pot.plant.harvestable
    w.use_tool("mao", pot)
    return w.inv.harvest[-1]["grams"], w.inv.harvest[-1]["stars"]


def test_comeco_pobre():
    w = World()
    assert w.lamp_level == 0 and not w.has_timer and w.light_period == 12
    assert w.inv.prensado == 3 and sum(w.inv.seeds.values()) == 0 and w.inv.fert == 0
    assert w.object_at(*w.interactables()[-1]) == "pc"


def test_prensado_solta_sementes():
    w = World()
    total = 0
    for _ in range(3):
        n, msg = w.crumble_prensado(random.Random(1))
        assert n in (1, 2) and "semente" in msg
        total += n
    assert w.inv.prensado == 0 and w.inv.seeds["prensado"] == total >= 3
    assert w.crumble_prensado()[0] == 0


def test_semente_do_prensado_nao_se_compra():
    w = World()
    assert GENETICS["prensado"]["preco_semente"] is None
    from game.economy import shop_items
    assert "semente:prensado" not in [i["id"] for i in shop_items(w)]
    assert "prensado" in w.use_tool("semente:prensado", w.pots[0])


def test_janela_rende_menos_que_hps_que_rende_menos_que_led():
    gramas = []
    for lvl in (0, 1, 2):
        w = World()
        w.lamp_level = lvl
        gramas.append(_grow(w)[0])
    assert gramas[0] < gramas[1] < gramas[2]


def test_mercado_oscila_entre_limites():
    fs = [market_factor(d) for d in range(1, 60)]
    assert 0.7 <= min(fs) and max(fs) <= 1.35 and len(set(fs)) > 10
    assert market_factor(5) == market_factor(5)


def test_hps_custa_e_traz_timer():
    w = World()
    assert "chega" in buy(w, "lampada") and not w.has_timer and w.inv.money == 120 - 90
    for _ in range(5):
        w.update(60)
    assert w.has_timer and w.lamp_level == 1
    assert "timer" in [w.object_at(c, r) for c, r in w.interactables()]


def test_ciclo_completo_planta_colhe_vende():
    w = World()
    w.lamp_level = 1
    pot = w.pots[0]
    w.inv.seeds["rapida"] = 1
    assert "Plantou" in w.use_tool("semente:rapida", pot)
    w.inv.fert = 99
    for _ in range(24 * 40):
        if pot.plant.water < 0.4:
            w.use_tool("regador", pot)
        if pot.plant.nutrients < 0.4 and pot.plant.stage in ("vegetativo", "pre_floracao", "floracao"):
            w.use_tool("adubo", pot)
        if pot.plant.stage == "vegetativo" and pot.plant.progress() >= 1 and w.photoperiod == 18:
            w.toggle_timer()
        w.update(3600 / 30, speed=1)       # 1 hora de jogo (30 min de jogo por segundo real)
        if pot.plant.harvestable:
            break
    assert pot.plant.harvestable
    msg = w.use_tool("mao", pot)
    assert msg.startswith("Colheu") and pot.plant is None
    m0 = w.inv.money
    sell(w)
    assert w.inv.money > m0
