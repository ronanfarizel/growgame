"""Dinheiro, inventário, preços, atravessador e loja (compras pelo PC, entregues pelo Antonio).

Preço fixo: cada grama vale TIER_PRICE[cor] vezes o mult da genética (não tem variação de mercado).

Gaveta (inv.harvest): lotes {"genetic", "grams", "stars"} e, opcionais, "emb" (embalado: 1 g por zip lock,
o único que o cliente compra), "ambar" (colhida passada do ponto: efeito mais pesado), "curado" (já subiu no varal).
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

from game import casa, moeda, pragas
from game.config import (GENETICS, LAMPS, START_MONEY, START_SEEDS, REGADOR_PRICE, START_PRENSADO, START_ZIPLOCK,
                         START_TERRA, TERRA_PRICE,
                         SUPER_SOLO_PRICE, SOIL_CYCLES, POT_PRICE, FIRST_POT_PRICE, TIER_PRICE, ATRAVESSADOR,
                         ZIPLOCK_CAIXA, ZIPLOCK_CAIXA_PRICE, ZIPLOCK_PACK, ZIPLOCK_PRICE, TESOURA_PRICE, SHOP_DELIVERY_HOURS, VARAL_PRICE,
                         VARAL_USADO, DELIVERY_HOURS, TIER_NAMES, FRASCO_PRICE, OLEO_GRAMS)


@dataclass
class Inventory:
    money: float = START_MONEY
    seeds: dict = field(default_factory=lambda: dict(START_SEEDS))
    terra: int = START_TERRA                        # terra vegetal
    super_solo: int = 0
    harvest: list = field(default_factory=list)     # lotes da gaveta (veja o topo do arquivo)
    prensado: int = START_PRENSADO
    ziplock: int = START_ZIPLOCK                    # saquinhos vazios (1 g em cada)
    vasos: int = 0                                 # vasos na mão, esperando lugar no chão
    prensado_lacrado: int = 0                       # tijolinhos ainda fechados no saco grande
    tesoura: bool = False
    regador: bool = False
    agua: int = 0                                   # regas que ainda tem no regador (enche na pia)
    slots: list = field(default_factory=list)       # os 8 slots depois da mão (game/inventario.py)
    despensa: dict = field(default_factory=dict)    # {item: quanto está guardado}
    mochila: dict = field(default_factory=dict)     # {item: quanto está na mochila}: 15 pilhas, e vai junto no despejo
    prometido: dict = field(default_factory=dict)   # {genética: gramas guardadas para encomenda} (orders.acertar)
    varal: bool = False
    neem: int = 0                                   # usos contra praga (game/pragas.py)
    frasco: int = 0                                 # frascos vazios
    oleo: int = 0                                   # frascos de óleo da Dona Marta (game/oleo.py)

    def harvest_grams(self) -> float:
        return sum(h["grams"] for h in self.harvest)

    def packed_grams(self) -> float:
        """Gramas embaladas (1 g por zip lock): o que o cliente compra."""
        return sum(h["grams"] for h in self.harvest if h.get("emb"))

    def loose_grams(self) -> float:
        """Gramas a granel (ainda sem embalar)."""
        return sum(h["grams"] for h in self.harvest if not h.get("emb"))

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- preços
def gram_price(genetic: str | None, tier: int) -> float:
    """Preço por grama para o cliente (fixo)."""
    mult = GENETICS[genetic]["mult"] if genetic else 1.0
    return round(TIER_PRICE[tier] * mult, 2)


def lot_price(lot: dict, day: int = 0) -> float:
    """Preço por grama de um lote (o day fica por compatibilidade: o preço não muda com o dia)."""
    return gram_price(lot["genetic"], lot["stars"])


def lot_value(lot: dict, day: int = 0) -> float:
    return lot["grams"] * lot_price(lot)


def stash_value(inv: Inventory, day: int = 0) -> float:
    return sum(lot_value(h) for h in inv.harvest)


def fence_value(inv: Inventory, day: int = 0) -> float:
    """Quanto o Atravessador Sinistro paga por tudo (um terço do preço)."""
    return round(stash_value(inv) * ATRAVESSADOR, 2)


def sell(world, index: int | None = None) -> str:
    """Vende para o atravessador: um lote (pelo índice) ou tudo (index None), por um terço do preço.
    Leva a granel e embalado. Quem chama é a cena dele na porta (game/atravessador.py)."""
    inv = world.inv
    if not inv.harvest:
        return "Nada para vender."
    lots = list(inv.harvest) if index is None else [inv.harvest[index]]
    value = round(sum(lot_value(h) for h in lots) * ATRAVESSADOR, 2)
    grams = sum(h["grams"] for h in lots)
    for h in lots:
        inv.harvest.remove(h)
    inv.money += value
    world.stats["atravessador_g"] = round(world.stats.get("atravessador_g", 0) + grams, 1)
    world.stats["atravessador_rs"] = round(world.stats.get("atravessador_rs", 0) + value, 2)
    return f"Atravessador levou {grams:.0f} g por {moeda.grana(value)}"


def merge_lot(inv: Inventory, lot: dict) -> None:
    """Põe um lote na gaveta, juntando com um igual (mesma genética, cor, embalagem, âmbar e cura)."""
    keys = ("genetic", "stars", "emb", "ambar", "curado")
    for h in inv.harvest:
        if all(h.get(k) == lot.get(k) for k in keys) and not h.get("cura_h") and not lot.get("cura_h"):
            h["grams"] = round(h["grams"] + lot["grams"], 1)
            return
    inv.harvest.append(dict(lot))


def products_text(lot: dict) -> str:
    return f"{GENETICS[lot['genetic']]['nome']} {TIER_NAMES[lot['stars']]}"


# ---------------------------------------------------------------- loja
def _pending(world, item_id: str) -> bool:
    return any(d["item"] == item_id for d in world.market.deliveries)


from game.inventario import LAMPADAS      # noqa: E402  item da Loja -> nível da luz


def lampadas_faltando(world, item_id: str) -> int:
    """Quantos vasos ainda pedem esta lâmpada, já descontando as que estão a caminho e as guardadas."""
    return sum(p.lamp < LAMPADAS[item_id] for p in world.pots) \
        - sum(d["item"] == item_id for d in world.market.deliveries) \
        - sum(world.stats.get(k, 0) for n, k in world.GUARDADAS.items() if n >= LAMPADAS[item_id])


SHOP_CATS = [("agricultura", "Agricultura"), ("grow", "Grow")]


def abas(world) -> list[tuple[str, str]]:
    """As abas da Loja: a Casa só abre depois da semana da história."""
    return SHOP_CATS + ([("casa", "Casa")] if casa.aberta(world) else [])


SITE_CATS = [("genes", "Genéticas")]            # o site (app próprio no PC), depois de SITE_VENDAS vendas


def shop_items(world, cat: str | None = None) -> list[dict]:
    """Itens da loja no estado atual (todos, ou só os de uma categoria). Cada um tem rótulo, descrição, preço,
    categoria, se está disponível e se sai no cartão (só nas compras da história)."""
    from game import divida
    items = _agricultura(world) + _grow(world) + _genes(world) + casa.itens(world)
    for it in items:
        it["cartao"] = divida.on_card(world, it["id"])
    from game import roteiro
    guarda, para, da_missao = roteiro.reserva(world, {i["id"]: i["preco"] for i in items})
    for it in items:                                # a Loja segura o dinheiro da missão (senão a história trava)
        if guarda and it["ok"] and not it["cartao"] and it["id"] not in da_missao \
                and world.inv.money - it["preco"] < guarda:
            it["ok"], it["desc"] = False, f"Guarde {moeda.grana(guarda)} pra {para}"
    return items if cat is None else [i for i in items if i["cat"] == cat]


def noites(gen: str) -> str:
    n = GENETICS[gen]["noites"]
    return "1 noite" if n == 1 else f"{n} noites"


def tem_caixa(world) -> bool:
    return len(world.pots) >= 3


def _agricultura(world) -> list[dict]:
    inv = world.inv
    items = []
    for gen, info in GENETICS.items():
        if info["preco_semente"] is None or info.get("site"):
            continue
        items.append({"id": f"semente:{gen}", "rotulo": f"Semente {info['nome']}",
                      "desc": f"Pronta em {noites(gen)} · {info['gramas']} g",
                      "preco": info["preco_semente"], "ok": True})
    if not inv.regador:
        coming = _pending(world, "regador")
        items.append({"id": "regador", "rotulo": "Regador", "desc": "A caminho" if coming else "Enche na pia do quarto",
                      "preco": REGADOR_PRICE, "ok": not coming})
    items.append({"id": "ziplock", "rotulo": f"Zip lock 1x1 (x{ZIPLOCK_PACK})",
                  "desc": f"1 g em cada saquinho (tem {inv.ziplock})", "preco": ZIPLOCK_PRICE, "ok": True})
    if tem_caixa(world):
        items.append({"id": "ziplock50", "rotulo": f"Caixa de zip lock (x{ZIPLOCK_CAIXA})", "desc": "Mais em conta que de 10 em 10",
                      "preco": ZIPLOCK_CAIXA_PRICE, "ok": True})
    if not inv.tesoura:
        coming = _pending(world, "tesoura")
        items.append({"id": "tesoura", "rotulo": "Tesoura de poda",
                      "desc": "A caminho" if coming else "Sem ela não dá pra colher",
                      "preco": TESOURA_PRICE, "ok": not coming})
    if not inv.varal:
        coming = _pending(world, "varal")
        usado = bool(world.stats.get("despejo"))                 # na casa nova, o Marcão vende o dele
        locked = not usado and not world.stats.get("colheu_azul")
        items.append({"id": "varal", "rotulo": "Varal usado do Marcão" if usado else "Varal de cura",
                      "desc": "Libera depois de colher uma ★3" if locked else "A caminho" if coming else
                      "Cura a granel: sobe 1 estrela (até ★5)",
                      "preco": VARAL_USADO if usado else VARAL_PRICE, "ok": not (locked or coming)})
    if (world.stats.get("oleo") or {}).get("pediu"):                            # aparece quando a Dona Marta pede
        items.append({"id": "frasco", "rotulo": "Frasco", "preco": FRASCO_PRICE, "ok": True,
                      "desc": f"Com {OLEO_GRAMS} g vira o óleo da Dona Marta" + (f" (tem {inv.frasco})" if inv.frasco else "")})
    if pragas.existem(world):
        items.append({"id": "neem", "rotulo": "Neem", "preco": pragas.NEEM_PRICE, "ok": True,
                      "desc": f"Acaba com praga: {pragas.NEEM_USOS} usos (tem {inv.neem})"})
    for it in items:
        it["cat"] = "agricultura"
    return items


def _genes(world) -> list[dict]:
    """O site das genéticas: abre quando alguém passa o link (orders.tick, SITE_VENDAS vendas)."""
    if not world.stats.get("site_genes"):
        return []
    from game.plant import Plant
    return [{"id": f"semente:{g}", "rotulo": i["nome"], "cat": "genes", "preco": i["preco_semente"], "ok": True,
             "desc": f"{noites(g)} · {i['gramas']} g · vende por {i['mult']:.1f}x".replace(".", ",")}
            for g, i in GENETICS.items() if i.get("site")]


def _grow(world) -> list[dict]:
    inv = world.inv
    items = []
    coming_pots = inv.vasos + sum(1 for d in world.market.deliveries if d["item"] == "vaso")
    full = len(world.pots) + coming_pots >= casa.max_vasos(world)
    # vaso sem terra não planta: a Loja só vende o vaso se sobrar para encher este e os que já estão sem terra
    sem_terra = sum(not p.soil for p in world.pots) + coming_pots + 1 - inv.terra - inv.super_solo \
        - sum(d["item"] in ("terra", "super_solo") for d in world.market.deliveries)
    junto = POT_PRICE + max(0, sem_terra) * TERRA_PRICE
    first = len(world.pots) + coming_pots == 0
    items.append({"id": "vaso", "rotulo": "Vaso de barro" if first else f"Vaso extra ({len(world.pots)}/{casa.max_vasos(world)})",
                  "desc": "Canto cheio" if full else f"Falta grana pra terra: junte $ {junto}"
                  if not first and POT_PRICE <= inv.money < junto else "Vem vazio: precisa de terra",
                  "preco": FIRST_POT_PRICE if first else POT_PRICE, "ok": not full and (first or inv.money >= junto)})
    items.append({"id": "terra", "rotulo": "Terra vegetal", "desc": f"Enche 1 vaso: dura 1 colheita (tem {inv.terra})",
                  "preco": TERRA_PRICE, "ok": True})
    items.append({"id": "super_solo", "rotulo": "Super solo",
                  "desc": f"Dura {SOIL_CYCLES['super']} colheitas (tem {inv.super_solo})",
                  "preco": SUPER_SOLO_PRICE, "ok": True})
    from game.config import LIGHT_TIER_CAP
    for item_id, nivel in LAMPADAS.items():               # uma lâmpada por vaso; a LED aparece depois da 1ª HPS
        if world.lamp_level < nivel - 1 or (nivel == 1 and lampadas_faltando(world, "lampada") <= 0 and world.lamp_level):
            continue
        if nivel == 3 and not casa.aberta(world):
            continue
        tem, falta = sum(p.lamp >= nivel for p in world.pots), lampadas_faltando(world, item_id)
        items.append({"id": item_id, "rotulo": LAMPS[nivel]["nome"],
                      "desc": f"1 por vaso ({tem}/{len(world.pots)}): flor {TIER_NAMES[LIGHT_TIER_CAP[nivel]]}" + (", vale 2 noites em 1" if nivel == 3 else "")
                      if falta > 0 else "A caminho" if _pending(world, item_id) else
                      "Você tem uma guardada" if tem < len(world.pots) else "Todo vaso já tem" if world.pots else "Precisa de um vaso",
                      "preco": LAMPS[nivel]["preco"], "ok": falta > 0})
    for it in items:
        it["cat"] = "grow"
    return items


def item_name(item_id: str) -> str:
    if item_id.startswith("semente:"):
        return f"semente {GENETICS[item_id.split(':', 1)[1]]['nome']}"
    return {"terra": "terra vegetal", "regador": "regador",
            "super_solo": "super solo", "ziplock": f"zip lock x{ZIPLOCK_PACK}", "ziplock50": f"zip lock x{ZIPLOCK_CAIXA}", "tesoura": "tesoura de poda",
            "vaso": "vaso (vazio)", "lampada": "HPS", "lampada_led": "LED", "lampada_quantum": "Quantum Bar", "neem": "neem", **{i: m[0].lower() for i, m in casa.MELHORIAS.items()},
            "varal": "varal de cura", "frasco": "frasco"}.get(item_id, item_id)


def delivery_hour(now: int) -> int:
    """Quando o Antonio entrega uma compra feita agora: SHOP_DELIVERY_HOURS depois, mas só das 8h às 21h."""
    arrive = now + SHOP_DELIVERY_HOURS
    h = arrive % 24
    if h < DELIVERY_HOURS[0]:
        arrive += DELIVERY_HOURS[0] - h
    elif h > DELIVERY_HOURS[1]:
        arrive += 24 - h + DELIVERY_HOURS[0]
    return arrive


def buy(world, item_id: str) -> str:
    """Paga agora (ou no cartão, nas compras da história) e a entrega chega com o Antonio."""
    from game import divida
    inv = world.inv
    item = next((i for i in shop_items(world) if i["id"] == item_id), None)
    if item is None or not item["ok"]:
        return "Indisponível."
    if item["cartao"]:
        divida.charge(world, item_id, item["preco"])
    elif inv.money < item["preco"]:
        from game import roteiro
        if roteiro.etapa(world) in ("cartao0", "dormir0", "tesoura1"):       # no cartão, só o que a história pede
            return "O cartão não passa. Por enquanto, só o que a missão pede."
        return "Dinheiro insuficiente."
    else:
        inv.money -= item["preco"]
    arrive = delivery_hour(world.abs_hour)
    world.market.deliveries.append({"item": item_id, "arrive": arrive})
    how = " no cartão" if item["cartao"] else ""
    when = f"às {arrive % 24:02d}:00" if arrive // 24 == world.abs_hour // 24 else f"amanhã às {arrive % 24:02d}:00"
    return f"Comprou{how}: {item_name(item_id)} · chega {when}"


def receber_entregas(world) -> list[str]:
    """O Antonio entregou na mão: tudo que já chegou na porta entra no inventário. Devolve as mensagens."""
    m, msgs, chegou = world.market, [], {}
    for d in [d for d in m.deliveries if d["arrive"] <= world.abs_hour]:
        m.deliveries.remove(d)
        msg, nome = receive(world, d["item"]), item_name(d["item"])
        if msg.startswith("Antonio entregou"):
            chegou[nome] = chegou.get(nome, 0) + 1
        else:
            msgs.append(msg)
    if chegou:                                             # uma entrega, um aviso
        msgs.append("Antonio entregou: " + ", ".join(f"{n}x {i}" if n > 1 else i for i, n in chegou.items()))
    world.entregue.clear()
    if world.pending_encounter == "entrega":
        world.pending_encounter = None
    return msgs


def receive(world, item_id: str) -> str:
    """A entrega da loja chegou: põe o item no inventário (ou instala). Devolve a mensagem."""
    inv = world.inv
    if item_id.startswith("semente:"):
        gen = item_id.split(":", 1)[1]
        inv.seeds[gen] = inv.seeds.get(gen, 0) + 1
    elif item_id == "terra":
        inv.terra += 1
    elif item_id == "super_solo":
        inv.super_solo += 1
    elif item_id == "ziplock":
        inv.ziplock += ZIPLOCK_PACK
    elif item_id == "ziplock50":
        inv.ziplock += ZIPLOCK_CAIXA
    elif item_id == "regador":
        inv.regador = True
    elif item_id == "tesoura":
        inv.tesoura = True
    elif item_id == "varal":
        inv.varal = True
    elif item_id == "frasco":
        inv.frasco += 1
    elif item_id == "vaso":
        inv.vasos += 1
    elif item_id == "neem":
        inv.neem += pragas.NEEM_USOS
    elif item_id in casa.MELHORIAS:
        casa.receber(world, item_id)
    elif item_id in LAMPADAS:
        world.instala_lampada(LAMPADAS[item_id])
        return f"Chegou e instalou: {LAMPS[LAMPADAS[item_id]]['nome']} em um vaso"
    return f"Antonio entregou: {item_name(item_id)}"
