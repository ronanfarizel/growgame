r"""Confere a arte antes de entrar no jogo: nome, tamanho, fundo transparente e pixels duros.

Uso:
    .venv\Scripts\python tools\checar_arte.py                 confere assets/png
    .venv\Scripts\python tools\checar_arte.py <pasta>         confere outra pasta (ex.: um zip do Gemini extraído)
    .venv\Scripts\python tools\checar_arte.py <pasta> --folha screens\folha_arte.png
                                                              e salva uma folha de contato para olhar tudo junto

A <pasta> pode ser a raiz do zip (com assets/png dentro) ou a própria assets/png.
Sai com código 1 se houver erro (bom para usar antes de um commit ou num pull request).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.artspec import SHEETS, expected  # noqa: E402
from game.config import ASSETS  # noqa: E402

MAX_CORES = 600         # pixel art tem dezenas de cores; milhares é imagem reduzida com suavização (passe tools/pixelar.py)
MAX_ALPHA_LEVELS = 4    # níveis de semitransparência aceitos numa imagem (transparência de propósito)


def png_root(arg: str | None) -> Path:
    if not arg:
        return ASSETS / "png"
    p = Path(arg)
    return p / "assets" / "png" if (p / "assets" / "png").is_dir() else p


def check(root: Path) -> tuple[list[str], list[str], list[tuple[str, pygame.Surface]]]:
    """Devolve (erros, avisos, imagens boas)."""
    errors, warns, ok = [], [], []
    for f in sorted(root.rglob("*")):
        if f.is_dir() or f.name.startswith("."):
            continue
        rel = f.relative_to(root).with_suffix("").as_posix()
        if f.suffix.lower() == ".json" and rel.endswith("_anim") and f.with_suffix(".png").exists():
            continue                     # metadados do retrato animado (tools/retrato_anim.py)
        if f.suffix.lower() != ".png":
            warns.append(f"{f.relative_to(root)}: não é PNG, o jogo ignora")
            continue
        try:
            img = pygame.image.load(str(f))
        except pygame.error as e:
            errors.append(f"{rel}: não abre ({e})")
            continue
        size = img.get_size()
        buf = pygame.image.tobytes(img, "RGBA")
        cores = len({buf[i:i + 3] for i in range(0, len(buf), 4) if buf[i + 3] > 127})
        if cores > MAX_CORES:
            errors.append(f"{rel}: {cores} cores, o máximo é {MAX_CORES}. Está borrada, com cara de imagem de IA: passe por tools/pixelar.py")
        if rel in SHEETS:
            if size not in SHEETS[rel]:
                errors.append(f"{rel}: {size}, esperado um de {SHEETS[rel]}")
            continue
        exp = expected(rel)
        if exp is None:
            warns.append(f"{rel}: nome que o jogo não conhece (confira a grafia em game/artspec.py)")
            continue
        if size != exp[0]:
            errors.append(f"{rel}: tamanho {size[0]}x{size[1]}, esperado {exp[0][0]}x{exp[0][1]} ({exp[1]})")
            continue
        w, h = size
        corners = [img.get_at(p).a for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
        if img.get_bitsize() < 32 or not img.get_flags() & pygame.SRCALPHA:
            errors.append(f"{rel}: sem canal de transparência (precisa ser PNG RGBA)")
            continue
        alphas = [img.get_at((x, y)).a for y in range(h) for x in range(w)]
        soft = [a for a in alphas if 0 < a < 255]
        # Poucos níveis fixos (vidro, plástico, tricoma) são de propósito; muitos níveis = borda borrada/antialias.
        if len(soft) > w * h * 0.02 and len(set(soft)) > MAX_ALPHA_LEVELS:
            warns.append(f"{rel}: {len(soft)} pixels semitransparentes em {len(set(soft))} níveis "
                         f"(borda borrada? pixel art usa alfa 0, 255 ou até {MAX_ALPHA_LEVELS} níveis fixos)")
        if not rel.startswith(("pc/monitor", "inspecao/fundo", "inspecao/janela", "cenas/", "embalar/fundo", "videos/")) and min(corners) == 255:   # quadros inteiros
            warns.append(f"{rel}: os 4 cantos são opacos (o fundo deveria ser transparente)")
        ok.append((rel, img))
    return errors, warns, ok


def contact_sheet(items: list[tuple[str, pygame.Surface]], path: Path) -> None:
    pygame.font.init()
    font = pygame.font.Font(None, 16)
    cell_w, pad, per_row = 220, 10, 6
    cells = []
    for rel, img in items:
        sc = max(1, min(3, 180 // max(img.get_width(), 1), 180 // max(img.get_height(), 1)))
        if img.get_width() > 200:
            sc = 1
        thumb = pygame.transform.scale_by(img, sc) if sc > 1 else img
        if thumb.get_width() > cell_w - 2 * pad:
            thumb = pygame.transform.scale_by(thumb, (cell_w - 2 * pad) / thumb.get_width())
        cells.append((rel, thumb))
    rows = [cells[i:i + per_row] for i in range(0, len(cells), per_row)]
    heights = [max(t.get_height() for _, t in r) + 30 for r in rows]
    out = pygame.Surface((cell_w * per_row, sum(heights) + pad))
    out.fill((58, 54, 60))
    y = pad
    for r, rh in zip(rows, heights):
        for i, (rel, t) in enumerate(r):
            x = i * cell_w + pad
            for yy in range(0, t.get_height(), 8):
                for xx in range(0, t.get_width(), 8):
                    col = (78, 74, 80) if (xx // 8 + yy // 8) % 2 else (68, 64, 70)
                    pygame.draw.rect(out, col, (x + xx, y + yy, 8, 8))
            out.blit(t, (x, y))
            out.blit(font.render(rel, True, (232, 222, 200)), (x, y + t.get_height() + 6))
        y += rh
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(out, str(path))


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    sheet = None
    if "--folha" in argv:
        sheet = Path(argv[argv.index("--folha") + 1])
        args = [a for a in args if a != str(sheet)]
    root = png_root(args[0] if args else None)
    if not root.is_dir():
        print(f"Pasta não encontrada: {root}")
        return 1
    pygame.init()
    errors, warns, ok = check(root)
    print(f"Conferi {root}: {len(ok)} ok, {len(errors)} erro(s), {len(warns)} aviso(s)")
    for e in errors:
        print("  ERRO  ", e)
    for w in warns:
        print("  aviso ", w)
    if sheet and ok:
        contact_sheet(ok, sheet)
        print(f"Folha de contato: {sheet}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
