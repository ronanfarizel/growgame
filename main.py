"""GrowGame: protótipo de cultivo indoor em pixel art isométrica.

Rodar:  .venv\\Scripts\\python main.py
"""
from __future__ import annotations

import os
import sys

import pygame

from game.config import INTERNAL_W, INTERNAL_H, SCALE, FPS, TITLE, SCREENS
from game.scenes import GameScene, Scene


class Game:
    def __init__(self, headless: bool = False) -> None:
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.window = pygame.display.set_mode((INTERNAL_W * SCALE, INTERNAL_H * SCALE))
        self.canvas = pygame.Surface((INTERNAL_W, INTERNAL_H))
        self.clock = pygame.time.Clock()
        self.running = True
        self.scenes: list[Scene] = []
        self.push(GameScene(self))

    # ---------- pilha de cenas ----------
    def push(self, scene: Scene) -> None:
        self.scenes.append(scene)

    def pop(self) -> None:
        if len(self.scenes) > 1:
            self.scenes.pop()

    def to_internal(self, pos) -> tuple[int, int]:
        ww, wh = self.window.get_size()
        return int(pos[0] * INTERNAL_W / ww), int(pos[1] * INTERNAL_H / wh)

    # ---------- um quadro ----------
    def step(self, events, dt: float) -> None:
        for ev in events:
            if ev.type == pygame.QUIT:
                self.running = False
            else:
                self.scenes[-1].handle(ev)
        self.scenes[-1].update(dt)
        self.draw()

    def draw(self) -> None:
        start = len(self.scenes) - 1
        while start > 0 and self.scenes[start].overlay:
            start -= 1
        for sc in self.scenes[start:]:
            sc.draw(self.canvas)
        pygame.transform.scale(self.canvas, self.window.get_size(), self.window)
        pygame.display.flip()

    def screenshot(self, name: str = "screenshot.png"):
        SCREENS.mkdir(exist_ok=True)
        path = SCREENS / name
        pygame.image.save(self.window, str(path))
        return path

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.1)
            self.step(pygame.event.get(), dt)
        pygame.quit()


if __name__ == "__main__":
    Game().run()
    sys.exit(0)
