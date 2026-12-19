"""O começo do jogo: menu na janela, câmera já enquadrada e o Ronnie entrando no quarto."""
import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from game import roteiro, save as savefile  # noqa: E402
from game.menu import MenuScene  # noqa: E402
from game.world import World  # noqa: E402
from main import Game  # noqa: E402


def tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


@pytest.fixture
def jogo(tmp_path, monkeypatch):
    monkeypatch.setattr(savefile, "DEFAULT", tmp_path / "save.json")
    return Game(headless=True)


def escolhe(g, op):
    m = g.scenes[-1]
    m.i = [o for o, _ in m.opcoes()].index(op)
    g.step([tecla(pygame.K_e)], 1 / 60)


def test_menu_inicial(jogo):
    jogo.abrir_menu()
    m = jogo.scenes[-1]
    assert isinstance(m, MenuScene) and [o for o, _ in m.opcoes()] == ["novo", "tela", "sair"]
    quarto = jogo.scenes[0]
    for _ in range(30):
        jogo.step([], 1 / 60)
    assert quarto.t == 0                                # a partida espera o menu
    r = m.rect(0)
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(r.centerx * 2, r.centery * 2))
    jogo.step([ev], 1 / 60)
    assert jogo.scenes == [quarto]


def test_tela_cheia_e_volta(jogo):
    jogo.abrir_menu()
    escolhe(jogo, "tela")
    assert jogo.tela_cheia and jogo.window.get_size() == (1280, 720)      # o mouse continua na mesma régua
    assert isinstance(jogo.scenes[-1], MenuScene)
    jogo.step([tecla(pygame.K_F11)], 1 / 60)
    assert not jogo.tela_cheia


def test_esc_abre_o_menu_e_novo_jogo_pede_confirmacao(jogo):
    gs = jogo.scenes[0]
    gs.world.inv.money = 999
    jogo.step([], 1 / 60)
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    assert jogo.running and jogo.scenes[-1].pausa
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    assert jogo.scenes == [gs]
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    escolhe(jogo, "novo")
    assert jogo.scenes[0] is gs                         # o 1º aperto só avisa
    escolhe(jogo, "novo")
    assert jogo.scenes[0] is not gs and jogo.scenes[0].world.inv.money != 999


def test_continuar_carrega_o_save(jogo, tmp_path):
    w = World()
    w.inv.money = 321
    savefile.save(w, tmp_path / "save.json")
    jogo.abrir_menu()
    escolhe(jogo, "continuar")
    assert len(jogo.scenes) == 1 and jogo.scenes[0].world.inv.money == 321


def test_camera_comeca_enquadrada(jogo):
    cam = jogo.scenes[0].camera
    assert round(cam.to_screen(0, 0)[0]) == 640         # o canto do quarto no meio da tela, antes do 1º passo


@pytest.mark.comeco_real
def test_ronnie_entra_joga_a_mochila_e_nao_acha_nada(jogo):
    gs = jogo.scenes[0]
    roteiro.cena_vista(gs.world, "intro")
    assert not gs._no_quarto()
    falas, na_cama = [], []
    for i in range(60 * 60):
        top = jogo.scenes[-1]
        if top is not gs and i % 30 == 0:
            falas.append(top.falas[min(top.i, len(top.falas) - 1)])
        jogo.step([tecla(pygame.K_e)] if top is not gs and i % 30 == 0 else [tecla(pygame.K_w)], 1 / 60)
        if gs.chegada and gs.chegada.mochila_na_cama and not na_cama:
            na_cama.append((gs.player.x, gs.player.y))
        if roteiro.etapa(gs.world) == "pc_vitin" and jogo.scenes[-1] is gs:
            break
    assert roteiro.etapa(gs.world) == "pc_vitin" and gs.chegada is None and not gs.busy()
    assert na_cama and na_cama[0][0] > 4 and na_cama[0][1] < 2             # jogou ao lado da cama
    assert gs.player.dist_to_tile(0, 4) < 1.3                              # terminou do lado da mesa
    assert list(dict.fromkeys(falas)) == roteiro.FALAS_MESA + roteiro.FALAS_CORRE


def test_cena_tem_ritmo_em_vez_de_loop():
    from game import cenas_anim
    vistos = [cenas_anim.quadro("onibus", 3, i / 60) for i in range(60 * 8)]
    assert set(vistos) == {0, 1, 2} and vistos.count(0) > 0.7 * len(vistos)      # quase sempre parado
    assert vistos.count(1) < 0.1 * len(vistos)                                   # piscada é rápida
    assert {cenas_anim.quadro("atacadao", 2, i / 10) for i in range(80)} == {0, 1}   # arte incompleta: usa o que tem


def test_cidade_passa_atras_dos_vidros(jogo):
    from game import cenas_anim, historia
    for nome in ("onibus", "onibus_olhos"):
        frames = historia.load_scene(nome)
        telas = []
        for t in (0.0, 1.0):
            hud = pygame.Surface((640, 360), pygame.SRCALPHA)
            cenas_anim.desenhar(hud, nome, frames, t)
            telas.append(hud.get_at((600, 200))[:3])
            assert telas[-1] != (255, 0, 255)                              # vidro furado, sem magenta
        assert frames[0].get_at((600, 200)).a == 0
    assert jogo.scenes[0].sprites.moletom                                  # chega vestido da rua


def test_visitante_olha_para_o_ronnie(jogo):
    from game import encounters
    from game.dialogo import DialogScene
    gs = jogo.scenes[0]
    for quem, espelha in (("antonio", False), ("atravessador", False), ("porta", False), ("marta0", True)):
        assert DialogScene(jogo, gs, encounters.build(gs.world, quem)).espelha_visitante() == espelha
