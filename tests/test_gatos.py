"""Dia 4: três gatos da Dona Marta entraram pela janela e se esconderam no quarto."""
from game import encounters, gatos, guia, momentos, roteiro
from game.world import World


def mundo():
    w = World()
    w.roteiro = roteiro.done_state()
    momentos.estado(w)["gatos"] = "procurando"
    return w


def test_abre_no_dia_4_e_some_sem_castigo():
    w = World()
    w.roteiro = roteiro.done_state()
    w.roteiro["flags"].append("atrav")
    momentos.tick(w, 4 * 24 + 11)
    assert momentos.estado(w)["gatos"] == "aberto" and not gatos.alvos(w)
    enc = encounters.build(w, "gatos")
    for c in enc.steps[-1]["choices"]:                        # atender ou negar: os dois acabam procurando
        c["do"](w)
        assert len(gatos.alvos(w)) == 3
    momentos.tick(w, 5 * 24 + 9)
    assert momentos.estado(w)["gatos"] == "passou" and not gatos.alvos(w) and gatos.convite(w) is None


def test_achar_os_tres_e_devolver():
    w = mundo()
    for n, (tile, _nome, fala) in enumerate(gatos.GATOS.values()):
        assert f"({n}/3)" in gatos.convite(w)[0]
        assert gatos.pegar(w, tile) == fala and gatos.pegar(w, tile) == ""
    assert w.pending_encounter == "gatos_fim" and momentos.escolha(w, "gatos") == "achou"
    w.market.heat = 30
    encounters.build(w, "gatos_fim").steps[-1]["choices"][0]["do"](w)
    assert w.market.heat == 30 + gatos.ALIVIO
    assert World.from_dict(w.to_dict()).stats["gatos"] == list(gatos.GATOS)


def test_no_quarto_com_o_E():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    momentos.estado(w)["gatos"] = "procurando"
    for (tile, nome, _f), pos in zip(gatos.GATOS.values(), ((1.5, 0.6), (5.4, 1.4), (2.4, 5.3))):
        gs.player.x, gs.player.y = pos
        gs.pick = tile
        assert gs.target() == tile and nome in gs.action_label(tile)
        gs.act()
        g.draw()
        while g.scenes[-1] is not gs:
            g.pop()
    assert len(gatos.achados(w)) == 3 and guia.opcional(w) is None
