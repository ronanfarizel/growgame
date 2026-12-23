r"""O Ronnie dormindo na cama: imagem do Gemini (22/12) -> assets/png/world/quarto_cama_dormindo.png (192x160).

    .venv\Scripts\python tools\ronnie_dormir.py <gemini.png> [saida.png]

A referência mandada ao Gemini foi a quarto_cama.png ampliada, então cada pixel do jogo voltou com 10x10 px no mesmo lugar.
Madeira, colchão e contorno ficam os da cama original, para nada pular quando uma arte troca pela outra.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana, paleta, paleta_comum, sem_franja  # noqa: E402

WORLD = Path(__file__).resolve().parents[1] / "assets" / "png" / "world"
CASA, X0, Y0, TOPO = 10, 64, 234, 2            # lado da casa e onde a linha TOPO da cama começa na imagem
CORPO = pygame.Rect(22, 32, 98, 72)            # travesseiro, cabeça e braços: aqui vale a arte nova


def _madeira(c) -> bool:
    return c[0] > c[2] + 20


def _pano_branco(c) -> bool:
    return min(c[:3]) > 140 and max(c[:3]) - min(c[:3]) < 45


def main(entrada: str, saida: str = str(WORLD / "quarto_cama_dormindo.png")) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    cama = sem_franja(pygame.image.load(str(WORLD / "quarto_cama.png")).convert_alpha())
    out = cama.copy()
    for y in range(TOPO, cama.get_height()):
        for x in range(cama.get_width()):
            velho = cama.get_at((x, y))
            c = _mediana(img, X0 + x * CASA, Y0 + (y - TOPO) * CASA, CASA, CASA)
            if velho.a < 128 or min(c[0], c[2]) - c[1] > 70:                 # o contorno é o da cama
                continue
            longe = sum(abs(velho[i] - c[i]) for i in range(3))
            if longe < 60 and (_madeira(velho) and _madeira(c) or _pano_branco(velho) and _pano_branco(c)):
                continue
            if _madeira(velho) and _madeira(c) and not CORPO.collidepoint(x, y):
                continue
            out.set_at((x, y), (*c, 255))
    pygame.image.save(paleta(out, 48, paleta_comum([cama, out, out], 48)), saida)
    print(saida)


if __name__ == "__main__":
    main(*sys.argv[1:])
