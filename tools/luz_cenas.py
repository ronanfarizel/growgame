"""Pinta a luz dos lugares da primeira colheita e da primeira venda (game/colheita.py, game/venda.py) em cima dos cenários vazios:
o quarto espelhado de tarde, no pôr do sol, com a lua e com a chama do isqueiro; o canto do PC de madrugada e com o pagamento na tela.

    python tools/luz_cenas.py
"""
from __future__ import annotations

import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from game.cinema import BAYER

CENAS = Path(__file__).resolve().parent.parent / "assets" / "png" / "cenas"
VIDROS = ((88, 137), (148, 194))                   # os dois vidros da janela de cama_dia, em x
CHAMA = (257, 211)                                 # a chama, antes de espelhar
TELA = (920 // 2, 293 // 2)                        # o meio da tela do PC


def _abre(nome: str) -> pygame.Surface:
    return pygame.image.load(str(CENAS / f"{nome}.png")).convert()


def _vezes(img, cor) -> pygame.Surface:
    img = img.copy()
    img.fill(cor, special_flags=pygame.BLEND_RGB_MULT)
    return img


def _vidro(dia, x: int, y: int) -> bool:
    c = dia.get_at((x, y))
    return (61 <= y <= 87 or 96 <= y <= 186) and not c.r > c.g * 1.5 and c.r + c.g + c.b > (330 if x > 101 else 520)


def ceu(img, dia, cores, casas=(90, 40, 60)) -> None:
    """O céu em faixas, com a troca pontilhada; as casas viram silhueta."""
    for a, b in VIDROS:
        for x in range(a, b + 1):
            for y in range(61, 187):
                if not _vidro(dia, x, y):
                    continue
                k = (y - 61) / 126 * (len(cores) - 1)
                n = min(len(cores) - 1, int(k) + (1 if (k % 1) * 16 > BAYER[y // 2 % 4][x // 2 % 4] else 0))
                cor, c = cores[n], dia.get_at((x, y))
                if c.r > c.b + 6:
                    cor = tuple(round(v * 0.45 + w * 0.25) for v, w in zip(cor, casas))
                img.set_at((x, y), cor)


def feixe(img, dx: tuple[int, int], topo: int, cor) -> None:
    """A luz que entra por cada vidro e cai no chão, em três degraus."""
    for a, b in VIDROS:
        for k in range(0, 21, 7):
            s = pygame.Surface(img.get_size())
            pygame.draw.polygon(s, cor, [(a + k, topo), (b - k, topo), (b - k + dx[1], 352), (a + k + dx[0], 352)])
            img.blit(s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def poca(escuro, claro, centro, raio: float, degraus: int = 10) -> pygame.Surface:
    """`claro` perto do centro e `escuro` longe, em degraus com a borda pontilhada."""
    out = escuro.copy()
    for y in range(360):
        for x in range(640):
            q = max(0.0, 1 - ((x - centro[0]) ** 2 + ((y - centro[1]) * 1.15) ** 2) ** 0.5 / raio) * degraus
            q = min(degraus, int(q) + (1 if (q % 1) * 16 > BAYER[y % 4][x % 4] else 0)) / degraus
            if q:
                e, c = escuro.get_at((x, y)), claro.get_at((x, y))
                out.set_at((x, y), tuple(round(p + (v - p) * q) for p, v in zip(e[:3], c[:3])))
    return out


def _poucas(img, maximo: int = 560) -> pygame.Surface:
    """Junta as cores raras na vizinha mais usada: paleta de pixel art, e o RGBA que o tools/checar_arte.py pede."""
    conta = Counter(tuple(img.get_at((x, y))[:3]) for y in range(360) for x in range(640))
    boas = [cor for cor, _n in conta.most_common(maximo)]
    troca = {cor: cor for cor in boas}
    for cor in conta:
        if cor not in troca:
            troca[cor] = min(boas, key=lambda b: sum((p - q) ** 2 for p, q in zip(b, cor)))
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for y in range(360):
        for x in range(640):
            out.set_at((x, y), troca[tuple(img.get_at((x, y))[:3])])
    return out


def main() -> None:
    pygame.init()
    pygame.display.set_mode((8, 8))
    dia, noite, canto = _abre("cama_dia"), _abre("cama_noite"), _abre("canto_pc")
    tarde = _vezes(dia, (255, 232, 196))
    ceu(tarde, dia, [(120, 190, 226), (176, 212, 214), (246, 220, 160), (255, 200, 120)])
    ouro = tarde.copy()
    feixe(tarde, (150, 190), 66, (20, 15, 6))
    feixe(ouro, (150, 190), 66, (46, 34, 12))
    por = _vezes(dia, (236, 150, 112))
    ceu(por, dia, [(96, 62, 120), (196, 84, 104), (246, 136, 72), (255, 196, 96)])
    feixe(por, (250, 300), 80, (26, 12, 3))
    lua = _vezes(noite, (176, 184, 222))
    feixe(lua, (130, 170), 80, (6, 10, 18))
    quente = _vezes(dia, (255, 176, 104))
    for y in range(61, 187):                       # pelo vidro continua a noite
        for x in range(88, 195):
            if any(a <= x <= b for a, b in VIDROS) and _vidro(dia, x, y):
                quente.set_at((x, y), lua.get_at((x, y)))
    chama = poca(_vezes(lua, (190, 190, 206)), quente, CHAMA, 250)
    for nome, img in (("tarde", tarde), ("ouro", ouro), ("por", por), ("lua", lua), ("chama", chama)):
        pygame.image.save(_poucas(pygame.transform.flip(img, True, False)), str(CENAS / f"quarto_{nome}.png"))
    escuro = _vezes(canto, (66, 72, 112))
    pygame.image.save(_poucas(poca(escuro, _vezes(canto, (150, 226, 214)), TELA, 260)), str(CENAS / "canto_madrugada.png"))
    pygame.image.save(_poucas(poca(_vezes(canto, (204, 164, 120)), _vezes(canto, (255, 236, 168)), TELA, 520)), str(CENAS / "canto_ouro.png"))


if __name__ == "__main__":
    main()
