r"""Converte a folha de ícones do PC e das contas (BRIEFING_APPS_PC.md) em PNGs de 24x24.

Uso:
    .venv\Scripts\python tools\icones_pc.py <pasta com icones_pc.png>

Mesma folha 4x3 dos ícones da Loja (tools/icones_loja.py faz o recorte): os 3 primeiros são os apps da área de
trabalho (pc/app_papo = DarkChat, pc/app_loja, pc/app_desligar); os outros 9 ficam prontos para o salário e as
contas do mês (hud/conta_<nome>), que ainda não estão no jogo.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from icones_loja import COLS, ROWS, INSET, icon  # noqa: E402

LABEL = 0.86
NAMES = ["pc/app_papo", "pc/app_loja", "pc/app_desligar"] + [f"hud/conta_{n}" for n in (
    "banco", "aluguel", "luz", "internet", "mercado", "salario", "boleto_vencido", "notificacao", "calendario")]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.image.load(str(args.pasta / "icones_pc.png")).convert()
    w, h = sheet.get_width() // COLS, sheet.get_height() // ROWS
    for i, name in enumerate(NAMES):
        cell = sheet.subsurface(pygame.Rect((i % COLS) * w + INSET, (i // COLS) * h + INSET, w - 2 * INSET,
                                            int(h * LABEL) - 2 * INSET))
        pygame.image.save(icon(cell), str(ASSETS / "png" / f"{name}.png"))
    print(f"ok: {len(NAMES)} ícones (3 apps do PC + 9 contas)")


if __name__ == "__main__":
    main()
