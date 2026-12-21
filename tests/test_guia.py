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
def test_comeco_o_guia_segue_o_roteiro():
    from game import roteiro
    w = World()
    assert roteiro.etapa(w) == "intro"
    roteiro.cena_vista(w, "intro")
    w.pending_encounter = None
    roteiro.flag(w, "chegada")
    o = guia.atual(w)
    assert o.id == "pc_vitin" and o.alvo == "pc" and o.app == "papo" and "vitin" in o.itens and o.titulo


def test_planta_com_sede_e_tesoura():
    w = World()
    pl = _plantado(w, stage="vegetativo", water=0.05)
    assert guia.atual(w).id == "regar" and guia.atual(w).alvo == ("vaso", 0)
    pl.water = 1.0
    pl.stage = "pronta"
    w.inv.tesoura = False
    o = guia.atual(w)
    assert o.id == "tesoura" and o.app == "loja"
    w.inv.tesoura = True
    assert guia.atual(w).id == "colher"


def test_flor_a_granel_pede_embalar():
    w = World()
    _plantado(w, stage="vegetativo")                   # a planta está crescendo: nada pra fazer nela
    w.stats["colheitas"] = 1
    w.inv.harvest = [{"genetic": "prensado", "grams": 10.0, "stars": 2}]
    w.inv.ziplock = 10
    o = guia.atual(w)
    assert o.id == "embalar" and o.alvo == "mesa"
    from game import embalar
    embalar.pack_all(w)
    assert guia.atual(w).id != "embalar"


def test_metas():
    w = World()
    assert guia.check_metas(w) == []
    w.antonio["etapa"] = 3
    assert guia.check_metas(w) == ["Pegar o tijolinho com o Antonio"]
    assert guia.check_metas(w) == []                 # não comemora duas vezes
    assert guia.meta_atual(w)[0] == 1
    dias = [d for d, *_ in guia.METAS]
    assert dias == sorted(dias) and set(dias) == set(range(8))      # em ordem, toda dia tem meta (o 7 tem duas)


def test_antonio_bate_na_porta_uma_vez():
    w = World()
    w.antonio.update(etapa=2, chega=10)
    assert antonio.tick(w, 10) == ["Bateram na porta."]
    w.pending_encounter = None                       # a cena abriu a porta; o tempo continua andando
    assert antonio.tick(w, 11) == []


def test_colher_transparente_espera_e_passada_marca():
    w = World()
    w.inv.tesoura = True
    pl = _plantado(w)
    while pl.trichomes() != "transparente":
        pl.tick_hour(0)
    msg = w.use_tool("mao", w.pots[0])
    assert msg.startswith("Tricoma ainda transparente") and w.pots[0].plant is pl
    w2 = World()
    w2.inv.tesoura = True
    _plantado(w2, stage="passou")
    assert "passou do ponto" in w2.use_tool("mao", w2.pots[0])
    assert w2.inv.harvest[0].get("ambar") and w2.inv.harvest[0]["grams"] == 10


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
