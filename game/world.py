"""Estado do quarto: vasos, luz, timer, móveis, relógio e inventário. Sem desenho aqui."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from game.clock import Clock, light_on
from game.config import (ROOM_COLS, ROOM_ROWS, POT_SLOTS, SWITCH_POS, LAMPS, LAMP_CENTER, GENETICS,
                         BED_TILES, DESK_POS, CHAIR_POS, FAN_POS, PLAYER_START, WINDOW_PHOTOPERIOD, HAND_HARVEST_GRAMS,
                         TIER_NAMES, VARAL_POS)
from game import cure, encounters, orders
from game.economy import Inventory
from game.orders import Market
from game.plant import Plant


@dataclass
class Pot:
    col: int
    row: int
    plant: Plant | None = None


def new_stats() -> dict:
    return {"colheitas": 0, "colhido_g": 0.0, "vendas": 0, "vendido_g": 0.0, "faturado": 0.0}


class World:
    def __init__(self) -> None:
        self.clock = Clock()
        self.inv = Inventory()
        self.photoperiod = 18
        self.lamp_level = 0
        self.pots: list[Pot] = [Pot(*POT_SLOTS[0])]
        self.player_pos = list(PLAYER_START)
        self.market = Market()
        self.events: list[str] = []      # mensagens da Feira e do correio para o HUD (não vão para o save)
        self.enc: dict = {"last": {}, "seen": []}   # encontros no quarto: quando cada um veio por último
        self.pending_encounter: str | None = None   # alguém batendo na porta (a cena de jogo abre o diálogo)
        self.stats = new_stats()                    # para o resumo (fim da demo)
        self.varal: list = []                       # lotes no varal de cura: [{"genetic", "grams", "stars", "hours"}]

    def note_sale(self, grams: float, money: float) -> None:
        self.stats["vendas"] += 1
        self.stats["vendido_g"] = round(self.stats["vendido_g"] + grams, 1)
        self.stats["faturado"] = round(self.stats["faturado"] + money, 2)

    @property
    def abs_hour(self) -> int:
        """Hora absoluta (dia * 24 + hora): a régua de tempo dos pedidos e entregas."""
        return self.clock.day * 24 + self.clock.hour

    # ---------- espaço ----------
    def inside(self, c: int, r: int) -> bool:
        return 0 <= c < ROOM_COLS and 0 <= r < ROOM_ROWS

    def object_at(self, c: int, r: int):
        for p in self.pots:
            if (p.col, p.row) == (c, r):
                return p
        if (c, r) == DESK_POS:
            return "pc"
        if (c, r) == SWITCH_POS and self.has_timer:
            return "timer"
        if (c, r) in BED_TILES:
            return "cama"
        if (c, r) == CHAIR_POS:
            return "cadeira"
        if (c, r) == FAN_POS:
            return "ventilador"
        if (c, r) == VARAL_POS and self.inv.varal:
            return "varal"
        return None

    def blocked(self, c: int, r: int) -> bool:
        return not self.inside(c, r) or self.object_at(c, r) is not None

    def interactables(self) -> list[tuple[int, int]]:
        return ([(p.col, p.row) for p in self.pots] + [DESK_POS] + ([SWITCH_POS] if self.has_timer else [])
                + ([VARAL_POS] if self.inv.varal else []))

    def add_pot(self) -> None:
        used = {(p.col, p.row) for p in self.pots}
        for slot in POT_SLOTS:
            if slot not in used:
                self.pots.append(Pot(*slot))
                return

    # ---------- luz e tempo ----------
    @property
    def has_timer(self) -> bool:
        """O poste do timer vem junto com a primeira lâmpada."""
        return self.lamp_level >= 1

    @property
    def light_period(self) -> int:
        """Horas de luz por dia: o timer da lâmpada ou, sem lâmpada, o dia lá fora (12/12)."""
        return self.photoperiod if self.has_timer else WINDOW_PHOTOPERIOD

    @property
    def lamp_on(self) -> bool:
        """Tem luz agora (lâmpada acesa ou, sem lâmpada, dia na janela)."""
        return light_on(self.clock.hour, self.light_period)

    @property
    def light_source(self) -> int:
        """De onde vem a luz das plantas: 0 janela, 1 HPS, 2 LED."""
        return self.lamp_level if self.has_timer else 0

    def light_power_at(self, c: int, r: int) -> float:
        if not self.has_timer:
            return LAMPS[0]["potencia"]
        dist = math.dist((c + 0.5, r + 0.5), LAMP_CENTER)
        return LAMPS[self.lamp_level]["potencia"] * max(0.6, 1 - 0.1 * dist)

    def update(self, real_seconds: float, speed: int = 1) -> None:
        start_hour_abs = self.clock.day * 24 + self.clock.hour
        hours = self.clock.advance(real_seconds, speed)
        for i in range(1, hours + 1):
            hour = (start_hour_abs + i) % 24
            on = light_on(hour, self.light_period)
            for p in self.pots:
                if p.plant:
                    p.plant.tick_hour(on, self.light_power_at(p.col, p.row), self.light_period, self.light_source)
            self.events += cure.tick(self)
            self.events += orders.tick(self, start_hour_abs + i)
            self.pending_encounter = self.pending_encounter or encounters.tick(self, start_hour_abs + i)

    # ---------- ações ----------
    def toggle_timer(self) -> str:
        self.photoperiod = 12 if self.photoperiod == 18 else 18
        return f"Timer da lâmpada: {self.photoperiod}/{24 - self.photoperiod}" + (
            " (floração)" if self.photoperiod == 12 else " (vegetativo)")

    def crumble_prensado(self, rnd: random.Random | None = None) -> tuple[int, str]:
        """Dichava um pedaço do prensado (e fuma o resto): solta 1-2 sementes. Devolve (sementes, mensagem)."""
        if self.inv.prensado <= 0:
            return 0, "Acabou o prensado."
        rnd = rnd or random.Random(self.clock.day * 100 + self.inv.prensado)
        n = 2 if self.inv.prensado == 1 and self.inv.seeds.get("prensado", 0) == 0 else rnd.choice((1, 1, 2))
        self.inv.prensado -= 1
        self.inv.seeds["prensado"] = self.inv.seeds.get("prensado", 0) + n
        return n, f"+{n} semente{'s' if n > 1 else ''} do prensado"

    def use_tool(self, tool: str, pot: Pot) -> str:
        pl = pot.plant
        if tool.startswith("semente:"):
            gen = tool.split(":", 1)[1]
            if pl is not None:
                return "O vaso já está ocupado."
            if self.inv.seeds.get(gen, 0) <= 0:
                if GENETICS[gen]["preco_semente"] is None:
                    return "Sem sementes. Dichave o prensado."
                return f"Sem sementes {GENETICS[gen]['nome']}. Compre no PC."
            self.inv.seeds[gen] -= 1
            pot.plant = Plant(gen)
            return f"Plantou {GENETICS[gen]['nome']}."
        if pl is None:
            return "Vaso vazio. Escolha uma semente."
        if tool == "mao":
            if pl.harvestable:
                grams, stars = pl.harvest(by_hand=not self.inv.tesoura)
                if not self.inv.tesoura:              # sem tesoura: arranca na mão e estraga parte das flores
                    grams = round(grams * HAND_HARVEST_GRAMS, 1)
                self.inv.harvest.append({"genetic": pl.genetic, "grams": grams, "stars": stars})
                self.stats["colheitas"] += 1
                self.stats["colhido_g"] = round(self.stats["colhido_g"] + grams, 1)
                pot.plant = None
                how = "com a tesoura" if self.inv.tesoura else "na mão (sem tesoura perde qualidade)"
                return f"Colheu {grams:.0f} g ★ {TIER_NAMES[stars]} {how}"
            if not pl.alive:
                pot.plant = None
                return "Tirou a planta morta do vaso."
            return "Ainda não está pronta."
        if not pl.alive:
            return "Essa planta morreu. Use a mão para tirar."
        if tool == "regador":
            pl.give_water()
            return "Regou." + (" Cuidado: encharcada!" if pl.water > 1.0 else "")
        if tool == "adubo":
            if self.inv.fert <= 0:
                return "Sem adubo. Compre no PC."
            self.inv.fert -= 1
            pl.give_nutrients()
            return "Adubou." + (" Cuidado: excesso queima!" if pl.nutrients > 1.0 else "")
        return ""

    # ---------- save ----------
    def to_dict(self) -> dict:
        return {
            "versao": 3,
            "clock": self.clock.to_dict(),
            "inv": self.inv.to_dict(),
            "photoperiod": self.photoperiod,
            "lamp_level": self.lamp_level,
            "pots": [{"col": p.col, "row": p.row, "plant": p.plant.to_dict() if p.plant else None}
                     for p in self.pots],
            "player_pos": list(self.player_pos),
            "market": self.market.to_dict(),
            "enc": self.enc,
            "pending_encounter": self.pending_encounter,
            "stats": self.stats,
            "varal": self.varal,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "World":
        w = cls()
        w.clock = Clock(**d["clock"])
        w.inv = Inventory(**d["inv"])
        w.photoperiod = d["photoperiod"]
        w.lamp_level = d["lamp_level"]
        w.pots = [Pot(p["col"], p["row"], Plant.from_dict(p["plant"]) if p["plant"] else None)
                  for p in d["pots"]]
        w.player_pos = list(d["player_pos"])
        if "market" in d:
            w.market = Market.from_dict(d["market"])
        w.enc = d.get("enc", {"last": {}, "seen": []})
        w.pending_encounter = d.get("pending_encounter")
        w.stats = {**new_stats(), **d.get("stats", {})}
        w.varal = d.get("varal", [])
        if d.get("versao", 1) < 2:            # save do cômodo antigo (8x8): vasos vão para o canto do quarto
            for p, slot in zip(w.pots, POT_SLOTS):
                p.col, p.row = slot
            w.pots = w.pots[:len(POT_SLOTS)]
            w.player_pos = list(PLAYER_START)
        return w
