"""Personagem: movimento alinhado à tela, colisão com a grade e animação."""
from __future__ import annotations

import math

from game.config import PLAYER_SPEED
from game.iso import SCREEN_DIRS


class Player:
    def __init__(self, pos) -> None:
        self.x, self.y = float(pos[0]), float(pos[1])
        self.facing = "s"
        self.moving = False
        self.anim_t = 0.0

    @property
    def frame(self) -> int:
        return int(self.anim_t * 6) % 2 if self.moving else 0

    def update(self, dt: float, held: set[str], blocked) -> None:
        dx = dy = 0.0
        for d in ("n", "s", "l", "o"):
            if d in held:
                vx, vy = SCREEN_DIRS[d]
                dx += vx
                dy += vy
        self.moving = bool(dx or dy)
        if not self.moving:
            self.anim_t = 0.0
            return
        n = math.hypot(dx, dy)
        dx, dy = dx / n * PLAYER_SPEED * dt, dy / n * PLAYER_SPEED * dt
        # direção do sprite: a última tecla de direção que está apertada manda
        for d in ("l", "o", "n", "s"):
            if d in held:
                self.facing = d
        # anda por eixo para deslizar nas paredes e móveis
        r = 0.25    # "raio" dos pés
        if not self._hits(self.x + dx, self.y, r, blocked):
            self.x += dx
        if not self._hits(self.x, self.y + dy, r, blocked):
            self.y += dy
        self.anim_t += dt

    @staticmethod
    def _hits(x: float, y: float, r: float, blocked) -> bool:
        for ox in (-r, r):
            for oy in (-r, r):
                if blocked(math.floor(x + ox), math.floor(y + oy)):
                    return True
        return False

    def dist_to_tile(self, c: int, r: int) -> float:
        return math.dist((self.x, self.y), (c + 0.5, r + 0.5))
