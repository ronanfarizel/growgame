r"""Abre direto o minijogo de embalar, sem jogar até o dia 2 (para testar).

    .venv\Scripts\python tools\testar_embalar.py [--gramas 10]

Começa com 10 g a granel e 10 zip lock. Não salva nada. Esc fecha.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from main import FPS, Game  # noqa: E402
from game import roteiro  # noqa: E402
from game.embalar import EmbalarScene  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gramas", type=int, default=10)
    a = ap.parse_args()
    g = Game()
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    gs.chegada = None
    w.inv.harvest = [{"genetic": "prensado", "grams": float(a.gramas), "stars": 1}]
    w.inv.ziplock = a.gramas
    g.push(EmbalarScene(g, gs))
    while g.running and isinstance(g.scenes[-1], EmbalarScene):
        dt = min(g.clock.tick(FPS) / 1000, 0.1)
        g.step(pygame.event.get(), dt)
    pygame.quit()


if __name__ == "__main__":
    main()
