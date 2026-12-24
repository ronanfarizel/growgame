"""A Lei Seis Pés, a multa no Banco, o quartinho do Marcão e a cena da chama (pedidos do Ronan, 22/12)."""
import pygame

from game import chama, despejo, divida, inventario, ui
from game.pc import PCScene
from game.plant import Plant
from game.world import World
from main import Game
from test_despejo import _dia8


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0)


def test_a_multa_leva_o_que_tem_e_o_resto_fica_no_banco_sem_juros():
    w = _dia8(World())
    despejo.aplicar(w)
    assert w.inv.money == 0 and w.divida["multa"] == 5000 - 1043
    assert w.clock.dia == despejo.DIA + 1 and w.clock.hour == 8               # passou o dia na delegacia
    for h in range(72):
        divida.tick(w, w.abs_hour + h)
    assert World.from_dict(w.to_dict()).divida["multa"] == 3957
    w.inv.money = 157
    assert "3.800" in divida.pagar_multa(w, 157) and w.inv.money == 0
    w.inv.money = 4000
    assert "limpo" in divida.pagar_multa(w, 9999) and w.divida["multa"] == 0 and w.inv.money == 200


def test_quem_tem_mais_que_a_multa_fica_com_o_troco():
    w = _dia8(World())
    w.inv.money = 6200
    despejo.aplicar(w)
    assert w.inv.money == 1200 and w.divida["multa"] == 0


def test_as_falas_contam_os_pes_e_o_filho_da_dona_marta():
    w = _dia8(World())
    w.pots.clear()
    w.add_pot()
    w.pots[0].plant = Plant("rapida")
    txt = " ".join(f for _i, f in despejo.cartoes(w))
    assert "Um pé." in txt and "Lei Seis Pés" in txt and "$ 5.000" in txt and "Marcão é filho dela" in txt and "temporário" in txt
    w.pots.clear()
    assert "intenção" in despejo._pes(w)


def test_multa_no_banco_do_pc():
    g = Game(headless=True)
    gs = g.scenes[0]
    w = _dia8(gs.world)
    despejo.aplicar(w)
    w.divida["paga"] = True
    w.inv.money = 150
    pc = PCScene(g, gs)
    g.push(pc)
    pc.t, pc.app = 99, "banco"
    assert [r["ok"] for r in pc.items()] == [True, False]
    g.draw()
    assert "banco" in [a[0] for a in pc.apps()]


def test_a_cena_inteira_desenha_em_qualquer_instante(monkeypatch):
    Game(headless=True)
    tela = pygame.Surface((chama.W, chama.H))
    for movimento in (True, False):
        monkeypatch.setattr(ui, "MOVIMENTO", movimento)
        for nome, dur, _f, _s in chama.BATIDAS:
            for k in range(5):
                chama.quadro(tela, nome, dur * k / 4, dur)
    a = tela.copy()
    chama.quadro(tela, "fim", dur, dur)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(tela, "RGB")          # o mesmo instante sai igual


def test_a_semente_entra_uma_vez_e_o_jogo_recomeca(monkeypatch):
    from game import config
    monkeypatch.setattr(config, "DEMO", False)
    g = Game(headless=True)
    gs = g.scenes[0]
    w = _dia8(gs.world)
    w.inv.seeds["santa_marta"] = 0
    g.step([], 1 / 60)
    g.step([_tecla(pygame.K_ESCAPE)], 1 / 60)                                         # pula o olho mágico
    g.step([_tecla(pygame.K_ESCAPE)], 1 / 60)                                         # pula a delegacia
    assert isinstance(g.scenes[-1], chama.ChamaScene)
    total = sum(d for _n, d, _f, _s in chama.BATIDAS)
    for _ in range(int(total * 10) + 20):
        g.step([], 0.1)
        if not isinstance(g.scenes[-1], chama.ChamaScene):
            break
    assert not isinstance(g.scenes[-1], chama.ChamaScene)
    assert w.inv.seeds["santa_marta"] == 1 and "semente:santa_marta" in inventario.slots(w)
    assert not despejo.chama_pendente(w)
    for _ in range(5):
        g.step([], 1 / 60)
    assert not any(isinstance(s, chama.ChamaScene) for s in g.scenes) and w.inv.seeds["santa_marta"] == 1


def test_save_de_quem_ja_mudou_ainda_ve_a_chama():
    w = _dia8(World())
    despejo.aplicar(w)
    del w.stats["despejo"]["chama"]
    assert despejo.chama_pendente(World.from_dict(w.to_dict()))
    assert "goteira" in " ".join(chama.falas(World())) and "$ 3.957" in " ".join(chama.falas(w))


def test_toda_cena_da_historia_cabe_na_tela():
    from game.historia import load_scene
    Game(headless=True)
    w = _dia8(World())
    for nome in {i for i, _f in despejo.cartoes(w)}:
        assert all(q.get_size() == (640, 360) for q in load_scene(nome)), nome
