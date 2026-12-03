"""Arte do HUD: molduras 9-slice (papel, placa, slot), ícones 9x9, tecla e relógio."""
from __future__ import annotations

import math
import random

import pygame

from game.config import ASSETS
from game.pixel import ramp, pick, seed_of

C = pygame.Color
INK, INK_MUTED = C("#4a2f1a"), C("#8a6a4a")
CREAM, OUTLINE = C("#f6ecd2"), C("#1a120c")
GOLD = C("#f2c94c")

WOOD = ramp("#2e1c0e", "#4a2e16", "#6a4422", "#8a5c30", "#a8763e", "#c29256")
PAPER = ramp("#b89c6c", "#d0b688", "#e2cca0", "#eedcb4", "#f6e8c8")
DARK = ramp("#160f09", "#22180f", "#2e2116", "#3a2b1d")
METAL = ramp("#3b4148", "#646d78", "#adb6bf", "#e6ebef")


# ---------------------------------------------------------------- molduras 9-slice
def _frame_source(style: str) -> tuple[pygame.Surface, int]:
    size, b = 24, 7
    if style in ("placa", "slot", "slot_sel", "balao"):
        b = 5
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    rnd = random.Random(seed_of("frame", style))
    for y in range(size):
        for x in range(size):
            edge = min(x, y, size - 1 - x, size - 1 - y)
            if edge == 0:
                if (x in (0, size - 1)) and (y in (0, size - 1)):
                    continue                                   # canto arredondado
                s.set_at((x, y), OUTLINE)
                continue
            inside = edge >= b
            if style == "balao":
                c = pick(PAPER, 0.95 if y < size / 2 else 0.8, x, y) if edge >= 2 else C("#5a4632")
                s.set_at((x, y), c)
                continue
            if not inside:
                # moldura de madeira com bisel: claro em cima/esquerda, escuro embaixo/direita
                top_left = (y < b and y <= x and y <= size - 1 - x) or (x < b and x < y and x <= size - 1 - y)
                v = 0.72 if top_left else 0.38
                if edge == 1:
                    v += 0.15 if top_left else -0.1
                if edge == b - 1:
                    v = 0.2                                      # sulco antes do miolo
                v += rnd.uniform(-0.06, 0.06)
                r = WOOD
                if style == "slot_sel":
                    r = ramp("#5a3c0c", "#8a6414", "#c0921e", "#e8bc3a", "#f6dc78", "#fff2b8")
                s.set_at((x, y), pick(r, v, x, y))
            else:
                if style == "papel":
                    v = 0.62 + rnd.uniform(-0.08, 0.08)
                    if edge == b:
                        v -= 0.25                                # sombra interna
                    s.set_at((x, y), pick(PAPER, v, x, y))
                elif style == "placa":
                    v = 0.5 + rnd.uniform(-0.06, 0.06) + 0.06 * math.sin(x * 0.9 + y * 0.3)
                    s.set_at((x, y), pick(WOOD, v * 0.7, x, y))
                else:   # slot
                    v = 0.5 if edge > b else 0.1
                    s.set_at((x, y), pick(DARK, v, x, y))
    if style == "papel":   # rebites nos cantos
        for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4), (size - 4, size - 4)):
            s.set_at((cx, cy), METAL[3])
            s.set_at((cx + 1, cy + 1), METAL[0])
            s.set_at((cx + 1, cy), METAL[2])
            s.set_at((cx, cy + 1), METAL[1])
    return s, b


_sources: dict[str, tuple[pygame.Surface, int]] = {}
_frames: dict[tuple, pygame.Surface] = {}


def frame(style: str, w: int, h: int) -> pygame.Surface:
    """Moldura do tamanho pedido: cantos fixos, bordas e miolo repetidos (não estica o pixel)."""
    key = (style, w, h)
    if key in _frames:
        return _frames[key]
    if style not in _sources:
        _sources[style] = _frame_source(style)
    src, b = _sources[style]
    n = src.get_width()
    mid = n - 2 * b
    out = pygame.Surface((w, h), pygame.SRCALPHA)

    def tile(area: pygame.Rect, dst: pygame.Rect) -> None:
        piece = src.subsurface(area)
        for yy in range(dst.y, dst.bottom, area.h):
            for xx in range(dst.x, dst.right, area.w):
                cw, ch = min(area.w, dst.right - xx), min(area.h, dst.bottom - yy)
                out.blit(piece, (xx, yy), pygame.Rect(0, 0, cw, ch))

    tile(pygame.Rect(b, b, mid, mid), pygame.Rect(b, b, w - 2 * b, h - 2 * b))
    tile(pygame.Rect(b, 0, mid, b), pygame.Rect(b, 0, w - 2 * b, b))
    tile(pygame.Rect(b, n - b, mid, b), pygame.Rect(b, h - b, w - 2 * b, b))
    tile(pygame.Rect(0, b, b, mid), pygame.Rect(0, b, b, h - 2 * b))
    tile(pygame.Rect(n - b, b, b, mid), pygame.Rect(w - b, b, b, h - 2 * b))
    out.blit(src, (0, 0), pygame.Rect(0, 0, b, b))
    out.blit(src, (w - b, 0), pygame.Rect(n - b, 0, b, b))
    out.blit(src, (0, h - b), pygame.Rect(0, n - b, b, b))
    out.blit(src, (w - b, h - b), pygame.Rect(n - b, n - b, b, b))
    if len(_frames) > 300:
        _frames.clear()
    _frames[key] = out
    return out


# ---------------------------------------------------------------- ícones 9x9
_PAL = {
    "k": "#1a120c", "w": "#ffffff",
    "y": "#f2c94c", "Y": "#c9962a", "l": "#fff2a8", "o": "#8a5a14",
    "b": "#5aaee8", "B": "#2e6fb0", "c": "#bfe6ff",
    "e": "#6cbf45", "E": "#347a24",
    "r": "#e0604a", "R": "#9a2a20", "p": "#f6a08a",
    "m": "#dfe6f0", "M": "#9aa6b8",
    "s": "#9aa3ad", "S": "#5f6770",
    "n": "#c4a06a", "N": "#8a6a40",
    "v": "#b0d462", "P": "#7a3518", "q": "#b5623a", "Q": "#da9068",
}
ICONS = {
    "moeda": ["..kkkkk..", ".kylllyk.", "kylyyyyYk", "kyyyoyyYk", "kyyyoyyYk",
              "kyyyoyyYk", "kyyyyyYYk", ".kYYYYYk.", "..kkkkk.."],
    "gota": ["....k....", "...kbk...", "..kcbbk..", ".kcbbbBk.", ".kcbbbBk.",
             "kcbbbbbBk", "kbbbbbBBk", ".kBBBBBk.", "..kkkkk.."],
    "folha": ["....k....", "...kek...", "k.kekek.k", "kekeEekek", ".keeEeek.",
              "..keEek..", "...kEk...", "....E....", "....E...."],
    "coracao": [".kk...kk.", "krrk.krrk", "kprrkrrRk", "kprrrrrRk", ".krrrrRk.",
                "..krrRk..", "...kRk...", "....k....", "........."],
    "estrela": ["....k....", "...kyk...", "kkkylykkk", "kyylllyyk", ".kyyyyyk.",
                "..kyyyk..", ".kyYkYyk.", ".kYk.kYk.", ".kk...kk."],
    "sol": ["y...y...y", ".y.kkk.y.", "..kllyk..", ".klyyyYk.", "yklyyyYky",
            ".kyyyYYk.", "..kYYYk..", ".y.kkk.y.", "y...y...y"],
    "lua": ["..kkkk...", ".kmmmk...", "kmmmk....", "kmmk.....", "kmmk.....",
            "kmmmk....", ".kmmmkkk.", "..kMMMMk.", "...kkkk.."],
    "lampada": ["..kkkkk..", ".klllyyk.", "kllyyyyYk", "klyyyyyYk", ".kyyyyYk.",
                "..kyyYk..", "..kSSSk..", "..kSsSk..", "...kkk..."],
    "pote": [".kkkkkkk.", ".kSsssSk.", "kcwccccck", "kcweeecck", "kcweEeeck",
             "kcceEEeck", "kccceecck", "kccccccck", ".kkkkkkk."],
    "bud": ["....k....", "...kvk...", "..kvwvk..", ".kvvvvvk.", ".kvwvvvk.",
            ".kvvvwvk.", "..kvvvk..", "...kEk...", "....E...."],
    "semente": [".........", "...kkk...", "..knnnk..", ".knNnnnk.", ".knnnnNk.",
                ".knnnNNk.", "..kNNNk..", "...kkk...", "........."],
    "broto": ["..kk.kk..", ".keekeek.", ".keeEeek.", "..kkEkk..", "....E....",
              "....E....", "....E....", "...kkk...", "..knnnk.."],
    "vaso": [".kkkkkkk.", "kQQqqqqPk", ".kqqqqqk.", ".kQqqqPk.", ".kqqqPPk.",
             "..kqqPk..", "..kqPPk..", "..kkkkk..", "........."],
    "relampago": ["....kkk..", "...kyyk..", "..kyyk...", ".kyyyykk.", ".kkkyyyk.",
                  "...kyyk..", "..kyyk...", "..kyk....", "..kk....."],
}
SWAPS = {
    "folha_amarela": ("folha", {"e": "#e0cf66", "E": "#9a8a2a"}),
    "folha_morta": ("folha", {"e": "#8a6c44", "E": "#4a3520"}),
    "lampada_off": ("lampada", {"l": "#c8ced4", "y": "#9aa3ad", "Y": "#5f6770"}),
    "encharcada": ("gota", {"b": "#2e5f96", "B": "#1b3a60", "c": "#5aaee8"}),
    "coracao_fraco": ("coracao", {"r": "#8a6a6a", "R": "#4a3a3a", "p": "#b8a0a0"}),
}
_icon_cache: dict[tuple, pygame.Surface] = {}


HUD_PNG = ASSETS / "png" / "hud"
# Ícone pequeno (9x9) -> ícone PNG 24x24 que o substitui quando pedido em tamanho grande (escala 2).
PNG_BIG = {"moeda": "moeda", "lampada": "lampada_acesa", "lampada_off": "lampada_apagada",
           "gota": "gota", "folha": "folha", "coracao": "coracao", "estrela": "estrela",
           "sol": "sol", "lua": "lua", "pote": "pote"}


def hud_png(name: str) -> pygame.Surface | None:
    """Ícone 24x24 da arte própria (assets/png/hud/<name>.png). None se faltar."""
    path = HUD_PNG / f"{name}.png"
    return pygame.image.load(str(path)) if path.exists() else None


def _big_png(name: str) -> pygame.Surface | None:
    """PNG recortado e centralizado numa caixa de 18x18 (o espaço do ícone 9x9 ampliado x2)."""
    img = hud_png(PNG_BIG[name]) if name in PNG_BIG else None
    if img is None:
        return None
    img = img.subsurface(img.get_bounding_rect()).copy()
    box = pygame.Surface((max(18, img.get_width()), max(18, img.get_height())), pygame.SRCALPHA)
    box.blit(img, img.get_rect(center=box.get_rect().center))
    return box


def icon(name: str, scale: int = 1) -> pygame.Surface:
    key = (name, scale)
    if key in _icon_cache:
        return _icon_cache[key]
    if scale == 2:
        big = _big_png(name)
        if big is not None:
            _icon_cache[key] = big
            return big
    swap = {}
    base = name
    if name in SWAPS:
        base, swap = SWAPS[name]
    rows = ICONS[base]
    s = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                s.set_at((x, y), C(swap.get(ch, _PAL[ch])))
    if scale > 1:
        s = pygame.transform.scale_by(s, scale)
    _icon_cache[key] = s
    return s


# ---------------------------------------------------------------- tecla e relógio
def keycap(label: str) -> pygame.Surface:
    from game import pixfont
    tw = pixfont.width(label)
    w, h = max(11, tw + 6), 13
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, OUTLINE, (0, 0, w, h), border_radius=2)
    pygame.draw.rect(s, C("#8f8a80"), (1, 1, w - 2, h - 2), border_radius=1)
    pygame.draw.rect(s, C("#e8e4da"), (1, 1, w - 2, h - 4), border_radius=1)
    pygame.draw.line(s, C("#ffffff"), (2, 1), (w - 3, 1))
    txt = pixfont.render(label, INK)
    s.blit(txt, ((w - txt.get_width()) // 2, -1))
    return s


def clock_face(minutes: float, size: int = 28) -> pygame.Surface:
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    pygame.draw.circle(s, OUTLINE, (c, c), c)
    pygame.draw.circle(s, WOOD[4], (c, c), c - 1)
    pygame.draw.circle(s, PAPER[4], (c, c), c - 3)
    for i in range(12):
        a = i * math.pi / 6
        r0 = c - 4 - (1 if i % 3 == 0 else 0)
        s.set_at((int(c + math.cos(a) * r0), int(c + math.sin(a) * r0)), INK if i % 3 == 0 else INK_MUTED)
    h = (minutes / 60) % 12
    for ang, ln, col in ((h / 12 * 2 * math.pi, c * 0.45, INK), ((minutes % 60) / 60 * 2 * math.pi, c * 0.7, C("#a0402a"))):
        a = ang - math.pi / 2
        pygame.draw.line(s, col, (c, c), (c + math.cos(a) * ln, c + math.sin(a) * ln), 1)
    s.set_at((c, c), OUTLINE)
    return s
