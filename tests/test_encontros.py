import random

from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import encounters
from game.config import ENC_PORTA_GRAMS, ENC_PORTA_HEAT, ENC_PORTA_REP
from game.world import World


def _run(enc, picks):
    """Percorre o roteiro como o jogador faria, escolhendo as opções da lista (índices) quando aparecem."""
    steps, i, said = list(enc.steps), 0, []
    picks = list(picks)
    while i < len(steps):
        st = steps[i]
        if "choices" in st:
            ch = st["choices"][picks.pop(0)]
            assert ch["ok"], ch["why"]
            steps[i + 1:i + 1] = ch["do"](None) or []
        else:
            said.append((st["who"], st["text"]))
        i += 1
    return said


def _hours(w, n):
    for _ in range(n):
        w.update(HORA, speed=1)


def test_o_ronnie_so_procura_a_dona_marta_com_o_oleo_pronto():
    """Ela não bate sozinha nem compra flor. Ele lembra do óleo, faz, e só então vai até a porta contar."""
    from game import oleo, roteiro
    from game.config import OLEO_PRICE
    w = World()
    w.roteiro["flags"].append("marta0")
    w.roteiro["etapa"] = "livre"
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2}]
    w.clock.day, w.clock.minutes = 3, 10 * 60
    roteiro.tick(w, 3 * 24 + 10)
    assert not oleo.estado(w)["pediu"] and not roteiro.pode_falar_marta(w)      # flor na gaveta não basta
    w.clock.day = 4
    roteiro.tick(w, 4 * 24 + 10)
    assert oleo.estado(w)["pediu"] and "óleo" in w.roteiro["falas"][-1]         # a ideia é dele
    assert w.pending_encounter != "vizinha" and not roteiro.pode_falar_marta(w)
    w.inv.frasco = 1
    oleo.fazer(w)
    w.clock.minutes = 23 * 60
    assert roteiro.pode_falar_marta(w)                          # com o óleo ela atende a qualquer hora (Ronan, 22/12)
    w.clock.minutes = 10 * 60
    assert roteiro.falar_marta(w) and w.pending_encounter == "vizinha"
    enc = encounters.vizinha(w, random.Random(1))
    assert enc.name == "Dona Marta" and "Lembra daquele dia" in enc.steps[0]["text"]
    money = w.inv.money
    next(st for st in enc.steps if "choices" in st)["choices"][0]["do"](w)
    assert w.inv.money == money + OLEO_PRICE and w.stats["marta_cliente"]
    w.pending_encounter = None
    assert not roteiro.pode_falar_marta(w)                      # o óleo já foi


def test_comprador_na_porta_vende_na_mao_e_esquenta():
    w = World()
    w.market.rep = ENC_PORTA_REP
    w.inv.harvest = [{"genetic": "rapida", "grams": 8.0, "stars": 2}]
    w.inv.ziplock, money, heat = 2, w.inv.money, w.market.heat
    total = round(ENC_PORTA_GRAMS * encounters.door_price(w), 2)
    enc = encounters.door_buyer(w, random.Random(3))
    _run(enc, [0])
    assert w.inv.harvest_grams() == 8 - ENC_PORTA_GRAMS and w.inv.ziplock == 2        # na mão: sem zip lock
    assert abs(w.inv.money - money - total) < 0.01 and w.market.heat == heat + ENC_PORTA_HEAT


def test_comprador_na_porta_vira_pedido_no_papo():
    w = World()
    w.market.rep = ENC_PORTA_REP
    enc = encounters.door_buyer(w, random.Random(3))
    assert not enc.steps[-1]["choices"][0]["ok"]          # sem produto
    _run(enc, [1])
    assert not w.market.orders                            # sem embalado: não vira pedido pra recusar
    w.inv.harvest = [{"genetic": "rapida", "grams": 8.0, "stars": 2, "emb": True}]
    enc = encounters.door_buyer(w, random.Random(3))
    _run(enc, [1])
    o = w.market.orders[-1]
    assert o.buyer == enc.name and o.status == "novo" and o.grams == 5 and o.min_stars <= 2


def test_encontro_fica_pendente_no_save(tmp_path):
    from game.save import save, load
    w = World()
    w.pending_encounter = "atravessador"
    w.entregue = ["tesoura de poda"]
    w2 = load(save(w, tmp_path / "s.json"))
    assert w2.pending_encounter == "atravessador" and w2.entregue == ["tesoura de poda"]


def test_poses_dos_roteiros_existem():
    from game.retratos import POSES
    w = World()
    w.inv.harvest = [{"genetic": "rapida", "grams": 20.0, "stars": 2}]
    w.inv.ziplock = 3
    w.antonio["chega"] = None
    for kind, who in (("antonio", "motoboy"), ("entrega", "motoboy"), ("marta0", "vizinha"), ("vizinha", "vizinha"),
                      ("porta", "comprador"), ("atravessador", "comprador")):
        for picks in ([0], [1], [2]):
            w.inv.harvest = [{"genetic": "rapida", "grams": 20.0, "stars": 2}]
            enc = encounters.build(w, kind)
            if picks[0] >= len(enc.steps[-1].get("choices", [0])):
                continue
            steps, i = list(enc.steps), 0
            while i < len(steps):
                st = steps[i]
                if "choices" in st:
                    steps[i + 1:i + 1] = st["choices"][picks[0]]["do"](w) or []
                elif st.get("pose"):
                    assert st["pose"] in POSES["eu" if st["who"] == "eu" else who], (kind, st)
                i += 1


def test_destaque_no_dialogo():
    from game.dialogo import parse, plain
    assert parse("*$ 7*? Tá salgado") == [("$", True), ("7?", True), ("Tá", False), ("salgado", False)]
    assert parse("Sou o *Biel*. Faço") == [("Sou", False), ("o", False), ("Biel.", True), ("Faço", False)]
    assert plain("é o meu *chá de ervas*. Pode") == "é o meu chá de ervas. Pode"


def test_porta_abre_antes_da_conversa_e_fecha_depois(monkeypatch):
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from main import Game
    from game import procedural
    from game.dialogo import DialogScene
    if not procedural.has_door():
        return
    g = Game(headless=True)
    gs = g.scenes[0]
    from game import sons
    tocou = []
    monkeypatch.setattr(sons, "play", tocou.append)
    gs.world.clock.minutes = 12 * 60
    gs.world.pending_encounter = "vizinha"
    g.step([], 1 / 60)
    assert gs.door is not None and gs.door[0] == "batendo"
    while gs.door[0] == "batendo":                   # TOC TOC com a porta ainda fechada, um som por batida
        assert gs.door_frame() == 0
        g.draw()
        g.step([], 1 / 60)
    assert tocou == ["porta", "porta", "trinco"] and gs.door[0] == "abrindo"
    assert not isinstance(g.scenes[-1], DialogScene)
    seen = set()
    for _ in range(120):
        g.step([], 1 / 60)
        seen.add(gs.door_frame())
        if isinstance(g.scenes[-1], DialogScene):
            break
    assert isinstance(g.scenes[-1], DialogScene) and gs.door_frame() == 3 and {1, 2, 3} <= seen
    g.pop()                                          # a conversa acabou
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.door is None and gs.door_frame() == 0
    tocou.clear()                                    # o Ronnie que foi até a porta: ninguém bate
    gs.world.pending_encounter, gs.ele_abriu = "gato", True
    g.step([], 1 / 60)
    assert gs.door[0] == "abrindo" and tocou == ["trinco"]


def test_oleo_da_dona_marta():
    """5 g viram 1 frasco só para ela; vale mais que a flor e ela para de comprar flor (pedido do Ronan, 21/12)."""
    from game import encounters, guia, oleo, roteiro
    from game.config import OLEO_DIAS, OLEO_PRICE
    from game import economy
    from game.economy import gram_price
    w = World()
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = 4, 12 * 60
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2}]
    assert not oleo.pode_fazer(w)[0]                             # ainda não teve a ideia
    assert oleo.ideia(w) and oleo.ideia(w) is None
    fala = lambda i: next(st for st in encounters.vizinha(w, None).steps if "choices" in st)["choices"][i]
    w.inv.money = 500
    assert guia.atual(w).id == "oleo_frasco" and not oleo.pode_fazer(w)[0]
    assert any(i["id"] == "frasco" for i in economy.shop_items(w))
    economy.receive(w, "frasco")
    assert guia.atual(w).id == "oleo_fazer"
    oleo.fazer(w)
    assert w.inv.oleo == 1 and w.inv.harvest_grams() == 5
    assert not oleo.pode_fazer(w)[0]                             # um frasco por vez
    assert roteiro.pode_falar_marta(w) and guia.atual(w).id == "oleo_levar"
    antes = w.inv.money
    fala(0)["do"](w)
    assert w.inv.money == antes + OLEO_PRICE and w.inv.oleo == 0
    assert w.inv.seeds["santa_marta"] == 1                       # o prêmio que não se compra
    assert all("santa_marta" not in i["id"] for i in economy.shop_items(w))
    w.clock.day += 1
    assert not roteiro.pode_falar_marta(w)                       # ainda tem óleo, e flor ela não quer mais
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2}]
    w.clock.day += OLEO_DIAS - 1
    w.inv.frasco = 1
    oleo.fazer(w)
    assert roteiro.pode_falar_marta(w)
    assert World.from_dict(w.to_dict()).inv.oleo == 1


def test_fazer_oleo_na_escrivaninha_pela_tela():
    from game import oleo, roteiro
    from game.config import DESK_POS
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.show_help, gs.chegada = False, None
    w = gs.world
    w.roteiro = roteiro.done_state()
    oleo.estado(w)["pediu"] = True
    w.inv.frasco = 1
    w.inv.harvest = [{"genetic": "rapida", "grams": 5.0, "stars": 2}]
    gs.player.x, gs.player.y = DESK_POS[0] + 1.5, DESK_POS[1] - 0.5
    assert "oleo" in gs.options()
    gs.pick, gs.mouse_tile = "oleo", None
    g.draw()
    gs.act()
    for _ in range(1300):
        g.step([], 1 / 60)
    assert w.inv.oleo == 1 and g.scenes[-1] is gs


def test_cada_apelido_tem_o_seu_rosto():
    from game.config import BUYERS, ROSTOS
    from game.retratos import animated
    assert set(ROSTOS) <= set(BUYERS)
    for rosto in {"comprador", *ROSTOS.values()}:
        anim = animated(rosto)
        assert anim is not None and len(anim.frames) == 8, rosto


def test_oleo_de_graca_vale_duas_sementes():
    from game import oleo
    for i, (sementes, paga) in enumerate(((1, True), (2, False))):
        w = World()
        w.inv.oleo, oleo.estado(w)["pediu"] = 1, True
        antes = w.inv.money
        op = encounters.vizinha(w, random.Random(1)).steps[-1]["choices"][i]
        op["do"](w)
        assert w.inv.seeds["santa_marta"] == sementes and (w.inv.money > antes) == paga and w.inv.oleo == 0


def test_o_sindico_so_se_apresenta_uma_vez():
    from game import sindico
    w, falas = World(), []
    for _ in range(26):
        falas.append(sindico.encontro(w).steps[0]["text"])
    assert sum("atacadão" in f for f in falas) == 1 and "atacadão" in falas[0]
    assert len(set(falas[:12])) == 12                             # doze visitas sem repetir
    assert all(a != b for a, b in zip(falas, falas[1:]))


def test_a_entrega_so_aparece_depois_da_conversa():
    """Hora da entrega, toc toc, conversa, e só então o item no inventário (Ronan, 22/12)."""
    from game.dialogo import DialogScene
    from game.economy import buy
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.clock.day, w.clock.minutes, w.inv.money = 4, 10 * 60, 500
    antes = w.inv.vasos, w.inv.terra
    buy(w, "vaso"), buy(w, "terra")
    w.clock.minutes = 13 * 60 + 59.9
    for _ in range(400):
        g.step([], 1 / 60)
        assert (w.inv.vasos, w.inv.terra) == antes
        if isinstance(g.scenes[-1], DialogScene):
            break
    d = g.scenes[-1]
    assert isinstance(d, DialogScene) and d.enc.kind == "entrega"
    while g.scenes[-1] is d:
        d.t = d.step_t = 99
        assert (w.inv.vasos, w.inv.terra) == antes
        d.advance()
    assert (w.inv.vasos, w.inv.terra) == (antes[0] + 1, antes[1] + 1) and not w.market.deliveries
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.tool == "vaso" and w.pending_encounter is None and gs.door is None


def test_o_corredor_fica_livre_mesmo_sem_oleo_e_de_noite():
    from game import roteiro
    from game.corredor import CorredorScene, MARTA
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.roteiro["flags"] += ["marta0", "atrav"]
    w.clock.day, w.clock.minutes = 4, 23 * 60
    gs.player.x, gs.player.y = 0.6, w.planta.porta + 0.5
    assert gs.options()[-1] == "corredor" and gs.selected() != "corredor"      # sem óleo é a última opção da roda
    gs.pick = "corredor"
    gs.act()
    c = g.scenes[-1]
    assert isinstance(c, CorredorScene)
    c.x = float(MARTA)
    c.usar()
    assert g.scenes[-1] is c and c.fala                         # ela não abre, mas responde
    c.voltar()
    w.inv.oleo, w.stats["oleo"] = 1, {"pediu": True, "vendidos": 0, "dia": -99}
    assert gs.options()[0] == "marta" and "corredor" not in gs.options()
