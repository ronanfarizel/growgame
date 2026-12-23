"""Estado do quarto: vasos, luz, móveis, relógio, inventário e a história (roteiro, contatos, dívida). Sem desenho."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from game.clock import Clock, light_on
from game.config import (POT_SLOTS, GENETICS, LAMP_HOURS, PLAYER_START, WINDOW_PHOTOPERIOD,
                         TIER_NAMES, SOIL_CYCLES, REGADOR_CABE, START_POTS, LAMPS,
                         PLANT_DEATH_FROM_DAY, FIM_DO_DIA, GAME_MINUTES_PER_SECOND)
from game import antonio, atravessador, casa, contatos, cure, divida, encounters, inventario, momentos, planta, pragas, sindico, orders, roteiro
from game.economy import Inventory
from game.orders import Market
from game.plant import LOW, SECA, Plant


VASO_RAIO = 0.34          # do centro do vaso até o centro dos pés: passa entre dois vasos lado a lado e no canto de um móvel


@dataclass
class Pot:
    col: int
    row: int
    plant: Plant | None = None
    soil: str | None = None        # None = vaso vazio; "vegetal" ou "super"
    soil_cycles: int = 0           # colheitas que a terra ainda aguenta
    lamp: int = 0                  # a luz deste vaso: 0 janela, 1 HPS, 2 LED (sempre uma lâmpada para uma planta)

    def to_dict(self) -> dict:
        return {"col": self.col, "row": self.row, "plant": self.plant.to_dict() if self.plant else None,
                "soil": self.soil, "soil_cycles": self.soil_cycles,
                "lamp": self.lamp}

    @classmethod
    def from_dict(cls, d: dict) -> "Pot":
        plant = Plant.from_dict(d["plant"]) if d.get("plant") else None
        if "soil" not in d:            # save antigo: o vaso já tinha terra
            return cls(d["col"], d["row"], plant, "vegetal", 1)
        return cls(d["col"], d["row"], plant, d["soil"], d.get("soil_cycles", 0),
                   d.get("lamp", 0))


def new_stats() -> dict:
    return {"colheitas": 0, "colhido_g": 0.0, "vendas": 0, "vendido_g": 0.0, "faturado": 0.0,
            "colheu_azul": False,            # libera o varal de cura na Loja
            "clientes": 0}                   # pedidos do DarkChat entregues e pagos (o primeiro tem cena)


class World:
    def __init__(self) -> None:
        self.clock = Clock()
        self.inv = Inventory()
        self.pots: list[Pot] = [Pot(*s) for s in POT_SLOTS[:START_POTS]]
        self.player_pos = list(PLAYER_START)
        self.market = Market()
        self.events: list[str] = []      # mensagens da Feira e do correio para o HUD (não vão para o save)
        self.enc: dict = {"last": {}, "seen": []}   # encontros no quarto: quando cada um veio por último
        self.pending_encounter: str | None = None   # alguém batendo na porta (a cena de jogo abre o diálogo)
        self.stats = new_stats()                    # para o resumo (fim da demo)
        self.antonio = antonio.new_state()          # o começo: comprar o tijolinho no DarkChat
        self.contatos = contatos.new_state()        # DarkChat: Vitin, Antonio, Atravessador Sinistro
        self.atrav = atravessador.new_state()
        self.divida = divida.new_state()            # a fatura do cartão (desafio único)
        self.roteiro = roteiro.new_state()          # a história dos dias 0 a 3 (missões)
        self.dormindo = False               # roteiro.dormir: o relógio pode passar das 5h
        self.para_as_5 = True               # acordado, o tempo para às 5h (os testes antigos desligam)
        self.entregue: list[str] = []               # compras que o Antonio acabou de trazer (bate na porta)

    def note_sale(self, grams: float, money: float) -> None:
        self.stats["vendas"] += 1
        self.stats["vendido_g"] = round(self.stats["vendido_g"] + grams, 1)
        self.stats["faturado"] = round(self.stats["faturado"] + money, 2)

    @property
    def abs_hour(self) -> int:
        """Hora absoluta (dia * 24 + hora): a régua de tempo dos pedidos e entregas."""
        return self.clock.day * 24 + self.clock.hour

    # ---------- espaço ----------
    @property
    def planta(self) -> planta.Planta:
        """Onde fica cada coisa na casa de agora (game/planta.py)."""
        return planta.de(self)

    def inside(self, c: int, r: int) -> bool:
        return 0 <= c < self.planta.cols and 0 <= r < self.planta.rows

    def object_at(self, c: int, r: int):
        for p in self.pots:
            if (p.col, p.row) == (c, r):
                return p
        pl = self.planta
        if (c, r) == pl.mesa:
            return "pc"
        if (c, r) in pl.cama:
            return "cama"
        if (c, r) == pl.cadeira:
            return "cadeira"
        if (c, r) == pl.ventilador:
            return "ventilador"
        return pl.moveis.get((c, r))

    def blocked(self, c: int, r: int) -> bool:
        return not self.inside(c, r) or self.object_at(c, r) is not None

    def bate(self, x: float, y: float, r: float = 0.25) -> bool:
        """Os pés em (x, y) encostam em parede, móvel ou vaso? O vaso é redondo: entre dois na diagonal dá para passar."""
        for ox in (-r, r):
            for oy in (-r, r):
                c, l = math.floor(x + ox), math.floor(y + oy)
                if self.blocked(c, l) and not isinstance(self.object_at(c, l), Pot):
                    return True
        return any(math.dist((x, y), (p.col + 0.5, p.row + 0.5)) < VASO_RAIO - 1e-6 for p in self.pots)

    def anda(self, x: float, y: float, dx: float, dy: float) -> tuple[float, float]:
        """Um passo: desliza nas paredes e móveis (por eixo) e em volta dos vasos."""
        for mx, my in ((dx, 0.0), (0.0, dy)):
            nx, ny = x + mx, y + my
            for p in self.pots:
                cx, cy = p.col + 0.5, p.row + 0.5
                d = math.dist((nx, ny), (cx, cy))
                if 0 < d < VASO_RAIO:                       # empurra para fora do vaso
                    nx, ny = cx + (nx - cx) / d * VASO_RAIO, cy + (ny - cy) / d * VASO_RAIO
            if not self.bate(nx, ny):
                x, y = nx, ny
        return x, y

    def interactables(self) -> list[tuple[int, int]]:
        return [(p.col, p.row) for p in self.pots] + [self.planta.mesa, self.planta.cama[0]]

    @property
    def lamp_level(self) -> int:
        """A melhor luz do quarto. Cada vaso tem a sua (Pot.lamp)."""
        return max((p.lamp for p in self.pots), default=0)

    @lamp_level.setter
    def lamp_level(self, nivel: int) -> None:       # todos os vasos de uma vez (save antigo e testes)
        for p in self.pots:
            p.lamp = nivel

    @property
    def luz_garantida(self) -> int:
        """A luz que qualquer vaso já dá: a cor que ele consegue entregar plantando em qualquer um."""
        return min((p.lamp for p in self.pots), default=0)

    def pede_cena(self, nome: str) -> None:
        """Um momento-chave aconteceu: a tela mostra a cena animada (game/cenas_vivas.py), uma vez por jogo."""
        if nome not in self.stats.setdefault("vivas_vistas", []) and nome not in self.stats.setdefault("vivas", []):
            self.stats["vivas"].append(nome)

    def instala_lampada(self, nivel: int) -> None:
        """Uma lâmpada, uma planta. A LED entra no vaso que já tinha HPS; a HPS vai para o vaso sem lâmpada, ou fica
        guardada para o próximo vaso."""
        alvos = [p for p in self.pots if p.lamp < nivel]
        if not alvos:
            return
        pot = max(alvos, key=lambda p: p.lamp)
        antiga, pot.lamp = pot.lamp, nivel
        if nivel == 1:
            self.pede_cena("luz" if self.stats.get("despejo") else "luzape")
        while antiga:                                   # a que saiu desce para o vaso com a luz mais fraca, e assim por diante
            pior = min((p for p in self.pots if p.lamp < antiga), key=lambda p: p.lamp, default=None)
            if pior is None:
                self.guarda_lampada(antiga)
                break
            antiga, pior.lamp = pior.lamp, antiga

    GUARDADAS = {3: "quantum_guardada", 2: "led_guardada", 1: "hps_guardada"}      # no inventário: inventario.LAMPADAS

    @property
    def lampada_guardada(self) -> int:
        """A melhor lâmpada sobrando, à espera do próximo vaso (0 = nenhuma)."""
        return next((n for n, k in self.GUARDADAS.items() if self.stats.get(k)), 0)

    @property
    def has_lamp(self) -> bool:
        return self.lamp_level >= 1

    def lugares_do_vaso(self, mudando: Pot | None = None) -> list[tuple[int, int]]:
        """Os tiles onde dá para pôr um vaso: os do sol da janela. Com lâmpada (guardada, ou no vaso que está mudando de
        lugar) ou com a janela fechada o sol não importa: qualquer canto do chão, menos o caminho da porta e o da janela."""
        if mudando is None and len(self.pots) >= casa.max_vasos(self):
            return []
        pl = self.planta
        com_luz = pl.passagem is not None and (casa.morou(self) or self.janela_fechada or (mudando.lamp if mudando else self.lampada_guardada))
        resto = [(c, r) for r in range(1, pl.rows) for c in range(1, pl.cols)
                 if (c, r) not in pl.janela_tiles and (c, r) not in pl.passagem] if com_luz else []
        if mudando:
            self.pots.remove(mudando)
        try:
            return [t for t in [*pl.janela_tiles, *resto] if self.object_at(*t) is None]
        finally:
            if mudando:
                self.pots.append(mudando)

    @property
    def janela_fechada(self) -> bool:
        return bool(self.stats.get("janela_fechada"))

    @property
    def luz_acesa(self) -> bool:
        """A luz do teto (interruptor do lado da porta). Só ilumina: a planta não liga para ela."""
        return bool(self.stats.get("luz_teto", True))

    def mexe_luz(self) -> None:
        self.stats["luz_teto"] = not self.luz_acesa

    def mexe_janela(self) -> str:
        """Abre ou fecha a janela com a cortina. Fechada não entra sol: some a luz do piso e a marcação do lugar do vaso."""
        self.stats["janela_fechada"] = not self.janela_fechada
        return "Janela fechada" if self.janela_fechada else "Janela aberta"

    def no_escuro(self, pot: Pot) -> bool:
        """Sem lâmpada e sem sol: a planta cresce pela metade."""
        return not pot.lamp and (self.janela_fechada or not (casa.morou(self) or (pot.col, pot.row) in (*self.planta.janela_tiles, (1, 1))))      # (1, 1): save antigo

    def muda_vaso(self, pot: Pot, c: int, r: int) -> str:
        """Leva um vaso para outro canto (a planta e a estrutura vão junto)."""
        if (c, r) not in self.lugares_do_vaso(pot):
            return "Aqui não dá."
        pot.col, pot.row = c, r
        return "Vaso no lugar novo."

    def guarda_lampada(self, nivel: int, n: int = 1) -> None:
        k = self.GUARDADAS[nivel]
        self.stats[k] = max(0, self.stats.get(k, 0) + n)

    def usa_lampada(self, nivel: int, pot: Pot) -> str:
        """Da mão para o vaso; a que estava lá volta para o inventário."""
        nome, antiga = LAMPS[nivel]["nome"], pot.lamp
        if antiga == nivel:
            return f"Esse vaso já tem {nome}."
        self.guarda_lampada(nivel, -1)
        if antiga:
            self.guarda_lampada(antiga)
        pot.lamp = nivel
        return f"{nome} no vaso." + (f" A {LAMPS[antiga]['nome']} voltou pro inventário." if antiga else " Sem precisar de sol: R muda de lugar.")

    def guarda_vaso(self, pot: Pot) -> str:
        """Tira do chão um vaso sem planta: vaso e lâmpada ficam com ele, a terra se perde."""
        if pot not in self.pots or pot.plant is not None:
            return "Esse vaso tem planta."
        self.pots.remove(pot)
        if pot.lamp:
            self.guarda_lampada(pot.lamp)
        self.inv.vasos += 1
        self.stats["vasos_guardados"] = self.stats.get("vasos_guardados", 0) + 1       # o guia não manda pôr de volta
        return ("Vaso e lâmpada no inventário." if pot.lamp else "Vaso no inventário.") + (" A terra ficou." if pot.soil else "")

    def por_vaso(self, c: int, r: int) -> str:
        """Põe no chão um vaso que está na mão."""
        if self.inv.vasos <= 0:
            return "Sem vaso na mão."
        if (c, r) not in self.lugares_do_vaso():
            return "Aqui não bate sol. Só com lâmpada." if (c, r) in self.planta.escuro else "Aqui não dá."
        self.inv.vasos -= 1
        self.stats["vasos_guardados"] = min(self.stats.get("vasos_guardados", 0), self.inv.vasos)
        self.add_pot((c, r))
        lamp = self.pots[-1].lamp
        return "Vaso no lugar" + (f", com a {LAMPS[lamp]['nome']}" if lamp else "") + ". Agora a terra."

    def lugares_automaticos(self) -> list[tuple[int, int]]:
        pl = self.planta
        return list(dict.fromkeys(pl.vasos + pl.janela_tiles))[:casa.max_vasos(self)]

    def add_pot(self, lugar: tuple[int, int] | None = None) -> None:
        used = {(p.col, p.row) for p in self.pots}
        for slot in [lugar] if lugar else self.lugares_automaticos():
            if slot not in used:
                pot = Pot(*slot)
                pot.lamp = self.lampada_guardada            # sobrou uma da troca por outra melhor
                if pot.lamp:
                    self.guarda_lampada(pot.lamp, -1)
                self.pots.append(pot)
                return

    # ---------- luz e tempo ----------
    @property
    def light_period(self) -> int:
        """Horas de luz por dia, só para o desenho: a lâmpada (LAMP_HOURS) ou, sem lâmpada, o dia lá fora."""
        return LAMP_HOURS if self.lamp_level >= 1 else WINDOW_PHOTOPERIOD

    @property
    def lamp_on(self) -> bool:
        """Tem luz agora (lâmpada acesa ou, sem lâmpada, dia na janela). Só visual: a planta cresce pelo tempo."""
        return light_on(self.clock.hour, self.light_period)

    def na_janela(self) -> bool:
        """Planta na luz da janela: mais suscetível a pragas (quando as pragas entrarem no jogo)."""
        return self.luz_garantida == 0

    @property
    def parado(self) -> bool:
        """5 da manhã e ele não dormiu: o tempo para até ele ir pra cama (o dia só vira dormindo)."""
        return self.para_as_5 and not self.dormindo and self.clock.minutes == FIM_DO_DIA * 60

    def update(self, real_seconds: float, speed: int = 1) -> None:
        start_hour_abs = self.clock.day * 24 + self.clock.hour
        if self.para_as_5 and not self.dormindo:    # acordado, o relógio não passa das 5h
            now = self.clock.day * 1440 + self.clock.minutes
            limite = (self.clock.day + (1 if self.clock.minutes > FIM_DO_DIA * 60 else 0)) * 1440 + FIM_DO_DIA * 60
            falta = max(0.0, limite - now)
            if falta <= 1e-6:
                return
            cap = falta / (GAME_MINUTES_PER_SECOND * max(speed, 1))
            if real_seconds >= cap:                 # chega às 5h em ponto e para
                hours = int(limite // 60 - now // 60)
                self.clock.minutes = FIM_DO_DIA * 60
                self.clock.day = limite // 1440
                self._ticks(start_hour_abs, hours)
                return
        hours = self.clock.advance(real_seconds, speed)
        self._ticks(start_hour_abs, hours)

    def _ticks(self, start_hour_abs: int, hours: int) -> None:
        for i in range(1, hours + 1):
            self.tick_hour(start_hour_abs + i)

    def tick_hour(self, now: int) -> None:
        """Uma hora de jogo passou (now = hora absoluta que acabou de começar)."""
        can_die = now // 24 >= PLANT_DEATH_FROM_DAY
        for p in self.pots:
            if p.plant:
                p.plant.tick_hour(p.lamp, can_die, self.no_escuro(p), segura=self.para_as_5)
        self.events += pragas.tick(self, now)
        self.events += cure.tick(self)
        self.events += divida.tick(self, now)
        self.events += antonio.tick(self, now)
        self.events += atravessador.tick(self, now)
        self.events += orders.tick(self, now)
        from game import despejo
        self.events += despejo.tick(self, now)
        self.events += roteiro.tick(self, now)
        self.events += momentos.tick(self, now)
        self.events += sindico.tick(self, now)
        self.pending_encounter = self.pending_encounter or encounters.tick(self, now)

    # ---------- ações ----------
    def crumble_prensado(self, rnd: random.Random | None = None) -> tuple[int, str]:
        """Dichava um pedaço do prensado (e fuma o resto): solta 2 ou 3 sementes. Devolve (sementes, mensagem)."""
        if self.inv.prensado <= 0:
            return 0, "Acabou o prensado."
        rnd = rnd or random.Random(self.clock.day * 100 + self.inv.prensado)
        n = rnd.choice((2, 3))
        self.inv.prensado -= 1
        self.inv.seeds["prensado"] = self.inv.seeds.get("prensado", 0) + n
        if self.inv.prensado_lacrado > 0:            # abriu o tijolinho: o saco grande fica (as 10 g da 1ª colheita)
            self.inv.prensado_lacrado -= 1
        if roteiro.etapa(self) == "fumar" and "saco" not in self.stats:
            self.stats["saco"] = "vazio"             # item único: leva a 1ª colheita para o Atravessador
            self.events.append("O tijolinho veio num saco zip lock grande. Vou guardar.")
        return n, f"+{n} semente{'s' if n > 1 else ''} do prensado"

    def _spend_soil(self, pot: Pot) -> str:
        """A planta saiu do vaso: a terra perde uma colheita. Devolve o aviso se ela cansou."""
        pot.soil_cycles = max(0, pot.soil_cycles - 1)
        if pot.soil_cycles == 0:
            pot.soil = None
            return " · A terra cansou: troque."
        return ""

    def _fill_soil(self, pot: Pot, qual: str) -> str:
        inv = self.inv
        if pot.plant is not None:
            return "O vaso já está ocupado."
        if pot.soil:
            return f"O vaso já tem terra ({pot.soil_cycles} colheita{'s' if pot.soil_cycles > 1 else ''})."
        if qual == "super_solo" and inv.super_solo > 0:
            inv.super_solo -= 1
            kind, name = "super", "super solo"
        elif qual == "terra" and inv.terra > 0:
            inv.terra -= 1
            kind, name = "vegetal", "terra vegetal"
        else:
            return "Sem terra. Compre no PC (Grow)."
        pot.soil, pot.soil_cycles = kind, SOIL_CYCLES[kind]
        return f"Encheu o vaso com {name}."

    def use_tool(self, tool: str, pot: Pot) -> str:
        pl = pot.plant
        if tool in inventario.TERRAS:
            return self._fill_soil(pot, tool)
        if tool in inventario.LAMPADAS:
            return self.usa_lampada(inventario.LAMPADAS[tool], pot)
        if tool.startswith("semente:"):
            gen = tool.split(":", 1)[1]
            if pl is not None:
                return "O vaso já está ocupado."
            if not pot.soil:
                return "Vaso sem terra. Coloque terra antes."
            if self.inv.seeds.get(gen, 0) <= 0:
                if GENETICS[gen].get("unica"):
                    return "Essa só a Dona Marta tem."
                if GENETICS[gen]["preco_semente"] is None:
                    return "Sem sementes. Dichave o prensado."
                return f"Sem sementes {GENETICS[gen]['nome']}. Compre no PC."
            self.inv.seeds[gen] -= 1
            pot.plant = Plant(gen, water=SECA)
            return f"Plantou {GENETICS[gen]['nome']}."
        if pl is None:
            return "Vaso sem terra. Coloque terra antes." if not pot.soil else "Vaso vazio. Escolha uma semente."
        if tool in ("flor", "flor_zip"):
            return "Embale na escrivaninha ou venda no DarkChat."
        if tool == "saco":
            return "Saco grande: guarde pra colheita."
        if tool == "tesoura" and not pl.alive:
            return "Essa planta morreu. Use a mão para tirar."
        if tool in ("mao", "tesoura"):
            if pl.harvestable:
                if not self.inv.tesoura:
                    return "Precisa da tesoura de poda (Loja)."
                ambar = pl.stage == "passou"          # "ambar" no lote = colhida passada (nome antigo, vale no save)
                grams, stars = pl.harvest()
                lot = {"genetic": pl.genetic, "grams": grams, "stars": stars}
                if ambar:
                    lot["ambar"] = True               # passou do ponto: efeito mais pesado
                self.inv.harvest.append(lot)
                self.stats["colheitas"] += 1
                if self.stats["colheitas"] == 1:
                    self.pede_cena("colheita")
                if self.stats["colheitas"] == 1 and roteiro.livre(self):   # no roteiro o aviso é no dia 3
                    self.events.append("App novo no PC: Vitrine. Anuncie o que colheu e o DarkChat começa a pedir.")
                if stars >= 3:
                    self.stats["colheu_azul"] = True
                self.stats["colhido_g"] = round(self.stats["colhido_g"] + grams, 1)
                pot.plant = None
                when = " · passou do ponto" if ambar else ""
                return f"Colheu {grams:.0f} g {TIER_NAMES[stars]}{when}" + self._spend_soil(pot)
            if not pl.alive:
                pot.plant = None
                return "Tirou a planta morta do vaso" + self._spend_soil(pot)
            if pl.trichomes() == "transparente":
                return "Tricoma ainda transparente: espere ficar âmbar."
            if pl.trichomes() == "leitoso":
                return "Tricoma leitoso: quase! Durma, e ela amanhece âmbar."
            return "Ainda não está pronta."
        if not pl.alive:
            return "Essa planta morreu. Use a mão para tirar."
        if tool == "neem":
            return pragas.passar_neem(self, pot)
        if tool == "regador":
            if self.inv.agua <= 0:
                return "Regador vazio: encha na pia."
            if not pl.give_water():
                return "A terra ainda tá molhada."
            self.inv.agua -= 1
            return "Regou."
        return ""

    # ---------- save ----------
    def to_dict(self) -> dict:
        return {
            "versao": 4,
            "clock": self.clock.to_dict(),
            "inv": self.inv.to_dict(),
            "pots": [p.to_dict() for p in self.pots],
            "antonio": self.antonio,
            "contatos": self.contatos,
            "atrav": self.atrav,
            "divida": self.divida,
            "roteiro": self.roteiro,
            "entregue": self.entregue,
            "player_pos": list(self.player_pos),
            "market": self.market.to_dict(),
            "enc": self.enc,
            "pending_encounter": self.pending_encounter,
            "stats": self.stats,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "World":
        w = cls()
        w.clock = Clock(**d["clock"])
        w.inv = Inventory(**{k: v for k, v in d["inv"].items() if k in Inventory.__dataclass_fields__})
        w.inv.money += sum(d["inv"].get(k, 0) * v for k, v in (("fert", 20), ("fert_premium", 50)))   # saiu do jogo
        w.pots = [Pot.from_dict(p) for p in d["pots"]]
        if "lamp_level" in d:                 # save antigo: uma lâmpada valia para todos os vasos
            w.lamp_level = d["lamp_level"]
        w.antonio = {**antonio.new_state(), **d.get("antonio", {"etapa": 3})}   # save antigo: já conhecia
        w.player_pos = list(d["player_pos"])
        if "market" in d:
            w.market = Market.from_dict(d["market"])
            adubo = {"adubo": 20, "adubo_premium": 50}       # save de quando a Loja vendia adubo: o dinheiro volta
            w.inv.money += sum(adubo.get(x["item"], 0) for x in w.market.deliveries)
            w.market.deliveries = [x for x in w.market.deliveries if x["item"] not in adubo]
        w.enc = d.get("enc", {"last": {}, "seen": []})
        w.pending_encounter = d.get("pending_encounter")
        if "regador" not in d["inv"]:            # save de quando o regador vinha de graça
            etapa = (d.get("roteiro") or {}).get("etapa", "livre")
            w.inv.regador = etapa not in roteiro.IDS[:roteiro.IDS.index("dormir0")]
            w.inv.agua = REGADOR_CABE if w.inv.regador else 0
        w.stats = {**new_stats(), **d.get("stats", {})}
        if "clientes" not in d.get("stats", {}):    # save de antes das cenas da venda e da vassoura: o que já passou não volta
            passou = ["venda"] * (w.clock.day >= 3) + ["vassoura"] * (w.clock.dia - w.stats.get("oleo", {}).get("dia", -99) in range(2, 90))
            w.stats["vivas_vistas"] = w.stats.get("vivas_vistas", []) + passou
        w.contatos = {**contatos.new_state(), **d.get("contatos", {})}
        w.atrav = {**atravessador.new_state(), **d.get("atrav", {})}
        w.divida = {**divida.new_state(), **d.get("divida", {})}
        w.roteiro = d["roteiro"] if "roteiro" in d else roteiro.done_state()
        if "roteiro" not in d:                # antes do roteiro: os contatos já estão todos no DarkChat
            for cid in contatos.ORDEM:
                w.contatos[cid]["on"] = True
        w.entregue = list(d.get("entregue", []))
        if d.get("versao", 1) < 4:            # antes da economia nova: sem cor roxa (dourada era 4), sem roteiro
            for lot in w.inv.harvest:
                if lot.get("stars") == 4:
                    lot["stars"] = 5
            w.inv.tesoura = True
        if d.get("versao", 1) < 2:            # save do cômodo antigo (8x8): vasos vão para o canto do quarto
            for p, slot in zip(w.pots, POT_SLOTS):
                p.col, p.row = slot
            w.pots = w.pots[:len(POT_SLOTS)]
            w.player_pos = list(PLAYER_START)
        planta.arruma_vasos(w)                # save de quando o quartinho tinha a planta do apê
        if not w.inside(*(math.floor(v) for v in w.player_pos)):
            w.player_pos = list(w.planta.comeco)
        return w
