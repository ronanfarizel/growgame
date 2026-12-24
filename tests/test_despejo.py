"""O despejo: o síndico bota o Ronnie para fora no dia 8, e o recomeço no quartinho."""
import pygame

from game import casa, contatos, demo, despejo, encounters, guia, inventario, roteiro, sindico
from game.plant import Plant
from game.world import World
from main import Game


def _dia8(w, vasos=0):
    w.roteiro = roteiro.done_state()
    w.roteiro["flags"] += ["marta0", "atrav"]
    contatos.show(w, "antonio")
    contatos.show(w, "vitin")
    w.clock.day, w.clock.minutes = despejo.DIA, 7 * 60
    w.inv.money, w.inv.tesoura, w.inv.regador = 1043.0, True, True
    w.inv.vasos = vasos
    return w


def test_leva_so_o_que_carrega():
    w = _dia8(World(), vasos=2)
    w.add_pot()
    w.inv.varal = True
    w.market.deliveries.append({"item": "super_solo", "arrive": w.abs_hour + 1})
    w.inv.seeds["prensado"] = 6
    w.inv.harvest = [{"genetic": "rapida", "grams": 30.0, "stars": 2, "emb": True}]
    inventario.slots(w)
    w.inv.despensa = {"flor_zip": 10.0, "semente:prensado": 2}
    c = despejo.conta(w)
    assert c["multa"] == 1043 and "2 vasos" in c["levou"] and "4 sementes" in c["levou"] and "20 g de flor" in c["levou"]
    assert "2 vasos" in c["perdeu"] or "1 vaso" in c["perdeu"]
    despejo.aplicar(w)
    assert "as compras a caminho" in c["perdeu"] and not w.market.deliveries
    assert w.inv.money == 0 and not w.pots and not w.inv.varal and w.inv.vasos == 2
    assert w.inv.seeds["prensado"] == 4 and w.inv.harvest_grams() == 20 and w.inv.tesoura
    assert not despejo.devido(w) and casa.lugar(w) == "quartinho"
    w2 = World.from_dict(w.to_dict())
    assert despejo.feito(w2) and casa.lugar(w2) == "quartinho"


def test_quem_nao_guardou_nada_recomeca_com_o_antonio():
    w = _dia8(World())
    w.inv.seeds = {k: 0 for k in w.inv.seeds}
    w.inv.harvest, w.inv.prensado, w.inv.prensado_lacrado, w.inv.terra = [], 0, 0, 0
    despejo.aplicar(w)
    assert w.inv.vasos == 1 and despejo.estado(w)["rachado"]
    obj = guia.atual(w)
    assert obj.id == "moral" and obj.itens == ("antonio",)
    op = contatos.options(w, "antonio")
    contatos.send(w, "antonio", next(o["key"] for o in op if o["key"] == "moral"))
    contatos.flush(w)
    assert guia.atual(w).id == "moral_espera"
    assert despejo.tick(w, w.abs_hour + 1) and w.pending_encounter == "moral"
    enc = encounters.build(w, "moral")
    w.pending_encounter = None
    enc.steps[-1]["choices"][0]["do"](w)
    assert w.inv.packed_grams() == 5 and not despejo.pode_pedir_moral(w)
    w.clock.minutes += 60
    roteiro.tick(w, w.abs_hour)
    pedido = w.market.active()[-1]
    assert pedido.buyer == "Vitin" and pedido.grams == 5
    from game.config import GENETICS, TERRA_PRICE
    assert pedido.net >= TERRA_PRICE + GENETICS["rapida"]["preco_semente"]          # dá para plantar de novo


def test_se_zerar_de_novo_o_antonio_ajuda_outra_vez():
    w = _dia8(World())
    despejo.aplicar(w)
    despejo.estado(w)["moral"] = "ok"
    w.inv.seeds = {k: 0 for k in w.inv.seeds}
    w.inv.harvest, w.inv.prensado, w.inv.prensado_lacrado, w.inv.money = [], 0, 0, 10
    assert despejo.zerado(w) and guia.atual(w).id == "moral"
    w.inv.money = 500
    assert not despejo.pode_pedir_moral(w)


def test_r_duas_vezes_guarda_o_vaso_sem_planta():
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    pot = w.pots[0]
    pot.soil, pot.plant, pot.lamp = "vegetal", Plant("rapida"), 1
    gs.player.x, gs.player.y = pot.col + 0.5, pot.row + 1.3
    n = len(w.pots)
    gs.pegar_vaso()
    gs.pegar_vaso()
    assert len(w.pots) == n and w.inv.vasos == 0                  # com planta, R de novo só desiste
    pot.plant = None
    gs.pegar_vaso()
    gs.pegar_vaso()
    assert len(w.pots) == n - 1 and w.inv.vasos == 1 and w.lampada_guardada == 1
    assert guia.atual(w).id != "por_vaso"                          # o guia não manda desfazer
    if not w.pots:
        w.por_vaso(2, 1)
        assert w.stats["vasos_guardados"] == 0 and w.pots[0].lamp == 1


def test_despejo_na_tela_troca_o_quarto(monkeypatch):
    from game import config
    from game.historia import HistoriaScene
    monkeypatch.setattr(config, "DEMO", False)
    g = Game(headless=True)
    gs = g.scenes[0]
    _dia8(gs.world)
    g.step([], 1 / 60)
    esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0)
    assert g.scenes[-1].cena == "olho"                      # o olho mágico, depois a delegacia
    g.draw()
    g.step([esc], 1 / 60)
    assert isinstance(g.scenes[-1], HistoriaScene)
    g.draw()
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0)], 1 / 60)
    assert despejo.feito(gs.world) and gs.fundo_novo == "quartinho" and gs.world.inv.money == 0
    for _ in range(5):
        g.step([], 1 / 60)
    g.draw()
    assert not isinstance(g.scenes[-1], HistoriaScene) or g.scenes[-1].overlay


def test_so_no_dia_8():
    w = _dia8(World())
    assert despejo.devido(w)
    w.clock.day += 1
    assert not despejo.devido(w)
    w.clock.day -= 2
    assert not despejo.devido(w)


def test_sindico_da_pistas_e_some_depois():
    w = _dia8(World())
    sindico.estado(w)["n"] = 3
    for dia, trecho in ((5, "protocolei"), (6, "apartamento"), (7, "acorda")):
        w.clock.day = dia
        falas = [s["text"] for s in sindico.encontro(w).steps if "text" in s]
        assert any(trecho in f for f in falas)
        assert not any(trecho in s.get("text", "") for s in sindico.encontro(w).steps)      # uma vez por dia
        assert not any("despej" in f.lower() for f in falas)                                 # pista, não aviso
    w.clock.day = despejo.DIA
    despejo.aplicar(w)
    assert not any(sindico.tick(w, w.abs_hour + h) for h in range(48))


def test_resumo_da_demo_mostra_o_que_salvou():
    w = _dia8(World(), vasos=3)
    w.stats["vasos_guardados"] = 3
    r = dict(demo.summary(w))
    assert r["No bolso"] == "$ 1.043" and "3 vasos" in r["Você salvou"] and "Rato" in demo.verdict(w)


def test_depois_do_despejo_ele_vai_de_onibus_ate_a_dona_marta():
    from game import oleo
    from game.dialogo import DialogScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = _dia8(gs.world)
    despejo.aplicar(w)
    gs.set_world(w)
    w.roteiro["falas"].clear()
    w.clock.day += 1
    w.clock.minutes = 10 * 60
    w.inv.oleo, oleo.estado(w)["pediu"] = 1, True
    gs.player.x, gs.player.y = 0.6, w.planta.porta + 0.5
    gs.pick = "marta"
    gs.act()
    for _ in range(300):
        g.step([], 1 / 30)
        if isinstance(g.scenes[-1], DialogScene):
            break
    assert isinstance(g.scenes[-1], DialogScene) and g.scenes[-1].enc.kind == "vizinha"


def test_lampada_guardada_aparece_no_inventario_e_volta_pro_vaso():
    from game import ui
    w = _dia8(World())
    w.pots.clear()
    w.add_pot()
    w.add_pot()
    a, b = w.pots
    a.lamp, b.lamp = 1, 2
    assert "lâmpada" in w.guarda_vaso(a)
    assert "lampada" in inventario.slots(w) and "lampada" in ui.visible_tool_ids(w)
    assert ui.item_nome("lampada", w) == "HPS" and ui.item_icon("lampada", w).get_width() > 0
    assert "HPS" in w.use_tool("lampada", b) and b.lamp == 1                       # troca: a LED volta pra mão
    assert "lampada_led" in inventario.slots(w) and "lampada" not in inventario.slots(w)
    assert "já tem" in w.use_tool("lampada_led", b) or b.lamp == 2
    w.guarda_vaso(b)
    c = despejo.conta(w)
    assert "2 vasos" in c["levou"] and "2 lâmpadas" in c["levou"]
    inventario.guardar_slot(w, inventario.slots(w).index("lampada"))                 # na despensa: fica pra trás
    despejo.aplicar(w)
    assert w.stats["hps_guardada"] == 0 and w.stats["led_guardada"] == 1


def test_quem_tem_lampada_guardada_nao_precisa_comprar_outra():
    from game.economy import lampadas_faltando
    w = _dia8(World())
    w.pots.clear()
    w.add_pot()
    assert lampadas_faltando(w, "lampada") == 1
    w.guarda_lampada(1)
    assert lampadas_faltando(w, "lampada") == 0


def test_a_mochila_vai_junto_no_despejo():
    w = _dia8(World())
    w.inv.seeds = {k: 0 for k in w.inv.seeds}
    w.inv.vasos, w.inv.oleo, w.inv.seeds["prensado"] = 3, 1, 4
    w.inv.mochila = {"vaso": 2, "oleo": 1}
    w.inv.despensa = {"vaso": 1, "semente:prensado": 4}
    inventario.slots(w)
    c = despejo.conta(w)
    assert "2 vasos" in c["levou"] and "o óleo da Dona Marta" in c["levou"]
    despejo.aplicar(w)
    assert w.inv.vasos == 2 and w.inv.oleo == 1 and w.inv.seeds["prensado"] == 0 and w.inv.mochila == {"vaso": 2, "oleo": 1}


def test_na_casa_nova_varal_depois_hps_depois_vaso():
    """Ronan, 22/12: o varal sobe a flor da janela, ela paga a HPS, e depois vem o segundo vaso."""
    from game.economy import buy, receive
    w = _dia8(World())
    w.stats["metas"] = [m[1] for m in guia.METAS]                  # a semana inteira feita, com HPS
    despejo.aplicar(w)
    assert guia.meta_atual(w) == (None, "Varal · $ 0 de 90", False)
    assert despejo.cartao(w) is None                               # primeiro a moral do Antonio
    despejo.estado(w)["moral"] = "ok"
    w.inv.vasos = 0
    w.add_pot()
    w.pots[0].lamp, w.pots[0].plant = 0, Plant("rapida")
    w.inv.ziplock, w.inv.money = 30, 80
    titulo, sub, como = despejo.cartao(w)
    assert "$ 90" in sub and "$ 150" in como and "$ 240" in como and despejo.cartao(w) is None
    assert guia._melhorar(w) is None                               # não manda gastar com outra coisa
    w.inv.money = 100
    assert guia._melhorar(w).itens == ("varal",)
    assert "chega" in buy(w, "varal") and w.inv.money == 10 and "caminho" in despejo.meta(w)
    w.market.deliveries.clear()
    receive(w, "varal")
    assert guia.check_metas(w) == ["Varal montado na casa nova"] and despejo.passo(w) == "hps"
    assert "$ 340" in despejo.cartao(w)[2]
    w = World.from_dict(w.to_dict())
    w.inv.money = 260
    assert guia._melhorar(w).itens == ("lampada",)
    w.instala_lampada(1)
    assert guia.check_metas(w) == ["Luz própria na casa nova"] and despejo.passo(w) == "vaso"
    assert guia._melhorar(w).itens == ("vaso", "terra")
    w.add_pot()
    assert guia.check_metas(w) == ["Dois vasos no quartinho"] and despejo.meta(w) is None
    w.pots.pop()
    assert despejo.passo(w) is None and guia.check_metas(w) == []  # degrau cumprido não volta


def test_quem_salvou_a_lampada_so_precisa_ligar():
    w = _dia8(World(), vasos=1)
    w.guarda_lampada(1)
    w.stats["vasos_guardados"] = 1
    despejo.aplicar(w)
    despejo.estado(w)["moral"] = "ok"
    w.inv.varal, w.inv.money = True, 900
    assert w.lampada_guardada and "Ligar" in despejo.meta(w) and "Ligar" in despejo.cartao(w)[1]
    assert guia._melhorar(w) is None
    w.por_vaso(*w.lugares_do_vaso()[0])
    assert "Luz própria na casa nova" in despejo.check(w)


def test_os_nomes_que_repetem_existem():
    from game import patrimonio
    todos = [m[2] for m in guia.METAS] + [m[1] for m in patrimonio.LIVRES]
    assert all(t in todos for t in despejo.REPETE)
