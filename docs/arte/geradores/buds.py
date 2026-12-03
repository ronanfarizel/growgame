"""Gerador dos 12 sprites de bud na lupa (160x160 RGBA) — Tarefa 18 da Parte 4.

Usa apenas Python padrão + pygame (sem dependências extras).
Ao rodar, grava os 12 PNGs em assets/png/inspecao/:
  - bud_{cedo,transparente,leitoso,ambar}.png        (verde-limão)
  - lenta_bud_{cedo,transparente,leitoso,ambar}.png  (roxo)
  - rapida_bud_{cedo,transparente,leitoso,ambar}.png (rosa/magenta)
"""
from __future__ import annotations

import math
import os
import random
from dataclasses import dataclass
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

W = 160
H = 160
CX = 80.0
CY = 80.0

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "assets" / "png" / "inspecao"

# Luz vinda de cima e um pouco da direita (normalizada)
LIGHT_X = 0.35
LIGHT_Y = -0.75
LIGHT_Z = 0.56

# Matriz Bayer 2x2 para dithering leve entre tons
BAYER2 = (
    (0.0, 0.5),
    (0.75, 0.25),
)

# 3 níveis fixos de semitransparência para o vidro dos tricomas cristalinos (<= 4)
GLASS_ALPHA_INNER = 96
GLASS_ALPHA_RIM = 168
GLASS_ALPHA_EDGE = 220

RGBA = tuple[int, int, int, int]
RGB = tuple[int, int, int]

# Máximo analítico de t^0.45 * (1 - t)^0.82 em t = 0.45 / 1.27
_CALYX_PEAK = (0.45 / 1.27) ** 0.45 * (0.82 / 1.27) ** 0.82
# Máximo analítico de t^0.38 * (1 - t)^0.72 em t = 0.38 / 1.10
_LEAF_PEAK = (0.38 / 1.10) ** 0.38 * (0.72 / 1.10) ** 0.72


@dataclass(frozen=True)
class GeneticPalette:
    prefix: str
    seed: int
    mirror_x: int            # 1 ou -1 para variar assimetria dos nós por genética
    width_scale: float
    curve_amp: float
    calyx: tuple[RGB, ...]   # 6 tons: 0=contorno, 1=profundo, 2=escuro, 3=médio, 4=claro, 5=brilho
    leaf: tuple[RGB, ...]    # 6 tons: folhinhas de açúcar
    stem: tuple[RGB, ...]    # 4 tons: caule curto na base


PALETTES: list[GeneticPalette] = [
    GeneticPalette(
        prefix="",
        seed=3801,
        mirror_x=1,
        width_scale=1.00,
        curve_amp=2.6,
        calyx=(
            (22, 52, 16),
            (36, 82, 24),
            (58, 120, 34),
            (92, 162, 46),
            (134, 200, 68),
            (176, 228, 102),
        ),
        leaf=(
            (14, 38, 12),
            (24, 62, 20),
            (40, 92, 30),
            (62, 128, 42),
            (94, 162, 56),
            (130, 192, 82),
        ),
        stem=(
            (26, 46, 16),
            (52, 82, 30),
            (80, 116, 44),
            (112, 148, 64),
        ),
    ),
    GeneticPalette(
        prefix="lenta_",
        seed=3802,
        mirror_x=-1,
        width_scale=1.03,
        curve_amp=-2.4,
        calyx=(
            (34, 14, 58),
            (58, 24, 96),
            (88, 42, 142),
            (124, 68, 186),
            (162, 104, 222),
            (198, 148, 244),
        ),
        leaf=(
            (14, 34, 34),
            (24, 56, 54),
            (38, 86, 74),
            (56, 120, 96),
            (82, 154, 122),
            (116, 184, 150),
        ),
        stem=(
            (24, 38, 34),
            (44, 72, 62),
            (68, 104, 86),
            (98, 136, 112),
        ),
    ),
    GeneticPalette(
        prefix="rapida_",
        seed=3803,
        mirror_x=1,
        width_scale=0.96,
        curve_amp=2.8,
        calyx=(
            (64, 14, 44),
            (106, 26, 72),
            (152, 46, 106),
            (196, 76, 142),
            (230, 118, 178),
            (248, 166, 210),
        ),
        leaf=(
            (16, 44, 14),
            (30, 72, 22),
            (48, 106, 32),
            (72, 144, 44),
            (106, 178, 60),
            (144, 206, 90),
        ),
        stem=(
            (28, 52, 20),
            (54, 90, 34),
            (82, 128, 48),
            (116, 162, 68),
        ),
    ),
]

# Rampa das pontas secando das folhinhas de açúcar no estado âmbar
DRY_LEAF_RAMP: tuple[RGB, ...] = (
    (56, 40, 16),
    (88, 64, 24),
    (124, 92, 34),
    (158, 122, 48),
    (190, 152, 68),
    (214, 180, 96),
)

# Rampas de pistilos por estado (base sombreada, meio, ponta iluminada)
PISTIL_COLORS: dict[str, tuple[RGB, RGB, RGB]] = {
    "cedo": ((184, 204, 164), (228, 238, 216), (250, 252, 242)),
    "transparente": ((172, 190, 160), (218, 228, 210), (244, 248, 238)),
    "leitoso": ((176, 62, 14), (232, 106, 24), (255, 166, 58)),
    "ambar": ((82, 26, 12), (126, 46, 18), (168, 70, 28)),
}

BUD_STATES = ("cedo", "transparente", "leitoso", "ambar")


@dataclass
class CalyxInfo:
    tip_x: float
    tip_y: float
    angle: float
    layer: int
    u: float


@dataclass
class BudBase:
    grid: list[list[RGBA]]
    calyxes: list[CalyxInfo]
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]]   # (t_along_leaf, shade, is_border)
    calyx_pixels: dict[tuple[int, int], float]                    # (x, y) -> priority
    edge_sites: list[tuple[int, int, int, int, float]]            # (x, y, nx_i, ny_i, priority)


# Nenhuma estrutura extra de nó largo: o cone usa ondulações suaves <= 8 px por lado
_LEFT_BUMPS = (
    (0.27, 4.5, 0.085),
    (0.55, 6.2, 0.095),
    (0.83, 6.8, 0.095),
)
_RIGHT_BUMPS = (
    (0.20, 4.2, 0.085),
    (0.45, 6.0, 0.095),
    (0.73, 7.2, 0.095),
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


def _blend_rgb(dst: RGB, src: RGB, alpha: int) -> RGB:
    a = alpha / 255.0
    inv = 1.0 - a
    return (
        max(0, min(255, int(round(src[0] * a + dst[0] * inv)))),
        max(0, min(255, int(round(src[1] * a + dst[1] * inv)))),
        max(0, min(255, int(round(src[2] * a + dst[2] * inv)))),
    )


def _put_opaque(grid: list[list[RGBA]], x: int, y: int, rgb: RGB) -> None:
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = (rgb[0], rgb[1], rgb[2], 255)


def _put_glass(grid: list[list[RGBA]], x: int, y: int, rgb: RGB, alpha: int) -> None:
    """Desenha pixel de vidro mantendo estritamente os 3 níveis fixos de alfa."""
    if not (0 <= x < W and 0 <= y < H):
        return
    dr, dg, db, da = grid[y][x]
    if alpha >= 255:
        grid[y][x] = (rgb[0], rgb[1], rgb[2], 255)
        return
    if da == 255:
        nr, ng, nb = _blend_rgb((dr, dg, db), rgb, alpha)
        grid[y][x] = (nr, ng, nb, 255)
    elif da == 0:
        grid[y][x] = (rgb[0], rgb[1], rgb[2], alpha)
    else:
        nr, ng, nb = _blend_rgb((dr, dg, db), rgb, alpha)
        grid[y][x] = (nr, ng, nb, max(da, alpha))


def _cone_y(u: float) -> float:
    """Mapeia u em [0..1] de y=17 (coroa apical) até y=139 (base dos cálices)."""
    return 17.0 + u * 122.0


def _cone_cx(u: float, pal: GeneticPalette) -> float:
    return CX + pal.curve_amp * math.sin(u * math.pi * 1.15)


def _cone_side_hw(u: float, side: int, pal: GeneticPalette) -> float:
    """Meia-largura do cone para o lado (-1 esq, +1 dir), afinando em ponta + ondulação <= 8 px."""
    u_c = _clamp(u, 0.0, 1.0)
    # Cone alto e afilado: largura máxima de centros ~33 px (+ ondulação <=7 + cálice ~7 => ~47 px por lado, ~94 px total)
    taper_bot = 1.0
    if u_c > 0.78:
        taper_bot = 1.0 - 0.56 * (((u_c - 0.78) / 0.22) ** 1.5)
    base = 33.5 * pal.width_scale * (u_c ** 0.76) * taper_bot
    # Ondulação orgânica sutil por nós (máximo ~7 px)
    eff_side = side * pal.mirror_x
    bumps = _LEFT_BUMPS if eff_side < 0 else _RIGHT_BUMPS
    undul = sum(amp * math.exp(-(((u_c - u0) / sig) ** 2)) for u0, amp, sig in bumps)
    return max(2.0, base + undul * (0.35 + 0.65 * min(1.0, u_c * 3.0)))


def _draw_stem(grid: list[list[RGBA]], pal: GeneticPalette) -> None:
    """Caule curto e firme na base, terminando perto de y=155."""
    y_top = 136
    y_bot = 155
    cx_top = _cone_cx(0.98, pal)
    for y in range(y_top, y_bot + 1):
        t = (y - y_top) / max(1, y_bot - y_top)
        cx = cx_top - 1.6 * pal.mirror_x * (t ** 1.3)
        hw = 3.6 - 0.4 * t
        for x in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            dx = (x - cx) / max(hw, 0.5)
            if abs(dx) > 1.0:
                continue
            if abs(dx) > 0.72 or y == y_bot:
                rgb = pal.stem[0]
            else:
                shade = 0.52 + 0.36 * dx - 0.22 * (1.0 - t)
                rgb = _sample_ramp(pal.stem, shade, x, y, lo=1, hi=3)
            _put_opaque(grid, x, y, rgb)


def _draw_sugar_leaf(
    grid: list[list[RGBA]],
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]],
    calyx_pixels: dict[tuple[int, int], float],
    pal: GeneticPalette,
    bx: float,
    by: float,
    angle: float,
    length: float,
    max_width: float,
    bend: float,
    teeth: int,
    global_shade: float,
) -> None:
    """Desenha uma folhinha de açúcar fina, curvada e serrilhada."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    tx = bx + ux * length + px * (bend * length)
    ty = by + uy * length + py * (bend * length)
    pad = int(math.ceil(max_width + abs(bend) * length + 4))
    x0 = max(2, int(math.floor(min(bx, tx))) - pad)
    x1 = min(W - 3, int(math.ceil(max(bx, tx))) + pad)
    y0 = max(2, int(math.floor(min(by, ty))) - pad)
    y1 = min(H - 3, int(math.ceil(max(by, ty))) + pad)

    pixels: dict[tuple[int, int], tuple[float, float]] = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x - CX) ** 2 + (y - CY) ** 2 > 76.5 ** 2:
                continue
            dx = x - bx
            dy = y - by
            t = (dx * ux + dy * uy) / length
            if t <= 0.01 or t >= 0.995:
                continue
            s = (dx * px + dy * py) - bend * length * (t * t)
            base_hw = 0.5 * max_width * ((t ** 0.38) * ((1.0 - t) ** 0.72) / _LEAF_PEAK)
            if 0.14 < t < 0.90:
                phase = (t - 0.14) * teeth / 0.76
                frac = phase - math.floor(phase)
                saw = (frac / 0.72) if frac < 0.72 else (1.0 - (frac - 0.72) / 0.28)
                hw = base_hw * (0.70 + 0.50 * saw)
            else:
                hw = base_hw
            if abs(s) <= hw:
                side_light = (px * LIGHT_X + py * LIGHT_Y) * (s / max(hw, 0.5))
                shade = 0.34 + 0.36 * t + 0.22 * side_light + global_shade
                if abs(s) < 0.74 and 0.08 < t < 0.88:
                    shade += 0.24
                pixels[(x, y)] = (t, _clamp(shade, 0.0, 1.0))

    for (x, y), (t, shade) in pixels.items():
        is_border = any(
            (x + ox, y + oy) not in pixels
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        if is_border:
            rgb = pal.leaf[0] if shade < 0.52 else pal.leaf[1]
        else:
            rgb = _sample_ramp(pal.leaf, shade, x, y, lo=1, hi=5)
        _put_opaque(grid, x, y, rgb)
        leaf_meta[(x, y)] = (t, shade, is_border)
        if (x, y) in calyx_pixels:
            del calyx_pixels[(x, y)]


def _draw_calyx(
    grid: list[list[RGBA]],
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]],
    calyx_pixels: dict[tuple[int, int], float],
    pal: GeneticPalette,
    bx: float,
    by: float,
    angle: float,
    length: float,
    width: float,
    bend: float,
    global_shade: float,
    layer: int,
    u: float,
) -> CalyxInfo:
    """Desenha um cálice em forma de gota pontuda com volume 3D e tamanhos variados."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    tx = bx + ux * length + px * (bend * length)
    ty = by + uy * length + py * (bend * length)
    pad = int(math.ceil(width + abs(bend) * length + 4))
    x0 = max(2, int(math.floor(min(bx, tx))) - pad)
    x1 = min(W - 3, int(math.ceil(max(bx, tx))) + pad)
    y0 = max(2, int(math.floor(min(by, ty))) - pad)
    y1 = min(H - 3, int(math.ceil(max(by, ty))) + pad)

    mask: dict[tuple[int, int], tuple[float, float, float]] = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x - CX) ** 2 + (y - CY) ** 2 > 76.0 ** 2:
                continue
            dx = x - bx
            dy = y - by
            t = (dx * ux + dy * uy) / length
            if t <= 0.008 or t >= 0.992:
                continue
            s = (dx * px + dy * py) - bend * length * (t * t)
            hw = 0.5 * width * ((t ** 0.45) * ((1.0 - t) ** 0.82) / _CALYX_PEAK)
            if abs(s) <= hw:
                sn = s / max(hw, 0.5)
                n_perp = sn * 0.84
                n_long = (0.34 - t) * 0.65
                nx = n_perp * px + n_long * ux
                ny = n_perp * py + n_long * uy
                nz = math.sqrt(max(0.06, 1.0 - min(0.94, nx * nx + ny * ny)))
                ndotl = nx * LIGHT_X + ny * LIGHT_Y + nz * LIGHT_Z
                ridge = 0.11 * max(0.0, 1.0 - abs(sn - 0.12) * 3.0) * (0.4 + 0.6 * t)
                base_occ = -0.18 * max(0.0, 1.0 - t * 3.0)
                shade = _clamp(0.45 + 0.54 * ndotl + global_shade + ridge + base_occ, 0.0, 1.0)
                mask[(x, y)] = (t, ndotl, shade)

    for (x, y), (t, ndotl, shade) in mask.items():
        is_border = any(
            (x + ox, y + oy) not in mask
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        if is_border:
            if ndotl < 0.24 or t < 0.22:
                rgb = pal.calyx[0]
            elif ndotl < 0.48:
                rgb = pal.calyx[1]
            else:
                rgb = pal.calyx[2]
        else:
            rgb = _sample_ramp(pal.calyx, shade, x, y, lo=1, hi=5)
        _put_opaque(grid, x, y, rgb)
        if (x, y) in leaf_meta:
            del leaf_meta[(x, y)]
        if not is_border:
            if layer == 0:
                prio = 0.62 + 0.18 * shade
            else:
                prio = (1.05 - 0.35 * u) + 0.32 * t + 0.24 * shade + 0.14 * layer
            calyx_pixels[(x, y)] = prio

    exit_t = 0.86
    ex = bx + ux * (length * exit_t) + px * (bend * length * exit_t * exit_t)
    ey = by + uy * (length * exit_t) + py * (bend * length * exit_t * exit_t)
    return CalyxInfo(tip_x=ex, tip_y=ey, angle=angle, layer=layer, u=u)


def _refine_outer_silhouette(
    grid: list[list[RGBA]],
    pal: GeneticPalette,
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]],
) -> None:
    """Garante contorno colorido limpo na silhueta externa do bud contra o fundo escuro."""
    outer_edges: list[tuple[int, int]] = []
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if grid[y][x][3] == 255:
                if (
                    grid[y - 1][x][3] == 0
                    or grid[y + 1][x][3] == 0
                    or grid[y][x - 1][3] == 0
                    or grid[y][x + 1][3] == 0
                ):
                    outer_edges.append((x, y))

    for x, y in outer_edges:
        if (x, y) in leaf_meta:
            continue
        r, g, b, _ = grid[y][x]
        if (r, g, b) in (pal.calyx[4], pal.calyx[5]):
            grid[y][x] = (*pal.calyx[2], 255)


def _collect_edge_sites(
    grid: list[list[RGBA]],
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]],
) -> list[tuple[int, int, int, int, float]]:
    """Encontra pixels na silhueta externa do bud para tricomas de borda."""
    sites: list[tuple[int, int, int, int, float]] = []
    for y in range(6, H - 14):
        for x in range(8, W - 8):
            if grid[y][x][3] != 255:
                continue
            nx = 0
            ny = 0
            empty_count = 0
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                if grid[y + oy][x + ox][3] == 0:
                    nx += ox
                    ny += oy
                    empty_count += 1
            if empty_count >= 2 and (nx != 0 or ny != 0):
                # Evita o caule na base
                if y > 136 and abs(x - CX) < 12:
                    continue
                is_leaf = (x, y) in leaf_meta
                u_approx = _clamp((y - 10.0) / 138.0, 0.0, 1.0)
                prio = (1.15 - 0.35 * u_approx) + (0.24 if is_leaf else 0.0)
                sites.append((x, y, nx, ny, prio))
    return sites


def _spawn_cone_calyxes(
    pal: GeneticPalette,
    rng: random.Random,
) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Preenche um cone alto (~95x145) com cálices menores (8-18 px) bem apertados, sem fundo liso escuro."""
    shadow_specs: list[tuple] = []
    mid_specs: list[tuple] = []
    front_specs: list[tuple] = []

    # Camada 0 (miolo sombreado): ~125 cálices pequenos e escuros fechando 100% do cone sem buracos
    for step in range(22):
        u_base = 0.99 - (step / 21.0) * 0.94
        cx = _cone_cx(u_base, pal)
        hw_l = _cone_side_hw(u_base, -1, pal)
        hw_r = _cone_side_hw(u_base, 1, pal)
        span_x = hw_l + hw_r
        cols = max(2, int(round(span_x / 8.0)))
        for c in range(cols):
            frac = (c / max(1, cols - 1)) if cols > 1 else 0.5
            x_min = cx - hw_l * 0.92
            x_max = cx + hw_r * 0.92
            bx = x_min + frac * (x_max - x_min) + rng.uniform(-3.6, 3.6)
            u = _clamp(u_base + rng.uniform(-0.025, 0.025), 0.03, 0.995)
            by = _cone_y(u) + 3.5 + rng.uniform(-2.6, 2.6)
            dx_norm = _clamp((bx - cx) / max(10.0, 0.5 * span_x), -1.0, 1.0)
            ang = -math.pi * 0.5 + dx_norm * (0.38 + 0.28 * u) + rng.uniform(-0.36, 0.36)
            length = rng.uniform(9.5, 14.5) * (0.82 if u < 0.16 else 1.0)
            width = rng.uniform(6.4, 9.6) * (0.82 if u < 0.16 else 1.0)
            bend = rng.uniform(-0.18, 0.18)
            g_shade = -0.34 + 0.12 * dx_norm + 0.06 * (1.0 - u) + rng.uniform(-0.06, 0.06)
            shadow_specs.append((bx, by, ang, length, width, bend, g_shade, 0, u))

    # Camada 1 (silhueta ondulada + corpo apertado): cálices 8-17 px com agrupamentos orgânicos
    for step in range(18):
        u_base = 0.97 - (step / 17.0) * 0.91
        cx = _cone_cx(u_base, pal)
        hw_l = _cone_side_hw(u_base, -1, pal)
        hw_r = _cone_side_hw(u_base, 1, pal)
        span_x = hw_l + hw_r
        cols = max(2, int(round(span_x / 10.5)))
        for c in range(cols):
            frac = (c / max(1, cols - 1)) if cols > 1 else 0.5
            x_min = cx - hw_l * 0.96
            x_max = cx + hw_r * 0.96
            bx = x_min + frac * (x_max - x_min) + rng.uniform(-4.0, 4.0)
            u = _clamp(u_base + rng.uniform(-0.03, 0.03), 0.03, 0.985)
            by = _cone_y(u) + 3.5 + rng.uniform(-3.0, 3.0)
            dx_norm = _clamp((bx - cx) / max(10.0, 0.5 * span_x), -1.0, 1.0)
            # Cálices das bordas inclinam-se mais para fora/lado; miolo varia organicamente
            is_edge = abs(dx_norm) > 0.65
            ang = -math.pi * 0.5 + dx_norm * (0.58 if is_edge else 0.36) + rng.uniform(-0.42, 0.42)
            crown_s = 0.80 if u < 0.18 else 1.0
            r_sz = rng.random()
            if r_sz < 0.16:
                length = rng.uniform(15.0, 18.0) * crown_s
                width = rng.uniform(9.5, 11.5) * crown_s
            elif r_sz < 0.68:
                length = rng.uniform(11.0, 15.0) * crown_s
                width = rng.uniform(7.2, 9.6) * crown_s
            else:
                length = rng.uniform(8.2, 11.2) * crown_s
                width = rng.uniform(5.6, 7.6) * crown_s
            bend = -dx_norm * rng.uniform(0.02, 0.16) + rng.uniform(-0.10, 0.10)
            g_shade = 0.12 * dx_norm + 0.10 * (1.0 - u) - (0.06 if is_edge else 0.01)
            mid_specs.append((bx, by, ang, length, width, bend, g_shade, 1, u))

    # Pequenos cachinhos nos pontos de ondulação (nós suaves <= 8 px)
    for side, bumps in ((-1, _LEFT_BUMPS), (1, _RIGHT_BUMPS)):
        real_side = side * pal.mirror_x
        for u0, _amp, _sig in bumps:
            cx = _cone_cx(u0, pal)
            hw = _cone_side_hw(u0, real_side, pal)
            for _ in range(3):
                u = _clamp(u0 + rng.uniform(-0.04, 0.04), 0.08, 0.94)
                bx = cx + real_side * (hw * rng.uniform(0.76, 0.96))
                by = _cone_y(u) + 3.0 + rng.uniform(-2.5, 2.5)
                ang = -math.pi * 0.5 + real_side * rng.uniform(0.55, 1.05)
                length = rng.uniform(10.5, 15.5)
                width = rng.uniform(7.0, 9.8)
                bend = -real_side * rng.uniform(0.05, 0.16)
                g_shade = 0.12 * real_side + 0.10 * (1.0 - u) + 0.02
                mid_specs.append((bx, by, ang, length, width, bend, g_shade, 1, u))

    # Camada 2 (relevo frontal + coroa apical "cola"): ~55 cálices 8-18 px dando volume 3D
    for step in range(15):
        u_base = 0.93 - (step / 14.0) * 0.87
        cx = _cone_cx(u_base, pal)
        hw_l = _cone_side_hw(u_base, -1, pal)
        hw_r = _cone_side_hw(u_base, 1, pal)
        span_x = hw_l + hw_r
        count = 1 if span_x < 24 else (2 if span_x < 46 else 3)
        for k in range(count):
            frac = (k / max(1, count - 1)) * 2.0 - 1.0 if count > 1 else rng.uniform(-0.35, 0.35)
            hw_use = hw_l if frac < 0 else hw_r
            bx = cx + frac * hw_use * 0.68 + rng.uniform(-4.0, 4.0)
            u = _clamp(u_base + rng.uniform(-0.03, 0.03), 0.04, 0.95)
            by = _cone_y(u) + 4.0 + rng.uniform(-3.0, 3.0)
            ang = -math.pi * 0.5 + frac * 0.44 + rng.uniform(-0.40, 0.40)
            crown_s = 0.80 if u < 0.16 else 1.0
            r_sz = rng.random()
            if r_sz < 0.22:
                length = rng.uniform(14.5, 18.0) * crown_s
                width = rng.uniform(9.2, 11.5) * crown_s
            elif r_sz < 0.72:
                length = rng.uniform(10.5, 14.8) * crown_s
                width = rng.uniform(7.0, 9.6) * crown_s
            else:
                length = rng.uniform(8.0, 10.8) * crown_s
                width = rng.uniform(5.6, 7.4) * crown_s
            bend = rng.uniform(-0.16, 0.16)
            g_shade = 0.12 * frac + 0.14 * (1.0 - u) + 0.07
            front_specs.append((bx, by, ang, length, width, bend, g_shade, 2, u))

    # Ponta apical ("cola") chegando perto de y=10
    top_cx = _cone_cx(0.03, pal)
    front_specs.extend([
        (top_cx - 4.0 * pal.mirror_x, 24.5, -math.pi * 0.5 - 0.24 * pal.mirror_x, 12.5, 7.4, -0.08 * pal.mirror_x, 0.12, 2, 0.05),
        (top_cx + 4.0 * pal.mirror_x, 24.0, -math.pi * 0.5 + 0.22 * pal.mirror_x, 12.0, 7.2, 0.08 * pal.mirror_x, 0.16, 2, 0.04),
        (top_cx + 0.5 * pal.mirror_x, 21.5, -math.pi * 0.5 + 0.04 * pal.mirror_x, 12.5, 7.2, 0.05 * pal.mirror_x, 0.19, 2, 0.01),
    ])

    # Embaralhamento orgânico na ordem de desenho para eliminar qualquer aparência de grade
    shadow_specs.sort(key=lambda s: s[1] + rng.uniform(-14.0, 14.0), reverse=True)
    mid_specs.sort(key=lambda s: s[1] + rng.uniform(-16.0, 16.0), reverse=True)
    front_specs.sort(key=lambda s: s[1] + rng.uniform(-14.0, 14.0), reverse=True)
    return shadow_specs, mid_specs, front_specs


def build_bud_base(pal: GeneticPalette) -> BudBase:
    """Constrói um cone alongado (~95x145) denso de cálices 8-18 px e ~20 folhinhas de açúcar finas."""
    rng = random.Random(pal.seed)
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]
    leaf_meta: dict[tuple[int, int], tuple[float, float, bool]] = {}
    calyx_pixels: dict[tuple[int, int], float] = {}
    calyxes: list[CalyxInfo] = []

    # 1. Caule curto terminando perto de y=155
    _draw_stem(grid, pal)

    shadow_specs, mid_specs, front_specs = _spawn_cone_calyxes(pal, rng)

    # 2. Camada 0 — Miolo denso de cálices menores e mais escuros (substitui fundo liso escuro)
    for spec in shadow_specs:
        calyxes.append(_draw_calyx(grid, leaf_meta, calyx_pixels, pal, *spec))

    # 3. 8 folhinhas de açúcar finas e curtas saindo discretamente nas bordas do cone
    edge_leaves = [
        # (u, side, ang_off, length, width, bend, teeth)
        (0.11, -1, -0.34, 13.0, 4.0, -0.10, 3),
        (0.14, 1, 0.32, 13.5, 4.0, 0.10, 3),
        (0.32, -1, -0.58, 15.5, 4.4, -0.12, 4),
        (0.38, 1, 0.56, 16.0, 4.4, 0.12, 4),
        (0.60, -1, -0.74, 17.0, 4.8, -0.12, 4),
        (0.65, 1, 0.72, 17.0, 4.8, 0.12, 4),
        (0.84, -1, -0.88, 16.5, 4.8, -0.10, 4),
        (0.87, 1, 0.86, 16.5, 4.8, 0.10, 4),
    ]
    for u, side_r, ang_off, length, width, bend, teeth in edge_leaves:
        side = side_r * pal.mirror_x
        cx = _cone_cx(u, pal)
        hw = _cone_side_hw(u, side, pal)
        # Ancora bem dentro da silhueta para a ponta mal passar do contorno (~4-7 px)
        bx = cx + side * (hw * 0.70) + rng.uniform(-1.5, 1.5)
        by = _cone_y(u) + rng.uniform(-2.0, 2.0)
        ang = -math.pi * 0.5 + ang_off * pal.mirror_x + rng.uniform(-0.08, 0.08)
        _draw_sugar_leaf(
            grid, leaf_meta, calyx_pixels, pal,
            bx, by, ang,
            length * rng.uniform(0.92, 1.06),
            width,
            bend * pal.mirror_x,
            teeth,
            global_shade=0.08 * side - 0.04,
        )

    # 4. Camada 1 — Cálices da silhueta ondulada e corpo apertado
    for spec in mid_specs:
        calyxes.append(_draw_calyx(grid, leaf_meta, calyx_pixels, pal, *spec))

    # 5. 12 folhinhas de açúcar finas e curtas saindo ENTRE os cálices no corpo do bud (total = 20)
    inner_leaves = [
        # (u, frac_x, ang_off, length, width, bend, teeth)
        (0.18, -0.35, -0.44, 12.5, 3.8, -0.12, 3),
        (0.24, 0.42, 0.42, 13.0, 4.0, 0.12, 3),
        (0.35, -0.58, -0.62, 14.5, 4.2, -0.14, 4),
        (0.41, 0.18, 0.36, 13.5, 4.0, 0.14, 3),
        (0.48, 0.62, 0.64, 15.0, 4.4, 0.12, 4),
        (0.54, -0.25, -0.50, 14.0, 4.2, -0.14, 3),
        (0.62, -0.64, -0.76, 15.5, 4.5, -0.12, 4),
        (0.68, 0.30, 0.48, 14.5, 4.2, 0.14, 4),
        (0.74, 0.66, 0.78, 15.5, 4.5, 0.12, 4),
        (0.80, -0.38, -0.64, 15.0, 4.4, -0.12, 4),
        (0.86, 0.22, 0.52, 14.0, 4.2, 0.12, 3),
        (0.91, -0.52, -0.82, 14.0, 4.2, -0.10, 3),
    ]
    for u, frac_r, ang_off, length, width, bend, teeth in inner_leaves:
        frac = frac_r * pal.mirror_x
        cx = _cone_cx(u, pal)
        hw = _cone_side_hw(u, -1 if frac < 0 else 1, pal)
        bx = cx + frac * hw * 0.90 + rng.uniform(-2.0, 2.0)
        by = _cone_y(u) + rng.uniform(-2.0, 2.0)
        ang = -math.pi * 0.5 + ang_off * pal.mirror_x + rng.uniform(-0.14, 0.14)
        _draw_sugar_leaf(
            grid, leaf_meta, calyx_pixels, pal,
            bx, by, ang,
            length * rng.uniform(0.92, 1.06),
            width,
            bend * pal.mirror_x,
            teeth,
            global_shade=0.09 * frac + 0.04,
        )

    # 6. Camada 2 — Cálices frontais finais e coroa apical
    for spec in front_specs:
        calyxes.append(_draw_calyx(grid, leaf_meta, calyx_pixels, pal, *spec))

    _refine_outer_silhouette(grid, pal, leaf_meta)
    edge_sites = _collect_edge_sites(grid, leaf_meta)

    return BudBase(
        grid=grid,
        calyxes=calyxes,
        leaf_meta=leaf_meta,
        calyx_pixels=calyx_pixels,
        edge_sites=edge_sites,
    )


def _clone_grid(grid: list[list[RGBA]]) -> list[list[RGBA]]:
    return [row[:] for row in grid]


def _apply_amber_dry_leaf_tips(grid: list[list[RGBA]], base: BudBase) -> None:
    """No estado âmbar, seca sutilmente as pontas das folhinhas de açúcar sem mudar a silhueta."""
    for (x, y), (t, shade, is_border) in base.leaf_meta.items():
        if t < 0.54:
            continue
        dry_prob = _clamp((t - 0.54) / 0.30, 0.0, 1.0)
        if dry_prob <= BAYER2[y & 1][x & 1]:
            continue
        if is_border:
            rgb = DRY_LEAF_RAMP[0] if shade < 0.52 else DRY_LEAF_RAMP[1]
        else:
            rgb = _sample_ramp(DRY_LEAF_RAMP, shade, x, y, lo=1, hi=5)
        grid[y][x] = (rgb[0], rgb[1], rgb[2], 255)


def _plot_curved_pistil(
    grid: list[list[RGBA]],
    x0: float,
    y0: float,
    angle: float,
    length: float,
    curl: float,
    colors: tuple[RGB, RGB, RGB],
) -> None:
    """Desenha um pistilo fino de 1 pixel em curva cúbica, sem cantos grossos 2x2."""
    ux = math.cos(angle)
    uy = math.sin(angle)
    px = -uy
    py = ux

    p0 = (x0, y0)
    p1 = (
        x0 + ux * (length * 0.38) + px * (curl * length * 0.28),
        y0 + uy * (length * 0.38) + py * (curl * length * 0.28),
    )
    p2 = (
        x0 + ux * (length * 0.78) + px * (curl * length * 0.74),
        y0 + uy * (length * 0.78) + py * (curl * length * 0.74),
    )
    p3 = (
        x0 + ux * (length * 0.95) + px * (curl * length * 0.42),
        y0 + uy * (length * 0.95) + py * (curl * length * 0.42),
    )

    raw_pts: list[tuple[int, int, float]] = []
    steps = max(18, int(length * 3))
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        bx = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * p1[0] + 3 * mt * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        by = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * p1[1] + 3 * mt * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        ix = int(round(bx))
        iy = int(round(by))
        if not raw_pts or raw_pts[-1][0] != ix or raw_pts[-1][1] != iy:
            raw_pts.append((ix, iy, t))

    clean: list[tuple[int, int, float]] = []
    n = len(raw_pts)
    for i, pt in enumerate(raw_pts):
        if 0 < i < n - 1:
            prev = clean[-1]
            nxt = raw_pts[i + 1]
            if abs(prev[0] - nxt[0]) <= 1 and abs(prev[1] - nxt[1]) <= 1:
                continue
        clean.append(pt)

    c_root, c_mid, c_tip = colors
    for x, y, t in clean:
        if (x - CX) ** 2 + (y - CY) ** 2 > 77.5 ** 2:
            break
        col = c_root if t < 0.26 else (c_mid if t < 0.72 else c_tip)
        _put_opaque(grid, x, y, col)


def _draw_pistils(
    grid: list[list[RGBA]],
    base: BudBase,
    state: str,
    seed: int,
    layer_filter: tuple[int, ...],
) -> None:
    rng = random.Random(seed)
    colors = PISTIL_COLORS[state]

    for cal in base.calyxes:
        if cal.layer not in layer_filter:
            continue
        # Com mais cálices menores no cone, ajusta a taxa por cálice para manter a mesma densidade de pistilos
        if state == "cedo":
            count = 2 if rng.random() < 0.16 else (1 if rng.random() < 0.62 else 0)
            len_range = (13.0, 21.0)
            curl_scale = 0.52
        elif state == "transparente":
            count = 2 if rng.random() < 0.06 else (1 if rng.random() < 0.36 else 0)
            len_range = (9.5, 15.0)
            curl_scale = 0.58
        elif state == "leitoso":
            count = 2 if rng.random() < 0.05 else (1 if rng.random() < 0.34 else 0)
            len_range = (8.0, 13.0)
            curl_scale = 0.68
        else:  # ambar
            count = 2 if rng.random() < 0.04 else (1 if rng.random() < 0.30 else 0)
            len_range = (6.5, 11.0)
            curl_scale = 0.78

        for p_i in range(count):
            spread = (-0.28 if p_i == 0 else 0.28) if count == 2 else 0.0
            ang = cal.angle + spread + rng.uniform(-0.34, 0.34)
            length = rng.uniform(*len_range) * (0.85 + 0.25 * (1.0 - cal.u * 0.4))
            curl = rng.choice((-1.0, 1.0)) * rng.uniform(0.28, curl_scale)
            _plot_curved_pistil(grid, cal.tip_x, cal.tip_y, ang, length, curl, colors)


def _apply_resin_microfrost(grid: list[list[RGBA]], base: BudBase, state: str, seed: int) -> None:
    """Pó de micro-tricomas sésseis que ajuda a distinguir de longe leitoso (açucarado) e âmbar (mel)."""
    if state == "cedo":
        return
    rng = random.Random(seed)

    # Junta pixels internos de cálices e folhinhas de açúcar
    candidates: list[tuple[int, int, float]] = [(x, y, p) for (x, y), p in base.calyx_pixels.items()]
    for (lx, ly), (t, _shade, is_border) in base.leaf_meta.items():
        if not is_border and t > 0.15:
            candidates.append((lx, ly, 1.05 + 0.30 * t))

    for x, y, prio in candidates:
        # Só salpica em pontos com prioridade maior (áreas mais expostas e pontas)
        prob = _clamp((prio - 0.85) * 0.22, 0.04, 0.22)
        if rng.random() > prob:
            continue
        if state == "transparente":
            # Minúsculos brilhos aquosos translúcidos (deixa a cor real do bud aparecer)
            if rng.random() < 0.45:
                _put_glass(grid, x, y, (195, 242, 255), GLASS_ALPHA_INNER)
        elif state == "leitoso":
            # Açúcar branco opaco salpicado sobre o bud
            col = (250, 252, 248) if rng.random() < 0.60 else (228, 234, 230)
            _put_opaque(grid, x, y, col)
        else:  # ambar
            # Micro-gotinhas mel/dourado opacas sobre o bud
            col = (252, 200, 56) if rng.random() < 0.58 else (232, 138, 22)
            _put_opaque(grid, x, y, col)


def _draw_trichome_crystal(
    grid: list[list[RGBA]],
    hx: int,
    hy: int,
    stalk_pts: list[tuple[int, int]],
    shape: str,
) -> None:
    """Tricoma cristalino (vidro): interior transparente que deixa o bud aparecer + brilho branco."""
    col_stalk = (156, 220, 248)
    col_inner = (186, 238, 255)
    col_hi = (212, 246, 255)
    col_rim = (112, 194, 234)
    col_dark_rim = (76, 152, 198)
    col_glint = (252, 255, 255)

    for sx, sy in stalk_pts:
        _put_glass(grid, sx, sy, col_stalk, GLASS_ALPHA_INNER)

    if shape == "tiny":
        _put_glass(grid, hx, hy, col_inner, GLASS_ALPHA_INNER)
        _put_glass(grid, hx, hy - 1, col_glint, GLASS_ALPHA_EDGE)
        return

    if shape == "2x2":
        _put_glass(grid, hx, hy - 1, col_glint, 255)
        _put_glass(grid, hx + 1, hy - 1, col_hi, GLASS_ALPHA_RIM)
        _put_glass(grid, hx, hy, col_inner, GLASS_ALPHA_INNER)
        _put_glass(grid, hx + 1, hy, col_dark_rim, GLASS_ALPHA_RIM)
    elif shape == "3x2":
        _put_glass(grid, hx - 1, hy - 1, col_glint, 255)
        _put_glass(grid, hx, hy - 1, col_hi, GLASS_ALPHA_EDGE)
        _put_glass(grid, hx + 1, hy - 1, col_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx - 1, hy, col_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx, hy, col_inner, GLASS_ALPHA_INNER)
        _put_glass(grid, hx + 1, hy, col_dark_rim, GLASS_ALPHA_RIM)
    else:  # 3x3 gota de vidro
        _put_glass(grid, hx - 1, hy - 1, col_glint, 255)
        _put_glass(grid, hx, hy - 1, col_hi, GLASS_ALPHA_EDGE)
        _put_glass(grid, hx + 1, hy - 1, col_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx - 1, hy, col_hi, GLASS_ALPHA_RIM)
        _put_glass(grid, hx, hy, col_inner, GLASS_ALPHA_INNER)
        _put_glass(grid, hx + 1, hy, col_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx - 1, hy + 1, col_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx, hy + 1, col_dark_rim, GLASS_ALPHA_RIM)
        _put_glass(grid, hx + 1, hy + 1, col_dark_rim, GLASS_ALPHA_RIM)


def _draw_trichome_opaque(
    grid: list[list[RGBA]],
    hx: int,
    hy: int,
    stalk_pts: list[tuple[int, int]],
    shape: str,
    mode: str,
) -> None:
    """Tricoma opaco: cobertura açucarada branco-leitosa ou mel/dourado âmbar."""
    if mode == "leitoso":
        c_stalk_top = (234, 238, 234)
        c_stalk_bot = (196, 204, 200)
        c_glint = (255, 255, 254)
        c_hi = (250, 252, 248)
        c_body = (240, 244, 238)
        c_sh = (208, 216, 212)
        c_rim = (166, 176, 174)
    else:  # ambar
        c_stalk_top = (240, 210, 134)
        c_stalk_bot = (198, 158, 90)
        c_glint = (255, 244, 152)
        c_hi = (255, 202, 50)
        c_body = (244, 148, 18)
        c_sh = (196, 90, 10)
        c_rim = (122, 46, 8)

    for i, (sx, sy) in enumerate(stalk_pts):
        _put_opaque(grid, sx, sy, c_stalk_top if i == 0 else c_stalk_bot)

    if shape == "2x2":
        _put_opaque(grid, hx, hy - 1, c_glint)
        _put_opaque(grid, hx + 1, hy - 1, c_hi)
        _put_opaque(grid, hx, hy, c_body)
        _put_opaque(grid, hx + 1, hy, c_rim)
    elif shape == "3x2":
        _put_opaque(grid, hx - 1, hy - 1, c_glint)
        _put_opaque(grid, hx, hy - 1, c_hi)
        _put_opaque(grid, hx + 1, hy - 1, c_body)
        _put_opaque(grid, hx - 1, hy, c_body)
        _put_opaque(grid, hx, hy, c_sh)
        _put_opaque(grid, hx + 1, hy, c_rim)
    else:  # 3x3 bolinha cheia
        _put_opaque(grid, hx - 1, hy - 1, c_glint)
        _put_opaque(grid, hx, hy - 1, c_hi)
        _put_opaque(grid, hx + 1, hy - 1, c_body)
        _put_opaque(grid, hx - 1, hy, c_hi)
        _put_opaque(grid, hx, hy, c_body)
        _put_opaque(grid, hx + 1, hy, c_sh)
        _put_opaque(grid, hx - 1, hy + 1, c_body)
        _put_opaque(grid, hx, hy + 1, c_sh)
        _put_opaque(grid, hx + 1, hy + 1, c_rim)


def _select_trichome_sites(
    base: BudBase,
    seed: int,
) -> tuple[list[tuple[int, int, int, int]], list[tuple[int, int, float]]]:
    """Seleciona alta densidade (~2x) de posições com espaçamento mínimo limpo."""
    rng = random.Random(seed)

    # 1. Tricomas de silhueta externa (destaque imediato contra o fundo escuro da lupa)
    edge_pool = list(base.edge_sites)
    rng.shuffle(edge_pool)
    edge_pool.sort(key=lambda item: item[4] + rng.uniform(-0.22, 0.22), reverse=True)

    chosen_edge: list[tuple[int, int, int, int]] = []
    edge_min_sq = 4.0 * 4.0
    for x, y, nx, ny, _ in edge_pool:
        if len(chosen_edge) >= 68:
            break
        if all((x - ox) ** 2 + (y - oy) ** 2 >= edge_min_sq for ox, oy, _, _ in chosen_edge):
            chosen_edge.append((x, y, nx, ny))

    # 2. Tricomas cobrindo cálices e folhinhas de açúcar em alta densidade
    surf_pool: list[tuple[int, int, float]] = [(x, y, p) for (x, y), p in base.calyx_pixels.items()]
    for (lx, ly), (t, _shade, is_border) in base.leaf_meta.items():
        if not is_border and t > 0.14:
            surf_pool.append((lx, ly, 1.05 + 0.38 * t))

    rng.shuffle(surf_pool)
    surf_pool.sort(key=lambda item: item[2] + rng.uniform(-0.36, 0.36), reverse=True)

    chosen_surf: list[tuple[int, int, float]] = []
    occupied = [(x, y) for x, y, _, _ in chosen_edge]
    for x, y, prio in surf_pool:
        if len(chosen_surf) >= 265:
            break
        # Espaçamento apertado para cobertura açucarada/mel bem visível de longe
        min_d = 3.2 if prio > 1.10 else 3.7
        min_sq = min_d * min_d
        if all((x - ox) ** 2 + (y - oy) ** 2 >= min_sq for ox, oy in occupied):
            chosen_surf.append((x, y, prio))
            occupied.append((x, y))

    return chosen_edge, chosen_surf


def _place_head_center(tip_x: int, tip_y: int, dx: int, dy: int, shape: str) -> tuple[int, int]:
    """Posiciona a cabeça do tricoma encostada na ponta do talo sem cobri-lo."""
    if shape == "3x3":
        if dy < 0:
            return tip_x + dx, tip_y - 2
        if dy > 0:
            return tip_x + dx, tip_y + 2
        return tip_x + 2 * dx, tip_y
    if shape == "3x2":
        if dy < 0:
            return tip_x + dx, tip_y - 1
        if dy > 0:
            return tip_x + dx, tip_y + 2
        return tip_x + 2 * dx, tip_y
    # 2x2
    if dy < 0:
        return (tip_x if dx >= 0 else tip_x - 1), tip_y - 1
    if dy > 0:
        return (tip_x if dx >= 0 else tip_x - 1), tip_y + 2
    return (tip_x + 1 if dx > 0 else tip_x - 2), tip_y


def _pick_shape(rng: random.Random) -> str:
    """Maioria das cabeças 3x3 para leitura clara na lupa."""
    r = rng.random()
    if r < 0.72:
        return "3x3"
    if r < 0.90:
        return "3x2"
    return "2x2"


def _draw_trichomes(
    grid: list[list[RGBA]],
    base: BudBase,
    state: str,
    seed: int,
) -> None:
    edge_sites, surf_sites = _select_trichome_sites(base, seed)
    rng = random.Random(seed + 77)

    if state == "cedo":
        for x, y, _prio in surf_sites[:16]:
            _draw_trichome_crystal(grid, x, y - 1, [(x, y)], "tiny")
        return

    edge_count = 56 if state == "transparente" else 68
    surf_count = 225 if state == "transparente" else 265

    # Tricomas de borda (talo curto de 1 px na maioria para abraçar a silhueta sem flutuar)
    for x, y, nx, ny in edge_sites[:edge_count]:
        dx = -1 if nx < 0 else (1 if nx > 0 else 0)
        dy = -1 if ny < 0 else (1 if ny > 0 else 0)
        if dy > 0 and abs(nx) >= abs(ny):
            dy = 0
        stalk_len = 2 if rng.random() < 0.22 else 1
        stalk_pts = [(x + dx * s, y + dy * s) for s in range(stalk_len, 0, -1)]
        tip_x, tip_y = stalk_pts[0]
        shape = _pick_shape(rng)
        hx, hy = _place_head_center(tip_x, tip_y, dx, dy, shape)
        if (hx - CX) ** 2 + (hy - CY) ** 2 > 77.0 ** 2:
            continue
        if state == "transparente":
            _draw_trichome_crystal(grid, hx, hy, stalk_pts, shape)
        elif state == "leitoso":
            _draw_trichome_opaque(grid, hx, hy, stalk_pts, shape, "leitoso")
        else:
            mode = "ambar" if rng.random() < 0.92 else "leitoso"
            _draw_trichome_opaque(grid, hx, hy, stalk_pts, shape, mode)

    # Tricomas sobre toda a superfície dos cálices e folhinhas de açúcar
    for x, y, _prio in surf_sites[:surf_count]:
        tilt = -1 if (x < CX - 16 and rng.random() < 0.42) else (1 if (x > CX + 16 and rng.random() < 0.42) else 0)
        stalk_len = 2 if rng.random() < 0.38 else 1
        if stalk_len == 2:
            stalk_pts = [(x + tilt, y - 1), (x, y)]
        else:
            stalk_pts = [(x, y)]
        tip_x, tip_y = stalk_pts[0]
        shape = _pick_shape(rng)
        hx, hy = _place_head_center(tip_x, tip_y, tilt, -1, shape)
        if state == "transparente":
            _draw_trichome_crystal(grid, hx, hy, stalk_pts, shape)
        elif state == "leitoso":
            _draw_trichome_opaque(grid, hx, hy, stalk_pts, shape, "leitoso")
        else:
            mode = "ambar" if rng.random() < 0.92 else "leitoso"
            _draw_trichome_opaque(grid, hx, hy, stalk_pts, shape, mode)


def _grid_to_surface(grid: list[list[RGBA]]) -> pygame.Surface:
    surf = pygame.Surface((W, H), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    soft_alphas: set[int] = set()
    for y in range(H):
        row = grid[y]
        for x in range(W):
            c = row[x]
            a = c[3]
            if a > 0:
                surf.set_at((x, y), c)
                if a < 255:
                    soft_alphas.add(a)

    assert len(soft_alphas) <= 4, f"Muitos níveis de alfa semitransparente: {sorted(soft_alphas)}"
    for cx, cy in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        assert grid[cy][cx][3] == 0, f"Canto ({cx},{cy}) deveria ser transparente"
    return surf


def generate_all() -> list[Path]:
    pygame.init()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for pal in PALETTES:
        # Mesma silhueta/base para os 4 estados de cada genética
        base = build_bud_base(pal)
        for state in BUD_STATES:
            grid = _clone_grid(base.grid)

            if state == "ambar":
                _apply_amber_dry_leaf_tips(grid, base)

            # Pistilos da camada média (camada 0 é só sombra de miolo)
            _draw_pistils(grid, base, state, seed=pal.seed + 100, layer_filter=(1,))
            # Cobertura fina de micro-resina (açucarado no leitoso, mel no âmbar)
            _apply_resin_microfrost(grid, base, state, seed=pal.seed + 250)
            # Pistilos da camada frontal
            _draw_pistils(grid, base, state, seed=pal.seed + 200, layer_filter=(2,))
            # Tricomas em cogumelinho (peça principal, alta densidade, maioria 3x3)
            _draw_trichomes(grid, base, state, seed=pal.seed + 300)

            surf = _grid_to_surface(grid)
            out_path = OUT_DIR / f"{pal.prefix}bud_{state}.png"
            pygame.image.save(surf, str(out_path))
            print(out_path)
            saved.append(out_path)

    return saved


if __name__ == "__main__":
    generate_all()
