"""Gerador de sprites 32x48: plantas (por fase, balanço e estado) e personagem (4 direções x 4 quadros).

É a arte base. PNGs em assets/png/ têm prioridade sobre ela (veja ARTE.md).
"""
from __future__ import annotations

import math
import random

import pygame

from game.config import SPRITE_W, SPRITE_H, ART_SCALE

W, H = SPRITE_W // ART_SCALE, SPRITE_H // ART_SCALE      # desenhado em 32x48; assets.py amplia
from game.pixel import ramp, pick, finish, seed_of

LEAF = ramp("#16300f", "#24561a", "#347a24", "#4f9e32", "#72c04a", "#9bdc6a")
LEAF_Y = ramp("#3a3510", "#6b5f1c", "#9a8a2a", "#c3b040", "#e0cf66", "#efe39a")
LEAF_DEAD = ramp("#2a1d10", "#4a3520", "#6b5030", "#8a6c44", "#a8885a", "#c4a676")
STEM = ramp("#1c3a12", "#2c5a1c", "#3f7a28", "#5a9a3a")
BUD = {
    "b": ramp("#3d5a1a", "#5f8a28", "#86b03e", "#b0d462", "#d8ee96"),
    "v": ramp("#33204a", "#553672", "#7b549c", "#a27fc4", "#c9ace4"),
}
TRICH = pygame.Color("#f6f1e2")
PISTIL_W = pygame.Color("#efe7d0")
PISTIL_O = pygame.Color("#e8893a")
SEED = ramp("#3a2614", "#6b4a2a", "#9a7448", "#c4a06a")

BASE_X, BASE_Y = 15.5, H - 2      # onde o caule sai da terra


# ================================================================ planta
class _Canvas:
    def __init__(self) -> None:
        self.s = pygame.Surface((W, H), pygame.SRCALPHA)

    def put(self, x, y, c) -> None:
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.s.set_at((x, y), c)

    def leaflet(self, px, py, ang, length, width, r, val) -> None:
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        mx, my = px + dx * length * 0.42, py + dy * length * 0.42
        tip = (px + dx * length, py + dy * length)
        pts = [(px, py), (mx + nx * width / 2, my + ny * width / 2), tip,
               (mx - nx * width / 2, my - ny * width / 2)]
        x0, y0 = int(px), int(py)
        pygame.draw.polygon(self.s, pick(r, val, x0, y0), pts)
        # metade de cima mais clara (luz vem de cima)
        upper = 1 if ny < 0 else -1
        pygame.draw.line(self.s, pick(r, val + 0.22, x0 + 1, y0),
                         (mx + upper * nx * width * 0.3, my + upper * ny * width * 0.3), tip)
        pygame.draw.line(self.s, pick(r, val - 0.3, x0, y0 + 1), (px, py),
                         (px + dx * length * 0.85, py + dy * length * 0.85))   # nervura

    def fan(self, cx, cy, ang, size, n, r, val, droop, rnd) -> None:
        """Folha de cannabis: n folíolos abertos em leque a partir de (cx, cy)."""
        order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))   # do lado para o centro
        for i in order:
            k = i - (n - 1) / 2
            a = ang + k * 0.5 + rnd.uniform(-0.05, 0.05)
            vx, vy = math.cos(a), math.sin(a) + droop * 0.9
            a = math.atan2(vy, vx)
            length = size * (1.05 - 0.15 * abs(k)) * (1 - 0.12 * droop)
            width = max(1.5, size * 0.2)
            v = val + 0.16 * (-math.sin(a)) + rnd.uniform(-0.05, 0.05)
            self.leaflet(cx, cy, a, length, width, r, v)

    def bud(self, cx, cy, rad, r, trich, pistil_o, rnd) -> None:
        ry = rad * 1.2
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rad) - 1, int(cx + rad) + 2):
                dx, dy = (x + 0.5 - cx) / rad, (y + 0.5 - cy) / ry
                if dx * dx + dy * dy > 1:
                    continue
                v = 0.55 - dy * 0.3 - dx * 0.2 + rnd.uniform(-0.12, 0.12)
                c = pick(r, v, x, y)
                roll = rnd.random()
                if roll < trich:
                    c = TRICH
                elif roll < trich + 0.06:
                    c = PISTIL_O if rnd.random() < pistil_o else PISTIL_W
                self.put(x, y, c)


def _stem_x(y, height, sway) -> float:
    t = (BASE_Y - y) / max(height, 1)
    return BASE_X + sway * 1.6 * t * t


def plant_sprite(phase: str, bud_key: str = "b", sway: int = 0, mood: str = "ok") -> pygame.Surface:
    """Desenha a planta. sway: -1, 0, 1 (balanço). mood: ok, sede (folhas caídas) ou fome (amareladas)."""
    cv = _Canvas()
    rnd = random.Random(seed_of("planta", phase, bud_key, mood))   # mesma planta em todos os quadros
    droop = 1.1 if mood == "sede" else 0.0
    bud_r = BUD.get(bud_key, BUD["b"])

    if phase == "semente":
        for y in range(BASE_Y - 2, BASE_Y + 1):
            for x in range(13, 19):
                if ((x - 15.5) / 3) ** 2 + ((y - BASE_Y + 1) / 1.6) ** 2 <= 1:
                    cv.put(x, y, pick(SEED, 0.7 - (x - 13) / 6 * 0.5, x, y))
        cv.put(16, BASE_Y - 3, LEAF[3])
        cv.put(16, BASE_Y - 4, LEAF[4])
        cv.put(17, BASE_Y - 5, LEAF[4])
        return finish(cv.s)

    if phase == "muda":
        height = 12
        for y in range(BASE_Y - height, BASE_Y + 1):
            cv.put(_stem_x(y, height, sway), y, STEM[2])
        top_x = _stem_x(BASE_Y - height, height, sway)
        for side in (-1, 1):   # cotilédones redondos
            cx = BASE_X + side * 3.5
            for y in range(BASE_Y - 6, BASE_Y - 3):
                for x in range(int(cx - 3), int(cx + 3)):
                    if ((x + 0.5 - cx) / 3) ** 2 + ((y + 0.5 - (BASE_Y - 4.5)) / 1.5) ** 2 <= 1:
                        cv.put(x, y, pick(LEAF, 0.6 - (y - BASE_Y + 6) * 0.1, x, y))
        cv.fan(top_x, BASE_Y - height, -math.pi + 0.55, 6, 3, LEAF, 0.55, droop, rnd)
        cv.fan(top_x, BASE_Y - height, -0.55, 6, 3, LEAF, 0.55, droop, rnd)
        return finish(cv.s)

    dead = phase == "morta"
    flowering = phase in ("floracao", "pronta")
    height = {"vegetativo": 30, "floracao": 38, "pronta": 39, "morta": 28}.get(phase, 30)
    nodes = {"vegetativo": 4, "floracao": 5, "pronta": 5, "morta": 4}.get(phase, 4)
    base_size = 10.5 if not flowering else 9.5
    if dead:
        droop = 1.3

    # caule (mais grosso embaixo)
    for y in range(BASE_Y - height, BASE_Y + 1):
        x = _stem_x(y, height, sway)
        thick = 3 if (BASE_Y - y) < height * 0.35 else 2
        r = LEAF_DEAD if dead else STEM
        for i in range(thick):
            cv.put(x - 1 + i, y, r[1 + i] if i < 2 else r[3])

    # pares de folhas nos nós, de baixo para cima (as de cima ficam na frente)
    node_pos = []
    for i in range(nodes):
        t = i / (nodes - 1)
        ny_ = BASE_Y - height * (0.22 + 0.68 * t)
        nx_ = _stem_x(ny_, height, sway)
        node_pos.append((nx_, ny_, t))
    for i, (nx_, ny_, t) in enumerate(node_pos):
        size = base_size * (1 - 0.45 * t)
        if flowering and t > 0.7:
            size *= 0.75
        spread = 0.38 if i % 2 == 0 else 0.75            # pares alternados (efeito de rotação)
        leaf_r = LEAF
        if dead:
            leaf_r = LEAF_DEAD
        elif (mood == "fome" and t < 0.6) or (phase == "pronta" and i == 0):
            leaf_r = LEAF_Y
        nleaf = 7 if size > 8 else 5 if size > 5.5 else 3
        if dead:
            nleaf = max(3, nleaf - 2)
        sway_a = sway * 0.06 * (0.4 + t)
        for side in (-1, 1):
            ang = (-math.pi + spread if side < 0 else -spread) + sway_a
            pet = size * 0.6
            fx = nx_ + math.cos(ang) * pet
            fy = ny_ + math.sin(ang) * pet + droop * 2
            pygame.draw.line(cv.s, (leaf_r if dead else STEM)[2], (nx_, ny_), (fx, fy))
            cv.fan(fx, fy, ang, size, nleaf, leaf_r, 0.5 - 0.08 * (1 - t) - 0.1 * droop, droop, rnd)
        if flowering:   # buds nos nós de cima
            if t > 0.3:
                rad = 1.8 + t * 1.2 + (0.5 if phase == "pronta" else 0)
                trich = 0.03 if phase == "floracao" else 0.2
                for side in (-1, 1):
                    cv.bud(nx_ + side * 3.2, ny_ - 1, rad, bud_r, trich,
                           0.15 if phase == "floracao" else 0.85, rnd)

    top_x = _stem_x(BASE_Y - height, height, sway)
    top_y = BASE_Y - height
    if flowering:   # cola principal: vários "nós" de bud empilhados
        big = 0.6 if phase == "pronta" else 0.0
        trich = 0.03 if phase == "floracao" else 0.22
        for k in range(6):
            cv.bud(top_x + rnd.uniform(-0.6, 0.6), top_y + 2 + k * 2.2, 3.2 + big - k * 0.15,
                   bud_r, trich, 0.15 if phase == "floracao" else 0.85, rnd)
        cv.bud(top_x, top_y, 2.6 + big, bud_r, trich, 0.15 if phase == "floracao" else 0.85, rnd)
    elif not dead:
        cv.fan(top_x, top_y + 2, -math.pi / 2 + sway * 0.1, 5.5, 5,
               LEAF, 0.62, droop * 0.5, rnd)
    return finish(cv.s)


# ================================================================ personagem
SKIN = ramp("#8a4f2e", "#b8774a", "#dc9e6e", "#f1c08f", "#fad7ad")
HAIR = ramp("#1e110a", "#3a2214", "#5a3820", "#7a5030", "#986a40")
SHIRT = ramp("#1b3a5a", "#2b5c87", "#3d7fb8", "#5a9ed6", "#86bde8")
APRON = ramp("#1a3418", "#2a5426", "#3a7434", "#55964a", "#78b468")
JEANS = ramp("#171a28", "#242840", "#343a58", "#4a5278", "#636c94")
SHOE = ramp("#120c07", "#2a1d14", "#46321f", "#62482e")
EYE = pygame.Color("#1a1a1a")
WHITE = pygame.Color("#ffffff")
BLUSH = pygame.Color("#e8907a")


def _cyl(s, x0, y0, x1, y1, r, light=-0.35, base=0.55, amp=0.38) -> None:
    """Retângulo com sombreado cilíndrico (claro à esquerda) e dithering."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            nx = 0 if x1 == x0 else (x - x0) / (x1 - x0) * 2 - 1
            v = base + amp * (1 - abs(nx - light)) - amp * 0.45
            if 0 <= x < W and 0 <= y < H:
                s.set_at((x, y), pick(r, v, x, y))


def _ellipse(s, cx, cy, rx, ry, r, light=-0.4, base=0.6) -> None:
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if dx * dx + dy * dy <= 1 and 0 <= x < W and 0 <= y < H:
                v = base + 0.3 * (1 - abs(dx - light)) - 0.12 * dy - 0.15
                s.set_at((x, y), pick(r, v, x, y))


def _front_or_back(d: str, f: int) -> pygame.Surface:
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    bob = 1 if f in (1, 3) else 0
    up_l = 2 if f == 1 else 0
    up_r = 2 if f == 3 else 0
    # pernas e sapatos
    _cyl(s, 11, 36 - up_l, 14, 43 - up_l, JEANS)
    _cyl(s, 17, 36 - up_r, 20, 43 - up_r, JEANS)
    _cyl(s, 10, 44 - up_l, 14, 46 - up_l, SHOE)
    _cyl(s, 17, 44 - up_r, 21, 46 - up_r, SHOE)
    # tronco
    _cyl(s, 9, 22 + bob, 22, 36, SHIRT)
    # braços (balançam ao contrário das pernas)
    swing = {1: 1, 3: -1}.get(f, 0)
    _cyl(s, 6, 23 + bob + swing, 8, 32 + bob + swing, SHIRT, base=0.45)
    _cyl(s, 23, 23 + bob - swing, 25, 32 + bob - swing, SHIRT, base=0.35)
    _cyl(s, 6, 33 + bob + swing, 8, 35 + bob + swing, SKIN)
    _cyl(s, 23, 33 + bob - swing, 25, 35 + bob - swing, SKIN, base=0.4)
    if d == "s":
        # avental verde com bolso
        _cyl(s, 11, 27 + bob, 20, 38, APRON)
        for y in range(22 + bob, 27 + bob):
            s.set_at((12, y), APRON[1])
            s.set_at((19, y), APRON[1])
        _cyl(s, 13, 31 + bob, 18, 34 + bob, APRON, base=0.35)
        for x in range(13, 19):
            s.set_at((x, 31 + bob), APRON[4])
    else:
        # alças do avental cruzadas nas costas e laço
        for i in range(12):
            s.set_at((11 + i * 9 // 11, 23 + bob + i), APRON[2])
            s.set_at((20 - i * 9 // 11, 23 + bob + i), APRON[2])
        _cyl(s, 13, 33 + bob, 18, 35 + bob, APRON)
    # pescoço e cabeça
    _cyl(s, 14, 19 + bob, 17, 22 + bob, SKIN, base=0.35)
    hy = 13.5 + bob
    if d == "s":
        _ellipse(s, 15.5, hy, 7.2, 7.4, SKIN)
        # cabelo: topo e laterais com franja irregular
        for y in range(int(hy - 9), int(hy + 4)):
            for x in range(7, 25):
                dx, dy = (x + 0.5 - 15.5) / 8, (y + 0.5 - (hy - 1)) / 8.2
                if dx * dx + dy * dy > 1:
                    continue
                fringe = hy - 3 + (1 if x % 3 == 0 else 0) + (1 if x in (9, 22) else 0)
                side = (x <= 9 or x >= 22) and y < hy + 3
                if y < fringe or side:
                    v = 0.5 - dy * 0.25 - (x - 15.5) / 30 + (0.25 if x in (12, 13) and y < hy - 4 else 0)
                    s.set_at((x, y), pick(HAIR, v, x, y))
        ey = int(hy + 1)
        for ex in (12, 18):
            s.set_at((ex, ey), EYE)
            s.set_at((ex + 1, ey), EYE)
            s.set_at((ex, ey + 1), EYE)
            s.set_at((ex + 1, ey + 1), EYE)
            s.set_at((ex, ey), WHITE)
            s.set_at((ex, ey - 2), HAIR[1])
            s.set_at((ex + 1, ey - 2), HAIR[1])
        s.set_at((11, ey + 3), BLUSH)
        s.set_at((20, ey + 3), BLUSH)
        s.set_at((15, ey + 4), SKIN[0])
        s.set_at((16, ey + 4), SKIN[0])
    else:
        for y in range(int(hy - 9), int(hy + 7)):
            for x in range(7, 25):
                dx, dy = (x + 0.5 - 15.5) / 8, (y + 0.5 - (hy - 0.5)) / 8.4
                if dx * dx + dy * dy <= 1:
                    v = 0.55 - dy * 0.3 - (x - 15.5) / 28 + (0.2 if (x + y) % 7 == 0 else 0)
                    s.set_at((x, y), pick(HAIR, v, x, y))
    return s


def _side(f: int) -> pygame.Surface:
    """Perfil olhando para a direita."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    bob = 1 if f in (1, 3) else 0
    spread = {1: 1, 3: -1}.get(f, 0)
    # perna de trás, mais escura
    bx = 14 - 3 * spread if spread else 14
    _cyl(s, bx, 36, bx + 3, 44, JEANS, base=0.35)
    _cyl(s, bx, 44, bx + 5, 46, SHOE, base=0.3)
    # tronco e avental
    _cyl(s, 11, 22 + bob, 21, 36, SHIRT)
    _cyl(s, 18, 27 + bob, 22, 38, APRON, light=0.2)
    # perna da frente
    fx = 16 + 3 * spread if spread else 16
    _cyl(s, fx, 36, fx + 3, 44, JEANS)
    _cyl(s, fx, 44, fx + 6, 46, SHOE)
    # braço da frente (balança)
    ax = 14 - 2 * spread
    _cyl(s, ax, 23 + bob, ax + 3, 32 + bob, SHIRT, base=0.5)
    _cyl(s, ax, 33 + bob, ax + 3, 35 + bob, SKIN)
    # cabeça
    _cyl(s, 15, 19 + bob, 18, 22 + bob, SKIN, base=0.35)
    hy = 13.5 + bob
    _ellipse(s, 16.5, hy, 7, 7.4, SKIN, light=0.3)
    for y in range(int(hy - 9), int(hy + 6)):
        for x in range(7, 25):
            dx, dy = (x + 0.5 - 16.0) / 8, (y + 0.5 - (hy - 1)) / 8.2
            if dx * dx + dy * dy > 1:
                continue
            back = x <= 14 and y < hy + 5 - (x - 7) * 0.2
            top = y < hy - 3 + (1 if x % 3 == 0 else 0)
            if back or top:
                v = 0.5 - dy * 0.25 + (0.25 if x in (13, 14) and y < hy - 4 else 0)
                s.set_at((x, y), pick(HAIR, v, x, y))
    ey = int(hy + 1)
    s.set_at((20, ey), WHITE)
    s.set_at((21, ey), EYE)
    s.set_at((20, ey + 1), EYE)
    s.set_at((21, ey + 1), EYE)
    s.set_at((20, ey - 2), HAIR[1])
    s.set_at((21, ey - 2), HAIR[1])
    s.set_at((24, ey + 2), SKIN[3])
    s.set_at((23, ey + 3), SKIN[1])
    s.set_at((19, ey + 3), BLUSH)
    s.set_at((21, ey + 4), SKIN[0])
    return s


def player_sprite(d: str, f: int) -> pygame.Surface:
    """d: s (frente), n (costas), l (perfil direita), o (perfil esquerda). f: quadro 0–3."""
    if d in ("s", "n"):
        s = _front_or_back(d, f)
    else:
        s = _side(f)
        if d == "o":
            s = pygame.transform.flip(s, True, False)
    return finish(s)
