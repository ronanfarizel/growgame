"""Contatos do DarkChat (Vitin, Antonio, Atravessador Sinistro): conversas que não são pedido.

Python puro (sem pygame). Estado em world.contatos[id]:
- chat: [[hora absoluta, quem, texto]] (quem = "eu", "ele" ou "info"), como as conversas de pedido;
- lido: quantas mensagens já foram vistas;
- fila: o que o contato ainda vai "digitar". Chega uma por vez, com segundos(...) de intervalo e um
  "digitando...", com o PC aberto ou fechado e em qualquer conversa (Digitacao, chamada pelo quarto e pelo PC). Entradas especiais da fila rodam na hora em que chegam:
  ["show", id] mostra outro contato, ["fim", flag] marca um passo
  do roteiro (game/roteiro.py);
- on: o contato já aparece na lista.

O que o Ronnie pode mandar para cada um depende do roteiro: options() e send() perguntam para game/roteiro.py.
"""
from __future__ import annotations

TYPING_MIN, TYPING_LETRA, TYPING_MAX = 1.2, 0.03, 4.0    # segundos: base + por letra, até o teto

INFO = {
    "vitin": {"nome": "Vitin", "cor": "#5a7a2a", "sub": "parceiro do atacadão"},
    "antonio": {"nome": "Antonio", "cor": "#3a6a8c", "sub": "motoboy · leva o corre por $ 30 a corrida"},
    "atravessador": {"nome": "Atravessador Sinistro", "cor": "#55504a",
                     "sub": "paga um terço · 1 vez por dia"},
}
ORDEM = ["vitin", "antonio", "atravessador"]


def new_state() -> dict:
    return {cid: {"chat": [], "lido": 0, "fila": [], "on": False} for cid in INFO}


def get(world, cid: str) -> dict:
    return world.contatos[cid]


def nome(cid: str) -> str:
    return INFO[cid]["nome"]


def visible(world) -> list[str]:
    return [cid for cid in ORDEM if world.contatos[cid]["on"]]


def show(world, cid: str) -> None:
    world.contatos[cid]["on"] = True


def eu(world, cid: str, text: str) -> None:
    """O Ronnie manda uma mensagem (aparece na hora)."""
    c = world.contatos[cid]
    c["chat"].append([world.abs_hour, "eu", text])
    c["lido"] = len(c["chat"])


def ele(world, cid: str, *entries) -> None:
    """O contato vai responder: textos (str) ou entradas especiais (listas) entram na fila de digitação."""
    c = world.contatos[cid]
    for e in entries:
        c["fila"].append(["ele", e] if isinstance(e, str) else list(e))


def info(world, cid: str, text: str) -> None:
    world.contatos[cid]["fila"].append(["info", text])


def _run(world, entry: list) -> bool:
    """Roda uma entrada da fila. True se ela virou mensagem na conversa (conta como uma "digitada")."""
    from game import roteiro
    kind = entry[0]
    if kind == "show":
        show(world, entry[1])
        world.events.append(f"Contato novo no DarkChat: {nome(entry[1])}")
        return False
    if kind == "dica":                        # save antigo: as dicas em placa saíram do jogo
        return False
    if kind == "fim":
        roteiro.flag(world, entry[1])
        return False
    return True


def segundos(world, cid: str) -> float:
    """Quanto o contato demora "digitando" a próxima mensagem: mensagem longa demora mais (e dá para ler a anterior)."""
    txt = next((e[1] for e in world.contatos[cid]["fila"] if e[0] in ("ele", "info")), None)
    return 0.4 if txt is None else min(TYPING_MAX, TYPING_MIN + TYPING_LETRA * len(txt))


def pop(world, cid: str) -> bool:
    """Chega a próxima mensagem da fila (as especiais antes dela rodam junto). True se apareceu uma mensagem."""
    c = world.contatos[cid]
    while c["fila"]:
        entry = c["fila"].pop(0)
        if _run(world, entry):
            c["chat"].append([world.abs_hour, entry[0], entry[1]])
            while c["fila"] and c["fila"][0][0] in ("show", "dica", "fim"):   # especiais logo depois: já rodam
                _run(world, c["fila"].pop(0))
            return True
    return False


class Digitacao:
    """O relógio de quem está digitando: cada contato tem o seu, então ninguém espera o Ronnie abrir a conversa."""

    def __init__(self) -> None:
        self.t: dict[str, float] = {}

    def passo(self, world, dt: float) -> list[str]:
        """Anda o tempo e devolve de quem chegou mensagem agora."""
        chegou = []
        for cid in ORDEM:
            if not world.contatos[cid]["fila"]:
                self.t.pop(cid, None)
                continue
            self.t[cid] = self.t.get(cid, 0.0) + dt
            if self.t[cid] >= segundos(world, cid):
                self.t[cid] = 0.0
                if pop(world, cid):
                    chegou.append(cid)
        return chegou

    def zera(self, cid: str) -> None:
        self.t[cid] = 0.0

    def apressa(self, cid: str) -> bool:
        """Clicou para a próxima chegar já. Só depois de um instante, para não engolir a que acabou de chegar."""
        if self.t.get(cid, 0.0) <= 0.4:
            return False
        self.t[cid] = TYPING_MAX
        return True


def flush(world, cid: str | None = None) -> None:
    """Entrega a fila inteira de uma vez (fora do PC, no bot e nos testes)."""
    for k in ([cid] if cid else list(world.contatos)):
        while world.contatos[k]["fila"]:
            pop(world, k)


def typing(world, cid: str) -> bool:
    return any(e[0] in ("ele", "info") for e in world.contatos[cid]["fila"])


def unread(world, cid: str) -> int:
    c = world.contatos[cid]
    return len(c["chat"]) - c["lido"]             # só o que já chegou: o que ele ainda digita não conta


def total_unread(world) -> int:
    """Quantas conversas têm mensagem que o Ronnie não leu."""
    return sum(unread(world, cid) > 0 for cid in visible(world))


def last(world, cid: str) -> list | None:
    c = world.contatos[cid]
    return c["chat"][-1] if c["chat"] else None


def options(world, cid: str) -> list[dict]:
    """O que dá para mandar agora: [{"key", "label", "ok", "why"}]."""
    if typing(world, cid):
        return []
    from game import momentos, roteiro
    return momentos.opcoes(world, cid) + roteiro.opcoes(world, cid)


def send(world, cid: str, key: str) -> str:
    from game import momentos, roteiro
    if key.startswith(momentos.PREFIXO):
        return momentos.responder(world, cid, key)
    return roteiro.enviar(world, cid, key)
