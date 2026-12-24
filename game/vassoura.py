"""A Dona Marta curada, com o boneco do jogo: na manhã seguinte ao primeiro óleo ela varre o corredor no ritmo da música, tira a vassoura
para dançar, joga a vassoura para o alto e gira. O chinelo escapa e acerta o Ronnie, que espiava da porta. A gata não sai da cabeça dela.

As batidas e as falas ficam em game/cenas_vivas.py; a luz e o boneco, em game/cinema.py; o corredor com a porta entreaberta sai de
tools/luz_fim.py. Tudo em função do tempo. Desenha em 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import cinema as c, ui
from game.cinema import H, PASTA, W, Z, k

PNG = PASTA.parent
ARTES = [PASTA / f"{n}.png" for n in ("corredor", "corredor_fresta", *(f"marta_{n}" for n in (
    "varre", "valsa_0", "valsa_1", "gira_0", "gira_1", "gira_2", "gira_3", "pisca", "perto_0", "perto_1", "perto_2")))]
LARGO, MEDIO, ROSTO = (0, 72, 512, 288), (120, 104, 448, 252), (240, 70, 320, 180)      # os três planos em cenas/corredor (640x360)
CHAO, MARTA_X = 664, 760
PORTA_X, SOLEIRA, VAO_X = 416, 556, 337        # onde o Ronnie espia: o meio dele, o chão da porta e a beira da folha aberta
GATOS = (("farofa", 1010), ("fiapo", 1112), ("mingau", 1212))
VOLTA = 1.55                                   # na batida "roda": quanto a vassoura fica no ar
SOLTA, ACERTA = 0.55, 1.0                      # o chinelo sai do pé; o chinelo chega
ABRE_OLHO = 2.5                                # na batida "pisca": a gata
TON, CREME = (150, 96, 60), (255, 240, 200)
NOTA = ("..##.", "..#.#", "..#..", "###..", "###..")


@lru_cache(maxsize=24)
def _solto(caminho: str, z: int, esquerda: bool = False) -> pygame.Surface:
    img = pygame.image.load(str(PNG / f"{caminho}.png")).convert_alpha()
    return pygame.transform.scale_by(pygame.transform.flip(img, True, False) if esquerda else img, z)


def _marta(tela, nome: str, x: float, chao: int, z: int = Z, dy: int = 0) -> None:
    img = c.iluminado(f"marta_{nome}", "normal", z)
    if z == Z:
        c.sombra(tela, round(x), chao - z, 40 - (6 if dy else 0), z)
    tela.blit(img, (round((x - img.get_width() / 2) / z) * z, chao - img.get_height() - dy * z))


def _gato(tela, nome: str, x: int, chao: int, z: int, pula: int = 0) -> None:
    img = _solto(f"world/gato_{nome}", z)
    r = img.get_bounding_rect()
    c.sombra(tela, x, chao - z, r.w // z, z)
    tela.blit(img, (x - r.centerx, chao - r.bottom - pula * z))


def _notas(tela, t: float, x: int, y: int, z: int) -> None:
    """A música sai da porta dela: três notas sobem balançando."""
    if not ui.MOVIMENTO:
        return
    for n in range(3):
        q = (t * 0.42 + n / 3) % 1
        nx = x - 150 * q + 18 * math.sin(t * 3 + n * 2)
        ny = y - 190 * q
        if q < 0.88:
            for j, linha in enumerate(NOTA):
                for i, p in enumerate(linha):
                    if p == "#":
                        tela.fill(CREME if q < 0.7 else (206, 196, 158), (round(nx / z) * z + i * z, round(ny / z) * z + j * z, z, z))


# ---------------------------------------------------------------- varrendo
def _varre(tela, t: float, d: float) -> None:
    z = 7
    tela.blit(c.lugar("corredor", MEDIO), (0, 0))
    for n, (nome, x) in enumerate((("mingau", 960), ("fiapo", 1130))):
        _gato(tela, nome, x, 614, 5, (c.passo(t, 2.5) + n) % 2)
    q = c.anda(t) * 1.25                                      # vai e volta: a varrida é a batida da música
    x = 600 + 42 * math.sin(q * math.tau)
    c.sombra(tela, round(x) + 20, 657, 40, z)
    _marta(tela, "varre", x, 664 - (z if c.passo(t, 2.5) % 2 else 0), z)
    if ui.MOVIMENTO:
        f = (q + 0.25) % 1                                    # o pó sai na passada para a esquerda
        if 0.45 < f < 0.95:
            for n in range(9):
                a = (f - 0.45) * 2
                px = x - 200 - a * (80 + n * 23 % 130)
                py = 654 - math.sin(min(1.0, a * 1.4) * math.pi) * (26 + n * 31 % 64)
                tela.fill((222, 206, 170) if n % 2 else (190, 168, 134), (round(px / z) * z, round(py / z) * z, z, z))


# ---------------------------------------------------------------- o corredor inteiro
def _corredor(tela, t: float, fresta: bool) -> None:
    tela.blit(c.lugar("corredor_fresta" if fresta else "corredor", LARGO), (0, 0))
    _notas(tela, t, 1190, 330, Z)


def _ronnie(tela, nome: str, dx: float = 0, dy: int = 0) -> None:
    """Meio corpo para fora da porta: a folha aberta esconde o lado esquerdo dele."""
    z = 4
    img = c.iluminado(nome, "normal", z) if nome.startswith("pose_") else _solto(f"player/{nome}", z)
    r = img.get_bounding_rect()
    tela.set_clip((VAO_X, 0, W - VAO_X, H))
    tela.blit(img, (round((PORTA_X - r.centerx + dx) / z) * z, SOLEIRA - r.bottom + dy * z))
    tela.set_clip(None)


def _plateia(tela, t: float) -> None:
    for n, (nome, x) in enumerate(GATOS):
        _gato(tela, nome, x, CHAO - 44, 4, 1 if (c.passo(t, 2.4) + n) % 2 else 0)


def _danca(tela, t: float, d: float) -> None:
    abriu = t > 1.3
    _corredor(tela, t, abriu)
    if abriu:
        _ronnie(tela, "ansioso_1" if t > 2.6 else "ansioso_0", -44 * (1 - c.suave(k(t, 1.3, 1.6))))
    _plateia(tela, t)
    q = c.anda(t) * 0.62                                      # dois passos para lá, dois para cá
    ida = math.sin(q * math.tau)
    vira = int(q * 2) % 2
    passo = c.passo(t, 3.7) % 3 == 0                          # um-dois-três: sobe no primeiro
    _marta(tela, f"valsa_{vira}", MARTA_X - 20 + 120 * ida, CHAO, Z, 1 if passo else 0)


@lru_cache(maxsize=4)
def _vassoura(volta: int) -> pygame.Surface:
    """A vassoura sozinha: a palha recortada do sprite da valsa e o cabo de 2 blocos."""
    img = pygame.image.load(str(PASTA / "marta_valsa_0.png")).convert_alpha()
    s = pygame.Surface((22, 84), pygame.SRCALPHA)
    s.blit(img, (0, 0), (48, 8, 22, 26))
    for y in range(26):                                       # sem a mão nem o cabelo que entraram no recorte
        for x in range(22):
            p = s.get_at((x, y))
            if p.a and (x < 2 or p.b > p.r - 24):
                s.set_at((x, y), (0, 0, 0, 0))
    s.fill((46, 22, 24), (8, 25, 4, 58))
    s.fill((140, 84, 46), (9, 25, 2, 57))
    return pygame.transform.scale_by(pygame.transform.rotate(s, 90 * volta), Z)


CHINELO = (".####......", "#cbba##....", "#cbbbbba##.", "#abbbbbbba#", ".#########.")


def _chinelo(tela, x: float, y: float, em_pe: bool) -> None:
    x, y = round(x / Z) * Z, round(y / Z) * Z
    cores = {"#": (52, 26, 26), "a": (128, 78, 58), "b": (166, 106, 74), "c": (196, 140, 100)}
    for j, linha in enumerate(CHINELO):
        for i, p in enumerate(linha):
            if p != ".":
                a, b = (j - 2, i - 5) if em_pe else (i - 5, j - 2)
                tela.fill(cores[p], (x + a * Z, y + b * Z, Z, Z))


def _roda(tela, t: float, d: float) -> None:
    _corredor(tela, t + 4, True)
    f = t - ACERTA
    if f < 0:
        _ronnie(tela, "ansioso_1")
    elif f < 0.55:
        _ronnie(tela, "pose_costas", -8 if f < 0.12 else 0, 1 if f < 0.12 else 0)
    else:
        _ronnie(tela, "ansioso_0")                            # a mão no lugar da chinelada
    _plateia(tela, t)
    if t < VOLTA:
        n = int(t * 7 + t * t * 3.2) if ui.MOVIMENTO else 0   # gira cada vez mais depressa
        _marta(tela, f"gira_{n % 4}", MARTA_X, CHAO, Z, n % 2)
        q = t / VOLTA                                         # sobe, some no alto e volta para a mão
        y = 330 - 1500 * q * (1 - q)
        v = _vassoura(int(t * 9) % 4 if ui.MOVIMENTO and y < 130 else 0)      # só gira acima da cabeça dela
        tela.blit(v, v.get_rect(center=(MARTA_X + 130, round(y / Z) * Z)))
    else:
        g = t - VOLTA
        _marta(tela, "pisca", MARTA_X, CHAO, Z, 0)
        if 0.05 < g < 0.35:
            c.estrela(tela, MARTA_X + 20, 300, 3 if g < 0.2 else 2, CREME)
    if SOLTA <= t < ACERTA:                                   # do pé dela para a testa dele
        q = (t - SOLTA) / (ACERTA - SOLTA)
        _chinelo(tela, MARTA_X - 40 + (PORTA_X + 40 - MARTA_X + 40) * q, 610 + (290 - 610) * q - 170 * math.sin(q * math.pi), int(t * 16) % 2 == 1)
    elif f >= 0:
        if f < 0.24:
            c.estrela(tela, PORTA_X + 40, 282, 5 if f < 0.1 else 3, (255, 226, 130))
        cai = min(1.0, f / 0.4)
        _chinelo(tela, PORTA_X + 60 + 44 * cai, 260 + 330 * cai * cai, cai < 1 and int(t * 12) % 2 == 1)


def _pisca(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("corredor", ROSTO), (0, 0))
    fala = 0.15 < t < 0.95 or 1.25 < t < 1.95
    n = 2 if t >= ABRE_OLHO else 1 if fala and c.passo(t, 6) % 2 or 2.0 <= t < ABRE_OLHO else 0
    img = c.iluminado(f"marta_perto_{n}", "normal", 8)
    tela.blit(img, (360, 66 - (8 if 2.0 <= t and c.passo(t, 3) % 2 and t < ABRE_OLHO else 0)))
    _notas(tela, t, 1080, 420, 8)


DESENHOS = {"varre": _varre, "danca": _danca, "roda": _roda, "pisca": _pisca}
PREPARO = [(c.lugar, "corredor", LARGO), (c.lugar, "corredor_fresta", LARGO), (c.lugar, "corredor", ROSTO),
           *((c.iluminado, f"marta_{n}", "normal", Z) for n in ("valsa_0", "valsa_1", "gira_0", "gira_1", "gira_2", "gira_3", "pisca")),
           (c.iluminado, "pose_costas", "normal", 4), *((_vassoura, n) for n in range(4)),
           *((c.iluminado, f"marta_perto_{n}", "normal", 8) for n in range(3))]


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "varre":
        c.escuro(tela, k(t, 0, 0.5))
    elif nome == "pisca":
        c.escuro(tela, 1 - k(t, d - 0.6, d - 0.05))
    c.barras(tela, 24 if nome in ("danca", "roda") else 0)
