"""Varal de cura: item da Loja. Com ele, a flor da gaveta cura sozinha e sobe UMA cor.

Python puro (sem pygame), para dar para testar.

- Fica trancado na Loja até a primeira colheita azul. Na casa nova (game/despejo.py) sai usado, do Marcão, e já destrancado.
- O que está curando não dá para embalar (embalar.loose_lots): senão o lote perderia a cor nova.
- Depois de comprado, cada lote a granel (não embalado) que ainda não curou conta as horas; com CURE_HOURS[cor]
  horas ele sobe uma cor (verde -> azul, azul -> roxa, roxa -> dourada) e fica marcado como curado.
- Cada lote sobe só uma vez. Dourada só sai de uma roxa (LED + varal).
- Não perde peso.
"""
from __future__ import annotations

from game.config import CURE_HOURS, TIER_NAMES, TOP_TIER

TOP = TOP_TIER   # dourada: não sobe mais


def need_hours(tier: int) -> int:
    return CURE_HOURS[tier]


def curing(lot: dict) -> bool:
    """O lote ainda vai subir de cor no varal."""
    return not lot.get("curado") and not lot.get("emb") and lot["stars"] < TOP


def no_varal(inv) -> list[dict]:
    """Os lotes pendurados agora."""
    return [h for h in inv.harvest if curing(h)] if inv.varal else []


def falta(inv) -> tuple[int, int] | None:
    """(horas, cor nova) do lote que sai primeiro do varal; None se não tem nada curando."""
    return min(((need_hours(h["stars"]) - h.get("cura_h", 0), h["stars"] + 1) for h in no_varal(inv)), default=None)


def progress(lot: dict) -> float:
    return min(1.0, lot.get("cura_h", 0) / need_hours(lot["stars"])) if curing(lot) else 1.0


def tick(world) -> list[str]:
    """Uma hora de jogo. Devolve as mensagens dos lotes que subiram de cor."""
    if not world.inv.varal:
        return []
    msgs = []
    for lot in world.inv.harvest:
        if not curing(lot):
            continue
        lot["cura_h"] = lot.get("cura_h", 0) + 1
        if lot["cura_h"] >= need_hours(lot["stars"]):
            lot["stars"] += 1
            lot["curado"] = True
            lot.pop("cura_h", None)
            msgs.append(f"Varal: {lot['grams']:.0f} g curou e virou {TIER_NAMES[lot['stars']]}!")
    return msgs
