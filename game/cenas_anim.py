"""Como os cartões da história se mexem: cada cena tem uma sequência de (quadro, segundos), não um loop igual.

A pessoa fica parada quase o tempo todo, pisca rápido e de vez em quando bufa. O ônibus balança, com a cidade
passando nas janelas: cenas/onibus_cidade.png, que rola atrás dos vidros (transparentes nos quadros do ônibus).
Cena sem sequência aqui alterna os quadros como antes.
"""
from __future__ import annotations

import math

import pygame

from game.config import ASSETS, INTERNAL_W

PADRAO = 0.32                    # segundos por quadro, sem sequência própria
SEQUENCIAS = {
    # atacadão: 1 = parado, 2 = piscando, 0 = bufando, 3 = enxugando a testa
    "atacadao": [(1, 1.6), (2, 0.14), (1, 1.1), (0, 0.8), (1, 1.2), (2, 0.14), (1, 0.8), (3, 1.1)],
    # 0 = olhos abertos, 1 = piscando, 2 = bufando
    "onibus": [(0, 2.2), (1, 0.14), (0, 1.4), (2, 0.8), (0, 1.8), (1, 0.12), (0, 0.16), (1, 0.12)],
    "elevador": [(0, 1.6), (1, 0.14), (0, 1.0), (2, 1.5), (0, 0.8), (1, 0.14)],      # 2 = olha o andar
}
CIDADE = "onibus_cidade"
CIDADE_PX_S = 90                 # velocidade da rua (px do HUD por segundo)
CIDADE_Y = 0


def quadro(nome, n: int, t: float) -> int:
    """Que quadro mostrar no segundo t, com n quadros desenhados. Os que faltam na arte são pulados."""
    if n <= 1:
        return 0
    seq = [(q, s) for q, s in SEQUENCIAS.get(nome, []) if q < n]
    if len({q for q, _ in seq}) < 2:
        return int(t / PADRAO) % n
    t %= sum(s for _, s in seq)
    for q, s in seq:
        if t < s:
            return q
        t -= s
    return seq[-1][0]


def balanco(nome, t: float) -> int:
    """O ônibus sacode: 1 px para cima, sem ritmo certo, com um buraco na rua de vez em quando."""
    if not str(nome).startswith("onibus"):
        return 0
    if t % 5.3 < 0.12:
        return -2
    return -1 if math.sin(t * 7.1) + math.sin(t * 11.7) > 0.7 else 0


_cidade: list = []


def cidade() -> pygame.Surface | None:
    if not _cidade:
        p = ASSETS / "png" / "cenas" / f"{CIDADE}.png"
        _cidade.append(pygame.image.load(str(p)).convert() if p.exists() else None)
    return _cidade[0]


def desenhar(hud, nome, frames: list[pygame.Surface], t: float) -> None:
    img = frames[quadro(nome, len(frames), t)]
    rua = cidade() if str(nome).startswith("onibus") else None
    hud.fill((14, 16, 22))
    if rua is not None and img.get_flags() & pygame.SRCALPHA:
        x = -(int(t * CIDADE_PX_S) % rua.get_width())
        while x < INTERNAL_W:
            hud.blit(rua, (x, CIDADE_Y))
            x += rua.get_width()
    hud.blit(img, (0, balanco(nome, t)))
