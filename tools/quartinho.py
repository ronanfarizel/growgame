r"""Converte as duas pranchas do Gemini no quartinho da borracharia (game/planta.py QUARTINHO, 5x5).

    .venv\Scripts\python tools\quartinho.py <paredes.png> <moveis.png> [pasta de saída]

paredes.png (2x2, texturas retas): parede da esquerda | parede da janela de dia | a mesma de noite | piso.
moveis.png (2x2, fundo magenta): colchão | pneus | armário de oficina | (sobra).
A parede inteira vira uma imagem só, inclinada em degraus de 1 px a cada 2 colunas; a janela da noite é recortada e posta na parede do
dia, para nada tremer quando anoitece.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]
import pygame  # noqa: E402

from game.config import TILE_H, TILE_W, WALL_H  # noqa: E402
from game.planta import QUARTINHO as PL  # noqa: E402

HW, HH = TILE_W // 2, TILE_H // 2
CHAO = 0.075                        # a faixa de chão que veio embaixo do rodapé
BORDA = 0.012                       # a linha fina entre os quadros
# largura no jogo de cada móvel, com a base encostada embaixo: (nome, tela, largura do desenho)
MOVEIS = (("quarto_colchao", (192, 128), 184), ("quarto_pneus", (128, 112), 104), ("quarto_armario", (128, 128), 90))


def quadro(prancha: pygame.Surface, n: int) -> pygame.Surface:
    w, h = prancha.get_width() // 2, prancha.get_height() // 2
    m = round(w * BORDA)
    return prancha.subsurface((n % 2 * w + m, n // 2 * h + m, w - 2 * m, h - 2 * m)).copy()


def parede(tex: pygame.Surface, tiles: int) -> pygame.Surface:
    """Reta, no tamanho do jogo, com o pixel 2x2 das outras paredes."""
    w = tiles * HW
    tex = tex.subsurface((0, 0, tex.get_width(), round(tex.get_height() * (1 - CHAO))))
    alto = min(tex.get_height(), round(tex.get_width() * WALL_H / w))
    tex = tex.subsurface((0, tex.get_height() - alto, tex.get_width(), alto))        # corta em cima: o rodapé fica
    return pygame.transform.smoothscale(tex, (w, WALL_H))


def inclina(reta: pygame.Surface, lado: str) -> pygame.Surface:
    w = reta.get_width()
    out = pygame.Surface((w, WALL_H + w // 2), pygame.SRCALPHA)
    for x in range(w):
        out.blit(reta, (x, x // 2 if lado == "dir" else (w - 1 - x) // 2 + 1), (x, 0, 1, WALL_H))
    return out


def piso(tex: pygame.Surface) -> pygame.Surface:
    w, h = (PL.cols + PL.rows) * HW, (PL.cols + PL.rows) * HH
    lado = min(tex.get_size())
    tex = pygame.transform.smoothscale(tex.subsurface((0, 0, lado, lado)), (w, w))
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    ox = PL.rows * HW
    for y in range(h):
        for x in range(w):
            a, b = (x + 0.5 - ox) / HW, (y + 0.5) / HH
            c, r = (a + b) / 2 / PL.cols, (b - a) / 2 / PL.rows
            if 0 <= c < 1 and 0 <= r < 1:
                out.set_at((x, y), tex.get_at((int(c * w), int(r * w))))
    return out


def movel(img: pygame.Surface, tela: tuple[int, int], larg: int) -> pygame.Surface:
    img = img.convert_alpha()
    fundo = img.get_at((4, 4))
    for y in range(img.get_height()):
        for x in range(img.get_width()):
            c = img.get_at((x, y))
            if c.r > 130 and c.b > 130 and c.g < min(c.r, c.b) * 0.55 and abs(c.r - c.b) < 90 or c == fundo:
                img.set_at((x, y), (0, 0, 0, 0))
    corpo = max(pygame.mask.from_surface(img).connected_components(minimum=400), key=lambda m: m.count())
    cheio = corpo.copy()
    for d in ((5, 0), (-5, 0), (0, 5), (0, -5)):                 # come a beirada, onde o contorno se misturou com o magenta
        corpo = corpo.overlap_mask(cheio, d)
    img = corpo.to_surface(setsurface=img, unsetcolor=(0, 0, 0, 0)).subsurface(corpo.get_bounding_rects()[0])
    alto = round(img.get_height() * larg / img.get_width())
    peq = pygame.transform.smoothscale(img, (larg // 2, alto // 2))
    for y in range(peq.get_height()):
        for x in range(peq.get_width()):
            c = peq.get_at((x, y))
            peq.set_at((x, y), (c.r, c.g, c.b, 255) if c.a > 127 else (0, 0, 0, 0))
    out = pygame.Surface(tela, pygame.SRCALPHA)
    peq = pygame.transform.scale_by(peq, 2)
    out.blit(peq, peq.get_rect(midbottom=(tela[0] // 2, tela[1])))
    return out


def main() -> None:
    pygame.init()
    pygame.display.set_mode((8, 8))
    paredes, moveis = (pygame.image.load(p).convert() for p in sys.argv[1:3])
    pasta = Path(sys.argv[3]) if len(sys.argv) > 3 else RAIZ / "assets" / "png" / "world"
    dia, noite = parede(quadro(paredes, 1), PL.cols), parede(quadro(paredes, 2), PL.cols)
    c0, c1, h0, h1 = PL.vao
    vidro = pygame.Rect(round((c0 - 0.1) * HW), round((1 - h1 - 0.03) * WALL_H), round((c1 - c0 + 0.2) * HW), round((h1 - h0 + 0.06) * WALL_H))
    de_noite = dia.copy()
    de_noite.blit(noite, vidro, vidro)
    escura = parede(quadro(paredes, 0), PL.rows)
    saidas = {"quartinho_esq": inclina(escura, "esq"), "quartinho_dir_dia": inclina(dia, "dir"),
              "quartinho_dir_noite": inclina(de_noite, "dir"), "quartinho_piso": piso(quadro(paredes, 3))}
    for n, (nome, tela, larg) in enumerate(MOVEIS):
        saidas[nome] = movel(quadro(moveis, n), tela, larg)
    for nome, img in saidas.items():
        pygame.image.save(img, str(pasta / f"{nome}.png"))
        print(nome, img.get_size())


if __name__ == "__main__":
    main()
