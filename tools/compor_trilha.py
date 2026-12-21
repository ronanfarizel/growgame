"""Compõe a trilha original do jogo por código (lo-fi de quarto) e grava em assets/trilha/*.wav.

Nada de amostra de ninguém: piano elétrico, baixo, bateria e chiado de vinil são sintetizados aqui, como os efeitos de
game/sons.py. Cada faixa fecha o laço sem emenda (o fim do último compasso cai no começo). Toca quando o jogador não
pôs músicas próprias na pasta musica/.

    python tools/compor_trilha.py            # grava as faixas
    python tools/compor_trilha.py --curto    # 4 compassos só (para testar rápido)
"""
from __future__ import annotations

import argparse
import math
import random
import struct
import sys
import wave
from pathlib import Path

RATE = 22050
SAIDA = Path(__file__).resolve().parents[1] / "assets" / "trilha"

# nome: (bpm, swing, acordes (notas MIDI), baixo (MIDI, uma por compasso), semente)
FAIXAS = {
    "quarto": (76, 0.58, [[57, 60, 64, 67], [50, 57, 60, 65], [55, 59, 62, 65], [48, 55, 59, 64]],
               [45, 38, 43, 36], 7),
    "madrugada": (68, 0.6, [[50, 57, 60, 64], [46, 53, 57, 62], [43, 50, 53, 58], [45, 52, 55, 61]],
                  [38, 34, 31, 33], 11),
}
COMPASSOS = 16          # 4 voltas da progressão


def hz(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _piano(f: float, dur: float, vel: float) -> list[float]:
    """Piano elétrico: seno + 2º harmônico, ataque macio, decaimento longo e um tremolo leve."""
    n = int(dur * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / 0.012) * math.exp(-2.2 * t)
        trem = 1 + 0.12 * math.sin(2 * math.pi * 4.5 * t)
        v = math.sin(2 * math.pi * f * t) + 0.35 * math.sin(4 * math.pi * f * t) * math.exp(-6 * t)
        out.append(v * env * trem * vel)
    return out


def _baixo(f: float, dur: float) -> list[float]:
    n = int(dur * RATE)
    return [(math.sin(2 * math.pi * f * i / RATE) + 0.2 * math.sin(4 * math.pi * f * i / RATE))
            * min(1.0, i / 200) * math.exp(-1.4 * i / RATE) * 0.55 for i in range(n)]


def _bumbo() -> list[float]:
    n = int(0.28 * RATE)
    out, fase = [], 0.0
    for i in range(n):
        t = i / RATE
        fase += (48 + 90 * math.exp(-28 * t)) / RATE
        out.append(math.sin(2 * math.pi * fase) * math.exp(-11 * t) * 0.9)
    return out


def _ruido(dur: float, decai: float, vol: float, rnd: random.Random, abafa: float) -> list[float]:
    n = int(dur * RATE)
    out, lp = [], 0.0
    for i in range(n):
        lp += (rnd.uniform(-1, 1) - lp) * abafa
        out.append(lp * math.exp(-decai * i / RATE) * vol)
    return out


def _soma(dst: list[float], src: list[float], at: int) -> None:
    """Soma src em dst a partir de at, dando a volta no fim (laço sem emenda)."""
    n = len(dst)
    for k, v in enumerate(src):
        dst[(at + k) % n] += v


def compor(nome: str, compassos: int = COMPASSOS) -> list[float]:
    bpm, swing, acordes, baixos, sem = FAIXAS[nome]
    rnd = random.Random(sem)
    beat = 60 / bpm
    total = int(compassos * 4 * beat * RATE)
    mix = [0.0] * total
    cache: dict = {}

    def tempo(compasso: int, oitavo: int) -> int:
        """Posição de um oitavo com swing (o 2º oitavo de cada tempo atrasa)."""
        tbeat, metade = divmod(oitavo, 2)
        frac = swing if metade else 0.0
        return int(((compasso * 4 + tbeat) + frac) * beat * RATE)

    bumbo = _bumbo()
    caixa = _ruido(0.18, 16, 0.45, rnd, 0.35)
    chimbal = _ruido(0.05, 60, 0.16, rnd, 0.8)
    for c in range(compassos):
        ac = acordes[c % len(acordes)]
        # acorde: no 1 e, às vezes, de novo no "e" do 3 (mais leve)
        for oit, vel in ((0, 0.16), (5, 0.10)) if c % 2 else ((0, 0.16),):
            for j, m in enumerate(ac):
                key = ("p", m, vel)
                if key not in cache:
                    cache[key] = _piano(hz(m), 3.2 * beat, vel)
                _soma(mix, cache[key], tempo(c, oit) + j * int(0.012 * RATE))      # um pouco "dedilhado"
        # baixo: tônica no 1, quinta no 3
        b = baixos[c % len(baixos)]
        for oit, m in ((0, b), (4, b + 7), (7, b + 12 if c % 4 == 3 else b)):
            key = ("b", m)
            if key not in cache:
                cache[key] = _baixo(hz(m), 1.6 * beat)
            _soma(mix, cache[key], tempo(c, oit))
        # bateria preguiçosa
        for oit in (0, 5) if c % 2 else (0, 3, 5):
            _soma(mix, bumbo, tempo(c, oit))
        for oit in (2, 6):
            _soma(mix, caixa, tempo(c, oit))
        for oit in range(8):
            if rnd.random() < 0.85:
                _soma(mix, [v * rnd.uniform(0.6, 1.0) for v in chimbal], tempo(c, oit))
    # chiado de vinil: estalos esparsos + chiado baixinho
    for i in range(total):
        mix[i] += rnd.uniform(-1, 1) * 0.006
    for _ in range(int(total / RATE * 3)):
        _soma(mix, _ruido(0.004, 400, rnd.uniform(0.05, 0.12), rnd, 0.9), rnd.randrange(total))
    # passa-baixa suave (som de fita) e normaliza com folga
    lp, saida = 0.0, []
    for v in mix[-2000:]:                    # aquece o filtro com o fim: o laço volta sem estalo
        lp += (v - lp) * 0.32
    for v in mix:
        lp += (v - lp) * 0.32
        saida.append(lp)
    pico = max(abs(v) for v in saida) or 1.0
    return [v / pico * 0.8 for v in saida]


def gravar(amostras: list[float], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in amostras))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--curto", action="store_true", help="4 compassos (teste)")
    ap.add_argument("--saida", default=str(SAIDA))
    a = ap.parse_args(argv)
    for nome in FAIXAS:
        am = compor(nome, 4 if a.curto else COMPASSOS)
        destino = Path(a.saida) / f"{nome}.wav"
        gravar(am, destino)
        print(f"{destino}: {len(am) / RATE:.1f} s, {destino.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    sys.exit(main())
