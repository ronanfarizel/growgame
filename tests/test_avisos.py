"""A faixa de avisos: nada aparece depois da hora, e o dinheiro da conversa vem na frente."""
import pygame

from game import embalar, roteiro
from main import Game


def _quarto():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    gs.set_world(gs.world)
    gs.chegada = None
    gs.banner_queue.clear()
    gs.banner, gs.banner_t = "", 0.0
    return g, gs


def _vistos(g, gs, segundos):
    out = []
    for _ in range(round(segundos * 30)):
        g.step([], 1 / 30)
        if gs.banner and (not out or out[-1] != gs.banner):
            out.append(gs.banner)
    return out


def test_aviso_que_passou_da_hora_sai_da_fila():
    g, gs = _quarto()
    gs.avisar("✓ Meta cumprida: antiga", "meta")
    gs.world.clock.minutes += gs.AVISO_PASSOU + 1                       # uma conversa comprida, o PC, a hora adiantada
    gs.avisar("✓ Meta cumprida: nova", "meta")
    vistos = _vistos(g, gs, 6)
    assert "✓ Meta cumprida: nova" in vistos and "✓ Meta cumprida: antiga" not in vistos


def test_primeira_colheita_nao_aparece_depois_de_vender():
    g, gs = _quarto()
    gs.world.inv.harvest = []
    gs.avisar("Primeira colheita! Agora é vender.", "meta")
    assert not any("Primeira colheita" in v for v in _vistos(g, gs, 3))


def test_dinheiro_da_conversa_vem_na_frente():
    g, gs = _quarto()
    gs.avisar("✓ Meta cumprida: outra", "meta")
    gs.avisar("+$ 100", "dinheiro")
    assert _vistos(g, gs, 6)[:2] == ["+$ 100", "✓ Meta cumprida: outra"]


def test_embalar_dez_e_um_aviso_com_o_total():
    g, gs = _quarto()
    gs.world.inv.harvest = [{"genetic": "prensado", "grams": 10.0, "stars": 2}]
    gs.world.inv.ziplock = 10
    g.push(embalar.EmbalarScene(g, gs))
    for _ in range(10):
        g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=0, unicode="")], 1 / 60)
    assert gs.banner == "Embalou 10 g (10 g embalado)"
