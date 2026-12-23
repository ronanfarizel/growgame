"""Tela de inspeção (etapa 2): a planta grande, balançando, e uma lupa: no vegetativo ela mostra a folha; na
flora, a flor (pedido do Ronan, 21/12). Problema na folha durante a flora aparece na dica.

Q, Esc, E ou clique = voltar.
O tempo do jogo fica parado enquanto você olha.
"""
from __future__ import annotations

import math
import random

import pygame

from game import animate, casa, diagnose, inspect_art as art, ui
from game.config import INTERNAL_W, INTERNAL_H
from game.hudart import frame, keycap, CREAM
from game.scenes import Scene

C = pygame.Color
PLANT_POS = (390, 660)          # base da planta grande (meio, embaixo) no mundo 1280x720
LENS_HOME = (930, 300)          # centro da lupa no mundo
LENS_SCALE = 2                  # a lupa e o que ela mostra aparecem ampliados x2
ENTER_SECONDS = 0.45
SWAYS = (0, 1, 2, 1, 0, -1, -2, -1)


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


class InspectScene(Scene):
    overlay = False

    def __init__(self, game, game_scene, pot, on_done=None) -> None:
        super().__init__(game)
        self.on_done = on_done
        self.gs = game_scene
        self.pot = pot
        self.plant = pot.plant
        self.t = 0.0
        self.mode = "folha"            # _build decide pela fase: folha ou bud
        self.glints: list[list[float]] = []
        self._rnd = random.Random(3)
        self.bg = pygame.transform.scale_by(art.background(casa.lugar(game_scene.world) == "quartinho"), 2)
        self._build()

    # ---------- arte ----------
    def _build(self) -> None:
        p = self.plant
        gen = p.genetic
        mood = "ok" if not p.alive else diagnose.leaf_state(p)
        mood = {"sede": "sede"}.get(mood, "ok")
        big = art.plant_png(gen, p.stage)
        if big is not None:
            big = animate.mood(big, mood)
        else:
            small = self.gs.sprites.plant(gen, p.sprite_phase(), 0, mood)     # 64x96, igual ao do quarto
            big = art.plant_from_sprite(small, self.gs.pot_img)                # vaso 64x44
        amp = 3.0
        self.plant_frames = [animate.sway(big, s, amp) if p.alive else big for s in SWAYS]
        self.leaf_state = diagnose.leaf_state(p)
        self.bud_state = diagnose.bud_state(p)
        lupa = art.lupa()
        self.lens_c, self.lens_r = art.lens_geometry(lupa)
        self.mode = "bud" if self.bud_state else "folha"
        self.novinha = p.stage in ("semente", "muda")          # plântula: ainda não tem folha de 7 pontas
        self.content = self._lens_content(art.bud(self.bud_state, gen) if self.bud_state
                                          else art.muda(self.leaf_state, gen) if self.novinha
                                          else art.leaf(self.leaf_state, gen))
        self.lupa = pygame.transform.scale_by(lupa, LENS_SCALE)
        self.glare = None if art.lupa_has_glare() else \
            pygame.transform.scale_by(art.glare(self.lens_c, self.lens_r), LENS_SCALE)
        self.lens_rect = self.lupa.get_rect()

    def _lens_content(self, img: pygame.Surface) -> pygame.Surface:
        """Conteúdo recortado no círculo do vidro, já no tamanho da lupa ampliada."""
        size = art.LUPA_SIZE
        s = pygame.Surface(size, pygame.SRCALPHA)
        (cx, cy), lr = self.lens_c, self.lens_r + 1
        for r in range(lr, 0, -4):                                             # vidro: fundo escuro, centro mais claro
            k = r / lr
            pygame.draw.circle(s, (int(46 - 22 * k), int(54 - 24 * k), int(46 - 20 * k)), (cx, cy), r)
        s.blit(img, img.get_rect(center=(cx, cy)))
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (cx, cy), lr)
        s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return pygame.transform.scale_by(s, LENS_SCALE)

    # ---------- eventos ----------
    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_q, pygame.K_ESCAPE, pygame.K_e):
                self.close()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if not self.lens_rect.collidepoint(self.game.to_world(ev.pos)):
                self.close()

    def close(self) -> None:
        self.game.pop()
        if self.on_done:
            self.on_done()

    def update(self, dt: float) -> None:
        self.t += dt
        if self.mode == "bud" and self.bud_state and self.t > ENTER_SECONDS:     # brilho da resina
            if self._rnd.random() < dt * (14 if self.bud_state in ("leitoso", "ambar") else 6):
                a = self._rnd.uniform(0, math.tau)
                d = self._rnd.uniform(0, self.lens_r * LENS_SCALE * 0.8)
                self.glints.append([math.cos(a) * d, math.sin(a) * d, 0.0])
        for g in self.glints:
            g[2] += dt
        self.glints = [g for g in self.glints if g[2] < 0.5]

    # ---------- desenho ----------
    def lens_center(self) -> tuple[int, int]:
        k = _ease(self.t / ENTER_SECONDS)
        x = LENS_HOME[0] + (1 - k) * 520 + math.sin(self.t * 0.9) * 6
        y = LENS_HOME[1] + math.sin(self.t * 1.3) * 7
        return int(x), int(y)

    def target_point(self, plant_rect: pygame.Rect) -> tuple[int, int]:
        """Onde a lupa "olha" na planta: uma folha do meio ou o topo (bud)."""
        img = self.plant_frames[0]
        bb = img.get_bounding_rect()
        if self.mode == "bud":
            return plant_rect.x + bb.centerx, plant_rect.y + bb.top + 30
        if self.novinha:
            return plant_rect.x + bb.centerx, plant_rect.y + bb.top + 12
        return plant_rect.x + bb.left + bb.w // 4, plant_rect.y + bb.top + bb.h // 2

    def draw(self, surf, hud) -> None:
        surf.blit(self.bg, (0, 0))
        img = self.plant_frames[int(self.t * 3) % len(self.plant_frames)]
        pr = img.get_rect(midbottom=PLANT_POS)
        shadow = pygame.Surface((220, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        surf.blit(shadow, shadow.get_rect(center=(PLANT_POS[0], PLANT_POS[1] - 6)))
        surf.blit(img, pr)
        # lupa
        cx, cy = self.lens_center()
        lc = (self.lens_c[0] * LENS_SCALE, self.lens_c[1] * LENS_SCALE)
        self.lens_rect = self.lupa.get_rect(topleft=(cx - lc[0], cy - lc[1]))
        tx, ty = self.target_point(pr)
        self._dotted(surf, (tx, ty), (cx, cy), self.lens_r * LENS_SCALE + 4)
        pygame.draw.circle(surf, CREAM, (tx, ty), 6, 2)
        surf.blit(self.content, self.lens_rect)
        for gx, gy, age in self.glints:
            a = 1 - age / 0.5
            r = 2 + int(4 * a)
            x, y = int(cx + gx), int(cy + gy)
            pygame.draw.line(surf, (255, 255, 240), (x - r, y), (x + r, y), 2)
            pygame.draw.line(surf, (255, 255, 240), (x, y - r), (x, y + r), 2)
        if self.glare is not None:
            surf.blit(self.glare, self.lens_rect)
        surf.blit(self.lupa, self.lens_rect)
        self._draw_hud(hud)

    @staticmethod
    def _dotted(surf, a, b, stop_before: float) -> None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        dist = math.hypot(dx, dy)
        n = int(max(0.0, dist - stop_before) // 12)
        for i in range(1, n):
            x, y = a[0] + dx * i * 12 / dist, a[1] + dy * i * 12 / dist
            pygame.draw.rect(surf, CREAM, (int(x) - 2, int(y) - 2, 4, 4))

    def _draw_hud(self, hud) -> None:
        p = self.plant
        st = p.inspect_state()
        # título
        title = f"{st['genetica']} · {st['fase']}"
        ui.text(hud, title, (24, 17), CREAM, scale=2)
        # painel de diagnóstico embaixo, à direita
        r = pygame.Rect(0, 0, 300, 92)
        r.bottomright = (INTERNAL_W - 10, INTERNAL_H - 26)
        hud.blit(frame("papel", r.w, r.h), r)
        lens_name = "flor" if self.mode == "bud" else "plântula" if self.novinha else "folha"
        if self.mode == "bud":
            self._regua(hud, r)
        ui.ink(hud, f"Na lupa: {lens_name}", (r.x + 12, r.y + 10), scale=1)
        text = diagnose.LEAF_TEXT[self.leaf_state] if self.mode == "folha" else diagnose.BUD_TEXT[self.bud_state]
        sede = p.alive and p.thirsty
        ui.ink(hud, "Água", (r.right - 104, r.y + 10), C("#a0402a") if sede else ui.INK_MUTED)
        ui.bar(hud, r.right - 74, r.y + 12, 62, p.water, ui.level_color(p.water))
        if sede:                                               # a gota em cima da planta, como no quarto
            topo = self.plant_frames[0].get_bounding_rect().top
            alto = PLANT_POS[1] - self.plant_frames[0].get_height() + topo
            ui.draw_bubble(hud, "sede", PLANT_POS[0] // 2, max(66, alto // 2 - 2), self.t)
            text = "Ela tá com sede: folhas caídas e sem brilho. " + (text if self.mode == "bud" else "")
        for i, line in enumerate(_wrap(text, r.w - 24)[:4]):
            ui.ink(hud, line, (r.x + 12, r.y + 26 + i * 12), ui.INK_MUTED)
        ui.ink(hud, "Dica:", (r.x + 12, r.bottom - 22), C("#7a4a1a"))
        ui.ink(hud, diagnose.advice(p), (r.x + 46, r.bottom - 22), ui.GREEN_INK)
        # teclas
        x, y = 12, INTERNAL_H - 20
        for key, desc in (("Q", "voltar"),):
            k = keycap(key)
            hud.blit(k, (x, y))
            x += k.get_width() + 3
            ui.text(hud, desc, (x + 2, y + 1), CREAM)
            x += ui.pixfont.width(desc) + 14


    PONTOS = (("Transparente: cedo", ("cedo", "transparente"), "#d8f0f4"), ("Leitoso: quase", ("leitoso",), "#f6f2e6"),
              ("Âmbar: colha!", ("ambar",), "#e3a046"))

    def _regua(self, hud, painel) -> None:
        """Os três pontos do tricoma em cima do painel, com o de agora aceso: ensina quando colher."""
        x = painel.x + 10
        faixa = pygame.Surface((painel.w, 16), pygame.SRCALPHA)
        faixa.fill((20, 15, 12, 205))                                  # o texto passa em cima do aro da lupa
        hud.blit(faixa, (painel.x, painel.y - 24))
        for nome, estados, cor in self.PONTOS:
            aceso = self.bud_state in estados
            pygame.draw.rect(hud, C(cor) if aceso else C("#8f7f68"), (x, painel.y - 19, 7, 7))
            ui.text(hud, nome, (x + 11, painel.y - 21), C(cor) if aceso else C("#b3a285"))
            x += 11 + ui.pixfont.width(nome) + 9


def _wrap(text: str, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if ui.pixfont.width(nxt) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + [cur] if cur else lines
