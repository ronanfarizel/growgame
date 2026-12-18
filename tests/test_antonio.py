"""Começo do jogo: chamar o Antonio no DarkChat, ele responde, bate na porta e vende o tijolinho."""
from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import antonio, encounters
from game.config import TIJOLO_PRICE, TIJOLO_PIECES
from game.world import World


def _hours(w, n):
    for _ in range(n):
        w.update(HORA, speed=1)


def _pick(steps, label_start):
    for st in steps:
        if "choices" in st:
            return next(c for c in st["choices"] if c["label"].startswith(label_start))
    raise AssertionError("sem escolha")


def _until_door(w):
    assert antonio.send(w).startswith("Mensagem enviada")
    assert w.antonio["chat"][0][2] == antonio.PRIMEIRA
    _hours(w, 1)
    assert w.antonio["etapa"] == 4 and "Quem te passou" in w.antonio["chat"][-1][2]
    assert antonio.message_label(w) == antonio.QUEM_SOU             # responde: é o Ronnie do atacadão
    antonio.send(w)
    assert w.antonio["etapa"] == 2 and "Ronnie do atacadão" in w.antonio["chat"][3][2]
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
    assert any("tijolinho" in st.get("text", "") for st in enc.steps)
    more = _pick(enc.steps, "Valeu")["do"](w)
    assert w.inv.money == 100 - TIJOLO_PRICE and w.inv.prensado == TIJOLO_PIECES and w.inv.prensado_lacrado == 1
    assert w.antonio["etapa"] == 3 and "motoboy" in w.enc["seen"]          # já se conheceram
    assert any("entrega" in st.get("text", "") for st in more)             # deixa e vai embora
    assert w.inv.money == 30                                               # sobra pro vaso e a terra


def test_sem_grana_ele_volta_outra_hora():
    w = World()
    w.inv.money = 20
    enc = _until_door(w)
    assert not _pick(enc.steps, "Valeu")["ok"]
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


def test_tela_do_pc_desenha_todas_as_etapas():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.pc import PCScene, BOOT_SECONDS
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    s = PCScene(g, gs)
    s.t, s.app, s.detail = BOOT_SECONDS, "papo", "antonio"
    g.push(s)
    for etapa in (0, 1, 4, 2, 3):
        w.antonio["etapa"], w.antonio["chega"] = etapa, 10
        g.draw()                                         # não pode quebrar em nenhuma etapa
