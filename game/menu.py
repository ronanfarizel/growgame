"""Menu: a janela do quarto com a cortina balançando e as opções na parede, à direita dela.

Abre ao iniciar o jogo (main.py run) e com Esc no quarto (aí "Continuar" volta para a partida, que fica parada).
Setas/WASD ou mouse escolhem; E, Enter, Espaço ou clique confirmam.
"""
from __future__ import annotations

import math

import pygame

from game import pixfont, save as savefile, sons, ui
from game.config import INTERNAL_W, INTERNAL_H
from game.hudart import frame, CREAM, GOLD
from game.janela import WindowScene

MINUTOS = 18 * 60                # pôr do sol em cheio (hora da arte, sem fundir com a vizinha)
MENU_X = 506                     # centro da parede vazia, à direita da janela (px do HUD)
TITULO_Y, LISTA_Y = 62, 138
BOTAO = (196, 30)
VAO = 36


class MenuScene(WindowScene):
    def __init__(self, game, game_scene, pausa: bool = False) -> None:
        super().__init__(game, game_scene, minutos=MINUTOS)
        self.pausa = pausa                     # aberto com Esc: a partida está parada embaixo
        self.i = 0
        self.certeza: str | None = None        # opção que perde a partida: pede para apertar de novo

    # ---------- opções ----------
    def opcoes(self) -> list[tuple[str, str]]:
        ops = []
        if self.pausa or savefile.DEFAULT.exists():
            ops.append(("continuar", "Continuar"))
        ops.append(("novo", "Começar novo jogo"))
        ops.append(("tela", "Jogar em janela" if self.game.tela_cheia else "Jogar em tela cheia"))
        ops.append(("sair", "Sair"))
        return ops

    def rect(self, i: int) -> pygame.Rect:
        r = pygame.Rect(0, 0, *BOTAO)
        r.midtop = (MENU_X, LISTA_Y + VAO * i)
        return r

    def mover(self, i: int) -> None:
        i %= len(self.opcoes())
        if i != self.i:
            self.i, self.certeza = i, None

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_UP, pygame.K_w):
                self.mover(self.i - 1)
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.mover(self.i + 1)
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE):
                self.escolher()
            elif ev.key == pygame.K_ESCAPE and self.pausa:
                self.game.pop()
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            pos = self.game.to_hud(ev.pos)
            hit = next((i for i in range(len(self.opcoes())) if self.rect(i).collidepoint(pos)), None)
            if hit is not None:
                self.mover(hit)
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.escolher()

    def escolher(self) -> None:
        op = self.opcoes()[self.i][0]
        if self.pausa and op in ("novo", "sair") and self.certeza != op:
            self.certeza = op
            return
        sons.play("meta" if op == "novo" else "chat")
        if op == "continuar":
            if self.pausa:
                self.game.pop()
            else:
                self.continuar_save()
        elif op == "novo":
            self.game.novo_jogo()
        elif op == "tela":
            self.game.alternar_tela()
        elif op == "sair":
            self.game.running = False

    def continuar_save(self) -> None:
        w = savefile.load(savefile.DEFAULT)
        if w is not None:
            self.game.novo_jogo(w)

    # ---------- desenho ----------
    def _draw_hud(self, hud, k: float) -> None:
        y = TITULO_Y + round(math.sin(self.t * 1.2) * 1.5)
        tw = pixfont.width("GrowGame", 4)
        ui.text(hud, "GrowGame", (MENU_X - tw // 2 + 3, y + 3), pygame.Color("#1c1410"), scale=4)
        ui.text(hud, "GrowGame", (MENU_X - tw // 2, y), GOLD, scale=4)
        ui.text(hud, "um vaso, uma janela e um salário mínimo", (MENU_X, y + 48), CREAM, anchor="midtop")
        for i, (op, label) in enumerate(self.opcoes()):
            r = self.rect(i)
            on = i == self.i
            hud.blit(frame("papel" if on else "placa", r.w, r.h), r)
            txt = "Perder o que não salvou?" if self.certeza == op else label
            if on:
                ui.ink(hud, txt, (r.centerx, r.y + 9), anchor="midtop")
            else:
                ui.text(hud, txt, (r.centerx, r.y + 9), CREAM, anchor="midtop")
        ui.text(hud, "Setas ou mouse · E confirma · F11 tela cheia", (MENU_X, INTERNAL_H - 20), ui.SOFT,
                anchor="midtop")
