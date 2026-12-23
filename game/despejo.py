"""O despejo (ideia do Ronan, 22/12): na manhã do dia 8 o síndico aparece na porta com dois policiais.

Delegacia: pela Lei Seis Pés (inventada para o jogo), quem planta até 6 pés não é traficante; leva uma multa alta (MULTA). O dinheiro
que ele tem paga uma parte e o resto fica no Banco, sem juros e sem prazo (divida.multa). Quem arruma onde dormir é a Dona Marta: o
filho dela, o Marcão, é dono da borracharia e empresta o quartinho de cima. À noite, a cena da chama (game/chama.py): a última
semente de Santa Marta, que ela pôs no bolso dele. O jogo recomeça na manhã seguinte.

O jogo não avisa; só o síndico dá pistas (sindico.PISTAS, os bilhetes e o quadro do corredor). O dinheiro vai na multa e o que
está no chão ou na despensa fica para trás. Vai junto o que ele carrega e o que está na mochila (15 bolsos, em cima da cama): vaso e lâmpada guardados (R duas vezes num vaso sem planta),
sementes e flor. O que vinha da Loja chega no endereço antigo. Sem nada disso, recomeça do zero com um vaso rachado e a moral do Antonio:
5 g de um pedido que o cara pagou e nunca recebeu.
Na demo a história para no olho mágico (game/demo.py) e o resumo mostra o que ele salvou.

O recomeço é uma escada de três degraus (PASSOS): o varal usado do Marcão, a HPS e o segundo vaso. Vale mesmo para quem já teve
tudo isso no prédio. O canto é pequeno: primeiro a flor vale mais, depois vem mais flor (Ronan, 22/12).

Python puro (sem pygame). Estado em world.stats["despejo"]: {"multa", "levou", "perdeu", "moral", "chama", "passos", "cartoes"}; moral = None
(não pediu), a hora em que o Antonio chega, ou "ok" (já entregou); passos = degraus cumpridos; cartoes = missões já apresentadas.
"""
from __future__ import annotations

from game import moeda
from game.config import ASSETS, DEMO_DAYS, GENETICS, LAMPS, LIGHT_TIER_CAP, ORDER_MIN_GRAMS, POT_PRICE, TERRA_PRICE, TIER_PRICE, VARAL_USADO

DIA = DEMO_DAYS + 1
HORA_CHEGADA = 8                  # recomeça na manhã seguinte à delegacia
MULTA = 5000                      # a Lei Seis Pés
LIMITE_PES = 6
MORAL_GRAMS = 5
OLHO_MAGICO = ["Três batidas secas. Sete da manhã.", "Seu Nivaldo. E dessa vez ele não veio *sozinho*."]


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
    return {"multa": round(min(inv.money, MULTA), 2), "levou": levou, "perdeu": perdeu}


def _pes(world) -> str:
    """A delegada contando os pés (o que está plantado no quarto)."""
    n = sum(1 for p in world.pots if p.plant and p.plant.alive)
    if n == 0:
        return "\"Vaso com terra e nenhum pé. Conta como *intenção*.\""
    nomes = {1: "Um pé", 2: "Dois pés", 3: "Três pés", 4: "Quatro pés", 5: "Cinco pés", 6: "Seis pés, no limite"}
    return f"\"{nomes.get(n, f'{n} pés')}. Contei duas vezes, que a noite foi parada.\""


def cartoes(world) -> list[tuple]:
    """A cena do jogo completo, até a rua: [(imagem, fala)]. Depois dela vem a chama (game/chama.py)."""
    c = conta(world)
    pago, resto = moeda.grana(c['multa']), MULTA - c["multa"]
    paga = [("delegacia_3", f"Levaram os {pago} que eu tinha. O resto fica no meu nome.") if resto > 0
            else ("delegacia_3", "Paguei à vista. A delegada contou *duas* vezes.")] if c["multa"] >= 1 \
        else [("delegacia_3", "Eu não tinha um centavo. Ficou tudo no meu nome.")]
    rua = [f"rua_{n}" if (ASSETS / "png" / "cenas" / "rua.png").exists() else "mudanca" for n in range(4)]      # o boneco do jogo: game/rua.py
    return [*(("fim_demo", f) for f in OLHO_MAGICO),
            ("fim_demo", "\"Bom dia. Eu *anotei tudo*. Eles vieram ler.\""),
            ("delegacia_0", "Duas horas de banco duro. O ventilador fazia mais barulho que eu."),
            ("delegacia_1", _pes(world)),
            ("delegacia_1", f"\"Lei Seis Pés: até *{LIMITE_PES}*, não é tráfico. O senhor não vai preso.\""),
            ("delegacia_1", "\"Então eu tô livre?\" \"Livre, tá.\""),
            ("delegacia_2", f"\"Mas tem a multa. *{moeda.grana(MULTA)}*.\""),
            *paga,
            (rua[0], "O Seu Nivaldo já tinha trocado a fechadura. O que ficou lá dentro, ficou."),
            *([(rua[0], "E quem vai assinar a encomenda da Loja é *ele*.")] if world.market.deliveries else []),
            (rua[1], "Saí com " + (", ".join(c["levou"]) if c["levou"] else "a roupa do corpo e a tesoura no bolso") + "."),
            (rua[2], "\"Meu filho, espera aí que eu tô ligando pro *Marcão*.\" Era a Dona Marta."),
            (rua[2], "O Marcão é filho dela. Tem uma borracharia, e um quartinho vazio em cima."),
            (rua[3], "\"Mãe pediu, tá pedido. Mas é *temporário*, hein?\"")]


CHEGOU = ["Parede rosa, barulho de borracharia. Serve.", "Bora. *Um pé de cada vez.*"]


def chama_pendente(world) -> bool:
    """Save de quem mudou antes de a cena existir: ele ainda vê a chama e ganha a semente, uma vez."""
    st = estado(world)
    return bool(st) and not st.get("chama")


def dar_semente(world) -> None:
    """A última Santa Marta, do bolso para o inventário (uma vez)."""
    if chama_pendente(world):
        estado(world)["chama"] = True
        world.inv.seeds["santa_marta"] = world.inv.seeds.get("santa_marta", 0) + 1


def aplicar(world) -> dict:
    """Muda de casa: leva o que ele carrega e zera o resto."""
    from game import divida, inventario, quarto
    inv, c = world.inv, conta(world)
    for item, n in list(inv.despensa.items()):                   # o que estava na despensa ficou
        if item in ("flor", "flor_zip"):
            _tira_flor(inv, item == "flor_zip", n)
        elif item.startswith("semente:"):
            g = item.split(":", 1)[1]
            inv.seeds[g] = max(0, inv.seeds.get(g, 0) - int(n))
        elif item in inventario.LAMPADAS:
            world.guarda_lampada(inventario.LAMPADAS[item], -int(n))
        elif item in ("terra", "super_solo", "neem", "prensado", "vaso", "frasco", "oleo"):
            campo = {"vaso": "vasos"}.get(item, item)
            tira = min(int(n), getattr(inv, campo))
            setattr(inv, campo, getattr(inv, campo) - tira)
    inv.despensa.clear()
    inv.prensado_lacrado = min(inv.prensado_lacrado, inv.prensado)
    world.pots.clear()
    world.market.deliveries.clear()
    world.entregue.clear()
    inv.money, inv.varal, inv.agua = round(inv.money - c["multa"], 2), False, 0
    divida.multar(world, MULTA - c["multa"])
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
    q["po"] = []
    world.clock.day, world.clock.minutes = max(world.clock.day, DIA + 1), HORA_CHEGADA * 60      # passou o dia na delegacia
    world.stats["despejo"] = {**c, "moral": None, "chama": False, "passos": [], "cartoes": []}
    world.player_pos = list(world.planta.comeco)                 # acorda do lado do colchão
    inventario.slots(world)
    return c


def _tira_flor(inv, emb: bool, n: float) -> None:
    for lot in inv.harvest:
        if bool(lot.get("emb")) == emb and n > 0:
            usa = min(n, lot["grams"])
            lot["grams"], n = round(lot["grams"] - usa, 1), n - usa
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]


# ---------------------------------------------------------------- a moral do Antonio
def _caixa(world) -> dict | None:
    """Onde mora o estado da moral: no despejo ou, ainda no prédio, no "aperto" de quem gastou tudo (depois do dia 2)."""
    from game import roteiro
    if estado(world):
        return estado(world)
    if roteiro.livre(world) or roteiro.etapa(world) in roteiro.ABERTAS:
        return world.stats.setdefault("aperto", {"moral": "ok"})
    return None


def zerado(world) -> bool:
    """Sem como plantar nem vender: nada na gaveta, nada crescendo e sem dinheiro para terra e semente."""
    inv = world.inv
    tem_semente = any(n > 0 for n in inv.seeds.values()) or inv.prensado + inv.prensado_lacrado > 0
    falta = (0 if inv.terra + inv.super_solo > 0 or any(p.soil for p in world.pots) else TERRA_PRICE) \
        + (0 if tem_semente else GENETICS["rapida"]["preco_semente"]) \
        + (0 if world.pots or inv.vasos else POT_PRICE)
    return not inv.harvest and not inv.oleo and not any(p.plant and p.plant.alive for p in world.pots) and inv.money < falta \
        and not world.market.deliveries and not any(o.status == "a_caminho" for o in world.market.orders)


def pode_pedir_moral(world) -> bool:
    st = _caixa(world)
    return bool(st) and (st["moral"] is None or st["moral"] == "ok" and zerado(world))


def pedir_moral(world) -> None:
    from game import contatos
    st = _caixa(world)
    de_novo, st["moral"] = st["moral"] == "ok", world.abs_hour + 1
    if de_novo and st is not estado(world):
        contatos.ele(world, "antonio", "Liso de novo, piá? Hahaha", "Ó, tem 5 g de um pedido que o cara pagou e sumiu.",
                     "É tuas. Mas guarda pra terra e semente dessa vez. Chego em 1 hora.")
    elif de_novo:
        contatos.ele(world, "antonio", "De novo, piá? Hahaha", "Achei mais 5 g perdidas no baú. Última vez, hein. Chego em 1 hora.")
    else:
        contatos.ele(world, "antonio", "Que isso, piá! O velho te botou na rua?!",
                     "Ó, faz o seguinte. Tem um pedido aqui no baú: *5 g*. O cara pagou e nunca recebeu, sumiu.",
                     "É tuas. Vende e te levanta. Chego em 1 hora.")


def tick(world, now: int) -> list[str]:
    st = estado(world) or world.stats.get("aperto")
    if st and isinstance(st["moral"], int) and now >= st["moral"] and not world.pending_encounter and not world.dormindo:
        world.pending_encounter = "moral"
        return ["Bateram na porta."]
    return []


def encontro(world):
    from game.encounters import NPCS, Encounter, choice, say

    def pega(w):
        _caixa(w)["moral"] = "ok"
        w.inv.harvest.append({"genetic": "rapida", "grams": float(MORAL_GRAMS), "stars": 2, "emb": True})
        if ["rapida", 2] not in w.market.anuncios:
            w.market.anuncios.append(["rapida", 2])
        w.stats["vitin_moral"] = w.abs_hour + 1                  # o Vitin fica sabendo e compra
        falas = [say("npc", "Vende e compra terra e semente. O resto tu já sabe fazer, piá.", "rindo")]
        if passo(w) == "varal":
            falas.append(say("npc", "E o Marcão tem um *varal* velho parado lá embaixo. Flor bem seca vale mais, hein.", "neutro"))
        return falas
    return Encounter("moral", NPCS["motoboy"]["nome"].split(" (")[0], "motoboy", [
        say("npc", "Cheguei, piá. Em cima de borracharia, hein? Pelo menos pneu não falta." if feito(world)
            else "Cheguei, piá. Que cara é essa? Levanta, que grana vai e volta.", "rindo"),
        say("npc", f"Toma: *{MORAL_GRAMS} g*, já no zip lock. O cara pagou, sumiu, e eu não sou depósito.", "neutro"),
        {"choices": [choice("Tu me salvou, Antonio", pega), choice("Fico te devendo essa", pega)]},
    ])


# ---------------------------------------------------------------- a escada da casa nova (Ronan, 22/12)
PASSOS = ("varal", "hps", "vaso")      # o varal sobe a flor da janela; vendendo ela sai a HPS; depois o segundo vaso
TITULOS = {"varal": "Flor melhor, mesmo cantinho", "hps": "Luz própria", "vaso": "Dobrar a produção"}
CUMPRIU = {"varal": "Varal montado na casa nova", "hps": "Luz própria na casa nova", "vaso": "Dois vasos no quartinho"}
REPETE = ("Comprar o varal de cura", "Comprar a lâmpada HPS (flor ★3)")       # as metas gerais que dizem a mesma coisa
ITENS = {"varal": ("varal",), "hps": ("lampada",), "vaso": ("vaso", "terra")}


def _tem(world, p: str) -> bool:
    return world.inv.varal if p == "varal" else world.lamp_level >= 1 if p == "hps" else len(world.pots) >= 2


def _preco(p: str) -> int:
    return {"varal": VARAL_USADO, "hps": LAMPS[1]["preco"], "vaso": POT_PRICE + TERRA_PRICE}[p]


def passo(world) -> str | None:
    """O degrau de agora; None no prédio ou com a escada pronta. Degrau cumprido não volta."""
    if not feito(world):
        return None
    prontos = estado(world).get("passos", [])
    return next((p for p in PASSOS if p not in prontos and not _tem(world, p)), None)


def check(world) -> list[str]:
    """Marca os degraus cumpridos agora, em qualquer ordem, e devolve os textos para comemorar."""
    if not feito(world):
        return []
    prontos = estado(world).setdefault("passos", [])
    novos = [p for p in PASSOS if p not in prontos and _tem(world, p)]
    prontos += novos
    return [CUMPRIU[p] for p in novos]


def _na_mao(world, p: str) -> bool:
    """Já tem (guardado), só falta pôr no quarto."""
    return bool(world.lampada_guardada) if p == "hps" else p == "vaso" and len(world.pots) + world.inv.vasos >= 2


def _a_caminho(world, p: str) -> bool:
    return any(d["item"] == ITENS[p][0] for d in world.market.deliveries)


def meta(world) -> str | None:
    """A linha da meta, com o quanto já juntou."""
    p = passo(world)
    if p is None:
        return None
    nome = {"varal": "Varal", "hps": "HPS", "vaso": "Segundo vaso"}[p]
    if _na_mao(world, p):
        return {"hps": "Ligar a lâmpada que você tem", "vaso": "Pôr o segundo vaso no chão"}[p]
    if _a_caminho(world, p):
        return f"{nome} · a caminho"
    return f"{nome} · {moeda.grana(min(max(0, int(world.inv.money)), _preco(p)))} de {moeda.numero(_preco(p))}"


def compra(world, sobra: float):
    """O objetivo do guia quando o dinheiro que sobra dá para o degrau de agora."""
    from game.guia import Objetivo
    p = passo(world)
    if p is None or _na_mao(world, p) or _a_caminho(world, p) or sobra < _preco(p) or p == "hps" and not world.pots:
        return None
    texto = {"varal": "Já dá: compre o varal usado do Marcão na Loja", "hps": "Já dá: compre a HPS na Loja (aba Grow)",
             "vaso": "Já dá: compre mais um vaso e terra na Loja"}[p]
    return Objetivo({"varal": "varal_compra", "hps": "lampada", "vaso": "mais_vaso"}[p], texto, "pc", app="loja", itens=ITENS[p],
                    titulo=TITULOS[p])


def cartao(world) -> tuple[str, str, str] | None:
    """O cartão "Missão nova" (título, o que fazer, como) de cada degrau, uma vez, depois que o Antonio já ajudou."""
    p = passo(world)
    if p is None or p in estado(world).get("cartoes", []) or objetivo(world) is not None or world.pending_encounter:
        return None
    estado(world).setdefault("cartoes", []).append(p)
    if _na_mao(world, p):
        return TITULOS[p], meta(world), "Vaso na mão e E no chão. A lâmpada guardada vai junto com ele."
    janela, hps = LIGHT_TIER_CAP[0], LIGHT_TIER_CAP[1]
    v = {n: ORDER_MIN_GRAMS * TIER_PRICE[n] for n in (janela, janela + 1, hps + 1)}
    g = ORDER_MIN_GRAMS
    return {"varal": (TITULOS[p], f"Junte $ {VARAL_USADO} e compre o varal do Marcão (Loja)",
                      f"A flor passa uma noite no varal e sobe uma estrela: {g} g vão de {moeda.grana(v[janela])} pra {moeda.grana(v[janela + 1])}."),
            "hps": (TITULOS[p], f"Junte {moeda.grana(_preco(p))} e compre a HPS (Loja, Grow)",
                    f"A flor já nasce ★{hps}, e no varal vira ★{hps + 1}: {g} g por {moeda.grana(v[hps + 1])}."),
            "vaso": (TITULOS[p], "Compre o segundo vaso e terra (Loja, Grow)",
                     "Cabe mais um no cantinho. São duas plantas por vez, o dobro de flor.")}[p]


def objetivo(world):
    """O recomeço, para o guia: falar com o Antonio e esperar por ele."""
    from game import contatos
    from game.guia import Objetivo
    st = _caixa(world)
    if not st or st["moral"] == "ok" and not zerado(world):
        return None
    titulo = "Recomeço" if feito(world) else "No aperto"
    if isinstance(st["moral"], int):
        return Objetivo("moral_espera", "O Antonio tá vindo com uma moral", espera=True, titulo=titulo)
    if contatos.typing(world, "antonio"):
        return None
    return Objetivo("moral", "Conte pro Antonio o que aconteceu (DarkChat)" if feito(world)
                    else "Sem grana e sem planta: peça uma moral pro Antonio (DarkChat)", "pc", app="papo", itens=("antonio",), titulo=titulo)
