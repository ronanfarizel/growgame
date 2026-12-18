"""GrowGame: protótipo de cultivo indoor em pixel art isométrica.

Rodar:  .venv\\Scripts\\python main.py
"""
from __future__ import annotations

import asyncio
import os
import sys

import pygame

from game.config import INTERNAL_W, INTERNAL_H, WORLD_W, WORLD_H, SCALE, FPS, TITLE, SCREENS
from game.scenes import GameScene, Scene


class Game:
    def __init__(self, headless: bool = False) -> None:
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        from game import config
        pygame.display.set_caption(TITLE + (" (demo)" if config.DEMO else ""))
        self.window = pygame.display.set_mode((WORLD_W * SCALE, WORLD_H * SCALE))
        self.canvas = pygame.Surface((WORLD_W, WORLD_H))                       # mundo
        self.hud = pygame.Surface((INTERNAL_W, INTERNAL_H), pygame.SRCALPHA)   # HUD, ampliado x2
        self.clock = pygame.time.Clock()
        self.running = True
        self.scenes: list[Scene] = []
        from game.musica import Music
        self.music = Music()
        self.push(GameScene(self))
        if not headless:
            self.music.next()

    # ---------- pilha de cenas ----------
    def push(self, scene: Scene) -> None:
        self.scenes.append(scene)

    @property
    def music_end(self) -> int:
        from game.musica import END
        return END

    def pop(self) -> None:
        if len(self.scenes) > 1:
            self.scenes.pop()

    def to_world(self, pos) -> tuple[int, int]:
        ww, wh = self.window.get_size()
        return int(pos[0] * WORLD_W / ww), int(pos[1] * WORLD_H / wh)

    def to_hud(self, pos) -> tuple[int, int]:
        ww, wh = self.window.get_size()
        return int(pos[0] * INTERNAL_W / ww), int(pos[1] * INTERNAL_H / wh)

    # ---------- um quadro ----------
    def step(self, events, dt: float) -> None:
        for ev in events:
            if ev.type == pygame.QUIT:
                self.running = False
            elif ev.type == self.music_end:
                self.music.handle(ev)
            else:
                self.scenes[-1].handle(ev)
        self.scenes[-1].update(dt)
        self.draw()

    def draw(self) -> None:
        start = len(self.scenes) - 1
        while start > 0 and self.scenes[start].overlay:
            start -= 1
        self.hud.fill((0, 0, 0, 0))
        for sc in self.scenes[start:]:
            sc.draw(self.canvas, self.hud)
        if self.canvas.get_size() == self.window.get_size():
            self.window.blit(self.canvas, (0, 0))
        else:
            pygame.transform.scale(self.canvas, self.window.get_size(), self.window)
        self.window.blit(pygame.transform.scale(self.hud, self.window.get_size()), (0, 0))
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

    async def run_async(self) -> None:
        """Mesmo loop, devolvendo a vez ao navegador a cada quadro (versão web, pygbag)."""
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.1)
            self.step(pygame.event.get(), dt)
            await asyncio.sleep(0)


async def main() -> None:
    await Game().run_async()


if __name__ == "__main__":
    if sys.platform == "emscripten":      # navegador
        asyncio.run(main())
    else:
        Game().run()
        sys.exit(0)
