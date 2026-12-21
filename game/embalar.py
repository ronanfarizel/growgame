"""Embalar: 1 bud = 1 g = 1 zip lock. O cliente do DarkChat só compra embalado; o atravessador leva de qualquer jeito.

Lógica em Python puro (pack_one, can_pack); a tela do minigame (arrastar o bud para dentro do saquinho) fica em
EmbalarScene, que importa o pygame só quando abre.
"""
from __future__ import annotations

from game.economy import merge_lot


def loose_lots(inv) -> list[dict]:
    return [h for h in inv.harvest if not h.get("emb") and h["grams"] >= 1]


def can_pack(world) -> tuple[bool, str]:
    inv = world.inv
    if not loose_lots(inv):
        return False, "Nada a granel pra embalar."
    if inv.ziplock <= 0:
        return False, "Sem zip lock. Compre no PC (Agricultura)."
    return True, ""


def pack_one(world) -> str:
    """Põe 1 g (o lote a granel de menor cor primeiro) num zip lock."""
    ok, why = can_pack(world)
    if not ok:
        return why
    inv = world.inv
    lot = min(loose_lots(inv), key=lambda h: (h["stars"], -h["grams"]))
    lot["grams"] = round(lot["grams"] - 1, 1)
    inv.ziplock -= 1
    novo = {k: lot[k] for k in ("genetic", "stars", "ambar", "curado") if k in lot}
    novo.update(grams=1.0, emb=True)
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]
    merge_lot(inv, novo)
    world.stats["embalou_g"] = world.stats.get("embalou_g", 0) + 1
    return f"Embalou 1 g ({inv.packed_grams():.0f} g embalado)"


def pack_all(world) -> int:
    """Embala tudo que der (bot e testes). Devolve quantos saquinhos fechou."""
    n = 0
    while can_pack(world)[0]:
        pack_one(world)
        n += 1
    return n


# ---------------------------------------------------------------- tela do minigame
META = 10                    # décimos de grama por saquinho (1,0 g)
TAMANHOS = (1, 2, 2, 3, 3, 4, 5)   # pedaços do pote, em décimos de grama
POTE_N = 7                   # quantos pedaços aparecem no pote


def novo_pedaco(rnd, pote: list[int]) -> int:
    """Sorteia um pedaço, mas sempre deixa no pote um de 0,1 g e um de 0,2 g (dá para fechar 1,0 g sempre)."""
    if 1 not in pote:
        return 1
    if 2 not in pote:
        return 2
    return rnd.choice(TAMANHOS)


class EmbalarScene:
    """Mesa do PC vista de cima. Um saquinho por vez:
    1) arraste um saquinho vazio da pilha para a balança;
    2) arraste pedaços do pote até a balança marcar 1,0 g (passou? tire um pedaço de volta);
    3) feche o zíper passando o mouse pela boca do saquinho;
    4) jogue o saquinho fechado na caixa.
    E faz um saquinho inteiro de uma vez (atalho, e o bot usa). Esc/Q volta."""
    overlay = False
    POTE = (250, 400)
    PILHA = (250, 625)
    BALANCA = (640, 430)
    SACO = (640, 360)                 # centro do saquinho em cima da balança
    VISOR = (640, 560)
    CAIXA = (1040, 430)

    def __init__(self, game, game_scene) -> None:
        import random
        import pygame
        from game.config import ASSETS
        self.pg = pygame
        self.game, self.gs = game, game_scene
        self.rnd = random.Random()
        self.t = 0.0
        self.pote: list[int] = []
        self.saco: list[int] | None = None       # pedaços dentro do saquinho na balança (None: balança vazia)
        self.fase = "pegar"                       # pegar, encher, fechar, pronto
        self.zip = 0.0                            # quanto do zíper já fechou (0 a 1)
        self.drag = None                          # ("pedaco", tam, de_onde) | ("saco_vazio",) | ("saco_pronto",)
        self.mouse = (0, 0)
        self.mostrado = 0.0                       # o que o visor mostra (assenta no peso de verdade)
        self.mexeu_t = 9.0
        self.inicio, self.tirou = None, False
        self.na_caixa = 0
        self.avisos: list[list] = []              # [texto, cor, idade]
        self._encher_pote()
        base = ASSETS / "png" / "embalar"
        insp = ASSETS / "png" / "inspecao"

        def arte(pasta, nome: str, escala: float = 1):
            p = pasta / f"{nome}.png"
            if not p.exists():
                return None
            img = pygame.image.load(str(p)).convert_alpha()
            return pygame.transform.scale_by(img, escala) if escala != 1 else img

        self.fundo = arte(base, "fundo")
        self.img = {n: arte(base, n) for n in ("pote", "pilha", "saco_vazio", "saco_cheio", "saco_fechado",
                                               "balanca", "caixa", "pedaco")}
        self.bud = arte(insp, "bud_mesa")
        self.velho_aberto, self.velho_fechado = arte(insp, "saco_aberto", 4), arte(insp, "saco_fechado", 4)

    @property
    def world(self):
        return self.gs.world

    # ---------- estado
    def _encher_pote(self) -> None:
        if not loose_lots(self.world.inv):
            self.pote = []
            return
        while len(self.pote) < POTE_N:
            self.pote.append(novo_pedaco(self.rnd, self.pote))

    def peso(self) -> int:
        return sum(self.saco or [])

    def _aviso(self, txt: str, cor=None) -> None:
        from game import ui
        self.avisos.append([txt, cor or ui.CREAM, 0.0])

    def _fase_pelo_peso(self) -> None:
        if self.saco is None:
            self.fase = "pegar"
        elif self.fase != "pronto":
            self.fase = "fechar" if self.peso() == META else "encher"
            if self.fase == "encher":
                self.zip = 0.0

    def _pack(self) -> bool:
        """Fecha a venda de 1 g (a regra é a do pack_one). Devolve se embalou."""
        from game import roteiro, sons
        msg = pack_one(self.world)
        ok = msg.startswith("Embalou")
        if ok:
            sons.play("colher")
            self.na_caixa += 1
        self.gs.say(msg)
        roteiro.check(self.world)
        self._encher_pote()
        return ok

    def _jogou_na_caixa(self) -> None:
        from game import ui
        if not self._pack():
            return
        tempo = self.t - (self.inicio or self.t)
        st = self.world.stats
        recorde = st.get("embalar_recorde")
        if not self.tirou:
            self._aviso("Perfeito! Na primeira.", ui.GOLD)
        if recorde is None or tempo < recorde:
            st["embalar_recorde"] = round(tempo, 1)
            if recorde is not None:
                self._aviso(f"Recorde: {tempo:.1f} s", ui.GOLD)
        self.saco, self.fase, self.zip, self.inicio, self.tirou = None, "pegar", 0.0, None, False

    # ---------- acertos do mouse
    def _pote_pos(self, i: int) -> tuple[int, int]:
        px, py = self.POTE
        ang = [(-70, -60), (0, -78), (70, -60), (-80, 10), (0, -5), (80, 10), (0, 70)][i % POTE_N]
        return px + ang[0], py + ang[1]

    def _raio(self, tam: int) -> int:
        return 16 + tam * 5

    def _saco_pos(self, i: int) -> tuple[int, int]:
        sx, sy = self.SACO
        return sx - 40 + (i % 3) * 40, sy + 40 - (i // 3) * 26

    def _perto(self, a, b, r) -> bool:
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 <= r * r

    def _saco_rect(self):
        r = self.pg.Rect(0, 0, 210, 230)
        r.center = self.SACO
        return r

    def _boca(self) -> tuple[int, int, int]:
        r = self._saco_rect()
        return r.left + 18, r.right - 18, r.top + 26

    # ---------- entrada
    def handle(self, ev) -> None:
        pg = self.pg
        if ev.type == pg.KEYDOWN:
            if ev.key in (pg.K_ESCAPE, pg.K_q):
                self.game.pop()
            elif ev.key in (pg.K_e, pg.K_SPACE, pg.K_RETURN):
                if can_pack(self.world)[0]:
                    self.saco, self.fase, self.zip, self.inicio = None, "pegar", 0.0, None
                    self._pack()
                else:
                    self.game.pop()
        elif ev.type == pg.MOUSEBUTTONDOWN and ev.button == 1:
            self.mouse = self.game.to_world(ev.pos)
            self._pegar(self.mouse)
        elif ev.type == pg.MOUSEMOTION:
            self.mouse = self.game.to_world(ev.pos)
            if self.drag and self.drag[0] == "zip":
                a, b, _y = self._boca()
                self.zip = max(self.zip, min(1.0, (self.mouse[0] - a) / (b - a)))
                if self.zip >= 1.0:
                    from game import sons
                    self.drag, self.fase = None, "pronto"
                    sons.play("zip")
        elif ev.type == pg.MOUSEBUTTONUP and ev.button == 1 and self.drag:
            self.mouse = self.game.to_world(ev.pos)
            self._soltar(self.mouse)

    def _pegar(self, m) -> None:
        from game import sons
        ok, why = can_pack(self.world)
        if self.fase == "fechar":
            a, b, y = self._boca()
            if a - 30 <= m[0] <= a + 60 and abs(m[1] - y) < 40:
                self.drag = ("zip",)
                return
        if self.fase == "pronto" and self._saco_rect().collidepoint(m):
            self.drag = ("saco_pronto",)
            return
        if self.saco is not None and self.fase in ("encher", "fechar"):
            for i, tam in reversed(list(enumerate(self.saco))):
                if self._perto(m, self._saco_pos(i), self._raio(tam) - 4):
                    self.saco.pop(i)
                    self.tirou = True
                    self.drag = ("pedaco", tam, "saco")
                    self._fase_pelo_peso()
                    self.mexeu_t = 0.0
                    return
        for i, tam in enumerate(self.pote):
            if self._perto(m, self._pote_pos(i), self._raio(tam)):
                self.pote.pop(i)
                self._encher_pote()                     # o pote repõe na hora
                self.drag = ("pedaco", tam, "pote")
                sons.play("pedaco")
                return
        if self._perto(m, self.PILHA, 90):
            if not ok:
                self._aviso(why)
            elif self.saco is None:
                self.drag = ("saco_vazio",)
            else:
                self._aviso("Já tem um saquinho na balança.")

    def _soltar(self, m) -> None:
        from game import sons, ui
        d, self.drag = self.drag, None
        kind = d[0]
        if kind == "zip":
            return
        if kind == "saco_vazio":
            if self._perto(m, self.BALANCA, 170):
                self.saco, self.fase, self.inicio, self.tirou = [], "encher", self.t, False
                self.mexeu_t = 0.0
                sons.play("bip")
            return
        if kind == "saco_pronto":
            if self._perto(m, self.CAIXA, 160):
                self._jogou_na_caixa()
            return
        tam = d[1]
        if self.saco is not None and self.fase in ("encher", "fechar") and self._saco_rect().collidepoint(m):
            self.saco.append(tam)
            self.mexeu_t = 0.0
            sons.play("pedaco")
            self._fase_pelo_peso()
            if self.peso() > META:
                sons.play("bip_erro")
                self._aviso("Passou de 1,0 g: tire um pedaço", ui.C("#ff9a7a"))
            elif self.peso() == META:
                sons.play("bip")
        else:
            if len(self.pote) < POTE_N:         # volta pro pote (cheio: some no meio dos outros)
                self.pote.append(tam)

    def update(self, dt: float) -> None:
        self.t += dt
        self.mexeu_t += dt
        alvo = self.peso() / 10
        if self.mexeu_t < 0.35:                 # a balança "procura" o peso antes de assentar
            self.mostrado = alvo + self.rnd.choice((-0.1, 0.0, 0.1)) * (1 - self.mexeu_t / 0.35)
        else:
            self.mostrado = alvo
        for a in self.avisos:
            a[2] += dt
        self.avisos = [a for a in self.avisos if a[2] < 1.8]

    # ---------- desenho (arte do Gemini se existir; senão, desenho por código)
    def _desenha_fundo(self, surf) -> None:
        pg = self.pg
        if self.fundo is not None:
            surf.blit(pg.transform.scale(self.fundo, surf.get_size()), (0, 0))
            return
        surf.fill((176, 128, 82))
        for y in range(0, surf.get_height(), 90):           # tábuas do tampo
            pg.draw.line(surf, (150, 104, 64), (0, y), (surf.get_width(), y), 3)
            for x in range((y * 7) % 260, surf.get_width(), 260):
                pg.draw.line(surf, (160, 112, 70), (x, y + 20), (x + 120, y + 26), 2)
        pg.draw.rect(surf, (214, 204, 176), (330, -30, 620, 110), border_radius=10)   # teclado bege cortado
        for i in range(12):
            pg.draw.rect(surf, (190, 180, 150), (350 + i * 49, 10, 40, 30), border_radius=4)

    def _desenha_pedaco(self, surf, tam: int, pos) -> None:
        pg = self.pg
        r = self._raio(tam)
        img = self.img["pedaco"] or self.bud
        if img is not None:
            k = 2 * r / max(img.get_width(), img.get_height())
            im = pg.transform.scale_by(img, k)
            surf.blit(im, im.get_rect(center=pos))
        else:
            pg.draw.circle(surf, (110, 170, 70), pos, r)

    def _desenha_saco(self, surf, fechado: bool, centro, pecas: list[int] | None = None, zip_k: float = 0.0):
        pg = self.pg
        r = self._saco_rect()
        r.center = centro
        img = self.img["saco_fechado" if fechado else "saco_vazio"] or (self.velho_fechado if fechado
                                                                        else self.velho_aberto)
        if img is not None:
            im = pg.transform.scale(img, r.size)
            surf.blit(im, r)
        else:
            pg.draw.rect(surf, (226, 232, 240), r, border_radius=10)
        for i, tam in enumerate(pecas or []):
            dx, dy = self._saco_pos(i)
            self._desenha_pedaco(surf, tam, (dx - self.SACO[0] + centro[0], dy - self.SACO[1] + centro[1]))
        if not fechado:                                     # o zíper: vermelho onde já fechou
            a, b, y = r.left + 18, r.right - 18, r.top + 26
            pg.draw.line(surf, (120, 40, 40), (a, y), (b, y), 6)
            if zip_k > 0:
                pg.draw.line(surf, (225, 60, 60), (a, y), (a + int((b - a) * zip_k), y), 8)

    def draw(self, surf, hud) -> None:
        from game import ui
        from game.config import INTERNAL_W, INTERNAL_H
        pg = self.pg
        self._desenha_fundo(surf)
        # pote
        if self.img["pote"] is not None:
            surf.blit(self.img["pote"], self.img["pote"].get_rect(center=self.POTE))
        else:
            pg.draw.circle(surf, (200, 225, 230), self.POTE, 140)
            pg.draw.circle(surf, (150, 180, 190), self.POTE, 140, 6)
        for i, tam in enumerate(self.pote):
            self._desenha_pedaco(surf, tam, self._pote_pos(i))
        # pilha de saquinhos
        n = self.world.inv.ziplock
        if self.img["pilha"] is not None and n > 0:
            surf.blit(self.img["pilha"], self.img["pilha"].get_rect(center=self.PILHA))
        else:
            for k in range(min(n, 5)):
                rr = pg.Rect(0, 0, 120, 70)
                rr.center = (self.PILHA[0] + k * 3, self.PILHA[1] - k * 6)
                pg.draw.rect(surf, (226, 232, 240), rr, border_radius=6)
                pg.draw.line(surf, (200, 60, 60), (rr.left + 8, rr.top + 10), (rr.right - 8, rr.top + 10), 4)
        # balança
        if self.img["balanca"] is not None:
            surf.blit(self.img["balanca"], self.img["balanca"].get_rect(center=self.BALANCA))
        else:
            rb = pg.Rect(0, 0, 300, 360)
            rb.center = self.BALANCA
            pg.draw.rect(surf, (178, 184, 190), rb, border_radius=18)
            pg.draw.rect(surf, (120, 126, 132), rb, 6, border_radius=18)
            pg.draw.rect(surf, (150, 156, 162), rb.inflate(-40, -120).move(0, -40), border_radius=10)
        visor = pg.Rect(0, 0, 200, 60)
        visor.center = self.VISOR
        cor = (150, 172, 140) if self.peso() <= META else (200, 120, 110)
        if self.img["balanca"] is None:
            pg.draw.rect(surf, cor, visor, border_radius=6)
        # caixa
        if self.img["caixa"] is not None:
            surf.blit(self.img["caixa"], self.img["caixa"].get_rect(center=self.CAIXA))
        else:
            rc = pg.Rect(0, 0, 300, 260)
            rc.center = self.CAIXA
            pg.draw.rect(surf, (196, 150, 96), rc, border_radius=6)
            pg.draw.rect(surf, (150, 108, 64), rc.inflate(-30, -30), border_radius=4)
        for k in range(min(self.na_caixa, 8)):
            mini = self.img["saco_fechado"] or self.velho_fechado
            if mini is not None:
                im = pg.transform.scale_by(mini, 0.35 * 210 / max(1, mini.get_width()))
                surf.blit(im, im.get_rect(center=(self.CAIXA[0] - 80 + (k % 4) * 52, self.CAIXA[1] - 30 + (k // 4) * 60)))
        # saquinho na balança
        arrastando_saco = self.drag is not None and self.drag[0] in ("saco_vazio", "saco_pronto")
        if self.saco is not None and not (self.drag and self.drag[0] == "saco_pronto"):
            self._desenha_saco(surf, self.fase == "pronto", self.SACO, self.saco,
                               1.0 if self.fase == "pronto" else self.zip)
        if arrastando_saco:
            self._desenha_saco(surf, self.drag[0] == "saco_pronto", self.mouse,
                               self.saco if self.drag[0] == "saco_pronto" else [])
        if self.drag and self.drag[0] == "pedaco":
            self._desenha_pedaco(surf, self.drag[1], self.mouse)
        # HUD: visor, placa, dica, avisos
        vx, vy = self.VISOR[0] // 2, self.VISOR[1] // 2
        txt = "-.-" if self.saco is None else f"{max(0.0, self.mostrado):.1f} g".replace(".", ",")
        ui.text(hud, txt, (vx, vy - 8), (40, 52, 40) if self.peso() <= META else (120, 20, 20), scale=2,
                anchor="midtop")
        inv = self.world.inv
        r = pg.Rect(10, 10, 300, 52)
        hud.blit(ui.frame("placa", r.w, r.h), r)
        ui.text(hud, "Embalar: 1,0 g por zip lock", (r.x + 12, r.y + 8), ui.CREAM)
        ui.text(hud, f"a granel {inv.loose_grams():.0f} g · embalado {inv.packed_grams():.0f} g · "
                     f"zip lock {inv.ziplock}", (r.x + 12, r.y + 26), ui.GOLD)
        rec = self.world.stats.get("embalar_recorde")
        if self.inicio is not None or rec is not None:
            r2 = pg.Rect(INTERNAL_W - 170, 10, 160, 52)
            hud.blit(ui.frame("placa", r2.w, r2.h), r2)
            agora = self.t - self.inicio if self.inicio is not None else 0.0
            ui.text(hud, f"tempo {agora:.1f} s".replace(".", ","), (r2.x + 12, r2.y + 8), ui.CREAM)
            ui.text(hud, f"recorde {rec:.1f} s".replace(".", ",") if rec is not None else "recorde --",
                    (r2.x + 12, r2.y + 26), ui.GOLD)
        ok, why = can_pack(self.world)
        dica = {"pegar": "Arraste um saquinho da pilha pra balança",
                "encher": "Arraste pedaços do pote até dar 1,0 g",
                "fechar": "1,0 g! Passe o mouse pelo zíper pra fechar",
                "pronto": "Jogue o saquinho na caixa"}[self.fase]
        if self.peso() > META:
            dica = "Passou! Puxe um pedaço de volta pro pote"
        if not ok and self.saco is None:
            dica = f"{why}"
        ui.text(hud, dica + "  ·  E faz um inteiro · Esc volta", (INTERNAL_W // 2, INTERNAL_H - 22), ui.CREAM,
                anchor="midtop")
        for i, (t, cor, idade) in enumerate(self.avisos):
            ui.text(hud, t, (INTERNAL_W // 2, 120 - i * 14 - int(idade * 10)), cor, anchor="midbottom",
                    alpha=max(0, int(255 * min(1.0, (1.8 - idade) / 0.5))))
