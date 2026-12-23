r"""Ícones da barra de itens e do alto da tela: folha 3x3 do Gemini (23/12) -> assets/png/hud/*.png (24x24).

    .venv\Scripts\python tools\icones_barra.py <folha.png>
    .venv\Scripts\python tools\icones_barra.py --regador        o regador da barra = o da Loja (vazio: em cinza)

A folha já veio em pixel art, 34 blocos por casa: cada bloco vira um pixel, sem reduzir.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana, sem_franja  # noqa: E402
from ronnie_varrer import _magenta  # noqa: E402

HUD = Path(__file__).resolve().parents[1] / "assets" / "png" / "hud"
NOMES = ("mao", "saco", "saco_cheio", "pote", "semente_prensado", "prensado", "sol", "lua", "moeda")
BLOCOS, LADO = 34, 24


def icone(img: pygame.Surface, n: int) -> pygame.Surface:
    b = img.get_width() / (3 * BLOCOS)
    s = pygame.Surface((BLOCOS, BLOCOS), pygame.SRCALPHA)
    for y in range(BLOCOS):
        for x in range(BLOCOS):
            c = _mediana(img, (n % 3 * BLOCOS + x) * b, (n // 3 * BLOCOS + y) * b, b, b)
            if not _magenta(c):
                s.set_at((x, y), (*c, 255))
    r = s.get_bounding_rect()
    out = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
    out.blit(s, ((LADO - r.w) // 2, (LADO - r.h) // 2), r)
    return sem_franja(out)


def regador() -> None:
    s = pygame.image.load(str(HUD / "loja_regador.png")).convert_alpha()
    pygame.image.save(s, str(HUD / "regador.png"))
    for y in range(LADO):
        for x in range(LADO):
            r, g, b, a = s.get_at((x, y))
            m = (r * 30 + g * 59 + b * 11) // 100
            s.set_at((x, y), (m, m, max(0, m - 4), a))
    pygame.image.save(s, str(HUD / "regador_vazio.png"))


def main(entrada: str) -> None:
    _init()
    if entrada == "--regador":
        regador()
        return
    img = pygame.image.load(entrada).convert(24)
    for n, nome in enumerate(NOMES):
        s = icone(img, n)
        pygame.image.save(s, str(HUD / f"{nome}.png"))
        print(nome, s.get_bounding_rect())


if __name__ == "__main__":
    main(sys.argv[1])
