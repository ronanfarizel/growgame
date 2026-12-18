r"""Converte a janela do quarto igual à de perto (BRIEFING_JANELA_QUARTO.md), dia e noite.

Uso:
    .venv\Scripts\python tools\janela_quarto.py <pasta com janela_quarto.png>

Mesmo método de tools/janela_varal.py (2 pedaços da parede da direita, 64x208 cisalhados), com as medidas desta
folha: tábua de ~37,5 px e a janela (cortina até o peitoril) em x 103-530 do quadro. A janela ocupa ~11,5 tábuas,
então o recorte pega 12 tábuas centradas nela (6 por pedaço; a tábua fica um pouco mais estreita que nas
paredes lisas, que têm 5 por pedaço). De noite, a parede em volta vem do quadro do dia (a da noite é mais escura).
Saem quarto_parede_dir_janela_grande_{dia|noite}_{0|1} (os nomes que o jogo já usa).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from janela_varal import frames_of  # noqa: E402
from piso_parede import shade, shear, SHADE, WW, WH  # noqa: E402

BOARD = 37.5
WIN_X = (103, 530)
BOARDS = 12
WIN_Y = (88, 532)               # do varão ao peitoril: de noite só isso vem do quadro da noite


def wall_pieces(tex: pygame.Surface) -> list[pygame.Surface]:
    span = round(BOARDS * BOARD)
    x0 = max(0, round((WIN_X[0] + WIN_X[1]) / 2 - span / 2))
    out = []
    for k in range(2):
        crop = tex.subsurface(pygame.Rect(x0 + k * span // 2, 0, span // 2, tex.get_height()))
        flat = pygame.transform.smoothscale(crop, (WW, WH))
        out.append(shear(shade(flat, SHADE["dir"]), "dir"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    world = ASSETS / "png" / "world"
    sheet = pygame.image.load(str(args.pasta / "janela_quarto.png")).convert()
    fr = frames_of(sheet)
    # a parede da noite da folha é mais escura que as outras paredes do quarto (o jogo escurece tudo por cima):
    # de noite usa a parede do dia e só a janela (varão, cortina, vão e peitoril) do quadro da noite
    night = fr["dia"].copy()
    win = pygame.Rect(WIN_X[0], WIN_Y[0], WIN_X[1] - WIN_X[0], WIN_Y[1] - WIN_Y[0])
    night.blit(fr["noite"], win, win)
    fr["noite"] = night
    for name, tex in fr.items():
        for k, piece in enumerate(wall_pieces(tex)):
            pygame.image.save(piece, str(world / f"quarto_parede_dir_janela_grande_{name}_{k}.png"))
    print("ok: janela do quarto (2 pedaços x dia/noite)")


if __name__ == "__main__":
    main()
