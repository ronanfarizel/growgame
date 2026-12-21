"""Música de fundo: toca os arquivos que o jogador puser na pasta musica/ (ao lado do jogo ou do .exe).

A pasta fica fora do git e da demo: cada um põe as próprias músicas. Toca em ordem embaralhada e recomeça a
lista no fim. M liga/desliga, N pula para a próxima. Sem placa de som, fica em silêncio.
Sem músicas do jogador, toca a trilha própria do jogo (assets/trilha, composta por tools/compor_trilha.py).
"""
from __future__ import annotations

import random
from pathlib import Path

import pygame

from game.config import ASSETS, MUSIC_DIR, MUSIC_VOLUME

TRILHA = ASSETS / "trilha"             # a trilha original do jogo

EXTS = {".mp3", ".ogg", ".wav", ".flac", ".opus"}
END = pygame.USEREVENT + 7              # a música atual acabou


def tracks(folder: Path = MUSIC_DIR) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in EXTS and p.is_file())


class Music:
    def __init__(self, folder: Path = MUSIC_DIR, rnd: random.Random | None = None) -> None:
        self.folder = folder
        self.rnd = rnd or random.Random()
        self.on = True
        self.queue: list[Path] = []
        self.current: Path | None = None
        self.ok = False
        try:
            folder.mkdir(exist_ok=True)              # a pasta aparece sozinha na 1ª vez
        except OSError:
            pass
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.set_endevent(END)
            pygame.mixer.music.set_volume(MUSIC_VOLUME)
            self.ok = True
        except pygame.error:
            self.ok = False                          # sem placa de som: segue mudo

    def _refill(self) -> None:
        self.queue = tracks(self.folder) or tracks(TRILHA)       # as do jogador primeiro; senão, a do jogo
        self.rnd.shuffle(self.queue)
        if len(self.queue) > 1 and self.queue[0] == self.current:     # não repete a que acabou de tocar
            self.queue.append(self.queue.pop(0))

    def next(self) -> str | None:
        """Toca a próxima da lista. Devolve o nome tocando, ou None se não houver música."""
        if not (self.ok and self.on):
            return None
        for _ in range(2):
            if not self.queue:
                self._refill()
            while self.queue:
                p = self.queue.pop(0)
                try:
                    pygame.mixer.music.load(str(p))
                    pygame.mixer.music.play()
                    self.current = p
                    return p.stem
                except pygame.error:
                    continue                         # arquivo que o pygame não lê: pula
        self.current = None
        return None

    def toggle(self) -> bool:
        """Liga/desliga. Devolve se ficou ligada."""
        self.on = not self.on
        if self.ok:
            if self.on:
                self.next()
            else:
                pygame.mixer.music.stop()
                self.current = None
        return self.on

    def handle(self, ev) -> None:
        if ev.type == END and self.on:
            self.next()
