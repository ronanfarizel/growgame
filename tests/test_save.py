from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import save
from game.world import World


def test_save_load_identico(tmp_path):
    w = World()
    w.inv.seeds["rapida"] = 1
    w.use_tool("semente:rapida", w.pots[0])
    w.lamp_level = 1
    w.update(HORA, speed=10)
    w.add_pot()
    from game import divida
    divida.open_card(w, "vaso")
    path = save.save(w, tmp_path / "s.json")
    w2 = save.load(path)
    assert w2.to_dict() == w.to_dict()


def test_loop_de_compra_e_venda():
    w = World()
    w.inv.harvest.append({"genetic": "rapida", "grams": 20.0, "stars": 2})
    from game.config import ATRAVESSADOR, SHOP_DELIVERY_HOURS
    from game.economy import buy, sell, gram_price
    m0 = w.inv.money
    sell(w)                                       # atravessador: metade do preço
    assert abs(w.inv.money - (m0 + 20 * gram_price("rapida", 2) * ATRAVESSADOR)) < 1e-9
    w.clock.minutes = 10 * 60
    assert not w.inv.harvest
    buy(w, "vaso")
    assert len(w.pots) == 1                       # vem pelo correio
    for _ in range(SHOP_DELIVERY_HOURS):
        w.update(HORA)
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
