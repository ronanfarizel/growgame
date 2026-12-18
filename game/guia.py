"""Guia dos 7 dias: o jogo diz o que fazer agora (objetivo) e dá uma meta por dia.

Python puro (sem pygame), para dar para testar. Duas partes:
- atual(world): o objetivo de agora, recalculado a cada quadro a partir do estado do mundo, na ordem do que
  é mais urgente (planta morrendo antes de comprar lâmpada). Cada objetivo diz onde apontar a seta no quarto
  (alvo) e, se for no PC, qual app e o que destacar lá dentro (app, itens).
- METAS: uma meta por dia da demo. Cumprida fica marcada em world.stats["metas"] (vale para o resumo do fim).

O bot de teste (tools/bot_7dias.py) joga a demo inteira só seguindo atual(): se o guia travar, ele mostra.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from game import orders
from game.config import (TIJOLO_PRICE, TERRA_PRICE, ADUBO_PRICE, ZIPLOCK_PRICE, TESOURA_PRICE, POT_PRICE,
                         LAMPS, POT_SLOTS, GENETICS, ENC_HOURS, ORDER_HOURS)
from game.plant import LOW, NUTRIENT_STAGES, FIXED_HOURS, STAGE_NAMES

# Teclas da barra (mesma ordem de game/ui.py TOOLS)
SLOT = {"mao": 1, "regador": 2, "terra": 3, "adubo": 4, "prensado": 5,
        "semente:prensado": 6, "semente:rapida": 7, "semente:lenta": 8}
RESERVA = 30           # o guia só sugere melhorias se sobrar isso (terra + motoboy)


@dataclass
class Objetivo:
    id: str
    texto: str
    alvo: object = None            # "pc" | ("vaso", i) | "timer" | "eu" | None
    espera: bool = False           # nada para fazer agora: só esperar (o bot acelera o tempo)
    app: str | None = None         # no PC: "papo", "loja" ou "vitrine"
    itens: tuple = field(default_factory=tuple)   # no PC: o que destacar (ids da loja, "antonio", ("pedido", id)...)


def _hh(abs_h: int) -> str:
    return f"{abs_h % 24:02d}h"


def _pending(world, *items: str) -> dict | None:
    """A entrega da loja mais próxima entre esses itens (None se nenhum está a caminho)."""
    ds = [d for d in world.market.deliveries if d["item"] in items]
    return min(ds, key=lambda d: d["arrive"]) if ds else None


def _seed_tool(inv) -> str | None:
    for gen in ("prensado", "rapida", "lenta"):
        if inv.seeds.get(gen, 0) > 0:
            return f"semente:{gen}"
    return None


def _starving(pl) -> bool:
    """A planta vai ficar sem nutriente antes de colher (precisa de adubo no estoque)."""
    if pl.stage not in ("semente", "muda") + NUTRIENT_STAGES:
        return False
    left = pl.gen["veg_h"] + FIXED_HOURS["pre_floracao"] + pl.gen["flor_h"]
    if pl.stage in NUTRIENT_STAGES:
        done = {"vegetativo": 0, "pre_floracao": pl.gen["veg_h"],
                "floracao": pl.gen["veg_h"] + FIXED_HOURS["pre_floracao"]}[pl.stage]
        left = max(0.0, left - done - pl.hours_in_stage)
    return pl.nutrients - pl.nutrient_rate() * left < LOW


# ---------------------------------------------------------------- o objetivo de agora
def atual(world) -> Objetivo:
    for regra in (_comeco, _planta, _pedidos, _montar, _vender, _melhorar):
        obj = regra(world)
        if obj is not None:
            return obj
    return _esperar(world)


def _comeco(world) -> Objetivo | None:
    """Antonio e o tijolinho, depois o primeiro baseado (que conta a história na janela)."""
    a, inv = world.antonio, world.inv
    et = a["etapa"]
    if et == 0 and not a["chat"]:
        return Objetivo("antonio", "Ligue o PC e chame o Antonio no DarkChat", "pc", app="papo", itens=("antonio",))
    if et == 0:
        if inv.money < TIJOLO_PRICE:
            return None                     # sem grana: o resto do guia tenta fazer dinheiro
        return Objetivo("antonio_de_novo", "Chame o Antonio de novo no DarkChat: agora tem a grana", "pc",
                        app="papo", itens=("antonio",))
    if et == 1:
        return Objetivo("esperar_antonio", "Saia do PC e espere o Antonio responder (1 h)", espera=True)
    if et == 4:
        return Objetivo("responder_antonio", "O Antonio respondeu: diga no DarkChat quem você é", "pc",
                        app="papo", itens=("antonio",))
    if et == 2:
        quando = f"chega às {_hh(a['chega'])}" if a["chega"] is not None else "tá na porta"
        return Objetivo("antonio_vindo", f"O Antonio {quando}. Espere ele bater", espera=True)
    if not world.stats.get("historia") and inv.prensado > 0:
        return Objetivo("fumar", f"Pegue o prensado (tecla {SLOT['prensado']}) e aperte E: dichava e fuma",
                        "eu")
    return None


def _planta(world) -> Objetivo | None:
    """Cuidar das plantas: o que não pode esperar."""
    inv = world.inv
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and not pl.alive:
            return Objetivo("morta", f"A planta morreu: tire do vaso com a mão (tecla {SLOT['mao']})", ("vaso", i))
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and pl.harvestable:
            extra = "" if inv.tesoura else " (sem tesoura perde um pouco)"
            what = "passou do ponto, colha já" if pl.stage == "passou" else "tá pronta"
            return Objetivo("colher", f"A planta {what}: mão (tecla {SLOT['mao']}) e E{extra}", ("vaso", i))
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and pl.alive and pl.thirsty:
            return Objetivo("regar", f"A planta tá com sede: regador (tecla {SLOT['regador']}) e E", ("vaso", i))
    has_fert = inv.fert + inv.fert_premium > 0
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and pl.alive and pl.stage in NUTRIENT_STAGES and pl.nutrients < LOW:
            if has_fert:
                return Objetivo("adubar", f"Falta nutriente: adubo (tecla {SLOT['adubo']}) e E", ("vaso", i))
            if not _pending(world, "adubo", "adubo_premium") and inv.money >= ADUBO_PRICE:
                return Objetivo("comprar_adubo", "Falta nutriente: compre adubo na Loja (Agricultura)", "pc",
                                app="loja", itens=("adubo",))
    for i, p in enumerate(world.pots):
        pl = p.plant
        if (pl and pl.alive and pl.stage == "vegetativo" and pl.progress() >= 1 and world.has_timer
                and world.photoperiod == 18):
            return Objetivo("timer", "A planta já cresceu: troque o timer pra 12/12 pra ela florir", "timer")
    return None


def _pedidos(world) -> Objetivo | None:
    """Pedidos do DarkChat esperando resposta e os combinados que vão furar."""
    m, inv = world.market, world.inv
    novos = sorted((o for o in m.orders if o.status == "novo"), key=lambda o: o.answer_by)
    if novos:
        o = novos[0]
        return Objetivo("pedido", f"{o.buyer} quer {o.grams} g: responda no DarkChat até {_hh(o.answer_by)}",
                        "pc", app="papo", itens=(("pedido", o.id),))
    for o in sorted((o for o in m.orders if o.status == "aceito"), key=lambda o: o.slot or 0):
        why = orders.missing(world, o)
        if not why:
            continue
        if "zip" in why and not _pending(world, "ziplock") and inv.money >= ZIPLOCK_PRICE:
            return Objetivo("ziplock", f"O motoboy passa {_hh(o.slot)} e falta zip lock: compre na Loja", "pc",
                            app="loja", itens=("ziplock",))
        if "produto" in why and not any(p.plant and p.plant.alive for p in world.pots):
            return Objetivo("desmarcar", f"Não vai ter os {o.grams} g do {o.buyer}: desmarque no DarkChat", "pc",
                            app="papo", itens=(("pedido", o.id),))
    return None


def _montar(world) -> Objetivo | None:
    """Vaso, terra e semente: deixar o canto do cultivo plantado."""
    inv, pots = world.inv, world.pots
    if not world.stats.get("historia"):
        return None
    if not pots:
        if _pending(world, "vaso"):
            return None                     # chega pelo correio: _esperar avisa a hora
        need = ["vaso"]
        if not (inv.terra or inv.super_solo or _pending(world, "terra", "super_solo")):
            need.append("terra")
        return Objetivo("vaso", "Compre um vaso e terra na Loja do PC (aba Grow)", "pc", app="loja",
                        itens=tuple(need))
    soil_in_hand = inv.terra + inv.super_solo > 0
    for i, p in enumerate(pots):
        if p.plant is None and not p.soil and soil_in_hand:
            return Objetivo("terra", f"Encha o vaso com terra (tecla {SLOT['terra']}) e E", ("vaso", i))
    seed = _seed_tool(inv)
    for i, p in enumerate(pots):
        if p.plant is None and p.soil:
            if seed:
                return Objetivo("plantar", f"Plante: semente na mão (tecla {SLOT[seed]}) e E no vaso", ("vaso", i))
            if inv.prensado > 0:
                return Objetivo("dichavar", f"Sem semente: dichave mais prensado (tecla {SLOT['prensado']} e E)",
                                "eu")
            if not _pending(world, "semente:rapida", "semente:lenta") and inv.money >= GENETICS["rapida"]["preco_semente"]:
                return Objetivo("comprar_semente", "Vaso pronto e sem semente: compre semente na Loja", "pc",
                                app="loja", itens=("semente:rapida",))
    for p in pots:
        if p.plant is None and not p.soil and not soil_in_hand and not _pending(world, "terra", "super_solo") \
                and inv.money >= TERRA_PRICE:
            return Objetivo("comprar_terra", "Vaso vazio: compre terra na Loja (aba Grow)", "pc", app="loja",
                            itens=("terra",))
    return None


def _vender(world) -> Objetivo | None:
    inv = world.inv
    if not inv.harvest:
        return None
    if orders.vitrine_open(world) and not orders.listed(world):
        return Objetivo("vitrine", "Anuncie a colheita na Vitrine do PC: só assim chegam pedidos", "pc",
                        app="vitrine", itens=("produtos",))
    if inv.ziplock <= 0 and not _pending(world, "ziplock") and inv.money >= ZIPLOCK_PRICE:
        return Objetivo("ziplock", "Compre zip lock na Loja: sem saquinho o motoboy não leva", "pc", app="loja",
                        itens=("ziplock",))
    growing = any(p.plant and p.plant.alive for p in world.pots)
    can_plant = any(p.plant is None and p.soil for p in world.pots) and (_seed_tool(inv) or inv.prensado)
    if not growing and not can_plant and inv.money < TERRA_PRICE and not world.market.deliveries \
            and not any(o.status in orders.OPEN for o in world.market.orders):
        return Objetivo("atravessador", "Sem grana pra terra: venda a gaveta pro atravessador (DarkChat, paga 60%)",
                        "pc", app="papo", itens=("atravessador",))
    return None


def _melhorar(world) -> Objetivo | None:
    """Com dinheiro sobrando: o que deixa o próximo ciclo melhor."""
    inv, money = world.inv, world.inv.money
    plants = [p.plant for p in world.pots if p.plant and p.plant.alive]
    if any(_starving(pl) for pl in plants) and inv.fert + inv.fert_premium == 0 \
            and not _pending(world, "adubo", "adubo_premium") and money >= ADUBO_PRICE:
        return Objetivo("adubo_antes", "A terra não segura a planta até colher: compre adubo na Loja", "pc",
                        app="loja", itens=("adubo",))
    if plants and not inv.tesoura and not _pending(world, "tesoura") and money >= TESOURA_PRICE + RESERVA:
        return Objetivo("tesoura", "Compre a tesoura: colher na mão perde gramas e cor", "pc", app="loja",
                        itens=("tesoura",))
    nxt = world.lamp_level + 1
    if nxt in LAMPS and not _pending(world, "lampada") and money >= LAMPS[nxt]["preco"] + RESERVA:
        return Objetivo("lampada", f"Dá pra comprar a {LAMPS[nxt]['nome']}: mais luz, cor melhor (Loja, Grow)", "pc",
                        app="loja", itens=("lampada",))
    if len(world.pots) + len([d for d in world.market.deliveries if d["item"] == "vaso"]) < len(POT_SLOTS) \
            and world.stats.get("colheitas", 0) > 0 and money >= POT_PRICE + TERRA_PRICE + RESERVA:
        return Objetivo("mais_vaso", "Mais um vaso = mais colheita: compre vaso e terra na Loja", "pc", app="loja",
                        itens=("vaso", "terra"))
    return None


def _esperar(world) -> Objetivo:
    """Nada urgente: diz o que está para acontecer."""
    m, inv = world.market, world.inv
    hour = world.clock.hour
    if m.deliveries:
        d = min(m.deliveries, key=lambda d: d["arrive"])
        from game.economy import item_name
        return Objetivo("correio", f"O correio chega às {_hh(d['arrive'])} com {item_name(d['item'])}", espera=True)
    plants = [(i, p.plant) for i, p in enumerate(world.pots) if p.plant and p.plant.alive]
    if plants:
        i, pl = max(plants, key=lambda ip: (ip[1].trichomes() is not None, ip[1].stage != "semente"))
        if pl.trichomes():
            return Objetivo("tricomas", "Florindo: olhe o bud de perto (Q). Colha quando o tricoma ficar leitoso",
                            ("vaso", i), espera=True)
        if pl.stage == "vegetativo" and not world.has_timer:
            return Objetivo("crescendo", "Crescendo. Sem lâmpada ela flore com a luz da janela (12/12)", ("vaso", i),
                            espera=True)
        return Objetivo("crescendo", f"A planta tá em {STAGE_NAMES[pl.stage].lower()}: espere crescer (Q olha de perto)",
                        ("vaso", i), espera=True)
    if inv.harvest:
        if ORDER_HOURS[0] <= hour <= ORDER_HOURS[1]:
            return Objetivo("aguardar_pedido", "Produto anunciado: espere os pedidos no DarkChat", espera=True)
        return Objetivo("noite", f"Madrugada: os pedidos voltam às {ORDER_HOURS[0]:02d}h", espera=True)
    if inv.money < TERRA_PRICE:
        return Objetivo("sem_grana", "Sem dinheiro e sem planta: nada a fazer (o corre travou)", espera=True)
    if not (ENC_HOURS[0] <= hour <= ENC_HOURS[1]):
        return Objetivo("noite", "Madrugada: o bairro tá dormindo", espera=True)
    return Objetivo("livre", "Tudo em ordem. Espere o tempo passar", espera=True)


# ---------------------------------------------------------------- metas do dia
def _plantados(world) -> int:
    return sum(1 for p in world.pots if p.plant and p.plant.alive)


METAS = [
    (1, "tijolinho", "Pegar o tijolinho com o Antonio", lambda w: w.antonio["etapa"] == 3),
    (2, "plantar", "Plantar a primeira semente", lambda w: _plantados(w) > 0 or w.stats["colheitas"] > 0),
    (3, "colheita", "Fazer a primeira colheita", lambda w: w.stats["colheitas"] > 0),
    (4, "venda", "Fazer a primeira venda", lambda w: w.stats["vendas"] > 0),
    (5, "dois_vasos", "Ter 2 vasos plantados ao mesmo tempo", lambda w: _plantados(w) >= 2),
    (6, "lampada", "Instalar uma lâmpada", lambda w: w.lamp_level >= 1),
    (7, "faturar", "Faturar $ 150 em vendas", lambda w: w.stats["faturado"] >= 150),
]


def check_metas(world) -> list[str]:
    """Marca as metas cumpridas agora (em qualquer dia). Devolve os textos das que acabaram de ser cumpridas."""
    feitas = world.stats.setdefault("metas", [])
    novas = []
    for _dia, mid, texto, ok in METAS:
        if mid not in feitas and ok(world):
            feitas.append(mid)
            novas.append(texto)
    return novas


def meta_atual(world) -> tuple[int, str, bool] | None:
    """A meta para mostrar: a primeira não cumprida até hoje; com todas em dia, a de amanhã (cumprida = False).
    Devolve (dia, texto, atrasada)."""
    feitas = world.stats.get("metas", [])
    day = world.clock.day
    for dia, mid, texto, _ok in METAS:
        if mid not in feitas:
            return dia, texto, dia < day
    return None


def metas_feitas(world) -> int:
    return len(world.stats.get("metas", []))
