"""Fatura do cartão (game/divida.py), embalar (game/embalar.py) e o DarkChat com fila de digitação
(game/contatos.py)."""
import pytest

from game import contatos, divida, embalar
from game.config import GAME_MINUTES_PER_SECOND, ORDER_MIN_GRAMS, MOTOBOY_FEE
from game.economy import buy, receive
from game.world import World

HORA = 60 / GAME_MINUTES_PER_SECOND


# ---------------------------------------------------------------- dívida
def _fatura(valor=85.0):
    w = World()
    w.divida.update(fatura=valor)
    w.clock.day = 4
    divida.close(w)
    return w


@pytest.mark.comeco_real
def test_cartao_soma_e_so_vale_o_que_a_historia_liberou():
    from game.config import FIRST_POT_PRICE, TERRA_PRICE, TESOURA_PRICE
    w = World()
    divida.open_card(w, "vaso", "terra")
    m = w.inv.money
    buy(w, "vaso")
    buy(w, "terra")
    assert w.inv.money == m and w.divida["fatura"] == FIRST_POT_PRICE + TERRA_PRICE and w.divida["cartao"] == []
    divida.open_card(w, "tesoura")
    buy(w, "tesoura")
    assert w.divida["fatura"] == FIRST_POT_PRICE + TERRA_PRICE + TESOURA_PRICE == 85


def test_carta_fecha_e_cartao_some():
    w = _fatura()
    assert divida.ativa(w) and w.divida["valor"] == 85
    divida.open_card(w, "vaso")                         # depois da carta o cartão não volta
    assert not divida.on_card(w, "vaso")


def test_sobe_10_por_cento_composto_na_virada():
    w = _fatura(100.0)
    assert divida.tick(w, 4 * 24 + 10) == []            # não é virada
    assert divida.tick(w, 4 * 24 + 6) == []             # o dia em que fechou não conta
    divida.tick(w, 5 * 24 + 6)
    divida.tick(w, 6 * 24 + 6)
    assert w.divida["valor"] == 121.0 and divida.amanha(w) == 133.1


def test_pagar_em_partes_e_quitar_fecha_o_assunto():
    w = _fatura(100.0)
    w.inv.money = 60
    assert "Faltam $ 40" in divida.pay(w)
    assert w.inv.money == 0 and divida.ativa(w)
    assert divida.pay(w) == "Sem dinheiro para pagar."
    w.inv.money = 100
    assert "quitada" in divida.pay(w) and w.inv.money == 60 and w.divida["paga"]
    assert divida.tick(w, 9 * 24 + 6) == [] and divida.pay(w) == "Não tem fatura para pagar."


def test_fatura_zerada_ja_nasce_paga():
    w = _fatura(0.0)
    assert w.divida["paga"] and not divida.ativa(w)


# ---------------------------------------------------------------- embalar
def test_1_bud_1_grama_1_zip_lock():
    w = World()
    w.inv.harvest = [{"genetic": "prensado", "grams": 3.0, "stars": 2}]
    w.inv.ziplock = 10
    assert embalar.can_pack(w)[0]
    embalar.pack_one(w)
    assert w.inv.ziplock == 9 and w.inv.loose_grams() == 2 and w.inv.packed_grams() == 1
    embalar.pack_all(w)
    assert w.inv.ziplock == 7 and w.inv.loose_grams() == 0 and w.inv.packed_grams() == 3
    assert not embalar.can_pack(w)[0] and w.stats["embalou_g"] == 3


def test_sem_zip_lock_nao_embala_e_comeca_pelo_pior():
    w = World()
    w.inv.harvest = [{"genetic": "rapida", "grams": 2.0, "stars": 3},
                     {"genetic": "rapida", "grams": 2.0, "stars": 2}]
    w.inv.ziplock = 0
    assert not embalar.can_pack(w)[0]
    w.inv.ziplock = 1
    embalar.pack_one(w)
    emb = [h for h in w.inv.harvest if h.get("emb")]
    assert len(emb) == 1 and emb[0]["stars"] == 2


def test_atravessador_compra_a_granel_e_embalado():
    from game.economy import sell
    w = World()
    w.inv.harvest = [{"genetic": "rapida", "grams": 2.0, "stars": 2},
                     {"genetic": "rapida", "grams": 2.0, "stars": 2, "emb": True}]
    m = w.inv.money
    sell(w)
    assert not w.inv.harvest and w.inv.money == m + 4 * 10


def test_tela_de_embalar_desenha_e_embala_no_e():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.inv.harvest = [{"genetic": "prensado", "grams": 2.0, "stars": 2}]
    w.inv.ziplock = 5
    g.push(embalar.EmbalarScene(g, gs))
    g.draw()
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)], 1 / 60)
    for _ in range(30):
        g.step([], 1 / 60)
    g.draw()
    assert w.inv.packed_grams() == 1


# ---------------------------------------------------------------- contatos
def test_fila_chega_uma_mensagem_por_vez():
    w = World()
    contatos.show(w, "vitin")
    contatos.ele(w, "vitin", "oi", ["show", "antonio"], "segunda")
    assert contatos.typing(w, "vitin") and contatos.options(w, "vitin") == []
    assert contatos.unread(w, "vitin") == 2
    contatos.pop(w, "vitin")
    assert len(contatos.get(w, "vitin")["chat"]) == 1 and contatos.get(w, "antonio")["on"]
    contatos.pop(w, "vitin")
    assert not contatos.typing(w, "vitin")


def test_atravessador_contador_uma_vez_por_dia():
    from game import atravessador, roteiro
    w = World()
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2}]
    assert atravessador.contador(w) == ("0/1", True)
    msg = atravessador.chamar(w)
    assert atravessador.contador(w) == ("1/1", False) and "1 hora" in msg.lower() or "chega" in msg.lower()
    assert atravessador.chamar(w) != msg                # já chamou hoje
    for _ in range(2):
        w.update(HORA)
    assert w.pending_encounter == "atravessador" or roteiro.livre(w)


def test_pedido_minimo_e_taxa_descontada():
    assert ORDER_MIN_GRAMS == 5 and MOTOBOY_FEE == 30


def test_minijogo_de_embalar_com_o_mouse():
    """Saquinho na balança, pedaços até 1,0 g (passar e tirar um), zíper, caixa: embala 1 g."""
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    from main import Game
    from game.config import WORLD_W, WORLD_H
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.inv.harvest = [{"genetic": "prensado", "grams": 3.0, "stars": 2}]
    w.inv.ziplock = 5
    cena = embalar.EmbalarScene(g, gs)
    g.push(cena)
    ww, wh = g.window.get_size()

    def tela(p):
        return int(p[0] * ww / WORLD_W) + 1, int(p[1] * wh / WORLD_H) + 1

    def arrasta(a, b, passos=4):
        evs = [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=tela(a))]
        for k in range(1, passos + 1):
            p = (a[0] + (b[0] - a[0]) * k / passos, a[1] + (b[1] - a[1]) * k / passos)
            evs.append(pygame.event.Event(pygame.MOUSEMOTION, pos=tela(p), rel=(0, 0), buttons=(1, 0, 0)))
        evs.append(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=tela(b)))
        g.step(evs, 1 / 60)

    arrasta(cena.PILHA, cena.BALANCA)
    assert cena.fase == "encher" and cena.peso() == 0
    # passa do ponto de propósito: o maior pedaço até estourar
    while cena.peso() <= embalar.META:
        i = max(range(len(cena.pote)), key=lambda k: cena.pote[k])
        arrasta(cena._pote_pos(i), cena.SACO)
    assert cena.peso() > embalar.META and cena.fase == "encher"
    while cena.peso() > embalar.META:                      # tira de volta pro pote
        arrasta(cena._saco_pos(len(cena.saco) - 1), cena.POTE)
    while cena.peso() < embalar.META:
        falta = embalar.META - cena.peso()
        i = max((k for k in range(len(cena.pote)) if cena.pote[k] <= falta), key=lambda k: cena.pote[k])
        arrasta(cena._pote_pos(i), cena.SACO)
    assert cena.peso() == embalar.META and cena.fase == "fechar"
    a, b, y = cena._boca()
    arrasta((a, y), (b + 10, y), passos=8)
    assert cena.fase == "pronto"
    arrasta(cena.SACO, cena.CAIXA)
    g.draw()
    assert w.inv.packed_grams() == 1 and w.inv.ziplock == 4 and cena.fase == "pegar"
    assert cena.tirou is False and w.stats.get("embalar_recorde") is not None
