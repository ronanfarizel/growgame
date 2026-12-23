r"""Os vídeos do TuboVídeos: prancha 2x2 do Gemini (22/12) -> assets/png/videos/<id>_0..3.png (320x180).

    .venv\Scripts\python tools\videos_gemini.py <prancha.png> gato|piscina [pasta de saída]
    .venv\Scripts\python tools\videos_gemini.py <cenário.png> cultivo_fundo          (um quadro só)

Lê a prancha casa a casa numa grade de 320x180 (o cenário vem em blocos de 2x2), sem suavizar.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, ler, paleta, paleta_comum  # noqa: E402

VIDEOS = Path(__file__).resolve().parents[1] / "assets" / "png" / "videos"


def main(entrada: str, vid: str, saida: str = str(VIDEOS)) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    if vid == "cultivo_fundo":
        pygame.image.save(paleta(ler(img, 320, 180, img.get_rect(), fundo=False), 96), f"{saida}/{vid}.png")
        return
    w, h = img.get_width() // 2, img.get_height() // 2
    quadros = [ler(img, 320, 180, pygame.Rect(n % 2 * w, n // 2 * h, w, h), fundo=False) for n in range(4)]
    pal = paleta_comum(quadros, 64)
    for n, q in enumerate(quadros):
        pygame.image.save(paleta(q, 64, pal), f"{saida}/{vid}_{n}.png")
        print(f"{vid}_{n}")


if __name__ == "__main__":
    main(*sys.argv[1:])
