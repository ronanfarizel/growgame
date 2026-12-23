"""Cenário gerado por código (reserva da arte PNG): quarto, móveis, vaso, timer, lâmpada, luz e ícones."""
from __future__ import annotations

import math
import random

import pygame

from game.config import (TILE_W as _TW, TILE_H as _TH, WALL_H as _WH, ROOM_COLS, ROOM_ROWS, ART_SCALE, ASSETS,
                         WINDOW_PIECE, POSTER_PIECE, DESK_POS)
from game.pixel import ramp, pick, shade, finish, seed_of

C = pygame.Color
# Desenhado em 1x (tile 64x32) e ampliado ART_SCALE vezes (pixel grande, nítido).
TILE_W, TILE_H, WALL_H = _TW // ART_SCALE, _TH // ART_SCALE, _WH // ART_SCALE
HW, HH = TILE_W // 2, TILE_H // 2


def _up(s: pygame.Surface) -> pygame.Surface:
    return pygame.transform.scale_by(s, ART_SCALE) if ART_SCALE > 1 else s


WORLD_PNG = ASSETS / "png" / "world"
# Arte de piso e parede (tools/piso_parede.py): um pedaço por posição ao longo de cada parede,
# do canto para fora. Mofo e janela em cima do cultivo, tomada atrás do ventilador.
WALL_PIECES_R = ["extra_1", "mancha_c", "janela", "rachadura", "mancha_b", "lisa"]       # c = 0..5
# Janela grande (2 pedaços, dia e noite) no lugar de WINDOW_PIECE e do seguinte, se a arte existir
BIG_WINDOW = "janela_grande_{}_{}"
WALL_PIECES_L = ["mancha_a", "extra_3", "poster", "extra_4", "lisa", "tomada"]           # r = 0..5
DOOR_PIECE = 3                # pedaço da parede da esquerda com a porta (quadros porta_0..3), se a arte existir
DOOR_FRAMES = 4
FLOOR_BASE = ["taco_a", "taco_b", "taco_c"] * 3 + ["taco_d"]   # o D (tábuas escuras) mais raro
FLOOR_SPECIAL = {(3, 1): "mancha", (5, 2): "queimado", (1, 5): "solto"}   # o sol de verdade vem da janela (código)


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

FLOOR_A = ramp("#3b2414", "#5a3820", "#7a4f2d", "#94653a", "#ad7d4c", "#c49562")   # taco
WALL_R = ramp("#25302a", "#334136", "#425444", "#536853", "#667c63", "#7b9177")   # papel de parede
WALL_L = ramp("#2d3a32", "#3c4c40", "#4d6050", "#5f7561", "#738a72", "#8aa186")
CLOTH = ramp("#4a1f1f", "#6e2c28", "#8f3d33", "#ad5443", "#c76f58")             # cortina
CLOTH_B = ramp("#1f2a44", "#2c3c63", "#3f5488", "#5a72a8")                      # camiseta
GLASS = ramp("#0e1424", "#1a2540", "#2a3a5e", "#40567e", "#6a82a6")
RUG = ramp("#3a1d2e", "#5c2c44", "#7e3f58", "#a0596c", "#c98a7c")
POSTER = ramp("#1c1230", "#2c1c48", "#43295f", "#5e3a78")
LEAF = ramp("#16341a", "#24552a", "#357a35", "#4f9e3e", "#7cc85a")
BEIGE = ramp("#5e5543", "#7d735b", "#9e9475", "#bdb392", "#d6ceb0", "#e9e3cb")    # plástico do PC
FABRIC = ramp("#20283a", "#2e3a55", "#405074", "#5a6c94")
SHEET = ramp("#7c7a74", "#a19e96", "#c4c0b6", "#e0ddd4")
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


# ---------------------------------------------------------------- piso e paredes do quarto
def floor_tile(variant: int = 0) -> pygame.Surface:
    """Piso de taco: 4 réguas por tile ao longo de c, emendas desencontradas, veio e desgaste."""
    rnd = random.Random(seed_of("taco", variant))
    s = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
    offs = [rnd.random() for _ in range(4)]
    tone = [rnd.uniform(-0.07, 0.07) for _ in range(4)]
    for y in range(TILE_H):
        for x in range(TILE_W):
            a = (x + 0.5 - HW) / HW
            b = (y + 0.5) / HH
            gc, gr = (a + b) / 2, (b - a) / 2
            if not (0 <= gc < 1 and 0 <= gr < 1):
                continue
            k = min(3, int(gr * 4))
            fr = gr * 4 - k
            if fr < 0.1:
                s.set_at((x, y), FLOOR_A[0])
                continue
            if abs(((gc + offs[k]) % 1.0) - 0.5) < 0.025:
                s.set_at((x, y), FLOOR_A[1])
                continue
            grain = math.sin(gc * 38 + k * 2.1 + math.sin(gc * 9 + k) * 1.5) * 0.05
            v = 0.55 + tone[k] + grain + (0.1 if fr < 0.25 else 0) - (0.06 if fr > 0.85 else 0)
            s.set_at((x, y), pick(FLOOR_A, v, x, y))
    for _ in range(rnd.randint(0, 2)):          # risco de desgaste
        x, y = rnd.randint(20, 44), rnd.randint(10, 22)
        if s.get_at((x, y)).a:
            s.set_at((x, y), FLOOR_A[4])
    return s


def _wall_color(r, along: int, h: int, x: int, y: int, rnd) -> pygame.Color:
    """Papel de parede listrado e gasto, rodapé de madeira, sanca em cima."""
    if h <= 7:                                  # rodapé de madeira
        return pick(WOOD, 0.75 if h == 7 else 0.42, x, y)
    if h >= WALL_H - 4:
        return pick(r, 0.95 if h == WALL_H - 4 else 0.7, x, y)
    stripe = along % 12
    val = 0.5 + 0.12 * (h / WALL_H) + rnd.uniform(-0.03, 0.03)
    if stripe in (0, 1):
        val -= 0.12
    elif stripe == 6 and h % 10 in (3, 4):      # florzinha do papel
        val += 0.18
    if h < 26:                                  # encardido perto do chão
        val -= (26 - h) / 26 * 0.22
    stain = math.sin(along * 0.13) * math.sin(h * 0.09 + along * 0.02)
    if stain > 0.8:                             # mancha de umidade
        val -= 0.1
    return pick(r, val, x, y)


def _decal_right(along: int, h: int, x: int, y: int):
    """Janela com cortina na parede da direita."""
    a0 = WINDOW_PIECE * HW + 3
    a1 = a0 + HW - 6
    if not (a0 <= along < a1 and 62 <= h < 132):
        return None
    if along in (a0, a1 - 1) or h in (62, 131):
        return WOOD[1]
    if along in (a0 + 1, a1 - 2) or h in (63, 130):
        return WOOD[4]
    if h < 66:                                  # peitoril
        return pick(WOOD, 0.6, x, y)
    curtain = 7
    if along < a0 + 2 + curtain or along >= a1 - 2 - curtain:
        fold = (along % 3 == 0)
        return pick(CLOTH, 0.45 if fold else 0.7 + 0.1 * (h / 132), x, y)
    if along == (a0 + a1) // 2 or h == 98:      # caixilho
        return WOOD[3]
    val = 0.3 + 0.5 * ((h - 66) / 66) + (0.25 if (along + h) % 9 == 0 else 0)
    return pick(GLASS, val, x, y)


def _decal_left(along: int, h: int, x: int, y: int):
    """Pôster de folha na parede da esquerda e tomada perto da escrivaninha."""
    a0 = POSTER_PIECE * HW + 6
    a1 = a0 + HW - 12
    if a0 <= along < a1 and 70 <= h < 128:
        if along in (a0, a1 - 1) or h in (70, 127):
            return PAPER[1]
        cx, cy = (a0 + a1) / 2, 98
        dx, dy = along - cx, h - cy
        ang = math.atan2(dy, dx)
        dist = math.hypot(dx, dy * 0.8)
        lobes = abs(math.cos(ang * 3.5))     # 7 folíolos
        if dy > -24 and dist < 4 + 16 * lobes ** 3 and dy < 22:
            return pick(LEAF, 0.45 + 0.4 * (1 - dist / 22), x, y)
        if abs(dx) < 1 and -22 < dy < -8:
            return LEAF[1]
        return pick(POSTER, 0.35 + 0.4 * ((h - 70) / 58), x, y)
    t0 = (DESK_POS[1]) * HW + 22                # tomada
    if t0 <= along < t0 + 5 and 34 <= h < 41:
        return PAPER[4] if not (along == t0 + 2 and h in (36, 38)) else METAL[0]
    return None


def _floor_decor(s, ox, oy) -> None:
    """Tapete no meio do quarto e uma camiseta largada no chão."""
    P = lambda c, r: (ox + (c - r) * HW, oy + (c + r) * HH)  # noqa: E731
    pygame.draw.polygon(s, RUG[1], [P(2.7, 2.9), P(4.7, 2.9), P(4.7, 4.5), P(2.7, 4.5)])
    pygame.draw.polygon(s, RUG[3], [P(2.85, 3.05), P(4.55, 3.05), P(4.55, 4.35), P(2.85, 4.35)])
    pygame.draw.polygon(s, RUG[2], [P(3.15, 3.3), P(4.25, 3.3), P(4.25, 4.1), P(3.15, 4.1)])
    pygame.draw.polygon(s, RUG[4], [P(3.5, 3.55), P(3.9, 3.55), P(3.9, 3.85), P(3.5, 3.85)])
    for i in range(0, 21, 2):                   # franja
        c = 2.7 + i * 0.1
        x, y = P(c, 4.5)
        s.set_at((x, y + 1), RUG[4])
    shirt = [P(4.6, 4.9), P(5.3, 4.7), P(5.5, 5.2), P(5.2, 5.5), P(4.7, 5.4)]
    pygame.draw.polygon(s, CLOTH_B[2], shirt)
    pygame.draw.polygon(s, CLOTH_B[1], shirt, 1)
    x, y = P(5.05, 5.1)
    pygame.draw.line(s, CLOTH_B[3], (x - 3, y), (x + 3, y - 1))


def room_background(night: bool = False, novo: str = "") -> tuple[pygame.Surface, tuple[int, int]]:
    """Piso e paredes: usa a arte PNG se estiver completa, senão gera por código. night: janela de noite; novo: o apê novo."""
    out = _room_png(night, novo)
    return out if out is not None else _room_code()


def wall_pieces_right(night: bool = False) -> list[str]:
    """Nomes dos pedaços da parede da direita; a janela grande ocupa 2 se a arte existir."""
    names = list(WALL_PIECES_R)
    when = "noite" if night else "dia"
    big = [BIG_WINDOW.format(when, k) for k in (0, 1)]
    if all((ASSETS / "png" / "world" / f"quarto_parede_dir_{n}.png").exists() for n in big):
        names[WINDOW_PIECE:WINDOW_PIECE + 2] = big
    return names


def has_door() -> bool:
    return all((WORLD_PNG / f"quarto_parede_esq_porta_{k}.png").exists() for k in range(DOOR_FRAMES))


def wall_pieces_left() -> list[str]:
    """Nomes dos pedaços da parede da esquerda; a porta (fechada) entra no DOOR_PIECE se a arte existir."""
    names = list(WALL_PIECES_L)
    if has_door():
        names[DOOR_PIECE] = "porta_0"
    return names


TINTAS = {"ape": ((70, 52, 52), (232, 208, 168)), "quartinho": ((44, 34, 46), (176, 122, 104))}      # (sombra, luz)


def _pintada(img: pygame.Surface, verdes: set, novo: str | None) -> pygame.Surface:
    """A parede pintada (TINTAS): o papel verde muda de cor; madeira, vidro e paisagem ficam. Parte das cores do pedaço
    liso e se espalha pelos verdes apagados encostados nelas: a moldura da janela segura a tinta fora da paisagem.
    novo None: em vez de pintar, tira a parede (sobra só a porta)."""
    img = img.copy()
    w, h = img.get_size()

    def papel(v) -> bool:
        return v.a > 0 and v.g >= v.r and v.g >= v.b - 14 and max(v[:3]) - min(v[:3]) < 48
    fila = []
    for x in range(w):
        topo = next((y for y in range(h) if img.get_at((x, y)).a), h)       # a janela tem tons só dela: começa do alto
        fila += [(x, y) for y in range(topo, h) if tuple(c := img.get_at((x, y)))[:3] in verdes or (y < topo + 14 and papel(c))]
    vistos = set(fila)
    while fila:
        x, y = fila.pop()
        c = img.get_at((x, y))
        k = min(1.0, (c.r * 0.3 + c.g * 0.59 + c.b * 0.11) / 135)
        img.set_at((x, y), tuple(round(a + (b - a) * k) for a, b in zip(*TINTAS[novo])) + (c.a,) if novo else (0, 0, 0, 0))
        for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if t not in vistos and 0 <= t[0] < w and 0 <= t[1] < h:
                v = img.get_at(t)
                if papel(v):
                    vistos.add(t)
                    fila.append(t)
    return img


def _verdes(lisa: pygame.Surface) -> set:
    return {tuple(c)[:3] for x in range(lisa.get_width()) for y in range(lisa.get_height())
            if (c := lisa.get_at((x, y))).a and c.g >= c.r}


def door_frames(novo: str = "") -> list[pygame.Surface]:
    """Os 4 quadros da porta (fechada → aberta), no tamanho do mundo; [] sem a arte."""
    if not has_door():
        return []
    size = (TILE_W * ART_SCALE // 2, WALL_H * ART_SCALE + TILE_H * ART_SCALE // 2)
    portas = [world_png(f"quarto_parede_esq_porta_{k}", size) for k in range(DOOR_FRAMES)]
    if novo:
        verdes = _verdes(world_png("quarto_parede_esq_lisa", size))
        portas = [_pintada(p, verdes, None if novo == "quartinho" and _tem_quartinho() else novo) for p in portas]
    return portas


def door_offset(peca: int = DOOR_PIECE) -> tuple[int, int]:
    """Onde o pedaço da porta fica, relativo à origem do quarto (o canto de trás no chão)."""
    hw, hh, wh = TILE_W * ART_SCALE // 2, TILE_H * ART_SCALE // 2, WALL_H * ART_SCALE
    return -(peca + 1) * hw, peca * hh - (wh - 1)


_tecido: dict[int, pygame.Surface] = {}


def tecido(w: int, h: int, copias: int) -> pygame.Surface | None:
    """O pano da cortina fechada: as dobras da arte (janela_hora_*_cortina) espelhadas lado a lado."""
    p = ASSETS / "png" / "inspecao" / "janela_hora_manha_cortina.png"
    if not p.exists():
        return None
    faixa = pygame.image.load(str(p)).subsurface((26, 40, 66, 34)).copy()
    out = pygame.Surface((66 * copias, 34), pygame.SRCALPHA)
    for i in range(copias):
        out.blit(pygame.transform.flip(faixa, bool(i % 2), False), (66 * i, 0))
    return pygame.transform.scale(out, (w, h))


def cortina_fechada(surf, x0: int, y0: int, noite: float, peca: float = WINDOW_PIECE) -> None:
    """A cortina fechada em cima da janela grande do quarto (parede da direita, inclinada). (x0, y0): canto de trás."""
    tom = round(max(0.0, min(1.0, noite)) * 4)
    if tom not in _tecido:
        larg, alt = 117, 104
        pano = tecido(larg, alt, 4)
        if pano is None:
            pano = pygame.Surface((larg, alt), pygame.SRCALPHA)
            pano.fill((126, 38, 54))
        img = pygame.Surface((larg, alt + larg // 2 + 4), pygame.SRCALPHA)
        for x in range(larg):
            barra = alt - 2 + (x // 6) % 2 * 2                         # a barra de baixo ondula
            img.blit(pano, (x, x // 2), (x, 0, 1, barra))
            img.fill((60, 16, 28), (x, x // 2 + barra - 1, 1, 1))
        f = 235 - 26 * tom
        img.fill((f, f, min(255, f + 8)), special_flags=pygame.BLEND_RGB_MULT)
        _tecido[tom] = img
    hw, hh, wh = TILE_W * ART_SCALE // 2, TILE_H * ART_SCALE // 2, WALL_H * ART_SCALE
    surf.blit(_tecido[tom], (x0 + round(peca * hw) + 5, y0 + round(peca * hh) - (wh - 1) + 29))


def _tem_quartinho() -> bool:
    return all((WORLD_PNG / f"quartinho_{n}.png").exists() for n in ("esq", "dir_dia", "dir_noite", "piso"))


GROSSA = 10                                      # espessura das paredes, vista de cima, em px


def _espessura(s: pygame.Surface, ox: int, oy: int, dir_w: int, esq_w: int, wh: int) -> None:
    """O topo e as pontas das duas paredes: dá para ver que elas têm grossura. A cor sai da própria parede."""
    g, alto = GROSSA, oy - (wh - 1)
    tom = lambda p, k: tuple(min(255, int(v * k)) for v in s.get_at(p)[:3])  # noqa: E731
    cor = tom((ox + dir_w // 2, alto + dir_w // 4 + 2), 1.0)
    claro, escuro = tuple(min(255, int(v * 1.18) + 8) for v in cor), tuple(int(v * 0.52) for v in cor)
    d, e = (ox + dir_w, alto + dir_w // 2), (ox - esq_w, alto + esq_w // 2)
    pygame.draw.polygon(s, claro, [(ox, alto), (ox, alto - g), (d[0] + g, d[1] - g // 2), d])
    pygame.draw.polygon(s, claro, [(ox, alto), (ox, alto - g), (e[0] - g, e[1] - g // 2), e])
    for (x, y), lado in ((d, 1), (e, -1)):           # as pontas, na sombra, até o chão
        for i in range(g):
            s.fill(escuro, (x + i if lado > 0 else x - 1 - i, y - i // 2, 1, wh - 1))
    fio = tuple(int(v * 0.72) for v in cor)          # a quina de dentro
    for x in range(dir_w):
        s.set_at((ox + x, alto + x // 2), fio)
    for x in range(1, esq_w + 1):
        s.set_at((ox - x, alto + x // 2), fio)


def _quartinho_png(night: bool) -> tuple[pygame.Surface, tuple[int, int]]:
    """O quartinho da borracharia: cada parede e o piso são uma imagem inteira (tools/quartinho.py), para as rachaduras não repetirem."""
    from game.planta import QUARTINHO as pl
    hw, hh, wh = TILE_W * ART_SCALE // 2, TILE_H * ART_SCALE // 2, WALL_H * ART_SCALE
    ox, oy = pl.rows * hw + 4 + GROSSA, wh + 4 + GROSSA
    s = pygame.Surface(((pl.cols + pl.rows) * hw + 8 + 2 * GROSSA, (pl.cols + pl.rows) * hh + wh + 8 + GROSSA), pygame.SRCALPHA)
    s.blit(world_png("quartinho_dir_" + ("noite" if night else "dia")), (ox, oy - (wh - 1)))
    s.blit(world_png("quartinho_esq"), (ox - pl.rows * hw, oy - (wh - 1)))
    for y in range(wh):                          # quina escura onde as duas paredes se encontram
        s.fill((22, 22, 22), pygame.Rect(ox - 1, oy - y, 2, 1), special_flags=pygame.BLEND_RGB_SUB)
    dx, dy = door_offset(pl.porta)
    if portas := door_frames("quartinho"):
        s.blit(portas[0], (ox + dx, oy + dy))
    _espessura(s, ox, oy, pl.cols * hw, pl.rows * hw, wh)
    s.blit(world_png("quartinho_piso"), (ox - pl.rows * hw, oy))
    return s, (ox, oy)


def _room_png(night: bool = False, novo: str = ""):
    if novo == "quartinho" and _tem_quartinho():
        return _quartinho_png(night)
    tw, th, wh = TILE_W * ART_SCALE, TILE_H * ART_SCALE, WALL_H * ART_SCALE
    hw, hh = tw // 2, th // 2
    wsize = (hw, wh + hh)
    base = [world_png(f"quarto_piso_{n}", (tw, th)) for n in FLOOR_BASE]
    limpa = lambda ns: [n if novo != "ape" or n.startswith(("janela", "porta", "tomada", "poster")) else "lisa" for n in ns]  # noqa: E731
    walls_r = [world_png(f"quarto_parede_dir_{n}", wsize) for n in limpa(wall_pieces_right(night))]
    walls_l = [world_png(f"quarto_parede_esq_{n}", wsize) for n in limpa(wall_pieces_left())]
    if None in base or None in walls_r or None in walls_l:
        return None
    if novo:
        for lado, ws in (("dir", walls_r), ("esq", walls_l)):
            verdes = _verdes(world_png(f"quarto_parede_{lado}_lisa", wsize))
            ws[:] = [_pintada(img, verdes, novo) for img in ws]
        for img in base:
            img.fill((26, 17, 8) if novo == "ape" else (30, 26, 14), special_flags=pygame.BLEND_RGB_ADD if novo == "ape"
                     else pygame.BLEND_RGB_SUB)
    width = (ROOM_COLS + ROOM_ROWS) * hw + 8 + 2 * GROSSA
    height = (ROOM_COLS + ROOM_ROWS) * hh + wh + 8 + GROSSA
    ox, oy = ROOM_ROWS * hw + 4 + GROSSA, wh + 4 + GROSSA
    s = pygame.Surface((width, height), pygame.SRCALPHA)
    for c, img in enumerate(walls_r):            # parede de trás à direita (ao longo de r = 0)
        s.blit(img, (ox + c * hw, oy + c * hh - (wh - 1)))
    for r, img in enumerate(walls_l):            # parede de trás à esquerda (ao longo de c = 0)
        s.blit(img, (ox - (r + 1) * hw, oy + r * hh - (wh - 1)))
    for y in range(wh):                          # quina escura onde as duas paredes se encontram
        s.fill((22, 22, 22), pygame.Rect(ox - 1, oy - y, 2, 1), special_flags=pygame.BLEND_RGB_SUB)
    _espessura(s, ox, oy, ROOM_COLS * hw, ROOM_ROWS * hw, wh)
    rnd = random.Random(seed_of("taco"))
    for r in range(ROOM_ROWS):
        for c in range(ROOM_COLS):
            special = None if novo == "ape" else FLOOR_SPECIAL.get((c, r))
            img = world_png(f"quarto_piso_{special}", (tw, th)) if special else None
            s.blit(img or rnd.choice(base), (ox + (c - r) * hw - hw, oy + (c + r) * hh))
    rug = world_png("quarto_tapete")                # tapete e roupa no chão: uma imagem do tamanho do quarto
    if rug is not None:
        for img, pos in sujeira().values():         # a bagunça é desenhada à parte: dá para jogar fora
            for r in pos:
                rug.fill((0, 0, 0, 0), r)
        s.blit(rug, rug.get_rect(midtop=(ox, oy)))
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
    _floor_decor(s, ox, oy)
    return s, (ox, oy)


# ---------------------------------------------------------------- objetos
def pot() -> pygame.Surface:
    img = world_png("vaso", (64, 52))
    return img if img is not None else _pot()


def pot_empty(img: pygame.Surface) -> pygame.Surface:
    """O mesmo vaso sem terra: os pixels de terra (marrom escuro) viram o barro de dentro, na sombra."""
    out = img.copy()
    for y in range(min(out.get_height(), out.get_height() // 2)):
        for x in range(out.get_width()):
            c = out.get_at((x, y))
            if c.a and c.r < 0xa0 and c.g > c.r * 0.5 and c.b <= c.g:
                k = 0.55 + 0.45 * y / (out.get_height() / 2)        # mais fundo = mais escuro em cima
                out.set_at((x, y), (int(min(255, c.r * 1.7 * k)), int(c.r * 0.55 * k), int(c.r * 0.4 * k), c.a))
    return out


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


# ---------------------------------------------------------------- móveis do quarto
def _canvas(fc: float, fr: float, height: int):
    """Superfície para um móvel de fc x fr tiles e `height` px de altura. Devolve (s, P), P(c, r, z) -> pixel."""
    w = int((fc + fr) * HW) + 4
    h = int((fc + fr) * HH) + height + 4
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    ox, oy = int(fr * HW) + 2, height + 2

    def P(c, r, z=0):
        return (round(ox + (c - r) * HW), round(oy + (c + r) * HH - z))
    return s, P, (ox, oy)


def _box(s, P, c0, r0, fc, fr, z0, h, rmp, top=0.8, left=0.55, right=0.35) -> None:
    """Caixa isométrica com 3 faces visíveis (topo, frente-esquerda, frente-direita), com dithering."""
    c1, r1, z1 = c0 + fc, r0 + fr, z0 + h

    def face(pts, v):
        tmp = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(tmp, (255, 255, 255), pts)
        rect = tmp.get_bounding_rect()
        for y in range(rect.top, rect.bottom):
            for x in range(rect.left, rect.right):
                if tmp.get_at((x, y)).a:
                    s.set_at((x, y), pick(rmp, v, x, y))
    if h > 0:
        face([P(c0, r1, z1), P(c1, r1, z1), P(c1, r1, z0), P(c0, r1, z0)], left)
        face([P(c1, r0, z1), P(c1, r1, z1), P(c1, r1, z0), P(c1, r0, z0)], right)
    face([P(c0, r0, z1), P(c1, r0, z1), P(c1, r1, z1), P(c0, r1, z1)], top)


def bed() -> tuple[pygame.Surface, tuple[int, int]]:
    """Cama de solteiro (2 x 1 tile) encostada na parede da direita. Origem = canto (4, 0) da grade."""
    img = world_png("quarto_cama")
    if img is not None:
        return img, (HW * ART_SCALE, img.get_height() - 3 * HH * ART_SCALE)   # losango 2x1 encosta embaixo
    return _bed()


def cama_dormindo(colchao: bool = False) -> list[pygame.Surface]:
    """A mesma cama (ou o colchão) com ele deitado: [quieto, com o peito cheio]. [] sem a arte."""
    img = world_png("quarto_colchao_dormindo" if colchao else "quarto_cama_dormindo")
    if img is None:
        return []
    cheio = img.copy()
    if colchao:                                                # de lado: quem sobe 1 px é o ombro e a manta em cima dele
        area = pygame.Rect(74, 30, 34, 26)
        cheio.blit(img, area.move(0, -1), area)
        return [img, cheio]
    for x in range(72, 122):                                   # a dobra do lençol sobe 1 px em cima do peito, coluna por coluna
        for y in range(48, 90):
            c = img.get_at((x, y))
            if c.b > c.r + 30 and c.b > 160:
                cheio.blit(img, (x, y - 1), (x, y, 1, 15))
                break
    return [img, cheio]


@_x2
def _bed():
    s, P, o = _canvas(2, 1, 30)
    _box(s, P, 0, 0.05, 1.95, 0.9, 0, 9, WOOD, 0.7, 0.5, 0.3)              # estrado
    _box(s, P, 0.04, 0.1, 1.87, 0.8, 9, 5, SHEET, 0.85, 0.6, 0.4)          # colchão
    _box(s, P, 0.12, 0.2, 0.36, 0.6, 14, 3, SHEET, 0.95, 0.7, 0.5)         # travesseiro
    _box(s, P, 0.62, 0.08, 1.32, 0.86, 14, 2, FABRIC, 0.75, 0.55, 0.35)    # coberta
    _box(s, P, 1.2, 0.4, 0.3, 0.45, 16, 2, FABRIC, 0.55, 0.4, 0.25)        # dobra amassada
    _box(s, P, 0, 0.05, 0.1, 0.9, 0, 26, WOOD, 0.8, 0.6, 0.38)             # cabeceira
    return finish(s, rim=0), o


def virada(arte: tuple[pygame.Surface, tuple[int, int]]) -> tuple[pygame.Surface, tuple[int, int]]:
    """O mesmo móvel encostado na outra parede: a arte espelhada, com a origem do outro lado."""
    img, (ox, oy) = arte
    return pygame.transform.flip(img, True, False), (img.get_width() - ox, oy)


def colchao() -> tuple[pygame.Surface, tuple[int, int]] | None:
    """O colchão no chão do quartinho, na mesma posição da cama (2 x 1 tile). None sem a arte."""
    img = world_png("quarto_colchao")
    return (img, (HW * ART_SCALE, img.get_height() - 3 * HH * ART_SCALE)) if img else None


def sujeira() -> dict[str, tuple[pygame.Surface, tuple]]:
    """As peças da bagunça do chão, recortadas de quarto_tapete.png: {id: (imagem recortada, retângulos na arte)}."""
    from game.quarto import PECAS
    chao = world_png("quarto_tapete")
    if chao is None:
        return {}
    out = {}
    for pid, (_tile, rects, _rotulo, _fala) in PECAS.items():
        rects = tuple(pygame.Rect(r) for r in rects)
        area = rects[0].unionall(rects[1:])
        img = pygame.Surface(area.size, pygame.SRCALPHA)
        for r in rects:
            img.blit(chao, (r.x - area.x, r.y - area.y), r)
        out[pid] = (img, rects)
    return out


PO_CORES = ("#4a3826", "#6b5438", "#8f7550", "#b79c72", "#d8c49a")


def montinho(pid: str) -> pygame.Surface:
    """A sujeira que estava embaixo de uma peça da bagunça: poeira, farelo e um ou outro cisco, achatada no piso."""
    rnd = random.Random(pid)
    s = pygame.Surface((36, 18), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (38, 26, 18, 70), (4, 4, 28, 11))
    pygame.draw.ellipse(s, (*C(PO_CORES[1])[:3], 150), (9, 6, 17, 7))
    for _ in range(95):
        a, d = rnd.random() * math.tau, rnd.random() ** 0.7
        x, y = 18 + math.cos(a) * d * 16, 9 + math.sin(a) * d * 7
        s.set_at((int(x), int(y)), C(PO_CORES[min(4, int((1 - d) * 3.5 + rnd.random() * 2))]))
    for _ in range(5):                                                       # os ciscos maiores
        x, y = rnd.randrange(7, 28), rnd.randrange(5, 13)
        s.fill(C(PO_CORES[4]), (x, y, 2, 1))
        s.fill(C(PO_CORES[0]), (x, y + 1, 2, 1))
    return _up(s)


def vassoura(graus: float = 0) -> pygame.Surface:
    """Vassoura de palha em pé, girada em torno do meio do cabo (o centro da imagem)."""
    s = pygame.Surface((62, 62), pygame.SRCALPHA)
    s.fill(C("#5a3a20"), (30, 8, 3, 34))
    s.fill(C("#a8743f"), (30, 8, 2, 34))
    s.fill(C("#c24a3a"), (29, 40, 5, 3))
    for i in range(11):                                                      # a palha abrindo para baixo
        w = 6 + i * 9 // 10
        s.fill(C("#7a5a22"), (31 - w // 2 - 1, 43 + i, w + 2, 1))
        for x in range(31 - w // 2, 31 - w // 2 + w):
            s.set_at((x, 43 + i), C("#e0b654" if (x * 3 + i // 4) % 3 else "#b88a34"))
    return _up(pygame.transform.rotate(s, graus) if graus else s)


def movel(nome: str, quadro: int = 0) -> pygame.Surface:
    """Geladeira, fogareiro e lixeira (quadro: 0 vazia, 1 meio, 2 cheia). A base fica no centro embaixo da imagem."""
    img = world_png(f"quarto_{nome}_{quadro}" if nome == "lixeira" else f"quarto_{nome}")
    if img is None:
        img = world_png("quarto_despensa") if nome == "armario" else _movel("lixeira" if nome == "pneus" else nome, quadro)
    return img.subsurface(img.get_bounding_rect()).copy()


GATO_CORES = {"mingau": ((224, 142, 66), (240, 226, 204)), "farofa": ((134, 102, 74), (78, 58, 44)), "fiapo": ((58, 54, 66), (36, 32, 42))}


def gato(nome: str) -> pygame.Surface:
    """Um gato da Dona Marta deitado em pãozinho (game/gatos.py)."""
    img = world_png(f"gato_{nome}")
    if img is None:
        img = _gato(nome)
    return img.subsurface(img.get_bounding_rect()).copy()


@_x2
def _gato(nome: str):
    """Reserva por código, enquanto o PNG não chega: a cabeça e as patas."""
    cor, escuro = GATO_CORES[nome]
    s = pygame.Surface((18, 16), pygame.SRCALPHA)
    pygame.draw.ellipse(s, cor, (3, 4, 12, 9))
    for x in (3, 11):
        pygame.draw.polygon(s, cor, [(x, 6), (x + 1, 0), (x + 4, 5)])
        s.fill(escuro, (x + 1, 3, 2, 2))
    for x in (6, 11):
        s.fill((236, 214, 84), (x, 7, 2, 2))
        s.fill((20, 16, 20), (x + 1, 7, 1, 2))
    s.fill((224, 140, 140), (9, 10, 1, 1))
    for x in (5, 11):
        s.fill(cor, (x, 12, 3, 3))
    for x in (7, 9, 11):
        s.fill(escuro, (x, 4, 1, 2))
    return finish(s, rim=0)


@_x2
def _movel(nome: str, quadro: int):
    """Reserva por código, enquanto o PNG não chega."""
    s, P, _o = _canvas(1, 1, 80)
    if nome == "geladeira":
        _box(s, P, 0.16, 0.14, 0.62, 0.66, 0, 44, BEIGE, 0.8, 0.62, 0.45)
        _box(s, P, 0.16, 0.14, 0.62, 0.66, 45, 19, BEIGE, 0.88, 0.68, 0.5)      # congelador
        for z0, z1 in ((28, 38), (50, 58)):                                    # puxadores na porta
            pygame.draw.line(s, METAL[1], P(0.79, 0.7, z0), P(0.79, 0.7, z1), 1)
        for z, r in ((6, 0.3), (9, 0.36), (20, 0.62), (4, 0.6)):                # ferrugem
            s.set_at(P(0.79, r, z), POT[3])
    elif nome == "despensa":
        _box(s, P, 0.1, 0.1, 0.8, 0.6, 0, 30, WOOD, 0.8, 0.62, 0.45)
        pygame.draw.line(s, WOOD[0], P(0.5, 0.7, 2), P(0.5, 0.7, 28))              # as duas portas
        for u in (0.44, 0.56):
            pygame.draw.rect(s, METAL[4], (*P(u, 0.7, 17), 2, 3))
    elif nome == "pia":
        _box(s, P, 0.24, 0.24, 0.5, 0.5, 0, 24, METAL, 0.5, 0.45, 0.3)           # pé de concreto
        _box(s, P, 0.12, 0.12, 0.7, 0.74, 24, 10, SHEET, 0.85, 0.7, 0.52)        # cuba de louça
        pygame.draw.polygon(s, METAL[1], [P(0.26, 0.24, 34), P(0.7, 0.24, 34), P(0.7, 0.74, 34), P(0.26, 0.74, 34)])
        pygame.draw.line(s, METAL[4], P(0.16, 0.5, 34), P(0.16, 0.5, 44), 2)     # torneira
        pygame.draw.line(s, METAL[4], P(0.16, 0.5, 44), P(0.4, 0.5, 44), 2)
    elif nome == "fogareiro":
        _box(s, P, 0.18, 0.18, 0.6, 0.6, 0, 18, WOOD, 0.75, 0.55, 0.35)         # caixote
        for z in (6, 12):
            pygame.draw.line(s, WOOD[0], P(0.78, 0.18, z), P(0.78, 0.78, z))
            pygame.draw.line(s, WOOD[0], P(0.18, 0.78, z), P(0.78, 0.78, z))
        _box(s, P, 0.26, 0.26, 0.44, 0.44, 18, 4, METAL, 0.7, 0.5, 0.35)
        x, y = P(0.48, 0.48, 23)
        pygame.draw.ellipse(s, METAL[0], (x - 6, y - 3, 12, 6))
        pygame.draw.ellipse(s, METAL[4], (x - 6, y - 3, 12, 6), 1)
    else:
        _box(s, P, 0.3, 0.3, 0.4, 0.4, 0, 17, METAL, 0.2, 0.62, 0.42)
        x, y = P(0.5, 0.5, 17)
        if quadro:
            for i in range(5 * quadro):
                cor = (PAPER[3], CLOTH[3], BLUE[3])[i % 3]
                s.fill(cor, (x - 6 + (i * 5) % 11, y - 1 - (i % (2 * quadro)), 3, 2))
    return finish(s, rim=0)


def desk(screen_on: bool = True) -> tuple[pygame.Surface, tuple[int, int]]:
    """Escrivaninha com PC de tubo (monitor CRT bege, teclado, gabinete). Origem = canto do tile."""
    img = world_png("quarto_pc_on" if screen_on else "quarto_pc_off")
    if img is not None:
        return img, (img.get_width() // 2, img.get_height() - 2 * HH * ART_SCALE)
    return _desk(screen_on)


@_x2
def _desk(screen_on: bool):
    s, P, o = _canvas(1, 1, 56)
    for c, r in ((0.08, 0.08), (0.84, 0.08), (0.84, 0.86), (0.08, 0.86)):  # pernas
        _box(s, P, c, r, 0.07, 0.07, 0, 19, WOOD, 0.6, 0.45, 0.3)
    _box(s, P, 0.6, 0.12, 0.3, 0.16, 0, 16, BEIGE, 0.7, 0.55, 0.35)       # gabinete embaixo
    _box(s, P, 0.04, 0.04, 0.9, 0.9, 19, 3, WOOD, 0.75, 0.5, 0.3)         # tampo
    _box(s, P, 0.08, 0.22, 0.42, 0.56, 22, 3, BEIGE, 0.6, 0.45, 0.3)      # base do monitor
    _box(s, P, 0.06, 0.16, 0.5, 0.68, 25, 21, BEIGE, 0.85, 0.62, 0.48)    # tubo
    # tela na face da frente (c = 0.56), com borda e brilho
    c, r0, r1, z0, z1 = 0.561, 0.24, 0.76, 28, 43
    pts = [P(c, r0, z1), P(c, r1, z1), P(c, r1, z0), P(c, r0, z0)]
    pygame.draw.polygon(s, BEIGE[1], [(x - 1, y) for x, y in pts], 0)
    glass = SCREEN if screen_on else ramp("#101418", "#1c2228", "#283038")
    tmp = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(tmp, (255, 255, 255), pts)
    rect = tmp.get_bounding_rect()
    for y in range(rect.top, rect.bottom):
        for x in range(rect.left, rect.right):
            if tmp.get_at((x, y)).a:
                v = 0.55 + (0.25 if (y % 2) else 0) - 0.3 * ((y - rect.top) / max(1, rect.height))
                s.set_at((x, y), pick(glass, v, x, y))
    if screen_on:
        x, y = P(c, 0.36, 39)
        pygame.draw.line(s, SCREEN[4], (x, y), (x + 4, y + 2))
        x, y = P(c, 0.36, 35)
        pygame.draw.line(s, SCREEN[3], (x, y), (x + 3, y + 1))
    _box(s, P, 0.62, 0.22, 0.24, 0.56, 22, 1, BEIGE, 0.9, 0.6, 0.4)       # teclado
    x, y = P(0.7, 0.92, 23)
    pygame.draw.ellipse(s, BEIGE[3], (x - 1, y - 1, 3, 2))                # mouse
    return finish(s, rim=0), o


def chair() -> tuple[pygame.Surface, tuple[int, int]]:
    """Cadeira de escritório velha virada para a escrivaninha."""
    img = world_png("quarto_cadeira")
    if img is not None:
        return img, (img.get_width() // 2, img.get_height() - 2 * HH * ART_SCALE)
    return _chair()


SEAT_TOP = 32          # espaço a mais em cima para a cabeça do Ronnie sentado


SEATED_SIZE = (128, 112 + SEAT_TOP)


def chair_seated(back: pygame.Surface) -> list[tuple[pygame.Surface, tuple[int, int]]] | None:
    """Quadros do Ronnie sentado na cadeira virada para o PC.

    Usa a arte desenhada (world/quarto_cadeira_sentado_0.png, _1...) se existir; senão monta um quadro da cadeira
    normal e do sprite de costas. Sem arte nenhuma da cadeira devolve None (o jogo não senta)."""
    drawn = []
    while (img := world_png(f"quarto_cadeira_sentado_{len(drawn)}", SEATED_SIZE)) is not None:
        drawn.append((img, (img.get_width() // 2, img.get_height() - 2 * HH * ART_SCALE)))
    if drawn:
        return drawn
    made = _chair_seated_montage(back)
    return [made] if made else None


def _chair_seated_montage(back: pygame.Surface) -> tuple[pygame.Surface, tuple[int, int]] | None:
    """Montagem provisória: assento e base (sem encosto e sem braços) → Ronnie do quadril pra cima → encosto
    espelhado na frente. Os recortes valem para quarto_cadeira.png (128x112)."""
    chair_img = world_png("quarto_cadeira")
    if chair_img is None or chair_img.get_size() != (128, 112) or back.get_size() != (64, 96):
        return None
    w, h = chair_img.get_size()
    seat = chair_img.copy()
    for x in range(w):
        for y in range(66):
            c = chair_img.get_at((x, y))
            grey = c.a and (c.b - c.r) < 40
            if ((28 <= x <= 70 and y < 47) or (36 <= x <= 62 and 41 <= y < 50) or (72 <= x <= 99 and 26 <= y <= 46)
                    or (28 <= x <= 58 and 42 <= y <= 63 and grey) or (x < 47 and y < 66)):
                seat.set_at((x, y), (0, 0, 0, 0))
    out = pygame.Surface((w, h + SEAT_TOP), pygame.SRCALPHA)
    out.blit(seat, (0, SEAT_TOP))
    sx, sy = 66, 58 + SEAT_TOP                                   # centro do assento
    out.blit(back.subsurface(pygame.Rect(0, 0, 64, 74)), (sx - 32, sy - 74))
    rest = pygame.transform.flip(chair_img.subsurface(pygame.Rect(28, 0, 43, 47)), True, False).copy()
    rest.fill((150, 150, 165, 255), special_flags=pygame.BLEND_RGBA_MULT)     # o verso do encosto, mais escuro
    rx, ry = sx - 21, sy - 38
    pygame.draw.rect(out, (46, 48, 58), (sx - 3, ry + 40, 6, 10))              # haste do encosto até o assento
    pygame.draw.rect(out, (70, 72, 84), (sx - 2, ry + 40, 2, 10))
    out.blit(rest, (rx, ry))
    return out, (w // 2, h - 2 * HH * ART_SCALE + SEAT_TOP)


@_x2
def _chair():
    s, P, o = _canvas(1, 1, 34)
    _box(s, P, 0.45, 0.45, 0.1, 0.1, 0, 12, METAL, 0.6, 0.4, 0.25)          # coluna
    _box(s, P, 0.2, 0.25, 0.55, 0.5, 12, 3, FABRIC, 0.7, 0.5, 0.3)         # assento
    _box(s, P, 0.7, 0.25, 0.08, 0.5, 15, 15, FABRIC, 0.7, 0.55, 0.35)      # encosto
    for c, r in ((0.2, 0.5), (0.75, 0.5), (0.5, 0.2), (0.5, 0.8)):
        x, y = P(c, r, 1)
        s.set_at((x, y), METAL[0])
    return finish(s, rim=0), o


def fan() -> pygame.Surface | None:
    """Ventilador de chão (só existe como arte; sem PNG, não aparece)."""
    return world_png("quarto_ventilador", (64, 96))


@_x2
def glow(radius: int, rgb: tuple[int, int, int], flat: float = 0.5) -> pygame.Surface:
    """Mancha de luz para somar à tela (anéis em elipse): sol da janela, brilho do monitor."""
    w, h = radius * 2, max(2, int(radius * 2 * flat))
    s = pygame.Surface((w, h))
    rings = 6
    for i in range(rings):
        f = 1 - i / rings
        rect = pygame.Rect(0, 0, int(w * f), int(h * f))
        rect.center = (w // 2, h // 2)
        add = pygame.Surface(rect.size)
        pygame.draw.ellipse(add, rgb, add.get_rect())
        s.blit(add, rect, special_flags=pygame.BLEND_RGB_ADD)
    return s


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
    """A luminária de UM vaso (64 de largura). Sem arte própria, reduz a grande de 128x64."""
    nome = f"lampada_{min(level, 3)}_{'on' if on else 'off'}"
    img = world_png("mini_" + nome, (64, 40))
    if img is None:
        img = world_png(nome, (128, 64)) or _lamp(level, on)
        img = pygame.transform.scale(img, (64, img.get_height() * 64 // img.get_width()))
    return img


@_x2
def _lamp(level: int, on: bool) -> pygame.Surface:
    """Luminária 64x24: refletor (nível 1) ou painel de LED (nível 2)."""
    s = pygame.Surface((64, 24), pygame.SRCALPHA)
    if level >= 3:                                             # Quantum Bar: quatro barras finas numa moldura
        pygame.draw.rect(s, METAL[1], (3, 5, 58, 13), 1)
        for i in range(4):
            y = 6 + i * 3
            pygame.draw.rect(s, METAL[3 if len(METAL) > 3 else -1], (4, y, 56, 2))
            for x in range(6, 58, 4):
                s.set_at((x, y + 1), (C("#fff0d0") if x % 12 else C("#ff9ac8")) if on else METAL[0])
    elif level >= 2:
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
    rad, drop = 40, 70                         # uma lâmpada por planta: a mancha cobre um vaso só
    # a cor da luz é a cor da flor que ela dá: HPS âmbar, LED roxo-rosado (legível sem ler o HUD)
    anel, cone = ((11, 9, 9), (6, 5, 5)) if level >= 3 else ((9, 4, 11), (5, 2, 6)) if level >= 2 else ((10, 7, 2), (5, 4, 1))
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
        pygame.draw.ellipse(add, anel, add.get_rect())
        s.blit(add, rect, special_flags=pygame.BLEND_RGB_ADD)
    # cone suave da lâmpada até o piso
    top_w = 14
    for y in range(8, drop):
        t = y / drop
        half = top_w + (rad * 0.8 - top_w) * t
        add = pygame.Surface((int(half * 2), 1))
        add.fill(cone if (y % 2) else tuple(max(0, c - 1) for c in cone))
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
    elif tool == "terra":                                   # saco de terra com a boca aberta
        for y in range(7, 22):
            for x in range(5, 19):
                s.set_at((x, y), pick(PAPER, 0.75 - (x - 5) / 14 * 0.5, x, y))
        pygame.draw.ellipse(s, C("#3a2418"), (6, 4, 12, 6))
        pygame.draw.ellipse(s, C("#5b3825"), (8, 5, 8, 3))
        pygame.draw.rect(s, C("#6b8a2e"), (8, 13, 8, 4))
    elif tool == "prensado":
        BRICK = ramp("#2a2410", "#433a18", "#5e5222", "#7a6c2e", "#988a40")
        for y in range(7, 19):                       # tijolinho prensado com fita
            for x in range(3, 21):
                v = 0.62 - (y - 7) / 12 * 0.35 + (0.12 if (x * 7 + y * 13) % 11 == 0 else 0)
                s.set_at((x, y), pick(BRICK, v, x, y))
        for x in range(3, 21):
            s.set_at((x, 7), BRICK[4])
        for y in range(7, 19):
            s.set_at((9, y), C("#c9b98a"))
            s.set_at((10, y), C("#a8986a"))
        for x, y in ((14, 11), (17, 14), (6, 15)):  # sementinhas aparecendo
            s.set_at((x, y), C("#6b4a2a"))
            s.set_at((x + 1, y), C("#3a2614"))
    elif tool == "semente:prensado":
        BAG = ramp("#5a6a70", "#8aa0a8", "#c4d6dc", "#eef6f8")
        for y in range(6, 21):                       # saquinho plástico com fecho
            for x in range(6, 18):
                if (x + y) % 5 == 0 or x in (6, 17) or y == 20:
                    s.set_at((x, y), pick(BAG, 0.5, x, y))
        pygame.draw.line(s, C("#c0392b"), (6, 6), (17, 6))
        pygame.draw.line(s, C("#7a1f18"), (6, 7), (17, 7))
        for x, y in ((9, 15), (12, 17), (14, 14), (11, 12)):
            pygame.draw.ellipse(s, C("#6b4a2a"), (x, y, 3, 2))
            s.set_at((x + 1, y), C("#9a7448"))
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
