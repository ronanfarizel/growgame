"""Guia dos 7 dias (game/guia.py), colheita pela lupa, sons e o bot que joga a demo inteira."""
import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game import antonio, guia, sons  # noqa: E402
from game.encounters import vizinha  # noqa: E402
from game.plant import Plant  # noqa: E402
from game.world import World  # noqa: E402


def _plantado(w: World, **plant) -> Plant:
    w.antonio["etapa"] = 3
    w.stats["historia"] = True
    w.add_pot()
    w.pots[0].soil, w.pots[0].soil_cycles = "vegetal", 1
    w.pots[0].plant = Plant("prensado", **plant)
    return w.pots[0].plant


@pytest.mark.comeco_real
def test_comeco_guia_ate_o_vaso():
    w = World()
    o = guia.atual(w)
    assert o.id == "antonio" and o.alvo == "pc" and o.app == "papo"
    antonio.send(w)
    assert guia.atual(w).espera
    w.antonio["etapa"], w.inv.prensado = 3, 3
    assert guia.atual(w).id == "fumar"
    w.stats["historia"] = True
    w.inv.money = 30
    o = guia.atual(w)
    assert o.id == "vaso" and set(o.itens) == {"vaso", "terra"}


def test_planta_com_sede_e_timer():
    w = World()
    pl = _plantado(w, stage="vegetativo", water=0.05)
    assert guia.atual(w).id == "regar" and guia.atual(w).alvo == ("vaso", 0)
    pl.water = 1.0
    w.lamp_level, w.photoperiod = 1, 18
    pl.hours_in_stage = pl.stage_hours()
    w.inv.money = 0
    assert guia.atual(w).id == "timer"


def test_metas():
    w = World()
    assert guia.check_metas(w) == []
    w.antonio["etapa"] = 3
    assert guia.check_metas(w) == ["Pegar o tijolinho com o Antonio"]
    assert guia.check_metas(w) == []                 # não comemora duas vezes
    assert guia.meta_atual(w)[0] == 2


def test_antonio_bate_na_porta_uma_vez():
    w = World()
    w.antonio.update(etapa=2, chega=10)
    assert antonio.tick(w, 10) == ["Bateram na porta."]
    w.pending_encounter = None                       # a cena abriu a porta; o tempo continua andando
    assert antonio.tick(w, 11) == []


def test_colher_cedo_pede_confirmacao_e_ambar():
    w = World()
    w.inv.tesoura = True
    pl = _plantado(w, stage="floracao", hours_in_stage=9)
    assert pl.early_ok
    msg = w.use_tool("mao", w.pots[0])
    assert msg.startswith("Tricoma transparente") and w.pots[0].plant is pl
    msg = w.use_tool("mao", w.pots[0])
    assert msg.startswith("Colheu") and "cedo" in msg
    w2 = World()
    w2.inv.tesoura = True
    _plantado(w2, stage="passou")
    w2.use_tool("mao", w2.pots[0])
    assert w2.inv.harvest[0].get("ambar")


def test_marta_paga_o_dobro_no_ambar():
    import random
    w = World()
    w.inv.harvest = [{"genetic": "prensado", "grams": 5.0, "stars": 1}]
    normal = vizinha(w, random.Random(1))
    w.inv.harvest = [{"genetic": "prensado", "grams": 5.0, "stars": 1, "ambar": True}]
    pesada = vizinha(w, random.Random(1))
    label = lambda enc: [c["label"] for c in enc.steps[-1]["choices"]][1]   # noqa: E731
    p1 = float(label(normal).split("$ ")[1].rstrip(")"))
    p2 = float(label(pesada).split("$ ")[1].rstrip(")"))
    assert p2 == round(p1 * 2) or abs(p2 - 2 * p1) <= 1


def test_sons_tem_amostras():
    for name in sons.SONS:
        assert len(sons.build(name)) > 1000
    assert sons.for_message("Regou.") == "rega"
    assert sons.for_message("Magrão recebeu e pagou $ 20.") == "moeda"


@pytest.mark.comeco_real
def test_bot_joga_os_7_dias():
    """O bot joga a demo inteira com o jogo de verdade (cenário com dinheiro, que passa por quase tudo)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import bot_7dias
    from game import config
    demo = config.DEMO
    try:
        r = bot_7dias.jogar(cenario="rico")
    finally:
        config.DEMO = demo
    assert not r.erro, r.erro
    assert r.fim, "não chegou no fim da demo"
    assert not r.travou, r.travou
    assert len(r.metas) == len(guia.METAS)
