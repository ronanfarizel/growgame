r"""Põe no jogo o lote 2 do Gemini (folhas 2x1 sem rótulo, fundo magenta, JPEG):

    moletom_item     -> world/moletom_ar.png e world/moletom_cama.png (o moletom jogado na cama no dia 0)
    ronnie_comemora  -> player/comemora_1.png (quadro 1 da folha = a pose atual redesenhada, só para a escala)
    ronnie_ansioso   -> player/ansioso_1.png  (idem)

Uso:
    .venv\Scripts\python tools\ronnie_lote2.py <pasta com as folhas> [--saida <pasta assets/png>]

Reações: o quadro 1 da folha é medido contra player/<nome>_0.png (mesma altura, mesmos pés, mesma cabeça);
o quadro 2 entra com a mesma escala e o mesmo deslocamento, então não pula na troca.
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
from jogador_anim import ACTION, _head_cx  # noqa: E402
from ronnie_lote1 import celulas  # noqa: E402

MOCHILA_LARGURA = 0.85         # o moletom no ar, um pouco menor que a mochila do jogo


def reacao(src: Path, nome: str, saida: Path) -> None:
    jogo = pygame.image.load(str(ASSETS / "png" / "player" / f"{nome}_0.png"))
    jb = jogo.get_bounding_rect(min_alpha=1)
    (c1, b1), (c2, b2) = celulas(src, 2, 1)
    k = jb.h / b1.h
    hx1 = _head_cx(c1, b1)
    hx_jogo = _head_cx(jogo, jb)
    small = pygame.transform.scale(c2.subsurface(b2), (round(b2.w * k), round(b2.h * k)))
    out = pygame.Surface(ACTION, pygame.SRCALPHA)
    x = round(hx_jogo + (b2.x - hx1) * k)                # a cabeça do quadro 1 cai onde a do jogo está
    y = jb.bottom - round((b2.bottom - b1.bottom) * k) - small.get_height()
    out.blit(small, (x, y))
    pygame.image.save(out, str(saida / "player" / f"{nome}_1.png"))


def moletom(src: Path, saida: Path) -> None:
    mochila = pygame.image.load(str(ASSETS / "png" / "world" / "mochila.png"))
    (c1, b1), (c2, b2) = celulas(src, 2, 1)
    k = mochila.get_width() * MOCHILA_LARGURA / b1.w
    for (c, b), nome in (((c1, b1), "moletom_ar"), ((c2, b2), "moletom_cama")):
        img = pygame.transform.scale(c.subsurface(b), (round(b.w * k), round(b.h * k)))
        pygame.image.save(img, str(saida / "world" / f"{nome}.png"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--saida", type=Path, default=ASSETS / "png")
    a = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    for sub in ("player", "world"):
        (a.saida / sub).mkdir(parents=True, exist_ok=True)

    def folha(stem):
        return next((p for ext in (".png", ".jpeg", ".jpg") if (p := a.pasta / f"{stem}{ext}").exists()), None)

    for stem, fazer in (("moletom_item", lambda p: moletom(p, a.saida)),
                        ("ronnie_comemora", lambda p: reacao(p, "comemora", a.saida)),
                        ("ronnie_ansioso", lambda p: reacao(p, "ansioso", a.saida))):
        p = folha(stem)
        if p is None:
            print(f"falta {stem}, pulei")
            continue
        fazer(p)
        print(f"OK {stem}")


if __name__ == "__main__":
    main()
