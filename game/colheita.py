"""A primeira colheita, com o boneco do jogo (pedido do Ronan, 23/12: "quero cinematográfico, nesse formato de pixel"). A luz do quarto conta
o dia passando: de tarde ele corta a flor de joelhos ao lado do vaso e ergue contra o sol; no pôr do sol dichava na beira da cama; de noite
a chama do isqueiro é a única luz; de perto, a brasa acende o rosto, a fumaça sai e o olho abre vermelho; de longe, ele ri sozinho.

As batidas e as falas ficam em game/cenas_vivas.py; a luz, a fumaça e o boneco, em game/cinema.py. Tudo em função do tempo.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import cinema as c, ui
from game.cinema import PASTA, Z, ZP, k, suave

POSES = ("joelho_corta", "joelho_flor", "joelho_ergue", "joelho_orgulho", "dichava_0", "dichava_1", "acende", "brisa", "ri")
ROSTOS = ("puxa", "sopra", "meio", "brisa")
LUGARES = ("quarto_tarde", "quarto_ouro", "quarto_por", "quarto_lua", "quarto_chama")
ARTES = [PASTA / f"{n}.png" for n in (*LUGARES, *(f"pose_{p}" for p in POSES), *(f"perto_{r}" for r in ROSTOS))]
CHAO = 692
JOELHO_X, CAMA_X, VASO = 846, 700, (1004, 698)
ZV = 3                                         # o vaso e a planta
CORTE = 1.9                                    # na batida "corta": a tesoura fecha
ERGUE, SORRI = 0.35, 2.3                       # na batida "ergue"
RISCA, PEGA, APAGA = 0.7, 0.95, 2.9            # na batida "acende": a faísca, a chama e o isqueiro fechando
SOLTA = 4.2                                    # quanto dura a batida "solta"
SOPRA, PARA = 0.5, 2.7                         # na batida "solta": a fumaça sai da boca
ABRE, VERMELHO = 0.9, 2.5                      # na batida "brisa": abre o olho, ainda rosado; depois do piscar, vermelho
DE_PERTO, ROSTO_X = (226, 20, 320, 180), 150   # o pedaço do quarto atrás do rosto
SOL = (255, 240, 176)
FUMO, FUMO_LUA = ((150, 152, 176), (196, 198, 214), (232, 234, 242)), ((104, 112, 158), (150, 160, 204), (200, 210, 240))

SUMINDO = (72, 82, 130)


@lru_cache(maxsize=8)
def _planta(cortada: bool, luz: str) -> pygame.Surface:
    planta = pygame.image.load(str(PASTA.parent / "plants" / "default_pronta.png")).convert_alpha()
    if cortada:                                               # falta a flor de cima
        planta.fill((0, 0, 0, 0), (0, 0, 64, 40))
        planta.fill((96, 128, 62), (31, 36, 2, 6))
    vaso = pygame.image.load(str(PASTA.parent / "world" / "vaso.png")).convert_alpha()
    s = pygame.Surface((64, 134), pygame.SRCALPHA)
    s.blit(vaso, (0, 82))
    s.blit(planta, (0, 0))
    s.fill((*c.LUZ[luz][0], 255), special_flags=pygame.BLEND_RGBA_MULT)
    return pygame.transform.scale_by(s, ZV)


def _vaso(tela, cortada: bool, luz: str) -> None:
    c.sombra(tela, VASO[0], VASO[1] - 6, 42)
    p = _planta(cortada, luz)
    tela.blit(p, p.get_rect(midbottom=VASO))


# ---------------------------------------------------------------- de tarde
def _corta(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("quarto_tarde"), (0, 0))
    c.poeira(tela, t, (900, 130, 200, 540, -330), SOL, 26)
    _vaso(tela, t >= CORTE, "tarde")
    c.sombra(tela, JOELHO_X - 40, CHAO - 6, 66)
    tenta = any(a <= t < a + 0.12 for a in (0.9, 1.3))        # mede o corte duas vezes antes
    canto = c.pose(tela, "joelho_corta" if t < CORTE else "joelho_flor", JOELHO_X, CHAO, "tarde", ar=int(tenta or t > CORTE + 1.2 and int(t * 0.9) % 2))
    f = t - CORTE
    x, y = canto[0] + 62 * Z, canto[1] + 62 * Z
    if 0 <= f < 0.2:
        c.estrela(tela, x, y, 3 if f < 0.1 else 5, SOL)
    if 0 <= f < 1.4:                                          # as folhinhas caem e pousam no piso
        for n in range(8):
            v = 0.6 + (n * 37 % 10) / 14
            px, py = x + (n * 53 % 90 - 40) * (0.4 + f), min(CHAO - 4 + n % 3 * Z, y - 70 * v * f + 420 * f * f)
            tela.fill((74, 128, 52) if n % 2 else (128, 166, 72), (round(px / Z) * Z, round(py / Z) * Z, Z * 2, Z))


def _ergue(tela, t: float, d: float) -> None:
    c.troca(tela, "quarto_tarde", "quarto_ouro", suave(k(t, ERGUE, ERGUE + 0.9)))
    c.poeira(tela, t + 9, (900, 130, 200, 540, -330), SOL, 34)
    _vaso(tela, True, "ouro")
    c.sombra(tela, JOELHO_X - 40, CHAO - 6, 66)
    nome = "joelho_flor" if t < ERGUE else "joelho_ergue" if t < SORRI else "joelho_orgulho"
    canto = c.pose(tela, nome, JOELHO_X, CHAO, "ouro" if t >= ERGUE else "tarde", ar=int(ERGUE <= t < ERGUE + 0.12 or t > SORRI and int(t * 0.9) % 2))
    if t > ERGUE + 0.2:                                       # a resina brilha, um ponto de cada vez
        for n, (x, y) in enumerate(((56, 8), (66, 17), (52, 20), (61, 26))):
            q = (t * 0.8 + n * 0.27) % 1
            if q < 0.36:
                c.estrela(tela, canto[0] + x * Z, canto[1] + y * Z, 2 if 0.1 < q < 0.26 else 1, SOL)


# ---------------------------------------------------------------- o sol caindo
def _dichava(tela, t: float, d: float) -> None:
    c.troca(tela, "quarto_ouro", "quarto_por", k(t, 0, 1.1))
    c.poeira(tela, t, (900, 150, 200, 500, -420), (255, 196, 120), 22)
    _vaso(tela, True, "por")
    c.sombra(tela, CAMA_X - 6, CHAO - 6, 40)
    gira = c.passo(t, 5) % 2 if t % 1.6 < 1.2 else 0          # três voltas, uma pausa
    c.pose(tela, f"dichava_{gira}", CAMA_X, CHAO, "por")


# ---------------------------------------------------------------- a chama no escuro
CHAMA = (("..a..", ".aba.", ".bcb.", "abcba", ".bcb.", "..d.."), ("...a.", "..ab.", ".abb.", ".bcba", ".bcb.", "..d.."), (".a...", ".ba..", ".bba.", "abcb.", ".bcb.", "..d.."))
CORES = {"a": (232, 96, 32), "b": (255, 184, 64), "c": (255, 250, 206), "d": (92, 130, 230)}


@lru_cache(maxsize=3)
def _chama(n: int) -> pygame.Surface:
    s = pygame.Surface((5, 6), pygame.SRCALPHA)
    for y, linha in enumerate(CHAMA[n]):
        for x, v in enumerate(linha):
            if v in CORES:
                s.set_at((x, y), CORES[v])
    return pygame.transform.scale_by(s, Z)


def _acende(tela, t: float, d: float) -> None:
    aceso = PEGA <= t < APAGA
    treme = c.passo(t, 9) * 7 % 5 % 2
    tela.blit(c.lugar("quarto_chama" if aceso else "quarto_lua"), (0, 0))
    if not aceso:
        c.escuro(tela, 0.8)
    _vaso(tela, True, "lua")
    c.sombra(tela, CAMA_X - 6, CHAO - 6, 40)
    x, y = c.pose(tela, "acende", CAMA_X, CHAO, f"chama_{treme}" if aceso else "lua")
    if aceso:
        tela.blit(_chama(c.passo(t, 9) * 5 % 3), (x + 64 * Z, y + 40 * Z))
    elif RISCA <= t < RISCA + 0.1:
        c.estrela(tela, x + 66 * Z, y + 45 * Z, 2, (255, 200, 110))
    if t >= PEGA + 0.5:                                       # a ponta pegou
        tela.fill((255, 110, 40), (x + 64 * Z, y + 39 * Z, Z, Z))


# ---------------------------------------------------------------- de perto
def _atras(tela) -> None:
    tela.blit(c.lugar("quarto_lua", DE_PERTO), (0, 0))


def _fio(tela, x: float, y: float, t: float, tons, z: int, n: int = 9) -> None:
    """O fiozinho de fumaça que sobe da ponta acesa."""
    bolas = []
    for i in range(n):
        q = (i + c.anda(t) * 3.2) % n
        bolas.append((x + math.sin(q * 0.9 + t * 0.8) * (4 + q * 3), y - q * 2.6 * z, q / n))
    for bx, by, q in bolas:                                   # some ficando da cor da noite
        cor = tons[1] if q < 0.45 else tons[0] if q < 0.75 else SUMINDO
        tela.fill(cor, (round(bx / z) * z, round(by / z) * z, z * (2 if q < 0.6 else 1), z))


def _puxa(tela, t: float, d: float) -> None:
    _atras(tela)
    forca = suave(k(t, 0.5, 1.3)) - suave(k(t, 2.5, 3.0))     # a brasa cresce enquanto ele puxa
    grau = min(2, int(forca * 2.6 + (0.3 if c.passo(t, 8) % 3 else 0)))
    x, y = c.perto(tela, "puxa", ROSTO_X, f"brasa_{grau}", dy=-1 if 0.9 < t < 2.9 else 0)
    if grau:
        for a, b in ((60, 41), (61, 42), (61, 43)) + (((60, 40), (62, 42)) if grau == 2 else ()):
            tela.fill((255, 226, 120) if grau == 2 and a < 62 else (255, 140, 50), (x + a * ZP, y + b * ZP, ZP, ZP))
    if t > 2.7 or t < 0.6:
        _fio(tela, x + 61 * ZP, y + 39 * ZP, t, FUMO_LUA, ZP)


def _nuvem(agora: float, boca: tuple[float, float], ate: float) -> list:
    """O sopro: sai fino e rápido da boca, freia, sobe e abre."""
    bolas = []
    for n in range(44):
        nasce = n * 0.05
        idade = agora - nasce
        if idade <= 0 or nasce > ate:
            continue
        freia = 1 - math.exp(-idade * 1.5)
        lado = math.sin(n * 2.4) * freia
        x = boca[0] + 560 * freia * (0.72 + n * 7 % 10 / 28) + idade * 16
        y = boca[1] + lado * 104 - 30 * idade - 40 * freia
        murcha = max(0.0, idade - 1.5) * (3.4 + n % 3)
        bolas.append((x, y, round(min(8, 1 + int(freia * 7.5 + n % 3)) - murcha)))
    return bolas


def _solta(tela, t: float, d: float) -> None:
    _atras(tela)
    x, y = c.perto(tela, "sopra", ROSTO_X, "luar", dy=-1 if t < SOPRA + 0.2 else 0)
    c.fumaca(tela, _nuvem(c.parado(t, 2.0) - SOPRA, (x + 45 * ZP, y + 41 * ZP), PARA - SOPRA), FUMO_LUA, ZP)


def _resto(tela, t: float) -> None:
    """O que sobrou da fumaça no quarto: fiapos que andam devagar e encolhem."""
    for n, (x, y, w) in enumerate(((850, 150, 24), (1010, 300, 20), (790, 420, 16))):
        w = min(w - int(t * (1.6 + n % 2)), int((t - 0.35 - n * 0.2) * 34))      # nasce quando a nuvem se desmancha
        if w > 3:
            c.faixa(tela, x + c.anda(t) * (12 + n * 3), y - c.anda(t) * 4, w, FUMO_LUA[0] if t < 2.4 else SUMINDO, ZP)


def _brisa(tela, t: float, d: float) -> None:
    _atras(tela)
    _resto(tela, t)
    if t < ABRE:
        nome = "sopra"
    else:
        nome = "meio" if t < VERMELHO else "brisa"
    canto = c.perto(tela, nome, ROSTO_X, "luar", dy=-1 if c.passo(t, 0.6) % 2 else 0)
    if ui.MOVIMENTO and t < 2:                                # o resto da nuvem da batida anterior, encolhendo
        c.fumaca(tela, _nuvem(SOLTA - SOPRA + t, (canto[0] + 45 * ZP, 720 - 65 * ZP + 41 * ZP), PARA - SOPRA), FUMO_LUA, ZP)
    if nome != "sopra" and (VERMELHO - 0.09 <= t < VERMELHO + 0.12 or 3.9 <= t < 4.1):      # o piscar pesado, em que o olho avermelha
        c.pisca(tela, canto, nome, "luar", 0.0)


# ---------------------------------------------------------------- de longe, de noite
def _de_longe(tela, t: float, nome: str, ar: int) -> None:
    tela.blit(c.lugar("quarto_lua"), (0, 0))
    c.poeira(tela, t, (900, 150, 200, 520, -280), (150, 172, 226), 16)
    _vaso(tela, True, "lua")
    c.sombra(tela, CAMA_X + 24, CHAO - 6, 46)
    x, y = c.pose(tela, nome, CAMA_X, CHAO, "luar", ar=ar)
    if c.passo(t, 2) % 4:
        tela.fill((255, 120, 44), (x + 72 * Z, y + 56 * Z, Z, Z))
    _fio(tela, x + 72 * Z, y + 54 * Z, t, FUMO_LUA, Z, 14)


def _ri(tela, t: float, d: float) -> None:
    ri = 0.5 < t < 2.7
    _de_longe(tela, t, "ri" if ri else "brisa", c.passo(t, 7) % 2 if ri else 0)          # o ombro sacode com a risada


def _esquece(tela, t: float, d: float) -> None:
    _de_longe(tela, t + 5, "ri" if 3.1 < t < 3.9 else "brisa", c.passo(t, 0.9) % 2)


DESENHOS = {"corta": _corta, "ergue": _ergue, "dichava": _dichava, "acende": _acende, "puxa": _puxa, "solta": _solta, "brisa": _brisa,
            "ri": _ri, "esquece": _esquece}


PREPARO = [(c.lugar, "quarto_ouro"), (c.iluminado, "pose_joelho_flor", "tarde", Z), (c.iluminado, "pose_joelho_ergue", "ouro", Z), (c.iluminado, "pose_joelho_orgulho", "ouro", Z),
           (c.iluminado, "pose_dichava_0", "por", Z), (c.iluminado, "pose_dichava_1", "por", Z), (c.lugar, "quarto_por"), (c.lugar, "quarto_lua"),
           (c.lugar, "quarto_chama"), *((c.iluminado, "pose_acende", luz, Z) for luz in ("lua", "chama_0", "chama_1")), (c.lugar, "quarto_lua", DE_PERTO),
           *((c.iluminado, "perto_puxa", f"brasa_{n}", ZP) for n in range(3)), *((c.iluminado, f"perto_{r}", "luar", ZP) for r in ("sopra", "meio", "brisa")),
           (c.iluminado, "pose_brisa", "luar", Z), (c.iluminado, "pose_ri", "luar", Z)]


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "corta":
        c.escuro(tela, k(t, 0, 0.7))
    elif nome == "esquece":
        c.escuro(tela, 1 - k(t, d - 0.9, d - 0.05))
    c.barras(tela, 0 if nome in ("puxa", "solta", "brisa") else 52)
