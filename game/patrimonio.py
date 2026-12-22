"""Patrimônio: quanto vale tudo o que o Ronnie tem. É a régua do jogo livre (depois da história e das metas da semana).

Python puro (sem pygame). Patrimônio = dinheiro + equipamento (pelo preço da Loja) + estoque (pelo que o Atravessador
paga: o valor garantido) - fatura do cartão. Comprar equipamento não diminui o patrimônio: troca dinheiro por estrutura.
"""
from __future__ import annotations

from game.config import CONF_FIEL, FIRST_POT_PRICE, LAMPS, POT_PRICE, POT_SLOTS, TESOURA_PRICE, VARAL_PRICE, VARAL_USADO
from game import casa
from game.economy import fence_value


def partes(world) -> list[tuple[str, float]]:
    """[(nome, valor)] do que entra na conta; a fatura do cartão entra negativa."""
    inv, d = world.inv, world.divida
    n = len(world.pots)
    equip = (FIRST_POT_PRICE + POT_PRICE * (n - 1) if n else 0) \
        + sum(LAMPS[p.lamp]["preco"] for p in world.pots) + sum(LAMPS[n]["preco"] * world.stats.get(k, 0) for n, k in world.GUARDADAS.items()) \
        + casa.valor(world) \
        + (TESOURA_PRICE if inv.tesoura else 0) + ((VARAL_USADO if world.stats.get("despejo") else VARAL_PRICE) if inv.varal else 0)
    deve = 0 if d["paga"] else d["valor"] if d["fechou"] is not None else d["fatura"]
    out = [("Dinheiro", inv.money), ("Equipamento", equip), ("Estoque", fence_value(inv))]
    return out + ([("Cartão", -deve)] if deve > 0 else []) + ([("Multa", -d["multa"])] if d["multa"] > 0 else [])


def total(world) -> float:
    return round(sum(v for _, v in partes(world)), 2)


# Metas do jogo livre: começam quando as metas da semana (guia.METAS) acabam. (id, texto, cumprida?)
LIVRES = [
    ("quatro_vasos", "Encher o canto: 4 vasos", lambda w: len(w.pots) >= len(POT_SLOTS)),
    ("site", "Fazer nome: descobrir o site das genéticas", lambda w: bool(w.stats.get("site_genes"))),
    ("varal", "Comprar o varal de cura", lambda w: w.inv.varal),
    ("hps_todos", "Uma HPS para cada planta", lambda w: len(w.pots) >= 4 and w.luz_garantida >= 1),
    ("led", "Comprar a primeira LED (flor ★4)", lambda w: w.lamp_level >= 2),
    ("led_todos", "Uma LED para cada planta", lambda w: len(w.pots) >= 4 and w.luz_garantida >= 2),
    ("clientela", f"Ter 3 clientes de confiança ({CONF_FIEL}%)",
     lambda w: sum(c >= CONF_FIEL for c in w.market.confianca.values()) >= 3),
    ("quantum", "Comprar a primeira Quantum Bar", lambda w: w.lamp_level >= 3),
    ("p5", "Patrimônio de $ 5.000", lambda w: total(w) >= 5000),
    ("p10", "Patrimônio de $ 10.000", lambda w: total(w) >= 10000),
    ("p25", "Patrimônio de $ 25.000", lambda w: total(w) >= 25000),
    ("quantum_todos", "Uma Quantum Bar para cada planta", lambda w: len(w.pots) >= 4 and w.luz_garantida >= 3),
    ("chave", "Comprar a chave do apê novo", lambda w: casa.tem(w, "chave")),
    ("ape", "Mudar para o apê novo", casa.morou),
    ("seis_vasos", "Encher o apê novo: 6 vasos", lambda w: casa.morou(w) and len(w.pots) >= casa.max_vasos(w)),
    ("p100", "Patrimônio de $ 100.000", lambda w: total(w) >= 100000),
]


def check(world) -> list[str]:
    """Marca as metas livres cumpridas agora. Devolve os textos das novas."""
    feitas = world.stats.setdefault("livres", [])
    novas = [(mid, txt) for mid, txt, ok in LIVRES if mid not in feitas and ok(world)]
    feitas += [mid for mid, _ in novas]
    return [txt for _, txt in novas]


def proxima(world) -> str | None:
    from game import despejo
    passo = despejo.meta(world)                              # casa nova: varal, HPS e segundo vaso (Ronan, 22/12)
    if passo:
        return passo
    feitas = world.stats.get("livres", [])
    return next((txt for mid, txt, _ in LIVRES if mid not in feitas), None)
