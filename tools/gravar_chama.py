r"""Grava a cena da chama (game/chama.py) em mp4, com a trilha e os efeitos. Precisa de um ffmpeg.

    .venv\Scripts\python tools\gravar_chama.py saida.mp4 --ffmpeg C:\caminho\ffmpeg.exe [--codec libx264]
"""
from __future__ import annotations

import argparse
import array
import os
import subprocess
import sys
import wave
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("saida")
ap.add_argument("--ffmpeg", default="ffmpeg")
ap.add_argument("--codec", default="libx264")
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--wav", default="", help="guarda também a mixagem aqui")
a = ap.parse_args()
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import pygame  # noqa: E402

from game import chama, historia, sons  # noqa: E402
from main import Game  # noqa: E402

RATE = 22050
g = Game(headless=True)
historia.keycap = lambda _k: pygame.Surface((1, 1), pygame.SRCALPHA)       # no vídeo não tem tecla para apertar
g.scenes[0].world.divida["multa"] = 3957
falas = chama.falas(g.scenes[0].world)
total = sum(d for _n, d, _f, _s in chama.BATIDAS)

# ---------- som: as mesmas entradas e volumes da cena
mix = [0.0] * int(total * RATE)


def soma(am, ini: float, vol: float, ate: float = total, repete: bool = False) -> None:
    p, fim = int(ini * RATE), min(len(mix), int(ate * RATE))
    for k in range(fim - p if repete else min(fim - p, len(am))):
        mix[p + k] += am[k % len(am)] * vol


inicio, t = [], 0.0
for _n, d, _f, _s in chama.BATIDAS:
    inicio.append(t)
    t += d
trocas = [(inicio[i], chama.TRILHA[n]) for i, (n, *_r) in enumerate(chama.BATIDAS) if n in chama.TRILHA] + [(total, None)]
for (ini, faixa), (fim, _x) in zip(trocas, trocas[1:]):
    if faixa:
        with wave.open(str(RAIZ / "assets" / "trilha" / "cena" / f"chama_{faixa}.wav")) as w:
            soma(array.array("h", w.readframes(w.getnframes())), ini, 0.55, fim, faixa == "calma")
for ini, (_n, _d, _f, toques) in zip(inicio, chama.BATIDAS):
    for quando, som in toques:
        soma(sons.build(som, RATE), ini + quando, 1.0)
k = min(1.0, 31000 / max(1.0, max(map(abs, mix))))
wav = Path(a.saida).with_suffix(".tmp.wav")
with wave.open(str(wav), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
    w.writeframes(array.array("h", (int(v * k) for v in mix)).tobytes())

# ---------- imagem
extra = ["-crf", "17", "-preset", "veryfast", "-tune", "animation"] if a.codec == "libx264" else ["-b:v", "14M"]
p = subprocess.Popen([a.ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{chama.W}x{chama.H}", "-r", str(a.fps),
                      "-i", "-", "-i", str(wav), "-vf", "scale=1920:1080:flags=neighbor,format=yuv420p", "-c:v", a.codec, *extra, "-threads", "3",
                      "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", a.saida], stdin=subprocess.PIPE)
tela, i = pygame.Surface((chama.W, chama.H)), 0
n = int(total * a.fps)
for q in range(n):
    t = q / a.fps
    while i + 1 < len(inicio) and t >= inicio[i + 1]:
        i += 1
    nome, dur, _f, _s = chama.BATIDAS[i]
    local = t - inicio[i]
    chama.quadro(tela, nome, local, dur)
    if falas[i]:
        historia.legenda(tela, falas[i], min(1.0, max(0.0, local - 0.15) / 0.25))
    p.stdin.write(pygame.image.tobytes(tela, "RGB"))
p.stdin.close()
r = p.wait()
wav.replace(a.wav) if a.wav else wav.unlink()
print(f"{a.saida}: {n} quadros, {total:.1f} s, ffmpeg {r}")
sys.exit(r)
