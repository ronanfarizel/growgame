"""PC de tubo do quarto: liga, mostra a área de trabalho e abre o DarkChat (contatos e compradores), a Loja,
a Vitrine, o TuboVídeos (game/videos.py) e o Banco (a fatura do cartão).

Tudo é desenhado numa "tela" 420x252 que depois ganha linhas de varredura e entra na moldura do monitor.
"""
from __future__ import annotations

import math
import random

import pygame

from game import moeda, orders, pixfont, ui
from game.config import (GENETICS, INTERNAL_W, INTERNAL_H, ASSETS, MOTOBOY_FEE, SHOP_DELIVERY_HOURS, DELIVERY_HOURS, TIER_NAMES,
                         TIER_INK)
from game.economy import abas, shop_items, buy, SHOP_CATS, SITE_CATS
from game import atravessador, contatos, cure, divida, guia, momentos, patrimonio, roteiro, sons, videos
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

AVISO_SEGUNDOS = 4.5         # quanto o aviso de mensagem nova fica na tela do PC
APPS = [("papo", "DarkChat", "folha"), ("loja", "Loja", "moeda"), ("vitrine", "Vitrine", "pote"),
        ("genes", "Sementeca", "folha"), ("videos", "Vídeos", "lampada"), ("banco", "Banco", "moeda"), ("desligar", "Desligar", "lampada_off")]
VIDEO = [   # vídeo de cultivo provisório (desenhado por código) até entrar o vídeo de verdade (assets/video/cultivo)
    ("semente", "1. A semente vai na terra úmida, 1 dedo de fundo."),
    ("muda", "2. Brotou: as primeiras folhas serrilhadas aparecem."),
    ("vega", "3. Regue quando a terra secar. O resto a terra resolve."),
    ("flor", "4. Na flora, olhe os tricomas: leitoso é quase, âmbar é a hora."),
    ("colher", "5. Colha com tesoura de poda e embale: 1 bud, 1 grama."),
]
VIDEO_SECONDS = 3.0
ENTREGA_TXT = f"Entrega em até {SHOP_DELIVERY_HOURS} h. Comprou de noite, chega às {DELIVERY_HOURS[0]}h da manhã."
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
        return f"Antonio {orders.fmt_hour(o.slot, now)}", C("#9fe39a") if sel else GREEN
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


_MINIS: dict = {}


def _miniatura(vid: str, size) -> pygame.Surface | None:
    """assets/png/videos/<id>.png no tamanho da lista. None: o desenho por código."""
    if vid not in _MINIS:
        p = ASSETS / "png" / "videos" / f"{vid}.png"
        _MINIS[vid] = pygame.transform.smoothscale(pygame.image.load(str(p)).convert(24), size) if p.exists() else None
    return _MINIS[vid]


class PCScene(Scene):
    """Monitor em tela cheia. Teclado: W/S escolhem, E abre/compra/vende, Esc volta (ou desliga)."""
    overlay = True

    def __init__(self, game, game_scene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.t = 0.0
        stats = game_scene.world.stats                 # o boot só na primeira vez do dia; depois já está ligado
        if stats.get("pc_boot_dia") == game_scene.world.clock.dia:
            self.t = BOOT_SECONDS
        stats["pc_boot_dia"] = game_scene.world.clock.dia
        self.app: str | None = None        # None = área de trabalho
        self.sel_icon = 0
        self.sel = 0
        self.detail: int | str | None = None   # conversa aberta no DarkChat (id do pedido ou do contato)
        self.vistos = {o.id: len(o.chat) for o in game_scene.world.market.orders}    # para notar mensagem nova de comprador
        self.aviso: list | None = None           # [conversa, nome, texto, segundos na tela]: mensagem que acabou de chegar
        self.aviso_rect = self.bandeja_rect = None
        self.video_t = 0.0
        self.video: str | None = None            # vídeo tocando (None = a lista do TuboVídeos)
        self.puffs: list[list[float]] = []       # fumaça do baseado, subindo na frente do monitor
        self.cat = SHOP_CATS[0][0]              # aba da Loja
        self.tab_rects: list[pygame.Rect] = []
        self.loja_topo = 0              # Texto grande: 1º item visível da Loja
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
        return ([{"kind": "contato", "cid": cid} for cid in contatos.visible(self.world)]
                + [{"kind": "pedido", "o": o} for o in convs])

    def reply_rows(self) -> list[dict]:
        """Respostas rápidas da conversa aberta."""
        w = self.world
        if isinstance(self.detail, str):
            return [{"kind": "opt", "choice": ("contato", op["key"]), "label": op["curto"], "ok": op["ok"],
                     "why": op["why"]} for op in contatos.options(w, self.detail)]
        o = w.market.get(self.detail) if self.detail is not None else None
        if o is None:
            return []
        lower = orders.lower_offer(w, o) if o.status in ("novo", "aceito") else None
        lower_row = ([{"kind": "opt", "choice": "inferior" if o.status == "novo" else "despachar_inferior",
                       "label": f"Oferecer {GENETICS[lower[2]]['nome'] + ' ' if lower[2] else ''}{TIER_NAMES[lower[0]]} ({lower[1] * 100:.0f}%)",
                       "ok": True, "why": "", "tier": lower[0]}]
                     if lower else [])
        brinde = ([{"kind": "opt", "choice": "brinde", "label": f"Brinde: +{o.brinde} g" if o.brinde else "Brinde: não", "ok": True, "why": ""}]
                  if o.status in ("novo", "aceito") and (o.brinde or orders.stock_for(w, o) >= o.grams + 1) else [])
        if o.status == "novo":
            why = orders.missing(w, o)
            rows = [{"kind": "opt", "choice": "agora", "label": "Pronta entrega", "ok": not why, "why": why}]
            rows += lower_row
            rows += [{"kind": "opt", "choice": h, "label": label[0].upper() + label[1:] + (f" · junto +{n}" if (n := orders.juntos(w, h)) else ""),
                      "ok": True, "why": ""} for label, h in orders.slots(o, w.abs_hour)]
            rows += brinde
            rows.append({"kind": "opt", "choice": "recusar", "label": "Recusar", "ok": True, "why": ""})
            return rows
        if o.status == "aceito":
            why = orders.missing(w, o)
            return [{"kind": "opt", "choice": "despachar", "label": "Despachar agora", "ok": not why, "why": why},
                    *lower_row, *brinde,
                    {"kind": "opt", "choice": "cancelar", "label": "Desmarcar", "ok": True,
                     "why": "perde reputação"}]
        return []

    def apps(self) -> list[tuple[str, str, str]]:
        """Ícones da área de trabalho: a Vitrine aparece depois da primeira colheita, os Vídeos depois do primeiro
        baseado e o Banco quando a fatura do cartão fecha."""
        w = self.world
        show = {"vitrine": orders.vitrine_open(w), "videos": roteiro.has(w, "janela0") or roteiro.livre(w),
                "banco": w.divida["fechou"] is not None or w.divida["multa"] > 0, "genes": bool(w.stats.get("site_genes"))}
        return [a for a in APPS if show.get(a[0], True)]

    def nao_lidas(self) -> int:
        """Quantas conversas do DarkChat têm mensagem que já chegou e o Ronnie não abriu."""
        w = self.world
        return sum(len(contatos.get(w, c)["chat"]) > contatos.get(w, c)["lido"] for c in contatos.visible(w)) \
            + sum(o.unread > 0 for o in w.market.orders if o.closed is None)

    def avisar(self, conversa, nome: str, texto: str) -> None:
        """Mensagem nova: o aviso desce no alto do monitor, a não ser que a conversa já esteja na tela."""
        if self.app != "papo" or self.detail not in (None, conversa):
            self.aviso = [conversa, nome, texto.replace("*", ""), 0.0]

    def abrir_conversa(self, conversa=None) -> None:
        """Vai direto para o DarkChat (e para a conversa, se vier uma)."""
        self.app, self.video, self.detail, self.sel, self.msg, self.aviso = "papo", None, conversa, 0, "", None
        if conversa in contatos.ORDEM:
            c = contatos.get(self.world, conversa)
            c["lido"] = len(c["chat"])

    def _novas_dos_compradores(self) -> None:
        for o in self.world.market.orders:
            if len(o.chat) > self.vistos.get(o.id, 0) and o.chat[-1][1] == "ele" and o.unread:
                self.avisar(o.id, o.buyer, o.chat[-1][2])
            self.vistos[o.id] = len(o.chat)

    def items(self) -> list[dict]:
        if self.app == "papo":
            return self.reply_rows() if self.detail is not None else self.chat_rows()
        if self.app == "vitrine":
            ads = {tuple(a) for a in self.world.market.anuncios}
            return [{**p, "kind": "produto", "on": (p["genetic"], p["tier"]) in ads}
                    for p in orders.products(self.world.inv)]
        if self.app == "banco":
            return self.bank_rows()
        if self.app == "videos":
            return [{"kind": "video", "id": v.id, "v": v} for v in videos.lista(self.world)] if self.video is None else [{"kind": "tocando"}]
        if self.app == "genes":
            return shop_items(self.world, "genes")
        return shop_items(self.world, self.cat) if self.app == "loja" else []

    def bank_rows(self) -> list[dict]:
        w = self.world
        if not divida.ativa(w):
            return self.multa_rows()
        d, money = w.divida, w.inv.money
        rows = [{"kind": "pagar", "valor": None, "label": f"Pagar tudo ({moeda.grana(d['valor'])})",
                 "ok": money >= d["valor"], "why": "falta grana"}]
        part = min(money, d["valor"])
        if 0 < part < d["valor"]:
            rows.append({"kind": "pagar", "valor": part, "label": f"Pagar o que tenho ({moeda.grana(part)})", "ok": True,
                         "why": ""})
        if momentos.pode_chorar(w):
            rows.append({"kind": "chorar", "label": "Ligar pro banco e chorar um desconto", "ok": True, "why": ""})
        return rows + self.multa_rows()

    def multa_rows(self) -> list[dict]:
        """A multa da Lei Seis Pés: paga aos poucos, sem juros."""
        money, falta = self.world.inv.money, self.world.divida["multa"]
        if falta <= 0:
            return []
        rows = [{"kind": "multa", "valor": falta, "label": f"Quitar a multa ({moeda.grana(falta)})", "ok": money >= falta, "why": "falta grana"}]
        if money < falta:
            rows.insert(0, {"kind": "multa", "valor": 100, "label": "Pagar $ 100 da multa", "ok": money >= 100, "why": "falta grana"})
        return rows

    def switch_cat(self, step: int) -> None:
        keys = [k for k, _ in abas(self.world)]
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
                if self.app == "papo" and self.detail in contatos.ORDEM and contatos.typing(self.world, self.detail) \
                        and self.gs.digitacao.apressa(self.detail):
                    pass                                  # com pressa: a próxima mensagem chega já
                else:
                    self.activate()
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN) and not self.booting():
            p = self._to_screen(self.game.to_hud(ev.pos))
            if p is None:
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.game.pop()
                return
            click = ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
            if click and self.aviso and self.aviso_rect and self.aviso_rect.collidepoint(p):
                self.abrir_conversa(self.aviso[0])
                return
            if click and self.bandeja_rect and self.bandeja_rect.collidepoint(p):
                self.abrir_conversa()
                return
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
                for (key, _), r in zip(abas(self.world), self.tab_rects):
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
        elif self.app == "videos" and self.video is not None:
            self.video, self.sel = None, 0
        else:
            self.app, self.msg = None, ""

    def activate(self) -> None:
        if self.app is None:
            app = self.apps()[self.sel_icon][0]
            if app == "desligar":
                self.game.pop()
            else:
                self.app, self.sel, self.msg, self.video = app, 0, "", None
            return
        items = self.items()
        if not items:
            return
        it = items[min(self.sel, len(items) - 1)]
        w = self.world
        if self.app in ("loja", "genes"):
            self.msg = buy(w, it["id"])
        elif self.app == "vitrine":
            self.msg = orders.toggle_ad(w, it["genetic"], it["tier"])
        elif self.app == "banco":
            if not it["ok"]:
                self.msg = f"Não dá: {it['why']}."
                return
            if it["kind"] == "chorar":
                falas = momentos.chorar(w)
                self.sel = 0
                self.gs.pensar(falas)
                return
            self.msg = divida.pagar_multa(w, it["valor"]) if it["kind"] == "multa" else divida.pay(w, it["valor"])
        elif self.app == "videos":
            if self.video is None:
                self.video, self.video_t, self.sel = it["id"], 0.0, 0
            elif self.video == videos.CULTIVO:
                self.video_t = (int(self.video_t / VIDEO_SECONDS) + 1) * VIDEO_SECONDS   # E pula para a próxima parte
            else:
                self.video_t = videos.POR_ID[self.video].segundos
            return
        elif it["kind"] == "contato":
            self.detail, self.sel, self.msg = it["cid"], 0, ""
            c = contatos.get(w, it["cid"])
            c["lido"] = len(c["chat"])
            return
        elif it["kind"] == "opt" and isinstance(it["choice"], tuple):
            if not it["ok"]:
                self.msg = f"Não dá: {it['why']}."
                return
            self.msg = contatos.send(w, self.detail, it["choice"][1])
            self.gs.digitacao.zera(self.detail)
            self.sel = 0
        elif it["kind"] == "pedido":
            self.detail, self.sel, self.msg = it["o"].id, 0, ""
            it["o"].read = len(it["o"].chat)
            return
        elif it["kind"] == "opt":
            if not it["ok"]:
                self.msg = f"Não dá: {it['why']}."
                return
            c = it["choice"]
            if c == "brinde":                       # só muda o pacote: o cursor fica onde está
                self.msg = orders.mudar_brinde(w, self.detail)
                sons.play("bip")
                return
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
        roteiro.check(w)

    def update(self, dt: float) -> None:
        self.t += dt
        w = self.world
        chegou = self.gs.digitacao.passo(w, dt)
        for cid in chegou:          # chega em qualquer tela do PC, não só na conversa aberta
            sons.play("chat")
            c = contatos.get(w, cid)
            if self.app == "papo" and self.detail == cid:
                c["lido"] = len(c["chat"])
            elif c["on"] and c["chat"][-1][1] == "ele":
                self.avisar(cid, contatos.nome(cid), c["chat"][-1][2])
        if chegou:
            roteiro.check(w)
        self._novas_dos_compradores()
        if self.aviso and not self.booting():
            self.aviso[3] += dt
            if self.aviso[3] > AVISO_SEGUNDOS or (self.app == "papo" and self.detail in (None, self.aviso[0])):
                self.aviso = None
        if self.app == "videos" and not self.booting():
            self._video_step(dt)
        if roteiro.etapa(w) == "videos" and not self.booting():      # sexta à noite, ainda com o baseado na mão
            if random.random() < dt * 4:
                self.puffs.append([INTERNAL_W / 2 + random.uniform(-9, 9), INTERNAL_H - 6, 0.0,
                                   random.uniform(2.6, 4.2), random.uniform(3, 6)])
        for p in self.puffs:
            p[2] += dt
            p[1] -= 26 * dt
            p[0] += math.sin(p[2] * 2 + p[4]) * 8 * dt
        self.puffs = [p for p in self.puffs if p[2] < p[3]]

    def _video_step(self, dt: float) -> None:
        if self.video is None:
            return
        if self.video_t < videos.BAQUE.get(self.video, -1) <= self.video_t + dt:
            sons.play("mochila")                          # o gato chegou no chão
        self.video_t += dt
        cultivo = self.video == videos.CULTIVO
        if self.video_t < (VIDEO_SECONDS * len(VIDEO) if cultivo else videos.POR_ID[self.video].segundos):
            return
        videos.viu(self.world, self.video)
        self.video, self.sel = None, 0                   # volta para a lista: agora com o recomendado no topo
        if cultivo and not roteiro.has(self.world, "videos"):
            self.app = None
            self.gs.pensar(videos.FALAS_IDEIA, on_done=self._teve_a_ideia)

    def _teve_a_ideia(self) -> None:
        """A cena das sementes entra ali mesmo, por cima do PC: a Loja só é pedida depois de ele decidir."""
        from game.historia import HistoriaScene
        w = self.world
        roteiro.flag(w, "videos")
        self.game.push(HistoriaScene(self.game, self.gs, roteiro.cartoes(w, "ideia"),
                                     on_done=lambda: roteiro.cena_vista(w, "ideia")))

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
            self._draw_aviso(s)
        s.blit(self.scan, (0, 0))
        hud.blit(self.bezel, BEZEL)
        hud.blit(s, SCREEN_POS)
        self._glare(hud)
        ui.text(hud, "Esc volta · E escolhe · W/S anda", (INTERNAL_W // 2, BEZEL.bottom + 4), C("#9a9384"),
                anchor="midtop")
        if not self.world.stats.get("guia_off") and not self.booting():
            obj = guia.atual(self.world)
            label = "Esperando: " if obj.espera else "Objetivo: "
            ui.text(hud, label + obj.texto[:1].upper() + obj.texto[1:], (INTERNAL_W // 2, 1), ui.GOLD, anchor="midtop")
        for x, y, age, life, r in self.puffs:            # em blocos de pixel, abrindo e clareando até sumir
            rr = int(r + age * 3.5) // 2 * 2
            puff = pygame.Surface((rr * 2, rr * 2), pygame.SRCALPHA)
            cor = (222, 222, 214, int(105 * (1 - age / life)))
            pygame.draw.rect(puff, cor, (0, rr // 2, rr * 2, rr))
            pygame.draw.rect(puff, cor, (rr // 2, 0, rr, rr * 2))
            hud.blit(puff, (int(x) - rr, int(y) - rr))

    # ---------- guia: destaca no PC o que o objetivo pede ----------
    def _wanted(self, it: dict, obj, first_ok: list) -> bool:
        kind = it.get("kind")
        if kind == "video":
            return it["id"] == videos.CULTIVO
        if self.app == "loja":
            return it.get("id") in obj.itens
        if self.app == "vitrine":
            return "produtos" in obj.itens and not it.get("on")
        if kind == "contato":
            return it["cid"] in obj.itens
        if kind == "pedido":
            return ("pedido", it["o"].id) in obj.itens
        if kind == "opt" and it.get("ok") and not first_ok:
            here = (self.detail if isinstance(self.detail, str) else ("pedido", self.detail)) in obj.itens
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
            for (key, _), r in zip(abas(self.world), self.tab_rects):
                if key != self.cat and any(i["id"] in obj.itens for i in shop_items(self.world, key)):
                    pygame.draw.rect(s, gold, r.inflate(2, 2), wide)

    def _draw_boot(self, s) -> None:
        s.fill((4, 6, 4))
        n = int(self.t / BOOT_SECONDS * (len(BOOT_LINES) + 1))
        for i, line in enumerate(BOOT_LINES[:n]):
            ui.text(s, line, (10, 10 + i * 13), PHOSPHOR, outline=None)
        if int(self.t * 4) % 2:
            pygame.draw.rect(s, PHOSPHOR, (10, 12 + min(n, len(BOOT_LINES)) * 13, 6, 8))

    _fundo: pygame.Surface | None = None

    def _draw_desktop(self, s) -> None:
        if self._fundo is None:                            # o pontilhado é sempre igual: desenha uma vez só
            self._fundo = pygame.Surface((SCREEN_W, SCREEN_H))
            self._fundo.fill(DESK_BG)
            for y in range(0, SCREEN_H, 2):
                for x in range((y // 2) % 2, SCREEN_W, 4):
                    self._fundo.set_at((x, y), DESK_BG2)
        s.blit(self._fundo, (0, 0))
        _ink(s, "TuboOS 98", (SCREEN_W - 8, SCREEN_H - 32), C("#2b8a83"), "bottomright", 2)
        self.icon_rects = []
        for i, (app, label, ic) in enumerate(self.apps()):
            r = pygame.Rect(10 + i // 4 * 62, 10 + i % 4 * 52, 52, 46)    # 4 por coluna: não passa da barra de baixo
            self.icon_rects.append(r)
            img = self._app_icon(app, ic)
            s.blit(img, img.get_rect(midtop=(r.centerx, r.y + 2)))
            if app == "papo" and self.nao_lidas():
                self._bolinha(s, (r.centerx + 15, r.y + 6), self.nao_lidas())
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
        n = self.nao_lidas()
        self.bandeja_rect = None
        if n:                                              # na barra, do lado do relógio: aparece com qualquer janela aberta
            self.bandeja_rect = pygame.Rect(clock.x - 33, bar.y + 2, 30, 14)
            _bevel(s, self.bandeja_rect)
            balao = pygame.Rect(self.bandeja_rect.x + 4, self.bandeja_rect.y + 3, 9, 6)
            s.fill(C("#2f7a45"), balao)
            s.fill(C("#2f7a45"), (balao.x + 1, balao.bottom, 2, 2))
            self._bolinha(s, (self.bandeja_rect.right - 9, self.bandeja_rect.centery), n)
        if self.app:
            tab = pygame.Rect(52, bar.y + 2, max(90, pixfont.width(self._title()) + 8), 14)
            _bevel(s, tab, sunken=True)
            _ink(s, self._title(), (tab.x + 4, tab.y + 2), INK)

    def _bolinha(self, s, centro, n: int) -> None:
        """A bolinha vermelha com o número; pulsa de leve (parada no Movimento reduzido)."""
        r = pygame.Rect(0, 0, 13, 11)
        r.center = centro
        if ui.MOVIMENTO and self.t % 1.2 < 0.25:
            r.y -= 1
        pygame.draw.rect(s, C("#5c1512"), r.inflate(2, 2), border_radius=5)
        pygame.draw.rect(s, C("#d8362c"), r, border_radius=5)
        _ink(s, str(min(n, 9)), (r.centerx, r.y + 2), C("#ffffff"), "midtop")

    def _draw_aviso(self, s) -> None:
        """A mensagem que acabou de chegar, no alto do monitor. Clicar abre a conversa."""
        self.aviso_rect = None
        if not self.aviso:
            return
        _conversa, nome, texto, t = self.aviso
        k = min(1.0, t / 0.18, (AVISO_SEGUNDOS - t) / 0.18) if ui.MOVIMENTO else 1.0
        r = pygame.Rect(70, 3 - round((1 - k) * 34), 216, 30)
        pygame.draw.rect(s, WIN_DK, r.move(2, 2))
        pygame.draw.rect(s, C("#1f2a22"), r)
        pygame.draw.rect(s, C("#6fbf5a"), r, 1)
        cor = next((C(i["cor"]) for i in contatos.INFO.values() if i["nome"] == nome), None)
        _avatar(s, nome, (r.x + 6, r.y + 6), cor)
        _ink(s, nome, (r.x + 30, r.y + 5), C("#ffe07a"))
        _ink(s, "agora", (r.right - 6, r.y + 5), C("#8fa892"), "topright")
        _ink(s, _fit(texto, r.w - 38), (r.x + 30, r.y + 17), C("#e8efe6"))
        self.aviso_rect = r

    @staticmethod
    def _app_icon(app: str, name: str) -> pygame.Surface:
        path = ASSETS / "png" / "pc" / f"app_{'feira' if app == 'vitrine' else app}.png"   # a Vitrine usa a folha com $
        if path.exists():
            return pygame.image.load(str(path))
        return _chat_icon() if app == "papo" else icon(name, 2)

    def _title(self) -> str:
        if self.app == "papo" and isinstance(self.detail, str):
            return f"DarkChat · {contatos.nome(self.detail)}"
        if self.app == "papo" and self.detail is not None:
            o = self.world.market.get(self.detail)
            return f"DarkChat · {o.buyer}" if o else "DarkChat"
        return {"papo": "DarkChat", "loja": "Correio Verde", "genes": "Sementeca", "vitrine": "Vitrine", "videos": "TuboVídeos",
                "banco": "Banco Popular"}.get(self.app or "", "")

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
        money = moeda.grana(self.world.inv.money)
        ui.text(s, money, (title.right - 18, title.y + 2), C("#ffe07a"), anchor="topright", outline=None)
        body = pygame.Rect(r.x + 4, title.bottom + 3, r.w - 8, r.h - (title.h + 26))
        pygame.draw.rect(s, C("#ece8de"), body)
        _bevel(s, body, sunken=True)
        if self.app == "papo":
            self._draw_papo(s, body)
        elif self.app == "vitrine":
            self._draw_vitrine(s, body)
        elif self.app == "videos":
            (self._draw_feed if self.video is None else self._draw_video)(s, body)
        elif self.app == "banco":
            self._draw_banco(s, body)
        else:
            self._draw_loja(s, body)
        status = pygame.Rect(r.x + 4, r.bottom - 17, r.w - 8, 13)
        _bevel(s, status, sunken=True)
        _ink(s, self.msg or self._hint(), (status.x + 4, status.y + 2), MUTED)

    def _hint(self) -> str:
        if self.app == "vitrine":
            return "E: anunciar / tirar · só pedem o que está anunciado"
        if self.app == "videos":
            return "E: assistir" if self.video is None else "E: pular · Esc: voltar aos vídeos"
        if self.app == "banco":
            itens = self.items()
            if not itens:
                return "Nada em aberto"
            return "E: pagar · a multa não tem juros" if itens[min(self.sel, len(itens) - 1)]["kind"] == "multa" else "E: pagar · a fatura sobe 10% por dia"
        if self.app in ("loja", "genes"):
            return "E: comprar" if ui.TEXTO == 1 else ENTREGA_TXT
        if self.detail is not None:
            items = self.items()
            if not items:
                if self.detail in contatos.ORDEM and contatos.typing(self.world, self.detail):
                    return "E: próxima mensagem · Esc: voltar às conversas"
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
        if isinstance(self.detail, str):
            self._draw_contact(s, body)
        elif self.detail is not None and self.world.market.get(self.detail) is not None:
            self._draw_chat(s, body)
        else:
            self.detail = None
            self._draw_list(s, body)

    def _draw_list(self, s, body) -> None:
        w = self.world
        m, inv = w.market, w.inv
        heat_col = RED if m.heat >= 60 else C("#b86a1a") if m.heat >= 30 else GREEN
        _ink(s, f"Reputação {m.rep}", (body.x + 6, body.y + 4), GREEN if m.rep >= 50 else RED)
        _ink(s, f"Movimento {m.heat:.0f}%", (body.x + 104, body.y + 4), heat_col)
        _ink(s, f"embalado {inv.packed_grams():.0f} g", (body.right - 6, body.y + 4), INK, "topright")
        tes = "tesoura ok" if inv.tesoura else "sem tesoura"
        x = body.x + 6
        x = _ink(s, f"Gaveta {inv.harvest_grams():.0f} g", (x, body.y + 15), MUTED).right + 4
        for tier in sorted({h["stars"] for h in inv.harvest}, reverse=True):     # quanto tem de cada cor
            g = sum(h["grams"] for h in inv.harvest if h["stars"] == tier)
            x = _ink(s, f"{g:.0f}{TIER_NAMES[tier]}", (x, body.y + 15), _tier_color(tier)).right + 4
        cur = sum(1 for h in inv.harvest if cure.curing(h)) if inv.varal else 0
        extra = f" · curando {cur}" if cur else ""
        _ink(s, f"· zip lock {inv.ziplock} · {tes}{extra} · Antonio $ {MOTOBOY_FEE}", (x, body.y + 15), MUTED)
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
            if it["kind"] == "contato":
                cid = it["cid"]
                nome = contatos.nome(cid)
                _avatar(s, nome, (row.x + 3, row.y + 3), C(contatos.INFO[cid]["cor"]))
                _ink(s, nome, (row.x + 26, row.y + 3), fg)
                tx = row.x + 30 + pixfont.width(nome)
                if cid == atravessador.ID and roteiro.has(w, "atrav"):
                    txt, livre = atravessador.contador(w)
                    _ink(s, txt, (tx, row.y + 3), (C("#9ff09a") if sel else GREEN) if livre
                         else (C("#ffb0a0") if sel else RED))
                last = contatos.last(w, cid)
                if contatos.typing(w, cid) and not contatos.unread(w, cid):      # a que já chegou aparece sem abrir
                    prev_txt = "digitando..."
                elif last:
                    prev_txt = ("Você: " if last[1] == "eu" else "") + last[2].replace("*", "")
                else:
                    prev_txt = contatos.INFO[cid]["sub"]
                _ink(s, _fit(prev_txt, row.w - 70), (row.x + 26, row.y + 13), sub)
                if last:
                    _ink(s, f"{last[0] % 24:02d}h", (row.right - 4, row.y + 3), sub, "topright")
                n = contatos.unread(w, cid)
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
        conf = w.market.confia(o.buyer)
        _ink(s, f"· confiança {conf}%", (body.x + 34 + pixfont.width(o.buyer) + pixfont.width(tag), body.y + 3),
             GREEN if conf >= 60 else RED if conf < 25 else MUTED)
        _ink(s, f"{o.want_text()} · até {orders.fmt_hour(o.deliver_by, now)}", (body.x + 26, body.y + 13),
             MUTED)
        _ink(s, moeda.grana(o.total), (body.right - 6, body.y + 3), GREEN, "topright")
        have = orders.stock_for(w, o)
        if o.status in ("novo", "aceito"):
            _ink(s, f"tem {have:.0f} g", (body.right - 6, body.y + 13), GREEN if have >= o.grams else RED,
                 "topright")
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 25), (body.right - 5, body.y + 25))
        self._draw_thread(s, body, o.chat)

    def _draw_contact(self, s, body) -> None:
        """Conversa com um contato (Vitin, Antonio, Atravessador): não é pedido."""
        w, cid = self.world, self.detail
        c = contatos.get(w, cid)
        c["lido"] = len(c["chat"])
        nome = contatos.nome(cid)
        _avatar(s, nome, (body.x + 4, body.y + 4), C(contatos.INFO[cid]["cor"]))
        _ink(s, nome, (body.x + 26, body.y + 3), INK)
        if cid == atravessador.ID and roteiro.has(w, "atrav"):
            txt, livre = atravessador.contador(w)
            _ink(s, f"hoje {txt}", (body.right - 6, body.y + 3), GREEN if livre else RED, "topright")
        sub = "digitando..." if contatos.typing(w, cid) else contatos.INFO[cid]["sub"]
        _ink(s, sub, (body.x + 26, body.y + 13), GREEN if contatos.typing(w, cid) else MUTED)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 25), (body.right - 5, body.y + 25))
        self._draw_thread(s, body, [[h, who, t.replace("*", "")] for h, who, t in c["chat"]])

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
            if not isinstance(it["choice"], tuple) and it["choice"] in ("recusar", "cancelar"):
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
        esc = ui.TEXTO                                   # Opções > Texto grande: mensagens em escala 2
        maxw = int(area.w * (0.62 if esc == 1 else 0.8)) // esc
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
                bw = max(pixfont.width(ln) for ln in lines) * esc + pixfont.width(stamp) + 14
                bh = len(lines) * 10 * esc + 4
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
                    _ink(s, ln, (b.x + 5, b.y + 2 + j * 10 * esc), INK, scale=esc)
                _ink(s, stamp, (b.right - 4, b.bottom - 11), C("#8a857a"), "topright")
                y -= 4
            if y < area.y:
                break
        s.set_clip(prev)

    @staticmethod
    def _shop_icon(item_id: str) -> pygame.Surface:
        """Ícone 24x24 do item: hud/loja_<id>.png (briefing dos ícones da loja) ou o provisório."""
        img = hud_png("loja_" + {"ziplock50": "ziplock"}.get(item_id, item_id).replace(":", "_"))
        if img is not None:
            return img
        if item_id.startswith("semente:"):
            return ui.tool_icon(item_id)
        if item_id == "frasco":
            return icon("gota", 2)
        if item_id == "regador":
            return ui.tool_icon("regador")
        if item_id in ("terra", "super_solo"):
            return ui.tool_icon("terra")
        if item_id in ("ziplock", "tesoura", "varal") and hud_png(item_id):
            return hud_png(item_id)
        if item_id == "tesoura":
            return ui.tool_icon("mao")
        return icon({"vaso": "vaso", "lampada": "lampada", "lampada_led": "lampada", "lampada_quantum": "lampada", "neem": "gota"}.get(item_id, "pote"), 2)

    LOJA_VISIVEIS = 5         # Texto grande: itens na tela por vez (a lista rola com a seleção)

    def _loja_grande(self, s, body, items) -> None:
        """Loja com Opções > Texto grande: nome e preço em escala 2; a descrição do escolhido vai embaixo."""
        n, h = self.LOJA_VISIVEIS, 22
        topo = max(0, min(self.loja_topo, len(items) - n))
        topo = self.loja_topo = min(max(topo, self.sel - n + 1), max(0, self.sel))
        for i, it in enumerate(items):
            if not topo <= i < topo + n:
                self.rows.append(pygame.Rect(0, 0, 0, 0))              # fora da tela: não recebe clique
                continue
            row = self._row(s, body, i, h, body.y + 21 - topo * h)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            ic = self._shop_icon(it["id"])
            s.blit(ic, ic.get_rect(center=(row.x + 14, row.centery)))
            _ink(s, it["rotulo"], (row.x + 30, row.y), fg, scale=2)
            preco = moeda.grana(it['preco'])
            if it.get("cartao"):
                cor = C("#d8b8ff") if sel else C("#6a3aa8")
                _ink(s, "no cartão", (row.right - 10 - pixfont.width(preco, 2), row.y + 7), cor, "topright")
            else:
                cor = (C("#ffb0a0") if sel else RED) if it["preco"] > self.world.inv.money else fg
            _ink(s, preco, (row.right - 4, row.y), cor, "topright", 2)
        y = body.y + 21 + n * h
        pygame.draw.line(s, WIN_LO, (body.x + 4, y), (body.right - 5, y))
        for cy, d, visivel in ((y + 8, -1, topo > 0), (y + 18, 1, topo + n < len(items))):   # tem mais acima / abaixo
            if visivel:
                cx = body.right - 11
                pygame.draw.polygon(s, INK, [(cx - 4, cy - 2 * d), (cx + 4, cy - 2 * d), (cx, cy + 2 * d)])
        if 0 <= self.sel < len(items):
            for j, ln in enumerate(_wrap(items[self.sel]["desc"], (body.w - 28) // 2)[:2]):
                _ink(s, ln, (body.x + 6, y + 2 + j * 19), INK, scale=2)

    def _draw_loja(self, s, body) -> None:
        # abas
        self.tab_rects = []
        x = body.x + 4
        cats, atual = (SITE_CATS, "genes") if self.app == "genes" else (abas(self.world), self.cat)
        for key, label in cats:
            r = pygame.Rect(x, body.y + 3, pixfont.width(label) + 14, 13)
            self.tab_rects.append(r)
            on = key == atual
            pygame.draw.rect(s, SEL_BG if on else C("#ddd8cc"), r, border_radius=3)
            if not on:
                pygame.draw.rect(s, WIN_LO, r, 1, border_radius=3)
            _ink(s, label, (r.centerx, r.y + 2), C("#ffffff") if on else INK, "midtop")
            x = r.right + 4
        _ink(s, "A/D: trocar aba" if len(cats) > 1 else "só semente boa", (body.right - 6, body.y + 5), MUTED, "topright")
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 19), (body.right - 5, body.y + 19))
        items = self.items()
        self.rows = []
        if ui.TEXTO > 1:
            self._loja_grande(s, body, items)
            return
        h = 22
        for i, it in enumerate(items):
            row = self._row(s, body, i, h, body.y + 21)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            ic = self._shop_icon(it["id"])
            s.blit(ic, ic.get_rect(center=(row.x + 14, row.centery)))
            _ink(s, it["rotulo"], (row.x + 30, row.y + 2), fg)
            _ink(s, it["desc"], (row.x + 30, row.y + 11), C("#c8c8e8") if sel else MUTED)
            if it.get("cartao"):
                _ink(s, f"{moeda.grana(it['preco'])} no cartão", (row.right - 4, row.y + 6),
                     C("#d8b8ff") if sel else C("#6a3aa8"), "topright")
                continue
            cara = it["preco"] > self.world.inv.money
            pc = (C("#ffb0a0") if sel else RED) if cara else fg
            _ink(s, moeda.grana(it['preco']), (row.right - 4, row.y + 6), pc, "topright")
        y = body.bottom - 13                             # uma regra só para tudo, em vez da lista do que vem (Ronan, 21/12)
        if not self.rows or self.rows[-1].bottom < y - 3:
            pygame.draw.line(s, WIN_LO, (body.x + 4, y - 3), (body.right - 5, y - 3))
            _ink(s, ENTREGA_TXT, (body.x + 6, y), MUTED)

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
            _ink(s, f"{it['emb']:.0f} g embalado ({it.get('livre', it['emb']):.0f} livre) · {it['grams']:.0f} g na gaveta",
                 (row.x + 26, row.y + 11), C("#c8c8e8") if sel else MUTED)
            tag = "ANUNCIADO" if it["on"] else "anunciar"
            _ink(s, tag, (row.right - 6, row.y + 6), (C("#9ff09a") if sel else GREEN) if it["on"]
                 else (C("#c8c8e8") if sel else MUTED), "topright")

    def _draw_feed(self, s, body) -> None:
        """TuboVídeos: a lista, com miniatura. O recomendado aparece no topo depois da primeira bobagem."""
        items, h = self.items(), 44
        self.rows = []
        for i, it in enumerate(items):
            v, row = it["v"], self._row(s, body, i, h, body.y + 3)
            self.rows.append(row)
            sel = i == self.sel
            mini = pygame.Rect(row.x + 4, row.y + 3, 66, 37)
            thumb = _miniatura(v.id, mini.size)
            if thumb is not None:
                s.blit(thumb, mini)
            elif v.id == videos.CULTIVO:
                videos.desenhar(s, mini, v.id, 0.0)
            else:
                videos.desenhar(s, mini, v.id, self.t % 3 if sel else 1.0)
            pygame.draw.rect(s, C("#1e1c18"), mini, 1)
            _ink(s, v.titulo, (mini.right + 8, row.y + 8), C("#ffffff") if sel else INK)
            _ink(s, v.canal, (mini.right + 8, row.y + 22), C("#c8c8e8") if sel else MUTED)
            if v.id in videos.vistos(self.world):
                _ink(s, "visto", (row.right - 6, row.y + 8), C("#c8c8e8") if sel else MUTED, "topright")

    def _draw_video(self, s, body) -> None:
        """O vídeo tocando. O de cultivo usa os quadros de assets/video/cultivo (se existirem) ou o provisório daqui."""
        self.rows = [pygame.Rect(body.x, body.y, body.w, body.h)]
        if self.video != videos.CULTIVO:
            v = videos.POR_ID[self.video]
            tela = pygame.Rect(body.x + 4, body.y + 4, body.w - 8, body.h - 30)
            videos.tocar(s, tela, v.id, self.video_t, ui.MOVIMENTO)
            bar = pygame.Rect(tela.x, tela.bottom + 3, tela.w, 4)
            pygame.draw.rect(s, C("#b9b3a5"), bar)
            pygame.draw.rect(s, C("#c0392b"), (bar.x, bar.y, int(bar.w * min(1.0, self.video_t / v.segundos)), bar.h))
            _ink(s, f"({v.pensa})" if self.video_t > videos.PIADA.get(v.id, v.segundos * 0.45) else v.titulo, (body.centerx, bar.bottom + 4),
                 INK, "midtop")
            return
        n = min(int(self.video_t / VIDEO_SECONDS), len(VIDEO) - 1)
        part, legenda = VIDEO[n]
        tela = pygame.Rect(body.x + 4, body.y + 4, body.w - 8, body.h - 30)
        pygame.draw.rect(s, C("#101410"), tela)
        frames = sorted((ASSETS / "video" / "cultivo").glob("frame_*.png"))
        if frames:
            k = min(int(self.video_t / VIDEO_SECONDS / len(VIDEO) * len(frames)), len(frames) - 1)
            img = pygame.image.load(str(frames[k]))
            img = pygame.transform.scale(img, tela.size)
            s.blit(img, tela)
        else:
            _video_frame(s, tela, part, (self.video_t % VIDEO_SECONDS) / VIDEO_SECONDS)
        bar = pygame.Rect(tela.x, tela.bottom + 3, tela.w, 4)
        pygame.draw.rect(s, C("#b9b3a5"), bar)
        done = min(1.0, self.video_t / (VIDEO_SECONDS * len(VIDEO)))
        pygame.draw.rect(s, C("#c0392b"), (bar.x, bar.y, int(bar.w * done), bar.h))
        _ink(s, legenda, (body.centerx, bar.bottom + 4), INK, "midtop")

    def _draw_patrimonio(self, s, body, y: int) -> None:
        """Quanto vale tudo o que ele tem (game/patrimonio.py): a régua do jogo livre."""
        _ink(s, "Seu patrimônio", (body.x + 8, y), MUTED)
        _ink(s, moeda.grana(patrimonio.total(self.world)), (body.x + 8, y + 11), INK, scale=2)
        for i, (nome, v) in enumerate(patrimonio.partes(self.world)):
            x, yy = body.x + 8 + i % 2 * (body.w // 2), y + 33 + i // 2 * 12               # duas colunas: cabe com fatura e multa
            _ink(s, nome, (x, yy))
            _ink(s, moeda.grana(v), (x + body.w // 2 - 24, yy), INK if v >= 0 else RED, "topright")
        prox = patrimonio.proxima(self.world)
        if prox and guia.metas_feitas(self.world) >= len(guia.METAS):
            _ink(s, f"Próxima meta: {prox}", (body.x + 8, y + (70 if i > 3 else 61)), GREEN)

    def _draw_banco(self, s, body) -> None:
        w = self.world
        d = w.divida
        self.rows = []
        _ink(s, "Cartão de crédito", (body.x + 6, body.y + 5), INK)
        pygame.draw.line(s, WIN_LO, (body.x + 4, body.y + 19), (body.right - 5, body.y + 19))
        if d["multa"] > 0 and not divida.ativa(w):
            _ink(s, f"Multa da Lei Seis Pés: {moeda.grana(d['multa'])}", (body.x + 8, body.y + 26), RED)
            _ink(s, "Sem juros e sem prazo.", (body.x + 8, body.y + 39), MUTED)
            self._linhas_banco(s, body, body.y + 54)
            self._draw_patrimonio(s, body, body.y + 102)
            return
        if d["paga"]:
            _ink(s, "Fatura paga. Nada em aberto.", (body.x + 8, body.y + 26), GREEN)
            self._draw_patrimonio(s, body, body.y + 46)
            return
        _ink(s, f"Fatura em atraso: {moeda.grana(d['valor'], centavos=True)}", (body.x + 8, body.y + 26), RED, scale=2)
        _ink(s, f"Amanhã: {moeda.grana(divida.amanha(w), centavos=True)} (juros de 10% ao dia)", (body.x + 8, body.y + 48), MUTED)
        _ink(s, f"Seu dinheiro: {moeda.grana(w.inv.money)}", (body.x + 8, body.y + 60), INK)
        self._linhas_banco(s, body, body.y + 78)

    def _linhas_banco(self, s, body, y0: int) -> None:
        itens = self.items()
        alto = min(22, (body.bottom - 5 - y0) // max(1, len(itens)))                   # cinco linhas também cabem
        for i, it in enumerate(itens):
            row = self._row(s, body, i, alto, y0)
            self.rows.append(row)
            sel = i == self.sel
            fg = C("#ffffff") if sel else INK if it["ok"] else MUTED
            _ink(s, it["label"], (row.x + 8, row.y + 6), fg)
            if not it["ok"]:
                _ink(s, it["why"], (row.right - 6, row.y + 6), C("#ffb0a0") if sel else RED, "topright")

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


def _leaf(s, x: int, y: int, size: int, ang: float, col) -> None:
    """Folha serrilhada de cannabis (5 dedos), desenhada com polígonos."""
    import math
    for k, spread in enumerate((-0.9, -0.45, 0.0, 0.45, 0.9)):
        a = ang + spread
        ln = size * (1.0 - abs(spread) * 0.45)
        tip = (x + math.cos(a) * ln, y - math.sin(a) * ln)
        side = (math.cos(a + 1.57) * size * 0.12, -math.sin(a + 1.57) * size * 0.12)
        mid = (x + math.cos(a) * ln * 0.5, y - math.sin(a) * ln * 0.5)
        pygame.draw.polygon(s, col, [(x, y), (mid[0] + side[0], mid[1] + side[1]), tip,
                                     (mid[0] - side[0], mid[1] - side[1])])


def _video_frame(s, r: pygame.Rect, part: str, t: float) -> None:
    """Quadro do vídeo provisório: o vaso e a planta crescendo conforme a parte do vídeo."""
    pygame.draw.rect(s, C("#2a3a2a"), r)
    pygame.draw.rect(s, C("#3e3020"), (r.x, r.bottom - 18, r.w, 18))
    cx, base = r.centerx, r.bottom - 22
    pot = [(cx - 26, base - 30), (cx + 26, base - 30), (cx + 20, base + 4), (cx - 20, base + 4)]
    pygame.draw.polygon(s, C("#b5562c"), pot)
    pygame.draw.rect(s, C("#3a2616"), (cx - 24, base - 33, 48, 6))
    soil = base - 31
    green, dark = C("#4caf3c"), C("#2e7a26")
    if part == "semente":
        y = soil - 30 + int(min(1.0, t * 1.5) * 26)
        pygame.draw.ellipse(s, C("#7a5a32"), (cx - 4, y, 8, 6))
        return
    grow = {"muda": 0.25 + 0.15 * t, "vega": 0.45 + 0.3 * t, "flor": 0.8, "colher": 0.8}[part]
    h = int(grow * (r.h - 60))
    pygame.draw.line(s, dark, (cx, soil), (cx, soil - h), 3)
    n = max(1, int(grow * 5))
    for i in range(n):
        y = soil - h * (i + 1) // (n + 1)
        size = 10 + int(grow * 14) - i * 2
        _leaf(s, cx - 2, y, size, 2.6, green)
        _leaf(s, cx + 2, y, size, 0.55, green)
    _leaf(s, cx, soil - h, 8 + int(grow * 6), 1.57, green)
    if part in ("flor", "colher"):
        for i in range(n):
            y = soil - h * (i + 1) // (n + 1) - 4
            pygame.draw.circle(s, C("#d8e8c8"), (cx, y), 5)
            pygame.draw.circle(s, C("#e09040"), (cx + 2, y - 2), 1)
        pygame.draw.circle(s, C("#e8f0d8"), (cx, soil - h - 4), 7)
    if part == "colher":
        bx = r.right - 50
        pygame.draw.rect(s, C("#e8e8f0"), (bx, base - 20, 22, 26))
        pygame.draw.rect(s, C("#4caf3c"), (bx + 6, base - 10, 10, 10))
        pygame.draw.line(s, C("#c0c0c8"), (bx - 30 + int(t * 20), base - 50), (bx - 10 + int(t * 20), base - 30), 2)
