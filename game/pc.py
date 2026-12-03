"""PC de tubo do quarto: liga, mostra a área de trabalho e abre a Feira (mercado negro) e a Loja.

Tudo é desenhado numa "tela" 420x252 que depois ganha linhas de varredura e entra na moldura do monitor.
"""
from __future__ import annotations

import pygame

from game import pixfont, ui
from game.config import GENETICS, INTERNAL_W, INTERNAL_H, ASSETS
from game.economy import shop_items, buy, sell, market_factor, lot_price, lot_value, stash_value
from game.hudart import icon
from game.scenes import Scene

C = pygame.Color
SCREEN_W, SCREEN_H = 420, 252
BEZEL = pygame.Rect(0, 0, 500, 332)
BEZEL.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 2)
SCREEN_POS = (BEZEL.x + 40, BEZEL.y + 26)
BOOT_SECONDS = 1.4

DESK_BG = C("#1d6b66")
DESK_BG2 = C("#1a615c")
WIN_BG = C("#c9c4b8")
WIN_HI, WIN_LO, WIN_DK = C("#f2eee4"), C("#8a857a"), C("#3e3b35")
TITLE_A, TITLE_B = C("#2a2f6b"), C("#6a4a8c")
SEL_BG = C("#2a2f6b")
INK = C("#1e1c18")
MUTED = C("#5c574d")
GREEN = C("#2f7a2a")
RED = C("#a33a2a")
PHOSPHOR = C("#7fe08a")
PLASTIC = [C(h) for h in ("#5e5543", "#7d735b", "#9e9475", "#bdb392", "#d6ceb0", "#e9e3cb")]

APPS = [("feira", "Feira", "folha"), ("loja", "Loja", "moeda"), ("desligar", "Desligar", "lampada_off")]
BOOT_LINES = ["TuboBIOS v1.3  (c) 1998", "Memória ... 640K OK", "Disquete ... nenhum",
              "Iniciando TuboOS 98", "Conectando na discada ... ok"]


def _bevel(s, r: pygame.Rect, sunken: bool = False) -> None:
    hi, lo = (WIN_LO, WIN_HI) if sunken else (WIN_HI, WIN_LO)
    pygame.draw.line(s, hi, r.topleft, (r.right - 1, r.top))
    pygame.draw.line(s, hi, r.topleft, (r.left, r.bottom - 1))
    pygame.draw.line(s, lo, (r.left, r.bottom - 1), (r.right - 1, r.bottom - 1))
    pygame.draw.line(s, lo, (r.right - 1, r.top), (r.right - 1, r.bottom - 1))


def _ink(s, txt, pos, color=INK, anchor="topleft", scale=1):
    return ui.text(s, txt, pos, color, scale, anchor, outline=None)


def _stars(n: int) -> str:
    return "★" * n


class PCScene(Scene):
    """Monitor em tela cheia. Teclado: W/S escolhem, E abre/compra/vende, Esc volta (ou desliga)."""
    overlay = True

    def __init__(self, game, game_scene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.t = 0.0
        self.app: str | None = None        # None = área de trabalho
        self.sel_icon = 0
        self.sel = 0
        self.msg = ""
        self.rows: list[pygame.Rect] = []   # em coordenadas da tela do PC
        self.icon_rects: list[pygame.Rect] = []
        self.close_rect: pygame.Rect | None = None
        self.screen = pygame.Surface((SCREEN_W, SCREEN_H))
        self.scan = self._scanlines()
        self.bezel = self._bezel()

    # ---------- dados ----------
    @property
    def world(self):
        return self.gs.world

    def feira_rows(self) -> list[dict]:
        inv, day = self.world.inv, self.world.clock.day
        rows = [{"kind": "lote", "i": i, "lot": h} for i, h in enumerate(inv.harvest)]
        if len(inv.harvest) > 1:
            rows.append({"kind": "tudo"})
        return rows

    def items(self) -> list[dict]:
        return self.feira_rows() if self.app == "feira" else shop_items(self.world) if self.app == "loja" else []

    # ---------- eventos ----------
    def booting(self) -> bool:
        return self.t < BOOT_SECONDS

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if self.booting():
                self.t = BOOT_SECONDS
                return
            k = ev.key
            if k in (pygame.K_ESCAPE, pygame.K_q):
                self.back()
            elif k in (pygame.K_w, pygame.K_UP, pygame.K_a, pygame.K_LEFT):
                self.move(-1)
            elif k in (pygame.K_s, pygame.K_DOWN, pygame.K_d, pygame.K_RIGHT):
                self.move(1)
            elif k in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.activate()
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN) and not self.booting():
            p = self._to_screen(self.game.to_hud(ev.pos))
            if p is None:
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.game.pop()
                return
            click = ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
            if self.app is None:
                for i, r in enumerate(self.icon_rects):
                    if r.collidepoint(p):
                        self.sel_icon = i
                        if click:
                            self.activate()
                return
            if click and self.close_rect and self.close_rect.collidepoint(p):
                self.back()
                return
            for i, r in enumerate(self.rows):
                if r.collidepoint(p):
                    self.sel = i
                    if click:
                        self.activate()

    @staticmethod
    def _to_screen(p) -> tuple[int, int] | None:
        x, y = p[0] - SCREEN_POS[0], p[1] - SCREEN_POS[1]
        return (x, y) if 0 <= x < SCREEN_W and 0 <= y < SCREEN_H else None

    def move(self, step: int) -> None:
        if self.app is None:
            self.sel_icon = (self.sel_icon + step) % len(APPS)
        else:
            n = len(self.items())
            if n:
                self.sel = (self.sel + step) % n

    def back(self) -> None:
        if self.app is None:
            self.game.pop()
        else:
            self.app, self.msg = None, ""

    def activate(self) -> None:
        if self.app is None:
            app = APPS[self.sel_icon][0]
            if app == "desligar":
                self.game.pop()
            else:
                self.app, self.sel, self.msg = app, 0, ""
            return
        items = self.items()
        if not items:
            return
        it = items[min(self.sel, len(items) - 1)]
        if self.app == "feira":
            self.msg = sell(self.world, it["i"] if it["kind"] == "lote" else None)
        else:
            self.msg = buy(self.world, it["id"])
        self.sel = max(0, min(self.sel, len(self.items()) - 1))
        self.gs.say(self.msg)

    def update(self, dt: float) -> None:
        self.t += dt

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((6, 8, 10, 200))
        hud.blit(dim, (0, 0))
        s = self.screen
        if self.booting():
            self._draw_boot(s)
        else:
            self._draw_desktop(s)
            if self.app:
                self._draw_window(s)
        s.blit(self.scan, (0, 0))
        hud.blit(self.bezel, BEZEL)
        hud.blit(s, SCREEN_POS)
        self._glare(hud)
        ui.text(hud, "Esc volta · E escolhe · W/S anda", (INTERNAL_W // 2, BEZEL.bottom + 4), C("#9a9384"),
                anchor="midtop")

    def _draw_boot(self, s) -> None:
        s.fill((4, 6, 4))
        n = int(self.t / BOOT_SECONDS * (len(BOOT_LINES) + 1))
        for i, line in enumerate(BOOT_LINES[:n]):
            ui.text(s, line, (10, 10 + i * 13), PHOSPHOR, outline=None)
        if int(self.t * 4) % 2:
            pygame.draw.rect(s, PHOSPHOR, (10, 12 + min(n, len(BOOT_LINES)) * 13, 6, 8))

    def _draw_desktop(self, s) -> None:
        s.fill(DESK_BG)
        for y in range(0, SCREEN_H, 2):
            for x in range((y // 2) % 2, SCREEN_W, 4):
                s.set_at((x, y), DESK_BG2)
        _ink(s, "TuboOS 98", (SCREEN_W - 8, SCREEN_H - 32), C("#2b8a83"), "bottomright", 2)
        self.icon_rects = []
        for i, (app, label, ic) in enumerate(APPS):
            r = pygame.Rect(10, 10 + i * 52, 52, 46)
            self.icon_rects.append(r)
            img = self._app_icon(app, ic)
            s.blit(img, img.get_rect(midtop=(r.centerx, r.y + 2)))
            sel = self.app is None and i == self.sel_icon
            lw = pixfont.width(label) + 6
            lr = pygame.Rect(0, 0, lw, 12)
            lr.midtop = (r.centerx, r.y + 30)
            if sel:
                pygame.draw.rect(s, SEL_BG, lr)
            ui.text(s, label, (lr.centerx, lr.y + 1), C("#ffffff"), anchor="midtop",
                    outline=None if sel else C("#0c2a28"))
        # barra de tarefas
        bar = pygame.Rect(0, SCREEN_H - 18, SCREEN_W, 18)
        pygame.draw.rect(s, WIN_BG, bar)
        pygame.draw.line(s, WIN_HI, bar.topleft, bar.topright)
        btn = pygame.Rect(3, bar.y + 2, 44, 14)
        _bevel(s, btn)
        _ink(s, "Menu", (btn.centerx, btn.y + 2), INK, "midtop")
        m = int(self.world.clock.minutes)
        clock = pygame.Rect(SCREEN_W - 46, bar.y + 2, 43, 14)
        _bevel(s, clock, sunken=True)
        _ink(s, f"{m // 60:02d}:{m % 60:02d}", (clock.centerx, clock.y + 2), INK, "midtop")
        if self.app:
            tab = pygame.Rect(52, bar.y + 2, 90, 14)
            _bevel(s, tab, sunken=True)
            _ink(s, self._title(), (tab.x + 4, tab.y + 2), INK)

    @staticmethod
    def _app_icon(app: str, name: str) -> pygame.Surface:
        path = ASSETS / "png" / "pc" / f"app_{app}.png"
        if path.exists():
            return pygame.image.load(str(path))
        return icon(name, 2)

    def _title(self) -> str:
        return {"feira": "Feira Escura", "loja": "Correio Verde"}.get(self.app or "", "")

    def _draw_window(self, s) -> None:
        r = pygame.Rect(66, 8, SCREEN_W - 74, SCREEN_H - 30)
        pygame.draw.rect(s, WIN_DK, r.move(2, 2))
        pygame.draw.rect(s, WIN_BG, r)
        _bevel(s, r)
        title = pygame.Rect(r.x + 3, r.y + 3, r.w - 6, 14)
        for x in range(title.w):
            pygame.draw.line(s, TITLE_A.lerp(TITLE_B, x / title.w), (title.x + x, title.y),
                             (title.x + x, title.bottom - 1))
        ui.text(s, self._title(), (title.x + 4, title.y + 2), C("#ffffff"), outline=None)
        self.close_rect = pygame.Rect(title.right - 13, title.y + 2, 11, 10)
        pygame.draw.rect(s, WIN_BG, self.close_rect)
        _bevel(s, self.close_rect)
        _ink(s, "x", (self.close_rect.centerx, self.close_rect.y + 1), INK, "midtop")
        money = f"$ {self.world.inv.money:.0f}"
        ui.text(s, money, (title.right - 18, title.y + 2), C("#ffe07a"), anchor="topright", outline=None)
        body = pygame.Rect(r.x + 4, title.bottom + 3, r.w - 8, r.h - (title.h + 26))
        pygame.draw.rect(s, C("#ece8de"), body)
        _bevel(s, body, sunken=True)
        if self.app == "feira":
            self._draw_feira(s, body)
        else:
            self._draw_loja(s, body)
        status = pygame.Rect(r.x + 4, r.bottom - 17, r.w - 8, 13)
        _bevel(s, status, sunken=True)
        _ink(s, self.msg or self._hint(), (status.x + 4, status.y + 2), MUTED)

    def _hint(self) -> str:
        return "E: vender o lote escolhido" if self.app == "feira" else "E: comprar · entrega na hora"

    def _row(self, s, body: pygame.Rect, i: int, h: int, y0: int) -> pygame.Rect:
        row = pygame.Rect(body.x + 2, y0 + i * h, body.w - 4, h - 1)
        if i == self.sel:
            pygame.draw.rect(s, SEL_BG, row)
        return row

    def _draw_feira(self, s, body) -> None:
        day = self.world.clock.day
        f = market_factor(day)
        mood = "aquecido" if f >= 1.1 else "fraco" if f < 0.9 else "normal"
        col = GREEN if f >= 1.1 else RED if f < 0.9 else INK
        _ink(s, "Mercado hoje:", (body.x + 6, body.y + 5), MUTED)
        _ink(s, f"x{f:.2f} ({mood})", (body.x + 82, body.y + 5), col)
        _ink(s, f"amanhã? ninguém sabe", (body.right - 6, body.y + 5), MUTED, "topright")
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 18), (body.right - 5, body.y + 18))
        rows = self.feira_rows()
        self.rows = []
        if not rows:
            _ink(s, "Sua gaveta está vazia.", (body.centerx, body.y + 60), MUTED, "midtop")
            _ink(s, "Colha alguma coisa primeiro.", (body.centerx, body.y + 74), MUTED, "midtop")
            return
        h = 16
        for i, it in enumerate(rows[:9]):
            row = self._row(s, body, i, h, body.y + 22)
            self.rows.append(row)
            fg = C("#ffffff") if i == self.sel else INK
            if it["kind"] == "lote":
                lot = it["lot"]
                name = GENETICS[lot["genetic"]]["nome"]
                _ink(s, f"{name}  {lot['grams']:.0f} g", (row.x + 4, row.y + 3), fg)
                _ink(s, _stars(lot["stars"]), (row.x + 120, row.y + 3), C("#ffd34a") if i == self.sel else C("#b8860b"))
                _ink(s, f"$ {lot_price(lot, day):.2f}/g", (row.x + 170, row.y + 3), fg)
                _ink(s, f"$ {lot_value(lot, day):.0f}", (row.right - 4, row.y + 3), fg, "topright")
            else:
                _ink(s, "Vender tudo", (row.x + 4, row.y + 3), fg)
                _ink(s, f"$ {stash_value(self.world.inv, day):.0f}", (row.right - 4, row.y + 3), fg, "topright")

    def _draw_loja(self, s, body) -> None:
        items = shop_items(self.world)
        self.rows = []
        h = 26
        for i, it in enumerate(items):
            row = self._row(s, body, i, h, body.y + 3)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            ic = ui.tool_icon(it["id"]) if it["id"].startswith(("semente:", "adubo")) else \
                icon({"vaso": "vaso", "lampada": "lampada"}.get(it["id"], "moeda"), 2)
            s.blit(ic, ic.get_rect(center=(row.x + 14, row.centery)))
            _ink(s, it["rotulo"], (row.x + 30, row.y + 3), fg)
            _ink(s, it["desc"], (row.x + 30, row.y + 13), C("#c8c8e8") if sel else MUTED)
            cara = it["preco"] > self.world.inv.money
            pc = (C("#ffb0a0") if sel else RED) if cara else fg
            _ink(s, f"$ {it['preco']:.0f}", (row.right - 4, row.y + 8), pc, "topright")

    # ---------- moldura e efeito de tubo ----------
    @staticmethod
    def _scanlines() -> pygame.Surface:
        s = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for y in range(0, SCREEN_H, 2):
            pygame.draw.line(s, (0, 0, 0, 38), (0, y), (SCREEN_W, y))
        for i in range(10):                         # escurece as bordas (vidro curvo)
            a = 70 - i * 7
            pygame.draw.rect(s, (0, 0, 0, a), (i, i, SCREEN_W - 2 * i, SCREEN_H - 2 * i), 1)
        for x, y in ((0, 0), (SCREEN_W - 1, 0), (0, SCREEN_H - 1), (SCREEN_W - 1, SCREEN_H - 1)):
            pygame.draw.circle(s, (0, 0, 0, 255), (x, y), 6)
        return s

    @staticmethod
    def _bezel() -> pygame.Surface:
        img_path = ASSETS / "png" / "pc" / "monitor.png"
        if img_path.exists():
            return pygame.image.load(str(img_path))
        s = pygame.Surface(BEZEL.size, pygame.SRCALPHA)
        r = s.get_rect()
        pygame.draw.rect(s, PLASTIC[0], r, border_radius=14)
        pygame.draw.rect(s, PLASTIC[3], r.inflate(-4, -4), border_radius=12)
        for y in range(4, r.h - 4):                 # sombreado vertical com dithering
            for x in range(6, r.w - 6, 1):
                if (x + y) % 2 == 0 and y > r.h * 0.6 and s.get_at((x, y)) == PLASTIC[3]:
                    s.set_at((x, y), PLASTIC[2])
        pygame.draw.line(s, PLASTIC[5], (14, 4), (r.w - 14, 4))
        inner = pygame.Rect(32, 18, SCREEN_W + 16, SCREEN_H + 16)
        pygame.draw.rect(s, PLASTIC[1], inner, border_radius=8)
        pygame.draw.rect(s, C("#14161a"), inner.inflate(-4, -4), border_radius=6)
        ui.text(s, "TUBOTRON", (r.x + 40, r.bottom - 26), PLASTIC[1], outline=None)
        pygame.draw.rect(s, PLASTIC[1], (r.right - 70, r.bottom - 26, 14, 8))
        pygame.draw.rect(s, PLASTIC[4], (r.right - 69, r.bottom - 25, 12, 6))
        pygame.draw.circle(s, C("#6cdc5a"), (r.right - 40, r.bottom - 22), 3)
        return s

    def _glare(self, hud) -> None:
        g = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        pygame.draw.polygon(g, (255, 255, 255, 14), [(20, 0), (120, 0), (40, SCREEN_H // 2), (0, SCREEN_H // 2)])
        hud.blit(g, SCREEN_POS)
