"""Limpa a arte pronta: tira a franja magenta da borda e reduz a paleta (o guia pede ~32 cores).

Quadros da mesma animação dividem uma paleta, para a cor não piscar de um quadro para o outro.
As cenas de tela cheia ficam de fora (degradê de céu e luz viraria faixa).

    python tools/limpar_arte.py --saida <pasta>    # grava as versões limpas noutra pasta, para comparar
    python tools/limpar_arte.py --aplicar          # grava por cima em assets/png (o git guarda o original)
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grade_pixel as gp  # noqa: E402

PNG = Path(__file__).resolve().parents[1] / "assets" / "png"
FORA = {"cenas"}                                   # pastas que não passam pela limpeza
CORES = {"player": 48, "retratos": 48}             # pastas com mais cor por grupo; o resto usa PADRAO
PADRAO = 32


def grupo(rel: str) -> str:
    """Arquivos do mesmo grupo dividem a paleta: o Ronnie inteiro, cada genética, cada objeto com seus quadros."""
    pasta, nome = rel.split("/", 1)
    if pasta == "player":
        return "player"
    if pasta == "plants":
        return "plants/" + nome.split("_")[0]
    stem = nome[:-4]
    stem = re.sub(r"_(on|off|\d+)$", "", stem)
    return f"{pasta}/{stem}"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    alvo = ap.add_mutually_exclusive_group(required=True)
    alvo.add_argument("--saida", help="pasta onde gravar as versões limpas (não mexe em assets)")
    alvo.add_argument("--aplicar", action="store_true", help="grava por cima em assets/png")
    ap.add_argument("--so", help="só os arquivos cujo caminho começa com isto (ex.: player/)")
    a = ap.parse_args(argv)
    gp._init()

    grupos: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(PNG.rglob("*.png")):
        rel = p.relative_to(PNG).as_posix()
        if rel.split("/")[0] in FORA or (a.so and not rel.startswith(a.so)):
            continue
        grupos[grupo(rel)].append(p)

    mudou = 0
    for g, arqs in grupos.items():
        imgs = [gp.sem_franja(pygame.image.load(str(p)).convert_alpha()) for p in arqs]
        n = CORES.get(g.split("/")[0], PADRAO)
        pal = gp.paleta_comum(imgs, n)
        for p, img in zip(arqs, imgs):
            out = gp.paleta(img, n, pal)
            destino = p if a.aplicar else Path(a.saida) / p.relative_to(PNG)
            destino.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(out, str(destino))
            mudou += 1
        print(f"{g}: {len(arqs)} arquivo(s), paleta de {len(pal)} cores")
    print(f"{mudou} arquivo(s) gravados em {'assets/png' if a.aplicar else a.saida}")


if __name__ == "__main__":
    sys.exit(main())
