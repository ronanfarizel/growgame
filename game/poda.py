"""A primeira colheita da vida dele, jogada: a planta de perto e a tesoura na mão. Cada E (ou clique) corta um bud, que
cai dentro do saco do tijolinho com o som um tom acima do anterior. São os 10 buds desenhados na planta = 10 g.

Depois do último, a colheita acontece de verdade (World.use_tool) e a história segue. Esc volta sem cortar nada.
Tudo é desenhado numa tela de 640x360 e ampliado x2: a planta, o saco e a tesoura ficam na mesma grade de pixel.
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
SACO = pygame.Rect(432, 142, 132, 178)
# cada bud da arte: (x, y, metade da largura, metade da altura), na ordem de cortar, de baixo para o topo
BUDS = ((107, 206, 15, 18), (72, 173, 22, 25), (181, 149, 19, 22), (118, 151, 13, 17), (143, 147, 15, 20),
        (116, 110, 17, 18), (141, 95, 16, 17), (117, 72, 19, 19), (140, 62, 18, 17), (126, 27, 23, 28))
NOTAS = (0, 2, 4, 7, 9, 12, 14, 16, 19, 24)          # a escala que sobe, em semitons
VOO = 0.42                         # do galho até o saco
FIM = 1.2                          # o saco cheio, antes de voltar ao quarto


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


def _saco() -> tuple[pygame.Surface, pygame.Surface]:
    """(o fundo do saco, o plástico da frente): os buds ficam no meio."""
    w, h = SACO.size
    tras, frente = pygame.Surface((w, h), pygame.SRCALPHA), pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        amassa = (0, 1, 2, 2, 1, 0, 0, 1)[y // 9 % 8] if y > 14 else 0
        folga = max(0, y - h + 5)                              # os cantos de baixo, arredondados
        a, b = 2 + amassa + folga, w - 2 - (0, 0, 1, 2, 1, 1, 0, 2)[y // 11 % 8] - folga
        tras.fill((150, 172, 194, 150), (a, y, b - a, 1))
        frente.fill((206, 222, 236, 46), (a, y, b - a, 1))
        for x in (a, a + 1, b - 2, b - 1):
            frente.set_at((x, y), pygame.Color("#dbe6f0" if x in (a + 1, b - 2) else "#4d5b70"))
        if y >= h - 2:
            frente.fill("#4d5b70", (a, y, b - a, 1))
    tras.fill("#5e6e84", (4, 0, w - 8, 12))                     # a boca aberta: dentro é mais escuro
    for y0, cor in ((0, "#4d5b70"), (1, "#eef4fa"), (3, "#b9c8d8"), (12, "#eef4fa"), (14, "#b9c8d8"), (16, "#4d5b70")):
        alvo = tras if y0 < 4 else frente
        alvo.fill(cor, (3, y0, w - 6, 2 if cor != "#4d5b70" else 1))
    for x, y, a in ((14, 30, 44), (18, 40, 26), (108, 60, 34), (113, 54, 20), (22, 122, 22), (100, 134, 18)):      # os brilhos do plástico
        for k in range(a):
            frente.fill((238, 246, 252, 150), (x + k // 5, y + k, 3 if k % 9 else 2, 1))
    return tras, frente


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
        self.no_saco = 0                            # quantos já pousaram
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
        self.tras, self.frente = _saco()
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
            self.no_saco += len(pousou)
            self.pouso_t = 0.0
        if self.corte_t > 0.10 and self.cortes < len(BUDS):          # a tesoura vai para o próximo
            ax, ay = self._mira(self.cortes)
            k = min(1.0, dt * 14) if ui.MOVIMENTO else 1.0
            self.pos = (self.pos[0] + (ax - self.pos[0]) * k, self.pos[1] + (ay - self.pos[1]) * k)
        if self.no_saco >= len(BUDS):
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

    @staticmethod
    def _vaga(i: int) -> tuple[int, int]:
        """Onde o bud i descansa no saco: três por fileira, de baixo para cima."""
        fila, col = divmod(i, 3)
        x = SACO.x + 34 + col * 32 + (8 if fila % 2 else 0)
        return (SACO.centerx if i == len(BUDS) - 1 else x), SACO.bottom - 26 - fila * 32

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
        amassa = 2 if self.pouso_t < 0.08 and ui.MOVIMENTO else 0            # o saco sente o peso
        tela.blit(self.tras, (SACO.x, SACO.y + amassa))
        for i in range(self.no_saco):
            x, y = self._vaga(i)
            tela.blit(self.buds[i], self.buds[i].get_rect(center=(x, y + (amassa if i == self.no_saco - 1 else 0))))
        for i, idade in self.voos:
            k = idade / VOO
            (x0, y0), (x1, y1) = (PLANTA[0] + BUDS[i][0], PLANTA[1] + BUDS[i][1]), self._vaga(i)
            if k > 0.62:                                                     # já passou da boca: por trás do plástico
                self._voando(tela, i, k, x0, y0, x1, y1)
        tela.blit(self.frente, (SACO.x, SACO.y + amassa))
        for i, idade in self.voos:
            k = idade / VOO
            if k <= 0.62:
                (x0, y0), (x1, y1) = (PLANTA[0] + BUDS[i][0], PLANTA[1] + BUDS[i][1]), self._vaga(i)
                self._voando(tela, i, k, x0, y0, x1, y1)
        self.fx.draw(tela)
        if self.cortes < len(BUDS) or self.corte_t < 0.2:
            fecha = self.corte_t < 0.10
            x, y = round(self.pos[0]), round(self.pos[1])
            if not fecha and ui.MOVIMENTO:
                y += int(self.t * 2.5) % 2
            tela.blit(self.tesoura[fecha], (x - (4 if fecha else 0), y - (2 if fecha else 0)))
        pygame.transform.scale(tela, surf.get_size(), surf)
        self._hud(hud)

    def _voando(self, tela, i, k, x0, y0, x1, y1) -> None:
        """Sobe um pouco, passa por cima da boca do saco e cai dentro dele."""
        boca = (SACO.centerx, SACO.y - 22)
        a, b = (1 - k) ** 2, k * k
        m = 2 * k * (1 - k)
        topo = (boca[0], boca[1] - 60)
        x, y = a * x0 + m * topo[0] + b * x1, a * y0 + m * topo[1] + b * y1
        tela.blit(self.buds[i], self.buds[i].get_rect(center=(round(x), round(y))))

    def _hud(self, hud) -> None:
        hud.fill((0, 0, 0, 0))
        ui.text(hud, "Primeira colheita", (24, 17), CREAM, scale=2)
        n = self.no_saco
        pulo = -3 if self.pouso_t < 0.10 and ui.MOVIMENTO else 0
        if n:
            txt = f"{n} g"
            ui.text(hud, txt, (SACO.centerx - ui.pixfont.width(txt), SACO.y - 34 + pulo), pygame.Color("#ffd75e") if n >= len(BUDS) else CREAM, scale=2)
        if self.fim_t is None:
            x, y = 12, INTERNAL_H - 20
            for key, desc in (("E", "cortar"), ("Esc", "voltar")):
                k = keycap(key)
                hud.blit(k, (x, y))
                x += k.get_width() + 5
                ui.text(hud, desc, (x, y + 1), CREAM)
                x += ui.pixfont.width(desc) + 14
