"""Antonio no DarkChat: o começo do jogo. O Ronnie chama o Antonio para comprar um tijolinho de prensado,
o Antonio responde e passa no quarto (cena de diálogo), onde os dois se conhecem e o Ronnie paga.

Python puro (sem pygame). Estado em world.antonio:
- etapa 0: ainda não chamou (ou chamou e ficou sem grana); 1: mandou mensagem, esperando resposta;
  2: o Antonio respondeu e está a caminho (chega na hora "chega"); 3: negócio fechado.
- chat: [[hora absoluta, quem, texto]] como as conversas de pedido; lido: quantas mensagens já viu.
"""
from __future__ import annotations

from game.config import TIJOLO_PRICE, TIJOLO_PIECES, ANTONIO_HOURS, MOTOBOY_FEE

NOME = "Antonio"
PRIMEIRA = "Fala Antonio, tá com um tijolinho aí? Tô querendo dar uma relaxada esse fim de semana"
DE_NOVO = "Fala Antonio, agora tenho a grana. Ainda tem aquele tijolinho?"


def new_state() -> dict:
    return {"etapa": 0, "chat": [], "lido": 0, "enviado": None, "chega": None}


def unread(world) -> int:
    """Mensagens novas do Antonio; no começo do jogo conta 1 (a conversa esperando você chamar)."""
    a = world.antonio
    if a["etapa"] == 0 and not a["chat"]:
        return 1
    return len(a["chat"]) - a["lido"]


def message_label(world) -> str | None:
    """A mensagem que dá para mandar agora (None se não tem o que mandar)."""
    a = world.antonio
    if a["etapa"] != 0:
        return None
    return DE_NOVO if a["chat"] else PRIMEIRA


def send(world) -> str:
    a = world.antonio
    txt = message_label(world)
    if txt is None:
        return "Já mandou."
    now = world.abs_hour
    a["chat"].append([now, "eu", txt])
    a["lido"] = len(a["chat"])
    a["etapa"], a["enviado"] = 1, now
    return "Mensagem enviada pro Antonio."


def status(world) -> str:
    a = world.antonio
    return {0: "", 1: "visto", 2: f"chega {a['chega'] % 24:02d}h" if a["chega"] is not None else "", 3: "amigo"}[
        a["etapa"]]


def tick(world, now: int) -> list[str]:
    """Uma hora passou: o Antonio responde e, na hora marcada, bate na porta."""
    a = world.antonio
    if a["etapa"] == 1 and now >= a["enviado"] + 1:
        primeira = len(a["chat"]) == 1
        a["chat"] += [
            [now, "ele", "Opa! Quem passou meu contato? Kkkk tranquilo" if primeira else "Opa, ainda tenho sim"],
            [now, "ele", "Cara, eu tenho um aqui comigo de um cliente que deu pra trás, vou repassar pra você"],
            [now, "ele", f"$ {TIJOLO_PRICE}. Passo aí em {ANTONIO_HOURS} hora"],
        ]
        a["etapa"], a["chega"] = 2, now + ANTONIO_HOURS
        return ["Antonio respondeu no DarkChat."]
    if a["etapa"] == 2 and now >= a["chega"] and not world.pending_encounter:
        world.pending_encounter = "antonio"
        return ["Bateram na porta."]
    return []


def encounter(world):
    """Cena na porta: o Antonio entrega o tijolinho, os dois se conhecem e o Ronnie paga."""
    from game.encounters import Encounter, NPCS, choice, say
    inv = world.inv
    falta = "" if inv.money >= TIJOLO_PRICE else "falta grana"

    def fechou(w):
        inv.money -= TIJOLO_PRICE
        inv.prensado += TIJOLO_PIECES
        w.antonio["etapa"] = 3
        w.antonio["chat"].append([w.abs_hour, "info", f"Comprou o tijolinho por $ {TIJOLO_PRICE}"])
        w.antonio["lido"] = len(w.antonio["chat"])
        seen = w.enc.setdefault("seen", [])
        if "motoboy" not in seen:                  # já se conheceram: não precisa se apresentar de novo
            seen.append("motoboy")
        return [say("npc", "Tamo junto, piá. Prensadão honesto: dichava que ainda sai umas *sementinhas*.", "rindo"),
                say("npc", f"E ó: eu também sou *motoboy*. Se um dia tu tiver o que vender, eu entrego por "
                           f"*$ {MOTOBOY_FEE}* a corrida.", "negociando"),
                say("npc", "Só embalado no *zip lock*. E bairro quente eu não arrisco: fica esperto com o *calor*.",
                    "neutro"),
                say("eu", "(Gente boa, o Antonio.)", "neutro", act="drink")]

    def chorar(w):
        return [say("npc", "Hahaha! Já tá no preço de amigo, parceiro. O cliente me deixou na mão.", "rindo"),
                {"choices": [choice(f"Tá bom, toma os $ {TIJOLO_PRICE}", fechou, not falta, falta),
                             choice("Deixa pra outra hora", sem_grana)]}]

    def sem_grana(w):
        w.antonio["etapa"], w.antonio["chega"] = 0, None
        return [say("npc", "Suave. Quando tiver, me chama no *DarkChat* que eu guardo pra tu.", "neutro")]

    return Encounter("antonio", NPCS["motoboy"]["nome"].split(" (")[0], "motoboy", [
        say("npc", "Ô de casa! É tu que me chamou no DarkChat?", "neutro"),
        say("eu", "Eu mesmo. Chega aí.", "desconfiado"),
        say("npc", "Prazer, piá, sou o *Antonio*. Tá aqui o tijolinho do cliente que deu pra trás.", "rindo"),
        say("npc", f"Fica *$ {TIJOLO_PRICE}*.", "negociando"),
        {"choices": [choice(f"Fechou, toma aí ($ {TIJOLO_PRICE})", fechou, not falta, falta),
                     choice(f"Faz por {TIJOLO_PRICE - 10}?", chorar),
                     choice("Tô sem grana agora", sem_grana)]},
    ])
