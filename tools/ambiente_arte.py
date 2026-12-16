r"""Converte as folhas 4x2 do briefing do ambiente (Gemini) na arte do quarto e das plantas.

Uso:
    .venv\Scripts\python tools\ambiente_arte.py <pasta com moveis1.png, moveis2.png,
                                                  plantas_prensado.png, plantas_rapida.png, plantas_lenta.png>

Gera em assets/png/:
- world/: vaso, quarto_cama, quarto_pc_off/on, quarto_cadeira, lampada_1/2_off/on, timer_18/12,
          quarto_ventilador e quarto_tapete (o piso inteiro com tapete, roupa, caixa de pizza e latas);
- plants/: default_* (prensado), rapida_*, lenta_*: as 6 fases mais _sede e _fome (64x96).

Mesmo método do tools/retrato_anim.py (corta o rótulo e as divisórias, tira o magenta), mais:
- cada objeto cabe no tamanho do jogo, embaixo e centralizado; os pares (PC desligado/ligado,
  lâmpada apagada/acesa, timer 18/12) usam o mesmo enquadramento, para não "pularem" ao trocar;
- nas lâmpadas a corrente/cabo de cima sai (o jogo desenha o fio do teto); a LED acesa é feita
  a partir da apagada (a da folha veio maior e com o brilho rosa grudado no fundo magenta);
- plantas: uma escala por folha (a genética define a altura), com o pé do caule no centro da base,
  reduzidas por média (shrink), que deixa as folhas legíveis.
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
CUT, MARGIN, TOL = 0.93, 8, 24

MOVEIS = {
    "moveis1": ["vaso", "quarto_cama", "quarto_pc_off", "quarto_pc_on",
                "quarto_cadeira", "lampada_1_off", "lampada_1_on", "lampada_2_off"],
    "moveis2": ["lampada_2_on", "timer_18", "timer_12", "_tapete",
                "_roupa", "_pizza", "_latas", "quarto_ventilador"],
}
# tamanho final no jogo (o objeto cabe dentro, embaixo e centralizado)
SIZES = {
    "vaso": (64, 52), "quarto_cama": (192, 160), "quarto_pc_off": (128, 160), "quarto_pc_on": (128, 160),
    "quarto_cadeira": (128, 112), "lampada_1_off": (128, 64), "lampada_1_on": (128, 64),
    "lampada_2_off": (128, 64), "lampada_2_on": (128, 64), "timer_18": (40, 80), "timer_12": (40, 80),
    "quarto_ventilador": (64, 96),
    "_tapete": (265, 132), "_roupa": (64, 40), "_pizza": (60, 44), "_latas": (40, 28),
}
PAIRS = [("quarto_pc_off", "quarto_pc_on"), ("lampada_1_off", "lampada_1_on"),
         ("lampada_2_off", "lampada_2_on"), ("timer_18", "timer_12")]
LAMPS = {"lampada_1_off", "lampada_1_on", "lampada_2_off", "lampada_2_on"}

# piso (quarto_tapete.png, 768x384): centro de cada coisa. O canto (0,0) da grade fica em (384, 0);
# o centro do tile (c, r) fica em (384 + (c - r) * 64, (c + r + 1) * 32).
FLOOR_SIZE = (768, 384)
FLOOR_ITEMS = {"_tapete": (384, 214), "_roupa": (384, 328), "_pizza": (576, 256), "_latas": (192, 262)}

PLANT_SHEETS = {"plantas_prensado": "default", "plantas_rapida": "rapida", "plantas_lenta": "lenta"}
PLANT_NAMES = ["semente", "muda", "vegetativo", "floracao", "pronta", "morta", "sede", "fome"]
PLANT_SIZE = (64, 96)
PLANT_H = {"default": 80, "rapida": 70, "lenta": 94}     # altura da maior fase (a Lenta passa da cabeça)


def cells(src: Path) -> list[pygame.Surface]:
    """As 8 células da folha, sem rótulo, sem divisória e sem fundo."""
    sheet = pygame.image.load(str(src))
    cw, ch = sheet.get_width() // COLS, sheet.get_height() // ROWS
    useful = int(ch * CUT)
    out = []
    for idx in range(COLS * ROWS):
        col, row = idx % COLS, idx // COLS
        cell = sheet.subsurface((col * cw + MARGIN, row * ch + MARGIN, cw - 2 * MARGIN, useful - MARGIN)).copy()
        out.append(remove_background(cell, TOL))
    return out


def _hood_top(cell: pygame.Surface, box: pygame.Rect) -> int:
    """Primeira linha da luminária em si (onde a parte opaca passa de 30% da largura): acima é corrente."""
    for y in range(box.y, box.bottom):
        n = sum(1 for x in range(box.x, box.right) if cell.get_at((x, y)).a)
        if n > box.w * 0.3:
            return y
    return box.y


def led_on(off: pygame.Surface) -> pygame.Surface:
    """LED acesa a partir da apagada (mesma geometria): os LEDs viram rosa/branco e o cinza em volta
    deles ganha um halo lilás. A folha do Gemini desenhou a acesa maior e com brilho vazando."""
    w, h = off.get_size()
    out = off.copy()
    dots = [(x, y) for y in range(h) for x in range(w)
            if (c := off.get_at((x, y))).a and ((c.r > 190 and c.g > 150 and c.b < c.r - 30) or min(c.r, c.g, c.b) > 212)]
    dot_set = set(dots)
    for x, y in dots:
        out.set_at((x, y), (255, 110, 220) if (x + y) % 3 else (255, 225, 250))
    for x, y in dots:
        for nx in range(x - 3, x + 4):
            for ny in range(y - 3, y + 4):
                if (nx, ny) in dot_set or not (0 <= nx < w and 0 <= ny < h):
                    continue
                c = off.get_at((nx, ny))
                if c.a and abs(c.r - c.b) < 30 and c.r > 110:          # cinza claro do painel
                    out.set_at((nx, ny), (min(255, c.r * 0.6 + 95), int(c.g * 0.55 + 40), min(255, c.b * 0.6 + 105)))
    return out


def fit(cell: pygame.Surface, box: pygame.Rect, size: tuple[int, int]) -> pygame.Surface:
    """Recorta `box`, escala para caber em `size` (vizinho mais próximo) e põe embaixo e centralizado."""
    k = min(size[0] / box.w, size[1] / box.h)
    tw, th = max(1, round(box.w * k)), max(1, round(box.h * k))
    small = pygame.transform.scale(cell.subsurface(box), (tw, th))
    out = pygame.Surface(size, pygame.SRCALPHA)
    out.blit(small, ((size[0] - tw) // 2, size[1] - th))
    return out


def convert_moveis(folder: Path) -> dict[str, pygame.Surface]:
    raw: dict[str, pygame.Surface] = {}
    for stem, names in MOVEIS.items():
        src = folder / f"{stem}.png"
        if not src.exists():
            print(f"falta {src.name}, pulei")
            continue
        raw.update(zip(names, cells(src)))
    boxes = {n: c.get_bounding_rect(min_alpha=1) for n, c in raw.items()}
    for a, b in PAIRS:                       # mesmo enquadramento nos dois estados
        if a in boxes and b in boxes:
            u = boxes[a].union(boxes[b])
            if a in LAMPS:
                u.h -= _hood_top(raw[a], boxes[a]) - u.y
                u.y = _hood_top(raw[a], boxes[a])
            boxes[a] = boxes[b] = u
    out = {n: fit(raw[n], boxes[n], SIZES[n]) for n in raw}
    if "lampada_2_off" in out:
        out["lampada_2_on"] = led_on(out["lampada_2_off"])
    return out


def floor(parts: dict[str, pygame.Surface]) -> pygame.Surface:
    """O piso inteiro (transparente) com tapete, roupa, pizza e latas nos lugares de FLOOR_ITEMS."""
    s = pygame.Surface(FLOOR_SIZE, pygame.SRCALPHA)
    for name, (x, y) in FLOOR_ITEMS.items():
        img = parts.get(name)
        if img is None:
            continue
        bb = img.get_bounding_rect(min_alpha=1)
        s.blit(img, (x - bb.centerx, y - bb.centery))
    return s


def shrink(sub: pygame.Surface, size: tuple[int, int]) -> pygame.Surface:
    """Reduz fazendo média dos pixels (não vizinho mais próximo): a planta vem ~9x maior que no jogo,
    e pegar 1 pixel a cada 9 deixa as folhas granuladas. O fundo vira verde-escuro antes da média
    (contorno escuro, sem vazar magenta) e a transparência volta a ser tudo ou nada."""
    src = sub.copy()
    px = pygame.PixelArray(src)
    for y in range(src.get_height()):
        for x in range(src.get_width()):
            if src.unmap_rgb(px[x, y]).a == 0:
                px[x, y] = (28, 36, 22, 0)
    del px
    out = pygame.transform.smoothscale(src, size)
    w, h = size
    for y in range(h):
        for x in range(w):
            c = out.get_at((x, y))
            if c.a >= 110:
                k = c.a / 255
                out.set_at((x, y), (min(255, int(c.r / k)), min(255, int(c.g / k)), min(255, int(c.b / k)), 255))
            else:
                out.set_at((x, y), (0, 0, 0, 0))
    return out


def _stem_x(cell: pygame.Surface, box: pygame.Rect) -> float:
    """x do pé do caule: mediana dos pixels opacos nas 3% linhas de baixo."""
    y0 = box.bottom - max(2, box.h // 33)
    xs = sorted(x for y in range(y0, box.bottom) for x in range(box.x, box.right) if cell.get_at((x, y)).a)
    return xs[len(xs) // 2] if xs else box.centerx


def convert_plants(src: Path, gen: str, out_dir: Path) -> None:
    cs = cells(src)
    boxes = [c.get_bounding_rect(min_alpha=1) for c in cs]
    w, h = PLANT_SIZE
    k = min(PLANT_H[gen] / max(b.h for b in boxes), w / max(b.w for b in boxes))
    for cell, box, name in zip(cs, boxes, PLANT_NAMES):
        sx = _stem_x(cell, box)
        tw, th = max(1, round(box.w * k)), max(1, round(box.h * k))
        small = shrink(cell.subsurface(box), (tw, th))
        out = pygame.Surface(PLANT_SIZE, pygame.SRCALPHA)
        x = round(w / 2 - (sx - box.x) * k)
        x = max(0, min(w - tw, x))                 # não corta: encosta na borda se precisar
        out.blit(small, (x, h - th))
        pygame.image.save(out, str(out_dir / f"{gen}_{name}.png"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path, help="pasta com as folhas moveis*.png e plantas_*.png")
    a = ap.parse_args()
    pygame.init()
    world = ASSETS / "png" / "world"
    plants = ASSETS / "png" / "plants"
    parts = convert_moveis(a.pasta)
    for name, img in parts.items():
        if not name.startswith("_"):
            pygame.image.save(img, str(world / f"{name}.png"))
    if "_tapete" in parts:
        pygame.image.save(floor(parts), str(world / "quarto_tapete.png"))
    print("OK móveis:", ", ".join(sorted(n for n in parts if not n.startswith("_"))), "+ quarto_tapete")
    for stem, gen in PLANT_SHEETS.items():
        src = a.pasta / f"{stem}.png"
        if not src.exists():
            print(f"falta {src.name}, pulei")
            continue
        convert_plants(src, gen, plants)
        print(f"OK {src.name} -> plants/{gen}_*")


if __name__ == "__main__":
    main()
