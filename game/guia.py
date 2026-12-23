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

from game import inventario, moeda, oleo, orders
from game.config import (TIJOLO_PRICE, TERRA_PRICE, ZIPLOCK_PRICE, TESOURA_PRICE, POT_PRICE,
                         LAMPS, LUZ_RAPIDA, POT_SLOTS, GENETICS, ENC_HOURS, HEAT_RISK_FROM, ORDER_HOURS, WAKE_HOUR, SITE_GENES)
from game import casa
from game.economy import LAMPADAS, lampadas_faltando
from game.plant import STAGE_NAMES

def tecla(world, item: str) -> str:
    """Como pegar o item na barra: a tecla do slot em que ele está."""
    from game.ui import TECLAS, barra
    ids = barra(world)
    return f"tecla {TECLAS[ids.index(item)]}" if item in ids else "na mochila" if world.inv.mochila.get(item) else "na despensa"


RESERVA = 30           # o guia só sugere a lâmpada se sobrar isso


@dataclass
class Objetivo:
    id: str
    texto: str
    alvo: object = None            # "pc" | ("vaso", i) | "eu" | "cama" | "mesa" | "janela" | "prensado" | "porta" | None
    espera: bool = False           # nada para fazer agora: só esperar (o bot acelera o tempo)
    app: str | None = None         # no PC: "papo", "loja" ou "vitrine"
    itens: tuple = field(default_factory=tuple)   # no PC: o que destacar (ids da loja, "antonio", ("pedido", id)...)
    titulo: str | None = None      # missão do roteiro (game/roteiro.py): o título do aviso "Missão nova"


def _hh(abs_h: int) -> str:
    return f"{abs_h % 24:02d}h"


def _pending(world, *items: str) -> dict | None:
    """A entrega da loja mais próxima entre esses itens (None se nenhum está a caminho)."""
    ds = [d for d in world.market.deliveries if d["item"] in items]
    return min(ds, key=lambda d: d["arrive"]) if ds else None


def _falta_plantar(world) -> list[str]:
    """Genéticas das encomendas aceitas que nem o estoque nem as plantas crescendo cobrem."""
    out = []
    for gen in dict.fromkeys(o.genetic for o in world.market.orders if o.encomenda and o.status == "aceito"):
        quer = sum(o.grams for o in world.market.orders if o.genetic == gen and o.encomenda and o.status == "aceito")
        tem = sum(h["grams"] for h in world.inv.harvest if h["genetic"] == gen) \
            + sum(GENETICS[gen]["gramas"] for p in world.pots if p.plant and p.plant.alive and p.plant.genetic == gen)
        if tem < quer:
            out.append(gen)
    return out


def _seed_tool(inv, antes: list | tuple = ()) -> str | None:
    """A semente para plantar agora: a de uma encomenda (antes) ou a primeira que tiver."""
    for gen in (*antes, *GENETICS):
        if inv.seeds.get(gen, 0) > 0:
            return f"semente:{gen}"
    return None


# ---------------------------------------------------------------- o objetivo de agora
def atual(world) -> Objetivo:
    """O objetivo de agora. Depois da história, tudo o que falta da Loja vai numa ida só (_sacola)."""
    from game import roteiro
    obj = _agora(world)
    item = inventario.precisa(world, obj)
    if item and inventario.carregado(world, item) <= 0 < inventario.guardado(world, item):
        return Objetivo("despensa", f"Pegue {inventario.nome(item)} na despensa (E)", ("piso", *world.planta.lugar("despensa")), itens=(item,),
                        titulo=obj.titulo)
    if item and inventario.carregado(world, item) <= 0 < inventario.guardado(world, item, "mochila"):
        return Objetivo("mochila", f"Pegue {inventario.nome(item)} na mochila (E na cama)", "cama", itens=(item,), titulo=obj.titulo)
    if world.parado or world.pending_encounter or not (roteiro.livre(world) or roteiro.etapa(world) in roteiro.ABERTAS):
        return obj
    return _sacola(world, obj)


def opcional(world) -> Objetivo | None:
    """Uma coisa curta para fazer enquanto espera (game/momentos.py): nunca é obrigação. None = só esperar mesmo."""
    from game import momentos, roteiro
    if world.parado or world.pending_encounter or not roteiro.has(world, "atrav"):
        return None
    if not atual(world).espera and not (roteiro.livre(world) or roteiro.etapa(world) in roteiro.ABERTAS):
        return None                                       # com a história pedindo algo, uma coisa por vez
    for m in momentos.abertos(world):
        if m.tipo == "chat":
            return Objetivo(f"op_{m.id}", m.convite, "pc", app="papo", itens=(m.quem,))
        if m.tipo == "banco":
            return Objetivo("op_banco", m.convite, "pc", app="banco", itens=("chorar",))
        return Objetivo(f"op_{m.id}", m.convite, "porta")
    from game import gatos, quarto, tarefas
    gato = gatos.convite(world)
    if gato:
        return Objetivo("op_gatos_acha", gato[0], ("piso", *gato[1]))
    tarefa = tarefas.convite(world)
    if tarefa and not quarto.na_mao(world):
        return Objetivo("op_tarefa", *tarefa)
    arruma = quarto.convite(world)
    if arruma and (roteiro.etapa(world) == "crescer1" or quarto.na_mao(world)):       # a 1ª espera é da arrumação
        return Objetivo("op_quarto", arruma[0], ("piso", *arruma[1]))
    if arruma:
        return Objetivo("op_quarto", arruma[0], ("piso", *arruma[1]))
    return None


def _precisa(world) -> list[tuple[str, int]]:
    """O que vai faltar logo, na ordem de compra: [(item da Loja, quantos)]. Conta o estoque e o que está a caminho."""
    from game.config import ZIPLOCK_PACK
    from game.economy import tem_caixa
    inv = world.inv
    vindo = lambda *ids: sum(d["item"] in ids for d in world.market.deliveries)
    logo = [p for p in world.pots if p.plant and p.plant.alive
            and (p.plant.harvestable or p.plant.horas_ate_pronta() <= SACOLA_H)]
    vazios = [p for p in world.pots if p.plant is None]
    terra = sum(not p.soil for p in vazios) + sum(p.soil_cycles <= 1 for p in logo) \
        - inv.terra - inv.super_solo - vindo("terra", "super_solo")
    semente = len(vazios) + len(logo) - sum(inv.seeds.values()) - 2 * min(1, inv.prensado) \
        - sum(d["item"].startswith("semente:") for d in world.market.deliveries)
    flor = sum(GENETICS[p.plant.genetic]["gramas"] for p in world.pots if p.plant and p.plant.alive)
    zips = -(-(inv.loose_grams() + flor - inv.ziplock) // ZIPLOCK_PACK) - vindo("ziplock") - 5 * vindo("ziplock50")
    caixas = max(0, zips) // 5 if tem_caixa(world) else 0
    falta = (("terra", terra), ("semente:rapida", semente), ("ziplock50", caixas), ("ziplock", zips - 5 * caixas))
    return [(i, int(n)) for i, n in falta if n > 0]


SACOLA_H, SACOLA_MAX = 24, 8      # planta que sai dentro destas horas já pede terra e semente; itens por ida


def _sacola(world, obj: Objetivo) -> Objetivo:
    """Uma compra que o guia pediu vira a sacola inteira: o que falta agora e o que vai faltar logo, até onde o
    dinheiro dá. Enquanto a entrega for a mesma (comprou agorinha), continua sugerindo o resto."""
    from game.economy import delivery_hour, shop_items
    na_loja = obj.app == "loja"
    mesma = any(d["arrive"] == delivery_hour(world.abs_hour) for d in world.market.deliveries)
    if not na_loja and not (mesma and obj.espera):
        return obj
    itens = list(obj.itens) if na_loja else []
    preco = {i["id"]: i["preco"] for i in shop_items(world) if i["ok"]}
    sobra = world.inv.money - sum(preco.get(i, 0) for i in itens)
    for item, n in _precisa(world):
        for _ in range(n - itens.count(item)):
            if item in preco and preco[item] <= sobra and len(itens) < SACOLA_MAX:
                itens.append(item)
                sobra -= preco[item]
    if not itens or (na_loja and len(itens) == len(obj.itens)):
        return obj
    nomes = {"terra": "terra", "semente:rapida": "semente Rápida", "ziplock": "zip lock", "ziplock50": "caixa de zip lock", "vaso": "vaso",
             "lampada": "HPS", "lampada_led": "LED", "lampada_quantum": "Quantum Bar", "neem": "neem", "tesoura": "tesoura", "regador": "regador",
             "frasco": "frasco pro óleo"}
    lista = ", ".join(f"{itens.count(i)}x {nomes.get(i, i)}" if itens.count(i) > 1 else nomes.get(i, i)
                      for i in dict.fromkeys(itens))
    return Objetivo(obj.id if na_loja else "sacola", f"Na Loja: {lista}", "pc", app="loja", itens=tuple(itens),
                    titulo=obj.titulo)


def _agora(world) -> Objetivo:
    from game import roteiro
    if world.parado:
        return Objetivo("dormir", "Já são 5 da manhã: o dia só vira quando você dormir (cama)", "cama")
    if world.pending_encounter:                            # primeiro a porta; depois o que chegou por ela
        return Objetivo("porta_bate", "Bateram na porta", espera=True)
    if not roteiro.livre(world) and roteiro.etapa(world) not in roteiro.ABERTAS:   # dias 0-3: o roteiro manda
        obj = roteiro.missao(world)
        if obj is not None:
            return obj
    meta = roteiro.missao(world) if roteiro.etapa(world) in roteiro.ABERTAS else None
    from game import pragas
    from game import despejo
    for regra in (despejo.objetivo, _planta, pragas.objetivo, _pedidos, _divida, oleo.objetivo, _embalar):          # o que não pode esperar vem antes da meta
        obj = regra(world)
        if obj is not None:
            return obj
    if meta is not None and not meta.espera:
        return meta
    for regra in (_montar, _vender, _melhorar):
        obj = regra(world)
        if obj is not None:
            return obj
    return meta if meta is not None else _esperar(world)


def _planta(world) -> Objetivo | None:
    """Cuidar das plantas: o que não pode esperar."""
    inv = world.inv
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and not pl.alive:
            return Objetivo("morta", f"A planta morreu: tire do vaso com a mão ({tecla(world, 'mao')})", ("vaso", i))
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and pl.harvestable:
            if not inv.tesoura:
                if _pending(world, "tesoura"):
                    continue
                return Objetivo("tesoura", "A planta tá pronta: compre a tesoura de poda na Loja", "pc", app="loja",
                                itens=("tesoura",))
            what = "passou do ponto" if pl.stage == "passou" else "tá pronta"
            return Objetivo("colher", f"A planta {what}: tesoura ({tecla(world, 'tesoura')}) e E", ("vaso", i))
    for i, p in enumerate(world.pots):
        pl = p.plant
        if pl and pl.alive and pl.thirsty:
            if not inv.regador:
                return Objetivo("regador", "Sem regador ela não bebe: compre na Loja", "pc", app="loja", itens=("regador",))
            if inv.agua <= 0:
                return Objetivo("encher", "A planta tá com sede: encha o regador na pia (E)", ("piso", *world.planta.lugar("pia")))
            return Objetivo("regar", f"A planta tá com sede: regador ({tecla(world, 'regador')}) e E", ("vaso", i))
    for i, p in enumerate(world.pots):
        if p.plant and p.plant.alive and not p.plant.harvestable and world.no_escuro(p):
            if world.janela_fechada:
                return Objetivo("abrir_janela", "A planta tá no escuro: chegue na janela e abra (F)", "janela")
            if world.lugares_do_vaso(p):
                return Objetivo("mudar_vaso", "A planta tá no escuro: leve o vaso pro claro (R no vaso)", ("vaso", i))
    return None


def _pedidos(world) -> Objetivo | None:
    """Pedidos do DarkChat esperando resposta e os combinados que vão furar."""
    m, inv = world.market, world.inv
    novos = sorted((o for o in m.orders if o.status == "novo"), key=lambda o: o.answer_by)
    if novos:
        o = novos[0]
        que = f" de {GENETICS[o.genetic]['nome']} (encomenda)" if o.encomenda else ""
        quente = ". Muito movimento: marque pra depois" if m.heat >= HEAT_RISK_FROM and not o.encomenda else ""
        if not quente and (len(novos) > 1 or any(orders.juntos(world, h) for _, h in orders.slots(o, world.abs_hour))):
            quente = ". No mesmo horário vai tudo numa viagem só"
        return Objetivo("pedido", f"{o.buyer} quer {o.grams} g{que}: responda no DarkChat até {_hh(o.answer_by)}{quente}",
                        "pc", app="papo", itens=(("pedido", o.id),))
    for o in sorted((o for o in m.orders if o.status == "aceito"), key=lambda o: o.slot or 0):
        why = orders.missing(world, o)
        if not why:
            continue
        if "embalado" in why:
            emb = _embalar(world)
            if emb is not None:
                return emb
        if "produto" in why and not any(p.plant and p.plant.alive for p in world.pots):
            return Objetivo("desmarcar", f"Não vai ter os {o.grams} g do {o.buyer}: desmarque no DarkChat", "pc",
                            app="papo", itens=(("pedido", o.id),))
    return None


def _embalar(world) -> Objetivo | None:
    """Tem flor a granel: embalar (ou comprar zip lock para isso)."""
    from game.embalar import loose_lots
    inv = world.inv
    if not loose_lots(inv):                                 # o que está no varal ainda não se embala
        flor = sum(GENETICS[p.plant.genetic]["gramas"] for p in world.pots
                   if p.plant and p.plant.alive and p.plant.stage in ("floracao", "pronta", "passou"))
        if flor > inv.ziplock and not _pending(world, "ziplock", "ziplock50") and inv.money >= ZIPLOCK_PRICE:
            return Objetivo("ziplock", "A colheita tá chegando: compre zip lock na Loja pra embalar", "pc",
                            app="loja", itens=("ziplock",))
        return None
    if inv.ziplock > 0:
        return Objetivo("embalar", "Embale a colheita na escrivaninha: 1 bud = 1 g = 1 zip lock", "mesa")
    if not _pending(world, "ziplock", "ziplock50") and inv.money >= ZIPLOCK_PRICE:
        return Objetivo("ziplock", "Compre zip lock na Loja: o cliente só compra embalado", "pc", app="loja",
                        itens=("ziplock",))
    return None


def reserva(world) -> float:
    """O dinheiro que segura o corre: terra (e semente, se não tiver) pros vasos vazios e zip lock pro que
    está a granel. Pagar conta ou comprar melhoria com isso trava a produção."""
    inv = world.inv
    vazios = [p for p in world.pots if p.plant is None]
    terra = max(0, sum(1 for p in vazios if not p.soil) - inv.terra - inv.super_solo
                - len([d for d in world.market.deliveries if d["item"] in ("terra", "super_solo")]))
    sementes = sum(inv.seeds.values()) + (2 if inv.prensado else 0)
    semente = max(0, len(vazios) - sementes) * GENETICS["rapida"]["preco_semente"]
    return terra * TERRA_PRICE + semente + _zip_reserva(world)


def _zip_reserva(world) -> float:
    """Zip lock pra embalar o que está a granel e o que vai sair das plantas crescendo."""
    inv = world.inv
    vindo = sum(GENETICS[p.plant.genetic]["gramas"] for p in world.pots if p.plant and p.plant.alive)
    falta = inv.loose_grams() + vindo - inv.ziplock
    if falta <= 0 or _pending(world, "ziplock", "ziplock50"):
        return 0
    return ZIPLOCK_PRICE * -(-falta // 10)


def _divida(world) -> Objetivo | None:
    """A fatura do cartão: pagar o quanto der sem travar o corre (sobe 10% por dia)."""
    from game import divida
    if not divida.ativa(world):
        return None
    valor = world.divida["valor"]
    sobra = world.inv.money - reserva(world)
    paga = round(min(valor, sobra), 2)
    if paga >= valor or paga >= 20:
        txt = "Quite" if paga >= valor else f"Adiante {moeda.grana(paga)} d"
        return Objetivo("pagar", f"{txt}{' ' if paga >= valor else ''}a fatura no Banco: {moeda.grana(valor)} hoje, {moeda.grana(divida.amanha(world))} amanhã",
                        "pc", app="banco", itens=(paga,))
    return None


def por_vaso(world) -> Objetivo:
    """Tem vaso na mão: escolher o lugar dele no claro da janela."""
    return Objetivo("por_vaso", f"Escolha onde o vaso pega sol: vaso na mão ({tecla(world, 'vaso')}) e E no claro",
                    ("piso", *world.lugares_do_vaso()[0]))


def _montar(world) -> Objetivo | None:
    """Vaso, terra e semente: deixar o canto do cultivo plantado."""
    inv, pots = world.inv, world.pots
    if inv.vasos > world.stats.get("vasos_guardados", 0) and world.lugares_do_vaso():
        return por_vaso(world)
    if inv.vasos and not pots:                                  # guardou todos de propósito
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
            return Objetivo("terra", f"Encha o vaso com terra ({tecla(world, inventario.qual_terra(world))}) e E", ("vaso", i))
    enc = _falta_plantar(world)
    seed = _seed_tool(inv, enc)
    for i, p in enumerate(pots):
        if p.plant is None and p.soil:
            falta = next((g for g in enc if g in SITE_GENES and inv.seeds.get(g, 0) == 0), None)
            if falta and _pending(world, f"semente:{falta}"):
                continue                                       # a semente da encomenda tá chegando: segura o vaso
            if falta and inv.money - _zip_reserva(world) >= GENETICS[falta]["preco_semente"]:
                return Objetivo("comprar_genetica", f"Encomenda de {GENETICS[falta]['nome']}: compre a semente na "
                                "Sementeca (PC)", "pc", app="genes", itens=(f"semente:{falta}",))
            if seed:
                return Objetivo("plantar", f"Plante: semente na mão ({tecla(world, seed)}) e E no vaso", ("vaso", i))
            if inv.prensado > 0:
                return Objetivo("dichavar", f"Sem semente: dichave mais prensado ({tecla(world, 'prensado')} e E)",
                                "eu")
            if not _pending(world, "semente:rapida", "semente:lenta") \
                    and inv.money - _zip_reserva(world) >= GENETICS["rapida"]["preco_semente"]:
                return Objetivo("comprar_semente", "Vaso pronto e sem semente: compre semente na Loja", "pc",
                                app="loja", itens=("semente:rapida",))
    for p in pots:
        if p.plant is None and not p.soil and not soil_in_hand and not _pending(world, "terra", "super_solo") \
                and inv.money - _zip_reserva(world) >= TERRA_PRICE:
            return Objetivo("comprar_terra", "Vaso vazio: compre terra na Loja (aba Grow)", "pc", app="loja",
                            itens=("terra",))
    return None


def _vender(world) -> Objetivo | None:
    from game import atravessador, cure
    inv = world.inv
    if not inv.harvest:
        return None
    emb = _embalar(world)
    if emb is not None:
        return emb
    ads = {tuple(a) for a in world.market.anuncios}
    fora = [p for p in orders.products(inv)
            if p.get("emb", 0) >= orders.ORDER_MIN_GRAMS and (p["genetic"], p["tier"]) not in ads]
    if orders.vitrine_open(world) and fora:
        return Objetivo("vitrine", "Anuncie o embalado na Vitrine do PC: só assim chegam pedidos", "pc",
                        app="vitrine", itens=("produtos",))
    growing = any(p.plant and p.plant.alive for p in world.pots)
    can_plant = any(p.plant is None and p.soil for p in world.pots) and (_seed_tool(inv) or inv.prensado)
    if not growing and not can_plant and inv.money < TERRA_PRICE and not world.market.deliveries \
            and not any(o.status in orders.OPEN for o in world.market.orders) and not atravessador.chamou_hoje(world) \
            and not _vem_pedido(world) and not cure.no_varal(inv):
        return Objetivo("atravessador", "Sem grana pra terra: chame o Atravessador no DarkChat (paga um terço)",
                        "pc", app="papo", itens=("atravessador",))
    return None


def _vem_pedido(world) -> bool:
    """Tem embalado anunciado e pedido a caminho (o do Vitin, ou o último chegou há menos de 12 h):
    vender pro atravessador agora queimaria o estoque dos clientes."""
    from game import roteiro
    if world.inv.packed_grams() < orders.ORDER_MIN_GRAMS or not world.market.anuncios:
        return False
    if roteiro.has(world, "demissao") and not roteiro.has(world, "vitin_pedido"):
        return True
    if ORDER_HOURS[0] <= world.clock.hour <= ORDER_HOURS[1] - 3:      # ainda é dia: os pedidos chegam
        return True
    ultimo = max((o.created for o in world.market.orders), default=None)
    return ultimo is not None and world.abs_hour - ultimo < 12


def _melhorar(world) -> Objetivo | None:
    """Com dinheiro sobrando: o que deixa o próximo ciclo melhor."""
    if casa.pode_mudar(world):
        return Objetivo("mudar", "A chave é sua: vá até a porta e mude para o apê novo (E)", "porta")
    inv, money = world.inv, world.inv.money - reserva(world)
    plants = [p.plant for p in world.pots if p.plant and p.plant.alive]
    if plants and not inv.tesoura and not _pending(world, "tesoura") and money >= TESOURA_PRICE:
        return Objetivo("tesoura", "Compre a tesoura de poda: sem ela não colhe", "pc", app="loja",
                        itens=("tesoura",))
    from game import despejo
    if despejo.passo(world):                                # casa nova: um degrau por vez, sem gastar com outra coisa
        return despejo.compra(world, money)
    for item, nivel in LAMPADAS.items():                    # uma por vaso: primeiro HPS em todos, depois LED em todos
        if lampadas_faltando(world, item) > 0 and len(world.pots) >= 3 and (nivel == 1 or len(world.pots) >= len(POT_SLOTS)) \
                and (nivel < 3 or (casa.aberta(world) and world.luz_garantida >= 2)) \
                and money >= LAMPS[nivel]["preco"] + RESERVA:
            return Objetivo("lampada", f"Dá pra pôr {LAMPS[nivel]['nome']} em mais um vaso: mais estrela (Loja, Grow)",
                            "pc", app="loja", itens=(item,))
    if len(world.pots) + world.inv.vasos + len([d for d in world.market.deliveries if d["item"] == "vaso"]) < casa.max_vasos(world) \
            and world.stats.get("colheitas", 0) > 0 and money >= POT_PRICE + TERRA_PRICE \
            and (len(world.pots) < 3 or world.lamp_level >= 1):      # com 3 vasos, junta pra HPS antes do 4º
        return Objetivo("mais_vaso", "Mais um vaso = mais colheita: compre vaso e terra na Loja", "pc", app="loja",
                        itens=("vaso", "terra"))
    return None


def previsao(world) -> tuple[int, int] | None:
    """(vaso, noites de sono que faltam) da próxima planta a ficar pronta; None se nenhuma está crescendo."""
    cres = [(i, max(1, p.plant.noites_faltam() - (1 if p.lamp in LUZ_RAPIDA else 0))) for i, p in enumerate(world.pots)
            if p.plant and p.plant.alive and not p.plant.harvestable]
    return min(cres, key=lambda ih: ih[1]) if cres else None


def quando(world) -> str:
    """" · pronta depois de dormir" para juntar no texto de espera (vazio se não tem planta crescendo)."""
    pv = previsao(world)
    if pv is None:
        return ""
    return " · pronta depois de dormir" if pv[1] == 1 else f" · pronta em {pv[1]} noites"


def _aviso_colheita(world) -> Objetivo | None:
    """Já pode dormir e ela amanhece pronta: dormir vira o plano."""
    from game import roteiro
    pv = previsao(world)
    if pv is None or pv[1] > 1 or any(p.plant and p.plant.harvestable for p in world.pots) or not roteiro.pode_dormir(world)[0]:
        return None
    return Objetivo("durma_colher", "A planta tá quase: durma, e ela amanhece no ponto", "cama")


FASE = {"semente": "A semente tá na terra", "muda": "A muda tá pegando força", "vegetativo": "A planta tá crescendo",
        "pre_floracao": "A planta tá entrando em flor", "floracao": "A planta tá em flor"}


def _esperar(world) -> Objetivo:
    """Nada urgente: diz o que está para acontecer."""
    m, inv = world.market, world.inv
    hour = world.clock.hour
    aviso = _aviso_colheita(world)
    if aviso is not None:
        return aviso
    if world.atrav["chega"] is not None:
        return Objetivo("atrav_vem", f"O Atravessador tá vindo: chega às {_hh(world.atrav['chega'])}", espera=True)
    if m.deliveries:
        d = min(m.deliveries, key=lambda d: d["arrive"])
        from game.economy import item_name
        return Objetivo("correio", f"O correio chega às {_hh(d['arrive'])} com {item_name(d['item'])}", espera=True)
    plants = [(i, p.plant) for i, p in enumerate(world.pots) if p.plant and p.plant.alive]
    if plants:
        i, pl = max(plants, key=lambda ip: (ip[1].trichomes() is not None, ip[1].stage != "semente"))
        if pl.trichomes():
            return Objetivo("tricomas", "Florindo: olhe o bud de perto (Q). Leitoso é quase; âmbar é a hora",
                            ("vaso", i), espera=True)
        return Objetivo("crescendo", f"{FASE.get(pl.stage, STAGE_NAMES[pl.stage])}{quando(world)} (Q olha de perto)",
                        ("vaso", i), espera=True)
    corrida = [o.eta for o in m.orders if o.status == "a_caminho" and o.eta is not None]
    if corrida and not inv.packed_grams():
        return Objetivo("corrida", f"O Antonio saiu com a entrega: o dinheiro chega às {_hh(min(corrida))}", espera=True)
    from game import cure, roteiro
    varal = cure.falta(inv)
    if varal and not inv.packed_grams():
        if varal[0] <= 12 and roteiro.pode_dormir(world)[0]:
            return Objetivo("durma_varal", f"A flor tá no varal: durma, e ela amanhece ★{varal[1]}", "cama")
        return Objetivo("varal", f"A flor tá no varal: fica ★{varal[1]} em {varal[0]} h", espera=True)
    if inv.harvest:
        if ORDER_HOURS[0] <= hour <= ORDER_HOURS[1]:
            return Objetivo("aguardar_pedido", "Produto anunciado: espere os pedidos no DarkChat", espera=True)
        cedo = 5 <= hour < ORDER_HOURS[0]
        return Objetivo("noite", f"{'Ainda é cedo: os pedidos começam' if cedo else 'De noite ninguém pede: os pedidos voltam'} "
                        f"às {ORDER_HOURS[0]:02d}h", espera=True)
    if inv.money < TERRA_PRICE:
        return Objetivo("sem_grana", "Sem grana pra terra e semente: espere uma chance", espera=True)
    if not (ENC_HOURS[0] <= hour <= ENC_HOURS[1]):
        return Objetivo("noite", "O bairro tá dormindo", espera=True)
    return Objetivo("livre", "Tudo em ordem. Espere o tempo passar", espera=True)


# ---------------------------------------------------------------- metas do dia
def _plantados(world) -> int:
    return sum(1 for p in world.pots if p.plant and p.plant.alive)


METAS = [
    (0, "tijolinho", "Pegar o tijolinho com o Antonio", lambda w: w.antonio["etapa"] == 3),
    (1, "plantar", "Plantar a primeira semente", lambda w: _plantados(w) > 0 or w.stats["colheitas"] > 0),
    (2, "colher", "Fazer a primeira colheita", lambda w: w.stats.get("colheitas", 0) > 0),
    (3, "dois_vasos", "Ter 2 vasos", lambda w: len(w.pots) >= 2),
    (4, "vendas", "Fazer 3 vendas para clientes", lambda w: w.stats["vendas"] >= 3),
    (5, "quitar", "Quitar o cartão", lambda w: w.divida["paga"]),
    (6, "faturar", "Faturar $ 1.500 em vendas", lambda w: w.stats["faturado"] >= 1500),
    (7, "tres_vasos", "Ter 3 vasos", lambda w: len(w.pots) >= 3),
    (7, "hps", "Comprar a lâmpada HPS (flor ★3)", lambda w: w.lamp_level >= 1),
]


def check_metas(world) -> list[str]:
    """Marca as metas cumpridas agora (em qualquer dia). Devolve os textos das que acabaram de ser cumpridas."""
    feitas = world.stats.setdefault("metas", [])
    if "embalar" in feitas:                                  # save antigo: a meta do dia 2 mudou
        feitas[feitas.index("embalar")] = "colher"
    novas = []
    from game import despejo
    escada = despejo.check(world)
    for _dia, mid, texto, ok in METAS:
        if mid not in feitas and ok(world):
            feitas.append(mid)
            novas.append(texto)
    if len(feitas) >= len(METAS):                            # a semana acabou bem: agora é o jogo livre
        from game import patrimonio
        novas += patrimonio.check(world)
    return escada + [t for t in novas if not (escada and t in despejo.REPETE)]      # não comemora duas vezes


def meta_atual(world) -> tuple[int | None, str, bool] | None:
    """A meta para mostrar: a primeira não cumprida até hoje; com todas em dia, a de amanhã (cumprida = False).
    Devolve (dia, texto, atrasada); dia None = meta do jogo livre (game/patrimonio.py)."""
    from game import despejo
    passo = despejo.meta(world)
    if passo:                                                # casa nova: varal, HPS e segundo vaso (Ronan, 22/12)
        return None, passo, False
    feitas = world.stats.get("metas", [])
    day = world.clock.dia
    for dia, mid, texto, _ok in METAS:
        if mid not in feitas:
            return dia, texto, dia < day
    from game import patrimonio
    prox = patrimonio.proxima(world)
    return (None, prox, False) if prox else None


def metas_feitas(world) -> int:
    feitas = world.stats.get("metas", [])                    # save antigo pode ter meta que já saiu
    return sum(1 for _d, mid, _t, _ok in METAS if mid in feitas)
