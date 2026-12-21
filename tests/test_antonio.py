"""Antonio: o tijolinho do dia 0, as entregas da Loja batendo na porta (dias 1 e 2 com a fala da história)
e a conversa dele no DarkChat (game/contatos.py)."""
import pytest

from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
from game import antonio, contatos, encounters, roteiro
from game.config import TIJOLO_PRICE, TIJOLO_PIECES, START_MONEY
from game.economy import buy
from game.world import World


def _pick(steps, label_start):
    for st in steps:
        if "choices" in st:
            return next(c for c in st["choices"] if c["label"].startswith(label_start))
    raise AssertionError("sem escolha")


@pytest.mark.comeco_real
def test_paga_o_tijolinho_e_fica_zerado():
    w = World()
    antonio.vindo(w)
    for _ in range(2):
        w.update(HORA)
    assert w.pending_encounter == "antonio" or w.pending_encounter == "marta0"
    enc = encounters.build(w, "antonio")
    more = _pick(enc.steps, "Valeu")["do"](w)
    assert w.inv.money == START_MONEY - TIJOLO_PRICE == 0
    assert w.inv.prensado == TIJOLO_PIECES and w.inv.prensado_lacrado == 1
    assert w.antonio["etapa"] == 3 and "motoboy" in w.enc["seen"]
    assert any("entrega" in st.get("text", "") for st in more)


@pytest.mark.comeco_real
def test_sem_grana_ele_volta_outra_hora():
    w = World()
    w.roteiro["flags"].append("local")
    w.inv.money = 20
    antonio.vindo(w)
    enc = encounters.build(w, "antonio")
    assert not _pick(enc.steps, "Valeu")["ok"]
    _pick(enc.steps, "Tô sem grana")["do"](w)
    assert w.antonio["etapa"] == 0
    w.inv.money = 70
    assert contatos.options(w, "antonio")[0]["key"] == "de_novo"


def test_entrega_bate_na_porta_com_o_que_chegou():
    w = World()
    w.clock.day, w.clock.minutes = 1, 8 * 60
    buy(w, "terra")
    for _ in range(4):
        w.update(HORA)
    assert w.pending_encounter == "entrega" and w.entregue == ["terra vegetal"]
    enc = encounters.build(w, "entrega")
    assert any("terra vegetal" in st.get("text", "") for st in enc.steps) and w.entregue == []


@pytest.mark.comeco_real
def test_entrega_do_dia_1_passa_o_atravessador():
    w = World()
    w.roteiro["etapa"] = "entrega1"
    w.entregue = ["vaso (vazio)", "terra vegetal"]
    enc = encounters.build(w, "entrega")
    textos = " ".join(st.get("text", "") for st in enc.steps)
    assert "loja de grow" in textos and "sinistro" in textos and "$ 30" in textos
    _pick(enc.steps, "Valeu")["do"](w)
    assert roteiro.has(w, "antonio_d1") and contatos.get(w, "atravessador")["on"]


def test_save_guarda_conversas_e_estado():
    w = World()
    contatos.show(w, "antonio")
    contatos.eu(w, "antonio", "oi")
    contatos.ele(w, "antonio", "salve")
    w2 = World.from_dict(w.to_dict())
    assert w2.contatos == w.contatos and w2.antonio == w.antonio and w2.roteiro == w.roteiro
    old = w.to_dict()
    for k in ("antonio", "roteiro", "contatos"):
        del old[k]                                   # save de antes: já se conheciam, sem roteiro
    w3 = World.from_dict(old)
    assert w3.antonio["etapa"] == 3 and roteiro.livre(w3) and contatos.get(w3, "atravessador")["on"]


def test_tela_do_pc_desenha_os_contatos():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from game.pc import PCScene, BOOT_SECONDS
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    for cid in contatos.ORDEM:
        contatos.show(w, cid)
        contatos.ele(w, cid, "mensagem")
    s = PCScene(g, gs)
    s.t, s.app = BOOT_SECONDS, "papo"
    g.push(s)
    g.draw()
    for cid in contatos.ORDEM:
        s.detail = cid
        g.draw()                                         # com "digitando..."
        s.update(1.1)
        g.draw()
    for app in ("loja", "vitrine", "videos", "banco"):
        s.app, s.detail = app, None
        g.draw()
    from game import videos
    s.app = "videos"
    for v in videos.POR_ID.values():                     # cada vídeo, do começo ao fim
        s.video, s.video_t = v.id, 0.0
        for t in (0.0, 1.8, 2.4, 3.0, 5.0):
            s.video_t = t
            g.draw()


def test_pechinchar_no_dia_0_termina_em_compra():
    """Recusar o tijolinho com dinheiro no bolso travava a história para sempre (achado pelo bot "do contra")."""
    w = World()
    w.inv.money = 70
    enc = antonio.encounter(w)
    opcoes = [c["label"] for st in enc.steps if "choices" in st for c in st["choices"]]
    assert not any("sem grana" in o for o in opcoes)
    _pick(enc.steps, "Faz por")["do"](w)
    assert w.antonio["etapa"] == 3 and w.inv.money == 0 and w.inv.prensado > 0


def test_plantar_outra_semente_no_dia_2_nao_trava():
    """Bot distraído (semente 1500): plantou a do prensado no lugar da rápida e a história parou."""
    from game import roteiro
    from game.plant import Plant
    from game.world import World
    w = World()
    feito = next(e for e in roteiro.ETAPAS if e[0] == "plantar2")[3]
    w.stats["colheitas"] = 1
    for p in w.pots:
        p.plant = None
    assert not feito(w)
    if not w.pots:
        w.add_pot()
    w.pots[0].plant = Plant("prensado")
    assert feito(w)
