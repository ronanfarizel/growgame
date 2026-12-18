r"""Converte as folhas do Gemini da tela de inspeção (BRIEFING_INSPECAO_PLANTAS.md e BRIEFING_INSPECAO_LUPA.md).

Uso:
    .venv\Scripts\python tools\inspecao_gemini.py <pasta com as folhas brutas>

Folhas (quadros magenta com borda escura e rótulo embaixo):
- perto_prensado.png, perto_rapida.png, perto_lenta.png: 5 quadros (muda, vegetativo, floração, pronta, morta)
  -> inspecao/<default|rapida|lenta>_<fase>.png (256x384). A mesma escala nas 15 plantas (o vaso tem sempre o
  mesmo tamanho), o fundo do vaso embaixo e o vaso no meio.
- lupa_buds.png: 4x3 (colunas cedo, transparente, leitoso, âmbar; linhas prensado, rápida, lenta)
  -> inspecao/bud_<estado>.png (prensado) e <rapida|lenta>_bud_<estado>.png (160x160), mesma escala nos 12.
- lupa_folhas.png: 4x2 -> inspecao/folha_<estado>.png (160x160), cada uma ajustada ao quadro.
- lupa_moldura.png: 2 quadros: lupa -> inspecao/lupa.png (288x288, vidro de raio 80 com centro em 112,112);
  fundo -> inspecao/fundo.png (640x360, recorte 16:9 de cima).
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import deque
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402

from game.config import ASSETS  # noqa: E402
from piso_parede import inner_rect  # noqa: E402

DST = ASSETS / "png" / "inspecao"
PHASES = ["muda", "vegetativo", "floracao", "pronta", "morta"]
GEN_FILE = {"prensado": "default", "rapida": "rapida", "lenta": "lenta"}
BUD_STATES = ["cedo", "transparente", "leitoso", "ambar"]
BUD_PREFIX = {"prensado": "", "rapida": "rapida_", "lenta": "lenta_"}
LEAF_STATES = ["saudavel", "fome", "sede", "queimada", "encharcada", "acaro", "fungo", "mofo"]
PLANT_SIZE, PLANT_FIT = (256, 384), (248, 380)
LENS_ART, LENS_FIT = 160, 150
LUPA_SIZE, LENS_CENTER, LENS_R = (288, 288), (112, 112), 80
BG_SIZE = (640, 360)
INSET = 5                            # px tirados da área magenta (a linha da borda do quadro fica de fora)
CLEAR = b"\x1e\x1e\x2a\x00"          # escuro transparente: a redução não puxa rosa para o contorno


def is_magenta(r: int, g: int, b: int) -> bool:
    return r > 150 and b > 150 and g < 110 and abs(r - b) < 80


def pinkish(r: int, g: int, b: int) -> bool:
    """Franja do contorno misturada com o magenta."""
    return r > g + 45 and b > g + 45


def magenta_box(sheet: pygame.Surface, cell: pygame.Rect) -> pygame.Rect:
    """Área magenta de um quadro (sem a borda escura e sem o rótulo): o maior trecho contínuo de linhas (e de
    colunas) que têm algum magenta. O desenho nunca encosta nas duas laterais ao mesmo tempo, então toda linha
    da área tem magenta; a borda e o rótulo não têm."""
    sub = sheet.subsurface(cell)
    w, h = sub.get_size()
    buf = pygame.image.tobytes(sub, "RGB")
    mag = [[is_magenta(buf[(y * w + x) * 3], buf[(y * w + x) * 3 + 1], buf[(y * w + x) * 3 + 2])
            for x in range(w)] for y in range(h)]

    def longest(flags):
        best, start = (0, 0), None
        for i, f in enumerate(flags + [False]):
            if f and start is None:
                start = i
            elif not f and start is not None:
                if i - start > best[1] - best[0]:
                    best = (start, i)
                start = None
        return best
    y0, y1 = longest([sum(row) >= 3 for row in mag])
    x0, x1 = longest([sum(mag[y][x] for y in range(y0, y1)) >= 3 for x in range(w)])
    return pygame.Rect(cell.x + x0 + INSET, cell.y + y0 + INSET, x1 - x0 - 2 * INSET, y1 - y0 - 2 * INSET)


def cut(sheet: pygame.Surface, box: pygame.Rect) -> pygame.Surface:
    """Desenho do quadro com o magenta (e a franja rosa do contorno) transparente."""
    img = sheet.subsurface(box).convert_alpha()
    w, h = img.get_size()
    buf = bytearray(pygame.image.tobytes(img, "RGBA"))
    for i in range(w * h):
        o = i * 4
        if is_magenta(buf[o], buf[o + 1], buf[o + 2]):
            buf[o:o + 4] = CLEAR
    for _ in range(2):                                   # 2 passadas na franja: só pixel rosado encostado no fundo
        clear = [buf[i * 4 + 3] == 0 for i in range(w * h)]
        for i in range(w * h):
            o = i * 4
            if buf[o + 3] and pinkish(buf[o], buf[o + 1], buf[o + 2]):
                x, y = i % w, i // w
                if any(0 <= x + dx < w and 0 <= y + dy < h and clear[(y + dy) * w + x + dx]
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    buf[o:o + 4] = CLEAR
    return pygame.image.frombytes(bytes(buf), (w, h), "RGBA")


def shrink(img: pygame.Surface, k: float) -> pygame.Surface:
    """Reduz em passos (metade por vez) e no fim deixa o alfa 0 ou 255 (pixel art)."""
    tw, th = max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))
    while img.get_width() * 0.5 > tw * 1.5:
        img = pygame.transform.smoothscale_by(img, 0.5)
    out = pygame.transform.smoothscale(img, (tw, th))
    buf = bytearray(pygame.image.tobytes(out, "RGBA"))
    for o in range(0, len(buf), 4):
        buf[o + 3] = 255 if buf[o + 3] >= 110 else 0
    return pygame.image.frombytes(bytes(buf), (tw, th), "RGBA")


def cells(sheet: pygame.Surface, cols: int, rows: int) -> list[pygame.Surface]:
    w, h = sheet.get_width() / cols, sheet.get_height() / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            cell = pygame.Rect(round(c * w), round(r * h), round(w), round(h))
            img = cut(sheet, magenta_box(sheet, cell))
            out.append(img.subsurface(img.get_bounding_rect(min_alpha=1)).copy())
    return out


def plants(folder: Path) -> None:
    sheets = {g: cells(pygame.image.load(str(folder / f"perto_{g}.png")).convert(), 5, 1) for g in GEN_FILE}
    every = [im for ims in sheets.values() for im in ims]
    k = min(PLANT_FIT[0] / max(i.get_width() for i in every), PLANT_FIT[1] / max(i.get_height() for i in every))
    for g, ims in sheets.items():
        for phase, im in zip(PHASES, ims):
            # o vaso no meio: centro dos pixels das últimas linhas (o vaso), não da planta toda
            w, h = im.get_size()
            band = [x for y in range(h - h // 12, h) for x in range(w) if im.get_at((x, y)).a]
            pot_cx = (min(band) + max(band)) / 2 if band else w / 2
            small = shrink(im, k)
            out = pygame.Surface(PLANT_SIZE, pygame.SRCALPHA)
            out.blit(small, (round(PLANT_SIZE[0] / 2 - pot_cx * k), PLANT_SIZE[1] - small.get_height()))
            pygame.image.save(out, str(DST / f"{GEN_FILE[g]}_{phase}.png"))
    print(f"  planta de perto: 15 quadros, escala {k:.3f}")


def fit(im: pygame.Surface, k: float) -> pygame.Surface:
    small = shrink(im, k)
    out = pygame.Surface((LENS_ART, LENS_ART), pygame.SRCALPHA)
    out.blit(small, small.get_rect(center=(LENS_ART // 2, LENS_ART // 2)))
    return out


def lens_art(folder: Path) -> None:
    buds = cells(pygame.image.load(str(folder / "lupa_buds.png")).convert(), 4, 3)
    k = LENS_FIT / max(max(i.get_size()) for i in buds)
    for i, im in enumerate(buds):
        gen, state = list(BUD_PREFIX)[i // 4], BUD_STATES[i % 4]
        pygame.image.save(fit(im, k), str(DST / f"{BUD_PREFIX[gen]}bud_{state}.png"))
    leaves = cells(pygame.image.load(str(folder / "lupa_folhas.png")).convert(), 4, 2)
    for state, im in zip(LEAF_STATES, leaves):
        pygame.image.save(fit(im, LENS_FIT / max(im.get_size())), str(DST / f"folha_{state}.png"))
    print(f"  lupa: 12 buds (escala {k:.3f}) e 8 folhas")


def glass(img: pygame.Surface) -> tuple[float, float, float]:
    """Centro e raio do vidro: o magenta preso dentro do aro (não ligado à borda)."""
    w, h = img.get_size()
    out = [[img.get_at((x, y)).a == 0 for x in range(w)] for y in range(h)]
    outside = [[False] * w for _ in range(h)]
    q = deque([(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)])
    while q:
        x, y = q.popleft()
        if not (0 <= x < w and 0 <= y < h) or outside[y][x] or not out[y][x]:
            continue
        outside[y][x] = True
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    pts = [(x, y) for y in range(h) for x in range(w) if out[y][x] and not outside[y][x]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs) + max(ys) - min(ys)) / 4


def lupa_and_background(folder: Path) -> None:
    sheet = pygame.image.load(str(folder / "lupa_moldura.png")).convert()
    w, h = sheet.get_size()
    left = pygame.Rect(0, 0, w // 2, h)
    lupa = cut(sheet, magenta_box(sheet, left))
    cx, cy, r = glass(lupa)
    k = LENS_R / r
    small = shrink(lupa, k)
    out = pygame.Surface(LUPA_SIZE, pygame.SRCALPHA)
    out.blit(small, (round(LENS_CENTER[0] - cx * k), round(LENS_CENTER[1] - cy * k)))
    pygame.image.save(out, str(DST / "lupa.png"))
    right = pygame.Rect(w // 2, 0, w - w // 2, int(h * 0.95))     # sem o rótulo
    box = inner_rect(sheet, right)                                # dentro da moldura magenta
    crop = pygame.Rect(box.x, box.y, box.w, round(box.w * 9 / 16))
    pygame.image.save(pygame.transform.smoothscale(sheet.subsurface(crop), BG_SIZE).convert_alpha(), str(DST / "fundo.png"))
    print(f"  lupa: vidro r={r:.0f} na folha -> {LENS_R}; fundo {crop.w}x{crop.h}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", type=Path)
    args = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    plants(args.pasta)
    lens_art(args.pasta)
    lupa_and_background(args.pasta)
    print("ok:", DST)


if __name__ == "__main__":
    main()
