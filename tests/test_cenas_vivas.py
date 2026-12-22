"""As cenas animadas dos momentos-chave: entram uma vez, na hora certa, e o jogo segue sem elas."""
import pygame
import pytest

from game import cenas_vivas as v, chama, roteiro, sons
from game.world import World
from main import Game


@pytest.fixture
def arte(monkeypatch):
    """Poses lisas: o teste não depende da arte."""
    def falsa(_arquivo):
        s = pygame.Surface((v.W, v.H))
        s.fill((90, 70, 60))
        return s
    monkeypatch.setattr(v, "pose_de", falsa)
    monkeypatch.setattr(chama, "pose_de", falsa)
    chama._preto_e_branco_de.cache_clear()
    yield
    chama._preto_e_branco_de.cache_clear()


def _roda(g, nome):
    for _ in range(200):
        g.step([], 1 / 30)
        if isinstance(g.scenes[-1], v.CenaViva):
            break
    assert isinstance(g.scenes[-1], v.CenaViva) and g.scenes[-1].cena == nome


@pytest.mark.parametrize("cena", list(v.CENAS))
def test_todo_instante_desenha_e_os_sons_existem(cena, arte):
    Game(headless=True)
    tela = pygame.Surface((v.W, v.H))
    for i, (_n, dur, fala, toques) in enumerate(v.CENAS[cena]):
        for k in (0.0, 0.3, 0.7, 0.999):
            v.quadro(tela, cena, i, dur * k)
        assert all(0 <= q < dur and s in sons.SONS for q, s in toques)
        assert "º" not in fala and "ª" not in fala


def test_cada_momento_pede_a_cena_uma_vez():
    w = World()
    w.instala_lampada(1)
    w.instala_lampada(1)
    assert w.stats["vivas"] == ["luzape"]
    w.stats["despejo"], w.pots[0].lamp = {"moral": "ok"}, 0           # na casa nova é outra cena
    w.instala_lampada(1)
    assert w.stats["vivas"] == ["luzape", "luz"]
    w = World()
    w.divida.update(paga=False, fechou=0, valor=50.0)
    w.inv.money = 80
    from game import divida
    divida.pay(w)
    assert "cartao" in w.stats["vivas"]
    assert World.from_dict(w.to_dict()).stats["vivas"] == w.stats["vivas"]


def test_a_cena_toca_volta_pro_quarto_e_nao_repete(arte):
    g = Game(headless=True)
    w = g.scenes[0].world
    w.pede_cena("luz")
    _roda(g, "luz")
    g.draw()
    for _ in range(int(sum(d for _n, d, _f, _s in v.CENAS["luz"]) * 30) + 30):
        g.step([], 1 / 30)
    assert not isinstance(g.scenes[-1], v.CenaViva)
    w.pede_cena("luz")
    assert not w.stats["vivas"]


def test_sem_arte_o_jogo_segue(monkeypatch):
    monkeypatch.setattr(v, "pose_de", lambda _a: None)
    w = World()
    w.pede_cena("luz")
    assert v.proxima(w) is None and not w.stats["vivas"]


@pytest.mark.parametrize("pula", (False, True))
def test_demissao_passa_pela_saida_e_volta_pra_casa(arte, pula):
    from game.historia import HistoriaScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro["cenas"] = ["demissao"]
    w.clock.day, w.clock.minutes = 3, 7 * 60
    tecla = lambda k: [pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0)]
    g.step([], 1 / 30)
    assert isinstance(g.scenes[-1], HistoriaScene)
    if pula:
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
    else:
        for _ in range(60):
            if isinstance(g.scenes[-1], v.CenaViva):
                break
            g.step(tecla(pygame.K_e), 0.1)
        assert g.scenes[-1].cena == "saida"
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
        assert isinstance(g.scenes[-1], HistoriaScene) and "Voltei pra casa" in g.scenes[-1].falas[0]
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
    assert roteiro.has(w, "demissao") and "demissao" not in w.roteiro["cenas"]


def test_o_primeiro_oleo_e_a_cena_do_quimico_e_o_segundo_nao(arte):
    from game.historia import TransicaoScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.stats["oleo"] = {"pediu": True, "vendidos": 0, "dia": -99}
    for vez in (1, 2):
        w.inv.frasco, w.inv.oleo = 1, 0
        w.inv.harvest = [{"genetic": "rapida", "grams": 5.0, "stars": 2}]
        c, r = w.planta.cadeira
        gs.player.x, gs.player.y = c + 0.5, r + 0.5
        gs.pick, gs.mouse_tile = "oleo", None
        gs.act()
        assert isinstance(g.scenes[-1], v.CenaViva if vez == 1 else TransicaoScene)
        for _ in range(900):
            if g.scenes[-1] is gs:
                break
            g.step([], 1 / 30)
        assert g.scenes[-1] is gs and w.inv.oleo == 1 and w.inv.frasco == 0
