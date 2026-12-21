"""Movimento a partir de arte parada (PNG): balanço e humor da planta, passos e respiração do personagem.

Tudo é deslocamento de pixels inteiros (sem suavizar), então a pixel art continua nítida.
"""
from __future__ import annotations

import pygame


def _bbox(img: pygame.Surface) -> pygame.Rect:
    r = img.get_bounding_rect()
    return r if r.h else img.get_rect()


# ---------------------------------------------------------------- planta
def sway(img: pygame.Surface, s: int, amp: float = 2.0) -> pygame.Surface:
    """Balanço: cada linha anda para o lado proporcional à altura² (a base fica parada, o topo mexe mais)."""
    if s == 0:
        return img
    w, h = img.get_size()
    bb = _bbox(img)
    base, height = bb.bottom, max(bb.h, 1)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        t = max(0.0, (base - y) / height)
        dx = round(s * amp * t * t)
        out.blit(img, (dx, y), pygame.Rect(0, y, w, 1))
    return out


def _is_leaf(c: pygame.Color) -> bool:
    return c.a > 0 and c.g > 50 and c.g > c.r * 1.08 and c.g > c.b * 1.08


def mood(img: pygame.Surface, kind: str) -> pygame.Surface:
    """sede: verdes mais apagados e escuros; fome: folhas da metade de baixo amarelando."""
    if kind == "ok":
        return img
    out = img.copy()
    w, h = out.get_size()
    bb = _bbox(img)
    cut = bb.top + bb.h * 0.45
    yellow = pygame.Color("#d8c850")
    for y in range(h):
        for x in range(w):
            c = out.get_at((x, y))
            if not _is_leaf(c):
                continue
            if kind == "sede":
                gray = (c.r + c.g + c.b) // 3
                nc = pygame.Color(int((c.r * 0.55 + gray * 0.45) * 0.82), int((c.g * 0.55 + gray * 0.45) * 0.82),
                                  int((c.b * 0.55 + gray * 0.45) * 0.82), c.a)
                out.set_at((x, y), nc)
            elif kind == "fome" and y > cut:
                lum = (c.r + c.g + c.b) / (3 * 255)
                tint = yellow.lerp(pygame.Color(0, 0, 0), max(0.0, 0.6 - lum))
                out.set_at((x, y), c.lerp(tint, 0.6))
    if kind == "sede":     # murcha: a parte de cima desce (na mesma proporção no quarto e na inspeção)
        cai = max(2, round(bb.h * 0.09))
        drooped = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            t = max(0.0, (bb.bottom - y) / max(bb.h, 1))
            drooped.blit(out, (0, y + round(cai * t * t)), pygame.Rect(0, y, w, 1))
        out = drooped
    return out


# ---------------------------------------------------------------- personagem
def hip_row(img: pygame.Surface) -> int:
    """Linha onde começam as pernas: primeira linha da metade de baixo com muito azul/escuro de calça.
    Se não achar, usa 62% da altura do desenho."""
    bb = _bbox(img)
    w = img.get_width()
    for y in range(bb.top + bb.h // 2, bb.bottom):
        n = 0
        for x in range(w):
            c = img.get_at((x, y))
            if c.a and c.b > c.r + 25 and c.b >= c.g:
                n += 1
        if n >= 4:
            return y
    return bb.top + int(bb.h * 0.62)


def _shift_rows(src, dst, y0, y1, dy, x0=0, x1=None) -> None:
    x1 = src.get_width() if x1 is None else x1
    for y in range(y0, y1):
        dst.blit(src, (x0, y + dy), pygame.Rect(x0, y, x1 - x0, 1))


def step(img: pygame.Surface, side_view: bool, phase: int) -> pygame.Surface:
    """Passo sintético. phase = +1 ou -1 (qual perna).
    Frente/costas: uma perna sobe 3 px. Perfil: pernas abrem em tesoura. O corpo sobe 1 px."""
    w, h = img.get_size()
    bb = _bbox(img)
    hip = hip_row(img)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    _shift_rows(img, out, 0, hip, -1)                    # tronco e cabeça sobem 1 px
    legs = pygame.Surface((w, h), pygame.SRCALPHA)
    legs.blit(img, (0, hip), pygame.Rect(0, hip, w, h - hip))
    if side_view:
        # tesoura: perna de trás (mais escura) vai para um lado, a da frente para o outro
        back = legs.copy()
        back.fill((150, 150, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
        span = max(bb.bottom - hip, 1)
        for y in range(hip, h):
            dx = round(phase * 4 * (y - hip) / span)
            out.blit(back, (-dx, y), pygame.Rect(0, y, w, 1))
        for y in range(hip, h):
            dx = round(phase * 4 * (y - hip) / span)
            out.blit(legs, (dx, y), pygame.Rect(0, y, w, 1))
    else:
        # uma perna fica no chão, a outra sobe 3 px
        cx = bb.centerx
        x0, x1 = (0, cx) if phase > 0 else (cx, w)
        planted = legs.copy()
        pygame.draw.rect(planted, (0, 0, 0, 0), (x0, 0, x1 - x0, h))
        out.blit(planted, (0, 0))
        out.blit(legs.subsurface(pygame.Rect(x0, hip, x1 - x0, h - hip)), (x0, hip - 3))
    return out


def breathe(img: pygame.Surface) -> pygame.Surface:
    """Respiração parado: ombros e tronco descem 1 px (cabeça junto), pernas fixas."""
    w, h = img.get_size()
    hip = hip_row(img)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.blit(img, (0, hip), pygame.Rect(0, hip, w, h - hip))
    _shift_rows(img, out, 0, hip, 1)
    return out


def walk_cycle(frame0: pygame.Surface, frame1: pygame.Surface | None, direction: str) -> list[pygame.Surface]:
    """4 quadros de andar a partir de 1 ou 2 desenhos: base, passo A, (quadro 1 do artista ou base), passo B."""
    side = direction in ("l", "o")
    mid = frame1 if frame1 is not None else frame0
    return [frame0, step(frame0, side, +1), mid, step(frame0, side, -1)]


# ---------------------------------------------------------------- fumando (personagem de frente)
PAPER_C = pygame.Color(236, 230, 214)
EMBER = pygame.Color(255, 136, 40)


def mouth(base: pygame.Surface) -> tuple[int, int]:
    """Posição aproximada da boca no desenho de frente (pela caixa do desenho)."""
    bb = base.get_bounding_rect()
    return bb.centerx - 2, bb.top + 20


def _hand_color(base: pygame.Surface) -> pygame.Color:
    bb = base.get_bounding_rect()
    for y in range(bb.bottom - 1, bb.top + 30, -1):
        for x in range(bb.left, bb.left + 6):
            c = base.get_at((x, y))
            if c.a and c.r > c.g > c.b and c.r > 120:
                return pygame.Color(c)
    return pygame.Color(220, 160, 110)


def smoke_pose(base: pygame.Surface, raised: bool) -> pygame.Surface:
    """Desenho de frente segurando um baseado: na altura do quadril (raised=False) ou na boca (tragando).
    Arte provisória feita sobre o quadro parado; o artista pode desenhar player/fumar_0.png e fumar_1.png."""
    s = base.copy()
    bb = base.get_bounding_rect()
    top, left = bb.top, bb.left
    mx, my = mouth(base)
    sleeve = pygame.Color(base.get_at((left + 2, top + 38)))
    dark = sleeve.lerp(pygame.Color(0, 0, 0), 0.45)
    skin = _hand_color(base)
    if raised:
        for y in range(top + 42, top + 55):          # apaga o antebraço caído
            for x in range(left, left + 5):
                s.set_at((x, y), (0, 0, 0, 0))
        elbow, hand = (left + 3, top + 40), (mx - 3, my + 4)
        pygame.draw.line(s, dark, elbow, hand, 6)
        pygame.draw.line(s, sleeve, elbow, hand, 4)
        pygame.draw.rect(s, dark, (hand[0] - 2, hand[1] - 3, 6, 6))
        pygame.draw.rect(s, skin, (hand[0] - 1, hand[1] - 2, 4, 4))
        pygame.draw.line(s, PAPER_C, (mx, my), (mx + 5, my - 1))
        pygame.draw.rect(s, EMBER, (mx + 6, my - 2, 2, 2))
    else:
        hx, hy = left + 1, top + 50
        pygame.draw.line(s, PAPER_C, (hx, hy), (hx - 4, hy - 2))
        s.set_at((hx - 5, hy - 3), EMBER)
    return s


def joint_tip(base: pygame.Surface, raised: bool) -> tuple[int, int]:
    """Ponta acesa do baseado no desenho (de onde sai a fumacinha)."""
    bb = base.get_bounding_rect()
    if raised:
        mx, my = mouth(base)
        return mx + 7, my - 2
    return bb.left - 4, bb.top + 47
