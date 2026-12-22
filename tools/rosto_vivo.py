"""Anima um retrato parado de comprador: a partir de um rosto neutro 160x224, desenha a piscada e a boca abrindo e
grava a folha 4x2 (<nome>_anim.png + .json) que game/retratos.py usa.

Uso: python tools/rosto_vivo.py PASTA_DOS_NEUTROS   (comprador_b.png ... comprador_e.png)
As medidas de cada rosto (olhos, boca, onde pegar a cor da pele) estão em ROSTOS.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pygame

RETRATOS = Path(__file__).resolve().parent.parent / "assets" / "png" / "retratos"
W, H = 160, 224
# olhos: (x, y, largura, altura) do que some na piscada; pele: um ponto liso perto; boca: (centro x, y de cima, largura)
ROSTOS = {
    "comprador_b": {"olhos": [(74, 113, 16, 9), (100, 113, 12, 9)], "pele": (82, 128), "boca": (95, 139, 13), "vira": True},
    "comprador_c": {"olhos": [(51, 108, 10, 6), (74, 107, 14, 7)], "pele": (66, 118), "boca": (68, 137, 11)},
    "comprador_d": {"olhos": [(49, 97, 10, 6), (70, 96, 14, 7)], "pele": (76, 108), "boca": (66, 120, 12)},
    "comprador_e": {"olhos": [(51, 112, 11, 7), (74, 111, 14, 8)], "pele": (80, 128), "boca": (69, 138, 13)},
}
NOMES = ["idle_0", "idle_smoke_1", "blink", "talk", "raise_can", "drink", "drag", "exhale"]


def piscada(img: pygame.Surface, r: dict) -> pygame.Surface:
    s = img.copy()
    pele = s.get_at(r["pele"])
    cilio = pygame.Color(58, 32, 30)
    for x, y, w, h in r["olhos"]:
        pygame.draw.ellipse(s, pele, (x - 1, y - 1, w + 2, h + 2))
        base = y + h - 3
        for i in range(w):                                   # a pálpebra fechada: um arco de cílio
            d = abs(i - (w - 1) / 2) / (w / 2)
            s.set_at((x + i, base - round(d * d * 2)), cilio)
            if d < 0.7:
                s.set_at((x + i, base - 1 - round(d * d * 2)), pele.lerp(cilio, 0.35))
    return s


def boca_aberta(img: pygame.Surface, r: dict) -> pygame.Surface:
    s = img.copy()
    cx, y, w = r["boca"]
    x = cx - w // 2
    pygame.draw.ellipse(s, (120, 54, 48), (x, y, w, 6))
    pygame.draw.ellipse(s, (78, 30, 32), (x + 1, y + 1, w - 2, 4))
    pygame.draw.line(s, (240, 230, 216), (x + 3, y + 1), (x + w - 4, y + 1))
    pygame.draw.line(s, (176, 84, 78), (x + 4, y + 4), (x + w - 5, y + 4))
    return s


def respira(img: pygame.Surface) -> pygame.Surface:
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    s.blit(img, (0, 1))
    return s


def main() -> None:
    pasta = Path(sys.argv[1])
    for nome, r in ROSTOS.items():
        img = pygame.image.load(str(pasta / f"{nome}.png"))
        assert img.get_size() == (W, H), nome
        q = [img, respira(img), piscada(img, r), boca_aberta(img, r), img, img, img, img]
        folha = pygame.Surface((W * 4, H * 2), pygame.SRCALPHA)
        for i, f in enumerate(q):
            folha.blit(pygame.transform.flip(f, bool(r.get("vira")), False), (i % 4 * W, i // 4 * H))
        pygame.image.save(folha, str(RETRATOS / f"{nome}_anim.png"))
        meta = {"image": f"{nome}_anim.png", "frameWidth": W, "frameHeight": H,
                "frames": {n: {"index": i, "x": i % 4 * W, "y": i // 4 * H, "w": W, "h": H} for i, n in enumerate(NOMES)},
                "animations": {"idle": {"frames": [0, 1], "ms": [1500, 1100], "loop": True}}}
        (RETRATOS / f"{nome}_anim.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
        print("OK", nome)


if __name__ == "__main__":
    main()
