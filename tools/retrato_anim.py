r"""Converte uma folha 4x2 gerada por IA no retrato animado do diálogo (mesmo método do pacote do Ronnie).

Uso:
    .venv\Scripts\python tools\retrato_anim.py <folha.png> <nome> [--corte 0.90] [--margem 8] [--tolerancia 24]

<nome> é o dono do retrato no jogo: eu, motoboy, vizinha, comprador ou atravessador.
Gera assets/png/retratos/<nome>_anim.png (4x2 quadros de 160x224) e <nome>_anim.json (quadros + animações).

O que faz, por quadro da grade:
1. corta a faixa de baixo da célula (onde a IA escreve "01. IDLE" etc.; nas folhas do Gemini é ~8%)
   e uma margem fina em volta (as linhas escuras que separam as células);
2. tira o fundo liso por flood-fill a partir das bordas (não apaga olho, fumaça nem brasa por dentro);
3. mede a caixa do personagem somando os 8 quadros, para todos usarem a mesma escala e o mesmo pé;
4. reduz sem suavizar (pixel duro) e encaixa embaixo e no centro de 160x224.
Ordem dos quadros: idle_0, idle_smoke_1, blink, talk / raise_can, drink, drag, exhale.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import deque
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from game.retratos import SIZE, ANIM_FRAMES, ANIMATIONS  # noqa: E402

COLS, ROWS = 4, 2
# No quadro 0 do Atravessador ele está sem o cigarro: fica sempre no 1 para o cigarro não piscar na mão.
POR_NOME = {"atravessador": {"idle": {"frames": [1], "ms": 450, "loop": True},
                             "talk": {"frames": [1, 3], "ms": 140, "loop": True}}}


def remove_background(cell: pygame.Surface, tol: int) -> pygame.Surface:
    """Apaga o fundo liso ligado às bordas (cor média de 4 pontos da borda, com tolerância).
    Fundo magenta: aceita a faixa toda de magenta e limpa a franja rosada do contorno."""
    w, h = cell.get_size()
    buf = bytearray(pygame.image.tobytes(cell, "RGBA"))
    pts = [(1, 1), (w - 2, 1), (1, h // 2), (w - 2, h // 2)]
    bg = [sum(buf[(y * w + x) * 4 + c] for x, y in pts) // len(pts) for c in range(3)]

    magenta = bg[0] > 150 and bg[2] > 150 and bg[1] < 110       # fundo chroma #FF00FF (briefing do Gemini)

    def is_bg(i: int) -> bool:
        o = i * 4
        r, g, b = buf[o], buf[o + 1], buf[o + 2]
        if magenta and r > 150 and b > 150 and g < 110 and abs(r - b) < 70:   # magenta com variação de compressão
            return True
        return abs(r - bg[0]) <= tol and abs(g - bg[1]) <= tol and abs(b - bg[2]) <= tol

    seen = bytearray(w * h)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            q.append(y * w + x)
    for y in range(h):
        for x in (0, w - 1):
            q.append(y * w + x)
    while q:
        i = q.popleft()
        if seen[i] or not is_bg(i):
            continue
        seen[i] = 1
        buf[i * 4 + 3] = 0
        x, y = i % w, i // w
        if x > 0:
            q.append(i - 1)
        if x < w - 1:
            q.append(i + 1)
        if y > 0:
            q.append(i - w)
        if y < h - 1:
            q.append(i + w)
    if magenta:
        for i in range(w * h):
            o = i * 4
            r, g, b = buf[o], buf[o + 1], buf[o + 2]
            if r > 200 and b > 200 and g < 80:     # magenta preso entre braço e corpo (não encosta na borda)
                buf[o + 3] = 0
            elif abs(r - b) < 45 and min(r, b) > g + 40:   # fumaça/vidro que puxou o magenta: vira cinza-lilás
                m = min(r, b)
                v = g + (m - g) * 0.3
                buf[o], buf[o + 2] = int(min(255, v + (r - m) * 0.3 + 12)), int(min(255, v + (b - m) * 0.3 + 18))
    for _ in range(2 if magenta else 0):            # tira a franja rosada do contorno (até 2 pixels)
        alpha = bytes(buf[3::4])
        for i in range(w * h):
            o = i * 4
            if not alpha[i]:
                continue
            x, y = i % w, i // w
            edge = ((x > 0 and not alpha[i - 1]) or (x < w - 1 and not alpha[i + 1])
                    or (y > 0 and not alpha[i - w]) or (y < h - 1 and not alpha[i + w]))
            r, g, b = buf[o], buf[o + 1], buf[o + 2]
            if edge and r > g + 45 and b > g + 45 and abs(r - b) < 65:
                buf[o + 3] = 0
    return pygame.image.frombytes(bytes(buf), (w, h), "RGBA")


def build(src: Path, name: str, cut: float = 0.90, tol: int = 24, out_dir: Path | None = None,
          margin: int = 8, scale: float = 1.0) -> tuple[Path, Path]:
    sheet = pygame.image.load(str(src))
    sw, sh = sheet.get_size()
    cw, ch = sw // COLS, sh // ROWS
    useful = int(ch * cut)
    cells = []
    for idx in range(COLS * ROWS):
        col, row = idx % COLS, idx // COLS
        m = min(margin, cw // 10, useful // 10)
        cell = sheet.subsurface((col * cw + m, row * ch + m, cw - 2 * m, useful - m)).copy()
        cells.append(remove_background(cell, tol))

    box = None                                     # caixa do personagem somando os 8 quadros
    for c in cells:
        r = c.get_bounding_rect(min_alpha=1)
        box = r if box is None else box.union(r)
    if box is None or box.w == 0:
        raise SystemExit("Não sobrou nada depois de tirar o fundo: confira a folha ou a --tolerancia.")
    k = min(SIZE[0] / box.w, SIZE[1] / box.h) * scale
    tw, th = max(1, round(box.w * k)), max(1, round(box.h * k))

    out = pygame.Surface((SIZE[0] * COLS, SIZE[1] * ROWS), pygame.SRCALPHA)
    frames = {}
    for idx, (c, fname) in enumerate(zip(cells, ANIM_FRAMES)):
        col, row = idx % COLS, idx // COLS
        small = pygame.transform.scale(c.subsurface(box), (tw, th))      # scale = vizinho mais próximo
        x0, y0 = col * SIZE[0], row * SIZE[1]
        out.blit(small, (x0 + (SIZE[0] - tw) // 2, y0 + SIZE[1] - th))
        frames[fname] = {"index": idx, "x": x0, "y": y0, "w": SIZE[0], "h": SIZE[1]}

    out_dir = out_dir or ASSETS / "png" / "retratos"
    out_dir.mkdir(parents=True, exist_ok=True)
    png, js = out_dir / f"{name}_anim.png", out_dir / f"{name}_anim.json"
    pygame.image.save(out, str(png))
    js.write_text(json.dumps({"image": png.name, "frameWidth": SIZE[0], "frameHeight": SIZE[1],
                              "frames": frames, "animations": {**ANIMATIONS, **POR_NOME.get(name, {})}}, indent=2, ensure_ascii=False),
                  encoding="utf-8")
    return png, js


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folha", type=Path)
    ap.add_argument("nome", choices=["eu", "motoboy", "vizinha", "comprador", "atravessador"])
    ap.add_argument("--corte", type=float, default=0.90, help="parte útil da célula, sem o rótulo de baixo")
    ap.add_argument("--margem", type=int, default=8, help="pixels cortados em volta de cada célula (divisórias)")
    ap.add_argument("--tolerancia", type=int, default=24, help="o quanto uma cor pode variar e ainda ser fundo")
    ap.add_argument("--escala", type=float, default=1.0, help="menor que 1 = personagem menor no quadro (cabeça do tamanho dos outros)")
    a = ap.parse_args()
    pygame.init()
    png, js = build(a.folha, a.nome, a.corte, a.tolerancia, margin=a.margem, scale=a.escala)
    print(f"OK:\n - {png}\n - {js}")


if __name__ == "__main__":
    main()
