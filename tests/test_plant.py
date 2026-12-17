from game.config import GENETICS
from game.plant import FIXED_HOURS, Plant


def grow(p, hours, photoperiod=18, water=True, feed=True, source=2):
    for h in range(int(hours)):
        if water and p.water < 0.4:
            p.give_water()
        if feed and p.nutrients < 0.4:
            p.give_nutrients()
        p.tick_hour(light_on=(h % 24) < photoperiod, light_power=1.0, photoperiod=photoperiod, source=source)


def ate_flor(gen):
    """Horas de semente + muda + vegetativo (com 18/6)."""
    return FIXED_HOURS["semente"] + FIXED_HOURS["muda"] + GENETICS[gen]["veg_dias"] * 24


def flor(gen):
    return FIXED_HOURS["pre_floracao"] + GENETICS[gen]["flor_dias"] * 24 + 1


def test_fases_ate_vegetativo():
    p = Plant("rapida")
    grow(p, FIXED_HOURS["semente"])
    assert p.stage == "muda"
    grow(p, FIXED_HOURS["muda"])
    assert p.stage == "vegetativo"


def test_ciclo_encurtado():
    total = ate_flor("rapida") + flor("rapida")
    assert total <= 4 * 24 + 1          # Rápida em ~4 dias de jogo
    assert ate_flor("lenta") + flor("lenta") <= 7 * 24


def test_sem_12_12_nao_flora():
    p = Plant("rapida")
    grow(p, 24 * 10, photoperiod=18)
    assert p.stage == "vegetativo"
    assert p.extra_veg_hours > 0


def test_com_12_12_flora_e_colhe():
    p = Plant("rapida")
    grow(p, ate_flor("rapida"), photoperiod=18)
    grow(p, flor("rapida"), photoperiod=12)
    assert p.harvestable
    grams, stars = p.harvest()
    assert grams > 0 and stars in (1, 2, 3)


def test_seca_tira_saude_e_mata():
    p = Plant("rapida")
    grow(p, 24)
    h0 = p.health
    grow(p, 24 * 4, water=False)
    assert p.health < h0
    assert p.stage == "morta"


def test_bem_cuidada_com_led_da_azul():
    p = Plant("lenta")
    grow(p, ate_flor("lenta"), photoperiod=18)
    grow(p, flor("lenta"), photoperiod=12)
    assert p.harvest()[1] == 3


def test_dict_ida_e_volta():
    p = Plant("lenta")
    grow(p, 20)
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
    grow(p, 6, photoperiod=12, source=1)                 # 6 h de HPS, o resto no LED
    grow(p, flor("rapida") - 6, photoperiod=12, source=2)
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
