"""O contexto padrão dos personagens (tools/personagens.py): todo rosto do jogo tem ficha, e a ficha está em dia."""
import sys
from pathlib import Path

import pygame
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
import personagens as p  # noqa: E402

COM_TOPETE = ("colheita", "intro", "luz_", "luzape", "oleo", "venda", "transicao")


@pytest.fixture(autouse=True)
def _tela():
    pygame.init()
    pygame.display.set_mode((1280, 720))


def test_todo_retrato_do_jogo_tem_ficha():
    nomes = {f.stem.removesuffix("_anim") for f in (p.PNG / "retratos").glob("*_anim.png")} | {"sindico"}
    assert nomes == {r for e in p.ELENCO.values() for r in e["retratos"]}


def test_a_fonte_que_manda_e_o_retrato():
    for q, e in p.ELENCO.items():
        assert e["imagens"][0][0].startswith("retratos/"), q
        assert e["fixo"] and e["nunca"] and len(e["conferir"]) >= 2, q


def test_ficha_do_ronnie_nao_sai_de_cena_que_teve_topete():
    for nome, _ in p.ELENCO["ronnie"]["imagens"]:
        assert not nome.removeprefix("cenas/").startswith(COM_TOPETE), nome


def test_as_fichas_gravadas_estao_em_dia():
    """Mudou o retrato ou o texto? Rode tools/personagens.py fichas."""
    assert (p.FICHAS / "FICHAS.md").read_text(encoding="utf-8") == p.fichas_md()
    for q in p.ELENCO:
        salva = pygame.image.load(str(p.FICHAS / f"{q}.png"))
        assert pygame.image.tobytes(salva, "RGB") == pygame.image.tobytes(p.ficha(q), "RGB"), q


def test_o_pedido_leva_o_traco_fixo_a_roupa_e_a_imagem(tmp_path):
    p.grava_pedido(tmp_path, p.separa("ronnie:casa,marta"), "Os dois no corredor.")
    t = (tmp_path / "pedido.txt").read_text(encoding="utf-8")
    assert "RASPADO BAIXINHO" in t and "topete" in t and "regata preta" in t and "gata tricolor" in t and p.ESTILO in t
    assert (tmp_path / "1_ronnie.png").exists() and (tmp_path / "2_marta.png").exists()


def test_sem_ficha_ou_sem_roupa_o_pedido_nao_sai():
    for ruim in ("ninguem", "ronnie", "ronnie:pijama"):
        with pytest.raises(SystemExit):
            p.separa(ruim)
