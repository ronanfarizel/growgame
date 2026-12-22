"""Compõe a música da cena da chama (game/chama.py) por código e grava em assets/trilha/cena/chama_*.wav.

Melodia original, instrumentos sintetizados aqui, como em tools/compor_trilha.py. `calma` (piano sozinho, fecha o laço) toca até o
quadro de impacto; `volta` (bateria, baixo, cordas e metais) entra nele e dura o resto da cena.

    python tools/compor_chama.py
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compor_trilha import RATE, SAIDA, _bumbo, _piano, _ruido, gravar, hz  # noqa: E402

BPM = 144
BEAT = 60 / BPM
# acordes da virada (MIDI), um por compasso: sobe de ré menor para fá maior e termina aberto
ACORDES = [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [50, 57, 62, 65],
           [46, 53, 58, 62], [48, 55, 60, 64], [53, 60, 65, 69], [48, 55, 60, 67],
           [46, 53, 58, 65], [48, 55, 60, 67], [50, 57, 62, 69], [53, 60, 65, 72],
           [46, 58, 65, 70], [48, 60, 67, 72], [53, 60, 65, 69], [53, 60, 65, 69]]
# melodia: (tempo em batidas, nota, duração em batidas)
MELODIA = [(0, 74, 1.5), (1.5, 77, .5), (2, 81, 2), (4, 79, 1), (5, 77, 1), (6, 74, 2), (8, 76, 1.5), (9.5, 79, .5), (10, 84, 2), (12, 81, 3),
           (16, 82, 1.5), (17.5, 81, .5), (18, 77, 2), (20, 79, 1.5), (21.5, 81, .5), (22, 84, 2), (24, 86, 1.5), (25.5, 84, .5), (26, 81, 2),
           (28, 79, 2), (30, 81, 1), (31, 82, 1), (32, 86, 2), (34, 82, 1), (35, 86, 1), (36, 88, 2), (38, 84, 2), (40, 89, 2), (42, 86, 1),
           (43, 89, 1), (44, 91, 3), (47, 89, 1), (48, 94, 3), (51, 91, 1), (52, 91, 2), (54, 88, 2), (56, 89, 8)]


def _soma(dst, src, at: int, vol: float = 1.0) -> None:
    fim = min(len(dst), at + len(src))
    for k in range(at, fim):
        dst[k] += src[k - at] * vol


def _serra(f: float, dur: float, ataque: float, solta: float, brilho: float) -> list[float]:
    """Cordas e metais: duas serras desafinadas com passa-baixa que abre no ataque, e vibrato que chega depois."""
    n = int(dur * RATE)
    a, b, lp, out = 0.0, 0.33, 0.0, []
    for i in range(n):
        t = i / RATE
        vib = 1 + 0.004 * math.sin(math.tau * 5.6 * t) * min(1.0, t / 0.35)
        a = (a + f * vib / RATE) % 1.0
        b = (b + f * 1.006 * vib / RATE) % 1.0
        env = min(1.0, t / ataque) * min(1.0, (dur - t) / solta)
        lp += ((a + b - 1.0) - lp) * min(0.9, brilho * (0.5 + 0.5 * env))
        out.append(lp * env)
    return out


def calma() -> list[float]:
    """Piano esparso em ré menor, 24 s, com um grave de fundo que respira."""
    seg = 3.0
    comp = [([50, 57], [(0, 65), (1.5, 64)]), ([46, 53], [(0, 62), (1.5, 57)]), ([43, 50], [(0, 58), (1.5, 62)]), ([45, 52], [(0, 61), (1.5, 64)]),
            ([50, 57], [(0, 69), (1.5, 65)]), ([46, 53], [(0, 65), (1.0, 62), (2.0, 65)]), ([48, 55], [(0, 67), (1.5, 64)]), ([45, 52], [(0, 61), (1.5, 57)])]
    n = int(seg * len(comp) * RATE)
    mix = [0.0] * n
    for c, (graves, notas) in enumerate(comp):
        t0 = c * seg
        for m in graves:
            for k, v in enumerate(_piano(hz(m), 3.4, 0.20)):
                mix[(int(t0 * RATE) + k) % n] += v
        for quando, m in notas:
            for k, v in enumerate(_piano(hz(m), 2.6, 0.30)):
                mix[(int((t0 + quando) * RATE) + k) % n] += v
    for i in range(n):
        mix[i] += 0.05 * math.sin(math.tau * 36.75 * i / RATE) * (0.6 + 0.4 * math.sin(math.tau * i / n * 4))
    return mix


def volta() -> list[float]:
    rnd = random.Random(5)
    n = int((len(ACORDES) * 4 * BEAT + 1.0) * RATE)
    mix = [0.0] * n
    bumbo, caixa = _bumbo(), _ruido(0.22, 13, 1.0, rnd, 0.5)
    chimbal, prato = _ruido(0.05, 60, 0.5, rnd, 0.9), _ruido(2.2, 1.8, 0.9, rnd, 0.85)
    tom = {f: [math.sin(math.tau * f * (1 + 0.6 * math.exp(-t / RATE * 22)) * t / RATE) * math.exp(-9 * t / RATE) for t in range(int(.3 * RATE))] for f in (150, 115, 85)}
    cache: dict = {}

    def nota(m, dur, ataque, solta, brilho):
        ch = (m, round(dur, 3), brilho)
        if ch not in cache:
            cache[ch] = _serra(hz(m), dur, ataque, solta, brilho)
        return cache[ch]

    for c, ac in enumerate(ACORDES):
        at = lambda b, c=c: int((c * 4 + b) * BEAT * RATE)          # noqa: E731
        for m in ac:                                               # cordas seguradas
            _soma(mix, nota(m + 12, 4 * BEAT, 0.05, 0.12, 0.16), at(0), 0.075)
        for k in range(8):                                         # baixo em colcheias, com a oitava
            _soma(mix, nota(ac[0] - 12 + (12 if k in (3, 6) else 0), BEAT * 0.46, 0.005, 0.04, 0.11), at(k / 2), 0.30)
        for k, m in enumerate((ac[1], ac[2], ac[3], ac[2]) * 2):  # o motor: arpejo de cordas
            _soma(mix, nota(m + 12, BEAT * 0.40, 0.005, 0.06, 0.28), at(k / 2), 0.055)
        for b in (0, 1.5, 2, 3.5) if c % 2 else (0, 0.5, 2, 2.5):
            _soma(mix, bumbo, at(b), 0.60)
        for b in (1, 3):
            _soma(mix, caixa, at(b), 0.42)
        for k in range(8):
            _soma(mix, chimbal, at(k / 2), 0.20 if k % 2 else 0.12)
        if c % 4 == 0:
            _soma(mix, prato, at(0), 0.42)
        if c % 4 == 3:
            for k, f in enumerate((150, 150, 115, 115, 85, 85)):
                _soma(mix, tom[f], at(2.5 + k * 0.25), 0.40)
    for quando, m, dur in MELODIA:                                 # metais em oitava
        p = int(quando * BEAT * RATE)
        _soma(mix, nota(m, dur * BEAT * 0.96, 0.02, 0.06, 0.34), p, 0.17)
        _soma(mix, nota(m - 12, dur * BEAT * 0.96, 0.02, 0.06, 0.24), p, 0.13)
    return mix


def _fecha(mix: list[float], solta: float = 0.0) -> list[float]:
    """Satura de leve (cola os instrumentos), normaliza e, se pedir, some no fim."""
    pico = max(abs(v) for v in mix) or 1.0
    out = [math.tanh(1.5 * v / pico) / math.tanh(1.5) * 0.85 for v in mix]
    k = int(solta * RATE)
    for i in range(k):
        out[-1 - i] *= i / k
    return out


if __name__ == "__main__":
    for nome, am in (("calma", _fecha(calma())), ("volta", _fecha(volta(), 0.8))):
        gravar(am, SAIDA / "cena" / f"chama_{nome}.wav")
        print(f"chama_{nome}: {len(am) / RATE:.1f} s, pico {max(map(abs, am)):.2f}, rms {(sum(v * v for v in am) / len(am)) ** .5:.2f}")
