"""O corredor do prédio, visto de lado: o caminho a pé até a porta da Dona Marta (pedido do Ronan).

A/D ou setas andam, E usa o que está perto (a porta dela, o quadro de avisos, a própria porta), Q volta para casa.
O relógio do jogo fica parado aqui. Arte: cenas/corredor.png (640x360); sem ela, um corredor simples por código.
"""
from __future__ import annotations

import math
import random

import pygame

from game import procedural, roteiro, sons, ui
from game.config import ASSETS, INTERNAL_H, INTERNAL_W
from game.scenes import Scene

CASA, AVISOS, MARTA = 118, 390, 522           # centros em pixels do HUD (640 de largura)
PERTO, VEL, CHAO = 46, 150, 318
LIMITE = (40, INTERNAL_W - 40)
RECADOS = ["\"É PROIBIDO correr, cantar e existir depois das 22h. Ass: Síndico.\"",
           "\"Sumiu uma chinela no segundo andar. Só a esquerda.\"",
           "\"Reunião de condomínio: presença obrigatória, opinião não.\"",
           "\"Quem está recebendo TANTA encomenda? Ass: Síndico.\"",
           "\"ALUGA-SE apartamento. Vago a partir de SÁBADO. Ass: Síndico.\"",
           "\"Vendo bicicleta. Quase não tem ferrugem. Quase.\""]


def fundo() -> pygame.Surface:
    p = ASSETS / "png" / "cenas" / "corredor.png"
    if p.exists():
        return pygame.transform.scale(pygame.image.load(str(p)).convert(), (INTERNAL_W * 2, INTERNAL_H * 2))
    s = pygame.Surface((INTERNAL_W, INTERNAL_H))
    s.fill((92, 108, 98))
    for x in range(0, INTERNAL_W, 32):
        pygame.draw.line(s, (84, 99, 90), (x, 0), (x, 280))
    pygame.draw.rect(s, (92, 58, 34), (0, 270, INTERNAL_W, 10))
    for i, x in enumerate(range(0, INTERNAL_W, 40)):
        for j in range(2):
            pygame.draw.rect(s, ((128, 104, 84), (112, 90, 74))[(i + j) % 2], (x, 280 + j * 40, 40, 40))
    for x in (CASA, MARTA):
        pygame.draw.rect(s, (58, 36, 22), (x - 40, 126, 80, 154))
        pygame.draw.rect(s, (132, 84, 48), (x - 35, 131, 70, 149))
        pygame.draw.circle(s, (214, 178, 92), (x + 25, 210), 3)
    pygame.draw.rect(s, (110, 74, 42), (AVISOS - 44, 140, 88, 60))
    pygame.draw.rect(s, (182, 146, 98), (AVISOS - 40, 144, 80, 52))
    for i in range(5):
        pygame.draw.rect(s, (232, 226, 208), (AVISOS - 35 + i % 3 * 25, 149 + i // 3 * 23, 18, 18))
    return pygame.transform.scale(s, (INTERNAL_W * 2, INTERNAL_H * 2))


class CorredorScene(Scene):
    def __init__(self, game, gs) -> None:
        super().__init__(game)
        self.gs, self.world = gs, gs.world
        self.bg = fundo()
        self.sombra = procedural.shadow(26, 9)
        self.x, self.lado = float(CASA), "l"
        self.held: set[str] = set()
        self.t = self.passo = 0.0
        self.fala, self.fala_t = "", 0.0
        self.recado = random.Random(self.world.clock.day).randrange(len(RECADOS))
        self.saindo = False                       # a conversa abriu: ao terminar, volta para o quarto

    TECLAS = {pygame.K_a: "o", pygame.K_LEFT: "o", pygame.K_d: "l", pygame.K_RIGHT: "l"}

    def perto(self) -> str | None:
        for nome, x in (("marta", MARTA), ("avisos", AVISOS), ("casa", CASA)):
            if abs(self.x - x) <= PERTO:
                return nome
        return None

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key in self.TECLAS:
                self.held.add(self.TECLAS[ev.key])
            elif ev.key in (pygame.K_q, pygame.K_ESCAPE):
                self.voltar()
            elif ev.key == pygame.K_e:
                self.usar()
        elif ev.type == pygame.KEYUP and ev.key in self.TECLAS:
            self.held.discard(self.TECLAS[ev.key])

    def usar(self) -> None:
        onde = self.perto()
        if onde == "casa":
            self.voltar()
        elif onde == "avisos":
            self.fala, self.fala_t = RECADOS[self.recado], 5.0
            self.recado = (self.recado + 1) % len(RECADOS)
        elif onde == "marta":
            self.held.clear()
            if not roteiro.falar_marta(self.world):
                self.fala, self.fala_t = "Ninguém atende.", 3.0
                return
            from game import encounters
            enc = encounters.build(self.world, self.world.pending_encounter)
            self.world.pending_encounter = None
            sons.play("porta")
            self.saindo = True
            self.gs._open_dialog(enc)

    def voltar(self) -> None:
        self.held.clear()
        sons.play("trinco")
        self.game.pop()

    def update(self, dt: float) -> None:
        if self.saindo:                           # só volta a rodar quando a conversa acaba
            roteiro.check(self.world)
            self.voltar()
            return
        self.t += dt
        self.fala_t -= dt
        vai = ("l" in self.held) - ("o" in self.held)
        if vai:
            self.lado = "l" if vai > 0 else "o"
            self.x = max(LIMITE[0], min(LIMITE[1], self.x + vai * VEL * dt))
            self.passo += dt
        else:
            self.passo = 0.0

    def draw(self, surf, hud) -> None:
        surf.blit(self.bg, (0, 0))
        sp = self.gs.sprites
        img = sp.player.get((self.lado, int(self.passo * 8) % 4)) if self.passo else None
        img = pygame.transform.scale_by(img or sp.idle(self.lado, self.t), 3)
        px, py = round(self.x * 2), CHAO * 2
        sombra = pygame.transform.scale_by(self.sombra, 3)
        surf.blit(sombra, sombra.get_rect(center=(px, py)))
        surf.blit(img, img.get_rect(midbottom=(px, py + 4)))
        onde = self.perto()
        rotulo = {"casa": "Voltar pra casa", "avisos": "Ler os avisos", "marta": "Bater na porta da Dona Marta"}.get(onde)
        if rotulo:
            y = CHAO - img.get_height() // 2 - 6 + round(math.sin(self.t * 3))
            meio = ui.largura_negrito(rotulo) // 2 + 14
            ui.draw_prompt(hud, rotulo, max(meio, min(INTERNAL_W - meio, round(self.x))), y)
        if self.fala_t > 0:
            ui.negrito(hud, self.fala, (INTERNAL_W // 2, 60), anchor="midtop")
        ui.text(hud, "A/D andar · Q voltar", (12, INTERNAL_H - 19), ui.CREAM)
