"""O domingo de tarde: louça, café, foto da planta; e o canto da geladeira sempre livre."""
import pygame

from game import guia, momentos, quarto, roteiro, tarefas
from game.plant import Plant
from game.world import World
from main import Game


def _domingo(w):
    w.roteiro = roteiro.done_state()
    w.roteiro["etapa"] = "crescer2"
    w.roteiro["flags"].append("atrav")
    w.clock.day, w.clock.minutes = 2, 14 * 60
    w.stats["quarto"] = {"lixo": list(quarto.PECAS), "mao": None}
    w.add_pot()
    w.pots[0].soil, w.pots[0].soil_cycles = "vegetal", 1
    w.pots[0].plant = Plant("rapida")
    w.inv.regador, w.inv.agua = True, 2
    return w


def _faz(g, gs, tile):
    gs.player.x, gs.player.y = 1.4, 1.5
    gs.pick, gs.mouse_tile = tile, None
    gs.act()
    assert gs.busy() and gs.bancada_t
    for _ in range(300):
        g.step([], 1 / 30)
        if gs.bancada_t is None:
            break
    assert gs.bancada_t is None and gs.usando is None and gs.action is None
    while g.scenes[-1] is not gs:
        g.pop()


def test_louca_cafe_e_foto_na_tela():
    g = Game(headless=True)
    gs = g.scenes[0]
    w = _domingo(gs.world)
    assert guia.atual(w).espera and guia.opcional(w).alvo == ("piso", *quarto.PIA)
    assert quarto.rotulo(w, quarto.PIA) == "Lavar a louça"
    _faz(g, gs, quarto.PIA)
    assert tarefas.feitas(w) == ["louca"] and quarto.rotulo(w, quarto.PIA) == "Encher o regador"
    assert quarto.rotulo(w, quarto.FOGAREIRO) == "Passar um café"
    _faz(g, gs, quarto.FOGAREIRO)
    assert tarefas.ritmo(w) > 1 and tarefas.ativa(w) is None and not tarefas.pode_cafe(w)
    w.stats["momentos"] = {"antonio_dom": "foto"}
    assert guia.opcional(w).alvo == ("vaso", 0)
    gs._olhar_planta(w.pots[0])
    assert "foto" in tarefas.feitas(w)


def test_encher_tem_gesto_proprio():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    gs.world.inv.regador, gs.world.inv.agua = True, 0
    assert len(gs.sprites.actions["encher"]) == 4
    _faz(g, gs, quarto.PIA)
    assert gs.world.inv.agua > 0


def test_com_regador_vazio_a_pia_enche_primeiro():
    w = _domingo(World())
    w.inv.agua = 0
    assert quarto.rotulo(w, quarto.PIA) == "Encher o regador"


def test_dona_marta_so_vem_com_o_cafe_passado():
    w = _domingo(World())
    momentos.tick(w, 2 * 24 + 14)
    assert momentos.na_porta(w) is None
    tarefas.fazer(w, "louca")
    tarefas.tomar_cafe(w)
    momentos.tick(w, 2 * 24 + 15)
    assert momentos.na_porta(w).id == "acucar"


def test_canto_da_geladeira_fica_livre():
    w = World()
    w.roteiro = roteiro.done_state()
    w.stats["janela_fechada"] = True
    assert (1, 1) not in w.lugares_do_vaso()
