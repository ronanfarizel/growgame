"""PC de tubo do quarto: liga, mostra a área de trabalho e abre a Feira (mercado negro) e a Loja.

Tudo é desenhado numa "tela" 420x252 que depois ganha linhas de varredura e entra na moldura do monitor.
"""
from __future__ import annotations

import pygame

from game import orders, pixfont, ui
from game.config import GENETICS, INTERNAL_W, INTERNAL_H, ASSETS, MOTOBOY_FEE, SHOP_DELIVERY_HOURS
from game.economy import shop_items, buy, sell, market_factor, fence_value, item_name
from game.hudart import icon, hud_png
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
        self.detail: int | None = None      # pedido aberto na Feira (id)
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
        """Pedidos ativos (novos primeiro) e, no fim, o atravessador."""
        order = {"novo": 0, "aceito": 1, "a_caminho": 2}
        act = sorted(self.world.market.active(), key=lambda o: (order[o.status], o.slot or o.answer_by))
        rows = [{"kind": "pedido", "o": o} for o in act]
        if self.world.inv.harvest:
            rows.append({"kind": "atravessador"})
        return rows

    def detail_rows(self) -> list[dict]:
        """Respostas possíveis para o pedido aberto."""
        w = self.world
        o = w.market.get(self.detail) if self.detail is not None else None
        if o is None:
            return []
        if o.status == "novo":
            why = orders.missing(w, o)
            rows = [{"kind": "opt", "choice": "agora", "label": "Pronta entrega (despacha agora)",
                     "ok": not why, "why": why}]
            rows += [{"kind": "opt", "choice": h, "label": f"Programado: {label}", "ok": True, "why": ""}
                     for label, h in orders.slots(o, w.abs_hour)]
            rows.append({"kind": "opt", "choice": "recusar", "label": "Recusar", "ok": True, "why": ""})
            return rows
        if o.status == "aceito":
            why = orders.missing(w, o)
            return [{"kind": "opt", "choice": "despachar", "label": "Despachar agora", "ok": not why, "why": why},
                    {"kind": "opt", "choice": "cancelar", "label": "Desmarcar (perde reputação)", "ok": True,
                     "why": ""}]
        return []

    def items(self) -> list[dict]:
        if self.app == "feira":
            return self.detail_rows() if self.detail is not None else self.feira_rows()
        return shop_items(self.world) if self.app == "loja" else []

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
        elif self.detail is not None:
            self.detail, self.sel = None, 0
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
        w = self.world
        if self.app == "loja":
            self.msg = buy(w, it["id"])
        elif it["kind"] == "pedido":
            if it["o"].status == "a_caminho":
                self.msg = f"Motoboy a caminho de {it['o'].buyer}: chega {orders.fmt_hour(it['o'].eta, w.abs_hour)}."
                return
            self.detail, self.sel, self.msg = it["o"].id, 0, ""
            return
        elif it["kind"] == "atravessador":
            self.msg = sell(w, None)
        elif it["kind"] == "opt":
            if not it["ok"]:
                self.msg = f"Não dá: {it['why']}."
                return
            c = it["choice"]
            if c == "despachar":
                self.msg = orders.dispatch_now(w, self.detail)
            elif c == "cancelar":
                self.msg = orders.cancel(w, self.detail)
            else:
                self.msg = orders.answer(w, self.detail, c)
            self.detail = None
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
        if self.app == "loja":
            return f"E: comprar · chega pelo correio em {SHOP_DELIVERY_HOURS} h"
        if self.detail is not None:
            return "E: responder · Esc: voltar à lista"
        return "E: abrir pedido · o tempo para enquanto o PC está ligado"

    def _row(self, s, body: pygame.Rect, i: int, h: int, y0: int) -> pygame.Rect:
        row = pygame.Rect(body.x + 2, y0 + i * h, body.w - 4, h - 1)
        if i == self.sel:
            pygame.draw.rect(s, SEL_BG, row)
        return row

    def _draw_feira(self, s, body) -> None:
        w = self.world
        m, inv = w.market, w.inv
        f = market_factor(w.clock.day)
        heat_col = RED if m.heat >= 60 else C("#b86a1a") if m.heat >= 30 else GREEN
        _ink(s, f"Reputação {m.rep}", (body.x + 6, body.y + 4), GREEN if m.rep >= 50 else RED)
        _ink(s, f"Calor {m.heat:.0f}%", (body.x + 104, body.y + 4), heat_col)
        _ink(s, f"Mercado x{f:.2f}", (body.right - 6, body.y + 4), GREEN if f >= 1.1 else RED if f < 0.9 else INK,
             "topright")
        tes = "tesoura ok" if inv.tesoura else "sem tesoura"
        _ink(s, f"Gaveta {inv.harvest_grams():.0f} g · zip lock {inv.ziplock} · {tes} · motoboy $ {MOTOBOY_FEE}",
             (body.x + 6, body.y + 15), MUTED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 27), (body.right - 5, body.y + 27))
        if self.detail is not None:
            self._draw_detail(s, body)
            return
        rows = self.feira_rows()
        self.rows = []
        if not rows:
            _ink(s, "Nenhum pedido agora.", (body.centerx, body.y + 66), MUTED, "midtop")
            _ink(s, "Eles chegam entre 9h e 23h. Fique de olho.", (body.centerx, body.y + 80), MUTED, "midtop")
            return
        h, now = 22, w.abs_hour
        for i, it in enumerate(rows[:6]):
            row = self._row(s, body, i, h, body.y + 30)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK
            sub = C("#c8c8e8") if sel else MUTED
            if it["kind"] == "pedido":
                o = it["o"]
                tag = {"novo": ("NOVO", C("#ffd34a") if sel else C("#b8860b")),
                       "aceito": ("COMBINADO", C("#9fe39a") if sel else GREEN),
                       "a_caminho": ("A CAMINHO", sub)}[o.status]
                _ink(s, tag[0], (row.x + 4, row.y + 2), tag[1])
                _ink(s, f"{o.buyer}: {o.want_text()}", (row.x + 70, row.y + 2), fg)
                when = (f"responda até {o.answer_by % 24:02d}h · entrega até {orders.fmt_hour(o.deliver_by, now)}"
                        if o.status == "novo" else
                        f"motoboy passa {orders.fmt_hour(o.slot, now)}" if o.status == "aceito" else
                        f"chega no comprador {o.eta % 24:02d}h")
                _ink(s, when, (row.x + 70, row.y + 11), sub)
                _ink(s, f"$ {o.total:.0f}", (row.right - 4, row.y + 6), fg, "topright")
            else:
                _ink(s, "Atravessador", (row.x + 4, row.y + 2), fg)
                _ink(s, "leva tudo agora, sem motoboy, a 60% do preço", (row.x + 70, row.y + 11), sub)
                _ink(s, f"$ {fence_value(inv, w.clock.day):.0f}", (row.right - 4, row.y + 6), fg, "topright")

    def _draw_detail(self, s, body) -> None:
        w = self.world
        o = w.market.get(self.detail)
        self.rows = []
        if o is None:
            self.detail = None
            return
        now, x, y = w.abs_hour, body.x + 6, body.y + 32
        _ink(s, f"{o.buyer} quer {o.want_text()}", (x, y), INK)
        _ink(s, f"Paga $ {o.total:.0f}  ($ {o.price_g:.2f}/g)", (body.right - 6, y), GREEN, "topright")
        prazo = f"Entregar até {orders.fmt_hour(o.deliver_by, now)}"
        if o.status == "novo":
            prazo += f" · responder até {o.answer_by % 24:02d}h"
        _ink(s, prazo, (x, y + 12), MUTED)
        have = orders.stock_for(w.inv, o)
        _ink(s, f"Você tem {have:.0f} g que servem", (x, y + 24), GREEN if have >= o.grams else RED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, y + 37), (body.right - 5, y + 37))
        for i, it in enumerate(self.detail_rows()):
            row = self._row(s, body, i, 16, y + 41)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            _ink(s, it["label"], (row.x + 4, row.y + 4), fg)
            if it["why"]:
                _ink(s, it["why"], (row.right - 4, row.y + 4), C("#ffb0a0") if sel else RED, "topright")

    def _draw_loja(self, s, body) -> None:
        items = shop_items(self.world)
        self.rows = []
        h = 22
        for i, it in enumerate(items):
            row = self._row(s, body, i, h, body.y + 2)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            ic = ui.tool_icon(it["id"]) if it["id"].startswith(("semente:", "adubo")) else                 hud_png(it["id"]) if it["id"] in ("ziplock", "tesoura") and hud_png(it["id"]) else                 ui.tool_icon("mao") if it["id"] == "tesoura" else                 icon({"vaso": "vaso", "lampada": "lampada", "ziplock": "pote"}.get(it["id"], "moeda"), 2)
            s.blit(ic, ic.get_rect(center=(row.x + 14, row.centery)))
            _ink(s, it["rotulo"], (row.x + 30, row.y + 2), fg)
            _ink(s, it["desc"], (row.x + 30, row.y + 11), C("#c8c8e8") if sel else MUTED)
            cara = it["preco"] > self.world.inv.money
            pc = (C("#ffb0a0") if sel else RED) if cara else fg
            _ink(s, f"$ {it['preco']:.0f}", (row.right - 4, row.y + 6), pc, "topright")
        dels = sorted(self.world.market.deliveries, key=lambda d: d["arrive"])
        if dels:
            y = body.bottom - 13
            pygame.draw.line(s, WIN_LO, (body.x + 4, y - 3), (body.right - 5, y - 3))
            txt = " · ".join(f"{item_name(d['item'])} {d['arrive'] % 24:02d}h" for d in dels[:3])
            more = f" +{len(dels) - 3}" if len(dels) > 3 else ""
            _ink(s, f"A caminho: {txt}{more}", (body.x + 6, y), MUTED)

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
