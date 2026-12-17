r"""Converte as folhas retas do briefing de piso e paredes (Gemini) nas peças isométricas do quarto.

Uso:
    .venv\Scripts\python tools\piso_parede.py <pasta com piso.png, parede.png, parede_extra.png>

As folhas são 4x2 quadros sobre moldura magenta, com o rótulo embaixo. Cada quadro é uma textura
reta, vista de frente; o encaixe isométrico é feito aqui:

- piso: cada taco vira um losango 128x64 (quarto_piso_<nome>). A textura é amostrada com repetição
  em 4x o tamanho e reduzida por média, depois recortada pela mesma máscara de losango do jogo, então
  os tacos emendam entre si;
- parede: 5 das 8 tábuas de cada quadro viram um pedaço 64x176, cisalhado em degraus de 1 px a cada
  2 colunas (64x208), nas versões _esq (luz da janela) e _dir (mais escura). O corte começa numa
  fresta entre tábuas, para as emendas entre pedaços caírem numa fresta; janela e pôster ficam
  centralizados no pedaço.

"Topo da parede" e "canto" (da parede_extra) não entram: o topo já vem em cada quadro e o canto,
reto, não serve para a quina isométrica.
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

COLS, ROWS = 4, 2
LABEL = 0.93            # parte de cima do quadro (o resto é o rótulo)
INSET = 4               # px tirados de dentro da moldura (borda antisserrilhada)

PISO = ["taco_a", "taco_b", "taco_c", "taco_d", "mancha", "queimado", "solto", "claro"]
PAREDE = ["lisa", "mancha_a", "mancha_b", "mancha_c", "janela", "poster", "rachadura", "tomada"]
PAREDE_EXTRA = [None, None, "extra_1", "extra_2", "extra_3", "extra_4", "extra_5", "extra_6"]

TW, TH = 128, 64        # losango do piso
SS = 4                  # superamostragem do piso
WW, WH, HH = 64, 176, 32  # pedaço de parede: largura, altura reta, desnível do cisalhamento
BOARDS, TAKE = 8, 5     # tábuas por quadro; quantas vão num pedaço
# Em que tábua começa o corte (fracionário = conteúdo centralizado no pedaço).
START = {"janela": 1.5, "poster": 1.5, "tomada": 3, "rachadura": 1}
SHADE = {"esq": 1.0, "dir": 0.84}


def is_magenta(c: pygame.Color) -> bool:
    return c.r > 190 and c.g < 100 and c.b > 190


def inner_rect(sheet: pygame.Surface, cell: pygame.Rect) -> pygame.Rect:
    """Retângulo da textura dentro da moldura magenta do quadro."""
    def span(get, n):
        mag = [is_magenta(get(i)) for i in range(n)]
        first = next(i for i, m in enumerate(mag) if m)
        while first < n and mag[first]:
            first += 1
        last = max(i for i, m in enumerate(mag) if m)
        while last > 0 and mag[last]:
            last -= 1
        return first + INSET, last - INSET
    my = cell.y + cell.h // 2
    mx = cell.x + cell.w // 2
    x0, x1 = span(lambda i: sheet.get_at((cell.x + i, my)), cell.w)
    y0, y1 = span(lambda i: sheet.get_at((mx, cell.y + i)), cell.h)
    return pygame.Rect(cell.x + x0, cell.y + y0, x1 - x0 + 1, y1 - y0 + 1)


def textures(path: Path, names: list) -> dict[str, pygame.Surface]:
    sheet = pygame.image.load(str(path)).convert()
    w, h = sheet.get_width() // COLS, sheet.get_height() // ROWS
    out = {}
    for i, name in enumerate(names):
        if name is None:
            continue
        cell = pygame.Rect((i % COLS) * w, (i // COLS) * h, w, int(h * LABEL))
        r = inner_rect(sheet, cell)
        out[name] = sheet.subsurface(r).copy()
        print(f"  {path.name} {i + 1}: {name:10s} {r.w}x{r.h}")
    return out


def diamond_mask(x: int, y: int) -> bool:
    """Mesma máscara do procedural.floor_tile (os losangos emendam sem fresta)."""
    hw, hh = TW // 2, TH // 2
    a, b = (x + 0.5 - hw) / hw, (y + 0.5) / hh
    gc, gr = (a + b) / 2, (b - a) / 2
    return 0 <= gc < 1 and 0 <= gr < 1


def floor_tile(tex: pygame.Surface) -> pygame.Surface:
    w, h = TW * SS, TH * SS
    side = int(72 * SS)                         # aresta do losango em px (superamostrada)
    t = pygame.transform.smoothscale(tex, (side, side))
    big = pygame.Surface((w, h))
    hw, hh = w / 2, h / 2
    for y in range(h):
        b = (y + 0.5) / hh
        for x in range(w):
            a = (x + 0.5 - hw) / hw
            gc, gr = (a + b) / 2, (b - a) / 2     # fora do losango também (repete), para a borda não escurecer
            big.set_at((x, y), t.get_at((int(gc * side) % side, int(gr * side) % side)))
    small = pygame.transform.smoothscale(big, (TW, TH))
    out = pygame.Surface((TW, TH), pygame.SRCALPHA)
    for y in range(TH):
        for x in range(TW):
            if diamond_mask(x, y):
                out.set_at((x, y), small.get_at((x, y)))
    return out


def wall_flat(tex: pygame.Surface, name: str) -> pygame.Surface:
    bw = tex.get_width() / BOARDS
    x0 = round(START.get(name, 0) * bw)
    crop = tex.subsurface(pygame.Rect(x0, 0, min(round(TAKE * bw), tex.get_width() - x0), tex.get_height()))
    return pygame.transform.smoothscale(crop, (WW, WH))


def shade(s: pygame.Surface, k: float) -> pygame.Surface:
    s = s.copy()
    if k != 1.0:
        v = round(255 * k)
        s.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    return s


def shear(flat: pygame.Surface, side: str) -> pygame.Surface:
    """Parede da direita desce para a direita (topo em x//2); a da esquerda sobe ((63-x)//2 + 1)."""
    out = pygame.Surface((WW, WH + HH), pygame.SRCALPHA)
    for x in range(WW):
        dy = x // 2 if side == "dir" else (WW - 1 - x) // 2 + 1
        out.blit(flat, (x, dy), pygame.Rect(x, 0, 1, WH))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    dst = ASSETS / "png" / "world"
    dst.mkdir(parents=True, exist_ok=True)

    for name, tex in textures(args.pasta / "piso.png", PISO).items():
        pygame.image.save(floor_tile(tex), str(dst / f"quarto_piso_{name}.png"))
    walls = textures(args.pasta / "parede.png", PAREDE)
    extra = args.pasta / "parede_extra.png"
    if extra.exists():
        walls |= textures(extra, PAREDE_EXTRA)
    for name, tex in walls.items():
        flat = wall_flat(tex, name)
        for side, k in SHADE.items():
            pygame.image.save(shear(shade(flat, k), side), str(dst / f"quarto_parede_{side}_{name}.png"))
    print(f"ok: {len(PISO)} tacos e {len(walls)} paredes (x2 lados) em {dst}")


if __name__ == "__main__":
    main()
