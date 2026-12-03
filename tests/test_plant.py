from game.plant import Plant


def grow(p, hours, photoperiod=18, water=True, feed=True):
    for h in range(hours):
        if water and p.water < 0.4:
            p.give_water()
        if feed and p.nutrients < 0.4:
            p.give_nutrients()
        p.tick_hour(light_on=(h % 24) < photoperiod, light_power=1.0, photoperiod=photoperiod)


def test_fases_ate_vegetativo():
    p = Plant("rapida")
    grow(p, 24)
    assert p.stage == "muda"
    grow(p, 72)
    assert p.stage == "vegetativo"


def test_sem_12_12_nao_flora():
    p = Plant("rapida")
    grow(p, 24 * 30, photoperiod=18)
    assert p.stage == "vegetativo"
    assert p.extra_veg_hours > 0


def test_com_12_12_flora_e_colhe():
    p = Plant("rapida")
    grow(p, 24 + 72 + 4 * 24, photoperiod=18)
    grow(p, 48 + 6 * 24 + 1, photoperiod=12)
    assert p.harvestable
    grams, stars = p.harvest()
    assert grams > 0 and stars in (1, 2, 3)


def test_seca_tira_saude_e_mata():
    p = Plant("rapida")
    grow(p, 24 * 4)
    h0 = p.health
    grow(p, 24 * 15, water=False)
    assert p.health < h0
    assert p.stage == "morta"


def test_bem_cuidada_com_led_da_3_estrelas():
    p = Plant("lenta")
    grow(p, 24 + 72 + 7 * 24, photoperiod=18)
    grow(p, 48 + 10 * 24 + 1, photoperiod=12)
    assert p.harvest()[1] == 3


def test_dict_ida_e_volta():
    p = Plant("lenta")
    grow(p, 50)
    assert Plant.from_dict(p.to_dict()) == p
