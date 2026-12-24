"""O que as cenas da primeira colheita e da primeira venda têm em comum: o boneco iluminado pelo lugar (luz de fora, contorno de luz e
chama), a fumaça, a poeira e a sombra. Tudo em blocos do tamanho do pixel do boneco: nada liso, nada transparente por cima dele.

De longe, cenas/pose_<nome> (112x96, a sola encostada embaixo) entra 5x; de perto, cenas/perto_<nome> (70x65, do peito para cima) entra 10x
e o lugar 4x: a câmera chega duas vezes mais perto. A tela é 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import ui
from game.config import ASSETS

PASTA = ASSETS / "png" / "cenas"
W, H = 1280, 720
Z, ZP = 5, 10
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
# nome -> (cor do lugar, contorno de luz do lado direito, foco no quadro (x, y, raio, cor) ou None)
LUZ = {
    "tarde": ((255, 240, 214), (255, 236, 170), None),
    "ouro": ((255, 232, 190), (255, 244, 176), None),
    "por": ((246, 178, 146), (255, 190, 104), None),
    "lua": ((158, 160, 206), (176, 200, 255), None),
    "chama_0": ((104, 104, 150), None, (68, 40, 62, (255, 206, 140))),
    "chama_1": ((104, 104, 150), None, (68, 40, 50, (255, 196, 128))),
    "brasa_0": ((132, 134, 186), (150, 176, 240), (60, 42, 20, (255, 170, 110))),
    "brasa_1": ((132, 134, 186), (150, 176, 240), (60, 42, 32, (255, 184, 120))),
    "brasa_2": ((132, 134, 186), (150, 176, 240), (60, 42, 46, (255, 200, 136))),
    "luar": ((204, 198, 222), (190, 212, 255), None),
    "monitor": ((92, 98, 146), (150, 240, 220), (112, 34, 92, (190, 240, 228))),
    "monitor_perto": ((104, 110, 156), (150, 240, 220), (78, 30, 74, (206, 246, 234))),
    "ouro_perto": ((236, 190, 130), (255, 240, 150), (78, 30, 80, (255, 244, 196))),
    "pago": ((255, 222, 164), (255, 236, 140), None),
    "normal": ((255, 246, 232), None, None),
    "aurora": ((166, 170, 216), (196, 206, 255), None),
    "giro_0": ((206, 152, 178), (255, 92, 92), None),                 # a viatura lá embaixo: vermelho e azul
    "giro_1": ((140, 160, 232), (92, 152, 255), None),
    "espia_0": ((150, 142, 188), (255, 120, 110), (72, 22, 40, (255, 176, 164))),      # a luz que sai do olho mágico
    "espia_1": ((138, 150, 204), (120, 170, 255), (72, 22, 40, (176, 206, 255))),
    "lente_0": ((255, 208, 192), None, None),                         # os policiais, dentro do olho mágico
    "lente_1": ((198, 210, 255), None, None),
    "porta": ((172, 172, 210), (255, 240, 206), None),
}


def k(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def suave(x: float) -> float:
    return x * x * (3 - 2 * x)


def passo(t: float, por_segundo: float) -> int:
    """O quadro da animação; parado com o movimento reduzido."""
    return int(t * por_segundo) if ui.MOVIMENTO else 0


def anda(t: float) -> float:
    return t if ui.MOVIMENTO else 0.0


def parado(t: float, em: float) -> float:
    """O tempo, ou um instante fixo com o movimento reduzido."""
    return t if ui.MOVIMENTO else em


# ---------------------------------------------------------------- lugar e boneco
@lru_cache(maxsize=24)
def lugar(nome: str, corte: tuple | None = None) -> pygame.Surface:
    img = pygame.image.load(str(PASTA / f"{nome}.png")).convert()
    return pygame.transform.scale(img.subsurface(corte) if corte else img, (W, H))


@lru_cache(maxsize=None)
def quadro(nome: str) -> pygame.Surface:
    return pygame.image.load(str(PASTA / f"{nome}.png")).convert_alpha()


# o que não escurece com o quarto: a brasa e a parte branca (ou vermelha) dos olhos. No quadro: (x, y, largura, altura)
VIVOS = {"perto_puxa": ((58, 41, 4, 3),), "perto_meio": ((27, 28, 9, 2), (42, 28, 7, 2)), "perto_brisa": ((27, 28, 8, 2), (42, 28, 7, 2)),
         "pose_brisa": ((25, 26, 8, 2), (36, 25, 5, 2)), "pose_ri": ((25, 26, 8, 2), (36, 25, 5, 2))}


def _brilha(nome: str, x: int, y: int, c) -> bool:
    return any(a <= x < a + w and b <= y < b + h for a, b, w, h in VIVOS.get(nome, ())) and c.r > 200 and c.r > c.g * 1.25


@lru_cache(maxsize=96)
def iluminado(nome: str, luz: str, z: int, esquerda: bool = False) -> pygame.Surface:
    img, (cor, borda, foco) = quadro(nome).copy(), LUZ[luz]
    if esquerda:
        img = pygame.transform.flip(img, True, False)
    w, h = img.get_size()
    fonte = img.copy()
    for y in range(h):
        for x in range(w):
            c = fonte.get_at((x, y))
            if not c.a or _brilha(nome, x, y, c):
                continue
            m = cor
            if foco:
                fx, fy, raio, quente = foco
                q = min(5, math.ceil(max(0.0, 1 - math.hypot(x - fx, y - fy) / raio) * 5)) / 5      # degraus limpos, sem pontilhado
                m = tuple(a + (b - a) * q for a, b in zip(cor, quente))
            novo = [c[i] * m[i] / 255 for i in range(3)]
            if borda and h - y > 4 and any(x + n >= w or not fonte.get_at((x + n, y)).a for n in (1, 2)):
                novo = [a + (b - a) * 0.42 for a, b in zip(novo, borda)]
            img.set_at((x, y), (*(round(v) for v in novo), c.a))
    return pygame.transform.scale_by(img, z)


@lru_cache(maxsize=8)
def _sombra(w: int, z: int) -> pygame.Surface:
    s = pygame.Surface((w, max(5, w // 9)), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (22, 14, 20, 96), s.get_rect())
    return pygame.transform.scale_by(s, z)


def sombra(tela, x: int, y: int, w: int, z: int = Z) -> None:
    s = _sombra(w, z)
    tela.blit(s, s.get_rect(center=(x, y)))


def pose(tela, nome: str, x: int, chao: int, luz: str, ar: int = 0, corte: int = 64) -> tuple[int, int]:
    """O boneco inteiro com a sola no chão. `x` é o meio do quadro; com `ar`, do `corte` para cima ele sobe 1 bloco (respira). Devolve o
    canto dele na tela."""
    img = iluminado(f"pose_{nome}", luz, Z)
    w, h, c = *img.get_size(), corte * Z
    canto = x - w // 2, chao - h
    if ar:
        tela.blit(img, (canto[0], canto[1] + c - Z), (0, c - Z, w, h))
        tela.blit(img, (canto[0], canto[1] - Z), (0, 0, w, c))
    else:
        tela.blit(img, canto)
    return canto


def perto(tela, nome: str, x: int, luz: str, dy: int = 0) -> tuple[int, int]:
    """O boneco do peito para cima, cortado pela borda de baixo da tela."""
    img = iluminado(f"perto_{nome}", luz, ZP)
    canto = x, H - img.get_height() + 10 + dy * ZP
    tela.blit(img, canto)
    if dy < 0:                                                # subiu: a última linha estica até a borda
        tela.blit(pygame.transform.scale(img.subsurface((0, img.get_height() - ZP, img.get_width(), ZP)), (img.get_width(), -dy * ZP)),
                  (x, canto[1] + img.get_height()))
    return canto


PALPEBRAS = ((28, 23, 8, 7), (42, 23, 6, 7))                  # os olhos de perto: (x, y, largura, altura)


def pisca(tela, canto, nome: str, luz: str, t: float, periodo: float = 3.1) -> None:
    if not ui.MOVIMENTO or t % periodo > 0.13:
        return
    pele = iluminado(f"perto_{nome}", luz, ZP).get_at((26 * ZP + 5, 27 * ZP + 5))
    for x, y, w, h in PALPEBRAS:
        tela.fill(pele, (canto[0] + x * ZP, canto[1] + y * ZP, w * ZP, h * ZP))
        tela.fill((58, 28, 26), (canto[0] + x * ZP, canto[1] + (y + 5) * ZP, w * ZP, ZP))


# ---------------------------------------------------------------- efeitos em blocos
@lru_cache(maxsize=256)
def _bola(r: int, cor: tuple, z: int) -> pygame.Surface:
    s = pygame.Surface((r * 2 + 1, r * 2 + 1), pygame.SRCALPHA)
    for y in range(r * 2 + 1):
        for x in range(r * 2 + 1):
            if (x - r) ** 2 + (y - r) ** 2 <= r * r + r * 0.6:
                s.set_at((x, y), cor)
    return pygame.transform.scale_by(s, z)


def fumaca(tela, bolas, tons, z: int) -> None:
    """`bolas` = (x, y, raio em blocos), da mais velha para a mais nova. Primeiro a massa toda no tom escuro, depois cada bola com o seu
    claro em cima e à direita, de onde vem a luz: dá volume sem degradê."""
    cheias = [(round(x / z), round(y / z), r) for x, y, r in bolas if r > 0]
    for x, y, r in cheias:
        tela.blit(_bola(r, tons[0], z), ((x - r) * z, (y - r) * z))
    for x, y, r in cheias:
        if r > 1:
            tela.blit(_bola(r - 1, tons[1], z), ((x - r + 1) * z, (y - r) * z))
        if r > 2 and len(tons) > 2:
            n = max(1, r // 2)
            tela.blit(_bola(n, tons[2], z), ((x + 1 - n + r // 3) * z, (y - n - r // 3) * z))


def faixa(tela, x: float, y: float, w: int, cor, z: int) -> None:
    """Um fiapo de fumaça parado no ar: ondula, gordo no meio e fino nas pontas."""
    x, y = round(x / z), round(y / z)
    for n in range(w):
        gordo = 1 + round(2.2 * math.sin(math.pi * (n + 0.5) / w))
        meio = round(1.6 * math.sin(n * 0.42 + x))
        tela.fill(cor, ((x + n) * z, (y + meio - gordo // 2) * z, z, gordo * z))


def poeira(tela, t: float, area, cor, n: int, z: int = Z) -> None:
    """Pontinhos boiando na luz da janela, dentro do paralelogramo `area` = (x, y, largura, altura, quanto desvia embaixo)."""
    if not ui.MOVIMENTO:
        return
    x0, y0, w, h, desvio = area
    for i in range(n):
        q = (i * 0.381 + t * (0.02 + i % 5 * 0.006)) % 1
        x = x0 + (i * 0.618 % 1) * w + desvio * q + 12 * math.sin(t * 0.7 + i)
        if math.sin(t * 1.3 + i * 2.1) > -0.4:
            tela.fill(cor, (round(x / z) * z, round((y0 + h * q) / z) * z, z, z))


def estrela(tela, x: float, y: float, tam: int, cor, z: int = Z) -> None:
    """O brilho de pixel: uma cruz de braços iguais."""
    cx, cy = round(x / z) * z, round(y / z) * z
    for n in range(-tam, tam + 1):
        c = (255, 255, 244) if abs(n) <= tam // 2 else cor
        tela.fill(c, (cx + n * z, cy, z, z))
        tela.fill(c, (cx, cy + n * z, z, z))


BARRA = 56                                     # as faixas de cinema, em cima e embaixo: a legenda mora na de baixo


def barras(tela, sobe: int = 0) -> None:
    """Faixas pretas de cinema. `sobe` levanta o quadro, para o pé e a sombra aparecerem inteiros em cima da faixa."""
    if sobe:
        tela.scroll(0, -sobe)
    tela.fill((0, 0, 0), (0, 0, W, BARRA))
    tela.fill((0, 0, 0), (0, H - BARRA, W, BARRA))


def escuro(tela, q: float) -> None:
    v = round(255 * max(0.0, min(1.0, q)) / 17) * 17
    if v < 255:
        tela.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)


def troca(tela, a: str, b: str, q: float) -> None:
    """Um lugar vira o outro em oito degraus (a tarde caindo)."""
    tela.blit(lugar(a), (0, 0))
    q = round(q * 8) / 8
    if q > 0:
        img = lugar(b)
        img.set_alpha(round(255 * q))
        tela.blit(img, (0, 0))
        img.set_alpha(None)
