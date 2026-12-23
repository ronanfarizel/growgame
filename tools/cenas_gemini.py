r"""Cenas de tela cheia do Gemini (22 e 23/12) -> assets/png/cenas/*.png em 640x360.

    .venv\Scripts\python tools\cenas_gemini.py <imagem.png> cama_madrugada          uma cena
    .venv\Scripts\python tools\cenas_gemini.py <prancha 2x2.png> cartao_0 cartao_1 cartao_2 cartao_3 --folga

    .venv\Scripts\python tools\cenas_gemini.py <prancha 2x2.png> --janela-quartinho     inspecao/janela_quartinho_* e o fundo da lupa

--folga: a cabeça veio colada em cima e as barras pretas da cena cortavam o cabelo. A figura entra em 90% e o fundo escuro
das bordas é esticado em volta.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from cenas import INTRO_SIZE, to_16x9  # noqa: E402
from game.config import ASSETS  # noqa: E402


def com_folga(img: pygame.Surface, r: pygame.Rect) -> pygame.Surface:
    (W, H), (w, h), (x, y) = INTRO_SIZE, (576, 324), (32, 27)
    s = pygame.Surface(INTRO_SIZE)
    dentro = to_16x9(img, r, (w, h)).convert()
    s.blit(dentro, (x, y))
    for origem, destino in (((x, y, w, 6), (x, 0, w, y)), ((x, y + h - 1, w, 1), (x, y + h, w, H - y - h)),
                            ((x, 0, 4, H), (0, 0, x, H)), ((x + w - 4, 0, 4, H), (x + w, 0, W - x - w, H))):
        tira = s.subsurface(origem).copy()
        s.blit(pygame.transform.smoothscale(tira, destino[2:]), destino[:2])
    return s.convert_alpha()


def fundo_da_lupa() -> pygame.Surface:
    """A parede do quartinho de frente (a do mapa desinclinada), fora de foco e com os cantos escuros."""
    parede = pygame.image.load(str(ASSETS / "png" / "world" / "quartinho_esq.png"))
    w = parede.get_width()
    alto = parede.get_height() - w // 2                                # a inclinação sobe 1 px a cada 2
    s = pygame.Surface((w, alto))
    for x in range(w):
        s.blit(parede, (x, 0), (x, (w - 1 - x) // 2, 1, alto))
    s = s.subsurface((0, 4, w, alto - 24))                             # sem o rodapé
    s = pygame.transform.smoothscale(pygame.transform.smoothscale(s, (w // 2, 90)), INTRO_SIZE)
    W, H = INTRO_SIZE
    for y in range(H):
        for x in range(W):
            d = ((x / W - 0.5) ** 2 + (y / H - 0.4) ** 2) * 1.5
            k = max(0.35, 0.86 - d)
            r, g, b = s.get_at((x, y))[:3]
            s.set_at((x, y), (int(r * k), int(g * k), int(b * k)))
    return s.convert_alpha()


def main(entrada: str, *nomes: str) -> None:
    if nomes == ("--janela-quartinho",):
        pygame.init()
        pygame.display.set_mode((1, 1))
        img = pygame.image.load(entrada).convert()
        w, h = img.get_width() // 2, img.get_height() // 2
        for n, nome in enumerate(("amanhecer", "meio_dia", "fim_de_tarde", "noite")):
            quadro = to_16x9(img, pygame.Rect(n % 2 * w, n // 2 * h, w, h), INTRO_SIZE).convert_alpha()
            pygame.image.save(quadro, str(ASSETS / "png" / "inspecao" / f"janela_quartinho_{nome}.png"))
        pygame.image.save(fundo_da_lupa(), str(ASSETS / "png" / "inspecao" / "fundo_quartinho.png"))
        return
    folga, nomes = "--folga" in nomes, [n for n in nomes if n != "--folga"]
    pygame.init()
    pygame.display.set_mode((1, 1))
    img = pygame.image.load(entrada).convert()
    lado = 1 if len(nomes) == 1 else 2
    w, h = img.get_width() // lado, img.get_height() // lado
    for n, nome in enumerate(nomes):
        r = pygame.Rect(n % lado * w, n // lado * h, w, h)
        quadro = com_folga(img, r) if folga else to_16x9(img, r, INTRO_SIZE)
        pygame.image.save(quadro, str(ASSETS / "png" / "cenas" / f"{nome}.png"))
        print(nome)


if __name__ == "__main__":
    main(*sys.argv[1:])
