r"""Bot que joga a demo inteira (dias 0 a 7) sem janela, só seguindo o guia (game/guia.py), que segue o roteiro
(game/roteiro.py) e depois as regras.

Para que serve:
- achar erro: ele passa por tudo (cartões, porta, diálogos, DarkChat com "digitando...", janela, vídeos, Loja,
  cama, inspeções, embalar, atravessador, Vitrine, pedidos, Banco, fim da demo) com o jogo de verdade rodando
  quadro a quadro, desenho incluído;
- provar que o guia leva do começo ao fim sem travar;
- medir a economia: pedidos atendidos, reputação, dinheiro, estoque parado e a fatura do cartão;
- medir os buracos: horas em que o jogador não tem nada para fazer e nada acontece.

Uso (de dentro da pasta do projeto):
    .venv\Scripts\python tools\bot_7dias.py                 1 semente, resumo no terminal
    .venv\Scripts\python tools\bot_7dias.py --sementes 5 --relatorio docs\MAPA_DOS_7_DIAS.md

O bot "teleporta" o Ronnie para perto do alvo (andar não é o que se testa aqui) e aperta as mesmas teclas
de quem joga. No PC ele chama as mesmas funções que os botões do PC chamam.
"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from game import config, contatos, divida, guia, inventario, orders, roteiro  # noqa: E402
from game.config import REACH, DEMO_DAYS  # noqa: E402
from game.economy import buy  # noqa: E402

DT = 1 / 60
WAIT_SPEED = 2                 # índice de SPEEDS (x60) quando só dá para esperar
SEG_ACAO = 6.0                 # segundos de verdade por ação no quarto (andar até lá, trocar o item, o gesto)
SEG_PC = 1.5                   # ação dentro do PC (um E na lista): não tem caminhada, e abrir o PC já conta em PC_S
NO_PC = ("Comprou", "Anunciou", "Pagou", "Recusou", "Combinado", "O Antonio saiu", "DarkChat")
STUCK_TRIES = 25               # o mesmo objetivo de ação tentado tantas vezes sem mudar = travou


def key(k, down=True):
    return pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=k, mod=0, unicode="")


class EventLog(list):
    """world.events que também anota cada mensagem na hora em que aconteceu."""

    def __init__(self, world, sink) -> None:
        super().__init__()
        self.world, self.sink = world, sink

    def __iadd__(self, other):
        for msg in other:
            self.sink(self.world.abs_hour, "evento", msg)
        return super().__iadd__(other)

    def append(self, msg) -> None:
        self.sink(self.world.abs_hour, "evento", msg)
        super().append(msg)


@dataclass
class Resultado:
    seed: int
    cenario: str = "atual"
    horas: dict = field(default_factory=dict)       # hora absoluta -> {"acao": [...], "evento": [...], "obj": id, "texto", "espera"}
    metas: dict = field(default_factory=dict)       # id da meta -> hora absoluta em que cumpriu
    travou: list = field(default_factory=list)      # (hora, objetivo) que o bot não conseguiu cumprir
    erro: str = ""
    fim: dict = field(default_factory=dict)         # resumo do fim da demo
    dinheiro_dia: dict = field(default_factory=dict)
    embalado_dia: dict = field(default_factory=dict)  # gramas embaladas paradas no fim de cada dia
    pedidos: dict = field(default_factory=dict)       # status -> quantos (no fim)
    livre: dict = field(default_factory=dict)         # dia -> patrimônio e progresso (com --dias)
    parado: dict = field(default_factory=dict)        # dia -> segundos estimados com o relógio parado (ler, PC, embalar)
    jeito: str = "guia"
    besteiras: int = 0                                # quantas vezes o bot saiu da linha de propósito
    rep_caiu: list = field(default_factory=list)      # (hora, de, para) cada vez que a reputação caiu
    dinheiro_min: float = 0.0
    divida_dia: dict = field(default_factory=dict)    # dia -> valor da fatura (depois da carta)
    quitou: int | None = None                         # dia em que quitou o cartão
    espera: dict = field(default_factory=dict)        # dia -> segundos reais só esperando (objetivo "ESPERANDO")
    espera_max: dict = field(default_factory=dict)    # dia -> (a maior espera seguida em segundos, o texto dela)
    espera_vazia: dict = field(default_factory=dict)  # dia -> a maior espera seguida sem nem uma opção para fazer
    parado_tipo: dict = field(default_factory=dict)   # dia -> {"conversa"|"cartão"|"pc"|"chat"|"embalar": segundos}
    extras: list = field(default_factory=list)        # (hora, opcional) que o bot fez enquanto esperava

    def aceite(self) -> list[str]:
        """O critério de aceite da economia: lista do que falhou (vazia = passou)."""
        falhas = []
        if self.jeito != "guia":                      # jogando errado de propósito: só não pode travar nem ficar no vermelho
            return ([f"dinheiro negativo ({self.dinheiro_min:.0f})"] if self.dinheiro_min < 0 else []) \
                + ([] if len(self.metas) >= 5 else [f"metas {len(self.metas)}/{len(guia.METAS)}: a história parou"]) \
                + (["travou"] if self.travou else [])
        feitos = self.pedidos.get("entregue", 0)
        total = sum(n for st, n in self.pedidos.items() if st not in ("novo", "aceito", "a_caminho"))
        if total and feitos / total < 0.9:
            falhas.append(f"atendeu {feitos}/{total} pedidos (< 90%)")
        if self.rep_caiu:
            falhas.append(f"a reputação caiu {len(self.rep_caiu)} vez(es)")
        if self.dinheiro_min < 0:
            falhas.append(f"dinheiro negativo ({self.dinheiro_min:.0f})")
        if len(self.metas) < len(guia.METAS):
            falhas.append(f"metas {len(self.metas)}/{len(guia.METAS)}")
        if self.quitou is None:
            falhas.append("não quitou o cartão")
        return falhas

    def note(self, hour: int, kind: str, msg: str) -> None:
        h = self.horas.setdefault(hour, {"acao": [], "evento": [], "obj": "", "texto": "", "espera": True})
        h[kind].append(msg)


# Cenários de balanço: SÓ para simular aqui (nada disso muda o jogo).
def _rico(bot):
    """Teste de cobertura: com muito dinheiro (depois do roteiro) o guia passa por lâmpada, vasos e pedidos."""
    bot.rico = True


CENARIOS = {"atual": None, "rico": _rico}

# Jeitos de jogar: o "guia" segue o objetivo e mede a economia; os outros fazem besteira de propósito, sorteada pela
# semente, para achar o que o caminho certo nunca mostra. (chance de sair da linha a cada decisão)
JEITOS = {"guia": 0.0, "distraido": 0.25, "contra": 0.12, "apressado": 0.10, "curioso": 0.35}


class Bot:
    def __init__(self, seed: int, cenario: str = "atual", janela: bool = False, jeito: str = "guia") -> None:
        import random
        self.jeito, self.sorte = jeito, random.Random(f"{seed}-{jeito}")
        config.DEMO = True
        self.cenario = cenario
        self.rico = False
        from main import Game
        self.g = Game(headless=not janela)       # janela: tools/ver_bot.py
        self.gs = self.g.scenes[0]
        self.w = self.gs.world
        self.w.market.seed = seed
        self.r = Resultado(seed)
        self.w.events = EventLog(self.w, self.r.note)
        draw, self._n = self.g.draw, 0

        def some_draws() -> None:            # desenha 1 quadro a cada 5 (passa por todo o desenho, 5x mais rápido)
            self._n += 1
            if self._n % 5 == 0:
                draw()
        self.g.draw = some_draws
        self.cool = 0
        self.tries: dict[str, int] = {}
        self.last_sig = ""
        self.skip: set[str] = set()
        self.skip_dia = 0
        self.looked: set[int] = set()
        self.pc_job = None
        self.op_visto: set = set()   # (dia, opcional) que ele já viu: faz ou deixa para lá, uma vez
        self.fuca = 0
        self.arruma: bool | None = None      # vai arrumar o quarto? decide na primeira oferta
        self.pc_wait = None          # ("contato", cid) | ("video",): fica no PC até acabar
        if CENARIOS.get(cenario):
            CENARIOS[cenario](self)

    # ---------- utilidades ----------
    def act_note(self, msg: str) -> None:
        self.r.note(self.w.abs_hour, "acao", msg)

    def near(self, c: int, r: int) -> None:
        """Põe o Ronnie num lugar livre ao alcance do tile (c, r)."""
        p, w = self.gs.player, self.w
        best = None
        for dx in (-1, 0, 1, -0.5, 0.5):
            for dy in (-1, 0, 1, -0.5, 0.5):
                x, y = c + 0.5 + dx, r + 0.5 + dy
                if w.bate(x, y):
                    continue
                d = ((x - c - 0.5) ** 2 + (y - r - 0.5) ** 2) ** 0.5
                if d <= REACH - 0.1 and (best is None or d < best[0]):
                    best = (d, x, y)
        if best:
            p.x, p.y = best[1], best[2]
        elif (c, r) == w.planta.mesa:                          # vaso do lado da mesa: usa pela cadeira, como o jogador
            self.near(*w.planta.cadeira)

    def press(self, *keys) -> list:
        return [key(k) for k in keys]

    def dormir_cedo(self) -> bool:
        """Um jogador razoável vai dormir de noite quando não tem nada pra fazer nem nada combinado."""
        w = self.w
        ok, _ = roteiro.pode_dormir(w)
        if not ok or not (roteiro.livre(w) or roteiro.etapa(w) in roteiro.ABERTAS):
            return False
        if any(o.status in ("novo", "aceito", "a_caminho") for o in w.market.orders):
            return False
        if w.atrav.get("chega") is not None or w.pending_encounter:
            return False
        return not any(p.plant and p.plant.harvestable for p in w.pots)

    def vel(self, obj) -> int:
        """O jogador atento segura T quando só dá para esperar; no resto o relógio anda em 1x."""
        novo = any(o.status == "novo" for o in self.w.market.orders)
        return roteiro.acelera(self.w) if (obj.espera or obj.id in self.skip) and not novo else 1

    # ---------- decisões ----------
    def decide(self) -> list:
        gs, w = self.gs, self.w
        obj = guia.atual(w)
        h = self.r.horas.setdefault(w.abs_hour, {"acao": [], "evento": [], "obj": "", "texto": "", "espera": True})
        h["obj"], h["texto"] = obj.id, obj.texto
        h["espera"] = h["espera"] and (obj.espera or obj.id in self.skip)
        h["vel"] = min(h.get("vel", 99), self.vel(obj))           # quanto dura de verdade
        if self.w.clock.dia != self.skip_dia:    # dia novo: tenta de novo o que não deu ontem
            self.skip_dia = self.w.clock.dia
            self.skip.clear()
        from game import quarto
        if quarto.na_mao(w):                                         # foi pegar a bagunça: leva até a lixeira ou a cama
            return self.arrumar(quarto.destino(w), "guardou a bagunça")
        if obj.id in ("despensa", "mochila"):
            inventario.abrir_espaco(w, obj.itens[0], obj.id)
            self.act_note(f"pegou na {obj.id}")
            return []
        if obj.id == "encher":
            return self.arrumar(obj.alvo[1:], "encheu o regador")
        if obj.espera or obj.id in self.skip:
            feito = self.fazer_opcional()
            if feito is not None:
                return feito
            if self.dormir_cedo():
                return self.cama("dormiu")
            gs.speed_i = WAIT_SPEED
            if obj.id == "tricomas" and isinstance(obj.alvo, tuple):          # dá uma olhada na lupa, 1 vez por planta
                pot = w.pots[obj.alvo[1]]
                if id(pot.plant) not in self.looked:
                    self.looked.add(id(pot.plant))
                    gs.speed_i = 0
                    self.near(pot.col, pot.row)
                    gs.pick, gs.mouse_tile = (pot.col, pot.row), None
                    self.act_note("olhou os tricomas na lupa")
                    return self.press(pygame.K_q)
            return []
        gs.speed_i = 0
        sig = f"{obj.id}:{obj.texto}"
        if sig != self.last_sig:                       # conta só tentativas seguidas do mesmo objetivo
            self.last_sig, self.tries = sig, {}
        self.tries[sig] = self.tries.get(sig, 0) + 1
        if self.tries[sig] > STUCK_TRIES:
            self.r.travou.append((w.abs_hour, obj.texto))
            self.skip.add(obj.id)
            return []
        self.cool = 12
        if obj.alvo == "pc":
            self.pc_job = obj
            self.near(*self.w.planta.mesa)
            gs.pick, gs.mouse_tile = self.w.planta.mesa, None
            return self.press(pygame.K_e)
        if obj.alvo == "eu":                                     # fumar / dichavar
            gs.tool = "prensado"
            gs.pick, gs.mouse_tile = None, None
            self.act_note("dichavou e fumou")
            self.cool = 300
            return self.press(pygame.K_e)
        if obj.alvo == "cama":
            return self.cama(obj.id)
        if obj.id == "inspecionar" and obj.alvo == "mesa":         # fumou o prensado todo: o saco na escrivaninha
            self.near(*self.w.planta.mesa)
            self.act_note("olhou o saco vazio do prensado")
            return self.press(pygame.K_q)
        if obj.id == "oleo_fazer":
            self.near(*self.w.planta.mesa)
            gs.pick, gs.mouse_tile = "oleo", None
            self.act_note("fez óleo")
            return self.press(pygame.K_e)
        if obj.alvo == "mesa":
            from game.embalar import EmbalarScene
            self.act_note("embalou")
            self.g.push(EmbalarScene(self.g, gs))
            return []
        if obj.alvo == "porta":
            gs.player.x, gs.player.y = 0.6, self.w.planta.porta + 0.5
            gs.pick, gs.mouse_tile = "mudar" if obj.id == "mudar" else "marta", None
            self.act_note("mudou para o apê novo" if obj.id == "mudar" else "foi falar com a Dona Marta")
            return self.press(pygame.K_e)
        if obj.id == "lupa" and isinstance(obj.alvo, tuple):
            pot = w.pots[obj.alvo[1]]
            self.near(pot.col, pot.row)
            gs.pick, gs.mouse_tile = (pot.col, pot.row), None
            self.act_note("olhou os tricomas na lupa")
            return self.press(pygame.K_q)
        if obj.id == "por_vaso":
            lugar = self.sorte.choice(w.lugares_do_vaso())           # cada um põe num canto
            self.near(*lugar)
            gs.tool, gs.pick, gs.mouse_tile = "vaso", lugar, None
            self.act_note("escolheu o lugar do vaso")
            return self.press(pygame.K_e)
        if obj.alvo in ("janela", "prensado"):
            self.act_note(f"inspecionou {obj.alvo}")
            gs.pensar(roteiro.inspecionar(w, obj.alvo))
            return []
        if isinstance(obj.alvo, tuple):
            pot = w.pots[obj.alvo[1]]
            tool = {"regar": "regador", "terra": "terra", "colher": "mao", "morta": "mao",
                    "plantar1": "terra", "plantar2": "terra", "neem": "neem"}.get(obj.id)
            if obj.id == "plantar":
                tool = next((i for i in obj.itens if str(i).startswith("semente:")), None) or guia._seed_tool(w.inv)
            if tool == "terra":
                tool = inventario.qual_terra(w)
            if tool is None:
                self.skip.add(obj.id)
                return []
            self.near(pot.col, pot.row)
            gs.tool = tool
            gs.pick, gs.mouse_tile = (pot.col, pot.row), None
            self.act_note(obj.id)
            return self.press(pygame.K_e)
        self.skip.add(obj.id)
        return []

    def fazer_opcional(self) -> list | None:
        """O que o cartão do objetivo oferece enquanto espera (guia.opcional). Quase sempre topa; None: só espera."""
        gs, w = self.gs, self.w
        op = guia.opcional(w)
        if op is not None and op.id == "op_gatos_acha":
            self.r.extras.append((w.abs_hour, op.id))
            return self.arrumar(op.alvo[1:], op.texto)
        if op is not None and op.id == "op_tarefa":
            self.r.extras.append((w.abs_hour, op.id))
            if op.alvo[0] == "piso":
                return self.arrumar(op.alvo[1:], op.texto)
            pot = w.pots[op.alvo[1]]                              # a foto da planta
            self.near(pot.col, pot.row)
            gs.speed_i, gs.pick, gs.mouse_tile, self.cool = 0, (pot.col, pot.row), None, 40
            self.act_note(op.texto)
            return self.press(pygame.K_q)
        if op is not None and op.id == "op_quarto" and self.arruma is not False:
            if self.arruma is None:
                self.arruma = self.sorte.random() >= 0.15              # quem topa, arruma tudo
            if self.arruma:
                self.r.extras.append((w.abs_hour, op.id))
                return self.arrumar(op.alvo[1:], op.texto)
        if op is None or op.id == "op_quarto" or (w.clock.dia, op.id) in self.op_visto:
            return None
        self.op_visto.add((w.clock.dia, op.id))
        if self.sorte.random() < 0.15:                             # nem todo mundo liga
            return None
        self.r.extras.append((w.abs_hour, op.id))
        self.act_note(f"opcional: {op.texto}")
        gs.speed_i, self.cool = 0, 12
        if op.alvo == "pc":
            self.pc_job = op
            self.near(*self.w.planta.mesa)
            gs.pick, gs.mouse_tile = self.w.planta.mesa, None
            return self.press(pygame.K_e)
        if op.alvo == "porta":
            gs.player.x, gs.player.y = 0.6, self.w.planta.porta + 0.5
            gs.pick, gs.mouse_tile = "abrir_porta", None
            return self.press(pygame.K_e)
        gs.player.x, gs.player.y = 2.5, 0.6                        # a janela
        gs.pick, gs.mouse_tile = None, None
        return self.press(pygame.K_q)

    def arrumar(self, tile, nota: str) -> list:
        self.near(*tile)
        self.gs.speed_i, self.gs.mouse_tile, self.gs.pick, self.cool = 0, None, tuple(tile), 40
        self.act_note(nota)
        return self.press(pygame.K_e)

    def fora_da_linha(self) -> list | None:
        """Uma besteira de jogador de verdade no quarto. None: desta vez segue o objetivo."""
        gs, w, s = self.gs, self.w, self.sorte
        if s.random() >= JEITOS[self.jeito]:
            return None
        gs.speed_i, self.cool = 0, 8
        op = s.choice(["ferramenta", "ferramenta", "andar", "pc", "teclas", "cama", "janela", "nada"])
        self.r.besteiras += 1
        if op == "ferramenta" and w.pots:                       # item qualquer em vaso qualquer
            pot = s.choice(w.pots)
            self.near(pot.col, pot.row)
            gs.select_slot(s.randrange(9))
            gs.pick, gs.mouse_tile = (pot.col, pot.row), None
            return self.press(s.choice([pygame.K_e, pygame.K_e, pygame.K_q]))
        if op == "andar":
            return self.press(s.choice([pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d]))
        if op == "pc":                                          # liga o PC sem motivo e fuça (do_pc com pc_job "fucar")
            self.pc_job, self.fuca = None, s.randrange(6, 30)
            self.near(*self.w.planta.mesa)
            gs.pick, gs.mouse_tile = self.w.planta.mesa, None
            return self.press(pygame.K_e)
        if op == "teclas":
            return self.press(*[s.choice([pygame.K_e, pygame.K_q, pygame.K_g, pygame.K_h, pygame.K_h, pygame.K_1,
                                          pygame.K_5, pygame.K_9, pygame.K_SPACE]) for _ in range(s.randrange(1, 5))])
        if op == "cama":
            return self.cama("tentou dormir")
        if op == "janela":
            gs.player.x, gs.player.y = 2.5, 0.6
            gs.pick, gs.mouse_tile = None, None
            return self.press(pygame.K_q)
        self.cool = s.randrange(60, 900)                        # largou o controle
        return []

    def fucar_pc(self) -> list:
        """Aperta qualquer coisa no PC, pelas teclas de verdade; no fim sai com Esc."""
        self.fuca -= 1
        if self.fuca <= 0:
            return self.press(pygame.K_ESCAPE)
        return self.press(self.sorte.choice([pygame.K_e, pygame.K_e, pygame.K_s, pygame.K_s, pygame.K_w, pygame.K_d,
                                             pygame.K_a, pygame.K_ESCAPE]))

    def cama(self, nota: str) -> list:
        self.near(*self.w.planta.cama[0])
        self.gs.pick, self.gs.mouse_tile = self.w.planta.cama[0], None
        self.act_note(nota)
        self.cool = 30
        return self.press(pygame.K_q if nota == "inspecionar" else pygame.K_e)

    def do_pc(self, pc) -> list:
        """Com o PC ligado: faz o que o objetivo pede e desliga (ou espera a resposta / o vídeo)."""
        w = self.w
        if self.fuca > 0 or (self.jeito != "guia" and self.pc_job is None and not self.pc_wait):
            return self.fucar_pc()
        if self.pc_wait:
            kind = self.pc_wait[0]
            if kind == "contato" and contatos.typing(w, self.pc_wait[1]):
                return []
            if kind == "video" and not roteiro.has(w, "videos"):
                if pc.app == "videos" and pc.video is None:      # escolhe na lista: uma bobagem e depois o recomendado
                    return self.press(pygame.K_e)
                return []
            self.pc_wait = None
            pc.app, pc.detail = None, None
            return self.press(pygame.K_ESCAPE)
        obj = self.pc_job
        self.pc_job = None
        if obj is None:
            return self.press(pygame.K_ESCAPE)
        pc.app = obj.app
        cid = next((i for i in obj.itens if isinstance(i, str) and i in contatos.ORDEM), None)
        if obj.app == "papo" and cid:
            pc.detail = cid
            if contatos.typing(w, cid):                            # a mensagem dele ainda está chegando
                self.pc_job = obj
                return []
            opts = [o for o in contatos.options(w, cid) if o["ok"]]
            if obj.id.startswith("op_"):                           # momento: qualquer resposta serve, sorteada
                opts = [o for o in opts if o["key"].startswith("m:")]
                self.sorte.shuffle(opts)
            else:
                opts = [o for o in opts if not o["key"].startswith("m:")]
            if opts:
                self.act_note(f"DarkChat {cid}: {opts[0]['label']}")
                contatos.send(w, cid, opts[0]["key"])
                self.pc_wait = ("contato", cid)
                return []
            if contatos.typing(w, cid):          # ele ainda está digitando: espera, como uma pessoa
                self.pc_job, self.pc_wait = obj, ("contato", cid)
                return []
        elif obj.id in ("pedido", "desmarcar"):
            o = w.market.get(obj.itens[0][1])
            if o is not None:
                self.act_note(self.answer(o) if obj.id == "pedido" else orders.cancel(w, o.id))
        elif obj.app == "videos":
            self.act_note("foi se distrair com os vídeos")
            self.pc_wait = ("video",)
            return []
        elif obj.app == "vitrine":
            ads = {tuple(a) for a in w.market.anuncios}
            for p in orders.products(w.inv):
                if (p["genetic"], p["tier"]) not in ads:
                    self.act_note(orders.toggle_ad(w, p["genetic"], p["tier"]))
        elif obj.id == "op_banco":
            from game import momentos
            pc.app, pc.detail = None, None
            self.gs.pensar(momentos.chorar(w))
            return []
        elif obj.app == "banco":
            self.act_note(divida.pay(w, obj.itens[0] if obj.itens else None))
        elif obj.app in ("loja", "genes"):
            for it in obj.itens:
                self.act_note(buy(w, it))
        self.g.step([], DT)
        self.g.scenes[-1].draw(self.g.canvas, self.g.hud)          # desenha o app aberto uma vez
        pc.app, pc.detail = None, None
        prox = guia.atual(w)                       # já que está no PC, resolve o que mais o objetivo pedir ali
        if prox.alvo == "pc" and not prox.espera and prox.id not in self.skip and (prox.id, prox.itens) != (obj.id, obj.itens) \
                and self.pc_seguidas < 8:
            self.pc_seguidas += 1
            self.pc_job = prox
            return []
        self.pc_seguidas = 0
        return self.press(pygame.K_ESCAPE)

    pc_seguidas = 0

    def answer(self, o) -> str:
        """Responde um pedido como um jogador razoável: entrega se dá, manda uma cor abaixo se tiver,
        marca para mais tarde se tem planta crescendo, senão recusa."""
        w = self.w
        if self.jeito != "guia" and self.sorte.random() < 0.4:    # combina horário sem ter, manda cor errada, recusa
            hs = [h for _, h in orders.slots(o, w.abs_hour)]
            orders.mudar_brinde(w, o.id)
            return orders.answer(w, o.id, self.sorte.choice(["recusar", "inferior", "agora", *hs]))
        hs = [h for _, h in orders.slots(o, w.abs_hour)]
        if w.market.heat >= config.HEAT_RISK_FROM and hs and not o.encomenda and not orders.missing(w, o):
            cheio = [x.slot for x in w.market.orders if x.status == "aceito"]      # bairro quente: marca pra depois
            frio = [h for h in hs if w.market.heat - config.HEAT_DECAY * (h - w.abs_hour) < config.HEAT_RISK_FROM]
            return orders.answer(w, o.id, min(frio, key=lambda h: (cheio.count(h), h)) if frio else "recusar")
        if not orders.missing(w, o):
            leva = max(hs, key=lambda h: (orders.juntos(w, h), -h), default=None)        # junta no horário que já tem gente
            outros = sum(1 for x in w.market.orders if x.status == "novo") > 1
            if leva is not None and (orders.juntos(w, leva) or outros):
                return orders.answer(w, o.id, leva)
            return orders.answer(w, o.id, "agora")
        if o.encomenda:                          # dá para plantar? aceita no último horário; senão, recusa
            pronta = any(p.plant is None or p.plant.genetic == o.genetic for p in w.pots) or len(w.pots) >= 3
            tem = w.inv.money >= 150 or w.inv.seeds.get(o.genetic, 0) > 0
            hs = orders.slots(o, w.abs_hour)
            return orders.answer(w, o.id, hs[-1][1] if hs and pronta and tem and o.genetic != "prensado" else "recusar")
        lower = orders.lower_offer(w, o)
        if lower and not orders.missing(w, o, lower=True) and lower[1] >= 0.4:
            return orders.answer(w, o.id, "inferior")
        return orders.answer(w, o.id, "recusar")

    def dialog(self, d) -> list:
        st = d.step
        if st is None or d.typing() or not d.started():
            return self.press(pygame.K_e)
        if "choices" in st:
            chs = st["choices"]
            prefer = [i for i, c in enumerate(chs) if c["ok"] and any(
                k in c["label"] for k in ("Vender", "Tenho", "Fechou", "Fechado", "Valeu"))]
            ok = [i for i, c in enumerate(chs) if c["ok"]]
            if self.jeito == "contra":                          # escolhe o que o bot certinho não escolheria
                prefer = [i for i in ok if i not in prefer]
            elif self.jeito in ("distraido", "curioso"):
                prefer = [self.sorte.choice(ok)] if ok else []
            d.sel = (prefer or ok or [0])[0]
            self.r.note(self.w.abs_hour, "evento", f"{d.enc.kind}: {chs[d.sel]['label']}")
        return self.press(pygame.K_e)

    # ---------- laço ----------
    PALAVRAS_S = 3.3          # leitura em silêncio, ~200 palavras por minuto
    PC_S, BUD_S = 6.0, 1.2    # abrir o PC e achar o app; arrastar um bud

    def _estimar_parado(self) -> None:
        """Quanto uma pessoa levaria no que o bot passa voando: cada fala, cartão e mensagem conta uma vez."""
        from game.dialogo import DialogScene
        from game.historia import HistoriaScene
        from game.pc import PCScene
        top, w = self.g.scenes[-1], self.w
        chats = sum(len(c["chat"]) for c in w.contatos.values() if isinstance(c, dict)) \
            + sum(len(o.chat) for o in w.market.orders)
        chave, seg, tipo = None, 0.0, ""
        if isinstance(top, DialogScene) and top.step is not None:
            st = top.step
            chave, tipo = (id(top), top.i), "conversa"
            seg = 3.0 if "choices" in st else 0.8 + len(str(st.get("text", "")).split()) / self.PALAVRAS_S
        elif isinstance(top, HistoriaScene) and top.i < len(top.falas):
            chave, seg, tipo = (id(top), top.i), 1.2 + len(str(top.falas[top.i]).split()) / self.PALAVRAS_S, "cartão"
        elif type(top).__name__ == "CenaViva":
            chave, seg, tipo = (id(top), top.i), top.batidas[min(top.i, len(top.batidas) - 1)][1], "cena"
        elif isinstance(top, PCScene):
            chave, seg, tipo = (id(top), 0), self.PC_S, "pc"
        emb = w.stats.get("embalou_g", 0)
        novo = {tipo: seg} if chave is not None and chave != getattr(self, "_chave", None) else {}
        novo["chat"] = max(0, chats - getattr(self, "_chats", chats)) * 3.0
        from game.embalar import lote
        novo["embalar"] = max(0, emb - getattr(self, "_emb", emb)) * self.BUD_S / lote(w)
        self._chave, self._chats, self._emb = chave, chats, emb
        dia = w.clock.dia
        for k, v in novo.items():
            if v:
                self.r.parado[dia] = self.r.parado.get(dia, 0.0) + v
                t = self.r.parado_tipo.setdefault(dia, {})
                t[k] = t.get(k, 0.0) + v

    def _medir_espera(self) -> None:
        """Segundos de verdade seguidos com o objetivo em "ESPERANDO" no quarto (o relógio acelerado já descontado).
        "Vazia" = nem opcional tinha (guia.opcional)."""
        w = self.w
        agora = w.clock.day * 1440 + w.clock.minutes
        passo, self._min = agora - getattr(self, "_min", agora), agora
        if self.g.scenes[-1] is not self.gs or self.gs.busy() or self.gs.door is not None or not 0 <= passo < 10:
            self._seguida = self._vazia = 0.0
            return
        obj = guia.atual(w)
        if not obj.espera:
            self._seguida = self._vazia = 0.0
            return
        seg = passo / (config.GAME_MINUTES_PER_SECOND * self.vel(obj))
        tem = getattr(guia, "opcional", lambda _w: None)(w) is not None
        dia, r = w.clock.dia, self.r
        self._seguida = getattr(self, "_seguida", 0.0) + seg
        self._vazia = 0.0 if tem else getattr(self, "_vazia", 0.0) + seg
        r.espera[dia] = r.espera.get(dia, 0.0) + seg
        if self._seguida > r.espera_max.get(dia, (0, ""))[0]:
            r.espera_max[dia] = (self._seguida, obj.texto)
        r.espera_vazia[dia] = max(r.espera_vazia.get(dia, 0.0), self._vazia)

    def medir(self) -> None:
        w = self.w
        self._medir_espera()
        for mid in w.stats.get("metas", []):
            self.r.metas.setdefault(mid, w.abs_hour)
        self.r.dinheiro_min = min(self.r.dinheiro_min, w.inv.money)
        self._estimar_parado()
        if w.clock.dia not in self.r.livre:
            from game import patrimonio
            s = w.stats
            self.r.livre[w.clock.dia] = (
                f"patrimônio {patrimonio.total(w):7.0f}  dinheiro {w.inv.money:6.0f}  vasos {len(w.pots)}  "
                f"luz {w.lamp_level}  vendas {s['vendas']:3d}  encomendas {s.get('encomendas', 0)}  rep {w.market.rep}"
                f"  estoque {w.inv.harvest_grams():.0f} g  livres {len(s.get('livres', []))}")
        rep = w.market.rep
        if rep < self._rep:
            self.r.rep_caiu.append((w.abs_hour, self._rep, rep))
        self._rep = rep
        day = w.clock.day
        if day != self._day:
            self.r.dinheiro_dia[self._day] = round(w.inv.money)
            self.r.embalado_dia[self._day] = round(w.inv.packed_grams())
            if w.divida["fechou"] is not None and not w.divida["paga"]:
                self.r.divida_dia[day] = round(w.divida["valor"])
            self._day = day
        if w.divida["paga"] and self.r.quitou is None:
            self.r.quitou = day
        for o in w.market.orders:                     # o mercado limpa os pedidos velhos: guarda o último status
            self._status[o.id] = o.status
        if self.rico and roteiro.livre(w) and not self._rico_feito:
            w.inv.money += 2000
            self._rico_feito = True

    def run(self, max_frames: int = 600_000) -> Resultado:
        from game.demo import DemoEndScene
        from game.corredor import MARTA, CorredorGatos, CorredorScene
        from game.despensa import DespensaScene
        from game.dialogo import DialogScene
        from game.embalar import EmbalarScene, can_pack
        from game.historia import HistoriaScene, TransicaoScene
        from game.inspecao import InspectScene
        from game.janela import WindowScene
        from game.pc import PCScene
        g, gs = self.g, self.gs
        self._rep, self._day, self._rico_feito = self.w.market.rep, 0, False
        self._status: dict[int, str] = {}
        insp_t = 0
        try:
            for frame in range(max_frames):
                top = g.scenes[-1]
                evs = []
                if isinstance(top, DemoEndScene):
                    from game import demo
                    self.r.fim = dict(demo.summary(self.w))
                    self.r.fim["Metas"] = f"{guia.metas_feitas(self.w)}/{len(guia.METAS)}"
                    break
                if isinstance(top, DialogScene):
                    gs.speed_i = 0
                    evs = self.dialog(top) if frame % 3 == 0 else []
                elif isinstance(top, (HistoriaScene, WindowScene)) or type(top).__name__ == "CenaViva":
                    k = pygame.K_ESCAPE if self.jeito == "apressado" else pygame.K_e
                    evs = self.press(k) if frame % (3 if self.jeito == "apressado" else 20) == 0 else []
                elif isinstance(top, TransicaoScene):
                    pass
                elif type(top).__name__ == "PodaScene":            # a 1ª colheita: um E por bud, no ritmo de gente
                    evs = self.press(pygame.K_e) if frame % 14 == 0 else []
                elif isinstance(top, EmbalarScene):
                    if frame % 4 == 0:
                        evs = self.press(pygame.K_e if can_pack(self.w)[0] else pygame.K_ESCAPE)
                elif isinstance(top, CorredorGatos):               # os gatos no colo: anda de verdade até o próximo alvo
                    falta = top.alvo() - top.x
                    top.held = set() if abs(falta) < 6 else {"l" if falta > 0 else "o"}
                    if frame % 20 == 0 and top.rotulo() and abs(falta) < 40 and not top.saindo:
                        evs = self.press(pygame.K_e)
                elif isinstance(top, CorredorScene):
                    if frame % 20 == 0 and not top.saindo:         # anda até a porta dela e bate
                        top.x = float(MARTA)
                        evs = self.press(pygame.K_e)
                elif isinstance(top, DespensaScene):
                    evs = self.press(pygame.K_q) if frame % 20 == 0 else []
                elif isinstance(top, InspectScene):
                    insp_t += 1
                    if insp_t > 30:
                        insp_t = 0
                        evs = self.press(pygame.K_q)
                elif isinstance(top, PCScene):
                    if not top.booting():
                        evs = self.do_pc(top)
                elif top is gs and not gs.busy() and gs.door is None and not self.w.pending_encounter:
                    if self.cool > 0:
                        self.cool -= 1
                    else:
                        evs = self.fora_da_linha()
                        if evs is None:
                            evs = self.decide()
                if top is not gs or gs.busy() or gs.door is not None or self.w.pending_encounter:
                    gs.speed_i = 0                # só acelera quando decidiu esperar (o jogador joga em x1)
                g.step(evs, DT)
                self.medir()
            else:
                self.r.erro = f"não chegou no fim da demo (limite de quadros; {self.w.clock.text()}, " \
                              f"etapa {roteiro.etapa(self.w)}, tela {type(g.scenes[-1]).__name__})"
        except Exception as e:                                  # o bot existe para achar isto
            import traceback
            self.r.erro = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        self.r.cenario, self.r.jeito = self.cenario, self.jeito
        from collections import Counter
        for o in self.w.market.orders:
            self._status[o.id] = o.status
        self.r.pedidos = dict(Counter(self._status.values()))
        return self.r


def jogar(seed: int = 12345, cenario: str = "atual", dias: int = DEMO_DAYS, jeito: str = "guia") -> Resultado:
    from game import demo
    demo.DEMO_DAYS = dias                        # mais que 7: mede o jogo livre
    return Bot(seed, cenario, jeito=jeito).run()


# ---------------------------------------------------------------- relatório
NIGHT = range(0, 7)


def tira(r: Resultado, day: int) -> str:
    """Uma linha de 24 caracteres: A ação, E só evento, . nada (de dia), z nada (madrugada)."""
    out = []
    for hh in range(24):
        h = r.horas.get(day * 24 + hh)
        if h and h["acao"]:
            out.append("A")
        elif h and h["evento"]:
            out.append("E")
        else:
            out.append("z" if hh in NIGHT else ".")
    return "".join(out)


def segundos_reais(r: Resultado, start: int, n: int) -> float:
    """Quanto um trecho de n horas do jogo dura de verdade: cada ação leva SEG_ACAO em 1x e no resto ele segura T."""
    hora = 60 / config.GAME_MINUTES_PER_SECOND
    total = 0.0
    for t in range(start, start + n):
        agindo = min(hora, sum(SEG_PC if a.startswith(NO_PC) else SEG_ACAO for a in r.horas.get(t, {}).get("acao", ())))
        total += agindo + (hora - agindo) / roteiro.ACELERA
    return total


def minutos_dia(r: Resultado, day: int) -> float:
    """Minutos de verdade que uma pessoa leva no dia: o relógio andando + o tempo parado (lendo, no PC, embalando)."""
    horas = [t for t in range(day * 24, day * 24 + 24) if t in r.horas]
    return (sum(segundos_reais(r, t, 1) for t in horas) + r.parado.get(day, 0.0)) / 60


def buracos(r: Resultado, minimo: int = 4, real_min: float = 30.0) -> list[tuple[int, int, str]]:
    """Trechos de dia (7h-23h) com pelo menos `minimo` horas seguidas sem ação nem evento e que duram pelo menos
    `real_min` segundos de verdade (espera acelerada de 7 s não é buraco): (início, horas, motivo)."""
    out, start, why = [], None, ""
    last = max(r.horas) if r.horas else 0
    for t in range(24, last + 1):
        h = r.horas.get(t)
        idle = h is not None and not h["acao"] and not h["evento"] and t % 24 not in NIGHT   # sem registro = pulo de cena
        if idle and start is None:
            start, why = t, (h["texto"] if h else "")
        if not idle and start is not None:
            if t - start >= minimo and segundos_reais(r, start, t - start) >= real_min:
                out.append((start, t - start, why))
            start = None
    return out


def resumo_texto(rs: list[Resultado]) -> str:
    lines = []
    for r in rs:
        lines.append(f"[{r.cenario}/{r.jeito}] semente {r.seed}: " + ("ERRO " + r.erro.splitlines()[0] if r.erro else "chegou no fim"))
        for day in range(0, DEMO_DAYS + 1):
            extra = f"  fatura $ {r.divida_dia[day]}" if day in r.divida_dia else ""
            lines.append(f"  dia {day}  {tira(r, day)}  $ {r.dinheiro_dia.get(day, '-'):>5}  "
                         f"embalado {r.embalado_dia.get(day, '-')} g{extra}")
        mins = [minutos_dia(r, d) for d in range(0, DEMO_DAYS + 1)]
        lines.append(f"  duração estimada: {sum(mins):.0f} min (por dia: {' · '.join(f'{m:.1f}' for m in mins)})")
        lines.append("  parado por tipo (s): " + " · ".join(
            f"d{d} " + " ".join(f"{k} {v:.0f}" for k, v in sorted(r.parado_tipo.get(d, {}).items())) for d in range(0, DEMO_DAYS + 1)))
        lines.append("  esperando (s por dia): " + " · ".join(f"{r.espera.get(d, 0):.0f}" for d in range(0, DEMO_DAYS + 1))
                     + "  maior seguida: " + " · ".join(f"{r.espera_max.get(d, (0, ''))[0]:.0f}" for d in range(0, DEMO_DAYS + 1))
                     + f"  opcionais feitos: {len(r.extras)}"
                     + "  sem opção: " + " · ".join(f"{r.espera_vazia.get(d, 0):.0f}" for d in range(0, DEMO_DAYS + 1)))
        lines.append(f"  pedidos: {r.pedidos}  reputação caiu: {len(r.rep_caiu)}  dinheiro mín: {r.dinheiro_min:.0f}"
                     f"  quitou o cartão: {'dia ' + str(r.quitou) if r.quitou is not None else 'não'}")
        falhas = r.aceite()
        lines.append("  ACEITE: " + ("ok" if not falhas else "; ".join(falhas)))
        for k, v in r.fim.items():
            lines.append(f"  {k}: {v}")
        for mid, hh in r.metas.items():
            lines.append(f"  meta {mid}: dia {hh // 24} {hh % 24:02d}h")
        for hh, txt in r.travou:
            lines.append(f"  TRAVOU dia {hh // 24} {hh % 24:02d}h: {txt}")
        for start, n, why in buracos(r):
            lines.append(f"  buraco dia {start // 24} {start % 24:02d}h, {n} h (~{segundos_reais(r, start, n):.0f} s de "
                         f"verdade): {why}")
    return "\n".join(lines)


CORES = {"A": (92, 184, 92), "E": (242, 201, 76), ".": (196, 84, 72), "z": (38, 44, 74)}
NOMES = {"atual": "Jogo de hoje", "rico": "Com $ 2000 depois do roteiro (só para ver o ritmo)"}


def desenhar_mapa(rs: list[Resultado], path: Path) -> None:
    """PNG com uma faixa de 24 horas por dia, para cada resultado: verde = o jogador fez algo,
    amarelo = aconteceu algo (pedido, correio, porta), vermelho = buraco de dia, azul = madrugada parada."""
    from game import ui
    cell, left, top = 16, 64, 34
    block = top + (DEMO_DAYS + 1) * cell + 18
    w, h = left + 24 * cell + 12, 30 + block * len(rs) + 34
    img = pygame.Surface((w, h))
    img.fill((24, 20, 28))
    ui.text(img, "Mapa dos 7 dias (bot jogando a demo)", (8, 8), ui.GOLD)
    y = 30
    for r in rs:
        ui.text(img, NOMES.get(r.cenario, r.cenario), (8, y + 4), ui.CREAM)
        for hh in range(0, 24, 3):
            ui.text(img, f"{hh}h", (left + hh * cell, y + 18), ui.SOFT)
        for day in range(0, DEMO_DAYS + 1):
            yy = y + top + day * cell
            ui.text(img, f"dia {day}", (8, yy + 2), ui.SOFT)
            for hh, ch in enumerate(tira(r, day)):
                pygame.draw.rect(img, CORES[ch], (left + hh * cell, yy, cell - 2, cell - 2))
        y += block
    x = 8
    for ch, label in (("A", "fez algo"), ("E", "aconteceu algo"), (".", "buraco (dia)"), ("z", "madrugada parada")):
        pygame.draw.rect(img, CORES[ch], (x, y + 4, 10, 10))
        x = ui.text(img, label, (x + 14, y + 2), ui.CREAM).right + 12
    pygame.image.save(img, str(path))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sementes", type=int, default=1)
    ap.add_argument("--jeito", default="guia", help="todos, ou um ou mais (com vírgula) de: " + ", ".join(JEITOS))
    ap.add_argument("--inicio", type=int, default=12345, help="primeira semente (mude para jogar partidas novas)")
    ap.add_argument("--dias", type=int, default=DEMO_DAYS, help="joga até o fim deste dia (mais que 7: jogo livre)")
    ap.add_argument("--cenario", default="atual", help="todos, ou um ou mais (com vírgula) de: " + ", ".join(CENARIOS))
    ap.add_argument("--relatorio", type=Path, help="grava os resultados em JSON")
    ap.add_argument("--mapa", type=Path, help="desenha o mapa dos 7 dias (PNG)")
    args = ap.parse_args()
    cens = list(CENARIOS) if args.cenario == "todos" else args.cenario.split(",")
    jeitos = list(JEITOS) if args.jeito == "todos" else args.jeito.split(",")
    rs = [jogar(args.inicio + 1000 * i, c, args.dias, j) for c in cens for j in jeitos for i in range(args.sementes)]
    print(resumo_texto(rs))
    if args.dias > DEMO_DAYS:
        for r in rs:
            print(f"jogo livre, semente {r.seed}:")
            for d, linha in sorted(r.livre.items()):
                print(f"  dia {d:2d}: {linha}")
    if args.mapa:
        desenhar_mapa(rs, args.mapa)
    if args.relatorio:
        import json
        args.relatorio.write_text(json.dumps([r.__dict__ for r in rs], ensure_ascii=False, default=str),
                                  encoding="utf-8")
    if any(r.erro for r in rs):
        for r in rs:
            if r.erro:
                print(r.erro)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
