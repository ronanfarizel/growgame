"""A saída do atacadão (dia 3), com o boneco do jogo (pedido do Ronan, 23/12): ele sai do galpão de cabeça baixa, olha o crachá, joga na
lata e vai embora; no meio do caminho ergue o rosto para o sol, de olho fechado, e respira. As batidas e as falas ficam em game/cenas_vivas.py. Arte: cenas/patio.png, sem ninguém.

Desenha em 1280x720 (o boneco entra em 3x, como no corredor). As medidas de lugar são em pixels do HUD (640x360).
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import chama, colete, ui
from game.config import ASSETS

ARTE = ASSETS / "png" / "cenas" / "patio.png"
GALPAO, LATA, SOL_PARA, PORTAO = (262, 221), (222, 250), (404, 238), (520, 226)      # onde ele pisa
BOCA_X, BORDA_Y = 232, 414                                    # a boca da lata, já em 1280x720
SOMBRA, CLARO = (214, 216, 232), (255, 244, 224)
SOLTA, BATE, SOME = 0.62, 1.25, 1.62                          # segundos na batida "solta": larga o crachá, bate na borda, cai dentro


@lru_cache(maxsize=1)
def _fundo() -> pygame.Surface:
    return pygame.image.load(str(ARTE)).convert()


@lru_cache(maxsize=1)
def _sombra() -> pygame.Surface:
    from game.corredor import _sombra as sombra
    return sombra(124, 28)


def _k(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def _suave(k: float) -> float:
    return k * k * (3 - 2 * k)


def _meio(a, b, k: float) -> tuple:
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def _boneco(tela, img: pygame.Surface, onde, luz, esquerda: bool) -> None:
    g = pygame.transform.scale_by(pygame.transform.flip(img, True, False) if esquerda else img, 3)
    g.fill((*(round(v) for v in luz), 255), special_flags=pygame.BLEND_RGBA_MULT)
    px, py = round(onde[0] * 2), round(onde[1] * 2)
    s = _sombra()
    tela.blit(s, s.get_rect(center=(px, py - 1)))
    tela.blit(g, g.get_rect(midbottom=(px, py + 4)))


def _na_tela(mao, onde) -> tuple[float, float]:
    """A mão do quadro (virado para a esquerda) na tela."""
    return onde[0] * 2 + 96 - mao[0] * 3, onde[1] * 2 - 284 + mao[1] * 3


def _cracha(tela, x: float, y: float, graus: float = 0.0) -> None:
    """O crachá pendurado pelo cordão em (x, y); girando, (x, y) é o meio dele."""
    c = pygame.Surface((7, 14), pygame.SRCALPHA)
    pygame.draw.line(c, (40, 42, 48), (1, 0), (3, 6))
    pygame.draw.line(c, (40, 42, 48), (5, 0), (3, 6))
    pygame.draw.rect(c, (226, 228, 232), (0, 6, 7, 8))
    pygame.draw.rect(c, (190, 92, 70), (1, 7, 3, 4))
    pygame.draw.line(c, (120, 130, 150), (1, 12), (5, 12))
    c = pygame.transform.scale_by(c, 3)
    if graus:
        c = pygame.transform.rotate(c, graus)
        tela.blit(c, c.get_rect(center=(round(x), round(y))))
    else:
        tela.blit(c, c.get_rect(midtop=(round(x), round(y))))


def _cabisbaixo(tela, t: float) -> None:
    anda = _k(t, 0, 1.7)
    onde = _meio(GALPAO, LATA, anda)
    if anda < 1:
        _boneco(tela, colete.andando(int(t * 6) % 4, True), onde, SOMBRA, True)
        _cracha(tela, onde[0] * 2 - 12 + round(math.sin(t * 9)) * 2, onde[1] * 2 - 146)
        return
    passos = ((1.9, 2.25, "triste", "peito"), (2.35, 2.8, "peito", "olha"), (3.9, 4.4, "olha", "baixa"))
    img, mao = colete.pose("triste")
    for a, b, p, q in passos:
        if t >= a:
            img, mao = colete.pose(p, q, _suave(_k(t, a, b)))
    _boneco(tela, img, onde, SOMBRA, True)
    if t < 2.25:
        _cracha(tela, onde[0] * 2 - 12, onde[1] * 2 - 146)
    else:
        x, y = _na_tela(mao, onde)
        _cracha(tela, x - 2, y)


def _joga(tela, t: float) -> None:
    img, mao = colete.pose("baixa", "arma", _suave(_k(t, 0.05, 0.36)))
    if t >= 0.48:
        img, mao = colete.pose("arma", "solta", _k(t, 0.48, SOLTA))
    if t >= SOLTA:
        img, mao = colete.pose("solta", "estica", _k(t, SOLTA, 0.74))
    if t >= 0.95:
        img, mao = colete.pose("estica", "solto", _suave(_k(t, 0.95, 1.4)))
    if t >= 2.6:
        img = colete.quadro("idle_s_0")
    _boneco(tela, img, LATA, SOMBRA, True)
    if t < SOLTA:
        x, y = _na_tela(mao, LATA)
        _cracha(tela, x, y)
    elif t < BATE:                                            # o arco até a borda
        k = _k(t, SOLTA, BATE)
        x, y = _na_tela(colete.pose("solta")[1], LATA)
        _cracha(tela, x + (BOCA_X + 62 - x) * k, y + (BORDA_Y - 14 - y) * k - math.sin(k * math.pi) * 130, 1 + k * 430)
    elif t < SOME:                                            # quica na borda e cai lá dentro
        k = _k(t, BATE, SOME)
        antes = tela.get_clip()
        tela.set_clip((0, 0, tela.get_width(), BORDA_Y + 8))
        _cracha(tela, BOCA_X + 62 - 70 * k, BORDA_Y - 14 + 70 * k * k - math.sin(min(1.0, k * 1.3) * math.pi) * 54, 71 + k * 260)
        tela.set_clip(antes)


def _embora(tela, t: float, d: float, luz) -> None:
    a, b = _k(t, 0.35, 2.7), _k(t, 4.9, d)
    if t < 0.35:
        return _boneco(tela, colete.quadro("idle_s_0"), LATA, luz, False)
    if a < 1:
        return _boneco(tela, colete.andando(int(t * 7) % 4), _meio(LATA, SOL_PARA, a), luz, False)
    if t < 4.9:
        ergue = _suave(_k(t, 2.9, 3.4)) - _suave(_k(t, 4.4, 4.8))
        img = colete.no_sol(round(2 * ergue), 3.5 <= t < 4.2, ergue > 0.6)
        return _boneco(tela, img, SOL_PARA, luz, False)
    _boneco(tela, colete.andando(int(t * 7) % 4), _meio(SOL_PARA, PORTAO, b), luz, False)


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    base = _fundo().copy()
    if nome == "anda":                                        # o sol toma conta do quadro enquanto ele anda
        forte = chama._suave(cv._entre(t, 0, 3.0))
        c = cv._ponto("saida", 1.0, cv.FOCO["saida"])
        cv.raios(base, c, t, 12, cv.SOL, 0.20 * forte, 0.10)
        cv.brilho(base, c, 200 + 120 * forte, cv.SOL, 0.32 * forte)
        cv.faiscas(base, t, int(20 * forte), 9, cv.SOL, 40)
    else:
        cv.escurece(base, 0.86, (222, 226, 250))
    pygame.transform.scale(base, tela.get_size(), tela)
    if nome == "cabisbaixo":
        _cabisbaixo(tela, t)
    elif nome == "solta":
        if ui.MOVIMENTO and BATE <= t < BATE + 0.18:          # a lata treme com a pancada
            lata = pygame.Rect(122, 404, 214, 268)
            tela.blit(tela.subsurface(lata).copy(), lata.move(2 if int(t * 30) % 2 else -2, 0))
        _joga(tela, t)
    else:
        _embora(tela, t, d, _meio(SOMBRA, CLARO, forte))
        cv.clarao(tela, cv._entre(t, d - 1.1, d) ** 2, (255, 246, 226))
    if nome == "cabisbaixo" and t < 0.5:
        cv.escurece(tela, cv._entre(t, 0, 0.5))


def por_cima(hud, nome: str, t: float) -> None:
    from game import cenas_vivas as cv
    if nome == "solta" and BATE <= t < BATE + 0.5:
        cv._grito(hud, "CLANG", 98, 128, 4, t, (236, 236, 226))
