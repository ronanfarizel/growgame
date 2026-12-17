"""Começo do jogo: chamar o Antonio no DarkChat, ele responde, bate na porta e vende o tijolinho."""
from game import antonio, encounters
from game.config import TIJOLO_PRICE, TIJOLO_PIECES, ADUBO_PRICE
from game.economy import buy
from game.world import World


def _hours(w, n):
    for _ in range(n):
        w.update(60, speed=1)


def _pick(steps, label_start):
    for st in steps:
        if "choices" in st:
            return next(c for c in st["choices"] if c["label"].startswith(label_start))
    raise AssertionError("sem escolha")


def _until_door(w):
    assert antonio.send(w).startswith("Mensagem enviada")
    assert w.antonio["chat"][0][2] == antonio.PRIMEIRA
    _hours(w, 1)
    assert w.antonio["etapa"] == 2 and "deu pra trás" in w.antonio["chat"][2][2]
    _hours(w, 1)
    assert w.pending_encounter == "antonio"
    return encounters.build(w, "antonio")


def test_comeca_esperando_chamar_o_antonio():
    w = World()
    assert antonio.unread(w) == 1 and antonio.message_label(w) == antonio.PRIMEIRA
    _hours(w, 30)                                    # sem chamar, ele não aparece
    assert w.antonio["etapa"] == 0 and w.pending_encounter != "antonio"


def test_paga_o_tijolinho_e_sobra_so_pro_adubo():
    w = World()
    enc = _until_door(w)
    assert any("deu pra trás" in st.get("text", "") for st in enc.steps)
    more = _pick(enc.steps, "Fechou")["do"](w)
    assert w.inv.money == 100 - TIJOLO_PRICE and w.inv.prensado == TIJOLO_PIECES
    assert w.antonio["etapa"] == 3 and "motoboy" in w.enc["seen"]          # já se conheceram
    assert any("motoboy" in st.get("text", "") for st in more)
    assert ADUBO_PRICE <= w.inv.money < ADUBO_PRICE + 10                   # dá pro adubo comum e quase nada mais
    assert buy(w, "adubo").startswith("Pedido feito")
    assert buy(w, "terra") == "Dinheiro insuficiente."


def test_chorar_desconto_nao_cola():
    w = World()
    enc = _until_door(w)
    more = _pick(enc.steps, "Faz por")["do"](w)
    assert w.inv.money == 100
    _pick(more, "Tá bom")["do"](w)
    assert w.inv.money == 100 - TIJOLO_PRICE


def test_sem_grana_ele_volta_outra_hora():
    w = World()
    w.inv.money = 20
    enc = _until_door(w)
    assert not _pick(enc.steps, "Fechou")["ok"]
    _pick(enc.steps, "Tô sem grana")["do"](w)
    assert w.antonio["etapa"] == 0 and antonio.message_label(w) == antonio.DE_NOVO


def test_save_guarda_a_conversa():
    w = World()
    antonio.send(w)
    _hours(w, 1)
    w2 = World.from_dict(w.to_dict())
    assert w2.antonio == w.antonio
    old = w.to_dict()
    del old["antonio"]                               # save de antes do Antonio: já se conheciam
    assert World.from_dict(old).antonio["etapa"] == 3
