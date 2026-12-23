"""O que só existe depois da semana da história: Quantum Bar, pragas, a aba Casa, gente do bairro na porta; e o corredor."""
import random

import pygame
import pytest

from game import casa, economy, encounters, guia, oleo, patrimonio, pragas, roteiro
from game.config import DEMO_DAYS
from game.economy import receive
from game.plant import Plant
from game.world import World


@pytest.fixture
def w():
    w = World()
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = DEMO_DAYS + 2, 10 * 60
    w.inv.money = 100000
    return w


def ids(w, cat=None):
    return [i["id"] for i in economy.shop_items(w, cat)]


def planta(w, i=0, **k):
    p = w.pots[i]
    p.soil, p.soil_cycles, p.plant = "vegetal", 1, Plant("rapida", stage="vegetativo", water=0.9, **k)
    return p


def test_na_demo_nada_disso_aparece(w):
    w.clock.day = DEMO_DAYS
    w.lamp_level = 2
    assert "lampada_quantum" not in ids(w) and "neem" not in ids(w) and not ids(w, "casa")
    assert len(economy.abas(w)) == 2 and pragas.tick(w, w.abs_hour) == []


def test_quantum_cresce_mais_rapido_e_a_led_desce_para_outro_vaso(w):
    while len(w.pots) < 2:
        w.add_pot()
    w.pots[0].lamp, w.pots[1].lamp = 2, 1
    assert "lampada_quantum" in ids(w)
    receive(w, "lampada_quantum")
    assert sorted(p.lamp for p in w.pots) == [2, 3] and w.stats["hps_guardada"] == 1
    a, b = Plant("rapida"), Plant("rapida")
    for _ in range(4):
        a.tick_hour(3)
        b.tick_hour(2)
    assert a.horas_ate_pronta() < b.horas_ate_pronta()
    antes = patrimonio.total(w)
    receive(w, "chave")
    assert patrimonio.total(w) == antes + casa.MELHORIAS["chave"][2] and "chave" not in ids(w)


def test_praga_sem_cuidado_estraga_e_o_neem_resolve(w):
    p = planta(w)
    p.plant.praga = "acaro"
    assert guia.atual(w).id == "comprar_neem"
    receive(w, "neem")
    assert guia.atual(w).id == "neem"
    assert w.use_tool("neem", p).startswith("Passou") and p.plant.praga is None and w.inv.neem == pragas.NEEM_USOS - 1
    p.plant.praga = "mofo"
    for h in range(pragas.CUIDA_ATE):
        pragas.tick(w, w.abs_hour + h)
    assert p.plant.atacada
    p.plant.stage = "pronta"
    limpa = Plant("rapida", stage="pronta")
    assert p.plant.harvest()[0] < limpa.harvest()[0] and p.plant.harvest()[1] <= limpa.harvest()[1]
    assert World.from_dict(w.to_dict()).pots[0].plant.atacada


def test_descuido_chama_praga(w):
    def quantas(agua):
        n = 0
        for h in range(3000):
            p = planta(w)
            p.plant.water = agua
            pragas.tick(w, h)
            n += p.plant.praga is not None
        return n
    assert quantas(0.05) > 2 * quantas(0.9) > 0


def test_casa_muda_o_dia(w):
    assert {"cama", "moto", "chave"} <= set(ids(w, "casa"))
    w.clock.minutes = 18 * 60
    assert not roteiro.pode_dormir(w)[0]
    receive(w, "cama")
    assert roteiro.pode_dormir(w)[0]
    receive(w, "regador_grande")
    assert casa.cabe_regador(w) == casa.CABE_GRANDE


def test_varejo_so_com_zip_lock_cheio(w):
    enc = encounters.varejo(w, random.Random(1))
    assert not enc.steps[-1]["choices"][0]["ok"]
    w.inv.harvest = [{"genetic": "rapida", "grams": 5.0, "stars": 3, "emb": True}]
    antes = w.inv.money
    enc = encounters.varejo(w, random.Random(1))
    enc.steps[-1]["choices"][0]["do"](w)
    assert w.inv.money > antes and w.inv.packed_grams() < 5 and w.stats["varejo"] == 1


def test_corredor_ate_a_dona_marta():
    from main import Game
    from game.corredor import CorredorScene, MARTA
    from game.dialogo import DialogScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.roteiro["flags"].append("marta0")
    w.clock.day, w.clock.minutes = 5, 10 * 60
    w.inv.oleo, oleo.estado(w)["pediu"] = 1, True
    key = lambda k, t=pygame.KEYDOWN: pygame.event.Event(t, key=k, unicode="", mod=0)
    c = CorredorScene(g, gs)
    g.push(c)
    g.step([key(pygame.K_d)], 1 / 60)
    for _ in range(400):
        g.step([], 1 / 60)
        if c.perto() == "marta":
            break
    assert abs(c.x - MARTA) < 60
    g.draw()
    c.x = float(MARTA + 40)
    g.step([key(pygame.K_e)], 1 / 60)
    abriu = []
    c_dialogo = gs._open_dialog
    gs._open_dialog = lambda enc: (abriu.append(enc), c_dialogo(enc))
    fases, quadros = [], 0
    while not isinstance(g.scenes[-1], DialogScene):            # a porta abre: fresta, aberta e só então a conversa
        fases += [c.porta[0]] if c.porta[0] not in fases else []
        g.step([key(pygame.K_e), key(pygame.K_q), key(pygame.K_a)], 1 / 60)      # apertar de novo não abre outra nem vai embora
        g.draw()
        quadros += 1
        assert quadros < 60                                     # menos de 1 s
    assert fases == ["fresta", "aberta"] and len(abriu) == 1 and w.pending_encounter is None
    assert c.x < MARTA - 60 and c.lado == "l" and len(g.scenes) == 3      # ele esperou do lado, sem tapar a Dona Marta
    g.pop()
    g.step([], 1 / 60)
    assert g.scenes[-1] is c and c.porta[0] == "fechando"
    g.step([key(pygame.K_e)], 1 / 60)
    for _ in range(14):
        g.step([], 1 / 60)
    assert len(abriu) == 1
    assert g.scenes[-1] is gs                      # acabou a conversa: já está em casa


def test_quarto_desenha_praga_neem_e_quantum():
    from main import Game
    from game.inspecao import InspectScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro, w.clock.day = roteiro.done_state(), DEMO_DAYS + 2
    if not w.pots:
        w.add_pot()
    p = planta(w)
    p.lamp, p.plant.praga, w.inv.neem = 3, "acaro", 2
    g.step([], 1 / 60)
    gs.tool = "neem"
    g.draw()
    g.push(InspectScene(g, gs, p))
    g.step([], 1 / 60)
    g.draw()
    assert g.scenes[-1].leaf_state == "acaro"


def test_flor_da_encomenda_nao_vai_para_outro_cliente(w):
    from game import orders
    enc = orders.nova_encomenda(w, w.abs_hour, random.Random(2))
    enc.genetic, enc.grams, enc.min_stars, enc.status = "og_kush", 10, 3, "aceito"
    w.inv.harvest = [{"genetic": "og_kush", "grams": 12.0, "stars": 3, "emb": True}]
    outro = orders.new_order(w.market, w.abs_hour, random.Random(1), {"genetic": "og_kush", "tier": 3, "grams": 12, "emb": 12}, grams=5)
    assert orders.missing(w, outro) and not orders.missing(w, enc)      # só 2 g sobram para os outros
    assert orders.nao_prometido(w) == 2
    orders.tirar(w, 2)
    assert not orders.missing(w, enc)


def test_mudanca_para_o_ape_novo():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = DEMO_DAYS + 5, 10 * 60
    while len(w.pots) < 4:
        w.add_pot()
    receive(w, "chave")
    assert not w.lugares_do_vaso() and casa.pode_mudar(w)
    gs.player.x, gs.player.y = 0.6, 3.5
    assert "mudar" in gs.options()
    gs.mudar_de_casa()
    for _ in range(40):
        g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0)] if len(g.scenes) > 1 else [], 0.05)
    assert casa.morou(w) and gs.fundo_novo and not casa.pode_mudar(w)
    while len(w.pots) < casa.max_vasos(w):                        # cabem 6, sem fechar o caminho
        lugares = w.lugares_do_vaso()
        assert lugares
        w.add_pot(lugares[0])
    assert not w.lugares_do_vaso() and not any(w.no_escuro(p) for p in w.pots)
    w2 = World.from_dict(w.to_dict())
    assert casa.morou(w2) and len(w2.pots) == 6
    gs.set_world(World())                                         # partida nova: o quarto velho de volta
    assert not gs.fundo_novo


def test_na_calcada_o_ronnie_e_o_boneco_do_jogo_e_anda():
    from game import despejo, rua
    from game.historia import HistoriaScene
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    s = HistoriaScene(g, gs, [c for c in despejo.cartoes(gs.world) if c[0].startswith("rua")], on_done=lambda: None)
    g.push(s)
    andou = []
    while g.scenes[-1] is s:
        for _ in range(180):
            s.update(1 / 60)
        s.draw(g.canvas, g.hud)
        andou.append(s.rua.x)
        s.next()
    assert andou == [rua.CALCADA] * 4 + [rua.ESQUINA] and s.rua.passo == 0


def test_a_calcada_da_mudanca_tem_o_ronnie_em_cada_fala(monkeypatch, tmp_path):
    from game import despejo
    w = World()
    nomes = [n for n, _ in despejo.cartoes(w) if n.startswith("rua")]
    assert nomes == ["rua_0", "rua_1", "rua_2", "rua_2", "rua_3"]
    monkeypatch.setattr(despejo, "ASSETS", tmp_path)              # sem a arte nova, a rua de antes
    assert {n for n, _ in despejo.cartoes(w) if n.startswith("mudanca")} == {"mudanca"}
