from game.economy import buy
from game.world import World


def test_ciclo_completo_planta_colhe_vende():
    w = World()
    pot = w.pots[0]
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
    buy(w, "vender")
    assert w.inv.money > m0
