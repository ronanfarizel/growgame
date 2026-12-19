r"""Põe no jogo as artes soltas do Gemini (19/12): carta do banco, mochila, ícones Vídeos/Banco e embalagens.

Uso:
    .venv\Scripts\python tools\arte_solta.py <pasta folhas_brutas do zip v3>

As folhas vêm ampliadas. Para voltar ao pixel de verdade, mede o tamanho do quadradinho (grade) e lê a cor do centro
de cada um: o borrão e o halo do magenta ficam na borda dos quadradinhos e somem.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from cenas import INTRO_SIZE, to_16x9  # noqa: E402
from cenas_roteiro import dentro_da_moldura  # noqa: E402
from game.config import ASSETS  # noqa: E402

PNG = ASSETS / "png"


def fundo(c) -> bool:
    """Magenta ou o halo claro dele."""
    r, g, b = c[0], c[1], c[2]
    return min(r, b) > 120 and min(r, b) - g > 55


def perfil(img: pygame.Surface, r: pygame.Rect, eixo: int) -> list[float]:
    """Quanto a cor muda de um pixel para o seguinte ao longo do eixo (0 = x), somado em várias linhas."""
    n, m = (r.w, r.h) if eixo == 0 else (r.h, r.w)
    out = [0.0] * n
    for j in range(0, m, max(1, m // 90)):
        ant = None
        for i in range(n):
            c = img.get_at((r.x + i, r.y + j) if eixo == 0 else (r.x + j, r.y + i))
            if ant is not None:
                out[i] += min(120, abs(c.r - ant.r) + abs(c.g - ant.g) + abs(c.b - ant.b))
            ant = c
    return out


def grade(p: list[float], menor: float = 5.0, maior: float = 15.0) -> tuple[float, float]:
    """(tamanho, início) do quadradinho: o passo em que as mudanças de cor caem mais na linha da grade."""
    media, melhor = sum(p) / len(p), (0.0, 0.0, 0.0)
    passo = menor
    while passo <= maior:
        for k in range(int(passo)):
            ks = [int(k + i * passo) for i in range(int((len(p) - k - 2) / passo))]
            v = sum(p[q] + p[q + 1] for q in ks) / (2 * len(ks)) / media * passo ** 0.5   # não preferir submúltiplos
            if v > melhor[0]:
                melhor = (v, passo, k)
        passo += 0.025
    return melhor[1], melhor[2]


def pixel_art(img: pygame.Surface, regiao: pygame.Rect) -> pygame.Surface:
    """Recorta o desenho da região e devolve no tamanho de pixel original, com fundo transparente."""
    xs, ys = [], []
    for y in range(regiao.y, regiao.bottom, 4):
        for x in range(regiao.x, regiao.right, 4):
            if not fundo(img.get_at((x, y))):
                xs.append(x)
                ys.append(y)
    r = pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)).inflate(20, 20).clip(img.get_rect())
    (px, ox), (py, oy) = grade(perfil(img, r, 0)), grade(perfil(img, r, 1))
    w, h = int((r.w - ox) / px), int((r.h - oy) / py)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for j in range(h):
        for i in range(w):
            c = img.get_at((int(r.x + ox + (i + 0.5) * px), int(r.y + oy + (j + 0.5) * py)))
            if fundo(c):
                continue
            if min(c.r, c.b) - c.g > 16:                 # magenta vazado na borda: vira cinza do plástico
                if c.g < 70:
                    continue
                c = pygame.Color(c.g, min(255, c.g + 4), min(255, c.g + 14))
            out.set_at((i, j), (c.r, c.g, c.b, 255))
    out = out.subsurface(out.get_bounding_rect()).copy()
    for canto in ((0, 0), (out.get_width() - 1, 0), (0, out.get_height() - 1),
                  (out.get_width() - 1, out.get_height() - 1)):
        out.set_at(canto, (0, 0, 0, 0))                  # ponta arredondada
    print(f"    quadradinho {px:.2f} x {py:.2f}, desenho {out.get_size()}")
    return out


def icone24(img: pygame.Surface) -> pygame.Surface:
    """Reduz para caber em 24x24 sem borrar a borda."""
    k = min(24 / img.get_width(), 24 / img.get_height())
    w, h = max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))
    peq = pygame.transform.smoothscale(img, (w, h))
    out = pygame.Surface((24, 24), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            c = peq.get_at((x, y))
            if c.a > 110:
                out.set_at((x + (24 - w) // 2, y + (24 - h) // 2), (c.r, c.g, c.b, 255))
    return out


def main() -> None:
    pasta = Path(sys.argv[1])
    pygame.init()
    pygame.display.set_mode((1, 1))

    arquivos = {"carta": "item10_carta_do_banco", "mochila": "item11_mochila", "icones": "item12_icones_pc",
                "embalagens": "item13_embalar"}

    def folha(nome: str) -> pygame.Surface:
        print(" ", nome)
        return pygame.image.load(str(pasta / f"{arquivos[nome]}.png")).convert()

    def salva(img: pygame.Surface, nome: str) -> None:
        pygame.image.save(img, str(PNG / f"{nome}.png"))

    f = folha("carta")
    salva(to_16x9(f, dentro_da_moldura(f), INTRO_SIZE), "cenas/carta_banco")
    f = folha("mochila")
    salva(pixel_art(f, f.get_rect()), "world/mochila")
    f = folha("icones")
    w, h = f.get_size()
    for i, nome in enumerate(("videos", "banco")):
        salva(icone24(pixel_art(f, pygame.Rect(i * w // 2, 0, w // 2, h))), f"pc/app_{nome}")
    f = folha("embalagens")
    for nome, a, b in (("saco_aberto", 0.05, 0.345), ("saco_fechado", 0.345, 0.67), ("bud_mesa", 0.67, 0.97)):
        salva(pixel_art(f, pygame.Rect(int(a * w), 0, int((b - a) * w), h)), f"inspecao/{nome}")


if __name__ == "__main__":
    main()
