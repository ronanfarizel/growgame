import random

from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import orders
from game.clock import Clock
from game.config import (MOTOBOY_FEE, SHOP_DELIVERY_HOURS, ZIPLOCK_PACK, REP_START, REP_DELIVERED, REP_FAILED,
                         ATRAVESSADOR, ORDER_MIN_GRAMS)
from game.economy import buy, sell, lot_value, gram_price
import pytest
from game.orders import Order, answer, slots, tick, dispatch_now, cancel
from game.world import World


def _world(grams=30.0, stars=2, ziplock=5, money=200.0, emb=True):
    """Dia 1, 08:00, com flor embalada na gaveta (o cliente só compra embalado)."""
    w = World()
    w.clock = Clock(day=1, minutes=8 * 60)
    w.inv.harvest = [{"genetic": "rapida", "grams": grams, "stars": stars, **({"emb": True} if emb else {})}] \
        if grams else []
    w.inv.ziplock, w.inv.money = ziplock, money
    return w


def _order(w, grams=10, min_stars=1, genetic=None, deliver_in=20):
    now = w.abs_hour
    o = Order(id=w.market.next_id, buyer="Teste", grams=grams, min_stars=min_stars, genetic=genetic, price_g=6.0,
              created=now, answer_by=now + 4, deliver_by=now + deliver_in)
    w.market.next_id += 1
    w.market.orders.append(o)
    return o


def _pass_hours(w, n):
    msgs = []
    for _ in range(n):
        w.update(HORA, speed=1)
        msgs += w.events
        w.events.clear()
    return msgs


def test_pronta_entrega_despacha_e_comprador_paga_depois():
    w = _world()
    o = _order(w)
    msg = answer(w, o.id, "agora")
    assert "O Antonio saiu" in msg and o.status == "a_caminho"
    assert w.inv.harvest_grams() == 20 and w.inv.ziplock == 5 and w.inv.money == 200   # nada adiantado
    msgs = _pass_hours(w, 1)
    assert o.status == "entregue" and any("pagou" in m for m in msgs)
    assert w.inv.money == 200 + o.total - MOTOBOY_FEE                                    # a corrida sai do pagamento
    assert w.market.rep == REP_START + REP_DELIVERED


def test_pronta_entrega_explica_o_que_falta():
    w = _world(grams=5)
    assert "falta embalado (5/10 g)" in answer(w, _order(w).id, "agora")
    w = _world(emb=False)                                  # a granel não serve: tem que embalar
    assert "falta embalado (0/10 g)" in answer(w, _order(w).id, "agora")
    w = _world(money=0)                                    # sem dinheiro dá: a corrida sai do pagamento
    assert "O Antonio saiu" in answer(w, _order(w).id, "agora")
    w = _world(stars=1)
    assert "falta embalado" in answer(w, _order(w, min_stars=2).id, "agora")


def test_horario_marcado_motoboy_passa_na_hora():
    w = _world()                                  # dia 1, 08:00
    o = _order(w)
    opts = slots(o, w.abs_hour)
    assert [label for label, _ in opts][:2] == ["hoje à tarde (15h)", "hoje à noite (20h)"]
    assert "Combinado" in answer(w, o.id, opts[0][1])
    _pass_hours(w, 6)                             # 14:00: ainda não saiu
    assert o.status == "aceito" and w.inv.harvest_grams() == 30
    _pass_hours(w, 1)                             # 15:00: motoboy passa
    assert o.status == "a_caminho"


def test_horario_fora_do_prazo_nao_aparece():
    w = _world()
    o = _order(w, deliver_in=10)                  # até 18h
    assert [h % 24 for _, h in slots(o, w.abs_hour)] == [15]


def test_furar_tira_reputacao():
    w = _world()
    o = _order(w)
    answer(w, o.id, slots(o, w.abs_hour)[0][1])
    w.inv.harvest.clear()                         # vendeu para outro antes
    msgs = _pass_hours(w, 7)
    assert o.status == "furou" and any("Furou" in m for m in msgs)
    assert w.market.rep == REP_START + REP_FAILED


def test_despachar_antes_e_cancelar():
    w = _world()
    o = _order(w)
    answer(w, o.id, slots(o, w.abs_hour)[0][1])
    assert "O Antonio saiu" in dispatch_now(w, o.id)
    w2 = _world()
    o2 = _order(w2)
    answer(w2, o2.id, slots(o2, w2.abs_hour)[0][1])
    assert "Desmarcou" in cancel(w2, o2.id) and w2.market.rep == REP_START + REP_FAILED


def test_sem_resposta_comprador_desiste():
    w = _world()
    o = _order(w)
    _pass_hours(w, 4)
    assert o.status == "expirou"


def test_recusar():
    w = _world()
    o = _order(w)
    assert "Recusou" in answer(w, o.id, "recusar") and o.status == "recusado"
    assert w.market.rep == REP_START


def test_gasta_primeiro_o_lote_pior_que_serve():
    w = _world(grams=0)
    w.inv.harvest = [{"genetic": "rapida", "grams": 8.0, "stars": 3, "emb": True},
                     {"genetic": "lenta", "grams": 8.0, "stars": 1, "emb": True},
                     {"genetic": "rapida", "grams": 8.0, "stars": 2, "emb": True}]
    o = _order(w, grams=10, min_stars=2)
    answer(w, o.id, "agora")
    left = {(h["stars"], h["grams"]) for h in w.inv.harvest}
    assert left == {(3, 6.0), (1, 8.0)}


def test_calor_alto_pode_rodar_na_blitz():
    w = _world(grams=200, ziplock=50, money=1000)
    w.market.heat = 100
    seized = 0
    for _ in range(20):
        o = _order(w)
        orders.dispatch(w, o, random.Random(len(w.market.orders)))
        seized += o.status == "rodou"
        w.market.heat = 100
    assert 0 < seized < 20


def test_pedidos_chegam_com_o_tempo():
    w = _world()
    orders.toggle_ad(w, "rapida", 2)                # anunciado na Vitrine
    msgs = _pass_hours(w, 48)
    assert any("Mensagem nova" in m for m in msgs)
    assert all(o.status != "novo" or o.answer_by > w.abs_hour for o in w.market.orders)


def test_sem_anuncio_ninguem_pede():
    w = _world()
    msgs = _pass_hours(w, 48)
    assert not any("Mensagem nova" in m for m in msgs) and not w.market.orders


def test_pedido_e_do_que_esta_anunciado():
    w = _world()
    w.inv.harvest.append({"genetic": "lenta", "grams": 12.0, "stars": 3, "emb": True})
    orders.toggle_ad(w, "lenta", 3)
    novos = {}
    for _ in range(96):                             # pedido sem resposta some em 1 dia: olha hora a hora
        _pass_hours(w, 1)
        novos.update({o.id: o for o in w.market.orders})
    novos = list(novos.values())
    assert novos and all(o.genetic == "lenta" and o.min_stars == 3 and ORDER_MIN_GRAMS <= o.grams <= 12
                         for o in novos)


def test_vitrine_so_depois_de_colher():
    w = _world()
    w.stats["colheitas"] = 0
    assert not orders.vitrine_open(w)
    w.stats["colheitas"] = 1
    assert orders.vitrine_open(w)
    from game import roteiro                                 # na história só no dia 3: antes confundia com o Atravessador
    w.roteiro = roteiro.new_state()
    assert not orders.vitrine_open(w)
    roteiro.flag(w, "demissao")
    assert orders.vitrine_open(w)


def test_loja_entrega_em_4_horas_e_o_antonio_bate():
    w = _world()
    msg = buy(w, "ziplock")
    assert "chega às 12:00" in msg and w.inv.ziplock == 5
    _pass_hours(w, SHOP_DELIVERY_HOURS - 1)
    assert w.inv.ziplock == 5
    w.update(HORA, speed=1)
    assert w.inv.ziplock == 5 + ZIPLOCK_PACK and w.pending_encounter == "entrega"


def test_loja_nao_entrega_de_madrugada():
    from game.economy import delivery_hour
    assert delivery_hour(1 * 24 + 22) == 2 * 24 + 8          # comprou 22h: chega às 8h
    assert delivery_hour(1 * 24 + 2) == 1 * 24 + 8


def test_lampada_e_tesoura_a_caminho_nao_compram_de_novo():
    w = _world(money=1000)
    buy(w, "lampada")
    buy(w, "tesoura")
    assert buy(w, "lampada") == "Indisponível." and buy(w, "tesoura") == "Indisponível."
    _pass_hours(w, SHOP_DELIVERY_HOURS)
    assert w.lamp_level == 1 and w.inv.tesoura


def test_atravessador_paga_um_terco():
    w = _world()
    expected = lot_value(w.inv.harvest[0], w.clock.day) * ATRAVESSADOR
    assert ATRAVESSADOR == pytest.approx(1 / 3)
    assert round(gram_price("prensado", 2) * ATRAVESSADOR, 2) == 10          # verde: $ 10 a grama (roteiro do dia 2)
    money = w.inv.money
    assert "Atravessador" in sell(w)
    assert abs(w.inv.money - money - expected) < 0.01


def test_save_guarda_pedidos_e_entregas(tmp_path):
    from game.save import save, load
    w = _world()
    o = _order(w)
    answer(w, o.id, slots(o, w.abs_hour)[0][1])
    buy(w, "terra")
    w.market.heat = 33
    w2 = load(save(w, tmp_path / "s.json"))
    assert w2.market.get(o.id).status == "aceito" and w2.market.deliveries == w.market.deliveries
    assert w2.market.heat == 33 and w2.inv.ziplock == w.inv.ziplock


def test_comeco_poucos_pedidos_e_pequenos():
    from game.orders import Market, order_chance, new_order
    novato, famoso = Market(), Market(rep=90)
    assert novato.rep == REP_START
    assert order_chance(novato) < order_chance(famoso) / 2
    assert order_chance(novato, 10) > 2 * order_chance(novato)        # embalado anunciado chama pedido
    rnd = random.Random(1)
    assert all(ORDER_MIN_GRAMS <= new_order(novato, 30, rnd).grams <= 10 for _ in range(50))


def test_conversa_no_papo():
    w = _world()
    o = _order(w)
    assert [who for _, who, _ in o.chat] == ["ele"] and o.unread == 1        # pedido, preço e prazo juntos
    assert "$" in o.chat[0][2]
    answer(w, o.id, "agora")
    _pass_hours(w, 1)
    whos = [who for _, who, _ in o.chat]
    assert whos[1] == "eu" and "info" in whos and "Valeu" in o.chat[-2][2]
    d = w.market.to_dict()
    for od in d["orders"]:                        # save antigo, sem conversa: o comprador puxa assunto de novo
        od.pop("chat"), od.pop("read")
    from game.orders import Market
    assert len(Market.from_dict(d).orders[0].chat) == 1


def test_chance_de_aceitar_cor_abaixo():
    w = _world(stars=2)
    w.market.rep = 0
    o = _order(w, min_stars=3, deliver_in=30)
    arrive = w.abs_hour + 2
    assert orders.accept_chance(w.market, o, 2, arrive) == 0.55
    assert orders.accept_chance(w.market, o, 1, arrive) == 0.20
    w.market.rep = 100
    assert abs(orders.accept_chance(w.market, o, 2, arrive) - 0.75) < 1e-9
    assert abs(orders.accept_chance(w.market, o, 2, o.deliver_by - 1) - 0.85) < 1e-9   # na pressa
    o4 = _order(w, min_stars=4)
    assert orders.accept_chance(w.market, o4, 1, arrive) == 0.25                       # 5% + 20%
    w.market.rep = 0
    assert orders.accept_chance(w.market, o4, 1, arrive) == 0.05


def test_mandar_mesmo_assim_aceito_paga_pela_cor_que_veio():
    w = _world(grams=30.0, stars=2)
    o = _order(w, grams=10, min_stars=3)
    assert orders.lower_offer(w, o)[0] == 2
    assert "falta embalado" in answer(w, o.id, "agora")
    answer(w, o.id, "inferior")
    assert o.status == "a_caminho" and o.sent_tier == 2 and w.inv.harvest_grams() == 20.0
    o.min_stars = 3
    import game.orders as om
    old = om.LOWER_ACCEPT_BASE
    om.LOWER_ACCEPT_BASE = {1: 2.0, 2: 2.0, 3: 2.0}     # força aceitar
    try:
        money, rep = w.inv.money, w.market.rep
        _pass_hours(w, 4)
    finally:
        om.LOWER_ACCEPT_BASE = old
    from game.economy import gram_price
    assert o.status == "entregue"
    assert abs(w.inv.money - money - (10 * gram_price(None, 2) - MOTOBOY_FEE)) < 0.01 and w.market.rep == rep


def test_mandar_mesmo_assim_recusado_volta_a_mercadoria():
    w = _world(grams=30.0, stars=1)
    o = _order(w, grams=10, min_stars=2)
    answer(w, o.id, "inferior")
    import game.orders as om
    old_base, old_min = om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN
    om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN = {1: -5.0}, -5.0       # força recusar
    om.LOWER_ACCEPT_REP = 0.0
    try:
        rep = w.market.rep
        _pass_hours(w, 4)
    finally:
        om.LOWER_ACCEPT_BASE, om.LOWER_ACCEPT_MIN, om.LOWER_ACCEPT_REP = old_base, old_min, 0.20
    assert o.status == "devolveu" and w.inv.harvest_grams() == 30.0
    assert w.market.rep == max(0, rep + REP_FAILED)


def test_sem_estoque_nenhum_nao_oferece_mandar_mesmo_assim():
    w = _world(grams=5.0, stars=1)
    o = _order(w, grams=10, min_stars=2)
    assert orders.lower_offer(w, o) is None
    assert "Não dá" in answer(w, o.id, "inferior")


def test_pedidos_em_levas_do_dia_4_em_diante():
    from game.config import LEVA_DIA, LEVA_HORAS, ORDER_HOURS
    assert [orders._sorteios((LEVA_DIA - 1) * 24 + h) for h in (9, 11, 20)] == [1, 1, 1]
    dia = [orders._sorteios(LEVA_DIA * 24 + h) for h in range(24)]
    assert {h for h, n in enumerate(dia) if n} == set(LEVA_HORAS)
    assert sum(dia) == LEVA_HORAS[-1] - ORDER_HOURS[0] + 1            # as mesmas chances do dia, só que juntas
