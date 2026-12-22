"""A planta de cada casa (game/planta.py): o quartinho é outra casa, menor, e nele nada fica fora do alcance."""
from __future__ import annotations

import itertools

import pytest

from game import casa, despejo, planta, quarto
from game.config import REACH
from game.world import Pot, World


def _quartinho() -> World:
    w = World()
    w.clock.day = despejo.DIA
    despejo.aplicar(w)
    return w


def _alcanca(w, comeco) -> set:
    """Os pontos (de meio em meio tile) onde ele chega andando a partir de `comeco`."""
    passo, visto, fila = 0.25, set(), [comeco]
    while fila:
        p = fila.pop()
        if p in visto or w.bate(*p):
            continue
        visto.add(p)
        fila += [(p[0] + dx, p[1] + dy) for dx, dy in ((passo, 0), (-passo, 0), (0, passo), (0, -passo))]
    return visto


def test_e_outra_casa_menor_e_com_tudo_em_outro_lugar():
    a, b = planta.PREDIO, planta.QUARTINHO
    assert b.cols * b.rows < a.cols * a.rows
    assert a.cama[0] != b.cama[0] and a.mesa != b.mesa and a.cadeira != b.cadeira and a.porta != b.porta and a.janela != b.janela
    assert all(a.lugar(n) != t for t, n in b.moveis.items())
    ocupados = [*b.cama, b.mesa, b.cadeira, *b.moveis]
    assert len(set(ocupados)) == len(ocupados) and not set(ocupados) & set(b.janela_tiles)
    assert all(0 <= c < b.cols and 0 <= r < b.rows for c, r in [*ocupados, *b.janela_tiles, *b.vasos])


@pytest.mark.parametrize("vasos", list(itertools.combinations(planta.QUARTINHO.janela_tiles, 4)))
def test_com_quatro_vasos_ele_chega_em_tudo(vasos):
    w = _quartinho()
    w.pots = [Pot(*t) for t in vasos]
    pl = w.planta
    chao = _alcanca(w, pl.comeco)
    assert chao
    perto = lambda t: any(((x - t[0] - 0.5) ** 2 + (y - t[1] - 0.5) ** 2) ** 0.5 <= REACH - 0.05 for x, y in chao)  # noqa: E731
    for t in [*vasos, *pl.moveis, pl.cama[0]]:
        assert perto(t), (vasos, t)
    assert perto(pl.mesa) or perto(pl.cadeira)
    assert any(x <= 1.2 and pl.porta - 0.4 <= y <= pl.porta + 1.4 for x, y in chao)                  # a porta
    assert any(y <= 1.0 and pl.janela - 0.1 <= x <= pl.janela + 2.1 for x, y in chao)                # a janela


def test_save_de_quando_o_quartinho_era_igual_ao_ape():
    w = _quartinho()
    w.pots = [Pot(1, 2), Pot(2, 1), Pot(4, 3), Pot(2, 2)]
    w.pots[2].lamp = 1
    w.player_pos = [5.4, 4.2]
    d = World.from_dict(w.to_dict())
    lugares = [(p.col, p.row) for p in d.pots]
    assert len(set(lugares)) == 4 and set(lugares) <= set(d.planta.janela_tiles) and lugares[3] == (2, 2) and d.pots[2].lamp == 1
    assert d.inside(int(d.player_pos[0]), int(d.player_pos[1]))
    assert not any(d.no_escuro(p) for p in d.pots)


def test_no_ape_novo_volta_a_planta_grande():
    w = _quartinho()
    w.pots = [Pot(3, 1), Pot(3, 3)]
    casa.mudar(w)
    assert w.planta is planta.PREDIO and [(p.col, p.row) for p in w.pots] == [(3, 1), (3, 3)]


def test_os_moveis_do_quartinho_respondem():
    w = _quartinho()
    w.inv.agua = 0
    pl = w.planta
    assert quarto.rotulo(w, pl.lugar("pia")) == "Encher o regador" and quarto.rotulo(w, pl.lugar("pneus")) == "Olhar os pneus"
    assert quarto.rotulo(w, quarto.PIA) == "" and quarto.falas_do_movel(w, pl.lugar("pneus"))[0] in quarto.PNEUS_FALAS
