r"""As outras caras do retrato animado: prancha 2x2 do Gemini (23/12) -> retratos/<nome>_cara_<pose>_0..1.png (160x224, só o rosto).

    .venv\Scripts\python tools\caras.py <prancha.png> <nome> <pose 1> <pose 2>
    .venv\Scripts\python tools\caras.py --testa          (tira a linha da testa do Ronnie falando, que piscava com a boca)

Quadros: primeira cara de boca fechada e aberta, segunda cara fechada e aberta. A fechada encaixa no quadro idle_0 e a aberta no talk,
no ponto em que cabelo e orelha menos diferem: a cabeça não pula ao trocar. Fica só o que mudou dentro do ROSTO (sobrancelha, olho,
nariz e boca); o resto é transparente e continua sendo o quadro animado.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pygame  # noqa: E402

from game.retratos import ANIM_FRAMES, SIZE  # noqa: E402
from grade_pixel import _init, _mediana  # noqa: E402
from ronnie_varrer import _magenta  # noqa: E402

RETRATOS = Path(__file__).resolve().parents[1] / "assets" / "png" / "retratos"
# por personagem: (y onde a casa da prancha começa no quadro, o que comparar para encaixar, as partes do rosto que trocam)
MEDIDAS = {"eu": (64, pygame.Rect(36, 70, 30, 75), [pygame.Rect(61, 106, 46, 48)]),
           "motoboy": (58, pygame.Rect(80, 64, 36, 65),               # sobrancelhas em cima, boca embaixo; os óculos ficam
                       [pygame.Rect(46, 95, 16, 12), pygame.Rect(62, 95, 29, 10), pygame.Rect(49, 121, 37, 16),
                        pygame.Rect(49, 137, 28, 9)]),
           "vizinha": (46, pygame.Rect(34, 98, 24, 42), [pygame.Rect(60, 101, 49, 51)])}
ESTICA = {"vizinha": 1.06}                          # a arte dela veio 6% mais baixa que o retrato
# casa que não serviu -> de que casa vem cada parte (o Antonio negociando de boca aberta saiu bravo)
TROCA = {("motoboy", 3): (2, 2, 1, 1)}
MUDOU = 48                                          # soma das diferenças de cor que conta como mudança


def _dif(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def casa(img: pygame.Surface, n: int, topo: int, estica: float = 1.0) -> dict[tuple[int, int], tuple]:
    """A casa n da prancha nos pixels do quadro, sem o fundo."""
    meio = img.get_width() // 2
    q, lado = img.subsurface((n % 2 * meio, n // 2 * meio, meio, meio)), meio / SIZE[0]
    alto = lado / estica
    cores = {(x, topo + y): _mediana(q, x * lado, y * alto, lado, alto) for y in range(SIZE[0]) for x in range(SIZE[0])}
    return {p: c for p, c in cores.items() if not _magenta(c)}


def encaixe(cores: dict, base: pygame.Surface, guia: pygame.Rect) -> tuple[int, int]:
    def erro(dx: int, dy: int) -> int:
        soma = 0
        for y in range(guia.top, guia.bottom):
            for x in range(guia.left, guia.right):
                a, b = cores.get((x - dx, y - dy)), base.get_at((x, y))
                soma += _dif(a, b) if a and b.a else 0 if not a and not b.a else 300
        return soma
    return min(((dx, dy) for dx in range(-3, 4) for dy in range(-3, 4)), key=lambda d: erro(*d))


def cara(partes: list[tuple[dict, pygame.Rect]], base: pygame.Surface, guia: pygame.Rect) -> pygame.Surface:
    out = pygame.Surface(SIZE, pygame.SRCALPHA)
    for cores, r in partes:
        dx, dy = encaixe(cores, base, guia)
        print("  encaixe", dx, dy)
        for y in range(r.top, r.bottom):
            for x in range(r.left, r.right):
                c, b = cores.get((x - dx, y - dy)), base.get_at((x, y))
                if c and b.a and _dif(c, b) > MUDOU:
                    out.set_at((x, y), (*c, 255))
    return out


def main(entrada: str, nome: str, *poses: str) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    folha = pygame.image.load(str(RETRATOS / f"{nome}_anim.png")).convert_alpha()
    topo, guia, partes = MEDIDAS[nome]
    casas = [casa(img, n, topo, ESTICA.get(nome, 1.0)) for n in range(4)]
    for n in range(4):
        i = ANIM_FRAMES.index(("idle_0", "talk")[n % 2])
        base = folha.subsurface((i % 4 * SIZE[0], i // 4 * SIZE[1], *SIZE))
        destino = RETRATOS / f"{nome}_cara_{poses[n // 2]}_{n % 2}.png"
        print(destino.stem)
        pygame.image.save(cara([(casas[c], r) for c, r in zip(TROCA.get((nome, n), (n,) * len(partes)), partes)], base, guia), str(destino))


def testa_lisa() -> None:
    """No quadro talk do Ronnie, os riscos da testa viram a pele ao lado (a mesma do idle_0)."""
    _init()
    caminho = str(RETRATOS / "eu_anim.png")
    folha, n = pygame.image.load(caminho).convert_alpha(), ANIM_FRAMES.index("talk")
    r = pygame.Rect(n % 4 * SIZE[0] + 76, n // 4 * SIZE[1] + 97, 25, 7)
    for y in range(r.top, r.bottom):
        pele = folha.get_at((r.left - 1, y))
        for x in range(r.left, r.right):
            if _dif(folha.get_at((x, y)), pele) > 12:
                folha.set_at((x, y), pele)
    pygame.image.save(folha, caminho)


if __name__ == "__main__":
    if sys.argv[1:] == ["--testa"]:
        sys.exit(testa_lisa())
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
