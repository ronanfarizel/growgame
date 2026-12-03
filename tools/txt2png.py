"""Converte os sprites em texto (assets/txt) em PNG, para abrir num editor de pixel art.

Uso:
    .venv\\Scripts\\python tools\\txt2png.py              -> todos, em assets/png_base/
    .venv\\Scripts\\python tools\\txt2png.py plant_muda   -> só um
    .venv\\Scripts\\python tools\\txt2png.py --zoom 8     -> também gera uma cópia ampliada para ver melhor

Os PNG saem em assets/png_base/ com o nome que o jogo procura (plants/default_<fase>.png e
player/<dir>_<quadro>.png). Edite e salve em assets/png/ (mesmo caminho) para o jogo usar.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.assets import TXT, txt_to_surface  # noqa: E402
from game.config import ASSETS  # noqa: E402

OUT = ASSETS / "png_base"


def target_name(stem: str) -> str:
    if stem.startswith("plant_"):
        return f"plants/default_{stem[len('plant_'):]}.png"
    if stem.startswith("player_"):
        return f"player/{stem[len('player_'):]}.png"
    return f"{stem}.png"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help="nomes sem .txt (padrão: todos)")
    ap.add_argument("--zoom", type=int, default=0, help="gera também <nome>_xN.png ampliado")
    a = ap.parse_args()
    pygame.init()
    files = [TXT / f"{n}.txt" for n in a.names] if a.names else sorted(TXT.glob("*.txt"))
    for f in files:
        if f.name == "palette.txt":
            continue
        surf = txt_to_surface(f)
        out = OUT / target_name(f.stem)
        out.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surf, str(out))
        print(f"{f.name} -> {out.relative_to(ASSETS.parent)}")
        if a.zoom > 1:
            big = pygame.transform.scale_by(surf, a.zoom)
            pygame.image.save(big, str(out.with_name(f"{out.stem}_x{a.zoom}.png")))


if __name__ == "__main__":
    main()
