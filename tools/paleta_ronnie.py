r"""Uma paleta só para todas as animações do Ronnie no quarto: a pele, a barba e a roupa não mudam de tom quando ele troca de ação.

Lê assets/png/player/*.png e troca cada pixel pela cor mais próxima de uma paleta tirada de todos os quadros juntos; pixel solto, quase
da cor do vizinho, some. O desenho e o recorte não mudam. Rode de novo depois de pôr um quadro novo dele.

    .venv\Scripts\python tools\paleta_ronnie.py <saida_dir> [--cores 80]        (para valer: assets\png\player)
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixelar import Paleta, _d, oklab, pixela  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent / "assets" / "png" / "player"
CORES = 80
LONGE = 0.0022              # cor rara (a água, o amarelado do bud) mais longe que isso da paleta ganha lugar nela


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("saida", type=Path)
    ap.add_argument("--cores", type=int, default=CORES)
    a = ap.parse_args()
    a.saida.mkdir(parents=True, exist_ok=True)
    quadros = {p.name: pygame.image.load(str(p)) for p in sorted(PASTA.glob("*.png"))}
    quadros = {n: i.convert_alpha() if pygame.display.get_surface() else i for n, i in quadros.items()}
    pal = Paleta([pygame.image.tobytes(i, "RGBA") for i in quadros.values()], a.cores)
    raras = {tuple(b[i:i + 3]) for b in (pygame.image.tobytes(q, "RGBA") for q in quadros.values()) for i in range(0, len(b), 4) if b[i + 3] > 127}
    for cor in sorted(raras, key=lambda c: -min(_d(oklab(*c), k) for k in pal.lab)):
        lab = oklab(*cor)
        if min(_d(lab, k) for k in pal.lab) > LONGE:
            pal.rgb.append(cor)
            pal.lab.append(lab)
    pal._cache.clear()
    for nome, img in quadros.items():
        w, h = img.get_size()
        pygame.image.save(pixela(img, pal, w, h, 1.0), str(a.saida / nome))
    print(f"{len(quadros)} quadros do Ronnie em {len(pal.rgb)} cores: {a.saida}")


if __name__ == "__main__":
    main()
