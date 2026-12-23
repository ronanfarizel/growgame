"""GrowGame: protótipo de cultivo indoor em pixel art isométrica.

Rodar:  .venv\\Scripts\\python main.py
"""
from __future__ import annotations

import os
import sys

import pygame

from game.config import INTERNAL_W, INTERNAL_H, WORLD_W, WORLD_H, FPS, TITLE, SCREENS
from game.scenes import GameScene, Scene


class Game:
    def __init__(self, headless: bool = False) -> None:
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        from game import config, video
        if not headless:
            video.tamanho_real()                # antes de abrir a janela
        pygame.init()
        pygame.display.set_caption(TITLE + (" (demo)" if config.DEMO else ""))
        self.video = video.Video()
        if not headless:
            self.video.carregar()
        self.window = self.video.abrir()
        self.aplicar_acessibilidade()
        self.canvas = pygame.Surface((WORLD_W, WORLD_H))                       # mundo
        self.hud = pygame.Surface((INTERNAL_W, INTERNAL_H), pygame.SRCALPHA)   # HUD, ampliado x2
        self.clock = pygame.time.Clock()
        self.running = True
        self.salva_sozinho = not headless       # save automático (game/save.auto)
        self.scenes: list[Scene] = []
        from game.musica import Music
        self.music = Music()
        self.push(GameScene(self))
        if not headless:
            self.music.next()
            from game import sons
            sons.aquecer()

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

    @property
    def tela_cheia(self) -> bool:
        return self.video.cheia

    def aplicar_acessibilidade(self) -> None:
        """Texto grande e efeitos sonoros, das Opções (valem já, sem reiniciar)."""
        from game import luz, sons, ui
        luz.NOVA = self.video.luz_nova
        ui.TEXTO = 2 if self.video.texto_grande else 1
        sons.muted = not self.video.efeitos
        ui.MOVIMENTO = not self.video.movimento_reduzido

    def alternar_tela(self) -> None:
        """Janela <-> tela cheia (menu e F11)."""
        self.video.cheia = not self.video.cheia
        self._trocar_video()

    def trocar_resolucao(self, res: tuple[int, int]) -> None:
        self.video.escolher(res)
        self._trocar_video()

    def _trocar_video(self) -> None:
        self.window = self.video.abrir()
        self.video.salvar()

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
        from game.video import ampliar
        self.canvas.blit(pygame.transform.scale(self.hud, self.canvas.get_size()), (0, 0))
        ampliar(self.canvas, self.window)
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
        from game import save
        save.auto(self)                                 # saiu pelo menu ou fechou a janela
        pygame.quit()


if __name__ == "__main__":
    Game().run()
    sys.exit(0)
