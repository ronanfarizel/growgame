r"""Converte as cenas ilustradas do Gemini (BRIEFING_CENAS.md): introdução, elevador e fim da demo.

Uso:
    .venv\Scripts\python tools\cenas.py <pasta com intro.png, elevador.png e fim_demo.png>

- intro.png: 4 quadros 2x2, cada um dentro de uma moldura magenta fina com o rótulo embaixo
  -> cenas/intro_0..3.png (640x360, o jogo amplia x2 como o HUD).
- elevador.png, fim_demo.png: 1 quadro com moldura magenta e rótulo -> cenas/<nome>.png (1280x720).
O recorte é o de dentro da moldura, sem o rótulo, ajustado a 16:9.
As cenas ainda não entram no jogo: a parte de história (HISTORIA.md) espera o OK do Ronan.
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

INTRO_SIZE, FULL_SIZE = (640, 360), (1280, 720)
# Quadros medidos pelas linhas magenta destas folhas (1344x756): a luz clara no meio engana a busca automática.
INTRO_RECTS = [pygame.Rect(8, 7, 658, 339), pygame.Rect(678, 7, 659, 339),
               pygame.Rect(8, 383, 658, 340), pygame.Rect(678, 383, 659, 340)]
FULL_RECT = pygame.Rect(7, 7, 1330, 716)          # elevador e fim da demo: dentro da moldura, sem o rótulo


def to_16x9(sheet: pygame.Surface, r: pygame.Rect, size) -> pygame.Surface:
    """Corta o excesso (no meio) para 16:9 e redimensiona."""
    if r.w * 9 > r.h * 16:
        w = round(r.h * 16 / 9)
        r = pygame.Rect(r.x + (r.w - w) // 2, r.y, w, r.h)
    else:
        h = round(r.w * 9 / 16)
        r = pygame.Rect(r.x, r.y + (r.h - h) // 2, r.w, h)
    return pygame.transform.smoothscale(sheet.subsurface(r), size).convert_alpha()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    dst = ASSETS / "png" / "cenas"
    dst.mkdir(exist_ok=True)
    sheet = pygame.image.load(str(args.pasta / "intro.png")).convert()
    for i, r in enumerate(INTRO_RECTS):
        pygame.image.save(to_16x9(sheet, r, INTRO_SIZE), str(dst / f"intro_{i}.png"))
        print(f"  intro {i}: {r.w}x{r.h}")
    for name in ("elevador", "fim_demo"):
        sheet = pygame.image.load(str(args.pasta / f"{name}.png")).convert()
        r = FULL_RECT
        pygame.image.save(to_16x9(sheet, r, FULL_SIZE), str(dst / f"{name}.png"))
        print(f"  {name}: {r.w}x{r.h}")
    print("ok:", dst)


if __name__ == "__main__":
    main()
