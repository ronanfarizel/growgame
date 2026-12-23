"""Inventário de 9 slots, despensa e as visitas do síndico."""
import pygame

from game import encounters, guia, inventario, momentos, roteiro, sindico, ui
from game.world import World


def _flor(w, g, stars=2):
    w.inv.harvest.append({"genetic": "rapida", "grams": float(g), "stars": stars})


def test_flor_ocupa_um_slot_a_cada_20():
    w = World()
    _flor(w, 55)
    ids = ui.barra(w)
    assert len(ids) == 9 and ids.count("flor") == 3
    assert sorted(inventario.no_slot(w, i) for i, k in enumerate(w.inv.slots) if k == "flor") == [15, 20, 20]


def test_transborda_para_a_despensa_e_nada_se_perde():
    w = World()
    _flor(w, 300)
    n = ui.barra(w).count("flor")
    assert inventario.carregado(w, "flor") == 20 * n and inventario.guardado(w, "flor") == 300 - 20 * n
    w.inv.seeds["rapida"] = 1                                 # item novo tem vez: a flor cede um slot
    assert "semente:rapida" in ui.barra(w) and ui.barra(w).count("flor") <= n
    assert inventario.carregado(w, "flor") + inventario.guardado(w, "flor") == 300
    avisos = len(w.events)
    ui.barra(w)
    assert len(w.events) == avisos                            # avisa uma vez só


def test_guardar_e_pegar_e_o_save_lembra():
    w = World()
    _flor(w, 30)
    i = ui.barra(w).index("flor") - 1
    n = inventario.no_slot(w, i)
    assert inventario.guardar_slot(w, i) == "flor" and inventario.guardado(w, "flor") == n
    w2 = World.from_dict(w.to_dict())
    assert inventario.guardado(w2, "flor") == n and ui.barra(w2) == ui.barra(w)
    while inventario.guardado(w2, "flor"):                    # completa a pilha aberta e depois abre outra
        assert inventario.pegar(w2, "flor")
    assert inventario.carregado(w2, "flor") == 30
    w2.inv.harvest.clear()                                    # vendeu tudo: os slots esvaziam
    assert "flor" not in ui.barra(w2)


def test_guia_manda_buscar_na_despensa():
    w = World()
    i = ui.barra(w).index("terra") - 1
    assert guia.atual(w).id == "terra"
    inventario.guardar_slot(w, i)
    assert guia.atual(w).id == "despensa" and "terra" in guia.atual(w).texto


def test_tela_da_despensa_passa_dos_dois_lados():
    from game.despensa import DespensaScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    s = DespensaScene(g, gs)
    g.push(s)
    s.cur = 18 + ui.barra(gs.world).index("terra")
    s.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e))
    assert inventario.guardado(gs.world, "terra") == 1 and s.item(0) == "terra"
    g.draw()
    x, y = s.rect(0).center
    s.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x * 2, y * 2)))
    assert inventario.carregado(gs.world, "terra") == 1


def test_sindico_vem_mais_com_movimento_e_deixa_bilhete():
    def visitas(heat):
        w = World()
        w.clock.day = 8
        n = 0
        for h in range(8 * 24 + 8, 11 * 24):
            w.market.heat = heat
            n += any(b in sindico.tick(w, h) for b in sindico.BATIDAS)
        return n, w
    calmo, _ = visitas(0)
    cheio, w = visitas(60)
    assert cheio > calmo >= 2 and w.stats["sindico"]["bilhetes"] > 0


def test_todas_as_visitas_do_sindico_funcionam():
    w = World()
    for i in range(13):
        w.inv.money = 100
        w.market.heat = 50
        sindico.estado(w)["ate"] = w.abs_hour + 2
        assert momentos.na_porta(w).id == "sindico" and momentos.abrir_porta(w)
        w.pending_encounter = None
        enc = encounters.build(w, "sindico")
        ops = enc.steps[-1]["choices"]
        assert ops[i % 2]["ok"] and ops[i % 2]["do"](w)
        assert not sindico.na_porta(w)


def test_sem_cheiro_no_jogo():
    """Decisão do Ronan (21/12): o jogo não fala em cheiro."""
    from pathlib import Path
    for p in Path("game").glob("*.py"):
        assert "cheir" not in p.read_text(encoding="utf-8").lower(), p


def test_janela_fechada_tira_o_sol_e_solta_o_vaso():
    from game.config import ESCURO_TILES
    from game.plant import Plant
    w = World()
    p = w.pots[0]
    p.soil, p.soil_cycles, p.plant = "vegetal", 1, Plant("rapida", water=0.8)
    w.inv.vasos = 1
    assert not w.no_escuro(p) and not set(ESCURO_TILES) & set(w.lugares_do_vaso())
    w.mexe_janela()
    assert set(ESCURO_TILES) <= set(w.lugares_do_vaso())              # fechada: qualquer canto
    assert w.no_escuro(p) and guia.atual(w).id == "abrir_janela"
    p.lamp = 1
    assert not w.no_escuro(p) and guia.atual(w).id != "abrir_janela"  # com lâmpada, tanto faz
    w.mexe_janela()
    assert set(ESCURO_TILES) <= set(w.lugares_do_vaso(p)) and w.muda_vaso(p, *ESCURO_TILES[0]) == "Vaso no lugar novo."
    assert len(w.pots) == 1 and (p.col, p.row) == ESCURO_TILES[0]


def test_teclas_r_e_f_no_quarto():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    key = lambda k: [pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0)]
    gs.player.x, gs.player.y = 2.6, 0.7
    g.step(key(pygame.K_f), 1 / 60)
    assert w.janela_fechada and gs._sun() is None
    gs.player.x, gs.player.y = 3.4, 2.6
    antes = (w.pots[0].col, w.pots[0].row)
    g.step(key(pygame.K_r), 1 / 60)
    assert gs.movendo is w.pots[0]
    g.draw()
    g.step(key(pygame.K_e), 1 / 60)
    assert gs.movendo is None and (w.pots[0].col, w.pots[0].row) != antes


def test_solta_e_bud_embalada_e_zip_lock():
    from game import embalar
    w = World()
    _flor(w, 10)
    w.inv.ziplock = 6
    assert "flor" in ui.barra(w) and "flor_zip" not in ui.barra(w)
    embalar.pack_all(w)
    ids = ui.barra(w)
    assert ui.tool_count("flor", w) == 4 and ui.tool_count("flor_zip", w) == 6 and {"flor", "flor_zip"} <= set(ids)
    assert ui.item_nome("flor", w).startswith("Bud solto: 4 g") and ui.item_nome("flor_zip", w).startswith("No zip lock: 6 g")
    a, b = ui.tool_icon("flor"), ui.tool_icon("flor_zip")
    assert a.get_size() == b.get_size() == (24, 24) and pygame.image.tobytes(a, "RGBA") != pygame.image.tobytes(b, "RGBA")


def test_oleo_e_frasco_aparecem_no_inventario():
    w = World()
    w.inv.frasco, w.inv.oleo = 1, 1
    s = inventario.slots(w)
    assert "frasco" in s and "oleo" in s
    assert ui.item_nome("oleo", w) and ui.item_icon("oleo", w).get_size() == ui.item_icon("frasco", w).get_size()


def test_mochila_tem_15_bolsos_e_nada_se_perde():
    w = World()
    w.inv.terra = 20 * 16 + 5                                    # 17 pilhas: 8 slots e 9 na despensa
    inventario.slots(w)
    total = inventario.itens(w)["terra"]
    for _ in range(40):                                          # enche a mochila, sempre repondo da despensa
        s = inventario.slots(w)
        if "terra" not in s or not inventario.guardar_slot(w, s.index("terra"), "mochila"):
            break
        inventario.pegar(w, "terra")
    assert len(inventario.bolsos(w)) == 15
    assert inventario.guardado(w, "terra", "mochila") + inventario.guardado(w, "terra") + inventario.carregado(w, "terra") == total
    assert inventario.pegar(w, "terra", "mochila") or "" not in inventario.slots(w)
    w2 = World.from_dict(w.to_dict())
    assert w2.inv.mochila == w.inv.mochila


def test_tela_da_mochila_abre_na_cama_e_passa_dos_dois_lados():
    from game import roteiro
    from game.despensa import MochilaScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = 5, 10 * 60
    w.inv.oleo = 1
    gs.player.x, gs.player.y = 4.5, 1.4
    assert "mochila" in gs.options() and gs.options().index("mochila") < gs.options().index((4, 0))
    w.clock.minutes = 21 * 60                                     # de noite a cama vem primeiro
    assert gs.options().index("mochila") > gs.options().index((4, 0))
    gs.pick = "mochila"
    g.draw()
    gs.act()
    s = g.scenes[-1]
    assert isinstance(s, MochilaScene)
    s.cur = 15 + ui.barra(w).index("oleo")
    s.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e))
    assert w.inv.mochila == {"oleo": 1} and "oleo" not in ui.barra(w)
    g.draw()
    s.cur = 0
    for tecla in (pygame.K_DOWN, pygame.K_DOWN, pygame.K_DOWN):
        s.handle(pygame.event.Event(pygame.KEYDOWN, key=tecla))
    assert s.cur >= 15                                            # 3 fileiras abaixo está o inventário
    s.cur = 0
    s.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e))
    assert not w.inv.mochila and "oleo" in ui.barra(w)


def test_guia_acha_o_que_esta_na_mochila():
    w = World()
    w.pots[0].soil = None
    w.inv.terra = 1
    w.inv.mochila = {"terra": 1}
    assert guia.tecla(w, "terra") == "na mochila"


def test_super_solo_e_terra_em_slots_separados():
    w = World()
    w.inv.terra, w.inv.super_solo = 2, 3
    s = inventario.slots(w)
    assert inventario.no_slot(w, s.index("terra")) == 2 and inventario.no_slot(w, s.index("super_solo")) == 3
    assert ui.item_nome("terra", w) == "Terra vegetal" and ui.item_nome("super_solo", w) == "Super solo"
    pot = w.pots[0]
    pot.plant = pot.soil = None
    assert "super solo" in w.use_tool("super_solo", pot) and (w.inv.terra, w.inv.super_solo) == (2, 2)
    w.inv.terra = 0
    assert inventario.qual_terra(w) == "super_solo"
