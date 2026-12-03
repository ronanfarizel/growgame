"""Conversão grade <-> tela na projeção isométrica 2:1.

Convenção: o tile (c, r) ocupa a grade [c, c+1) x [r, r+1).
O canto (gx, gy) da grade cai na tela em ((gx - gy) * TILE_W/2, (gx + gy) * TILE_H/2),
antes do deslocamento da câmera.
"""
from __future__ import annotations

import math

from game.config import TILE_W, TILE_H

HW, HH = TILE_W / 2, TILE_H / 2


def grid_to_screen(gx: float, gy: float) -> tuple[float, float]:
    return (gx - gy) * HW, (gx + gy) * HH


def screen_to_grid(sx: float, sy: float) -> tuple[float, float]:
    a, b = sx / HW, sy / HH
    return (a + b) / 2, (b - a) / 2


def tile_at(sx: float, sy: float) -> tuple[int, int]:
    gx, gy = screen_to_grid(sx, sy)
    return math.floor(gx), math.floor(gy)


def tile_center(c: int, r: int) -> tuple[float, float]:
    return c + 0.5, r + 0.5


def depth(gx: float, gy: float) -> float:
    """Quem tem a base mais "para baixo" na tela é desenhado por último."""
    return gx + gy


# Direções de movimento alinhadas à tela, convertidas para a grade.
# Na tela "para cima" = (-1, -1) na grade; "para a direita" = (+1, -1).
_S = 1 / math.sqrt(2)
SCREEN_DIRS = {
    "n": (-_S, -_S), "s": (_S, _S),
    "l": (_S, -_S), "o": (-_S, _S),
}
