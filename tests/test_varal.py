from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import cure
from game.config import CURE_DAYS, VARAL_PRICE
from game.economy import buy, receive, shop_items
from game.plant import Plant
from game.world import World


def _world(lots=((1, 18.0),), varal=True):
    w = World()
    w.inv.varal = varal
    w.inv.harvest = [{"genetic": "rapida", "grams": g, "stars": t} for t, g in lots]
    return w


def _hours(w, n):
    msgs = []
    for _ in range(n):
        w.update(HORA, speed=1)
        msgs += w.events
        w.events.clear()
    return msgs


def test_varal_trancado_ate_colher_uma_azul():
    w = World()
    w.inv.money, w.inv.tesoura = 1000, True
    item = next(i for i in shop_items(w) if i["id"] == "varal")
    assert not item["ok"] and "azul" in item["desc"]
    assert buy(w, "varal") == "Indisponível."
    w.pots[0].plant = Plant("rapida", stage="pronta")
    w.pots[0].plant.flower_light = {"1": 10}                 # floração na HPS: sai azul
    assert "azul" in w.use_tool("mao", w.pots[0])
    assert "entrega" in buy(w, "varal") and w.inv.money == 1000 - VARAL_PRICE == 700
    receive(w, "varal")
    assert w.inv.varal and not any(i["id"] == "varal" for i in shop_items(w))


def test_varal_nao_ocupa_o_quarto():
    w = _world()
    assert "varal" not in [w.object_at(c, r) for c in range(6) for r in range(6)]


def test_sem_varal_nada_cura():
    w = _world(varal=False)
    _hours(w, CURE_DAYS[1] * 24 + 5)
    assert w.inv.harvest[0]["stars"] == 1


def test_cada_lote_sobe_so_uma_cor_sem_perder_peso():
    w = _world(lots=((2, 10.0), (3, 4.0), (4, 2.0)))
    _hours(w, CURE_DAYS[2] * 24 - 1)
    assert [h["stars"] for h in w.inv.harvest] == [2, 3, 4]
    msgs = _hours(w, 1)
    assert [h["stars"] for h in w.inv.harvest] == [3, 3, 4] and any("virou azul" in m for m in msgs)
    _hours(w, CURE_DAYS[4] * 24)                              # tempo de sobra para tudo
    assert [h["stars"] for h in w.inv.harvest] == [3, 4, 5]   # só a roxa vira dourada
    assert [h["grams"] for h in w.inv.harvest] == [10.0, 4.0, 2.0]
    assert all(not cure.curing(h) for h in w.inv.harvest)


def test_lote_devolvido_nao_cura_de_novo():
    from game.orders import Order, answer
    import game.orders as om
    w = _world(lots=((1, 30.0),))
    _hours(w, CURE_DAYS[1] * 24)                              # vira verde, já curado
    w.inv.harvest[0]["emb"] = True                            # embalou (o cliente só compra embalado)
    w.inv.ziplock, w.inv.money = 3, 100
    now = w.abs_hour
    o = Order(id=1, buyer="T", grams=10, min_stars=3, genetic=None, price_g=6.0, created=now,
              answer_by=now + 4, deliver_by=now + 20)
    w.market.orders.append(o)
    answer(w, 1, "inferior")
    old_base, old_min, old_rep = om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN, om.LOWER_ACCEPT_REP
    om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN, om.LOWER_ACCEPT_REP = {1: -5.0}, -5.0, 0.0   # força devolver
    try:
        _hours(w, 4)
    finally:
        om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN, om.LOWER_ACCEPT_REP = old_base, old_min, old_rep
    assert o.status == "devolveu"
    for h in w.inv.harvest:
        h.pop("emb", None)                                    # mesmo a granel de novo, não cura 2 vezes
    _hours(w, CURE_DAYS[2] * 24 + 2)
    assert all(h["stars"] == 2 for h in w.inv.harvest)


def test_save_guarda_a_cura_em_andamento():
    w = _world()
    _hours(w, 5)
    w2 = World.from_dict(w.to_dict())
    assert w2.inv.varal and w2.inv.harvest[0]["cura_h"] == 5
