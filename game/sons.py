"""Efeitos sonoros curtos, gerados por código (nada de arquivo de som): porta, rega, DarkChat, moeda, correio,
tesoura e meta cumprida.

Cada som é montado uma vez, na primeira vez que toca, como uma lista de "notas" (frequência, duração, forma
de onda, volume). Sem placa de som (ou no teste sem janela), tudo vira silêncio sem erro.
"""
from __future__ import annotations

import array
import math
import random

import pygame

VOLUME = 0.35
_cache: dict[str, pygame.mixer.Sound | None] = {}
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
    "porta": [(95, 70, 0.09, "sen", 1.0, 30), (0, 0, 0.13, "sen", 0, 0), (95, 70, 0.09, "sen", 1.0, 30)],
    "trinco": [(0, 0, 0.03, "ruido", 0.5, 50), (0, 0, 0.08, "sen", 0, 0), (140, 90, 0.10, "sen", 0.6, 20)],
    "mochila": [(90, 50, 0.16, "sen", 0.9, 16), (0, 0, 0.10, "ruido", 0.3, 30)],
    "rega": [(0, 0, 0.55, "ruido", 0.35, 4)],
    "chat": [(880, 880, 0.06, "sq", 0.35, 8), (1320, 1320, 0.09, "sq", 0.35, 10)],
    "moeda": [(988, 988, 0.07, "sq", 0.35, 4), (1319, 1319, 0.28, "sq", 0.35, 9)],
    "correio": [(1568, 1568, 0.45, "sen", 0.6, 7)],
    "colher": [(0, 0, 0.05, "ruido", 0.6, 40), (0, 0, 0.06, "sen", 0, 0), (0, 0, 0.05, "ruido", 0.6, 40)],
    "zip": [(0, 0, 0.22, "ruido", 0.45, 6), (2400, 2400, 0.03, "sq", 0.15, 60)],
    "pedaco": [(0, 0, 0.04, "ruido", 0.5, 60)],
    "bip": [(1760, 1760, 0.06, "sq", 0.25, 10)],
    "bip_erro": [(330, 300, 0.14, "sq", 0.25, 6)],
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


def _sound(name: str) -> pygame.mixer.Sound | None:
    if name not in _cache:
        try:
            freq, _fmt, chans = pygame.mixer.get_init()
            mono = build(name, freq)
            data = array.array("h")
            for s in mono:
                data.extend([s] * chans)
            _cache[name] = pygame.mixer.Sound(buffer=data.tobytes())
        except (pygame.error, TypeError, ValueError):
            _cache[name] = None
    return _cache[name]


def play(name: str) -> None:
    if muted or name not in SONS or not _ready():
        return
    snd = _sound(name)
    if snd is not None:
        snd.play()


def for_message(msg: str) -> str | None:
    """Qual som combina com uma mensagem do jogo (aviso no HUD ou resposta de uma ação)."""
    if msg.startswith("Regou"):
        return "rega"
    if msg.startswith("Colheu"):
        return "colher"
    if "pagou" in msg or "aceitou" in msg or "Atravessador levou" in msg:
        return "moeda"
    if msg.startswith("Chegou"):
        return "correio"
    if "DarkChat" in msg or msg.startswith("Mensagem") or msg.startswith("Pedido feito"):
        return "chat"
    return None
