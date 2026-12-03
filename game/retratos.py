"""Retratos dos encontros: meio corpo (da cintura para cima), 160x224, com gesto.

Cada personagem pode ter poses: assets/png/retratos/<nome>_<pose>.png (ex.: vizinha_esperta.png).
Sem a pose, usa <nome>.png; sem arte nenhuma, desenha um busto simples por código, só para o diálogo funcionar.
"""
from __future__ import annotations

import pygame

from game.config import ASSETS

SIZE = (160, 224)
POSES = {
    "eu": ("neutro", "desconfiado", "sem_graca"),
    "motoboy": ("neutro", "negociando", "rindo"),
    "vizinha": ("neutro", "esperta", "brava"),
    "comprador": ("neutro", "sem_graca", "feliz"),
}
C = pygame.Color
_cache: dict[tuple[str, str], pygame.Surface] = {}

# cor da pele, roupa, cabelo/capacete e um detalhe por personagem (só para o desenho provisório)
LOOKS = {
    "eu": {"pele": "#c98d62", "roupa": "#3f5a35", "cabelo": "#2b211b", "extra": "capuz"},
    "motoboy": {"pele": "#9a6440", "roupa": "#c8601e", "cabelo": "#1f2430", "extra": "capacete"},
    "vizinha": {"pele": "#e2b28a", "roupa": "#7a4a8c", "cabelo": "#b9b4ae", "extra": "oculos"},
    "comprador": {"pele": "#b47a50", "roupa": "#2f4f7a", "cabelo": "#3a2a1e", "extra": "bone"},
}


def _load(stem: str) -> pygame.Surface | None:
    path = ASSETS / "png" / "retratos" / f"{stem}.png"
    if not path.exists():
        return None
    img = pygame.image.load(str(path))
    return img if img.get_size() == SIZE else None


def portrait(name: str, pose: str = "neutro") -> pygame.Surface:
    key = (name, pose)
    if key not in _cache:
        img = _load(f"{name}_{pose}") or _load(name)
        if img is None:
            img = pygame.Surface(SIZE, pygame.SRCALPHA)
            bust = pygame.transform.scale(_draw(LOOKS.get(name, LOOKS["comprador"])), (128, 176))
            img.blit(bust, bust.get_rect(midbottom=(SIZE[0] // 2, SIZE[1])))
        _cache[key] = img
    return _cache[key]


def _shade(col: str, f: float) -> pygame.Color:
    c = C(col)
    return C(max(0, min(255, int(c.r * f))), max(0, min(255, int(c.g * f))), max(0, min(255, int(c.b * f))))


def _draw(look: dict) -> pygame.Surface:
    s = pygame.Surface((64, 88), pygame.SRCALPHA)
    out = C("#141218")
    skin, cloth, hair = look["pele"], look["roupa"], look["cabelo"]
    pygame.draw.ellipse(s, out, (2, 58, 60, 46))
    pygame.draw.ellipse(s, C(cloth), (4, 60, 56, 44))
    pygame.draw.ellipse(s, _shade(cloth, 0.75), (4, 72, 56, 32))
    pygame.draw.rect(s, out, (24, 46, 16, 16))
    pygame.draw.rect(s, _shade(skin, 0.8), (25, 46, 14, 15))
    head = pygame.Rect(16, 16, 32, 38)
    pygame.draw.ellipse(s, out, head.inflate(2, 2))
    pygame.draw.ellipse(s, C(skin), head)
    pygame.draw.ellipse(s, _shade(skin, 0.85), (head.x + 18, head.y + 6, 14, 30))
    for x in (25, 36):
        pygame.draw.rect(s, out, (x, 33, 3, 3))
    pygame.draw.line(s, _shade(skin, 0.55), (29, 45), (35, 45))
    extra = look["extra"]
    if extra == "capuz":
        pygame.draw.arc(s, out, (8, 6, 48, 60), 0.2, 2.95, 9)
        pygame.draw.arc(s, C(cloth), (9, 7, 46, 58), 0.25, 2.9, 7)
        pygame.draw.rect(s, C(hair), (22, 46, 20, 6))
    elif extra == "capacete":
        pygame.draw.ellipse(s, out, (11, 6, 42, 34))
        pygame.draw.ellipse(s, C(hair), (12, 7, 40, 32))
        pygame.draw.rect(s, C(hair), (12, 22, 40, 8))
        pygame.draw.rect(s, C("#5a8aa0"), (16, 26, 32, 5))
    elif extra == "oculos":
        for dx in (-3, 3):
            for cx in range(14 + dx, 52 + dx, 7):
                pygame.draw.circle(s, C(hair), (cx, 17), 6)
        for x in (23, 34):
            pygame.draw.rect(s, out, (x, 31, 8, 7), 1)
    elif extra == "bone":
        pygame.draw.rect(s, out, (14, 12, 36, 12), border_radius=6)
        pygame.draw.rect(s, C(cloth), (15, 13, 34, 10), border_radius=5)
        pygame.draw.rect(s, _shade(cloth, 0.7), (30, 21, 22, 4))
    return s
