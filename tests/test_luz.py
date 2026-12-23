"""A luz do quarto e o interruptor (game/luz.py)."""
import pygame
import pytest

from game import despejo, luz, roteiro, save
from game.world import World
from main import Game


@pytest.fixture
def gs():
    g = Game(headless=True)
    s = g.scenes[0]
    s.world.roteiro = roteiro.done_state()
    s.chegada = None
    s.world.clock.minutes = 22 * 60
    yield s
    luz.NOVA = True


def _foto(gs) -> pygame.Surface:
    gs.draw(gs.game.canvas, gs.game.hud)
    return gs.game.canvas.copy()


def _claro(img, gs, gx, gy) -> int:
    x, y = gs.camera.to_screen(gx, gy)
    return sum(sum(img.get_at((x + dx, y + dy))[:3]) for dx in range(-8, 9, 4) for dy in range(-4, 5, 4))


def _no_interruptor(gs) -> None:
    gs.player.x, gs.player.y = 1.3, luz.lugar_do_interruptor(gs.pl) + 0.3
    gs.pick = "interruptor"


@pytest.mark.parametrize("casa", ["predio", "quartinho"])
def test_interruptor_acende_e_apaga(gs, casa):
    if casa == "quartinho":
        despejo.aplicar(gs.world)
        despejo.estado(gs.world)["chama"] = True
        gs.set_world(gs.world)
        gs.chegada = None
        gs.world.clock.minutes = 22 * 60
    gs.world.pending_encounter = None
    _no_interruptor(gs)
    assert "interruptor" in gs.options() and gs.world.luz_acesa
    acesa = _claro(_foto(gs), gs, 4.2, 4.2)
    gs.act()
    assert not gs.world.luz_acesa and gs.nome_da_acao("interruptor") == "Acender a luz"
    assert _claro(_foto(gs), gs, 4.2, 4.2) < acesa * 0.8
    gs.act()
    assert gs.world.luz_acesa
    gs.player.x, gs.player.y = 4.5, 4.5
    assert "interruptor" not in gs.options()


def test_a_luz_apagada_fica_no_save_e_save_antigo_acende(tmp_path):
    w = World()
    w.mexe_luz()
    assert not save.load(save.save(w, tmp_path / "s.json")).luz_acesa
    w.stats.pop("luz_teto")
    assert save.load(save.save(w, tmp_path / "s.json")).luz_acesa


def test_a_lampada_ilumina_em_volta_e_nao_mexe_fora_do_quarto(gs):
    w = gs.world
    w.mexe_luz()
    w.pots[0].lamp = 0
    sem = _foto(gs)
    w.pots[0].lamp = 1
    com = _foto(gs)
    c, r = w.pots[0].col, w.pots[0].row
    assert _claro(com, gs, c + 0.5, r + 1.4) > _claro(sem, gs, c + 0.5, r + 1.4) * 1.15
    assert com.get_at((4, 4)) == sem.get_at((4, 4)) == (20, 17, 22, 255)


def test_a_sombra_do_ronnie_foge_da_lampada(gs):
    fonte = (2.5, 2.5, luz.ALTURA, 1)
    for bx, by in ((4, 2.5), (1, 2.5), (2.5, 4), (3.5, 3.5)):
        pe, cabeca = luz.projeta([(0, 0), (0, 80)], fonte, (bx, by))
        d = lambda p: ((p[0] - 2.5) ** 2 + (p[1] - 2.5) ** 2) ** 0.5  # noqa: E731
        assert abs(pe[0] - bx) + abs(pe[1] - by) < 1e-9 and d(pe) + 0.3 < d(cabeca) <= d(pe) + 2.21


def test_luar_so_de_noite_com_a_janela_aberta(gs):
    w = gs.world
    w.mexe_luz()
    chao = gs._vao(6 + 4)[1]
    x, y = (round(sum(p[i] for p in chao) / 4) for i in (0, 1))

    def azul() -> int:
        s = pygame.Surface(gs.game.canvas.get_size())
        gs.luz._luar(s)
        return max(s.get_at((x + dx, y))[2] for dx in (-20, 20))
    assert azul() > 40
    w.stats["janela_fechada"] = True
    assert azul() == 0
    w.stats["janela_fechada"] = False
    w.clock.minutes = 12 * 60
    assert azul() == 0


def test_luz_simples_continua_funcionando(gs):
    nova = pygame.image.tobytes(_foto(gs), "RGB")
    luz.NOVA = False
    assert pygame.image.tobytes(_foto(gs), "RGB") != nova


def test_opcao_da_luz_fica_guardada(tmp_path):
    from game import video
    v = video.Video()
    v.luz_nova = False
    v.salvar(tmp_path / "o.json")
    v2 = video.Video()
    v2.carregar(tmp_path / "o.json")
    assert not v2.luz_nova
