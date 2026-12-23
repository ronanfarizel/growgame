"""Os quadros do Ronnie que só a abertura usa (game/abertura.py), montados em cima do boneco do jogo: levando a caixa no atacadão, com as
luvas da ilustração antiga, e em pé no ônibus, de moletom, com a mão na alça. Rosto, cabelo e tamanho são os do boneco."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import colete
from game.config import ASSETS

LUVA = ((38, 40, 46), (74, 78, 86), (104, 109, 118))
PAPELAO = {"luz": (226, 176, 116), "frente": (196, 142, 86), "sombra": (160, 110, 64), "contorno": (78, 48, 30), "fita": (232, 206, 160)}
MOLETOM = ((12, 12, 16), (26, 26, 31), (36, 36, 43), (50, 50, 60))
CAIXA = (24, 18)                             # largura e altura da frente; em cima dela vão 5 linhas de tampa
SEGURA, ESTENDE = (30, 78), (44, 62)         # braço e antebraço com a caixa no peito; e largando no palete


@lru_cache(maxsize=1)
def caixa() -> pygame.Surface:
    w, h = CAIXA
    s = pygame.Surface((w, h + 5), pygame.SRCALPHA)
    s.fill(PAPELAO["frente"], (0, 5, w, h))
    s.fill(PAPELAO["luz"], (0, 0, w, 5))
    s.fill(PAPELAO["sombra"], (1, h + 1, w - 2, 3))
    s.fill(PAPELAO["fita"], (w // 2 - 2, 0, 4, 10))
    pygame.draw.line(s, PAPELAO["contorno"], (0, 5), (w - 1, 5))
    pygame.draw.rect(s, PAPELAO["contorno"], s.get_rect(), 1)
    s.fill(PAPELAO["sombra"], (4, 15, 5, 1))                          # um risco no papelão
    return s


def _enluva(img: pygame.Surface, area: pygame.Rect) -> None:
    """A pele da mão vira a luva cinza."""
    for y in range(max(0, area.top), min(img.get_height(), area.bottom)):
        for x in range(max(0, area.left), min(img.get_width(), area.right)):
            c = img.get_at((x, y))
            if c.a and c.r > 100 and c.r - c.b > 40 and c.r > c.g * 1.2 and c.b > c.r * 0.26:      # o laranja do colete não
                luz = c.r + c.g + c.b
                img.set_at((x, y), LUVA[0 if luz < 260 else 1 if luz < 500 else 2])


@lru_cache(maxsize=64)
def _tronco(braco: int, ante: int, frente: int, com_caixa: bool) -> pygame.Surface:
    """O perfil parado com os braços na caixa, num quadro de 96 px de largura (a caixa passa da borda do boneco)."""
    img, (mx, my) = colete._montado(braco, ante, 0, 0, frente, "punho")
    out = pygame.Surface((96, 96), pygame.SRCALPHA, 32)
    corpo = img.copy()
    if com_caixa:                                                     # atrás do braço da frente, na frente do peito
        sem = colete._inclina(colete._sem_braco(), frente) if frente else colete._sem_braco()
        out.blit(sem, (0, 0))
        out.fill((0, 0, 0, 0), (41, 58, 23, 15))                      # a outra mão está do lado de lá da caixa, não solta
        out.blit(caixa(), (round(mx) - 4, round(my) - 17))
        braco_so = img.copy()
        for y in range(96):
            for x in range(64):
                if braco_so.get_at((x, y)) == sem.get_at((x, y)):
                    braco_so.set_at((x, y), (0, 0, 0, 0))
        _enluva(braco_so, pygame.Rect(round(mx) - 6, round(my) - 6, 13, 13))
        out.blit(braco_so, (0, 0))
    else:
        _enluva(corpo, pygame.Rect(round(mx) - 6, round(my) - 6, 13, 13))
        _enluva(corpo, pygame.Rect(41, 58, 23, 15))
        out.blit(corpo, (0, 0))
    return out


def carrega(passo: int | None = None) -> pygame.Surface:
    """Com a caixa no peito; andando, as pernas são as do andar do boneco e o corpo sobe e desce com elas."""
    return _andando(passo) if passo is not None else _tronco(*_passo4(*SEGURA), 0, True)


def _passo4(a: float, b: float) -> tuple[int, int]:
    return round(a / 4) * 4, round(b / 4) * 4


@lru_cache(maxsize=4)
def _andando(n: int) -> pygame.Surface:
    pernas, tronco = colete.quadro(f"l_{n}"), _tronco(*_passo4(*SEGURA), 0, True)
    out = pygame.Surface((96, 96), pygame.SRCALPHA, 32)
    out.blit(pernas, (0, 72), (0, 72, 64, 24))
    for y in range(72, 80):                                           # a mão do andar não desce até a perna
        for x in range(64):
            if colete._pele(out.get_at((x, y))):
                out.set_at((x, y), (0, 0, 0, 0))
    out.blit(tronco, (0, 0), (0, 0, 96, 74))
    return out


def larga(k: float) -> pygame.Surface:
    """Do peito até o palete: os braços esticam e o tronco vai junto."""
    a, b = (p + (q - p) * k for p, q in zip(SEGURA, ESTENDE))
    return _tronco(*_passo4(a, b), round(3 * k), True)


def recolhe(k: float) -> pygame.Surface:
    a, b = (p + (q - p) * k for p, q in zip(ESTENDE, (0, 12)))
    return _tronco(*_passo4(a, b), round(3 * (1 - k)), False)


def onde_larga() -> tuple[int, int]:
    """O canto da caixa em larga(1), no quadro de 96x96."""
    _img, (mx, my) = colete._montado(*_passo4(*ESTENDE), 0, 0, 3, "punho")
    return round(mx) - 4, round(my) - 17


@lru_cache(maxsize=None)
def de_luva(nome: str) -> pygame.Surface:
    img = colete.quadro(nome).copy()
    _enluva(img, pygame.Rect(0, 60, 64, 18))
    return img


MAO_ALCA = (50, 14)                          # onde a mão fecha na alça, no quadro do boneco de frente


@lru_cache(maxsize=2)
def na_alca(olho_fechado: bool = False) -> pygame.Surface:
    """De frente, de moletom e mochila, com o braço direito da tela erguido até a alça."""
    base = pygame.image.load(str(ASSETS / "png" / "player" / "moletom_idle_s_0.png"))
    out = pygame.Surface((64, 96), pygame.SRCALPHA, 32)
    out.blit(base, (0, 0))
    for y in range(47, 80):                                           # tira o braço que está solto
        for x in range(42, 64):
            out.set_at((x, y), (0, 0, 0, 0))
        if y < 72 and out.get_at((41, y)).a:
            out.set_at((41, y), MOLETOM[0])
    if olho_fechado:
        _fecha_olhos(out)
    ombro, cotovelo, mao = (43.0, 48.5), (51.5, 39.0), (MAO_ALCA[0], MAO_ALCA[1] + 4.0)
    manga, pele = set(), set()
    colete._tubo(manga, ombro, cotovelo, 6.0, 5.2)
    colete._tubo(manga, cotovelo, (mao[0], mao[1] + 5), 5.2, 3.9)
    colete._tubo(pele, (mao[0], mao[1] + 5), mao, 2.2, 2.4)
    for x, y in pele - manga:
        out.set_at((x, y), colete.PELE[1])
    for x, y in manga:
        borda = any((x + i, y + j) not in manga for i, j in colete.LADOS)
        if x < 41 and y > 44:                                         # por dentro do peito, o moletom é o do boneco
            continue
        dentro = x < 44 and y > 44
        out.set_at((x, y), MOLETOM[1 if borda and dentro else 0 if borda else 3 if (x - 3, y - 1) not in manga else 1 if (x + 3, y + 1) not in manga else 2])
    punho = set()
    colete._tubo(punho, (mao[0] - 1.2, mao[1] - 2), (mao[0] + 1.2, mao[1] - 2), 3.6, 3.6)
    colete._pinta_mao(out, punho, [(mao[0] - 2 + n, mao[1] - 2 + j) for n in (0, 2, 4) for j in (-1, 0)])
    return out


def _fecha_olhos(img: pygame.Surface) -> None:
    for x0, x1 in ((25, 30), (35, 40)):                               # a pálpebra desce e fica só o risco dos cílios
        img.fill((236, 136, 106), (x0, 26, x1 - x0, 2))
        img.fill((69, 30, 19), (x0, 28, x1 - x0, 1))


def ombros(img: pygame.Surface, cheio: bool, pisca: bool) -> pygame.Surface:
    """De frente: o peito enche (sobe 1 px da cintura para cima) antes de ele bufar; pisca = olhos fechados."""
    out = img.copy()
    if pisca:
        _fecha_olhos(out)
    if cheio:
        cima = out.subsurface((0, 0, out.get_width(), 58)).copy()
        out.fill((0, 0, 0, 0), (0, 0, out.get_width(), 57))
        out.blit(cima, (0, 0), (0, 1, out.get_width(), 57))
    return out


@lru_cache(maxsize=16)
def balanca(img: pygame.Surface, quanto: int) -> pygame.Surface:
    """O corpo acompanha a curva do ônibus: os pés ficam, a cabeça e a mão na alça vão."""
    return colete._inclina(img, quanto) if quanto else img
