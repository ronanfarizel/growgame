r"""Corta uma prancha 2x2 do Gemini (4 quadros da mesma câmera) nas poses 640x360 do jogo.

    .venv\Scripts\python tools\prancha.py <gemini.png> <nome>              grava assets/png/cenas/<nome>_0..3.png
    .venv\Scripts\python tools\prancha.py <gemini.png> <nome> --recorta    fundo magenta vira transparente
    .venv\Scripts\python tools\prancha.py <gemini.png> <nome> --uma        a imagem é um quadro só (<nome>_0.png)
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, sem_franja  # noqa: E402
from pixelar import pixelar  # noqa: E402

W, H = 640, 360
BORDA = 6                                 # px da prancha descartados em volta de cada quadro (a emenda entre eles)


def quadros(img: pygame.Surface, uma: bool = False) -> list[pygame.Surface]:
    w, h = img.get_size()
    if uma and w * H < h * W:                       # veio quadrada: completa os lados com a cor do canto, sem cortar o desenho
        larga = pygame.Surface((h * W // H, h))
        larga.fill(img.get_at((3, 3)))
        larga.blit(img, ((larga.get_width() - w) // 2, 0))
        img, w = larga, larga.get_width()
    cw, ch = (w, h) if uma else (w // 2, h // 2)
    out = []
    for n in range(1 if uma else 4):
        r = pygame.Rect((n % 2) * cw, (n // 2) * ch, cw, ch).inflate(-2 * BORDA, -2 * BORDA)
        if r.w * H > r.h * W:                       # encosta em 16:9 sem esticar
            r = pygame.Rect(0, 0, r.h * W // H, r.h).move(r.centerx - r.h * W // H // 2, r.y)
        else:
            r = pygame.Rect(0, 0, r.w, r.w * H // W).move(r.x, r.centery - r.w * H // W // 2)
        out.append(pygame.transform.smoothscale(img.subsurface(r).convert(24), (W, H)))
    return out


def recorta(img: pygame.Surface) -> pygame.Surface:
    """Magenta (e o que o JPEG misturou com ele) vira transparente; a franja da borda pega a cor de dentro."""
    out = img.convert_alpha()
    for y in range(H):
        for x in range(W):
            r, g, b, _a = out.get_at((x, y))
            if min(r, b) - g > 70 and abs(r - b) < 90 or r > 150 and b > g + 10:      # magenta, e o rosado das luzes por cima dele
                out.set_at((x, y), (0, 0, 0, 0))
    m = pygame.mask.from_surface(out, 127)
    for c in m.connected_components():              # migalhas soltas
        if c.count() < 60:
            c.to_surface(out, setcolor=(0, 0, 0, 0), unsetcolor=None)
    return sem_franja(out, 3)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("nome")
    ap.add_argument("--recorta", action="store_true"); ap.add_argument("--uma", action="store_true")
    ap.add_argument("--pixel", type=int, default=2, help="1 no plano aberto (rosto pequeno)")
    ap.add_argument("--saida", default=str(Path(__file__).resolve().parents[1] / "assets" / "png" / "cenas"))
    a = ap.parse_args()
    _init()
    qs = [recorta(q) if a.recorta else q.convert_alpha() for q in quadros(pygame.image.load(a.entrada), a.uma)]
    for n, q in enumerate(pixelar(qs, (W, H), a.pixel)):             # pixel de arte de 2 px, paleta única: nunca gravar o quadro só reduzido
        pygame.image.save(q, f"{a.saida}/{a.nome}_{n}.png")
        print(f"{a.nome}_{n}")
