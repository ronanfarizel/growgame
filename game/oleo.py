"""O óleo da Dona Marta (ideia do Ronan, 21/12): ela para de fumar toda hora, e o frasco vale mais que a flor.

Python puro (sem pygame). A missão, simples de propósito: ele lembra da dor nas costas dela (ideia()) -> comprar o frasco na Loja -> 5 g na
escrivaninha enchem o frasco na hora -> só com o óleo pronto ele bate na porta dela.
É só para ela: um frasco a cada OLEO_DIAS dias. Flor ela não compra.
O prêmio: a cada entrega ela dá uma semente de Santa Marta (duas, se o frasco for de graça), que não vende em lugar nenhum.
Estado em world.stats["oleo"]: pediu, vendidos, dia (da entrega).
"""
from __future__ import annotations

from game.config import FRASCO_PRICE, OLEO_DIAS, OLEO_GRAMS, OLEO_PRICE, OLEO_SEMENTES
from game import orders
from game.economy import _pending


IDEIA_DIA = 4


def estado(world) -> dict:
    return world.stats.setdefault("oleo", {"pediu": False, "vendidos": 0, "dia": -99})


def _livres(world) -> float:
    """Gramas que não estão prometidas em pedido combinado."""
    orders.acertar(world)
    return sum(g for _, g in orders.livres(world.inv)) \
        - sum(o.grams for o in world.market.orders if o.status in ("novo", "aceito") and not o.encomenda)


def ideia(world) -> str | None:
    """Do dia 4 em diante, com flor sobrando, o Ronnie lembra do óleo que ela tomava: começa a missão. Devolve o pensamento."""
    if estado(world)["pediu"] or world.clock.dia < IDEIA_DIA or _livres(world) < OLEO_GRAMS:
        return None
    estado(world)["pediu"] = True
    world.events.append(f"Missão nova: óleo pra Dona Marta. Compre um frasco e use {OLEO_GRAMS} g.")
    return "A Dona Marta falou daquele óleo pra dor nas costas... Será que eu consigo fazer isso?"


def pode_fazer(world) -> tuple[bool, str]:
    st = world.stats.get("oleo") or {}
    if not st.get("pediu"):
        return False, "Ainda não pensei nisso"
    if world.inv.oleo:
        return False, "O óleo já tá pronto"
    if not world.inv.frasco:
        return False, "Falta o frasco (Loja)"
    if _livres(world) < OLEO_GRAMS:
        return False, f"Faltam gramas ({OLEO_GRAMS} g livres)"
    return True, ""


def fazer(world) -> str:
    """Usa OLEO_GRAMS (a flor mais barata primeiro) e faz 1 frasco."""
    ok, why = pode_fazer(world)
    if not ok:
        return why
    inv = world.inv
    orders.tirar(world, OLEO_GRAMS)                 # a pior cor primeiro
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
    world.inv.seeds["santa_marta"] = world.inv.seeds.get("santa_marta", 0) + OLEO_SEMENTES[presente]
    if presente:
        world.market.rep = min(100, world.market.rep + 5)
        return 0.0
    world.inv.money += OLEO_PRICE
    world.note_sale(OLEO_GRAMS, OLEO_PRICE)
    return OLEO_PRICE


def cena_da_vassoura(world) -> bool:
    """Na manhã depois do primeiro óleo, ela dança com a vassoura no corredor (só cena: não dá nada). Espera a porta sossegar."""
    from game import momentos
    st = world.stats.get("oleo") or {}
    return bool(st.get("vendidos")) and world.clock.dia > st["dia"] and 9 <= world.clock.hour < 12 \
        and not world.stats.get("despejo") and not world.stats.get("vivas") and "vassoura" not in world.stats.get("vivas_vistas", []) \
        and momentos.porta_tranquila(world)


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
