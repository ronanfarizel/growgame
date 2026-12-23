"""Ronnie do quarto: gestos das ferramentas, fumar em 4 tempos e reações (venda e calor)."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from main import Game  # noqa: E402
from game import ui  # noqa: E402
from game.assets import Sprites  # noqa: E402
from game.config import SMOKE_SECONDS  # noqa: E402


def _game():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.show_help = False
    gs.world.inv.prensado = 3
    gs.world.pots[0].soil, gs.world.pots[0].soil_cycles = "vegetal", 1
    return g, gs


def _use(gs, tool: str):
    pot = gs.world.pots[0]
    gs.target = lambda: (pot.col, pot.row)
    gs.tool = tool
    gs.act()
    return pot


def test_arte_nova_carregada():
    _, gs = _game()
    s = gs.sprites
    for name in ("regar", "adubar", "plantar", "colher", "dichavar", "comemora", "ansioso"):
        assert name in s.actions
    assert s.smoke_custom and len(s.smoke) == 4
    assert s.player_idle["o"][0].get_size() == (64, 96)


def test_parado_de_lado_fica_de_perfil_e_pisca():
    """Ao parar de andar de lado a cabeça não pula; de vez em quando ele pisca, de regata ou de moletom."""
    pygame.init()
    pygame.display.set_mode((8, 8))
    s = Sprites()

    def cabeca(img):                                          # coluna da nuca e do nariz, e a linha do cabelo
        r = img.get_bounding_rect()
        c = img.subsurface((0, r.y, img.get_width(), 26)).get_bounding_rect()
        return c.x, c.right, r.y

    for d in ("l", "o"):
        for andando, parado in ((s.player[d, 0], s.idle(d, 0.0)), (s.moletom[d, 0], s.vestido(d, None, 0.0))):
            assert all(abs(a - b) <= 1 for a, b in zip(cabeca(andando), cabeca(parado)))
        assert s.idle(d, 3.05) is s.pisca[d, False] and s.vestido(d, None, 3.05) is s.pisca[d, True]
        assert s.idle(d, 3.2) is not s.pisca[d, False]


def test_plantar_e_regar_tocam_gesto_e_param_o_boneco():
    g, gs = _game()
    gs.world.inv.seeds["rapida"] = 1
    pot = _use(gs, "semente:rapida")
    assert pot.plant is not None and gs.action[0] == "plantar"
    while gs.passo is not None:                  # antes, o passo até o lado do vaso
        g.step([], 1 / 60)
    x = gs.player.x
    gs.held.add("l")
    for _ in range(10):
        g.step([], 1 / 60)
    assert gs.player.x == x                      # durante o gesto não anda
    gs.held.clear()                              # senão, livre, ele anda até a cama
    for _ in range(60):
        g.step([], 1 / 60)
    assert gs.action is None
    pot.plant.water = 0.1                        # entrou na vega: pede água
    _use(gs, "regador")
    assert gs.action[0] == "regar"


def test_ferramenta_que_falha_nao_toca_gesto():
    _, gs = _game()
    _use(gs, "regador")                          # vaso vazio: "Vaso vazio..."
    assert gs.action is None


def test_fumar_passa_pelos_quadros_e_solta_sementes():
    g, gs = _game()
    gs.tool = "prensado"
    before = gs.world.inv.prensado
    gs.act()
    seen = set()
    for _ in range(int(SMOKE_SECONDS * 60) + 5):
        if gs.smoke_t >= 0:
            seen.add(id(gs._smoke_frame()))
        g.step([], 1 / 60)
    s = gs.sprites
    assert {id(f) for f in s.smoke[1:]} <= seen and {id(f) for f in s.actions["dichavar"]} <= seen
    assert {id(f) for f in s.fumar.values()} <= seen          # a chama, a brasa acendendo e o relaxo
    assert gs.smoke_t < 0 and gs.world.inv.prensado == before - 1


def test_reacoes_venda_e_calor():
    g, gs = _game()
    gs.world.events.append("Magrão recebeu e pagou $ 40.")
    g.step([], 1 / 60)
    assert gs.action and gs.action[0] == "comemora"
    gs.action = None
    gs.world.market.heat = 45                    # cruzou 40
    g.step([], 1 / 60)
    assert gs.action and gs.action[0] == "ansioso"
    gs.action = None
    g.step([], 1 / 60)
    assert gs.action is None                     # só na hora que cruza


def test_fumar_fumaca_sai_da_boca_e_os_pes_ficam():
    from game import gestos
    assert abs(gestos.duracao(gestos.FUMAR) - SMOKE_SECONDS) < 1e-6
    g, gs = _game()
    s = gs.sprites
    pes = lambda im: pygame.image.tobytes(im.subsurface((0, 64, 96, 32)), "RGBA")
    assert pes(s.fumar["traga", 2]) == pes(s.smoke[1]) and pes(s.fumar["solta", 0]) == pes(s.smoke[3])
    assert s.smoke[2].get_at((68, 30)).a == 0                  # a nuvem desenhada saiu
    gs.start_smoke()
    nasceu = []
    solta = gs.fx.solta
    gs.fx.solta = lambda tipo, x, y, *a, **k: (nasceu.append((round(gs.smoke_t, 2), tipo, x, y)), solta(tipo, x, y, *a, **k))
    while gs.smoke_t >= 0:
        g.step([], 1 / 60)
    boca = gs._sprite_px(*gestos.BOCA)
    baforada = [n for n in nasceu if n[1] == "fumaca"]
    assert len(baforada) > 15 and all(n[2:] == boca for n in baforada)
    assert all(2.7 <= n[0] < 3.6 or 4.7 <= n[0] < 5.5 for n in baforada)
    for _ in range(180):
        g.step([], 1 / 60)
    assert not gs.fx.p                                        # e some
