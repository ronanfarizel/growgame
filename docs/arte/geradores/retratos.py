"""Gerador dos 4 retratos dos encontros no quarto (128x176 RGBA) — Tarefa 28.

Usa apenas Python padrão + pygame (sem dependências extras).
Ao rodar, grava os 4 PNGs em assets/png/retratos/:
  - eu.png         (jogador: moletom verde com capuz, cordões claros, barba)
  - motoboy.png    (Biel: capacete aberto com viseira levantada, jaqueta laranja)
  - vizinha.png    (Dona Marta: ~70 anos, coque grisalho desfeito, óculos na ponta
                    do nariz, cardigã roxo gasto, rugas de riso, cigarrinho atrás da orelha)
  - comprador.png  (boné, camiseta azul, sorriso meio sem graça)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

W = 128
H = 176

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "assets" / "png" / "retratos"

# Matriz Bayer 2x2 para dithering leve em tecidos/cabelo
BAYER2 = (
    (0.0, 0.5),
    (0.75, 0.25),
)

# Níveis fixos de semitransparência permitidos para vidro da viseira/óculos (<= 4)
GLASS_ALPHA_SOFT = 112
GLASS_ALPHA_RIM = 176

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]
Mask = set[tuple[int, int]]


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _sample_ramp(ramp: tuple[RGB, ...], val: float, x: int, y: int, dither: bool = False) -> RGB:
    v = _clamp(val, 0.0, 1.0)
    hi = len(ramp) - 1
    scaled = v * hi
    idx = int(math.floor(scaled))
    frac = scaled - idx
    if dither:
        thresh = 0.20 + 0.60 * BAYER2[y & 1][x & 1]
    else:
        thresh = 0.50
    if idx < hi and frac > thresh:
        idx += 1
    return ramp[max(0, min(hi, idx))]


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
    """Rasteriza polígono por scanline (pixels duros, sem antialias)."""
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


def _draw_line(grid: list[list[RGBA]], x0: float, y0: float, x1: float, y1: float, col: RGB, thick: int = 1) -> None:
    steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 2.2))
    for i in range(steps + 1):
        t = i / steps
        ix = int(round(x0 + (x1 - x0) * t))
        iy = int(round(y0 + (y1 - y0) * t))
        _put(grid, ix, iy, col)
        if thick >= 2:
            _put(grid, ix, iy + 1, col)


def _draw_quad_curve(
    grid: list[list[RGBA]],
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    col: RGB,
    thick: int = 1,
) -> None:
    steps = max(12, int((math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])) * 2.5))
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
            prev = (x, y)


def _paint_mask(
    grid: list[list[RGBA]],
    mask: Mask,
    ramp: tuple[RGB, ...],
    outline: RGB,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    dither: bool = False,
    border_thick: int = 1,
    light_bias_x: float = 0.35,
    light_bias_y: float = -0.35,
) -> None:
    """Pinta uma forma com sombreado em 3-4 tons e contorno escuro nítido."""
    border: Mask = set()
    for x, y in mask:
        if any((x + ox, y + oy) not in mask for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            border.add((x, y))
    if border_thick >= 2:
        border2 = set(border)
        for x, y in mask:
            if (x, y) not in border and any((x + ox, y + oy) in border for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                border2.add((x, y))
        border = border2

    for x, y in mask:
        if (x, y) in border:
            _put(grid, x, y, outline)
        else:
            nx = (x - cx) / max(rx, 1.0)
            ny = (y - cy) / max(ry, 1.0)
            # Iluminação suave vinda de cima e ligeiramente da direita
            radial = max(0.0, 1.0 - 0.55 * (nx * nx + ny * ny))
            shade = 0.30 + 0.45 * radial + light_bias_x * nx + light_bias_y * ny
            col = _sample_ramp(ramp, shade, x, y, dither=dither)
            _put(grid, x, y, col)


def _add_outer_silhouette_outline(grid: list[list[RGBA]], outline: RGB = (20, 18, 22)) -> None:
    """Garante contorno externo escuro firme (1-2 px) destacando o retrato sobre o quarto escuro."""
    edge_px: list[tuple[int, int]] = []
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if grid[y][x][3] == 0:
                if (
                    grid[y - 1][x][3] == 255
                    or grid[y + 1][x][3] == 255
                    or grid[y][x - 1][3] == 255
                    or grid[y][x + 1][3] == 255
                ):
                    edge_px.append((x, y))
    for x, y in edge_px:
        # Mantém linha de baixo limpa (y=175 encosta na caixa de texto)
        if y < H - 1:
            _put(grid, x, y, outline)


def _draw_head_shape(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    jaw_taper: float = 0.14,
) -> Mask:
    """Forma de cabeça humana expressiva (mais larga nas maçãs, queixo suavemente afinado)."""
    m: Mask = set()
    for y in range(max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))):
        ny = (y - cy) / ry
        if abs(ny) > 1.0:
            continue
        # Abaixo do centro, o maxilar afina levemente até um queixo arredondado
        width_mod = 1.0 - jaw_taper * max(0.0, ny) ** 1.6
        if ny > 0.65:
            width_mod -= 0.08 * ((ny - 0.65) / 0.35) ** 2
        eff_rx = max(4.0, rx * width_mod)
        for x in range(max(0, int(cx - eff_rx - 2)), min(W, int(cx + eff_rx + 3))):
            # Leve rotação 3/4 para a direita (bochecha esquerda um tiquinho mais cheia)
            dx = (x - cx) / eff_rx
            if dx * dx + ny * ny <= 1.0:
                m.add((x, y))
    return m


def _draw_eye(
    grid: list[list[RGBA]],
    cx: int,
    cy: int,
    w_rad: int,
    h_rad: int,
    iris_col: RGB,
    iris_dark: RGB,
    outline: RGB,
    look_x: int = 2,
    look_y: int = 0,
    lid_droop: int = 0,
    happy_bottom: bool = False,
    skin_shadow: RGB = (140, 96, 72),
) -> None:
    """Olho pixel-art grande e expressivo olhando um pouco para a direita."""
    sclera = (246, 244, 238)
    sclera_sh = (204, 206, 214)

    # 1. Esclera (branco do olho)
    eye_px: Mask = set()
    for y in range(cy - h_rad + lid_droop, cy + h_rad + 1):
        ny = (y - cy) / max(1.0, float(h_rad))
        for x in range(cx - w_rad, cx + w_rad + 1):
            nx = (x - cx) / max(1.0, float(w_rad))
            if nx * nx + ny * ny <= 1.0:
                if happy_bottom and y > cy + h_rad - 2:
                    continue
                eye_px.add((x, y))
                col = sclera_sh if y <= cy - h_rad + lid_droop + 1 else sclera
                _put(grid, x, y, col)

    # 2. Íris + pupila deslocadas para a direita
    ix = cx + look_x
    iy = cy + look_y + (1 if lid_droop > 0 else 0)
    ir_x = max(2, w_rad - 2)
    ir_y = max(3, h_rad - 1)
    for y in range(iy - ir_y, iy + ir_y + 1):
        for x in range(ix - ir_x, ix + ir_x + 1):
            if (x, y) not in eye_px:
                continue
            d = ((x - ix) / max(1.0, float(ir_x))) ** 2 + ((y - iy) / max(1.0, float(ir_y))) ** 2
            if d <= 1.0:
                if d > 0.62:
                    _put(grid, x, y, iris_dark)
                elif ((x - ix) ** 2 + (y - iy) ** 2) <= 2.3:
                    _put(grid, x, y, (20, 18, 24))
                else:
                    _put(grid, x, y, iris_col)

    # 3. Brilho branco nítido (catchlight) para dar vida ao olhar
    gx = ix - 1
    gy = max(cy - h_rad + lid_droop + 1, iy - 2)
    if (gx, gy) in eye_px:
        _put(grid, gx, gy, (255, 255, 255))
    if (gx + 1, gy) in eye_px and w_rad >= 5:
        _put(grid, gx + 1, gy, (242, 248, 255))
    if (gx, gy + 1) in eye_px and h_rad >= 4:
        _put(grid, gx, gy + 1, (248, 252, 255))

    # 4. Pálpebra superior espessa (cílios) e linha inferior suave
    top_y = cy - h_rad + lid_droop
    for x in range(cx - w_rad - 1, cx + w_rad + 2):
        nx = (x - cx) / max(1.0, float(w_rad + 1))
        if abs(nx) <= 1.0:
            arc = int(round(top_y + (nx * nx) * 2.2))
            _put(grid, x, arc, outline)
            if abs(nx) < 0.78:
                _put(grid, x, arc - 1, outline)
    # Dobra sutil da pálpebra acima do olho
    for x in range(cx - w_rad + 1, cx + w_rad):
        nx = (x - cx) / max(1.0, float(w_rad))
        ey = int(round(top_y - 3 + (nx * nx) * 1.5))
        _put(grid, x, ey, skin_shadow)
    # Linha inferior suave (curvada para cima quando rindo)
    bot_y = cy + h_rad - (1 if happy_bottom else 0)
    for x in range(cx - w_rad + 1, cx + w_rad):
        nx = (x - cx) / max(1.0, float(w_rad))
        by = int(round(bot_y - (nx * nx) * (1.5 if not happy_bottom else -0.8)))
        _put(grid, x, by, skin_shadow)


def _draw_nose(
    grid: list[list[RGBA]],
    nx: int,
    ny: int,
    skin_hi: RGB,
    skin_sh: RGB,
    skin_deep: RGB,
    width: int = 4,
) -> None:
    """Nariz delicado apontando levemente para a direita (3/4)."""
    # Dorso iluminado do nariz
    for dy in range(-7, 1):
        _put(grid, nx, ny + dy, skin_hi)
    # Ponta + sombra abaixo das narinas
    for dx in range(-width + 1, width + 1):
        _put(grid, nx + dx, ny + 2, skin_sh)
    _put(grid, nx + width, ny, skin_sh)
    _put(grid, nx + width, ny + 1, skin_deep)
    _put(grid, nx - width + 1, ny + 1, skin_deep)
    _put(grid, nx + 1, ny + 1, skin_hi)
    _put(grid, nx + 2, ny, skin_hi)
    for dx in range(-width + 2, width):
        _put(grid, nx + dx, ny + 3, skin_deep)


# =============================================================================
# 1. EU.PNG — Jogador (moletom verde com capuz, cordões brancos, barba cheia)
# =============================================================================
def build_eu() -> list[list[RGBA]]:
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]

    outline = (20, 26, 18)
    hood_ramp = ((32, 50, 28), (52, 76, 44), (78, 108, 66), (108, 140, 92))
    hood_inner = ((18, 28, 16), (26, 40, 24), (38, 56, 34))
    skin_ramp = ((156, 102, 74), (196, 138, 104), (226, 172, 136), (246, 202, 168))
    beard_ramp = ((42, 26, 18), (64, 40, 28), (90, 58, 42), (114, 78, 58))
    hair_ramp = ((46, 28, 20), (72, 46, 34), (98, 66, 48))

    # 1. Parte externa traseira do capuz levantado (igual player/s_0.png)
    hood_outer = _mask_ellipse(64, 65, 43, 49) | _mask_ellipse(64, 96, 39, 26)
    _paint_mask(grid, hood_outer, hood_ramp, outline, 64, 60, 44, 50, dither=True, border_thick=2)

    # 2. Ombros e peito do moletom verde (estende até y=175 para encaixar atrás da caixa)
    torso = _mask_poly([
        (14, 175), (14, 144), (24, 126), (44, 114),
        (84, 114), (104, 126), (114, 144), (114, 175),
    ]) | _mask_ellipse(64, 134, 48, 24)
    _paint_mask(grid, torso, hood_ramp, outline, 64, 142, 50, 42, dither=True, border_thick=2)

    # Dobras sutis nos ombros do moletom
    _draw_quad_curve(grid, (32, 126), (34, 142), (30, 158), (36, 54, 32), thick=2)
    _draw_quad_curve(grid, (96, 126), (94, 142), (98, 158), (36, 54, 32), thick=2)

    # 3. Interior sombreado do capuz (em volta do rosto)
    hood_cavity = _mask_ellipse(65, 68, 34, 39)
    _paint_mask(grid, hood_cavity, hood_inner, outline, 65, 68, 34, 39, dither=False, border_thick=1)

    # 4. Gola dobrada do capuz no pescoço
    collar = _mask_ellipse(64, 116, 28, 12)
    _paint_mask(grid, collar, hood_ramp, outline, 64, 115, 28, 12, dither=True, border_thick=1)

    # 5. Pescoço curto
    neck = _mask_poly([(52, 98), (76, 98), (78, 116), (50, 116)])
    _paint_mask(grid, neck, skin_ramp[:3], outline, 64, 108, 16, 12, light_bias_y=0.35)

    # 6. Rosto (cabeça grande, virado levemente para a direita)
    head = _draw_head_shape(66, 69, 28, 35, jaw_taper=0.14)
    _paint_mask(grid, head, skin_ramp, outline, 66, 66, 28, 35, dither=False, border_thick=1)

    # Sombra do capuz na testa
    for x, y in head:
        if y < 48:
            t = (48 - y) / 14.0
            if t > 0.35:
                _put(grid, x, y, skin_ramp[1] if t < 0.75 else skin_ramp[0])

    # 7. Franja castanha curta saindo sob a borda do capuz
    hair_m: Mask = set()
    for bx, by, ex, ey, r in (
        (44, 46, 56, 38, 6.0),
        (54, 39, 72, 37, 6.5),
        (68, 38, 86, 44, 6.0),
        (52, 43, 56, 50, 3.2),
        (66, 41, 72, 49, 3.4),
        (79, 43, 86, 51, 3.2),
    ):
        hair_m |= _mask_capsule(bx, by, ex, ey, r)
    hair_m &= hood_cavity
    _paint_mask(grid, hair_m, hair_ramp, outline, 66, 40, 22, 10, dither=True)

    # 8. Barba cheia e bigode (marca registrada do personagem de player/s_0.png!)
    beard: Mask = set()
    for x, y in head:
        if y >= 76:
            # Sobe nas costeletas laterais e desce sob as maçãs do rosto
            cheek_cut = 82 - int(8 * ((abs(x - 68) / 26.0) ** 1.6))
            if y >= cheek_cut:
                beard.add((x, y))
    # Volume extra no queixo e bigode acima da boca
    beard |= _mask_ellipse(67, 94, 24, 14) & _mask_ellipse(66, 76, 30, 34)
    beard |= _mask_ellipse(68, 83, 13, 4.5)
    # Abertura pequena para a boca sorrindo tranquilo dentro da barba
    mouth_hole = _mask_ellipse(69, 89, 8.5, 3.2)
    beard -= mouth_hole
    _paint_mask(grid, beard, beard_ramp, outline, 67, 90, 26, 18, dither=True, border_thick=1)

    # Boca calma (meio sorriso relaxado dentro da barba)
    for x, y in mouth_hole:
        _put(grid, x, y, (178, 108, 88) if y >= 89 else (140, 78, 62))
    _draw_quad_curve(grid, (62, 88), (69, 90), (76, 87), (66, 36, 26), thick=1)

    # 9. Olhos tranquilos (meio relaxados, olhando um pouco para a direita) + sobrancelhas
    _draw_eye(grid, 55, 64, 5, 5, (92, 58, 38), (52, 30, 18), outline, look_x=2, lid_droop=2, skin_shadow=skin_ramp[0])
    _draw_eye(grid, 78, 64, 5, 5, (92, 58, 38), (52, 30, 18), outline, look_x=2, lid_droop=2, skin_shadow=skin_ramp[0])
    _draw_quad_curve(grid, (48, 55), (55, 53), (62, 55), beard_ramp[0], thick=2)
    _draw_quad_curve(grid, (72, 55), (79, 53), (86, 55), beard_ramp[0], thick=2)

    # Nariz
    _draw_nose(grid, 67, 74, skin_ramp[3], skin_ramp[1], skin_ramp[0], width=4)

    # 10. Borda grossa frontal do capuz emoldurando a cabeça + os 2 cordões brancos do moletom!
    hood_rim = (_mask_ellipse(64, 66, 42, 48) - _mask_ellipse(65, 68, 33, 38))
    hood_rim = {(x, y) for x, y in hood_rim if y <= 116}
    _paint_mask(grid, hood_rim, hood_ramp, outline, 64, 62, 42, 48, dither=True, border_thick=1)

    # Dois cordões creme/brancos descendo no peito (iguais aos de player/s_0.png!)
    for sx, bot_y in ((52, 152), (76, 156)):
        for y in range(118, bot_y):
            _put(grid, sx - 1, y, outline)
            _put(grid, sx, y, (238, 236, 224))
            _put(grid, sx + 1, y, (186, 186, 174))
            _put(grid, sx + 2, y, outline)
        # Ponteira plástica no fim do cordão
        for y in range(bot_y, bot_y + 4):
            _put(grid, sx - 1, y, outline)
            _put(grid, sx, y, (140, 142, 134))
            _put(grid, sx + 1, y, (98, 102, 96))
            _put(grid, sx + 2, y, outline)
        _put(grid, sx, bot_y + 4, outline)
        _put(grid, sx + 1, bot_y + 4, outline)

    _add_outer_silhouette_outline(grid, outline)
    return grid


# =============================================================================
# 2. MOTOBOY.PNG — Biel (capacete aberto com viseira levantada, jaqueta laranja)
# =============================================================================
def build_motoboy() -> list[list[RGBA]]:
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]

    outline = (22, 18, 24)
    helmet_ramp = ((30, 34, 46), (48, 56, 74), (74, 86, 110), (110, 126, 154))
    pad_ramp = ((28, 28, 34), (44, 46, 54), (66, 68, 78))
    orange_ramp = ((132, 44, 12), (188, 76, 18), (236, 112, 28), (254, 156, 62))
    skin_ramp = ((116, 66, 40), (154, 96, 62), (190, 126, 86), (220, 158, 116))
    hair_col = (34, 24, 20)

    # 1. Jaqueta laranja de motoboy com ombros largos e reforço escuro
    torso = _mask_poly([
        (12, 175), (12, 142), (24, 122), (44, 112),
        (84, 112), (104, 122), (116, 142), (116, 175),
    ]) | _mask_ellipse(64, 134, 50, 24)
    _paint_mask(grid, torso, orange_ramp, outline, 64, 142, 52, 42, dither=False, border_thick=2)

    # Patches pretos/grafite nos ombros + faixa refletiva prata no peito
    sh_l = _mask_poly([(16, 140), (26, 124), (44, 116), (38, 136)]) & torso
    sh_r = _mask_poly([(112, 140), (102, 124), (84, 116), (90, 136)]) & torso
    _paint_mask(grid, sh_l, pad_ramp, outline, 30, 128, 16, 14)
    _paint_mask(grid, sh_r, pad_ramp, outline, 98, 128, 16, 14)

    # Faixa refletiva cinza-prata atravessando o peito (y=138..144)
    for y in range(138, 145):
        for x in range(16, 112):
            if (x, y) in torso:
                if y in (138, 144):
                    _put(grid, x, y, outline)
                else:
                    col = (224, 232, 240) if y in (140, 141) else (168, 178, 190)
                    _put(grid, x, y, col)

    # Zíper central preto
    for y in range(122, 175):
        _put(grid, 64, y, outline)
        _put(grid, 65, y, (88, 94, 106) if y % 3 == 0 else (42, 46, 56))
        _put(grid, 66, y, outline)

    # Gola alta escura da jaqueta
    collar = _mask_poly([(43, 112), (85, 112), (82, 127), (46, 127)])
    _paint_mask(grid, collar, pad_ramp, outline, 64, 120, 22, 10)

    # 2. Pescoço
    neck = _mask_poly([(52, 96), (76, 96), (78, 117), (50, 117)])
    _paint_mask(grid, neck, skin_ramp[:3], outline, 64, 108, 15, 12, light_bias_y=0.30)

    # 3. Parte traseira e casco principal do capacete aberto (y=10..98)
    helmet_shell = _mask_ellipse(64, 54, 42, 43) | _mask_poly([(24, 56), (104, 56), (98, 94), (30, 94)])
    _paint_mask(grid, helmet_shell, helmet_ramp, outline, 64, 46, 42, 42, dither=False, border_thick=2)

    # Faixa laranja esportiva no alto do capacete
    for y in range(12, 34):
        for x in range(58, 72):
            if (x, y) in helmet_shell:
                if x in (58, 71):
                    _put(grid, x, y, outline)
                else:
                    _put(grid, x, y, orange_ramp[3] if x >= 64 else orange_ramp[2])

    # Reflexos brilhantes brancos no casco do capacete (sensação de plástico liso)
    _draw_quad_curve(grid, (36, 28), (44, 19), (54, 17), (234, 242, 252), thick=2)
    _draw_quad_curve(grid, (78, 19), (86, 23), (90, 30), (196, 212, 232), thick=2)

    # 4. Abertura interna acolchoada do capacete (em volta das bochechas)
    inner_pad = _mask_ellipse(66, 68, 33, 32)
    _paint_mask(grid, inner_pad, pad_ramp, outline, 66, 68, 33, 32, border_thick=1)

    # 5. Rosto do Biel (alegre, expressivo, olhando para a direita)
    head = _draw_head_shape(66, 70, 27, 34, jaw_taper=0.18)
    _paint_mask(grid, head, skin_ramp, outline, 66, 68, 27, 34, border_thick=1)

    # Alça preta do capacete passando sob o queixo
    _draw_quad_curve(grid, (42, 86), (50, 102), (66, 105), outline, thick=3)
    _draw_quad_curve(grid, (66, 105), (82, 102), (89, 86), outline, thick=3)
    _draw_quad_curve(grid, (43, 86), (51, 101), (66, 104), (58, 62, 72), thick=1)
    _draw_quad_curve(grid, (66, 104), (81, 101), (88, 86), (58, 62, 72), thick=1)

    # Cabelinho preto curto saindo logo abaixo da borda do capacete na testa
    hair_strip = _mask_capsule(44, 48, 86, 48, 4.5) & head
    for x, y in hair_strip:
        _put(grid, x, y, hair_col if (x + y) % 3 else (56, 40, 34))

    # Olhos vivos e simpáticos + sobrancelha direita levemente erguida (papo animado!)
    _draw_eye(grid, 55, 65, 5, 5, (72, 44, 28), (38, 22, 14), outline, look_x=2, happy_bottom=True, skin_shadow=skin_ramp[0])
    _draw_eye(grid, 78, 65, 5, 5, (72, 44, 28), (38, 22, 14), outline, look_x=2, happy_bottom=True, skin_shadow=skin_ramp[0])
    _draw_quad_curve(grid, (48, 56), (55, 54), (62, 56), hair_col, thick=2)
    _draw_quad_curve(grid, (72, 55), (79, 52), (86, 55), hair_col, thick=2)

    # Nariz
    _draw_nose(grid, 67, 74, skin_ramp[3], skin_ramp[1], skin_ramp[0], width=4)

    # Sorriso confiante e simpático (com brilho branco dos dentes)
    smile_in = _mask_poly([(58, 84), (77, 83), (75, 89), (68, 91), (60, 89)])
    for x, y in smile_in:
        _put(grid, x, y, (246, 244, 238) if y <= 87 else (154, 72, 62))
    _draw_quad_curve(grid, (57, 84), (67, 86), (78, 82), outline, thick=1)
    _draw_quad_curve(grid, (58, 85), (68, 92), (77, 83), outline, thick=1)

    # Cavanhaque curto e estiloso no queixo
    goatee = _mask_ellipse(67, 97, 8.5, 4.0) & head
    for x, y in goatee:
        _put(grid, x, y, hair_col if (x + y) % 2 else (58, 40, 32))

    # 6. Abas laterais do capacete aberto abraçando as bochechas (desenhadas por cima das bordas do rosto)
    cheek_l = _mask_poly([(24, 52), (38, 52), (43, 86), (31, 90), (24, 76)])
    cheek_r = _mask_poly([(92, 52), (104, 52), (102, 76), (95, 88), (88, 84)])
    _paint_mask(grid, cheek_l, helmet_ramp, outline, 32, 68, 14, 22)
    _paint_mask(grid, cheek_r, helmet_ramp, outline, 96, 68, 12, 20)

    # 7. VISEIRA LEVANTADA sobre a testa do capacete (vidro azulado translúcido + pivôs laterais)
    visor_mask = _mask_poly([
        (25, 42), (32, 24), (50, 19), (78, 19), (96, 24), (103, 42),
        (96, 46), (64, 42), (32, 46),
    ])
    visor_border = {
        (x, y) for x, y in visor_mask
        if any((x + ox, y + oy) not in visor_mask for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    }
    for x, y in visor_mask:
        if (x, y) in visor_border:
            _put(grid, x, y, outline)
        else:
            # Reflexos diagonais de vidro na viseira levantada
            diag = (x - y)
            if 10 <= diag <= 16 or 38 <= diag <= 42:
                _put_glass(grid, x, y, (236, 248, 255), GLASS_ALPHA_RIM)
            else:
                _put_glass(grid, x, y, (118, 194, 232), GLASS_ALPHA_SOFT)

    # Parafusos/pivôs da viseira nas laterais do capacete
    for px_c, py_c in ((28, 50), (100, 50)):
        _paint_mask(grid, _mask_ellipse(px_c, py_c, 4.5, 4.5), ((72, 78, 90), (126, 134, 148), (188, 196, 208)), outline, px_c, py_c, 4.5, 4.5)

    _add_outer_silhouette_outline(grid, outline)
    return grid


# =============================================================================
# 3. VIZINHA.PNG — Dona Marta (~70 anos, simpática e esperta, fuma pra dor nas costas)
# =============================================================================
def build_vizinha() -> list[list[RGBA]]:
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]

    outline = (30, 22, 34)
    hair_ramp = ((94, 92, 108), (138, 138, 152), (186, 186, 198), (228, 228, 236))
    skin_ramp = ((146, 98, 76), (182, 132, 106), (214, 166, 138), (236, 196, 170))
    purple_ramp = ((66, 38, 86), (96, 58, 122), (130, 84, 156), (162, 118, 186))
    blouse_ramp = ((176, 164, 144), (212, 202, 180), (238, 230, 210))
    frame_col = (56, 34, 24)
    frame_hi = (128, 84, 52)

    # 1. Coque grisalho meio desfeito no alto da cabeça (assimétrico, com mechinhas soltas!)
    bun = (
        _mask_ellipse(60, 22, 22, 13)
        | _mask_ellipse(70, 24, 16, 11)
        | _mask_capsule(40, 20, 32, 27, 3.0)
        | _mask_capsule(80, 18, 90, 24, 2.8)
    )
    _paint_mask(grid, bun, hair_ramp, outline, 62, 20, 24, 14, dither=True, border_thick=2)
    # Grampo/elástico roxo segurando o coque
    _draw_quad_curve(grid, (44, 30), (62, 27), (80, 31), purple_ramp[1], thick=3)
    _draw_quad_curve(grid, (44, 30), (62, 27), (80, 31), purple_ramp[3], thick=1)
    # Palitinho de madeira / grampo atravessando o coque
    _draw_line(grid, 43, 14, 83, 28, (112, 68, 36), thick=2)
    _draw_line(grid, 43, 13, 83, 27, (164, 108, 62), thick=1)

    # 2. Cardigã roxo gasto (com textura de tricô) sobre blusinha creme
    torso = _mask_poly([
        (16, 175), (16, 146), (26, 128), (46, 116),
        (82, 116), (102, 128), (112, 146), (112, 175),
    ]) | _mask_ellipse(64, 138, 45, 22)
    _paint_mask(grid, torso, purple_ramp, outline, 64, 142, 48, 40, dither=True, border_thick=2)

    # Abertura em V da blusa creme por baixo do cardigã
    blouse_v = _mask_poly([(46, 116), (82, 116), (72, 154), (56, 154)]) & torso
    _paint_mask(grid, blouse_v, blouse_ramp, outline, 64, 132, 18, 22)

    # Lapelas/borda canelada do cardigã + 2 botõezinhos gastos
    _draw_line(grid, 46, 117, 56, 155, purple_ramp[0], thick=2)
    _draw_line(grid, 82, 117, 72, 155, purple_ramp[0], thick=2)
    _draw_line(grid, 48, 118, 58, 155, purple_ramp[3], thick=1)
    _draw_line(grid, 80, 118, 70, 155, purple_ramp[3], thick=1)
    for by in (158, 168):
        _paint_mask(grid, _mask_ellipse(64, by, 3.0, 3.0), ((166, 152, 136), (224, 214, 198), (248, 244, 234)), outline, 64, by, 3, 3)

    # 3. Pescoço (com ruguinha suave de idade e colarzinho simples)
    neck = _mask_poly([(54, 100), (74, 100), (76, 122), (52, 122)])
    _paint_mask(grid, neck, skin_ramp[:3], outline, 64, 110, 14, 12, light_bias_y=0.30)
    _draw_quad_curve(grid, (56, 112), (64, 115), (72, 112), skin_ramp[0], thick=1)
    # Colarzinho delicado de bolinhas claras
    for bx, by in ((52, 120), (56, 123), (60, 125), (64, 126), (68, 125), (72, 123), (76, 120)):
        _put(grid, bx, by, (242, 236, 220))
        _put(grid, bx, by + 1, (162, 150, 136))

    # 4. Cabelo traseiro volumoso ao redor das têmporas
    hair_back = _mask_ellipse(64, 62, 36, 36)
    _paint_mask(grid, hair_back, hair_ramp, outline, 64, 56, 36, 36, dither=True, border_thick=2)

    # 5. Rosto da Dona Marta (~70 anos, bochechas fofas e simpáticas)
    head = _draw_head_shape(66, 71, 28, 34, jaw_taper=0.10) | _mask_ellipse(51, 83, 12, 10) | _mask_ellipse(82, 83, 12, 10)
    _paint_mask(grid, head, skin_ramp, outline, 66, 68, 29, 34, border_thick=1)

    # Blush rosado suave nas bochechas
    for cx_b, cy_b in ((49, 82), (83, 82)):
        for x, y in _mask_ellipse(cx_b, cy_b, 7.0, 4.0):
            if (x, y) in head and (x + y) % 2 == 0:
                _put(grid, x, y, (218, 146, 134))

    # 6. Cabelo grisalho frontal repartido com ondas suaves e mechas soltas
    hair_front = (
        _mask_ellipse(52, 42, 22, 13)
        | _mask_ellipse(78, 43, 18, 12)
        | _mask_capsule(39, 48, 39, 63, 4.5)
        | _mask_capsule(92, 48, 93, 66, 4.8)
        | _mask_capsule(92, 66, 97, 76, 2.0)   # mechinha solta na direita
    )
    _paint_mask(grid, hair_front, hair_ramp, outline, 64, 42, 32, 18, dither=True, border_thick=1)
    # Riscas prateadas no cabelo
    _draw_quad_curve(grid, (42, 40), (54, 34), (66, 36), hair_ramp[3], thick=1)
    _draw_quad_curve(grid, (68, 37), (79, 36), (88, 43), hair_ramp[3], thick=1)

    # 7. CIGARRINHO APAGADO ATRÁS DA ORELHA ESQUERDA (nítido e sem ser coberto pelo cabelo!)
    joint_body = _mask_poly([(21, 58), (26, 54), (40, 72), (35, 76)])
    _paint_mask(grid, joint_body, ((194, 186, 168), (228, 222, 206), (248, 244, 232)), outline, 30, 64, 10, 12)
    # Pontinha torcida do baseado apagado (topo esquerdo) e piteira bege na base
    _draw_line(grid, 22, 55, 18, 51, outline, thick=2)
    _draw_line(grid, 21, 55, 18, 52, (218, 210, 190), thick=1)
    for x, y in _mask_poly([(33, 70), (37, 67), (40, 72), (36, 75)]):
        _put(grid, x, y, (192, 166, 128))

    # Orelha esquerda na frente da base do cigarrinho (segurando-o!) + brinquinho de pérola
    ear_l = _mask_ellipse(38, 74, 5.5, 9.0)
    _paint_mask(grid, ear_l, skin_ramp, outline, 38, 74, 5.5, 9.0)
    _draw_quad_curve(grid, (37, 71), (39, 74), (37, 78), skin_ramp[0], thick=1)
    _put(grid, 38, 83, (248, 246, 238))
    _put(grid, 39, 83, (210, 206, 198))

    # 8. Rugas de idade e de quem ri muito (testa, pés de galinha e bigode chinês)
    _draw_quad_curve(grid, (54, 49), (66, 48), (78, 49), skin_ramp[1], thick=1)
    _draw_quad_curve(grid, (57, 52), (66, 51), (75, 52), skin_ramp[1], thick=1)

    # 9. Olhos espertos e brilhantes ESPIANDO POR CIMA DOS ÓCULOS!
    _draw_eye(grid, 55, 65, 5, 4, (78, 98, 66), (42, 56, 36), outline, look_x=2, happy_bottom=True, skin_shadow=skin_ramp[0])
    _draw_eye(grid, 78, 65, 5, 4, (78, 98, 66), (42, 56, 36), outline, look_x=2, happy_bottom=True, skin_shadow=skin_ramp[0])
    # Sobrancelhas grisalhas simpáticas e expressivas (levemente erguidas de quem saca tudo!)
    _draw_quad_curve(grid, (48, 57), (55, 54), (62, 56), hair_ramp[0], thick=2)
    _draw_quad_curve(grid, (72, 56), (79, 53), (86, 56), hair_ramp[0], thick=2)

    # Pés de galinha (rugas de riso nos cantos externos dos olhos)
    _draw_line(grid, 47, 65, 43, 63, skin_ramp[0], thick=1)
    _draw_line(grid, 47, 68, 43, 69, skin_ramp[0], thick=1)
    _draw_line(grid, 86, 65, 90, 63, skin_ramp[0], thick=1)
    _draw_line(grid, 86, 68, 90, 69, skin_ramp[0], thick=1)

    # Nariz desenhado antes da ponte dos óculos (os óculos apoiam na ponta dele!)
    _draw_nose(grid, 67, 78, skin_ramp[3], skin_ramp[1], skin_ramp[0], width=4)

    # 10. ÓCULOS NA PONTA DO NARIZ (baixos, em y=72..83, deixando o olhar esperto aparecer por cima!)
    for lx, ly in ((55, 77), (78, 77)):
        lens = _mask_ellipse(lx, ly, 9.5, 5.5)
        for x, y in lens:
            if y < ly - 4:
                continue
            _put_glass(grid, x, y, (218, 238, 248), GLASS_ALPHA_SOFT)
        # Reflexo diagonal discreto na lente
        _draw_line(grid, lx - 5, ly - 2, lx - 2, ly + 2, (246, 252, 255), thick=1)
        # Aro fino tartaruga/dourado escuro (mais baixo no nariz)
        for x, y in lens:
            if any((x + ox, y + oy) not in lens for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                _put(grid, x, y, frame_hi if y < ly else frame_col)
    # Ponte dos óculos apoiada no nariz + hastes indo para as orelhas
    _draw_line(grid, 64, 75, 69, 75, frame_col, thick=2)
    _draw_line(grid, 39, 72, 46, 75, frame_col, thick=1)
    _draw_line(grid, 87, 75, 93, 72, frame_col, thick=1)

    # 11. Sorriso simpático e sabichão + ruguinhas de sorriso (bigode chinês)
    _draw_quad_curve(grid, (53, 84), (50, 91), (53, 96), skin_ramp[1], thick=1)
    _draw_quad_curve(grid, (81, 84), (84, 91), (81, 96), skin_ramp[1], thick=1)
    _draw_quad_curve(grid, (57, 90), (68, 95), (78, 88), outline, thick=2)
    _draw_quad_curve(grid, (59, 91), (68, 94), (76, 89), (192, 114, 108), thick=1)
    # Covinha pequena no queixo
    _draw_quad_curve(grid, (64, 99), (67, 100), (70, 99), skin_ramp[1], thick=1)

    _add_outer_silhouette_outline(grid, outline)
    return grid


# =============================================================================
# 4. COMPRADOR.PNG — Boné, camiseta azul, sorriso meio sem graça
# =============================================================================
def build_comprador() -> list[list[RGBA]]:
    grid: list[list[RGBA]] = [[(0, 0, 0, 0) for _ in range(W)] for _ in range(H)]

    outline = (20, 22, 32)
    blue_ramp = ((30, 64, 118), (48, 96, 166), (76, 134, 206), (118, 172, 232))
    cap_ramp = ((44, 48, 58), (68, 74, 88), (98, 106, 122), (132, 140, 156))
    brim_ramp = ((34, 38, 46), (54, 60, 72), (78, 86, 102))
    skin_ramp = ((150, 104, 82), (188, 140, 114), (220, 174, 146), (242, 204, 178))
    hair_ramp = ((44, 32, 24), (72, 52, 38), (98, 72, 54))

    # 1. Camiseta azul casual (ombros levemente encolhidos/tímidos até y=175)
    torso = _mask_poly([
        (16, 175), (16, 146), (26, 128), (48, 118),
        (80, 118), (102, 128), (112, 146), (112, 175),
    ]) | _mask_ellipse(64, 140, 46, 22)
    _paint_mask(grid, torso, blue_ramp, outline, 64, 144, 48, 40, dither=False, border_thick=2)

    # Detalhe simples na camiseta (duas faixas finas casuais acima da caixa de diálogo)
    for y in (136, 137, 141, 142):
        for x in range(22, 106):
            if (x, y) in torso and (x, y - 1) in torso:
                _put(grid, x, y, (176, 206, 240) if y in (136, 141) else (126, 168, 222))

    # 2. Pescoço + gola careca da camiseta azul
    neck = _mask_poly([(52, 98), (76, 98), (79, 126), (49, 126)])
    _paint_mask(grid, neck, skin_ramp[:3], outline, 64, 110, 15, 14, light_bias_y=0.32)

    collar = (_mask_ellipse(64, 122, 21, 11) - _mask_ellipse(64, 118, 15, 8)) & torso
    _paint_mask(grid, collar, blue_ramp, outline, 64, 122, 22, 10)

    # 3. Orelhas (a esquerda mais visível porque olha um pouco para a direita)
    ear_l = _mask_ellipse(36, 73, 5.5, 9.0)
    ear_r = _mask_ellipse(93, 73, 4.5, 8.0)
    _paint_mask(grid, ear_l, skin_ramp, outline, 36, 73, 5.5, 9.0)
    _paint_mask(grid, ear_r, skin_ramp[:3], outline, 93, 73, 4.5, 8.0)
    _draw_quad_curve(grid, (35, 70), (37, 74), (35, 77), skin_ramp[0], thick=1)

    # 4. Rosto (limpo, sem barba, expressão meio sem graça)
    head = _draw_head_shape(65, 71, 27, 34, jaw_taper=0.16)
    _paint_mask(grid, head, skin_ramp, outline, 65, 68, 27, 34, border_thick=1)

    # Rubor leve nas bochechas (um pouco encabulado na porta)
    for cx_b, cy_b in ((49, 80), (83, 80)):
        for x, y in _mask_ellipse(cx_b, cy_b, 6.0, 3.0):
            if (x, y) in head and (x + y) % 2 == 0:
                _put(grid, x, y, (218, 152, 138))

    # 5. Cabelo bagunçadinho saindo pelos lados do boné
    side_hair = (
        _mask_capsule(37, 50, 37, 65, 4.2)
        | _mask_capsule(91, 50, 91, 64, 3.6)
        | _mask_capsule(40, 48, 52, 52, 3.2)
    )
    _paint_mask(grid, side_hair, hair_ramp, outline, 64, 54, 30, 12)

    # Sombra da aba do boné sobre a testa
    for x, y in head:
        if y < 52:
            _put(grid, x, y, skin_ramp[1] if y >= 47 else skin_ramp[0])

    # 6. Olhos meio sem graça olhando de lado para a direita + sobrancelhas levemente erguidas no meio
    _draw_eye(grid, 54, 66, 5, 5, (74, 86, 108), (38, 46, 62), outline, look_x=2, skin_shadow=skin_ramp[0])
    _draw_eye(grid, 77, 66, 5, 5, (74, 86, 108), (38, 46, 62), outline, look_x=2, skin_shadow=skin_ramp[0])
    # Sobrancelhas em ângulo tímido/sem graça (pontas internas levantadas)
    _draw_quad_curve(grid, (47, 58), (54, 56), (61, 54), hair_ramp[0], thick=2)
    _draw_quad_curve(grid, (72, 54), (79, 56), (86, 58), hair_ramp[0], thick=2)

    # Nariz
    _draw_nose(grid, 66, 75, skin_ramp[3], skin_ramp[1], skin_ramp[0], width=4)

    # Sorriso meio sem graça (tortinho, fechado, um canto subindo timidamente)
    _draw_quad_curve(grid, (57, 89), (67, 90), (77, 86), outline, thick=2)
    # Risquinho de canto da boca puxado
    _draw_line(grid, 77, 84, 79, 88, skin_ramp[0], thick=1)
    _draw_line(grid, 56, 87, 56, 90, skin_ramp[1], thick=1)

    # 7. BONÉ (copa arredondada + costura + aba curvada projetada para a frente/direita!)
    cap_crown = _mask_ellipse(63, 39, 32, 24)
    cap_crown = {(x, y) for x, y in cap_crown if y <= 49}
    _paint_mask(grid, cap_crown, cap_ramp, outline, 63, 34, 32, 24, dither=True, border_thick=2)

    # Botãozinho no topo do boné + costuras dos gomos
    _paint_mask(grid, _mask_ellipse(63, 15, 3.5, 2.5), cap_ramp, outline, 63, 15, 3.5, 2.5)
    _draw_quad_curve(grid, (63, 17), (53, 28), (48, 43), cap_ramp[0], thick=1)
    _draw_quad_curve(grid, (63, 17), (76, 28), (82, 43), cap_ramp[0], thick=1)

    # Detalhe de faixa azul-clara na frente do boné (combina com a camiseta)
    for y in range(36, 42):
        for x in range(56, 76):
            if (x, y) in cap_crown:
                _put(grid, x, y, blue_ramp[2] if y in (37, 38) else blue_ramp[1])

    # Aba do boné apontando levemente para a direita (silhueta inconfundível!)
    brim = _mask_poly([
        (34, 46), (50, 41), (78, 40), (105, 45),
        (108, 49), (94, 52), (66, 48), (36, 51),
    ])
    _paint_mask(grid, brim, brim_ramp, outline, 72, 45, 38, 8, border_thick=1)
    _draw_quad_curve(grid, (38, 48), (70, 45), (104, 48), cap_ramp[3], thick=1)

    _add_outer_silhouette_outline(grid, outline)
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
    builders = (
        ("eu", build_eu),
        ("motoboy", build_motoboy),
        ("vizinha", build_vizinha),
        ("comprador", build_comprador),
    )
    saved: list[Path] = []
    for name, fn in builders:
        grid = fn()
        surf = _grid_to_surface(grid)
        out_path = OUT_DIR / f"{name}.png"
        pygame.image.save(surf, str(out_path))
        print(out_path)
        saved.append(out_path)
    return saved


if __name__ == "__main__":
    generate_all()
