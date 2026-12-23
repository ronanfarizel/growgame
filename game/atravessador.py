"""Atravessador Sinistro: compra o que você tiver, sempre por um terço do preço, mas só vem uma vez por dia.

Python puro (sem pygame). O contato vem do Antonio (dia 1). Estado em world.atrav:
- dia: o último dia em que ele foi chamado (só uma vez por dia: chamou de novo, ele nem responde);
- chega: hora absoluta em que ele bate na porta (None quando não está vindo).
"""
from __future__ import annotations

from game import contatos, moeda
from game.config import ATRAVESSADOR_HOURS
from game.economy import fence_value, sell

ID = "atravessador"


def new_state() -> dict:
    return {"dia": -1, "chega": None}


def chamou_hoje(world) -> bool:
    return world.atrav["dia"] == world.clock.dia


def contador(world) -> tuple[str, bool]:
    """"0/1" (pode chamar, verde) ou "1/1" (já chamou hoje, vermelho)."""
    used = chamou_hoje(world)
    return ("1/1" if used else "0/1"), not used


def chamar(world) -> str:
    """O Ronnie chama no DarkChat. Uma vez por dia: ele chega em ATRAVESSADOR_HOURS."""
    contatos.eu(world, ID, "Tenho mercadoria aqui. Cola?")
    if chamou_hoje(world):
        contatos.info(world, ID, "visualizou · ele já veio hoje, só amanhã")
        return "O Atravessador nem respondeu: ele só vem uma vez por dia."
    a = world.atrav
    a["dia"], a["chega"] = world.clock.dia, world.abs_hour + ATRAVESSADOR_HOURS
    contatos.ele(world, ID, "Tô indo. Uma hora.")
    return f"Chamou o Atravessador: chega às {a['chega'] % 24:02d}h"


def tick(world, now: int) -> list[str]:
    a = world.atrav
    if a["chega"] is not None and now >= a["chega"] and not world.pending_encounter:
        world.pending_encounter = ID
        a["chega"] = None
        return ["Bateram na porta."]
    return []


def encounter(world):
    """Cena na porta: ele olha a gaveta, faz a conta (um terço) e leva tudo ou nada."""
    from game.encounters import Encounter, choice, say
    inv = world.inv
    total = fence_value(inv)
    grams = inv.harvest_grams()
    why = "" if inv.harvest else "gaveta vazia"

    def vender(w):
        no_saco = w.stats.pop("saco", None) == "cheio"
        sell(w)                                  # o "$ +100" já aparece no fim da conversa
        w.stats["atrav_vendas"] = w.stats.get("atrav_vendas", 0) + 1
        saco = (say("npc", "Já veio no saco grande. Gostei. Tô levando." if no_saco else "Joga tudo num saco. Tô levando.", "neutro")
                if w.stats["atrav_vendas"] == 1 else say("npc", "Fechado. Amanhã, se quiser, me chama.", "neutro"))
        return [saco, say("eu", "(Um terço do preço... mas é dinheiro na mão.)", "sem_graca")]

    def chorar(w):                               # 1ª venda: recusar deixaria o dia 2 vazio, então ele pechincha e vende
        return [say("npc", "Pagar mais? Quem mais tá na tua porta hoje?", "neutro"),
                say("eu", "(...Ninguém.) Tá. Leva.", "sem_graca"), *vender(w)]

    def nao(w):
        return [say("npc", "Me fez vir até aqui à toa. Hoje não volto mais.", "sem_graca")]

    preco = f"um terço do preço: *{moeda.grana(total)}*" if inv.harvest else "nada aqui pra mim"
    return Encounter(ID, contatos.nome(ID), ID, [
        say("npc", "Sou eu. Rápido.", "neutro", act="drag"),
        say("npc", f"Deixa eu ver... {grams:.0f} g. Pago {preco}." if inv.harvest else
                   "Cadê a mercadoria? Não tem nada aqui.", "neutro"),
        {"choices": [choice(f"Fechado: leva tudo (+{moeda.grana(total)})", vender, not why, why),
                     choice("Só isso? Paga mais.", chorar) if inv.harvest and not world.stats.get("atrav_vendas")
                     else choice("Deixa pra outro dia", nao)]},
    ])


PRECO_TXT = "paga um terço do preço"
