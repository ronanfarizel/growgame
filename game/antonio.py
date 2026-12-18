"""Antonio no DarkChat: o começo do jogo. O Ronnie chama o Antonio para comprar um tijolinho de prensado,
o Antonio responde e passa no quarto (cena de diálogo), onde os dois se conhecem e o Ronnie paga.

Python puro (sem pygame). Estado em world.antonio:
- etapa 0: ainda não chamou (ou chamou e ficou sem grana); 1: mandou mensagem, esperando resposta;
  4: o Antonio perguntou quem passou o contato e espera o Ronnie dizer quem é;
  2: o Antonio lembrou dele e está a caminho (chega na hora "chega"); 3: negócio fechado.
- chat: [[hora absoluta, quem, texto]] como as conversas de pedido; lido: quantas mensagens já viu.
"""
from __future__ import annotations

from game.config import TIJOLO_PRICE, TIJOLO_PIECES, ANTONIO_HOURS

NOME = "Antonio"
PRIMEIRA = "Fala Antonio, tá com um tijolinho aí? Tô querendo dar uma relaxada esse fim de semana"
DE_NOVO = "Fala Antonio, agora tenho a grana. Ainda tem aquele tijolinho?"
QUEM_SOU = "É o Ronnie, lá do atacadão! O pessoal do depósito que me passou teu contato"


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
    if a["etapa"] == 4:
        return QUEM_SOU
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
    if a["etapa"] == 4:                              # disse quem é: ele lembra e já responde
        a["chat"] += [
            [now, "ele", "Ahhh, o Ronnie do atacadão! Lembro sim, piá, kkkk. Quanto tempo!"],
            [now, "ele", "Tenho um tijolinho aqui de um cliente que deu pra trás, vou repassar pra você"],
            [now, "ele", f"$ {TIJOLO_PRICE}. Dou um pulinho aí em {ANTONIO_HOURS} hora"],
        ]
        a["etapa"], a["chega"] = 2, now + ANTONIO_HOURS
        a["lido"] = len(a["chat"])
        return "O Antonio lembrou de você: passa aí em 1 hora."
    a["etapa"], a["enviado"] = 1, now
    return "Mensagem enviada pro Antonio."


def status(world) -> str:
    a = world.antonio
    return {0: "", 1: "visto", 4: "esperando você", 2: f"chega {a['chega'] % 24:02d}h" if a["chega"] is not None
            else "na porta", 3: "amigo"}[a["etapa"]]


def tick(world, now: int) -> list[str]:
    """Uma hora passou: o Antonio responde e, na hora marcada, bate na porta."""
    a = world.antonio
    if a["etapa"] == 1 and now >= a["enviado"] + 1:
        if len(a["chat"]) == 1:                      # primeira vez: não sabe quem é
            a["chat"].append([now, "ele", "Opa! Quem te passou meu contato?"])
            a["etapa"] = 4
            return ["Antonio respondeu no DarkChat."]
        a["chat"] += [
            [now, "ele", "Opa, ainda tenho sim"],
            [now, "ele", f"$ {TIJOLO_PRICE}. Dou um pulinho aí em {ANTONIO_HOURS} hora"],
        ]
        a["etapa"], a["chega"] = 2, now + ANTONIO_HOURS
        return ["Antonio respondeu no DarkChat."]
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
        w.antonio["chat"].append([w.abs_hour, "info", f"Comprou o tijolinho por $ {TIJOLO_PRICE}"])
        w.antonio["lido"] = len(w.antonio["chat"])
        seen = w.enc.setdefault("seen", [])
        if "motoboy" not in seen:                  # já se conheceram: não precisa se apresentar de novo
            seen.append("motoboy")
        return [say("npc", "Tamo junto! Vou nessa que tenho entrega. Se precisar de *motoboy*, me chama no "
                           "*DarkChat*.", "rindo"),
                say("eu", "(Bora dar uma relaxada.)", "neutro", act="drink")]

    def sem_grana(w):
        w.antonio["etapa"], w.antonio["chega"] = 0, None
        return [say("npc", "Suave. Quando tiver, me chama no *DarkChat* que eu guardo pra tu.", "neutro")]

    return Encounter("antonio", NPCS["motoboy"]["nome"].split(" (")[0], "motoboy", [
        say("npc", "Ô Ronnie! Quanto tempo, piá! Tá aqui o *tijolinho*, preço de amigo: *$ "
                   f"{TIJOLO_PRICE}*.", "rindo"),
        {"choices": [choice(f"Valeu, Antonio! Toma os $ {TIJOLO_PRICE}", fechou, not falta, falta),
                     choice("Tô sem grana agora", sem_grana)]},
    ])
