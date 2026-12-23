"""Cena de diálogo dos encontros no quarto.

Batem na porta; você entra pela esquerda e o visitante pela direita, de meio corpo. Quem fala fica inteiro,
quem escuta fica transparente. A fala aparece letra por letra numa caixa escura e inclinada entre os dois;
o nome de cada um fica numa plaquinha embaixo do retrato. Cada fala pode trocar a pose de quem fala.
Trechos entre *asteriscos* aparecem em destaque (dourado).
Um passo com "visita": (retrato, nome) troca quem está na porta: o novo entra deslizando. "som" toca no começo da fala.

Teclas: E, Espaço ou Enter = completar o texto / continuar / escolher. W/S ou setas = trocar a escolha.
O tempo do jogo fica parado durante a conversa.
"""
from __future__ import annotations

import math

import pygame

from game import moeda, pixfont, ui
from game.config import INTERNAL_W, INTERNAL_H
from game.hudart import keycap, GOLD, CREAM
from game.retratos import portrait, animated, SIZE
from game.scenes import Scene

C = pygame.Color
KNOCK_SECONDS = 1.1
TOCS = (0.12, 0.40)           # segundos de cada batida: o "TOC" aparece junto com o som
SLIDE_SECONDS = 0.35
CPS = 45                                       # letras por segundo
# Retratos animados que já vieram olhando para a esquerda (para o Ronnie); os outros são espelhados
JA_OLHA_PRO_RONNIE = {"motoboy", "atravessador", "comprador", "comprador_b", "comprador_c", "comprador_d", "comprador_e"}
POSES_PARADAS = {"pego"}                       # valem mesmo para quem tem retrato animado
MARGIN = 6                                     # retrato até a borda da tela
PORTRAIT_BOTTOM = INTERNAL_H - 22
BOX = pygame.Rect(150, 222, INTERNAL_W - 300, 84)
SKEW = 10                                      # a caixa é um paralelogramo (inclinada)
TEXT_X, TEXT_W, LINE_H = BOX.x + 22, BOX.w - 44, 13
BOX_GRANDE = pygame.Rect(140, 168, INTERNAL_W - 280, 138)     # Opções > Texto grande


def caixa() -> tuple[pygame.Rect, int, int, int, int]:
    """(caixa, x do texto, largura do texto em px de escala 1, altura da linha, escala) conforme o tamanho do texto."""
    if ui.TEXTO == 1:
        return BOX, TEXT_X, TEXT_W, LINE_H, 1
    return BOX_GRANDE, BOX_GRANDE.x + 22, (BOX_GRANDE.w - 44) // 2, 26, 2
BOX_FILL = (20, 15, 12, 228)
BOX_EDGE = C("#c29256")
PLATE, PLATE_INK = C("#f1e2b0"), C("#2a1d12")
PLAYER_NAME = "Ronnie"                           # o jogador: Ronnie The Dealer
GHOST = 105                                    # alfa de quem está escutando
MUTED = C("#b8a27c")


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def parse(text: str) -> list[tuple[str, bool]]:
    """'Pago *$ 58* agora' -> [('Pago', False), ('$', True), ('58', True), ('agora', False)]."""
    words, hl = [], False
    for raw in text.split():
        if raw.startswith("*"):
            hl = True
        words.append((raw.replace("*", ""), hl))
        if raw.count("*") - raw.startswith("*") > 0:     # fechou o destaque (mesmo com pontuação depois: *$ 7*?)
            hl = False
    return words


def plain(text: str) -> str:
    return " ".join(w for w, _ in parse(text))


def wrap(words: list[tuple[str, bool]], maxw: int) -> list[list[tuple[str, bool]]]:
    lines, cur, cur_w = [], [], 0
    space = pixfont.width(" ")
    for w, hl in words:
        ww = pixfont.width(w)
        if cur and cur_w + space + ww > maxw:
            lines.append(cur)
            cur, cur_w = [], 0
        cur_w += (space if cur else 0) + ww
        cur.append((w, hl))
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
        self.quem, self.nome, self.entrou = enc.portrait, enc.name, 0.0      # o visitante de agora e quando ele entrou
        self.pose = {"npc": "neutro", "eu": "neutro"}
        self.anim = {"eu": animated("eu"), "npc": animated(enc.portrait)}   # None = poses paradas
        w = game_scene.world
        self.before = (w.market.heat, w.inv.money, w.market.rep)
        self._apply_pose()

    # ---------- estado ----------
    @property
    def world(self):
        return self.gs.world

    @property
    def step(self) -> dict | None:
        return self.steps[self.i] if self.i < len(self.steps) else None

    def _apply_pose(self) -> None:
        st = self.step
        if st and st.get("visita"):
            self.quem, self.nome = st["visita"]
            self.anim["npc"], self.pose["npc"], self.entrou = animated(self.quem), "neutro", self.t
        if st and st.get("som"):
            from game import sons
            sons.play(st["som"])
        if st and st.get("pose"):
            self.pose[st["who"]] = st["pose"]
        if st and st.get("act") and self.anim.get(st["who"]):
            self.anim[st["who"]].play(st["act"])

    def started(self) -> bool:
        return self.t >= SLIDE_SECONDS

    def text_len(self) -> int:
        st = self.step
        return len(plain(st["text"])) if st and "text" in st else 0

    def typing(self) -> bool:
        return self.step_t * CPS < self.text_len()

    def next_step(self) -> None:
        self.i += 1
        self.step_t, self.sel, self.warn = 0.0, 0, ""
        if self.step is None:
            self.finish()
        else:
            self._apply_pose()

    def finish(self) -> None:
        """Fim da conversa: mostra no HUD o que mudou (movimento, dinheiro, reputação)."""
        w = self.world
        heat, money, rep = self.before
        parts = []
        if round(w.market.heat - heat):
            parts.append(f"Movimento {w.market.heat - heat:+.0f}")
        if round(w.inv.money - money):
            parts.append(f"{'+' if w.inv.money > money else '-'}{moeda.grana(abs(w.inv.money - money))}")
            if w.inv.money > money:
                from game import sons
                sons.play("moeda")
        if w.market.rep != rep:
            parts.append(f"Reputação {w.market.rep - rep:+d}")
        if parts:
            self.gs.avisar(" · ".join(parts), "dinheiro")
        self.game.pop()

    def advance(self) -> None:
        if not self.started():
            self.t = SLIDE_SECONDS
            return
        st = self.step
        if st is None:
            return
        if self.typing():
            self.step_t = self.text_len() / CPS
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
            hit = next((i for i, r in enumerate(self.choice_rects) if r.collidepoint(p)), None) if n else None
            if hit is not None and hit != self.sel:
                self.sel, self.warn = hit, ""
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if hit is not None:
                    self.pick(hit)
                elif not n:
                    self.advance()

    def update(self, dt: float) -> None:
        self.t += dt
        if self.started():
            self.step_t += dt
        st = self.step
        speaker = st.get("who") if st and "text" in st else None
        for side, a in self.anim.items():
            if a:
                a.update(dt, talking=self.started() and speaker == side and self.typing())

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        fade = _ease(self.t / 0.3)
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((8, 6, 12, int(150 * fade)))
        for y in range(200, INTERNAL_H):                 # escurece embaixo: some a barra de ferramentas
            a = min(1.0, (y - 200) / 90)
            pygame.draw.line(dim, (8, 6, 12, int((150 + 100 * a) * fade)), (0, y), (INTERNAL_W, y))
        hud.blit(dim, (0, 0))
        k = _ease(self.t / SLIDE_SECONDS)
        st = self.step
        choosing = bool(st and "choices" in st)
        speaker = "eu" if choosing else (st.get("who") if st else None)
        y = PORTRAIT_BOTTOM - SIZE[1]
        me_x = int(-SIZE[0] + (MARGIN + SIZE[0]) * k)
        npc_x = int(INTERNAL_W - (MARGIN + SIZE[0]) * _ease((self.t - self.entrou) / SLIDE_SECONDS))
        if self.pose["npc"] in POSES_PARADAS:            # os braços vêm de fora da tela: sem fresta na borda
            npc_x += MARGIN
        self._portrait(hud, self._img("eu"), me_x, y, speaker == "eu", flip=False)
        self._portrait(hud, self._img("npc"), npc_x, y, speaker == "npc", flip=self.espelha_visitante())
        self._plate(hud, PLAYER_NAME, me_x + SIZE[0] // 2, speaker == "eu")
        self._plate(hud, self.nome, npc_x + SIZE[0] // 2, speaker == "npc")
        if k < 1 or st is None:
            return
        self._box(hud)
        if choosing:
            self._draw_choices(hud, st["choices"])
            return
        shown = int(self.step_t * CPS)
        thought = st["text"].startswith("(")
        box, tx, tw, lh, esc = caixa()
        y = box.y + 12
        for line in wrap(parse(st["text"]), tw):
            x = tx
            for word, hl in line:
                if shown <= 0:
                    break
                part = word[:shown]
                col = GOLD if hl else MUTED if thought else CREAM
                ui.text(hud, part, (x, y), col, esc, outline=None)
                x += pixfont.width(word + " ") * esc
                shown -= len(word) + 1
            y += lh
        if not self.typing() and int(self.t * 2.5) % 2:
            cap = keycap("E")
            hud.blit(cap, cap.get_rect(bottomright=(box.right - 16, box.bottom - 5)))       # não cobre a última linha

    def _img(self, side: str) -> pygame.Surface:
        a = self.anim.get(side)
        if a and self.pose[side] not in POSES_PARADAS:
            return a.frame(self.pose[side])
        return portrait("eu" if side == "eu" else self.quem, self.pose[side])

    def espelha_visitante(self) -> bool:
        """O visitante fica à direita e tem que olhar para o Ronnie, à esquerda."""
        return not (self.anim["npc"] is not None and self.quem in JA_OLHA_PRO_RONNIE)

    def _portrait(self, hud, img, x, y, active: bool, flip: bool) -> None:
        if flip:                                 # as poses olham para a direita; o visitante olha para a esquerda
            img = pygame.transform.flip(img, True, False)
        if not active:
            img = img.copy()
            img.set_alpha(GHOST)
        animated_ = self.anim["eu" if x < INTERNAL_W // 2 else "npc"] is not None
        bob = int(math.sin(self.t * 7) * 1.5) if active and self.typing() and not animated_ else 0
        hud.blit(img, (x, y + (0 if active else 4) + bob))

    def _plate(self, hud, name: str, cx: int, active: bool) -> None:
        w = pixfont.width(name) + 26
        plate = pygame.Surface((w, 15), pygame.SRCALPHA)
        pygame.draw.polygon(plate, PLATE, [(4, 0), (w - 1, 0), (w - 5, 14), (0, 14)])
        pygame.draw.polygon(plate, PLATE_INK, [(4, 0), (w - 1, 0), (w - 5, 14), (0, 14)], 1)
        ui.text(plate, name, (w // 2, 3), PLATE_INK, anchor="midtop", outline=None)
        if not active:
            plate.set_alpha(GHOST)
        hud.blit(plate, plate.get_rect(midtop=(cx, PORTRAIT_BOTTOM + 2)))

    def _box(self, hud) -> None:
        BOX = caixa()[0]
        pts = [(BOX.x + SKEW, BOX.y), (BOX.right, BOX.y), (BOX.right - SKEW, BOX.bottom), (BOX.x, BOX.bottom)]
        layer = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(layer, BOX_FILL, pts)
        hud.blit(layer, (0, 0))
        pygame.draw.polygon(hud, BOX_EDGE, pts, 1)
        inner = [(x + (2 if i in (0, 3) else -2), y + (2 if i < 2 else -2)) for i, (x, y) in enumerate(pts)]
        pygame.draw.polygon(hud, C("#5a3f26"), inner, 1)

    def _draw_choices(self, hud, choices) -> None:
        self.choice_rects = []
        box, tx, tw, _, esc = caixa()
        y = box.y + 9
        for j, ch in enumerate(choices):
            linhas = [ch["label"]] if esc == 1 else ui.wrap_px(ch["label"], (box.w - 70) // esc)[:2]
            alt = 14 if esc == 1 else 23 * len(linhas) + 2
            r = pygame.Rect(tx - 6, y, tw * esc + 8 if esc == 1 else box.w - 34, alt)
            y += alt + 2 if esc == 1 else alt + 1
            self.choice_rects.append(r)
            sel = j == self.sel
            if sel:
                pygame.draw.rect(hud, C("#4a3420"), r, border_radius=3)
                ui.text(hud, ">", (r.x + 3, r.y + 3), GOLD, esc, outline=None)
            col = (GOLD if sel else CREAM) if ch["ok"] else C("#8a7a62")
            for i, ln in enumerate(linhas):
                ui.text(hud, ln, (r.x + 13 * esc, r.y + 3 + 23 * i), col, esc, outline=None)
            if not ch["ok"] and esc > 1:                     # Texto grande: o motivo da marcada vai embaixo da caixa
                if sel:
                    ui.text(hud, f"Não dá: {ch['why']}", (box.centerx, box.bottom + 5), C("#ff9a80"), esc, anchor="midtop")
            elif not ch["ok"]:
                ui.text(hud, ch["why"], (r.right - 4, r.y + 3), C("#d0806a"), esc, anchor="topright", outline=None)
        if self.warn and esc == 1:
            ui.text(hud, self.warn, (box.right - 22, box.bottom - 14), C("#ff9a80"), anchor="topright",
                    outline=None)


def draw_knock(hud, t: float) -> None:
    """"TOC TOC" no quarto, antes de a porta abrir (GameScene, fase "batendo")."""
    for j, quando in enumerate(TOCS):
        if t >= quando:
            shake = int(math.sin(t * 60) * 2) if t < quando + 0.12 and ui.MOVIMENTO else 0
            ui.text(hud, "TOC", (INTERNAL_W // 2 - 50 + j * 100 + shake, INTERNAL_H // 2 - 20), CREAM, 3,
                    anchor="midtop")
    ui.text(hud, "Alguém na porta...", (INTERNAL_W // 2, INTERNAL_H // 2 + 22), CREAM, anchor="midtop")
