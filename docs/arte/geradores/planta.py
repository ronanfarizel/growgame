"""Gerador das 11 artes da planta de perto na inspeção (256x384 RGBA) — Tarefa 20.

Usa apenas Python padrão + pygame e reaproveita as paletas de buds.py (mesma pasta).
Ao rodar, grava os 11 PNGs em assets/png/inspecao/:
  - default_{muda,vegetativo,floracao,pronta,morta}.png  (folhas verdes, buds verde-limão)
  - lenta_{muda,vegetativo,floracao,pronta}.png          (folhas verde-azuladas escuras, buds roxos)
  - rapida_{floracao,pronta}.png                         (folhas verdes, buds rosa/magenta)
"""
from __future__ import annotations

import math
import os
import random
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

GEN_DIR = Path(__file__).resolve().parent
if str(GEN_DIR) not in sys.path:
    sys.path.insert(0, str(GEN_DIR))
import buds  # noqa: E402

W = 256
H = 384

# Margem livre (~8+ px nas laterais e no topo) porque o jogo balança a planta
MARGIN_X = 10
MARGIN_TOP = 10

# Posição do vaso nas últimas ~60 linhas (y=324..383), caule saindo do centro da terra
POT_CX = 128.0
POT_CY = 338.0
POT_RIM_RX = 106.0
POT_RIM_RY = 14.0
SOIL_RX = 94.0
SOIL_RY = 10.0

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "assets" / "png" / "inspecao"

LIGHT_X = buds.LIGHT_X
LIGHT_Y = buds.LIGHT_Y
LIGHT_Z = buds.LIGHT_Z
BAYER2 = buds.BAYER2

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]

_CALYX_PEAK = buds._CALYX_PEAK
_LEAF_PEAK = buds._LEAF_PEAK

BUD_PALETTES: dict[str, buds.GeneticPalette] = {
    "default": buds.PALETTES[0],  # verde-limão
    "lenta": buds.PALETTES[1],    # roxo
    "rapida": buds.PALETTES[2],   # rosa/magenta
}


@dataclass(frozen=True)
class PlantColors:
    leaf: tuple[RGB, ...]   # 7 tons: 0=contorno, 1..5=sombra->luz, 6=nervura clara
    stem: tuple[RGB, ...]   # 5 tons: 0=contorno, 1..4=sombra->luz


PLANT_COLORS: dict[str, PlantColors] = {
    "default": PlantColors(
        leaf=(
            (16, 44, 14),
            (26, 68, 22),
            (42, 102, 32),
            (66, 142, 44),
            (102, 180, 62),
            (142, 212, 86),
            (176, 232, 118),
        ),
        stem=(
            (18, 42, 14),
            (36, 76, 26),
            (58, 112, 38),
            (88, 146, 54),
            (118, 174, 74),
        ),
    ),
    "rapida": PlantColors(
        leaf=(
            (16, 46, 14),
            (28, 72, 22),
            (46, 108, 32),
            (72, 148, 46),
            (108, 186, 64),
            (148, 216, 90),
            (182, 236, 122),
        ),
        stem=(
            (18, 44, 14),
            (38, 80, 26),
            (62, 118, 40),
            (92, 152, 56),
            (122, 180, 76),
        ),
    ),
    "lenta": PlantColors(
        leaf=(
            (10, 32, 32),
            (20, 52, 50),
            (32, 80, 70),
            (48, 112, 92),
            (74, 146, 118),
            (106, 176, 144),
            (138, 204, 174),
        ),
        stem=(
            (12, 34, 30),
            (26, 60, 52),
            (42, 90, 74),
            (66, 122, 98),
            (94, 150, 122),
        ),
    ),
    "morta": PlantColors(
        leaf=(
            (36, 22, 12),
            (58, 38, 20),
            (84, 56, 30),
            (112, 78, 42),
            (140, 102, 58),
            (164, 124, 74),
            (178, 140, 90),
        ),
        stem=(
            (34, 22, 12),
            (60, 40, 22),
            (86, 60, 34),
            (114, 82, 48),
            (138, 104, 64),
        ),
    ),
}

POT_RAMP: tuple[RGB, ...] = (
    (46, 22, 12),    # 0 contorno
    (96, 44, 24),    # 1 sombra forte sob a borda
    (124, 58, 32),   # 2 lado esquerdo sombreado
    (152, 76, 42),   # 3 terracota médio
    (174, 92, 52),   # 4 terracota iluminado
    (194, 112, 68),  # 5 brilho da borda
)

SOIL_RAMP: tuple[RGB, ...] = (
    (28, 18, 10),
    (44, 28, 18),
    (58, 38, 24),
    (74, 50, 32),
    (92, 64, 42),
)

DRY_SOIL_RAMP: tuple[RGB, ...] = (
    (36, 24, 14),
    (56, 38, 24),
    (74, 52, 34),
    (94, 68, 44),
    (112, 84, 56),
)

# Especificação exata dos 11 PNGs pedidos na Tarefa 20
TARGETS: tuple[tuple[str, str], ...] = (
    ("default", "muda"),
    ("default", "vegetativo"),
    ("default", "floracao"),
    ("default", "pronta"),
    ("default", "morta"),
    ("lenta", "muda"),
    ("lenta", "vegetativo"),
    ("lenta", "floracao"),
    ("lenta", "pronta"),
    ("rapida", "floracao"),
    ("rapida", "pronta"),
)


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _sample_ramp(ramp: tuple[RGB, ...], val: float, x: int, y: int, lo: int = 1, hi: int | None = None) -> RGB:
    if hi is None:
        hi = len(ramp) - 1
    v = _clamp(val, 0.0, 1.0)
    scaled = lo + v * (hi - lo)
    idx = int(math.floor(scaled))
    frac = scaled - idx
    thresh = 0.22 + 0.56 * BAYER2[y & 1][x & 1]
    if idx < hi and frac > thresh:
        idx += 1
    idx = max(lo, min(hi, idx))
    return ramp[idx]


def _put(grid: list[list[RGBA]], x: int, y: int, rgb: RGB, respect_margin: bool = True) -> None:
    if respect_margin:
        if x < MARGIN_X or x >= W - MARGIN_X or y < MARGIN_TOP or y >= H:
            return
    elif not (0 <= x < W and 0 <= y < H):
        return
    grid[y][x] = (rgb[0], rgb[1], rgb[2], 255)


def _draw_pot_and_soil(grid: list[list[RGBA]], dry: bool = False) -> None:
    """Desenha a boca do vaso de barro e a terra nas últimas ~60 linhas (y=324..383)."""
    rng = random.Random(2099)
    soil = DRY_SOIL_RAMP if dry else SOIL_RAMP

    # 1. Corpo cônico do vaso abaixo da borda (y=342..383)
    for y in range(342, H):
        t = (y - 342.0) / (H - 343.0)
        hw = 100.0 - 12.5 * t
        x0 = int(math.floor(POT_CX - hw))
        x1 = int(math.ceil(POT_CX + hw))
        for x in range(x0, x1 + 1):
            dx = (x - POT_CX) / max(hw, 1.0)
            if abs(dx) > 1.0:
                continue
            if abs(dx) > 0.985 or y == H - 1:
                rgb = POT_RAMP[0]
            else:
                # Sombra logo abaixo da aba da borda do vaso
                rim_y = POT_CY + POT_RIM_RY * math.sqrt(max(0.0, 1.0 - min(1.0, ((x - POT_CX) / POT_RIM_RX) ** 2)))
                under_lip = y - rim_y
                if under_lip < 3.5:
                    rgb = POT_RAMP[1]
                else:
                    # Lado esquerdo sombreado, lado direito iluminado (estilo do vaso original)
                    if dx < -0.26:
                        shade = 0.20 + 0.16 * (dx + 1.0)
                    else:
                        shade = 0.48 + 0.36 * math.sin(_clamp((dx + 0.26) / 1.26) * math.pi * 0.78)
                    rgb = _sample_ramp(POT_RAMP, shade, x, y, lo=1, hi=4)
            _put(grid, x, y, rgb, respect_margin=False)

    # 2. Borda elíptica superior do vaso (y=324..352)
    for y in range(int(POT_CY - POT_RIM_RY) - 1, int(POT_CY + POT_RIM_RY) + 2):
        for x in range(int(POT_CX - POT_RIM_RX) - 1, int(POT_CX + POT_RIM_RX) + 2):
            nx = (x - POT_CX) / POT_RIM_RX
            ny = (y - POT_CY) / POT_RIM_RY
            d = nx * nx + ny * ny
            if d > 1.0:
                continue
            if d > 0.945:
                rgb = POT_RAMP[0]
            else:
                shade = 0.52 + 0.32 * nx - 0.16 * ny
                rgb = _sample_ramp(POT_RAMP, shade, x, y, lo=2, hi=5)
            _put(grid, x, y, rgb, respect_margin=False)

    # 3. Terra dentro da boca do vaso (y=328..348)
    for y in range(int(POT_CY - SOIL_RY) - 1, int(POT_CY + SOIL_RY) + 2):
        for x in range(int(POT_CX - SOIL_RX) - 1, int(POT_CX + SOIL_RX) + 2):
            nx = (x - POT_CX) / SOIL_RX
            ny = (y - POT_CY) / SOIL_RY
            d = nx * nx + ny * ny
            if d > 1.0:
                continue
            if d > 0.92 and ny < 0.2:
                rgb = POT_RAMP[0]
            else:
                # Textura orgânica de terra úmida/seca com grânulos
                n_val = 0.36 + 0.14 * nx + 0.10 * ny + rng.uniform(-0.24, 0.24)
                if rng.random() < 0.06:
                    n_val += 0.34
                # Sombra suave ao redor da base do caule (x≈128, y≈338)
                stem_d = math.hypot((x - POT_CX) * 0.7, (y - POT_CY) * 1.4)
                if stem_d < 11.0:
                    n_val -= 0.28 * (1.0 - stem_d / 11.0)
                rgb = _sample_ramp(soil, n_val, x, y, lo=0, hi=4)
            _put(grid, x, y, rgb, respect_margin=False)


def _quad_bezier(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    t: float,
) -> tuple[float, float, float, float]:
    """Retorna (x, y, nx, ny) onde (nx, ny) é normal unitária à direita da curva."""
    mt = 1.0 - t
    x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
    y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
    dx = 2.0 * mt * (p1[0] - p0[0]) + 2.0 * t * (p2[0] - p1[0])
    dy = 2.0 * mt * (p1[1] - p0[1]) + 2.0 * t * (p2[1] - p1[1])
    mag = math.hypot(dx, dy) or 1.0
    # Normal unitária perpendicular
    nx = -dy / mag
    ny = dx / mag
    return x, y, nx, ny


def _draw_tapered_branch(
    grid: list[list[RGBA]],
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    r0: float,
    r1: float,
    stem_ramp: tuple[RGB, ...],
    node_ts: tuple[float, ...] = (),
    shade_shift: float = 0.0,
) -> None:
    """Desenha um caule ou galho curvado com espessura variável, nós leves e contorno colorido."""
    approx_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(20, int(approx_len * 2.2))

    mask: dict[tuple[int, int], tuple[float, float]] = {}
    for i in range(steps + 1):
        t = i / steps
        cx, cy, nx, ny = _quad_bezier(p0, p1, p2, t)
        r = r0 + (r1 - r0) * t
        # Leve inchaço botânico nos nós do caule
        for nt in node_ts:
            dt = abs(t - nt)
            if dt < 0.035:
                r += 1.15 * (1.0 - dt / 0.035)
        ir = int(math.ceil(r)) + 1
        icx = int(round(cx))
        icy = int(round(cy))
        for oy in range(-ir, ir + 1):
            for ox in range(-ir, ir + 1):
                px = icx + ox
                py = icy + oy
                if px < MARGIN_X or px >= W - MARGIN_X or py < MARGIN_TOP or py >= H:
                    continue
                dist = math.hypot(px - cx, py - cy)
                if dist <= r:
                    # Projeção lateral na direção da luz
                    lat = ((px - cx) * LIGHT_X + (py - cy) * LIGHT_Y) / max(r, 0.5)
                    prev = mask.get((px, py))
                    if prev is None or dist < prev[0]:
                        mask[(px, py)] = (dist, lat)

    for (x, y), (_dist, lat) in mask.items():
        is_border = any(
            (x + ox, y + oy) not in mask
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        if is_border:
            rgb = stem_ramp[0]
        else:
            # Sombra leve perto da terra
            soil_occ = -0.18 * max(0.0, (y - 315.0) / 25.0)
            shade = 0.52 + 0.42 * lat + shade_shift + soil_occ
            rgb = _sample_ramp(stem_ramp, shade, x, y, lo=1, hi=len(stem_ramp) - 1)
        _put(grid, x, y, rgb)


def _draw_petiole(
    grid: list[list[RGBA]],
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    col_main: RGB,
    col_dark: RGB,
    thick: bool = False,
) -> None:
    """Desenha pecíolo fino (talo da folha) ligando o galho ao leque de folíolos."""
    steps = max(14, int(math.hypot(p2[0] - p0[0], p2[1] - p0[1]) * 2.5))
    pts: list[tuple[int, int]] = []
    for i in range(steps + 1):
        t = i / steps
        cx, cy, _, _ = _quad_bezier(p0, p1, p2, t)
        ix, iy = int(round(cx)), int(round(cy))
        if not pts or pts[-1] != (ix, iy):
            pts.append((ix, iy))
    for i, (x, y) in enumerate(pts):
        col = col_dark if i < len(pts) // 3 else col_main
        _put(grid, x, y, col)
        if thick and i < len(pts) * 2 // 3:
            _put(grid, x, y + 1, col_dark)


def _draw_cotyledon(
    grid: list[list[RGBA]],
    bx: float,
    by: float,
    angle: float,
    length: float,
    width: float,
    leaf_ramp: tuple[RGB, ...],
) -> None:
    """Desenha um cotilédone arredondado da muda jovem."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    tx = bx + ux * length
    ty = by + uy * length
    pad = int(math.ceil(width)) + 3
    x0 = max(MARGIN_X, int(math.floor(min(bx, tx))) - pad)
    x1 = min(W - MARGIN_X - 1, int(math.ceil(max(bx, tx))) + pad)
    y0 = max(MARGIN_TOP, int(math.floor(min(by, ty))) - pad)
    y1 = min(H - 1, int(math.ceil(max(by, ty))) + pad)

    mask: dict[tuple[int, int], float] = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = x - bx
            dy = y - by
            t = (dx * ux + dy * uy) / length
            if t <= 0.02 or t >= 0.98:
                continue
            s = dx * px + dy * py
            hw = 0.5 * width * math.sin(t * math.pi) ** 0.72
            if abs(s) <= hw:
                side_l = (px * LIGHT_X + py * LIGHT_Y) * (s / max(hw, 0.5))
                shade = 0.45 + 0.28 * t + 0.22 * side_l
                mask[(x, y)] = _clamp(shade, 0.0, 1.0)

    for (x, y), shade in mask.items():
        is_border = any((x + ox, y + oy) not in mask for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        rgb = leaf_ramp[0] if is_border else _sample_ramp(leaf_ramp, shade, x, y, lo=2, hi=5)
        _put(grid, x, y, rgb)


def _draw_leaflet(
    grid: list[list[RGBA]],
    bx: float,
    by: float,
    angle: float,
    length: float,
    max_width: float,
    bend: float,
    teeth: int,
    leaf_ramp: tuple[RGB, ...],
    shade_shift: float,
) -> None:
    """Desenha um folíolo longo, estreito e serrilhado com nervura central (estilo folha_saudavel)."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    tx = bx + ux * length + px * (bend * length)
    ty = by + uy * length + py * (bend * length)
    pad = int(math.ceil(max_width + abs(bend) * length + 4))
    x0 = max(MARGIN_X, int(math.floor(min(bx, tx))) - pad)
    x1 = min(W - MARGIN_X - 1, int(math.ceil(max(bx, tx))) + pad)
    y0 = max(MARGIN_TOP, int(math.floor(min(by, ty))) - pad)
    y1 = min(H - 1, int(math.ceil(max(by, ty))) + pad)

    pixels: dict[tuple[int, int], tuple[float, float, bool]] = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = x - bx
            dy = y - by
            t = (dx * ux + dy * uy) / length
            if t <= 0.01 or t >= 0.995:
                continue
            s = (dx * px + dy * py) - bend * length * (t * t)
            base_hw = 0.5 * max_width * ((t ** 0.38) * ((1.0 - t) ** 0.72) / _LEAF_PEAK)
            if 0.14 < t < 0.92 and teeth >= 3:
                phase = (t - 0.14) * teeth / 0.78
                frac = phase - math.floor(phase)
                saw = (frac / 0.72) if frac < 0.72 else (1.0 - (frac - 0.72) / 0.28)
                hw = base_hw * (0.72 + 0.46 * saw)
            else:
                hw = base_hw
            if abs(s) <= hw:
                # Lâmina em 2 planos (metade iluminada mais clara que a metade sombreada, como folha_saudavel)
                sn = s / max(hw, 0.5)
                plane = 0.14 if (px * LIGHT_X + py * LIGHT_Y) * sn >= 0 else -0.12
                shade = 0.38 + 0.30 * t + plane + shade_shift
                is_vein = abs(s) < 0.68 and 0.05 < t < 0.88
                pixels[(x, y)] = (t, _clamp(shade, 0.0, 1.0), is_vein)

    for (x, y), (_t, shade, is_vein) in pixels.items():
        is_border = any(
            (x + ox, y + oy) not in pixels
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        if is_border:
            rgb = leaf_ramp[0] if shade < 0.55 else leaf_ramp[1]
        elif is_vein:
            # Nervura central clara e nítida
            vein_idx = 4 if shade_shift < -0.14 else (5 if shade_shift < -0.04 else 6)
            rgb = leaf_ramp[vein_idx]
        else:
            hi_lim = 4 if shade_shift < -0.14 else 5
            rgb = _sample_ramp(leaf_ramp, shade, x, y, lo=1, hi=hi_lim)
        _put(grid, x, y, rgb)


def _draw_fan_leaf(
    grid: list[list[RGBA]],
    attach_x: float,
    attach_y: float,
    hub_x: float,
    hub_y: float,
    main_angle: float,
    scale: float,
    num_leaflets: int,
    leaf_ramp: tuple[RGB, ...],
    stem_ramp: tuple[RGB, ...],
    shade_shift: float = 0.0,
    droop: float = 0.14,
) -> None:
    """Desenha uma folha completa em leque (3, 5 ou 7 folíolos serrilhados) com pecíolo."""
    # Pecíolo curvado ligando o galho ao ponto de união dos folíolos
    mid_x = 0.5 * (attach_x + hub_x)
    mid_y = 0.5 * (attach_y + hub_y) - 2.5
    _draw_petiole(
        grid,
        (attach_x, attach_y),
        (mid_x, mid_y),
        (hub_x, hub_y),
        stem_ramp[2] if shade_shift >= -0.10 else stem_ramp[1],
        stem_ramp[0],
        thick=(scale >= 34.0),
    )

    if num_leaflets >= 7:
        specs = (
            (-1.28, 0.44, 0.18),
            (1.28, 0.44, 0.18),
            (-0.84, 0.68, 0.21),
            (0.84, 0.68, 0.21),
            (-0.42, 0.86, 0.23),
            (0.42, 0.86, 0.23),
            (0.00, 1.00, 0.25),
        )
    elif num_leaflets >= 5:
        specs = (
            (-0.96, 0.56, 0.20),
            (0.96, 0.56, 0.20),
            (-0.46, 0.82, 0.23),
            (0.46, 0.82, 0.23),
            (0.00, 1.00, 0.25),
        )
    elif num_leaflets == 3:
        specs = (
            (-0.62, 0.68, 0.24),
            (0.62, 0.68, 0.24),
            (0.00, 1.00, 0.27),
        )
    else:
        specs = ((0.00, 1.00, 0.30),)

    # Desenha dos folíolos laterais para o central (para o central sobrepor a base dos laterais)
    for rel_ang, len_f, wid_f in specs:
        ang = main_angle + rel_ang
        length = scale * len_f
        width = max(3.6, scale * wid_f)
        # Curvatura gravitacional suave para baixo
        ux = math.cos(ang)
        uy = math.sin(ang)
        px = -uy
        py = ux
        # Projeta gravidade (0, +1) no eixo perpendicular do folíolo
        grav_bend = py * droop * (0.65 + 0.55 * abs(ux))
        teeth = max(3, min(7, int(round(length / 6.2))))
        l_shade = shade_shift + (0.06 if rel_ang == 0.0 else -0.02 * abs(rel_ang))
        _draw_leaflet(
            grid,
            hub_x,
            hub_y,
            ang,
            length,
            width,
            grav_bend,
            teeth,
            leaf_ramp,
            l_shade,
        )


def _draw_mini_calyx(
    grid: list[list[RGBA]],
    bud_pal: buds.GeneticPalette,
    bx: float,
    by: float,
    angle: float,
    length: float,
    width: float,
    bend: float,
    global_shade: float,
) -> tuple[float, float]:
    """Desenha um cálice em forma de gota na escala da planta grande (mesmo estilo de buds.py)."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    tx = bx + ux * length + px * (bend * length)
    ty = by + uy * length + py * (bend * length)
    pad = int(math.ceil(width + abs(bend) * length + 3))
    x0 = max(MARGIN_X, int(math.floor(min(bx, tx))) - pad)
    x1 = min(W - MARGIN_X - 1, int(math.ceil(max(bx, tx))) + pad)
    y0 = max(MARGIN_TOP, int(math.floor(min(by, ty))) - pad)
    y1 = min(H - 1, int(math.ceil(max(by, ty))) + pad)

    mask: dict[tuple[int, int], tuple[float, float, float]] = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = x - bx
            dy = y - by
            t = (dx * ux + dy * uy) / length
            if t <= 0.01 or t >= 0.99:
                continue
            s = (dx * px + dy * py) - bend * length * (t * t)
            hw = 0.5 * width * ((t ** 0.45) * ((1.0 - t) ** 0.82) / _CALYX_PEAK)
            if abs(s) <= hw:
                sn = s / max(hw, 0.5)
                nx = sn * 0.84 * px + (0.34 - t) * 0.65 * ux
                ny = sn * 0.84 * py + (0.34 - t) * 0.65 * uy
                nz = math.sqrt(max(0.06, 1.0 - min(0.94, nx * nx + ny * ny)))
                ndotl = nx * LIGHT_X + ny * LIGHT_Y + nz * LIGHT_Z
                shade = _clamp(0.46 + 0.52 * ndotl + global_shade - 0.14 * max(0.0, 1.0 - t * 3.0), 0.0, 1.0)
                mask[(x, y)] = (t, ndotl, shade)

    for (x, y), (t, ndotl, shade) in mask.items():
        is_border = any((x + ox, y + oy) not in mask for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        if is_border:
            rgb = bud_pal.calyx[0] if (ndotl < 0.25 or t < 0.24) else bud_pal.calyx[1]
        else:
            rgb = _sample_ramp(bud_pal.calyx, shade, x, y, lo=1, hi=5)
        _put(grid, x, y, rgb)

    ex = bx + ux * (length * 0.85) + px * (bend * length * 0.72)
    ey = by + uy * (length * 0.85) + py * (bend * length * 0.72)
    return ex, ey


def _plot_mini_pistil(
    grid: list[list[RGBA]],
    x0: float,
    y0: float,
    angle: float,
    length: float,
    curl: float,
    colors: tuple[RGB, RGB, RGB],
) -> None:
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux
    p0 = (x0, y0)
    p1 = (x0 + ux * (length * 0.45) + px * (curl * length * 0.35),
          y0 + uy * (length * 0.45) + py * (curl * length * 0.35))
    p2 = (x0 + ux * length + px * (curl * length * 0.55),
          y0 + uy * length + py * (curl * length * 0.55))

    pts: list[tuple[int, int, float]] = []
    steps = max(10, int(length * 2.5))
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        bx = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        by = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        ix, iy = int(round(bx)), int(round(by))
        if not pts or pts[-1][0] != ix or pts[-1][1] != iy:
            pts.append((ix, iy, t))

    c0, c1, c2 = colors
    for x, y, t in pts:
        col = c0 if t < 0.30 else (c1 if t < 0.72 else c2)
        _put(grid, x, y, col)


def _draw_plant_bud(
    grid: list[list[RGBA]],
    base_x: float,
    base_y: float,
    angle: float,
    bud_w: float,
    bud_h: float,
    bud_pal: buds.GeneticPalette,
    leaf_ramp: tuple[RGB, ...],
    stage: str,
    seed: int,
) -> None:
    """Desenha um bud cônico denso (mesmo estilo da Tarefa 18) no topo de um galho ou do caule."""
    rng = random.Random(seed)
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    def cone_hw(u: float) -> float:
        taper_bot = 1.0 if u <= 0.76 else (1.0 - 0.55 * (((u - 0.76) / 0.24) ** 1.5))
        bump = 1.0 + 0.14 * math.sin(u * 13.0 + seed)
        return max(2.2, 0.44 * bud_w * (u ** 0.74) * taper_bot * bump)

    def bud_pt(u: float, s: float) -> tuple[float, float]:
        dist = (1.0 - u) * bud_h
        return base_x + ux * dist + px * s, base_y + uy * dist + py * s

    calyx_tips: list[tuple[float, float, float, float]] = []
    frost_sites: list[tuple[int, int, float]] = []

    # 1. Miolo de cálices sombreados (zero buracos escuros lisos)
    shadow_rows = max(6, int(round(bud_h / 5.5)))
    for i in range(shadow_rows):
        u = 0.96 - (i / max(1, shadow_rows - 1)) * 0.90
        hw = cone_hw(u)
        cols = max(2, int(round((2.0 * hw) / 5.5)))
        for c in range(cols):
            frac = (c / max(1, cols - 1)) * 2.0 - 1.0 if cols > 1 else 0.0
            s = frac * hw * 0.85 + rng.uniform(-1.5, 1.5)
            bx, by = bud_pt(u, s)
            ang = angle + frac * 0.42 + rng.uniform(-0.28, 0.28)
            clen = rng.uniform(5.5, 8.8) * (0.75 + 0.35 * (bud_h / 65.0))
            cwid = clen * rng.uniform(0.62, 0.72)
            _draw_mini_calyx(grid, bud_pal, bx, by, ang, clen, cwid, rng.uniform(-0.12, 0.12), -0.32 + 0.10 * frac)

    # 2. Folhinhas de açúcar curtas saindo discretamente do bud
    num_sl = 8 if bud_h >= 55 else 5
    for i in range(num_sl):
        u = 0.18 + (i / max(1, num_sl - 1)) * 0.74
        side = -1 if i % 2 == 0 else 1
        hw = cone_hw(u)
        bx, by = bud_pt(u, side * hw * 0.58)
        ang = angle + side * rng.uniform(0.45, 0.88)
        sl_len = rng.uniform(8.5, 13.5) * (0.78 + 0.30 * (bud_h / 65.0))
        _draw_leaflet(grid, bx, by, ang, sl_len, max(3.0, sl_len * 0.28), -side * 0.10, 3, leaf_ramp, -0.08 + 0.08 * side)

    # 3. Camada média e frontal de cálices em gota (forma cônica com ponta "cola")
    body_rows = max(6, int(round(bud_h / 5.2)))
    specs: list[tuple[float, float, float, float, float, float, float, float]] = []
    for i in range(body_rows):
        u = 0.94 - (i / max(1, body_rows - 1)) * 0.88
        hw = cone_hw(u)
        cols = 1 if hw < 4.5 else (2 if hw < 10.5 else (3 if hw < 17.0 else 4))
        for c in range(cols):
            frac = (c / max(1, cols - 1)) * 2.0 - 1.0 if cols > 1 else rng.uniform(-0.25, 0.25)
            s = frac * hw * 0.90 + rng.uniform(-1.8, 1.8)
            u_j = _clamp(u + rng.uniform(-0.04, 0.04), 0.03, 0.96)
            bx, by = bud_pt(u_j, s)
            ang = angle + frac * 0.52 + rng.uniform(-0.30, 0.30)
            crown_s = 0.80 if u_j < 0.20 else 1.0
            clen = rng.uniform(6.5, 11.2) * (0.72 + 0.38 * (bud_h / 68.0)) * crown_s
            cwid = clen * rng.uniform(0.62, 0.72)
            g_shade = 0.14 * frac + 0.14 * (1.0 - u_j) + rng.uniform(-0.06, 0.08)
            specs.append((bx, by, ang, clen, cwid, rng.uniform(-0.14, 0.14), g_shade, u_j))

    # Ponta apical do bud
    tip_x, tip_y = bud_pt(0.08, 0.0)
    specs.append((tip_x, tip_y, angle, max(6.5, bud_h * 0.16), max(4.2, bud_w * 0.16), 0.0, 0.18, 0.02))
    specs.sort(key=lambda sp: sp[1] + rng.uniform(-6.0, 6.0), reverse=True)

    for bx, by, ang, clen, cwid, bend, g_shade, u_j in specs:
        ex, ey = _draw_mini_calyx(grid, bud_pal, bx, by, ang, clen, cwid, bend, g_shade)
        calyx_tips.append((ex, ey, ang, u_j))
        # Guarda centros aproximados para pontinhos de resina
        mx = int(round(0.5 * (bx + ex)))
        my = int(round(0.5 * (by + ey)))
        frost_sites.append((mx, my, 1.0 - u_j))

    # 4. Pistilos (brancos na floração, laranja vivos na pronta)
    p_colors = buds.PISTIL_COLORS["cedo"] if stage == "floracao" else buds.PISTIL_COLORS["leitoso"]
    for ex, ey, ang, u_j in calyx_tips:
        prob = 0.68 if stage == "floracao" else 0.56
        if rng.random() > prob:
            continue
        plen = rng.uniform(5.0, 9.5) if stage == "floracao" else rng.uniform(4.2, 7.6)
        plen *= 0.80 + 0.25 * (bud_h / 65.0)
        curl = rng.choice((-1.0, 1.0)) * rng.uniform(0.28, 0.65)
        _plot_mini_pistil(grid, ex, ey, ang + rng.uniform(-0.42, 0.42), plen, curl, p_colors)

    # 5. Cobertura de resina / tricomas brancos (leve na floração, açucarada na pronta!)
    if stage == "pronta":
        for mx, my, prio in frost_sites:
            # 1 a 3 pontinhos/gotinhas branco-leitosas por cálice (efeito nevado combinando com a lupa)
            dots = 3 if prio > 0.45 else 2
            for _ in range(dots):
                fx = mx + rng.randint(-3, 3)
                fy = my + rng.randint(-3, 3)
                if rng.random() < 0.45:
                    # Micro-cabeça 2x2 opaca branco-leitosa
                    _put(grid, fx, fy, (255, 255, 252))
                    _put(grid, fx + 1, fy, (238, 242, 236))
                    _put(grid, fx, fy + 1, (226, 232, 226))
                    _put(grid, fx + 1, fy + 1, (176, 184, 180))
                else:
                    _put(grid, fx, fy, (250, 252, 248))
    else:
        for mx, my, prio in frost_sites:
            if rng.random() < 0.35 + 0.25 * prio:
                _put(grid, mx + rng.randint(-2, 2), my + rng.randint(-2, 2), (222, 246, 255))


def _stem_pt_at_y(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    y_target: float,
) -> tuple[float, float, float]:
    """Retorna (x, y, t) sobre a curva principal do caule para a altura y_target."""
    t = _clamp((p0[1] - y_target) / max(1.0, p0[1] - p2[1]), 0.0, 1.0)
    x, y, _, _ = _quad_bezier(p0, p1, p2, t)
    return x, y, t


def _render_muda(grid: list[list[RGBA]], genetic: str) -> None:
    colors = PLANT_COLORS[genetic]
    sway = 2.6 if genetic == "default" else -2.6

    # Folhinha traseira discreta no topo
    _draw_fan_leaf(grid, 128, 244, 128, 232, -math.pi * 0.5, 20.0, 3, colors.leaf, colors.stem, shade_shift=-0.16, droop=0.06)

    # Caule jovem fino e flexível (y=338 até y=236)
    _draw_tapered_branch(
        grid,
        (POT_CX, POT_CY),
        (POT_CX + sway * 1.4, 286.0),
        (POT_CX - sway * 0.4, 234.0),
        r0=3.1,
        r1=1.8,
        stem_ramp=colors.stem,
        node_ts=(0.30, 0.62, 0.86),
    )

    # Cotilédones (par de folhinhas redondas na base)
    _draw_cotyledon(grid, POT_CX - 1.5, 304.0, -math.pi + 0.18, 17.0, 9.5, colors.leaf)
    _draw_cotyledon(grid, POT_CX + 2.5, 302.0, -0.16, 17.0, 9.5, colors.leaf)

    # Primeiro par de folhas verdadeiras serrilhadas (levemente alternadas)
    _draw_fan_leaf(grid, POT_CX - 1.0, 276.0, POT_CX - 15.0, 266.0, -math.pi * 0.80, 25.0, 3, colors.leaf, colors.stem, shade_shift=-0.02, droop=0.14)
    _draw_fan_leaf(grid, POT_CX + 2.0, 270.0, POT_CX + 16.0, 260.0, -math.pi * 0.20, 26.0, 3, colors.leaf, colors.stem, shade_shift=0.06, droop=0.14)

    # Segundo par alternado maior (5 folíolos) + broto apical
    _draw_fan_leaf(grid, POT_CX - 1.0, 250.0, POT_CX - 17.0, 238.0, -math.pi * 0.72, 31.0, 5, colors.leaf, colors.stem, shade_shift=0.02, droop=0.12)
    _draw_fan_leaf(grid, POT_CX + 1.5, 243.0, POT_CX + 17.0, 231.0, -math.pi * 0.28, 31.0, 5, colors.leaf, colors.stem, shade_shift=0.08, droop=0.12)
    _draw_fan_leaf(grid, POT_CX, 235.0, POT_CX, 225.0, -math.pi * 0.50, 22.0, 3, colors.leaf, colors.stem, shade_shift=0.12, droop=0.04)


def _render_mature(grid: list[list[RGBA]], genetic: str, phase: str) -> None:
    """Renderiza vegetativo, floração ou pronta com nós alternados, galhos em diagonal e volume 3D."""
    colors = PLANT_COLORS[genetic]
    bud_pal = BUD_PALETTES[genetic]
    is_lenta = genetic == "lenta"
    is_rapida = genetic == "rapida"

    # Leve variação estrutural por genética (Lenta mais encorpada, Rápida mais esguia)
    w_mul = 1.04 if is_lenta else (0.97 if is_rapida else 1.00)
    sway = -4.2 if is_lenta else 4.0

    if phase == "vegetativo":
        stem_top_y = 104.0
        # 6 nós alternados ao longo do caule (y_nó, lado, dx_ponta, dy_ponta, scale_folha)
        branches = [
            (288.0, -1, -54.0, -42.0, 44.0),
            (266.0, 1, 56.0, -44.0, 45.0),
            (240.0, -1, -56.0, -44.0, 46.0),
            (218.0, 1, 54.0, -44.0, 45.0),
            (188.0, -1, -46.0, -40.0, 40.0),
            (166.0, 1, 44.0, -38.0, 38.0),
            (138.0, -1, -28.0, -28.0, 32.0),
            (124.0, 1, 26.0, -26.0, 30.0),
        ]
    elif phase == "floracao":
        stem_top_y = 92.0
        branches = [
            (290.0, -1, -54.0, -46.0, 42.0),
            (268.0, 1, 56.0, -48.0, 43.0),
            (240.0, -1, -56.0, -48.0, 44.0),
            (218.0, 1, 54.0, -48.0, 43.0),
            (188.0, -1, -46.0, -44.0, 38.0),
            (166.0, 1, 44.0, -42.0, 36.0),
            (138.0, -1, -28.0, -30.0, 28.0),
            (124.0, 1, 26.0, -28.0, 27.0),
        ]
    else:  # pronta
        stem_top_y = 88.0
        branches = [
            (292.0, -1, -56.0, -46.0, 42.0),
            (270.0, 1, 58.0, -48.0, 42.0),
            (242.0, -1, -58.0, -50.0, 43.0),
            (220.0, 1, 56.0, -50.0, 42.0),
            (190.0, -1, -48.0, -46.0, 37.0),
            (168.0, 1, 46.0, -44.0, 35.0),
            (140.0, -1, -30.0, -32.0, 27.0),
            (126.0, 1, 28.0, -30.0, 26.0),
        ]

    stem_p0 = (POT_CX, POT_CY)
    stem_p1 = (POT_CX + sway * 1.8, 0.52 * POT_CY + 0.48 * stem_top_y)
    stem_p2 = (POT_CX - sway * 0.6, stem_top_y)

    # Precalcula geometria de cada galho lateral curvado para cima, colado exatamente no caule
    branch_geom: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], int, float]] = []
    node_ts_list: list[float] = []
    for ny, side_raw, dx_raw, dy_raw, l_scale in branches:
        side = -side_raw if is_lenta else side_raw
        dx = -dx_raw * w_mul if is_lenta else dx_raw * w_mul
        dy = dy_raw
        nx, ay, nt = _stem_pt_at_y(stem_p0, stem_p1, stem_p2, ny)
        node_ts_list.append(nt)
        p0 = (nx, ay)
        # Curva fototrópica: sai em diagonal e sobe em direção à luz
        p1 = (nx + dx * 0.62, ay + dy * 0.30)
        p2 = (nx + dx, ay + dy)
        branch_geom.append((p0, p1, p2, side, l_scale))

    # --- CAMADA 1: FOLHAS EM LEQUE ATRÁS DO CAULE (mais escuras, dão volume real!) ---
    back_fan_specs = [
        (274.0, -1, -0.78 * math.pi, 44.0, 7),
        (252.0, 1, -0.22 * math.pi, 44.0, 7),
        (224.0, -1, -0.72 * math.pi, 45.0, 7),
        (202.0, 1, -0.28 * math.pi, 44.0, 7),
        (172.0, -1, -0.68 * math.pi, 40.0, 7),
        (150.0, 1, -0.32 * math.pi, 38.0, 5),
        (124.0, -1, -0.62 * math.pi, 32.0, 5),
        (112.0, 1, -0.38 * math.pi, 31.0, 5),
    ]
    for by, side_r, ang, sc, nl in back_fan_specs:
        side = -side_r if is_lenta else side_r
        eff_ang = (-math.pi - ang) if is_lenta else ang
        sx, sy, _ = _stem_pt_at_y(stem_p0, stem_p1, stem_p2, by)
        hub_x = sx + side * (sc * 0.56)
        hub_y = sy - sc * 0.24
        _draw_fan_leaf(
            grid, sx, sy, hub_x, hub_y, eff_ang, sc, nl,
            colors.leaf, colors.stem, shade_shift=-0.22, droop=0.14,
        )

    # --- CAMADA 2: CAULE PRINCIPAL COM NÓS ALTERNADOS E GALHOS DIAGONAIS ---
    _draw_tapered_branch(
        grid,
        stem_p0,
        stem_p1,
        stem_p2,
        r0=4.6 if phase != "vegetativo" else 4.0,
        r1=2.2,
        stem_ramp=colors.stem,
        node_ts=tuple(node_ts_list),
    )

    for idx, (p0, p1, p2, side, _l_scale) in enumerate(branch_geom):
        r_base = 2.8 if idx < 4 else (2.2 if idx < 6 else 1.7)
        _draw_tapered_branch(
            grid, p0, p1, p2,
            r0=r_base, r1=1.3,
            stem_ramp=colors.stem,
            shade_shift=0.04 * side,
        )

    # --- CAMADA 3: FOLHAS EM LEQUE GRANDES PENDURADAS NOS GALHOS LATERAIS ---
    for idx, (p0, p1, p2, side, l_scale) in enumerate(branch_geom):
        # Folha principal saindo do terço externo do galho, arqueando para fora
        ax, ay, _, _ = _quad_bezier(p0, p1, p2, 0.72)
        hub_x = ax + side * (16.0 if idx < 6 else 11.0)
        hub_y = ay - 4.0
        leaf_ang = (-math.pi * 0.86 if side < 0 else -math.pi * 0.14) + (0.10 * side if idx >= 4 else 0.0)
        nl = 7 if l_scale >= 36.0 else 5
        _draw_fan_leaf(
            grid, ax, ay, hub_x, hub_y, leaf_ang, l_scale, nl,
            colors.leaf, colors.stem,
            shade_shift=0.05 * side + 0.02,
            droop=0.16,
        )

        # Em vegetativo, adiciona folha extra na ponta de cada galho (sem buds)
        if phase == "vegetativo":
            tip_ang = -math.pi * 0.72 if side < 0 else -math.pi * 0.28
            _draw_fan_leaf(
                grid, p2[0], p2[1],
                p2[0] + side * 8.0, p2[1] - 6.0,
                tip_ang, l_scale * 0.82, 5,
                colors.leaf, colors.stem,
                shade_shift=0.08 * side + 0.06,
                droop=0.12,
            )

    # --- CAMADA 4: FOLHAS EM LEQUE NA FRENTE DO CAULE (volume em primeiro plano!) ---
    front_leaves = [
        (264.0, -1, -0.70 * math.pi, 32.0, 5),
        (228.0, 1, -0.32 * math.pi, 34.0, 5),
        (194.0, -1, -0.66 * math.pi, 31.0, 5),
        (158.0, 1, -0.36 * math.pi, 28.0, 5),
    ]
    for fy, side_r, ang, sc, nl in front_leaves:
        side = -side_r if is_lenta else side_r
        eff_ang = (-math.pi - ang) if is_lenta else ang
        sx, sy, _ = _stem_pt_at_y(stem_p0, stem_p1, stem_p2, fy)
        hub_x = sx + side * 14.0
        hub_y = sy + 2.0
        _draw_fan_leaf(
            grid, sx, sy, hub_x, hub_y, eff_ang, sc, nl,
            colors.leaf, colors.stem,
            shade_shift=0.08 + 0.04 * side,
            droop=0.20,
        )

    # --- CAMADA 5: COROA APICAL (FOLHAS NO VEGETATIVO OU BUDS NA FLORAÇÃO/PRONTA) ---
    top_x = stem_p2[0]
    if phase == "vegetativo":
        # Roseta cheia de folhas jovens no topo
        _draw_fan_leaf(grid, top_x, stem_top_y, top_x - 10.0, stem_top_y - 10.0, -math.pi * 0.68, 32.0, 5, colors.leaf, colors.stem, shade_shift=0.06, droop=0.10)
        _draw_fan_leaf(grid, top_x, stem_top_y, top_x + 10.0, stem_top_y - 10.0, -math.pi * 0.32, 32.0, 5, colors.leaf, colors.stem, shade_shift=0.10, droop=0.10)
        _draw_fan_leaf(grid, top_x, stem_top_y, top_x, stem_top_y - 14.0, -math.pi * 0.50, 34.0, 7, colors.leaf, colors.stem, shade_shift=0.12, droop=0.06)
        return

    # Floração / Pronta: buds no topo de cada galho + "cola" principal no topo do caule!
    seed_base = 5000 + (100 if is_lenta else (200 if is_rapida else 0)) + (50 if phase == "pronta" else 0)
    for idx, (_p0, _p1, p2, side, _l_scale) in enumerate(branch_geom):
        if phase == "floracao":
            bw = 21.0 if idx < 4 else (18.0 if idx < 6 else 14.0)
            bh = 31.0 if idx < 4 else (27.0 if idx < 6 else 22.0)
        else:  # pronta
            bw = 30.0 if idx < 4 else (26.0 if idx < 6 else 21.0)
            bh = 46.0 if idx < 4 else (40.0 if idx < 6 else 32.0)
        tilt = side * (0.20 if idx < 6 else 0.14)
        _draw_plant_bud(
            grid, p2[0], p2[1] + 4.0,
            -math.pi * 0.5 + tilt,
            bw, bh, bud_pal, colors.leaf, phase,
            seed=seed_base + idx * 17,
        )

    # Pequenos buds nodais encostados no miolo superior do caule (dá aspecto denso de planta madura)
    if phase == "pronta":
        for k, (ny, side_r) in enumerate(((176.0, -1), (154.0, 1))):
            side = -side_r if is_lenta else side_r
            sx, sy, _ = _stem_pt_at_y(stem_p0, stem_p1, stem_p2, ny)
            _draw_plant_bud(
                grid, sx + side * 7.0, sy + 4.0, -math.pi * 0.5 + side * 0.18,
                19.0, 28.0, bud_pal, colors.leaf, phase,
                seed=seed_base + 300 + k * 19,
            )

    # "Cola" principal maior no topo do caule
    if phase == "floracao":
        cola_w, cola_h = 33.0, 50.0
    else:
        cola_w, cola_h = 46.0, 74.0

    # Duas folhinhas curtas abraçando a base da cola principal
    _draw_fan_leaf(grid, top_x, stem_top_y + 2.0, top_x - 14.0, stem_top_y - 4.0, -math.pi * 0.72, 24.0, 5, colors.leaf, colors.stem, shade_shift=-0.04, droop=0.14)
    _draw_fan_leaf(grid, top_x, stem_top_y + 2.0, top_x + 14.0, stem_top_y - 4.0, -math.pi * 0.28, 24.0, 5, colors.leaf, colors.stem, shade_shift=0.06, droop=0.14)

    _draw_plant_bud(
        grid, top_x, stem_top_y + 4.0,
        -math.pi * 0.5 + (0.03 if not is_lenta else -0.03),
        cola_w, cola_h, bud_pal, colors.leaf, phase,
        seed=seed_base + 99,
    )


def _render_morta(grid: list[list[RGBA]]) -> None:
    """Planta seca, marrom e caída com galhos quebrados e folhas murchas em garra."""
    colors = PLANT_COLORS["morta"]

    # Duas folhinhas secas caídas na terra
    _draw_leaflet(grid, 94.0, 336.0, 0.22, 18.0, 5.2, 0.20, 3, colors.leaf, -0.10)
    _draw_leaflet(grid, 166.0, 340.0, math.pi - 0.18, 16.0, 4.8, -0.18, 3, colors.leaf, -0.06)

    # Folhas traseiras secas e penduradas
    _draw_fan_leaf(grid, 127.0, 260.0, 108.0, 268.0, math.pi * 0.78, 34.0, 5, colors.leaf, colors.stem, shade_shift=-0.20, droop=0.45)
    _draw_fan_leaf(grid, 134.0, 218.0, 156.0, 226.0, math.pi * 0.24, 32.0, 5, colors.leaf, colors.stem, shade_shift=-0.16, droop=0.48)

    # Caule principal seco: sobe até y=230 e tomba/dobra para a direita
    _draw_tapered_branch(
        grid,
        (POT_CX, POT_CY),
        (126.0, 276.0),
        (132.0, 224.0),
        r0=4.0, r1=2.8,
        stem_ramp=colors.stem,
        node_ts=(0.45, 0.85),
    )
    _draw_tapered_branch(
        grid,
        (132.0, 224.0),
        (146.0, 182.0),
        (168.0, 166.0),
        r0=2.7, r1=1.4,
        stem_ramp=colors.stem,
        node_ts=(0.55,),
    )

    # Galhos laterais finos e caídos em nós alternados
    twigs = (
        ((127.0, 286.0), (104.0, 280.0), (88.0, 292.0), -1, 34.0),
        ((129.0, 258.0), (154.0, 252.0), (170.0, 266.0), 1, 34.0),
        ((133.0, 222.0), (108.0, 212.0), (92.0, 226.0), -1, 32.0),
        ((148.0, 188.0), (170.0, 184.0), (182.0, 198.0), 1, 28.0),
    )
    for p0, p1, p2, side, sc in twigs:
        _draw_tapered_branch(grid, p0, p1, p2, r0=2.0, r1=1.1, stem_ramp=colors.stem)
        droop_ang = math.pi * 0.68 if side < 0 else math.pi * 0.32
        _draw_fan_leaf(
            grid, p2[0], p2[1],
            p2[0] + side * 6.0, p2[1] + 5.0,
            droop_ang, sc, 5,
            colors.leaf, colors.stem,
            shade_shift=0.04 * side,
            droop=0.52,
        )

    # Folha murcha caída na ponta quebrada do caule
    _draw_fan_leaf(
        grid, 168.0, 166.0, 174.0, 174.0,
        math.pi * 0.42, 30.0, 5,
        colors.leaf, colors.stem,
        shade_shift=0.06,
        droop=0.55,
    )


def _grid_to_surface(grid: list[list[RGBA]]) -> pygame.Surface:
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for y in range(H):
        row = grid[y]
        for x in range(W):
            c = row[x]
            if c[3] > 0:
                surf.set_at((x, y), c)

    # Checagens compatíveis com tools/checar_arte.py
    for cx, cy in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        assert grid[cy][cx][3] == 0, f"Canto ({cx},{cy}) deve ser transparente"
    return surf


def generate_all() -> list[Path]:
    pygame.init()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for genetic, phase in TARGETS:
        grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]
        _draw_pot_and_soil(grid, dry=(phase == "morta"))

        if phase == "morta":
            _render_morta(grid)
        elif phase == "muda":
            _render_muda(grid, genetic)
        else:
            _render_mature(grid, genetic, phase)

        surf = _grid_to_surface(grid)
        out_path = OUT_DIR / f"{genetic}_{phase}.png"
        pygame.image.save(surf, str(out_path))
        print(out_path)
        saved.append(out_path)

    return saved


if __name__ == "__main__":
    generate_all()
