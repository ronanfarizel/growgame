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
    assert gatos.levando(w) and w.pending_encounter is None and momentos.escolha(w, "gatos") == "achou"
    w.market.heat = 30
    encounters.build(w, "gatos_fim").steps[-1]["choices"][0]["do"](w)
    assert w.market.heat == 30 + gatos.ALIVIO and not gatos.levando(w)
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
    from game.corredor import MARTA, CorredorGatos
    from game.dialogo import DialogScene
    for _ in range(90):
        g.step([], 1 / 60)
        if g.scenes[-1] is not gs:
            break
    c = g.scenes[-1]
    assert isinstance(c, CorredorGatos)                        # sai com os três no colo
    c.voltar()
    assert g.scenes[-1] is c                                   # sem entregar, não volta
    fases = []
    for _ in range(60 * 20):
        falta = c.alvo() - c.x
        c.held = set() if abs(falta) < 6 else {"l" if falta > 0 else "o"}
        g.step([], 1 / 60)
        g.draw()
        if c.fiapo not in fases:
            fases.append(c.fiapo)
        if abs(falta) < 6 and c.rotulo():
            c.usar()
        if isinstance(g.scenes[-1], DialogScene):
            break
    assert fases == ["costas", "pulando", "sentado", "de_volta"] and abs(c.x - MARTA) < 40
    d = g.scenes[-1]
    while g.scenes[-1] is d:
        d.t = d.step_t = 99
        d.advance()
    for _ in range(15):                                        # a porta dela fecha (0,2 s) e ele volta
        g.step([], 1 / 60)
    assert g.scenes[-1] is gs and not gatos.levando(w)
