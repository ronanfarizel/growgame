r"""O Ronnie dormindo na cama: imagem do Gemini (22/12) -> assets/png/world/quarto_cama_dormindo.png (192x160).

    .venv\Scripts\python tools\ronnie_dormir.py <gemini.png> [saida.png]
    .venv\Scripts\python tools\ronnie_dormir.py --colchao <gemini.png>      -> quarto_colchao_dormindo.png (192x128)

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


COLCHAO_X0, COLCHAO_Y0 = 64, 294               # onde o pixel (0, 0) de quarto_colchao.png caiu na imagem


def colchao(entrada: str, saida: str = str(WORLD / "quarto_colchao_dormindo.png")) -> None:
    """A manta muda de lugar (ele se cobriu); onde é colchão nas duas, fica o pixel de antes."""
    _init()
    img = pygame.image.load(entrada).convert(24)
    velho = pygame.image.load(str(WORLD / "quarto_colchao.png")).convert_alpha()

    def bege(c) -> bool:
        return c[0] >= c[2] and max(c[:3]) - min(c[:3]) < 90 and c[1] > c[0] * 0.8

    out = pygame.Surface(velho.get_size(), pygame.SRCALPHA)
    for y in range(velho.get_height()):
        for x in range(velho.get_width()):
            a, (px, py) = velho.get_at((x, y)), (COLCHAO_X0 + x * CASA, COLCHAO_Y0 + y * CASA)
            dentro = px >= 0 and px + CASA <= img.get_width() and py + CASA <= img.get_height()
            c = _mediana(img, px, py, CASA, CASA) if dentro else (255, 0, 255)
            rosa = min(c[0], c[2]) - c[1]
            if rosa > 24:                                                    # fundo, ou borda misturada com ele
                if rosa < 110 and a.a > 127 and bege(a):
                    out.set_at((x, y), a)
            elif a.a > 127 and bege(a) and bege(c) and sum(abs(a[i] - c[i]) for i in range(3)) < 60:
                out.set_at((x, y), a)
            else:
                out.set_at((x, y), (*c, 255))
    novo = paleta(out, 48, paleta_comum([velho, out, out], 48))
    for y in range(velho.get_height()):
        for x in range(velho.get_width()):
            if out.get_at((x, y)) == velho.get_at((x, y)):                   # o que era do colchão fica idêntico
                novo.set_at((x, y), velho.get_at((x, y)))
    pygame.image.save(novo, saida)
    print(saida)


if __name__ == "__main__":
    colchao(*sys.argv[2:]) if sys.argv[1] == "--colchao" else main(*sys.argv[1:])
