"""A primeira colheita da vida dele, jogada: a planta de perto e a tesoura na mão. Cada E (ou clique) corta um bud, que
cai na bandeja com o som um tom acima do anterior. São os 10 buds desenhados na planta = 10 g.

Depois do último, a colheita acontece de verdade (World.use_tool) e a história segue. Esc volta sem cortar nada.
Tudo é desenhado numa tela de 640x360 e ampliado x2: a planta, a bandeja e a tesoura ficam na mesma grade de pixel.
"""
from __future__ import annotations

import math
import random

import pygame

from game import casa, fx, inspect_art as art, sons, ui
from game.config import ASSETS, INTERNAL_H
from game.hudart import CREAM, keycap

GEN = "prensado"                   # as posições abaixo são as da arte dela (inspecao/default_pronta.png)
PLANTA = (116, -2)                  # canto da planta na tela de 640x360
MESA_Y = 312
BANDEJA = pygame.Rect(372, 304, 224, 46)          # em cima da mesa, vista um pouco de cima
RECUO = 18                         # a beirada de trás é mais curta que a da frente, de cada lado
# cada bud da arte: (x, y, metade da largura, metade da altura), na ordem de cortar, de baixo para o topo
BUDS = ((107, 206, 15, 18), (72, 173, 22, 25), (181, 149, 19, 22), (118, 151, 13, 17), (143, 147, 15, 20),
        (116, 110, 17, 18), (141, 95, 16, 17), (117, 72, 19, 19), (140, 62, 18, 17), (126, 27, 23, 28))
# onde a base de cada um pousa na bandeja (dx, dy): a fileira de trás, a da frente e os dois de cima do monte
VAGAS = ((50, 22), (86, 22), (124, 22), (164, 22), (66, 34), (104, 35), (142, 34), (92, 14), (128, 15), (110, 3))
NOTAS = (0, 2, 4, 7, 9, 12, 14, 16, 19, 24)          # a escala que sobe, em semitons
VOO = 0.42                         # do galho até a bandeja
FIM = 1.2                          # a bandeja cheia, antes de voltar ao quarto


def fator(i: int) -> float:
    return 0.72 * 2 ** (NOTAS[i] / 12)


def e_a_primeira(world, pot) -> bool:
    """Só na primeira colheita, e só com a planta do prensado (é a da história)."""
    return world.stats.get("colheitas", 0) == 0 and pot.plant.genetic == GEN and art.plant_png(GEN, "pronta") is not None


def _separa(planta: pygame.Surface) -> tuple[pygame.Surface, list[tuple], list[pygame.Surface]]:
    """(a planta sem os buds, [(o galho, x, y dele na planta)], [só o bud, que voa]). Cada pixel vai com o bud mais perto;
    o caule e as folhas ficam, e a ponta de folha que ficaria solta no ar some com a tesourada (vira as folhinhas caindo)."""
    w, h = planta.get_size()
    base = 262                                                 # daqui para baixo é o vaso
    dono: dict[tuple[int, int], tuple[int, float]] = {}
    for i, (bx, by, rx, ry) in enumerate(BUDS):
        for y in range(max(0, by - ry), by + ry + 1):
            for x in range(bx - rx, bx + rx + 1):
                d = ((x - bx) / rx) ** 2 + ((y - by) / ry) ** 2
                if d <= 1.0 and planta.get_at((x, y)).a > 127 and d < dono.get((x, y), (0, 9.0))[1]:
                    dono[x, y] = (i, d)
    caule = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(16, base):                                  # o caule que os buds escondiam
        meio, larg = 127 + round(math.sin(y / 23)), 2 if y < 120 else 3
        caule.fill("#4a5426", (meio - 1, y, larg + 2, 1))
        caule.fill("#8a9448" if y % 17 else "#a8ac5c", (meio, y, larg, 1))
    for bx, by, _rx, ry in BUDS[:-1]:                          # e o toco de cada galho cortado
        lado, longe = (-1 if bx < 127 else 1), abs(bx - 127)
        for k in range(min(14, longe)):
            x, y = 127 + lado * k, by + ry // 2 + round((longe - k) * 0.45)
            caule.fill("#4a5426", (x, y - 1, 1, 4))
            caule.fill("#8a9448", (x, y, 1, 2))
    fica = {(x, y) for y in range(base) for x in range(w) if (x, y) not in dono and planta.get_at((x, y)).a > 127}
    preso = [(x, y) for x, y in fica if caule.get_at((x, y)).a or y == base - 1]        # o que encosta no caule fica
    solto = fica - set(preso)
    while preso:
        x, y = preso.pop()
        for viz in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1), (x + 1, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)):
            if viz in solto:
                solto.discard(viz)
                preso.append(viz)
    for x, y in solto:
        dono[x, y] = (min(range(len(BUDS)), key=lambda i: (x - BUDS[i][0]) ** 2 + (y - BUDS[i][1]) ** 2), 0.0)
    resto, partes = planta.copy(), [[] for _ in BUDS]
    for (x, y), (i, _d) in dono.items():
        partes[i].append((x, y))
        resto.set_at((x, y), (0, 0, 0, 0))
    def recorta(pontos):
        x0, y0 = min(x for x, _ in pontos), min(y for _, y in pontos)
        im = pygame.Surface((max(x for x, _ in pontos) - x0 + 1, max(y for _, y in pontos) - y0 + 1), pygame.SRCALPHA)
        for x, y in pontos:
            im.set_at((x - x0, y - y0), planta.get_at((x, y)))
        return im, x0, y0
    galhos = [recorta(p) for p in partes]
    buds = [recorta([q for q in p if q not in solto])[0] for p in partes]
    caule.blit(resto, (0, 0))
    return caule, galhos, buds


def _bandeja() -> pygame.Surface:
    """A bandeja de metal: o fundo em trapézio, a beirada clara em volta e a parede da frente."""
    w, h = BANDEJA.size
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    frente = h - 9                                             # daqui para baixo é a parede da frente
    for y in range(frente):
        a = round(RECUO * (1 - y / (frente - 1)))
        b = w - a
        s.fill("#3c4654", (a, y, b - a, 1))
        s.fill("#dfe7ee" if y < 3 else "#b8c4d0", (a + 1, y, b - a - 2, 1))              # a beirada
        if 4 <= y < frente - 3:
            s.fill("#5d6a7a", (a + 6, y, b - a - 12, 1))
            if y > 6:                                          # o fundo: mais escuro atrás, na sombra da parede
                s.fill("#7f8d9d" if y < 13 else "#92a0af", (a + 8, y, b - a - 16, 1))
                for x0, larg in ((40, 16), (62, 5), (150, 22)):                       # o reflexo, em faixas inclinadas
                    s.fill("#aab7c4", (a + x0 - y // 2 + 10, y, larg, 1))
    for y in range(frente, h):
        s.fill("#3c4654", (0 if y < h - 1 else 2, y, w if y < h - 1 else w - 4, 1))
        if y < h - 1:
            s.fill("#eef4f8" if y == frente else "#a3b0be" if y < h - 4 else "#7c8a9a", (1, y, w - 2, 1))
    return s


def _tesoura() -> list[pygame.Surface]:
    """A tesoura de poda da barra, em dobro: aberta e fechada, com a ponta virada para a esquerda e para cima."""
    p = ASSETS / "png" / "hud" / "tesoura.png"
    if not p.exists():
        return [pygame.Surface((48, 48), pygame.SRCALPHA)] * 2
    aberta = pygame.image.load(str(p)).convert_alpha()
    fechada = aberta.copy()
    fechada.fill((0, 0, 0, 0), (19, 0, 5, 12))                  # a lâmina de baixo encosta na de cima
    fechada.blit(aberta, (16, 0), (19, 0, 5, 12))
    fechada.fill((0, 0, 0, 0), (0, 8, 11, 12))                  # e os cabos se juntam
    fechada.blit(aberta, (2, 10), (0, 8, 9, 12))
    return [pygame.transform.flip(pygame.transform.scale2x(i), True, False) for i in (aberta, fechada)]


class PodaScene:
    overlay = False

    def __init__(self, game, gs, pot, on_done) -> None:
        self.game, self.gs, self.pot, self.on_done = game, gs, pot, on_done
        self.t = 0.0
        self.cortes = 0                             # quantos já saíram do galho
        self.na_bandeja = 0                            # quantos já pousaram
        self.corte_t = 9.0                          # desde a última tesourada
        self.pouso_t = 9.0
        self.fim_t: float | None = None
        self.voos: list[list] = []                  # [qual bud, idade]
        self.fx = fx.Fx()
        self.rnd = random.Random(5)
        self.tela = pygame.Surface((640, 360))
        self.fundo = art.background(casa.lugar(gs.world) == "quartinho").copy()
        mesa = ASSETS / "png" / "embalar" / "fundo.png"
        if mesa.exists():
            self.fundo_mesa = pygame.image.load(str(mesa)).convert().subsurface((0, 240, 640, 360 - MESA_Y))
        else:
            self.fundo_mesa = pygame.Surface((640, 360 - MESA_Y))
            self.fundo_mesa.fill("#a87044")
        self.planta, self.galhos, self.buds = _separa(art.plant_png(GEN, "pronta"))
        self.bandeja = _bandeja()
        self.tesoura = _tesoura()
        self.pos = self._mira(0)
        import threading                            # gerar cada tom na hora de tocar engasgaria o quadro
        threading.Thread(target=lambda: [sons._ready() and sons._sound("colher", fator(i)) for i in range(len(BUDS))], daemon=True).start()

    # ---------- jogar ----------
    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q) and self.fim_t is None:
            self.game.pop()
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_e, pygame.K_SPACE) or ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.corta()

    def corta(self) -> None:
        i = self.cortes
        if i >= len(BUDS) or self.t < 0.25:
            return
        self.cortes += 1
        self.corte_t = 0.0
        self.pos = self._mira(i)                    # quem aperta rápido corta na hora: a tesoura já está lá
        sons.nota("colher", fator(i))
        self.voos.append([i, 0.0])
        bx, by, _rx, ry = BUDS[i]
        self.fx.solta("folha", PLANTA[0] + bx, PLANTA[1] + by + ry // 2, 0, -30, n=7 if i < len(BUDS) - 1 else 16, abre=46)

    def update(self, dt: float) -> None:
        self.t += dt
        self.corte_t += dt
        self.pouso_t += dt
        self.fx.update(dt)
        for v in self.voos:
            v[1] += dt
        pousou = [v for v in self.voos if v[1] >= VOO]
        self.voos = [v for v in self.voos if v[1] < VOO]
        if pousou:
            self.na_bandeja += len(pousou)
            self.pouso_t = 0.0
        if self.corte_t > 0.10 and self.cortes < len(BUDS):          # a tesoura vai para o próximo
            ax, ay = self._mira(self.cortes)
            k = min(1.0, dt * 14) if ui.MOVIMENTO else 1.0
            self.pos = (self.pos[0] + (ax - self.pos[0]) * k, self.pos[1] + (ay - self.pos[1]) * k)
        if self.na_bandeja >= len(BUDS):
            self.fim_t = (self.fim_t or 0.0) + dt
            if self.fim_t >= FIM:
                self.game.pop()
                self.on_done()

    # ---------- desenho ----------
    @staticmethod
    def _mira(i: int) -> tuple[float, float]:
        """Onde fica o canto da tesoura para cortar o bud i: a ponta no cabinho dele, vindo da direita."""
        bx, by, rx, ry = BUDS[i]
        return PLANTA[0] + bx + rx // 2, PLANTA[1] + by + ry // 2 - 4

    def _vaga(self, i: int) -> tuple[int, int]:
        """O centro do bud i pousado: de trás para a frente, e o topo da planta por cima do monte."""
        dx, dy = VAGAS[i]
        return BANDEJA.x + dx, BANDEJA.y + dy - self.buds[i].get_height() // 2 + 2

    def _balanco(self) -> float:
        """A planta sacode com a tesourada e volta."""
        if not ui.MOVIMENTO:
            return 0.0
        return math.sin(self.t * 1.7) * 1.2 + (math.sin(self.corte_t * 26) * 5 * math.exp(-self.corte_t * 6) if self.corte_t < 1 else 0)

    def _torto(self, alto: float) -> int:
        """Quanto a planta entorta nessa altura (0 no vaso, 1 no topo)."""
        return round(self._balanco() * alto * alto)

    def _planta(self, tela) -> None:
        w, h = self.planta.get_size()
        px, py = PLANTA
        for y in range(0, 280, 6):
            tela.blit(self.planta, (px + self._torto(1 - y / 280), py + y), (0, y, w, 6))
        tela.blit(self.planta, (px, py + 282), (0, 282, w, h - 282))
        for i in range(self.cortes, len(BUDS)):
            bud, bx, by = self.galhos[i]
            y = 0
            while y < bud.get_height():                        # na mesma dobra das folhas em volta
                faixa = (by + y) // 6 * 6
                alto = faixa + 6 - by - y
                tela.blit(bud, (px + bx + self._torto(1 - faixa / 280), py + by + y), (0, y, bud.get_width(), alto))
                y += alto

    def draw(self, surf, hud) -> None:
        tela = self.tela
        tela.blit(self.fundo, (0, 0))
        self._planta(tela)
        tela.blit(self.fundo_mesa, (0, MESA_Y))
        tela.fill("#5a3418", (0, MESA_Y - 2, 640, 2))
        tela.fill("#d89a5c", (0, MESA_Y, 640, 1))
        tela.fill("#7a4a26", (BANDEJA.x + 4, BANDEJA.bottom, BANDEJA.w - 2, 2))              # a sombra dela na mesa
        tela.blit(self.bandeja, BANDEJA)
        quica = 2 if self.pouso_t < 0.07 and ui.MOVIMENTO else 0             # quem acabou de cair afunda e volta
        for i in range(self.na_bandeja):
            x, y = self._vaga(i)
            tela.blit(self.buds[i], self.buds[i].get_rect(center=(x, y + (quica if i == self.na_bandeja - 1 else 0))))
        for i, idade in self.voos:
            self._voando(tela, i, idade / VOO)
        self.fx.draw(tela)
        if self.cortes < len(BUDS) or self.corte_t < 0.2:
            fecha = self.corte_t < 0.10
            x, y = round(self.pos[0]), round(self.pos[1])
            if not fecha and ui.MOVIMENTO:
                y += int(self.t * 2.5) % 2
            tela.blit(self.tesoura[fecha], (x - (4 if fecha else 0), y - (2 if fecha else 0)))
        pygame.transform.scale(tela, surf.get_size(), surf)
        self._hud(hud)

    def _voando(self, tela, i: int, k: float) -> None:
        """Pula do galho, sobe um pouco e cai no monte."""
        (x0, y0), (x1, y1) = (PLANTA[0] + BUDS[i][0], PLANTA[1] + BUDS[i][1]), self._vaga(i)
        x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k * k - (60 + BUDS[i][1] * 0.45) * k * (1 - k)         # os do alto pulam menos: não saem da tela
        tela.blit(self.buds[i], self.buds[i].get_rect(center=(round(x), round(y))))

    def _hud(self, hud) -> None:
        hud.fill((0, 0, 0, 0))
        ui.text(hud, "Primeira colheita", (24, 17), CREAM, scale=2)
        n = self.na_bandeja
        pulo = -3 if self.pouso_t < 0.10 and ui.MOVIMENTO else 0
        if n:
            txt = f"{n} g"
            ui.text(hud, txt, (BANDEJA.centerx - ui.pixfont.width(txt), BANDEJA.y - 92 + pulo), pygame.Color("#ffd75e") if n >= len(BUDS) else CREAM, scale=2)
        if self.fim_t is None:
            x, y = 12, INTERNAL_H - 20
            for key, desc in (("E", "cortar"), ("Esc", "voltar")):
                k = keycap(key)
                hud.blit(k, (x, y))
                x += k.get_width() + 5
                ui.text(hud, desc, (x, y + 1), CREAM)
                x += ui.pixfont.width(desc) + 14
