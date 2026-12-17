r"""Converte a janela de perto por horário (BRIEFING_JANELA_HORARIOS.md) para a tela da janela.

Uso:
    .venv\Scripts\python tools\janela_horarios.py <pasta com janela_horarios.png>

A folha tem 8 quadros (4x2, moldura magenta, rótulo embaixo), a mesma cena em 8 horários. O enquadramento
é outro que o dos 12 quadros da cortina, então o balanço é feito no jogo: cada horário vira
- inspecao/janela_hora_<nome>.png: a cena sem a cortina (o lugar dela preenchido com o vizinho de fora,
  que só aparece na beirada quando a cortina balança);
- inspecao/janela_hora_<nome>_cortina.png: só a cortina, sobre transparente.
A área da cortina vem dos quadros de dia (cor fácil de separar), dilatada; dentro dela cada horário usa um
teste de cor solto (de noite a cortina fica escura, no pôr do sol o céu fica avermelhado).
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
from piso_parede import inner_rect  # noqa: E402

COLS, ROWS, LABEL = 4, 2, 0.93
NAMES = ["madrugada", "amanhecer", "manha", "meio_dia", "tarde", "por_do_sol", "anoitecer", "noite"]
DAY = (2, 3, 4)                 # quadros de dia (índice) que dão a área da cortina
CELL = (662, 694)
SIZE = (331, 347)
LEFT = 0.36                     # a cortina fica no terço esquerdo
DILATE = 3


def cells(sheet: pygame.Surface) -> list[pygame.Surface]:
    w, h = sheet.get_size()
    out = []
    for i in range(COLS * ROWS):
        cell = pygame.Rect((i % COLS) * w // COLS, (i // COLS) * h // ROWS, w // COLS, int(h // ROWS * LABEL))
        r = inner_rect(sheet, cell)
        out.append(pygame.transform.smoothscale(sheet.subsurface(pygame.Rect(r.topleft, CELL)), SIZE))
    return out


def day_red(c) -> bool:
    return c.r > 70 and c.r > c.g * 1.7 and c.b >= c.g * 0.95 and c.r > c.b * 1.2


def loose_red(c) -> bool:
    return c.r > c.g + 12 and c.r >= c.b - 4 and c.b >= c.g * 0.8     # madeira (b << g) fica de fora


def area(day: list[pygame.Surface]) -> list[list[bool]]:
    w, h = SIZE
    xs = int(w * LEFT)
    hit = [[sum(day_red(d.get_at((x, y))) for d in day) >= 2 if x < xs else False for x in range(w)]
           for y in range(h)]
    for _ in range(DILATE):
        hit = [[hit[y][x] or any(hit[yy][xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                                 if 0 <= yy < h and 0 <= xx < w) for x in range(w)] for y in range(h)]
    return hit


def split(img: pygame.Surface, zone: list[list[bool]]) -> tuple[pygame.Surface, pygame.Surface]:
    w, h = SIZE
    plate = img.convert_alpha()
    layer = pygame.Surface(SIZE, pygame.SRCALPHA)
    for y in range(h):
        row = [zone[y][x] and loose_red(img.get_at((x, y))) for x in range(w)]
        # fecha buracos de 1-2 px dentro da cortina (dobras escuras)
        cur = [x for x in range(w) if row[x]]
        if not cur:
            continue
        for x in range(cur[0], cur[-1] + 1):
            if zone[y][x] and not row[x] and (any(row[max(0, x - 3):x]) and any(row[x + 1:x + 4])):
                row[x] = True
        for x in range(w):
            if row[x]:
                layer.set_at((x, y), img.get_at((x, y)))
        for x in range(w):                         # placa: o vizinho mais perto fora da cortina
            if not row[x]:
                continue
            lx = x
            while lx >= 0 and row[lx]:
                lx -= 1
            rx = x
            while rx < w and row[rx]:
                rx += 1
            src = lx if (lx >= 0 and (rx >= w or x - lx <= rx - x)) else min(rx, w - 1)
            plate.set_at((x, y), img.get_at((src, y)))
    return plate, layer


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    imgs = cells(pygame.image.load(str(args.pasta / "janela_horarios.png")).convert())
    zone = area([imgs[i] for i in DAY])
    dst = ASSETS / "png" / "inspecao"
    for name, img in zip(NAMES, imgs):
        plate, layer = split(img, zone)
        pygame.image.save(plate, str(dst / f"janela_hora_{name}.png"))
        pygame.image.save(layer, str(dst / f"janela_hora_{name}_cortina.png"))
    print(f"ok: {len(NAMES)} horários (cena + cortina) em {dst}")


if __name__ == "__main__":
    main()
