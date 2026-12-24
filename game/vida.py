"""A vida do quarto quando ninguém faz nada: o vento na cortina e as manias do Ronnie parado.

Só desenho: nada aqui muda o jogo, trava a mão nem vira o Ronnie de verdade, e qualquer tecla corta a mania na hora.
Com o movimento reduzido (Opções) fica tudo quieto.
"""
from __future__ import annotations

import math
import random

import pygame

from game import gestos, ui

# ---------------------------------------------------------------- a cortina do apê (ela está pintada na parede: game/scenes.py bg)
CORTINA = pygame.Rect(0, 0, 44, 116)              # tamanho do recorte
LUGAR = (524, 108)                                # canto dele no fundo do quarto
VENTO = 7                                         # até onde a barra anda, em px
LACO = 62                                         # a altura do laço que prende o pano na parede
_pano: list = []                                  # [(o fundo, o pano recortado dele)]: o de dia e o de noite


def _recorte(fundo: pygame.Surface, dia: pygame.Surface, x: int, y: int) -> pygame.Surface:
    """Só o pano: onde a cortina é vermelha no fundo de dia (à noite ela escurece), sem a parede e sem a vista."""
    s = pygame.Surface(CORTINA.size, pygame.SRCALPHA)
    for j in range(CORTINA.h):
        for i in range(CORTINA.w):
            if dia.get_rect().collidepoint(x + i, y + j):
                c = dia.get_at((x + i, y + j))
                if c.r > c.g * 1.5 + 6 and c.r > c.b * 1.25 + 4 and c.g < 90:
                    s.set_at((i, j), fundo.get_at((x + i, y + j)))
    return s


def sopro(t: float) -> float:
    """A força do vento (0 a 1): vem em lufadas, com calmaria no meio."""
    return max(0.0, math.sin(t * 0.45) * 0.7 + math.sin(t * 0.17 + 1) * 0.5) * (0.65 + 0.35 * math.sin(t * 2.6))


def cortina(surf, fundo: pygame.Surface, dia: pygame.Surface, canto: tuple[int, int], t: float) -> None:
    """O pano balançando para dentro da janela: preso em cima, solto na barra."""
    if not ui.MOVIMENTO:
        return
    pano = next((p for f, p in _pano if f is fundo), None)
    if pano is None:
        pano = _recorte(fundo, dia, *LUGAR)
        _pano[:] = [*_pano[-1:], (fundo, pano)]
    forca, x0, y0 = sopro(t), canto[0] + LUGAR[0], canto[1] + LUGAR[1]
    for y in range(12, CORTINA.h, 4):
        if y < LACO:                              # a barriga enche entre o varão e o laço
            dx = round(VENTO * 0.6 * forca * math.sin(math.pi * y / LACO))
        else:                                     # do laço para baixo, a barra voa e ondula
            k = (y - LACO) / (CORTINA.h - LACO)
            dx = round(forca * k * (VENTO + 1.5 * math.sin(t * 5 - k * 4)))
        if dx > 0:
            surf.blit(pano, (x0 + dx, y0 + y), (0, y, CORTINA.w, 4))


# ---------------------------------------------------------------- as manias: (segundos, lado, tronco para baixo, pé levantado)
MANIAS = {
    "olha": ((0.9, "l", 0, 0), (0.25, "s", 0, 0), (0.9, "o", 0, 0)),
    "pe": ((0.16, "s", 0, 1), (0.16, "s", 0, 0)) * 5,
    "espreguica": ((0.35, "s", 1, 0), (0.12, "s", 0, 0), (0.75, "s", -2, 0), (0.12, "s", -1, 0), (0.30, "s", 1, 0)),
}
ESPERA = (7.0, 13.0)                              # segundos parado antes de cada mania


class Manias:
    def __init__(self, semente: int = 11) -> None:
        self.rnd = random.Random(semente)
        self.nome: str | None = None
        self.ultima = ""
        self.t = 0.0
        self.falta = self.rnd.uniform(*ESPERA)
        self._feitos: dict = {}

    def corta(self) -> None:
        self.nome = None
        self.falta = self.rnd.uniform(*ESPERA)

    def update(self, dt: float, parado: bool) -> None:
        if not parado or not ui.MOVIMENTO:
            if self.nome or self.falta < ESPERA[0]:
                self.corta()
            return
        if self.nome is None:
            self.falta -= dt
            if self.falta <= 0:
                self.nome = self.ultima = self.rnd.choice([m for m in MANIAS if m != self.ultima])
                self.t = 0.0
            return
        self.t += dt
        if self.t >= sum(p[0] for p in MANIAS[self.nome]):
            self.corta()

    def quadro(self, idle, t: float) -> pygame.Surface | None:
        """O Ronnie no meio da mania; None quando não tem nenhuma. idle(lado, t) devolve ele parado."""
        if self.nome is None:
            return None
        resto = self.t
        for dur, lado, dy, pe in MANIAS[self.nome]:
            if resto < dur:
                break
            resto -= dur
        img = idle(lado, t if lado != "s" else 0.0)
        if not dy and not pe:
            return img
        k = (id(img), dy, pe)
        if k not in self._feitos:
            self._feitos[k] = bate_o_pe(img) if pe else gestos.tronco(img, dy)
        return self._feitos[k]


def bate_o_pe(img: pygame.Surface) -> pygame.Surface:
    """A ponta de um dos pés 2 px mais alta; o resto dele não se mexe."""
    bb = img.get_bounding_rect()
    pe = pygame.Rect(bb.centerx, bb.bottom - 6, bb.right - bb.centerx, 6)
    s = img.copy()
    s.fill((0, 0, 0, 0), pe)
    s.blit(img, (pe.x, pe.y - 1), pe)
    return s
