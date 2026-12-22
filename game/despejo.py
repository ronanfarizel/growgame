"""O despejo (ideia do Ronan, 22/12): na manhã do dia 8 o síndico bota o Ronnie para fora do prédio.

O jogo não avisa; só o síndico dá pistas (sindico.PISTAS, os bilhetes e o quadro do corredor). O dinheiro vira multa e o que
está no chão ou na despensa fica para trás. Vai junto o que ele carrega e o que está na mochila (15 bolsos, em cima da cama): vaso e lâmpada guardados (R duas vezes num vaso sem planta),
sementes e flor. O que vinha da Loja chega no endereço antigo. Sem nada disso, recomeça do zero com um vaso rachado e a moral do Antonio:
5 g de um pedido que o cara pagou e nunca recebeu.
Na demo a história para no olho mágico (game/demo.py) e o resumo mostra o que ele salvou.

Python puro (sem pygame). Estado em world.stats["despejo"]: {"multa", "levou", "perdeu", "moral"}; moral = None (não pediu),
a hora em que o Antonio chega, ou "ok" (já entregou).
"""
from __future__ import annotations

from game.config import DEMO_DAYS, GENETICS, POT_PRICE, TERRA_PRICE

DIA = DEMO_DAYS + 1
HORA_CHEGADA = 13                 # sai às 7h, arruma o quartinho de tarde
MORAL_GRAMS = 5
OLHO_MAGICO = ["Três batidas secas. Sete da manhã.", "Seu Nivaldo. Com as chaves na mão. As *minhas* chaves."]


def estado(world) -> dict | None:
    return world.stats.get("despejo")


def feito(world) -> bool:
    return bool(world.stats.get("despejo"))


def devido(world) -> bool:
    """Só na manhã do dia 8, e uma vez: save de quem já passou dali continua no prédio."""
    from game import roteiro
    return world.clock.dia == DIA and not feito(world) and roteiro.livre(world) and not world.dormindo


def _plural(n: float, um: str, muitos: str) -> str:
    return f"{n:.0f} {um if round(n) == 1 else muitos}"


def conta(world) -> dict:
    """O que sai com ele e o que fica, sem mudar nada: {"multa", "levou": [textos], "perdeu": [textos]}."""
    from game import inventario
    inv = world.inv
    leva = {k: n - inventario.guardado(world, k) for k, n in inventario.itens(world).items()}      # no bolso e na mochila
    levou, perdeu = [], []
    if leva.get("vaso"):
        levou.append(_plural(leva["vaso"], "vaso", "vasos"))
    sementes = sum(n for k, n in leva.items() if k.startswith("semente:"))
    if sementes:
        levou.append(_plural(sementes, "semente", "sementes"))
    flor = leva.get("flor", 0) + leva.get("flor_zip", 0)
    if flor >= 1:
        levou.append(f"{flor:.0f} g de flor")
    luzes = sum(leva.get(k, 0) for k in inventario.LAMPADAS)
    if luzes:
        levou.append(_plural(luzes, "lâmpada", "lâmpadas"))
    if leva.get("oleo"):
        levou.append("o óleo da Dona Marta")
    if world.pots:
        perdeu.append(_plural(len(world.pots), "vaso", "vasos"))
    lampadas = sum(1 for p in world.pots if p.lamp) + sum(inventario.guardado(world, k) for k in inventario.LAMPADAS)
    if lampadas:
        perdeu.append(_plural(lampadas, "lâmpada", "lâmpadas"))
    if inv.varal:
        perdeu.append("o varal")
    guardada = sum(inventario.guardado(world, k) for k in ("flor", "flor_zip"))
    if guardada >= 1:
        perdeu.append(f"{guardada:.0f} g da despensa")
    if world.market.deliveries:                                  # chega no endereço antigo
        perdeu.append("as compras a caminho")
    return {"multa": round(inv.money, 2), "levou": levou, "perdeu": perdeu}


def cartoes(world) -> list[tuple]:
    """A cena do jogo completo, depois do olho mágico: [(imagem, fala)]."""
    c = conta(world)
    multa = f"$ {c['multa']:.0f}"
    return [*(("fim_demo", f) for f in OLHO_MAGICO),
            ("fim_demo", "\"Assembleia extraordinária. O senhor foi *votado*. Votei eu.\""),
            ("fim_demo", f"\"Multa de movimento, de corrimão e de gráfico em três cores. Total: *{multa}*.\""),
            ("fim_demo", "\"É tudo o que eu tenho.\" \"Eu sei. Eu *anotei*. Tem uma hora pra desocupar.\""),
            ("mudanca", "Uma hora. Não dá tempo de tirar nada do chão."),
            *([("mudanca", "E a encomenda da Loja chega às 8h. Quem vai assinar é *ele*.")] if world.market.deliveries else []),
            ("mudanca", "Saí com " + (", ".join(c["levou"]) if c["levou"] else "a roupa do corpo e a tesoura no bolso") + "."),
            ("mudanca", "O Antonio conhece um cara que aluga um quartinho em cima de uma borracharia. É pra lá que eu vou.")]


CHEGOU = ["Parede rosa, barulho de borracharia. Serve.", "Dessa vez, sem síndico."]


def aplicar(world) -> dict:
    """Muda de casa: leva o que ele carrega e zera o resto."""
    from game import inventario, quarto
    inv, c = world.inv, conta(world)
    for item, n in list(inv.despensa.items()):                   # o que estava na despensa ficou
        if item in ("flor", "flor_zip"):
            _tira_flor(inv, item == "flor_zip", n)
        elif item.startswith("semente:"):
            g = item.split(":", 1)[1]
            inv.seeds[g] = max(0, inv.seeds.get(g, 0) - int(n))
        elif item in inventario.LAMPADAS:
            world.guarda_lampada(inventario.LAMPADAS[item], -int(n))
        elif item in ("terra", "neem", "prensado", "vaso", "frasco", "oleo"):
            campo = {"vaso": "vasos"}.get(item, item)
            tira = min(int(n), getattr(inv, campo))
            setattr(inv, campo, getattr(inv, campo) - tira)
            if item == "terra":
                inv.super_solo = max(0, inv.super_solo - (int(n) - tira))
    inv.despensa.clear()
    inv.prensado_lacrado = min(inv.prensado_lacrado, inv.prensado)
    world.pots.clear()
    world.market.deliveries.clear()
    inv.money, inv.varal, inv.agua = 0.0, False, 0
    inv.tesoura = inv.regador = True                             # as ferramentas foram no bolso: sem elas não tem recomeço
    if inv.vasos <= 0:
        inv.vasos = 1                                            # o vaso rachado que já estava no quartinho
        c["rachado"] = True
    world.stats["vasos_guardados"] = 0
    now = world.abs_hour
    for o in world.market.active():                              # quem esperava entrega fica no vácuo, sem culpa dele
        o.status, o.closed = "recusado", now
        o.say(now, "info", "O Ronnie mudou de endereço")
    world.market.heat = 0.0
    world.stats["janela_fechada"] = False
    if world.stats.get("sindico"):
        world.stats["sindico"]["ate"] = None
    world.pending_encounter = None
    q = quarto.estado(world)
    q["lixo"], q["mao"], q["na_cama"] = list(quarto.PECAS), None, False
    world.clock.minutes = max(world.clock.minutes, HORA_CHEGADA * 60)
    world.stats["despejo"] = {**c, "moral": None}
    inventario.slots(world)
    return c


def _tira_flor(inv, emb: bool, n: float) -> None:
    for lot in inv.harvest:
        if bool(lot.get("emb")) == emb and n > 0:
            usa = min(n, lot["grams"])
            lot["grams"], n = round(lot["grams"] - usa, 1), n - usa
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]


# ---------------------------------------------------------------- a moral do Antonio
def zerado(world) -> bool:
    """Sem como plantar nem vender: nada na gaveta, nada crescendo e sem dinheiro para terra e semente."""
    inv = world.inv
    tem_semente = any(n > 0 for n in inv.seeds.values()) or inv.prensado + inv.prensado_lacrado > 0
    falta = (0 if inv.terra + inv.super_solo > 0 or any(p.soil for p in world.pots) else TERRA_PRICE) \
        + (0 if tem_semente else GENETICS["rapida"]["preco_semente"]) \
        + (0 if world.pots or inv.vasos else POT_PRICE)
    return not inv.harvest and not any(p.plant and p.plant.alive for p in world.pots) and inv.money < falta \
        and not world.market.deliveries and not any(o.status == "a_caminho" for o in world.market.orders)


def pode_pedir_moral(world) -> bool:
    st = estado(world)
    return bool(st) and (st["moral"] is None or st["moral"] == "ok" and zerado(world))


def pedir_moral(world) -> None:
    from game import contatos
    de_novo = estado(world)["moral"] == "ok"
    estado(world)["moral"] = world.abs_hour + 1
    if de_novo:
        contatos.ele(world, "antonio", "De novo, piá? Hahaha", "Achei mais 5 g perdidas no baú. Última vez, hein. Chego em 1 hora.")
    else:
        contatos.ele(world, "antonio", "Que isso, piá! O velho te botou na rua?!",
                     "Ó, faz o seguinte. Tem um pedido aqui no baú: *5 g*. O cara pagou e nunca recebeu, sumiu.",
                     "É tuas. Vende e te levanta. Chego em 1 hora.")


def tick(world, now: int) -> list[str]:
    st = estado(world)
    if st and isinstance(st["moral"], int) and now >= st["moral"] and not world.pending_encounter and not world.dormindo:
        world.pending_encounter = "moral"
        return ["Bateram na porta."]
    return []


def encontro(world):
    from game.encounters import NPCS, Encounter, choice, say

    def pega(w):
        estado(w)["moral"] = "ok"
        w.inv.harvest.append({"genetic": "rapida", "grams": float(MORAL_GRAMS), "stars": 2, "emb": True})
        if ["rapida", 2] not in w.market.anuncios:
            w.market.anuncios.append(["rapida", 2])
        w.stats["vitin_moral"] = w.abs_hour + 1                  # o Vitin fica sabendo e compra
        return [say("npc", "Vende e compra terra e semente. O resto tu já sabe fazer, piá.", "rindo")]
    return Encounter("moral", NPCS["motoboy"]["nome"].split(" (")[0], "motoboy", [
        say("npc", "Cheguei, piá. Em cima de borracharia, hein? Pelo menos pneu não falta.", "rindo"),
        say("npc", f"Toma: *{MORAL_GRAMS} g*, já no zip lock. O cara pagou, sumiu, e eu não sou depósito.", "neutro"),
        {"choices": [choice("Tu me salvou, Antonio", pega), choice("Fico te devendo essa", pega)]},
    ])


def objetivo(world):
    """O recomeço, para o guia: falar com o Antonio e esperar por ele."""
    from game import contatos
    from game.guia import Objetivo
    st = estado(world)
    if not st or st["moral"] == "ok" and not zerado(world):
        return None
    titulo = "Recomeço"
    if isinstance(st["moral"], int):
        return Objetivo("moral_espera", "O Antonio tá vindo com uma moral", espera=True, titulo=titulo)
    if contatos.typing(world, "antonio"):
        return None
    return Objetivo("moral", "Conte pro Antonio o que aconteceu (DarkChat)", "pc", app="papo", itens=("antonio",), titulo=titulo)
