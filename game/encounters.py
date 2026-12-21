"""Encontros no quarto: gente que bate na porta e puxa conversa (cena de diálogo com retratos).

Python puro (sem pygame), para dar para testar. Um encontro é um roteiro: uma lista de passos.
- fala:   {"who": "npc" | "eu", "text": "..."}
- escolha: {"choices": [{"label", "ok", "why", "do"}]}; "do(world)" aplica o efeito e devolve os próximos passos.

Encontros de agora:
- marta0:   dia 0, a Dona Marta (70 anos, dor nas costas) bate na porta: sente o cheiro e pede (game/roteiro.py).
- vizinha:  o Ronnie vai até a porta oferecer pra Dona Marta (1 vez por dia; paga o dobro pelo âmbar).
- antonio / entrega: o Antonio com o tijolinho e com as compras da Loja (game/antonio.py).
- atravessador: o Atravessador Sinistro (game/atravessador.py).
- porta:    com alguma reputação (e no dia 7), um comprador aparece na porta sem avisar.
"""
from __future__ import annotations

import random

from game.config import (BUYERS, MOTOBOY_FEE, MOTOBOY_HOURS, ENC_PORTA_REP, ENC_PORTA_CHANCE,
                         ENC_PORTA_COOLDOWN, ENC_PORTA_HEAT, ENC_PORTA_GRAMS, ENC_HOURS, MARTA_GRAMS,
                         MARTA_AMBAR, OLEO_GRAMS, OLEO_PRICE)
from game.economy import gram_price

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


def marta0(world) -> Encounter:
    """Dia 0: a Dona Marta bate na porta. Sente o cheirinho toda noite e quer óleo pra dor nas costas."""
    from game import roteiro

    def resto(w):
        roteiro.flag(w, "marta0")
        return [say("npc", "Ronnie, não me leve a mal, sou velha mas não sou burra.", "esperta"),
                say("npc", "Eu queria saber se tu consegue arranjar um pouco pra mim. Eu usava quando tinha a sua "
                           "idade também, mas sabe como é, né... filhos.", "neutro"),
                say("npc", "Bom, eu tô com uma dor nas costas ferrada e costumo tomar *óleo de cannabis* pra aliviar. "
                           "Mas tô sem, e a minha aposentadoria não tá dando pra comprar todo mês.", "neutro"),
                say("npc", "Você teria um pouco?", "esperta"),
                say("eu", "(Olha só a Dona Marta...)", "desconfiado"),
                say("eu", "Tá bom, Dona Marta, eu fumo sim. Mas infelizmente tô sem também: época de vacas magras.",
                    "sem_graca"),
                say("npc", "Ai, que pena. Boa noite, meu filho.", "neutro"),
                say("eu", "Boa noite, Dona Marta.", "neutro")]

    def desconversar(w):
        return [say("eu", "Eu? Imagina, Dona Marta... deve ser do vizinho de baixo.", "sem_graca"), *resto(w)]

    def desentendido(w):
        return [say("eu", "Cheirinho? Que cheirinho?", "desconfiado"), *resto(w)]

    return Encounter("marta0", NPCS["vizinha"]["nome"], "vizinha", [
        say("eu", "(Já é o Antonio? Que rápido... Ué, não é ele não.)", "desconfiado"),
        say("npc", "Ei, vizinho! Oi, Ronnie, tudo bem?", "neutro"),
        say("npc", "Você fuma, né? Sinto um *cheirinho herbal* entrando pela minha janela todo começo de noite, "
                   "no mesmo horário.", "esperta"),
        {"choices": [choice("Desconversar", desconversar), choice("Me fazer de desentendido", desentendido)]},
    ])


MARTA_OI = ["Oi, Ronnie! Veio ver a velha?", "Entra, menino. Cuidado com o gato. Com os gatos.",
            "Olha ele! Hoje os gatos até saíram do sofá pra você."]


def _cheapest(inv):
    return min(inv.harvest, key=lambda h: (h["stars"], h["grams"])) if inv.harvest else None


def vizinha(world, rnd: random.Random) -> Encounter:
    """O Ronnie vai até a porta da Dona Marta oferecer (ela nunca soube que ele vende: no dia 0 ele disse que
    estava sem). Ela leva MARTA_GRAMS para a dor nas costas, paga o preço da cor (o dobro pelo âmbar)."""
    from game import oleo
    if oleo.marta_quer(world):
        return _marta_oleo(world)
    inv = world.inv
    have = inv.harvest_grams()
    pesada = sum(h["grams"] for h in inv.harvest if h.get("ambar")) >= MARTA_GRAMS   # tem flor âmbar
    lot = _cheapest(inv)
    price = round(MARTA_GRAMS * (gram_price(lot["genetic"], lot["stars"]) if lot else 0)
                  * (MARTA_AMBAR if pesada else 1), 2)
    from game import orders
    why = "falta produto" if have < MARTA_GRAMS else "já é de cliente" if orders.nao_prometido(world) < MARTA_GRAMS else ""
    primeira = not world.stats.get("marta_cliente")

    def pedir_oleo():
        """Na 1ª vez ela conta do óleo: começa a missão."""
        if oleo.estado(world)["pediu"]:
            return []
        oleo.estado(world)["pediu"] = True
        world.events.append(f"Missão nova: óleo pra Dona Marta. Compre um frasco e use {OLEO_GRAMS} g.")
        return [say("npc", "Só que fumar toda hora, na minha idade... Bom mesmo era o *óleo* que eu tomava.", "neutro"),
                say("eu", "(Óleo... será que eu consigo fazer isso?)", "desconfiado")]

    def dar(w):
        _take_grams(inv, MARTA_GRAMS, pesada)
        world.stats["marta_cliente"] = True
        return [say("npc", "Ai, Deus te abençoe, meu filho. Hoje eu durmo sem dor.", "neutro"),
                say("npc", "Se alguém perguntar desse cheiro, é o meu *chá de ervas*. Pode deixar comigo.", "esperta"),
                *pedir_oleo()]

    def vender(w):
        _take_grams(inv, MARTA_GRAMS, pesada)
        inv.money += price
        world.note_sale(MARTA_GRAMS, price)
        world.stats["marta_cliente"] = True
        return [say("npc", f"*$ {price:.0f}*? Tá salgado pra aposentada, hein...", "brava"),
                say("npc", "Mas vale. Toma aqui, contadinho. Quando tiver mais, bate aqui.", "esperta"),
                *pedir_oleo()]

    def so_oi(w):
        return [say("npc", "Ah, que menino educado. Vai com Deus, Ronnie.", "neutro")]

    if primeira:
        abertura = [
            say("eu", "Dona Marta? Lembra daquele dia que a senhora perguntou se eu tinha?", "sem_graca"),
            say("npc", "Lembro sim... Ai, essa coluna. Não me diga que...", "esperta"),
            say("eu", "Tô plantando agora. Já tenho umas flores aqui, se a senhora quiser.", "neutro"),
            say("npc", f"Ai, meu filho, você é um anjo. Me vê *{MARTA_GRAMS} g*, então?", "esperta"),
        ]
    else:
        visitas = world.stats["marta_visitas"] = world.stats.get("marta_visitas", 0) + 1
        abertura = [
            say("npc", MARTA_OI[(visitas - 1) % len(MARTA_OI)], "neutro"),
            say("eu", f"Trouxe mais um pouco, Dona Marta. Quer {MARTA_GRAMS} g?", "neutro"),
        ]
    if pesada:
        abertura.append(say("npc", "Esse aí *passou do ponto*, né? Desse que eu gosto: dá um sono bom. Pago o dobro.",
                            "esperta"))
    return Encounter("vizinha", NPCS["vizinha"]["nome"], "vizinha", [
        *abertura,
        {"choices": [
            choice(f"Vender {MARTA_GRAMS} g (+$ {price:.0f})", vender, not why, why),
            choice(f"Dar {MARTA_GRAMS} g pra senhora", dar, not why, why),
            choice("Só passei pra dar um oi", so_oi),
        ]},
    ])


def _marta_oleo(world) -> Encounter:
    """O Ronnie leva o frasco. Ela paga bem mais do que pela flor, e para de fumar."""
    from game import oleo
    primeiro = not oleo.so_oleo(world)

    premio = [
        say("npc", "E toma. Meu falecido trouxe essa semente de viagem e eu guardei a vida toda.", "neutro"),
        say("npc", "É a *Santa Marta*, minha xará. Não vende em lugar nenhum. A cada óleo eu te dou *uma*.", "esperta"),
        say("eu", "(Uma genética que só eu tenho...)", "neutro"),
    ] if primeiro else [say("npc", "E a sua semente de *Santa Marta*, que eu não esqueço.", "neutro")]

    def vender(w):
        oleo.entregar(w)
        return [say("npc", "Vale cada centavo, meu filho. Chega de fumaça nessa idade.", "neutro"),
                say("npc", "Esse dura uns dois dias. Depois *bate aqui* de novo.", "esperta"),
                *premio]

    def presente(w):
        oleo.entregar(w, presente=True)
        return [say("npc", "De graça? Ai, Ronnie... Eu vou falar bem de você pro prédio todo.", "neutro"),
                say("eu", "(Pro prédio todo talvez não, Dona Marta.)", "sem_graca"),
                *premio]

    abertura = [
        say("eu", "Dona Marta, trouxe uma coisa. Pra senhora não precisar ficar fumando toda hora.", "neutro"),
        say("npc", "Isso aí é... *óleo*? Foi você que fez? Menino, eu tomava igualzinho pra coluna!", "esperta"),
    ] if primeiro else [
        say("npc", "Chegou o meu óleo! Essa noite a coluna já tava reclamando.", "neutro"),
    ]
    return Encounter("vizinha", NPCS["vizinha"]["nome"], "vizinha", [
        *abertura,
        {"choices": [choice(f"Vender o frasco (+$ {OLEO_PRICE})", vender), choice("É presente", presente)]},
    ])


def door_price(world) -> float:
    """Preço por grama de quem aparece na porta: o da cor mais barata da gaveta, sem o Antonio."""
    lot = _cheapest(world.inv)
    return gram_price(lot["genetic"], lot["stars"]) if lot else gram_price(None, 2)


def door_buyer(world, rnd: random.Random) -> Encounter:
    from game import orders
    m, inv = world.market, world.inv
    buyer = rnd.choice(BUYERS)
    grams = ENC_PORTA_GRAMS
    price = door_price(world)
    total = round(grams * price, 2)
    have = inv.harvest_grams()
    why = "falta produto" if have < grams else "já é de cliente" if orders.nao_prometido(world) < grams else ""

    def vender(w):
        _take_grams(inv, grams)
        inv.money += total
        world.note_sale(grams, total)
        m.heat = min(100.0, m.heat + ENC_PORTA_HEAT)
        return [say("npc", f"Valeu! Tá aqui os *$ {total:.0f}*.", "feliz"),
                say("eu", "(Gente batendo na porta chama atenção... o *calor* subiu.)", "sem_graca", act="drag")]

    def papo(w):
        prods = [p for p in orders.products(inv) if p.get("emb", 0) >= orders.ORDER_MIN_GRAMS]
        if not prods:                       # sem embalado: ele não pede nada agora (não vira pedido pra recusar)
            return [say("npc", "Tá bom, tá bom... quando tiver eu te chamo lá.", "sem_graca")]
        p = max(prods, key=lambda p: p["emb"])
        o = orders.new_order(m, world.abs_hour, rnd, {**p, "grams": p["emb"], "livre": p["emb"]}, buyer=buyer,
                             grams=orders.ORDER_MIN_GRAMS)
        return [say("npc", "Tá bom, tá bom... já te mandei mensagem.", "sem_graca"),
                say("eu", f"(Pedido novo no *DarkChat*: {o.grams} g.)", "neutro")]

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
    """Uma hora de jogo passou. Devolve o tipo de encontro que começa agora (ou None).
    A Dona Marta e o comprador do dia 7 têm hora marcada (game/roteiro.py); aqui fica o comprador que aparece
    sozinho com a reputação alta e o Antonio com as compras que chegaram."""
    st = world.enc
    if world.pending_encounter:
        return None
    if world.entregue:
        from game import antonio
        if not antonio.so_deixa(world):
            return "entrega"
        world.entregue.clear()                 # já conversaram hoje: ele deixa na porta (o aviso diz o que chegou)
    last = st.setdefault("last", {})
    rnd = random.Random(world.market.seed * 7 + now * 7919)
    if not (ENC_HOURS[0] <= now % 24 <= ENC_HOURS[1]):
        return None
    m = world.market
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
    if kind == "entrega":
        from game import antonio
        return antonio.entrega(world)
    if kind == "atravessador":
        from game import atravessador
        return atravessador.encounter(world)
    if kind == "marta0":
        return marta0(world)
    if kind == "motoboy":
        return motoboy(world)
    if kind == "vizinha":
        return vizinha(world, rnd)
    if kind in ("gato", "bolo"):
        from game import momentos
        return momentos.encontro(world, kind)
    return door_buyer(world, rnd)
