"""Inspecionar a janela: a janela de perto, com a cortina balançando de leve e o céu da hora lá fora.

Arte, na ordem de preferência:
1. inspecao/janela_hora_<horário>.png + _cortina.png (8 horários, docs/BRIEFING_JANELA_HORARIOS.md): a cena
   da hora (fundindo com o horário vizinho) e a cortina balançando por código em 12 quadros;
2. inspecao/janela_00..11.png (12 quadros prontos da cortina; janela_noite_* de noite);
3. a janela desenhada por código.
A janela fica no centro. Depois das falas a caixa some e dá para ficar olhando o quanto quiser (pássaros de dia, um avião
de noite); Q, Esc, E ou clique = voltar; F abre e fecha.
Profundidade: a cidade de longe, os prédios do meio e os telhados de perto andam em passos diferentes com o mouse. O tempo fica parado.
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
CEU = pygame.Rect(178, 96, 336, 210)     # o céu livre entre a cortina e a folha aberta (px da tela, a partir da arte)
PASSA_S, PASSA_CADA = 11.0, 19.0         # quanto um pássaro ou avião leva para cruzar o céu, e de quanto em quanto tempo
SAIR_DEPOIS = 0.8                        # quem está apertando E nas falas não sai da janela sem querer
SWAY_PX, TIE_F = 7, 0.5          # balanço máximo da ponta da cortina (px na tela) e altura da abraçadeira


def hour_mix(hour: float) -> tuple[str, str, float]:
    """(horário de antes, horário de depois, peso do de depois) para uma hora do dia."""
    pts = HOURS + [(HOURS[0][0], HOURS[0][1] + 24)]
    h = hour if hour >= HOURS[0][1] else hour + 24
    for (a, ha), (b, hb) in zip(pts, pts[1:]):
        if ha <= h < hb:
            return a, b, (h - ha) / (hb - ha)
    return HOURS[-1][0], HOURS[0][0], 0.0


def _hora(name: str, part: str = "") -> pygame.Surface | None:
    p = ASSETS / "png" / "inspecao" / f"janela_hora_{name}{part}.png"
    return pygame.image.load(str(p)) if p.exists() else None


def load_hour(minutes: float) -> tuple[pygame.Surface, pygame.Surface] | None:
    """Cena e cortina da hora. None se a arte não estiver completa. Vale a pintura do horário mais perto, sempre
    nítida; só o tom caminha para o do vizinho (fundir as duas pinturas deixava a vista turva)."""
    if any(_hora(n) is None or _hora(n, "_cortina") is None for n, _ in HOURS):
        return None
    a, b, wb = hour_mix(minutes / 60)
    perto, outro, peso = (a, b, wb) if wb < 0.5 else (b, a, 1 - wb)
    cena, cortina = _hora(perto).convert_alpha(), _hora(perto, "_cortina").convert_alpha()
    de, para = pygame.transform.average_color(cena)[:3], pygame.transform.average_color(_hora(outro).convert_alpha())[:3]
    tom = [d + (p - d) * peso * 0.6 for d, p in zip(de, para)]
    escurece = [min(255, round(255 * t / max(1, d))) for t, d in zip(tom, de)]
    clareia = [max(0, round(t - d)) for t, d in zip(tom, de)]
    for img in (cena, cortina):
        img.fill(escurece, special_flags=pygame.BLEND_RGB_MULT)
        img.fill(clareia, special_flags=pygame.BLEND_RGB_ADD)
    return cena, cortina


# Profundidade (Ronan, 21/12): recortes da paisagem em pixels da arte (331x347; a composição é a mesma nos 8 horários)
VISTA = [(88, 164), (249, 164), (249, 278), (281, 296), (281, 298), (72, 298), (88, 279)]    # o vão livre
FRENTE = [(85, 164, 7, 32), (244, 164, 6, 32), (224, 283, 26, 16)]                            # trincos e o vasinho
MEIO = [[(60, 199), (113, 199), (114, 224), (127, 227), (129, 218), (136, 213), (165, 214), (166, 240), (190, 236),
         (208, 240), (224, 232), (290, 224), (290, 300), (60, 300)]]
PERTO = [[(60, 236), (90, 238), (102, 243), (118, 256), (134, 259), (150, 272), (164, 284), (168, 300), (60, 300)],
         [(157, 262), (166, 245), (180, 245), (185, 249), (198, 249), (200, 261), (228, 270), (224, 277), (222, 300),
          (164, 300), (166, 280)],
         [(222, 256), (226, 243), (250, 233), (290, 230), (290, 300), (222, 300)]]
PASSOS = (5, 12, 24)                     # quanto cada camada anda (px de tela): longe, meio, perto


def _espelha(img: pygame.Surface, mask: pygame.mask.Mask) -> pygame.Surface:
    """Tapa o recorte com o que está logo acima dele, espelhado: é o que aparece quando a camada da frente anda."""
    out = img.copy()
    w, h = img.get_size()
    for x in range(60, 290):
        topo = None
        for y in range(160, min(h, 300)):
            if mask.get_at((x, y)):
                topo = y if topo is None else topo
                out.set_at((x, y), out.get_at((x, max(150, topo - 1 - (y - topo) % 24))))
            else:
                topo = None
    return out


def camadas(plate: pygame.Surface) -> tuple[list[pygame.Surface], pygame.Surface]:
    """(longe, meio, perto) do tamanho da arte e a máscara do vão (branco onde a paisagem aparece)."""
    size = plate.get_size()
    base = plate.copy()
    for y in range(164, 300):                           # a paisagem continua por trás das folhas, do vasinho e do batente
        for x in (*range(91, 59, -1), *range(245, 290)):
            base.set_at((x, y), base.get_at((184 - x if x < 92 else 488 - x, y)))
    for x in range(60, 290):
        for y in range(283 if 220 <= x <= 252 else 297, 300):
            base.set_at((x, y), base.get_at((x, (566 if 220 <= x <= 252 else 592) - y)))

    def recorte(poligonos) -> pygame.mask.Mask:
        s = pygame.Surface(size, pygame.SRCALPHA)
        for p in poligonos:
            pygame.draw.polygon(s, (255, 255, 255, 255), p)
        return pygame.mask.from_surface(s)

    m_meio, m_perto = recorte(MEIO), recorte(PERTO)
    sem_perto = _espelha(base, m_perto)
    todo = m_meio.copy()
    todo.draw(m_perto, (0, 0))
    longe = _espelha(base, todo)
    nevoa = pygame.Surface((230, 136), pygame.SRCALPHA)               # o ar entre a cidade e os prédios do meio
    nevoa.fill((*pygame.transform.average_color(base, (100, 160, 140, 12))[:3], 46))
    longe.blit(nevoa, (60, 164))
    branco = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(branco, (255, 255, 255, 255), (60, 172, 230, 128))
    for i in range(8):
        branco.fill((255, 255, 255, 32 * i), (60, 164 + i, 230, 1))   # o horizonte começa macio
    longe.blit(branco, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    meio = m_meio.to_surface(setsurface=sem_perto, unsetcolor=(0, 0, 0, 0))
    perto = m_perto.to_surface(setsurface=base, unsetcolor=(0, 0, 0, 0))
    perto.fill((226, 226, 232), special_flags=pygame.BLEND_RGB_MULT)
    vao = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.polygon(vao, (255, 255, 255, 255), VISTA)
    for r in FRENTE:
        vao.fill((0, 0, 0, 0), r)
    return [longe, meio, perto], vao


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
        self.camadas, self.vao, self.pano = [], None, None
        self.olhar = [0.0, 0.0]                          # para onde ele olha (-1 a 1), seguindo o mouse aos poucos
        self.mouse = (0.0, 0.0)
        hour = load_hour(self.minutos)
        if hour is not None:
            plate, layer = (pygame.transform.scale_by(i, SCREEN_H / i.get_height()) for i in hour)
            self.scene_img = plate
            k = SCREEN_H / hour[0].get_height()
            cams, vao = camadas(hour[0])
            corte = pygame.Rect(60, 160, 230, 140)
            self.vao_pos = (round(corte.x * k), round(corte.y * k))
            self.camadas = [pygame.transform.scale_by(c.subsurface(corte), k) for c in cams]
            self.vao = pygame.transform.scale_by(vao.subsurface(corte), k)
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
        if ev.type == pygame.MOUSEMOTION:
            x, y = self.game.to_world(ev.pos)
            self.mouse = (max(-1.0, min(1.0, x / INTERNAL_W - 1)), max(-1.0, min(1.0, y / INTERNAL_H - 1)))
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
        puxa = min(1.0, dt * 3)
        alvo = (self.mouse[0] + (0.35 if ui.MOVIMENTO else 0) * math.sin(self.t * 0.5), self.mouse[1] + (0.2 if ui.MOVIMENTO else 0) * math.sin(self.t * 0.7))
        self.olhar = [o + (a - o) * puxa for o, a in zip(self.olhar, alvo)]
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
        surf.blit(self.bg, (0, 0))
        k = sun_strength(self.minutos)
        if self.scene_img is not None:                              # a arte já tem a luz da hora
            surf.blit(self.scene_img, (self.art_x, 0))
            if self.fechada and self.pano is not None:
                surf.blit(self.pano, (self.art_x + round(12 * SCREEN_H / 347), round(28 * SCREEN_H / 347)))
                self._draw_hud(hud, k)
                return
            self._draw_camadas(surf)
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

    def _draw_camadas(self, surf) -> None:
        """Paralaxe: quem está perto anda mais. O vão da janela recorta tudo."""
        tela = pygame.Surface(self.vao.get_size(), pygame.SRCALPHA)
        tela.blit(surf, (0, 0), (self.art_x + self.vao_pos[0], self.vao_pos[1], *tela.get_size()))
        for img, passo in zip(self.camadas, PASSOS):
            tela.blit(img, (round(-self.olhar[0] * passo), round(max(-1.0, min(0.0, -self.olhar[1])) * passo / 4)))
        tela.blit(self.vao, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(tela, (self.art_x + self.vao_pos[0], self.vao_pos[1]))

    def _draw_passando(self, surf, dia: bool) -> None:
        """De tempos em tempos algo cruza o céu: três pássaros de dia, um avião piscando de noite."""
        p = ((self.t + PASSA_CADA - 3.0) % PASSA_CADA) / PASSA_S       # o primeiro aparece aos 3 s
        if p >= 1:
            return
        volta = int((self.t + PASSA_CADA - 3.0) // PASSA_CADA)
        ceu = CEU.move(self.art_x, 0)
        surf.set_clip(ceu)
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
        if self.gs is not None and not self.falando() and self.pano is not None:
            f_img, x = keycap("F"), 12 + k_img.get_width() + 5 + 60
            hud.blit(f_img, (x, INTERNAL_H - 20))
            ui.text(hud, "abrir" if self.fechada else "fechar a janela", (x + f_img.get_width() + 5, INTERNAL_H - 19), CREAM)
