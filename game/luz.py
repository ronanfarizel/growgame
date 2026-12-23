"""A luz do quarto: cada lâmpada ilumina com a sua cor, as coisas fazem sombra no chão, a lua entra pela janela.

É um mapa de luz: um desenho com a cor da luz em cada ponto, que multiplica o quarto já pronto. Feito em células de 2x2 pixels e em
degraus com pontinhos na divisa, como a arte. A sombra é desenhada no piso, antes dos móveis: o contorno de cada coisa projetado
para longe da lâmpada, na grade do quarto. Mapa e sombras fixas ficam guardados; por quadro só anda a sombra do Ronnie.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import momentos, quarto


NOVA = True                              # Opções > Luz do quarto; False: a de antes, uma sombra igual no quarto inteiro
CEL = 2                                  # pixels por célula
ADD, MULT, CLARO = pygame.BLEND_RGB_ADD, pygame.BLEND_RGB_MULT, pygame.BLEND_RGB_MAX
BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
# a claridade do quarto sem lâmpada nenhuma, pela hora
AMBIENTE = [(0.0, (118, 119, 172)), (5.0, (120, 124, 176)), (6.5, (178, 182, 218)), (8.5, (255, 255, 255)), (15.0, (255, 255, 255)),
            (17.2, (255, 218, 182)), (18.7, (180, 146, 172)), (20.0, (124, 122, 174)), (24.0, (118, 119, 172))]
COR = {1: (190, 128, 42), 2: (150, 62, 170), 3: (170, 140, 130), "teto": (92, 84, 62), "pc": (26, 74, 104)}   # HPS, LED, Quantum
TETO_BASE = (186, 168, 152)              # com a luz do teto acesa, nem o canto mais longe fica abaixo disto
ALTURA = 118                             # da lâmpada de cultivo, em pixels acima do piso
TETO, TETO_ALTURA = (0.53, 0.05), 132    # a do teto, no canto do fundo
PASSO = math.sqrt(2) / 128               # quantos tiles vale um pixel de largura
CAIXAS = {"geladeira": (0.40, 100), "fogareiro": (0.44, 42), "pia": (0.44, 42), "despensa": (0.42, 46), "pneus": (0.36, 36),
          "lixeira": (0.22, 38)}         # móvel -> meia largura em tiles, altura em pixels


def ambiente(minutos: float) -> tuple[int, int, int]:
    h = minutos / 60 % 24
    for (h0, c0), (h1, c1) in zip(AMBIENTE, AMBIENTE[1:]):
        if h0 <= h <= h1:
            f = (h - h0) / (h1 - h0)
            return tuple(round(a + (b - a) * f) for a, b in zip(c0, c1))
    return AMBIENTE[0][1]


@lru_cache(maxsize=32)
def mancha(rx: int, ry: int, cor: tuple, passos: int = 6, curva: float = 1.5) -> pygame.Surface:
    """Luz em elipse, em degraus (raios em células, múltiplos de 4). Calcula um quarto e espelha."""
    s = pygame.Surface((rx * 2, ry * 2))
    canto = pygame.Surface((rx, ry))
    tons = [tuple(int(c * (i / passos) ** curva) for c in cor) for i in range(passos + 1)]
    for y in range(ry):
        dy = ((ry - y - 0.5) / ry) ** 2
        for x in range(rx):
            d = ((rx - x - 0.5) / rx) ** 2 + dy
            if d < 1:
                v = (1 - math.sqrt(d)) * passos
                i = int(v)
                if v - i > 0.55 and (v - i - 0.55) / 0.45 > (BAYER[(y % 4) * 4 + x % 4] + 0.5) / 16:
                    i += 1
                canto.set_at((x, y), tons[min(i, passos)])
    for vx, vy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        s.blit(pygame.transform.flip(canto, bool(vx), bool(vy)), (rx * vx, ry * vy))
    return s


def fontes(gs) -> list[tuple]:
    """As lâmpadas acesas: (x, y no piso, altura em pixels, tipo)."""
    w = gs.world
    r = [(p.col + 0.5, p.row + 0.5, ALTURA, p.lamp) for p in w.pots if p.lamp and w.lamp_on]
    return r + ([(*TETO, TETO_ALTURA, "teto")] if w.luz_acesa else [])


def projeta(pontos, fonte, base) -> list[tuple[float, float]]:
    """Leva pontos (dx de tela, altura em pixels) de uma figura em pé sobre `base` para o piso, do lado oposto da lâmpada."""
    lx, ly, alto, _ = fonte
    bx, by = base
    d = math.hypot(bx - lx, by - ly) or 1.0
    ux, uy = (bx - lx) / d, (by - ly) / d
    px, py = (uy, -ux) if uy + ux >= 0 else (-uy, ux)       # a largura da figura, atravessada em relação à luz
    out = []
    for dx, h in pontos:
        x, y = bx + px * dx * PASSO, by + py * dx * PASSO
        h = min(max(0, h), alto * 0.72)
        k = min(h / (alto - h), 2.2 / d)
        out.append((x + (x - lx) * k, y + (y - ly) * k))
    return out


class Luz:
    def __init__(self, gs) -> None:
        self.gs = gs
        self.refaz()

    def refaz(self) -> None:
        """Mudou de casa: outro formato de quarto."""
        gs = self.gs
        w, h = gs.bg.get_size()
        self.tam = ((w + 1) // CEL, (h + 1) // CEL)
        self.fora = self._corte(gs._quarto)                              # branco onde não é quarto: a luz não mexe no entorno
        x0, y0 = self._canto()
        piso = pygame.Surface(self.tam)
        piso.fill((255, 255, 255))
        cantos = [gs.camera.to_screen(*q) for q in ((0, 0), (gs.pl.cols, 0), (gs.pl.cols, gs.pl.rows), (0, gs.pl.rows))]
        pygame.draw.polygon(piso, (0, 0, 0), [((x - x0) // CEL, (y - y0) // CEL) for x, y in cantos])
        self.fora_do_piso = piso
        self._k_mapa = self._k_sombra = None
        self._mapa = self._sombra = None
        self._figuras: dict[int, tuple] = {}
        self._bordas: dict[tuple, tuple] = {}

    def _corte(self, mask) -> pygame.Surface:
        cheio = mask.to_surface(setcolor=(0, 0, 0, 255), unsetcolor=(255, 255, 255, 255)).convert()
        cel = pygame.transform.scale(cheio, self.tam)
        out = cel.copy()
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):                     # uma célula de folga: sem isto sobra um fio claro na beirada
            out.blit(cel, d, special_flags=pygame.BLEND_RGB_MIN)
        return out

    def _canto(self) -> tuple[int, int]:
        x, y = self.gs.camera.to_screen(0, 0)
        return x - self.gs.bg_origin[0], y - self.gs.bg_origin[1]

    def _tela(self, cel: pygame.Surface) -> pygame.Surface:
        return pygame.transform.scale(cel, (cel.get_width() * CEL, cel.get_height() * CEL)).convert()

    # ---------- o mapa de luz, por cima de tudo ----------
    def ilumina(self, surf) -> None:
        w = self.gs.world
        key = (round(w.clock.minutes / 3), tuple(fontes(self.gs)), w.janela_fechada)
        if key != self._k_mapa:
            self._k_mapa, self._mapa = key, self._tela(self._faz_mapa())
        surf.blit(self._mapa, self._canto(), special_flags=MULT)

    def _faz_mapa(self) -> pygame.Surface:
        gs, w = self.gs, self.gs.world
        x0, y0 = self._canto()
        escuro = escuridao(w.clock.minutes)
        base = ambiente(w.clock.minutes)
        if w.luz_acesa:
            base = tuple(max(a, b) for a, b in zip(base, TETO_BASE))
        m = pygame.Surface(self.tam)
        m.fill(base)

        def soma(img, x, y) -> None:
            m.blit(img, img.get_rect(center=((x - x0) // CEL, (y - y0) // CEL)), special_flags=ADD)
        for gx, gy, alto, tipo in fontes(gs):
            x, y = gs.camera.to_screen(gx, gy)
            if tipo == "teto":
                soma(mancha(280, 208, COR["teto"], 9, 1.0), x, y - 10)
            else:
                soma(mancha(152, 112, COR[tipo]), x, y - 60)
                soma(mancha(64, 36, COR[tipo]), x, y)
        if escuro > 0.2:
            mx, my = gs.pl.mesa
            x, y = gs.camera.to_screen(mx + 0.5, my + 0.5)
            soma(mancha(72, 52, COR["pc"]), x, y - 40)
            if not w.janela_fechada:                                     # o vidro não escurece junto: é de lá que vem a claridade
                x, y = (sum(p[i] for p in gs._vao(12)[1]) / 4 for i in (0, 1))
                soma(mancha(128, 88, (30, 40, 58)), round(x), round(y) - 30)
                vidro = [((x - x0) // CEL, (y - y0) // CEL) for x, y in gs._vao(12)[0]]
                v = pygame.Surface(self.tam)
                pygame.draw.polygon(v, (196, 200, 232), vidro)
                m.blit(v, (0, 0), special_flags=CLARO)
        m.blit(self.fora, (0, 0), special_flags=CLARO)
        return m

    # ---------- no piso, antes dos móveis ----------
    def piso(self, surf) -> None:
        self._luar(surf)
        fs = fontes(self.gs)
        if not fs:
            return
        w = self.gs.world
        key = (tuple(fs), round(escuridao(w.clock.minutes) * 8), quarto.lixeira_cheia(w), self.gs.pl.cols,
               tuple((p.col, p.row, bool(p.soil), p.plant and (p.plant.genetic, p.plant.sprite_phase())) for p in w.pots))
        x0, y0 = self._canto()
        if key != self._k_sombra:
            self._k_sombra = key
            cel = self._pinta(self._fixas(fs), pygame.Rect(0, 0, *self.tam))
            self._sombra = cel and self._tela(cel)
        if self._sombra:
            surf.blit(self._sombra, (x0, y0), special_flags=MULT)
        polis = self._do_ronnie(fs)
        if polis:
            xs, ys = [p[0] for _, pts in polis for p in pts], [p[1] for _, pts in polis for p in pts]
            r = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 2, max(ys) - min(ys) + 2).clip((0, 0, *self.tam))
            cel = self._pinta(polis, r) if r.w and r.h else None
            if cel:
                surf.blit(self._tela(cel), (x0 + r.x * CEL, y0 + r.y * CEL), special_flags=MULT)

    def _pinta(self, polis, r) -> pygame.Surface | None:
        """Da mais clara para a mais escura: onde duas se cruzam vale a mais escura, sem somar."""
        if not polis:
            return None
        m = pygame.Surface(r.size)
        m.fill((255, 255, 255))
        for v, pts in sorted(polis, key=lambda p: -p[0]):
            pygame.draw.polygon(m, (v, v, min(255, v + 14)), [(x - r.x, y - r.y) for x, y in pts])
        m.blit(self.fora_do_piso, (-r.x, -r.y), special_flags=CLARO)
        return m

    def _tom(self, fonte, base, total: int) -> int | None:
        """Quão escura é a sombra desta lâmpada nesta coisa (255 = nenhuma). De dia quase some; longe também."""
        d = math.hypot(base[0] - fonte[0], base[1] - fonte[1])
        alcance = 11 if fonte[3] == "teto" else 4.2
        if d < 0.35 or d > alcance:
            return None
        forca = (0.3 + 0.7 * escuridao(self.gs.world.clock.minutes)) * (1 - d / alcance) ** 0.7
        return 255 - int((62 if fonte[3] == "teto" else 104 if total == 1 else 88) * forca)

    def _cel(self, gx: float, gy: float) -> tuple[int, int]:
        x, y = self.gs.camera.to_screen(gx, gy)
        x0, y0 = self._canto()
        return (x - x0) // CEL, (y - y0) // CEL

    def _figura(self, img) -> list[tuple[int, int]]:
        """O contorno do desenho, em pontos. Guardado: o mesmo quadro volta muitas vezes."""
        k = id(img)
        if k not in self._figuras:
            if len(self._figuras) > 200:
                self._figuras.clear()
            m = pygame.mask.from_surface(img, 120).connected_component()
            self._figuras[k] = (img, m.outline(3))
        return self._figuras[k][1]

    def _em_pe(self, out, fs, img, rect, base) -> None:
        """Vaso, planta, cadeira, ventilador, Ronnie: a sombra tem o contorno do desenho."""
        bx, by = self.gs.camera.to_screen(*base)
        pontos = [(rect.x + x - bx, by - rect.y - y) for x, y in self._figura(img)]
        for f in fs:
            v = self._tom(f, base, len(fs))
            if v is not None and len(pontos) > 2:
                out.append((v, [self._cel(*p) for p in projeta(pontos, f, base)]))

    def _caixa(self, out, fs, x0, y0, x1, y1, alto) -> None:
        """Móvel quadrado: o pé dele e o tampo projetado, num contorno só."""
        cantos = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        base = ((x0 + x1) / 2, (y0 + y1) / 2)
        for f in fs:
            v = self._tom(f, base, len(fs))
            if v is None:
                continue
            h = min(alto, f[2] * 0.72)
            k = min(h / (f[2] - h), 1.6 / math.hypot(base[0] - f[0], base[1] - f[1]))
            tampo = [(x + (x - f[0]) * k, y + (y - f[1]) * k) for x, y in cantos]
            out.append((v, self.gs._hull([self._cel(*p) for p in cantos + tampo])))

    def _fixas(self, fs) -> list:
        gs, w, pl, out = self.gs, self.gs.world, self.gs.pl, []
        for (c, r), nome in pl.moveis.items():
            m, alto = CAIXAS[nome]
            if nome == "despensa" and pl.espelhada:
                alto = 90                                                # o armário de oficina
            self._caixa(out, fs, c + 0.5 - m, r + 0.5 - m, c + 0.5 + m, r + 0.5 + m, alto)
        cama = pl.cama
        self._caixa(out, fs, min(t[0] for t in cama) + 0.06, min(t[1] for t in cama) + 0.06, max(t[0] for t in cama) + 0.94,
                    max(t[1] for t in cama) + 0.94, 14 if gs.no_colchao else 28)
        self._caixa(out, fs, pl.mesa[0] + 0.1, pl.mesa[1] + 0.1, pl.mesa[0] + 0.9, pl.mesa[1] + 0.9, 44)
        img, (ox, oy) = gs.chair_img
        x, y = gs.camera.to_screen(*pl.cadeira)
        self._em_pe(out, fs, img, img.get_rect(topleft=(x - ox, y - oy)), (pl.cadeira[0] + 0.5, pl.cadeira[1] + 0.5))
        if gs.fan_img is not None and pl.ventilador:
            base = (pl.ventilador[0] + 0.5, pl.ventilador[1] + 0.5)
            x, y = gs.camera.to_screen(*base)
            self._em_pe(out, fs, gs.fan_img, gs.fan_img.get_rect(midbottom=(x, y + 8)), base)
        for p in w.pots:
            base = (p.col + 0.5, p.row + 0.5)
            x, y = gs.camera.to_screen(*base)
            vaso = gs.pot_img if p.soil else gs.pot_empty
            r = vaso.get_rect(midbottom=(x, y + 12))
            self._em_pe(out, fs, vaso, r, base)
            if p.plant:
                img = gs.sprites.plant(p.plant.genetic, p.plant.sprite_phase(), 0, "ok")
                self._em_pe(out, fs, img, img.get_rect(midbottom=(x, r.top + 12)), base)
        return out

    def _do_ronnie(self, fs) -> list:
        gs, out = self.gs, []
        if gs.player_img is None or gs.sit is not None or gs.dormindo is not None or not gs._no_quarto():
            return out
        p = gs.player
        x, y = gs.camera.to_screen(p.x, p.y)
        self._em_pe(out, fs, gs.player_img, gs.player_img.get_rect(midbottom=(x, y + 2)), (p.x, p.y))
        return out

    def _luar(self, surf) -> None:
        """A lua pela janela: o desenho do vidro no chão, com o caixilho no meio, andando devagar pela noite."""
        gs, w = self.gs, self.gs.world
        k = momentos.luz(w.clock.minutes)[2] * (0.3 if w.luz_acesa else 0.4 if fontes(gs) else 1.0)
        if k <= 0.05 or w.janela_fechada:
            return
        win, chao = gs._vao(6 + (w.clock.minutes / 60 - 18) % 24)

        def corta(q, a, b):
            (p0, p1, p2, p3) = q
            em = lambda i, j, f: (i[0] + (j[0] - i[0]) * f, i[1] + (j[1] - i[1]) * f)  # noqa: E731
            return [em(p0, p1, a), em(p0, p1, b), em(p3, p2, b), em(p3, p2, a)]
        gs._add_poly(surf, gs._hull(win + chao), (int(5 * k), int(8 * k), int(17 * k)))
        for folha in (corta(chao, 0.0, 0.47), corta(chao, 0.53, 1.0)):
            cx, cy = sum(p[0] for p in folha) / 4, sum(p[1] for p in folha) / 4
            for cresce, v in ((1.12, 13), (1.0, 44), (0.78, 18)):
                gs._add_poly(surf, [(cx + (x - cx) * cresce, cy + (y - cy) * cresce) for x, y in folha],
                             (int(v * 0.72 * k), int(v * 1.0 * k), int(v * 1.5 * k)))

    # ---------- a beirada acesa do Ronnie ----------
    def beirada(self, surf, img, rect) -> None:
        """Um fio de luz no lado dele que está virado para a lâmpada de cultivo mais perto."""
        p = self.gs.player
        perto = [(math.hypot(f[0] - p.x, f[1] - p.y), f) for f in fontes(self.gs) if f[3] != "teto"]
        if not perto:
            return
        d, f = min(perto, key=lambda i: i[0])
        forca = (1 - d / 3.5) * (0.35 + 0.65 * escuridao(self.gs.world.clock.minutes))
        if not 0.3 < d < 3.5 or forca <= 0.05:
            return
        lado = 1 if (f[0] - f[1]) > (p.x - p.y) else -1
        key = (id(img), lado)
        if key not in self._bordas:
            if len(self._bordas) > 120:
                self._bordas.clear()
            m = pygame.mask.from_surface(img, 200)
            fio = m.copy()
            fio.erase(m, (-lado, 0))
            self._bordas[key] = (img, fio.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0)).convert())
        s = self._bordas[key][1].copy()
        s.fill(tuple(int(c * 0.9 * forca) for c in COR[f[3]]), special_flags=MULT)
        surf.blit(s, rect, special_flags=ADD)


def escuridao(minutos: float) -> float:
    """0 com o dia claro, 1 na noite fechada."""
    return max(0.0, min(1.0, (255 - min(ambiente(minutos)[:2])) / 136))


# ---------- o interruptor ----------
ALTURA_INTERRUPTOR = 72


def lugar_do_interruptor(pl) -> float:
    """Na parede da porta, do lado de quem entra: a posição ao longo dela, em tiles."""
    return pl.porta - 0.13


def draw_interruptor(surf, gs, luzinha: bool = False) -> None:
    """A placa na parede; com `luzinha`, só o ponto laranja que deixa achar no escuro (depois da luz, para não apagar junto)."""
    x, y = gs.camera.to_screen(0, lugar_do_interruptor(gs.pl))
    y -= ALTURA_INTERRUPTOR
    on = gs.world.luz_acesa

    def placa(cor, l, topo, fundo) -> None:                              # a parede sobe 1 px a cada 2 para a direita
        for i in range(-(l // 2), l // 2 + 1):
            surf.fill(cor, (x + i * 2, y + topo * 2 - i, 2, (fundo - topo) * 2))
    if luzinha:
        if not on and escuridao(gs.world.clock.minutes) > 0.3 and not gs.near_interruptor():      # de perto ele tapa
            placa((190, 96, 40), 3, -3, -1)
            placa((255, 176, 84), 1, -3, -1)
        return
    placa((46, 42, 44), 7, -6, 6)
    placa((226, 218, 198), 5, -5, 5)
    placa((120, 112, 104), 3, -3, 3)
    placa((250, 246, 232), 3, *((-3, 0) if on else (0, 3)))
