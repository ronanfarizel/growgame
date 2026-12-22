"""Encontros no quarto: gente que bate na porta e puxa conversa (cena de diálogo com retratos).

Python puro (sem pygame), para dar para testar. Um encontro é um roteiro: uma lista de passos.
- fala:   {"who": "npc" | "eu", "text": "..."}
- escolha: {"choices": [{"label", "ok", "why", "do"}]}; "do(world)" aplica o efeito e devolve os próximos passos.

Encontros de agora:
- marta0:   dia 0, a Dona Marta (70 anos, dor nas costas) bate na porta: viu a fumaça e pede (game/roteiro.py).
- vizinha:  o Ronnie vai até a porta oferecer pra Dona Marta (1 vez por dia; paga o dobro pelo âmbar).
- antonio / entrega: o Antonio com o tijolinho e com as compras da Loja (game/antonio.py).
- atravessador: o Atravessador Sinistro (game/atravessador.py).
- porta:    com alguma reputação (e no dia 7), um comprador aparece na porta sem avisar.
"""
from __future__ import annotations

import random

from game.config import (DEMO_DAYS, ROSTOS, VAREJO_GRAMS, VAREJO_BONUS, VAREJO_HEAT, VAREJO_COOLDOWN, VAREJO_CHANCE, BUYERS, MOTOBOY_FEE, MOTOBOY_HOURS, ENC_PORTA_REP, ENC_PORTA_CHANCE,
                         ENC_PORTA_COOLDOWN, ENC_PORTA_HEAT, ENC_PORTA_GRAMS, ENC_HOURS, OLEO_GRAMS, OLEO_PRICE, OLEO_SEMENTES)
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
                say("npc", "Só uma coisa: movimento demais, eu não arrisco. Fica esperto com o *movimento*.", "negociando")]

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


def marta0(world) -> Encounter:
    """Dia 0: a Dona Marta bate na porta. Vê a fumaça toda noite e quer óleo pra dor nas costas."""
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
        return [say("eu", "Fumacinha? Que fumacinha?", "desconfiado"), *resto(w)]

    return Encounter("marta0", NPCS["vizinha"]["nome"], "vizinha", [
        say("eu", "(Já é o Antonio? Que rápido... Ué, não é ele não.)", "desconfiado"),
        say("npc", "Ei, vizinho! Oi, Ronnie, tudo bem?", "neutro"),
        say("npc", "Você fuma, né? Vejo uma *fumacinha* saindo da sua janela todo começo de noite, "
                   "no mesmo horário.", "esperta"),
        {"choices": [choice("Desconversar", desconversar), choice("Me fazer de desentendido", desentendido)]},
    ])


def _cheapest(inv):
    return min(inv.harvest, key=lambda h: (h["stars"], h["grams"])) if inv.harvest else None


def vizinha(world, rnd: random.Random) -> Encounter:
    """O Ronnie bate na porta da Dona Marta. Ele só vai com o óleo pronto (roteiro.pode_falar_marta)."""
    from game import oleo
    if oleo.marta_quer(world):
        return _marta_oleo(world)
    return Encounter("vizinha", NPCS["vizinha"]["nome"], "vizinha", [
        say("npc", "Oi, Ronnie! Veio ver a velha?", "neutro"), say("eu", "Só passei pra dar um oi, Dona Marta.", "neutro")])


def _marta_oleo(world) -> Encounter:
    """O Ronnie leva o frasco. Ela paga bem mais do que pela flor, e para de fumar."""
    from game import oleo
    primeiro = not oleo.so_oleo(world)
    world.stats["marta_cliente"] = True

    def premio(duas: bool) -> list[dict]:
        if not primeiro:
            return [say("npc", "E as suas *duas* sementes de *Santa Marta*. Quem dá, recebe." if duas
                        else "E a sua semente de *Santa Marta*, que eu não esqueço.", "neutro")]
        return [say("npc", "E toma. Meu falecido trouxe essa semente de viagem e eu guardei a vida toda.", "neutro"),
                say("npc", "É a *Santa Marta*, minha xará. Não vende em lugar nenhum. "
                    + ("Pra você, *duas*: quem dá, recebe." if duas else "A cada óleo eu te dou *uma*."), "esperta"),
                say("eu", "(Uma genética que só eu tenho...)", "neutro")]

    def vender(w):
        oleo.entregar(w)
        return [say("npc", "Vale cada centavo, meu filho. Chega de fumaça nessa idade.", "neutro"),
                say("npc", "Esse dura uns dois dias. Depois *bate aqui* de novo.", "esperta"),
                *premio(False)]

    def presente(w):
        oleo.entregar(w, presente=True)
        return [say("npc", "De graça? Ai, Ronnie... Eu vou falar bem de você pro prédio todo.", "neutro"),
                say("eu", "(Pro prédio todo talvez não, Dona Marta.)", "sem_graca"),
                *premio(True)]

    abertura = [
        say("eu", "Dona Marta? Lembra daquele dia que a senhora perguntou se eu tinha?", "sem_graca"),
        say("npc", "Lembro sim... Ai, essa coluna. Não me diga que...", "esperta"),
        say("eu", "Fiz uma coisa pra senhora. Tô plantando agora.", "neutro"),
        say("npc", "Isso aí é... *óleo*? Foi você que fez? Menino, eu tomava igualzinho pra coluna!", "esperta"),
    ] if primeiro else [
        say("npc", "Chegou o meu óleo! Essa noite a coluna já tava reclamando.", "neutro"),
    ]
    return Encounter("vizinha", NPCS["vizinha"]["nome"], "vizinha", [
        *abertura,
        {"choices": [choice(f"Vender (+$ {OLEO_PRICE} e {OLEO_SEMENTES[0]} semente)", vender),
                     choice(f"Dar de graça (+{OLEO_SEMENTES[1]} sementes)", presente)]},
    ])


def door_price(world) -> float:
    """Preço por grama de quem aparece na porta: o da cor mais barata da gaveta, sem o Antonio."""
    lot = _cheapest(world.inv)
    return gram_price(lot["genetic"], lot["stars"]) if lot else gram_price(None, 2)


def varejo(world, rnd: random.Random) -> Encounter:
    """Jogo livre: gente do bairro batendo na porta por 1 a 3 g em zip lock. Paga melhor e faz movimento."""
    m, inv = world.market, world.inv
    buyer, grams = rnd.choice(BUYERS), rnd.randint(*VAREJO_GRAMS)
    from game import orders
    orders.acertar(world)
    prontos = [x for x in orders._para(world, None) if x[0].get("emb")]
    lot = min((h for h, _ in prontos), key=lambda h: (h["stars"], h["grams"]), default=None)
    total = round(grams * gram_price(lot["genetic"], lot["stars"]) * VAREJO_BONUS) if lot else 0
    why = "" if sum(g for _, g in prontos) >= grams else "já é de cliente" if inv.packed_grams() >= grams else "falta zip lock cheio"

    def vender(w):
        orders.tirar(world, grams, emb=True)
        inv.money += total
        w.note_sale(grams, total)
        w.stats["varejo"] = w.stats.get("varejo", 0) + 1
        m.heat = min(100.0, m.heat + VAREJO_HEAT)
        return [say("npc", f"Valeu! *$ {total}*, trocadinho.", "feliz")]

    def nao(w):
        return [say("npc", "Beleza, passo outra hora.", "sem_graca")]

    return Encounter("varejo", buyer, ROSTOS.get(buyer, "comprador"), [
        say("npc", rnd.choice(("Opa. É aqui que tem?", "Boa! Me falaram do 32.", "Rapidinho, tô com a moto ligada.")), "neutro"),
        say("npc", f"Me vê *{grams} g*? No saquinho.", "sem_graca"),
        {"choices": [choice(f"Toma. (+$ {total}, mais movimento)" if lot else "Toma.", vender, not why, why), choice("Hoje não tem.", nao)]},
    ])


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
        orders.tirar(world, grams)
        inv.money += total
        world.note_sale(grams, total)
        m.heat = min(100.0, m.heat + ENC_PORTA_HEAT)
        return [say("npc", f"Valeu! Tá aqui os *$ {total:.0f}*.", "feliz"),
                say("eu", "(Gente batendo na porta chama atenção... mais *movimento*.)", "sem_graca", act="drag")]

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

    return Encounter("porta", buyer, ROSTOS.get(buyer, "comprador"), [
        say("npc", f"Fala! *{buyer}*, do pessoal do DarkChat.", "feliz"),
        say("eu", "(Quem foi que deu meu endereço?)", "desconfiado", act="drink"),
        say("npc", f"Tava passando aqui... tem {grams} g aí? Pago *$ {total:.0f}* na mão.", "sem_graca"),
        {"choices": [
            choice(f"Tenho, toma. (+$ {total:.0f}, mais movimento)", vender, not why, why),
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
    if world.clock.dia > DEMO_DAYS and world.inv.packed_grams() >= VAREJO_GRAMS[1] \
            and now - last.get("varejo", -999) >= VAREJO_COOLDOWN and rnd.random() < VAREJO_CHANCE:
        last["varejo"] = now
        return "varejo"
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
    if kind in ("gatos", "gatos_fim"):
        from game import gatos
        return gatos.encontro(world, kind)
    if kind == "moral":
        from game import despejo
        return despejo.encontro(world)
    if kind == "varejo":
        return varejo(world, rnd)
    if kind == "sindico":
        from game import sindico
        return sindico.encontro(world)
    if kind in ("gato", "bolo", "acucar"):
        from game import momentos
        return momentos.encontro(world, kind)
    return door_buyer(world, rnd)
