"""Dinheiro, inventário e loja."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

from game.config import (GENETICS, LAMPS, START_MONEY, START_SEEDS, START_FERT, FERT_PACK,
                         FERT_PACK_PRICE, POT_PRICE, POT_SLOTS, STAR_PRICE)


@dataclass
class Inventory:
    money: float = START_MONEY
    seeds: dict = field(default_factory=lambda: dict(START_SEEDS))
    fert: int = START_FERT
    harvest: list = field(default_factory=list)     # [{"genetic", "grams", "stars"}]

    def harvest_value(self) -> float:
        return sum(h["grams"] * GENETICS[h["genetic"]]["preco_g"] * STAR_PRICE[h["stars"]]
                   for h in self.harvest)

    def harvest_grams(self) -> float:
        return sum(h["grams"] for h in self.harvest)

    def to_dict(self) -> dict:
        return asdict(self)


def shop_items(world) -> list[dict]:
    """Itens da loja no estado atual. Cada um tem rótulo, preço e se está disponível."""
    inv = world.inv
    n = len(inv.harvest)
    items = [{"id": "vender", "rotulo": f"Vender colheita ({inv.harvest_grams():.0f} g)",
              "desc": f"{n} colheita(s) guardada(s)" if n else "Nada para vender ainda",
              "preco": -inv.harvest_value(), "ok": bool(inv.harvest)}]
    for gen, info in GENETICS.items():
        items.append({"id": f"semente:{gen}", "rotulo": f"Semente {info['nome']}",
                      "desc": f"Veg {info['veg_dias']:g} d · Flor {info['flor_dias']:g} d · até ~{info['rend_base']:.0f} g",
                      "preco": info["preco_semente"], "ok": True})
    items.append({"id": "adubo", "rotulo": f"Adubo x{FERT_PACK}", "desc": "Cada uso: +40% de nutrientes",
                  "preco": FERT_PACK_PRICE, "ok": True})
    full = len(world.pots) >= len(POT_SLOTS)
    items.append({"id": "vaso", "rotulo": f"Vaso extra ({len(world.pots)}/{len(POT_SLOTS)})",
                  "desc": "Cômodo cheio" if full else "Cultive mais uma planta",
                  "preco": POT_PRICE, "ok": not full})
    nxt = world.lamp_level + 1
    if nxt in LAMPS:
        items.append({"id": "lampada", "rotulo": LAMPS[nxt]["nome"],
                      "desc": f"Luz {LAMPS[nxt]['potencia']:.1f} (hoje {LAMPS[world.lamp_level]['potencia']:.1f}): mais gramas",
                      "preco": LAMPS[nxt]["preco"], "ok": True})
    return items


def buy(world, item_id: str) -> str:
    """Executa a compra/venda e devolve a mensagem para o jogador."""
    inv = world.inv
    item = next((i for i in shop_items(world) if i["id"] == item_id), None)
    if item is None or not item["ok"]:
        return "Indisponível."
    if item_id == "vender":
        value = inv.harvest_value()
        grams = inv.harvest_grams()
        inv.money += value
        inv.harvest.clear()
        return f"Vendeu {grams:.0f} g por $ {value:.0f}"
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
        return "Vaso novo no cômodo"
    if item_id == "lampada":
        world.lamp_level += 1
        return f"Instalou: {LAMPS[world.lamp_level]['nome']}"
    return ""
