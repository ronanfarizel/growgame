r"""Converte a janela grande (dia e noite) e o ícone do varal, das folhas brutas do Gemini.

Uso:
    .venv\Scripts\python tools\janela_varal.py <pasta com janela_grande.png e varal.png>

- janela_grande.png: 2 quadros lado a lado (01 dia, 02 noite), textura reta de parede com 17 tábuas e a
  janela no meio, moldura magenta e rótulo embaixo. Saem:
  - 2 pedaços da parede da direita por quadro (10 tábuas centradas na janela, 5 por pedaço, 64x208 cisalhados):
    quarto_parede_dir_janela_grande_{dia|noite}_{0|1};
  - a janela de perto para a tela de inspeção, 12 quadros com a cortina balançando de leve:
    inspecao/janela_{00..11} (dia) e inspecao/janela_noite_{00..11}. Quando chegar a arte de 12 quadros
    (BRIEFING_JANELA_INSPECAO.md), ela substitui estes.
- varal.png: ícone sobre magenta -> hud/varal.png (24x24).
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from piso_parede import inner_rect, shade, shear, SHADE, WW, WH  # noqa: E402
from retrato_anim import remove_background  # noqa: E402

LABEL = 0.95
BOARD = 75.8                    # largura de uma tábua na folha (medida pelas frestas)
WIN_X = (277, 1006)             # janela + cortina, em x dentro do quadro (px da folha)
# Recorte da janela de perto (dentro do quadro) e tamanho final (inspecao/janela_*, artspec)
CLOSE = pygame.Rect(90, 200, 1100, 910)
CLOSE_SIZE = (520, 430)
FRAMES, SWAY_PX, TIE_F = 12, 4, 0.54     # quadros, balanço máximo (px finais), altura relativa da abraçadeira


def frames_of(sheet: pygame.Surface) -> dict[str, pygame.Surface]:
    w, h = sheet.get_size()
    out = {}
    for i, name in enumerate(("dia", "noite")):
        cell = pygame.Rect(i * w // 2, 0, w // 2, int(h * LABEL))
        r = inner_rect(sheet, cell)
        out[name] = sheet.subsurface(r).copy()
        print(f"  quadro {i + 1}: {name} {r.w}x{r.h}")
    return out


def wall_pieces(tex: pygame.Surface) -> list[pygame.Surface]:
    """10 tábuas centradas na janela, divididas em 2 pedaços de 5."""
    span = round(10 * BOARD)
    x0 = round((WIN_X[0] + WIN_X[1]) / 2 - span / 2)
    out = []
    for k in range(2):
        crop = tex.subsurface(pygame.Rect(x0 + k * span // 2, 0, span // 2, tex.get_height()))
        flat = pygame.transform.smoothscale(crop, (WW, WH))
        out.append(shear(shade(flat, SHADE["dir"]), "dir"))
    return out


def _curtain(c) -> bool:
    return c.r > c.g + 28 and c.r > c.b + 8 and c.r > 70


def sway_frames(tex: pygame.Surface) -> list[pygame.Surface]:
    """Janela de perto em 12 quadros: só os pixels da cortina andam (pouco embaixo da barra, mais na ponta);
    o que ela descobre é preenchido com o vizinho mais próximo de fora dela (parede ou moldura)."""
    base = pygame.transform.smoothscale(tex.subsurface(CLOSE), CLOSE_SIZE).convert_alpha()
    w, h = base.get_size()
    xs = range(0, w // 2)
    mask = [[_curtain(base.get_at((x, y))) for x in xs] for y in range(h)]
    rows = [y for y in range(h) if sum(mask[y]) > 6]
    top, bot = rows[0], rows[-1]
    out = []
    for i in range(FRAMES):
        ph = math.tau * i / FRAMES
        f_img = base.copy()
        for y in range(top, bot + 1):
            f = (y - top) / max(1, bot - top)
            amp = SWAY_PX * (0.35 * math.sin(math.pi * f / TIE_F) if f < TIE_F else (f - TIE_F) / (1 - TIE_F))
            dx = round(amp * math.sin(ph - 2 * f))
            if not dx:
                continue
            row = mask[y]
            cur = [i_ for i_, m in enumerate(row) if m]
            if not cur:
                continue
            lo, hi = cur[0], cur[-1]
            for x in range(max(0, lo - abs(dx)), min(len(row), hi + abs(dx) + 1)):
                src = x - dx
                if 0 <= src < len(row) and row[src]:
                    f_img.set_at((x, y), base.get_at((src, y)))
                elif row[x]:                         # a cortina saiu daqui: o que está atrás
                    nx = x
                    step = -1 if dx > 0 else 1
                    while 0 <= nx < len(row) and row[nx]:
                        nx += step
                    nx = max(0, min(w - 1, nx))
                    f_img.set_at((x, y), base.get_at((nx, y)))
        out.append(f_img)
    return out


def icon24(img: pygame.Surface) -> pygame.Surface:
    """Tira o magenta (também o preso dentro das grades do varal) e reduz para 24x24. O fundo vira escuro
    transparente, para a redução não puxar rosa para o contorno."""
    cut = remove_background(img.convert_alpha(), 40)
    buf = bytearray(pygame.image.tobytes(cut, "RGBA"))
    for o in range(0, len(buf), 4):
        r, g, b, a = buf[o:o + 4]
        if a == 0 or (r > 150 and b > 150 and g < 110 and abs(r - b) < 70):
            buf[o:o + 4] = b"\x1e\x1e\x2a\x00"
    cut = pygame.image.frombytes(bytes(buf), cut.get_size(), "RGBA")
    box = cut.get_bounding_rect()
    sub = cut.subsurface(box)
    k = 22 / max(box.w, box.h)
    # reduz em passos (metade por vez) para não perder o contorno
    while sub.get_width() * 0.5 > box.w * k * 1.5:
        sub = pygame.transform.smoothscale_by(sub, 0.5)
    small = pygame.transform.smoothscale(sub, (max(1, round(box.w * k)), max(1, round(box.h * k))))
    out = pygame.Surface((24, 24), pygame.SRCALPHA)
    out.blit(small, small.get_rect(center=(12, 12)))
    for y in range(24):                          # pixel art: alfa 0 ou 255
        for x in range(24):
            c = out.get_at((x, y))
            out.set_at((x, y), (c.r, c.g, c.b, 255 if c.a >= 110 else 0))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    world, insp, hud = (ASSETS / "png" / d for d in ("world", "inspecao", "hud"))
    sheet = pygame.image.load(str(args.pasta / "janela_grande.png")).convert()
    for name, tex in frames_of(sheet).items():
        for k, piece in enumerate(wall_pieces(tex)):
            pygame.image.save(piece, str(world / f"quarto_parede_dir_janela_grande_{name}_{k}.png"))
        pre = "janela_" if name == "dia" else "janela_noite_"
        for i, fr in enumerate(sway_frames(tex)):
            pygame.image.save(fr, str(insp / f"{pre}{i:02d}.png"))
    pygame.image.save(icon24(pygame.image.load(str(args.pasta / "varal.png"))), str(hud / "varal.png"))
    print("ok: janela grande (2 pedaços x dia/noite), janela de perto (12 x dia/noite) e ícone do varal")


if __name__ == "__main__":
    main()
