"""PC de tubo do quarto: liga, mostra a área de trabalho e abre o DarkChat (mensagens dos compradores) e a Loja.

Tudo é desenhado numa "tela" 420x252 que depois ganha linhas de varredura e entra na moldura do monitor.
"""
from __future__ import annotations

import pygame

from game import orders, pixfont, ui
from game.config import (GENETICS, INTERNAL_W, INTERNAL_H, ASSETS, MOTOBOY_FEE, SHOP_DELIVERY_HOURS, TIER_NAMES,
                         TIER_INK)
from game.economy import shop_items, buy, sell, market_factor, fence_value, item_name, SHOP_CATS
from game import antonio, cure, guia, sons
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

APPS = [("papo", "DarkChat", "folha"), ("loja", "Loja", "moeda"), ("vitrine", "Vitrine", "pote"),
        ("desligar", "Desligar", "lampada_off")]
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


def _tier_color(tier: int) -> pygame.Color:
    return C(TIER_INK[tier])


AVATAR_COLORS = ["#7a4a8c", "#2f7a6a", "#a3602a", "#3a5a9c", "#8c3a4a", "#5a7a2a", "#6a5a3a", "#2a6a8c"]


def _avatar(s, name: str, pos, color=None) -> None:
    """Quadradinho com a inicial do contato (cor fixa por nome)."""
    col = color or C(AVATAR_COLORS[sum(map(ord, name)) % len(AVATAR_COLORS)])
    r = pygame.Rect(pos, (18, 18))
    pygame.draw.rect(s, col, r, border_radius=5)
    ui.text(s, name[0].upper(), (r.centerx, r.y + 5), C("#ffffff"), anchor="midtop", outline=None)


def _status_tag(o, now: int, sel: bool):
    """Etiqueta curta da conversa: o que está pendente com esse comprador."""
    if o.status == "novo":
        return f"responder até {o.answer_by % 24:02d}h", C("#ffd34a") if sel else C("#b8860b")
    if o.status == "aceito":
        return f"motoboy {orders.fmt_hour(o.slot, now)}", C("#9fe39a") if sel else GREEN
    if o.status == "a_caminho":
        return f"a caminho · chega {o.eta % 24:02d}h", C("#c8c8e8") if sel else C("#3a5a9c")
    bad = o.status in ("furou", "rodou", "expirou", "devolveu")
    return orders.STATUS_TEXT[o.status], (C("#ffb0a0") if sel else RED) if bad else (C("#c8c8e8") if sel else MUTED)


def _wrap(txt: str, maxw: int) -> list[str]:
    lines, cur = [], ""
    for word in txt.split():
        test = f"{cur} {word}".strip()
        if cur and pixfont.width(test) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = test
    return lines + [cur] if cur else lines or [""]


def _fit(txt: str, maxw: int) -> str:
    if pixfont.width(txt) <= maxw:
        return txt
    while txt and pixfont.width(txt + "...") > maxw:
        txt = txt[:-1]
    return txt.rstrip() + "..."


def _chat_icon() -> pygame.Surface:
    """Ícone do DarkChat (balão de conversa) enquanto não houver app_papo.png."""
    s = pygame.Surface((24, 24), pygame.SRCALPHA)
    pygame.draw.rect(s, C("#1e1c18"), (1, 3, 22, 15), border_radius=5)
    pygame.draw.rect(s, C("#fbfaf6"), (2, 4, 20, 13), border_radius=4)
    pygame.draw.polygon(s, C("#1e1c18"), [(5, 17), (5, 22), (11, 17)])
    pygame.draw.polygon(s, C("#fbfaf6"), [(6, 16), (6, 20), (10, 16)])
    for x in (7, 12, 17):
        pygame.draw.rect(s, C("#5a8a3a"), (x - 1, 9, 3, 3))
    return s


class PCScene(Scene):
    """Monitor em tela cheia. Teclado: W/S escolhem, E abre/compra/vende, Esc volta (ou desliga)."""
    overlay = True

    def __init__(self, game, game_scene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.t = 0.0
        stats = game_scene.world.stats                 # o boot só na primeira vez do dia; depois já está ligado
        if stats.get("pc_boot_dia") == game_scene.world.clock.day:
            self.t = BOOT_SECONDS
        stats["pc_boot_dia"] = game_scene.world.clock.day
        self.app: str | None = None        # None = área de trabalho
        self.sel_icon = 0
        self.sel = 0
        self.detail: int | str | None = None   # conversa aberta no DarkChat (id do pedido ou "antonio")
        self.cat = SHOP_CATS[0][0]              # aba da Loja
        self.tab_rects: list[pygame.Rect] = []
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

    def chat_rows(self) -> list[dict]:
        """Conversas do DarkChat: as que pedem resposta primeiro, depois as em andamento e as encerradas; por último
        o atravessador (se tiver produto na gaveta)."""
        order = {"novo": 0, "aceito": 1, "a_caminho": 2}
        convs = sorted(self.world.market.orders,
                       key=lambda o: (order.get(o.status, 3), -(o.chat[-1][0] if o.chat else o.created)))
        rows = [{"kind": "antonio"}] + [{"kind": "pedido", "o": o} for o in convs]
        if self.world.inv.harvest:
            rows.append({"kind": "atravessador"})
        return rows

    def reply_rows(self) -> list[dict]:
        """Respostas rápidas da conversa aberta."""
        w = self.world
        if self.detail == "antonio":
            if antonio.message_label(w) is None:
                return []
            label = ("Sou o Ronnie, do atacadão" if w.antonio["etapa"] == 4
                     else "Pedir o tijolinho" if not w.antonio["chat"] else "Chamar de novo")
            return [{"kind": "opt", "choice": "antonio", "label": label, "ok": True, "why": ""}]
        o = w.market.get(self.detail) if self.detail is not None else None
        if o is None:
            return []
        lower = orders.lower_offer(w, o) if o.status in ("novo", "aceito") else None
        lower_row = ([{"kind": "opt", "choice": "inferior" if o.status == "novo" else "despachar_inferior",
                       "label": f"Mandar {TIER_NAMES[lower[0]]} ({lower[1] * 100:.0f}%)", "ok": not orders.missing(
                           w, o, lower=True), "why": orders.missing(w, o, lower=True), "tier": lower[0]}]
                     if lower else [])
        if o.status == "novo":
            why = orders.missing(w, o)
            rows = [{"kind": "opt", "choice": "agora", "label": "Pronta entrega", "ok": not why, "why": why}]
            rows += lower_row
            rows += [{"kind": "opt", "choice": h, "label": label[0].upper() + label[1:], "ok": True, "why": ""}
                     for label, h in orders.slots(o, w.abs_hour)]
            rows.append({"kind": "opt", "choice": "recusar", "label": "Recusar", "ok": True, "why": ""})
            return rows
        if o.status == "aceito":
            why = orders.missing(w, o)
            return [{"kind": "opt", "choice": "despachar", "label": "Despachar agora", "ok": not why, "why": why},
                    *lower_row,
                    {"kind": "opt", "choice": "cancelar", "label": "Desmarcar", "ok": True,
                     "why": "perde reputação"}]
        return []

    def apps(self) -> list[tuple[str, str, str]]:
        """Ícones da área de trabalho: a Vitrine só aparece depois da primeira colheita."""
        return [a for a in APPS if a[0] != "vitrine" or orders.vitrine_open(self.world)]

    def items(self) -> list[dict]:
        if self.app == "papo":
            return self.reply_rows() if self.detail is not None else self.chat_rows()
        if self.app == "vitrine":
            ads = {tuple(a) for a in self.world.market.anuncios}
            return [{**p, "kind": "produto", "on": (p["genetic"], p["tier"]) in ads}
                    for p in orders.products(self.world.inv)]
        return shop_items(self.world, self.cat) if self.app == "loja" else []

    def switch_cat(self, step: int) -> None:
        keys = [k for k, _ in SHOP_CATS]
        self.cat = keys[(keys.index(self.cat) + step) % len(keys)]
        self.sel, self.msg = 0, ""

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
            elif self.app == "loja" and k in (pygame.K_a, pygame.K_LEFT, pygame.K_d, pygame.K_RIGHT):
                self.switch_cat(-1 if k in (pygame.K_a, pygame.K_LEFT) else 1)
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
            if click and self.app == "loja":
                for (key, _), r in zip(SHOP_CATS, self.tab_rects):
                    if r.collidepoint(p):
                        self.cat, self.sel, self.msg = key, 0, ""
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
            self.sel_icon = (self.sel_icon + step) % len(self.apps())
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
            app = self.apps()[self.sel_icon][0]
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
        elif self.app == "vitrine":
            self.msg = orders.toggle_ad(w, it["genetic"], it["tier"])
        elif it["kind"] == "antonio":
            self.detail, self.sel, self.msg = "antonio", 0, ""
            w.antonio["lido"] = len(w.antonio["chat"])
            return
        elif it["kind"] == "opt" and it["choice"] == "antonio":
            self.msg = antonio.send(w)
            self.sel = 0
        elif it["kind"] == "pedido":
            self.detail, self.sel, self.msg = it["o"].id, 0, ""
            it["o"].read = len(it["o"].chat)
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
            elif c == "despachar_inferior":
                self.msg = orders.dispatch_now(w, self.detail, lower=True)
            elif c == "cancelar":
                self.msg = orders.cancel(w, self.detail)
            else:
                self.msg = orders.answer(w, self.detail, c)
            o = w.market.get(self.detail)           # continua na conversa, para ver a resposta
            if o is not None:
                o.read = len(o.chat)
            self.sel = 0
        self.sel = max(0, min(self.sel, len(self.items()) - 1))
        self.gs.say(self.msg)
        sons.play(sons.for_message(self.msg))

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
            self._guia_marks(s)
        s.blit(self.scan, (0, 0))
        hud.blit(self.bezel, BEZEL)
        hud.blit(s, SCREEN_POS)
        self._glare(hud)
        ui.text(hud, "Esc volta · E escolhe · W/S anda", (INTERNAL_W // 2, BEZEL.bottom + 4), C("#9a9384"),
                anchor="midtop")
        if not self.world.stats.get("guia_off") and not self.booting():
            obj = guia.atual(self.world)
            label = "Esperando: " if obj.espera else "Objetivo: "
            ui.text(hud, label + obj.texto, (INTERNAL_W // 2, 1), ui.GOLD, anchor="midtop")

    # ---------- guia: destaca no PC o que o objetivo pede ----------
    def _wanted(self, it: dict, obj, first_ok: list) -> bool:
        kind = it.get("kind")
        if self.app == "loja":
            return it.get("id") in obj.itens
        if self.app == "vitrine":
            return "produtos" in obj.itens and not it.get("on")
        if kind == "antonio":
            return "antonio" in obj.itens
        if kind == "pedido":
            return ("pedido", it["o"].id) in obj.itens
        if kind == "atravessador":
            return "atravessador" in obj.itens
        if kind == "opt" and it.get("ok") and not first_ok:
            here = ("antonio" if self.detail == "antonio" else ("pedido", self.detail)) in obj.itens
            if here:
                first_ok.append(True)
            return here
        return False

    def _guia_marks(self, s) -> None:
        if self.world.stats.get("guia_off"):
            return
        obj = guia.atual(self.world)
        if not obj.app:
            return
        gold, wide = C("#f2c94c"), 2 if int(self.t * 4) % 2 == 0 else 1
        if self.app is None:
            for (app, _l, _i), r in zip(self.apps(), self.icon_rects):
                if app == obj.app:
                    pygame.draw.rect(s, gold, r.inflate(4, 4), wide)
            return
        if self.app != obj.app:
            return
        first_ok: list = []
        for it, row in zip(self.items(), self.rows):
            if self._wanted(it, obj, first_ok):
                pygame.draw.rect(s, gold, row.inflate(2, 2), wide)
        if self.app == "loja":
            for (key, _), r in zip(SHOP_CATS, self.tab_rects):
                if key != self.cat and any(i["id"] in obj.itens for i in shop_items(self.world, key)):
                    pygame.draw.rect(s, gold, r.inflate(2, 2), wide)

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
        for i, (app, label, ic) in enumerate(self.apps()):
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
        path = ASSETS / "png" / "pc" / f"app_{'feira' if app == 'vitrine' else app}.png"   # a Vitrine usa a folha com $
        if path.exists():
            return pygame.image.load(str(path))
        return _chat_icon() if app == "papo" else icon(name, 2)

    def _title(self) -> str:
        if self.app == "papo" and self.detail == "antonio":
            return "DarkChat · Antonio"
        if self.app == "papo" and self.detail is not None:
            o = self.world.market.get(self.detail)
            return f"DarkChat · {o.buyer}" if o else "DarkChat"
        return {"papo": "DarkChat", "loja": "Correio Verde", "vitrine": "Vitrine"}.get(self.app or "", "")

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
        if self.app == "papo":
            self._draw_papo(s, body)
        elif self.app == "vitrine":
            self._draw_vitrine(s, body)
        else:
            self._draw_loja(s, body)
        status = pygame.Rect(r.x + 4, r.bottom - 17, r.w - 8, 13)
        _bevel(s, status, sunken=True)
        _ink(s, self.msg or self._hint(), (status.x + 4, status.y + 2), MUTED)

    def _hint(self) -> str:
        if self.app == "vitrine":
            return "E: anunciar / tirar · só pedem o que está anunciado"
        if self.app == "loja":
            return f"E: comprar · chega pelo correio em {SHOP_DELIVERY_HOURS} h"
        if self.detail is not None:
            items = self.items()
            if not items:
                return "Esc: voltar às conversas"
            it = items[min(self.sel, len(items) - 1)]
            return f"Não dá: {it['why']}" if not it["ok"] else "E: responder · Esc: voltar às conversas"
        return "E: abrir conversa · o tempo para enquanto o PC está ligado"

    def _row(self, s, body: pygame.Rect, i: int, h: int, y0: int) -> pygame.Rect:
        row = pygame.Rect(body.x + 2, y0 + i * h, body.w - 4, h - 1)
        if i == self.sel:
            pygame.draw.rect(s, SEL_BG, row)
        return row

    def _draw_papo(self, s, body) -> None:
        if self.detail == "antonio":
            self._draw_contact(s, body)
        elif self.detail is not None and self.world.market.get(self.detail) is not None:
            self._draw_chat(s, body)
        else:
            self.detail = None
            self._draw_list(s, body)

    def _draw_list(self, s, body) -> None:
        w = self.world
        m, inv = w.market, w.inv
        f = market_factor(w.clock.day)
        heat_col = RED if m.heat >= 60 else C("#b86a1a") if m.heat >= 30 else GREEN
        _ink(s, f"Reputação {m.rep}", (body.x + 6, body.y + 4), GREEN if m.rep >= 50 else RED)
        _ink(s, f"Calor {m.heat:.0f}%", (body.x + 104, body.y + 4), heat_col)
        _ink(s, f"Mercado x{f:.2f}", (body.right - 6, body.y + 4), GREEN if f >= 1.1 else RED if f < 0.9 else INK,
             "topright")
        tes = "tesoura ok" if inv.tesoura else "sem tesoura"
        x = body.x + 6
        x = _ink(s, f"Gaveta {inv.harvest_grams():.0f} g", (x, body.y + 15), MUTED).right + 4
        for tier in sorted({h["stars"] for h in inv.harvest}, reverse=True):     # quanto tem de cada cor
            g = sum(h["grams"] for h in inv.harvest if h["stars"] == tier)
            x = _ink(s, f"★{g:.0f}", (x, body.y + 15), _tier_color(tier)).right + 4
        cur = sum(1 for h in inv.harvest if cure.curing(h)) if inv.varal else 0
        extra = f" · curando {cur}" if cur else ""
        _ink(s, f"· zip lock {inv.ziplock} · {tes}{extra} · motoboy $ {MOTOBOY_FEE}", (x, body.y + 15), MUTED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 27), (body.right - 5, body.y + 27))
        rows = self.chat_rows()
        self.rows = []
        if not rows:
            _ink(s, "Nenhuma conversa ainda.", (body.centerx, body.y + 66), MUTED, "midtop")
            _ink(s, "Quem te conhece manda mensagem entre 9h e 23h.", (body.centerx, body.y + 80), MUTED, "midtop")
            return
        h, now, vis = 25, w.abs_hour, 6
        top = max(0, min(self.sel - vis + 1, len(rows) - vis))
        for i, it in enumerate(rows[top:top + vis]):
            idx = top + i
            row = pygame.Rect(body.x + 2, body.y + 30 + i * h, body.w - 4, h - 1)
            if idx == self.sel:
                pygame.draw.rect(s, SEL_BG, row)
            elif i:
                pygame.draw.line(s, C("#d8d3c6"), (row.x + 26, row.y - 1), (row.right - 4, row.y - 1))
            self.rows.append(row)
            sel = idx == self.sel
            fg = C("#ffffff") if sel else INK
            sub = C("#c8c8e8") if sel else MUTED
            if it["kind"] == "antonio":
                a = w.antonio
                _avatar(s, "Antonio", (row.x + 3, row.y + 3), C("#3a6a8c"))
                _ink(s, "Antonio", (row.x + 26, row.y + 3), fg)
                tag = antonio.status(w)
                if tag:
                    _ink(s, tag, (row.x + 30 + pixfont.width("Antonio"), row.y + 3), sub)
                last = a["chat"][-1] if a["chat"] else None
                prev_txt = ("Você: " if last[1] == "eu" else "") + last[2] if last else "Toca na conversa pra chamar ele"
                _ink(s, _fit(prev_txt, row.w - 70), (row.x + 26, row.y + 13), sub)
                if last:
                    _ink(s, f"{last[0] % 24:02d}h", (row.right - 4, row.y + 3), sub, "topright")
                n = antonio.unread(w)
                if n:
                    dot = pygame.Rect(0, 0, 13, 10)
                    dot.topright = (row.right - 4, row.y + 13)
                    pygame.draw.rect(s, C("#d9a21b"), dot, border_radius=4)
                    _ink(s, str(n), (dot.centerx, dot.y + 1), C("#1e1c18"), "midtop")
            elif it["kind"] == "pedido":
                o = it["o"]
                _avatar(s, o.buyer, (row.x + 3, row.y + 3))
                _ink(s, o.buyer, (row.x + 26, row.y + 3), fg)
                tag, tc = _status_tag(o, now, sel)
                _ink(s, tag, (row.x + 30 + pixfont.width(o.buyer), row.y + 3), tc)
                last = o.chat[-1] if o.chat else [o.created, "ele", ""]
                who = "Você: " if last[1] == "eu" else ""
                _ink(s, _fit(who + last[2], row.w - 70), (row.x + 26, row.y + 13), sub)
                _ink(s, f"{last[0] % 24:02d}h", (row.right - 4, row.y + 3), sub, "topright")
                if o.unread:
                    dot = pygame.Rect(0, 0, 13, 10)
                    dot.topright = (row.right - 4, row.y + 13)
                    pygame.draw.rect(s, C("#d9a21b"), dot, border_radius=4)
                    _ink(s, str(o.unread), (dot.centerx, dot.y + 1), C("#1e1c18"), "midtop")
            else:
                _avatar(s, "Atravessador", (row.x + 3, row.y + 3), C("#55504a"))
                _ink(s, "Atravessador", (row.x + 26, row.y + 3), fg)
                _ink(s, f"Levo tudo agora por $ {fence_value(inv, w.clock.day):.0f}. Sem motoboy, 60% do preço.",
                     (row.x + 26, row.y + 13), sub)
        # o self.rows precisa casar com o índice de items(): preenche os escondidos com retângulos vazios
        self.rows = [pygame.Rect(0, 0, 0, 0)] * top + self.rows

    def _draw_chat(self, s, body) -> None:
        w = self.world
        o = w.market.get(self.detail)
        now = w.abs_hour
        o.read = len(o.chat)
        # cabeçalho: quem é, o que quer, quanto paga
        _avatar(s, o.buyer, (body.x + 4, body.y + 4))
        _ink(s, o.buyer, (body.x + 26, body.y + 3), INK)
        tag, tc = _status_tag(o, now, False)
        _ink(s, tag, (body.x + 30 + pixfont.width(o.buyer), body.y + 3), tc)
        _ink(s, f"{o.want_text()} · entrega até {orders.fmt_hour(o.deliver_by, now)}", (body.x + 26, body.y + 13),
             MUTED)
        _ink(s, f"$ {o.total:.0f}", (body.right - 6, body.y + 3), GREEN, "topright")
        have = orders.stock_for(w.inv, o)
        if o.status in ("novo", "aceito"):
            _ink(s, f"você tem {have:.0f} g", (body.right - 6, body.y + 13), GREEN if have >= o.grams else RED,
                 "topright")
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 25), (body.right - 5, body.y + 25))
        self._draw_thread(s, body, o.chat)

    def _draw_contact(self, s, body) -> None:
        """Conversa com o Antonio (não é pedido: só a mensagem do começo do jogo)."""
        w = self.world
        a = w.antonio
        a["lido"] = len(a["chat"])
        _avatar(s, "Antonio", (body.x + 4, body.y + 4), C("#3a6a8c"))
        _ink(s, "Antonio", (body.x + 26, body.y + 3), INK)
        sub = {0: "conhecido de um amigo · vende uns tijolinhos", 1: "visualizou", 4: "quer saber quem é você",
               2: f"a caminho · chega {a['chega'] % 24:02d}h" if a["chega"] is not None else "",
               3: "parceiro · também é o motoboy do bairro"}[a["etapa"]]
        _ink(s, sub, (body.x + 26, body.y + 13), MUTED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 25), (body.right - 5, body.y + 25))
        if not a["chat"]:
            _ink(s, "Sem prensado, sem semente. O Antonio deve ter um tijolinho.", (body.centerx, body.y + 60), MUTED,
                 "midtop")
        self._draw_thread(s, body, a["chat"])

    def _draw_thread(self, s, body, chat) -> None:
        """Respostas rápidas embaixo (duas colunas) e as mensagens de baixo para cima."""
        # respostas rápidas (duas colunas) embaixo
        opts = self.reply_rows()
        self.rows = []
        n_lines = (len(opts) + 1) // 2
        opt_top = body.bottom - 3 - n_lines * 15
        col_w = (body.w - 12) // 2
        for i, it in enumerate(opts):
            r = pygame.Rect(body.x + 4 + (i % 2) * (col_w + 4), opt_top + (i // 2) * 15, col_w, 13)
            self.rows.append(r)
            sel = i == self.sel
            pygame.draw.rect(s, SEL_BG if sel else C("#ddd8cc"), r, border_radius=3)
            if not sel:
                pygame.draw.rect(s, WIN_LO, r, 1, border_radius=3)
            fg = C("#ffffff") if sel else INK if it["ok"] else C("#9a958a")
            if it["choice"] in ("recusar", "cancelar"):
                fg = C("#ffb0a0") if sel else RED
            if "tier" in it and not sel and it["ok"]:
                fg = _tier_color(it["tier"])
            _ink(s, it["label"], (r.centerx, r.y + 2), fg, "midtop")
        if opts:
            pygame.draw.line(s, WIN_LO, (body.x + 4, opt_top - 4), (body.right - 5, opt_top - 4))
        # mensagens, de baixo para cima
        area = pygame.Rect(body.x + 2, body.y + 27, body.w - 4, (opt_top - 6 if opts else body.bottom - 3)
                           - (body.y + 27))
        prev = s.get_clip()
        s.set_clip(area)
        y = area.bottom - 2
        maxw = int(area.w * 0.62)
        for hour, who, txt in reversed(chat):
            if who == "info":
                y -= 11
                tw = pixfont.width(txt) + 10
                pill = pygame.Rect(0, y, tw, 10)
                pill.centerx = area.centerx
                pygame.draw.rect(s, C("#d6d0c0"), pill, border_radius=4)
                _ink(s, txt, (pill.centerx, pill.y + 1), MUTED, "midtop")
                y -= 3
            else:
                lines = _wrap(txt, maxw)
                stamp = f"{hour % 24:02d}h"
                bw = max(pixfont.width(ln) for ln in lines) + pixfont.width(stamp) + 14
                bh = len(lines) * 10 + 4
                y -= bh
                mine = who == "eu"
                b = pygame.Rect(0, y, bw, bh)
                if mine:
                    b.right = area.right - 4
                else:
                    b.x = area.x + 4
                pygame.draw.rect(s, C("#b9b3a5"), b.move(0, 1), border_radius=4)
                pygame.draw.rect(s, C("#d8cff0") if mine else C("#fbfaf6"), b, border_radius=4)
                for j, ln in enumerate(lines):
                    _ink(s, ln, (b.x + 5, b.y + 2 + j * 10), INK)
                _ink(s, stamp, (b.right - 4, b.bottom - 11), C("#8a857a"), "topright")
                y -= 4
            if y < area.y:
                break
        s.set_clip(prev)

    @staticmethod
    def _shop_icon(item_id: str) -> pygame.Surface:
        """Ícone 24x24 do item: hud/loja_<id>.png (briefing dos ícones da loja) ou o provisório."""
        img = hud_png("loja_" + item_id.replace(":", "_"))
        if img is not None:
            return img
        if item_id.startswith("semente:"):
            return ui.tool_icon(item_id)
        if item_id.startswith("adubo"):
            return ui.tool_icon("adubo")
        if item_id in ("terra", "super_solo"):
            return ui.tool_icon("terra")
        if item_id in ("ziplock", "tesoura", "varal") and hud_png(item_id):
            return hud_png(item_id)
        if item_id == "tesoura":
            return ui.tool_icon("mao")
        return icon({"vaso": "vaso", "lampada": "lampada", "lampada_led": "lampada"}.get(item_id, "pote"), 2)

    def _draw_loja(self, s, body) -> None:
        # abas
        self.tab_rects = []
        x = body.x + 4
        for key, label in SHOP_CATS:
            r = pygame.Rect(x, body.y + 3, pixfont.width(label) + 14, 13)
            self.tab_rects.append(r)
            on = key == self.cat
            pygame.draw.rect(s, SEL_BG if on else C("#ddd8cc"), r, border_radius=3)
            if not on:
                pygame.draw.rect(s, WIN_LO, r, 1, border_radius=3)
            _ink(s, label, (r.centerx, r.y + 2), C("#ffffff") if on else INK, "midtop")
            x = r.right + 4
        _ink(s, "A/D: trocar aba", (body.right - 6, body.y + 5), MUTED, "topright")
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 19), (body.right - 5, body.y + 19))
        items = self.items()
        self.rows = []
        h = 22
        for i, it in enumerate(items):
            row = self._row(s, body, i, h, body.y + 21)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            ic = self._shop_icon("lampada_led" if it["id"] == "lampada" and self.world.lamp_level >= 1 else it["id"])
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

    def _draw_vitrine(self, s, body) -> None:
        _ink(s, "O DarkChat só pede o que estiver anunciado aqui.",
             (body.x + 6, body.y + 5), MUTED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 19), (body.right - 5, body.y + 19))
        items = self.items()
        self.rows = []
        if not items:
            _ink(s, "Gaveta vazia: colha e volte aqui.", (body.centerx, body.y + 40), MUTED, "midtop")
            return
        h = 22
        for i, it in enumerate(items):
            row = self._row(s, body, i, h, body.y + 21)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK
            pygame.draw.circle(s, _tier_color(it["tier"]), (row.x + 12, row.centery), 6)
            pygame.draw.circle(s, INK, (row.x + 12, row.centery), 6, 1)
            _ink(s, f"{GENETICS[it['genetic']]['nome']} · {TIER_NAMES[it['tier']]}", (row.x + 26, row.y + 2), fg)
            _ink(s, f"{it['grams']:.0f} g na gaveta", (row.x + 26, row.y + 11), C("#c8c8e8") if sel else MUTED)
            tag = "ANUNCIADO" if it["on"] else "anunciar"
            _ink(s, tag, (row.right - 6, row.y + 6), (C("#9ff09a") if sel else GREEN) if it["on"]
                 else (C("#c8c8e8") if sel else MUTED), "topright")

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
