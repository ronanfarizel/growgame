from game import save
from game.world import World


def test_save_load_identico(tmp_path):
    w = World()
    w.use_tool("semente:rapida", w.pots[0])
    w.update(60, speed=10)
    w.add_pot()
    w.toggle_timer()
    path = save.save(w, tmp_path / "s.json")
    w2 = save.load(path)
    assert w2.to_dict() == w.to_dict()


def test_loop_de_compra_e_venda():
    w = World()
    w.inv.harvest.append({"genetic": "rapida", "grams": 20.0, "stars": 2})
    from game.economy import buy
    m0 = w.inv.money
    buy(w, "vender")
    assert w.inv.money == m0 + 20 * 4.0
    buy(w, "vaso")
    assert len(w.pots) == 2
