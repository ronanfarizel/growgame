"""Dinheiro, inventário, preços do mercado, atravessador e loja (compras pelo PC, entregues pelo correio)."""
from __future__ import annotations

import random
from dataclasses import dataclass, field, asdict

from game.config import (GENETICS, LAMPS, START_MONEY, START_SEEDS, START_FERT, START_PRENSADO, START_ZIPLOCK,
                         START_TERRA, ADUBO_PRICE, ADUBO_PREMIUM_PRICE, ADUBO_PREMIUM_CYCLES, TERRA_PRICE,
                         SUPER_SOLO_PRICE, SOIL_CYCLES, POT_PRICE, FIRST_POT_PRICE, POT_SLOTS, STAR_PRICE, ATRAVESSADOR,
                         ZIPLOCK_PACK, ZIPLOCK_PRICE, TESOURA_PRICE, SHOP_DELIVERY_HOURS, VARAL_PRICE,
                         CURE_DAYS)


@dataclass
class Inventory:
    money: float = START_MONEY
    seeds: dict = field(default_factory=lambda: dict(START_SEEDS))
    fert: int = START_FERT                          # adubo comum
    fert_premium: int = 0
    terra: int = START_TERRA                        # terra vegetal
    super_solo: int = 0
    harvest: list = field(default_factory=list)     # [{"genetic", "grams", "stars"}]
    prensado: int = START_PRENSADO
    ziplock: int = START_ZIPLOCK
    prensado_lacrado: int = 0                       # tijolinhos ainda fechados no saquinho (abrir dá 1 zip lock)
    tesoura: bool = False
    varal: bool = False

    def harvest_grams(self) -> float:
        return sum(h["grams"] for h in self.harvest)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- preços
def market_factor(day: int) -> float:
    """Humor do mercado no dia: entre 0,70 e 1,35, sorteado de forma fixa por dia (o save não muda isso)."""
    return round(0.70 + random.Random(day * 7919 + 17).random() * 0.65, 2)


def lot_price(lot: dict, day: int) -> float:
    """Preço por grama de um lote hoje, no mercado (o que um comprador pagaria em média)."""
    return GENETICS[lot["genetic"]]["preco_g"] * STAR_PRICE[lot["stars"]] * market_factor(day)


def lot_value(lot: dict, day: int) -> float:
    return lot["grams"] * lot_price(lot, day)


def stash_value(inv: Inventory, day: int) -> float:
    return sum(lot_value(h, day) for h in inv.harvest)


def fence_value(inv: Inventory, day: int) -> float:
    """Quanto o atravessador paga por tudo de uma vez."""
    return stash_value(inv, day) * ATRAVESSADOR


def sell(world, index: int | None = None) -> str:
    """Vende para o atravessador: um lote (pelo índice) ou tudo (index None), a 60% do preço. Sem pedido,
    sem motoboy e sem calor, mas paga pouco."""
    inv, day = world.inv, world.clock.day
    if not inv.harvest:
        return "Nada para vender."
    lots = list(inv.harvest) if index is None else [inv.harvest[index]]
    value = sum(lot_value(h, day) for h in lots) * ATRAVESSADOR
    grams = sum(h["grams"] for h in lots)
    for h in lots:
        inv.harvest.remove(h)
    inv.money += value
    return f"Atravessador levou {grams:.0f} g por $ {value:.0f}"


# ---------------------------------------------------------------- loja
def _pending(world, item_id: str) -> bool:
    return any(d["item"] == item_id for d in world.market.deliveries)


SHOP_CATS = [("agricultura", "Agricultura"), ("grow", "Grow")]


def shop_items(world, cat: str | None = None) -> list[dict]:
    """Itens da loja no estado atual (todos, ou só os de uma categoria). Cada um tem rótulo, descrição, preço,
    categoria e se está disponível."""
    items = _agricultura(world) + _grow(world)
    return items if cat is None else [i for i in items if i["cat"] == cat]


def _agricultura(world) -> list[dict]:
    inv = world.inv
    items = []
    for gen, info in GENETICS.items():
        if info["preco_semente"] is None:
            continue
        hours = 5 + 3 + info["veg_h"] + info["flor_h"]
        items.append({"id": f"semente:{gen}", "rotulo": f"Semente {info['nome']}",
                      "desc": f"Do plantio à colheita ~{hours} h · até ~{info['rend_base']:.0f} g",
                      "preco": info["preco_semente"], "ok": True})
    items.append({"id": "adubo", "rotulo": "Adubo comum", "desc": f"Enche os nutrientes do vaso: 1 ciclo (tem {inv.fert})",
                  "preco": ADUBO_PRICE, "ok": True})
    items.append({"id": "adubo_premium", "rotulo": "Adubo premium",
                  "desc": f"Nutriente cheio por {ADUBO_PREMIUM_CYCLES} ciclos no mesmo vaso (tem {inv.fert_premium})",
                  "preco": ADUBO_PREMIUM_PRICE, "ok": True})
    items.append({"id": "ziplock", "rotulo": f"Zip lock x{ZIPLOCK_PACK}",
                  "desc": f"1 saquinho por pedido (tem {inv.ziplock})", "preco": ZIPLOCK_PRICE, "ok": True})
    if not inv.tesoura:
        coming = _pending(world, "tesoura")
        items.append({"id": "tesoura", "rotulo": "Tesoura de poda",
                      "desc": "A caminho" if coming else "Colhe sem perder qualidade",
                      "preco": TESOURA_PRICE, "ok": not coming})
    if not inv.varal:
        coming = _pending(world, "varal")
        locked = not world.stats.get("colheu_azul")
        items.append({"id": "varal", "rotulo": "Varal de cura",
                      "desc": "Libera depois de colher uma azul" if locked else "A caminho" if coming else
                      f"A gaveta cura e sobe 1 cor ({'/'.join(str(d) for d in CURE_DAYS.values())} dias)",
                      "preco": VARAL_PRICE, "ok": not (locked or coming)})
    for it in items:
        it["cat"] = "agricultura"
    return items


def _grow(world) -> list[dict]:
    inv = world.inv
    items = []
    coming_pots = sum(1 for d in world.market.deliveries if d["item"] == "vaso")
    full = len(world.pots) + coming_pots >= len(POT_SLOTS)
    first = len(world.pots) + coming_pots == 0
    items.append({"id": "vaso", "rotulo": "Vaso de barro" if first else f"Vaso extra ({len(world.pots)}/{len(POT_SLOTS)})",
                  "desc": "Canto cheio" if full else "Vem vazio: precisa de terra",
                  "preco": FIRST_POT_PRICE if first else POT_PRICE, "ok": not full})
    items.append({"id": "terra", "rotulo": "Terra vegetal", "desc": f"Enche 1 vaso: dura 1 colheita (tem {inv.terra})",
                  "preco": TERRA_PRICE, "ok": True})
    items.append({"id": "super_solo", "rotulo": "Super solo premium",
                  "desc": f"Dura {SOIL_CYCLES['super']} colheitas e é mais rica (tem {inv.super_solo})",
                  "preco": SUPER_SOLO_PRICE, "ok": True})
    nxt = world.lamp_level + 1
    if nxt in LAMPS:
        coming = _pending(world, "lampada")
        extra = " · vem com timer" if world.lamp_level == 0 else ""
        items.append({"id": "lampada", "rotulo": LAMPS[nxt]["nome"],
                      "desc": "A caminho" if coming else
                      f"Luz {LAMPS[nxt]['potencia']:.2f} (hoje {LAMPS[world.lamp_level]['potencia']:.2f}){extra}",
                      "preco": LAMPS[nxt]["preco"], "ok": not coming})
    for it in items:
        it["cat"] = "grow"
    return items


def item_name(item_id: str) -> str:
    if item_id.startswith("semente:"):
        return f"semente {GENETICS[item_id.split(':', 1)[1]]['nome']}"
    return {"adubo": "adubo comum", "adubo_premium": "adubo premium", "terra": "terra vegetal",
            "super_solo": "super solo premium", "ziplock": f"zip lock x{ZIPLOCK_PACK}", "tesoura": "tesoura",
            "vaso": "vaso (vazio)", "lampada": "lâmpada", "varal": "varal de cura"}.get(item_id, item_id)


def buy(world, item_id: str) -> str:
    """Paga agora e a entrega chega pelo correio daqui a SHOP_DELIVERY_HOURS horas."""
    inv = world.inv
    item = next((i for i in shop_items(world) if i["id"] == item_id), None)
    if item is None or not item["ok"]:
        return "Indisponível."
    if inv.money < item["preco"]:
        return "Dinheiro insuficiente."
    inv.money -= item["preco"]
    arrive = world.abs_hour + SHOP_DELIVERY_HOURS
    world.market.deliveries.append({"item": item_id, "arrive": arrive})
    return f"Pedido feito: {item_name(item_id)} chega às {arrive % 24:02d}:00"


def receive(world, item_id: str) -> str:
    """A entrega da loja chegou: põe o item no inventário (ou instala). Devolve a mensagem."""
    inv = world.inv
    if item_id.startswith("semente:"):
        gen = item_id.split(":", 1)[1]
        inv.seeds[gen] = inv.seeds.get(gen, 0) + 1
    elif item_id == "adubo":
        inv.fert += 1
    elif item_id == "adubo_premium":
        inv.fert_premium += 1
    elif item_id == "terra":
        inv.terra += 1
    elif item_id == "super_solo":
        inv.super_solo += 1
    elif item_id == "ziplock":
        inv.ziplock += ZIPLOCK_PACK
    elif item_id == "tesoura":
        inv.tesoura = True
    elif item_id == "varal":
        inv.varal = True
    elif item_id == "vaso":
        world.add_pot()
    elif item_id == "lampada":
        world.lamp_level = min(world.lamp_level + 1, max(LAMPS))
        return f"Chegou e instalou: {LAMPS[world.lamp_level]['nome']}"
    return f"Chegou o correio: {item_name(item_id)}"
