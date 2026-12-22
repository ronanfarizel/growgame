"""A despensa do quarto: em cima o que está guardado, embaixo o inventário. Clique (ou setas e E) passa de um lado
para o outro, uma pilha por vez. Q ou Esc fecha. MochilaScene é a mesma tela para a mochila em cima da cama."""
from __future__ import annotations

import pygame

from game import inventario, sons, ui
from game.config import INTERNAL_H, INTERNAL_W
from game.hudart import CREAM, GOLD, frame, keycap

COLS, LINHAS, SW, GAP = 9, 2, 36, 4
X0 = INTERNAL_W // 2 - (COLS * SW + (COLS - 1) * GAP) // 2
Y_DESP, Y_INV = 112, 246


class DespensaScene:
    overlay = True
    ONDE, TITULO, GRADE, TOPO = "despensa", "Despensa", (COLS, LINHAS), Y_DESP

    def __init__(self, game, game_scene) -> None:
        self.game, self.gs = game, game_scene
        self.cur = self.n + 1                           # 0..n-1 o guardado, n a mão, o resto o inventário
        self.aviso, self.aviso_t = "", 0.0

    @property
    def n(self) -> int:
        return self.GRADE[0] * self.GRADE[1]

    @property
    def world(self):
        return self.gs.world

    def guardados(self) -> list[str]:
        """Um quadro por item (a despensa não tem limite de quantidade)."""
        inventario.slots(self.world)
        return list(self.world.inv.despensa)[:self.n]

    def quanto(self, i: int) -> float:
        return inventario.guardado(self.world, self.item(i))

    def rect(self, i: int) -> pygame.Rect:
        n, cols = self.n, self.GRADE[0]
        if i >= n:
            return pygame.Rect(X0 + (i - n) * (SW + GAP), Y_INV, SW, SW)
        x0 = INTERNAL_W // 2 - (cols * SW + (cols - 1) * GAP) // 2
        return pygame.Rect(x0 + i % cols * (SW + GAP), self.TOPO + i // cols * (SW + GAP), SW, SW)

    def anda(self, dx: int, dy: int) -> None:
        """Setas: o quadro mais perto naquela direção."""
        a = self.rect(self.cur)
        def longe(i):
            b = self.rect(i)
            ao_longo, de_lado = ((b.x - a.x) * dx, abs(b.y - a.y)) if dx else ((b.y - a.y) * dy, abs(b.x - a.x))
            return ao_longo + de_lado * 3 if ao_longo > 0 and (not dx or not de_lado) else None
        perto = [(d, i) for i in range(self.n + COLS) if (d := longe(i)) is not None]
        if perto:
            self.cur = min(perto)[1]

    def item(self, i: int) -> str:
        n, g = self.n, self.guardados()
        if i < n:
            return g[i] if i < len(g) else ""
        return "mao" if i == n else inventario.slots(self.world)[i - n - 1]

    def passar(self, i: int) -> None:
        k, n = self.item(i), self.n
        if k in ("", "mao"):
            return
        if i >= n:
            if not inventario.guardar_slot(self.world, i - n - 1, self.ONDE):
                self.aviso, self.aviso_t = "Mochila cheia: tire algo antes", 1.8
                return
        elif not inventario.pegar(self.world, k, self.ONDE):
            self.aviso, self.aviso_t = "Inventário cheio: guarde algo antes", 1.8
            return
        sons.play("mochila")

    def handle(self, ev) -> None:
        total = self.n + COLS
        if ev.type == pygame.KEYDOWN:
            passo = {pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
                     pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1)}.get(ev.key)
            if ev.key in (pygame.K_q, pygame.K_ESCAPE):
                self.game.pop()
            elif passo is not None:
                self.anda(*passo)
            elif ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.passar(self.cur)
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            x, y = self.game.to_world(ev.pos)
            alvo = next((i for i in range(total) if self.rect(i).collidepoint(x // 2, y // 2)), None)
            if alvo is not None:
                self.cur = alvo
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.passar(alvo)

    def update(self, dt: float) -> None:
        self.aviso_t = max(0.0, self.aviso_t - dt)

    def draw(self, surf, hud) -> None:
        fundo = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        fundo.fill((12, 9, 12, 215))
        hud.blit(fundo, (0, 0))
        w, n = self.world, self.n
        ui.text(hud, self.TITULO, (INTERNAL_W // 2, self.TOPO - 30), GOLD, 2, "midtop")
        ui.text(hud, "Inventário", (X0, Y_INV - 18), ui.SOFT)
        ui.text(hud, f"até {inventario.PILHA} por slot", (X0 + COLS * (SW + GAP) - GAP, Y_INV - 18), ui.SOFT, anchor="topright")
        for i in range(n + COLS):
            r, k = self.rect(i), self.item(i)
            hud.blit(frame("slot_sel" if i == self.cur else "slot", SW, SW), r)
            if not k:
                continue
            ic = ui.item_icon(k, w)
            hud.blit(ic, ic.get_rect(center=r.center))
            q = self.quanto(i) if i < n else inventario.no_slot(w, i - n - 1) if i > n else 0
            if q and k not in ui.UNICOS:
                ui.text(hud, f"{q:.0f}", (r.right - 3, r.bottom - 1), CREAM, anchor="bottomright")
        k = self.item(self.cur)
        msg = self.aviso if self.aviso_t > 0 else ui.item_nome(k, w) if k else "Vazio"
        ui.text(hud, msg, (INTERNAL_W // 2, 206), GOLD if self.aviso_t > 0 else CREAM, anchor="midtop")
        x, y = X0, INTERNAL_H - 44
        for tecla, oque in (("E", "pegar" if self.cur < n else "guardar"), ("Q", "fechar")):
            kk = keycap(tecla)
            hud.blit(kk, (x, y))
            x = ui.text(hud, oque, (x + kk.get_width() + 5, y + 1), CREAM).right + 14


class MochilaScene(DespensaScene):
    """A mochila em cima da cama: 15 bolsos de uma pilha. No despejo ela vai junto (game/despejo.py)."""
    ONDE, TITULO, GRADE, TOPO = "mochila", "Mochila", (5, 3), 84

    def guardados(self) -> list[str]:
        return inventario.bolsos(self.world)

    def quanto(self, i: int) -> float:
        k = self.item(i)
        return min(inventario.PILHA, round(inventario.guardado(self.world, k, "mochila")
                                           - inventario.PILHA * self.guardados()[:i].count(k), 1))
