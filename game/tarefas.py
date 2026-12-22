"""O domingo de tarde (dia 2): o que fazer em casa enquanto a planta cresce (Ronan, 22/12).

Uma coisa puxa a outra: a louça na pia, o café no fogareiro, a Dona Marta que ouviu a colher na xícara (momentos.py, "acucar")
e o Antonio pedindo foto da planta (momentos.py, "antonio_dom"). O que não foi feito some quando o dia vira.
O café fica: um por dia, e ele anda mais rápido até ir dormir.

Python puro. Estado: world.stats["tarefas"] = ids feitas; world.stats["cafe"] = o último dia em que tomou.
"""
from __future__ import annotations

DIA, ETAPAS = 2, ("plantar2", "crescer2")
RITMO_CAFE = 1.25

LOUCA_FALA = "Três pratos e uma panela. A semana inteira tá aqui dentro."
CAFE_FALAS = ["Café preto, porque o açúcar acabou.", "Não conta pra ninguém, mas esse domingo tá bom."]


def feitas(world) -> list[str]:
    return world.stats.get("tarefas", [])


def _na_hora(world) -> bool:
    from game import roteiro
    return world.clock.dia == DIA and roteiro.etapa(world) in ETAPAS


def ativa(world) -> str | None:
    """A tarefa de agora: "louca", "cafe" ou "foto"."""
    if not _na_hora(world):
        return None
    from game import momentos
    f = feitas(world)
    if "foto" not in f and momentos.escolha(world, "antonio_dom") == "foto" and any(p.plant for p in world.pots):
        return "foto"
    return next((t for t in ("louca", "cafe") if t not in f), None)


def fazer(world, tid: str) -> bool:
    """Marca como feita. False se não era a hora dela."""
    if ativa(world) != tid:
        return False
    world.stats.setdefault("tarefas", []).append(tid)
    if tid == "foto":
        from game import contatos
        contatos.eu(world, "antonio", "[foto da planta]")
        contatos.ele(world, "antonio", "Olha só, piá. Tá mais bem cuidada que a minha moto.")
    return True


def convite(world) -> tuple[str, tuple] | None:
    """(texto, alvo) para o cartão do objetivo."""
    t = ativa(world)
    if t == "louca":
        return "Lave a louça na pia (E)", ("piso", *world.planta.lugar("pia"))
    if t == "cafe":
        return "Passe um café no fogareiro (E)", ("piso", *world.planta.lugar("fogareiro"))
    if t == "foto":
        i = next(i for i, p in enumerate(world.pots) if p.plant)
        return "O Antonio quer ver: tire uma foto da planta (Q)", ("vaso", i)
    return None


def pode_cafe(world) -> bool:
    return world.stats.get("cafe") != world.clock.dia and (ativa(world) == "cafe" or world.clock.dia > DIA)


def tomar_cafe(world) -> list[str]:
    """Devolve o que ele pensa (só na primeira vez)."""
    primeira = fazer(world, "cafe")
    world.stats["cafe"] = world.clock.dia
    return CAFE_FALAS if primeira else []


def ritmo(world) -> float:
    return RITMO_CAFE if world.stats.get("cafe") == world.clock.dia else 1.0
