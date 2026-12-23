r"""Cenas de tela cheia do Gemini (22 e 23/12) -> assets/png/cenas/*.png em 640x360.

    .venv\Scripts\python tools\cenas_gemini.py <imagem.png> cama_madrugada          uma cena
    .venv\Scripts\python tools\cenas_gemini.py <prancha 2x2.png> cartao_0 cartao_1 cartao_2 cartao_3 --folga

--folga: a cabeça veio colada em cima e as barras pretas da cena cortavam o cabelo. A figura entra em 90% e o fundo escuro
das bordas é esticado em volta.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from cenas import INTRO_SIZE, to_16x9  # noqa: E402
from game.config import ASSETS  # noqa: E402


def com_folga(img: pygame.Surface, r: pygame.Rect) -> pygame.Surface:
    (W, H), (w, h), (x, y) = INTRO_SIZE, (576, 324), (32, 27)
    s = pygame.Surface(INTRO_SIZE)
    dentro = to_16x9(img, r, (w, h)).convert()
    s.blit(dentro, (x, y))
    for origem, destino in (((x, y, w, 6), (x, 0, w, y)), ((x, y + h - 1, w, 1), (x, y + h, w, H - y - h)),
                            ((x, 0, 4, H), (0, 0, x, H)), ((x + w - 4, 0, 4, H), (x + w, 0, W - x - w, H))):
        tira = s.subsurface(origem).copy()
        s.blit(pygame.transform.smoothscale(tira, destino[2:]), destino[:2])
    return s.convert_alpha()


def main(entrada: str, *nomes: str) -> None:
    folga, nomes = "--folga" in nomes, [n for n in nomes if n != "--folga"]
    pygame.init()
    pygame.display.set_mode((1, 1))
    img = pygame.image.load(entrada).convert()
    lado = 1 if len(nomes) == 1 else 2
    w, h = img.get_width() // lado, img.get_height() // lado
    for n, nome in enumerate(nomes):
        r = pygame.Rect(n % lado * w, n // lado * h, w, h)
        quadro = com_folga(img, r) if folga else to_16x9(img, r, INTRO_SIZE)
        pygame.image.save(quadro, str(ASSETS / "png" / "cenas" / f"{nome}.png"))
        print(nome)


if __name__ == "__main__":
    main(*sys.argv[1:])
