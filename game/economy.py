"""Dinheiro, inventário, mercado (venda pelo PC) e loja (compras pelo PC)."""
from __future__ import annotations

import random
from dataclasses import dataclass, field, asdict

from game.config import (GENETICS, LAMPS, START_MONEY, START_SEEDS, START_FERT, START_PRENSADO,
                         FERT_PACK, FERT_PACK_PRICE, POT_PRICE, POT_SLOTS, STAR_PRICE)


@dataclass
class Inventory:
    money: float = START_MONEY
    seeds: dict = field(default_factory=lambda: dict(START_SEEDS))
    fert: int = START_FERT
    harvest: list = field(default_factory=list)     # [{"genetic", "grams", "stars"}]
    prensado: int = START_PRENSADO

    def harvest_grams(self) -> float:
        return sum(h["grams"] for h in self.harvest)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- mercado
def market_factor(day: int) -> float:
    """Humor do mercado no dia: entre 0,70 e 1,35, sorteado de forma fixa por dia (o save não muda isso)."""
    return round(0.70 + random.Random(day * 7919 + 17).random() * 0.65, 2)


def lot_price(lot: dict, day: int) -> float:
    """Preço por grama de um lote hoje."""
    return GENETICS[lot["genetic"]]["preco_g"] * STAR_PRICE[lot["stars"]] * market_factor(day)


def lot_value(lot: dict, day: int) -> float:
    return lot["grams"] * lot_price(lot, day)


def stash_value(inv: Inventory, day: int) -> float:
    return sum(lot_value(h, day) for h in inv.harvest)


def sell(world, index: int | None = None) -> str:
    """Vende um lote (pelo índice) ou tudo (index None). Devolve a mensagem."""
    inv, day = world.inv, world.clock.day
    if not inv.harvest:
        return "Nada para vender."
    lots = list(inv.harvest) if index is None else [inv.harvest[index]]
    value = sum(lot_value(h, day) for h in lots)
    grams = sum(h["grams"] for h in lots)
    for h in lots:
        inv.harvest.remove(h)
    inv.money += value
    return f"Vendeu {grams:.0f} g por $ {value:.0f}"


# ---------------------------------------------------------------- loja
def shop_items(world) -> list[dict]:
    """Itens da loja no estado atual. Cada um tem rótulo, descrição, preço e se está disponível."""
    items = []
    for gen, info in GENETICS.items():
        if info["preco_semente"] is None:
            continue
        items.append({"id": f"semente:{gen}", "rotulo": f"Semente {info['nome']}",
                      "desc": f"Veg {info['veg_dias']:g} d · Flor {info['flor_dias']:g} d · até ~{info['rend_base']:.0f} g",
                      "preco": info["preco_semente"], "ok": True})
    items.append({"id": "adubo", "rotulo": f"Adubo x{FERT_PACK}", "desc": "Cada uso: +40% de nutrientes",
                  "preco": FERT_PACK_PRICE, "ok": True})
    full = len(world.pots) >= len(POT_SLOTS)
    items.append({"id": "vaso", "rotulo": f"Vaso extra ({len(world.pots)}/{len(POT_SLOTS)})",
                  "desc": "Canto cheio" if full else "Cultive mais uma planta",
                  "preco": POT_PRICE, "ok": not full})
    nxt = world.lamp_level + 1
    if nxt in LAMPS:
        extra = " · vem com timer" if world.lamp_level == 0 else ""
        items.append({"id": "lampada", "rotulo": LAMPS[nxt]["nome"],
                      "desc": f"Luz {LAMPS[nxt]['potencia']:.2f} (hoje {LAMPS[world.lamp_level]['potencia']:.2f}){extra}",
                      "preco": LAMPS[nxt]["preco"], "ok": True})
    return items


def buy(world, item_id: str) -> str:
    """Executa a compra e devolve a mensagem para o jogador."""
    inv = world.inv
    item = next((i for i in shop_items(world) if i["id"] == item_id), None)
    if item is None or not item["ok"]:
        return "Indisponível."
    if inv.money < item["preco"]:
        return "Dinheiro insuficiente."
    inv.money -= item["preco"]
    if item_id.startswith("semente:"):
        gen = item_id.split(":", 1)[1]
        inv.seeds[gen] = inv.seeds.get(gen, 0) + 1
        return f"+1 semente {GENETICS[gen]['nome']}"
    if item_id == "adubo":
        inv.fert += FERT_PACK
        return f"+{FERT_PACK} adubo"
    if item_id == "vaso":
        world.add_pot()
        return "Vaso novo no canto do cultivo"
    if item_id == "lampada":
        world.lamp_level += 1
        return f"Instalou: {LAMPS[world.lamp_level]['nome']}"
    return ""
