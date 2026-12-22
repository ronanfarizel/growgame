"""A aba Casa da Loja: onde o dinheiro grande vai no jogo livre (depois da semana da história). Python puro.

Cada melhoria se compra uma vez, vale no patrimônio e muda uma coisa só, que o jogador sente no dia.
Estado em world.stats["casa"]: a lista do que ele já tem.
"""
from __future__ import annotations

from game.config import DEMO_DAYS, REGADOR_CABE

# id: (nome na Loja, o que muda, preço)
MELHORIAS = {
    "regador_grande": ("Regador grande", "8 regas por enchida", 120),
    "olho_magico": ("Olho mágico", "O síndico bate metade das vezes", 350),
    "cama": ("Cama de verdade", "Dá pra dormir a partir das 18h", 600),
    "moto": ("Moto do Antonio", "Cada entrega faz metade do movimento", 1800),
    "chave": ("Chave do apê novo", "A entrada de um lugar só seu", 40000),
}
CABE_GRANDE, DORME_CEDO = 8, 18


def aberta(world) -> bool:
    return world.clock.dia > DEMO_DAYS


def tem(world, item: str) -> bool:
    return item in world.stats.get("casa", ())


def receber(world, item: str) -> None:
    tenho = world.stats.setdefault("casa", [])
    if item not in tenho:
        tenho.append(item)


def valor(world) -> float:
    return sum(MELHORIAS[i][2] for i in world.stats.get("casa", ()) if i in MELHORIAS)


def itens(world) -> list[dict]:
    """As linhas da aba (o que ele já tem sai da lista)."""
    if not aberta(world):
        return []
    vem = {d["item"] for d in world.market.deliveries}
    return [{"id": i, "rotulo": nome, "desc": "A caminho" if i in vem else desc, "preco": preco, "ok": i not in vem,
             "cat": "casa"} for i, (nome, desc, preco) in MELHORIAS.items() if not tem(world, i)]


def cabe_regador(world) -> int:
    return CABE_GRANDE if tem(world, "regador_grande") else REGADOR_CABE
