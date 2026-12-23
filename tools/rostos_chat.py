r"""As fotinhas do DarkChat: prancha 3x3 do Gemini (23/12) -> assets/png/pc/rosto_<quem>.png (18x18, canto redondo).

    .venv\Scripts\python tools\rostos_chat.py <prancha.png>

Os quadrados são cheios (não se tira fundo). Cada pixel do jogo cobre 2x2 da arte: vale um dos quatro, sem média, que borrava o olho.
Magenta que sobrou num olho ou num cordão vira castanho-escuro.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana  # noqa: E402

PC = Path(__file__).resolve().parents[1] / "assets" / "png" / "pc"
COMECO, LADO, N = (63, 736, 1407), 576, 18          # onde cada quadrado começa na prancha, o tamanho dele e o da fotinha
# quem, e qual dos quatro pixels da arte vale (coluna, linha)
QUEM = [("antonio", 0, 0), ("atravessador", 1, 0), ("comprador", 1, 1), ("comprador_b", 0, 0), ("comprador_c", 0, 0),
        ("comprador_d", 1, 1), ("comprador_e", 0, 0), ("vitin", 1, 0), ("sombra", 0, 0)]
TRILHO = 13                                         # no carrinho (vitin), a linha da barra de baixo: só existe no outro pixel
ESCURO = (58, 38, 32)


def _rosado(c) -> bool:
    return min(c[0], c[2]) - c[1] > 60


def rosto(img: pygame.Surface, n: int, dx: int, dy: int) -> pygame.Surface:
    carrinho = QUEM[n][0] == "vitin"
    x0, y0, p = COMECO[n % 3], COMECO[n // 3], LADO / N / 2
    mascara = pygame.Surface((N, N), pygame.SRCALPHA)
    pygame.draw.rect(mascara, (255, 255, 255), mascara.get_rect(), border_radius=5)
    out = pygame.Surface((N, N), pygame.SRCALPHA)
    for y in range(N):
        for x in range(N):
            if mascara.get_at((x, y)).a:
                baixo = 1 if carrinho and y == TRILHO else dy
                c = _mediana(img, x0 + (2 * x + dx) * p, y0 + (2 * y + baixo) * p, p, p)
                out.set_at((x, y), (*(ESCURO if _rosado(c) else c), 255))
    return out


def main(entrada: str) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    for n, (quem, dx, dy) in enumerate(QUEM):
        pygame.image.save(rosto(img, n, dx, dy), str(PC / f"rosto_{quem}.png"))
        print(quem)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
