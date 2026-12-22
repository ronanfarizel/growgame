"""Gerador dos retratos dos encontros em meio corpo com gesto (160x224 RGBA) — Tarefa 28.

Piloto da Dona Marta (3 poses bem distintas, caricatura 3/4 para a direita):
  - assets/png/retratos/vizinha_neutro.png   (curvada, mão nas costas doendo)
  - assets/png/retratos/vizinha_esperta.png  (piscando, segurando o cigarrinho apagado na altura do rosto)
  - assets/png/retratos/vizinha_brava.png    (dedo em riste, brava, dando bronca)

Usa apenas Python padrão + pygame, sem antialias, luz de cima à esquerda, contorno escuro.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

W = 160
H = 224

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "assets" / "png" / "retratos"

# Luz vinda de cima à esquerda (conforme briefing da Tarefa 28)
LIGHT_X = -0.58
LIGHT_Y = -0.78

# Único nível fixo de semitransparência para as lentes dos óculos (<= 4)
GLASS_ALPHA = 112

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]
Mask = set[tuple[int, int]]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _sample_cel(ramp: tuple[RGB, ...], val: float) -> RGB:
    """Sombreado limpo de caricatura em 3-4 tons sólidos (sem borrão nem ruído)."""
    v = _clamp(val, 0.0, 1.0)
    idx = int(v * len(ramp))
    if idx >= len(ramp):
        idx = len(ramp) - 1
    return ramp[idx]


def _blend_rgb(dst: RGB, src: RGB, alpha: int) -> RGB:
    a = alpha / 255.0
    inv = 1.0 - a
    return (
        max(0, min(255, int(round(src[0] * a + dst[0] * inv)))),
        max(0, min(255, int(round(src[1] * a + dst[1] * inv)))),
        max(0, min(255, int(round(src[2] * a + dst[2] * inv)))),
    )


def _put(grid: list[list[RGBA]], x: int, y: int, rgb: RGB) -> None:
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = (rgb[0], rgb[1], rgb[2], 255)


def _put_glass(grid: list[list[RGBA]], x: int, y: int, rgb: RGB, alpha: int) -> None:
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


def _mask_ellipse(cx: float, cy: float, rx: float, ry: float) -> Mask:
    m: Mask = set()
    x0 = max(0, int(math.floor(cx - rx - 1)))
    x1 = min(W - 1, int(math.ceil(cx + rx + 1)))
    y0 = max(0, int(math.floor(cy - ry - 1)))
    y1 = min(H - 1, int(math.ceil(cy + ry + 1)))
    for y in range(y0, y1 + 1):
        ny = (y - cy) / ry
        ny2 = ny * ny
        if ny2 > 1.0:
            continue
        for x in range(x0, x1 + 1):
            nx = (x - cx) / rx
            if nx * nx + ny2 <= 1.0:
                m.add((x, y))
    return m


def _mask_poly(pts: list[tuple[float, float]]) -> Mask:
    m: Mask = set()
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(H - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        fy = y + 0.5
        xs: list[float] = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= fy < y2p) or (y2p <= fy < y1p):
                t = (fy - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[k] - 0.5)))
            xb = min(W - 1, int(math.floor(xs[k + 1] - 0.5)))
            for x in range(xa, xb + 1):
                m.add((x, y))
    return m


def _mask_capsule(x0: float, y0: float, x1: float, y1: float, r: float) -> Mask:
    m: Mask = set()
    dx = x1 - x0
    dy = y1 - y0
    len2 = dx * dx + dy * dy
    xa = max(0, int(math.floor(min(x0, x1) - r - 1)))
    xb = min(W - 1, int(math.ceil(max(x0, x1) + r + 1)))
    ya = max(0, int(math.floor(min(y0, y1) - r - 1)))
    yb = min(H - 1, int(math.ceil(max(y0, y1) + r + 1)))
    r2 = r * r
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            if len2 <= 1e-6:
                d2 = (x - x0) ** 2 + (y - y0) ** 2
            else:
                t = _clamp(((x - x0) * dx + (y - y0) * dy) / len2, 0.0, 1.0)
                px = x0 + t * dx
                py = y0 + t * dy
                d2 = (x - px) ** 2 + (y - py) ** 2
            if d2 <= r2:
                m.add((x, y))
    return m


def _mask_tapered_limb(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    r0: float,
    r1: float,
) -> Mask:
    """Máscara de braço/manga curvada com espessura variável em curva Bézier quadrática."""
    m: Mask = set()
    approx = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(16, int(approx * 1.4))
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        cx = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        cy = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        r = r0 + (r1 - r0) * t
        r2 = r * r
        for y in range(max(0, int(cy - r - 1)), min(H, int(cy + r + 2))):
            for x in range(max(0, int(cx - r - 1)), min(W, int(cx + r + 2))):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                    m.add((x, y))
    return m


def _draw_line(grid: list[list[RGBA]], x0: float, y0: float, x1: float, y1: float, col: RGB, thick: int = 1) -> None:
    steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 2.4))
    for i in range(steps + 1):
        t = i / steps
        ix = int(round(x0 + (x1 - x0) * t))
        iy = int(round(y0 + (y1 - y0) * t))
        _put(grid, ix, iy, col)
        if thick >= 2:
            _put(grid, ix, iy + 1, col)
            _put(grid, ix + 1, iy, col)
        if thick >= 3:
            _put(grid, ix + 1, iy + 1, col)


def _draw_curve(
    grid: list[list[RGBA]],
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    col: RGB,
    thick: int = 1,
) -> None:
    approx = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(12, int(approx * 2.5))
    prev: tuple[int, int] | None = None
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = int(round(mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]))
        y = int(round(mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
        if (x, y) != prev:
            _put(grid, x, y, col)
            if thick >= 2:
                _put(grid, x, y + 1, col)
            if thick >= 3:
                _put(grid, x + 1, y, col)
                _put(grid, x + 1, y + 1, col)
            prev = (x, y)


def _paint_cel_mask(
    grid: list[list[RGBA]],
    mask: Mask,
    ramp: tuple[RGB, ...],
    outline: RGB,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    border_thick: int = 2,
    skip_bottom_border: bool = False,
) -> None:
    """Pinta forma com cel-shading limpo (luz de cima à esquerda) e contorno escuro marcante."""
    border: Mask = set()
    for x, y in mask:
        if skip_bottom_border and y >= H - 2:
            continue
        if any((x + ox, y + oy) not in mask for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            border.add((x, y))
    if border_thick >= 2:
        b2 = set(border)
        for x, y in mask:
            if skip_bottom_border and y >= H - 2:
                continue
            if (x, y) not in border and any((x + ox, y + oy) in border for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                b2.add((x, y))
        border = b2

    for x, y in mask:
        if (x, y) in border:
            _put(grid, x, y, outline)
        else:
            nx = (x - cx) / max(rx, 1.0)
            ny = (y - cy) / max(ry, 1.0)
            # Luz de cima à esquerda (LIGHT_X < 0, LIGHT_Y < 0)
            dot = nx * LIGHT_X + ny * LIGHT_Y
            shade = 0.50 + 0.44 * dot
            _put(grid, x, y, _sample_cel(ramp, shade))


def _add_outer_ink(grid: list[list[RGBA]], outline: RGB) -> None:
    """Reforça contorno externo (1 px extra por fora) para leitura forte sobre o fundo escuro."""
    to_ink: list[tuple[int, int]] = []
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if grid[y][x][3] == 0:
                if (
                    grid[y - 1][x][3] == 255
                    or grid[y + 1][x][3] == 255
                    or grid[y][x - 1][3] == 255
                    or grid[y][x + 1][3] == 255
                ):
                    to_ink.append((x, y))
    for x, y in to_ink:
        if y < H - 1:
            _put(grid, x, y, outline)


# =============================================================================
# PALETA DA DONA MARTA (~70 anos, cardigã roxo gasto, coque grisalho, blusa creme)
# =============================================================================
INK = (26, 18, 30)
HAIR_RAMP = ((86, 84, 98), (132, 132, 146), (182, 184, 196), (226, 228, 236))
SKIN_RAMP = ((148, 96, 74), (186, 134, 106), (218, 168, 138), (242, 202, 174))
CARDI_RAMP = ((62, 34, 82), (94, 54, 120), (128, 82, 156), (164, 118, 188))
BLOUSE_RAMP = ((166, 152, 130), (206, 194, 170), (236, 228, 208))
JOINT_RAMP = ((186, 176, 154), (226, 218, 198), (248, 244, 230))
TIP_COL = (188, 154, 108)
GLASS_FRAME = (66, 38, 24)
GLASS_HI = (146, 94, 52)


def _draw_unlit_joint(
    grid: list[list[RGBA]],
    tip_x: float,
    tip_y: float,
    top_x: float,
    top_y: float,
    r_tip: float = 2.6,
    r_top: float = 4.2,
) -> None:
    """Desenha o cigarrinho/baseado apagado (cone fino de papel claro, piteira bege e ponta torcida)."""
    dx = top_x - tip_x
    dy = top_y - tip_y
    mag = math.hypot(dx, dy) or 1.0
    ux, uy = dx / mag, dy / mag
    px, py = -uy, ux

    # Corpo cônico do cigarrinho
    p_a = (tip_x + px * r_tip, tip_y + py * r_tip)
    p_b = (tip_x - px * r_tip, tip_y - py * r_tip)
    p_c = (top_x - px * r_top, top_y - py * r_top)
    p_d = (top_x + px * r_top, top_y + py * r_top)
    body = _mask_poly([p_a, p_b, p_c, p_d])
    mid_x = 0.5 * (tip_x + top_x)
    mid_y = 0.5 * (tip_y + top_y)
    _paint_cel_mask(grid, body, JOINT_RAMP, INK, mid_x, mid_y, mag * 0.5, r_top + 2, border_thick=1)

    # Piteira bege na ponta inferior (25% do comprimento)
    flt_x = tip_x + ux * (mag * 0.28)
    flt_y = tip_y + uy * (mag * 0.28)
    flt = _mask_poly([
        (tip_x + px * (r_tip - 0.8), tip_y + py * (r_tip - 0.8)),
        (tip_x - px * (r_tip - 0.8), tip_y - py * (r_tip - 0.8)),
        (flt_x - px * (r_tip - 0.4), flt_y - py * (r_tip - 0.4)),
        (flt_x + px * (r_tip - 0.4), flt_y + py * (r_tip - 0.4)),
    ]) & body
    for x, y in flt:
        _put(grid, x, y, TIP_COL)
    _draw_line(grid, flt_x - px * r_tip, flt_y - py * r_tip, flt_x + px * r_tip, flt_y + py * r_tip, (112, 86, 56), thick=1)

    # Pontinha torcida apagada no topo (marca visual imediata de baseado apagado)
    tw_x = top_x + ux * 6.5 + px * 1.2
    tw_y = top_y + uy * 6.5 + py * 1.2
    _draw_line(grid, top_x, top_y, tw_x, tw_y, INK, thick=3)
    _draw_line(grid, top_x, top_y, tw_x - ux * 1.5, tw_y - uy * 1.5, JOINT_RAMP[1], thick=1)


def _draw_grandma_torso(grid: list[list[RGBA]], pose: str) -> tuple[float, float, float, float]:
    """Desenha o tronco baixinho e curvado (cintura cortada em y=223).

    Retorna (back_sh_x, back_sh_y, front_sh_x, front_sh_y) para ancorar os braços.
    """
    if pose == "neutro":
        # Mais curvada para a frente (dor nas costas)
        hunch_x = 0.0
        lean_y = 6.0
    elif pose == "esperta":
        # Inclinada com malícia para a direita (contando segredo)
        hunch_x = 3.0
        lean_y = 2.0
    else:  # brava
        # Mais empinada/tensa para a frente dando bronca
        hunch_x = 4.0
        lean_y = 0.0

    # Silhueta bem característica de senhorinha curvada (costas arredondadas à esquerda, barriguinha à direita)
    torso = _mask_poly([
        (28 + hunch_x, 223),
        (24 + hunch_x, 192),
        (22 + hunch_x, 158 + lean_y),
        (28 + hunch_x, 130 + lean_y),
        (46 + hunch_x, 114 + lean_y),
        (78 + hunch_x, 112 + lean_y),
        (100 + hunch_x, 126 + lean_y),
        (108 + hunch_x, 156 + lean_y),
        (110 + hunch_x, 192),
        (104 + hunch_x, 223),
    ]) | _mask_ellipse(54 + hunch_x, 136 + lean_y, 28, 22)

    _paint_cel_mask(
        grid, torso, CARDI_RAMP, INK,
        64 + hunch_x, 162 + lean_y, 46, 58,
        border_thick=2, skip_bottom_border=True,
    )

    # Faixa frontal da blusa creme aparecendo na abertura 3/4 do cardigã (deslocada para a direita!)
    blouse = _mask_poly([
        (72 + hunch_x, 116 + lean_y),
        (92 + hunch_x, 122 + lean_y),
        (100 + hunch_x, 168 + lean_y),
        (98 + hunch_x, 223),
        (74 + hunch_x, 223),
        (78 + hunch_x, 166 + lean_y),
    ]) & torso
    _paint_cel_mask(
        grid, blouse, BLOUSE_RAMP, INK,
        86 + hunch_x, 166 + lean_y, 18, 52,
        border_thick=1, skip_bottom_border=True,
    )

    # Estampa discreta de bolinhas/florzinhas na blusa de vó
    for bx_o, by_o in ((84, 146), (92, 160), (83, 176), (93, 192), (84, 208)):
        px = int(round(bx_o + hunch_x))
        py = int(round(by_o + lean_y))
        if (px, py) in blouse:
            _put(grid, px, py, (168, 122, 144))
            _put(grid, px + 1, py, (194, 154, 174))

    # Gola redonda da blusa + colarzinho de pérolas
    _draw_curve(
        grid,
        (66 + hunch_x, 122 + lean_y),
        (82 + hunch_x, 136 + lean_y),
        (96 + hunch_x, 128 + lean_y),
        INK, thick=2,
    )
    for t_i in range(7):
        t = t_i / 6.0
        px = int(round((68 + 26 * t) + hunch_x))
        py = int(round((123 + 11 * math.sin(t * math.pi)) + lean_y))
        _put(grid, px, py, (248, 244, 232))
        _put(grid, px + 1, py, (226, 220, 204))
        _put(grid, px, py + 1, INK)

    # Borda canelada + botões de madeira do cardigã roxo gasto
    _draw_curve(
        grid,
        (68 + hunch_x, 124 + lean_y),
        (76 + hunch_x, 168 + lean_y),
        (73 + hunch_x, 222),
        INK, thick=2,
    )
    _draw_curve(
        grid,
        (65 + hunch_x, 125 + lean_y),
        (73 + hunch_x, 168 + lean_y),
        (70 + hunch_x, 222),
        CARDI_RAMP[3], thick=2,
    )
    for by in (152, 178, 204):
        bx = int(round(72 + hunch_x))
        by_i = int(round(by + lean_y))
        if by_i < H - 4:
            btn = _mask_ellipse(bx, by_i, 3.2, 3.2)
            _paint_cel_mask(grid, btn, ((116, 74, 42), (168, 118, 72), (210, 162, 108)), INK, bx, by_i, 3.2, 3.2, border_thick=1)

    # Bolso frouxo no cardigã (lado esquerdo) + costuras de tricô gasto
    pkt = _mask_poly([
        (36 + hunch_x, 186 + lean_y),
        (60 + hunch_x, 188 + lean_y),
        (58 + hunch_x, 212 + lean_y),
        (36 + hunch_x, 210 + lean_y),
    ]) & torso
    _paint_cel_mask(grid, pkt, CARDI_RAMP[:3], INK, 48 + hunch_x, 198 + lean_y, 14, 14, border_thick=1)
    # Riscas verticais sutis de tricô nas costas curvadas
    for rx_o in (36, 46, 56):
        _draw_curve(
            grid,
            (rx_o + hunch_x, 134 + lean_y),
            (rx_o - 3 + hunch_x, 160 + lean_y),
            (rx_o + hunch_x, 182 + lean_y),
            CARDI_RAMP[0], thick=1,
        )

    # Pescoço curto projetado para a frente (postura curvada!)
    neck = _mask_poly([
        (60 + hunch_x, 102 + lean_y),
        (86 + hunch_x, 102 + lean_y),
        (90 + hunch_x, 126 + lean_y),
        (64 + hunch_x, 126 + lean_y),
    ])
    _paint_cel_mask(grid, neck, SKIN_RAMP[:3], INK, 74 + hunch_x, 114 + lean_y, 16, 14, border_thick=2)
    _draw_curve(grid, (68 + hunch_x, 114 + lean_y), (78 + hunch_x, 118 + lean_y), (86 + hunch_x, 114 + lean_y), SKIN_RAMP[0], thick=1)

    # Retorna âncoras dos ombros: esquerdo/traseiro e direito/frontal
    return (42 + hunch_x, 136 + lean_y, 92 + hunch_x, 134 + lean_y)


def _draw_grandma_head(grid: list[list[RGBA]], pose: str) -> None:
    """Desenha cabeça em caricatura 3/4 para a direita (olhos pequenos, nariz e queixo marcados)."""
    if pose == "neutro":
        hx, hy = 86.0, 86.0
        bun_dx, bun_dy = -34.0, -36.0
        joint_on_ear = True
    elif pose == "esperta":
        hx, hy = 84.0, 80.0
        bun_dx, bun_dy = -35.0, -37.0
        joint_on_ear = False  # está segurando o cigarrinho na mão!
    else:  # brava
        hx, hy = 86.0, 78.0
        bun_dx, bun_dy = -36.0, -38.0
        joint_on_ear = True

    # 1. COQUE GRISALHO MEIO DESFEITO preso atrás-cima da cabeça (marca da silhueta!)
    bun_x = hx + bun_dx
    bun_y = hy + bun_dy
    bun = (
        _mask_ellipse(bun_x, bun_y, 18, 14)
        | _mask_ellipse(bun_x - 8, bun_y + 4, 12, 10)
        | _mask_ellipse(bun_x + 9, bun_y - 3, 10, 9)
        | _mask_capsule(bun_x - 16, bun_y - 2, bun_x - 24, bun_y + 7, 2.4)   # mecha solta!
        | _mask_capsule(bun_x + 6, bun_y - 11, bun_x + 16, bun_y - 15, 2.2)  # fiozinho rebelde!
    )
    if pose == "brava":
        # Coque ainda mais arrepiado/desfeito na bronca!
        bun |= _mask_capsule(bun_x - 10, bun_y - 10, bun_x - 20, bun_y - 16, 2.2)
        bun |= _mask_capsule(bun_x + 12, bun_y - 6, bun_x + 22, bun_y - 10, 2.0)

    _paint_cel_mask(grid, bun, HAIR_RAMP, INK, bun_x, bun_y, 20, 15, border_thick=2)
    # Palito/grampo de madeira atravessando o coque
    _draw_line(grid, bun_x - 18, bun_y - 10, bun_x + 17, bun_y + 10, INK, thick=3)
    _draw_line(grid, bun_x - 17, bun_y - 10, bun_x + 16, bun_y + 9, (158, 102, 54), thick=1)
    # Elástico roxo na base do coque
    _draw_curve(grid, (bun_x - 4, bun_y + 12), (bun_x + 8, bun_y + 7), (bun_x + 16, bun_y - 2), CARDI_RAMP[2], thick=3)

    # 2. Volume traseiro do cabelo grisalho envolvendo a nuca
    hair_back = _mask_ellipse(hx - 14, hy - 8, 25, 29) | _mask_ellipse(hx - 6, hy - 18, 26, 20)
    _paint_cel_mask(grid, hair_back, HAIR_RAMP, INK, hx - 12, hy - 12, 28, 28, border_thick=2)

    # 3. CRÂNIO + ROSTO CARICATURA 3/4 PARA A DIREITA (queixo e bochecha marcados!)
    chin_drop = 5.0 if pose == "brava" else 0.0
    head_poly = _mask_poly([
        (hx - 24, hy - 14),
        (hx - 14, hy - 28),
        (hx + 8, hy - 27),
        (hx + 21, hy - 16),
        (hx + 22, hy - 4),
        (hx + 25, hy + 6),        # maçã do rosto direita
        (hx + 21, hy + 16),
        (hx + 22, hy + 24 + chin_drop),   # queixo marcado apontando pra frente-direita!
        (hx + 10, hy + 29 + chin_drop),
        (hx - 10, hy + 27 + chin_drop * 0.4),
        (hx - 22, hy + 16),
        (hx - 25, hy + 2),
    ]) | _mask_ellipse(hx, hy - 2, 24, 26) | _mask_ellipse(hx + 8, hy + 17 + chin_drop * 0.5, 16, 12)
    _paint_cel_mask(grid, head_poly, SKIN_RAMP, INK, hx - 2, hy - 2, 26, 30, border_thick=2)

    # Blush rosado nas bochechas (mais forte em esperta e brava)
    blush_col = (218, 126, 118) if pose == "brava" else (222, 146, 134)
    for bx_c, by_c in ((hx - 5, hy + 10), (hx + 19, hy + 8)):
        for x, y in _mask_ellipse(bx_c, by_c, 6.0, 3.8):
            if (x, y) in head_poly and (x + y) % 2 == 0:
                _put(grid, x, y, blush_col)

    # 4. Cabelo grisalho frontal com ondas macias sobre a testa + mechinhas soltas na nuca
    hair_front = (
        _mask_ellipse(hx - 12, hy - 23, 22, 12)
        | _mask_ellipse(hx + 6, hy - 24, 15, 9)
        | _mask_capsule(hx - 24, hy - 16, hx - 26, hy + 6, 6.5)
        | _mask_capsule(hx - 28, hy + 6, hx - 32, hy + 19, 3.0)  # mechinha solta atrás da orelha
    )
    _paint_cel_mask(grid, hair_front, HAIR_RAMP, INK, hx - 10, hy - 20, 26, 16, border_thick=2)
    # Linhas de mecha prateada
    _draw_curve(grid, (hx - 24, hy - 18), (hx - 8, hy - 28), (hx + 12, hy - 24), HAIR_RAMP[3], thick=2)
    _draw_curve(grid, (hx - 22, hy - 10), (hx - 10, hy - 18), (hx + 4, hy - 18), HAIR_RAMP[0], thick=1)

    # 5. Cigarrinho apagado atrás da orelha (em neutro e brava; em esperta está na mão!)
    ear_x, ear_y = hx - 22, hy + 3
    if joint_on_ear:
        _draw_unlit_joint(grid, ear_x - 1, ear_y + 1, ear_x - 18, ear_y - 16, r_tip=2.2, r_top=3.2)

    # Orelha esquerda + brinquinho de pérola
    ear = _mask_ellipse(ear_x, ear_y, 6.5, 9.0)
    _paint_cel_mask(grid, ear, SKIN_RAMP, INK, ear_x - 1, ear_y - 1, 6.5, 9.0, border_thick=2)
    _draw_curve(grid, (ear_x - 1, ear_y - 3), (ear_x + 2, ear_y + 1), (ear_x - 1, ear_y + 4), SKIN_RAMP[0], thick=1)
    pearl = _mask_ellipse(ear_x + 1, ear_y + 9, 2.5, 2.5)
    _paint_cel_mask(grid, pearl, ((190, 186, 178), (244, 242, 236)), INK, ear_x, ear_y + 9, 2.5, 2.5, border_thick=1)

    # 6. Rugas expressivas de quem ri muito (testa + pés de galinha)
    _draw_curve(grid, (hx - 6, hy - 14), (hx + 6, hy - 15), (hx + 16, hy - 13), SKIN_RAMP[0], thick=1)
    if pose == "brava":
        # Vinco bravo entre as sobrancelhas
        _draw_line(grid, hx + 6, hy - 14, hx + 8, hy - 7, INK, thick=2)
    else:
        _draw_curve(grid, (hx - 4, hy - 11), (hx + 6, hy - 12), (hx + 14, hy - 10), SKIN_RAMP[0], thick=1)

    # 7. OLHOS PEQUENOS DE CARICATURA (NADA de olho grande brilhante de anime!)
    ex_l, ey_l = int(round(hx - 2)), int(round(hy - 5))
    ex_r, ey_r = int(round(hx + 15)), int(round(hy - 6))

    if pose == "neutro":
        # Pontinhos/ovais escuros simpáticos espiando por cima dos óculos + pés de galinha
        for (ex, ey, rw) in ((ex_l, ey_l, 2.4), (ex_r, ey_r, 2.0)):
            for x, y in _mask_ellipse(ex, ey, rw, 2.8):
                _put(grid, x, y, INK)
            # Pálpebra superior caída de senhorinha simpática
            _draw_curve(grid, (ex - 4, ey - 4), (ex, ey - 5), (ex + 4, ey - 3), SKIN_RAMP[0], thick=1)
        # Sobrancelhas grisalhas levemente arqueadas ("ai minhas costas...")
        _draw_curve(grid, (ex_l - 6, ey_l - 6), (ex_l - 1, ey_l - 9), (ex_l + 5, ey_l - 7), HAIR_RAMP[0], thick=2)
        _draw_curve(grid, (ex_r - 4, ey_r - 7), (ex_r + 1, ey_r - 9), (ex_r + 5, ey_r - 6), HAIR_RAMP[0], thick=2)
        # Pés de galinha simpáticos
        _draw_line(grid, ex_l - 6, ey_l - 1, ex_l - 11, ey_l - 3, SKIN_RAMP[0], thick=1)
        _draw_line(grid, ex_l - 6, ey_l + 1, ex_l - 11, ey_l + 3, SKIN_RAMP[0], thick=1)

    elif pose == "esperta":
        # OLHO ESQUERDO PISCANDO COM MALÍCIA (arco apertado >) + olho direito espertinho!
        _draw_curve(grid, (ex_l - 6, ey_l - 3), (ex_l + 1, ey_l), (ex_l - 5, ey_l + 4), INK, thick=2)
        _draw_line(grid, ex_l - 7, ey_l - 1, ex_l - 12, ey_l - 4, SKIN_RAMP[0], thick=1)
        _draw_line(grid, ex_l - 7, ey_l + 2, ex_l - 12, ey_l + 5, SKIN_RAMP[0], thick=1)
        # Olho direito: pontinho escuro bem vivo e brilhoso de quem sabe tudo!
        for x, y in _mask_ellipse(ex_r, ey_r, 2.2, 2.8):
            _put(grid, x, y, INK)
        # Sobrancelha esquerda baixa (da piscada) e direita ERGUIDA de quem sacou o esquema!
        _draw_curve(grid, (ex_l - 7, ey_l - 6), (ex_l - 1, ey_l - 7), (ex_l + 4, ey_l - 5), HAIR_RAMP[0], thick=2)
        _draw_curve(grid, (ex_r - 4, ey_r - 7), (ex_r + 1, ey_r - 12), (ex_r + 6, ey_r - 8), HAIR_RAMP[0], thick=2)

    else:  # brava
        # Olhos apertados em fendas bravas sob sobrancelhas em "V" carregado!
        for (ex, ey, rw) in ((ex_l, ey_l + 1, 2.5), (ex_r, ey_r + 1, 2.0)):
            for x, y in _mask_ellipse(ex, ey, rw, 1.8):
                _put(grid, x, y, INK)
        # Sobrancelhas grossas cravadas em V bravo!
        _draw_line(grid, ex_l - 7, ey_l - 8, ex_l + 6, ey_l - 2, INK, thick=3)
        _draw_line(grid, ex_l - 6, ey_l - 8, ex_l + 5, ey_l - 3, HAIR_RAMP[1], thick=1)
        _draw_line(grid, ex_r - 5, ey_r - 2, ex_r + 6, ey_r - 8, INK, thick=3)
        _draw_line(grid, ex_r - 4, ey_r - 3, ex_r + 5, ey_r - 8, HAIR_RAMP[1], thick=1)
        _draw_line(grid, ex_l - 6, ey_l + 2, ex_l - 11, ey_l + 4, SKIN_RAMP[0], thick=1)

    # 8. NARIZ PROEMINENTE DE CARICATURA (saltando para a direita em 3/4!)
    nose_x = hx + 18
    nose_y = hy + 3
    nose = _mask_poly([
        (hx + 8, hy - 5),
        (nose_x + 4, nose_y - 2),
        (nose_x + 10, nose_y + 3),
        (nose_x + 6, nose_y + 8),
        (hx + 10, nose_y + 7),
    ]) | _mask_ellipse(nose_x + 4, nose_y + 3, 6.0, 5.2)
    _paint_cel_mask(grid, nose, SKIN_RAMP, INK, nose_x + 2, nose_y + 1, 8.0, 6.5, border_thick=2)
    # Limpa o contorno esquerdo interno do nariz para fundir organicamente com o rosto (abaixo do olho)
    for y in range(int(hy - 1), int(nose_y + 6)):
        for x in range(int(hx + 7), int(hx + 13)):
            if (x, y) in head_poly:
                _put(grid, x, y, SKIN_RAMP[2])
    # Sombra suave na narina
    _put(grid, int(nose_x + 2), int(nose_y + 6), INK)
    _put(grid, int(nose_x + 3), int(nose_y + 6), INK)

    # 9. ÓCULOS PEQUENOS NA PONTA DO NARIZ (meia-lua baixa, deixando os olhos livres por cima!)
    gl_y_off = 2 if pose == "brava" else 0  # escorregam um pouco mais quando brava!
    # Lente direita (mais longe em 3/4, apoiada na ponta do nariz)
    for (lx, ly, rx_l, ry_l) in ((hx + 22, hy + 5 + gl_y_off, 6.0, 5.2), (hx + 6, hy + 6 + gl_y_off, 8.2, 5.6)):
        lens = _mask_ellipse(lx, ly, rx_l, ry_l)
        for x, y in lens:
            _put_glass(grid, x, y, (214, 236, 248), GLASS_ALPHA)
        # Brilho diagonal nítido no vidro
        _draw_line(grid, lx - 3, ly - 2, lx, ly + 2, (248, 252, 255), thick=1)
        for x, y in lens:
            if any((x + ox, y + oy) not in lens for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                _put(grid, x, y, GLASS_HI if y < ly else GLASS_FRAME)
    # Ponte + haste indo da lente esquerda até a orelha
    _draw_line(grid, hx + 14, hy + 4 + gl_y_off, hx + 17, hy + 4 + gl_y_off, GLASS_FRAME, thick=2)
    _draw_line(grid, ear_x + 1, ear_y - 3, hx - 2, hy + 4 + gl_y_off, GLASS_FRAME, thick=2)

    # 10. BOCA MUITO EXPRESSIVA (muda drasticamente entre neutro / esperta / brava!)
    mx = hx + 10
    my = hy + 16
    if pose == "neutro":
        # Meio sorriso gentil e cansado ("ô meu filho, minha coluna...") + bigode chinês
        _draw_curve(grid, (mx - 10, my - 3), (mx - 13, my + 2), (mx - 9, my + 7), SKIN_RAMP[0], thick=1)
        _draw_curve(grid, (mx - 8, my + 1), (mx + 2, my + 3), (mx + 10, my - 1), INK, thick=2)
        _draw_curve(grid, (mx - 3, my + 4), (mx + 2, my + 5), (mx + 6, my + 3), SKIN_RAMP[0], thick=1)
    elif pose == "esperta":
        # SORRISO LARGO E SAPECA DE LADO (quase de orelha a orelha!) + bochecha levantada!
        _draw_curve(grid, (mx - 13, my - 5), (mx - 16, my + 1), (mx - 11, my + 7), SKIN_RAMP[0], thick=2)
        _draw_curve(grid, (mx - 11, my - 1), (mx + 1, my + 7), (mx + 12, my - 4), INK, thick=3)
        _draw_curve(grid, (mx - 9, my), (mx + 1, my + 5), (mx + 10, my - 3), (206, 118, 112), thick=1)
        # Risquinho de canto da boca puxado no riso
        _draw_line(grid, mx - 12, my - 3, mx - 10, my + 1, INK, thick=2)
    else:  # brava
        # BOCA ABERTA DANDO BRONCA (mostrando interior escuro, dente de cima e língua!)
        _draw_curve(grid, (mx - 12, my - 6), (mx - 15, my + 2), (mx - 11, my + 10), SKIN_RAMP[0], thick=2)
        mouth = _mask_poly([
            (mx - 8, my - 2),
            (mx + 10, my - 4),
            (mx + 12, my + 5),
            (mx + 4, my + 11),
            (mx - 7, my + 8),
        ])
        for x, y in mouth:
            if y <= my:
                _put(grid, x, y, (242, 238, 228))  # fileira de dentes superiores
            elif y >= my + 5 and x >= mx - 3:
                _put(grid, x, y, (194, 86, 86))    # língua
            else:
                _put(grid, x, y, (68, 22, 28))     # fundo escuro da boca gritando
        # Contorno firme da boca aberta
        for x, y in mouth:
            if any((x + ox, y + oy) not in mouth for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                _put(grid, x, y, INK)


# =============================================================================
# BRAÇOS E MÃOS EXPRESSIVAS PARA CADA POSE
# =============================================================================
def _draw_cuff(grid: list[list[RGBA]], cx: float, cy: float, ang: float, r: float = 9.0) -> None:
    """Punho dobrado do cardigã roxo antes da mão."""
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    cuff = _mask_poly([
        (cx - ux * 4 + px * r, cy - uy * 4 + py * r),
        (cx - ux * 4 - px * r, cy - uy * 4 - py * r),
        (cx + ux * 4 - px * r, cy + uy * 4 - py * r),
        (cx + ux * 4 + px * r, cy + uy * 4 + py * r),
    ])
    _paint_cel_mask(grid, cuff, CARDI_RAMP, INK, cx, cy, r + 2, r + 2, border_thick=2)


def _draw_arms_neutro(grid: list[list[RGBA]], bsh_x: float, bsh_y: float, fsh_x: float, fsh_y: float) -> None:
    """Pose NEUTRO: mão esquerda curvada para trás segurando a lombar doendo; mão direita à frente."""
    # 1. Braço direito/frontal (pousado tranquilo na frente da cintura)
    arm_f = _mask_tapered_limb((fsh_x, fsh_y), (114, 158), (110, 188), 11.0, 8.5)
    _paint_cel_mask(grid, arm_f, CARDI_RAMP, INK, 102, 160, 22, 32, border_thick=2)
    _draw_cuff(grid, 110, 186, math.pi * 0.52, r=9.0)
    # Mão direita relaxada na frente
    hand_r = (
        _mask_ellipse(110, 198, 9.0, 9.5)
        | _mask_capsule(115, 195, 121, 204, 3.2)
        | _mask_capsule(110, 200, 113, 211, 3.0)
        | _mask_capsule(104, 201, 105, 210, 2.8)
    )
    _paint_cel_mask(grid, hand_r, SKIN_RAMP, INK, 110, 200, 12, 12, border_thick=2)
    _draw_line(grid, 113, 198, 116, 207, SKIN_RAMP[0], thick=1)
    _draw_line(grid, 108, 200, 108, 209, SKIN_RAMP[0], thick=1)

    # 2. BRAÇO ESQUERDO DOBRADO PARA TRÁS SEGURANDO AS COSTAS DOENDO (gesto icônico!)
    arm_b = (
        _mask_tapered_limb((bsh_x, bsh_y), (14, 152), (20, 176), 12.0, 9.5)
        | _mask_tapered_limb((20, 176), (26, 184), (37, 186), 9.5, 8.2)
    )
    _paint_cel_mask(grid, arm_b, CARDI_RAMP, INK, 24, 162, 22, 30, border_thick=2)
    # Dobra forte do cotovelo na manga
    _draw_curve(grid, (22, 160), (29, 166), (32, 176), INK, thick=2)
    _draw_cuff(grid, 36, 185, 0.12, r=8.6)

    # Mão aberta espalmada apertando a lombar dolorida (dedos bem visíveis e separados!)
    hand_b = (
        _mask_ellipse(47, 187, 9.5, 9.0)
        | _mask_capsule(47, 180, 51, 171, 3.2)   # polegar para cima
        | _mask_capsule(53, 182, 64, 180, 3.0)   # indicador
        | _mask_capsule(54, 187, 66, 187, 3.0)   # médio
        | _mask_capsule(53, 192, 64, 194, 2.8)   # anelar
        | _mask_capsule(50, 196, 59, 199, 2.6)   # mindinho
    )
    _paint_cel_mask(grid, hand_b, SKIN_RAMP, INK, 51, 186, 16, 14, border_thick=2)
    # Riscos entre os dedos para leitura nítida da mão espalmada nas costas
    _draw_line(grid, 54, 184, 63, 184, INK, thick=1)
    _draw_line(grid, 54, 190, 63, 191, INK, thick=1)
    _draw_line(grid, 51, 195, 58, 197, INK, thick=1)


def _draw_arms_esperta(grid: list[list[RGBA]], bsh_x: float, bsh_y: float, fsh_x: float, fsh_y: float) -> None:
    """Pose ESPERTA: mão esquerda na cintura e mão direita ERGUIDA segurando o cigarrinho na altura do rosto!"""
    # 1. Braço esquerdo na cintura (pose confiante e malandra)
    arm_b = (
        _mask_tapered_limb((bsh_x, bsh_y), (16, 158), (22, 180), 11.5, 9.2)
        | _mask_tapered_limb((22, 180), (32, 190), (46, 194), 9.2, 8.2)
    )
    _paint_cel_mask(grid, arm_b, CARDI_RAMP, INK, 28, 168, 22, 30, border_thick=2)
    _draw_curve(grid, (26, 162), (34, 170), (36, 182), INK, thick=2)
    _draw_cuff(grid, 45, 193, 0.25, r=8.5)
    hand_l = _mask_ellipse(54, 196, 8.5, 7.5) | _mask_capsule(56, 192, 64, 194, 3.0)
    _paint_cel_mask(grid, hand_l, SKIN_RAMP, INK, 55, 195, 10, 9, border_thick=2)

    # 2. BRAÇO DIREITO ERGUIDO COM O CIGARRINHO APAGADO NA ALTURA DO ROSTO!
    arm_f = (
        _mask_tapered_limb((fsh_x, fsh_y), (118, 162), (124, 148), 11.5, 9.8)
        | _mask_tapered_limb((124, 148), (132, 130), (127, 108), 9.8, 8.4)
    )
    _paint_cel_mask(grid, arm_f, CARDI_RAMP, INK, 114, 140, 26, 36, border_thick=2)
    _draw_curve(grid, (112, 146), (118, 140), (118, 130), INK, thick=2)
    _draw_cuff(grid, 127, 109, -math.pi * 0.55, r=9.2)

    # Desenha o CIGARRINHO APAGADO entre os dedos (grande, nítido e inclinado para cima-direita!)
    # Base (piteira) em (122, 95) -> corpo subindo para (144, 52) + ponta torcida!
    _draw_unlit_joint(grid, 122, 95, 145, 53, r_tip=2.8, r_top=4.6)

    # Mão grande e expressiva pinçando o cigarrinho (dedos na frente da piteira!)
    # Palma + 3 dedos dobrados + indicador e polegar segurando o cigarrinho
    palm_and_curled = (
        _mask_ellipse(126, 98, 10.5, 10.5)
        | _mask_ellipse(134, 98, 5.5, 4.2)    # dedo médio dobrado
        | _mask_ellipse(134, 104, 5.0, 3.8)   # anelar dobrado
        | _mask_ellipse(131, 108, 4.5, 3.4)   # mindinho dobrado
        | _mask_capsule(122, 92, 134, 83, 3.6)  # indicador estendido segurando o cigarrinho!
        | _mask_capsule(119, 98, 128, 88, 3.8)  # polegar por cima pinçando!
    )
    _paint_cel_mask(grid, palm_and_curled, SKIN_RAMP, INK, 126, 96, 14, 14, border_thick=2)
    # Linhas marcantes separando polegar, indicador e dedos dobrados
    _draw_curve(grid, (124, 92), (129, 89), (134, 86), INK, thick=2)
    _draw_line(grid, 129, 97, 138, 97, INK, thick=1)
    _draw_line(grid, 129, 102, 137, 102, INK, thick=1)
    _draw_line(grid, 127, 106, 134, 106, INK, thick=1)


def _draw_arms_brava(grid: list[list[RGBA]], bsh_x: float, bsh_y: float, fsh_x: float, fsh_y: float) -> None:
    """Pose BRAVA: mão esquerda fincada com raiva na cintura e DEDO EM RISTE dando bronca!"""
    # 1. Braço esquerdo bem angulado na cintura (cotovelo pontudo para fora = silhueta de bronca!)
    arm_b = (
        _mask_tapered_limb((bsh_x, bsh_y), (14, 154), (18, 174), 11.5, 9.2)
        | _mask_tapered_limb((18, 174), (30, 188), (46, 190), 9.2, 8.2)
    )
    _paint_cel_mask(grid, arm_b, CARDI_RAMP, INK, 26, 166, 24, 30, border_thick=2)
    _draw_curve(grid, (26, 160), (34, 168), (36, 180), INK, thick=2)
    _draw_cuff(grid, 45, 190, 0.12, r=8.6)
    fist_l = _mask_ellipse(54, 192, 8.5, 7.8)
    _paint_cel_mask(grid, fist_l, SKIN_RAMP, INK, 54, 192, 9, 8, border_thick=2)
    _draw_line(grid, 53, 188, 53, 196, INK, thick=1)
    _draw_line(grid, 57, 188, 57, 196, INK, thick=1)

    # 2. BRAÇO DIREITO PROJETADO PARA A FRENTE COM DEDO INDICADOR EM RISTE!
    arm_f = (
        _mask_tapered_limb((fsh_x, fsh_y), (116, 158), (124, 146), 11.5, 9.8)
        | _mask_tapered_limb((124, 146), (132, 128), (128, 108), 9.8, 8.4)
    )
    _paint_cel_mask(grid, arm_f, CARDI_RAMP, INK, 114, 138, 26, 36, border_thick=2)
    _draw_curve(grid, (112, 144), (118, 138), (118, 128), INK, thick=2)
    _draw_cuff(grid, 128, 110, -math.pi * 0.52, r=9.2)

    # MÃO COM DEDO EM RISTE (indicador bem longo e apontado para cima-direita, outros dedos fechados!)
    pointing_hand = (
        _mask_ellipse(128, 98, 10.5, 10.0)          # punho/palma fechada
        | _mask_capsule(129, 92, 143, 49, 4.0)      # DEDO INDICADOR EM RISTE (longo e inconfundível!)
        | _mask_ellipse(136, 94, 5.5, 4.0)          # dedo médio dobrado
        | _mask_ellipse(136, 100, 5.2, 3.8)         # anelar dobrado
        | _mask_ellipse(133, 106, 4.6, 3.4)         # mindinho dobrado
        | _mask_capsule(119, 96, 131, 91, 4.0)      # polegar dobrado travando os dedos!
    )
    _paint_cel_mask(grid, pointing_hand, SKIN_RAMP, INK, 130, 84, 18, 34, border_thick=2)
    # Detalhes do dedo em riste (unha, dobrinhas da articulação e dedos fechados)
    _draw_line(grid, 135, 68, 139, 70, SKIN_RAMP[0], thick=1)
    _draw_line(grid, 132, 79, 136, 81, SKIN_RAMP[0], thick=1)
    _put(grid, 142, 49, (248, 224, 210))
    _put(grid, 143, 50, (248, 224, 210))
    # Contorno do polegar dobrado sobre o punho + divisão dos 3 dedos fechados
    _draw_curve(grid, (122, 92), (128, 90), (133, 93), INK, thick=2)
    _draw_line(grid, 131, 97, 140, 97, INK, thick=1)
    _draw_line(grid, 131, 102, 139, 102, INK, thick=1)
    _draw_line(grid, 129, 107, 136, 107, INK, thick=1)


def build_vizinha_pose(pose: str) -> list[list[RGBA]]:
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]

    bsh_x, bsh_y, fsh_x, fsh_y = _draw_grandma_torso(grid, pose)
    _draw_grandma_head(grid, pose)

    if pose == "neutro":
        _draw_arms_neutro(grid, bsh_x, bsh_y, fsh_x, fsh_y)
    elif pose == "esperta":
        _draw_arms_esperta(grid, bsh_x, bsh_y, fsh_x, fsh_y)
    else:
        _draw_arms_brava(grid, bsh_x, bsh_y, fsh_x, fsh_y)

    _add_outer_ink(grid, INK)
    return grid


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
        assert grid[cy][cx][3] == 0, f"Canto ({cx},{cy}) deve ser transparente"
    return surf


def generate_all() -> list[Path]:
    pygame.init()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for pose in ("neutro", "esperta", "brava"):
        grid = build_vizinha_pose(pose)
        surf = _grid_to_surface(grid)
        out_path = OUT_DIR / f"vizinha_{pose}.png"
        pygame.image.save(surf, str(out_path))
        print(out_path)
        saved.append(out_path)

    return saved


if __name__ == "__main__":
    generate_all()
