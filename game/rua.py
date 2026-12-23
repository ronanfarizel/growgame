"""A calçada depois da delegacia, com o boneco do jogo (pedido do Ronan, 23/12): na ilustração o Ronnie era pequeno e perdia o rosto.

Ele sai do prédio andando, de moletom e mochila, para na calçada e se vira para quem fala; no fim vai andando para a borracharia.
Os cartões são "rua_0" a "rua_3" (game/despejo.py); quem passa as falas é a HistoriaScene. Arte: cenas/rua.png, sem ninguém.
"""
from __future__ import annotations

import pygame

from game.config import ASSETS

ARTE = ASSETS / "png" / "cenas" / "rua.png"
Z, VEL = 3, 74                               # o mesmo tamanho do corredor; passo mais devagar, de quem foi despejado
PORTA, CALCADA, ESQUINA = 238, 306, 420      # onde ele pisa, em pixels do HUD
# cartão -> (até onde anda, para onde olha quando para): o prédio, a gente, a Dona Marta na porta, a borracharia
ETAPAS = {0: (CALCADA, "o"), 1: (CALCADA, "s"), 2: (CALCADA, "o"), 3: (ESQUINA, "l")}
LUZ = (236, 214, 216)                        # o fim de tarde na roupa e no rosto


def etapa(nome) -> int | None:
    return int(nome[4:]) if isinstance(nome, str) and nome.startswith("rua_") else None


class Rua:
    def __init__(self, sprites) -> None:
        from game.corredor import _sombra
        self.sprites = sprites
        self.fundo = pygame.transform.scale_by(pygame.image.load(str(ARTE)).convert(), 2)
        self.sombra = _sombra(124, 26)
        self.x, self.t, self.passo = float(PORTA), 0.0, 0.0
        self.etapa = 0

    def update(self, etapa: int, dt: float) -> None:
        self.etapa = etapa
        self.t += dt
        falta = ETAPAS[etapa][0] - self.x
        if falta > 0:
            self.x += min(falta, VEL * dt)
            self.passo += dt
        else:
            self.passo = 0.0

    @staticmethod
    def chao(x: float) -> float:
        """A calçada sobe para a direita."""
        return 346 - 0.112 * x

    def boneco(self) -> pygame.Surface:
        sp = self.sprites
        lado = "l" if self.passo else ETAPAS[self.etapa][1]
        quadro = int(self.passo * 7) % 4 if self.passo else None
        if sp.moletom:
            return sp.vestido(lado, quadro, self.t)
        return sp.player[(lado, quadro)] if quadro is not None else sp.idle(lado, self.t)

    def draw(self, surf) -> None:
        surf.blit(self.fundo, (0, 0))
        img = pygame.transform.scale_by(self.boneco(), Z)
        img.fill((*LUZ, 255), special_flags=pygame.BLEND_RGBA_MULT)
        px, py = round(self.x * 2), round(self.chao(self.x) * 2)
        pes = img.get_bounding_rect()
        surf.blit(self.sombra, self.sombra.get_rect(center=(px - img.get_width() // 2 + pes.centerx, py + 1)))
        surf.blit(img, img.get_rect(midbottom=(px, py + 4)))
