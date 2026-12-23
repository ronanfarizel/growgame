"""Momentos: o que acontece no meio da espera nos dias 1 a 7. Curtos, opcionais e com uma escolha que deixa rastro.

Python puro (sem pygame). Cada momento tem o dia e a faixa de horas em que começa, então também marca a hora do dia: o
Vitin escreve quando sai do trampo, a Dona Marta procura o gato de noite. Tipos:
- "chat":  alguém escreve no DarkChat e o Ronnie escolhe a resposta (contatos.options junta estas às do roteiro);
- "porta": um barulho no corredor; quem quiser vai até a porta (E) e a conversa abre (encounters.build);
- "banco": uma opção a mais no app Banco.
Ninguém é obrigado: o que não foi feito some quando o dia vira, sem castigo.

Estado em world.stats["momentos"]: {id: "aberto" | "passou" | a escolha feita}. A escolha serve de memória para depois.
Os pensamentos na janela (VISTAS) mudam com o dia e com a parte do dia; ficam em world.stats["vistas"].
"""
from __future__ import annotations

from game import moeda

from dataclasses import dataclass, field
from typing import Callable

DESCONTO = 5              # o que o banco tira da fatura depois da musiquinha
ESPERA_BANCO = 40         # minutos de jogo pendurado no telefone
CAIXA_PAGA, CAIXA_CALOR = 40, 10


def estado(world) -> dict:
    return world.stats.setdefault("momentos", {})


def escolha(world, mid: str) -> str | None:
    """O que o Ronnie escolheu nesse momento (None se não rolou)."""
    st = estado(world).get(mid)
    return None if st in (None, "aberto", "passou") else st


@dataclass(frozen=True)
class Resposta:
    key: str
    curto: str                    # o resumo que cabe no botão
    texto: str                    # a mensagem inteira, na conversa
    volta: tuple[str, ...]        # o que a pessoa responde
    rep: int = 0
    calor: int = 0
    grana: int = 0


@dataclass(frozen=True)
class Momento:
    id: str
    dia: int
    horas: tuple[int, int]        # começa nesta faixa (a segunda não entra)
    tipo: str
    convite: str                  # no cartão do objetivo
    aviso: str                    # a faixa no alto, quando começa
    quem: str = ""                # contato do DarkChat (tipo "chat")
    falas: Callable | tuple = ()  # o que ele escreve
    respostas: tuple[Resposta, ...] = field(default_factory=tuple)
    se: Callable = lambda w: True


def _vitin_segunda(w) -> tuple[str, ...]:
    lembra = {"devo": "E eu aqui carregando os TEUS paletes de ração. Tu tava me devendo essa, lembra?",
              "humor": "Cadê aquele bom humor de sábado? Espero que não tenha ficado no armário."}
    extra = lembra.get(escolha(w, "vitin_sab") or "")
    return ("Saí do trampo agora. Botaram um moleque no teu lugar. Já derrubou um palete inteiro.",
            *((extra,) if extra else ()))


def _conhece_a_marta(w) -> bool:
    return escolha(w, "gato") == "carinho" or escolha(w, "gatos") == "achou" or bool(w.stats.get("marta_cliente"))


VITIN = {"convite": "o Vitin mandou mensagem (PC)", "aviso": "Vitin te chamou no DarkChat.", "quem": "vitin"}

MOMENTOS = [
    Momento("vitin_sab", 1, (12, 18), "chat", **VITIN,
            falas=("E aí, sobreviveu à sexta? O Antonio apareceu?",),
            respostas=(Resposta("devo", "Te devo uma", "Apareceu, sim. Te devo uma, Vitin.",
                                ("Deve mesmo. Segunda tu carrega os paletes de ração.",)),
                       Resposta("humor", "Tô de bom humor", "Apareceu. Acordei até de bom humor.",
                                ("Tu? De bom humor? Vou tirar print.",)))),
    Momento("gato", 1, (18, 22), "porta", "tem um gato miando na porta", "Miau. Tem alguém na porta, mas é baixinho."),
    Momento("acucar", 2, (14, 20), "porta", "a Dona Marta tá na porta", "Alguém bateu, e trouxe alguma coisa.",
            se=lambda w: "cafe" in w.stats.get("tarefas", [])),
    Momento("antonio_dom", 2, (15, 20), "chat", "o Antonio mandou mensagem (PC)", "Antonio te chamou no DarkChat.",
            quem="antonio", falas=("E aí, piá. Como tá a plantinha?",), se=lambda w: any(p.plant for p in w.pots),
            respostas=(Resposta("foto", "Vou mandar uma foto", "Peraí que eu tiro uma foto.", ("Capricha no ângulo.",)),
                       Resposta("crescendo", "Tá crescendo", "Tá crescendo. Eu fico olhando e ela não anda.",
                                ("É igual semáforo, piá. Olhou, demora.",)))),
    Momento("vitin_dom", 2, (18, 23), "chat", **VITIN,
            falas=("Domingo de noite. Já tô sofrendo por amanhã.",),
            respostas=(Resposta("anos", "Faltam 30 anos", "Calma, que faltam só uns 30 anos.",
                                ("Kkkkk para. Pelo menos o nosso emprego é garantido.",)),
                       Resposta("faltar", "Bora faltar?", "Bora faltar os dois?",
                                ("Tá doido? Sem tu o gerente não acha nem a saída. Tu eles nunca mandam embora.",)))),
    Momento("vitin_seg", 3, (18, 22), "chat", **VITIN, falas=_vitin_segunda,
            respostas=(Resposta("palete", "Dá um abraço nele", "Dá um abraço no moleque. E outro no palete.",
                                ("Dei no palete. Ele sentiu mais a tua falta que o gerente.",)),
                       Resposta("autonomo", "Agora sou autônomo", "Que se virem. Agora eu sou autônomo.",
                                ("Autônomo kkkk. Deixa que eu falo bem do teu trabalho por aí.",), rep=3))),
    Momento("banco", 4, (9, 18), "banco", "ligue pro banco e chore um desconto (PC, Banco)", "",
            se=lambda w: _fatura_aberta(w)),
    Momento("gatos", 4, (10, 20), "porta", "a Dona Marta tá na porta, aflita", "Dona Marta na porta: \"Ronnie, você viu meus gatos?\""),
    Momento("antonio_qua", 5, (9, 19), "chat", "o Antonio tá com um problema (PC)", "Antonio te chamou no DarkChat.",
            quem="antonio",
            falas=("Piá, o porteiro da frente quer saber o que eu tanto entrego aí. Falo o quê?",),
            respostas=(Resposta("racao", "Ração de gato", "Ração de gato. Aqui no andar cola fácil.",
                                ("Hahaha, com aquela tua vizinha? Colou na hora.",), calor=-12),
                       Resposta("marmita", "Marmita fitness", "Fala que é marmita fitness.",
                                ("Ele olhou pra mim, olhou pra janela e riu. Mas deixou quieto.",), calor=-6),
                       Resposta("livro", "Livros", "Livros. Fala que eu leio muito.",
                                ("Piá... agora é que ele desconfiou.",), calor=6))),
    Momento("caixa", 6, (9, 18), "chat", "o Atravessador quer um favor (PC)", "O Atravessador te chamou no DarkChat.",
            quem="atravessador",
            falas=("Preciso deixar uma caixa aí. Até amanhã. Não abre.",),
            respostas=(Resposta("guardo", f"Guardo por $ {CAIXA_PAGA}", f"Guardo. Mas é $ {CAIXA_PAGA}.",
                                ("Já tá na tua porta. O dinheiro tá embaixo.",), calor=CAIXA_CALOR, grana=CAIXA_PAGA),
                       Resposta("nao", "Não sou depósito", "Aqui não é depósito.",
                                ("Direto. Gostei. Não se acostume.",)))),
    Momento("bolo", 6, (17, 21), "porta", "a Dona Marta trouxe bolo (porta)", "Dona Marta na porta, com um prato coberto.",
            se=_conhece_a_marta),
    Momento("caixa_fim", 7, (8, 13), "chat", "o Atravessador buscou a caixa (PC)", "O Atravessador te chamou no DarkChat.",
            quem="atravessador", se=lambda w: escolha(w, "caixa") == "guardo",
            falas=("Peguei a caixa. Tu não abriu. Bom.",),
            respostas=(Resposta("oque", "O que tinha dentro?", "Agora fala: o que tinha dentro?",
                                ("Um ventilador. Presente pra minha mãe.",), rep=2),
                       Resposta("nada", "Nem quero saber", "Nem quero saber o que era.",
                                ("Era um ventilador. Pra minha mãe. Mas gostei da resposta.",), rep=2))),
    Momento("vitin_sex", 7, (12, 18), "chat", **VITIN,
            falas=("Ô. Um cara veio aqui no atacadão perguntar onde tu mora.",),
            respostas=(Resposta("falou", "E tu falou o quê?", "E tu falou o quê?!",
                                ("Que tu mudou pro litoral. Ele riu. Acho que não colou.",)),
                       Resposta("quem", "Que cara?", "Que cara, Vitin?",
                                ("Boné preto, camisa listrada, sorrisão. Simpático demais pro meu gosto.",)))),
]
SINDICO = Momento("sindico", 0, (0, 24), "porta", "o síndico tá batendo na porta", "")      # game/sindico.py
POR_ID = {m.id: m for m in MOMENTOS}


def _fatura_aberta(w) -> bool:
    from game import divida
    return divida.ativa(w) and w.divida["valor"] > DESCONTO * 2


# ---------------------------------------------------------------- relógio
def _dia(now: int) -> int:
    from game.config import FIM_DO_DIA
    return now // 24 - (1 if now % 24 <= FIM_DO_DIA else 0)


def tick(world, now: int) -> list[str]:
    """Uma hora passou: fecha os de ontem e abre os que caem nesta hora (uma pessoa por vez na porta; no chat, uma conversa por contato)."""
    from game import contatos, roteiro
    st, dia, msgs = estado(world), _dia(now), []
    for m in MOMENTOS:
        if st.get(m.id) in ("aberto", "procurando") and m.dia != dia:       # os gatos saem por onde entraram
            st[m.id] = "passou"
    if world.dormindo or not roteiro.has(world, "atrav"):       # antes disso a história ainda manda em tudo
        return msgs
    for m in MOMENTOS:
        if m.dia != dia or m.id in st or not m.horas[0] <= now % 24 < m.horas[1] or not m.se(world):
            continue
        if any(a.tipo == m.tipo and (m.tipo != "chat" or a.quem == m.quem) for a in abertos(world)):
            continue
        st[m.id] = "aberto"
        if m.tipo == "chat":
            contatos.show(world, m.quem)
            contatos.ele(world, m.quem, *(m.falas(world) if callable(m.falas) else m.falas))
        if m.aviso:
            msgs.append(m.aviso)
    return msgs


def abertos(world) -> list[Momento]:
    from game import sindico
    st = world.stats.get("momentos", {})
    return ([SINDICO] if sindico.na_porta(world) else []) + [m for m in MOMENTOS if st.get(m.id) == "aberto" and (m.tipo != "banco" or _fatura_aberta(world))]


def na_porta(world) -> Momento | None:
    return next((m for m in abertos(world) if m.tipo == "porta"), None)


def porta_tranquila(world) -> bool:
    """Ninguém na porta, ninguém bateu nesta hora e ninguém tem hora marcada para a próxima (para uma cena não atropelar a visita)."""
    from game import despejo, sindico
    if world.pending_encounter or world.entregue or na_porta(world):
        return False
    now = world.abs_hour
    marcados = [world.antonio["chega"], world.atrav["chega"], *(d["arrive"] for d in world.market.deliveries)]
    if any(h is not None and h <= now + 1 for h in marcados):
        return False
    st, dia = estado(world), _dia(now)
    if any(m.tipo == "porta" and m.dia == dia and m.id not in st and m.horas[0] <= now % 24 + 1 < m.horas[1] and m.se(world) for m in MOMENTOS):
        return False
    if despejo.feito(world):
        return True
    ultima = sindico.estado(world)["last"]
    return now > ultima and now + 1 - ultima < sindico.intervalo(world)


# ---------------------------------------------------------------- DarkChat
PREFIXO = "m:"


def opcoes(world, cid: str) -> list[dict]:
    m = next((m for m in abertos(world) if m.tipo == "chat" and m.quem == cid), None)
    return [] if m is None else [{"key": f"{PREFIXO}{m.id}:{r.key}", "label": r.texto, "curto": r.curto, "ok": True,
                                  "why": ""} for r in m.respostas]


def responder(world, cid: str, key: str) -> str:
    from game import contatos
    if key not in [o["key"] for o in opcoes(world, cid)]:
        return "Nada pra mandar agora."
    _, mid, rk = key.split(":")
    r = next(r for r in POR_ID[mid].respostas if r.key == rk)
    estado(world)[mid] = r.key
    contatos.eu(world, cid, r.texto)
    contatos.ele(world, cid, *r.volta)
    mudou = _efeito(world, r.rep, r.calor, r.grana)
    if mudou:
        contatos.info(world, cid, mudou)
    return ""


def _efeito(world, rep: int = 0, calor: int = 0, grana: int = 0) -> str:
    """Aplica e devolve só o que mudou de verdade ("Movimento -12")."""
    mk, partes = world.market, []
    antes = mk.heat
    mk.heat = max(0.0, min(100.0, mk.heat + calor))
    if grana:
        world.inv.money += grana
        partes.append(f"+{moeda.grana(grana)}")
    if round(mk.heat - antes):
        partes.append(f"Movimento {mk.heat - antes:+.0f}")
    antes_rep, mk.rep = mk.rep, max(0, min(100, mk.rep + rep))
    if mk.rep != antes_rep:
        partes.append(f"Reputação {mk.rep - antes_rep:+d}")
    return " · ".join(partes)


# ---------------------------------------------------------------- porta (a Dona Marta não vem pedir nada: HISTORIA.md)
def abrir_porta(world) -> bool:
    m = na_porta(world)
    if m is None or world.pending_encounter:
        return False
    world.pending_encounter = m.id
    return True


def encontro(world, mid: str):
    from game.encounters import Encounter, NPCS, choice, say
    st = estado(world)

    def carinho(w):
        st["gato"] = "carinho"
        return [say("eu", "(Ronronou. Depois mordeu.)", "sem_graca"),
                say("npc", "Gostou de você! Nos outros ele morde primeiro.", "esperta")]

    def fechar(w):
        st["gato"] = "fechou"
        return [say("npc", "Que pressa, menino. Tá escondendo o quê aí?", "esperta"),
                say("eu", "Bagunça, Dona Marta. Só bagunça.", "sem_graca")]

    def aceitar(w):
        st["bolo"] = "aceitou"
        _efeito(w, calor=-8)
        return [say("npc", "Come, que você tá magro. E se o síndico perguntar desse entra e sai, vieram buscar *bolo*.", "esperta")]

    def perguntar(w):
        st["bolo"] = "perguntou"
        _efeito(w, calor=-8)
        return [say("npc", "É de fubá, menino! *Daquele* eu só faço no meu aniversário.", "brava"),
                say("eu", "(Preciso descobrir quando é.)", "neutro")]

    def entrar(w):
        st["acucar"] = "entrar"
        return [say("eu", "(A planta. Ela vai ver a planta.)", "sem_graca"),
                say("npc", "Não precisa, menino. Só vim adoçar o café. O *resto* eu nem vi.", "esperta")]

    def xicara(w):
        st["acucar"] = "xicara"
        return [say("npc", "Porta entreaberta, café na mão... Tá escondendo visita?", "esperta"),
                say("eu", "Só bagunça, Dona Marta.", "sem_graca"),
                say("npc", "Sei. Bagunça *verdinha*.", "esperta")]

    if mid == "acucar":
        passos = [say("npc", "Ouvi a colher batendo na xícara. Trouxe açúcar, que o seu deve ter acabado.", "neutro"),
                  say("eu", "(Como ela sabe?)", "desconfiado"),
                  {"choices": [choice("Convidar pra entrar", entrar),
                               choice("Passar uma xícara pela porta", xicara)]}]
    elif mid == "gato":
        passos = [{**say("npc", "Miau."), "som": "miau"},                     # ele atende e é o gato (Ronan, 22/12)
                  say("eu", "(Um gato gordo, me olhando como se eu devesse aluguel.)", "desconfiado"),
                  say("eu", "Eai, gato.", "neutro"),
                  {**say("npc", "Mrrau?!", "pego"), "som": "miau"},
                  {**say("npc", "*Mingau*! Desculpa, Ronnie. Ele acha que o corredor inteiro é dele.", "neutro"),
                   "visita": ("vizinha", NPCS["vizinha"]["nome"])},
                  say("eu", "Quantos gatos a senhora tem?", "neutro"),
                  say("npc", "Sete. Ou onze. Depende da hora da ração.", "esperta"),
                  {"choices": [choice("Fazer carinho no Mingau", carinho),
                               choice("Fechar a porta antes que ele entre", fechar)]}]
    else:
        passos = [say("npc", "Ronnie! Fiz bolo e sobrou. Os gatos não gostam de fubá.", "neutro"),
                  {"choices": [choice("Aceitar um pedaço", aceitar),
                               choice("Perguntar se é bolo... daquele", perguntar)]}]
    if mid == "gato":
        return Encounter(mid, "Gato", "mingau", passos)
    return Encounter(mid, NPCS["vizinha"]["nome"], "vizinha", passos)


# ---------------------------------------------------------------- banco
def pode_chorar(world) -> bool:
    return any(m.id == "banco" for m in abertos(world))


def chorar(world) -> list[str]:
    """Liga pro banco: 40 minutos de musiquinha por $ 5 a menos. Os 10% por dia continuam."""
    from game import roteiro
    if not pode_chorar(world):
        return []
    estado(world)["banco"] = "chorou"
    world.divida["valor"] = round(world.divida["valor"] - DESCONTO, 2)
    roteiro.skip_minutes(world, ESPERA_BANCO)
    return ["\"Sua ligação é muito importante para nós.\"", f"{ESPERA_BANCO} minutos de musiquinha depois...",
            f"Tiraram a anuidade: $ {DESCONTO} a menos. Quase chorei de verdade."]


# ---------------------------------------------------------------- a janela
def periodo(hora: int) -> str:
    return "madrugada" if hora < 6 else "manhã" if hora < 12 else "tarde" if hora < 18 else "noite"


VISTAS = {
    (1, "manhã"): "Sábado. O vizinho já tá lavando o carro que ninguém dirige.",
    (1, "tarde"): "Fumaça de churrasco. Não me chamaram. Nem conheço eles, mas não me chamaram.",
    (1, "noite"): "Sábado à noite, todo mundo na rua. E eu vigiando um vaso.",
    (2, "tarde"): "Domingo de tarde: a mesma TV ligada em cinco apartamentos.",
    (2, "noite"): "Falei que ia chover. Nem isso.",
    (3, "tarde"): "Segunda de tarde. Eu nem sabia que batia sol aqui a essa hora.",
    (3, "noite"): "Lá vai o vermelhão, lotado. Hoje sem mim.",
    (4, "manhã"): "Todo mundo indo trabalhar. Eu também, só que de chinelo.",
    (4, "tarde"): "O carteiro passou direto. Obrigado, carteiro.",
    (4, "noite"): "Cada janela acesa ali deve uma fatura também.",
    (5, "manhã"): "O porteiro da frente me deu tchau. Não sei se gostei.",
    (5, "tarde"): "Quatro gatos no muro, tudo da Dona Marta. Me olham como se soubessem.",
    (5, "noite"): "Antes, a essa hora, eu ainda tava no ônibus.",
    (6, "manhã"): "Dormi oito horas seguidas. Que emprego é esse?",
    (6, "tarde"): "Aquele cara de boné já passou aqui duas vezes.",
    (6, "noite"): "Bairro quieto. Quieto demais, diria um filme ruim.",
    (7, "manhã"): "Sexta de novo. Semana passada eu tava carregando palete.",
    (7, "tarde"): "O cara de boné tá na esquina. Olhando pra cima.",
    (7, "noite"): "Uma semana. Cabe muita coisa numa semana.",
}


def vista(world) -> str | None:
    """O pensamento que ainda não saiu nesta parte do dia (None: só a paisagem)."""
    k = (world.clock.dia, periodo(world.clock.hour))
    return None if f"{k[0]}-{k[1]}" in world.stats.get("vistas", []) else VISTAS.get(k)


def olhar_janela(world) -> list[str] | None:
    fala = vista(world)
    if fala is None:
        return None
    world.stats.setdefault("vistas", []).append(f"{world.clock.dia}-{periodo(world.clock.hour)}")
    return [fala]


# ---------------------------------------------------------------- o bairro marca a hora
BAIRRO = {7: ("Um galo. No meio da cidade.", "O portão da escola abrindo."),
          12: ("Panela de pressão no vizinho.", "Alguém batendo bife."),
          15: ("Olha o carro do ovo...", "Alguém varrendo a calçada."),
          18: ("O ônibus das seis, lotado.", "Dona Marta chamando os gatos."),
          22: ("O bairro apagando as luzes.", "Um cachorro responde outro.")}


DIAS = ["Sexta", "Sábado", "Domingo", "Segunda", "Terça", "Quarta", "Quinta"]


def bom_dia(world) -> str:
    """O que aparece ao acordar: "Domingo, 8h". No dia da demissão, a madrugada de quem vai pegar ônibus."""
    from game import roteiro
    if roteiro.etapa(world) == "demissao":
        return "Segunda, 4h50"
    return f"{DIAS[world.clock.dia % 7]}, {world.clock.hour}h"


# A luz do quarto pela hora: (hora, cor da sombra, força 0-255). Entre dois pontos ela funde, sem degrau.
LUZ = [(0.0, (10, 12, 40), 64), (5.0, (16, 20, 58), 58), (6.5, (70, 84, 140), 30), (8.5, (120, 130, 150), 0),
       (15.0, (255, 160, 70), 0), (17.2, (255, 128, 44), 34), (18.7, (130, 54, 84), 44), (20.0, (14, 15, 48), 58),
       (24.0, (10, 12, 40), 64)]


def luz(minutos: float) -> tuple[tuple[int, int, int], int, float]:
    """(cor da sombra, força, quanto o fundo já é o de noite 0-1) para um minuto do dia."""
    h = minutos / 60 % 24
    for (h0, c0, a0), (h1, c1, a1) in zip(LUZ, LUZ[1:]):
        if h0 <= h <= h1:
            f = (h - h0) / (h1 - h0)
            cor = c1 if not a0 else c0 if not a1 else tuple(round(x + (y - x) * f) for x, y in zip(c0, c1))
            noite = max(0.0, min(1.0, max((6.8 - h) / 1.3, (h - 17.6) / 1.6)))
            return cor, round(a0 + (a1 - a0) * f), noite
    return LUZ[0][1], LUZ[0][2], 1.0


def som_do_bairro(dia: int, hora: int) -> str | None:
    """O que se ouve lá fora nesta hora: um texto pequeno que sobe da janela e some."""
    return BAIRRO[hora][dia % 2] if hora in BAIRRO else None
