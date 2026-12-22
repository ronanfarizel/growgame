"""Arrumar o quarto, os móveis humildes e a passagem livre em volta dos vasos."""
import pygame

from game import quarto
from game.config import POT_SLOTS
from game.world import World


def test_arrumar_o_quarto():
    w = World()
    dinheiro = w.inv.money
    assert len(quarto.no_chao(w)) == 3 and quarto.jogar(w) == ""
    for pid, (tile, *_resto) in quarto.PECAS.items():
        assert quarto.pegar(w, tile) and quarto.na_mao(w) == pid
        assert quarto.alvos(w) == [quarto.LIXEIRA] and not quarto.peca_em(w, tile)       # uma por vez
        assert "No lixo" in quarto.jogar(w)
    assert quarto.arrumado(w) and quarto.convite(w) is None and quarto.lixeira_cheia(w) == 2
    assert w.inv.money == dinheiro + quarto.BOLSO and w.roteiro["falas"][-1] == quarto.PRONTO[-1]
    assert World.from_dict(w.to_dict()).stats["quarto"] == w.stats["quarto"]


def test_no_quarto_com_o_E():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    assert set(gs.sujeira) == set(quarto.PECAS)
    gs.player.x, gs.player.y = 4.5, 4.4
    gs.pick = (5, 5)
    assert gs.action_label(gs.target()) == "Pegar a roupa velha"
    gs.act()
    g.draw()
    gs.player.x, gs.player.y = 2.4, 5.3
    assert gs.target() == quarto.LIXEIRA
    gs.act()
    assert quarto.feito(w) == 1
    gs.player.x, gs.player.y = 1.5, 0.5
    gs.pick = quarto.GELADEIRA
    gs.act()
    assert g.scenes[-1] is not gs                          # abriu a geladeira: um pensamento
    g.draw()


def test_a_bagunca_sai_do_chao():
    from game import procedural
    fundo, (ox, oy) = procedural.room_background()
    for img, rects in procedural.sujeira().values():
        assert pygame.mask.from_surface(img).count() > 50 and rects


def test_vasos_nunca_fecham_o_caminho():
    from itertools import permutations
    from game.config import JANELA_TILES
    for ordem in permutations(JANELA_TILES):
        w = World()
        w.pots.clear()
        w.inv.vasos = len(POT_SLOTS)
        for t in ordem:
            if t in w.lugares_do_vaso():
                w.por_vaso(*t)
        assert len(w.pots) == len(POT_SLOTS), ordem        # sempre cabem os 4, em qualquer ordem
