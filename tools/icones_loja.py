r"""Converte a folha de ícones da Loja (BRIEFING_ICONES_LOJA.md) em assets/png/hud/loja_<id>.png (24x24).

Uso:
    .venv\Scripts\python tools\icones_loja.py <pasta com icones_loja.png>

A folha tem 12 ícones em 4x3, cada um num quadrado magenta com o rótulo embaixo. O magenta sai todo
(inclusive o preso dentro de grades, como no varal); o ícone é recortado pelo contorno e reduzido para
caber em 22 px, centralizado, com alfa 0 ou 255.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402

COLS, ROWS, LABEL = 4, 3, 0.85
NAMES = ["semente_rapida", "semente_lenta", "adubo", "adubo_premium", "ziplock", "tesoura", "varal", "terra",
         "super_solo", "vaso", "lampada", "lampada_led"]
FIT, SIZE = 22, 24
INSET = 16                      # px tirados das bordas do quadrado (linhas de grade da folha)
FLOOD_ONLY = {"lampada_led"}    # LEDs rosa iguais ao fundo: só sai o magenta ligado à borda


def is_magenta(r: int, g: int, b: int) -> bool:
    return r > 150 and b > 150 and g < 110 and abs(r - b) < 80


def _flood(buf: bytearray, w: int, h: int) -> list[bool]:
    """Pixels magenta ligados à borda."""
    from collections import deque
    bg = [False] * (w * h)
    q = deque([i for i in range(w)] + [(h - 1) * w + i for i in range(w)] +
              [y * w for y in range(h)] + [y * w + w - 1 for y in range(h)])
    while q:
        i = q.popleft()
        if bg[i] or not is_magenta(buf[i * 4], buf[i * 4 + 1], buf[i * 4 + 2]):
            continue
        bg[i] = True
        x, y = i % w, i // w
        q.extend(j for j, ok in ((i - 1, x > 0), (i + 1, x < w - 1), (i - w, y > 0), (i + w, y < h - 1)) if ok)
    return bg


def icon(cell: pygame.Surface, flood_only: bool = False) -> pygame.Surface:
    cell = cell.convert_alpha()
    w, h = cell.get_size()
    buf = bytearray(pygame.image.tobytes(cell, "RGBA"))
    bg = _flood(buf, w, h) if flood_only else None
    for i in range(w * h):
        o = i * 4
        if (bg[i] if flood_only else is_magenta(buf[o], buf[o + 1], buf[o + 2])):
            buf[o:o + 4] = b"\x1e\x1e\x2a\x00"        # escuro transparente: a redução não puxa rosa
    cut = pygame.image.frombytes(bytes(buf), cell.get_size(), "RGBA")
    box = cut.get_bounding_rect(min_alpha=1)
    sub = cut.subsurface(box)
    k = FIT / max(box.w, box.h)
    while sub.get_width() * 0.5 > box.w * k * 1.5:        # reduz em passos para não sumir o contorno
        sub = pygame.transform.smoothscale_by(sub, 0.5)
    small = pygame.transform.smoothscale(sub, (max(1, round(box.w * k)), max(1, round(box.h * k))))
    out = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    out.blit(small, small.get_rect(center=(SIZE // 2, SIZE // 2)))
    for y in range(SIZE):
        for x in range(SIZE):
            c = out.get_at((x, y))
            out.set_at((x, y), (c.r, c.g, c.b, 255 if c.a >= 110 else 0))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(args.pasta / "icones_loja.png")).convert()
    w, h = sheet.get_width() // COLS, sheet.get_height() // ROWS
    dst = ASSETS / "png" / "hud"
    for i, name in enumerate(NAMES):
        cell = sheet.subsurface(pygame.Rect((i % COLS) * w + INSET, (i // COLS) * h + INSET, w - 2 * INSET,
                                            int(h * LABEL) - 2 * INSET))
        pygame.image.save(icon(cell, name in FLOOD_ONLY), str(dst / f"loja_{name}.png"))
    print(f"ok: {len(NAMES)} ícones em {dst}")


if __name__ == "__main__":
    main()
