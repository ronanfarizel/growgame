"""Inspecionar a janela: a janela de perto, com a cortina balançando de leve e o céu da hora lá fora.

Arte, na ordem de preferência:
1. inspecao/janela_hora_<horário>.png + _cortina.png (8 horários, docs/BRIEFING_JANELA_HORARIOS.md): a cena
   da hora (fundindo com o horário vizinho) e a cortina balançando por código em 12 quadros;
2. inspecao/janela_00..11.png (12 quadros prontos da cortina; janela_noite_* de noite);
No quartinho a janela é outra (inspecao/janela_quartinho_<horário>.png, a tela inteira): sem cortina, e fechada fica escura.
3. a janela desenhada por código.
A janela fica no centro. Depois das falas a caixa some e dá para ficar olhando o quanto quiser (pássaros de dia, um avião
de noite); Q, Esc, E ou clique = voltar; F abre e fecha.
A paisagem fica parada, como foi pintada (Ronan, 22/12). O tempo também.
"""
from __future__ import annotations

import math

import pygame

from game import inspect_art as art, ui
from game.config import ASSETS, INTERNAL_W, INTERNAL_H
from game.hudart import frame, keycap, CREAM

C = pygame.Color
FRAMES = 12
FPS = 6                          # 12 quadros a 6 por segundo: a cortina vai e volta em 2 s
SCREEN_H = 720                   # a arte enche a altura da tela, no centro
WIN = pygame.Rect(180, 40, 640, 480)     # vão da janela (de onde sai o feixe de sol; e a janela provisória)


def load_frames(night: bool = False) -> list[pygame.Surface]:
    """Quadros da arte (todos os 12 ou nenhum). De noite usa janela_noite_* se existir."""
    if night and (ASSETS / "png" / "inspecao" / "janela_noite_00.png").exists():
        pre = "janela_noite_"
    else:
        pre = "janela_"
    out = []
    for i in range(FRAMES):
        p = ASSETS / "png" / "inspecao" / f"{pre}{i:02d}.png"
        if not p.exists():
            return []
        out.append(pygame.image.load(str(p)))
    return out


# Horários da arte e a hora (do dia) em que cada um vale inteiro; entre dois, a cena funde.
HOURS = [("madrugada", 2.5), ("amanhecer", 6.0), ("manha", 8.5), ("meio_dia", 12.0), ("tarde", 15.5),
         ("por_do_sol", 18.0), ("anoitecer", 20.0), ("noite", 22.5)]
# A do quartinho tem quatro pinturas; as repetidas seguram o tom no meio do dia e a noite inteira.
HOURS_QUARTINHO = [("amanhecer", 6.0), ("meio_dia", 10.0), ("meio_dia", 15.0), ("fim_de_tarde", 17.75), ("noite", 19.75),
                   ("noite", 28.5)]
VIDROS = [pygame.Rect(364, 122, 260, 94), pygame.Rect(656, 122, 260, 94),      # os vidros do quartinho (px da tela)
          pygame.Rect(364, 248, 260, 338), pygame.Rect(656, 248, 260, 338)]
CEU_QUARTINHO = pygame.Rect(364, 122, 552, 190)
CEU = pygame.Rect(178, 96, 336, 210)     # o céu livre entre a cortina e a folha aberta (px da tela, a partir da arte)
PASSA_S, PASSA_CADA = 11.0, 19.0         # quanto um pássaro ou avião leva para cruzar o céu, e de quanto em quanto tempo
SAIR_DEPOIS = 0.8                        # quem está apertando E nas falas não sai da janela sem querer
SWAY_PX, TIE_F = 7, 0.5          # balanço máximo da ponta da cortina (px na tela) e altura da abraçadeira


def hour_mix(hour: float, horas=HOURS) -> tuple[str, str, float]:
    """(horário de antes, horário de depois, peso do de depois) para uma hora do dia."""
    pts = horas + [(horas[0][0], horas[0][1] + 24)]
    h = hour if hour >= horas[0][1] else hour + 24
    for (a, ha), (b, hb) in zip(pts, pts[1:]):
        if ha <= h < hb:
            return a, b, (h - ha) / (hb - ha)
    return horas[-1][0], horas[0][0], 0.0


def _hora(name: str, part: str = "") -> pygame.Surface | None:
    p = ASSETS / "png" / "inspecao" / f"janela_hora_{name}{part}.png"
    return pygame.image.load(str(p)) if p.exists() else None


def load_hour(minutes: float) -> tuple[pygame.Surface, pygame.Surface] | None:
    """Cena e cortina da hora. None se a arte não estiver completa. Vale a pintura do horário mais perto, sempre
    nítida; só o tom caminha para o do vizinho (fundir as duas pinturas deixava a vista turva)."""
    if any(_hora(n) is None or _hora(n, "_cortina") is None for n, _ in HOURS):
        return None
    perto, outro, peso = _mais_perto(hour_mix(minutes / 60))
    cena, cortina = _hora(perto).convert_alpha(), _hora(perto, "_cortina").convert_alpha()
    _tom(cena, _hora(outro).convert_alpha(), peso, cena, cortina)
    return cena, cortina


def load_quartinho(minutes: float) -> pygame.Surface | None:
    """A janela do quartinho na hora, com a parede em volta. None se faltar arte."""
    pasta = ASSETS / "png" / "inspecao"
    if any(not (pasta / f"janela_quartinho_{n}.png").exists() for n, _ in HOURS_QUARTINHO):
        return None
    perto, outro, peso = _mais_perto(hour_mix(minutes / 60, HOURS_QUARTINHO))
    cena, vizinha = (pygame.image.load(str(pasta / f"janela_quartinho_{n}.png")).convert_alpha() for n in (perto, outro))
    _tom(cena, vizinha, peso, cena)
    return cena


def _mais_perto(mix: tuple[str, str, float]) -> tuple[str, str, float]:
    a, b, wb = mix
    return (a, b, wb) if wb < 0.5 else (b, a, 1 - wb)


def _tom(cena: pygame.Surface, vizinha: pygame.Surface, peso: float, *imgs: pygame.Surface) -> None:
    """Leva o tom das imagens para o da pintura vizinha, sem misturar os desenhos."""
    de, para = pygame.transform.average_color(cena)[:3], pygame.transform.average_color(vizinha)[:3]
    tom = [d + (p - d) * peso * 0.6 for d, p in zip(de, para)]
    escurece = [min(255, round(255 * t / max(1, d))) for t, d in zip(tom, de)]
    clareia = [max(0, round(t - d)) for t, d in zip(tom, de)]
    for img in imgs:
        img.fill(escurece, special_flags=pygame.BLEND_RGB_MULT)
        img.fill(clareia, special_flags=pygame.BLEND_RGB_ADD)


def sway_curtain(layer: pygame.Surface) -> list[pygame.Surface]:
    """12 quadros da cortina: cada linha anda para o lado; pouco perto do varão, mais na ponta solta."""
    box = layer.get_bounding_rect()
    top, bot = box.top, box.bottom
    frames = []
    for i in range(FRAMES):
        ph = math.tau * i / FRAMES
        f_img = pygame.Surface(layer.get_size(), pygame.SRCALPHA)
        f_img.blit(layer, (0, 0), pygame.Rect(0, 0, layer.get_width(), top))
        for y in range(top, bot):
            f = (y - top) / max(1, bot - top)
            amp = SWAY_PX * (0.3 * math.sin(math.pi * f / TIE_F) if f < TIE_F else (f - TIE_F) / (1 - TIE_F))
            dx = round(amp * math.sin(ph - 2.2 * f))
            f_img.blit(layer, (dx, y), pygame.Rect(0, y, layer.get_width(), 1))
        frames.append(f_img)
    return frames


def sun_strength(minutes: float) -> float:
    t = minutes / 60
    return math.sin(math.pi * (t - 6) / 12) if 6 <= t < 18 else 0.0


class WindowScene:
    overlay = False

    def __init__(self, game, game_scene, falas: list[str] | None = None, on_done=None, fumaca: bool = False,
                 minutos: float | None = None) -> None:
        self.game, self.gs = game, game_scene
        self.minutos = game_scene.world.clock.minutes if minutos is None else minutos     # hora da vista
        self.t = 0.0
        self.falas, self.fala_i, self.on_done, self.fumaca = list(falas or []), 0, on_done, fumaca
        self.livre_t = 0.0 if self.falas else SAIR_DEPOIS       # segundos desde que a caixa de fala sumiu
        self.art_x = 0
        self.puffs: list[list[float]] = []
        self.bg = pygame.transform.scale_by(art.background(), 2)
        self.scene_img: pygame.Surface | None = None
        self.curtain: list[pygame.Surface] = []
        self.frames: list[pygame.Surface] = []
        self.pano: pygame.Surface | None = None
        from game import casa
        no_quartinho = game_scene is not None and casa.lugar(game_scene.world) == "quartinho"
        self.quartinho = load_quartinho(self.minutos) if no_quartinho else None
        hour = load_hour(self.minutos) if self.quartinho is None else None
        if self.quartinho is not None:
            self.quartinho = pygame.transform.scale_by(self.quartinho, 2)
        elif hour is not None:
            plate, layer = (pygame.transform.scale_by(i, SCREEN_H / i.get_height()) for i in hour)
            self.scene_img = plate
            k = SCREEN_H / hour[0].get_height()
            from game.procedural import tecido
            self.pano = tecido(round(292 * k), round(302 * k), 4)
            if self.pano is not None:
                de, para = pygame.transform.average_color(_hora("manha", "_cortina"), consider_alpha=True), \
                    pygame.transform.average_color(hour[1], consider_alpha=True)
                self.pano.fill([min(255, round(235 * b / max(1, a))) for a, b in zip(de[:3], para[:3])],
                               special_flags=pygame.BLEND_RGB_MULT)
            self.curtain = sway_curtain(layer)
            self.art_x = (INTERNAL_W * 2 - plate.get_width()) // 2
            self.bg = self._wall_from(hour[0], self.art_x)
        else:
            raw = load_frames(sun_strength(self.minutos) <= 0)
            self.frames = [pygame.transform.scale_by(f, SCREEN_H / f.get_height()) for f in raw]
            if self.frames:
                self.art_x = (INTERNAL_W * 2 - self.frames[0].get_width()) // 2
                self.bg = self._wall_from(raw[0], self.art_x)

    def _wall_from(self, art_frame: pygame.Surface, x_art: int) -> pygame.Surface:
        """Parede dos dois lados da arte: sai da cor da borda e se acalma num tom só, escurecendo para os cantos."""
        w, h = art_frame.get_size()
        k = SCREEN_H / h
        out = pygame.Surface((INTERNAL_W * 2, SCREEN_H))
        half = max(8, h // 6)
        x_dir = x_art + round(w * k) - 2
        for coluna, x0, passo in ((2, x_art + 1, -1), (w - 3, x_dir, 1)):
            col = [art_frame.get_at((coluna, y))[:3] for y in range(h)]
            borda = []                                       # mediana vertical: some o varão e o peitoril da borda
            for y in range(h):
                win = sorted(col[max(0, y - half):y + half + 1], key=sum)
                borda.append(win[len(win) // 2])
            tira = pygame.Surface((1, h))
            for y, c in enumerate(borda):
                tira.set_at((0, y), c)
            lisa = pygame.transform.smoothscale(pygame.transform.smoothscale(tira, (1, 3)), (1, SCREEN_H))
            tira = pygame.transform.smoothscale(tira, (1, SCREEN_H))
            largura = x0 + 1 if passo < 0 else out.get_width() - x0
            for d in range(largura):
                x = x0 + passo * d
                out.blit(tira, (x, 0))
                lisa.set_alpha(min(255, d * 3))
                out.blit(lisa, (x, 0))
                f = 255 - min(70, d // 4)
                out.fill((f, f, f), (x, 0, 1, SCREEN_H), special_flags=pygame.BLEND_RGB_MULT)
        return out

    @property
    def fechada(self) -> bool:
        return self.gs is not None and self.gs.world.janela_fechada

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f and not self.falando() and self.gs is not None:
            from game import sons
            self.gs.world.mexe_janela()
            sons.play("mochila")
            return
        if (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_q, pygame.K_ESCAPE, pygame.K_e, pygame.K_SPACE)) \
                or (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1):
            sair = getattr(ev, "key", None) in (pygame.K_ESCAPE, pygame.K_q)
            if self.falando() and not sair:
                self.fala_i += 1                          # depois da última, a caixa some e ele fica olhando
                return
            if sair or self.livre_t >= SAIR_DEPOIS:
                self.close()

    def falando(self) -> bool:
        return self.fala_i < len(self.falas)

    def close(self) -> None:
        self.game.pop()
        if self.on_done:
            self.on_done()

    def update(self, dt: float) -> None:
        self.t += dt
        if not self.falando():
            self.livre_t += dt
        if self.fumaca:                                  # fumaça saindo pela janela (o baseado na mão)
            import random
            if random.random() < dt * 5:
                self.puffs.append([INTERNAL_W + random.uniform(-20, 20), INTERNAL_H * 2 * 0.90,
                                   0.0, random.uniform(2.5, 4.0), random.uniform(6, 12)])
            for p in self.puffs:
                p[2] += dt
                p[1] -= 40 * dt
                p[0] += math.sin(p[2] * 2 + p[4]) * 12 * dt
            self.puffs = [p for p in self.puffs if p[2] < p[3]]

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        self._draw_scene(surf, hud)
        for x, y, age, life, r in self.puffs:            # fumaça em blocos (pixel), clareando até sumir
            a = int(170 * (1 - age / life))
            rr = int(r + age * 6) // 4 * 4
            puff = pygame.Surface((rr * 2, rr * 2), pygame.SRCALPHA)
            pygame.draw.rect(puff, (220, 220, 212, a), (0, rr // 2, rr * 2, rr))
            pygame.draw.rect(puff, (220, 220, 212, a), (rr // 2, 0, rr, rr * 2))
            surf.blit(puff, (int(x) - rr, int(y) - rr))

    def _draw_scene(self, surf, hud) -> None:
        k = sun_strength(self.minutos)
        if self.quartinho is not None:
            surf.blit(self.quartinho, (0, 0))
            if self.fechada:
                for v in VIDROS:
                    surf.fill((62, 58, 66), v, special_flags=pygame.BLEND_RGB_MULT)
            else:
                for v in VIDROS:                                    # os caixilhos ficam na frente do que passa
                    self._draw_passando(surf, k > 0, CEU_QUARTINHO, v)
            self._draw_hud(hud, k)
            return
        surf.blit(self.bg, (0, 0))
        if self.scene_img is not None:                              # a arte já tem a luz da hora
            surf.blit(self.scene_img, (self.art_x, 0))
            if self.fechada and self.pano is not None:
                surf.blit(self.pano, (self.art_x + round(12 * SCREEN_H / 347), round(28 * SCREEN_H / 347)))
                self._draw_hud(hud, k)
                return
            self._draw_passando(surf, k > 0)
            surf.blit(self.curtain[int(self.t * FPS) % FRAMES], (self.art_x, 0))
            self._draw_hud(hud, k)
            return
        if self.frames:
            img = self.frames[int(self.t * FPS) % FRAMES]
            surf.blit(img, (self.art_x, 0))
        else:
            self._draw_code(surf, k)
        if k > 0:                                                   # o sol entrando no quarto
            beam = pygame.Surface(surf.get_size())
            pygame.draw.polygon(beam, (int(40 * k), int(34 * k), int(18 * k)),
                                [(WIN.x + 60, WIN.y + 40), (WIN.right - 120, WIN.y + 40),
                                 (WIN.right + 160, INTERNAL_H * 2), (WIN.x + 260, INTERNAL_H * 2)])
            surf.blit(beam, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self._draw_hud(hud, k)

    def _draw_passando(self, surf, dia: bool, ceu: pygame.Rect | None = None, vidro: pygame.Rect | None = None) -> None:
        """De tempos em tempos algo cruza o céu: três pássaros de dia, um avião piscando de noite."""
        p = ((self.t + PASSA_CADA - 3.0) % PASSA_CADA) / PASSA_S       # o primeiro aparece aos 3 s
        if p >= 1:
            return
        volta = int((self.t + PASSA_CADA - 3.0) // PASSA_CADA)
        ceu = ceu or CEU.move(self.art_x, 0)
        surf.set_clip(ceu.clip(vidro) if vidro else ceu)
        x = ceu.x + p * (ceu.w + 90) - 45
        y = ceu.y + 40 + (volta * 53) % 80 - p * 24
        if dia:
            for i, (dx, dy) in enumerate(((0, 0), (-22, 9), (-27, -11))):
                asa = int((self.t * 5 + i * 0.7) % 2)            # asas para cima e para baixo
                cx, cy = int(x + dx) // 2 * 2, int(y + dy) // 2 * 2
                for ox, oy in ((-4, -2), (-2, 0), (0, 0), (2, 0), (4, -2)) if asa else ((-4, 2), (-2, 0), (0, 0), (2, 0), (4, 2)):
                    surf.fill(C("#3a4450"), (cx + ox, cy + oy, 2, 2))
        else:
            cx, cy = int(x) // 2 * 2, int(y) // 2 * 2
            surf.fill(C("#8f98b0"), (cx - 2, cy, 6, 2))
            if self.t % 1.2 < 0.18:
                surf.fill(C("#ffffff"), (cx + 4, cy - 2, 4, 4))
            if (self.t + 0.6) % 1.2 < 0.18:
                surf.fill(C("#ff5a4a"), (cx - 4, cy, 4, 4))
        surf.set_clip(None)

    def _draw_code(self, surf, k: float) -> None:
        """Janela provisória: céu, duas folhas de vidro, peitoril e a cortina vinho balançando."""
        sky = WIN.inflate(-60, -60)
        day = k > 0
        top, bot = (C("#5aa8e8"), C("#bfe2f6")) if day else (C("#0c1430"), C("#26305a"))
        for y in range(sky.h):
            pygame.draw.line(surf, top.lerp(bot, y / sky.h), (sky.x, sky.y + y), (sky.right - 1, sky.y + y))
        if day:
            cx = sky.x + 60 + (sky.w - 120) * (self.gs.world.clock.minutes / 60 - 6) / 12
            pygame.draw.circle(surf, C("#fff2b0"), (int(cx), sky.y + 70), 26)
            for i, (x, y) in enumerate(((90, 150), (300, 110))):        # nuvens passando devagar
                x = sky.x + (x + self.t * 6) % (sky.w + 80) - 40
                for dx, r in ((0, 16), (18, 20), (38, 14)):
                    pygame.draw.circle(surf, C("#ffffff"), (int(x + dx), sky.y + y), r)
        else:
            pygame.draw.circle(surf, C("#f0ecd0"), (sky.right - 90, sky.y + 70), 18)
            pygame.draw.circle(surf, top, (sky.right - 82, sky.y + 64), 16)
            for i in range(14):
                x, y = sky.x + (i * 97) % sky.w, sky.y + (i * 53) % (sky.h - 60)
                if (self.t * 2 + i) % 3 > 0.4:
                    surf.fill(C("#ffffff"), (x, y, 3, 3))
        wood, wood_d = C("#7a4a26"), C("#4e2c14")
        pygame.draw.rect(surf, wood_d, WIN, 30)
        pygame.draw.rect(surf, wood, WIN.inflate(-8, -8), 22)
        pygame.draw.rect(surf, wood, (WIN.centerx - 9, sky.y, 18, sky.h))           # meio das duas folhas
        pygame.draw.rect(surf, wood, (sky.x, WIN.centery - 6, sky.w, 12))
        sill = pygame.Rect(WIN.x - 30, WIN.bottom - 10, WIN.w + 60, 26)
        pygame.draw.rect(surf, C("#8a5a32"), sill)
        pygame.draw.rect(surf, wood_d, sill, 3)
        glass = pygame.Surface(sky.size, pygame.SRCALPHA)
        pygame.draw.polygon(glass, (255, 255, 255, 34), [(30, 0), (90, 0), (10, sky.h), (-50, sky.h)])
        surf.blit(glass, sky.topleft)
        # cortina: presa em cima, solta embaixo; balança mais quanto mais longe do varão
        pygame.draw.rect(surf, C("#3a3a3a"), (WIN.x - 40, WIN.y - 24, WIN.w + 80, 8))
        x0 = WIN.right - 170
        ph = self.t * math.tau / (FRAMES / FPS)
        left, right = [], []
        for i in range(0, WIN.h + 60, 10):
            f = i / (WIN.h + 60)
            sway = math.sin(ph - f * 2.2) * 16 * f
            pinch = 40 * math.sin(math.pi * min(1.0, f * 1.6)) if f < 0.62 else 40 * (1 - (f - 0.62) * 1.4)
            left.append((x0 + pinch + sway, WIN.y - 20 + i))
            right.append((WIN.right + 50 + sway * 0.4, WIN.y - 20 + i))
        pygame.draw.polygon(surf, C("#6e1a2c"), left + right[::-1])
        for j in range(1, 6):                                   # dobras
            pts = [(lx + (rx - lx) * j / 6, ly) for (lx, ly), (rx, _ry) in zip(left, right)]
            pygame.draw.lines(surf, C("#4a0e1c") if j % 2 else C("#8a2a3e"), False, pts, 3)
        tie_y = WIN.y + int((WIN.h + 60) * 0.62) - 20
        pygame.draw.rect(surf, C("#c8a060"), (left[0][0] + 10, tie_y - 4, 120, 8))

    def _draw_hud(self, hud, k: float) -> None:
        """Só a vista: a hora se vê no céu. Sem painel de explicação (Ronan, 21/12)."""
        if self.falando():                                      # pensamento do Ronnie na janela
            fala = self.falas[self.fala_i]
            from game.historia import _wrap
            linhas = _wrap(fala, INTERNAL_W - 350)                # sem passar por cima da tecla E
            fh = max(44, 20 + 13 * len(linhas))
            fr = pygame.Rect(150, INTERNAL_H - 24 - fh, INTERNAL_W - 300, fh)
            hud.blit(frame("placa", fr.w, fr.h), fr)            # a fala dele, como nas outras cenas
            for i, linha in enumerate(linhas):
                ui.text(hud, linha, (fr.x + 12, fr.y + 10 + 13 * i), CREAM)
            kk = keycap("E")
            hud.blit(kk, (fr.right - kk.get_width() - 8, fr.bottom - kk.get_height() - 5))
        k_img = keycap("Q")
        hud.blit(k_img, (12, INTERNAL_H - 20))
        ui.text(hud, "voltar", (12 + k_img.get_width() + 5, INTERNAL_H - 19), CREAM)
        if self.gs is not None and not self.falando() and (self.pano is not None or self.quartinho is not None):
            f_img, x = keycap("F"), 12 + k_img.get_width() + 5 + 60
            hud.blit(f_img, (x, INTERNAL_H - 20))
            ui.text(hud, "abrir" if self.fechada else "fechar a janela", (x + f_img.get_width() + 5, INTERNAL_H - 19), CREAM)
