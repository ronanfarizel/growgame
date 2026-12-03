r"""Exporta a arte base (gerada por código em 32x48 e ampliada para 64x96) e os sprites em texto como PNG, para redesenhar por cima.

Uso:
    .venv\Scripts\python tools\exportar_base.py            -> tudo em assets/png_base/
    .venv\Scripts\python tools\exportar_base.py --zoom 8   -> também cópias ampliadas (_x8.png) para ver melhor

Saída (mesmos nomes que o jogo procura em assets/png/):
    plants/<genetica>_<fase>.png   e   plants/default_<fase>.png
    player/<dir>_<quadro>.png      e   player.png (folha 4 colunas x 4 quadros)
Copie para assets/png/ (mesmo caminho) só o que você redesenhar.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game import sprites_gen  # noqa: E402
from game.assets import DIRS, FRAMES, PLANT_PHASES, _up  # noqa: E402
from game.config import ASSETS, GENETICS, SPRITE_W, SPRITE_H  # noqa: E402

OUT = ASSETS / "png_base"


def save(surf: pygame.Surface, rel: str, zoom: int) -> None:
    out = OUT / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surf, str(out))
    if zoom > 1:
        pygame.image.save(pygame.transform.scale_by(surf, zoom), str(out.with_name(f"{out.stem}_x{zoom}.png")))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zoom", type=int, default=0)
    a = ap.parse_args()
    pygame.init()
    n = 0
    for gen, info in GENETICS.items():
        for phase in PLANT_PHASES:
            save(_up(sprites_gen.plant_sprite(phase, info["cor_bud"])), f"plants/{gen}_{phase}.png", a.zoom)
            n += 1
    for phase in PLANT_PHASES:
        save(_up(sprites_gen.plant_sprite(phase, "b")), f"plants/default_{phase}.png", a.zoom)
        n += 1
    sheet = pygame.Surface((SPRITE_W * len(DIRS), SPRITE_H * FRAMES), pygame.SRCALPHA)
    for i, d in enumerate(DIRS):
        for f in range(FRAMES):
            img = _up(sprites_gen.player_sprite(d, f))
            save(img, f"player/{d}_{f}.png", a.zoom)
            sheet.blit(img, (i * SPRITE_W, f * SPRITE_H))
            n += 1
    save(sheet, "player.png", a.zoom)
    print(f"{n + 1} PNG em {OUT}")


if __name__ == "__main__":
    main()
