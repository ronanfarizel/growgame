"""Os gatos da Dona Marta entraram pela janela (ideia do Ronan, 21/12): dia 4, três escondidos no quarto.

Começa num momento de porta (momentos.py, id "gatos"). Quem atende procura: um rabo ou uma orelha aparece, E pega.
Com os três, ele sai pelo corredor com todos no colo até a porta dela (game/corredor.py, CorredorGatos; Ronan, 22/12).
Quem não achar todos não perde nada: de noite eles saem por onde entraram.
"""
from __future__ import annotations

from game.config import BED_TILES
from game.planta import PREDIO
from game.quarto import GELADEIRA, LIXEIRA

ALIVIO = -12                    # ela explica o movimento para o síndico

# id: (tile, nome, o que ele diz ao achar)
GATOS = {
    "mingau": (GELADEIRA, "Mingau", "Mingau, em cima da geladeira. Óbvio. É o lugar mais alto."),
    "farofa": (BED_TILES[-1], "Farofa", "Farofa! Essa cama já tem dono. Mal arrumada, mas tem."),
    "fiapo": (LIXEIRA, "Fiapo", "Fiapo, sai do lixo. Isso aí não é hotel."),
}


def procurando(world) -> bool:
    return world.stats.get("momentos", {}).get("gatos") == "procurando"


def achados(world) -> list[str]:
    return world.stats.get("gatos", [])


def escondidos(world) -> list[str]:
    return [g for g in GATOS if g not in achados(world)] if procurando(world) and world.planta is PREDIO else []


def em(world, tile) -> str | None:
    return next((g for g in escondidos(world) if GATOS[g][0] == tile), None)


def alvos(world) -> list[tuple[int, int]]:
    return [GATOS[g][0] for g in escondidos(world)]


def pegar(world, tile) -> str:
    """Devolve o que ele diz. No terceiro, ele já sai com os gatos para o corredor."""
    g = em(world, tile)
    if g is None:
        return ""
    world.stats.setdefault("gatos", []).append(g)
    if not escondidos(world):
        world.stats["momentos"]["gatos"] = "achou"
        world.stats["gatos_no_colo"] = True
    return GATOS[g][2]


def levando(world) -> bool:
    """Achou os três e ainda não devolveu: a próxima cena é o corredor."""
    return bool(world.stats.get("gatos_no_colo"))


def convite(world) -> tuple[str, tuple[int, int]] | None:
    resta = escondidos(world)
    if not resta:
        return None
    return f"ache os gatos da Dona Marta ({len(GATOS) - len(resta)}/{len(GATOS)})", GATOS[resta[0]][0]


def encontro(world, kind: str):
    from game.encounters import NPCS, Encounter, choice, say
    st = world.stats.setdefault("momentos", {})

    def procurar(w):
        st["gatos"] = "procurando"
        return [say("npc", "O Mingau, a Farofa e o Fiapo. Se um te morder, é carinho.", "esperta"),
                say("eu", "(Três gatos num quarto de seis passos. Quão difícil pode ser?)", "neutro")]

    def negar(w):
        st["gatos"] = "procurando"
        return [say("eu", "Aqui não entrou gato nenhum, Dona Marta.", "neutro"),
                say("eu", "(...Miau.)", "sem_graca"),
                say("npc", "Esse *miau* foi seu, menino?", "esperta"),
                say("eu", "(Tem gato no meu quarto.)", "sem_graca")]

    def devolver(w):
        from game import momentos
        w.stats.pop("gatos_no_colo", None)
        momentos._efeito(w, calor=ALIVIO)
        return [say("npc", "E o síndico veio perguntar desse entra e sai. Eu disse que é entrega de ração.", "esperta"),
                say("eu", "(Ela sabe. Ela sempre soube.)", "sem_graca")]

    if kind == "gatos":
        passos = [say("npc", "Ronnie! Sumiram três gatos meus. A sua janela tá aberta?", "neutro"),
                  say("eu", "Tá sempre aberta, Dona Marta. Por causa do... calor.", "sem_graca"),
                  {"choices": [choice("Vou procurar", procurar), choice("Aqui não entrou nenhum", negar)]}]
    else:
        passos = [say("npc", "Meus meninos! E veio um na cabeça, igualzinho eu.", "neutro"),
                  say("eu", "(Eu não sinto mais o braço.)", "sem_graca"),
                  say("npc", "Eles te deram trabalho?", "neutro"),
                  {"choices": [choice("Nem um pouco", devolver), choice("Um deles dormiu na minha cama", devolver)]}]
    return Encounter(kind, NPCS["vizinha"]["nome"], "vizinha", passos)
