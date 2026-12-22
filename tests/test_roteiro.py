"""O roteiro dos dias 0 a 3 jogado só pela API (sem tela): cada etapa tem que dar para cumprir e a economia
tem que fechar (dia 2 termina com ~$ 5 e 10 g embaladas; o cartão vira dívida no dia 4)."""
import pytest

from game import contatos, divida, embalar, encounters, roteiro
from game.economy import buy
from game.world import World

pytestmark = pytest.mark.comeco_real


def porta(w, escolha: int = 0) -> list[str]:
    """Abre a porta para quem bateu e escolhe sempre a opção `escolha` que estiver liberada."""
    kind = w.pending_encounter
    assert kind, "ninguém bateu"
    w.pending_encounter = None
    enc = encounters.build(w, kind)
    steps, falas = list(enc.steps), []
    while steps:
        st = steps.pop(0)
        if "choices" in st:
            oks = [c for c in st["choices"] if c["ok"]]
            steps = list((oks[min(escolha, len(oks) - 1)])["do"](w)) + steps
        else:
            falas.append(st["text"])
    roteiro.check(w)
    return falas


def manda(w, cid: str, key: str | None = None) -> str:
    opts = contatos.options(w, cid)
    assert opts, f"nada pra mandar pro {cid} na etapa {roteiro.etapa(w)}"
    msg = contatos.send(w, cid, key or opts[0]["key"])
    contatos.flush(w)
    roteiro.check(w)
    return msg


def ate(w, cond, horas: int = 30) -> None:
    for _ in range(horas * 60):
        if cond():
            return
        if w.parado:                                 # 5h: o dia só vira dormindo
            roteiro.dormir(w)
        roteiro.skip_minutes(w, 1)
        if w.pending_encounter and not cond():
            porta(w)
    assert cond(), f"não aconteceu em {horas} h (etapa {roteiro.etapa(w)}, {w.clock.text()})"


def regar(w):
    from game import quarto
    for p in w.pots:
        if p.plant and p.plant.thirsty:
            if w.inv.agua == 0:
                quarto.encher(w)
            w.use_tool("regador", p)


def crescer(w):
    """Cuida dela até a noite: só o sono termina."""
    for _ in range(40 * 60):
        assert not any(p.plant and p.plant.harvestable for p in w.pots)
        roteiro.check(w)
        if roteiro.etapa(w) in ("tesoura1", "dormir2"):
            return
        regar(w)
        roteiro.skip_minutes(w, 10)
        if w.pending_encounter:
            porta(w)
    raise AssertionError("a planta não chegou perto do ponto")


def dia0(w):
    assert roteiro.etapa(w) == "intro" and w.clock.text().startswith("Dia 0 · Sex 19")
    roteiro.cena_vista(w, "intro")
    assert roteiro.etapa(w) == "chegada" and w.pending_encounter is None   # a Dona Marta não vem mais do nada
    roteiro.flag(w, "chegada")
    assert roteiro.etapa(w) == "pc_vitin" and not w.roteiro["falas"]
    manda(w, "vitin")
    assert contatos.get(w, "antonio")["on"]
    manda(w, "antonio")
    assert not any("pertinho" in m[2] for m in contatos.get(w, "antonio")["chat"])   # antes ele pede o endereço
    manda(w, "antonio", "quero")
    assert "localização" in contatos.get(w, "antonio")["chat"][-1][2]
    manda(w, "antonio", "local")
    assert any("pertinho" in m[2] for m in contatos.get(w, "antonio")["chat"])
    assert w.pending_encounter == "marta0"                        # ele acha que já é o Antonio
    porta(w)
    assert roteiro.etapa(w) == "espera_antonio"
    ate(w, lambda: w.pending_encounter == "antonio", 2)
    porta(w)
    assert w.inv.money == 0 and w.inv.prensado == 3
    assert roteiro.etapa(w) == "fumar" and roteiro.FALA_TIJOLINHO in w.roteiro["falas"]
    w.crumble_prensado()
    roteiro.flag(w, "janela0")
    roteiro.flag(w, "videos")
    roteiro.cena_vista(w, "ideia")
    assert roteiro.etapa(w) == "cartao0"
    assert "Comprou no cartão" in buy(w, "vaso") and "Comprou no cartão" in buy(w, "terra")
    roteiro.check(w)
    assert roteiro.etapa(w) == "cartao0" and "Comprou no cartão" in buy(w, "regador")
    assert w.inv.money == 0 and w.divida["fatura"] == 65
    roteiro.check(w)
    assert roteiro.etapa(w) == "dormir0"
    roteiro.dormir(w)
    assert w.clock.day == 1 and w.clock.hour == 8 and w.pending_encounter == "entrega"   # acorda com a batida


def dia1(w):
    ate(w, lambda: roteiro.has(w, "antonio_d1"), 3)
    assert w.inv.vasos == 1 and w.inv.terra == 1
    assert contatos.get(w, "atravessador")["on"]
    manda(w, "atravessador")
    assert not w.stats.get("dicas")                       # ele mesmo já explicou na conversa: sem cartão repetindo
    assert roteiro.etapa(w) == "plantar1"
    from game import guia
    assert guia.atual(w).id == "por_vaso"                 # primeiro ele escolhe onde bate sol
    w.por_vaso(2, 1)
    pot = w.pots[0]
    w.use_tool("terra", pot)
    w.use_tool("semente:prensado", pot)
    roteiro.check(w)
    crescer(w)
    roteiro.check(w)
    assert roteiro.etapa(w) == "tesoura1", roteiro.etapa(w)
    assert w.clock.day == 1 and w.clock.hour <= 22, w.clock.text()
    assert "Durma" in w.use_tool("mao", pot)               # quase: só o sono termina
    assert "no cartão" in buy(w, "tesoura")
    roteiro.check(w)
    roteiro.dormir(w)
    assert w.clock.day == 2


def dia2(w):
    ate(w, lambda: roteiro.has(w, "antonio_d2"), 3)
    pot = w.pots[0]
    assert w.use_tool("mao", pot).startswith("Colheu 10 g ★2")
    roteiro.check(w)
    manda(w, "atravessador")
    ate(w, lambda: w.pending_encounter == "atravessador", 2)
    porta(w)
    assert w.inv.money == 100 and not w.inv.harvest
    assert roteiro.etapa(w) == "comprar2"
    for item in ("terra", "semente:rapida", "ziplock"):
        buy(w, item)
    assert w.inv.money == 5
    roteiro.check(w)
    assert roteiro.etapa(w) == "inspecionar"
    for alvo in ("janela", "prensado", "cama"):
        assert roteiro.inspecionar(w, alvo)
    ate(w, lambda: w.inv.seeds.get("rapida", 0) > 0, 4)
    w.use_tool("terra", pot)
    w.use_tool("semente:rapida", pot)
    roteiro.check(w)
    crescer(w)
    assert roteiro.etapa(w) == "dormir2" and w.clock.day == 2 and not pot.plant.harvestable
    roteiro.dormir(w)
    assert w.clock.day == 3 and pot.plant.harvestable        # dormiu: amanheceu pronta


def test_dias_0_a_3():
    w = World()
    dia0(w)
    dia1(w)
    dia2(w)
    ate(w, lambda: bool(roteiro.cena_atual(w)), 1)
    assert roteiro.cena_atual(w) == "demissao"
    antes = w.inv.money
    roteiro.cena_vista(w, "demissao")
    assert w.clock.hour == 13 and roteiro.etapa(w) == "colher3"
    assert w.use_tool("mao", w.pots[0]).startswith("Colheu 10 g")
    roteiro.check(w)
    assert roteiro.etapa(w) == "embalar2" and embalar.pack_all(w) == 10
    assert w.inv.packed_grams() == 10 and w.inv.ziplock == 0
    roteiro.check(w)
    assert roteiro.etapa(w) == "vaso2"
    from game.config import RESCISAO, POT_PRICE, TERRA_PRICE
    assert RESCISAO == POT_PRICE + TERRA_PRICE and w.inv.money == antes + RESCISAO   # a rescisão paga o 2º vaso com terra
    # o Vitin pede 5 g (o 1º pedido é roteirizado)
    ate(w, lambda: any(o.buyer == "Vitin" for o in w.market.orders), 2)
    # a carta do banco no dia 4
    ate(w, lambda: w.divida["fechou"] is not None, 30)
    assert w.clock.day == 4 and w.divida["valor"] == 100
    assert roteiro.cena_atual(w) == "carta"
    assert divida.amanha(w) == pytest.approx(110.0)


def test_atravessador_uma_vez_por_dia():
    w = World()
    w.roteiro = roteiro.done_state()
    roteiro.flag(w, "atrav")
    w.inv.harvest.append({"genetic": "prensado", "grams": 10.0, "stars": 2})
    assert contatos.options(w, "atravessador")[0]["ok"]
    contatos.send(w, "atravessador", "chamar")
    contatos.flush(w)
    assert not contatos.options(w, "atravessador")[0]["ok"]
    from game import atravessador
    assert atravessador.contador(w) == ("1/1", False)


def test_o_dia_so_vira_dormindo():
    """Acordado, o relógio para às 5h da manhã: o guia manda dormir e a cama leva até as 7h do mesmo dia."""
    from game import guia
    from game.config import GAME_MINUTES_PER_SECOND
    w = World()
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = 3, 22 * 60
    for _ in range(3):
        w.update(60 / GAME_MINUTES_PER_SECOND)
    assert w.clock.day == 4 and w.clock.dia == 3          # passou da meia-noite: o relógio virou, o dia não
    for _ in range(20):
        w.update(60 / GAME_MINUTES_PER_SECOND)            # 20 horas acordado
    assert (w.clock.day, w.clock.minutes) == (4, 5 * 60) and w.parado
    assert w.clock.dia == 3 and w.clock.text().startswith("Dia 3 · Seg 05:00")   # na tela ainda é o dia 3
    w.update(999)
    assert (w.clock.day, w.clock.minutes) == (4, 5 * 60)  # parado
    assert guia.atual(w).alvo == "cama" and roteiro.pode_dormir(w)[0]
    roteiro.dormir(w)
    assert (w.clock.day, w.clock.hour) == (4, 7) and not w.parado
    w.update(60 / GAME_MINUTES_PER_SECOND)
    assert w.clock.hour == 8 and w.clock.dia == 4         # dormiu: agora sim é o dia 4


def test_tutorial_so_na_hora_da_acao():
    """Cada dica do cultivo aparece uma vez, quando a ação surge: a da água só com sede, a da flor só com tricoma."""
    w = World()
    dia0(w)
    ate(w, lambda: roteiro.has(w, "antonio_d1"), 3)
    manda(w, "atravessador")
    w.por_vaso(2, 1)
    pot = w.pots[0]
    w.use_tool("terra", pot)
    w.stats["dicas"] = []
    w.use_tool("semente:prensado", pot)
    roteiro.check(w)
    ordem = [d[0] for d in w.stats["dicas"]]                 # terra seca: só a da água, nada de explicar o ciclo inteiro
    w.stats["dicas"] = []
    for _ in range(30):
        if pot.plant.thirsty:
            pot.plant.give_water()
        pot.plant.tick_hour(0)
        roteiro.check(w)
        ordem += [d[0] for d in w.stats["dicas"]]
        w.stats["dicas"] = []
    assert ordem == ["Ela tá com sede", "Dá pra acelerar o tempo", "Que chiqueiro", "Olhe a flor de perto"]


def test_relogio_um_segundo_por_minuto_e_o_t_acelera():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.door, gs.chegada = None, None
    w = gs.world
    w.roteiro = roteiro.done_state()
    antes = w.clock.minutes
    for _ in range(100):
        w.update(0.1, gs.speed)
    assert round(w.clock.minutes - antes) == 10            # 10 segundos, 10 minutos: sem o T nunca corre
    gs.segurando_t = lambda: True
    assert gs.speed == roteiro.ACELERA                     # a qualquer hora
    w.events.append("Mensagem nova")
    gs.update(0.01)
    assert gs.speed == 1                                   # algo aconteceu: precisa soltar e apertar de novo
    gs.segurando_t = lambda: False
    gs.update(0.01)
    gs.segurando_t = lambda: True
    assert gs.speed == roteiro.ACELERA
    w.pending_encounter = "entrega"
    assert gs.speed == 1                                   # alguém na porta


def test_todos_os_cartoes_da_historia_tem_arte():
    from game.config import ASSETS
    base = ASSETS / "png" / "cenas"
    for cid in roteiro.CENAS:
        for img, _fala in roteiro.CENAS[cid]:
            assert img and ((base / f"{img}.png").exists() or (base / f"{img}_0.png").exists()), (cid, img)


def test_chat_no_ritmo_de_quem_digita():
    """Mensagem longa demora mais que curta; nada chega na mesma hora em que o Ronnie manda."""
    w = World()
    contatos.ele(w, "vitin", "Oi.")
    curta = contatos.segundos(w, "vitin")
    contatos.flush(w)
    contatos.ele(w, "vitin", "x" * 70)
    assert 1.2 <= curta < contatos.segundos(w, "vitin") <= contatos.TYPING_MAX


def test_primeiro_cliente_do_darkchat_e_o_vitin():
    from game import orders
    w = World()
    w.roteiro["etapa"] = "vaso2"
    w.roteiro["flags"].append("demissao")
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2, "emb": 10}]
    w.market.anuncios = [["rapida", 2]]
    for h in range(24):
        orders.tick(w, 3 * 24 + h)
    assert not w.market.orders


def test_avisos_na_ordem_e_sem_missao_velha():
    from main import Game
    gs = Game(headless=True).scenes[0]
    gs.banner_queue.clear()
    gs.avisar("primeiro")
    gs.avisar("Bateram na porta.")
    gs.avisar("segundo")
    assert [b[2] for b in gs.banner_queue] == ["primeiro", "segundo"]
    gs.missao_nova("velha", "faz isso", "assim")
    gs.missao_nova("atual", "faz aquilo", "assado")
    assert gs.missao[0] == "atual"
    gs.world.roteiro = roteiro.done_state()              # a missão passou: o cartão sai junto
    gs.world.roteiro["etapa"] = "vaso2"
    gs.update(1 / 60)
    assert gs.missao is None or gs.missao[0] != "atual"


def test_toda_missao_da_historia_tem_explicacao():
    for eid, titulo, _sub, _ok in roteiro.ETAPAS:
        assert bool(titulo) == bool(roteiro.EXPLICA.get(eid)), eid


def test_dinheiro_da_conversa_na_porta_vira_aviso():
    """O "$ -70" do diálogo entra na mesma fila de avisos e aparece no quarto sem quebrar nada."""
    from main import Game
    from game.dialogo import DialogScene
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    d = DialogScene(g, gs, encounters.Encounter("x", "X", "motoboy", []))
    gs.world.inv.money += 40
    g.push(d)
    d.finish()
    vistos = set()
    for _ in range(240):
        gs.update(1 / 60)
        vistos.add(gs.banner)
    assert any("40" in v for v in vistos), vistos


def test_meta_do_3o_vaso_no_lugar_da_hps():
    """O 3º vaso vem antes da HPS no guia; meta antiga guardada no save não conta a mais."""
    from game import guia
    from game.config import POT_PRICE, POT_SLOTS, TERRA_PRICE
    from game.world import Pot
    ids = [m[1] for m in guia.METAS]
    assert ids[-2:] == ["tres_vasos", "hps"] and "lampada" not in ids     # a HPS voltou como última meta (21/12)
    w = World()
    w.roteiro = roteiro.done_state()
    w.stats["colheitas"], w.inv.tesoura = 1, True
    while len(w.pots) < 2:
        w.pots.append(Pot(*POT_SLOTS[len(w.pots)]))
    w.inv.terra, w.inv.seeds["rapida"] = 2, 2
    w.inv.money = guia.reserva(w) + POT_PRICE + TERRA_PRICE
    assert guia._melhorar(w).id == "mais_vaso"
    w.inv.money = 2000
    assert guia._melhorar(w).id == "mais_vaso"          # mesmo rico, primeiro o vaso
    w.stats["metas"] = ["lampada", "plantar"]
    assert guia.metas_feitas(w) == 1


def _com_planta(gen: str, lampada: int = 1):
    w = World()
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = 3, 8 * 60
    w.add_pot()
    pot = w.pots[0]
    pot.soil, pot.soil_cycles, pot.lamp = "vegetal", 1, lampada
    from game.plant import Plant
    pot.plant = Plant(gen)
    return w, pot


def _ate_de_noite(w, pot):
    while w.clock.hour != 21:
        pot.plant.give_water()
        roteiro.skip_minutes(w, 30)
        w.pending_encounter = None
    w.market.orders.clear()
    pot.plant.water = 1.0


@pytest.mark.parametrize("gen, lampada, noites", [("rapida", 1, 1), ("prensado", 1, 1), ("lenta", 1, 2), ("lenta", 3, 1)])
def test_planta_so_fica_pronta_dormindo(gen, lampada, noites):
    w, pot = _com_planta(gen, lampada)
    for n in range(1, noites + 1):
        _ate_de_noite(w, pot)
        assert not pot.plant.harvestable                        # acordado ela não termina nunca
        roteiro.dormir(w)
        assert w.clock.hour == 7 and pot.plant.harvestable == (n == noites)
    from game.config import LIGHT_TIER_CAP
    assert pot.plant.harvest()[1] == LIGHT_TIER_CAP[lampada]


def test_noite_com_sede_nao_conta():
    w, pot = _com_planta("rapida")
    _ate_de_noite(w, pot)
    pot.plant.water = 0.0
    roteiro.dormir(w)
    assert not pot.plant.harvestable
