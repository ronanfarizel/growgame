"""Gerador do ícone 24x24 do app Papo (assets/png/pc/app_papo.png) — Tarefa 27.

Usa apenas Python padrão + pygame (sem dependências extras).
Balão de conversa branco estilo anos 90 com contorno escuro, rabinho embaixo à esquerda
e três pontinhos verdes brilhantes no interior, combinando com app_loja e app_desligar.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

W = 24
H = 24

ROOT = Path(__file__).resolve().parents[3]
OUT_PATH = ROOT / "assets" / "png" / "pc" / "app_papo.png"

# Paleta estilo desktop 1998: contorno escuro frio, branco com chanfro 3D e bolinhas verdes
PALETTE: dict[str, tuple[int, int, int, int]] = {
    ".": (0, 0, 0, 0),          # transparente
    "O": (34, 42, 48, 255),     # contorno escuro (mesmo peso de app_loja/app_desligar)
    "W": (252, 252, 248, 255),  # brilho branco superior/esquerdo
    "w": (236, 240, 236, 255),  # corpo branco quente
    "s": (196, 206, 204, 255),  # chanfro interno claro (bevel 90s)
    "d": (152, 166, 166, 255),  # sombra interna inferior/direita
    "L": (122, 222, 108, 255),  # brilho verde claro nos pontinhos
    "G": (54, 174, 66, 255),    # verde vivo nos pontinhos
    "g": (28, 114, 42, 255),    # sombra verde escura nos pontinhos
}

# Mapa exato 24x24 (cada linha tem exatamente 24 caracteres)
SPRITE_ROWS: tuple[str, ...] = (
    "........................",  # 00
    "........................",  # 01
    "....OOOOOOOOOOOOOOOOO...",  # 02
    "...OWWWWWWWWWWWWWWWWWO..",  # 03
    "..OWWWWWWWWWWWWWWWWWsdO.",  # 04
    "..OWWwwwwwwwwwwwwwwwsdO.",  # 05
    "..OWwwwwwwwwwwwwwwwwsdO.",  # 06
    "..OWwwwwwwwwwwwwwwwwsdO.",  # 07
    "..OWwwLGGwwLGGwwLGGwsdO.",  # 08
    "..OWwwGGgwwGGgwwGGgwsdO.",  # 09
    "..OWwwGggwwGggwwGggwsdO.",  # 10
    "..OWwwwwwwwwwwwwwwwwsdO.",  # 11
    "..OWwwwwwwwwwwwwwwwwsdO.",  # 12
    "..OWssssssssssssssssddO.",  # 13
    "...OwwwwssssdddddddddO..",  # 14
    "....OOwwwsOOOOOOOOOOO...",  # 15
    ".....OwwdO..............",  # 16
    "....OwwdO...............",  # 17
    "....OwdO................",  # 18
    "...OdOO.................",  # 19
    "...OO...................",  # 20
    "........................",  # 21
    "........................",  # 22
    "........................",  # 23
)


def generate() -> Path:
    assert len(SPRITE_ROWS) == H, f"Altura esperada {H}, obtida {len(SPRITE_ROWS)}"
    for y, row in enumerate(SPRITE_ROWS):
        assert len(row) == W, f"Linha {y} tem {len(row)} colunas, esperado {W}"

    pygame.init()
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))

    for y, row in enumerate(SPRITE_ROWS):
        for x, ch in enumerate(row):
            col = PALETTE[ch]
            if col[3] > 0:
                surf.set_at((x, y), col)

    # Checagens compatíveis com tools/checar_arte.py
    for cx, cy in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        assert surf.get_at((cx, cy)).a == 0, f"Canto ({cx},{cy}) deve ser transparente"

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surf, str(OUT_PATH))
    print(OUT_PATH)
    return OUT_PATH


if __name__ == "__main__":
    generate()
