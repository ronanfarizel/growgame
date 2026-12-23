"""Embalar: 1 bud = 1 g = 1 zip lock. O cliente do DarkChat só compra embalado; o atravessador leva de qualquer jeito.

Lógica em Python puro (pack_one, can_pack); a tela do minigame (arrastar o bud para dentro do saquinho) fica em
EmbalarScene, que importa o pygame só quando abre.
"""
from __future__ import annotations

from game.economy import merge_lot


def loose_lots(inv) -> list[dict]:
    """O que dá para embalar: a granel e fora do varal."""
    from game import cure
    return [h for h in inv.harvest if not h.get("emb") and h["grams"] >= 1 and not (inv.varal and cure.curing(h))]


def can_pack(world) -> tuple[bool, str]:
    inv = world.inv
    if not loose_lots(inv):
        from game import cure
        return False, "A flor tá no varal. Embale quando ela subir de estrela." if cure.no_varal(inv) else "Nada a granel pra embalar."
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


MAO_BOA, LOTE = 20, 5        # depois de 20 saquinhos ele pegou a mão: o E fecha 5 de uma vez


def lote(world) -> int:
    """Quantos saquinhos o E fecha agora."""
    return LOTE if world.stats.get("embalou_g", 0) >= MAO_BOA else 1


def pack_all(world) -> int:
    """Embala tudo que der (bot e testes). Devolve quantos saquinhos fechou."""
    n = 0
    while can_pack(world)[0]:
        pack_one(world)
        n += 1
    return n


# ---------------------------------------------------------------- tela do minigame
POTE_N = 7                   # quantos buds aparecem no pote (1 bud = 1 g)


def fecho_azul(img) -> None:
    """O fecho vermelho da arte vira o azul do zip lock da barra (vermelho é o pacote de semente). O bud, embaixo, fica como está."""
    for y in range(round(img.get_height() * 0.36)):
        for x in range(img.get_width()):
            c = img.get_at((x, y))
            menor = min(c.g, c.b)
            if c.a and c.r > menor + 14 and c.r > c.g + 10:
                img.set_at((x, y), (menor, (c.r + menor) // 2, c.r, c.a))


class EmbalarScene:
    """Mesa do PC vista de cima. Um saquinho por vez, 1 bud = 1 g = 1 zip lock:
    1) arraste um saquinho vazio da pilha para a balança;
    2) arraste um bud do pote para dentro dele (a balança marca 1,0 g);
    3) feche o zíper passando o mouse pela boca do saquinho;
    4) jogue o saquinho fechado na caixa.
    E faz um saquinho inteiro de uma vez (atalho, e o bot usa). Esc/Q volta."""
    overlay = False
    POTE = (230, 330)
    PILHA = (230, 586)
    BALANCA = (640, 470)
    SACO = (640, 360)                 # centro do saquinho em cima do prato (a arte da balança acerta, abaixo)
    VISOR = (640, 560)
    AUTO = (0.12, 0.25, 0.32, 0.45)   # o E em 4 tempos: saquinho na balança, bud dentro, zíper, caixa
    NA_CAIXA = ((112, 92), (186, 90), (148, 84), (100, 112), (194, 114), (148, 126))    # onde cada saquinho pousa
    GIRO = (9, -8, 3, -6, 7, -2)
    LCD = (0.367, 0.646)              # onde fica o visor na arte da balança (fração da largura e da altura)
    PRATO = (0.60, 0.30)              # onde o saquinho pousa (fração; y é a base do saquinho)
    CAIXA = (1040, 460)
    BUD_R = 40

    def __init__(self, game, game_scene) -> None:
        import pygame
        from game.config import ASSETS
        self.pg = pygame
        self.game, self.gs = game, game_scene
        self.t = 0.0
        self.saco: bool | None = None             # None: balança vazia; False: saquinho vazio; True: com o bud
        self.fase = "pegar"                       # pegar, encher, fechar, pronto
        self.zip = 0.0                            # quanto do zíper já fechou (0 a 1)
        self.drag = None                          # "bud" | "saco_vazio" | "saco_pronto" | "zip"
        self.mouse = (0, 0)
        self.mexeu_t = 9.0
        self.inicio = None
        self.na_caixa = 0
        self.total = 0                            # gramas embaladas desde que sentou
        self.voos: list[list] = []                # saquinhos voando até a caixa: [x0, y0, idade, duração, giro]
        self.auto: list | None = None             # o E em andamento, só o desenho: [idade, quantos saquinhos]
        self._mini = None                         # o saquinho em pé dentro da caixa
        self._potes: dict[int, object] = {}       # o pote com menos buds
        self.pulo_t = 9.0                         # o bud acabou de cair no saquinho (pulinho)
        self.seguidos = 0                         # saquinhos seguidos em menos de 4 s
        self.avisos: list[list] = []              # [texto, cor, idade]
        base = ASSETS / "png" / "embalar"
        insp = ASSETS / "png" / "inspecao"

        def arte(pasta, nome: str, escala: float = 1):
            p = pasta / f"{nome}.png"
            if not p.exists():
                return None
            img = pygame.image.load(str(p)).convert_alpha()
            if nome.startswith(("pilha", "saco_")):
                fecho_azul(img)
            return pygame.transform.scale_by(img, escala) if escala != 1 else img

        self.fundo = arte(base, "fundo")
        self.img = {n: arte(base, n) for n in ("pote", "pilha", "saco_vazio", "saco_cheio", "saco_fechado",
                                               "balanca", "caixa", "pote_vazio")}
        self.bud = arte(base, "bud") or arte(insp, "bud_mesa")
        bal, saco = self.img["balanca"], self.img["saco_vazio"]
        if bal is not None:
            w, h = bal.get_size()
            x0, y0 = self.BALANCA[0] - w // 2, self.BALANCA[1] - h // 2
            self.VISOR = (x0 + round(w * self.LCD[0]), y0 + round(h * self.LCD[1]))
            hs = saco.get_height() if saco is not None else 230
            self.SACO = (x0 + round(w * self.PRATO[0]), y0 + round(h * self.PRATO[1]) - hs // 2)
        self.velho_aberto, self.velho_fechado = arte(insp, "saco_aberto", 4), arte(insp, "saco_fechado", 4)

    @property
    def world(self):
        return self.gs.world

    # ---------- estado
    def buds_no_pote(self) -> int:
        """Gramas a granel que ainda estão no pote (o bud que está no saquinho ou na mão não conta)."""
        n = int(sum(h["grams"] for h in loose_lots(self.world.inv)))
        n -= (1 if self.saco else 0) + (1 if self.drag == "bud" else 0)
        return max(0, n)

    def _aviso(self, txt: str, cor=None) -> None:
        from game import ui
        self.avisos.append([txt, cor or ui.CREAM, 0.0])

    def _pack(self, som: str = "colher") -> bool:
        """Fecha 1 g num zip lock (a regra é a do pack_one). Devolve se embalou."""
        from game import roteiro, sons
        msg = pack_one(self.world)
        ok = msg.startswith("Embalou")
        if ok:
            sons.play(som)
            self.na_caixa += 1
            self.total += 1
            msg = f"Embalou {self.total} g ({self.world.inv.packed_grams():.0f} g embalado)"      # um aviso só, com a sentada toda
        self.gs.say(msg)
        roteiro.check(self.world)
        return ok

    def _jogou_na_caixa(self, de=None) -> None:
        from game import ui
        self.saco, self.fase, self.zip = None, "pegar", 0.0
        self.voos.append([*(de or self.SACO), 0.0, self.VOO])
        self.na_caixa -= 1                           # conta quando pousar (o _pack soma 1)
        if not self._pack():
            self.voos.pop()
            self.na_caixa += 1
            return
        tempo = self.t - (self.inicio or self.t)
        self.seguidos = self.seguidos + 1 if tempo < 4.0 else 0
        if self.seguidos >= 3:
            self._aviso(f"{self.seguidos} seguidos!", ui.GOLD)
        self.inicio = None
        st = self.world.stats
        recorde = st.get("embalar_recorde")
        if recorde is None or tempo < recorde:
            st["embalar_recorde"] = round(tempo, 1)
            if recorde is not None:
                self._aviso(f"Recorde: {tempo:.1f} s".replace(".", ","), ui.GOLD)

    def _embala_auto(self) -> None:
        """O E: os gramas contam na hora; o desenho corre atrás, e outro E no meio manda o anterior para a caixa."""
        from game import ui
        self._termina_auto()
        self.saco, self.fase, self.zip, self.inicio, self.drag = None, "pegar", 0.0, None, None
        n = 0
        while n < lote(self.world) and can_pack(self.world)[0] and self._pack("pedaco" if ui.MOVIMENTO else "colher"):
            n += 1
        if ui.MOVIMENTO and n:
            self.na_caixa -= n                       # contam quando pousarem
            self.auto = [0.0, n]

    def _termina_auto(self) -> None:
        pousa = len(self.voos) + (self.auto[1] if self.auto else 0)
        if pousa:
            from game import sons
            self.na_caixa += pousa
            self.voos, self.auto = [], None
            sons.play("mochila")

    def _auto_step(self, dt: float) -> None:
        if self.auto is None:
            return
        from game import sons
        antes, agora = self.auto[0], self.auto[0] + dt
        self.auto[0] = agora
        _pousa, bud, fechado, fim = self.AUTO
        if antes < bud <= agora:
            sons.play("zip")
        if agora >= fechado:
            self.voos += [[self.SACO[0] - 14 * k, self.SACO[1] + 6 * k, 0.0, fim - fechado] for k in range(self.auto[1])]
            self.auto = None

    # ---------- posições
    def _pote_pos(self, i: int) -> tuple[int, int]:
        px, py = self.POTE
        d = [(-70, -60), (0, -78), (70, -60), (-80, 10), (0, -5), (80, 10), (0, 70)][i % POTE_N]
        return px + d[0], py + d[1]

    def _perto(self, a, b, r) -> bool:
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 <= r * r

    def _clica_pote(self, m) -> bool:
        if self.img["pote"] is not None:
            return self.img["pote"].get_rect(center=self.POTE).collidepoint(m)
        return any(self._perto(m, self._pote_pos(i), self.BUD_R) for i in range(min(POTE_N, self.buds_no_pote())))

    def _saco_rect(self, centro=None):
        img = self.img["saco_vazio"]
        r = self.pg.Rect(0, 0, *(img.get_size() if img is not None else (210, 230)))
        r.center = centro or self.SACO
        return r

    def _boca(self) -> tuple[int, int, int]:
        r = self._saco_rect()
        return r.left + 18, r.right - 18, r.top + (40 if self.img["saco_vazio"] is not None else 26)

    # ---------- entrada
    def handle(self, ev) -> None:
        pg = self.pg
        if ev.type == pg.KEYDOWN:
            if ev.key in (pg.K_ESCAPE, pg.K_q):
                self.game.pop()
            elif ev.key in (pg.K_e, pg.K_SPACE, pg.K_RETURN):
                if can_pack(self.world)[0]:
                    self._embala_auto()
                else:
                    self.game.pop()
        elif ev.type == pg.MOUSEBUTTONDOWN and ev.button == 1:
            self.mouse = self.game.to_world(ev.pos)
            if self.auto:
                self._termina_auto()
            self._pegar(self.mouse)
        elif ev.type == pg.MOUSEMOTION:
            self.mouse = self.game.to_world(ev.pos)
            if self.drag == "zip":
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
        if self.fase == "fechar":
            a, b, y = self._boca()
            if a - 30 <= m[0] <= b + 30 and abs(m[1] - y) < 40:   # pegou o zíper: fecha arrastando pra direita
                self.drag = "zip"
                return
            if self._saco_rect().collidepoint(m):            # tira o bud de volta
                self.saco, self.fase, self.drag = False, "encher", "bud"
                return
        if self.fase == "pronto" and self._saco_rect().collidepoint(m):
            self.drag = "saco_pronto"
            return
        if self.buds_no_pote() and self._clica_pote(m):
            self.drag = "bud"
            sons.play("pedaco")
            return
        if self._perto(m, self.PILHA, 90):
            ok, why = can_pack(self.world)
            if not ok:
                self._aviso(why)
            elif self.saco is None:
                self.drag = "saco_vazio"
            else:
                self._aviso("Já tem um saquinho na balança.")

    def _soltar(self, m) -> None:
        from game import sons
        d, self.drag = self.drag, None
        if d == "saco_vazio" and self._perto(m, self.BALANCA, 170):
            self.saco, self.fase, self.inicio, self.mexeu_t = False, "encher", self.t, 0.0
            sons.play("bip")
        elif d == "saco_pronto" and self._perto(m, self.CAIXA, 160):
            self._jogou_na_caixa(m)
        elif d == "bud":
            if self.saco is False and self._saco_rect().collidepoint(m):
                self.saco, self.fase, self.mexeu_t, self.pulo_t = True, "fechar", 0.0, 0.0
                sons.play("pedaco")
                sons.play("bip")
            elif self.saco is False and self._perto(m, self.BALANCA, 170):
                pass                                          # caiu na balança: volta pro pote
            elif self.saco is None and self._perto(m, self.BALANCA, 170):
                self._aviso("Primeiro o saquinho na balança.")

    VOO = 0.35

    def update(self, dt: float) -> None:
        self.t += dt
        self.mexeu_t += dt
        self.pulo_t += dt
        for v in self.voos:
            v[2] += dt
        pousou = sum(1 for v in self.voos if v[2] >= v[3])
        if pousou:
            from game import sons
            self.na_caixa += pousou
            sons.play("mochila")
            self.voos = [v for v in self.voos if v[2] < v[3]]
        self._auto_step(dt)
        for a in self.avisos:
            a[2] += dt
        self.avisos = [a for a in self.avisos if a[2] < 1.8]

    def visor(self) -> str:
        """O que a balança mostra: procura o peso por um instante e assenta (0,0 g vazio, 1,0 g com o bud)."""
        if self.auto:
            return "1,0 g" if self.auto[0] >= self.AUTO[1] - 0.03 else "0,0 g"
        if self.saco is None:
            return "0,0 g"
        alvo = 1.0 if self.saco else 0.0
        if self.mexeu_t < 0.35:
            alvo += (0.1, -0.1, 0.2, 0.0)[int(self.mexeu_t * 20) % 4] * (1 - self.mexeu_t / 0.35)
        return f"{max(0.0, alvo):.1f} g".replace(".", ",")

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

    def _desenha_bud(self, surf, pos, r: int | None = None) -> None:
        pg = self.pg
        r = r or self.BUD_R
        if self.bud is not None:
            im = pg.transform.scale_by(self.bud, 2 * r / max(self.bud.get_size()))
            surf.blit(im, im.get_rect(center=pos))
        else:
            pg.draw.circle(surf, (110, 170, 70), pos, r)

    def _desenha_saco(self, surf, centro, cheio: bool, fechado: bool, zip_k: float = 0.0) -> None:
        pg = self.pg
        r = self._saco_rect(centro)
        nome = "saco_fechado" if fechado else ("saco_cheio" if cheio else "saco_vazio")
        img = self.img[nome]
        if img is not None:
            surf.blit(pg.transform.scale(img, r.size), r)
        else:
            velho = self.velho_fechado if fechado else self.velho_aberto
            if velho is not None:
                surf.blit(pg.transform.scale(velho, r.size), r)
            else:
                pg.draw.rect(surf, (226, 232, 240), r, border_radius=10)
            if cheio and not fechado:
                self._desenha_bud(surf, (r.centerx, r.centery + 25), 40)
        if not fechado:                                     # o zíper: vermelho onde já fechou
            arte = img is not None
            a, b, y = r.left + 18, r.right - 18, r.top + (40 if arte else 26)
            if not arte:
                pg.draw.line(surf, (40, 80, 130), (a, y), (b, y), 6)
            if zip_k > 0:                                   # o puxador correndo pela boca
                x = a + int((b - a) * zip_k)
                pg.draw.line(surf, (40, 96, 170), (a, y), (x, y), 6)
                pg.draw.rect(surf, (60, 60, 70), (x - 7, y - 12, 14, 24), border_radius=3)
                pg.draw.rect(surf, (200, 200, 210), (x - 4, y - 9, 8, 18), border_radius=2)
            elif cheio and self.fase == "fechar" and centro == self.SACO:   # chama: puxe daqui
                k = int(self.t * 3) % 2
                pg.draw.polygon(surf, (255, 230, 120), [(a - 22 + 6 * k, y - 10), (a - 6 + 6 * k, y),
                                                       (a - 22 + 6 * k, y + 10)])

    def _blit(self, surf, nome, centro) -> bool:
        img = self.img[nome]
        if img is None:
            return False
        surf.blit(img, img.get_rect(center=centro))
        return True

    def _pote_com(self, n: int):
        """O pote com n buds: a pilha baixa e em cima fica só o vidro."""
        arte, vazio = self.img["pote"], self.img["pote_vazio"]
        if n >= POTE_N or vazio is None:
            return arte
        if n not in self._potes:
            im = vazio.copy()
            topo = 96 + (POTE_N - n) * 21
            for y in range(topo - 6, im.get_height() if n else 0):
                verde = [x for x in range(im.get_width()) if (c := arte.get_at((x, y))).a > 200 and c.g > c.b + 14]
                for x in range(verde[0], verde[-1] + 1) if verde else ():        # a faixa inteira, com o reflexo do vidro por cima
                    borda = topo + (0, 5, 9, 5, 0, -4, -6, -4)[x // 11 % 8]      # os buds não acabam em linha reta
                    if y >= borda:
                        im.set_at((x, y), (46, 70, 38, 255) if y < borda + 6 else arte.get_at((x, y)))
            self._potes[n] = im
        return self._potes[n]

    def _desenha_na_caixa(self, surf) -> None:
        """Até 6 saquinhos em pé lá dentro, cortados pela aba da frente."""
        pg, mini, caixa = self.pg, self.img["saco_fechado"] or self.velho_fechado, self.img["caixa"]
        if mini is None or self.na_caixa <= 0:
            return
        if self._mini is None:
            self._mini = pg.transform.scale_by(mini, 74 / mini.get_width())
        w, h = caixa.get_size() if caixa is not None else (298, 280)
        dentro = pg.Surface((w, h), pg.SRCALPHA)
        for k in sorted(range(min(self.na_caixa, len(self.NA_CAIXA))), key=lambda k: self.NA_CAIXA[k][1]):
            im = pg.transform.rotate(self._mini, self.GIRO[k])
            dentro.blit(im, im.get_rect(center=self.NA_CAIXA[k]))
        pg.draw.polygon(dentro, (0, 0, 0, 0), [(0, 84), (40, 102), (148, 156), (256, 102), (w, 84), (w, h), (0, h)])
        surf.blit(dentro, dentro.get_rect(center=self.CAIXA))

    def _vaga(self) -> tuple[int, int]:
        """O lugar na caixa do próximo saquinho a pousar."""
        x, y = self.NA_CAIXA[min(self.na_caixa, len(self.NA_CAIXA) - 1)]
        return self.CAIXA[0] - 149 + x, self.CAIXA[1] - 140 + y

    def _desenha_auto(self, surf) -> None:
        t, (pousa, bud, fechado, _fim) = self.auto[0], self.AUTO
        if t < pousa:                                       # o saquinho sai da pilha
            k = 1 - (1 - t / pousa) ** 2
            self._desenha_saco(surf, tuple(round(a + (b - a) * k) for a, b in zip(self.PILHA, self.SACO)), False, False)
            return
        self._desenha_saco(surf, self.SACO, t >= bud, False, max(0.0, min(1.0, (t - bud) / (fechado - bud))))
        if t < bud:                                         # o bud vem do pote e cai lá dentro
            k = (t - pousa) / (bud - pousa)
            x = self.POTE[0] + (self.SACO[0] - self.POTE[0]) * k
            y = self.POTE[1] - 110 + (self.SACO[1] + 135 - self.POTE[1]) * k - 260 * k * (1 - k)
            self._desenha_bud(surf, (round(x), round(y)))

    def draw(self, surf, hud) -> None:
        from game import ui
        from game.config import INTERNAL_W, INTERNAL_H
        pg = self.pg
        self._desenha_fundo(surf)
        if self.img["pote"] is not None:                   # pote da arte: os buds já estão desenhados nele
            pote = self._pote_com(self.buds_no_pote())
            surf.blit(pote, pote.get_rect(center=self.POTE))
        else:
            pg.draw.circle(surf, (200, 225, 230), self.POTE, 140)
            pg.draw.circle(surf, (150, 180, 190), self.POTE, 140, 6)
            for i in range(min(POTE_N, self.buds_no_pote())):
                self._desenha_bud(surf, self._pote_pos(i))
        n = self.world.inv.ziplock - (1 if self.saco is not None or self.drag == "saco_vazio" else 0)
        if n > 0 and not self._blit(surf, "pilha", self.PILHA):
            for k in range(min(n, 5)):
                rr = pg.Rect(0, 0, 120, 70)
                rr.center = (self.PILHA[0] + k * 3, self.PILHA[1] - k * 6)
                pg.draw.rect(surf, (226, 232, 240), rr, border_radius=6)
                pg.draw.line(surf, (60, 130, 210), (rr.left + 8, rr.top + 10), (rr.right - 8, rr.top + 10), 4)
        if not self._blit(surf, "balanca", self.BALANCA):
            rb = pg.Rect(0, 0, 300, 360)
            rb.center = self.BALANCA
            pg.draw.rect(surf, (178, 184, 190), rb, border_radius=18)
            pg.draw.rect(surf, (120, 126, 132), rb, 6, border_radius=18)
            pg.draw.rect(surf, (150, 156, 162), rb.inflate(-40, -120).move(0, -40), border_radius=10)
            visor = pg.Rect(0, 0, 200, 60)
            visor.center = self.VISOR
            pg.draw.rect(surf, (150, 172, 140), visor, border_radius=6)
        if not self._blit(surf, "caixa", self.CAIXA):
            rc = pg.Rect(0, 0, 300, 260)
            rc.center = self.CAIXA
            pg.draw.rect(surf, (196, 150, 96), rc, border_radius=6)
            pg.draw.rect(surf, (150, 108, 64), rc.inflate(-30, -30), border_radius=4)
        self._desenha_na_caixa(surf)
        if self.auto:
            self._desenha_auto(surf)
        if self.saco is not None and self.drag != "saco_pronto":
            pulo = round(10 * max(0.0, 1 - self.pulo_t / 0.25) * (1 if self.pulo_t < 0.12 else -0.5))
            self._desenha_saco(surf, (self.SACO[0], self.SACO[1] - pulo), bool(self.saco), self.fase == "pronto",
                               1.0 if self.fase == "pronto" else self.zip)
        mini = self.img["saco_fechado"] or self.velho_fechado
        alvo = self._vaga()
        for x0, y0, idade, dura in self.voos:            # voando em arco até a caixa, encolhendo
            k = min(1.0, idade / dura)
            x = x0 + (alvo[0] - x0) * k
            y = y0 + (alvo[1] - y0) * k - 90 * 4 * k * (1 - k)
            if mini is not None:
                esc = (1 - k) * 1.0 + k * (74 / max(1, mini.get_width()))
                im = pg.transform.scale_by(mini, esc)
                surf.blit(im, im.get_rect(center=(round(x), round(y))))
        if self.drag == "saco_vazio":
            self._desenha_saco(surf, self.mouse, False, False)
        elif self.drag == "saco_pronto":
            self._desenha_saco(surf, self.mouse, True, True)
        elif self.drag == "bud":
            self._desenha_bud(surf, self.mouse)
        # HUD
        if self.img["pote"] is not None:
            ui.text(hud, f"{self.buds_no_pote()} bud{'s' if self.buds_no_pote() != 1 else ''}",
                    (self.POTE[0] // 2, (self.POTE[1] + 132) // 2), ui.CREAM, anchor="midtop")
        ui.text(hud, self.visor(), (self.VISOR[0] // 2, self.VISOR[1] // 2 - 8), (24, 34, 26), scale=2,
                anchor="midtop", outline=None)
        inv = self.world.inv
        r = pg.Rect(10, 10, 300, 52)
        hud.blit(ui.frame("placa", r.w, r.h), r)
        ui.text(hud, "Embalar: 1 bud = 1 g = 1 zip lock", (r.x + 12, r.y + 8), ui.CREAM)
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
                "encher": "Arraste um bud do pote pro saquinho",
                "fechar": "Passe o mouse pelo zíper pra fechar",
                "pronto": "Jogue o saquinho na caixa"}[self.fase]
        n = min(lote(self.world), int(inv.loose_grams()), inv.ziplock)
        dica += f"  ·  E faz {'um inteiro' if n <= 1 else f'{n} de uma vez'} · Esc volta"
        if not ok and self.saco is None:
            dica = f"{why}  ·  Esc volta"
        ui.text(hud, dica, (INTERNAL_W // 2, INTERNAL_H - 22), ui.CREAM,
                anchor="midtop")
        for i, (t, cor, idade) in enumerate(self.avisos):
            ui.text(hud, t, (INTERNAL_W // 2, 120 - i * 14 - int(idade * 10)), cor, anchor="midbottom",
                    alpha=max(0, int(255 * min(1.0, (1.8 - idade) / 0.5))))
