"""Fatura do cartão: um desafio único da demo (não é mecânica recorrente).

Python puro (sem pygame). Estado em world.divida:
- cartao: itens da Loja que a história deixa comprar no cartão agora (vaso e terra no dia 0, tesoura no dia 1);
- fatura: o que já passou no cartão;
- fechou: o dia em que a carta do banco chegou (None antes disso). A partir daí o cartão some;
- valor: a dívida de hoje. Sobe JUROS_DIA (10%) a cada virada de dia até ser paga;
- paga: quitou. Fecha o assunto: nada volta.
"""
from __future__ import annotations

from game import moeda

JUROS_DIA = 0.10
VIRADA = 6               # hora em que os juros entram (só acontece dormindo)


def new_state() -> dict:
    return {"cartao": [], "fatura": 0.0, "fechou": None, "valor": 0.0, "paga": False, "multa": 0.0}


def open_card(world, *item_ids: str) -> None:
    """A história libera estes itens no cartão (só enquanto a fatura não fechou)."""
    d = world.divida
    if d["fechou"] is None:
        d["cartao"] = sorted(set(d["cartao"]) | set(item_ids))


def on_card(world, item_id: str) -> bool:
    d = world.divida
    return d["fechou"] is None and item_id in d["cartao"]


def charge(world, item_id: str, price: float) -> None:
    d = world.divida
    d["fatura"] = round(d["fatura"] + price, 2)
    d["cartao"] = [i for i in d["cartao"] if i != item_id]


def close(world) -> str:
    """A carta do banco: a fatura fechou. O cartão some e a dívida começa a crescer."""
    d = world.divida
    d["fechou"], d["valor"], d["cartao"] = world.clock.dia, d["fatura"], []
    if d["valor"] <= 0:
        d["paga"] = True
    return f"Carta do banco: a fatura do cartão fechou em {moeda.grana(d['valor'])}. Sobe 10% por dia até pagar."


def ativa(world) -> bool:
    d = world.divida
    return d["fechou"] is not None and not d["paga"]


def amanha(world) -> float:
    return round(world.divida["valor"] * (1 + JUROS_DIA), 2)


def tick(world, now: int) -> list[str]:
    """Virada do dia (enquanto ele dorme, às 6h: acordado o relógio para às 5h): a dívida sobe 10%."""
    d = world.divida
    if now % 24 != VIRADA or not ativa(world) or now // 24 <= d["fechou"]:
        return []
    d["valor"] = amanha(world)
    return [f"A fatura do cartão subiu 10%: agora {moeda.grana(d['valor'])}."]


def multar(world, valor: float) -> None:
    """O que faltou da multa da Lei Seis Pés (game/despejo.py): sem juros e sem prazo."""
    world.divida["multa"] = round(world.divida.get("multa", 0.0) + max(0.0, valor), 2)


def pagar_multa(world, valor: float) -> str:
    d, inv = world.divida, world.inv
    val = round(min(inv.money, d["multa"], valor), 2)
    if val <= 0:
        return "Sem dinheiro para pagar."
    inv.money, d["multa"] = round(inv.money - val, 2), round(d["multa"] - val, 2)
    if d["multa"] <= 0.009:
        d["multa"] = 0.0
        world.stats["quitou_multa"] = world.clock.dia
        return "Multa quitada! Nome limpo."
    return f"Pagou {moeda.grana(val)}. Faltam {moeda.grana(d['multa'])}, sem juros."


def pay(world, amount: float | None = None) -> str:
    """Paga a dívida (tudo que der, ou amount). Quitar fecha o assunto."""
    d, inv = world.divida, world.inv
    if not ativa(world):
        return "Não tem fatura para pagar."
    val = min(inv.money, d["valor"], amount if amount is not None else d["valor"])
    if val <= 0:
        return "Sem dinheiro para pagar."
    val = round(val, 2)
    inv.money = round(inv.money - val, 2)
    d["valor"] = round(d["valor"] - val, 2)
    if d["valor"] <= 0.009:
        d["valor"], d["paga"] = 0.0, True
        world.stats["quitou_dia"] = world.clock.dia
        world.pede_cena("cartao")
        return f"Pagou {moeda.grana(val)}: fatura quitada!"
    return f"Pagou {moeda.grana(val)}. Faltam {moeda.grana(d['valor'])} (amanhã sobe 10%)."
