"""Partículas pequenas das ações do quarto: fumaça, vapor, pó, espuma e gota. Um lugar só para todas.

Cada uma é um disco (ou um ponto) translúcido que sobe ou cai, perde velocidade e some, em até 3 tons. Posição em pixels
da tela do mundo.
"""
from __future__ import annotations

import math
import random

import pygame

# tipo: (vida em s, raio no começo, raio no fim, alfa, força para cima (-) ou para baixo (+) em px/s², freio por s, tons do novo ao velho)
TIPOS = {
    "fumaca": (1.5, 1.6, 6.5, 128, -16, 1.6, ("#f2f1ec", "#d6d5d2", "#b4b3b6")),
    "fio": (1.0, 1.0, 1.6, 144, -14, 1.2, ("#e6e5e0", "#c8c7c6", "#b0afb2")),
    "vapor": (1.1, 1.5, 4.0, 160, -20, 1.2, ("#fbfaf6", "#eeece6", "#dcdad6")),
    "po": (0.45, 1.5, 3.0, 160, 40, 2.5, ("#cdb490", "#b09670", "#927a5a")),
    "grao": (0.40, 1.0, 1.0, 255, 260, 0.6, ("#8a7050", "#7a6246", "#6a543c")),
    "espuma": (0.60, 1.6, 2.4, 240, -14, 2.0, ("#ffffff", "#eef8ff", "#d2ecfb")),
    "folha": (0.60, 1.0, 1.0, 255, 220, 2.4, ("#8fb84a", "#6f9a3c", "#56782f")),
    "gota": (0.45, 1.0, 1.0, 255, 320, 0.2, ("#e4f6ff", "#9ed8f6", "#7cc4f0")),
}
ONDULA = ("fumaca", "fio", "vapor")            # estas balançam enquanto sobem
_discos: dict = {}


def _disco(raio: int, cor: str, alfa: int) -> pygame.Surface:
    """Raio 1 é um ponto de 2x2; daí para cima, um disco."""
    k = (raio, cor, alfa)
    if k not in _discos:
        lado = 2 if raio == 1 else raio * 2 + 1
        s = _discos[k] = pygame.Surface((lado, lado), pygame.SRCALPHA)
        rgba = (*pygame.Color(cor)[:3], alfa)
        s.fill(rgba) if raio == 1 else pygame.draw.circle(s, rgba, (raio, raio), raio)
    return _discos[k]


class Fx:
    def __init__(self, semente: int = 7) -> None:
        self.p: list[list] = []                   # [tipo, x, y, vx, vy, idade, vida, fase do balanço, escala]
        self.rnd = random.Random(semente)

    def solta(self, tipo: str, x: float, y: float, vx: float = 0.0, vy: float = 0.0, n: int = 1, abre: float = 0.0,
              escala: float = 1.0) -> None:
        """n partículas em (x, y), cada uma com a velocidade variando até `abre` px/s."""
        u = self.rnd.uniform
        for _ in range(n):
            self.p.append([tipo, x, y, vx + u(-abre, abre), vy + u(-abre, abre), 0.0, TIPOS[tipo][0] * u(0.8, 1.2),
                           u(0, math.tau), escala])

    def update(self, dt: float) -> None:
        for q in self.p:
            _vida, _r0, _r1, _a, forca, freio, _tons = TIPOS[q[0]]
            q[5] += dt
            if q[0] in ONDULA:
                q[3] += math.sin(q[5] * 4 + q[7]) * 22 * dt
            q[3] -= q[3] * min(1.0, freio * dt)
            q[4] += (forca - q[4] * freio) * dt
            q[1] += q[3] * dt
            q[2] += q[4] * dt
        self.p = [q for q in self.p if q[5] < q[6]]

    def draw(self, surf) -> None:
        for tipo, x, y, _vx, _vy, idade, vida, _fase, escala in self.p:
            _vida, r0, r1, alfa, _forca, _freio, tons = TIPOS[tipo]
            k = idade / vida
            a = min(255, round(alfa * min(1.0, k * 10 + 0.3) * min(1.0, (1 - k) * 1.8) / 16) * 16)    # em degraus: cache curto
            if a <= 0:
                continue
            raio = max(1, round((r0 + (r1 - r0) * k) * escala))
            px, py = round(x), round(y)
            d = _disco(raio, tons[min(len(tons) - 1, int(k * len(tons)))], a)
            surf.blit(d, (px - d.get_width() // 2, py - d.get_height() // 2))
            if raio >= 3 and k < 0.6:                                  # a parte de cima pega a luz
                c = _disco(raio // 2, tons[0], a)
                surf.blit(c, (px - raio // 4 - c.get_width() // 2, py - raio // 3 - c.get_height() // 2))
