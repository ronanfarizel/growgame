"""A vida no quarto do Ronnie: a bagunça do chão, a lata de lixo, a geladeira e o fogareiro.

Arrumar é opcional: aparece no cartão do objetivo enquanto a primeira planta cresce (Ronan, 21/12). E pega uma peça,
E na lixeira joga fora, uma por vez; a roupa não é lixo, vai para cima da cama. Embaixo de cada peça tem sujeira: com o
chão livre, E em cada montinho dá uma varrida (Ronan, 22/12), e só aí o quarto está arrumado. As peças saem da arte do chão (quarto_tapete.png), cada uma no seu retângulo.
"""
from __future__ import annotations

from game.casa import cabe_regador
from game.planta import PREDIO

# os lugares no prédio; no quartinho da borracharia são outros: quem pode mudar de casa pergunta para world.planta
LIXEIRA, GELADEIRA, FOGAREIRO, PIA, DESPENSA = map(PREDIO.lugar, ("lixeira", "geladeira", "fogareiro", "pia", "despensa"))
MOVEIS = PREDIO.moveis

# id: (tile, retângulos em quarto_tapete.png, "Pegar ...", o que ele diz ao pegar)
PECAS = {
    "latas": ((2, 5), ((197, 249, 15, 26), (172, 254, 24, 18)), "Pegar as latas", "Isso tá aí desde o mês passado."),
    "pizza": ((5, 2), ((547, 234, 58, 44),), "Pegar a caixa de pizza", "Ainda tem uma borda. Não. Nem pensar."),
    "roupa": ((5, 5), ((352, 309, 64, 38),), "Pegar a roupa do chão", "Essa ainda dá pra usar. Opa, $ 5 no bolso!"),
}
BOLSO = 5                   # o que estava no bolso da calça

GELADEIRA_FALAS = ["Meia cebola e uma garrafa d'água.", "Ela faz mais barulho do que gela.",
                   "Vazia. Mas a luzinha acende."]
FOGAREIRO_FALAS = ["Duas bocas. Uma funciona.", "O gás tá no fim. Quando não tá?",
                   "Um dia eu tenho um fogão de quatro bocas."]
PIA_FALAS = ["Pinga a noite toda. Já virou companhia.", "A água sai. Um dia sai quente."]
PNEUS_FALAS = ["O Marcão jura que são meia-vida. Meia-vida de *quem*?", "Pneu na parede segura o frio. Acho.",
               "Se tudo der errado, eu tenho cinco pneus que não são meus."]
VASSOURA = "Agora aparece a sujeira. Cadê a vassoura?"
PRONTO = ["Olha só. Dá pra ver o chão.", "Quarto arrumado, cabeça no lugar. Agora é cuidar da planta."]


def estado(world) -> dict:
    return world.stats.setdefault("quarto", {"lixo": [], "mao": None})


def no_chao(world) -> list[str]:
    q = world.stats.get("quarto") or {"lixo": [], "mao": None}
    return [p for p in PECAS if p not in q["lixo"] and p != q["mao"]]


def sujeira(world) -> list[str]:
    """Os montinhos que ainda estão no chão (save de antes da vassoura não tem nenhum)."""
    return list((world.stats.get("quarto") or {}).get("po", []))


def a_varrer(world) -> list[str]:
    """O que dá para varrer agora: só depois de tirar tudo do chão. Com um vaso em cima, ninguém vê: não conta."""
    if na_mao(world) or no_chao(world):
        return []
    return [p for p in sujeira(world) if world.object_at(*PECAS[p][0]) is None]


def varrer(world, pid: str) -> str:
    q = estado(world)
    if pid not in q.get("po", []):
        return ""
    q["po"].remove(pid)
    falta = len(a_varrer(world))
    if not falta:
        q["po"] = []
        from game import roteiro
        roteiro.fala(world, *PRONTO)
    return "Chão limpo" if not falta else f"Varreu ({len(PECAS) - falta} de {len(PECAS)})"


def pode_encher(world) -> bool:
    from game import inventario
    return inventario.carregado(world, "regador") > 0 and world.inv.agua < cabe_regador(world)


def encher(world) -> str:
    """A pia enche o regador (casa.cabe_regador diz quantas regas)."""
    if not pode_encher(world):
        return ""
    world.inv.agua = cabe_regador(world)
    return f"Regador cheio: {world.inv.agua} regas"


def lava_louca(world) -> bool:
    """Tem louça na pia, e o regador vazio não está na frente."""
    from game import tarefas
    return tarefas.ativa(world) == "louca" and not (pode_encher(world) and world.inv.agua <= 0)


def na_mao(world) -> str | None:
    return (world.stats.get("quarto") or {}).get("mao")


def feito(world) -> int:
    return len((world.stats.get("quarto") or {}).get("lixo", []))


def arrumado(world) -> bool:
    return feito(world) == len(PECAS) and not a_varrer(world)


def liberado(world) -> bool:
    """Depois que a 1ª semente foi plantada: antes disso a história não deixa espera nenhuma."""
    from game import roteiro
    e = roteiro.etapa(world)
    return roteiro.livre(world) or (e in roteiro.IDS and roteiro.IDS.index(e) >= roteiro.IDS.index("crescer1"))


def destino(world) -> tuple[int, int]:
    """Para onde vai o que está na mão: a roupa para a cama, o resto para a lixeira."""
    return world.planta.cama[0] if na_mao(world) == "roupa" else world.planta.lugar("lixeira") or world.planta.cama[0]


def alvos(world) -> list[tuple[int, int]]:
    """Os tiles que o E alcança por causa da arrumação: o destino do que está na mão, senão as peças do chão."""
    if na_mao(world):
        return [destino(world)]
    return [PECAS[p][0] for p in no_chao(world) or a_varrer(world)] if liberado(world) else []


def peca_em(world, tile) -> str | None:
    if na_mao(world) or not liberado(world):
        return None
    return next((p for p in no_chao(world) if PECAS[p][0] == tuple(tile)), None)


def po_em(world, tile) -> str | None:
    if not liberado(world):
        return None
    return next((p for p in a_varrer(world) if PECAS[p][0] == tuple(tile)), None)


def rotulo(world, tile) -> str:
    """O que o E faz neste tile ("" = nada da arrumação nem dos móveis)."""
    p = peca_em(world, tile)
    if p:
        return PECAS[p][2]
    if po_em(world, tile):
        return "Varrer"
    if na_mao(world) == "roupa" and tuple(tile) == world.planta.cama[0]:
        return "Deixar a roupa na cama"
    movel = world.planta.moveis.get(tuple(tile))
    from game import tarefas
    if movel == "pia" and lava_louca(world):
        return "Lavar a louça"
    if movel == "fogareiro" and tarefas.pode_cafe(world):
        return "Passar um café"
    if movel == "lixeira":
        return "Jogar no lixo" if na_mao(world) and destino(world) == tuple(tile) else ""
    if movel == "pia":
        return "Encher o regador" if pode_encher(world) else "Abrir a torneira"
    return {"geladeira": "Abrir a geladeira", "fogareiro": "Olhar o fogareiro", "despensa": "Abrir a despensa", "pneus": "Olhar os pneus"}.get(movel, "")


def pegar(world, tile) -> str:
    p = peca_em(world, tile)
    if p is None:
        return ""
    estado(world)["mao"] = p
    estado(world).setdefault("po", []).append(p)                  # o que estava embaixo dela
    if p == "roupa":
        world.inv.money += BOLSO
    return PECAS[p][3]


def jogar(world) -> str:
    q = estado(world)
    if not q["mao"]:
        return ""
    roupa = q["mao"] == "roupa"
    q["lixo"].append(q["mao"])                                   # "lixo" = o que já saiu do chão
    q["mao"] = None
    if roupa:
        q["na_cama"] = True
    if not no_chao(world):
        from game import roteiro
        roteiro.fala(world, *([VASSOURA] if a_varrer(world) else PRONTO))
    return f"{'Na cama' if roupa else 'No lixo'} ({feito(world)} de {len(PECAS)})"


def falas_do_movel(world, tile) -> list[str]:
    falas = {"geladeira": GELADEIRA_FALAS, "fogareiro": FOGAREIRO_FALAS, "pia": PIA_FALAS, "pneus": PNEUS_FALAS}[world.planta.moveis[tuple(tile)]]
    return [falas[world.clock.dia % len(falas)]]


def lixeira_cheia(world) -> int:
    """0 vazia, 1 pela metade, 2 cheia: o quadro da arte."""
    return min(2, sum(p != "roupa" for p in (world.stats.get("quarto") or {}).get("lixo", [])))


def convite(world) -> tuple[str, tuple[int, int]] | None:
    """O que o cartão do objetivo oferece enquanto se espera, e onde fica."""
    if arrumado(world) or not liberado(world):
        return None
    if na_mao(world):
        return ("deixe a roupa na cama (E)" if na_mao(world) == "roupa" else "jogue na lixeira (E)"), destino(world)
    if not no_chao(world):
        po = a_varrer(world)
        return f"varra o chão ({len(PECAS) - len(po)}/{len(PECAS)}) (E)", PECAS[po[0]][0]
    return f"arrume o quarto ({feito(world)}/{len(PECAS)}): pegue a bagunça (E)", PECAS[no_chao(world)[0]][0]
