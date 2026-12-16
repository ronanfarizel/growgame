"""Fim da demo: quando começa o dia DEMO_DAYS + 1, o jogo para e mostra o resumo de quem jogou.

Enter ou Esc fecham o jogo. Não dá para voltar a jogar a partir daqui (nem carregando um save depois do corte).
"""
from __future__ import annotations

import pygame

from game import ui
from game import config
from game.config import INTERNAL_W, INTERNAL_H, DEMO_DAYS, START_MONEY
from game.hudart import frame, GOLD, CREAM
from game.scenes import Scene

C = pygame.Color
MUTED = C("#b8a27c")


def active() -> bool:
    return config.DEMO


def over(world) -> bool:
    """A demo acabou para este mundo?"""
    return config.DEMO and world.clock.day > DEMO_DAYS


def draw_tag(hud, world) -> None:
    """Etiqueta no alto da tela: em que dia da demo o jogador está."""
    ui.text(hud, f"DEMO · dia {min(world.clock.day, DEMO_DAYS)} de {DEMO_DAYS}", (INTERNAL_W // 2, 4), GOLD,
            anchor="midtop")


def summary(world) -> list[tuple[str, str]]:
    s, inv, m = world.stats, world.inv, world.market
    lucro = inv.money - START_MONEY
    return [
        ("Dias de corre", f"{DEMO_DAYS}"),
        ("Colheitas", f"{s['colheitas']}  ({s['colhido_g']:.0f} g)"),
        ("Vendas", f"{s['vendas']}  ({s['vendido_g']:.0f} g)"),
        ("Faturado", f"$ {s['faturado']:.0f}"),
        ("Dinheiro no bolso", f"$ {inv.money:.0f}  ({'+' if lucro >= 0 else '-'}$ {abs(lucro):.0f})"),
        ("Reputação", f"{m.rep}"),
        ("Calor", f"{m.heat:.0f}"),
    ]


def verdict(world) -> str:
    s, m = world.stats, world.market
    if m.heat >= 70:
        return "O bairro inteiro já sabe. Cuidado com quem bate na porta."
    if s["vendas"] == 0:
        return "Nenhuma venda ainda. O corre é mais difícil do que parece."
    if world.inv.money > START_MONEY * 2:
        return "Tá fazendo nome no bairro. O Ronnie tá crescendo."
    return "Começo de corre. Ainda tem muito chão."


class DemoEndScene(Scene):
    overlay = True

    def __init__(self, game, game_scene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.t = 0.0

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_e, pygame.K_SPACE) \
                and self.t > 1.0:
            self.game.running = False

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf, hud) -> None:
        a = min(1.0, self.t / 0.6)
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((8, 6, 12, int(215 * a)))
        hud.blit(dim, (0, 0))
        if self.t < 0.3:
            return
        w = self.gs.world
        pw, ph = 330, 216
        x0, y0 = (INTERNAL_W - pw) // 2, (INTERNAL_H - ph) // 2
        hud.blit(frame("placa", pw, ph), (x0, y0))
        ui.text(hud, "FIM DA DEMO", (INTERNAL_W // 2, y0 + 14), GOLD, 2, anchor="midtop")
        ui.text(hud, "Obrigado por jogar GrowGame!", (INTERNAL_W // 2, y0 + 38), CREAM, anchor="midtop")
        y = y0 + 62
        for label, value in summary(w):
            ui.text(hud, label, (x0 + 26, y), MUTED)
            ui.text(hud, value, (x0 + pw - 26, y), CREAM, anchor="topright")
            y += 15
        ui.text(hud, verdict(w), (INTERNAL_W // 2, y + 8), GOLD, anchor="midtop")
        if self.t > 1.0 and int(self.t * 2) % 2:
            ui.text(hud, "Enter para sair", (INTERNAL_W // 2, y0 + ph - 18), MUTED, anchor="midtop")

