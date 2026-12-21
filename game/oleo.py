"""O óleo da Dona Marta (ideia do Ronan, 21/12): ela para de fumar toda hora, e o frasco vale mais que a flor.

Python puro (sem pygame). A missão, simples de propósito: ela pede (depois da 1ª flor) -> comprar o frasco na Loja -> 5 g na
escrivaninha enchem o frasco na hora -> levar até a porta. É só para ela; depois do 1º frasco ela só quer óleo, um a cada OLEO_DIAS dias.
O prêmio: a cada entrega ela dá uma semente de Santa Marta, que não vende em lugar nenhum.
Estado em world.stats["oleo"]: pediu, valor (do frasco), vendidos, dia (da entrega).
"""
from __future__ import annotations

from game.config import FRASCO_PRICE, OLEO_DIAS, OLEO_GRAMS, OLEO_MULT
from game.economy import _pending, lot_price


def estado(world) -> dict:
    return world.stats.setdefault("oleo", {"pediu": False, "valor": 0.0, "vendidos": 0, "dia": -99})


def _livres(world) -> float:
    """Gramas que não estão prometidas em pedido combinado."""
    return world.inv.harvest_grams() - sum(o.grams for o in world.market.orders if o.status in ("novo", "aceito"))


def pode_fazer(world) -> tuple[bool, str]:
    st = world.stats.get("oleo") or {}
    if not st.get("pediu"):
        return False, "Ninguém pediu óleo"
    if world.inv.oleo:
        return False, "O óleo já tá pronto"
    if not world.inv.frasco:
        return False, "Falta o frasco (Loja)"
    if _livres(world) < OLEO_GRAMS:
        return False, f"Faltam gramas ({OLEO_GRAMS} g livres)"
    return True, ""


def fazer(world) -> str:
    """Usa OLEO_GRAMS (a granel e de menos estrela primeiro) e faz 1 frasco."""
    ok, why = pode_fazer(world)
    if not ok:
        return why
    inv, falta, valor = world.inv, float(OLEO_GRAMS), 0.0
    for lot in sorted(inv.harvest, key=lambda h: (bool(h.get("emb")), h["stars"], h["grams"])):
        usa = min(falta, lot["grams"])
        lot["grams"] = round(lot["grams"] - usa, 1)
        valor += usa * lot_price(lot)
        falta -= usa
        if falta <= 0:
            break
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]
    estado(world)["valor"] = round(valor * OLEO_MULT)
    inv.frasco -= 1
    inv.oleo += 1
    return "Óleo pronto: leve pra Dona Marta (porta)"


def marta_quer(world) -> bool:
    """Tem frasco, e o último que ela levou já acabou."""
    return world.inv.oleo > 0 and world.clock.dia - estado(world)["dia"] >= OLEO_DIAS


def so_oleo(world) -> bool:
    """Depois do 1º frasco ela não compra mais flor."""
    return bool((world.stats.get("oleo") or {}).get("vendidos"))


def entregar(world, presente: bool = False) -> float:
    st = estado(world)
    world.inv.oleo -= 1
    st["vendidos"] += 1
    st["dia"] = world.clock.dia
    world.inv.seeds["santa_marta"] = world.inv.seeds.get("santa_marta", 0) + 1
    if presente:
        world.market.rep = min(100, world.market.rep + 5)
        return 0.0
    world.inv.money += st["valor"]
    world.note_sale(OLEO_GRAMS, st["valor"])
    return st["valor"]


def objetivo(world):
    """O passo da missão que dá para fazer agora, para o guia."""
    from game import roteiro
    from game.guia import RESERVA, Objetivo
    st = world.stats.get("oleo")
    if not st or not st["pediu"] or not roteiro.livre(world):
        return None
    titulo = "Óleo pra Dona Marta"
    if world.inv.oleo:
        if roteiro.pode_falar_marta(world):
            return Objetivo("oleo_levar", "Leve o óleo até a porta da Dona Marta", "porta", titulo=titulo)
        return None
    if world.clock.dia - st["dia"] < OLEO_DIAS or _livres(world) < OLEO_GRAMS:
        return None
    if not world.inv.frasco:
        if not _pending(world, "frasco") and world.inv.money >= FRASCO_PRICE + RESERVA:
            return Objetivo("oleo_frasco", "Compre um frasco na Loja", "pc", app="loja", itens=("frasco",), titulo=titulo)
        return None
    if pode_fazer(world)[0]:
        return Objetivo("oleo_fazer", f"Faça o óleo na escrivaninha: {OLEO_GRAMS} g viram 1 frasco", "mesa", titulo=titulo)
    return None
