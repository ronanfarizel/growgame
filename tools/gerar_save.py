"""Gera um save na manhã de um dia: um bot joga até lá. Serve para testar um dia sem jogar tudo de novo.

    python tools/gerar_save.py --dia 4 --saida saves/save.json

Não troca um arquivo que já existe (a partida de alguém) sem --trocar.
"""
import argparse
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

import bot_7dias  # noqa: E402
from game import save  # noqa: E402
from game.config import WAKE_HOUR  # noqa: E402


class Chegou(BaseException):
    """Passa por fora do except do bot."""


def gerar(dia: int, saida: Path, seed: int = 77) -> Path:
    bot = bot_7dias.Bot(seed)
    passo = bot.g.step

    def step(evs, dt):
        passo(evs, dt)
        w = bot.gs.world
        if w.clock.day >= dia and w.clock.hour >= WAKE_HOUR and bot.g.scenes[-1] is bot.gs \
                and save.da_para_salvar(bot.g):
            raise Chegou
    bot.g.step = step
    try:
        bot.run()
    except Chegou:
        bot.gs.sync_world()
        return save.save(bot.gs.world, saida)
    raise SystemExit(f"O bot não chegou no dia {dia}: {bot.r.erro}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dia", type=int, default=4)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--trocar", action="store_true", help="troca o arquivo se ele já existir")
    a = ap.parse_args()
    if a.saida.exists() and not a.trocar:
        raise SystemExit(f"{a.saida} já existe. Use --trocar para trocar.")
    print(gerar(a.dia, a.saida))
