from game.config import GENETICS
from game.plant import FIXED_HOURS, Plant


def grow(p, hours, photoperiod=18, water=True, feed=True, source=2):
    for h in range(int(hours)):
        if water and p.thirsty:
            p.give_water()
        if feed and p.nutrients < 0.4:
            p.give_nutrients()
        p.tick_hour(light_on=(h % 24) < photoperiod, light_power=1.0, photoperiod=photoperiod, source=source)


def ate_flor(gen):
    """Horas de semente + muda + vegetativo (com 18/6)."""
    return FIXED_HOURS["semente"] + FIXED_HOURS["muda"] + GENETICS[gen]["veg_h"]


def flor(gen):
    return FIXED_HOURS["pre_floracao"] + GENETICS[gen]["flor_h"] + 1


def test_fases_ate_vegetativo():
    p = Plant("rapida")
    grow(p, FIXED_HOURS["semente"])
    assert p.stage == "muda"
    grow(p, FIXED_HOURS["muda"])
    assert p.stage == "vegetativo"


def test_ciclo_em_um_dia():
    """Prensado e Rápida: do plantio à colheita em ~1 dia de jogo; Lenta em ~1,5."""
    assert ate_flor("prensado") + flor("prensado") <= 25
    assert ate_flor("rapida") + flor("rapida") <= 25
    assert ate_flor("lenta") + flor("lenta") <= 36


def test_so_pede_agua_ao_entrar_na_vega_e_na_flora():
    p = Plant("rapida")
    assert not p.thirsty and not p.give_water()             # plantar já rega
    pedidos = []
    for h in range(ate_flor("rapida") + flor("rapida")):
        if p.thirsty:
            pedidos.append(p.stage)
            assert p.give_water()
        p.tick_hour(True, 1.0, 12)
    assert pedidos == ["vegetativo", "pre_floracao"] and p.harvestable


def test_um_adubo_dura_o_ciclo_todo():
    for gen in GENETICS:
        p = Plant(gen, nutrients=1.0)
        grow(p, ate_flor(gen) + flor(gen), photoperiod=12, feed=False)
        assert p.harvestable and p.nutrients >= 0.15 and p.avg_health() > 0.95


def test_sem_adubo_passa_fome_e_rende_menos():
    gs = []
    for start in (1.0, 0.25):
        p = Plant("rapida", nutrients=start)
        grow(p, ate_flor("rapida") + flor("rapida"), photoperiod=12, feed=False)
        gs.append(p.harvest()[0])
    assert gs[1] < gs[0] * 0.9


def test_sem_12_12_nao_flora():
    p = Plant("rapida")
    grow(p, 24 * 3, photoperiod=18)
    assert p.stage == "vegetativo"
    assert p.extra_veg_hours > 0


def test_com_12_12_flora_e_colhe():
    p = Plant("rapida")
    grow(p, ate_flor("rapida"), photoperiod=18)
    grow(p, flor("rapida"), photoperiod=12)
    assert p.harvestable
    grams, stars = p.harvest()
    assert grams > 0 and stars in (1, 2, 3)


def test_esquecer_de_regar_na_vega_mata():
    p = Plant("rapida")
    grow(p, 24 * 2, water=False)
    assert p.stage == "morta"


def test_bem_cuidada_com_led_da_azul():
    p = Plant("lenta")
    grow(p, ate_flor("lenta"), photoperiod=18)
    grow(p, flor("lenta"), photoperiod=12)
    assert p.harvest()[1] == 3


def test_dict_ida_e_volta():
    p = Plant("lenta")
    grow(p, 10)
    assert Plant.from_dict(p.to_dict()) == p


def test_cor_depende_da_luz_da_floracao():
    """Janela -> vermelha, HPS -> verde, LED -> azul (dourada só curando)."""
    got = {}
    for source in (0, 1, 2):
        p = Plant("rapida")
        grow(p, ate_flor("rapida"), photoperiod=18, source=2)      # vegetativo no LED não conta
        grow(p, flor("rapida"), photoperiod=12, source=source)
        got[source] = p.harvest()[1]
    assert got == {0: 1, 1: 2, 2: 3}


def test_conta_a_luz_que_mais_iluminou_a_floracao():
    p = Plant("rapida")
    grow(p, ate_flor("rapida"), photoperiod=18)
    grow(p, 3, photoperiod=12, source=1)                 # 3 h de HPS, o resto no LED
    grow(p, flor("rapida") - 3, photoperiod=12, source=2)
    assert p.main_light() == 2 and p.harvest()[1] == 3


def test_descuido_derruba_uma_cor_e_nunca_abaixo_da_vermelha():
    p = Plant("rapida")
    grow(p, ate_flor("rapida"), photoperiod=18)
    grow(p, flor("rapida"), photoperiod=12, source=2)
    assert p.harvest(by_hand=True)[1] == 2
    p.health_sum, p.health_n = 0.5, 1                    # saúde média baixa
    assert p.harvest()[1] == 2 and p.harvest(by_hand=True)[1] == 2   # no máximo 1 cor a menos
    p.flower_light = {"0": 99}
    assert p.harvest(by_hand=True)[1] == 1
