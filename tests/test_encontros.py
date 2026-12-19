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


def test_marta_nao_vem_pedir_e_o_ronnie_vai_ate_a_porta():
    """Ela nunca soube que ele vende: não bate sozinha. Ele vai até a porta, 1 vez por dia, de dia, com flor."""
    from game import roteiro
    from game.config import MARTA_GRAMS
    w = World()
    w.roteiro["flags"].append("marta0")
    w.roteiro["etapa"] = "livre"
    for now in range(3 * 24, 8 * 24):
        w.pending_encounter = None
        roteiro.tick(w, now)
        assert w.pending_encounter != "vizinha"
    w.clock.day, w.clock.minutes = 4, 10 * 60
    assert not roteiro.pode_falar_marta(w)                      # gaveta vazia
    w.inv.harvest = [{"genetic": "rapida", "grams": float(MARTA_GRAMS), "stars": 2}]
    assert roteiro.falar_marta(w) and w.pending_encounter == "vizinha"
    w.pending_encounter = None
    assert not roteiro.pode_falar_marta(w)                      # já foi hoje
    w.clock.day, w.clock.minutes = 5, 23 * 60
    assert not roteiro.pode_falar_marta(w)                      # de noite não
    w.clock.minutes = 10 * 60
    assert roteiro.pode_falar_marta(w)


def test_dona_marta_vende_pelo_preco_da_cor():
    from game.config import MARTA_GRAMS
    from game.economy import gram_price
    w = World()
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2}]
    enc = encounters.vizinha(w, random.Random(1))
    assert enc.name == "Dona Marta"
    money = w.inv.money
    _run(enc, [0])                                # vender
    assert w.inv.money == money + MARTA_GRAMS * gram_price("rapida", 2)
    assert w.inv.harvest_grams() == 10 - MARTA_GRAMS
    _run(encounters.vizinha(w, random.Random(1)), [1])      # dar
    assert w.inv.harvest_grams() == 10 - 2 * MARTA_GRAMS
    w.inv.harvest = [{"genetic": "rapida", "grams": 10.0, "stars": 2, "ambar": True}]
    money = w.inv.money
    _run(encounters.vizinha(w, random.Random(1)), [0])      # âmbar: paga o dobro
    assert w.inv.money == money + 2 * MARTA_GRAMS * gram_price("rapida", 2)
    w.inv.harvest.clear()
    enc = encounters.vizinha(w, random.Random(1))
    assert not enc.steps[-1]["choices"][0]["ok"] and not enc.steps[-1]["choices"][1]["ok"]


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
            if picks[0] >= len(enc.steps[-1]["choices"]):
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


def test_porta_abre_antes_da_conversa_e_fecha_depois():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from main import Game
    from game import procedural
    from game.dialogo import DialogScene
    if not procedural.has_door():
        return
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.clock.minutes = 12 * 60
    gs.world.pending_encounter = "vizinha"
    g.step([], 1 / 60)
    assert gs.door is not None and gs.door[0] == "abrindo"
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
