r"""O Ronnie varrendo, com a vassoura na mão: prancha 2x2 do Gemini (22/12) -> assets/png/player/varrer_0..3.png (96x96).

    .venv\Scripts\python tools\ronnie_varrer.py <prancha.png> [pasta de saída]

O bloco de pixel da prancha já é o pixel do jogo (10,88 px da imagem): lê bloco a bloco, sem redimensionar. Os quatro
quadros usam a mesma escala e o mesmo deslocamento, porque é o pé da frente que fica plantado.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana, paleta, paleta_comum, sem_franja  # noqa: E402

PLAYER = Path(__file__).resolve().parents[1] / "assets" / "png" / "player"
BLOCO = 10.88
FASE = ((9.6, 4.0), (10.0, 5.0), (10.25, 5.75), (10.0, 1.0))        # onde a grade começa em cada quadro (medido nas bordas)
DX, LADO = 13, 96                  # coluna do jogo em que cai a 1ª coluna da prancha


def _magenta(c) -> bool:
    return min(c[0], c[2]) - c[1] > 70 and abs(c[0] - c[2]) < 90


def quadro(img: pygame.Surface, n: int) -> pygame.Surface:
    meio, (fx, fy) = img.get_width() // 2, FASE[n]
    q = img.subsurface((n % 2 * meio, n // 2 * meio, meio, meio))
    cor = {}
    for j in range(int((meio - fy) / BLOCO)):
        for i in range(int((meio - fx) / BLOCO)):
            c = _mediana(q, fx + i * BLOCO, fy + j * BLOCO, BLOCO, BLOCO)
            if not _magenta(c):
                cor[i, j] = c
    pe = max(j for _, j in cor)                                       # a sola na última linha
    out = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
    for (i, j), c in cor.items():
        x, y = i + DX, j + LADO - 1 - pe
        if 0 <= x < LADO and 0 <= y < LADO:
            out.set_at((x, y), (*c, 255))
        else:
            print(f"quadro {n}: ({x}, {y}) ficou fora")
    return sem_franja(out)


def main(entrada: str, saida: str = str(PLAYER)) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    quadros = [quadro(img, n) for n in range(4)]
    pal = paleta_comum([pygame.image.load(str(p)).convert_alpha() for p in sorted(PLAYER.glob("*.png")) if "varrer" not in p.name]
                       + quadros * 3, 56)                             # a do Ronnie, mais a palha e o cabo
    for n, q in enumerate(quadros):
        pygame.image.save(paleta(q, 56, pal), f"{saida}/varrer_{n}.png")
        print(f"varrer_{n}", q.get_bounding_rect())


if __name__ == "__main__":
    main(*sys.argv[1:])
