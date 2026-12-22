"""A aba Casa da Loja: onde o dinheiro grande vai no jogo livre (depois da semana da história). Python puro.

Cada melhoria se compra uma vez, vale no patrimônio e muda uma coisa só, que o jogador sente no dia.
Estado em world.stats["casa"]: a lista do que ele já tem.
"""
from __future__ import annotations

from game.config import DEMO_DAYS, POT_SLOTS, REGADOR_CABE, VASOS_APE_NOVO

# id: (nome na Loja, o que muda, preço)
MELHORIAS = {
    "regador_grande": ("Regador grande", "8 regas por enchida", 120),
    "olho_magico": ("Olho mágico", "O síndico bate metade das vezes", 350),
    "cama": ("Cama de verdade", "Dá pra dormir a partir das 18h", 600),
    "moto": ("Moto do Antonio", "Cada entrega faz metade do movimento", 1800),
    "chave": ("Chave do apê novo", "Cabem 6 vasos e bate sol em todo canto", 40000),
}
CABE_GRANDE, DORME_CEDO = 8, 18
# A mudança: o apê novo fica longe do síndico (MUDANCA é de save que não passou pelo despejo)
MUDANCA = ["Dois andares acima. Mesmo prédio, mesmo elevador quebrado.",
           "Subi a cama, a geladeira, o PC. As plantas eu levei no colo, uma por uma.",
           "Parede limpa. Janela grande. E a chave é minha."]
MUDANCA_LONGE = ["Do outro lado da cidade. O elevador funciona. Ninguém anota nada.", *MUDANCA[1:]]
CHEGOU = ["Aqui bate sol em todo canto.", "Cabem mais dois vasos fácil."]


def aberta(world) -> bool:
    return world.clock.dia > DEMO_DAYS


def tem(world, item: str) -> bool:
    return item in world.stats.get("casa", ())


def receber(world, item: str) -> None:
    tenho = world.stats.setdefault("casa", [])
    if item not in tenho:
        tenho.append(item)


def morou(world) -> bool:
    return bool(world.stats.get("ape_novo"))


def lugar(world) -> str:
    """Qual quarto desenhar: "" (o primeiro), "quartinho" (depois do despejo) ou "ape"."""
    from game import despejo
    return "ape" if morou(world) else "quartinho" if despejo.feito(world) else ""


def mudanca(world) -> list[str]:
    from game import despejo
    return MUDANCA_LONGE if despejo.feito(world) else MUDANCA


def pode_mudar(world) -> bool:
    return tem(world, "chave") and not morou(world) and not world.pending_encounter


def mudar(world) -> None:
    """Tudo vai junto; a bagunça do chão do quarto velho fica para trás."""
    from game import quarto
    from game import planta
    world.stats["ape_novo"] = True
    planta.arruma_vasos(world)
    world.player_pos = list(world.planta.comeco)
    q = quarto.estado(world)
    q["lixo"], q["mao"], q["na_cama"] = list(quarto.PECAS), None, False
    q["po"] = []


def max_vasos(world) -> int:
    return VASOS_APE_NOVO if morou(world) else len(POT_SLOTS)


def valor(world) -> float:
    return sum(MELHORIAS[i][2] for i in world.stats.get("casa", ()) if i in MELHORIAS)


def itens(world) -> list[dict]:
    """As linhas da aba (o que ele já tem sai da lista)."""
    if not aberta(world):
        return []
    vem = {d["item"] for d in world.market.deliveries}
    return [{"id": i, "rotulo": nome, "desc": "A caminho" if i in vem else desc, "preco": preco, "ok": i not in vem,
             "cat": "casa"} for i, (nome, desc, preco) in MELHORIAS.items() if not tem(world, i)
            and not (i == "olho_magico" and lugar(world) == "quartinho")]          # lá não tem síndico


def cabe_regador(world) -> int:
    return CABE_GRANDE if tem(world, "regador_grande") else REGADOR_CABE
