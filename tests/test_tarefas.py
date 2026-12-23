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
    for _ in range(15):                                            # o respiro entre o gesto e o pensamento
        if gs.respiro is not None:
            g.step([], 1 / 30)
    assert gs.respiro is None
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


def test_cafe_e_louca_tem_quadros_som_e_fala_so_no_fim(monkeypatch):
    from game import gestos, sons
    from main import Game
    assert abs(gestos.duracao(gestos.CAFE) - 3.8) < 1e-6 and abs(gestos.duracao(gestos.LOUCA) - 3.0) < 0.01
    g = Game(headless=True)
    gs = g.scenes[0]
    verde = [c for nome in ("cafe", "louca") for q in gs.sprites.actions[nome] for x in range(56, 96) for y in range(56, 80)
             if (c := q.get_at((x, y))).a and c.g > c.r + 20 and c.g > c.b + 20 and c != pygame.Color("#4f9a4a")]
    assert not verde                                          # nenhum pedaço do regador na mão
    tocou = []
    monkeypatch.setattr(sons, "play", tocou.append)
    for lugar, nome, som, vezes in (("fogareiro", "cafe", "gole", 1), ("pia", "louca", "tim", 3)):
        t, fim = gs.pl.lugar(lugar), []
        gs.player.x, gs.player.y = gs.pl.frente(t)
        gs.na_bancada(t, nome, gestos.duracao(gestos.GESTOS[nome]), lambda: fim.append(tocou.count(som)))
        fogo = 0
        for _ in range(400):
            g.step([], 1 / 60)
            fogo += gs.fogo_aceso()
            if fim:
                break
        assert fim == [vezes] and not gs.busy() and (fogo > 60) == (nome == "cafe")
