"""Cenário gerado por código: piso, paredes (com detalhes), vaso, mesa, timer, lâmpada, luz e ícones."""
from __future__ import annotations

import math
import random

import pygame

from game.config import TILE_W as _TW, TILE_H as _TH, WALL_H as _WH, ROOM_COLS, ROOM_ROWS, ART_SCALE, ASSETS
from game.pixel import ramp, pick, shade, finish, seed_of

C = pygame.Color
# Desenhado em 1x (tile 64x32) e ampliado ART_SCALE vezes (pixel grande, nítido).
TILE_W, TILE_H, WALL_H = _TW // ART_SCALE, _TH // ART_SCALE, _WH // ART_SCALE
HW, HH = TILE_W // 2, TILE_H // 2


def _up(s: pygame.Surface) -> pygame.Surface:
    return pygame.transform.scale_by(s, ART_SCALE) if ART_SCALE > 1 else s


WORLD_PNG = ASSETS / "png" / "world"
# Peças de parede com detalhe (índice do pedaço ao longo da parede -> arquivo).
WALL_DECALS_R = {1: "parede_dir_mylar", 5: "parede_dir_exaustor"}
WALL_DECALS_L = {4: "parede_esq_ventilador", 6: "parede_esq_higrometro"}


def world_png(name: str, size: tuple[int, int] | None = None) -> pygame.Surface | None:
    """Arte própria do cenário (assets/png/world/<name>.png), já no tamanho do mundo. None se faltar."""
    path = WORLD_PNG / f"{name}.png"
    if not path.exists():
        return None
    img = pygame.image.load(str(path))
    if size and img.get_size() != size:
        print(f"[arte] {path.name}: {img.get_size()} (esperado {size}); encaixando embaixo e centralizado")
        fit = pygame.Surface(size, pygame.SRCALPHA)
        fit.blit(img, img.get_rect(midbottom=(size[0] // 2, size[1])))
        img = fit
    return img


def _x2(fn):
    """Amplia o resultado (e números de posição que vierem junto) para o tamanho do mundo."""
    def wrap(*a, **k):
        out = fn(*a, **k)
        if isinstance(out, tuple):
            surf, extra = out
            extra = tuple(v * ART_SCALE for v in extra) if isinstance(extra, tuple) else extra * ART_SCALE
            return _up(surf), extra
        return _up(out)
    wrap.__name__, wrap.__doc__ = fn.__name__, fn.__doc__
    return wrap

FLOOR_A = ramp("#5e5a53", "#77726a", "#8f897f", "#a8a196", "#bdb6aa")
FLOOR_B = ramp("#55514b", "#6b665f", "#827c73", "#9a9389", "#aea79c")
GROUT = C("#3a3733")
WALL_R = ramp("#262d37", "#323b48", "#404b5a", "#4f5c6d", "#5f6e81", "#708196")
WALL_L = ramp("#2e3744", "#3c4756", "#4b5868", "#5b697b", "#6c7c8f", "#7e8fa3")
POT = ramp("#3f1c0c", "#5e2c14", "#82401f", "#a5562e", "#c47148", "#da9068")
SOIL = ramp("#1a110a", "#2a1b10", "#3d2a1a", "#523b27", "#6a5038")
WOOD = ramp("#33200f", "#4f3219", "#6d4624", "#8c5c31", "#a8743f", "#c18f58")
METAL = ramp("#2b3036", "#454c55", "#646d78", "#87919c", "#adb6bf", "#d4dbe1")
SCREEN = ramp("#0c1a10", "#12301a", "#1d5a2c", "#3a9a50", "#7fe08a")
PAPER = ramp("#6b5a3e", "#8f7a55", "#b49d72", "#d4c096", "#ebdcb8")
BLUE = ramp("#1b3048", "#2a4f76", "#3d72a6", "#5d95c8", "#8bbbe4")
SKIN = ramp("#8a4f2e", "#b8774a", "#dc9e6e", "#f1c08f", "#fad7ad")
LIGHT = C("#fff2b0")
METAL_D = METAL[1]


# ---------------------------------------------------------------- piso e paredes
def floor_tile(variant: int = 0) -> pygame.Surface:
    """Piso de cerâmica: 4 placas por tile, rejunte, bisel claro em cima e ruído leve."""
    rnd = random.Random(seed_of("piso", variant))
    s = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
    noise = {}
    for y in range(TILE_H):
        for x in range(TILE_W):
            a = (x + 0.5 - HW) / HW
            b = (y + 0.5) / HH
            gx, gy = (a + b) / 2, (b - a) / 2
            if not (0 <= gx < 1 and 0 <= gy < 1):
                continue
            u, v = gx * 2, gy * 2
            iu, iv = int(u), int(v)
            fu, fv = u - iu, v - iv
            r = FLOOR_A if (iu + iv) % 2 == 0 else FLOOR_B
            if fu < 0.045 or fv < 0.045:
                s.set_at((x, y), GROUT)
                continue
            key = (iu, iv)
            if key not in noise:
                noise[key] = rnd.uniform(-0.06, 0.06)
            val = 0.5 + noise[key] + rnd.uniform(-0.05, 0.05)
            if fu < 0.11 or fv < 0.11:
                val += 0.28
            elif fu > 0.93 or fv > 0.93:
                val -= 0.22
            s.set_at((x, y), pick(r, val, x, y))
    return s


def _wall_color(r, along: int, h: int, x: int, y: int, rnd) -> pygame.Color:
    if h <= 6:                                  # rodapé
        return pick(METAL, 0.62 if h == 6 else 0.28, x, y)
    if h >= WALL_H - 4:                         # acabamento de cima
        return pick(r, 0.95 if h == WALL_H - 4 else 0.75, x, y)
    seam = along % HW
    if seam == 0:
        return r[0]
    if seam == 1:
        return pick(r, 0.72, x, y)
    val = 0.52 + rnd.uniform(-0.04, 0.04) + 0.12 * (h / WALL_H)
    if h < 22:                                  # sombra perto do chão
        val -= (22 - h) / 22 * 0.3
    return pick(r, val, x, y)


def _decal_right(along: int, h: int, x: int, y: int):
    """Exaustor/grade de ventilação na parede de trás à direita."""
    if 150 <= along < 196 and 46 <= h < 72:
        if along in (150, 195) or h in (46, 71):
            return METAL[1]
        if along in (151, 194) or h in (47, 70):
            return METAL[4]
        return METAL[0] if (h - 48) % 4 < 2 else pick(METAL, 0.55, x, y)
    if 40 <= along < 90 and 14 <= h < 78:   # painel refletivo (mylar)
        if along in (40, 89) or h in (14, 77):
            return METAL[2]
        v = 0.7 + 0.25 * math.sin((along * 0.3) + h * 0.15)
        return pick(METAL, v, x, y)
    return None


def _decal_left(along: int, h: int, x: int, y: int):
    """Ventilador redondo e termo-higrômetro na parede da esquerda."""
    cx, ch, rad = 100, 50, 20
    d = math.hypot(along - cx, (h - ch) * 1.0)
    if d < rad:
        if d > rad - 2:
            return METAL[1]
        if d > rad - 4:
            return METAL[4]
        if d < 4:
            return METAL[3] if d < 2 else METAL[1]
        ang = math.atan2(h - ch, along - cx)
        blade = (ang * 3 / math.pi) % 2 < 0.9
        return pick(METAL, 0.62 if blade else 0.18, x, y)
    if 190 <= along < 220 and 40 <= h < 60:
        if along in (190, 219) or h in (40, 59):
            return METAL[2]
        if 193 <= along < 217 and 43 <= h < 57:
            digits = (along // 3 + h // 3) % 3 == 0 and 45 <= h < 55 and along % 5 != 0
            return SCREEN[4] if digits else SCREEN[1]
        return METAL[4]
    return None


def room_background() -> tuple[pygame.Surface, tuple[int, int]]:
    """Piso e paredes: usa a arte PNG se estiver completa, senão gera por código."""
    out = _room_png()
    return out if out is not None else _room_code()


def _room_png():
    tw, th, wh = TILE_W * ART_SCALE, TILE_H * ART_SCALE, WALL_H * ART_SCALE
    hw, hh = tw // 2, th // 2
    tiles = [world_png(f"piso_{i}", (tw, th)) for i in range(4)]
    wsize = (hw, wh + hh)
    wall_r, wall_l = world_png("parede_dir", wsize), world_png("parede_esq", wsize)
    if any(t is None for t in tiles) or wall_r is None or wall_l is None:
        return None
    width = (ROOM_COLS + ROOM_ROWS) * hw + 8
    height = (ROOM_COLS + ROOM_ROWS) * hh + wh + 8
    ox, oy = ROOM_ROWS * hw + 4, wh + 4
    s = pygame.Surface((width, height), pygame.SRCALPHA)
    for c in range(ROOM_COLS):                   # parede de trás à direita (ao longo de r = 0)
        img = world_png(WALL_DECALS_R[c], wsize) if c in WALL_DECALS_R else None
        s.blit(wall_r if img is None else img, (ox + c * hw, oy + c * hh - (wh - 1)))
    for r in range(ROOM_ROWS):                   # parede de trás à esquerda (ao longo de c = 0)
        img = world_png(WALL_DECALS_L[r], wsize) if r in WALL_DECALS_L else None
        s.blit(wall_l if img is None else img, (ox - (r + 1) * hw, oy + r * hh - (wh - 1)))
    for r in range(ROOM_ROWS):
        for c in range(ROOM_COLS):
            s.blit(tiles[(c * 7 + r * 13) % 4], (ox + (c - r) * hw - hw, oy + (c + r) * hh))
    return s, (ox, oy)


@_x2
def _room_code() -> tuple[pygame.Surface, tuple[int, int]]:
    """Desenha piso e paredes uma vez só. Devolve a superfície e onde fica o canto (0,0) da grade nela."""
    width = (ROOM_COLS + ROOM_ROWS) * HW + 4
    height = (ROOM_COLS + ROOM_ROWS) * HH + WALL_H + 4
    ox, oy = ROOM_ROWS * HW + 2, WALL_H + 2
    s = pygame.Surface((width, height), pygame.SRCALPHA)
    rnd = random.Random(seed_of("parede"))
    # parede de trás à direita (ao longo de r = 0)
    for along in range(ROOM_COLS * HW):
        base = along // 2
        for h in range(WALL_H):
            x, y = ox + along, oy + base - h
            col = _decal_right(along, h, x, y) or _wall_color(WALL_R, along, h, x, y, rnd)
            s.set_at((x, y), col)
    # parede de trás à esquerda (ao longo de c = 0)
    for along in range(1, ROOM_ROWS * HW + 1):
        base = along // 2
        for h in range(WALL_H):
            x, y = ox - along, oy + base - h
            col = _decal_left(along, h, x, y) or _wall_color(WALL_L, along, h, x, y, rnd)
            s.set_at((x, y), col)
    for h in range(WALL_H):                      # quina escura
        s.set_at((ox, oy - h), WALL_R[0])
    tiles = [floor_tile(i) for i in range(4)]
    for r in range(ROOM_ROWS):
        for c in range(ROOM_COLS):
            x = ox + (c - r) * HW - HW
            y = oy + (c + r) * HH
            s.blit(tiles[(c * 7 + r * 13) % 4], (x, y))
    return s, (ox, oy)


# ---------------------------------------------------------------- objetos
def pot() -> pygame.Surface:
    img = world_png("vaso", (64, 44))
    return img if img is not None else _pot()


@_x2
def _pot() -> pygame.Surface:
    """Vaso 32x22 com sombreado cilíndrico. A terra fica no centro da linha 4."""
    s = pygame.Surface((32, 22), pygame.SRCALPHA)
    rnd = random.Random(seed_of("vaso"))
    cx = 15.5
    for y in range(4, 22):
        w = 14.5 - (y - 4) * 0.22
        for x in range(32):
            nx = (x - cx) / w
            if abs(nx) > 1:
                continue
            val = 0.86 - abs(nx + 0.32) * 0.75
            if y in (8, 9):
                val -= 0.3 if y == 8 else 0.12
            if y >= 19:
                val -= 0.18
            s.set_at((x, y), pick(POT, val, x, y))
    for y in range(0, 9):
        for x in range(32):
            e = ((x - cx) / 15.5) ** 2 + ((y - 4) / 4.2) ** 2
            if e > 1:
                continue
            inner = ((x - cx) / 13) ** 2 + ((y - 4.3) / 3.0) ** 2
            if inner <= 1:
                v = 0.35 + rnd.uniform(-0.15, 0.15) + (0.4 if rnd.random() < 0.06 else 0)
                s.set_at((x, y), pick(SOIL, v, x, y))
            else:
                v = 0.95 if y < 4 else 0.62
                s.set_at((x, y), pick(POT, v, x, y))
    return finish(s, rim=0)


def table() -> pygame.Surface:
    img = world_png("mesa", (120, 100))
    return img if img is not None else _table()


@_x2
def _table() -> pygame.Surface:
    """Mesa de venda 60x50 com balança e potes."""
    s = pygame.Surface((60, 50), pygame.SRCALPHA)
    top = [(30, 4), (58, 18), (30, 32), (2, 18)]
    # tampo com veio de madeira
    pygame.draw.polygon(s, WOOD[3], top)
    for y in range(4, 33):
        for x in range(2, 59):
            if s.get_at((x, y)) == WOOD[3]:
                grain = math.sin((x * 0.5 + y) * 0.55) * 0.08
                s.set_at((x, y), pick(WOOD, 0.66 + grain + (0.12 if y < 10 else 0), x, y))
    pygame.draw.polygon(s, WOOD[2], [(2, 18), (30, 32), (30, 37), (2, 23)])
    pygame.draw.polygon(s, WOOD[1], [(30, 32), (58, 18), (58, 23), (30, 37)])
    for x, y in ((5, 23), (30, 37), (55, 23)):
        pygame.draw.rect(s, WOOD[1], (x - 1, y, 3, 11))
        pygame.draw.line(s, WOOD[3], (x - 1, y), (x - 1, y + 10))
    # balança digital
    pygame.draw.polygon(s, METAL[4], [(18, 13), (27, 9), (34, 13), (25, 17)])
    pygame.draw.polygon(s, METAL[2], [(18, 13), (25, 17), (25, 19), (18, 15)])
    pygame.draw.polygon(s, METAL[1], [(25, 17), (34, 13), (34, 15), (25, 19)])
    s.set_at((22, 15), SCREEN[4])
    s.set_at((23, 16), SCREEN[4])
    # potes de vidro com tampa
    for jx, jy in ((38, 15), (44, 18)):
        pygame.draw.rect(s, C("#9fc4c8"), (jx, jy - 7, 6, 8))
        pygame.draw.rect(s, C("#d8eef0"), (jx + 1, jy - 6, 1, 6))
        pygame.draw.rect(s, C("#4f8f3a"), (jx + 2, jy - 3, 3, 3))
        pygame.draw.rect(s, METAL[3], (jx, jy - 9, 6, 2))
    return finish(s, rim=0)


def switch(on_12: bool) -> pygame.Surface:
    img = world_png("timer_12" if on_12 else "timer_18", (40, 80))
    return img if img is not None else _switch(on_12)


@_x2
def _switch(on_12: bool) -> pygame.Surface:
    """Timer da lâmpada num poste, 20x40. Luz verde = 18/6, laranja = 12/12."""
    s = pygame.Surface((20, 40), pygame.SRCALPHA)
    pygame.draw.rect(s, METAL[1], (9, 16, 3, 24))
    pygame.draw.line(s, METAL[3], (9, 16), (9, 39))
    for y in range(0, 17):
        for x in range(2, 18):
            v = 0.7 - (x - 2) / 16 * 0.35 - (0.2 if y > 14 else 0)
            s.set_at((x, y), pick(METAL, v, x, y))
    pygame.draw.circle(s, METAL[5], (10, 8), 5)
    pygame.draw.circle(s, METAL[1], (10, 8), 5, 1)
    ang = math.pi * (0.25 if on_12 else -0.6)
    pygame.draw.line(s, METAL[0], (10, 8), (10 + 4 * math.cos(ang), 8 + 4 * math.sin(ang)))
    led = C("#e8893a") if on_12 else C("#6cbf45")
    pygame.draw.rect(s, led, (14, 2, 2, 2))
    return finish(s, rim=0)


def lamp(level: int, on: bool) -> pygame.Surface:
    img = world_png(f"lampada_{min(level, 2)}_{'on' if on else 'off'}", (128, 48))
    return img if img is not None else _lamp(level, on)


@_x2
def _lamp(level: int, on: bool) -> pygame.Surface:
    """Luminária 64x24: refletor (nível 1) ou painel de LED (nível 2)."""
    s = pygame.Surface((64, 24), pygame.SRCALPHA)
    if level >= 2:
        for y in range(6, 16):
            for x in range(2, 62):
                v = 0.55 + (0.25 if y < 8 else 0) - (0.25 if y > 13 else 0)
                s.set_at((x, y), pick(METAL, v, x, y))
        for i in range(10):
            col = LIGHT if on else METAL[1]
            pygame.draw.rect(s, col, (5 + i * 6, 14, 3, 2))
            if on:
                s.set_at((6 + i * 6, 16), C("#ffffff"))
    else:
        for y in range(4, 16):
            half = 8 + (y - 4) * 1.6
            for x in range(64):
                d = (x - 31.5) / half
                if abs(d) <= 1:
                    s.set_at((x, y), pick(METAL, 0.8 - abs(d + 0.3) * 0.6, x, y))
        pygame.draw.ellipse(s, LIGHT if on else METAL[1], (20, 14, 24, 5))
    return finish(s, rim=0)


@_x2
def light_pool(level: int) -> tuple[pygame.Surface, int]:
    """Cone e mancha de luz (para somar à tela). Devolve a superfície e a distância lâmpada->piso."""
    rad = 150 if level >= 2 else 112
    drop = 92
    w, h = rad * 2, drop + rad // 2 + 2
    s = pygame.Surface((w, h))
    cx = rad
    # anéis da mancha no piso, do maior para o menor
    rings = 7
    for i in range(rings):
        f = 1 - i / rings
        rect = pygame.Rect(0, 0, int(rad * 2 * f), int(rad * f))
        rect.center = (cx, drop)
        add = pygame.Surface(rect.size)
        pygame.draw.ellipse(add, (9, 8, 3), add.get_rect())
        s.blit(add, rect, special_flags=pygame.BLEND_RGB_ADD)
    # cone suave da lâmpada até o piso
    top_w = 26 if level >= 2 else 14
    for y in range(8, drop):
        t = y / drop
        half = top_w + (rad * 0.8 - top_w) * t
        add = pygame.Surface((int(half * 2), 1))
        add.fill((5, 4, 1) if (y % 2) else (4, 4, 1))
        s.blit(add, (cx - half, y), special_flags=pygame.BLEND_RGB_ADD)
    return s, drop


@_x2
def highlight_tile(color=(255, 255, 255, 90), thick: int = 1) -> pygame.Surface:
    s = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
    pts = [(HW, 0), (TILE_W - 1, HH), (HW, TILE_H - 1), (0, HH)]
    pygame.draw.polygon(s, color, pts, thick)
    return s


@_x2
def shadow(w: int, h: int, alpha: int = 80) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (0, 0, 0, alpha), s.get_rect())
    pygame.draw.ellipse(s, (0, 0, 0, alpha // 2), s.get_rect().inflate(-w // 3, -h // 3))
    return s


# ---------------------------------------------------------------- ícones da barra (24x24)
def tool_icon(tool: str, bud_ramp=None) -> pygame.Surface:
    s = pygame.Surface((24, 24), pygame.SRCALPHA)
    if tool == "mao":
        for y in range(9, 21):
            for x in range(6, 17):
                s.set_at((x, y), pick(SKIN, 0.8 - (x - 6) / 11 * 0.4, x, y))
        for i, fx in enumerate((6, 9, 12, 15)):
            top = 3 + (1 if i in (0, 3) else 0)
            for y in range(top, 10):
                s.set_at((fx, y), SKIN[4])
                s.set_at((fx + 1, y), SKIN[2])
        for y in range(11, 16):
            s.set_at((17 + (y - 11) // 2, y), SKIN[3])
    elif tool == "regador":
        for y in range(9, 20):
            for x in range(4, 16):
                s.set_at((x, y), pick(BLUE, 0.85 - (x - 4) / 12 * 0.6, x, y))
        pygame.draw.line(s, BLUE[2], (15, 15), (21, 8), 2)
        pygame.draw.rect(s, BLUE[4], (19, 6, 4, 3))
        pygame.draw.arc(s, BLUE[1], (5, 3, 9, 10), 0, math.pi, 2)
        for i in range(3):
            s.set_at((22, 10 + i * 2), C("#8bd0ff"))
    elif tool == "adubo":
        for y in range(5, 22):
            for x in range(5, 19):
                s.set_at((x, y), pick(PAPER, 0.8 - (x - 5) / 14 * 0.5, x, y))
        pygame.draw.line(s, PAPER[0], (5, 7), (18, 7))
        pygame.draw.circle(s, C("#4f9e32"), (12, 14), 4)
        pygame.draw.line(s, C("#24561a"), (12, 11), (12, 17))
    else:
        for y in range(3, 22):
            for x in range(5, 19):
                s.set_at((x, y), pick(PAPER, 0.85 - (x - 5) / 14 * 0.45, x, y))
        r = bud_ramp or ramp("#3d5a1a", "#98b844", "#e4f09a")
        pygame.draw.ellipse(s, r[2], (9, 7, 6, 9))
        pygame.draw.ellipse(s, r[-1], (10, 8, 2, 3))
        pygame.draw.line(s, C("#347a24"), (12, 15), (12, 19))
        pygame.draw.line(s, C("#4f9e32"), (12, 17), (9, 15))
    return finish(s, rim=0)
