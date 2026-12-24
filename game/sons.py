"""Efeitos sonoros curtos, gerados por código (só os EFEITOS das cenas são arquivo): porta, rega, DarkChat, moeda, correio,
tesoura e meta cumprida.

Cada som é montado uma vez, na primeira vez que toca, como uma lista de "notas" (frequência, duração, forma
de onda, volume). Sem placa de som (ou no teste sem janela), tudo vira silêncio sem erro.
"""
from __future__ import annotations

import array
import math
import random
from pathlib import Path

import pygame

VOLUME = 0.35
_cache: dict[tuple[str, float], pygame.mixer.Sound | None] = {}
TONS = (0.94, 1.0, 1.06)        # cada som toca num destes tons, nunca o mesmo duas vezes seguidas (cansa menos)
_ultimo_tom: dict[str, float] = {}
_ok: bool | None = None
muted = False


def _ready() -> bool:
    global _ok
    if _ok is None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            _ok = pygame.mixer.get_init() is not None
        except pygame.error:
            _ok = False
    return bool(_ok)


def _wave(kind: str, phase: float, rnd: random.Random) -> float:
    if kind == "sq":
        return 1.0 if phase % 1.0 < 0.5 else -1.0
    if kind == "tri":
        p = phase % 1.0
        return 4 * p - 1 if p < 0.5 else 3 - 4 * p
    if kind == "ruido":
        return rnd.uniform(-1, 1)
    return math.sin(math.tau * phase)


# nota: (frequência inicial, frequência final, segundos, forma, volume, decaimento); freq 0 = pausa
SONS = {
    # uma batida de nó de dedo na madeira: estalo seco + corpo médio (grave puro some em caixa de notebook)
    "porta": [(0, 0, 0.007, "ruido", 1.0, 20), (430, 230, 0.05, "tri", 1.0, 34), (190, 120, 0.09, "sen", 0.8, 28)],
    "trinco": [(0, 0, 0.03, "ruido", 0.5, 50), (0, 0, 0.08, "sen", 0, 0), (140, 90, 0.10, "sen", 0.6, 20)],
    "interruptor": [(0, 0, 0.006, "ruido", 0.8, 40), (900, 520, 0.05, "tri", 0.5, 60)],      # um clique seco
    "mochila": [(90, 50, 0.16, "sen", 0.9, 16), (0, 0, 0.10, "ruido", 0.3, 30)],
    "rega": [(0, 0, 0.55, "ruido", 0.35, 4)],
    "terra": [(0, 0, 0.14, "ruido", 0.35, 16), (95, 50, 0.10, "sen", 0.6, 18)],      # um punhado caindo no vaso
    "varre": [(0, 0, 0.28, "ruido", 0.5, 7)],                    # uma passada da vassoura
    "fogao": [(0, 0, 0.012, "ruido", 0.6, 50), (0, 0, 0.09, "sen", 0, 0), (0, 0, 0.012, "ruido", 0.5, 50), (0, 0, 0.22, "ruido", 0.2, 9)],
    "borbulha": [(190, 260, 0.05, "sen", 0.22, 10), (0, 0, 0.05, "sen", 0, 0), (230, 320, 0.05, "sen", 0.2, 10), (0, 0, 0.07, "sen", 0, 0),
                 (170, 240, 0.05, "sen", 0.2, 10)],
    "gole": [(320, 170, 0.09, "sen", 0.5, 9), (0, 0, 0.05, "sen", 0, 0), (260, 140, 0.10, "sen", 0.4, 9)],
    "esfrega": [(0, 0, 0.07, "ruido", 0.2, 14), (0, 0, 0.03, "sen", 0, 0), (0, 0, 0.07, "ruido", 0.16, 14)],
    "enxagua": [(0, 0, 0.26, "ruido", 0.2, 5)],
    "tim": [(2100, 2080, 0.16, "sen", 0.28, 14)],
    "coberta": [(0, 0, 0.16, "ruido", 0.22, 5), (0, 0, 0.06, "sen", 0, 0), (0, 0, 0.30, "ruido", 0.3, 3)],
    "dichava": [(0, 0, 0.09, "ruido", 0.26, 26)],
    "isqueiro": [(0, 0, 0.012, "ruido", 0.6, 60), (0, 0, 0.05, "sen", 0, 0), (0, 0, 0.16, "ruido", 0.22, 14)],
    "sopro": [(0, 0, 0.5, "ruido", 0.13, 3)],
    "chat": [(880, 880, 0.06, "sq", 0.35, 8), (1320, 1320, 0.09, "sq", 0.35, 10)],
    "moeda": [(988, 988, 0.07, "sq", 0.35, 4), (1319, 1319, 0.28, "sq", 0.35, 9)],
    "correio": [(1568, 1568, 0.45, "sen", 0.6, 7)],
    "colher": [(0, 0, 0.05, "ruido", 0.6, 40), (0, 0, 0.06, "sen", 0, 0), (0, 0, 0.05, "ruido", 0.6, 40)],
    "zip": [(0, 0, 0.22, "ruido", 0.45, 6), (2400, 2400, 0.03, "sq", 0.15, 60)],
    "pedaco": [(0, 0, 0.07, "ruido", 0.5, 45)],
    "bip": [(1760, 1760, 0.06, "sq", 0.25, 10)],
    "miau": [(620, 980, 0.12, "tri", 0.45, 3), (980, 520, 0.24, "tri", 0.45, 5)],
    "brota": [(392, 392, 0.09, "tri", 0.4, 5), (587, 587, 0.22, "tri", 0.4, 7)],   # planta mudou de fase (suave)
    "bip_erro": [(330, 300, 0.14, "sq", 0.25, 6)],
    # a cena da chama (game/chama.py)
    "coracao": [(72, 44, 0.13, "sen", 1.0, 14), (0, 0, 0.09, "sen", 0, 0), (62, 40, 0.18, "sen", 0.8, 13)],
    "brilho": [(1319, 1319, 0.06, "sen", 0.4, 6), (1760, 1760, 0.06, "sen", 0.4, 6), (2637, 2637, 0.5, "sen", 0.4, 7)],
    "chama": [(0, 0, 0.9, "ruido", 0.9, 3)],
    "tensao": [(110, 880, 0.85, "tri", 0.5, 0.2)],
    "impacto": [(0, 0, 0.03, "ruido", 1.0, 8), (120, 32, 0.6, "sen", 1.0, 5)],
    "meta": [(523, 523, 0.07, "tri", 0.6, 3), (659, 659, 0.07, "tri", 0.6, 3), (784, 784, 0.07, "tri", 0.6, 3),
             (1047, 1047, 0.25, "tri", 0.6, 6)],
}


def build(name: str, rate: int = 22050) -> array.array:
    """Amostras 16 bits mono do som (sem pygame: dá para testar)."""
    rnd = random.Random(len(name))
    out = array.array("h")
    for f0, f1, dur, kind, vol, decay in SONS[name]:
        n = int(dur * rate)
        phase, lp = 0.0, 0.0
        for i in range(n):
            t = i / rate
            f = f0 + (f1 - f0) * i / max(1, n)
            phase += f / rate
            v = _wave(kind, phase, rnd)
            if kind == "ruido":                  # ruído abafado (passa-baixa simples)
                lp += (v - lp) * 0.25
                v = lp * 2.2
            env = math.exp(-decay * t) * min(1.0, i / (rate * 0.004) + 0.001) * min(1.0, (n - i) / (rate * 0.004))
            out.append(int(max(-1.0, min(1.0, v * vol * env)) * 32767 * VOLUME))
    return out


def tom(mono: array.array, fator: float) -> array.array:
    """Mesmo som mais agudo (fator > 1) ou mais grave, lendo as amostras em outra velocidade."""
    if fator == 1.0:
        return mono
    return array.array("h", (mono[int(i * fator)] for i in range(int(len(mono) / fator))))


_mono: dict = {}                 # o som base, antes de mudar o tom


def aquecer() -> None:
    """Gera todos os sons na abertura, em segundo plano: gerar na hora de tocar engasgava o quadro (~30 ms cada)."""
    import threading
    if _ready():
        threading.Thread(target=lambda: [_sound(n, f) for n in SONS for f in TONS], daemon=True).start()


def _sound(name: str, fator: float = 1.0) -> pygame.mixer.Sound | None:
    if (name, fator) not in _cache:
        try:
            freq, _fmt, chans = pygame.mixer.get_init()
            if name not in _mono:
                _mono[name] = build(name, freq)
            mono = tom(_mono[name], fator)
            data = array.array("h")
            for s in mono:
                data.extend([s] * chans)
            _cache[(name, fator)] = pygame.mixer.Sound(buffer=data.tobytes())
        except (pygame.error, TypeError, ValueError):
            _cache[(name, fator)] = None
    return _cache[(name, fator)]


# gravações de verdade (assets/trilha/efeito, CC0, ver LEIA.md lá): nome -> volume. "grave" e "explosao", das cenas fortes, o Ronan
# escolheu de ouvido; as outras são da abertura (game/abertura.py)
PASTA = Path(__file__).resolve().parent.parent / "assets" / "trilha" / "efeito"
EFEITOS = {"grave": 0.48, "explosao": 0.69, "caixa": 0.7, "suspiro": 0.42, "sino": 0.32, "porta_elevador": 0.42, "onibus": 0.5, "cabine": 0.42,
           **{f"bota_{i}": 0.3 for i in range(4)}, **{f"tenis_{i}": 0.34 for i in range(4)}}
_ambiente: str | None = None        # o som contínuo que está tocando
_arquivo: dict[str, pygame.mixer.Sound | None] = {}


def _efeito(name: str) -> pygame.mixer.Sound | None:
    if name not in _arquivo:
        try:
            _arquivo[name] = pygame.mixer.Sound(str(PASTA / f"{name}.wav"))
            _arquivo[name].set_volume(EFEITOS[name])
        except (pygame.error, OSError):
            _arquivo[name] = None
    return _arquivo[name]


def carregar_efeitos() -> None:
    """Lê os arquivos antes da cena, para não engasgar no meio dela."""
    if not muted and _ready():
        for n in EFEITOS:
            _efeito(n)


def ambiente(name: str | None, some_ms: int = 400) -> None:
    """Som de fundo que fica dando a volta (o motor do ônibus) até trocar por outro ou por None."""
    global _ambiente
    if muted:
        name = None
    if name == _ambiente:
        return
    velho = _arquivo.get(_ambiente) if _ambiente else None
    if velho is not None:
        velho.fadeout(some_ms)
    _ambiente = name
    snd = _efeito(name) if name and _ready() else None
    if snd is not None:
        snd.play(loops=-1, fade_ms=350)


def calar_efeitos(some_ms: int = 0) -> None:
    for snd in _arquivo.values():
        if snd is not None:
            snd.fadeout(some_ms) if some_ms else snd.stop()


def escolher_tom(name: str) -> float:
    fator = random.choice([t for t in TONS if t != _ultimo_tom.get(name)])
    _ultimo_tom[name] = fator
    return fator


def play(name: str) -> None:
    if name in EFEITOS:                          # sempre no mesmo tom: é a assinatura da cena
        snd = None if muted or not _ready() else _efeito(name)
        if snd is not None:
            snd.play()
        return
    if muted or name not in SONS or not _ready():
        return
    snd = _sound(name, escolher_tom(name))
    if snd is not None:
        snd.play()


def nota(name: str, fator: float) -> None:
    """O mesmo som num tom escolhido: para uma sequência que sobe (game/poda.py)."""
    if not muted and name in SONS and _ready() and (snd := _sound(name, fator)) is not None:
        snd.play()


def for_message(msg: str) -> str | None:
    """Qual som combina com uma mensagem do jogo (aviso no HUD ou resposta de uma ação)."""
    if msg.startswith("Regou"):
        return "rega"
    if msg.startswith("Colheu"):
        return "colher"
    if "pagou" in msg or "aceitou" in msg or "Atravessador levou" in msg:
        return "moeda"
    if msg.startswith("Vaso no lugar") or " no vaso." in msg:
        return "mochila"
    if msg.startswith("Chegou"):
        return "correio"
    if "DarkChat" in msg or msg.startswith("Mensagem") or msg.startswith("Pedido feito"):
        return "chat"
    return None
