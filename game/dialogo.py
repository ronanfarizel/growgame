"""Cena de diálogo dos encontros no quarto: batem na porta, os retratos entram pelos lados e a conversa
aparece letra por letra numa caixa embaixo. As escolhas ficam na própria caixa.

Teclas: E, Espaço ou Enter = completar o texto / continuar / escolher. W/S ou setas = trocar a escolha.
O tempo do jogo fica parado durante a conversa.
"""
from __future__ import annotations

import math

import pygame

from game import pixfont, ui
from game.config import INTERNAL_W, INTERNAL_H
from game.hudart import frame, keycap, GOLD, CREAM
from game.retratos import portrait, SIZE
from game.scenes import Scene

C = pygame.Color
KNOCK_SECONDS = 0.9
SLIDE_SECONDS = 0.35
CPS = 48                                   # letras por segundo
BOX = pygame.Rect(20, 256, INTERNAL_W - 40, 92)
TEXT_SCALE = 2
LINE_H = 20
MUTED = C("#b8a27c")


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap(txt: str, maxw: int, scale: int = TEXT_SCALE) -> list[str]:
    lines, cur = [], ""
    for word in txt.split():
        test = f"{cur} {word}".strip()
        if cur and pixfont.width(test, scale) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = test
    return lines + [cur] if cur else lines


class DialogScene(Scene):
    overlay = True

    def __init__(self, game, game_scene, enc) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.enc = enc
        self.steps = list(enc.steps)
        self.i = 0
        self.t = 0.0                 # tempo desde que a cena abriu
        self.step_t = 0.0            # tempo desde que o passo atual começou
        self.sel = 0
        self.warn = ""
        self.choice_rects: list[pygame.Rect] = []
        w = game_scene.world
        self.before = (w.market.heat, w.inv.money, w.market.rep)
        self.npc_img = portrait(enc.portrait)
        self.me_img = portrait("eu")

    # ---------- estado ----------
    @property
    def world(self):
        return self.gs.world

    @property
    def step(self) -> dict | None:
        return self.steps[self.i] if self.i < len(self.steps) else None

    def started(self) -> bool:
        return self.t >= KNOCK_SECONDS + SLIDE_SECONDS

    def typing(self) -> bool:
        st = self.step
        return bool(st and "text" in st and self.step_t * CPS < len(st["text"]))

    def next_step(self) -> None:
        self.i += 1
        self.step_t, self.sel, self.warn = 0.0, 0, ""
        if self.step is None:
            self.finish()

    def finish(self) -> None:
        """Fim da conversa: mostra no HUD o que mudou (calor, dinheiro, reputação)."""
        w = self.world
        heat, money, rep = self.before
        parts = []
        if round(w.market.heat - heat):
            parts.append(f"Calor {w.market.heat - heat:+.0f}")
        if round(w.inv.money - money):
            parts.append(f"$ {w.inv.money - money:+.0f}")
        if w.market.rep != rep:
            parts.append(f"Reputação {w.market.rep - rep:+d}")
        if parts:
            self.gs.banner_queue.append(" · ".join(parts))
        self.game.pop()

    def advance(self) -> None:
        if not self.started():
            self.t = KNOCK_SECONDS + SLIDE_SECONDS
            return
        st = self.step
        if st is None:
            return
        if self.typing():
            self.step_t = len(st["text"]) / CPS
            return
        if "choices" in st:
            self.pick(self.sel)
            return
        self.next_step()

    def pick(self, idx: int) -> None:
        ch = self.step["choices"][idx]
        if not ch["ok"]:
            self.warn = f"Não dá: {ch['why']}."
            return
        more = ch["do"](self.world) or []
        self.steps[self.i + 1:self.i + 1] = more
        self.next_step()

    # ---------- eventos ----------
    def handle(self, ev) -> None:
        st = self.step
        n = len(st["choices"]) if st and "choices" in st else 0
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.advance()
            elif n and ev.key in (pygame.K_w, pygame.K_UP):
                self.sel, self.warn = (self.sel - 1) % n, ""
            elif n and ev.key in (pygame.K_s, pygame.K_DOWN):
                self.sel, self.warn = (self.sel + 1) % n, ""
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            p = self.game.to_hud(ev.pos)
            hit = next((i for i, r in enumerate(self.choice_rects) if r.collidepoint(p)), None)
            if hit is not None and n:
                if hit != self.sel:
                    self.sel, self.warn = hit, ""
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if hit is not None and n and not self.typing():
                    self.pick(hit)
                elif not n or self.typing():
                    self.advance()

    def update(self, dt: float) -> None:
        self.t += dt
        if self.started():
            self.step_t += dt

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((8, 6, 12, int(170 * _ease(self.t / 0.3))))
        hud.blit(dim, (0, 0))
        if self.t < KNOCK_SECONDS:
            self._draw_knock(hud)
            return
        k = _ease((self.t - KNOCK_SECONDS) / SLIDE_SECONDS)
        st = self.step
        speaker = st.get("who") if st else None
        choosing = bool(st and "choices" in st)
        y = BOX.y - SIZE[1] + 22
        npc_x = int(-SIZE[0] + (36 + SIZE[0]) * k)
        me_x = int(INTERNAL_W - (36 + SIZE[0]) * k)
        self._blit_portrait(hud, self.npc_img, npc_x, y, speaker == "npc", flip=False)
        self._blit_portrait(hud, self.me_img, me_x, y, speaker == "eu" or choosing, flip=True)
        if k < 1:
            return
        hud.blit(frame("placa", BOX.w, BOX.h), BOX)
        if st is None:
            return
        if choosing:
            self._draw_choices(hud, st["choices"])
            self._name_plate(hud, "Você", right=True)
        else:
            who = self.enc.name if speaker == "npc" else "Você"
            self._name_plate(hud, who, right=speaker == "eu")
            shown = st["text"][:int(self.step_t * CPS)]
            color = CREAM if not st["text"].startswith("(") else MUTED      # pensamento entre parênteses
            for j, line in enumerate(self._layout(st["text"], shown)):
                ui.text(hud, line, (BOX.x + 18, BOX.y + 14 + j * LINE_H), color, TEXT_SCALE)
            if not self.typing() and int(self.t * 3) % 2:
                x, y = BOX.right - 22, BOX.bottom - 16
                pygame.draw.polygon(hud, GOLD, [(x, y), (x + 8, y), (x + 4, y + 5)])

    @staticmethod
    def _layout(full: str, shown: str) -> list[str]:
        """Quebra pelo texto inteiro (as palavras não pulam de linha enquanto aparecem) e corta no que já saiu."""
        out, left = [], len(shown)
        for line in wrap(full, BOX.w - 36):
            if left <= 0:
                break
            out.append(line[:left])
            left -= len(line) + 1
        return out

    def _blit_portrait(self, hud, img, x, y, active: bool, flip: bool) -> None:
        if flip:
            img = pygame.transform.flip(img, True, False)
        if not active:
            img = img.copy()
            img.fill((110, 105, 120), special_flags=pygame.BLEND_RGB_MULT)
        bob = int(math.sin(self.t * 6) * 1.5) if active and self.typing() else 0
        hud.blit(img, (x, y + (0 if active else 6) + bob))

    def _name_plate(self, hud, name: str, right: bool) -> None:
        w = pixfont.width(name) + 22
        r = pygame.Rect(0, BOX.y - 14, w, 22)
        if right:
            r.right = BOX.right - 18
        else:
            r.x = BOX.x + 18
        hud.blit(frame("placa", r.w, r.h), r)
        ui.text(hud, name, (r.centerx, r.y + 5), GOLD, anchor="midtop")

    def _draw_choices(self, hud, choices) -> None:
        self.choice_rects = []
        for j, ch in enumerate(choices):
            r = pygame.Rect(BOX.x + 14, BOX.y + 12 + j * 22, BOX.w - 28, 20)
            self.choice_rects.append(r)
            sel = j == self.sel
            if sel:
                pygame.draw.rect(hud, C("#5a3a1e"), r, border_radius=4)
                ui.text(hud, ">", (r.x + 6, r.y + 6), GOLD)
            col = (GOLD if sel else CREAM) if ch["ok"] else C("#8a7a62")
            ui.text(hud, ch["label"], (r.x + 18, r.y + 6), col)
            if not ch["ok"]:
                ui.text(hud, ch["why"], (r.right - 8, r.y + 6), C("#d0806a"), anchor="topright")
        hint = self.warn or ""
        if hint:
            ui.text(hud, hint, (BOX.right - 18, BOX.bottom - 16), C("#ff9a80"), anchor="topright")

    def _draw_knock(self, hud) -> None:
        p = self.t / KNOCK_SECONDS
        for j, word in enumerate(("TOC", "TOC")):
            if p > 0.15 + j * 0.3:
                shake = int(math.sin(self.t * 60) * 2) if p < 0.15 + j * 0.3 + 0.12 else 0
                ui.text(hud, word, (INTERNAL_W // 2 - 50 + j * 100 + shake, INTERNAL_H // 2 - 20), CREAM, 3,
                        anchor="midtop")
        ui.text(hud, "Alguém na porta...", (INTERNAL_W // 2, INTERNAL_H // 2 + 22), MUTED, anchor="midtop")
