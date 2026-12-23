r"""Deixa a arte do Gemini em pixel art de verdade: um pixel só de tamanho, cor chapada, paleta curta, contorno duro.

O Gemini desenha "imitando" pixel art numa imagem grande. Reduzir com suavização (smoothscale) mistura os vizinhos: o contorno borra,
nascem dezenas de milhares de cores e a cena fica com cara de imagem de IA. Aqui cada pixel do jogo recebe UMA cor da paleta, a mais
votada dentro da casa dele (o contorno escuro pesa mais, para a linha não quebrar), e a paleta é a mesma em todos os quadros da cena.

    .venv\Scripts\python tools\pixelar.py <saida_dir> <img0.png> [<img1.png> ...] [--cores 72] [--pixel 2] [--contorno]

Todas as imagens da mesma chamada dividem a paleta. A saída tem o tamanho da entrada; `--pixel` é o lado do pixel de arte:
2 no plano fechado; 1 (o pixel dos retratos) no plano aberto, em que o rosto tem menos de uns 60 px e o 2 desmancharia óculos e boca.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

CORES = 72
PESO_LINHA = 1.7          # voto do traço: a cor mais escura que o resto da casa
TRACO = 0.055             # quanto mais escura (Oklab L) para contar como traço
CROMA = 1.6               # quanto a cor vale perto do claro/escuro (senão o verde pequeno vira marrom)
SOLTO = 0.012             # pixel sozinho mais perto que isso do vizinho some; brilho de olho fica


def oklab(r: int, g: int, b: int) -> tuple[float, float, float]:
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = lin(r), lin(g), lin(b)
    x = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    y = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    z = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z,
            CROMA * (1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z),
            CROMA * (0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z))


def _d(p, q) -> float:
    return (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2


class Paleta:
    """k-médias em Oklab sobre as cores das imagens; cor rara conta pela raiz da área, para não sumir."""

    def __init__(self, buffers: list[bytes], n: int):
        soma: dict[int, list[int]] = {}
        for buf in buffers:
            for i in range(0, len(buf), 4 * 3):          # um pixel em cada três basta para a paleta
                if buf[i + 3] < 128:
                    continue
                r, g, b = buf[i], buf[i + 1], buf[i + 2]
                s = soma.setdefault((r >> 3) << 10 | (g >> 3) << 5 | b >> 3, [0, 0, 0, 0])
                s[0] += r; s[1] += g; s[2] += b; s[3] += 1
        pts = []
        for r, g, b, q in soma.values():
            if q >= 3:
                pts.append((oklab(r // q, g // q, b // q), q ** 0.5, (r // q, g // q, b // q)))
        pts.sort(key=lambda p: -p[1])
        cen = [pts[0][0]]
        longe = [_d(p[0], cen[0]) for p in pts]
        while len(cen) < min(n, len(pts)):
            i = max(range(len(pts)), key=lambda i: longe[i] * pts[i][1])
            cen.append(pts[i][0])
            longe = [min(a, _d(p[0], cen[-1])) for a, p in zip(longe, pts)]
        for _ in range(6):
            grupos = [[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0] for _ in cen]
            for lab, w, rgb in pts:
                g = grupos[min(range(len(cen)), key=lambda k: _d(lab, cen[k]))]
                for k in range(3):
                    g[k] += lab[k] * w
                    g[k + 3] += rgb[k] * w
                g[6] += w
            cen = [tuple(v / g[6] for v in g[:3]) if g[6] else c for g, c in zip(grupos, cen)]
        self.rgb = [tuple(round(v / g[6]) for v in g[3:6]) if g[6] else (0, 0, 0) for g in grupos]
        self.lab = [oklab(*c) for c in self.rgb]
        self._cache: dict[int, int] = {}

    def indice(self, r: int, g: int, b: int) -> int:
        k = (r >> 2) << 12 | (g >> 2) << 6 | b >> 2
        i = self._cache.get(k)
        if i is None:
            lab = oklab(r, g, b)
            i = self._cache[k] = min(range(len(self.lab)), key=lambda j: _d(lab, self.lab[j]))
        return i


def pixela(img: pygame.Surface, pal: Paleta, cols: int, rows: int, linha_peso: float = PESO_LINHA) -> pygame.Surface:
    """A imagem lida em cols x rows casas, uma cor da paleta por casa (a mais votada). Transparência dura."""
    w, h = img.get_size()
    buf = pygame.image.tobytes(img, "RGBA")
    grade = []
    for y in range(rows):
        y0, y1 = y * h // rows, max(y * h // rows + 1, (y + 1) * h // rows)
        linha = []
        for x in range(cols):
            x0, x1 = x * w // cols, max(x * w // cols + 1, (x + 1) * w // cols)
            votos: dict[int, float] = {}
            vazio = 0
            for yy in range(y0, y1):
                for i in range((yy * w + x0) * 4, (yy * w + x1) * 4, 4):
                    if buf[i + 3] < 128:
                        vazio += 1
                    else:
                        k = pal.indice(buf[i], buf[i + 1], buf[i + 2])
                        votos[k] = votos.get(k, 0) + 1
            if len(votos) > 1:                        # linha de 1 px não vira pontilhado
                claro = max(pal.lab[k][0] for k in votos)
                votos = {k: v * linha_peso if pal.lab[k][0] < claro - TRACO else v for k, v in votos.items()}
            linha.append(-1 if vazio * 2 > (y1 - y0) * (x1 - x0) or not votos else max(votos, key=votos.get))
        grade.append(linha)
    for y in range(1, rows - 1):                      # ruído do JPEG: pixel sozinho, quase da cor do vizinho
        for x in range(1, cols - 1):
            i = grade[y][x]
            viz = (grade[y - 1][x], grade[y + 1][x], grade[y][x - 1], grade[y][x + 1])
            if i < 0 or i in viz or -1 in viz:
                continue
            m = max(set(viz), key=viz.count)
            if viz.count(m) >= 2 and _d(pal.lab[i], pal.lab[m]) < SOLTO:
                grade[y][x] = m
    out = bytearray()
    for linha in grade:
        for i in linha:
            out += bytes((0, 0, 0, 0)) if i < 0 else bytes((*pal.rgb[i], 255))
    return pygame.image.frombytes(bytes(out), (cols, rows), "RGBA")


def contorno(img: pygame.Surface, cor=(38, 18, 30), forca: float = 0.75) -> pygame.Surface:
    """Contorno escuro de 1 px na silhueta, como o do Ronnie e o da Dona Marta. Migalha solta em volta some."""
    out = img.copy()
    w, h = img.get_size()
    m = pygame.mask.from_surface(img, 127)
    for c in m.connected_components():
        if c.count() < 6:
            for x, y in ((x, y) for y in range(h) for x in range(w) if c.get_at((x, y))):
                out.set_at((x, y), (0, 0, 0, 0))
                m.set_at((x, y), 0)
    for y in range(h):
        for x in range(w):
            if m.get_at((x, y)) and any(0 <= a < w and 0 <= b < h and not m.get_at((a, b))
                                        for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                c = out.get_at((x, y))
                out.set_at((x, y), (*(round(c[k] + (cor[k] - c[k]) * forca) for k in range(3)), 255))
    return out


def pixelar(imgs: list[pygame.Surface], tamanho: tuple[int, int] | None = None, pixel: int = 2, cores: int = CORES,
            linha: float = PESO_LINHA) -> list[pygame.Surface]:
    """Os quadros de uma cena em `tamanho` (None: cada um no seu), com pixels de arte de lado `pixel` e a mesma paleta."""
    pal = Paleta([pygame.image.tobytes(i, "RGBA") for i in imgs], cores)
    out = []
    for i in imgs:
        w, h = tamanho or i.get_size()
        out.append(pygame.transform.scale(pixela(i, pal, w // pixel, h // pixel, linha), (w, h)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("saida"); ap.add_argument("imagens", nargs="+")
    ap.add_argument("--cores", type=int, default=CORES); ap.add_argument("--pixel", type=int, default=2)
    ap.add_argument("--linha", type=float, default=PESO_LINHA, help="1.0 onde há persiana ou grade: listra fina vira chuvisco com reforço")
    ap.add_argument("--contorno", action="store_true", help="retrato com fundo transparente: contorno escuro na silhueta")
    a = ap.parse_args()
    fs = [Path(f) for f in a.imagens]
    ims = [pygame.image.load(str(f)) for f in fs]
    Path(a.saida).mkdir(parents=True, exist_ok=True)
    for f, s in zip(fs, pixelar(ims, None, a.pixel, a.cores, a.linha)):
        pygame.image.save(contorno(s) if a.contorno else s, str(Path(a.saida) / f.name))
    print(len(fs), "imagens,", a.cores, "cores")
