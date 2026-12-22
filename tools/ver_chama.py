r"""Ver a cena da chama (game/chama.py) sem jogar, ou gravar os quadros para revisar.

    .venv\Scripts\python tools\ver_chama.py                       abre a janela com som (E passa, Esc sai)
    .venv\Scripts\python tools\ver_chama.py --folha saida.png     uma folha com vários instantes de cada batida
    .venv\Scripts\python tools\ver_chama.py --folha saida.png --so olhos --colunas 6

Não lê nem grava o save.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--folha", default="")
ap.add_argument("--so", default="", help="batidas separadas por vírgula")
ap.add_argument("--colunas", type=int, default=4)
a = ap.parse_args()
if a.folha:
    os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pygame  # noqa: E402

from game import chama  # noqa: E402
from game.historia import legenda  # noqa: E402
from main import Game  # noqa: E402

g = Game(headless=bool(a.folha))
if a.folha:
    quais = [(n, d, f) for (n, d, _f, _s), f in zip(chama.BATIDAS, chama.falas(g.scenes[0].world)) if not a.so or n in a.so.split(",")]
    lw, lh = 480, 270
    folha = pygame.Surface((lw * a.colunas, lh * len(quais)))
    tela = pygame.Surface((chama.W, chama.H))
    for j, (nome, dur, fala) in enumerate(quais):
        for i in range(a.colunas):
            chama.quadro(tela, nome, dur * (i + 0.5) / a.colunas, dur)
            if fala:
                legenda(tela, fala)
            folha.blit(pygame.transform.smoothscale(tela, (lw - 2, lh - 2)), (i * lw, j * lh))
    pygame.image.save(folha, a.folha)
else:
    fim = []
    g.push(chama.ChamaScene(g, g.scenes[0], lambda: fim.append(1)))
    pygame.display.set_caption("GrowGame: a chama   E passa   Esc sai")
    relogio = pygame.time.Clock()
    while not fim and g.running:
        g.step(pygame.event.get(), min(relogio.tick(60) / 1000, 0.1))
pygame.quit()
