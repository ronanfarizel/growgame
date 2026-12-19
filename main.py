"""GrowGame: protótipo de cultivo indoor em pixel art isométrica.

Rodar:  .venv\\Scripts\\python main.py
"""
from __future__ import annotations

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
        self.tela_cheia = False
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

    # ---------- menu, partida nova e tela cheia ----------
    def novo_jogo(self, world=None) -> None:
        """Começa do zero (ou de um save): troca a cena do quarto e fecha o que estiver por cima."""
        gs = self.scenes[0]
        if world is not None or gs.t > 0:               # a cena recém-criada serve para a primeira partida
            gs = GameScene(self, world)
        self.scenes[:] = [gs]

    def abrir_menu(self, pausa: bool = False) -> None:
        from game.menu import MenuScene
        self.push(MenuScene(self, self.scenes[0], pausa))

    def alternar_tela(self) -> None:
        """Janela <-> tela cheia. O jogo continua em 1280x720; a placa de vídeo amplia e mantém a proporção."""
        size = (WORLD_W * SCALE, WORLD_H * SCALE)
        cheia = not self.tela_cheia
        flags = 0
        if cheia:
            dw, dh = pygame.display.get_desktop_sizes()[0]
            exato = min(dw // size[0], dh // size[1])
            # ampliação inteira = pixel nítido; quebrada (1920x1080 = 1,5x) = suaviza, senão o pixel fica torto
            if exato >= 1 and (size[0] * exato == dw or size[1] * exato == dh):
                os.environ.pop("PYGAME_FORCE_SCALE", None)
            else:
                os.environ["PYGAME_FORCE_SCALE"] = "photo"
            flags = pygame.SCALED | pygame.FULLSCREEN
        try:
            self.window = pygame.display.set_mode(size, flags)
            self.tela_cheia = cheia
        except pygame.error as e:                        # a placa não aceitou: continua em janela
            print(f"[tela] não deu para trocar: {e}")
            self.window = pygame.display.set_mode(size)
            self.tela_cheia = False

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
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                self.alternar_tela()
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
        self.abrir_menu()
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.1)
            self.step(pygame.event.get(), dt)
        pygame.quit()


if __name__ == "__main__":
    Game().run()
    sys.exit(0)
