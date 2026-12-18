from game import save
from game.world import World


def test_save_load_identico(tmp_path):
    w = World()
    w.inv.seeds["rapida"] = 1
    w.use_tool("semente:rapida", w.pots[0])
    w.lamp_level = 1
    w.update(60, speed=10)
    w.add_pot()
    w.toggle_timer()
    path = save.save(w, tmp_path / "s.json")
    w2 = save.load(path)
    assert w2.to_dict() == w.to_dict()


def test_loop_de_compra_e_venda():
    w = World()
    w.inv.harvest.append({"genetic": "rapida", "grams": 20.0, "stars": 2})
    from game.config import ATRAVESSADOR, SHOP_DELIVERY_HOURS
    from game.economy import buy, sell, market_factor
    m0 = w.inv.money
    sell(w)                                       # atravessador: 60% do preço
    assert abs(w.inv.money - (m0 + 20 * 4.0 * market_factor(w.clock.day) * ATRAVESSADOR)) < 1e-9
    assert not w.inv.harvest
    buy(w, "vaso")
    assert len(w.pots) == 1                       # vem pelo correio
    for _ in range(SHOP_DELIVERY_HOURS):
        w.update(60)
    assert len(w.pots) == 2


def test_save_antigo_vai_para_o_quarto():
    w = World()
    d = w.to_dict()
    d["versao"] = 1
    d["pots"] = [{"col": 4, "row": 4, "plant": None}, {"col": 2, "row": 4, "plant": None}]
    del d["inv"]["prensado"]
    w2 = World.from_dict(d)
    assert [(p.col, p.row) for p in w2.pots] == [(2, 1), (2, 2)]
    assert w2.inv.prensado >= 0


def test_save_no_navegador_vai_para_o_localstorage(monkeypatch):
    store = {}

    class FakeStorage:
        def setItem(self, k, v):
            store[k] = v

        def getItem(self, k):
            return store.get(k)

    monkeypatch.setattr(save, "WEB", True)
    monkeypatch.setattr(save, "_storage", lambda: FakeStorage())
    assert save.load() is None
    w = World()
    w.lamp_level = 1
    save.save(w)
    assert save.WEB_KEY in store
    assert save.load().to_dict() == w.to_dict()
