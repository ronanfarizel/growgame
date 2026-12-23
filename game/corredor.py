"""O corredor do prédio, visto de lado: o caminho a pé até a porta da Dona Marta (pedido do Ronan).

A/D ou setas andam, E usa o que está perto (a porta dela, o quadro de avisos, a própria porta), Q volta para casa.
O relógio do jogo fica parado aqui. Arte: cenas/corredor.png (640x360); sem ela, um corredor simples por código.
"""
from __future__ import annotations

import math
import random

import pygame

from game import roteiro, sons, ui
from game.config import ASSETS, INTERNAL_H, INTERNAL_W
from game.scenes import Scene

CASA, AVISOS, MARTA = 118, 390, 522           # centros em pixels do HUD (640 de largura)
PERTO, VEL, CHAO = 46, 150, 318
LIMITE = (40, INTERNAL_W - 40)
RECADOS = ["\"É PROIBIDO correr, cantar e existir depois das 22h. Ass: Síndico.\"",
           "\"Sumiu uma chinela no segundo andar. Só a esquerda.\"",
           "\"Reunião de condomínio: presença obrigatória, opinião não.\"",
           "\"Quem está recebendo TANTA encomenda? Ass: Síndico.\"",
           "\"ALUGA-SE apartamento. Vago a partir de SÁBADO. Ass: Síndico.\"",
           "\"Vendo bicicleta. Quase não tem ferrugem. Quase.\""]


MARTA_LA_DENTRO = ["Dona Marta: \"Tô na novela, Ronnie! Depois!\"",
                   "(Miado. Outro miado. Ninguém humano.)",
                   "Dona Marta: \"Se for o síndico, eu morri!\""]


VAO = (473, 101)                              # onde entra cenas/porta_marta_*.png no corredor (tools/porta_marta.py)
FRESTA, ABERTA, FECHA = 0.25, 0.45, 0.2       # segundos: abre um palmo, abre toda, e na volta passa pela fresta


def _porta() -> list[pygame.Surface]:
    ps = [ASSETS / "png" / "cenas" / f"porta_marta_{n}.png" for n in range(4)]
    return [pygame.transform.scale_by(pygame.image.load(str(p)).convert(), 2) for p in ps] if all(p.exists() for p in ps) else []


def _sombra(w: int, h: int) -> pygame.Surface:
    """Sombra nos pés, já no tamanho do corredor: três elipses, mais escura no meio."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for k, a in ((1.0, 46), (0.84, 84), (0.64, 122)):
        r = pygame.Rect(0, 0, round(w * k), round(h * k))
        r.center = (w // 2, h // 2)
        pygame.draw.ellipse(s, (18, 10, 14, a), r)
    return s


def fundo() -> pygame.Surface:
    p = ASSETS / "png" / "cenas" / "corredor.png"
    if p.exists():
        return pygame.transform.scale(pygame.image.load(str(p)).convert(), (INTERNAL_W * 2, INTERNAL_H * 2))
    s = pygame.Surface((INTERNAL_W, INTERNAL_H))
    s.fill((92, 108, 98))
    for x in range(0, INTERNAL_W, 32):
        pygame.draw.line(s, (84, 99, 90), (x, 0), (x, 280))
    pygame.draw.rect(s, (92, 58, 34), (0, 270, INTERNAL_W, 10))
    for i, x in enumerate(range(0, INTERNAL_W, 40)):
        for j in range(2):
            pygame.draw.rect(s, ((128, 104, 84), (112, 90, 74))[(i + j) % 2], (x, 280 + j * 40, 40, 40))
    for x in (CASA, MARTA):
        pygame.draw.rect(s, (58, 36, 22), (x - 40, 126, 80, 154))
        pygame.draw.rect(s, (132, 84, 48), (x - 35, 131, 70, 149))
        pygame.draw.circle(s, (214, 178, 92), (x + 25, 210), 3)
    pygame.draw.rect(s, (110, 74, 42), (AVISOS - 44, 140, 88, 60))
    pygame.draw.rect(s, (182, 146, 98), (AVISOS - 40, 144, 80, 52))
    for i in range(5):
        pygame.draw.rect(s, (232, 226, 208), (AVISOS - 35 + i % 3 * 25, 149 + i // 3 * 23, 18, 18))
    return pygame.transform.scale(s, (INTERNAL_W * 2, INTERNAL_H * 2))


class CorredorScene(Scene):
    vel, ajuda = VEL, "A/D andar · Q voltar"

    def __init__(self, game, gs) -> None:
        super().__init__(game)
        self.gs, self.world = gs, gs.world
        self.bg = fundo()
        self.sombra = _sombra(124, 28)
        self.folhas = _porta()                    # sem a arte, a porta fica fechada e a conversa abre na hora
        self.porta: list | None = None            # [fase, segundos, a conversa]: fresta > aberta > conversa > fechando
        self.x, self.lado = float(CASA), "l"
        self.held: set[str] = set()
        self.t = self.passo = 0.0
        self.fala, self.fala_t = "", 0.0
        self.recado = random.Random(self.world.clock.day).randrange(len(RECADOS))
        self.saindo = False                       # a conversa abriu: ao terminar, volta para o quarto

    TECLAS = {pygame.K_a: "o", pygame.K_LEFT: "o", pygame.K_d: "l", pygame.K_RIGHT: "l"}

    def perto(self) -> str | None:
        for nome, x in (("marta", MARTA), ("avisos", AVISOS), ("casa", CASA)):
            if abs(self.x - x) <= PERTO:
                return nome
        return None

    def handle(self, ev) -> None:
        if self.porta or self.saindo:             # a porta está abrindo ou fechando: tecla nenhuma vale
            return
        if ev.type == pygame.KEYDOWN:
            if ev.key in self.TECLAS:
                self.held.add(self.TECLAS[ev.key])
            elif ev.key in (pygame.K_q, pygame.K_ESCAPE):
                self.voltar()
            elif ev.key == pygame.K_e:
                self.usar()
        elif ev.type == pygame.KEYUP and ev.key in self.TECLAS:
            self.held.discard(self.TECLAS[ev.key])

    def usar(self) -> None:
        if self.porta or self.saindo:
            return
        onde = self.perto()
        if onde == "casa":
            self.voltar()
        elif onde == "avisos":
            self.fala, self.fala_t = RECADOS[self.recado], 5.0
            self.recado = (self.recado + 1) % len(RECADOS)
        elif onde == "marta":
            self.held.clear()
            if not roteiro.falar_marta(self.world):
                self.fala, self.fala_t = self.sem_oleo(), 4.0
                return
            from game import encounters
            enc = encounters.build(self.world, self.world.pending_encounter)
            self.world.pending_encounter = None
            self.atende(enc)

    LADO = MARTA - 72                             # onde ele espera enquanto ela abre: do lado, sem tapar o vão
    so_fresta = False                             # nos gatos ela não aparece no vão: a gata da cabeça dela está com ele

    def atende(self, enc) -> None:
        """Ela abre a porta e a conversa começa. Uma vez só, por mais que se aperte E."""
        self.held.clear()
        self.passo = 0.0
        if self.folhas:
            self.porta = ["fresta", 0.0, enc]
            sons.play("trinco")
        else:
            sons.play("porta")
            self._conversa(enc)

    def _conversa(self, enc) -> None:
        self.saindo = True
        self.gs._open_dialog(enc)

    def _porta_step(self, dt: float) -> None:
        self.porta[1] += dt
        fase, t, enc = self.porta
        if fase in ("fresta", "aberta") and not self.so_fresta:
            falta = self.LADO - self.x
            resta = FRESTA + ABERTA - 0.1 - t - (FRESTA if fase == "aberta" else 0.0)
            if abs(falta) > 1 and resta > 0:
                self.lado = "l" if falta > 0 else "o"
                self.x += max(-abs(falta), min(abs(falta), falta / resta * dt))
                self.passo += dt
            else:
                self.lado, self.passo = "l", 0.0
        if fase == "fresta" and t >= FRESTA:
            if self.so_fresta:
                self.porta = ["conversa", 0.0, None]
                self._conversa(enc)
            else:
                self.porta = ["aberta", 0.0, enc]
                sons.play("porta")
        elif fase == "aberta" and t >= ABERTA:
            self.porta = ["conversa", 0.0, None]
            self._conversa(enc)
        elif fase == "conversa":                  # voltou a rodar: a conversa acabou
            self.porta = ["fechando", 0.0, None]
        elif fase == "fechando" and t >= FECHA:
            self.porta = None
            self._acabou()

    def vao(self) -> pygame.Surface | None:
        """O que aparece no batente agora (None: a porta fechada do fundo)."""
        if not self.porta:
            return None
        n = {"aberta": 2, "conversa": 3}.get(self.porta[0], 1)
        return self.folhas[0 if self.so_fresta else n]

    def _acabou(self) -> None:
        roteiro.check(self.world)
        self.voltar()

    def sem_oleo(self) -> str:
        """Bateu sem o óleo (ou antes de o último acabar): ela responde sem abrir."""
        if self.world.inv.oleo:
            return "Dona Marta: \"Ainda tenho do outro, meu filho! Guarda esse pra mim.\""
        h = self.world.clock.hour
        if h >= 21 or h < 7:
            return "(Só ronco. Dela ou dos gatos, não dá pra saber.)"
        self.bateu = getattr(self, "bateu", self.world.clock.day) + 1
        return MARTA_LA_DENTRO[self.bateu % len(MARTA_LA_DENTRO)]

    def voltar(self) -> None:
        self.held.clear()
        sons.play("trinco")
        self.game.pop()

    def boneco(self) -> pygame.Surface:
        sp = self.gs.sprites
        img = sp.player.get((self.lado, int(self.passo * 8) % 4)) if self.passo else None
        return img or sp.idle(self.lado, self.t)

    def rotulo(self) -> str | None:
        return {"casa": "Voltar pra casa", "avisos": "Ler os avisos", "marta": "Bater na porta da Dona Marta"}.get(self.perto())

    def update(self, dt: float) -> None:
        if self.porta:
            self.t += dt
            self._porta_step(dt)
            return
        if self.saindo:                           # só volta a rodar quando a conversa acaba
            self._acabou()
            return
        self.t += dt
        self.fala_t -= dt
        vai = ("l" in self.held) - ("o" in self.held)
        if vai:
            self.lado = "l" if vai > 0 else "o"
            self.x = max(LIMITE[0], min(LIMITE[1], self.x + vai * self.vel * dt))
            self.passo += dt
        else:
            self.passo = 0.0

    def draw(self, surf, hud) -> None:
        surf.blit(self.bg, (0, 0))
        vao = self.vao()
        if vao is not None:
            surf.blit(vao, (VAO[0] * 2, VAO[1] * 2))
        img = pygame.transform.scale_by(self.boneco(), 3)
        px, py = round(self.x * 2), CHAO * 2
        pes = img.get_bounding_rect()
        surf.blit(self.sombra, self.sombra.get_rect(center=(px - img.get_width() // 2 + pes.centerx, py + 1)))
        surf.blit(img, img.get_rect(midbottom=(px, py + 4)))
        rotulo = None if self.porta or self.saindo else self.rotulo()
        if rotulo:
            y = CHAO - img.get_height() // 2 - 6 + round(math.sin(self.t * 3))
            meio = ui.largura_negrito(rotulo) // 2 + 14
            ui.draw_prompt(hud, rotulo, max(meio, min(INTERNAL_W - meio, round(self.x))), y)
        if self.fala_t > 0:
            ui.negrito(hud, self.fala, (INTERNAL_W // 2, 60), anchor="midtop")
        ui.text(hud, self.ajuda, (12, INTERNAL_H - 19), ui.CREAM)


class CorredorGatos(CorredorScene):
    """Levando os três gatos no colo até a Dona Marta (Ronan, 22/12). No meio do caminho o Fiapo pula e senta embaixo do
    quadro de avisos: tem que pegar de novo. É o mesmo boneco do jogo com os gatos por cima (game/colo.py)."""
    vel, ajuda = 95, "A/D andar"
    so_fresta = True
    PULA, SENTA, PULO = 262, AVISOS + 6, 0.9              # onde ele pula, onde senta e quantos segundos leva

    def __init__(self, game, gs) -> None:
        super().__init__(game, gs)
        from game.colo import Colo
        self.colo = Colo(gs.sprites, gs.gatos_img)
        self.fiapo = "costas"                             # costas > pulando > sentado > de_volta
        self.pulo_t, self.miado = 0.0, 2.2
        self.leu = False
        self.diz("(Três gatos, dois braços. Vai dar certo.)")

    def diz(self, txt: str, seg: float = 3.6) -> None:
        self.fala, self.fala_t = txt, seg

    def alvo(self) -> float:
        """Para onde ele tem que ir agora (o bot usa)."""
        return MARTA if self.fiapo == "de_volta" else self.SENTA if self.fiapo == "sentado" else self.PULA + 12

    def rotulo(self) -> str | None:
        if self.saindo or self.fiapo in ("costas", "pulando"):
            return None
        if self.fiapo == "sentado":
            return "Pegar o Fiapo de novo" if abs(self.x - self.SENTA) <= PERTO else None
        return "Chamar a Dona Marta" if self.perto() == "marta" else None

    def usar(self) -> None:
        if self.porta or self.rotulo() is None:
            return
        sons.play("miau")
        if self.fiapo == "sentado":
            self.fiapo = "de_volta"
            self.diz("(Agora ninguém respira.)")
            return
        from game import encounters
        self.atende(encounters.build(self.world, "gatos_fim"))

    def voltar(self) -> None:
        if self.saindo:                                   # só volta para casa depois de entregar
            super().voltar()
        else:
            self.diz("(Primeiro os gatos.)", 2.0)

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.saindo or self.porta:
            return
        self.miado -= dt
        if self.miado <= 0:
            self.miado = 3.4
            sons.play("miau")
        if self.fiapo == "costas" and self.x >= self.PULA:
            self.fiapo = "pulando"
            sons.play("miau")
            self.diz("(Fiapo, não. Fiapo. Fiapo!)")
        elif self.fiapo == "pulando":
            self.pulo_t += dt
            if self.pulo_t >= self.PULO:
                self.fiapo = "sentado"
        elif self.fiapo == "de_volta" and not self.leu and self.x > AVISOS + 24:
            self.leu = True
            self.diz("\"PROIBIDO gato no corredor. UM gato. Ass: Síndico.\" (Um. Tenho três.)", 4.5)

    def boneco(self) -> pygame.Surface:
        return self.colo.quadro(self.lado, self.passo, self.t, self.fiapo in ("costas", "de_volta"))

    def draw(self, surf, hud) -> None:
        super().draw(surf, hud)
        if self.fiapo not in ("pulando", "sentado"):
            return
        k = min(1.0, self.pulo_t / self.PULO)
        x = self.PULA + (self.SENTA - self.PULA) * k
        y = CHAO - 8 - (1 - k) * 60 - math.sin(k * math.pi) * 34
        img = pygame.transform.scale_by(self.gs.gatos_img["fiapo"], 3)
        if k < 1:
            img = pygame.transform.rotate(img, math.sin(k * math.pi) * 14)
        surf.blit(img, img.get_rect(midbottom=(round(x * 2), round(y * 2))))
