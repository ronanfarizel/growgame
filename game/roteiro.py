"""Roteiro dos primeiros dias (dia 0 sexta até a demissão no dia 3): uma etapa por vez, cada uma com a sua missão.

Python puro (sem pygame). Estado em world.roteiro:
- etapa: a etapa de agora (ETAPAS, em ordem; "livre" = acabou o roteiro, o guia de regras assume);
- flags: o que já aconteceu (conversas, cenas vistas, inspeções...);
- cenas: cenas que a tela de jogo tem que mostrar (cartões da história, carta do banco...). A cena mostra e chama
  cena_vista(), que também faz o pulo de tempo da cena;
- falas: pensamentos do Ronnie para mostrar (balão), na ordem;
- nova: a missão nova que ainda não apareceu no aviso "Missão nova".

check(world) avança as etapas: a tela de jogo chama a cada quadro e o mundo a cada hora. O bot (tools/bot_7dias.py)
joga isso pelas mesmas funções.
"""
from __future__ import annotations

from game import contatos, divida
from game.config import ATRAVESSADOR, LAMPS, TIJOLO_PRICE, MOTOBOY_FEE
from game.economy import gram_price

FALA_VIDEO = "É isso. Vou plantar."

# Cartões e cenas (a tela de jogo desenha; aqui só os textos)
CENAS = {
    "intro": [
        ("atacadao", "Sexta-feira, 18h. Fim de expediente no atacadão."),
        ("onibus", "3 horas de ônibus vermelhão todo dia não é fácil..."),
        ("onibus_olhos", "...nessas horas eu sinto saudade do metrô da minha antiga cidade."),
        ("elevador", "Enfim, em casa."),
    ],
    "ideia": [                                     # depois dos vídeos de cultivo
        ("sementes", "Essas sementinhas do prensado, jogadas aqui..."),
        ("sementes_ideia", FALA_VIDEO),
    ],
    "demissao": [
        ("cama_desarrumada", "Segunda-feira, 4h50. O despertador não tem pena de ninguém."),
        ("onibus", "Uma hora e meia de pé no vermelhão. Domingo já parece que foi mês passado."),
        ("atacadao", "Mais uma semana de palete, fila e crachá. Pelo menos em casa tem planta crescendo."),
        ("demissao_gerente", "7h. Mal bati o ponto e o gerente me chamou na salinha."),
        ("demissao_envelope", "\"Ronnie, a empresa tá cortando gente. Infelizmente você tá na lista.\""),
        ("demissao_abatido", "Demitido. Sem aviso, sem nada."),
        ("elevador", "Voltei pra casa no meio da tarde. Sem salário. Agora eu vou precisar cair firme nisso."),
    ],
    "carta": [
        ("carta_banco", "Uma carta do banco por baixo da porta."),
        ("carta_banco", "\"Prezado cliente, a fatura do seu cartão fechou em $ {valor}. Em atraso, ela sobe 10% ao dia.\""),
        ("contas", "As compras no cartão... Melhor pagar logo no app do Banco, no PC."),
    ],
}
PULO = {"demissao": (13, 0), "local": None}       # cena -> hora em que o relógio para depois dela

FALAS_MESA = ["Deixa eu ver se sobrou alguma coisa...", "Nada. Nem uma pontinha."]
FALAS_CORRE = ["Semana inteira carregando caixa, e na sexta não tem nada pra fumar.",
               "Odeio fazer corre nessa cidade.",
               "Vou chamar o Vitin, lá do atacadão. Ele deve conhecer alguém."]
FALA_TIJOLINHO = "Agora sim! Sexta, finalmente relaxar."

INSPECAO = {
    "janela": ["Aaah, que dia lindo...", "...acho que vai chover mais tarde."],
    "prensado": ["Não aguento mais fumar isso."],
    "cama": ["Pra que vou arrumar a cama? Vou desarrumar de novo de noite...",
             "...e amanhã começa tudo de novo."],
}
# Fumou o tijolinho todo antes do dia 2: o que sobra é o saco vazio na escrivaninha (a missão não trava)
INSPECAO_VAZIO = ["O saco do tijolinho, vazio.", "Melhor assim. Não aguento mais fumar isso."]
COMO_INSPECIONAR = {"janela": "chegue na janela e aperte Q", "cama": "chegue na cama e aperte Q",
                    "prensado": "prensado na mão (tecla 4) e Q", "prensado_vazio": "saco do prensado: Q na escrivaninha"}
INSPECAO_MIN = 80                                  # cada inspeção avança o relógio (dia 2, esperando a entrega)

FALA_TESOURA = "Amanhã ela tá no ponto. Cara, vou ter que comprar uma tesoura pra colher. Que se foda, vai no crédito."
DICA_VENDA = ("Cliente x Atravessador",
              f"Cliente do DarkChat paga $ {gram_price(None, 2):.0f} na grama ★2, mas você ainda não tem clientela. "
              f"O Atravessador Sinistro paga $ {gram_price(None, 2) * ATRAVESSADOR:.0f} e leva tudo hoje.")


# ---------------------------------------------------------------- etapas
def _dia(w) -> int:
    return w.clock.dia


def _tem_planta(w, gen: str | None = None) -> bool:
    return any(p.plant and (gen is None or p.plant.genetic == gen) for p in w.pots)


def _pronta(w) -> bool:
    return any(p.plant and p.plant.harvestable for p in w.pots)


def _quase(w) -> bool:
    """Já é noite e ela está na reta final (ou a noite passou do limite): só falta dormir."""
    from game.config import SLEEP_FROM, FIM_DO_DIA
    h = w.clock.hour
    tarde = h >= 22 or h <= FIM_DO_DIA
    return _pronta(w) or any(p.plant and p.plant.alive and (tarde or h >= SLEEP_FROM and p.plant.trichomes() == "leitoso")
                             for p in w.pots)


def _vindo(w, item: str) -> bool:
    return any(d["item"] == item for d in w.market.deliveries)


COMPRAS2 = ("terra", "semente:rapida", "ziplock")


def reserva(w, precos: dict[str, int]) -> tuple[int, str, tuple[str, ...]]:
    """Dinheiro que a Loja segura para a missão não travar: (valor, para quê, ids que a missão compra).
    Sem isso, quem gasta os $ 70 antes do Antonio ou os $ 100 do dia 2 em outra coisa fica sem saída."""
    e = w.roteiro["etapa"]
    if e in IDS and IDS.index(e) < IDS.index("fumar"):
        return TIJOLO_PRICE, "o tijolinho do Antonio", ()
    if e == "comprar2":
        falta = tuple(i for i in COMPRAS2 if not _comprou(w, i))
        return sum(precos.get(i, 0) for i in falta), "terra, semente rápida e zip lock", falta
    return 0, "", ()


COMPRAS0 = ("vaso", "terra", "regador")          # o que ele põe no cartão no dia 0


def _comprou(w, item: str) -> bool:
    inv = w.inv
    have = {"terra": inv.terra > 0 or any(p.soil for p in w.pots if not p.plant),
            "semente:rapida": inv.seeds.get("rapida", 0) > 0 or _tem_planta(w, "rapida"),
            "ziplock": inv.ziplock > 0 or inv.packed_grams() > 0,
            "tesoura": inv.tesoura, "regador": inv.regador, "vaso": len(w.pots) + inv.vasos > 0}.get(item, False)
    return have or _vindo(w, item)


# id, título da missão, sub-linha, condição para passar
ETAPAS = [
    ("intro", "", "", lambda w: has(w, "intro")),
    ("chegada", "", "", lambda w: has(w, "chegada")),         # entra, joga a mochila, mesa vazia (game/chegada.py)
    ("pc_vitin", "Hoje é sexta", "Ligue o PC e chame o Vitin no DarkChat", lambda w: has(w, "vitin")),
    ("pc_antonio", "Hoje é sexta", "Chame o Antonio no DarkChat", lambda w: has(w, "local")),
    ("marta", "", "", lambda w: has(w, "marta0")),            # batem na porta: ele acha que já é o Antonio
    ("espera_antonio", "Hoje é sexta", "Espere o Antonio bater na porta", lambda w: w.antonio["etapa"] == 3),
    ("fumar", "Enfim sexta... Aproveite o momento", "Fume sua erva", lambda w: has(w, "janela0")),
    ("videos", "Enfim sexta... Aproveite o momento", "Vá se distrair no PC: veja uns vídeos",
     lambda w: has(w, "videos")),
    ("cartao0", "Vou plantar!", "Compre vaso, terra e regador no cartão (Loja)",
     lambda w: all(_comprou(w, i) for i in COMPRAS0)),
    ("dormir0", "Vou plantar!", "Vá dormir (cama)", lambda w: _dia(w) >= 1),
    ("entrega1", "Sábado", "Espere a entrega da Loja", lambda w: has(w, "antonio_d1")),
    ("atrav_intro", "Contato novo", "Fale com o Atravessador Sinistro no DarkChat", lambda w: has(w, "atrav")),
    ("plantar1", "Hora de plantar", "Encha o vaso de terra e plante a semente do prensado",
     lambda w: _tem_planta(w)),
    ("crescer1", "Hora de plantar", "Cuide da planta: amanhã ela amanhece no ponto", _quase),
    ("tesoura1", "Sem tesoura não colhe", "Compre a tesoura de poda no cartão (Loja)",
     lambda w: _comprou(w, "tesoura")),
    ("dormir1", "Sem tesoura não colhe", "Vá dormir (cama)", lambda w: _dia(w) >= 2),
    ("entrega2", "Domingo", "Espere a entrega da tesoura", lambda w: has(w, "antonio_d2")),
    ("colher2", "Primeira colheita", "Colha com a tesoura de poda", lambda w: w.stats.get("colheitas", 0) >= 1),
    ("vender2", "Primeira grana", "Chame o Atravessador Sinistro e venda a colheita",
     lambda w: w.stats.get("atrav_vendas", 0) >= 1),
    ("comprar2", "De novo, agora com semente boa", "Compre terra, semente rápida e zip lock (Loja)",
     lambda w: all(_comprou(w, i) for i in COMPRAS2)),
    ("inspecionar", "Enquanto a entrega não chega", "Inspecione sua casa: janela, prensado e cama",
     lambda w: all(has(w, f"insp_{k}") for k in INSPECAO)),
    ("plantar2", "De novo, agora com semente boa", "Plante a semente rápida", 
     lambda w: _tem_planta(w) or w.stats.get("colheitas", 0) >= 2),   # plantou outra semente: a história segue
    ("crescer2", "De novo, agora com semente boa", "Cuide da planta: amanhã ela amanhece no ponto",
     lambda w: _quase(w) or w.stats.get("colheitas", 0) >= 2),
    ("dormir2", "Amanhã é segunda", "Vá dormir (cama)", lambda w: _dia(w) >= 3),
    ("demissao", "", "", lambda w: has(w, "demissao")),
    ("colher3", "Segunda colheita", "Colha com a tesoura de poda", lambda w: w.stats.get("colheitas", 0) >= 2),
    ("embalar2", "Embalar", "Embale a colheita na escrivaninha: 1 bud = 1 g = 1 zip lock",
     lambda w: w.inv.loose_grams() < 1 or w.inv.ziplock <= 0),
    ("vaso2", "Agora o grow paga as contas", "Compre o segundo vaso pra aumentar a produção (Loja)",
     lambda w: len(w.pots) + w.inv.vasos + sum(1 for d in w.market.deliveries if d["item"] == "vaso") >= 2),
    ("livre", "", "", lambda w: False),
]
IDS = [e[0] for e in ETAPAS]
EXPLICA = {   # o cartão "Missão nova": como se faz, em uma ou duas frases (Ronan, 22/12)
    "pc_vitin": "O PC fica na mesa. Chegue perto e aperte E, abra o DarkChat e fale com o Vitin.",
    "pc_antonio": "O Vitin passou o contato dele. No DarkChat, abra a conversa do Antonio e mande a localização.",
    "espera_antonio": "Ele traz o tijolinho por $ 70. Batida na porta é com ele.",
    "fumar": "Escolha o prensado na barra de baixo e aperte E pra dichavar e fumar.",
    "videos": "Ligue o PC e abra o TuboVídeos. Tem um recomendado no topo da lista.",
    "cartao0": "Na Loja do PC, compre os três. Vai tudo no cartão: a conta chega depois.",
    "dormir0": "Vá até a cama e aperte E. A encomenda chega amanhã cedo.",
    "entrega1": "O Antonio também entrega as compras da Loja. Ele bate na porta às 8h.",
    "atrav_intro": "Ele compra a colheita de uma vez, mas paga só um terço. Atende uma vez por dia.",
    "plantar1": "Ponha o vaso no sol da janela. Terra na mão e E no vaso; depois a semente e E de novo.",
    "crescer1": "Regue quando ela pedir água. O regador enche na pia. Ela só fica pronta depois que você dormir.",
    "tesoura1": "A tesoura fica na Loja do PC. Dá pra pôr no cartão.",
    "dormir1": "A tesoura chega amanhã cedo. Vá até a cama e aperte E.",
    "entrega2": "O Antonio bate na porta às 8h com a tesoura.",
    "colher2": "Tesoura na mão e E na planta. Q mostra os tricomas de perto.",
    "vender2": "No DarkChat, chame o Atravessador. Ele vem buscar e paga na hora.",
    "comprar2": "Semente comprada vai em zip lock: 1 bud, 1 g, 1 saquinho. Está tudo na Loja.",
    "inspecionar": "Chegue perto de cada um e aperte Q: a janela, o prensado e a cama.",
    "plantar2": "Terra no vaso, depois a semente rápida. Do mesmo jeito que a primeira.",
    "crescer2": "Regue quando ela pedir água. Amanhã ela amanhece pronta.",
    "dormir2": "Amanhã tem trabalho. Vá até a cama e aperte E.",
    "colher3": "Tesoura na mão e E na planta.",
    "embalar2": "Na escrivaninha, aperte E pra embalar. Só flor embalada vai pro cliente.",
    "vaso2": "Dois vasos, o dobro de flor. O vaso está na aba Grow da Loja, e ele precisa de terra também.",
}
ABERTAS = ("vaso2",)        # missão aberta: pedidos, planta e embalar vêm antes (o guia de regras decide como)
_BY_ID = {e[0]: e for e in ETAPAS}


def new_state() -> dict:
    return {"etapa": "intro", "flags": [], "cenas": ["intro"], "falas": [], "nova": None}


def done_state() -> dict:
    """Save antigo (antes do roteiro): já começa livre."""
    return {"etapa": "livre", "flags": ["intro", "chegada", "marta0"], "cenas": [], "falas": [], "nova": None}


def etapa(world) -> str:
    return world.roteiro["etapa"]


def livre(world) -> bool:
    return world.roteiro["etapa"] == "livre"


def has(world, f: str) -> bool:
    return f in world.roteiro["flags"]


def flag(world, f: str) -> None:
    r = world.roteiro
    if f not in r["flags"]:
        r["flags"].append(f)
        _on_flag(world, f)
    check(world)


def fala(world, *textos: str) -> None:
    world.roteiro["falas"].extend(textos)


def _on_flag(world, f: str) -> None:
    from game import antonio
    if f == "local":
        antonio.vindo(world)
    elif f == "antonio_d1":
        contatos.show(world, "atravessador")
        world.events.append("Atravessador Sinistro foi adicionado no seu DarkChat.")
    elif f == "videos":
        world.roteiro["cenas"].append("ideia")


def _enter(world, eid: str) -> None:
    """Começou a etapa eid: o que acontece na hora."""
    r = world.roteiro
    r["etapa"] = eid
    titulo = _BY_ID[eid][1]
    r["nova"] = eid if titulo else None
    if eid == "marta":
        world.pending_encounter = world.pending_encounter or "marta0"
    elif eid == "pc_vitin":
        contatos.show(world, "vitin")
    elif eid == "pc_antonio":
        contatos.show(world, "antonio")
    elif eid == "fumar":
        fala(world, FALA_TIJOLINHO)
    elif eid == "cartao0":
        divida.open_card(world, *COMPRAS0)
    elif eid == "tesoura1":
        divida.open_card(world, "tesoura")
        fala(world, FALA_TESOURA)
    elif eid == "vender2":
        world.stats.setdefault("dicas", []).append(list(DICA_VENDA))
    elif eid == "dormir2":                             # a noite de domingo: respira antes da segunda
        fala(world, "Ela tá quase. Mais uma noite e amanhece no ponto.")
        fala(world, "Amanhã é segunda. O despertador toca às 4h50. Melhor dormir.")
    elif eid == "demissao":
        r["cenas"].append("demissao")
    elif eid == "vaso2":
        fala(world, "Tudo embaladinho. Olhando assim, até parece um negócio de verdade.")
        world.events.append("App novo no PC: Vitrine. Anuncie o que embalou e o DarkChat começa a pedir.")
    elif eid == "livre":
        world.stats["roteiro_fim"] = world.clock.dia


def check(world) -> None:
    """Passa as etapas cumpridas (pode passar várias de uma vez) e solta os cartões do tutorial do cultivo."""
    r = world.roteiro
    _tutorial(world)
    if r["etapa"] == "marta" and not has(world, "local"):      # save da ordem antiga (a Dona Marta vinha antes)
        _enter(world, "pc_vitin")
    if r["etapa"] in ("colher3", "embalar2") and not has(world, "demissao"):     # save de quando se colhia no domingo
        _enter(world, "dormir2" if _dia(world) < 3 else "demissao")
    for _ in range(len(ETAPAS)):
        eid = r["etapa"]
        if eid == "livre" or not _BY_ID[eid][3](world):
            return
        _enter(world, IDS[IDS.index(eid) + 1])


# ---------------------------------------------------------------- cenas, pensamentos, pulos de tempo
def cena_atual(world) -> str | None:
    c = world.roteiro["cenas"]
    return c[0] if c else None


def cartoes(world, cid: str) -> list[tuple[str | None, str]]:
    if cid == "carta":
        val = f"{world.divida['valor']:.0f}"
        return [(img, txt.replace("{valor}", val)) for img, txt in CENAS["carta"]]
    return CENAS[cid]


def cena_vista(world, cid: str) -> None:
    """A tela mostrou a cena: marca, tira da fila e faz o pulo de tempo dela."""
    r = world.roteiro
    if cid in r["cenas"]:
        r["cenas"].remove(cid)
    if cid == "demissao":
        h, m = PULO["demissao"]
        skip_to(world, world.clock.day * 24 + h, m)
        from game.config import RESCISAO
        world.inv.money += RESCISAO
        world.stats["rescisao"] = RESCISAO
        fala(world, f"Pelo menos caiu a rescisão: $ {RESCISAO}. Dá certinho pro segundo vaso com terra.")
    flag(world, cid)


def skip_to(world, abs_hour: int, minute: int = 0) -> None:
    """Pula o relógio até abs_hour:minute rodando todas as horas no caminho."""
    from game.config import GAME_MINUTES_PER_SECOND
    target = abs_hour * 60 + minute
    now = world.abs_hour * 60 + world.clock.minutes % 60
    if target > now:
        world.update((target - now + 0.001) / GAME_MINUTES_PER_SECOND, 1)      # folga: não parar em 06:59


def skip_minutes(world, minutes: int) -> None:
    from game.config import GAME_MINUTES_PER_SECOND
    world.update(minutes / GAME_MINUTES_PER_SECOND, 1)


def pode_dormir(world) -> tuple[bool, str]:
    from game import casa
    from game.config import FIM_DO_DIA, SLEEP_FROM
    h = world.clock.hour
    if world.parado or etapa(world).startswith("dormir"):     # às 5h o tempo parou: dormir sempre pode
        return True, ""
    if not livre(world) and etapa(world) not in ABERTAS:
        return False, "Ainda tem coisa pra fazer hoje."
    if any(o.status == "novo" for o in world.market.orders):
        return False, "Responda os pedidos do DarkChat antes de dormir."
    cedo = casa.DORME_CEDO if casa.tem(world, "cama") else SLEEP_FROM
    if h >= cedo or h <= FIM_DO_DIA:
        return True, ""
    return False, f"Ainda é cedo pra dormir (a partir das {cedo}h)."


def dormir(world) -> str:
    """Dorme até as 7h do dia seguinte (de madrugada, até as 7h de hoje). Roda todas as horas no caminho.
    Nos dias 1 e 2 ele acorda às 8h, com o Antonio batendo na porta."""
    from game.config import FIM_DO_DIA
    ok, why = pode_dormir(world)
    if not ok:
        return why
    day = world.clock.day + (1 if world.clock.hour > FIM_DO_DIA else 0)
    da_historia = etapa(world) in ("dormir1", "dormir2")      # nas noites da história ela sempre amanhece pronta
    contam = [p for p in world.pots if p.plant and p.plant.alive
              and (da_historia or not (p.plant.thirsty or world.no_escuro(p)))]
    world.dormindo = True                 # celular no silencioso: não chega pedido novo enquanto ele dorme
    try:
        skip_to(world, day * 24 + (8 if etapa(world) in ("dormir0", "dormir1") else 7))
    finally:
        world.dormindo = False
    for p in contam:
        if p.plant:
            p.plant.noite(p.lamp)
    world.stats["dormiu"] = world.stats.get("dormiu", 0) + 1
    check(world)
    return "Dormiu. Bom dia!"


def pode_inspecionar(world, alvo: str) -> bool:
    return etapa(world) == "inspecionar" and not has(world, f"insp_{alvo}")


def inspecionar(world, alvo: str) -> list[str]:
    """Inspeciona a janela, o prensado ou a cama (dia 2). Devolve as falas; o relógio anda INSPECAO_MIN."""
    falas = INSPECAO_VAZIO if alvo == "prensado" and world.inv.prensado <= 0 else INSPECAO[alvo]
    if pode_inspecionar(world, alvo):
        skip_minutes(world, INSPECAO_MIN)
        flag(world, f"insp_{alvo}")
    return falas


# ---------------------------------------------------------------- DarkChat: o que o Ronnie pode mandar
def _opt(key: str, label: str, ok: bool = True, why: str = "", curto: str = "") -> dict:
    """label é a mensagem que vai para a conversa; curto é o resumo que cabe no botão."""
    return {"key": key, "label": label, "ok": ok, "why": why, "curto": curto or label}


def opcoes(world, cid: str) -> list[dict]:
    from game import atravessador
    e = etapa(world)
    if cid == "vitin" and e == "pc_vitin":
        return [_opt("prensado", "Fala Vitin! Já chegou em casa? Tô sem nada aqui. Conhece alguém que arruma um prensado?",
                     curto="Pedir um contato")]
    if cid == "antonio":
        a = world.antonio
        from game import despejo
        if despejo.pode_pedir_moral(world) and not despejo.feito(world):
            return [_opt("moral", "Antonio, gastei tudo. Não sobrou nem pra terra, mano.", curto="Pedir uma moral")]
        if despejo.pode_pedir_moral(world):
            return [_opt("moral", "Antonio, o síndico veio com a polícia. Levaram tudo. Tô zerado, mano.", curto="Contar do despejo")]
        if e == "pc_antonio" and not has(world, "tijolo"):
            return [_opt("tijolo", "Opa Antonio, beleza? Aqui é o Ronnie, trampo com o Vitin no atacadão", curto="Se apresentar")]
        if e == "pc_antonio" and not has(world, "quero"):
            return [_opt("quero", "Quero sim! Consegue trazer aqui em casa?", curto="Quero, traz aqui?")]
        if e == "pc_antonio":
            return [_opt("local", "Mandar localização")]
        if a["etapa"] == 0 and has(world, "local"):
            ok = world.inv.money >= TIJOLO_PRICE
            return [_opt("de_novo", "Antonio, agora tenho a grana. Ainda tem o tijolinho?", ok,
                         "" if ok else "falta grana", curto="Pedir o tijolinho")]
        return []
    if cid == "atravessador":
        if e == "atrav_intro":
            return [_opt("oi", "Salve. O Antonio passou teu contato.", curto="Se apresentar")]
        if has(world, "atrav"):
            vazio = not world.inv.harvest
            veio = atravessador.chamou_hoje(world)
            return [_opt("chamar", "Tenho mercadoria aqui. Cola?", not vazio and not veio,
                         "gaveta vazia" if vazio else "ele já veio hoje" if veio else "", curto="Chamar pra comprar")]
    return []


def enviar(world, cid: str, key: str) -> str:
    from game import antonio, atravessador
    opts = {o["key"]: o for o in opcoes(world, cid)}
    o = opts.get(key)
    if o is None or not o["ok"]:
        return o["why"] if o else "Nada pra mandar agora."
    if cid == "vitin":
        contatos.eu(world, cid, o["label"])
        contatos.ele(world, cid, "Fala, Ronnie! Cheguei agora, tô moído também kkk",
                     "Puts, fazer corre nessa cidade é osso mesmo.",
                     "Chama o Antonio, motoboy aqui da região. Gente fina, sempre tem.",
                     ["show", "antonio"],
                     "Te passei o contato. Fala que tu trampa comigo no atacadão.",
                     ["fim", "vitin"])
        return "Mensagem enviada pro Vitin."
    if cid == "antonio":
        contatos.eu(world, cid, o["label"] if key != "local" else "[localização enviada]")
        if key == "moral":
            from game import despejo
            despejo.pedir_moral(world)
            return "Mensagem enviada pro Antonio."
        if key == "tijolo":
            contatos.ele(world, cid, "Opa, e aí piá! Beleza, e tu?",
                         "O Vitin comentou que tu ia chamar. Tá atrás de um prensadinho, né?",
                         f"Tenho um tijolinho aqui comigo, sai por *$ {TIJOLO_PRICE}*. Quer?",
                         ["fim", "tijolo"])
            return "Mensagem enviada pro Antonio."
        if key == "quero":
            contatos.ele(world, cid, "Consigo, tô na rua fazendo entrega.",
                         "Manda a localização aí, deixa eu ver se fica no meu caminho.",
                         ["fim", "quero"])
            return "Mensagem enviada pro Antonio."
        if key == "local":
            contatos.ele(world, cid, "Ah, é pertinho de onde eu tô! Posso ir sim.",
                         "Só termino uma entrega aqui. Em 1 hora eu bato aí.", ["fim", "local"])
            return "Localização enviada."
        antonio.vindo(world)
        contatos.ele(world, cid, "Guardei pra tu. Chego em 1 hora.")
        return "O Antonio tá vindo."
    if cid == "atravessador":
        if key == "oi":
            contatos.eu(world, cid, o["label"])
            contatos.ele(world, cid, "Oi. Se você conseguiu meu contato, provavelmente é de confiança.",
                         "Eu compro o que você tiver vendendo no seu aplicativo. Claro, não vou pagar o preço "
                         "cheio: pago *um terço*.",
                         "Eu vou aí sempre que tu quiser falar comigo. Mas claro, né, eu não sou otário: só vou aí "
                         "*uma vez ao dia*.",
                         "Se eu já tiver ido aí, nem vou te responder. Espera o próximo dia.",
                         ["fim", "atrav"])
            return "Mensagem enviada pro Atravessador."
        return atravessador.chamar(world)
    return ""


# ---------------------------------------------------------------- eventos com dia marcado
# A Dona Marta não vem pedir: no dia 0 ele só contou que fuma (e que estava sem). Quem oferece é o Ronnie,
# indo até a porta (o corredor jogável entra depois). Uma visita por dia, de dia, com flor pra oferecer.


def pode_falar_marta(world) -> bool:
    """Ir até a porta falar com a Dona Marta: só com o óleo pronto, de dia (Ronan, 21/12)."""
    from game import oleo
    from game.config import ENC_HOURS
    return (has(world, "marta0") and (livre(world) or etapa(world) in ABERTAS)
            and ENC_HOURS[0] <= world.clock.hour < ENC_HOURS[1]
            and world.stats.get("marta_dia") != world.clock.dia
            and oleo.marta_quer(world)
            and not world.pending_encounter)


def falar_marta(world) -> bool:
    """O Ronnie bate na porta da vizinha (a porta abre e entra o diálogo)."""
    if not pode_falar_marta(world):
        return False
    world.stats["marta_dia"] = world.clock.dia
    world.pending_encounter = "vizinha"
    return True


# ---------------------------------------------------------------- tutorial do cultivo (dia 1)
def _alguma(world, cond) -> bool:
    return any(p.plant and p.plant.alive and cond(p.plant) for p in world.pots)


TUTORIAL = [   # (chave, quando, título, texto): cada dica uma vez só, na hora em que a ação aparece (Ronan, 21/12)
    ("tempo", lambda w: etapa(w) == "crescer1" and _alguma(w, lambda p: not p.thirsty), "Dá pra acelerar o tempo",
     "Segure T e as horas voam, quando você quiser. Se algo precisar de você, o tempo volta ao normal: solte e aperte de novo."),
    ("quarto", lambda w: etapa(w) == "crescer1" and has(w, "tut_tempo"), "Que chiqueiro",
     "Enquanto ela cresce, dá pra arrumar o quarto. E pega a bagunça do chão, E na lixeira joga fora. Depois é só dar uma varrida."),
    ("hps", lambda w: w.has_lamp, "Longe da janela",
     "Vaso com lâmpada não precisa de sol. R pega o vaso e E põe em qualquer canto do quarto."),
    ("agua", lambda w: _alguma(w, lambda p: p.thirsty), "Ela tá com sede",
     "Encha o regador na pia (E) e regue o vaso (E). Cada enchida rega 3 vezes. A água baixa aos poucos."),
    ("tricomas", lambda w: _alguma(w, lambda p: p.trichomes() is not None), "Olhe a flor de perto",
     "Chegue no vaso e aperte Q. Tricoma leitoso, bem branco: tá quase. Âmbar: hora de colher."),
    ("cor", lambda w: w.stats["colheitas"] > 0 and w.lamp_level == 0 and w.inv.money >= LAMPS[1]["preco"]
     and (livre(w) or etapa(w) in ABERTAS), "As estrelas da flor",
     "Na luz da janela a flor sai ★2. Com a HPS ela sai ★3, que vale mais. Uma lâmpada por vaso (Loja, Grow)."),
    ("zip", lambda w: any(not h.get("emb") and h["genetic"] != "prensado" for h in w.inv.harvest), "Zip lock 1x1",
     "Cliente só compra embalado: 1 bud = 1 g = 1 saquinho. Embale na escrivaninha."),
]


def _tutorial(world) -> None:
    """As dicas do cultivo, no jogo que começou pela história (save antigo, já livre, não recebe)."""
    flags = world.roteiro["flags"]                    # direto na lista: flag() chamaria check() de novo
    if etapa(world) == "plantar1" and "tutorial" not in flags:
        flags.append("tutorial")
    if not has(world, "tutorial"):
        return
    for chave, quando, titulo, texto in TUTORIAL:
        if not has(world, f"tut_{chave}") and quando(world):
            flags.append(f"tut_{chave}")
            world.stats.setdefault("dicas", []).append([titulo, texto])


ACELERA = 60          # segurando T: 1 hora de jogo por segundo


def acelera(world) -> int:
    """Quanto o tempo corre segurando T. Vale a qualquer hora, menos com alguém na porta. Sem o T é sempre 1x."""
    return 1 if world.pending_encounter or world.parado else ACELERA


def tick(world, now: int) -> list[str]:
    """Uma hora passou: os eventos com dia e hora marcados (depois que o roteiro acaba fica só isso)."""
    day, hour = divmod(now, 24)
    msgs = []
    if day >= 4 and hour >= 8 and world.divida["fechou"] is None and world.divida["fatura"] > 0:
        msgs.append(divida.close(world))
        world.roteiro["cenas"].append("carta")
    if day == 7 and hour == 18 and not world.pending_encounter:
        world.pending_encounter = "porta"
    if day >= 3 and not has(world, "vitin_pedido") and has(world, "demissao") \
            and world.inv.packed_grams() >= 5 and 9 <= hour <= 20:
        _pedido_vitin(world, now)
        msgs.append("Mensagem nova do Vitin no DarkChat: quer 5 g.")
    if world.stats.get("vitin_moral") and now >= world.stats["vitin_moral"] and 9 <= hour <= 21:
        del world.stats["vitin_moral"]                          # no recomeço ele compra as 5 g do Antonio
        if world.inv.packed_grams() >= 5:
            _pedido_vitin(world, now, "Mano, o Antonio me contou. Que velho nojento. Me vê 5 g aí, pra tu começar de novo.")
            msgs.append("Mensagem nova do Vitin no DarkChat: quer 5 g.")
    if livre(world) and has(world, "marta0") and 9 <= hour <= 20:
        from game import oleo
        pensou = oleo.ideia(world)
        if pensou:
            fala(world, pensou)
    check(world)
    return msgs


def _pedido_vitin(world, now: int, texto: str = "E aí, Ronnie! Soube que tu tá plantando, hein? Me vê 5 g.") -> None:
    """O 1º pedido é do Vitin: 5 g do que estiver embalado (roteirizado)."""
    import random
    from game import orders
    lot = min((h for h in world.inv.harvest if h.get("emb")), key=lambda h: h["stars"])
    prod = {"genetic": lot["genetic"], "tier": lot["stars"], "grams": world.inv.packed_grams(),
            "livre": world.inv.packed_grams()}
    o = orders.new_order(world.market, now, random.Random(now), prod, buyer="Vitin", grams=5)
    o.say(now, "ele", texto)
    o.say(now, "info", f"O Antonio leva por $ {MOTOBOY_FEE} (sai do pagamento)")
    flag(world, "vitin_pedido")


# ---------------------------------------------------------------- missão (para o guia)
def missao(world):
    """A missão do roteiro agora, como um Objetivo do guia (None = o guia de regras decide)."""
    from game import guia
    r = world.roteiro
    e = r["etapa"]
    _eid, titulo, sub, _ok = _BY_ID[e]
    O = guia.Objetivo
    if e in ("intro", "chegada", "marta"):          # abertura, a entrada no quarto e a Dona Marta na porta
        return O(e, "Bateram na porta" if e == "marta" else "Fim do expediente", espera=True)
    if e == "demissao":
        return O(e, "Segunda-feira: hora de ir trabalhar", espera=True)
    if not titulo:
        return None
    if e in ("pc_vitin", "pc_antonio", "atrav_intro"):
        cid = {"pc_vitin": "vitin", "pc_antonio": "antonio", "atrav_intro": "atravessador"}[e]
        return O(e, sub, "pc", app="papo", itens=(cid,), titulo=titulo)
    if e == "vender2":
        if world.atrav["chega"] is not None:
            return O(e, f"O Atravessador chega às {world.atrav['chega'] % 24:02d}h", espera=True, titulo=titulo)
        return O(e, sub, "pc", app="papo", itens=("atravessador",), titulo=titulo)
    if e in ("espera_antonio", "entrega1", "entrega2"):
        return O(e, sub, espera=True, titulo=titulo)
    if e == "fumar":
        return O(e, f"{sub}: pegue o prensado ({guia.tecla(world, 'prensado')}) e aperte E", "eu", titulo=titulo)
    if e == "videos":
        from game import videos
        return O(e, "Veja o vídeo que o site recomendou" if videos.vistos(world) else sub, "pc", app="videos", titulo=titulo)
    if e == "vaso2":
        from game.config import POT_PRICE, TERRA_PRICE
        precisa = POT_PRICE + TERRA_PRICE + guia.reserva(world)
        if world.inv.money < precisa:
            return O(e, f"Junte $ {precisa} pro segundo vaso com terra: venda o embalado (tem $ {world.inv.money:.0f})",
                     espera=True, titulo=titulo)
        return O(e, sub, "pc", app="loja", itens=("vaso", "terra"), titulo=titulo)
    if e in ("cartao0", "tesoura1", "comprar2"):
        itens = {"cartao0": tuple(i for i in COMPRAS0 if not _comprou(world, i)), "tesoura1": ("tesoura",),
                 "comprar2": tuple(i for i in ("terra", "semente:rapida", "ziplock") if not _comprou(world, i))}[e]
        return O(e, sub, "pc", app="loja", itens=itens, titulo=titulo)
    if e in ("dormir1", "dormir2"):                    # sede ou colheita antes de deitar
        regra = guia._planta(world)
        if regra is not None and regra.id in ("regar", "encher", "colher"):
            regra.titulo = titulo
            return regra
    if e.startswith("dormir"):
        return O(e, sub, "cama", titulo=titulo)
    if e == "inspecionar":
        falta = [k for k in INSPECAO if not has(world, f"insp_{k}")]
        vazio = falta[0] == "prensado" and world.inv.prensado <= 0
        como = COMO_INSPECIONAR["prensado_vazio" if vazio else falta[0]]
        return O(e, f"Inspecione sua casa ({len(INSPECAO) - len(falta) + 1} de {len(INSPECAO)}): {como}",
                 "mesa" if vazio else falta[0], titulo=titulo)
    if e in ("plantar1", "plantar2", "crescer1", "crescer2", "colher2", "colher3"):
        if e == "colher2" and not has(world, "ponto1"):    # antes da 1ª colheita ele aprende a ver o ponto
            for i, p in enumerate(world.pots):
                if p.plant and p.plant.harvestable:
                    return O("lupa", "Veja se ela tá no ponto: chegue no vaso e aperte Q", ("vaso", i), titulo=titulo)
        regra = guia._planta(world)
        if regra is not None:
            regra.titulo = titulo
            return regra
        if e == "crescer1" and not has(world, "lupa1"):
            for i, p in enumerate(world.pots):
                if p.plant and p.plant.stage == "floracao":
                    return O("lupa", "Olhe o bud de perto: chegue no vaso e aperte Q", ("vaso", i), titulo=titulo)
        if e == "plantar2" and world.inv.seeds.get("rapida", 0) == 0:
            return O(e, "Espere a entrega da Loja", espera=True, titulo=titulo)
        if e.startswith("plantar"):
            gen = "prensado" if e == "plantar1" else "rapida"
            if world.inv.vasos > 0 and world.lugares_do_vaso():
                obj = guia.por_vaso(world)
                obj.titulo = titulo
                return obj
            for i, p in enumerate(world.pots):
                if p.plant is None and not p.soil and world.inv.terra + world.inv.super_solo > 0:
                    return O(e, f"Encha o vaso com terra ({guia.tecla(world, 'terra')}) e E", ("vaso", i),
                             titulo=titulo)
                if p.plant is None and p.soil and world.inv.seeds.get(gen, 0) > 0:
                    return O("plantar", f"Plante a semente ({guia.tecla(world, 'semente:' + gen)}) e E no vaso",
                             ("vaso", i), itens=("semente:" + gen,), titulo=titulo)
        if e.startswith("crescer"):
            return O(e, sub, espera=True, titulo=titulo)
        return O(e, sub, titulo=titulo)
    if e == "embalar2":
        return O(e, sub, "mesa", titulo=titulo)
    return O(e, sub, titulo=titulo)


def nova_missao(world) -> tuple[str, str, str] | None:
    """A missão que acabou de começar (para o cartão "Missão nova"): título, o que fazer e como. Some depois de lida."""
    r = world.roteiro
    if not r["nova"]:
        return None
    eid, titulo, sub, _ok = _BY_ID[r["nova"]]
    r["nova"] = None
    return titulo, sub, EXPLICA.get(eid, "")

