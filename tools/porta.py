r"""Converte a folha da porta (BRIEFING_PORTA.md) em pedaços da parede da esquerda do quarto.

Uso:
    .venv\Scripts\python tools\porta.py <pasta com porta.png>

A folha tem 4 quadros lado a lado (fechada, fresta, meio aberta, aberta), cada um numa moldura magenta com o
rótulo embaixo. Cada quadro é a parede da altura toda com a porta no meio: reduzo para a altura reta da parede
(176), corto 64 px centrados na porta e cisalho como a parede da esquerda (mesmo método de tools/piso_parede.py).
Saída: world/quarto_parede_esq_porta_0..3.png (64x208).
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
from piso_parede import inner_rect, shade, shear, SHADE, WW, WH, INSET  # noqa: E402

COLS, LABEL = 4, 0.965     # a moldura de baixo fica logo acima do rótulo
FRAMES = 4


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(args.pasta / "porta.png")).convert()
    w, h = sheet.get_size()
    rects = []
    for i in range(FRAMES):
        cell = pygame.Rect(i * w // COLS, 0, w // COLS, int(h * LABEL))
        rects.append(inner_rect(sheet, cell).inflate(-2 * INSET, -2 * INSET))
    ch = min(r.h for r in rects)                    # mesma altura nos 4 (a porta não pode pular)
    cw = round(ch * WW / WH)
    dst = ASSETS / "png" / "world"
    for i, r in enumerate(rects):
        crop = sheet.subsurface(pygame.Rect(r.centerx - cw // 2, r.top, cw, ch))
        flat = pygame.transform.smoothscale(crop, (WW, WH)).convert_alpha()
        pygame.image.save(shear(shade(flat, SHADE["esq"]), "esq"), str(dst / f"quarto_parede_esq_porta_{i}.png"))
    print(f"ok: {FRAMES} quadros da porta ({cw}x{ch} da folha -> {WW}x{WH}) em {dst}")


if __name__ == "__main__":
    main()
