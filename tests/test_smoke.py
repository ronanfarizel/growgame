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
    script = {
        1: [key(pygame.K_h)],                       # esconde a ajuda
        2: [key(pygame.K_4)],                       # semente rápida
        3: [key(pygame.K_a)], 60: [key(pygame.K_a, False), key(pygame.K_w)],
        120: [key(pygame.K_w, False)],
        121: [key(pygame.K_e)],                     # planta se estiver perto
        122: [key(pygame.K_2)], 123: [key(pygame.K_e)],
        130: [key(pygame.K_F2)], 131: [key(pygame.K_F2)],
        300: [key(pygame.K_d)], 420: [key(pygame.K_d, False)],
    }
    for f in range(600):
        g.step(script.get(f, []), 1 / 60)
        if f == 250:
            g.screenshot("fumaca_jogo.png")
    gs.world.inv.harvest.append({"genetic": "rapida", "grams": 10.0, "stars": 2})
    g.push(__import__("game.scenes", fromlist=["ShopScene"]).ShopScene(g, gs))
    g.step([], 1 / 60)
    g.screenshot("fumaca_loja.png")
    assert g.running
    pygame.quit()
