"""Ferramentas de pixel art: rampas de cor, dithering ordenado, contorno colorido e luz de borda."""
from __future__ import annotations

import zlib

import pygame

# Matriz de Bayer 4x4: decide, pixel a pixel, entre dois tons vizinhos da rampa
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def ramp(*hexes: str) -> list[pygame.Color]:
    """Rampa de cor do escuro para o claro."""
    return [pygame.Color(h) for h in hexes]


def bayer(x: int, y: int) -> float:
    return (BAYER[y & 3][x & 3] + 0.5) / 16


def pick(r: list[pygame.Color], v: float, x: int, y: int) -> pygame.Color:
    """Tom da rampa para o valor v (0 escuro, 1 claro), com dithering entre os dois tons vizinhos."""
    v = min(max(v, 0.0), 1.0) * (len(r) - 1)
    i = int(v)
    if i >= len(r) - 1:
        return r[-1]
    return r[i + 1] if v - i > bayer(x, y) else r[i]


def shade(c: pygame.Color, f: float) -> pygame.Color:
    return pygame.Color(min(255, int(c.r * f)), min(255, int(c.g * f)), min(255, int(c.b * f)), c.a)


def mix(a: pygame.Color, b: pygame.Color, t: float) -> pygame.Color:
    return pygame.Color(*(int(a[i] + (b[i] - a[i]) * t) for i in range(3)), 255)


def seed_of(*parts) -> int:
    """Semente estável entre execuções (hash() do Python muda a cada execução)."""
    return zlib.crc32("|".join(map(str, parts)).encode())


def finish(s: pygame.Surface, outline: float = 0.42, rim: float = 1.16) -> pygame.Surface:
    """Contorno colorido (tom escuro do vizinho) + borda de cima iluminada (luz da lâmpada)."""
    w, h = s.get_size()
    px = [[s.get_at((x, y)) for x in range(w)] for y in range(h)]
    out = s.copy()
    for y in range(h):
        for x in range(w):
            c = px[y][x]
            if c.a == 0:
                for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and px[ny][nx].a > 0:
                        out.set_at((x, y), shade(px[ny][nx], outline))
                        break
            elif rim and (y == 0 or px[y - 1][x].a == 0):
                out.set_at((x, y), shade(c, rim))
    return out
