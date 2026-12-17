from game import cure
from game.config import CURE_DAYS, VARAL_PRICE, VARAL_REP, VARAL_POS, VARAL_SLOTS
from game.economy import buy, receive, shop_items
from game.world import World


def _world(lots=((1, 18.0), (2, 10.0), (3, 4.0))):
    w = World()
    w.inv.varal = True
    w.inv.harvest = [{"genetic": "rapida", "grams": g, "stars": t} for t, g in lots]
    return w


def _hours(w, n):
    for _ in range(n):
        w.update(60, speed=1)
        w.events.clear()


def test_loja_tranca_o_varal_ate_a_reputacao():
    w = World()
    w.inv.money = 1000
    item = next(i for i in shop_items(w) if i["id"] == "varal")
    assert not item["ok"] and str(VARAL_REP) in item["desc"]
    assert buy(w, "varal") == "Indisponível."
    w.market.rep = VARAL_REP
    assert buy(w, "varal").startswith("Pedido feito") and w.inv.money == 1000 - VARAL_PRICE
    receive(w, "varal")
    assert w.inv.varal and w.object_at(*VARAL_POS) == "varal"
    assert not any(i["id"] == "varal" for i in shop_items(w))


def test_sem_varal_o_quadrado_fica_livre():
    w = World()
    assert w.object_at(*VARAL_POS) is None and VARAL_POS not in w.interactables()


def test_pendura_a_pior_cor_primeiro_e_cabe_3():
    w = _world(lots=((2, 10.0), (1, 5.0), (1, 18.0), (4, 3.0)))
    assert "18 g vermelha" in cure.hang(w)
    assert "5 g vermelha" in cure.hang(w)
    assert "10 g verde" in cure.hang(w)
    assert len(w.varal) == VARAL_SLOTS and "cheio" in cure.hang(w)
    assert [h["stars"] for h in w.inv.harvest] == [4]          # a dourada não vai para o varal


def test_cura_sobe_uma_cor_por_vez_sem_perder_peso():
    w = _world(lots=((1, 18.0),))
    cure.hang(w)
    _hours(w, CURE_DAYS[1] * 24 - 1)
    assert w.varal[0]["stars"] == 1
    _hours(w, 1)
    assert w.varal[0]["stars"] == 2 and w.varal[0]["hours"] == 0
    _hours(w, CURE_DAYS[2] * 24 + CURE_DAYS[3] * 24)
    assert w.varal[0]["stars"] == 4 and w.varal[0]["grams"] == 18.0
    _hours(w, 48)
    assert w.varal[0]["stars"] == 4                            # dourada para


def test_recolher_perde_so_a_subida_em_andamento():
    w = _world(lots=((1, 18.0),))
    cure.hang(w)
    _hours(w, CURE_DAYS[1] * 24 + 10)
    assert "18 g" in cure.collect(w)
    assert w.varal == [] and w.inv.harvest == [{"genetic": "rapida", "grams": 18.0, "stars": 2}]


def test_save_guarda_o_varal():
    w = _world()
    cure.hang(w)
    _hours(w, 5)
    w2 = World.from_dict(w.to_dict())
    assert w2.inv.varal and w2.varal == w.varal and w2.varal[0]["hours"] == 5
