"""Retratos dos encontros (128x176, de frente, do peito para cima).

Usa assets/png/retratos/<nome>.png quando existir. Enquanto não tiver arte, desenha um busto simples por código
(64x88 ampliado x2), só para o diálogo funcionar.
"""
from __future__ import annotations

import pygame

from game.config import ASSETS

SIZE = (128, 176)
C = pygame.Color
_cache: dict[str, pygame.Surface] = {}

# cor da pele, roupa, cabelo/capacete e um detalhe por personagem
LOOKS = {
    "eu": {"pele": "#c98d62", "roupa": "#3f5a35", "cabelo": "#2b211b", "extra": "capuz"},
    "motoboy": {"pele": "#9a6440", "roupa": "#c8601e", "cabelo": "#1f2430", "extra": "capacete"},
    "vizinha": {"pele": "#e2b28a", "roupa": "#7a4a8c", "cabelo": "#b9b4ae", "extra": "oculos"},
    "comprador": {"pele": "#b47a50", "roupa": "#2f4f7a", "cabelo": "#3a2a1e", "extra": "bone"},
}


def portrait(name: str) -> pygame.Surface:
    if name not in _cache:
        path = ASSETS / "png" / "retratos" / f"{name}.png"
        img = pygame.image.load(str(path)) if path.exists() else None
        if img is None or img.get_size() != SIZE:
            img = pygame.transform.scale(_draw(LOOKS.get(name, LOOKS["comprador"])), SIZE)
        _cache[name] = img
    return _cache[name]


def _shade(col: str, f: float) -> pygame.Color:
    c = C(col)
    return C(max(0, min(255, int(c.r * f))), max(0, min(255, int(c.g * f))), max(0, min(255, int(c.b * f))))


def _draw(look: dict) -> pygame.Surface:
    s = pygame.Surface((64, 88), pygame.SRCALPHA)
    out = C("#141218")
    skin, cloth, hair = look["pele"], look["roupa"], look["cabelo"]
    # ombros e peito
    pygame.draw.ellipse(s, out, (2, 58, 60, 46))
    pygame.draw.ellipse(s, C(cloth), (4, 60, 56, 44))
    pygame.draw.ellipse(s, _shade(cloth, 0.75), (4, 72, 56, 32))
    # pescoço
    pygame.draw.rect(s, out, (24, 46, 16, 16))
    pygame.draw.rect(s, _shade(skin, 0.8), (25, 46, 14, 15))
    # cabeça
    head = pygame.Rect(16, 16, 32, 38)
    pygame.draw.ellipse(s, out, head.inflate(2, 2))
    pygame.draw.ellipse(s, C(skin), head)
    pygame.draw.ellipse(s, _shade(skin, 0.85), (head.x + 18, head.y + 6, 14, 30))
    # olhos e boca
    for x in (25, 36):
        pygame.draw.rect(s, out, (x, 33, 3, 3))
    pygame.draw.line(s, _shade(skin, 0.55), (29, 45), (35, 45))
    extra = look["extra"]
    if extra == "capuz":
        pygame.draw.arc(s, out, (8, 6, 48, 60), 0.2, 2.95, 9)
        pygame.draw.arc(s, C(cloth), (9, 7, 46, 58), 0.25, 2.9, 7)
        pygame.draw.rect(s, C(hair), (22, 46, 20, 6))           # barba
        pygame.draw.line(s, out, (32, 62), (32, 88), 1)          # zíper do moletom
    elif extra == "capacete":
        pygame.draw.ellipse(s, out, (11, 6, 42, 34))
        pygame.draw.ellipse(s, C(hair), (12, 7, 40, 32))
        pygame.draw.rect(s, C(hair), (12, 22, 40, 8))
        pygame.draw.rect(s, C("#5a8aa0"), (16, 26, 32, 5))       # viseira levantada
        pygame.draw.line(s, C("#f2eee4"), (20, 12), (30, 9), 2)
    elif extra == "oculos":
        for dx in (-3, 3):
            for cx in range(14 + dx, 52 + dx, 7):
                pygame.draw.circle(s, C(hair), (cx, 17), 6)
        for x in (23, 34):
            pygame.draw.rect(s, out, (x, 31, 8, 7), 1)
        pygame.draw.line(s, out, (31, 34), (34, 34))
        pygame.draw.circle(s, C("#e8d9a0"), (32, 68), 2)         # broche
    elif extra == "bone":
        pygame.draw.rect(s, out, (14, 12, 36, 12), border_radius=6)
        pygame.draw.rect(s, C(cloth), (15, 13, 34, 10), border_radius=5)
        pygame.draw.rect(s, _shade(cloth, 0.7), (30, 21, 22, 4))
        pygame.draw.line(s, C("#f2eee4"), (22, 16), (26, 16))
    return s
