"""O síndico: bate na porta por causa do movimento (Ronan, 21/12: "tem que perturbar mais").

O movimento (world.market.heat) sobe a cada entrega que sai e baixa sozinho com as horas. Quanto maior, mais ele vem; e
desde a demissão ele passa pelo menos uma vez por dia. Ir até a porta é opcional: ignorado, deixa um bilhete e volta.
Estado em world.stats["sindico"]: {"last": hora da última visita, "n": visitas atendidas, "ate": até que hora ele espera}.
"""
from __future__ import annotations

HORAS = (9, 21)              # quando ele circula pelo prédio
ESPERA = 3                   # horas que ele fica batendo antes de largar o bilhete
MOVIMENTO = 30               # daqui para cima ele vem sempre que passa o intervalo
INTERVALO, INTERVALO_CALMO = 6, 20
TAXA = 10                    # a "taxa de portaria"
BILHETES = ("Bilhete por baixo da porta: \"VOLTO MAIS TARDE. Ass: Síndico.\"",
            "Outro bilhete do síndico. Esse tem três pontos de exclamação.",
            "Bilhete do síndico: \"SEI QUE O SENHOR ESTÁ AÍ.\"")
BATIDAS = ("O síndico tá na porta.", "Toc toc toc. O síndico de novo.", "Três batidas secas. Só pode ser o síndico.")


# As pistas do despejo (game/despejo.py): uma por dia, sem dizer o que vai acontecer
PISTAS = {
    5: ((("npc", "Só passei pra avisar que eu *protocolei* o senhor.", "neutro"), ("eu", "Protocolou o quê?", "sem_graca"),
         ("npc", "O *senhor*. Em três vias.", "desconfiado")),
        (("Posso ver?", "Não. É *sobre* o senhor, não é *para* o senhor.", "bravo"), ("Tá bom", "Está mesmo.", "neutro"))),
    6: ((("npc", "Mostrei o apartamento hoje cedo. Um casal. Gente fina, gostaram da janela.", "neutro"),
         ("eu", "Que apartamento?", "desconfiado"), ("npc", "Nenhum. Boa tarde.", "desconfiado")),
        (("Seu Nivaldo?", "Boa *tarde*.", "bravo"), ("...Boa tarde", "Educado. Uma pena.", "neutro"))),
    7: ((("npc", "Uma pergunta só. O senhor acorda que horas?", "neutro"), ("eu", "Sete.", "neutro"),
         ("npc", "Sete. *Ótimo*.", "desconfiado")),
        (("Ótimo por quê?", "Por nada. Durma bem. Guarde suas coisas, que o chão do prédio é *úmido*.", "neutro"),
         ("Por que o senhor quer saber?", "Organização. Chave, por exemplo, eu sempre trago cópia.", "desconfiado"))),
}


def estado(world) -> dict:
    return world.stats.setdefault("sindico", {"last": -99, "n": 0, "ate": None, "bilhetes": 0})


def na_porta(world) -> bool:
    return (world.stats.get("sindico") or {}).get("ate") is not None


def intervalo(world) -> int:
    """Horas entre uma visita e outra."""
    from game import casa
    return (2 if casa.tem(world, "olho_magico") else 1) * (INTERVALO if world.market.heat >= MOVIMENTO else INTERVALO_CALMO)


def tick(world, now: int) -> list[str]:
    from game import despejo, momentos, roteiro
    if despejo.feito(world):                                     # ele ficou no prédio antigo
        return []
    if na_porta(world):
        st = estado(world)
        if now < st["ate"] and not world.dormindo:
            return []
        st["ate"] = None
        st["bilhetes"] += 1
        return [BILHETES[(st["bilhetes"] - 1) % len(BILHETES)]]
    if world.dormindo or not HORAS[0] <= now % 24 <= HORAS[1] or momentos.na_porta(world) or world.pending_encounter \
            or not (roteiro.livre(world) or roteiro.etapa(world) in roteiro.ABERTAS):
        return []
    st = estado(world)
    if now - st["last"] < intervalo(world):
        return []
    st["last"], st["ate"] = now, now + ESPERA
    return [BATIDAS[st["n"] % len(BATIDAS)]]


def encontro(world):
    from game import momentos
    from game.encounters import Encounter, choice, say
    st = estado(world)
    n, saidas = st["n"], world.stats.get("saidas_hoje", [0, 0])
    hoje = saidas[1] if saidas[0] == world.clock.dia else 0
    st["ate"] = None
    dia = world.clock.dia
    de_novo = n == 2 and "sonho" not in world.stats              # a 2ª bronca da vaga (a do sonho) vem antes da pista do dia
    if de_novo and dia in PISTAS:
        st["last"] -= intervalo(world) - 4                       # e a pista vem mais tarde, no mesmo dia
    if dia in PISTAS and dia not in st.setdefault("pistas", []) and n > 0 and not de_novo:
        st["pistas"].append(dia)
        falas, respostas = PISTAS[dia]

        def responde(texto, pose):
            return lambda w: [say("npc", texto, pose)]
        return Encounter("sindico", "Seu Nivaldo (síndico)", "sindico", [
            *(say(q, t, p) for q, t, p in falas), {"choices": [choice(r, responde(t, p)) for r, t, p in respostas]}])
    st["n"] = n + 1

    def fim(*falas, mov: int = 0, grana: int = 0):
        def do(w):
            momentos._efeito(w, calor=mov, grana=grana)
            return list(falas)
        return do

    ele, eu = (lambda t, p="neutro": say("npc", t, p)), (lambda t, p="neutro": say("eu", t, p))
    sem = "" if world.inv.money >= TAXA else "falta grana"
    conta = f"Só hoje foram *{hoje}* entregas." if hoje > 1 else "É moto que chega, é moto que sai."
    def vaga(resposta, *falas, mov: int = 0, grana: int = 0):       # o que ele respondeu na 1ª vez volta na 2ª
        def do(w):
            estado(w)["vaga"] = resposta
            return fim(*falas, mov=mov, grana=grana)(w)
        return do

    def discute(*falas, mov: int = 0):                              # a discussão que vira sonho naquela noite (game/sonho.py)
        def do(w):
            w.stats.setdefault("sonho", "hoje")
            return fim(*falas, mov=mov)(w)
        return do

    if st.get("vaga") == "falou":
        lembra = choice("Eu já falei com ele, ele não vai parar mais lá", discute(
            ele("Ele está parado lá *agora*.", "bravo"), eu("(Eu falei por mensagem. Ele mandou um joinha.)", "sem_graca"),
            ele("Isso não fica assim. *Durma bem*.", "desconfiado"), mov=2))
    else:
        lembra = choice("Mas eu paguei a taxa", discute(
            ele("A taxa é da *portaria*. A vaga é da *dona Cida*.", "bravo"), eu("(Dez reais. Sem recibo.)", "sem_graca"),
            ele("Isso não fica assim. *Durma bem*.", "desconfiado"), mov=2))
    visitas = [
        ([ele("Boa tarde. Síndico. O senhor é o do atacadão, não é?"), eu("Era.", "sem_graca"),
          ele(f"Pois é. Notei um *movimento* nesta porta. {conta}", "desconfiado")],
         [choice("Vendo doce caseiro", fim(ele("Doce. Sei. Vou anotar: *doce*.", "desconfiado"), mov=-8)),
          choice("Que movimento?", fim(ele("Este que eu anotei aqui. Com horário.", "bravo"), mov=4))]),
        ([ele(f"O motoboy de novo. {conta}", "bravo"), ele("Ele para na vaga da dona Cida. A dona Cida não tem carro. É o princípio.")],
         [choice(f"Pagar a taxa de portaria (-$ {TAXA})", vaga("pagou", ele("Obrigado. Não tem recibo.", "desconfiado"), mov=-20, grana=-TAXA), not sem, sem),
          choice("Vou falar com ele", vaga("falou", ele("Fale. Eu tô de olho na câmera.", "desconfiado"), eu("(O prédio não tem câmera.)"), mov=-4))]),
        ([ele("De *novo*. O motoboy, na vaga da dona Cida.", "bravo"), ele("A dona Cida desceu pra ver. De *chinelo*.", "bravo")],
         [lembra, choice("Ela nem tem carro, seu Nivaldo", discute(
             ele("E se ela *comprar*?", "bravo"), eu("(...Ele tem um ponto.)", "sem_graca"),
             ele("Isso não fica assim. *Durma bem*.", "desconfiado"), mov=4))]),
        ([ele("A conta de água do prédio subiu. O senhor tá enchendo piscina?", "desconfiado"), eu("(Vaso. Tô enchendo vaso.)", "sem_graca")],
         [choice("Tomo muito banho", fim(ele("Não parece.", "desconfiado"), mov=-4)),
          choice("Deve ser a torneira pingando", fim(ele("Então conserte. Regulamento, artigo doze.", "bravo"), mov=-6))]),
        ([ele("Assembleia na quinta. A pauta tem um item só."), eu("Qual?"), ele("O *senhor*.", "bravo")],
         [choice("Vou estar lá", fim(ele("Leve cadeira. Não tem para todo mundo.", "neutro"), mov=-6)),
          choice("Quinta eu não posso", fim(ele("Conveniente. Vou anotar: *conveniente*.", "desconfiado"), mov=4))]),
        ([ele("Contei os passos na escada. São *quarenta e dois* por entrega.", "desconfiado"), ele("O corrimão foi pintado em março.", "bravo")],
         [choice(f"Ajudar na tinta (-$ {TAXA})", fim(ele("Agora sim. Isso é ser *condômino*.", "neutro"), mov=-20, grana=-TAXA), not sem, sem),
          choice("O senhor conta passos?", fim(ele("Alguém tem que contar.", "bravo"), mov=2))]),
        ([ele("Vim avisar que hoje eu não vim reclamar."), eu("Que bom."), ele("Amanhã eu venho.", "desconfiado")],
         [choice("Combinado", fim(ele("Nove e pouco. Não durma.", "neutro"), mov=-4)),
          choice("Precisa mesmo?", fim(ele("O prédio não se vigia sozinho.", "bravo")))]),
        ([ele("O elevador parou no seu andar *nove* vezes hoje.", "desconfiado"), eu("O elevador tá quebrado."), ele("Por isso mesmo.", "bravo")],
         [choice("Deve ser o vento", fim(ele("Vento não aperta botão. Vou anotar: *vento*.", "desconfiado"), mov=-4)),
          choice("Vou usar a escada", fim(ele("De meia. O piso é encerado.", "neutro"), mov=-6))]),
        ([ele("O senhor viu dois gatos por aqui? Animal no prédio é *artigo sete*.", "desconfiado")],
         [choice("Nunca vi gato", fim(ele("Tem pelo na sua calça.", "desconfiado"), mov=-2)),
          choice("São da Dona Marta", fim(ele("Então deixa. Com a Dona Marta eu não mexo.", "sem_graca"), mov=-6))]),
        ([ele("Fiz um *gráfico* das motos. Tá no mural, ao lado do extintor."), eu("O senhor fez um gráfico?", "sem_graca"),
          ele("Em *três* cores.", "neutro")],
         [choice("Ficou bonito", fim(ele("...Obrigado. Ninguém tinha comentado.", "neutro"), mov=-10)),
          choice("Podia usar menos cor", fim(ele("Vou fazer outro. Só com o *senhor*.", "bravo"), mov=4))]),
        ([ele("Tem uma luz forte na sua janela, de madrugada.", "desconfiado")],
         [choice("Eu durmo de luz acesa", fim(ele("Nessa idade?", "desconfiado"), mov=-4)),
          choice("É a TV", fim(ele("Que programa é esse que não pisca?", "desconfiado"), mov=-2))]),
        ([ele("O interfone tocou aqui em casa. Era *pro senhor*.", "bravo"), eu("E quem era?"), ele("Um tal de Antonio. Muito educado.", "neutro")],
         [choice(f"Pagar o interfone (-$ {TAXA})", fim(ele("Vai pro fundo de reserva. O fundo sou eu.", "neutro"), mov=-20, grana=-TAXA), not sem, sem),
          choice("Foi engano", fim(ele("Ele me chamou de piá. Engano nenhum.", "bravo"), mov=2))]),
        ([ele("Hoje eu fiquei na portaria o dia todo. O dia *todo*."), eu("E aí?"), ele("Fez frio.", "sem_graca")],
         [choice("Oferecer um café", fim(ele("Sem açúcar. Isso não muda nada, viu?", "neutro"), mov=-10)),
          choice("Amanhã esquenta", fim(ele("Vou levar uma manta. E o caderno.", "desconfiado"), mov=-2))]),
    ]
    falas, escolhas = visitas[n if n < len(visitas) else 1 + (n - 1) % (len(visitas) - 1)]      # a apresentação é uma vez só
    return Encounter("sindico", "Seu Nivaldo (síndico)", "sindico", [*falas, {"choices": escolhas}])
