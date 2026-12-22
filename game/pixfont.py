"""Fonte bitmap própria (desenhada pixel a pixel), proporcional, com acentos do português.

Célula: 2 linhas para acento de maiúscula + 7 de altura de maiúscula + 2 de descendente = 11 linhas.
Escala 1 = texto normal; escala 2 = títulos (pixels dobrados, nítidos).
"""
from __future__ import annotations

import re

import pygame

TOP = 2            # linhas reservadas para acento de maiúscula
CAP = 7
CELL_H = TOP + CAP + 2
SPACING = 1

# Cada glifo: linhas separadas por espaço; 7 linhas (altura de maiúscula) ou 9 (com descendente).
_G = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": "### .#. .#. .#. .#. .#. ###",
    "J": "..### ...#. ...#. ...#. #..#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "a": "..... ..... .###. ....# .#### #...# .####",
    "b": "#.... #.... ####. #...# #...# #...# ####.",
    "c": ".... .... .### #... #... #... .###",
    "d": "....# ....# .#### #...# #...# #...# .####",
    "e": "..... ..... .###. #...# ##### #.... .###.",
    "f": "..## .#.. .#.. ###. .#.. .#.. .#..",
    "g": "..... ..... .#### #...# #...# #...# .#### ....# .###.",
    "h": "#.... #.... ####. #...# #...# #...# #...#",
    "i": "# . # # # # #",
    "ı": ". . # # # # #",
    "j": "..# ... ..# ..# ..# ..# ..# ..# ##.",
    "k": "#... #... #..# #.#. ##.. #.#. #..#",
    "l": "#. #. #. #. #. #. .#",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#",
    "n": "..... ..... ####. #...# #...# #...# #...#",
    "o": "..... ..... .###. #...# #...# #...# .###.",
    "p": "..... ..... ####. #...# #...# #...# ####. #.... #....",
    "q": "..... ..... .#### #...# #...# #...# .#### ....# ....#",
    "r": ".... .... #.## ##.. #... #... #...",
    "s": ".... .... .### #... .##. ...# ###.",
    "t": ".#.. .#.. ###. .#.. .#.. .#.. ..##",
    "u": "..... ..... #...# #...# #...# #...# .####",
    "v": "..... ..... #...# #...# #...# .#.#. ..#..",
    "w": "..... ..... #...# #...# #.#.# #.#.# .#.#.",
    "x": "..... ..... #...# .#.#. ..#.. .#.#. #...#",
    "y": "..... ..... #...# #...# #...# #...# .#### ....# .###.",
    "z": "..... ..... ##### ...#. ..#.. .#... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    " ": "... ... ... ... ... ... ...",
    ".": ". . . . . . #",
    ",": ".. .. .. .. .. .. .# #.",
    ":": ". . # . . . #",
    ";": ".. .. .# .. .. .. .# #.",
    "!": "# # # # # . #",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "-": "... ... ... ### ... ... ...",
    "_": "..... ..... ..... ..... ..... ..... #####",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "=": "..... ..... ##### ..... ##### ..... .....",
    "/": "....# ...#. ...#. ..#.. .#... .#... #....",
    "(": ".# #. #. #. #. #. .#",
    ")": "#. .# .# .# .# .# #.",
    "[": "## #. #. #. #. #. ##",
    "]": "## .# .# .# .# .# ##",
    "<": "...# ..#. .#.. #... .#.. ..#. ...#",
    ">": "#... .#.. ..#. ...# ..#. .#.. #...",
    "$": "..#.. .#### #.#.. .###. ..#.# ####. ..#..",
    "%": "##..# ##.#. ...#. ..#.. .#... .#.## #..##",
    "*": "..... #.#.# .###. ##### .###. #.#.# .....",
    "'": "# # . . . . .",
    '"': "#.# #.# ... ... ... ... ...",
    "·": ". . . # . . .",
    "~": "..... ..... .#..# #.##. ..... ..... .....",
    "★": "..#.. ..#.. ##### .###. .#.#. #...# .....",
    "→": "..... ...#. ....# ##### ....# ...#. .....",
    "✓": "..... ....# ...#. #..#. .#.#. ..#.. .....",
    "♥": "..... ##.## ##### ##### .###. ..#.. .....",
}

# Acentos: (base, marca). Marcas ficam acima (ou abaixo, no caso da cedilha).
_MARKS = {
    "agudo": "..# .#.",
    "grave": "#.. .#.",
    "circ": ".#. #.#",
    "til": ".##.# #.##.",
    "trema": "#.# ...",
    "cedilha": "..# .##",
}
_ACC = {
    "á": ("a", "agudo"), "à": ("a", "grave"), "â": ("a", "circ"), "ã": ("a", "til"), "ä": ("a", "trema"),
    "é": ("e", "agudo"), "ê": ("e", "circ"), "è": ("e", "grave"),
    "ó": ("o", "agudo"), "ô": ("o", "circ"), "õ": ("o", "til"), "ò": ("o", "grave"),
    "ú": ("u", "agudo"), "ü": ("u", "trema"), "ç": ("c", "cedilha"),
    "Á": ("A", "agudo"), "À": ("A", "grave"), "Â": ("A", "circ"), "Ã": ("A", "til"),
    "É": ("E", "agudo"), "Ê": ("E", "circ"), "Í": ("I", "agudo"),
    "Ó": ("O", "agudo"), "Ô": ("O", "circ"), "Õ": ("O", "til"), "Ú": ("U", "agudo"), "Ç": ("C", "cedilha"),
}


def _build() -> dict[str, list[str]]:
    """Cada glifo vira uma grade CELL_H x largura de '#' e '.'."""
    out: dict[str, list[str]] = {}
    for ch, spec in _G.items():
        rows = spec.split(" ") if ch != " " else ["..."] * 7
        w = max(len(r) for r in rows)
        grid = ["." * w] * TOP + [r.ljust(w, ".") for r in rows] + ["." * w] * (CELL_H - TOP - len(rows))
        out[ch] = grid
    for ch, (base, mark) in _ACC.items():
        grid = [list(r) for r in out[base]]
        w = len(grid[0])
        m = _MARKS[mark].split(" ")
        mw = len(m[0])
        x0 = max(0, (w - mw + 1) // 2)
        if mark == "cedilha":
            y0 = TOP + CAP
        elif base.isupper():
            y0 = 0
        else:
            y0 = TOP          # minúscula: acento dentro da altura de maiúscula
        for j, row in enumerate(m):
            for i, c in enumerate(row):
                if c == "#" and 0 <= x0 + i < w:
                    grid[y0 + j][x0 + i] = "#"
        out[ch] = ["".join(r) for r in grid]
    # o "i" tem 1 pixel de largura e o acento não cabia nele (saía "sındico"): este tem 2, com o acento solto em cima
    out["í"] = ["..", ".#", "#.", ".."] + ["#."] * 5 + [".."] * (CELL_H - 9)
    return out


GLYPHS = _build()


ESTRELA = re.compile("★([1-5])")                          # nos textos do jogo, "★3" é a estrela do nível 3
_NIVEL = {chr(0xE000 + n): n for n in range(1, 6)}          # por dentro, cada nível é uma letra: só a estrela aparece
GLYPHS.update({c: GLYPHS["★"] for c in _NIVEL})


def _estrelas(text: str) -> str:
    return ESTRELA.sub(lambda m: chr(0xE000 + int(m[1])), text) if "★" in text else text


def width(text: str, scale: int = 1) -> int:
    if not text:
        return 0
    text = _estrelas(text)
    return (sum(len(GLYPHS.get(c, GLYPHS["?"])[0]) for c in text) + SPACING * (len(text) - 1)) * scale


def height(scale: int = 1) -> int:
    return CELL_H * scale


def _mask(text: str) -> pygame.Surface:
    w = max(1, width(text))
    s = pygame.Surface((w, CELL_H), pygame.SRCALPHA)
    x = 0
    for c in text:
        g = GLYPHS.get(c, GLYPHS["?"])
        for y, row in enumerate(g):
            for i, p in enumerate(row):
                if p == "#":
                    s.set_at((x + i, y), (255, 255, 255, 255))
        x += len(g[0]) + SPACING
    return s


_cache: dict[tuple, pygame.Surface] = {}


def render(text: str, color, scale: int = 1, outline=None, shadow=None) -> pygame.Surface:
    """Texto como Surface. outline: cor do contorno de 1 px; shadow: cor da sombra (1 px abaixo/direita)."""
    key = (text, tuple(pygame.Color(color)), scale,
           tuple(pygame.Color(outline)) if outline else None, tuple(pygame.Color(shadow)) if shadow else None)
    if key in _cache:
        return _cache[key]
    text = _estrelas(text)
    m = _mask(text)
    pad = 1 if (outline or shadow) else 0
    base = pygame.Surface((m.get_width() + pad * 2, m.get_height() + pad * 2), pygame.SRCALPHA)

    def tinted(c):
        t = m.copy()
        t.fill(pygame.Color(c), special_flags=pygame.BLEND_RGBA_MULT)
        return t

    if outline:
        o = tinted(outline)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            base.blit(o, (pad + dx, pad + dy))
    elif shadow:
        base.blit(tinted(shadow), (pad + 1, pad + 1))
    base.blit(tinted(color), (pad, pad))
    for i, ch in enumerate(text):                           # a estrela sai na cor do nível, sem número
        if ch in _NIVEL:
            from game.config import TIER_COLORS, TIER_INK
            c = pygame.Color(color)
            claro = c.r * 3 + c.g * 6 + c.b > 1300          # letra clara = fundo escuro
            x0, x1 = width(text[:i]), width(text[:i + 1])
            area = pygame.Rect(x0, 0, min(x1 + 1, m.get_width()) - x0, m.get_height())
            base.blit(tinted((TIER_COLORS if claro else TIER_INK)[_NIVEL[ch]]), (pad + x0, pad), area)
    if scale > 1:
        base = pygame.transform.scale_by(base, scale)
    if len(_cache) > 2000:
        _cache.clear()
    _cache[key] = base
    return base
