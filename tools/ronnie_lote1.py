r"""Põe no jogo o lote 1 do Ronnie do Gemini (folhas sem rótulo, fundo magenta, JPEG):

    ronnie_sentado        2x1  -> world/quarto_cadeira_sentado_0/1 (128x144, com a cadeira)
    ronnie_moletom_costas 4x1  -> player/moletom_n_0..3 (andando de costas, de moletom e mochila)
    ronnie_tirar_moletom  4x1  -> player/tirar_moletom_0..3 (96x96, de frente)

Uso:
    .venv\Scripts\python tools\ronnie_lote1.py <pasta com as folhas .jpeg/.png> [--saida <pasta assets/png>]

A escala vem do quadro parado (não do mais alto): braço erguido não encolhe o boneco.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from game.procedural import SEATED_SIZE, SEAT_TOP  # noqa: E402
from jogador_anim import ALTURA, ACTION, WALK, _head_cx  # noqa: E402
from retrato_anim import remove_background  # noqa: E402

MARGEM = 8
CADEIRA_LARGURA = 0.94          # a cadeira do Gemini, em relação à largura da cadeira do jogo


def celulas(src: Path, cols: int, rows: int) -> list[tuple[pygame.Surface, pygame.Rect]]:
    sheet = pygame.image.load(str(src)).convert()
    cw, ch = sheet.get_width() // cols, sheet.get_height() // rows
    out = []
    for i in range(cols * rows):
        c = sheet.subsurface(((i % cols) * cw + MARGEM, (i // cols) * ch + MARGEM, cw - 2 * MARGEM, ch - 2 * MARGEM))
        c = remove_background(c.copy(), 40)
        out.append((c, c.get_bounding_rect(min_alpha=1)))
    return out


def encaixa(cell, box, k: float, size: tuple[int, int], cx_ref: float) -> tuple[pygame.Surface, list[str]]:
    """Pés na base; o ponto cx_ref (x na célula) no meio do quadro."""
    tw, th = max(1, round(box.w * k)), max(1, round(box.h * k))
    small = pygame.transform.scale(cell.subsurface(box), (tw, th))
    out = pygame.Surface(size, pygame.SRCALPHA)
    x = round(size[0] / 2 - (cx_ref - box.x) * k)
    out.blit(small, (x, size[1] - th))
    avisos = []
    if x < 0 or x + tw > size[0] or th > size[1]:
        avisos.append(f"cortou {max(0, -x) + max(0, x + tw - size[0])} px na largura, {max(0, th - size[1])} na altura")
    return out, avisos


def andando(src: Path, nomes: list[str], size, saida: Path) -> list[str]:
    cs = celulas(src, len(nomes), 1)
    k = ALTURA / max(b.h for _, b in cs)
    avisos = []
    for (c, b), n in zip(cs, nomes):
        img, av = encaixa(c, b, k, size, _head_cx(c, b))
        pygame.image.save(img, str(saida / "player" / f"{n}.png"))
        avisos += [f"{n}: {a}" for a in av]
    return avisos


CINTURA = 38          # px acima do pé: dali para baixo é calça


def calca_preta(img: pygame.Surface) -> pygame.Surface:
    """O Gemini fez a calça jeans azul; de regata ela é preta. Pinta o jeans no tom da calça do jogo."""
    w, h = img.get_size()
    for y in range(h - CINTURA, h):
        for x in range(w):
            r, g, b, a = img.get_at((x, y))
            if a and b > r + 6 and b > g + 4 and b < 140:
                v = (r + g) // 2
                img.set_at((x, y), (v + 12, v + 10, v + 15, a))
    return img


def tirando(src: Path, saida: Path) -> list[str]:
    cs = celulas(src, 4, 1)
    c0, b0 = cs[0]
    k, cx = ALTURA / b0.h, _head_cx(c0, b0)                 # escala e centro do quadro 1 (parado)
    avisos = []
    for i, (c, b) in enumerate(cs):
        tw, th = round(b.w * k), round(b.h * k)
        small = pygame.transform.scale(c.subsurface(b), (tw, th))
        out = pygame.Surface(ACTION, pygame.SRCALPHA)
        x = round(ACTION[0] / 2 - (cx - b.x) * k)            # o mesmo centro em todos: o corpo não pula
        y = ACTION[1] - round((b.bottom - b0.bottom) * k) - th
        out.blit(small, (x, y))
        if y < 0 or x < 0 or x + tw > ACTION[0]:
            avisos.append(f"tirar_moletom_{i}: passou da borda (x {x}, y {y})")
        pygame.image.save(calca_preta(out), str(saida / "player" / f"tirar_moletom_{i}.png"))
    return avisos


def sentado(src: Path, saida: Path) -> list[str]:
    jogo = pygame.image.load(str(ASSETS / "png" / "world" / "quarto_cadeira.png"))
    jb = jogo.get_bounding_rect(min_alpha=1)
    cs = celulas(src, 2, 1)
    largura = max(b.w for _, b in cs)
    k = jb.w * CADEIRA_LARGURA / largura
    for i, (c, b) in enumerate(cs):
        tw, th = round(b.w * k), round(b.h * k)
        small = pygame.transform.scale(c.subsurface(b), (tw, th))
        out = pygame.Surface(SEATED_SIZE, pygame.SRCALPHA)
        out.blit(small, (round(jb.centerx - tw / 2), SEAT_TOP + jb.bottom - th))   # base onde a do jogo pisa
        pygame.image.save(out, str(saida / "world" / f"quarto_cadeira_sentado_{i}.png"))
    return [] if th <= SEATED_SIZE[1] else [f"sentado: {th - SEATED_SIZE[1]} px a mais na altura"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--saida", type=Path, default=ASSETS / "png")
    a = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    for sub in ("player", "world"):
        (a.saida / sub).mkdir(parents=True, exist_ok=True)

    def folha(stem):
        return next((p for ext in (".png", ".jpeg", ".jpg") if (p := a.pasta / f"{stem}{ext}").exists()), None)

    feitos = {"ronnie_sentado": lambda p: sentado(p, a.saida),
              "ronnie_moletom_costas": lambda p: andando(p, [f"moletom_n_{i}" for i in range(4)], WALK, a.saida),
              "ronnie_tirar_moletom": lambda p: tirando(p, a.saida)}
    for stem, fazer in feitos.items():
        p = folha(stem)
        if p is None:
            print(f"falta {stem}, pulei")
            continue
        for av in fazer(p):
            print("  aviso:", av)
        print(f"OK {stem}")


if __name__ == "__main__":
    main()
