r"""Converte a folha do Ronnie sentado no PC (BRIEFING_RONNIE_SENTADO.md): 2 quadros, sentado e digitando.

Uso:
    .venv\Scripts\python tools\ronnie_sentado.py <pasta com ronnie_sentado.png>

Cada quadro (magenta, rótulo embaixo) vira world/quarto_cadeira_sentado_<n>.png em 128x144, o mesmo quadro da
cadeira do jogo (quarto_cadeira.png, 128x112) com 32 px a mais em cima para a cabeça. A escala é a que deixa a
base de rodinhas da folha com a largura da base da cadeira do jogo, e a base fica no mesmo lugar (centro e fundo):
quando ele senta, a cadeira não muda de lugar. A mesma escala e o mesmo deslocamento valem para os 2 quadros.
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
from inspecao_gemini import cut, magenta_box, shrink  # noqa: E402

WORLD = ASSETS / "png" / "world"
TOP = 32                       # procedural.SEAT_TOP
SIZE = (128, 112 + TOP)
BASE_ROWS = 0.10               # parte de baixo da figura usada para medir a base de rodinhas


def base(img: pygame.Surface) -> tuple[int, int, int]:
    """(x esquerdo, x direito, linha de baixo) das rodinhas: pixels opacos nos 10% de baixo da figura."""
    box = img.get_bounding_rect(min_alpha=1)
    y0 = box.bottom - max(1, int(box.h * BASE_ROWS))
    xs = [x for y in range(y0, box.bottom) for x in range(box.left, box.right) if img.get_at((x, y)).a]
    return min(xs), max(xs), box.bottom


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(args.pasta / "ronnie_sentado.png")).convert()
    w, h = sheet.get_size()
    frames = [cut(sheet, magenta_box(sheet, pygame.Rect(i * w // 2, 0, w // 2, h))) for i in range(2)]
    chair = pygame.image.load(str(WORLD / "quarto_cadeira.png"))
    cl, cr, cb = base(chair)
    fl, fr, fb = base(frames[0])
    k = (cr - cl) / (fr - fl)
    for i, f in enumerate(frames):
        small = shrink(f, k)
        out = pygame.Surface(SIZE, pygame.SRCALPHA)
        x = round((cl + cr) / 2 - (fl + fr) / 2 * k)
        y = round(cb + TOP - fb * k)
        out.blit(small, (x, y))
        if out.get_bounding_rect().top == 0:
            print(f"  aviso: quadro {i} encosta no topo (a cabeça pode ter sido cortada)")
        pygame.image.save(out, str(WORLD / f"quarto_cadeira_sentado_{i}.png"))
    print(f"ok: 2 quadros, escala {k:.3f}")


if __name__ == "__main__":
    main()
