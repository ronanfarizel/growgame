"""Arte do Gemini na grade de pixel do jogo, sem borrão.

O Gemini ignora tamanho escrito no texto ("64x64 pixels"), mas respeita uma grade que ele vê. Então:

1. `tabuleiro`: faz a imagem para anexar no Gemini. Um tabuleiro de casinhas cinza em que cada casinha é 1 pixel do
   jogo, com uma moldura onde ele deve desenhar e, opcional, um sprite nosso ao lado como exemplo de estilo.
   No prompt: "redesenhe esta imagem: dentro da moldura, desenhe <X> em pixel art, uma cor chapada por casinha;
   mantenha o tabuleiro e o exemplo".
2. `ler`: lê a imagem que voltou casinha por casinha (a mediana do miolo de cada casa) e devolve um PNG 1x limpo.
   As casinhas que continuaram com a cor do tabuleiro viram transparentes.
3. `cena`: para cena de tela cheia (16:9), que não cabe em tabuleiro: recorta em 16:9, lê em 640x360 casinhas do
   mesmo jeito e amplia 2x sem suavizar (1280x720), como pede o guia de estilo. Substitui o smoothscale, que borrava.

Ideia do tabuleiro tirada do projeto público pixelbanana (MIT); o código aqui é nosso, sem numpy.

    .venv\\Scripts\\python tools\\grade_pixel.py tabuleiro <saida.png> <colunas> <linhas> [--exemplo sprite.png]
    .venv\\Scripts\\python tools\\grade_pixel.py ler <gemini.png> <saida.png> <colunas> <linhas> --moldura
    .venv\\Scripts\\python tools\\grade_pixel.py cena <gemini.jpeg> <saida.png>
"""
from __future__ import annotations

import argparse
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

LADO = 2048                         # o lado maior da imagem que vai para o Gemini
CASA_A, CASA_B = (206, 206, 206), (232, 232, 232)    # as duas cores do tabuleiro
TOL_COR = 12                        # paleta: cor mais longe que isso da paleta continua como está
MOLDURA = (255, 0, 255)             # borda da área de desenho (magenta, como nos briefings)
TOL_FUNDO = 24                      # distância de cor até a casinha contar como "ainda é tabuleiro"


def _init() -> None:
    if not pygame.display.get_init():
        pygame.display.init()
        pygame.display.set_mode((1, 1))


def tabuleiro(cols: int, rows: int, exemplo: pygame.Surface | None = None) -> pygame.Surface:
    """Tabuleiro de cols x rows casinhas para a área de desenho; com exemplo, ele vai ao lado, na mesma escala."""
    ex_cols = exemplo.get_width() + 2 if exemplo is not None else 0
    tot_c, tot_r = cols + 2 + ex_cols, max(rows, exemplo.get_height() if exemplo is not None else 0) + 2
    casa = max(2, LADO // max(tot_c, tot_r))
    s = pygame.Surface((tot_c * casa, tot_r * casa))
    for y in range(tot_r):
        for x in range(tot_c):
            s.fill(CASA_A if (x + y) % 2 else CASA_B, (x * casa, y * casa, casa, casa))
    pygame.draw.rect(s, MOLDURA, (casa - 2, casa - 2, cols * casa + 4, rows * casa + 4), 2)
    if exemplo is not None:
        x0 = (cols + 2) * casa
        for y in range(exemplo.get_height()):
            for x in range(exemplo.get_width()):
                c = exemplo.get_at((x, y))
                if c.a > 127:
                    s.fill(c[:3], (x0 + x * casa, (y + 1) * casa, casa, casa))
    return s


def _mediana(img: pygame.Surface, x0: float, y0: float, w: float, h: float) -> tuple[int, int, int]:
    """Mediana de cada canal no miolo (metade central) de uma casinha: aguenta o ruído do JPEG e a borda torta."""
    xs = range(int(x0 + w * 0.25), max(int(x0 + w * 0.25) + 1, int(x0 + w * 0.75)))
    ys = range(int(y0 + h * 0.25), max(int(y0 + h * 0.25) + 1, int(y0 + h * 0.75)))
    px = [img.get_at((x, y)) for y in ys for x in xs]
    m = len(px) // 2
    return tuple(sorted(p[k] for p in px)[m] for k in range(3))


def _e_fundo(c) -> bool:
    return min(sum((a - b) ** 2 for a, b in zip(c, f)) for f in (CASA_A, CASA_B)) <= TOL_FUNDO ** 2


def ler(img: pygame.Surface, cols: int, rows: int, area: pygame.Rect | None = None, fundo: bool = True) -> pygame.Surface:
    """Lê cols x rows casinhas da área (a imagem inteira se None). fundo=True apaga as casinhas de tabuleiro."""
    area = area or img.get_rect()
    w, h = area.w / cols, area.h / rows
    cor = {(i, j): _mediana(img, area.x + i * w, area.y + j * h, w, h) for j in range(rows) for i in range(cols)}
    vazio = set()
    if fundo:      # balde de tinta a partir da borda: metal cinza-claro no meio do desenho não vira buraco
        fila = [k for k in cor if (k[0] in (0, cols - 1) or k[1] in (0, rows - 1)) and _e_fundo(cor[k])]
        vazio.update(fila)
        while fila:
            i, j = fila.pop()
            for v in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if v in cor and v not in vazio and _e_fundo(cor[v]):
                    vazio.add(v)
                    fila.append(v)
    out = pygame.Surface((cols, rows), pygame.SRCALPHA)
    for (i, j), c in cor.items():
        out.set_at((i, j), (0, 0, 0, 0) if (i, j) in vazio else (*c, 255))
    return out


def _corte_mediano(cores: dict, n: int) -> list[tuple[int, int, int]]:
    """Paleta de n cores por corte mediano ponderado (cor -> quantos pixels)."""
    caixas = [list(cores.items())]

    def peso(cx):
        faixa = max(max(c[k] for c, _ in cx) - min(c[k] for c, _ in cx) for k in range(3))
        return faixa * sum(q for _, q in cx) if len(cx) > 1 else -1

    while len(caixas) < n:
        i = max(range(len(caixas)), key=lambda j: peso(caixas[j]))
        cx = caixas[i]
        if peso(cx) <= 0:
            break
        k = max(range(3), key=lambda k: max(c[k] for c, _ in cx) - min(c[k] for c, _ in cx))
        cx.sort(key=lambda it: it[0][k])
        metade, acc = sum(q for _, q in cx) / 2, 0
        for corte, (_, q) in enumerate(cx):
            acc += q
            if acc >= metade:
                break
        corte = min(max(corte, 0), len(cx) - 2) + 1
        caixas[i:i + 1] = [cx[:corte], cx[corte:]]
    pal = []
    for cx in caixas:
        tot = sum(q for _, q in cx)
        pal.append(tuple(round(sum(c[k] * q for c, q in cx) / tot) for k in range(3)))
    return pal


def _franja(c) -> bool:
    """Tom magenta/vinho que sobra na borda quando o fundo magenta do Gemini é recortado."""
    return c.r > 110 and c.g < 60 and c.b > c.g + 25 and c.r > c.g + 70


def sem_franja(img: pygame.Surface, camadas: int = 2) -> pygame.Surface:
    """Troca a franja magenta da borda pela cor dos vizinhos de dentro, escurecida como contorno."""
    out = img.copy()
    w, h = out.get_size()
    for _ in range(camadas):
        trocar = {}
        for y in range(h):
            for x in range(w):
                c = out.get_at((x, y))
                if c.a < 128 or not _franja(c):
                    continue
                viz4 = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
                if not any(not (0 <= a < w and 0 <= b < h) or out.get_at((a, b)).a < 128 for a, b in viz4):
                    continue                     # só a borda: magenta no meio do desenho é de propósito
                dentro = [out.get_at((a, b)) for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1)
                          if 0 <= a < w and 0 <= b < h and (a, b) != (x, y)]
                dentro = [d for d in dentro if d.a >= 128 and not _franja(d)]
                if dentro:
                    m = [sum(d[k] for d in dentro) / len(dentro) for k in range(3)]
                    trocar[(x, y)] = (*(int(v * 0.55) for v in m), 255)
                else:
                    trocar[(x, y)] = (0, 0, 0, 0)
        if not trocar:
            break
        for xy, c in trocar.items():
            out.set_at(xy, c)
    return out


def paleta_comum(imgs: list[pygame.Surface], n: int = 32) -> list[tuple[int, int, int]]:
    """Uma paleta só para vários quadros (animação): a cor não pisca de um quadro para o outro."""
    cores: dict = {}
    for img in imgs:
        w, h = img.get_size()
        for y in range(h):
            for x in range(w):
                c = img.get_at((x, y))
                if c.a > 127:
                    cores[c[:3]] = cores.get(c[:3], 0) + 1
    return _corte_mediano(cores, n) if len(cores) > n else list(cores)


def paleta(img: pygame.Surface, n: int = 32, pal: list | None = None) -> pygame.Surface:
    """Reduz a arte a ~n cores (o guia pede ~32), sem mexer na transparência; um detalhe de cor que
    a paleta não cobre (TOL_COR) fica como está, para não virar outra cor.
    Tira o ruído de JPEG e os tons de borrão que a redução deixa. pal: usa uma paleta pronta."""
    w, h = img.get_size()
    cores: dict = {}
    for y in range(h):
        for x in range(w):
            c = img.get_at((x, y))
            if c.a > 127:
                cores[c[:3]] = cores.get(c[:3], 0) + 1
    if pal is None:
        if len(cores) <= n:
            return img.copy()
        pal = _corte_mediano(cores, n)
    def dist(p, c):
        return 2 * (p[0] - c[0]) ** 2 + 4 * (p[1] - c[1]) ** 2 + 3 * (p[2] - c[2]) ** 2

    perto = {}
    for c in cores:
        p = min(pal, key=lambda p: dist(p, c))
        perto[c] = p if dist(p, c) <= (3 * TOL_COR) ** 2 else c     # cor que a paleta não cobre fica como está
    out = img.copy()
    for y in range(h):
        for x in range(w):
            c = img.get_at((x, y))
            if c.a > 127:
                out.set_at((x, y), (*perto[c[:3]], c.a))
    return out


def area_da_moldura(img: pygame.Surface, cols: int, rows: int, total_c: int, total_r: int) -> pygame.Rect:
    """Onde fica a área de desenho num tabuleiro de total_c x total_r casinhas (a moldura começa na casa 1)."""
    casa_w, casa_h = img.get_width() / total_c, img.get_height() / total_r
    return pygame.Rect(round(casa_w), round(casa_h), round(cols * casa_w), round(rows * casa_h))


def achar_moldura(img: pygame.Surface) -> pygame.Rect | None:
    """Acha a moldura magenta na imagem que voltou (o Gemini pode mudar o tamanho ou a proporção da imagem toda):
    devolve a área de dentro dela, ou None se não achou."""
    w, h = img.get_size()
    passo = max(1, min(w, h) // 600)
    xs, ys = [], []
    for y in range(0, h, passo):
        for x in range(0, w, passo):
            r, g, b, *_ = img.get_at((x, y))
            if r > 200 and b > 200 and g < 90:
                xs.append(x)
                ys.append(y)
    if len(xs) < 40:
        return None
    xs.sort(); ys.sort()
    k = len(xs) // 200                                    # ignora uns pixels soltos fora da moldura
    x0, x1, y0, y1 = xs[k], xs[-1 - k], ys[k], ys[-1 - k]
    esp = 0                                               # espessura da borda: anda da esquerda até sair do magenta
    meio = (y0 + y1) // 2
    while x0 + esp < x1:
        r, g, b, *_ = img.get_at((x0 + esp, meio))
        if not (r > 200 and b > 200 and g < 90):
            break
        esp += 1
    esp = max(esp, 1)
    return pygame.Rect(x0 + esp, y0 + esp, x1 - x0 + 1 - 2 * esp, y1 - y0 + 1 - 2 * esp)


def cena(img: pygame.Surface, larg: int = 640, alt: int = 360, zoom: int = 2) -> pygame.Surface:
    """Cena de tela cheia: recorta em 16:9, lê larg x alt casinhas e amplia zoom vezes sem suavizar."""
    w, h = img.get_size()
    if w * alt > h * larg:
        nw = round(h * larg / alt)
        img = img.subsurface(((w - nw) // 2, 0, nw, h))
    else:
        nh = round(w * alt / larg)
        img = img.subsurface((0, (h - nh) // 2, w, nh))
    return pygame.transform.scale_by(ler(img, larg, alt, fundo=False), zoom)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tabuleiro")
    t.add_argument("saida"); t.add_argument("cols", type=int); t.add_argument("rows", type=int)
    t.add_argument("--exemplo")
    r = sub.add_parser("ler")
    r.add_argument("entrada"); r.add_argument("saida"); r.add_argument("cols", type=int); r.add_argument("rows", type=int)
    r.add_argument("--tabuleiro", nargs=2, type=int, metavar=("TOTAL_C", "TOTAL_R"),
                   help="a imagem é o tabuleiro inteiro: lê só a área da moldura (pela posição)")
    r.add_argument("--moldura", action="store_true", help="acha a moldura magenta na imagem e lê só dentro dela")
    r.add_argument("--cores", type=int, default=32, help="paleta máxima do resultado (0 = não reduz)")
    pl = sub.add_parser("paleta", help="reduz um PNG pronto a poucas cores")
    pl.add_argument("entrada"); pl.add_argument("saida"); pl.add_argument("--cores", type=int, default=32)
    c = sub.add_parser("cena")
    c.add_argument("entrada"); c.add_argument("saida")
    a = ap.parse_args(argv)
    _init()
    if a.cmd == "tabuleiro":
        ex = pygame.image.load(a.exemplo).convert_alpha() if a.exemplo else None
        s = tabuleiro(a.cols, a.rows, ex)
        pygame.image.save(s, a.saida)
        print(f"{a.saida}: {s.get_width()}x{s.get_height()}, área de desenho {a.cols}x{a.rows} casinhas")
    elif a.cmd == "ler":
        img = pygame.image.load(a.entrada).convert()
        area = area_da_moldura(img, a.cols, a.rows, *a.tabuleiro) if a.tabuleiro else None
        if a.moldura:
            area = achar_moldura(img)
            if area is None:
                sys.exit("não achei a moldura magenta na imagem")
            print(f"moldura em {tuple(area)}: casinha de {area.w / a.cols:.1f} x {area.h / a.rows:.1f} px")
        out = ler(img, a.cols, a.rows, area)
        if a.cores:
            out = paleta(out, a.cores)
        pygame.image.save(out, a.saida)
        print(f"{a.saida}: {out.get_width()}x{out.get_height()} (1x)")
    elif a.cmd == "paleta":
        img = pygame.image.load(a.entrada).convert_alpha()
        out = paleta(img, a.cores)
        pygame.image.save(out, a.saida)
        print(f"{a.saida}: {out.get_width()}x{out.get_height()}, até {a.cores} cores")
    else:
        out = cena(pygame.image.load(a.entrada).convert())
        pygame.image.save(out, a.saida)
        print(f"{a.saida}: {out.get_width()}x{out.get_height()} (640x360 ampliada 2x)")


if __name__ == "__main__":
    sys.exit(main())
