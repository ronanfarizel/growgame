"""Fim da demo: quando começa o dia DEMO_DAYS + 1, o síndico aparece com dois policiais (game/despejo.py) e a demo acaba no resumo.

Enter ou Esc fecham o jogo. Não dá para voltar a jogar a partir daqui (nem carregando um save depois do corte).
"""
from __future__ import annotations

import pygame

from game import cenas_anim, moeda, ui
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
    return config.DEMO and world.clock.dia > DEMO_DAYS


def draw_tag(hud, world) -> None:
    """Etiqueta no alto da tela: em que dia da demo o jogador está."""
    ui.text(hud, f"DEMO · dia {min(world.clock.dia, DEMO_DAYS)} de {DEMO_DAYS}", (INTERNAL_W // 2, 4), GOLD,
            anchor="midtop")


def summary(world) -> list[tuple[str, str]]:
    s, inv, m = world.stats, world.inv, world.market
    from game import despejo
    c = despejo.conta(world)
    return [
        ("Dias de corre", f"{DEMO_DAYS}"),
        ("Colheitas", f"{s['colheitas']}  ({s['colhido_g']:.0f} g)"),
        ("Vendas", f"{s['vendas']}  ({s['vendido_g']:.0f} g)"),
        ("Faturado", moeda.grana(s['faturado'])),
        ("No bolso", moeda.grana(inv.money)),
        ("Ficou pra trás", _cabe(c["perdeu"]) or "nada"),
        ("Você salvou", _cabe(c["levou"]) or "nada"),
        ("Reputação", f"{m.rep}"),
    ]


def _cabe(itens: list[str], maximo: int = 2) -> str:
    return ", ".join(itens[:maximo]) + (f" e mais {len(itens) - maximo}" if len(itens) > maximo else "")


def verdict(world) -> str:
    from game import despejo
    s, m = world.stats, world.market
    if world.inv.vasos and s.get("vasos_guardados"):
        return "Rato velho: saiu com vaso debaixo do braço."
    if m.heat >= 70:
        return "O bairro inteiro já sabe. O síndico soube primeiro."
    if s["vendas"] == 0:
        return "Nenhuma venda ainda. O corre é mais difícil do que parece."
    if world.inv.money > START_MONEY * 2:
        return "Tava crescendo. O síndico também achou." if not despejo.conta(world)["levou"] \
            else "Perdeu o apê, não perdeu a mão."
    return "Começo de corre. Ainda tem muito chão."


GANCHOS = ("Três batidas secas. Sete da manhã.", "\"Bom dia. Eu *anotei tudo*. Eles vieram ler.\"")


class DemoEndScene(Scene):
    """Primeiro o síndico no olho mágico (cenas/fim_demo), depois o resumo da semana.
    Uma tecla pula a cena; no resumo, Enter/Esc fecha o jogo."""
    overlay = True
    CENA = 7.0

    def __init__(self, game, game_scene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.t = 0.0
        p = config.ASSETS / "png" / "cenas" / "fim_demo.png"
        self.cena = pygame.image.load(str(p)).convert() if p.exists() else None
        self.cena_t = self.CENA if self.cena is not None else 0.0

    def handle(self, ev) -> None:
        if ev.type != pygame.KEYDOWN or ev.key not in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_e, pygame.K_SPACE):
            return
        if self.t < self.cena_t:
            self.t = self.cena_t                       # pula a cena, vai pro resumo
        elif self.t - self.cena_t > 1.0:
            self.game.running = False

    def update(self, dt: float) -> None:
        self.t += dt

    def draw(self, surf, hud) -> None:
        if self.cena is not None:
            hud.fill((0, 0, 0))                          # ele dormiu no escuro: os textos do quarto não aparecem atrás do síndico
            img = pygame.transform.smoothscale(self.cena, hud.get_size())
            img.set_alpha(int(255 * min(1.0, self.t / 0.8)))
            hud.blit(img, (0, 0))
            if self.t > 0.8:
                cenas_anim.giroflex(hud, self.t)
            if self.t < self.cena_t:
                if self.t > 1.0:
                    gancho = GANCHOS[self.t > 3.6].replace("*", "")
                    w = ui.pixfont.width(gancho) + 30
                    r = pygame.Rect((INTERNAL_W - w) // 2, INTERNAL_H - 40, w, 26)
                    hud.blit(frame("placa", r.w, r.h), r)
                    ui.text(hud, gancho, r.center, CREAM, anchor="center")
                return
        t = self.t - self.cena_t
        a = min(1.0, t / 0.6)
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((8, 6, 12, int((170 if self.cena is not None else 215) * a)))
        hud.blit(dim, (0, 0))
        if t < 0.3:
            return
        w = self.gs.world
        pw, ph = 330, 232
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
        if t > 1.0 and int(t * 2) % 2:
            ui.text(hud, "Enter para sair", (INTERNAL_W // 2, y0 + ph - 18), MUTED, anchor="midtop")

