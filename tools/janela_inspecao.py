r"""Converte a janela de perto (BRIEFING_JANELA_INSPECAO.md) nos 12 quadros da tela de inspeção.

Uso:
    .venv\Scripts\python tools\janela_inspecao.py <pasta com janela_perto_1.png e janela_perto_2.png>

Cada folha tem 6 quadros (3x2) com moldura magenta e rótulo embaixo. O Gemini redesenha a cena inteira a
cada quadro (a folha aberta da janela e as moitas mudam um pouco), o que faria tudo tremer. Então:
- o quadro 01 é a base fixa; de cada quadro só entra a faixa da cortina (x < CUT, com emenda suave);
- a ordem de exibição (ORDER) é a que deixa a cortina mais contínua (medida pela diferença entre quadros
  na faixa da cortina, ciclo mais curto); o Gemini não fez um loop limpo;
- a noite é o mesmo desenho escurecido e azulado (não veio versão de noite).
Saem assets/png/inspecao/janela_00..11 e janela_noite_00..11 (SIZE).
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
from piso_parede import inner_rect  # noqa: E402

LABEL = 0.93
CELL = (888, 694)               # menor quadro das folhas (as bordas variam 1 px)
CUT, FEATHER = 300, 40          # faixa da cortina e largura da emenda
ORDER = [1, 12, 11, 10, 4, 5, 6, 7, 3, 9, 2, 8]
SIZE = (444, 347)
NIGHT_MULT, NIGHT_ADD = (88, 100, 158), (4, 6, 18)


def cells(folder: Path) -> list[pygame.Surface]:
    out = []
    for n in (1, 2):
        sheet = pygame.image.load(str(folder / f"janela_perto_{n}.png")).convert()
        w, h = sheet.get_size()
        for i in range(6):
            cell = pygame.Rect((i % 3) * w // 3, (i // 3) * h // 2, w // 3, int(h // 2 * LABEL))
            r = inner_rect(sheet, cell)
            out.append(sheet.subsurface(pygame.Rect(r.topleft, CELL)).copy())
    return out


def compose(base: pygame.Surface, frame: pygame.Surface) -> pygame.Surface:
    out = base.copy()
    out.blit(frame, (0, 0), pygame.Rect(0, 0, CUT - FEATHER // 2, CELL[1]))
    for i in range(FEATHER):                     # emenda: a coluna passa do quadro para a base aos poucos
        x = CUT - FEATHER // 2 + i
        col = frame.subsurface(pygame.Rect(x, 0, 1, CELL[1])).copy()
        col.set_alpha(round(255 * (1 - (i + 0.5) / FEATHER)))
        out.blit(col, (x, 0))
    return out


def night(img: pygame.Surface) -> pygame.Surface:
    s = img.copy()
    s.fill(NIGHT_MULT, special_flags=pygame.BLEND_RGB_MULT)
    s.fill(NIGHT_ADD, special_flags=pygame.BLEND_RGB_ADD)
    return s


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    dst = ASSETS / "png" / "inspecao"
    raw = cells(args.pasta)
    base = raw[0]
    for i, n in enumerate(ORDER):
        img = pygame.transform.smoothscale(compose(base, raw[n - 1]), SIZE).convert_alpha()
        pygame.image.save(img, str(dst / f"janela_{i:02d}.png"))
        pygame.image.save(night(img), str(dst / f"janela_noite_{i:02d}.png"))
    print(f"ok: 12 quadros de dia e 12 de noite ({SIZE[0]}x{SIZE[1]}) em {dst}")


if __name__ == "__main__":
    main()
