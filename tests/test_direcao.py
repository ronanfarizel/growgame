"""O que saiu de docs/DIRECAO.md (21/12): previsão da colheita, "durma pra colher" e a dica para quem travou."""
import pygame

from game import guia, roteiro
from game.plant import Plant
from game.world import World


def _mundo_com_planta(gen="rapida"):
    w = World()
    w.roteiro = roteiro.done_state()
    w.pots[0].soil = True
    w.pots[0].plant = Plant(gen)
    w.inv.tesoura = True
    return w


def test_horas_ate_pronta_bate_com_o_crescimento():
    p = Plant("rapida")
    p.water = 1.0
    previsto = p.horas_ate_pronta()
    assert previsto == p.cycle_hours()
    h = 0
    while not p.harvestable:
        p.water, p.nutrients = 1.0, 1.0
        p.tick_hour()
        h += 1
    assert h == previsto and p.horas_ate_pronta() == 0


def test_de_dia_mostra_quando_fica_pronta():
    w = _mundo_com_planta()
    w.clock.day, w.clock.minutes = 3, 10 * 60
    assert " · pronta ~20h" == guia.quando(w)


def test_de_noite_vira_durma_pra_colher():
    w = _mundo_com_planta()
    w.clock.day, w.clock.minutes = 3, 21 * 60
    pl = w.pots[0].plant
    while pl.horas_ate_pronta() > 5:
        pl.water, pl.nutrients = 1.0, 1.0
        pl.tick_hour()
    pl.water = 1.0                                      # mudou de fase com sede: regar vem antes (certo)
    obj = guia.atual(w)
    assert obj.id == "durma_colher" and obj.alvo == "cama" and "madrugada" in obj.texto
    w.clock.minutes = 15 * 60                                  # de tarde não dá pra dormir: só a previsão
    assert guia.atual(w).id != "durma_colher"


def test_jogador_travado_recebe_dica_no_maximo_3_vezes():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.chegada = None
    gs.world.roteiro = roteiro.done_state()
    obj = guia.Objetivo("regar", "A planta tá com sede: regador (tecla 2) e E", ("vaso", 0))
    dicas = 0
    for _ in range(int(600 / 0.5)):                     # 10 minutos reais parado no mesmo objetivo
        antes = len(gs.banner_queue)
        gs._travado_step(obj, 0.5)
        dicas += len(gs.banner_queue) > antes
    assert dicas == gs.TRAVADO_MAX == 3
    assert any("Dica: A planta tá com sede" in b[2] for b in gs.banner_queue)
    espera = guia.Objetivo("crescendo", "espere", espera=True)
    gs._travado_step(espera, 0.5)
    for _ in range(400):
        gs._travado_step(espera, 0.5)
    assert gs.travado_pistas.get("crescendo", 0) == 0     # esperar não é estar travado
