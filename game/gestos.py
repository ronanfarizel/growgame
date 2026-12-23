"""Os gestos longos do Ronnie, batida por batida: o quadro, quanto dura, o som e o que acontece nela.

Uma tabela por ação: o desenho, o som e as partículas (game/fx.py) leem dela, então acontecem sempre juntos. Quem toca é
game/scenes.py. Os retoques nos quadros são feitos ao carregar, só na memória.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

CINTURA = 62                       # y do quadro de 96x96 em que o tronco vira perna


@dataclass(frozen=True)
class Batida:
    dur: float
    quadro: str                    # "<ação>_<n>"
    som: str = ""                  # toca quando a batida começa
    faz: str = ""                  # o que a cena anima nela: "acende", "traga", "sopra"...


def batida(tabela: list[Batida], t: float) -> tuple[int, float]:
    """(índice da batida em t, quanto dela já passou, de 0 a 1)."""
    for i, b in enumerate(tabela):
        if t < b.dur:
            return i, max(0.0, t) / b.dur
        t -= b.dur
    return len(tabela) - 1, 1.0


def duracao(tabela: list[Batida]) -> float:
    return sum(b.dur for b in tabela)


def tronco(img: pygame.Surface, dy: int) -> pygame.Surface:
    """O mesmo quadro com o tronco dy px mais baixo (negativo: mais alto). Os pés não saem do lugar."""
    w = img.get_width()
    s = img.copy()
    s.fill((0, 0, 0, 0), (0, 0, w, CINTURA + min(0, dy)))
    s.blit(img, (0, max(0, dy)), (0, max(0, -dy), w, CINTURA + min(0, dy)))
    return s


# ---------------------------------------------------------------- fumar
FUMAR = [*(Batida(0.14, f"dichavar_{q}", "dichava" if q == 1 else "") for q in (0, 1, 2, 1, 2, 1, 2)), Batida(0.32, "dichavar_3"),
         Batida(0.6, "fumar_0", "isqueiro", "acende"),
         Batida(0.8, "fumar_1", "", "traga"), Batida(0.9, "fumar_2", "sopro", "sopra"), Batida(0.4, "fumar_3", "", "ponta"),
         Batida(0.7, "fumar_1", "", "traga"), Batida(0.8, "fumar_2", "sopro", "sopra"), Batida(0.5, "fumar_3", "", "solta")]
PONTA = {"fumar_1": (67, 35), "fumar_2": (75, 43), "fumar_3": (68, 71)}       # a brasa em cada quadro
BOCA = (60, 35)

CHAMAS = (("...", ".r.", ".o.", "oo.", "oyo", "oyo", "oyo", ".b."),
          (".r.", ".o.", ".oo", ".oy", "oyo", "oyo", "oyo", ".b."))
CORES = {"r": "#ff5a46", "o": "#ff982c", "y": "#fff49a", "b": "#5a78d8"}
BRASAS = ("#c8401e", "#ff7a1e", "#ffd060")


def sem_nuvem(img: pygame.Surface) -> pygame.Surface:
    """fumar_2 sem a fumaça desenhada: ela sai da boca de verdade (game/fx.py)."""
    s = img.copy()
    s.fill((0, 0, 0, 0), (60, 22, 24, 17))
    for y in (35, 36):                                  # onde a nuvem saía, a barba continua
        for x in (57, 58, 59):
            s.set_at((x, y), img.get_at((x, 34)))
    return s


def chama(img: pygame.Surface, k: int) -> pygame.Surface:
    """fumar_0 com a chama do isqueiro baixa (0) ou alta (1)."""
    s = img.copy()
    s.fill((0, 0, 0, 0), (60, 36, 3, 8))
    for y, linha in enumerate(CHAMAS[k]):
        for x, c in enumerate(linha):
            if c in CORES:
                s.set_at((60 + x, 36 + y), pygame.Color(CORES[c]))
    return s


def brasa(img: pygame.Surface, nome: str, k: int) -> pygame.Surface:
    """A ponta do baseado acendendo (k de 0 a 2)."""
    s, (x, y) = img.copy(), PONTA[nome]
    for dy in (0, 1):
        s.set_at((x - 1, y + dy), pygame.Color(BRASAS[k]))
    return s


# ---------------------------------------------------------------- varrer: três passadas em 1,8 s
PASSADAS = 3
VARRER = [Batida(0.12, "varrer_0"), Batida(0.09, "varrer_1", "varre"), Batida(0.22, "varrer_2", "", "contato"), Batida(0.17, "varrer_3")] * PASSADAS
PALHA = 36                         # do meio do Ronnie até a palha, com a vassoura esticada


def passadas(t: float) -> int:
    """Quantas vezes a palha já encostou no montinho."""
    return sum(1 for b in VARRER[:batida(VARRER, t)[0] + 1] if b.faz == "contato")


GESTOS = {"varrer": VARRER}        # as ações tocadas por GameScene.play que têm tabela
