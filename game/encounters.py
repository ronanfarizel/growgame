"""Encontros no quarto: gente que bate na porta e puxa conversa (cena de diálogo com retratos).

Python puro (sem pygame), para dar para testar. Um encontro é um roteiro: uma lista de passos.
- fala:   {"who": "npc" | "eu", "text": "..."}
- escolha: {"choices": [{"label", "ok", "why", "do"}]}; "do(world)" aplica o efeito e devolve os próximos passos.

Encontros de agora:
- motoboy:  na primeira mensagem de comprador, o Antonio aparece e se apresenta (uma vez só).
- vizinha:  com o calor alto, a Dona Marta (70 anos, fuma pra dor nas costas) sente o cheiro e bate na porta.
- porta:    com alguma reputação, um comprador aparece na porta sem avisar.
"""
from __future__ import annotations

import random

from game.config import (BUYERS, MOTOBOY_FEE, MOTOBOY_HOURS, STAR_PRICE, ENC_VIZINHA_HEAT,
                         ENC_VIZINHA_CHANCE, ENC_VIZINHA_COOLDOWN, ENC_PORTA_REP, ENC_PORTA_CHANCE,
                         ENC_PORTA_COOLDOWN, ENC_PORTA_HEAT, ENC_PORTA_GRAMS, ENC_HOURS, MARTA_GRAMS,
                         MARTA_AMBAR)
from game.economy import market_factor

NPCS = {
    "motoboy": {"nome": "Antonio (motoboy)", "retrato": "motoboy"},
    "vizinha": {"nome": "Dona Marta", "retrato": "vizinha"},
    "porta": {"nome": "", "retrato": "comprador"},        # nome do comprador sorteado
}


def say(who: str, text: str, pose: str | None = None, act: str | None = None) -> dict:
    """Uma fala. pose: muda o gesto de quem fala a partir daqui (veja retratos.POSES). *trecho* = destaque.
    act: ação pontual do retrato animado quando a fala começa ("drag" = trago, "drink" = gole na lata)."""
    return {"who": who, "text": text, "pose": pose, "act": act}


def choice(label: str, do, ok: bool = True, why: str = "") -> dict:
    return {"label": label, "do": do, "ok": ok, "why": why}


class Encounter:
    """Um encontro montado para o mundo de agora: quem é, o roteiro e as mensagens que sobram para o HUD."""

    def __init__(self, kind: str, name: str, portrait: str, steps: list[dict]) -> None:
        self.kind, self.name, self.portrait, self.steps = kind, name, portrait, steps


# ---------------------------------------------------------------- roteiros
def motoboy(world) -> Encounter:
    """Antonio: motoboy, cria de Curitiba (corta-vento branco, óculos juliete), malandro e gente boa. Conhece todo mundo e não arrisca a moto à toa."""
    def fechou(w):
        return [say("npc", "Tamo junto. Encomenda, tu combina pelo *DarkChat* que eu passo na hora.", "neutro"),
                say("npc", "Só uma coisa: bairro quente, eu não arrisco. Fica esperto com o *calor*.", "negociando")]

    def chorar(w):
        return [say("npc", "Dez? Hahaha! Gasolina tá cara, parceiro.", "rindo"),
                say("npc", "Faz as entregas certinho que um dia a gente conversa.", "neutro"),
                say("eu", "(Valeu a tentativa.)", "sem_graca", act="drink")]

    return Encounter("motoboy", NPCS["motoboy"]["nome"], "motoboy", [
        say("npc", "Ô de casa! Tu que é o novato que tá vendendo por aqui?", "neutro"),
        say("eu", "Depende de quem tá perguntando.", "desconfiado"),
        say("npc", "Relaxa, piá, sou o *Antonio*. Faço as entregas do bairro todo.", "rindo"),
        say("npc", f"É *$ {MOTOBOY_FEE}* por corrida, em {MOTOBOY_HOURS} hora chega no cliente. Embalado no "
                   "*zip lock*, senão eu não levo.", "negociando"),
        {"choices": [choice("Fechou, Antonio.", fechou), choice(f"$ {MOTOBOY_FEE}? Faz por 10?", chorar)]},
    ])


def _take_grams(inv, grams: float, ambar_first: bool = False) -> None:
    """Tira da gaveta gastando primeiro os lotes de menor qualidade (com ambar_first, os âmbar antes)."""
    need = float(grams)
    for lot in sorted(inv.harvest, key=lambda h: (not (ambar_first and h.get("ambar")), h["stars"], h["grams"])):
        use = min(need, lot["grams"])
        lot["grams"] = round(lot["grams"] - use, 1)
        need -= use
        if need <= 0:
            break
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]


def vizinha(world, rnd: random.Random) -> Encounter:
    """Dona Marta, uns 70 anos, mora no fim do corredor. Sente o cheiro de longe e sabe muito bem o que é:
    fuma para aliviar a dor nas costas. Pode virar aliada (e cobrir o cheiro) ou a fofoqueira do prédio."""
    m, inv = world.market, world.inv
    have = sum(h["grams"] for h in inv.harvest)
    pesada = sum(h["grams"] for h in inv.harvest if h.get("ambar")) >= MARTA_GRAMS   # tem flor âmbar
    price = round(MARTA_GRAMS * door_price(world) * (MARTA_AMBAR if pesada else 1), 2)
    why = "falta produto" if have < MARTA_GRAMS else ""

    def dar(w):
        _take_grams(inv, MARTA_GRAMS, pesada)
        m.heat = max(0.0, m.heat - 20)
        return [say("npc", "Ai, Deus te abençoe, meu filho. Hoje eu durmo sem dor.", "neutro"),
                say("npc", "Se alguém perguntar desse cheiro, é o meu *chá de ervas*. Pode deixar comigo.", "esperta")]

    def vender(w):
        _take_grams(inv, MARTA_GRAMS, pesada)
        inv.money += price
        world.note_sale(MARTA_GRAMS, price)
        m.heat = max(0.0, m.heat - 5)
        return [say("npc", f"*$ {price:.0f}*? Tá salgado pra aposentada, hein...", "brava"),
                say("npc", "Mas vale. Toma aqui, contadinho.", "esperta")]

    def negar(w):
        if rnd.random() < 0.5:
            return [say("npc", "Hm. Tá bom, então.", "neutro"),
                    say("npc", "Quando mudar de ideia, é o último apartamento do corredor.", "esperta")]
        m.heat = min(100.0, m.heat + 10)
        return [say("npc", "Ah, não sabe? Então vou perguntar pro *síndico*, quem sabe ele sabe.", "brava"),
                say("eu", "(Ela vai abrir a boca no prédio.)", "sem_graca")]

    return Encounter("vizinha", NPCS["vizinha"]["nome"], "vizinha", [
        say("npc", "Boa tarde, meu filho. Sou a Marta, do fim do corredor.", "neutro"),
        say("npc", "Ai, essa coluna... Setenta anos não é brincadeira.", "neutro"),
        say("eu", "(Ela tá olhando pra dentro do quarto.)", "desconfiado", act="drag"),
        say("npc", "Não precisa fazer essa cara. Esse *cheirinho* no corredor eu conheço de longe.", "esperta"),
        say("npc", "Só ele alivia minhas costas. O médico do posto só me dá dipirona.", "esperta"),
        *([say("npc", "E esse aí é do *âmbar*, né? Desse que eu gosto: dá um sono bom. Pago o dobro.", "esperta")]
          if pesada else []),
        {"choices": [
            choice(f"Dar um pouco pra senhora ({MARTA_GRAMS} g)", dar, not why, why),
            choice(f"Vender {MARTA_GRAMS} g (+$ {price:.0f})", vender, not why, why),
            choice("Não sei do que a senhora tá falando", negar),
        ]},
    ])


def door_price(world) -> float:
    """Preço por grama de quem aparece na porta: um pouco abaixo do pedido pelo DarkChat, sem motoboy."""
    return round(4.0 * STAR_PRICE[1] * market_factor(world.clock.day) * 1.15, 2)


def door_buyer(world, rnd: random.Random) -> Encounter:
    from game import orders
    m, inv = world.market, world.inv
    buyer = rnd.choice(BUYERS)
    grams = ENC_PORTA_GRAMS
    price = door_price(world)
    total = round(grams * price, 2)
    have = sum(h["grams"] for h in inv.harvest)
    why = "falta produto" if have < grams else "falta zip lock" if inv.ziplock <= 0 else ""

    def vender(w):
        _take_grams(inv, grams)
        inv.ziplock -= 1
        inv.money += total
        world.note_sale(grams, total)
        m.heat = min(100.0, m.heat + ENC_PORTA_HEAT)
        return [say("npc", f"Valeu! Tá aqui os *$ {total:.0f}*.", "feliz"),
                say("eu", "(Gente batendo na porta chama atenção... o *calor* subiu.)", "sem_graca", act="drag")]

    def papo(w):
        o = orders.new_order(m, world.abs_hour, rnd)
        o.buyer = buyer
        o.chat.clear()
        o.__post_init__()
        return [say("npc", "Tá bom, tá bom... já te mandei mensagem.", "sem_graca"),
                say("eu", "(Pedido novo no *DarkChat*.)", "neutro")]

    def expulsar(w):
        m.heat = max(0.0, m.heat - 5)
        m.rep = max(0, m.rep - 2)
        return [say("npc", "Nossa, que estresse. Tô indo...", "sem_graca")]

    return Encounter("porta", buyer, "comprador", [
        say("npc", f"Fala! Sou o *{buyer}*, amigo do pessoal do DarkChat.", "feliz"),
        say("eu", "(Quem deu meu endereço pra esse cara?)", "desconfiado", act="drink"),
        say("npc", f"Tava passando aqui... tem {grams} g aí? Pago *$ {total:.0f}* na mão.", "sem_graca"),
        {"choices": [
            choice(f"Tenho, toma. (+$ {total:.0f}, esquenta)", vender, not why, why),
            choice("Aqui não. Me chama no DarkChat.", papo),
            choice("Nunca mais aparece aqui.", expulsar),
        ]},
    ])


# ---------------------------------------------------------------- relógio
def tick(world, now: int) -> str | None:
    """Uma hora de jogo passou. Devolve o tipo de encontro que começa agora (ou None)."""
    st = world.enc
    if world.pending_encounter:
        return None
    last = st.setdefault("last", {})
    seen = st.setdefault("seen", [])
    rnd = random.Random(world.market.seed * 7 + now * 7919)
    if "motoboy" not in seen and world.market.next_id > 1:
        seen.append("motoboy")
        last["motoboy"] = now
        return "motoboy"
    if not (ENC_HOURS[0] <= now % 24 <= ENC_HOURS[1]):
        return None
    m = world.market
    if m.heat >= ENC_VIZINHA_HEAT and now - last.get("vizinha", -999) >= ENC_VIZINHA_COOLDOWN \
            and rnd.random() < ENC_VIZINHA_CHANCE:
        last["vizinha"] = now
        return "vizinha"
    if m.rep >= ENC_PORTA_REP and now - last.get("porta", -999) >= ENC_PORTA_COOLDOWN \
            and rnd.random() < ENC_PORTA_CHANCE:
        last["porta"] = now
        return "porta"
    return None


def build(world, kind: str) -> Encounter:
    rnd = random.Random(world.market.seed * 13 + world.abs_hour * 31 + len(kind))
    if kind == "antonio":
        from game import antonio
        return antonio.encounter(world)
    if kind == "motoboy":
        return motoboy(world)
    if kind == "vizinha":
        return vizinha(world, rnd)
    return door_buyer(world, rnd)
