"""Pragas: ácaro, fungo e mofo (depois da semana da história). Python puro, sem pygame.

A praga aparece mais em planta descuidada (sede, escuro) e na da janela. Ela só estraga se ficar CUIDA_ATE horas sem
cuidado: aí a colheita perde uma estrela e parte das gramas. Neem (Loja) resolve na hora. Na demo não existe.
Estado na própria planta: praga (None ou o nome), praga_h (horas com ela) e atacada (já estragou).
"""
from __future__ import annotations

import random

from game.config import PLANT_DEATH_FROM_DAY

CHANCE_LAMPADA, CHANCE_JANELA, DESCUIDO = 0.002, 0.006, 6      # por hora; descuidada multiplica
CUIDA_ATE = 12
PERDE = 0.2                                                    # parte das gramas que se vai
NEEM_PRICE, NEEM_USOS = 40, 5
FASES = ("vegetativo", "pre_floracao", "floracao")
NOMES = {"acaro": "ácaro", "fungo": "fungo", "mofo": "mofo"}


def existem(world) -> bool:
    return world.clock.day >= PLANT_DEATH_FROM_DAY


def qual(world, pot) -> str:
    """Escuro dá fungo, flor abafada dá mofo, o resto é ácaro."""
    return "fungo" if world.no_escuro(pot) else "mofo" if pot.plant.stage == "floracao" else "acaro"


def tick(world, now: int) -> list[str]:
    if not existem(world):
        return []
    rnd, avisos = random.Random(world.market.seed * 17 + now * 6151), []
    for pot in world.pots:
        p, sorte = pot.plant, rnd.random()
        if p is None or not p.alive:
            continue
        if p.praga:
            p.praga_h += 1
            if p.praga_h >= CUIDA_ATE and not p.atacada:
                p.atacada = True
                avisos.append(f"O {NOMES[p.praga]} estragou parte da planta.")
        elif p.stage in FASES and not p.atacada:
            chance = CHANCE_LAMPADA if pot.lamp else CHANCE_JANELA
            if p.thirsty or world.no_escuro(pot):
                chance *= DESCUIDO
            if sorte < chance:
                p.praga, p.praga_h = qual(world, pot), 0
                avisos.append(f"Apareceu {NOMES[p.praga]} numa planta. Passe neem (Loja).")
    return avisos


def passar_neem(world, pot) -> str:
    if world.inv.neem <= 0:
        return "Acabou o neem. Tem na Loja."
    if not pot.plant.praga:
        return "Essa planta tá limpa."
    world.inv.neem -= 1
    nome, pot.plant.praga, pot.plant.praga_h = NOMES[pot.plant.praga], None, 0
    return f"Passou neem: adeus, {nome}."


def objetivo(world):
    """Praga é urgente, mas nunca trava: sem dinheiro para o neem, o guia segue com o resto."""
    from game.economy import _pending
    from game.guia import Objetivo, tecla
    doente = next((i for i, p in enumerate(world.pots) if p.plant and p.plant.alive and p.plant.praga), None)
    if doente is None:
        return None
    nome = NOMES[world.pots[doente].plant.praga]
    if world.inv.neem > 0:
        return Objetivo("neem", f"Tem {nome} na planta: neem ({tecla(world, 'neem')}) e E", ("vaso", doente))
    if not _pending(world, "neem") and world.inv.money >= NEEM_PRICE:
        return Objetivo("comprar_neem", f"Tem {nome} na planta: compre neem na Loja", "pc", app="loja", itens=("neem",))
    return None
