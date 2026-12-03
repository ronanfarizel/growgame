"""Arte gerada por código: piso, paredes, vaso, mesa, timer e lâmpada."""
from __future__ import annotations

import pygame

from game.config import TILE_W, TILE_H, WALL_H

C = pygame.Color
FLOOR_A, FLOOR_B, FLOOR_EDGE, FLOOR_EDGE2 = C("#c9b28a"), C("#b9a078"), C("#e0cca4"), C("#8f7a56")
WALL_L, WALL_R, WALL_TRIM, WALL_BASE = C("#5d6b7a"), C("#4b5866"), C("#7d8c9b"), C("#38424d")
POT, POT_D, SOIL, SOIL_D = C("#b8653a"), C("#7f3f1e"), C("#4a3020"), C("#2e1d12")
WOOD, WOOD_D, WOOD_L = C("#8a5a34"), C("#5e3b20"), C("#a87444")
METAL, METAL_D, LIGHT = C("#9aa3ad"), C("#5f6770"), C("#fff2b0")


def floor_tile() -> pygame.Surface:
    s = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
    for y in range(TILE_H):
        half = (y + 1) * 2 if y < TILE_H // 2 else (TILE_H - y) * 2
        for x in range(TILE_W):
            dx = abs(x - (TILE_W - 1) / 2)
            if dx >= half:
                continue
            if dx > half - 2:
                col = FLOOR_EDGE if y < TILE_H // 2 else FLOOR_EDGE2
            else:
                col = FLOOR_A if (x // 4 + y // 2) % 2 == 0 else FLOOR_B
            s.set_at((x, y), col)
    return s


def draw_wall_segment(surf: pygame.Surface, p0, p1, left_side: bool) -> None:
    """Parede entre dois cantos da grade (já em coordenadas de tela)."""
    (x0, y0), (x1, y1) = p0, p1
    body = WALL_L if left_side else WALL_R
    poly = [(x0, y0), (x1, y1), (x1, y1 - WALL_H), (x0, y0 - WALL_H)]
    pygame.draw.polygon(surf, body, poly)
    pygame.draw.line(surf, WALL_TRIM, (x0, y0 - WALL_H), (x1, y1 - WALL_H))
    pygame.draw.line(surf, WALL_BASE, (x0, y0 - 1), (x1, y1 - 1))
    pygame.draw.line(surf, WALL_BASE, (x0, y0 - 2), (x1, y1 - 2))


def pot() -> pygame.Surface:
    """Vaso 16x10; a terra fica na linha 1."""
    s = pygame.Surface((16, 10), pygame.SRCALPHA)
    pygame.draw.ellipse(s, POT_D, (1, 0, 14, 4))
    pygame.draw.ellipse(s, SOIL, (2, 0, 12, 3))
    pygame.draw.polygon(s, POT, [(1, 2), (14, 2), (12, 9), (3, 9)])
    pygame.draw.line(s, POT_D, (2, 3), (13, 3))
    pygame.draw.line(s, POT_D, (3, 9), (12, 9))
    pygame.draw.line(s, SOIL_D, (5, 1), (10, 1))
    return s


def table() -> pygame.Surface:
    """Mesa de venda/loja 28x22, base no centro do tile."""
    s = pygame.Surface((28, 22), pygame.SRCALPHA)
    top = [(14, 2), (27, 8), (14, 14), (1, 8)]
    pygame.draw.polygon(s, WOOD_L, top)
    pygame.draw.polygon(s, WOOD, [(1, 8), (14, 14), (14, 17), (1, 11)])
    pygame.draw.polygon(s, WOOD_D, [(14, 14), (27, 8), (27, 11), (14, 17)])
    for x, y in ((3, 11), (14, 17), (25, 11)):
        pygame.draw.line(s, WOOD_D, (x, y), (x, y + 4))
    pygame.draw.rect(s, C("#2f7a3a"), (10, 5, 6, 3))     # caixinha de dinheiro
    pygame.draw.rect(s, C("#e8e1c8"), (17, 7, 4, 2))
    return s


def switch(on_12: bool) -> pygame.Surface:
    """Timer da lâmpada num poste, 10x20. Luz verde = 18/6, laranja = 12/12."""
    s = pygame.Surface((10, 20), pygame.SRCALPHA)
    pygame.draw.line(s, METAL_D, (5, 8), (5, 19))
    pygame.draw.rect(s, METAL, (1, 0, 8, 9))
    pygame.draw.rect(s, METAL_D, (1, 0, 8, 9), 1)
    pygame.draw.rect(s, C("#e8893a") if on_12 else C("#6cbf45"), (3, 2, 4, 3))
    return s


def lamp(level: int, on: bool) -> pygame.Surface:
    """Luminária pendurada, 30x12."""
    s = pygame.Surface((30, 12), pygame.SRCALPHA)
    pygame.draw.line(s, METAL_D, (15, 0), (15, 4))
    if level >= 2:
        pygame.draw.rect(s, METAL_D, (1, 4, 28, 5))
        pygame.draw.rect(s, LIGHT if on else METAL, (2, 8, 26, 2))
    else:
        pygame.draw.polygon(s, METAL, [(9, 4), (21, 4), (25, 9), (5, 9)])
        pygame.draw.rect(s, LIGHT if on else METAL_D, (10, 9, 10, 2))
    return s


def highlight_tile(color=(255, 255, 255, 90)) -> pygame.Surface:
    s = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
    pts = [(TILE_W // 2, 0), (TILE_W - 1, TILE_H // 2), (TILE_W // 2, TILE_H - 1), (0, TILE_H // 2)]
    pygame.draw.polygon(s, color, pts, 1)
    return s
