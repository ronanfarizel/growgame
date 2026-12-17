r"""Converte as 4 folhas 4x2 do Ronnie do quarto (briefing de animação do Gemini) nos quadros do jogo.

Uso:
    .venv\Scripts\python tools\jogador_anim.py <pasta com ronnie_andar1.png, ronnie_andar2.png,
                                                ronnie_acoes1.png, ronnie_acoes2.png>

Gera em assets/png/player/:
- andar (64x96):   s_0..3 (frente), n_0..3 (costas), l_0..3 (lado direito; o esquerdo o jogo espelha)
- parado (64x96):  idle_s_0, idle_s_1 (respirando), idle_n_0, idle_l_0
- ações (96x96):   regar_0/1, adubar_0/1, plantar_0/1, colher_0/1, fumar_0..3, dichavar_0/1, comemora_0, ansioso_0
- com ronnie_acoes4q_1..3 (opcionais): regar, adubar, plantar, colher e dichavar em 4 quadros (_0.._3)

Mesmo método do tools/retrato_anim.py (corta o rótulo e as divisórias, tira o magenta), mais:
- escala por folha: o quadro mais alto da folha fica com ALTURA px (o boneco antigo tinha 87);
- pés na base do quadro; a cabeça centralizada na largura (o corpo não "pula" entre quadros,
  e o objeto da ação sobra para o lado). Avisa se algo for cortado nas bordas.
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
from retrato_anim import remove_background  # noqa: E402

COLS, ROWS = 4, 2
ALTURA = 87
WALK, ACTION = (64, 96), (96, 96)
SHEETS = {
    "ronnie_andar1": [("s_0", WALK), ("s_1", WALK), ("s_2", WALK), ("s_3", WALK),
                      ("n_0", WALK), ("n_1", WALK), ("n_2", WALK), ("n_3", WALK)],
    "ronnie_andar2": [("l_0", WALK), ("l_1", WALK), ("l_2", WALK), ("l_3", WALK),
                      ("idle_s_0", WALK), ("idle_s_1", WALK), ("idle_n_0", WALK), ("idle_l_0", WALK)],
    "ronnie_acoes1": [("regar_0", ACTION), ("regar_1", ACTION), ("adubar_0", ACTION), ("adubar_1", ACTION),
                      ("plantar_0", ACTION), ("plantar_1", ACTION), ("colher_0", ACTION), ("colher_1", ACTION)],
    "ronnie_acoes2": [("fumar_0", ACTION), ("fumar_1", ACTION), ("fumar_2", ACTION), ("fumar_3", ACTION),
                      ("dichavar_0", ACTION), ("dichavar_1", ACTION), ("comemora_0", ACTION),
                      ("ansioso_0", ACTION)],
    # ações com 4 quadros (docs/BRIEFING_ACOES_4Q.md); substituem os 2 quadros da ronnie_acoes1/2
    "ronnie_acoes4q_1": [(f"regar_{i}", ACTION) for i in range(4)] + [(f"adubar_{i}", ACTION) for i in range(4)],
    "ronnie_acoes4q_2": [(f"plantar_{i}", ACTION) for i in range(4)] + [(f"colher_{i}", ACTION) for i in range(4)],
    "ronnie_acoes4q_3": [(f"dichavar_{i}", ACTION) for i in range(4)] + [None] * 4,
}
# Nestas folhas o corpo se mexe dentro da célula (agacha, inclina): o enquadramento sai do 1º quadro
# de cada ação e os outros mantêm a posição que têm na célula, em vez de centralizar a cabeça de cada um.
ANCORA_GRUPO = {"ronnie_acoes4q_1", "ronnie_acoes4q_2", "ronnie_acoes4q_3"}


def _head_cx(img: pygame.Surface, box: pygame.Rect) -> float:
    """Centro horizontal da cabeça: média dos pixels opacos no quinto de cima do boneco."""
    xs = [x for y in range(box.y, box.y + max(1, box.h // 5)) for x in range(box.x, box.right)
          if img.get_at((x, y)).a]
    return sum(xs) / len(xs) if xs else box.centerx


def convert_sheet(src: Path, names: list, out_dir: Path,
                  cut: float = 0.93, margin: int = 8, tol: int = 24, group: bool = False) -> list[str]:
    sheet = pygame.image.load(str(src))
    sw, sh = sheet.get_size()
    cw, ch = sw // COLS, sh // ROWS
    useful = int(ch * cut)
    cells = []
    for idx in range(COLS * ROWS):
        col, row = idx % COLS, idx // COLS
        cell = sheet.subsurface((col * cw + margin, row * ch + margin, cw - 2 * margin, useful - margin)).copy()
        cell = remove_background(cell, tol)
        cells.append((cell, cell.get_bounding_rect(min_alpha=1)))
    k = ALTURA / max(b.h for (_, b), n in zip(cells, names) if n)
    warns = []
    first: dict[str, tuple[int, int]] = {}      # ação -> (x no quadro, box.x na célula) do 1º quadro
    out_dir.mkdir(parents=True, exist_ok=True)
    for (cell, box), item in zip(cells, names):
        if item is None:                        # célula vazia de propósito
            continue
        name, size = item
        if box.w == 0:
            warns.append(f"{name}: célula vazia")
            continue
        hx = _head_cx(cell, box)
        tw, th = max(1, round(box.w * k)), max(1, round(box.h * k))
        small = pygame.transform.scale(cell.subsurface(box), (tw, th))
        out = pygame.Surface(size, pygame.SRCALPHA)
        x = round(size[0] / 2 - (hx - box.x) * k)
        act = name.rsplit("_", 1)[0]
        if group and act in first:
            x = first[act][0] + round((box.x - first[act][1]) * k)
        elif group:
            first[act] = (x, box.x)
        out.blit(small, (x, size[1] - th))
        if x < 0 or x + tw > size[0]:
            warns.append(f"{name}: {max(0, -x) + max(0, x + tw - size[0])} px cortados na largura")
        pygame.image.save(out, str(out_dir / f"{name}.png"))
    return warns


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path, help="pasta com as 4 folhas ronnie_*.png")
    ap.add_argument("--corte", type=float, default=0.93, help="parte útil da célula, sem o rótulo de baixo")
    a = ap.parse_args()
    pygame.init()
    out = ASSETS / "png" / "player"
    for stem, names in SHEETS.items():
        src = a.pasta / f"{stem}.png"
        if not src.exists():
            print(f"falta {src.name}, pulei")
            continue
        for w in convert_sheet(src, names, out, a.corte, group=stem in ANCORA_GRUPO):
            print("aviso:", w)
        print(f"OK {src.name}: {', '.join(n[0] for n in names if n)}")


if __name__ == "__main__":
    main()
