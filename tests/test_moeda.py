"""Dinheiro escrito de um jeito só, e a tela do Banco cabendo na janela."""
import re
from pathlib import Path

import pytest

from game import moeda, pc, roteiro
from main import Game


def test_formatos():
    assert [moeda.grana(v) for v in (70, 70.0, 4400, -4245.4, -0.2, 1267.53)] == ["$ 70", "$ 70", "$ 4.400", "-$ 4.245", "$ 0", "$ 1.268"]
    assert moeda.grana(1267.53, centavos=True) == "$ 1.267,53" and moeda.grana(70.0, centavos=True) == "$ 70"
    assert moeda.numero(1234567) == "1.234.567"


def test_ninguem_formata_dinheiro_por_conta_propria():
    for p in Path(moeda.__file__).parent.glob("*.py"):
        if p.name != "moeda.py":
            assert not re.search(r"\$ \{[^{}]*:[,.]", p.read_text(encoding="utf-8")), p.name


@pytest.mark.parametrize("fatura, multa", [(0, 0), (0, 4400), (1267.53, 0), (1267.53, 4400)])
def test_o_banco_cabe_na_janela(monkeypatch, fatura, multa):
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.stats["historia"] = True
    w.inv.money = 70
    w.divida.update(multa=multa, paga=not fatura, valor=fatura, fechou=5)
    monkeypatch.setattr(pc.guia, "metas_feitas", lambda w: 99)
    monkeypatch.setattr(pc.momentos, "pode_chorar", lambda w: True)
    gs._open_pc()
    tela = g.scenes[-1]
    tela.app = "banco"
    fundo, desenha, corpo, ink = [], tela._draw_banco, [], pc._ink

    def banco(s, body):
        corpo.append(body)
        monkeypatch.setattr(pc, "_ink", lambda s, txt, pos, *a, **k: fundo.append((pos[1], txt)) or ink(s, txt, pos, *a, **k))
        desenha(s, body)
        monkeypatch.setattr(pc, "_ink", ink)
    monkeypatch.setattr(tela, "_draw_banco", banco)
    for _ in range(90):
        g.step([], 1 / 30)
    y, txt = max(fundo)
    assert y + 9 <= corpo[-1].bottom - 5, txt
    assert "multa" in tela._hint() if multa and not fatura else "fatura" in tela._hint() if fatura else "aberto" in tela._hint()
