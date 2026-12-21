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

from game import config, contatos, divida, guia, orders, roteiro  # noqa: E402
from game.config import BED_TILES, DESK_POS, REACH, DEMO_DAYS  # noqa: E402
from game.economy import buy  # noqa: E402

DT = 1 / 60
WAIT_SPEED = 2                 # índice de SPEEDS (x60) quando só dá para esperar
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
    rep_caiu: list = field(default_factory=list)      # (hora, de, para) cada vez que a reputação caiu
    dinheiro_min: float = 0.0
    divida_dia: dict = field(default_factory=dict)    # dia -> valor da fatura (depois da carta)
    quitou: int | None = None                         # dia em que quitou o cartão

    def aceite(self) -> list[str]:
        """O critério de aceite da economia: lista do que falhou (vazia = passou)."""
        falhas = []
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


class Bot:
    def __init__(self, seed: int, cenario: str = "atual", janela: bool = False) -> None:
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
        self.looked: set[int] = set()
        self.pc_job = None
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
                if p._hits(x, y, 0.25, w.blocked):
                    continue
                d = ((x - c - 0.5) ** 2 + (y - r - 0.5) ** 2) ** 0.5
                if d <= REACH - 0.1 and (best is None or d < best[0]):
                    best = (d, x, y)
        if best:
            p.x, p.y = best[1], best[2]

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

    # ---------- decisões ----------
    def decide(self) -> list:
        gs, w = self.gs, self.w
        obj = guia.atual(w)
        h = self.r.horas.setdefault(w.abs_hour, {"acao": [], "evento": [], "obj": "", "texto": "", "espera": True})
        h["obj"], h["texto"] = obj.id, obj.texto
        h["espera"] = h["espera"] and (obj.espera or obj.id in self.skip)
        h["vel"] = min(h.get("vel", 99), roteiro.acelera(w))      # o relógio acelerado: quanto dura de verdade
        if obj.espera or obj.id in self.skip:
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
            self.near(*DESK_POS)
            gs.pick, gs.mouse_tile = DESK_POS, None
            return self.press(pygame.K_e)
        if obj.alvo == "eu":                                     # fumar / dichavar
            gs.select_slot(guia.SLOT["prensado"] - 1)
            gs.pick, gs.mouse_tile = None, None
            self.act_note("dichavou e fumou")
            self.cool = 300
            return self.press(pygame.K_e)
        if obj.alvo == "cama":
            return self.cama(obj.id)
        if obj.id == "inspecionar" and obj.alvo == "mesa":         # fumou o prensado todo: o saco na escrivaninha
            self.near(*DESK_POS)
            gs.pick, gs.mouse_tile = "olhar_prensado", None
            self.act_note("olhou o saco vazio do prensado")
            return self.press(pygame.K_e)
        if obj.alvo == "mesa":
            from game.embalar import EmbalarScene
            self.act_note("embalou")
            self.g.push(EmbalarScene(self.g, gs))
            return []
        if obj.alvo == "porta":
            from game.procedural import DOOR_PIECE
            gs.player.x, gs.player.y = 0.6, DOOR_PIECE + 0.5
            gs.pick, gs.mouse_tile = "marta", None
            self.act_note("foi falar com a Dona Marta")
            return self.press(pygame.K_e)
        if obj.id == "lupa" and isinstance(obj.alvo, tuple):
            pot = w.pots[obj.alvo[1]]
            self.near(pot.col, pot.row)
            gs.pick, gs.mouse_tile = (pot.col, pot.row), None
            self.act_note("olhou os tricomas na lupa")
            return self.press(pygame.K_q)
        if obj.alvo in ("janela", "prensado"):
            self.act_note(f"inspecionou {obj.alvo}")
            gs.pensar(roteiro.inspecionar(w, obj.alvo))
            return []
        if isinstance(obj.alvo, tuple):
            pot = w.pots[obj.alvo[1]]
            tool = {"regar": "regador", "adubar": "adubo", "terra": "terra", "colher": "mao", "morta": "mao",
                    "plantar1": "terra", "plantar2": "terra"}.get(obj.id)
            if obj.id == "plantar":
                tool = next((i for i in obj.itens if str(i).startswith("semente:")), None) or guia._seed_tool(w.inv)
            if tool is None:
                self.skip.add(obj.id)
                return []
            self.near(pot.col, pot.row)
            gs.select_slot(guia.SLOT[tool] - 1)
            gs.pick, gs.mouse_tile = (pot.col, pot.row), None
            self.act_note(obj.id)
            return self.press(pygame.K_e)
        self.skip.add(obj.id)
        return []

    def cama(self, nota: str) -> list:
        self.near(*BED_TILES[0])
        self.gs.pick, self.gs.mouse_tile = BED_TILES[0], None
        self.act_note(nota)
        self.cool = 30
        return self.press(pygame.K_e)

    def do_pc(self, pc) -> list:
        """Com o PC ligado: faz o que o objetivo pede e desliga (ou espera a resposta / o vídeo)."""
        w = self.w
        if self.pc_wait:
            kind = self.pc_wait[0]
            if kind == "contato" and contatos.typing(w, self.pc_wait[1]):
                return []
            if kind == "video" and not roteiro.has(w, "videos"):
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
            opts = [o for o in contatos.options(w, cid) if o["ok"]]
            if opts:
                self.act_note(f"DarkChat {cid}: {opts[0]['label']}")
                contatos.send(w, cid, opts[0]["key"])
                self.pc_wait = ("contato", cid)
                return []
        elif obj.id in ("pedido", "desmarcar"):
            o = w.market.get(obj.itens[0][1])
            if o is not None:
                self.act_note(self.answer(o) if obj.id == "pedido" else orders.cancel(w, o.id))
        elif obj.app == "videos":
            self.act_note("viu os vídeos de cultivo")
            self.pc_wait = ("video",)
            return []
        elif obj.app == "vitrine":
            ads = {tuple(a) for a in w.market.anuncios}
            for p in orders.products(w.inv):
                if (p["genetic"], p["tier"]) not in ads:
                    self.act_note(orders.toggle_ad(w, p["genetic"], p["tier"]))
        elif obj.app == "banco":
            self.act_note(divida.pay(w, obj.itens[0] if obj.itens else None))
        elif obj.app == "loja":
            for it in obj.itens:
                self.act_note(buy(w, it))
        self.g.step([], DT)
        self.g.scenes[-1].draw(self.g.canvas, self.g.hud)          # desenha o app aberto uma vez
        pc.app, pc.detail = None, None
        return self.press(pygame.K_ESCAPE)

    def answer(self, o) -> str:
        """Responde um pedido como um jogador razoável: entrega se dá, manda uma cor abaixo se tiver,
        marca para mais tarde se tem planta crescendo, senão recusa."""
        w = self.w
        if not orders.missing(w, o):
            return orders.answer(w, o.id, "agora")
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
            d.sel = (prefer or ok or [0])[0]
            self.r.note(self.w.abs_hour, "evento", f"{d.enc.kind}: {chs[d.sel]['label']}")
        return self.press(pygame.K_e)

    # ---------- laço ----------
    def medir(self) -> None:
        w = self.w
        for mid in w.stats.get("metas", []):
            self.r.metas.setdefault(mid, w.abs_hour)
        self.r.dinheiro_min = min(self.r.dinheiro_min, w.inv.money)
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
                elif isinstance(top, (HistoriaScene, WindowScene)):
                    evs = self.press(pygame.K_e) if frame % 20 == 0 else []
                elif isinstance(top, TransicaoScene):
                    pass
                elif isinstance(top, EmbalarScene):
                    if frame % 4 == 0:
                        evs = self.press(pygame.K_e if can_pack(self.w)[0] else pygame.K_ESCAPE)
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
        self.r.cenario = self.cenario
        from collections import Counter
        for o in self.w.market.orders:
            self._status[o.id] = o.status
        self.r.pedidos = dict(Counter(self._status.values()))
        return self.r


def jogar(seed: int = 12345, cenario: str = "atual") -> Resultado:
    return Bot(seed, cenario).run()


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
    """Quanto um trecho de n horas do jogo dura de verdade, com o relógio acelerado (x12 no roteiro, x6 depois)."""
    return sum(60 / (config.GAME_MINUTES_PER_SECOND * r.horas.get(t, {}).get("vel", 1)) for t in range(start, start + n))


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
        lines.append(f"[{r.cenario}] semente {r.seed}: " + ("ERRO " + r.erro.splitlines()[0] if r.erro else "chegou no fim"))
        for day in range(0, DEMO_DAYS + 1):
            extra = f"  fatura $ {r.divida_dia[day]}" if day in r.divida_dia else ""
            lines.append(f"  dia {day}  {tira(r, day)}  $ {r.dinheiro_dia.get(day, '-'):>5}  "
                         f"embalado {r.embalado_dia.get(day, '-')} g{extra}")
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
    ap.add_argument("--cenario", default="atual", help="todos, ou um ou mais (com vírgula) de: " + ", ".join(CENARIOS))
    ap.add_argument("--relatorio", type=Path, help="grava os resultados em JSON")
    ap.add_argument("--mapa", type=Path, help="desenha o mapa dos 7 dias (PNG)")
    args = ap.parse_args()
    cens = list(CENARIOS) if args.cenario == "todos" else args.cenario.split(",")
    rs = [jogar(12345 + 1000 * i, c) for c in cens for i in range(args.sementes)]
    print(resumo_texto(rs))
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
