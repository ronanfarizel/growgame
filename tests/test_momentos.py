"""Momentos opcionais, passagem das horas e o ritmo dos dias 4 a 7 (game/momentos.py, guia._sacola)."""
import pygame
import pytest

from game import contatos, encounters, guia, momentos, pixfont, roteiro, ui
from game.economy import buy, delivery_hour, shop_items
from game.plant import Plant
from game.world import World


def _livre(dia=5, hora=8, money=500.0) -> World:
    w = World()
    w.roteiro = roteiro.done_state()
    w.roteiro["flags"].append("atrav")
    w.clock.day, w.clock.minutes = dia, hora * 60
    w.inv.money = money
    return w


def _abre(w, mid):
    m = momentos.POR_ID[mid]
    w.clock.day, w.clock.minutes = m.dia, m.horas[0] * 60
    momentos.tick(w, w.abs_hour)
    contatos.flush(w)
    assert momentos.estado(w).get(mid) == "aberto"
    return m


def test_momento_abre_na_hora_e_some_quando_o_dia_vira():
    w = _livre(1, 11)
    momentos.tick(w, w.abs_hour)
    assert not momentos.abertos(w)
    _abre(w, "vitin_sab")
    assert guia.opcional(w).itens == ("vitin",)
    momentos.tick(w, 2 * 24 + 7)
    assert momentos.estado(w)["vitin_sab"] == "passou" and momentos.escolha(w, "vitin_sab") is None


def test_nada_abre_antes_de_conhecer_o_atravessador():
    w = _livre(1, 13)
    w.roteiro["flags"].remove("atrav")
    momentos.tick(w, w.abs_hour)
    assert not momentos.abertos(w) and guia.opcional(w) is None


@pytest.mark.parametrize("m", [m for m in momentos.MOMENTOS if m.tipo == "chat"], ids=lambda m: m.id)
def test_toda_resposta_do_chat_funciona_e_cabe(m):
    for r in m.respostas:
        w = _livre()
        w.stats["momentos"] = {"caixa": "guardo"} if m.id == "caixa_fim" else {}
        w.stats["tarefas"] = ["cafe"]
        from game.plant import Plant
        w.pots or w.add_pot()
        w.pots[0].plant = Plant("rapida")
        _abre(w, m.id)
        op = next(o for o in contatos.options(w, m.quem) if o["key"].endswith(f":{r.key}"))
        assert op["label"] == r.texto and len(op["curto"]) <= 20          # o botão mostra só o resumo
        contatos.send(w, m.quem, op["key"])
        contatos.flush(w)
        assert momentos.escolha(w, m.id) == r.key and m not in momentos.abertos(w)
        assert [t for _, q, t in contatos.get(w, m.quem)["chat"] if q == "eu"] == [r.texto]


def test_o_vitin_lembra_do_que_voce_respondeu():
    w = _livre()
    w.stats["momentos"] = {"vitin_sab": "devo"}
    _abre(w, "vitin_seg")
    assert any("me devendo" in t for _, _, t in contatos.get(w, "vitin")["chat"])


def test_efeitos_pequenos_e_so_o_que_mudou_aparece():
    w = _livre()
    w.market.heat = 5
    assert momentos._efeito(w, calor=-12) == "Movimento -5" and w.market.heat == 0
    assert momentos._efeito(w, calor=-12) == ""
    _abre(w, "caixa")
    antes = w.inv.money
    momentos.responder(w, "atravessador", "m:caixa:guardo")
    assert w.inv.money == antes + momentos.CAIXA_PAGA and w.market.heat == momentos.CAIXA_CALOR


@pytest.mark.parametrize("mid", ["gato", "bolo", "acucar"])
def test_porta(mid):
    for i in range(2):
        w = _livre()
        w.stats["momentos"] = {"gato": "carinho", "caixa": "nao"} if mid == "bolo" else {}
        w.stats["tarefas"] = ["cafe"]
        _abre(w, mid)
        assert guia.opcional(w).alvo == "porta" and momentos.abrir_porta(w)
        w.pending_encounter = None
        enc = encounters.build(w, mid)
        assert enc.steps[-1]["choices"][i]["do"](w)
        assert momentos.escolha(w, mid) and not momentos.abrir_porta(w)


def test_ligar_pro_banco_nao_mexe_nos_juros():
    from game import divida
    w = _livre(4, 9)
    w.divida.update(fatura=85.0, valor=85.0, fechou=4)
    _abre(w, "banco")
    minuto = w.clock.minutes
    assert momentos.chorar(w) and w.divida["valor"] == 80 and w.clock.minutes - minuto == pytest.approx(40, abs=1)
    assert divida.amanha(w) == 88 and not momentos.chorar(w)


def test_janela_tem_um_pensamento_por_parte_do_dia():
    w = _livre(6, 13)
    w.stats["quarto"] = {"lixo": ["latas", "pizza", "roupa"], "mao": None}      # já arrumou: só a janela
    assert guia.opcional(w) is None                                               # olhar a janela não é missão (Ronan, 22/12)
    assert momentos.olhar_janela(w) == [momentos.VISTAS[(6, "tarde")]]
    assert momentos.olhar_janela(w) is None
    w.clock.minutes = 19 * 60
    assert momentos.olhar_janela(w) == [momentos.VISTAS[(6, "noite")]]


def test_estado_dos_momentos_vai_no_save():
    w = _livre()
    _abre(w, "vitin_dom")
    momentos.olhar_janela(w)
    w2 = World.from_dict(w.to_dict())
    assert momentos.abertos(w2) == momentos.abertos(w) and w2.stats["vistas"] == w.stats["vistas"]


def test_nenhum_texto_fala_a_cor_da_flor():
    textos = [t for m in momentos.MOMENTOS for r in m.respostas for t in (r.curto, r.texto, *r.volta)]
    textos += list(momentos.VISTAS.values())
    for t in textos:
        assert not any(c in t.lower().split() for c in ("verde", "azul", "roxa", "dourada", "vermelha"))


def test_luz_do_quarto_anda_sem_degrau():
    antes = momentos.luz(0)
    for m in range(1, 1441):
        cor, forca, noite = momentos.luz(m)
        assert abs(forca - antes[1]) <= 2 and abs(noite - antes[2]) < 0.03 and all(0 <= c <= 255 for c in cor)
        antes = (cor, forca, noite)
    assert momentos.luz(12 * 60)[1:] == (0, 0.0) and momentos.luz(23 * 60)[2] == 1.0


def _vasos_vazios(w, n):
    while len(w.pots) < n:
        w.add_pot()
    for p in w.pots:
        p.soil, p.plant = None, None
    w.inv.terra = w.inv.prensado = 0
    w.inv.seeds = {}
    w.inv.ziplock = 0


def test_sacola_compra_tudo_numa_ida():
    w = _livre(money=300)
    _vasos_vazios(w, 2)
    obj = guia.atual(w)
    assert obj.app == "loja" and obj.itens.count("terra") == 2 and obj.itens.count("semente:rapida") == 2
    assert "2x terra" in obj.texto and "2x semente" in obj.texto
    n = 0
    while guia.atual(w).app == "loja" and n < 12:                    # comprando um por um, como no PC
        ida = guia.atual(w).itens[0]
        assert ida in ("terra", "semente:rapida") or n >= 4
        assert buy(w, ida).startswith("Comprou")
        n += 1
    assert n >= 4 and {d["arrive"] for d in w.market.deliveries} == {delivery_hour(w.abs_hour)}


def test_sacola_nao_passa_do_dinheiro():
    w = _livre(money=80)
    _vasos_vazios(w, 3)
    preco = {i["id"]: i["preco"] for i in shop_items(w)}
    obj = guia.atual(w)
    assert obj.app == "loja" and sum(preco[i] for i in obj.itens) <= 80


def test_antonio_conversa_uma_vez_por_dia():
    from game.antonio import so_deixa
    w = _livre()
    w.pots[0].soil, w.pots[0].plant = "vegetal", Plant("rapida")
    w.inv.terra = 0
    w.entregue = ["terra vegetal", "terra vegetal"]
    enc = encounters.build(w, "entrega")
    assert "2x terra vegetal" in enc.steps[1]["text"] and so_deixa(w)
    w.clock.day += 1
    assert not so_deixa(w)


def test_quem_pegou_a_mao_embala_cinco_por_vez():
    from game import embalar
    w = _livre()
    assert embalar.lote(w) == 1
    w.stats["embalou_g"] = embalar.MAO_BOA
    assert embalar.lote(w) == embalar.LOTE


def test_na_porta_nao_da_pra_vender_o_que_ja_e_de_cliente():
    import random
    from test_feira import _order, _world
    w = _world(grams=8)
    o = _order(w)
    o.grams = 5
    livre = lambda: encounters.door_buyer(w, random.Random(3)).steps[-1]["choices"][0]
    assert livre()["ok"]
    o.status = "aceito"
    assert not livre()["ok"] and livre()["why"] == "já é de cliente"


def test_bairro_quente_o_guia_sugere_marcar_pra_depois():
    from test_feira import _order
    w = _livre()
    _order(w)
    assert "quente" not in guia.atual(w).texto
    w.market.heat = 65
    assert "marque pra depois" in guia.atual(w).texto
    import random
    from game import orders
    for i in range(20):                                      # e sempre tem um horário de amanhã pra marcar
        o = orders.new_order(w.market, 5 * 24 + 19, random.Random(i))
        assert any(h // 24 == 6 for _, h in orders.slots(o, 5 * 24 + 19))


@pytest.mark.parametrize("escala", [1, 2])
def test_cartao_do_guia_com_opcional_cabe(escala, monkeypatch):
    monkeypatch.setattr(ui, "TEXTO", escala)
    gw = ui.GUIA_W if escala == 1 else 300
    for m in momentos.MOMENTOS:
        linhas = ui.wrap_px(m.convite[0].upper() + m.convite[1:], (gw - 20) // escala)
        assert len(linhas) <= 3 and all(pixfont.width(ln) * escala <= gw - 16 for ln in linhas)
    surf = pygame.Surface((640, 360))
    ui.draw_guia(surf, guia.Objetivo("x", "Texto", espera=True), None, 0, 9, 0.0, 0.0, 0, momentos.MOMENTOS[4].convite)


def test_a_porta_nao_leva_o_lote_do_pedido_marcado():
    import random
    from test_feira import _order, _world
    w = _world(grams=5)                                       # o lote mais barato é o do pedido
    o = _order(w)
    o.grams, o.status, o.slot = 5, "aceito", 200
    w.inv.harvest.append({"genetic": "lenta", "grams": 6.0, "stars": 4, "emb": True})
    venda = encounters.door_buyer(w, random.Random(3)).steps[-1]["choices"][0]
    assert venda["ok"]
    venda["do"](w)
    from game import orders
    assert orders.stock_for(w, o) >= 5


def test_o_gato_fala_primeiro_e_a_dona_marta_entra_depois():
    """Quem está na porta é o gato; a Dona Marta pega ele e assume a conversa (Ronan, 22/12)."""
    from game.dialogo import DialogScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    d = DialogScene(g, gs, encounters.build(gs.world, "gato"))
    vistos = []
    while "choices" not in d.step:
        if d.step["who"] == "npc":
            vistos.append((d.nome, d.pose["npc"]))
        d.t += 1
        d.next_step()
    assert vistos[:3] == [("Gato", "neutro"), ("Gato", "pego"), ("Dona Marta", "neutro")]
    assert any(st.get("text") == "Eai, gato." for st in d.steps) and vistos[-1][0] == "Dona Marta"
    d.draw(g.world_surf if hasattr(g, "world_surf") else None, __import__("pygame").Surface((640, 360)))
