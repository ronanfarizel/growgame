"""Estado do cômodo: vasos, lâmpada, timer, relógio e inventário. Sem desenho aqui."""
from __future__ import annotations

import math
from dataclasses import dataclass

from game.clock import Clock, light_on
from game.config import (ROOM_COLS, ROOM_ROWS, POT_SLOTS, TABLE_POS, SWITCH_POS, LAMPS,
                         LAMP_CENTER, GENETICS)
from game.economy import Inventory
from game.plant import Plant


@dataclass
class Pot:
    col: int
    row: int
    plant: Plant | None = None


class World:
    def __init__(self) -> None:
        self.clock = Clock()
        self.inv = Inventory()
        self.photoperiod = 18
        self.lamp_level = 1
        self.pots: list[Pot] = [Pot(*POT_SLOTS[0])]
        self.player_pos = [5.5, 5.5]

    # ---------- espaço ----------
    def inside(self, c: int, r: int) -> bool:
        return 0 <= c < ROOM_COLS and 0 <= r < ROOM_ROWS

    def object_at(self, c: int, r: int):
        for p in self.pots:
            if (p.col, p.row) == (c, r):
                return p
        if (c, r) == TABLE_POS:
            return "mesa"
        if (c, r) == SWITCH_POS:
            return "timer"
        return None

    def blocked(self, c: int, r: int) -> bool:
        return not self.inside(c, r) or self.object_at(c, r) is not None

    def interactables(self) -> list[tuple[int, int]]:
        return [(p.col, p.row) for p in self.pots] + [TABLE_POS, SWITCH_POS]

    def add_pot(self) -> None:
        used = {(p.col, p.row) for p in self.pots}
        for slot in POT_SLOTS:
            if slot not in used:
                self.pots.append(Pot(*slot))
                return

    # ---------- luz e tempo ----------
    @property
    def lamp_on(self) -> bool:
        return light_on(self.clock.hour, self.photoperiod)

    def light_power_at(self, c: int, r: int) -> float:
        dist = math.dist((c + 0.5, r + 0.5), LAMP_CENTER)
        return LAMPS[self.lamp_level]["potencia"] * max(0.6, 1 - 0.1 * dist)

    def update(self, real_seconds: float, speed: int = 1) -> None:
        start_hour_abs = self.clock.day * 24 + self.clock.hour
        hours = self.clock.advance(real_seconds, speed)
        for i in range(1, hours + 1):
            hour = (start_hour_abs + i) % 24
            on = light_on(hour, self.photoperiod)
            for p in self.pots:
                if p.plant:
                    p.plant.tick_hour(on, self.light_power_at(p.col, p.row), self.photoperiod)

    # ---------- ações ----------
    def toggle_timer(self) -> str:
        self.photoperiod = 12 if self.photoperiod == 18 else 18
        return f"Timer da lâmpada: {self.photoperiod}/{24 - self.photoperiod}" + (
            " (floração)" if self.photoperiod == 12 else " (vegetativo)")

    def use_tool(self, tool: str, pot: Pot) -> str:
        pl = pot.plant
        if tool.startswith("semente:"):
            gen = tool.split(":", 1)[1]
            if pl is not None:
                return "O vaso já está ocupado."
            if self.inv.seeds.get(gen, 0) <= 0:
                return f"Sem sementes {GENETICS[gen]['nome']}. Compre na mesa."
            self.inv.seeds[gen] -= 1
            pot.plant = Plant(gen)
            return f"Plantou {GENETICS[gen]['nome']}."
        if pl is None:
            return "Vaso vazio. Escolha uma semente (4/5)."
        if tool == "mao":
            if pl.harvestable:
                grams, stars = pl.harvest()
                self.inv.harvest.append({"genetic": pl.genetic, "grams": grams, "stars": stars})
                pot.plant = None
                return f"Colheu {grams:.0f} g " + "★" * stars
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
                return "Sem adubo. Compre na mesa."
            self.inv.fert -= 1
            pl.give_nutrients()
            return "Adubou." + (" Cuidado: excesso queima!" if pl.nutrients > 1.0 else "")
        return ""

    # ---------- save ----------
    def to_dict(self) -> dict:
        return {
            "versao": 1,
            "clock": self.clock.to_dict(),
            "inv": self.inv.to_dict(),
            "photoperiod": self.photoperiod,
            "lamp_level": self.lamp_level,
            "pots": [{"col": p.col, "row": p.row, "plant": p.plant.to_dict() if p.plant else None}
                     for p in self.pots],
            "player_pos": list(self.player_pos),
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
        return w
