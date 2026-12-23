"""Feira: pedidos de compradores, respostas (pronta entrega ou horário marcado), motoboy, reputação e movimento.

Python puro (sem pygame), para dar para testar. O tempo é contado em "hora absoluta" (dia * 24 + hora).

Como funciona:
- De vez em quando chega um pedido no PC: um comprador quer N gramas, com qualidade mínima, até um prazo.
- O cliente só compra grama embalada (1 g por zip lock, game/embalar.py), no mínimo ORDER_MIN_GRAMS.
- O jogador responde: pronta entrega (despacha agora, se tiver o embalado), um horário (hoje à tarde, hoje à
  noite, amanhã de manhã...) ou recusa. Sem resposta, o comprador desiste.
- No horário marcado o Antonio passa: se faltar produto embalado, você "furou" e perde reputação.
- O Antonio leva MOTOBOY_HOURS; o comprador recebe e paga. A corrida (MOTOBOY_FEE, fixa) sai do pagamento
  (MOTOBOY_PAGA = "ronnie") ou o cliente paga por fora ("cliente"). Entregar bem sobe a reputação.
- Pedido só chega para o que está anunciado na Vitrine e embalado, e nunca mais do que dá para atender.
- Sem o que ele pediu, dá para oferecer outra flor no chat: ele aceita na hora (e paga pelo que vai) ou não, com uma
  chance que depende da confiança DAQUELE cliente (Market.confianca), da diferença de cores e da pressa.
- A confiança sobe a cada entrega e mais ainda com brinde (gramas a mais no pacote); furar com ele derruba.
- A flor de um pedido marcado fica reservada: a pronta entrega de outro cliente não gasta.
- Com SITE_VENDAS vendas alguém passa o link do site das genéticas, e parte dos clientes aceita qualquer flor daquela cor.
- Pedidos marcados para o mesmo horário vão numa viagem só: o Antonio passa uma vez, conta uma saída para o síndico e o
  movimento sobe uma vez (mais as gramas). A corrida é por cliente. Se rodar na blitz, roda com tudo.
- Cada despacho aumenta o "movimento" (heat). Alto: menos pedidos e o motoboy pode rodar numa blitz (perde tudo).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field, asdict

from game import casa, moeda
from game.config import (GENETICS, TIER_NAMES, LOWER_ACCEPT_BASE, LOWER_ACCEPT_CONF, LOWER_ACCEPT_OUTRA, TOP_TIER,
                         CONF_START, CONF_VITIN, CONF_ENTREGA, CONF_BRINDE, BRINDE_MAX, CONF_FUROU, CONF_RODOU, CONF_IGNORADO, CONF_TROCA_RUIM,
                         LOWER_ACCEPT_RUSH, LOWER_ACCEPT_RUSH_HOURS, LOWER_ACCEPT_MIN, LOWER_ACCEPT_MAX, BUYERS,
                         MOTOBOY_FEE, MOTOBOY_PAGA, MOTOBOY_HOURS, ORDER_ANSWER_HOURS, ORDER_MIN_GRAMS,
                         ORDER_HOURS, LEVA_DIA, LEVA_HORAS, REP_START, REP_DELIVERED, REP_FAILED, REP_IGNORED,
                         REP_SEIZED, ORDER_CHANCE_BASE, ORDER_CHANCE_REP, ORDER_CHANCE_STOCK, ORDER_CHANCE_MAX, REP_SMALL_ORDERS,
                         HEAT_PER_DISPATCH, HEAT_DECAY, HEAT_RISK_FROM, DELIVERY_SLOTS, ENCOMENDA_SLOTS,
                         ENCOMENDA_CHANCE, ENCOMENDA_MAX, ENCOMENDA_BONUS, QUALQUER_CHANCE, SITE_GENES, SITE_VENDAS,
                         LIGHT_TIER_CAP)
from game.economy import gram_price, item_name, receber_entregas

OPEN = ("novo", "aceito", "a_caminho")
GREETINGS = ["Salve! Tem {q}?", "E aí, consegue {q}?", "Opa, tô precisando de {q}.", "Fala! Tá com {q} aí?",
             "Opa, beleza? Rola {q}?", "Mano, preciso de {q}. Tem?"]
STATUS_TEXT = {"novo": "novo", "aceito": "combinado", "a_caminho": "a caminho", "entregue": "entregue",
               "recusado": "recusado", "expirou": "desistiu", "furou": "furou", "rodou": "rodou na blitz",
               "devolveu": "devolveu"}


@dataclass
class Order:
    id: int
    buyer: str
    grams: int
    min_stars: int               # cor mínima (1 vermelha, 2 verde, 3 azul, 4 dourada)
    genetic: str | None          # None = qualquer uma
    price_g: float               # preço por grama combinado na chegada do pedido
    created: int
    answer_by: int               # depois disso, sem resposta, o comprador desiste
    deliver_by: int              # último horário aceito para a entrega
    status: str = "novo"
    slot: int | None = None      # horário marcado (hora absoluta)
    eta: int | None = None       # quando o comprador recebe
    closed: int | None = None    # quando saiu da lista de ativos
    chat: list = field(default_factory=list)   # conversa no DarkChat: [[hora absoluta, quem, texto]]; quem = ele/eu/info
    read: int = 0                # quantas mensagens da conversa o jogador já viu
    sent_tier: int | None = None # pior cor que foi no pacote
    sent_lots: list = field(default_factory=list)   # o que foi no pacote (volta para a gaveta se ele recusar)
    brinde: int = 0              # gramas a mais que vão de presente no pacote
    troca: bool = False          # aceitou outra flor no lugar da que pediu
    ofereceu: bool = False       # já ofereceu outra e ele não quis
    encomenda: bool = False      # pediu uma genética que você talvez não tenha: dá tempo de plantar

    def __post_init__(self) -> None:
        if not self.chat:        # pedido novo (ou save antigo): o comprador puxa assunto
            gen = "" if self.genetic is None else f" de {GENETICS[self.genetic]['nome']}"
            stars = "" if self.min_stars <= 1 else f", coisa boa ({TIER_NAMES[self.min_stars]} pra cima)"
            if self.encomenda:
                oi = f"Mano, tô atrás de {self.grams} g{gen}{stars}. Consegue plantar pra mim?"
            else:
                oi = GREETINGS[self.id % len(GREETINGS)].format(q=f"{self.grams} g{gen}{stars}")
            self.say(self.created, "ele",
                     f"{oi} Pago {moeda.grana(self.total)}, até {fmt_hour(self.deliver_by, self.created)}.")

    def say(self, hour: int, who: str, text: str) -> None:
        self.chat.append([hour, who, text])

    @property
    def unread(self) -> int:
        return max(0, len(self.chat) - self.read)

    @property
    def total(self) -> float:
        return round(self.grams * self.price_g, 2)

    @property
    def fee(self) -> float:
        """O que sai do bolso do Ronnie pela corrida do Antonio."""
        return MOTOBOY_FEE if MOTOBOY_PAGA == "ronnie" else 0

    @property
    def net(self) -> float:
        """O que sobra para o Ronnie quando o cliente paga."""
        return round(self.total - self.fee, 2)

    def want_text(self) -> str:
        gen = "" if self.genetic is None else f" · {GENETICS[self.genetic]['nome']}"
        return f"{self.grams} g{gen} · {TIER_NAMES[self.min_stars]}" + ("" if self.min_stars >= TOP_TIER else "+")


@dataclass
class Market:
    orders: list = field(default_factory=list)      # [Order]
    deliveries: list = field(default_factory=list)  # entregas da loja: [{"item", "arrive"}]
    rep: int = REP_START                            # 0 a 100
    heat: float = 0.0                               # 0 a 100
    next_id: int = 1
    seed: int = 12345
    confianca: dict = field(default_factory=dict)   # {comprador: 0 a 100}: o quanto cada cliente confia no Ronnie
    anuncios: list = field(default_factory=list)    # Vitrine: [[genética, cor]] anunciados no DarkChat

    def active(self) -> list[Order]:
        return [o for o in self.orders if o.status in OPEN]

    def get(self, order_id: int) -> Order | None:
        return next((o for o in self.orders if o.id == order_id), None)

    def confia(self, buyer: str) -> int:
        return self.confianca.get(buyer, CONF_VITIN if buyer == "Vitin" else CONF_START)

    def confiar(self, buyer: str, delta: int) -> int:
        """Muda a confiança do cliente e devolve quanto mudou de verdade (de 0 a 100)."""
        antes = self.confia(buyer)
        self.confianca[buyer] = max(0, min(100, antes + delta))
        return self.confianca[buyer] - antes

    def to_dict(self) -> dict:
        d = asdict(self)
        d["orders"] = [asdict(o) for o in self.orders]
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Market":
        m = cls(**{k: v for k, v in d.items() if k != "orders"})
        m.orders = [Order(**o) for o in d.get("orders", [])]
        return m


def fmt_hour(abs_h: int, now: int) -> str:
    days = abs_h // 24 - now // 24
    when = "hoje" if days == 0 else "amanhã" if days == 1 else f"dia {abs_h // 24}"
    return f"{when} {abs_h % 24:02d}h"


# ---------------------------------------------------------------- estoque
def _gen_ok(lot: dict, order: Order) -> bool:
    return order.genetic is None or lot["genetic"] == order.genetic


def _fits(lot: dict, order: Order) -> bool:
    return bool(lot.get("emb")) and lot["stars"] >= order.min_stars and _gen_ok(lot, order)


def acertar(world) -> dict:
    """Quanto de cada genética está guardado para as encomendas combinadas (inv.prometido). Barato: refaz a conta na hora."""
    d: dict[str, float] = {}
    for o in world.market.orders:
        if o.encomenda and o.status == "aceito":
            d[o.genetic] = d.get(o.genetic, 0) + o.grams
    world.inv.prometido = d
    return d


def livres(inv) -> list[tuple[dict, float]]:
    """[(lote, gramas)] sem o que é de encomenda: a flor plantada para um cliente não vai no pacote de outro."""
    guarda, out = dict(inv.prometido), []
    for lot in sorted(inv.harvest, key=lambda h: (-h["stars"], bool(h.get("emb")))):
        fica = min(guarda.get(lot["genetic"], 0), lot["grams"])
        if fica:
            guarda[lot["genetic"]] -= fica
        if lot["grams"] - fica > 0.05:
            out.append((lot, round(lot["grams"] - fica, 1)))
    return out


def _para(world, order: Order | None, reservar: bool = True) -> list[tuple[dict, float]]:
    """[(lote, gramas)] que podem ir para este pedido. reservar: sem o que já é dos outros pedidos marcados.
    order None: o que não é de ninguém (porta, óleo)."""
    inv = world.inv
    tem = [(h, h["grams"]) for h in inv.harvest] if order is not None and order.encomenda else livres(inv)
    if reservar:
        outros = [o for o in world.market.orders if o.status == "aceito" and not o.encomenda
                  and (order is None or o.id != order.id)]
        for o in sorted(outros, key=lambda o: o.slot or 0):
            usado = {id(lot): use for lot, use in _escolhe(tem, o)}
            tem = [(lot, round(g - usado.get(id(lot), 0), 1)) for lot, g in tem]
    return [(lot, g) for lot, g in tem if g > 0.05]


def tirar(world, grams: float, emb: bool = False) -> None:
    """Gasta gramas que não são de nenhum pedido, da pior cor para a melhor (emb: só o que está em zip lock)."""
    inv, falta = world.inv, float(grams)
    for lot, tem in sorted((x for x in _para(world, None) if x[0].get("emb") or not emb), key=lambda x: (x[0]["stars"], x[1])):
        usa = min(falta, tem)
        lot["grams"] = round(lot["grams"] - usa, 1)
        falta -= usa
        if falta <= 0:
            break
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]


def stock_for(world, order: Order, reservar: bool = True) -> float:
    return sum(g for h, g in _para(world, order, reservar) if _fits(h, order))


def _escolhe(tem: list, order: Order, lower: bool = False, extra: int = 0) -> list[tuple[dict, float]]:
    """Lotes e gramas que iriam no pacote: primeiro o que ele pediu (os piores que servem); com lower, completa com a
    genética pedida de cor abaixo e, por último, com outra genética (das melhores cores para as piores)."""
    ok = sorted((x for x in tem if _fits(x[0], order)), key=lambda x: (x[0]["stars"], x[1]))
    outros = sorted((x for x in tem if x[0].get("emb") and not _fits(x[0], order)),
                    key=lambda x: (not _gen_ok(x[0], order), -x[0]["stars"], x[1])) if lower else []
    need, out = float(order.grams + extra), []
    for lot, livre in ok + outros:
        if need <= 0.05:
            break
        use = min(need, livre)
        out.append((lot, use))
        need -= use
    return out


def _preco(order: Order, pick: list) -> float:
    """O que ele paga pelo que vai de verdade: nunca mais do que o combinado."""
    return round(min(order.total, sum(g * gram_price(lot["genetic"], lot["stars"]) for lot, g in pick)), 2)


def accept_chance(m: "Market", order: Order, tier: int, arrive: int, outra: bool = False) -> float:
    """Chance de o comprador aceitar outra flor: a confiança dele pesa mais que tudo. outra: vai outra genética."""
    gap = order.min_stars - tier
    if gap <= 0 and not outra:
        return 1.0
    c = LOWER_ACCEPT_BASE.get(max(0, gap), LOWER_ACCEPT_MIN) + LOWER_ACCEPT_CONF * m.confia(order.buyer) / 100
    if gap > 0 and outra:
        c -= LOWER_ACCEPT_OUTRA
    if order.deliver_by - arrive <= LOWER_ACCEPT_RUSH_HOURS:
        c += LOWER_ACCEPT_RUSH
    return max(LOWER_ACCEPT_MIN, min(LOWER_ACCEPT_MAX, c))


def lower_offer(world, order: Order) -> tuple[int, float, str | None] | None:
    """(pior cor, chance, outra genética ou None) para oferecer no lugar do que ele pediu; None se tem o que ele pediu,
    se falta grama ou se ele já disse que não quer outra."""
    acertar(world)
    if order.ofereceu or stock_for(world, order) >= order.grams:
        return None
    pick = _escolhe(_para(world, order), order, True)
    if sum(g for _, g in pick) < order.grams - 0.05:
        return None
    tier = min(lot["stars"] for lot, _ in pick)
    outra = next((lot["genetic"] for lot, _ in pick if not _gen_ok(lot, order)), None)
    return tier, accept_chance(world.market, order, tier, world.abs_hour + MOTOBOY_HOURS, outra is not None), outra


def _take(world, order: Order, lower: bool = False) -> float:
    """Tira do estoque as gramas do pedido (e o brinde, se sobrar) e guarda no pedido a pior cor que foi."""
    inv = world.inv
    tem = _para(world, order)
    if sum(g for h, g in tem if lower or _fits(h, order)) < order.grams - 0.05:      # não dá sem mexer no dos outros
        tem = _para(world, order, False)
    pick = _escolhe(tem, order, lower, 0 if lower else order.brinde)
    order.sent_tier = min((lot["stars"] for lot, _ in pick), default=None)
    foi = sum(use for _, use in pick)
    order.brinde = max(0, int(foi - order.grams + 0.05))
    for lot, use in pick:
        lot["grams"] = round(lot["grams"] - use, 1)
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]
    return foi


def missing(world, order: Order, lower: bool = False, reservar: bool = True) -> str:
    """O que falta para despachar agora ('' se dá). lower: vale outra flor. reservar: não conta o que é de outro pedido."""
    acertar(world)
    tem = stock_for(world, order, reservar)
    if tem >= order.grams or lower and lower_offer(world, order) is not None:
        return ""
    if lower:
        return "falta produto"
    if reservar and stock_for(world, order, False) >= order.grams:
        return "já é de outro pedido"
    return f"falta embalado ({tem:.0f}/{order.grams} g)"


def mudar_brinde(world, order_id: int) -> str:
    """Gira o brinde do pedido: 0, 1, 2 g a mais (até onde tem embalado livre)."""
    o = world.market.get(order_id)
    if o is None or o.status not in ("novo", "aceito"):
        return "Esse pedido não está mais aberto."
    acertar(world)
    cabe = min(BRINDE_MAX, int(stock_for(world, o) - o.grams))
    o.brinde = o.brinde + 1 if o.brinde < cabe else 0
    return f"Brinde: {o.brinde} g a mais pro {o.buyer}." if o.brinde else "Sem brinde."


def _oferecer(world, o: Order) -> bool:
    """Oferece outra flor no chat. Ele responde na hora; se topar, o preço vira o do que vai."""
    now, (tier, chance, outra) = world.abs_hour, lower_offer(world, o)
    pay = _preco(o, _escolhe(_para(world, o), o, True))
    nome = f"{GENETICS[outra]['nome']} {TIER_NAMES[tier]}" if outra else f"da {TIER_NAMES[tier]}"
    o.say(now, "eu", f"Da que você pediu acabou. Tenho {nome}, serve?")
    if random.Random(world.market.seed * 17 + o.id * 13).random() < chance:
        o.price_g, o.troca = pay / o.grams, True
        o.say(now, "ele", f"Vindo de você, eu confio. Pago {moeda.grana(pay)}." if world.market.confia(o.buyer) >= 60
              else f"Pode ser, vai. Mas aí pago {moeda.grana(pay)}.")
        return True
    o.ofereceu = True
    o.say(now, "ele", "Ah, essa não. Queria aquela mesmo.")
    o.say(now, "info", f"Confiança {world.market.confiar(o.buyer, CONF_TROCA_RUIM):+d}")
    return False


# ---------------------------------------------------------------- respostas
def slots(order: Order, now: int) -> list[tuple[str, int]]:
    """Horários que dá para marcar: no futuro (pelo menos 1 h) e dentro do prazo do comprador."""
    out = []
    for days, hour, label in (ENCOMENDA_SLOTS if order.encomenda else DELIVERY_SLOTS):
        h = (now // 24 + days) * 24 + hour
        if now + 1 <= h <= order.deliver_by:
            out.append((f"{label} ({hour}h)", h))
    return out


def juntos(world, hora: int, fora: int | None = None) -> int:
    """Quantos pedidos já estão marcados para este horário (sem contar o pedido `fora`): vão na mesma viagem."""
    return sum(1 for o in world.market.orders if o.status == "aceito" and o.slot == hora and o.id != fora)


def answer(world, order_id: int, choice) -> str:
    """choice: 'agora' (pronta entrega), 'inferior' (oferece outra flor no lugar), 'recusar' ou uma hora
    absoluta de slots()."""
    m, now = world.market, world.abs_hour
    o = m.get(order_id)
    if o is None or o.status != "novo":
        return "Esse pedido não está mais aberto."
    if choice == "recusar":
        o.status, o.closed = "recusado", now
        o.say(now, "eu", "Agora não vou ter, foi mal.")
        o.say(now, "ele", "Tranquilo, fica pra próxima.")
        return f"Recusou o pedido de {o.buyer}."
    if choice == "agora":
        why = missing(world, o)
        if why:
            return f"Não dá para pronta entrega: {why}."
        o.say(now, "eu", "Tenho sim! Já mando o Antonio.")
        return dispatch(world, o)
    if choice == "inferior":
        why = missing(world, o, lower=True)
        if why:
            return f"Não dá: {why}."
        if lower_offer(world, o) is None:
            return "Tem o que ele pediu: mande a pronta entrega."
        if not _oferecer(world, o):
            o.status, o.closed = "recusado", now
            return f"{o.buyer} não quis outra flor."
        return dispatch(world, o, lower=True)
    if choice not in [h for _, h in slots(o, now)]:
        return "Horário inválido."
    o.status, o.slot = "aceito", choice
    o.say(now, "eu", f"Fechou! O Antonio passa {fmt_hour(choice, now)}.")
    o.say(now, "ele", "Fechado, fico no aguardo.")
    n = juntos(world, choice, o.id)
    leva = f" e leva {n + 1} pedidos numa viagem só" if n else ""
    return f"Combinado com {o.buyer}: o Antonio passa {fmt_hour(choice, now)}{leva}."


def dispatch_now(world, order_id: int, lower: bool = False) -> str:
    """Pedido já combinado: despacha antes do horário, se tiver tudo (lower: oferece outra flor)."""
    o = world.market.get(order_id)
    if o is None or o.status != "aceito":
        return "Esse pedido não está combinado."
    why = missing(world, o, lower)
    if why:
        return f"Não dá: {why}."
    if lower and lower_offer(world, o) is not None:
        if not _oferecer(world, o):
            return f"{o.buyer} não quis outra flor: ele ainda espera a que pediu."
    else:
        o.say(world.abs_hour, "eu", "Consegui adiantar, o Antonio já saiu.")
    return dispatch(world, o, lower=lower)


def cancel(world, order_id: int) -> str:
    """Desmarca um pedido combinado: o comprador fica bravo (mesma perda de furar)."""
    o = world.market.get(order_id)
    if o is None or o.status != "aceito":
        return "Esse pedido não está combinado."
    o.status, o.closed = "furou", world.abs_hour
    _rep(world.market, REP_FAILED)
    o.say(world.abs_hour, "eu", "Vou ter que desmarcar, foi mal.")
    o.say(world.abs_hour, "ele", "Sério? Aí complica, mano.")
    o.say(world.abs_hour, "info", f"Reputação {REP_FAILED} · confiança {world.market.confiar(o.buyer, CONF_FUROU):+d}")
    return f"Desmarcou com {o.buyer}. Reputação {REP_FAILED}."


def dispatch(world, o: Order, rnd: random.Random | None = None, lower: bool = False, viagem: dict | None = None) -> str:
    """O Antonio leva o embalado. Pode rodar numa blitz se o movimento estiver alto.
    viagem: {} que os pedidos do mesmo horário dividem; o 2º em diante pega carona (mesma saída, mesma blitz)."""
    m, now = world.market, world.abs_hour
    rnd = rnd or random.Random(m.seed * 31 + o.id * 7 + now)
    acertar(world)
    _take(world, o, lower)
    viagem = {} if viagem is None else viagem
    carona = bool(viagem)
    if not carona:
        viagem["rodou"] = rnd.random() < max(0.0, (m.heat - HEAT_RISK_FROM) / 80)
        dia, n = world.stats.get("saidas_hoje", [0, 0])
        world.stats["saidas_hoje"] = [world.clock.dia, n + 1 if dia == world.clock.dia else 1]      # o síndico conta
    viagem.setdefault("pedidos", []).append(o)
    m.heat = min(100.0, m.heat + ((0 if carona else HEAT_PER_DISPATCH) + o.grams / 2) / (2 if casa.tem(world, "moto") else 1))
    if viagem["rodou"]:
        o.status, o.closed = "rodou", now
        _rep(m, REP_SEIZED)
        o.say(now, "info", f"O Antonio rodou numa blitz com {o.grams} g · confiança {m.confiar(o.buyer, CONF_RODOU):+d}")
        o.say(now, "ele", "Mano, não chegou nada... sumiu?")
        return f"O Antonio rodou numa blitz! Perdeu {o.grams} g de {o.buyer}."
    o.status, o.eta = "a_caminho", now + MOTOBOY_HOURS
    o.say(now, "info", f"O Antonio saiu · chega {o.eta % 24:02d}h")
    return f"O Antonio saiu com {o.grams} g para {o.buyer}."


def _resumo(viagem: dict) -> str:
    """O aviso de uma viagem com vários pedidos."""
    ps = viagem["pedidos"]
    nomes = ", ".join(o.buyer for o in ps[:-1]) + f" e {ps[-1].buyer}"
    g = sum(o.grams for o in ps)
    if viagem["rodou"]:
        return f"O Antonio rodou numa blitz com {len(ps)} pedidos! Perdeu {g} g de {nomes}."
    return f"O Antonio saiu com {len(ps)} pedidos numa viagem só ({g} g): {nomes}."


def _rep(m: Market, delta: int) -> None:
    m.rep = max(0, min(100, m.rep + delta))


# ---------------------------------------------------------------- vitrine
def products(inv) -> list[dict]:
    """O que tem na gaveta, por genética e cor: [{"genetic", "tier", "grams", "emb"}] (emb = gramas embaladas),
    da melhor cor para a pior."""
    tot: dict[tuple[str, int], list[float]] = {}
    for lot in inv.harvest:
        t = tot.setdefault((lot["genetic"], lot["stars"]), [0.0, 0.0])
        t[0] += lot["grams"]
        if lot.get("emb"):
            t[1] += lot["grams"]
    return [{"genetic": g, "tier": t, "grams": v[0], "emb": v[1]}
            for (g, t), v in sorted(tot.items(), key=lambda kv: (-kv[0][1], kv[0][0]))]


def reserved(m: "Market", genetic: str | None, tier: int) -> float:
    """Gramas já prometidas em pedidos abertos (novos ou combinados) daquela genética e cor."""
    return sum(o.grams for o in m.orders if o.status in ("novo", "aceito") and not o.encomenda
               and o.genetic in (None, genetic) and o.min_stars == tier)


def nao_prometido(world) -> float:
    """Gramas da gaveta que não são de encomenda nem de pedido marcado."""
    acertar(world)
    return sum(g for _, g in _para(world, None))


def listed(world) -> list[dict]:
    """Os produtos anunciados com embalado livre para pelo menos um pedido mínimo (só esses geram pedido).
    "livre" desconta o que já está prometido: a demanda nunca passa do que dá para atender."""
    ads = {tuple(a) for a in world.market.anuncios}
    acertar(world)
    out, sobra = [], livres(world.inv)
    for p in products(world.inv):
        if (p["genetic"], p["tier"]) not in ads:
            continue
        free = sum(g for h, g in sobra if h.get("emb") and (h["genetic"], h["stars"]) == (p["genetic"], p["tier"])) \
            - reserved(world.market, p["genetic"], p["tier"])
        if free >= ORDER_MIN_GRAMS:
            out.append({**p, "livre": free})
    return out


def toggle_ad(world, genetic: str, tier: int) -> str:
    ads = world.market.anuncios
    if [genetic, tier] in ads:
        ads.remove([genetic, tier])
        return f"Tirou do anúncio: {GENETICS[genetic]['nome']} {TIER_NAMES[tier]}."
    ads.append([genetic, tier])
    return f"Anunciou {GENETICS[genetic]['nome']} {TIER_NAMES[tier]}: o pessoal do DarkChat vai pedir."


def vitrine_open(world) -> bool:
    """O app aparece no PC depois da primeira colheita; na história, só no dia 3 (no dia 2 quem compra é o Atravessador)."""
    from game import roteiro
    return world.stats.get("colheitas", 0) > 0 and (roteiro.livre(world) or roteiro.has(world, "demissao"))


def new_order(m: Market, now: int, rnd: random.Random, product: dict | None = None,
              buyer: str | None = None, grams: int | None = None, qualquer: bool = False) -> Order:
    """Pedido novo. Com product (da Vitrine), o comprador pede aquela genética e cor, no máximo o embalado livre.
    Preço fixo: o da cor (game/economy.gram_price)."""
    rep = m.rep
    if grams is None:
        if rep < REP_SMALL_ORDERS:
            grams = rnd.choice([5, 5, 5, 10])        # ninguém confia em você ainda
        else:
            grams = rnd.choice([5, 5, 10, 10, 15, 20] + ([25, 30] if rep >= 70 else []))
    r = rnd.random()
    min_stars = 4 if (rep >= 80 and r < 0.06) else 3 if (rep >= 55 and r < 0.2) else 2 if r < 0.5 else 1
    genetic = rnd.choice([g for g in GENETICS]) if rnd.random() < 0.2 else None
    if product is not None:
        genetic, min_stars = product["genetic"], product["tier"]
        free = product.get("livre", product.get("emb", product["grams"]))
        grams = max(ORDER_MIN_GRAMS, min(grams, int(free // ORDER_MIN_GRAMS) * ORDER_MIN_GRAMS))
        if qualquer and rnd.random() < QUALQUER_CHANCE:      # "me manda qualquer uma": paga o preço da cor, sem o da genética
            genetic = None
    grams = max(ORDER_MIN_GRAMS, grams)
    o = Order(id=m.next_id, buyer=buyer or rnd.choice(BUYERS), grams=grams, min_stars=min_stars, genetic=genetic,
              price_g=gram_price(genetic, min_stars), created=now, answer_by=now + ORDER_ANSWER_HOURS,
              deliver_by=now + rnd.choice([10, 14, 20, 26]))
    if m.heat >= HEAT_RISK_FROM:                             # muito movimento: ele aceita esperar até amanhã à tarde, senão
        o.deliver_by = max(o.deliver_by, (now // 24 + 1) * 24 + 15)      # "marque pra depois" não teria como
    m.next_id += 1
    m.orders.append(o)
    return o


def nova_encomenda(world, now: int, rnd: random.Random) -> Order:
    """Encomenda de uma genética (do site, a Rápida, ou a do prensado se ainda tem de onde tirar semente)."""
    m, inv = world.market, world.inv
    gens = SITE_GENES * 2 + ["rapida"]
    if inv.prensado + inv.prensado_lacrado + inv.seeds.get("prensado", 0) > 0:
        gens.append("prensado")
    gen, cor = rnd.choice(gens), LIGHT_TIER_CAP[world.luz_garantida]      # a cor que qualquer vaso já dá
    o = Order(id=m.next_id, buyer=rnd.choice(BUYERS), grams=rnd.choice([5, 10, 10]), min_stars=cor, genetic=gen,
              price_g=round(gram_price(gen, cor) * ENCOMENDA_BONUS, 2), created=now,
              answer_by=now + ORDER_ANSWER_HOURS, deliver_by=(now // 24 + 2) * 24 + 20, encomenda=True)
    m.next_id += 1
    m.orders.append(o)
    return o


def _site(world, now: int) -> list[str]:
    """Com nome no bairro, alguém passa o link do site; com ele aberto, chegam encomendas."""
    from game import roteiro
    st = world.stats
    if not st.get("site_genes"):
        if st["vendas"] < SITE_VENDAS or not roteiro.livre(world):
            return []
        st["site_genes"] = True
        return ["O Professor te passou o link da Sementeca: um site só de genéticas (novo no PC)."]
    rnd = random.Random(world.market.seed * 5 + now * 7919)
    abertas = sum(1 for o in world.market.orders if o.encomenda and o.status in OPEN)
    if abertas >= ENCOMENDA_MAX or not ORDER_HOURS[0] <= now % 24 <= ORDER_HOURS[1] or getattr(world, "dormindo", False) \
            or rnd.random() >= ENCOMENDA_CHANCE:
        return []
    o = nova_encomenda(world, now, rnd)
    return [f"Encomenda de {o.buyer} no DarkChat: {o.grams} g de {GENETICS[o.genetic]['nome']}."]


def order_chance(m: Market, livre: float = 0.0) -> float:
    """Chance por hora de chegar um pedido novo: sobe com a reputação e com o embalado anunciado livre
    (quem produz mais recebe mais pedido; o estoque não encalha)."""
    c = min(ORDER_CHANCE_MAX, ORDER_CHANCE_BASE + m.rep * ORDER_CHANCE_REP + livre * ORDER_CHANCE_STOCK)
    return c * (0.4 if m.heat >= HEAT_RISK_FROM else 1.0)


# ---------------------------------------------------------------- relógio
def _sorteios(now: int) -> int:
    """Quantas chances de pedido esta hora tem: uma por hora no começo; nas levas, as horas que passaram desde a anterior."""
    if now // 24 < LEVA_DIA:
        return 1
    h = now % 24
    if h not in LEVA_HORAS:
        return 0
    i = LEVA_HORAS.index(h)
    return h - (LEVA_HORAS[i - 1] if i else ORDER_HOURS[0] - 1)


def tick(world, now: int) -> list[str]:
    """Uma hora de jogo passou (now = hora absoluta). Devolve as mensagens para mostrar ao jogador."""
    m, msgs = world.market, []
    rnd = random.Random(m.seed + now * 9973)
    m.heat = max(0.0, m.heat - HEAT_DECAY)
    na_porta = [item_name(d["item"]) for d in m.deliveries if d["arrive"] <= now]
    if na_porta:
        from game import antonio
        if antonio.so_deixa(world):                        # já conversaram hoje: ele deixa na porta
            msgs += receber_entregas(world)
        else:                                              # só entra no inventário depois do toc toc (antonio.entrega)
            world.entregue = na_porta
    viagem: dict = {}                                      # quem está marcado para esta hora vai junto
    for o in list(m.orders):
        if o.status == "novo" and now >= o.answer_by:
            o.status, o.closed = "expirou", now
            _rep(m, REP_IGNORED)
            m.confiar(o.buyer, CONF_IGNORADO)
            o.say(now, "ele", "Deixa, já arrumei com outro.")
            msgs.append(f"{o.buyer} cansou de esperar e desistiu.")
        elif o.status == "aceito" and o.slot is not None and now >= o.slot:
            why = missing(world, o, reservar=False)
            if why:
                o.status, o.closed = "furou", now
                _rep(m, REP_FAILED)
                o.say(now, "ele", "Cadê o Antonio?? Furou comigo...")
                o.say(now, "info", f"Furou: {why} · reputação {REP_FAILED} · confiança {m.confiar(o.buyer, CONF_FUROU):+d}")
                msgs.append(f"Furou com {o.buyer}: {why}. Reputação {REP_FAILED}.")
            else:
                aviso = dispatch(world, o, viagem=viagem)
        elif o.status == "a_caminho" and o.eta is not None and now >= o.eta:
            o.status, o.closed = "entregue", now
            world.inv.money += o.net
            world.note_sale(o.grams, o.total)
            if o.encomenda:
                world.stats["encomendas"] = world.stats.get("encomendas", 0) + 1
            if not o.troca:
                world.stats["clientes"] = world.stats.get("clientes", 0) + 1
                if world.stats["clientes"] == 1:
                    world.pede_cena("venda")
            _rep(m, 0 if o.troca else REP_DELIVERED)
            conf = m.confiar(o.buyer, (0 if o.troca else CONF_ENTREGA) + CONF_BRINDE * o.brinde)
            o.say(now, "ele", f"Opa, veio {o.brinde} g a mais! Tu é firmeza. Mandei os {moeda.grana(o.total)}." if o.brinde
                  else f"Chegou! Mandei os {moeda.grana(o.total)}. Valeu!")
            fee = f" (menos {moeda.grana(o.fee)} do Antonio)" if o.fee else ""
            o.say(now, "info", f"+{moeda.grana(o.net)}{fee}" + ("" if o.troca else f" · reputação +{REP_DELIVERED}")
                  + (f" · confiança +{conf}" if conf else ""))
            msgs.append(f"{o.buyer} recebeu e pagou: +{moeda.grana(o.net)}{fee}.")
    if viagem:
        msgs.append(aviso if len(viagem["pedidos"]) == 1 else _resumo(viagem))
    m.orders = [o for o in m.orders if o.status in OPEN or (o.closed or 0) > now - 24]   # histórico de 1 dia
    ads = listed(world)                              # só chamam pelo que está anunciado na Vitrine
    from game import roteiro
    comecou = roteiro.has(world, "vitin_pedido") or (roteiro.livre(world) and not roteiro.has(world, "demissao"))
    # o 1º cliente é sempre o Vitin (dia 3), mesmo se o roteiro já ficou livre antes (save antigo não tem demissão)
    if ads and comecou and ORDER_HOURS[0] <= now % 24 <= ORDER_HOURS[1] and not getattr(world, "dormindo", False) \
            and (sorteios := _sorteios(now)):
        for _ in range(sorteios):
            if ads and rnd.random() < order_chance(m, sum(a["livre"] for a in ads)):
                o = new_order(m, now, rnd, rnd.choice(ads), qualquer=bool(world.stats.get("site_genes")))
                msgs.append(f"Mensagem nova de {o.buyer} no DarkChat: quer {o.grams} g.")
                ads = listed(world)                  # o próximo da leva só pede o que sobrou
    return msgs + _site(world, now)
