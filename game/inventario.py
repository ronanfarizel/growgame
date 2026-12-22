"""O inventário de 9 slots e a despensa (Ronan, 21/12). Python puro, sem pygame.

O slot 1 é a mão; os outros 8 guardam qualquer item, até PILHA por slot (a flor em gramas). Cada coisa fica no slot em
que caiu até acabar. O que não cabe vai sozinho para a despensa, com aviso: nada se perde. inv.despensa diz quanto de
cada item está guardado lá. A mochila em cima da cama (inv.mochila) é igual, com BOLSOS pilhas. As contas do jogo (vender, embalar) seguem valendo para tudo o que está em casa.
"""
from __future__ import annotations

import math

SLOTS, PILHA, BOLSOS = 9, 20, 15
LIVRES = SLOTS - 1
FLORES = ("flor", "flor_zip")
TERRAS = ("terra", "super_solo")        # cada uma no seu slot (Ronan, 22/12)
LAMPADAS = {"lampada": 1, "lampada_led": 2, "lampada_quantum": 3}      # item (o mesmo id da Loja) -> nível da luz
# onde cada item prefere cair (0 = slot 2); o que não está aqui prefere o último
PREFERE = {"regador": 0, "terra": 1, "prensado": 2, "semente:prensado": 3, "semente:rapida": 4, "semente:lenta": 5,
           "tesoura": 6}


def itens(world) -> dict[str, float]:
    """Tudo o que existe em casa, por item: {id: quantidade}."""
    inv = world.inv
    saco = world.stats.get("saco")
    d = {"regador": int(inv.regador), "terra": inv.terra, "super_solo": inv.super_solo, "prensado": inv.prensado,
         "tesoura": int(inv.tesoura), "saco": int(bool(saco)), "vaso": inv.vasos, "neem": inv.neem,
         "frasco": inv.frasco, "oleo": inv.oleo,
         # solta é só o bud; embalada é o zip lock com o bud (a 1ª colheita está dentro do saco)
         "flor": 0 if saco == "cheio" else round(inv.loose_grams(), 1), "flor_zip": round(inv.packed_grams(), 1)}
    d.update({k: world.stats.get(world.GUARDADAS[n], 0) for k, n in LAMPADAS.items()})
    d.update({f"semente:{g}": n for g, n in inv.seeds.items()})
    return {k: v for k, v in d.items() if v > 0}


def guardado(world, item: str, onde: str = "despensa") -> float:
    """Quanto do item está guardado na "despensa" ou na "mochila"."""
    return min(getattr(world.inv, onde).get(item, 0), itens(world).get(item, 0))


def carregado(world, item: str) -> float:
    return round(itens(world).get(item, 0) - guardado(world, item) - guardado(world, item, "mochila"), 1)


def qual_terra(world) -> str:
    """A terra que o guia manda usar: a que está no inventário (a vegetal primeiro), senão a que tiver em casa."""
    return next((t for t in TERRAS if carregado(world, t) > 0), next((t for t in TERRAS if itens(world).get(t)), "terra"))


def _guardar(world, item: str, n: float, onde: str = "despensa") -> None:
    d = getattr(world.inv, onde)
    d[item] = round(d.get(item, 0) + n, 1)
    if d[item] <= 0:
        del d[item]


def _ultima_flor(s: list[str]) -> int | None:
    return max((i for i, k in enumerate(s) if k in FLORES), default=None)


def slots(world) -> list[str]:
    """Os 8 slots depois da mão ("" = vazio), acertados com o que ele carrega agora."""
    inv, tudo = world.inv, itens(world)
    for d, outro in ((inv.mochila, {}), (inv.despensa, inv.mochila)):
        for k in list(d):
            d[k] = min(d[k], round(tudo.get(k, 0) - outro.get(k, 0), 1))
            if d[k] <= 0:
                del d[k]
    leva = {k: round(n - inv.despensa.get(k, 0) - inv.mochila.get(k, 0), 1) for k, n in tudo.items()}
    falta = {k: math.ceil(n / PILHA) for k, n in leva.items() if n > 0}
    s = (list(inv.slots) + [""] * LIVRES)[:LIVRES]
    for i, k in enumerate(s):
        if k and falta.get(k, 0) > 0:
            falta[k] -= 1
        else:
            s[i] = ""
    sobrou = []
    for k in sorted(falta, key=lambda k: k in FLORES):              # a flor por último: é ela que transborda
        for _ in range(falta[k]):
            pref = PREFERE.get(k, LIVRES - 1)
            if "" in s:
                s[pref if not s[pref] else s.index("")] = k
            elif k not in FLORES and _ultima_flor(s) is not None:   # ferramenta e semente têm vez sobre a flor
                i = _ultima_flor(s)
                sobrou.append(s[i])
                s[i] = k
            else:
                sobrou.append(k)
    for k in dict.fromkeys(sobrou):
        _guardar(world, k, leva[k] - PILHA * s.count(k))
        world.events.append(f"Inventário cheio: {nome(k)} foi pra despensa.")
    inv.slots = s
    return s


def no_slot(world, i: int) -> float:
    """Quanto tem no slot i (0 a 7): as pilhas cheias primeiro, a última com o resto."""
    s = slots(world)
    k = s[i]
    return min(PILHA, round(carregado(world, k) - PILHA * s[:i].count(k), 1)) if k else 0


def bolsos(world) -> list[str]:
    """O que está na mochila, uma pilha por bolso."""
    slots(world)
    return [k for k, n in world.inv.mochila.items() for _ in range(math.ceil(n / PILHA))]


def guardar_slot(world, i: int, onde: str = "despensa") -> str:
    """Do inventário para a despensa ou a mochila: a pilha do slot i ("" = nada, ou a mochila está cheia)."""
    k = slots(world)[i]
    if not k:
        return ""
    n = no_slot(world, i)
    if onde == "mochila":
        ja = world.inv.mochila.get(k, 0)
        if len(bolsos(world)) - math.ceil(ja / PILHA) + math.ceil((ja + n) / PILHA) > BOLSOS:
            return ""
    ultimo = max(j for j, x in enumerate(world.inv.slots) if x == k)
    _guardar(world, k, n, onde)
    if n >= PILHA and ultimo != i:                                  # esvazia o slot clicado, não o último
        world.inv.slots[i] = ""
    slots(world)
    return k


def pegar(world, item: str, onde: str = "despensa") -> bool:
    """Da despensa (ou da mochila) para o inventário: até uma pilha. False se não tem lugar."""
    n = guardado(world, item, onde)
    if n <= 0:
        return False
    s = slots(world)
    cabe = PILHA * s.count(item) - carregado(world, item) if item in s else 0
    if cabe <= 0:
        if "" not in s:
            return False
        cabe = PILHA
    _guardar(world, item, -min(n, cabe), onde)
    slots(world)
    return True


def abrir_espaco(world, item: str, onde: str = "despensa") -> bool:
    """Pega o item mesmo com tudo cheio: guarda a última pilha de flor (ou o último slot) no lugar."""
    if pegar(world, item, onde):
        return True
    s = slots(world)
    i = _ultima_flor(s)
    guardar_slot(world, LIVRES - 1 if i is None else i)
    return pegar(world, item, onde)


def nome(item: str) -> str:
    from game.config import GENETICS
    if item.startswith("semente:"):
        return f"a semente {GENETICS[item.split(':', 1)[1]]['nome']}"
    return {"flor": "o bud", "flor_zip": "a flor embalada", "terra": "a terra", "super_solo": "o super solo", "vaso": "o vaso", "neem": "o neem", "saco": "o saco grande", "regador": "o regador",
            "frasco": "o frasco", "oleo": "o óleo", "lampada": "a HPS", "lampada_led": "a LED", "lampada_quantum": "a Quantum Bar", "tesoura": "a tesoura", "prensado": "o prensado"}.get(item, item)


def precisa(world, obj) -> str | None:
    """O item que o objetivo do guia pede na mão (None: nenhum)."""
    from game import guia
    if obj.id in ("encher", "por_vaso", "fumar", "dichavar"):
        return {"encher": "regador", "por_vaso": "vaso"}.get(obj.id, "prensado")
    if obj.alvo == "prensado":
        return "prensado"
    if obj.espera or obj.id in ("lupa", "mudar_vaso") or not (isinstance(obj.alvo, tuple) and obj.alvo[0] == "vaso"):
        return None
    pot = world.pots[obj.alvo[1]]
    if pot.plant is None:
        if not pot.soil:
            return qual_terra(world)
        return next((str(i) for i in obj.itens if str(i).startswith("semente:")), None) \
            or guia._seed_tool(world.inv, guia._falta_plantar(world))
    if not pot.plant.alive:
        return None
    if obj.id == "neem":
        return "neem"
    return "tesoura" if pot.plant.harvestable else "regador" if pot.plant.thirsty else None
