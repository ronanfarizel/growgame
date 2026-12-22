"""Antonio: motoboy do bairro. No dia 0 vende o tijolinho; depois entrega as compras da Loja (batendo na porta)
e leva o corre para os clientes por $ 30 a corrida.

Python puro (sem pygame). Estado em world.antonio:
- etapa 0: ainda não combinou o tijolinho; 2: a caminho (bate na porta na hora "chega"); 3: comprou o tijolinho.
A conversa dele no DarkChat fica em world.contatos["antonio"] (game/contatos.py); o roteiro (game/roteiro.py)
decide o que o Ronnie manda.
"""
from __future__ import annotations

import random

from game.config import TIJOLO_PRICE, TIJOLO_PIECES, ANTONIO_HOURS, MOTOBOY_FEE

NOME = "Antonio"


def new_state() -> dict:
    return {"etapa": 0, "chega": None}


def vindo(world, hours: int = ANTONIO_HOURS) -> None:
    a = world.antonio
    a["etapa"], a["chega"] = 2, world.abs_hour + hours


def status(world) -> str:
    a = world.antonio
    if a["etapa"] == 2:
        return f"chega {a['chega'] % 24:02d}h" if a["chega"] is not None else "na porta"
    return ""


def tick(world, now: int) -> list[str]:
    """Na hora marcada, o Antonio bate na porta com o tijolinho."""
    a = world.antonio
    if a["etapa"] == 2 and a["chega"] is not None and now >= a["chega"] and not world.pending_encounter:
        world.pending_encounter = "antonio"
        a["chega"] = None                            # já bateu: não bate de novo enquanto a porta abre
        return ["Bateram na porta."]
    return []


def encounter(world):
    """Cena na porta, rápida: o Antonio deixa o tijolinho, o Ronnie paga e ele vai embora (tem entrega)."""
    from game.encounters import Encounter, NPCS, choice, say
    inv = world.inv
    falta = "" if inv.money >= TIJOLO_PRICE else "falta grana"

    def fechou(w):
        inv.money -= TIJOLO_PRICE
        inv.prensado += TIJOLO_PIECES
        inv.prensado_lacrado += 1
        w.antonio["etapa"] = 3
        seen = w.enc.setdefault("seen", [])
        if "motoboy" not in seen:
            seen.append("motoboy")
        return [say("npc", "Tamo junto, piá! Vou nessa que tenho entrega. Bom fim de semana!", "rindo"),
                say("eu", "Valeu, Antonio! Bom trampo aí.", "neutro")]

    def chorar(w):                    # dizer não aqui travaria a história: ele pechincha, não cola e compra
        return [say("npc", "Hahaha! Nem se eu quisesse, piá. Já é preço de amigo do Vitin.", "rindo"),
                say("eu", "(Valeu a tentativa.) Tá, toma aí.", "sem_graca"), *fechou(w)]

    def sem_grana(w):
        w.antonio["etapa"], w.antonio["chega"] = 0, None
        return [say("npc", "Suave. Quando tiver, me chama no *DarkChat* que eu guardo pra tu.", "neutro")]

    return Encounter("antonio", NPCS["motoboy"]["nome"].split(" (")[0], "motoboy", [
        say("npc", "Salve, piá! Tu que é o Ronnie, amigo do Vitin? Tá aqui o *tijolinho*: *$ "
                   f"{TIJOLO_PRICE}*.", "rindo"),
        {"choices": [choice(f"Valeu, Antonio! Toma os $ {TIJOLO_PRICE}", fechou, not falta, falta),
                     choice("Tô sem grana agora", sem_grana) if falta
                     else choice(f"Faz por $ {TIJOLO_PRICE - 20}?", chorar)]},
    ])


GENERICO = {"manhã": ["Bom dia, piá! Tu é minha primeira entrega.", "Bom dia! Trouxe antes até do meu café."],
            "tarde": ["Opa, entrega pra ti, piá! Sol de rachar nessa moto.",
                      "Toma aí. Embalagem discreta dessa vez, hein? Hahaha"],
            "noite": ["Última do dia, piá. Depois dessa é só sofá.", "Boa noite! Mais uma da loja de grow."]}


def so_deixa(world) -> bool:
    """Depois da história ele conversa uma vez por dia; nas outras entregas só deixa na porta."""
    from game import roteiro
    return (roteiro.livre(world) or roteiro.etapa(world) in roteiro.ABERTAS) \
        and world.stats.get("antonio_papo") == world.clock.dia


def entrega(world):
    """O Antonio bate na porta com as compras da Loja. Nos dias 1 e 2 é a conversa da história.
    As compras só entram no inventário na despedida, quando ele entrega na mão (Ronan, 22/12)."""
    from game import roteiro
    from game.encounters import Encounter, NPCS, choice, say
    itens = world.entregue[:]
    world.entregue.clear()
    nome = NPCS["motoboy"]["nome"].split(" (")[0]
    contagem = {i: itens.count(i) for i in itens}
    lista = ", ".join(f"{n}x {i}" if n > 1 else i for i, n in contagem.items()) or "a encomenda"
    etapa = roteiro.etapa(world)

    def pega(w):
        from game.economy import receber_entregas
        w.events += [m for m in receber_entregas(w) if not m.startswith("Antonio entregou")]      # ele acabou de dizer o que é
        return []

    if etapa == "entrega1":
        def fim(w):
            pega(w)
            roteiro.flag(w, "antonio_d1")
            return [say("npc", "Valeu, piá. Até mais!", "rindo")]
        return Encounter("entrega", nome, "motoboy", [
            say("npc", "Eai, piá! Eu trabalho fazendo entregas normais também, sabia?", "rindo"),
            say("npc", "Essa embalagem de loja de grow podia vir mais discreta, né? Hahaha", "rindo"),
            say("eu", "(Putz... que vergonha.)", "sem_graca"),
            say("npc", "Oh piá, hahaha, nem se preocupa.", "neutro"),
            say("npc", "Se tu quiser uma renda a mais, posso entregar umas coisas pra você também. Cobro *$ "
                       f"{MOTOBOY_FEE}* fixo por entrega aqui pela região.", "negociando"),
            say("npc", "E tem um mano que é meio sinistro, mas não é perigoso. Vou te passar o contato: ele vem "
                       "aqui em mãos e compra o que tu quiser vender, sempre...", "negociando"),
            say("npc", "...mas bom deixar claro: ele tem *exigências*.", "neutro"),
            {"choices": [choice("Valeu, Antonio! Vou falar com ele.", fim)]},
        ])

    if etapa == "entrega2":
        def fim2(w):
            pega(w)
            roteiro.flag(w, "antonio_d2")
            return [say("eu", "Pode deixar, Antonio. Valeu!", "neutro")]
        return Encounter("entrega", nome, "motoboy", [
            say("npc", "Salve, piaaa! Toma tua entrega: a *tesoura de poda*.", "rindo"),
            say("npc", "Viu, esquece de mim não se precisar de alguém pra entregar o corre.", "negociando"),
            {"choices": [choice("Fechou!", fim2)]},
        ])

    from game.momentos import periodo
    world.stats["antonio_papo"] = world.clock.dia
    falas = GENERICO.get(periodo(world.clock.hour), GENERICO["noite"])
    fala = random.Random(world.abs_hour * 31 + len(itens)).choice(falas)
    return Encounter("entrega", nome, "motoboy", [
        say("npc", fala, "rindo"),
        say("npc", f"Tá aqui: *{lista}*.", "neutro"),
        {"choices": [choice("Valeu, Antonio!", pega)]},
    ])
