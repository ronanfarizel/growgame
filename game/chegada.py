"""Dia 0: o Ronnie chega do trabalho. Abre a porta, vai até a cama, joga a mochila, procura algo na mesa do PC e
não acha nada. Roda dentro da cena do quarto (game/scenes.py), sem o jogador mexer; E ou clique passam as falas.

Com a arte de moletom (player/moletom_*), ele entra vestido da rua. Com player/tirar_moletom_*, vira para a câmera,
joga a mochila na cama por cima do ombro e tira o moletom; sem ela, fica de regata quando larga a mochila.
"""
from __future__ import annotations

import math

from game import roteiro, sons
from game.config import ART_SCALE as A, BED_TILES, DESK_POS
from game.procedural import DOOR_PIECE

PORTA = (0.35, DOOR_PIECE + 0.5)
CAMA = (BED_TILES[0][0] + 0.4, BED_TILES[0][1] + 1.5)        # ao lado da cama
MESA = (DESK_POS[0] + 1.1, DESK_POS[1] - 0.45)               # ao lado da escrivaninha
PASSO = 1.9                  # tiles por segundo: cansado, mas sem enrolar
ANDAR_MAX = 8.0              # travou em algum móvel: segue a história assim mesmo
VOO = 0.5                    # segundos da mochila no ar
ARCO = 46 * A                # altura do arremesso
TIRAR = (0.45, 0.55, 0.45, 0.6)  # segundos de cada quadro de tirar o moletom (o último: o moletom na mão)


class Chegada:
    def __init__(self, gs) -> None:
        self.gs = gs
        self.fase, self.t = "porta", 0.0
        self.visivel = self.mochila_na_cama = self.moletom_na_cama = False
        self.de_moletom = True
        self.quadro: int | None = None          # quadro de tirar_moletom na tela (None = sprite normal)
        gs.held.clear()
        gs.player.x, gs.player.y = PORTA
        gs.player.facing, gs.player.moving = "l", False
        gs.camera.follow(*PORTA)
        sons.play("trinco")
        if gs.door_imgs:
            gs.door = ["abrindo", 0.0, None]

    def segura_porta(self) -> bool:
        """A porta fica aberta até ele sair da frente dela."""
        return self.fase == "porta" or (self.fase == "ate_cama" and self.gs.player.x < 1.2)

    def _vai(self, fase: str) -> None:
        self.fase, self.t = fase, 0.0

    def update(self, dt: float) -> None:
        gs, p = self.gs, self.gs.player
        self.t += dt
        if self.fase == "porta":
            self.visivel = True
            if self.t > 0.5:
                self._vai("ate_cama")
        elif self.fase == "ate_cama":
            if gs.andar_para(*CAMA, PASSO, dt) or self.t > ANDAR_MAX:
                p.moving = False
                if gs.sprites.actions.get("tirar_moletom") and gs.sprites.moletom:
                    p.facing, self.quadro = "s", 0       # de frente: joga a mochila por cima do ombro
                else:
                    p.facing, self.de_moletom = "n", False   # sem a arte: larga a mochila e o moletom juntos
                self._vai("jogar")
        elif self.fase == "jogar":
            if self.t >= VOO:
                self.mochila_na_cama = True
                sons.play("mochila")
                self._vai("tirar" if self.quadro is not None else "respiro")
        elif self.fase == "tirar":
            q, resto = 0, self.t
            while q < len(TIRAR) and resto >= TIRAR[q]:
                resto -= TIRAR[q]
                q += 1
            if q >= len(TIRAR):
                self.quadro, self.de_moletom = None, False
                self._vai("jogar_moletom" if gs.moletom_imgs else "respiro")
            else:
                self.quadro = q
        elif self.fase == "jogar_moletom":
            if self.t >= VOO:
                self.moletom_na_cama = True
                self._vai("respiro")
        elif self.fase == "respiro":
            if self.t > 0.7:
                self._vai("ate_mesa")
        elif self.fase == "ate_mesa":
            if gs.andar_para(*MESA, PASSO, dt) or self.t > ANDAR_MAX:
                p.facing, p.moving = "o", False
                self._vai("olhar")
        elif self.fase == "olhar":
            if self.t > 0.8:
                self._vai("fala_mesa")
                gs.pensar(roteiro.FALAS_MESA, img="abertura_mesa_vazia", on_done=lambda: self._vai("irritado"))
        elif self.fase == "irritado":
            if self.t >= dt and gs.sprites.actions.get("ansioso") and gs.action is None:
                gs.play("ansioso", dur=1.2)
            if self.t > 1.2:
                gs.action = None
                self._vai("fala_corre")
                gs.pensar(roteiro.FALAS_CORRE, on_done=self.fim)

    def fim(self) -> None:
        self.gs.chegada = None
        self.gs.player.facing = "s"
        roteiro.flag(self.gs.world, "chegada")

    def draw(self, surf) -> None:
        """A mochila no ar, da mão dele até a cama."""
        gs = self.gs
        if self.fase == "jogar" and gs.mochila_img is not None:
            img, (x1, y1), alto = gs.mochila_img, gs.mochila_pos, 26
        elif self.fase == "jogar_moletom" and gs.moletom_imgs:
            img, (x1, y1), alto = gs.moletom_imgs[0], gs.moletom_pos, 14      # sai da mão, mais baixo
        else:
            return
        k = min(1.0, self.t / VOO)
        x0, y0 = gs.camera.to_screen(gs.player.x, gs.player.y)
        y0 -= alto * A
        x = x0 + (x1 - x0) * k
        y = y0 + (y1 - y0) * k - math.sin(math.pi * k) * ARCO
        surf.blit(img, img.get_rect(center=(round(x), round(y))))
