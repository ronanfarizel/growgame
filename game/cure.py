"""Varal de cura: o lote pendurado sobe de cor com o tempo (vermelha -> verde -> azul -> dourada).

Python puro (sem pygame), para dar para testar.

- O varal vem da Loja (libera com reputação VARAL_REP) e tem VARAL_SLOTS vagas.
- E no varal pendura um lote da gaveta: o de pior cor primeiro (é o que mais ganha curando), o maior se empatar.
- Cada hora de jogo soma no lote; com CURE_DAYS[cor] dias ele sobe uma cor e recomeça a contar. Não perde peso.
- Q no varal recolhe tudo de volta para a gaveta. A subida em andamento se perde (as completas ficam).
"""
from __future__ import annotations

from game.config import CURE_DAYS, TIER_NAMES, VARAL_SLOTS

TOP = 4          # dourada: não sobe mais


def need_hours(tier: int) -> int:
    return CURE_DAYS[tier] * 24


def progress(slot: dict) -> float:
    """0-1 da subida atual (1 se já é dourada)."""
    return 1.0 if slot["stars"] >= TOP else min(1.0, slot["hours"] / need_hours(slot["stars"]))


def next_to_hang(inv) -> dict | None:
    lots = [h for h in inv.harvest if h["stars"] < TOP]
    return min(lots, key=lambda h: (h["stars"], -h["grams"])) if lots else None


def can_hang(world) -> bool:
    return world.inv.varal and len(world.varal) < VARAL_SLOTS and next_to_hang(world.inv) is not None


def hang(world) -> str:
    if not world.inv.varal:
        return "Você não tem varal."
    if len(world.varal) >= VARAL_SLOTS:
        return f"Varal cheio ({VARAL_SLOTS} lotes). Q recolhe."
    lot = next_to_hang(world.inv)
    if lot is None:
        return "Nada para curar na gaveta."
    world.inv.harvest.remove(lot)
    world.varal.append({**lot, "hours": 0})
    return f"Pendurou {lot['grams']:.0f} g {TIER_NAMES[lot['stars']]}"


def collect(world) -> str:
    if not world.varal:
        return "Varal vazio."
    grams = sum(s["grams"] for s in world.varal)
    world.inv.harvest += [{k: v for k, v in s.items() if k != "hours"} for s in world.varal]
    world.varal.clear()
    return f"Recolheu {grams:.0f} g do varal"


def tick(world) -> list[str]:
    """Uma hora de jogo no varal. Devolve as mensagens de lotes que subiram de cor."""
    msgs = []
    for s in world.varal:
        if s["stars"] >= TOP:
            continue
        s["hours"] += 1
        if s["hours"] >= need_hours(s["stars"]):
            s["stars"], s["hours"] = s["stars"] + 1, 0
            msgs.append(f"Varal: {s['grams']:.0f} g curou e virou {TIER_NAMES[s['stars']]}!")
    return msgs
