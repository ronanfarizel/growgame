"""Inspecionar a janela: a janela de perto, com a cortina balançando de leve e o céu da hora lá fora.

Arte, na ordem de preferência:
1. inspecao/janela_hora_<horário>.png + _cortina.png (8 horários, docs/BRIEFING_JANELA_HORARIOS.md): a cena
   da hora (fundindo com o horário vizinho) e a cortina balançando por código em 12 quadros;
2. inspecao/janela_00..11.png (12 quadros prontos da cortina; janela_noite_* de noite);
3. a janela desenhada por código.
Q, Esc, E ou clique = voltar. O tempo fica parado.
"""
from __future__ import annotations

import math

import pygame

from game import inspect_art as art, ui
from game.config import ASSETS, INTERNAL_W, INTERNAL_H, WINDOW_PHOTOPERIOD, TIER_NAMES, LIGHT_TIER_CAP, LAMPS
from game.hudart import frame, keycap, CREAM

C = pygame.Color
FRAMES = 12
FPS = 6                          # 12 quadros a 6 por segundo: a cortina vai e volta em 2 s
SCREEN_H = 720                   # a arte enche a altura da tela, encostada à esquerda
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
ART_X = 40                       # onde a arte de horário fica na tela (x)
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
    """Cena e cortina da hora, já fundidas com o horário vizinho. None se a arte não estiver completa."""
    if any(_hora(n) is None or _hora(n, "_cortina") is None for n, _ in HOURS):
        return None
    a, b, wb = hour_mix(minutes / 60)
    out = []
    for part in ("", "_cortina"):
        img = _hora(a, part).convert_alpha()
        if wb > 0.01:
            top = _hora(b, part).convert_alpha()
            top.set_alpha(round(255 * wb))
            if part:                                   # cortina: funde só a cor, sem somar transparência
                base = img.copy()
                base.blit(top, (0, 0))
                mask = pygame.mask.from_surface(img, 1)
                img = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
                img.blit(base, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            else:
                img.blit(top, (0, 0))
        out.append(img)
    return out[0], out[1]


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
        self.puffs: list[list[float]] = []
        self.bg = pygame.transform.scale_by(art.background(), 2)
        self.scene_img: pygame.Surface | None = None
        self.curtain: list[pygame.Surface] = []
        self.frames: list[pygame.Surface] = []
        hour = load_hour(self.minutos)
        if hour is not None:
            plate, layer = (pygame.transform.scale_by(i, SCREEN_H / i.get_height()) for i in hour)
            self.scene_img = plate
            self.curtain = sway_curtain(layer)
            self.bg = self._wall_from(hour[0], ART_X)
        else:
            raw = load_frames(sun_strength(self.minutos) <= 0)
            self.frames = [pygame.transform.scale_by(f, SCREEN_H / f.get_height()) for f in raw]
            if self.frames:
                self.bg = self._wall_from(raw[0])

    def _wall_from(self, art_frame: pygame.Surface, x_art: int = 0) -> pygame.Surface:
        """Fundo à direita da arte: a cor da parede da borda, linha a linha, com mediana vertical larga (some
        o varão e o peitoril que encostam na borda) e um leve escurecer para longe da janela."""
        w, h = art_frame.get_size()
        k = SCREEN_H / h
        col = [art_frame.get_at((w - 3, y)) for y in range(h)]
        half = max(8, h // 6)
        rows = []
        for y in range(h):
            win = sorted(col[max(0, y - half):y + half + 1], key=lambda c: c.r + c.g + c.b)
            rows.append(win[len(win) // 2])
        lcol = [art_frame.get_at((2, y)) for y in range(h)]
        lrows = []
        for y in range(h):
            win = sorted(lcol[max(0, y - half):y + half + 1], key=lambda c: c.r + c.g + c.b)
            lrows.append(win[len(win) // 2])
        out = pygame.Surface((INTERNAL_W * 2, SCREEN_H))
        x0 = x_art + round(w * k) - 2
        for y in range(SCREEN_H):
            c = rows[min(h - 1, int(y / k))]
            pygame.draw.line(out, c, (x0, y), (out.get_width(), y))
            if x_art > 0:
                pygame.draw.line(out, lrows[min(h - 1, int(y / k))], (0, y), (x_art + 2, y))
        shade = pygame.Surface((out.get_width() - x0, SCREEN_H), pygame.SRCALPHA)
        for x in range(shade.get_width()):
            pygame.draw.line(shade, (0, 0, 0, min(70, x // 6)), (x, 0), (x, SCREEN_H))
        out.blit(shade, (x0, 0))
        return out

    def handle(self, ev) -> None:
        if (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_q, pygame.K_ESCAPE, pygame.K_e, pygame.K_SPACE)) \
                or (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1):
            if self.falas and self.fala_i < len(self.falas) - 1 and getattr(ev, "key", None) != pygame.K_ESCAPE:
                self.fala_i += 1
                return
            self.close()

    def close(self) -> None:
        self.game.pop()
        if self.on_done:
            self.on_done()

    def update(self, dt: float) -> None:
        self.t += dt
        if self.fumaca:                                  # fumaça saindo pela janela (o baseado na mão)
            import random
            if random.random() < dt * 5:
                self.puffs.append([INTERNAL_W * 2 * 0.62 + random.uniform(-20, 20), INTERNAL_H * 2 * 0.86,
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
            surf.blit(self.scene_img, (ART_X, 0))
            surf.blit(self.curtain[int(self.t * FPS) % FRAMES], (ART_X, 0))
            self._draw_hud(hud, k)
            return
        if self.frames:
            img = self.frames[int(self.t * FPS) % FRAMES]
            surf.blit(img, (0, 0))
        else:
            self._draw_code(surf, k)
        if k > 0:                                                   # o sol entrando no quarto
            beam = pygame.Surface(surf.get_size())
            pygame.draw.polygon(beam, (int(40 * k), int(34 * k), int(18 * k)),
                                [(WIN.x + 60, WIN.y + 40), (WIN.right - 120, WIN.y + 40),
                                 (WIN.right + 160, INTERNAL_H * 2), (WIN.x + 260, INTERNAL_H * 2)])
            surf.blit(beam, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self._draw_hud(hud, k)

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
        w = self.gs.world
        title = "Janela"
        tw = ui.pixfont.width(title, 2) + 28
        hud.blit(frame("placa", tw, 30), (10, 10))
        ui.text(hud, title, (24, 17), CREAM, scale=2)
        r = pygame.Rect(0, 0, 250, 66)
        r.bottomright = (INTERNAL_W - 10, INTERNAL_H - 26)
        hud.blit(frame("papel", r.w, r.h), r)
        h = w.clock.minutes / 60
        sol = ("amanhecendo: sem luz ainda" if k <= 0 and 5 <= h < 6 else "anoitecendo: sem luz" if k <= 0 and 18 <= h < 19
               else "noite: sem luz" if k <= 0 else "sol fraco" if k < 0.5 else "sol forte")
        lines = [f"Agora: {sol}",
                 f"Luz natural {WINDOW_PHOTOPERIOD}/{24 - WINDOW_PHOTOPERIOD}, das 6h às 18h.",
                 f"Florando só na janela: flor {TIER_NAMES[LIGHT_TIER_CAP[0]]}."]
        if w.has_lamp:
            lines[2] = f"Com {LAMPS[w.lamp_level]['nome']}: flor {TIER_NAMES[LIGHT_TIER_CAP[w.lamp_level]]}."
        if self.falas:                                          # pensamento do Ronnie na janela
            fala = self.falas[min(self.fala_i, len(self.falas) - 1)]
            from game.historia import _wrap
            linhas = _wrap(fala, INTERNAL_W - 350)                # sem passar por cima da tecla E
            fh = max(44, 20 + 13 * len(linhas))
            fr = pygame.Rect(24, INTERNAL_H - 34 - fh, INTERNAL_W - 300, fh)
            hud.blit(frame("placa", fr.w, fr.h), fr)
            for i, linha in enumerate(linhas):
                ui.text(hud, linha, (fr.x + 12, fr.y + 10 + 13 * i), CREAM)
            kk = keycap("E")
            hud.blit(kk, (fr.right - kk.get_width() - 8, fr.bottom - kk.get_height() - 5))
        for i, line in enumerate(lines):
            ui.ink(hud, line, (r.x + 12, r.y + 12 + i * 14), ui.INK if i == 0 else ui.INK_MUTED)
        k_img = keycap("Q")
        hud.blit(k_img, (12, INTERNAL_H - 20))
        ui.text(hud, "voltar", (12 + k_img.get_width() + 5, INTERNAL_H - 19), CREAM)
