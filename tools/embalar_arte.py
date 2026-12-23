r"""Põe no jogo a arte do minijogo de embalar (lote 3 do Gemini, JPEG):

    embalar_mesa     -> embalar/fundo.png (640x360, a mesa vista de cima; o jogo amplia 2x)
    embalar_objetos  -> folha 4x2 em fundo magenta, nesta ordem:
                        pote, pilha, saco_vazio, saco_cheio, saco_fechado, balanca, caixa, bud

Uso:
    .venv\Scripts\python tools\embalar_arte.py <pasta com as folhas> [--saida <pasta assets/png>]
    .venv\Scripts\python tools\embalar_arte.py --pote-vazio <gemini.png>          -> embalar/pote_vazio.png

Os objetos saem no tamanho em que aparecem na tela de 1280x720 (ALTURAS); o saquinho tem a mesma altura nos três
estados, para não pular quando enche ou fecha.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from ronnie_lote1 import celulas  # noqa: E402

FUNDO = (640, 360)
NOMES = ("pote", "pilha", "saco_vazio", "saco_cheio", "saco_fechado", "balanca", "caixa", "bud")
ALTURAS = {"pote": 270, "pilha": 180, "saco_vazio": 230, "saco_cheio": 230, "saco_fechado": 230,
           "balanca": 300, "caixa": 280, "bud": 80}


def fundo(src: Path, saida: Path) -> None:
    img = pygame.image.load(str(src)).convert()
    w, h = img.get_size()
    alvo = FUNDO[0] / FUNDO[1]
    if w / h > alvo:                               # corta as sobras para 16:9
        nw = round(h * alvo)
        img = img.subsurface(((w - nw) // 2, 0, nw, h))
    else:
        nh = round(w / alvo)
        img = img.subsurface((0, (h - nh) // 2, w, nh))
    out = pygame.transform.smoothscale(img, FUNDO).convert_alpha()
    pygame.image.save(out, str(saida / "embalar" / "fundo.png"))


def alfa_seco(img: pygame.Surface, corte: int = 110) -> pygame.Surface:
    """Pixel art: cada pixel é todo opaco ou todo transparente (a redução deixa a borda meio transparente)."""
    for y in range(img.get_height()):
        for x in range(img.get_width()):
            c = img.get_at((x, y))
            if 0 < c.a < 255:
                img.set_at((x, y), (c.r, c.g, c.b, 255 if c.a >= corte else 0))
    return img


def objetos(src: Path, saida: Path) -> None:
    for (c, b), nome in zip(celulas(src, 4, 2), NOMES):
        k = ALTURAS[nome] / b.h
        img = alfa_seco(pygame.transform.smoothscale(c.subsurface(b), (round(b.w * k), round(b.h * k))))
        pygame.image.save(img, str(saida / "embalar" / f"{nome}.png"))
        print(f"  {nome}: {img.get_width()}x{img.get_height()}")


def pote_vazio(src: str) -> None:
    """O mesmo pote sem os buds: a referência foi pote.png ampliado, então cada pixel voltou com 6x6 px no mesmo lugar."""
    from grade_pixel import _mediana
    img = pygame.image.load(src).convert(24)
    w, h, k = 198, 270, 6
    x0, y0 = (img.get_width() - w * k) // 2, (img.get_height() - h * k) // 2
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            c = _mediana(img, x0 + x * k, y0 + y * k, k, k)
            if min(c[0], c[2]) - c[1] < 40:                     # o fundo é magenta
                out.set_at((x, y), (*c, 255))
    pygame.image.save(out, str(ASSETS / "png" / "embalar" / "pote_vazio.png"))


def main() -> None:
    if sys.argv[1:2] == ["--pote-vazio"]:
        pygame.init()
        pygame.display.set_mode((1, 1))
        pote_vazio(sys.argv[2])
        return
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--saida", type=Path, default=ASSETS / "png")
    a = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    (a.saida / "embalar").mkdir(parents=True, exist_ok=True)

    def folha(stem):
        return next((p for ext in (".png", ".jpeg", ".jpg") if (p := a.pasta / f"{stem}{ext}").exists()), None)

    for stem, fazer in (("embalar_mesa", fundo), ("embalar_objetos", objetos)):
        p = folha(stem)
        if p is None:
            print(f"falta {stem}, pulei")
            continue
        fazer(p, a.saida)
        print(f"OK {stem}")


if __name__ == "__main__":
    main()
