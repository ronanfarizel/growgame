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
        assert quarto.alvos(w) == [quarto.destino(w)] and not quarto.peca_em(w, tile)       # uma por vez
        assert ("Na cama" if pid == "roupa" else "No lixo") in quarto.jogar(w)
    assert not quarto.arrumado(w) and "varra" in quarto.convite(w)[0] and w.roteiro["falas"][-1] == quarto.VASSOURA
    for pid, (tile, *_resto) in quarto.PECAS.items():               # embaixo de cada peça tinha sujeira
        assert quarto.rotulo(w, tile) == "Varrer" and quarto.varrer(w, pid) and quarto.varrer(w, pid) == ""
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
    assert gs.action_label(gs.target()) == "Pegar a roupa do chão"
    gs.act()
    g.draw()
    for _ in range(24):                                    # abaixa para pegar (0,35 s): só depois a mão está livre para agir
        g.step([], 1 / 60)
    gs.player.x, gs.player.y = 2.4, 5.3
    assert gs.target() != quarto.LIXEIRA                   # roupa não é lixo
    gs.player.x, gs.player.y = 4.5, 1.4
    assert gs.target() == quarto.PREDIO.cama[0] and gs.action_label(gs.target()) == "Deixar a roupa na cama"
    assert gs.options().count(quarto.PREDIO.cama[0]) == 1
    gs.act()
    assert quarto.feito(w) == 1 and w.stats["quarto"]["na_cama"] and quarto.lixeira_cheia(w) == 0
    g.draw()
    gs.player.x, gs.player.y = 1.5, 0.5
    gs.pick = quarto.GELADEIRA
    gs.act()
    assert g.scenes[-1] is not gs                          # abriu a geladeira: um pensamento
    g.draw()


def test_regador_compra_enche_e_esvazia():
    from game.config import REGADOR_CABE
    from game.economy import buy, receive
    from game.plant import Plant
    from game import guia
    w = World()
    w.inv.regador, w.inv.agua, w.inv.money = False, 0, 100
    pot = w.pots[0]
    pot.soil, pot.soil_cycles, pot.plant = "vegetal", 1, Plant("rapida", water=0.0)
    assert guia.atual(w).id == "regador" and buy(w, "regador").startswith("Comprou")
    receive(w, "regador")
    assert guia.atual(w).id == "encher" and "vazio" in w.use_tool("regador", pot)
    assert quarto.encher(w) and w.inv.agua == REGADOR_CABE and quarto.encher(w) == ""
    assert guia.atual(w).id == "regar" and w.use_tool("regador", pot) == "Regou." and w.inv.agua == REGADOR_CABE - 1
    velho = w.to_dict()
    del velho["inv"]["regador"], velho["inv"]["agua"]
    assert World.from_dict(velho).inv.regador               # save antigo não perde o regador


def test_flor_colhida_aparece_na_barra():
    from game import ui
    w = World()
    assert "flor" not in ui.barra(w)
    w.inv.harvest.append({"genetic": "rapida", "grams": 10.0, "stars": 2})
    assert "flor" in ui.barra(w) and "flor" in ui.visible_tool_ids(w) and ui.tool_count("flor", w) == 10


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


def test_quatro_vasos_juntos_no_sol():
    from itertools import permutations
    junto = [(2, 2), (3, 2), (2, 3), (3, 3)]
    for ordem in permutations(junto):
        w = World()
        w.pots.clear()
        w.inv.vasos = 4
        for t in ordem:
            assert t in w.lugares_do_vaso(), (ordem, t)
            w.por_vaso(*t)
        assert not any(w.no_escuro(p) for p in w.pots)


def _alcanca(w):
    """Anda de verdade (World.anda) em 8 direções a partir da porta: todos os pontos onde ele chega."""
    import math
    passo, ini = 0.1, (0.6, 3.5)
    dirs = [(passo * math.cos(math.pi / 4 * k), passo * math.sin(math.pi / 4 * k)) for k in range(8)]
    chave = lambda p: (round(p[0] * 10), round(p[1] * 10))
    vistos, fila = {chave(ini): ini}, [ini]
    while fila:
        x, y = fila.pop()
        for dx, dy in dirs:
            n = w.anda(x, y, dx, dy)
            if chave(n) not in vistos:
                vistos[chave(n)] = n
                fila.append(n)
    return list(vistos.values())


def test_com_os_vasos_em_qualquer_lugar_ele_chega_em_tudo():
    import math
    import random
    from game.config import BED_TILES, DESK_POS, JANELA_TILES, REACH
    from game.procedural import WINDOW_PIECE
    from game.world import Pot
    casos = [[(2, 1), (3, 1), (2, 2), (3, 2)], [(2, 2), (3, 2), (2, 3), (3, 3)], [(1, 2), (2, 2), (3, 2), (2, 1)]]
    casos += [random.Random(s).sample(JANELA_TILES, 4) for s in range(3)]
    for caso in casos:
        w = World()
        w.pots[:] = [Pot(*t) for t in caso]
        pontos = _alcanca(w)
        assert any(y <= 1.0 and WINDOW_PIECE <= x <= WINDOW_PIECE + 2 for x, y in pontos), caso            # a janela
        for c, r in [*caso, *quarto.MOVEIS, DESK_POS, BED_TILES[0]]:
            assert any(math.dist(p, (c + .5, r + .5)) < REACH - .1 for p in pontos), (caso, (c, r))


def test_so_varre_com_o_chao_livre():
    w = World()
    quarto.pegar(w, (2, 5))
    quarto.jogar(w)
    assert quarto.sujeira(w) == ["latas"] and quarto.a_varrer(w) == [] and quarto.po_em(w, (2, 5)) is None
    w.stats["quarto"] = {"lixo": list(quarto.PECAS), "mao": None}      # save de antes da vassoura: nada de sujeira nova
    assert quarto.arrumado(w) and quarto.alvos(w) == []


def test_varrer_com_o_E():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.stats["quarto"] = {"lixo": list(quarto.PECAS), "mao": None, "po": ["roupa"]}
    gs.player.x, gs.player.y, gs.pick = 4.5, 4.4, (5, 5)
    assert gs.action_label(gs.target()) == "Varrer"
    gs.act()
    varreu = False
    for _ in range(400):
        g.step([], 1 / 60)
        varreu = varreu or gs.varrendo() is not None
        if not gs.busy():
            break
    g.draw()
    assert varreu and quarto.arrumado(w) and not quarto.sujeira(w)


def test_a_palha_cai_no_montinho_e_ele_encolhe_no_contato():
    from game import gestos, sons
    from main import Game
    assert abs(gestos.duracao(gestos.VARRER) - 1.8) < 1e-6
    for pid, (t, *_) in quarto.PECAS.items():
        g = Game(headless=True)
        gs = g.scenes[0]
        w = gs.world
        w.stats["quarto"] = {"lixo": list(quarto.PECAS), "mao": None, "po": [pid]}
        gs.player.x, gs.player.y, gs.pick = t[0] + 0.3, t[1] + 0.7, t
        gs.act()
        tocou, passou, play = [], [], sons.play
        sons.play = lambda nome: tocou.append(nome)
        try:
            for _ in range(300):
                g.step([], 1 / 60)
                if gs.varrendo() is not None:
                    passou.append(gestos.passadas(gs.action[1]))
                    x, y = gs._foot(gs.player.x, gs.player.y)
                    mx, my = gs._foot(t[0] + 0.5, t[1] + 0.5)
                    lado = -1 if gs.action[3] else 1
                    assert abs(x + lado * gestos.PALHA - mx) <= 8 and abs(y - my) <= 8, pid
                if not gs.busy():
                    break
        finally:
            sons.play = play
        assert tocou.count("varre") == 3 and passou == sorted(passou) and set(passou) == {0, 1, 2, 3}, pid
        assert not quarto.sujeira(w)
