"""O Ronnie com a roupa do atacadão (colete laranja, camiseta cinza e bota), pintada por cima do boneco do jogo.

Sem arte nova: parte dos quadros de assets/png/player, então rosto, cabelo e tamanho são sempre os do boneco. De perfil, o braço da
frente é redesenhado em qualquer posição (`pose`), para ele segurar e jogar; `no_sol` ergue o rosto. Tudo em 64x96, virado para a direita.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game.config import ASSETS

LARANJA = ((120, 44, 14), (196, 78, 20), (236, 112, 30), (250, 146, 52))
FAIXA = ((150, 146, 134), (206, 204, 190), (236, 234, 220))
CAMISA = ((46, 48, 54), (84, 88, 96), (112, 117, 126), (134, 139, 148))
PELE = ((140, 42, 44), (232, 128, 98), (255, 184, 140))              # contorno, sombra, luz
LADOS = ((1, 0), (-1, 0), (0, 1), (0, -1))
OMBRO, BRACO, ANTEBRACO = (27.0, 46.5), 11, 13
# pose -> (ângulo do braço, do antebraço, cabeça para a frente, cabeça para baixo, tronco para a frente, mão); 0 = para baixo, 90 = para a frente
POSES = {"solto": (2, 12, 0, 0, 0, "punho"), "triste": (0, 10, 1, 1, 0, "punho"), "peito": (6, 132, 1, 1, 0, "punho"),
         "olha": (34, 138, 1, 2, 0, "punho"), "baixa": (20, 86, 1, 2, 0, "punho"), "arma": (-46, -22, 0, 0, -1, "punho"),
         "solta": (70, 88, 1, 0, 2, "aberta"), "estica": (72, 94, 1, 0, 2, "aberta")}


def _pele(c) -> bool:
    return c.a > 0 and c.r > 110 and c.r - c.b > 40


def _escuro(c) -> bool:
    return c.a > 0 and max(c.r, c.g, c.b) < 75 and c.r - c.b < 14


@lru_cache(maxsize=None)
def quadro(nome: str) -> pygame.Surface:
    """player/<nome>.png com a roupa do trabalho."""
    im = pygame.image.load(str(ASSETS / "png" / "player" / f"{nome}.png"))
    out = pygame.Surface(im.get_size(), pygame.SRCALPHA, 32)
    out.blit(im, (0, 0))
    im, lado = out.copy(), nome.replace("idle_", "")[0]
    w, h = im.get_size()
    for y in range(40, h):
        for x in range(w):
            c = im.get_at((x, y))
            if not c.a:
                continue
            borda = any(not (0 <= x + i < w and 0 <= y + j < h) or not im.get_at((x + i, y + j)).a for i, j in LADOS)
            novo = None
            if y < 67 and _escuro(c):
                novo = _colete(x, y, lado, borda or max(c.r, c.g, c.b) < 20, borda)
            elif 42 <= y < 53 and _pele(c) and not (lado in "sn" and 24 <= x <= 40) and not (lado == "l" and y < 44 and x > 30):
                luz = (c.r * 3 + c.g * 6 + c.b) // 10
                novo = CAMISA[0 if borda else 1 if luz < 135 or y == 52 else 2 if luz < 175 else 3]
            elif 66 <= y < 87 and _escuro(c):
                novo = tuple(min(255, int(v * 1.55) + 14 + d) for v, d in ((c.r, 0), (c.g, 2), (c.b, 8)))
            elif y >= 85 and max(c.r, c.g, c.b) - min(c.r, c.g, c.b) < 60:
                luz = (c.r + c.g + c.b) / 765
                novo = (int(48 + luz * 110), int(32 + luz * 76), int(26 + luz * 50))
            if novo:
                out.set_at((x, y), novo)
    return out


def _colete(x: int, y: int, lado: str, fundo: bool, borda: bool) -> tuple[int, int, int]:
    k = 0 if fundo else 2 if y < 60 else 1
    if not borda and lado == "l" and x >= 36:
        k = min(3, k + 1)
    em_pe = (25, 26, 38, 39) if lado in "sn" else (35, 36)
    if lado == "s" and y < 48 and abs(x - 32) <= (47 - y) // 2 + 1:
        return CAMISA[1]
    if lado == "s" and x == 32 and y > 47:                           # o zíper
        return LARANJA[0]
    if y in (54, 55, 61, 62) or y < 54 and x in em_pe:
        return FAIXA[0 if k == 0 else 2 if y % 2 == 0 else 1]
    return LARANJA[k]


@lru_cache(maxsize=None)
def _sem_braco() -> pygame.Surface:
    """O perfil parado sem o braço da frente, com as costas do colete no lugar."""
    out = quadro("idle_l_0").copy()
    for y in range(42, 74):
        for x in range(31):
            c = out.get_at((x, y))
            if y < 67:
                out.set_at((x, y), (0, 0, 0, 0) if x < 24 else LARANJA[0] if x == 24 else LARANJA[2] if y < 45 else out.get_at((34, y)))
            elif _pele(c):
                out.set_at((x, y), out.get_at((29, y + 8)) if x >= 25 else (0, 0, 0, 0))
    return out


def _disco(pontos: set, cx: float, cy: float, r: float) -> None:
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 0.3:
                pontos.add((x, y))


def _tubo(pontos: set, a, b, r0: float, r1: float) -> None:
    n = int(math.dist(a, b) * 2) + 1
    for i in range(n + 1):
        k = i / n
        _disco(pontos, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, r0 + (r1 - r0) * k)


def _ponta(p, graus: float, comp: float) -> tuple[float, float]:
    return p[0] + math.sin(math.radians(graus)) * comp, p[1] + math.cos(math.radians(graus)) * comp


def _inclina(img: pygame.Surface, quanto: int) -> pygame.Surface:
    """O tronco vai para a frente (ou para trás) a partir da cintura."""
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA, 32)
    out.blit(img, (0, 66), (0, 66, 64, 30))
    for y in range(66):
        out.blit(img, (round(quanto * min(1.0, (66 - y) / 22)), y), (0, y, 64, 1))
    return out


DOBRA = (196, 92, 74)                                                # as linhas entre os dedos


def _mao(mao, ante: float, jeito: str) -> tuple[set, list]:
    """Os pontos da mão, mais larga que o punho, e as dobras dos dedos."""
    pele: set = set()
    de_lado = ante + 90
    if jeito == "aberta":                                            # palma para cima, quatro dedos juntos e o polegar solto
        palma = _ponta(mao, ante, 1.5)
        _disco(pele, *palma, 3.2)
        _tubo(pele, palma, _ponta(palma, ante - 4, 6), 2.7, 1.7)
        _tubo(pele, mao, _ponta(mao, ante + 40, 4.4), 1.5, 1.1)
        meio = _ponta(palma, ante - 4, 3.4)
        return pele, [_ponta(meio, ante - 4, n) for n in (0, 1, 2)]
    centro = _ponta(mao, ante, 1.2)                                  # punho: um bloco arredondado, com os dedos dobrados
    _tubo(pele, _ponta(centro, de_lado, -0.7), _ponta(centro, de_lado, 0.7), 3.5, 3.5)
    dedos = _ponta(centro, ante, 0.8)
    return pele, [_ponta(dedos, de_lado, n) for n in (-1.6, -0.6, 0.4)] + [_ponta(_ponta(dedos, de_lado, 0.4), ante, 1)]


def _pinta_mao(out: pygame.Surface, pele: set, dobras: list) -> None:
    for x, y in pele:
        if 0 <= x < out.get_width() and 0 <= y < 96:
            borda = any((x + i, y + j) not in pele for i, j in LADOS)
            out.set_at((x, y), PELE[0 if borda else 1 if (x, y + 2) not in pele else 2])
    for x, y in dobras:
        if (round(x), round(y)) in pele:
            out.set_at((round(x), round(y)), DOBRA)


@lru_cache(maxsize=256)
def _montado(braco: int, ante: int, dx: int, dy: int, tronco: int, jeito: str) -> tuple[pygame.Surface, tuple[float, float]]:
    parado = (braco, ante) in ((0, 8), (0, 12))                       # braço solto: é o do próprio boneco
    out = (quadro("idle_l_0") if parado else _sem_braco()).copy()
    if dx or dy:
        cabeca = out.subsurface((0, 0, 64, 43)).copy()
        for y in range(40, 43):                                      # dali para baixo só vai junto a barba
            for x in range(64):
                c = cabeca.get_at((x, y))
                if not (x > 30 and c.r < 100 and c.r - c.b > 8):
                    cabeca.set_at((x, y), (0, 0, 0, 0))
        if dy > 1:                                                   # olhando para baixo: a pálpebra desce
            for y in range(24, 28):
                for x in range(36, 46):
                    c = cabeca.get_at((x, y))
                    if c.a and min(c.r, c.g, c.b) > 120 and c.r - c.b < 60:
                        cabeca.set_at((x, y), (178, 92, 74))
        out.fill((0, 0, 0, 0), (0, 0, 64, 40))
        out.blit(cabeca, (dx, dy))
    if parado:
        return out, (26.0, 70.0)
    if tronco:
        out = _inclina(out, tronco)
    frente = max(-0.25, min(1.0, braco / 70))                        # o ombro vai junto com o braço: esticado, sai do meio do peito
    ombro = (OMBRO[0] + 5 * frente + tronco, OMBRO[1] - max(0.0, frente))
    cotovelo = _ponta(ombro, braco, BRACO)
    mao = _ponta(cotovelo, ante, ANTEBRACO)
    manga, pele = set(), set()
    barra = _ponta(ombro, braco, BRACO * 0.72)
    _tubo(pele, ombro, cotovelo, 3.2, 3.1)
    _tubo(pele, cotovelo, _ponta(cotovelo, ante, ANTEBRACO * 0.45), 3.1, 3.3)       # o antebraço engrossa e afina até o punho
    _tubo(pele, _ponta(cotovelo, ante, ANTEBRACO * 0.45), mao, 3.3, 2.1)
    _tubo(manga, ombro, barra, 3.9, 4.2)
    corte = math.sin(math.radians(braco)), math.cos(math.radians(braco))
    manga = {(x, y) for x, y in manga if (x - barra[0]) * corte[0] + (y - barra[1]) * corte[1] <= 1.0}      # a boca da manga é reta
    tudo = manga | pele
    for x, y in tudo:
        if not (0 <= x < 64 and 0 <= y < 96):
            continue
        borda = any((x + i, y + j) not in tudo for i, j in LADOS)
        sombra = (x, y + 2) not in tudo or (x - 1, y + 1) not in tudo and (x - 2, y) not in tudo
        if (x, y) in manga:
            boca = any((x + i, y + j) in pele and (x + i, y + j) not in manga for i, j in LADOS)
            fora = any(not out.get_at((x + i, y + j)).a for i, j in LADOS if (x + i, y + j) not in tudo and 0 <= x + i < 64)
            contorno = CAMISA[0] if fora or boca else (66, 66, 72)     # por cima do colete, o contorno é mais leve
            out.set_at((x, y), contorno if borda or boca else CAMISA[1 if sombra else 3 if (x, y - 4) not in tudo else 2])
        else:
            perto_da_manga = any((round(x - corte[0] * n), round(y - corte[1] * n)) in manga for n in (1, 2))
            out.set_at((x, y), PELE[0 if borda else 1 if sombra or perto_da_manga else 2])
    _pinta_mao(out, *_mao(mao, ante, jeito))
    return out, _ponta(mao, ante, 1.5)


@lru_cache(maxsize=None)
def no_sol(cabeca: int, fundo: bool, olho_fechado: bool) -> pygame.Surface:
    """De perfil, com o rosto erguido para o sol (cabeca: 0 a 2 pixels para trás no topo); fundo = o peito cheio de ar."""
    img = quadro("idle_l_0").copy()
    if olho_fechado:                                                 # some o branco do olho; fica o risco da pálpebra
        for y in range(24, 30):
            for x in range(36, 46):
                c = img.get_at((x, y))
                if c.a and (c.r - c.b < 60 and max(c.r, c.g, c.b) > 60):
                    img.set_at((x, y), (232, 128, 98) if y < 28 else (110, 48, 40))
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA, 32)
    out.blit(img, (0, 40), (0, 40, 64, 56))
    for y in range(40):
        out.blit(img, (-round(cabeca * (40 - y) / 40), y), (0, y, 64, 1))
    if fundo:                                                        # do peito para cima sobe um pixel
        cheio = out.copy()
        cheio.fill((0, 0, 0, 0), (0, 0, 64, 58))
        cheio.blit(out, (0, 0), (0, 1, 64, 58))
        return cheio
    return out


def pose(a: str, b: str | None = None, k: float = 0.0) -> tuple[pygame.Surface, tuple[float, float]]:
    """O perfil parado na pose a, ou a caminho da b (k de 0 a 1), e onde está a mão."""
    p, q = POSES[a], POSES[b or a]
    k = max(0.0, min(1.0, k))
    br, an, dx, dy, tr = (x + (y - x) * k for x, y in zip(p[:5], q[:5]))
    return _montado(round(br / 4) * 4, round(an / 4) * 4, round(dx), round(dy), round(tr), (q if k > 0.6 else p)[5])


@lru_cache(maxsize=None)
def andando(n: int, triste: bool = False) -> pygame.Surface:
    """Um dos 4 quadros do andar; triste = cabeça baixa."""
    img = quadro(f"l_{n}")
    if not triste:
        return img
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA, 32)
    out.blit(img, (0, 42), (0, 42, 64, 54))
    out.blit(img, (1, 1), (0, 0, 64, 42))
    return out
