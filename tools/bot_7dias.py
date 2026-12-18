r"""Bot que joga a demo inteira (7 dias) sem janela, só seguindo o guia (game/guia.py).

Para que serve:
- achar erro: ele passa por tudo (PC, Loja, DarkChat, Vitrine, porta, diálogo, história, lupa, fim da demo)
  com o jogo de verdade rodando quadro a quadro, desenho incluído;
- provar que o guia leva do começo ao fim sem travar;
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

from game import antonio, config, guia, orders  # noqa: E402
from game.config import DESK_POS, SWITCH_POS, REACH, DEMO_DAYS, START_MONEY  # noqa: E402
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

    def note(self, hour: int, kind: str, msg: str) -> None:
        h = self.horas.setdefault(hour, {"acao": [], "evento": [], "obj": "", "texto": "", "espera": True})
        h[kind].append(msg)


# Cenários de balanço: SÓ para simular aqui (nada disso muda o jogo). Cada um ajusta o mundo no começo
# ou a cada quadro, para comparar com o "atual" e ajudar a decidir os números.
def _terra2(bot):
    from game import world as world_mod
    bot._soil = dict(world_mod.SOIL_CYCLES)
    world_mod.SOIL_CYCLES["vegetal"] = 2


def _grana(bot):
    bot.w.inv.money = 160


def _salario(bot):
    bot.salario = {3: 120, 6: 120}          # dia -> quanto cai às 8h


def _antonio10(bot):
    """Roadmap: o Antonio cobra 10% do pedido, pago pelo cliente (o Ronnie não paga os $ 12)."""
    bot._fee = orders.MOTOBOY_FEE
    orders.MOTOBOY_FEE = 0


def _antonio10_salario(bot):
    _antonio10(bot)
    bot.salario = {4: 250}


def _pedido_pequeno(bot):
    """Pedido do tamanho do que tem na gaveta (mínimo 2 g), em vez de no mínimo 5 g."""
    bot._new_order = orders.new_order

    def small(m, now, rnd, product=None):
        o = bot._new_order(m, now, rnd, product)
        if product is not None and product["grams"] < o.grams:
            o.grams = max(2, int(product["grams"]))
            o.chat.clear()
            o.__post_init__()
        return o
    orders.new_order = small


def _proposta(bot):
    _antonio10(bot)
    _terra2(bot)
    _pedido_pequeno(bot)


def _proposta_salario(bot):
    _proposta(bot)
    bot.salario = {4: 150}


def _janela_forte(bot):
    """A luz da janela dá o dobro (0,25 -> 0,5): a primeira colheita sai com ~6-8 g."""
    from game.config import LAMPS
    bot._janela = LAMPS[0]["potencia"]
    LAMPS[0]["potencia"] = 0.5


def _janela_forte_terra2(bot):
    _janela_forte(bot)
    _terra2(bot)


def _rico(bot):
    """Teste de cobertura: com muito dinheiro o guia passa por lâmpada, timer, tesoura, vasos e pedidos."""
    bot.w.inv.money = 2000


CENARIOS = {"atual": None, "terra_2_colheitas": _terra2, "comeca_com_160": _grana, "salario_dia_3_e_6": _salario,
            "antonio_10pct": _antonio10, "antonio_10pct_e_salario_dia_4": _antonio10_salario,
            "proposta": _proposta, "proposta_e_salario": _proposta_salario,
            "janela_forte": _janela_forte, "janela_forte_e_terra_2": _janela_forte_terra2, "rico": _rico}


class Bot:
    def __init__(self, seed: int, cenario: str = "atual") -> None:
        config.DEMO = True
        self.salario: dict = {}
        self._soil = None
        self._fee = None
        self._new_order = None
        self._janela = None
        self.cenario = cenario
        from main import Game
        self.g = Game(headless=True)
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
        if CENARIOS.get(cenario):
            CENARIOS[cenario](self)

    def undo(self) -> None:
        if self._janela is not None:
            from game.config import LAMPS
            LAMPS[0]["potencia"] = self._janela
        if self._new_order is not None:
            orders.new_order = self._new_order
        if self._fee is not None:
            orders.MOTOBOY_FEE = self._fee
        if self._soil is not None:
            from game import world as world_mod
            world_mod.SOIL_CYCLES.update(self._soil)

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

    # ---------- decisões ----------
    def decide(self) -> list:
        gs, w = self.gs, self.w
        obj = guia.atual(w)
        h = self.r.horas.setdefault(w.abs_hour, {"acao": [], "evento": [], "obj": "", "texto": "", "espera": True})
        h["obj"], h["texto"] = obj.id, obj.texto
        h["espera"] = h["espera"] and (obj.espera or obj.id in self.skip)
        if obj.espera or obj.id in self.skip:
            gs.speed_i = WAIT_SPEED
            if obj.id == "tricomas" and isinstance(obj.alvo, tuple):          # dá uma olhada na lupa, 1 vez por planta
                pot = w.pots[obj.alvo[1]]
                if id(pot.plant) not in self.looked:
                    self.looked.add(id(pot.plant))
                    gs.speed_i = 0
                    self.near(pot.col, pot.row)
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
        if obj.alvo == "timer":
            self.near(*SWITCH_POS)
            gs.pick, gs.mouse_tile = SWITCH_POS, None
            self.act_note("trocou o timer")
            return self.press(pygame.K_e)
        if obj.alvo == "eu":                                     # fumar / dichavar
            gs.select_slot(guia.SLOT["prensado"] - 1)
            gs.pick, gs.mouse_tile = None, None
            self.act_note("dichavou e fumou")
            self.cool = 300
            return self.press(pygame.K_e)
        if isinstance(obj.alvo, tuple):
            pot = w.pots[obj.alvo[1]]
            tool = {"regar": "regador", "adubar": "adubo", "terra": "terra", "colher": "mao", "morta": "mao"}.get(obj.id)
            if obj.id == "plantar":
                tool = guia._seed_tool(w.inv)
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

    def do_pc(self, pc) -> list:
        """Com o PC ligado: faz o que o objetivo pede e desliga."""
        obj, w = self.pc_job, self.w
        self.pc_job = None
        if obj is None:
            return self.press(pygame.K_ESCAPE)
        pc.app = obj.app
        if obj.id in ("antonio", "antonio_de_novo", "responder_antonio"):
            self.act_note(antonio.send(w))
        elif obj.id == "pedido":
            o = w.market.get(obj.itens[0][1])
            if o is not None:
                self.act_note(self.answer(o))
        elif obj.id == "atravessador":
            from game.economy import sell
            self.act_note(sell(w, None))
        elif obj.id == "desmarcar":
            self.act_note(orders.cancel(w, obj.itens[0][1]))
        elif obj.app == "vitrine":
            ads = {tuple(a) for a in w.market.anuncios}
            for p in orders.products(w.inv):
                if (p["genetic"], p["tier"]) not in ads:
                    self.act_note(orders.toggle_ad(w, p["genetic"], p["tier"]))
        elif obj.app == "loja":
            for it in obj.itens:
                self.act_note(buy(w, it))
        self.g.step([], DT)
        self.g.scenes[-1].draw(self.g.canvas, self.g.hud)          # desenha o app aberto uma vez
        pc.app, pc.detail = None, None
        return self.press(pygame.K_ESCAPE)

    def answer(self, o) -> str:
        """Responde um pedido como um jogador razoável: entrega se dá, manda uma cor abaixo se tiver,
        compra o zip lock e marca para depois se for só isso, senão recusa."""
        w = self.w
        why = orders.missing(w, o)
        if not why:
            return orders.answer(w, o.id, "agora")
        lower = orders.lower_offer(w, o)
        if lower and not orders.missing(w, o, lower=True) and lower[1] >= 0.4:
            return orders.answer(w, o.id, "inferior")
        if "zip" in why:
            from game.config import SHOP_DELIVERY_HOURS
            later = [h for _, h in orders.slots(o, w.abs_hour) if h >= w.abs_hour + SHOP_DELIVERY_HOURS]
            if later and w.inv.money >= 8 + orders.MOTOBOY_FEE:
                buy(w, "ziplock")
                return orders.answer(w, o.id, later[0])
        return orders.answer(w, o.id, "recusar")

    def dialog(self, d) -> list:
        st = d.step
        if st is None or d.typing() or not d.started():
            return self.press(pygame.K_e)
        if "choices" in st:
            chs = st["choices"]
            prefer = [i for i, c in enumerate(chs) if c["ok"] and any(k in c["label"] for k in ("Vender", "Tenho", "Fechou", "Valeu"))]
            ok = [i for i, c in enumerate(chs) if c["ok"]]
            d.sel = (prefer or ok or [0])[0]
            self.r.note(self.w.abs_hour, "evento", f"{d.enc.kind}: {chs[d.sel]['label']}")
        return self.press(pygame.K_e)

    # ---------- laço ----------
    def run(self, max_frames: int = 400_000) -> Resultado:
        from game.demo import DemoEndScene
        from game.dialogo import DialogScene
        from game.historia import HistoriaScene
        from game.inspecao import InspectScene
        from game.pc import PCScene
        g, gs = self.g, self.gs
        insp_t = 0
        last_day = 0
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
                elif isinstance(top, HistoriaScene):
                    evs = self.press(pygame.K_e) if frame % 20 == 0 else []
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
                g.step(evs, DT)
                for mid in self.w.stats.get("metas", []):
                    self.r.metas.setdefault(mid, self.w.abs_hour)
                if self.w.clock.day != last_day:
                    last_day = self.w.clock.day
                    self.r.dinheiro_dia[last_day] = round(self.w.inv.money)
                pay = self.salario.get(self.w.clock.day)
                if pay and self.w.clock.hour >= 8:
                    self.w.inv.money += pay
                    self.salario.pop(self.w.clock.day)
                    self.r.note(self.w.abs_hour, "evento", f"salário +$ {pay}")
            else:
                self.r.erro = "não chegou no fim da demo (limite de quadros)"
        except Exception as e:                                  # o bot existe para achar isto
            import traceback
            self.r.erro = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        finally:
            self.undo()
        self.r.cenario = self.cenario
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


def buracos(r: Resultado, minimo: int = 4) -> list[tuple[int, int, str]]:
    """Trechos de dia (7h-23h) com pelo menos `minimo` horas seguidas sem ação nem evento: (início, horas, motivo)."""
    out, start, why = [], None, ""
    last = max(r.horas) if r.horas else 0
    for t in range(24, last + 1):
        h = r.horas.get(t)
        idle = (not h or (not h["acao"] and not h["evento"])) and t % 24 not in NIGHT
        if idle and start is None:
            start, why = t, (h["texto"] if h else "")
        if not idle and start is not None:
            if t - start >= minimo:
                out.append((start, t - start, why))
            start = None
    return out


def resumo_texto(rs: list[Resultado]) -> str:
    lines = []
    for r in rs:
        lines.append(f"[{r.cenario}] semente {r.seed}: " + ("ERRO " + r.erro.splitlines()[0] if r.erro else "chegou no fim"))
        for day in range(1, DEMO_DAYS + 1):
            lines.append(f"  dia {day}  {tira(r, day)}  $ {r.dinheiro_dia.get(day, '-')}")
        for k, v in r.fim.items():
            lines.append(f"  {k}: {v}")
        for mid, hh in r.metas.items():
            lines.append(f"  meta {mid}: dia {hh // 24} {hh % 24:02d}h")
        for hh, txt in r.travou:
            lines.append(f"  TRAVOU dia {hh // 24} {hh % 24:02d}h: {txt}")
        for start, n, why in buracos(r):
            lines.append(f"  buraco dia {start // 24} {start % 24:02d}h, {n} h: {why}")
    return "\n".join(lines)


CORES = {"A": (92, 184, 92), "E": (242, 201, 76), ".": (196, 84, 72), "z": (38, 44, 74)}
NOMES = {"atual": "Jogo de hoje", "rico": "Com $ 2000 no bolso (só para ver o ritmo)"}


def desenhar_mapa(rs: list[Resultado], path: Path) -> None:
    """PNG com uma faixa de 24 horas por dia, para cada resultado: verde = o jogador fez algo,
    amarelo = aconteceu algo (pedido, correio, porta), vermelho = buraco de dia, azul = madrugada parada."""
    from game import ui
    cell, left, top = 16, 64, 34
    block = top + 7 * cell + 18
    w, h = left + 24 * cell + 12, 30 + block * len(rs) + 34
    img = pygame.Surface((w, h))
    img.fill((24, 20, 28))
    ui.text(img, "Mapa dos 7 dias (bot jogando a demo)", (8, 8), ui.GOLD)
    y = 30
    for r in rs:
        ui.text(img, NOMES.get(r.cenario, r.cenario), (8, y + 4), ui.CREAM)
        for hh in range(0, 24, 3):
            ui.text(img, f"{hh}h", (left + hh * cell, y + 18), ui.SOFT)
        for day in range(1, DEMO_DAYS + 1):
            yy = y + top + (day - 1) * cell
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
