"""O sonho do Ronnie: a segunda reclamação da vaga vira sonho naquela noite, uma vez por jogo."""
import pytest

from game import cenas_vivas as v, encounters, roteiro, sonho
from game.historia import DormirScene
from game.world import World
from main import Game


def _escolhe(w, i):
    ops = encounters.build(w, "sindico").steps[-1]["choices"]
    ops[i]["do"](w)
    return [o["label"] for o in ops]


@pytest.mark.parametrize("primeira, resposta", ((1, "Eu já falei com ele, ele não vai parar mais lá"), (0, "Mas eu paguei a taxa")))
def test_a_resposta_da_primeira_vez_volta_na_segunda(primeira, resposta):
    w = World()
    w.clock.day, w.inv.money = 4, 100
    _escolhe(w, 0)                                                  # a apresentação
    _escolhe(w, primeira)
    assert "sonho" not in w.stats
    assert _escolhe(w, 0)[0] == resposta and w.stats["sonho"] == "hoje"
    todas = [b[2] for b in sonho.BATIDAS]
    assert any("paguei" in f for f in sonho.falas(w, todas)) == (primeira == 0)
    assert World.from_dict(w.to_dict()).stats["sonho"] == "hoje"


def test_ele_dorme_sonha_e_acorda_no_dia_seguinte(monkeypatch):
    from game import save as savefile
    monkeypatch.setattr(savefile, "auto", lambda g: True)
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    assert sonho.tem_arte()
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes, w.stats["sonho"] = 4, 23 * 60, "hoje"
    gs.set_world(w)
    w.roteiro["cenas"] = ["demissao"]
    assert not sonho.e_hoje(w)                                       # a demissão vem primeiro: o sonho fica para outra noite
    w.roteiro["cenas"] = []
    monkeypatch.setattr(gs, "target", lambda: gs.pl.cama[0])
    gs.act()
    assert isinstance(g.scenes[-1], DormirScene)
    batidas = []
    for _ in range(3000):
        g.step([], 1 / 30)
        topo = g.scenes[-1]
        if isinstance(topo, v.CenaViva):
            assert topo.cena == "sonho" and w.clock.day == 5
            if topo.i < len(topo.batidas) and (not batidas or batidas[-1] != topo.batidas[topo.i][0]):
                batidas.append(topo.batidas[topo.i][0])
                g.draw()
        elif batidas and topo is gs and gs.dormindo is None:
            break
    assert batidas == [b[0] for b in sonho.BATIDAS] and w.stats["sonho"] == "visto" and not sonho.e_hoje(w)


def test_no_dia_5_a_vaga_vem_antes_da_pista_do_despejo():
    """As pistas do despejo tomavam a vez da 2ª bronca da vaga e o sonho nunca tocava na demo."""
    from types import SimpleNamespace
    from game import sindico
    w = SimpleNamespace(stats={"sindico": {"last": 129, "n": 2, "ate": 132, "bilhetes": 0, "vaga": "falou"}}, clock=SimpleNamespace(dia=5),
                        inv=SimpleNamespace(money=500), market=SimpleNamespace(heat=0))
    assert "dona Cida" in str(sindico.encontro(w).steps)
    assert 129 + 4 - w.stats["sindico"]["last"] == sindico.intervalo(w)          # volta 4 horas depois
    w.stats["sonho"] = "hoje"
    assert "protocolei" in str(sindico.encontro(w).steps)
