"""Os gestos que repetem o dia todo: embalar com E, regar, colher, encher de terra, pegar e jogar a bagunça."""
import pygame

from game import embalar, gestos, quarto, roteiro, sons, ui
from main import Game

E = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=0, unicode="")


def _mesa(gramas=12.0):
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    gs.world.inv.harvest = [{"genetic": "prensado", "grams": gramas, "stars": 2}]
    gs.world.inv.ziplock = 30
    cena = embalar.EmbalarScene(g, gs)
    g.push(cena)
    return g, gs.world, cena


def test_dez_e_em_um_segundo_dao_dez_gramas():
    g, w, cena = _mesa()
    for k in range(10):
        g.step([E], 1 / 60)
        assert w.inv.packed_grams() == k + 1                    # conta na hora; o desenho corre atrás
        for _ in range(5):
            g.step([], 1 / 60)
            g.draw()
    for _ in range(40):
        g.step([], 1 / 60)
    assert cena.na_caixa == 10 and cena.auto is None and not cena.voos
    g.draw()


def test_e_de_embalar_passa_pela_balanca_e_pela_caixa(monkeypatch):
    g, w, cena = _mesa()
    g.step([E], 1 / 60)
    assert cena.na_caixa == 0 and cena.visor() == "0,0 g"
    for _ in range(17):
        g.step([], 1 / 60)
    assert cena.visor() == "1,0 g"
    for _ in range(30):
        g.step([], 1 / 60)
    assert cena.na_caixa == 1
    monkeypatch.setattr(ui, "MOVIMENTO", False)                   # movimento reduzido: direto na caixa
    g.step([E], 1 / 60)
    assert cena.na_caixa == 2 and cena.auto is None and w.inv.packed_grams() == 2


def test_lote_de_cinco_conta_os_cinco():
    g, w, cena = _mesa()
    w.stats["embalou_g"] = embalar.MAO_BOA
    g.step([E], 1 / 60)
    assert w.inv.packed_grams() == 5
    for _ in range(40):
        g.step([], 1 / 60)
        g.draw()
    assert cena.na_caixa == 5


def test_nenhum_gesto_da_lida_e_longo():
    for nome, limite in (("regar", 0.9), ("colher", 0.9), ("plantar", 0.7), ("adubar", 0.6), ("pegar", 0.35)):
        assert gestos.duracao(gestos.GESTOS[nome]) <= limite + 1e-6


def test_bagunca_sai_do_chao_no_fim_e_o_som_e_na_lixeira(monkeypatch):
    tocou = []
    monkeypatch.setattr(sons, "play", tocou.append)
    monkeypatch.setattr(quarto, "liberado", lambda w: True)
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    gs.set_world(w)
    gs.chegada = None
    t = quarto.PECAS["pizza"][0]
    gs.player.x, gs.player.y = t[0] - 0.2, t[1] + 0.9
    monkeypatch.setattr(gs, "target", lambda: t)
    gs.act()
    assert gs.action[0] == "pegar" and "mochila" not in tocou
    g.draw()
    for _ in range(25):
        g.step([], 1 / 60)
    assert gs.action is None and quarto.na_mao(w) == "pizza" and tocou.count("mochila") == 1
    lixeira = quarto.destino(w)
    gs.player.x, gs.player.y = gs.pl.frente(lixeira)
    monkeypatch.setattr(gs, "target", lambda: lixeira)
    gs.act()
    assert quarto.na_mao(w) is None and gs.voa and tocou.count("mochila") == 1
    g.draw()
    for _ in range(20):
        g.step([], 1 / 60)
    assert gs.voa is None and tocou.count("mochila") == 2
    g.draw()


def test_zip_lock_da_mesa_e_azul_e_o_bud_nao_muda():
    import pygame
    from game.embalar import fecho_azul
    im = pygame.Surface((20, 50), pygame.SRCALPHA)
    im.fill((200, 210, 220))
    pygame.draw.line(im, (220, 70, 70), (0, 8), (19, 8))
    pygame.draw.line(im, (180, 90, 40), (0, 40), (19, 40))
    fecho_azul(im)
    c = im.get_at((5, 8))
    assert c.b > c.g > c.r and im.get_at((5, 40))[:3] == (180, 90, 40) and im.get_at((5, 20))[:3] == (200, 210, 220)
