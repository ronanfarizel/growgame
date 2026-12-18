"""Roda o jogo sem janela por 600 quadros com entradas simuladas e salva um screenshot."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from main import Game  # noqa: E402


def key(k, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=k, mod=0, unicode="")


def test_fumaca():
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.inv.prensado = 3                       # como se já tivesse comprado o tijolinho do Antonio
    gs.world.pots[0].soil, gs.world.pots[0].soil_cycles = "vegetal", 1
    gs.world.stats["historia"] = True               # a história da janela tem teste próprio (test_historia)
    script = {
        1: [key(pygame.K_h)],                       # esconde a ajuda
        2: [key(pygame.K_5)], 3: [key(pygame.K_e)],  # prensado: dichava e fuma (4 s)
        280: [key(pygame.K_6)],                     # semente do prensado
        282: [key(pygame.K_a)], 300: [key(pygame.K_a, False), key(pygame.K_w)],
        340: [key(pygame.K_w, False)],
        341: [key(pygame.K_e)],                     # planta se estiver perto
        342: [key(pygame.K_2)], 343: [key(pygame.K_e)],
        350: [key(pygame.K_F2)], 351: [key(pygame.K_F2)],
        400: [key(pygame.K_d)], 460: [key(pygame.K_d, False)],
    }
    for f in range(600):
        g.step(script.get(f, []), 1 / 60)
        if f == 100:
            g.screenshot("fumaca_fumando.png")
        if f == 250:
            g.screenshot("fumaca_jogo.png")
    assert gs.world.inv.prensado == 2 and gs.world.inv.seeds["prensado"] >= 1
    gs.world.inv.harvest.append({"genetic": "rapida", "grams": 10.0, "stars": 2})
    from game.pc import PCScene
    g.push(PCScene(g, gs))
    for f in range(100):                          # boot
        g.step([], 1 / 60)
    g.screenshot("fumaca_pc.png")
    g.step([key(pygame.K_e)], 1 / 60)              # abre a Feira
    g.screenshot("fumaca_feira.png")
    g.step([key(pygame.K_s)], 1 / 60)              # desce do Antonio para o atravessador
    g.step([key(pygame.K_e)], 1 / 60)              # vende o lote
    assert not gs.world.inv.harvest
    g.step([key(pygame.K_ESCAPE)], 1 / 60)
    g.step([key(pygame.K_s)], 1 / 60)
    g.step([key(pygame.K_e)], 1 / 60)              # abre a Loja
    g.screenshot("fumaca_loja.png")
    g.step([key(pygame.K_ESCAPE)], 1 / 60)
    g.step([key(pygame.K_ESCAPE)], 1 / 60)         # desliga
    assert g.scenes[-1] is gs
    assert g.running
    pygame.quit()
