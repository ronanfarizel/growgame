"""No quartinho ele dorme no colchão; com a cama de verdade da Loja, na cama."""
from game import despejo, historia, procedural, roteiro
from main import Game


def test_dorme_no_colchao_do_quartinho(monkeypatch):
    from game import casa
    from game import save as savefile
    monkeypatch.setattr(savefile, "auto", lambda g: True)
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    despejo.aplicar(w)
    despejo.estado(w)["chama"] = True
    w.clock.day, w.clock.minutes = 9, 23 * 60
    gs.set_world(w)
    gs.chegada = None
    assert gs.no_colchao and gs._dormindo_arte() is gs.dormindo_colchao and len(gs.dormindo_colchao) == 2
    deitado, vazio = procedural.cama_dormindo(True)[0], procedural.colchao()[0]
    assert deitado.get_size() == vazio.get_size()             # a troca não faz o colchão pular
    monkeypatch.setattr(gs, "target", lambda: gs.pl.cama[0])
    gs.act()
    assert isinstance(g.scenes[-1], historia.DormirScene)
    for _ in range(300):
        g.step([], 1 / 30)
        g.draw()
        if g.scenes[-1] is gs and gs.dormindo is None:
            break
    assert w.clock.day == 10 and gs.dormindo is None
    monkeypatch.setattr(casa, "tem", lambda w, item: item == "cama")
    assert gs._dormindo_arte() is gs.dormindo_imgs
