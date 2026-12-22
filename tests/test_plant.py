"""A planta nova: cresce só pelo tempo (sem timer), rende sempre as gramas da genética, a cor vem da luz da
floração e descuido só atrasa. Na demo ela não morre; depois do dia 8 a regra de morte volta."""
from game.config import GENETICS, LIGHT_TIER_CAP
from game.plant import Plant, FIXED_HOURS, SECA


def grow(p: Plant, hours: int, source: int = 0, water: bool = True, can_die: bool = False) -> None:
    for _ in range(hours):
        if water and p.thirsty:
            p.give_water()
        p.tick_hour(source, can_die)


def ate_pronta(p: Plant, source: int = 0, water: bool = True, limite: int = 200) -> int:
    for h in range(limite):
        if p.harvestable:
            return h
        grow(p, 1, source, water)
    raise AssertionError(f"não ficou pronta ({p.stage})")


def test_cresce_so_pelo_tempo_em_cada_genetica():
    for gen in GENETICS:
        p = Plant(gen)
        h = ate_pronta(p)
        assert h == p.cycle_hours(), (gen, h)


def test_ciclos_do_roteiro():
    assert Plant("prensado").cycle_hours() == 12          # planta às 9h, pronta às 21h
    assert Plant("rapida").cycle_hours() <= 10
    assert Plant("lenta").cycle_hours() == 20


def test_gramas_fixas_em_qualquer_luz_e_cuidado():
    for gen, info in GENETICS.items():
        for luz in (0, 1, 2):
            p = Plant(gen)
            ate_pronta(p, luz)
            assert p.harvest()[0] == info["gramas"]
    p = Plant("prensado")                                  # com sede o tempo todo: demora mais, rende igual
    h = ate_pronta(p, water=False, limite=400)
    assert h > p.cycle_hours()
    assert p.harvest()[0] == GENETICS["prensado"]["gramas"]


def test_cor_vem_da_luz_da_floracao():
    for luz, cor in LIGHT_TIER_CAP.items():
        p = Plant("rapida")
        ate_pronta(p, luz)
        assert p.harvest()[1] == cor
    assert [LIGHT_TIER_CAP[k] for k in (0, 1, 2)] == [2, 3, 4]       # janela verde, HPS azul, LED roxa


def test_conta_a_luz_que_mais_iluminou_a_floracao():
    p = Plant("lenta")
    while p.stage not in ("pre_floracao", "floracao"):
        grow(p, 1, 0)
    grow(p, 2, 0)
    ate_pronta(p, 2)
    assert p.main_light() == 2


def test_a_terra_segura_a_planta_ate_o_fim():
    """Qualquer genética, mesmo passando sede no caminho: nunca falta nada além de água (Ronan, 21/12)."""
    from game import diagnose
    from game.config import GENETICS
    for gen in GENETICS:
        p = Plant(gen)
        for h in range(400):
            if p.thirsty and h % 5 == 0:
                p.give_water()
            p.tick_hour(0)
            assert diagnose.leaf_state(p) in ("saudavel", "sede", "encharcada"), gen
            if p.harvestable:
                break
        assert p.harvestable, gen


def test_ambar_nao_perde_grama_nem_cor():
    p = Plant("prensado")
    ate_pronta(p)
    grow(p, FIXED_HOURS["pronta"] + 1)
    assert p.stage == "passou" and p.trichomes() == "ambar"
    assert p.harvest() == (GENETICS["prensado"]["gramas"], LIGHT_TIER_CAP[0])


def test_nao_morre_na_demo_e_morre_depois():
    p = Plant("prensado")
    grow(p, 300, water=False)
    assert p.alive
    q = Plant("prensado")
    grow(q, 300, water=False, can_die=True)
    assert not q.alive


def test_a_agua_baixa_aos_poucos_e_sao_duas_regas_por_ciclo():
    for gen in GENETICS:
        p = Plant(gen, water=SECA)
        regas, maior_queda = 0, 0.0
        while not p.harvestable:
            if p.thirsty:
                regas += p.give_water()
            antes = p.water
            p.tick_hour(0)
            maior_queda = max(maior_queda, antes - p.water)
        assert regas == 2 and maior_queda < 0.2, (gen, regas, maior_queda)
    p = Plant("lenta")
    assert not p.give_water()                              # terra molhada não aceita
    grow(p, 6)
    assert not p.thirsty and p.give_water() and p.water == 1.0     # dá para completar antes de acabar


def test_dict_ida_e_volta():
    p = Plant("rapida")
    grow(p, 5, 1)
    q = Plant.from_dict(p.to_dict())
    assert q.to_dict() == p.to_dict()
    assert Plant.from_dict({**p.to_dict(), "chave_velha": 1}).genetic == "rapida"


def test_tricomas_transparentes_nao_colhe():
    p = Plant("prensado")
    while p.trichomes() != "transparente":
        grow(p, 1)
    assert not p.harvestable
