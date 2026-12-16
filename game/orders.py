"""Feira: pedidos de compradores, respostas (pronta entrega ou horário marcado), motoboy, reputação e calor.

Python puro (sem pygame), para dar para testar. O tempo é contado em "hora absoluta" (dia * 24 + hora).

Como funciona:
- De vez em quando chega um pedido no PC: um comprador quer N gramas, com qualidade mínima, até um prazo.
- O jogador responde: pronta entrega (despacha agora, se tiver produto, saquinho e dinheiro do motoboy),
  um horário (hoje à tarde, hoje à noite, amanhã de manhã...) ou recusa. Sem resposta, o comprador desiste.
- No horário marcado o motoboy passa: se faltar produto, saquinho ou dinheiro, você "furou" e perde reputação.
- O motoboy leva MOTOBOY_HOURS; o comprador recebe e paga. Entregar bem sobe a reputação.
- Cada despacho esquenta o "calor". Calor alto: menos pedidos e o motoboy pode rodar numa blitz (perde tudo).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field, asdict

from game.config import (GENETICS, STAR_PRICE, BUYERS, MOTOBOY_FEE, MOTOBOY_HOURS, ORDER_ANSWER_HOURS,
                         ORDER_HOURS, REP_START, REP_DELIVERED, REP_FAILED, REP_IGNORED,
                         REP_SEIZED, ORDER_CHANCE_BASE, ORDER_CHANCE_REP, REP_SMALL_ORDERS,
                         HEAT_PER_DISPATCH, HEAT_DECAY, HEAT_RISK_FROM, DELIVERY_SLOTS)
from game.economy import market_factor, receive

OPEN = ("novo", "aceito", "a_caminho")
GREETINGS = ["Salve! Tem {q}?", "E aí, consegue {q}?", "Opa, tô precisando de {q}.", "Fala! Tá com {q} aí?",
             "Opa, beleza? Rola {q}?", "Mano, preciso de {q}. Tem?"]
STATUS_TEXT = {"novo": "novo", "aceito": "combinado", "a_caminho": "a caminho", "entregue": "entregue",
               "recusado": "recusado", "expirou": "desistiu", "furou": "furou", "rodou": "rodou na blitz"}


@dataclass
class Order:
    id: int
    buyer: str
    grams: int
    min_stars: int
    genetic: str | None          # None = qualquer uma
    price_g: float               # preço por grama combinado na chegada do pedido
    created: int
    answer_by: int               # depois disso, sem resposta, o comprador desiste
    deliver_by: int              # último horário aceito para a entrega
    status: str = "novo"
    slot: int | None = None      # horário marcado (hora absoluta)
    eta: int | None = None       # quando o comprador recebe
    closed: int | None = None    # quando saiu da lista de ativos
    chat: list = field(default_factory=list)   # conversa no Papo: [[hora absoluta, quem, texto]]; quem = ele/eu/info
    read: int = 0                # quantas mensagens da conversa o jogador já viu

    def __post_init__(self) -> None:
        if not self.chat:        # pedido novo (ou save antigo): o comprador puxa assunto
            gen = "" if self.genetic is None else f" de {GENETICS[self.genetic]['nome']}"
            stars = "" if self.min_stars <= 1 else f", coisa boa ({self.min_stars} estrelas pra cima)"
            self.say(self.created, "ele", GREETINGS[self.id % len(GREETINGS)].format(q=f"{self.grams} g{gen}{stars}"))
            self.say(self.created, "ele",
                     f"Pago $ {self.total:.0f}. Preciso até {fmt_hour(self.deliver_by, self.created)}.")

    def say(self, hour: int, who: str, text: str) -> None:
        self.chat.append([hour, who, text])

    @property
    def unread(self) -> int:
        return max(0, len(self.chat) - self.read)

    @property
    def total(self) -> float:
        return round(self.grams * self.price_g, 2)

    def want_text(self) -> str:
        gen = "qualquer" if self.genetic is None else GENETICS[self.genetic]["nome"]
        return f"{self.grams} g · {gen} · {'★' * self.min_stars}+"


@dataclass
class Market:
    orders: list = field(default_factory=list)      # [Order]
    deliveries: list = field(default_factory=list)  # entregas da loja: [{"item", "arrive"}]
    rep: int = REP_START                            # 0 a 100
    heat: float = 0.0                               # 0 a 100
    next_id: int = 1
    seed: int = 12345

    def active(self) -> list[Order]:
        return [o for o in self.orders if o.status in OPEN]

    def get(self, order_id: int) -> Order | None:
        return next((o for o in self.orders if o.id == order_id), None)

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
def _fits(lot: dict, order: Order) -> bool:
    return lot["stars"] >= order.min_stars and (order.genetic is None or lot["genetic"] == order.genetic)


def stock_for(inv, order: Order) -> float:
    return sum(h["grams"] for h in inv.harvest if _fits(h, order))


def _take(inv, order: Order) -> float:
    """Tira do estoque as gramas do pedido, gastando primeiro os lotes de menor qualidade que servem."""
    need = float(order.grams)
    for lot in sorted((h for h in inv.harvest if _fits(h, order)), key=lambda h: (h["stars"], h["grams"])):
        if need <= 0:
            break
        use = min(need, lot["grams"])
        lot["grams"] = round(lot["grams"] - use, 1)
        need -= use
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]
    return order.grams - need


def missing(world, order: Order) -> str:
    """O que falta para despachar agora ('' se dá)."""
    inv = world.inv
    if stock_for(inv, order) < order.grams:
        return f"falta produto ({stock_for(inv, order):.0f}/{order.grams} g)"
    if inv.ziplock <= 0:
        return "falta zip lock"
    if inv.money < MOTOBOY_FEE:
        return f"falta $ {MOTOBOY_FEE} do motoboy"
    return ""


# ---------------------------------------------------------------- respostas
def slots(order: Order, now: int) -> list[tuple[str, int]]:
    """Horários que dá para marcar: no futuro (pelo menos 1 h) e dentro do prazo do comprador."""
    out = []
    for days, hour, label in DELIVERY_SLOTS:
        h = (now // 24 + days) * 24 + hour
        if now + 1 <= h <= order.deliver_by:
            out.append((f"{label} ({hour}h)", h))
    return out


def answer(world, order_id: int, choice) -> str:
    """choice: 'agora' (pronta entrega), 'recusar' ou uma hora absoluta de slots()."""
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
        o.say(now, "eu", "Tenho sim! Já mando o motoboy.")
        return dispatch(world, o)
    if choice not in [h for _, h in slots(o, now)]:
        return "Horário inválido."
    o.status, o.slot = "aceito", choice
    o.say(now, "eu", f"Fechou! Motoboy passa {fmt_hour(choice, now)}.")
    o.say(now, "ele", "Fechado, fico no aguardo.")
    return f"Combinado com {o.buyer}: motoboy passa {fmt_hour(choice, now)}."


def dispatch_now(world, order_id: int) -> str:
    """Pedido já combinado: despacha antes do horário, se tiver tudo."""
    o = world.market.get(order_id)
    if o is None or o.status != "aceito":
        return "Esse pedido não está combinado."
    why = missing(world, o)
    if why:
        return f"Não dá: {why}."
    o.say(world.abs_hour, "eu", "Consegui adiantar, o motoboy já saiu.")
    return dispatch(world, o)


def cancel(world, order_id: int) -> str:
    """Desmarca um pedido combinado: o comprador fica bravo (mesma perda de furar)."""
    o = world.market.get(order_id)
    if o is None or o.status != "aceito":
        return "Esse pedido não está combinado."
    o.status, o.closed = "furou", world.abs_hour
    _rep(world.market, REP_FAILED)
    o.say(world.abs_hour, "eu", "Vou ter que desmarcar, foi mal.")
    o.say(world.abs_hour, "ele", "Sério? Aí complica, mano.")
    o.say(world.abs_hour, "info", f"Reputação {REP_FAILED}")
    return f"Desmarcou com {o.buyer}. Reputação {REP_FAILED}."


def dispatch(world, o: Order, rnd: random.Random | None = None) -> str:
    """Embala, paga o motoboy e manda. Pode rodar numa blitz se o calor estiver alto."""
    m, inv, now = world.market, world.inv, world.abs_hour
    rnd = rnd or random.Random(m.seed * 31 + o.id * 7 + now)
    _take(inv, o)
    inv.ziplock -= 1
    inv.money -= MOTOBOY_FEE
    risk = max(0.0, (m.heat - HEAT_RISK_FROM) / 80)
    m.heat = min(100.0, m.heat + HEAT_PER_DISPATCH + o.grams / 2)
    if rnd.random() < risk:
        o.status, o.closed = "rodou", now
        _rep(m, REP_SEIZED)
        o.say(now, "info", f"O motoboy rodou numa blitz com {o.grams} g")
        o.say(now, "ele", "Mano, não chegou nada... sumiu?")
        return f"O motoboy rodou numa blitz! Perdeu {o.grams} g de {o.buyer}."
    o.status, o.eta = "a_caminho", now + MOTOBOY_HOURS
    o.say(now, "info", f"Motoboy saiu · chega {o.eta % 24:02d}h")
    return f"Motoboy saiu com {o.grams} g para {o.buyer}."


def _rep(m: Market, delta: int) -> None:
    m.rep = max(0, min(100, m.rep + delta))


# ---------------------------------------------------------------- pedidos novos
def new_order(m: Market, now: int, rnd: random.Random) -> Order:
    rep = m.rep
    if rep < REP_SMALL_ORDERS:
        grams = rnd.choice([5, 5, 5, 10])        # ninguém confia em você ainda
    else:
        grams = rnd.choice([5, 5, 10, 10, 15, 20] + ([25, 30] if rep >= 70 else []))
    r = rnd.random()
    min_stars = 3 if (rep >= 70 and r < 0.15) else 2 if r < 0.45 else 1
    genetic = rnd.choice([g for g in GENETICS]) if rnd.random() < 0.2 else None
    base = GENETICS[genetic]["preco_g"] if genetic else 4.0
    premium = 1.25 + rep / 400                       # pedido paga melhor que o atravessador; reputação aumenta
    price = base * STAR_PRICE[min_stars] * market_factor(now // 24) * premium
    o = Order(id=m.next_id, buyer=rnd.choice(BUYERS), grams=grams, min_stars=min_stars, genetic=genetic,
              price_g=round(price, 2), created=now, answer_by=now + ORDER_ANSWER_HOURS,
              deliver_by=now + rnd.choice([10, 14, 20, 26]))
    m.next_id += 1
    m.orders.append(o)
    return o


def order_chance(m: Market) -> float:
    """Chance por hora de chegar um pedido novo."""
    c = ORDER_CHANCE_BASE + m.rep * ORDER_CHANCE_REP
    return c * (0.4 if m.heat >= HEAT_RISK_FROM else 1.0)


# ---------------------------------------------------------------- relógio
def tick(world, now: int) -> list[str]:
    """Uma hora de jogo passou (now = hora absoluta). Devolve as mensagens para mostrar ao jogador."""
    m, msgs = world.market, []
    rnd = random.Random(m.seed + now * 9973)
    m.heat = max(0.0, m.heat - HEAT_DECAY)
    for d in [d for d in m.deliveries if d["arrive"] <= now]:
        m.deliveries.remove(d)
        msgs.append(receive(world, d["item"]))
    for o in list(m.orders):
        if o.status == "novo" and now >= o.answer_by:
            o.status, o.closed = "expirou", now
            _rep(m, REP_IGNORED)
            o.say(now, "ele", "Deixa, já arrumei com outro.")
            msgs.append(f"{o.buyer} cansou de esperar e desistiu.")
        elif o.status == "aceito" and o.slot is not None and now >= o.slot:
            why = missing(world, o)
            if why:
                o.status, o.closed = "furou", now
                _rep(m, REP_FAILED)
                o.say(now, "ele", "Cadê o motoboy?? Furou comigo...")
                o.say(now, "info", f"Furou: {why} · reputação {REP_FAILED}")
                msgs.append(f"Furou com {o.buyer}: {why}. Reputação {REP_FAILED}.")
            else:
                msgs.append(dispatch(world, o))
        elif o.status == "a_caminho" and o.eta is not None and now >= o.eta:
            o.status, o.closed = "entregue", now
            world.inv.money += o.total
            world.note_sale(o.grams, o.total)
            _rep(m, REP_DELIVERED)
            o.say(now, "ele", f"Chegou! Mandei os $ {o.total:.0f}. Valeu!")
            o.say(now, "info", f"+ $ {o.total:.0f} · reputação +{REP_DELIVERED}")
            msgs.append(f"{o.buyer} recebeu e pagou $ {o.total:.0f}.")
    m.orders = [o for o in m.orders if o.status in OPEN or (o.closed or 0) > now - 24]   # histórico de 1 dia
    if ORDER_HOURS[0] <= now % 24 <= ORDER_HOURS[1] and rnd.random() < order_chance(m):
        o = new_order(m, now, rnd)
        msgs.append(f"Mensagem nova de {o.buyer} no Papo: quer {o.grams} g.")
    return msgs
