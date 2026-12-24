"""Os gestos longos do Ronnie, batida por batida: o quadro, quanto dura, o som e o que acontece nela.

Uma tabela por ação: o desenho, o som e as partículas (game/fx.py) leem dela, então acontecem sempre juntos. Quem toca é
game/scenes.py. Os retoques nos quadros são feitos ao carregar, só na memória.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

CINTURA = 62                       # y do quadro de 96x96 em que o tronco vira perna
PESCOCO = 43


@dataclass(frozen=True)
class Batida:
    dur: float
    quadro: str                    # "<ação>_<n>"
    som: str = ""                  # toca quando a batida começa
    faz: str = ""                  # o que a cena anima nela: "acende", "traga", "sopra"...
    dx: int = 0                    # o corpo inclina para a frente (px, na altura da cabeça; os pés não saem do lugar)
    dy: int = 0                    # e abaixa (positivo) ou se ergue (negativo)
    corte: int = CINTURA           # até onde ele se mexe: PESCOCO mexe só a cabeça


def batida(tabela: list[Batida], t: float) -> tuple[int, float]:
    """(índice da batida em t, quanto dela já passou, de 0 a 1)."""
    for i, b in enumerate(tabela):
        if t < b.dur:
            return i, max(0.0, t) / b.dur
        t -= b.dur
    return len(tabela) - 1, 1.0


def duracao(tabela: list[Batida]) -> float:
    return sum(b.dur for b in tabela)


def tronco(img: pygame.Surface, dy: int, dx: int = 0, corte: int = CINTURA) -> pygame.Surface:
    """O mesmo quadro com o corpo, do corte para cima, dy px mais baixo e inclinado dx px. Os pés não saem do lugar."""
    w = img.get_width()
    s = img.copy()
    s.fill((0, 0, 0, 0), (0, 0, w, corte + min(0, dy)))
    s.blit(img, (0, max(0, dy)), (0, max(0, -dy), w, corte + min(0, dy)))
    if dx:
        reto, passo = s.copy(), corte / (abs(dx) + 0.5)                  # cada faixa anda 1 px a mais que a de baixo
        s.fill((0, 0, 0, 0), (0, 0, w, corte))
        for y in range(corte):
            anda = min(abs(dx), round((corte - y) / passo + 0.5))
            s.blit(reto, (anda if dx > 0 else -anda, y), (0, y, w, 1))
    return s


def agua(img: pygame.Surface, k: int) -> pygame.Surface:
    """regar_2 com o fio de água correndo: as faixas claras e escuras descem (k de 0 a 2)."""
    s = img.copy()
    for y in range(56, s.get_height()):
        for x in range(58, s.get_width()):
            c = s.get_at((x, y))
            if c.a > 127 and c.b > 140 and c.b > c.r + 50:
                s.set_at((x, y), pygame.Color(("#8fd0ff", "#5fa8f0", "#cfeaff")[((y - k * 4) % 12) // 4]))
    return s


def quadros(nome: str, frames: list[pygame.Surface]) -> list[pygame.Surface]:
    """O quadro de cada batida do gesto, já inclinado e com a água correndo. Feito uma vez, ao carregar."""
    out = []
    for i, b in enumerate(GESTOS[nome]):
        img = frames[int(b.quadro.rsplit("_", 1)[1])]
        if b.quadro == "regar_2":
            img = agua(img, i % 3)
        out.append(tronco(img, b.dy, b.dx, b.corte) if b.dx or b.dy else img)
    return out


# ---------------------------------------------------------------- fumar
FUMAR = [*(Batida(0.14, f"dichavar_{q}", "dichava" if q == 1 else "") for q in (0, 1, 2, 1, 2, 1, 2)), Batida(0.32, "dichavar_3"),
         Batida(0.6, "fumar_0", "isqueiro", "acende"),
         Batida(0.8, "fumar_1", "", "traga"), Batida(0.9, "fumar_2", "sopro", "sopra"), Batida(0.4, "fumar_3", "", "ponta"),
         Batida(0.7, "fumar_1", "", "traga"), Batida(0.8, "fumar_2", "sopro", "sopra"), Batida(0.5, "fumar_3", "", "solta")]
PONTA = {"fumar_1": (67, 35), "fumar_2": (75, 43), "fumar_3": (68, 71)}       # a brasa em cada quadro
BOCA = (60, 35)

CHAMAS = (("...", ".r.", ".o.", "oo.", "oyo", "oyo", "oyo", ".b."),
          (".r.", ".o.", ".oo", ".oy", "oyo", "oyo", "oyo", ".b."))
CORES = {"r": "#ff5a46", "o": "#ff982c", "y": "#fff49a", "b": "#5a78d8"}
BRASAS = ("#c8401e", "#ff7a1e", "#ffd060")


def sem_nuvem(img: pygame.Surface) -> pygame.Surface:
    """fumar_2 sem a fumaça desenhada: ela sai da boca de verdade (game/fx.py)."""
    s = img.copy()
    s.fill((0, 0, 0, 0), (60, 22, 24, 17))
    for y in (35, 36):                                  # onde a nuvem saía, a barba continua
        for x in (57, 58, 59):
            s.set_at((x, y), img.get_at((x, 34)))
    return s


def chama(img: pygame.Surface, k: int) -> pygame.Surface:
    """fumar_0 com a chama do isqueiro baixa (0) ou alta (1)."""
    s = img.copy()
    s.fill((0, 0, 0, 0), (60, 36, 3, 8))
    for y, linha in enumerate(CHAMAS[k]):
        for x, c in enumerate(linha):
            if c in CORES:
                s.set_at((60 + x, 36 + y), pygame.Color(CORES[c]))
    return s


def brasa(img: pygame.Surface, nome: str, k: int) -> pygame.Surface:
    """A ponta do baseado acendendo (k de 0 a 2)."""
    s, (x, y) = img.copy(), PONTA[nome]
    for dy in (0, 1):
        s.set_at((x - 1, y + dy), pygame.Color(BRASAS[k]))
    return s


# ---------------------------------------------------------------- varrer: três passadas em 1,8 s
PASSADAS = 3
VARRER = [Batida(0.12, "varrer_0"), Batida(0.09, "varrer_1", "varre"), Batida(0.22, "varrer_2", "", "contato"), Batida(0.17, "varrer_3")] * PASSADAS
PALHA = 36                         # do meio do Ronnie até a palha, com a vassoura esticada


def passadas(t: float) -> int:
    """Quantas vezes a palha já encostou no montinho."""
    return sum(1 for b in VARRER[:batida(VARRER, t)[0] + 1] if b.faz == "contato")


# ---------------------------------------------------------------- a lida do dia: curta, porque repete muito
ALCANCE = 26                       # px do meio do Ronnie até onde a água de regar_2 cai
BOCA_DO_VASO = 30                  # px do pé do vaso até a terra dele
REGAR = [Batida(0.09, "regar_0", dy=1, corte=PESCOCO), Batida(0.07, "regar_0"), Batida(0.10, "regar_1", "rega"),
         *(Batida(0.14, "regar_2", "", "respinga", dy=k % 2, corte=PESCOCO) for k in range(3)),
         Batida(0.12, "regar_3"), Batida(0.10, "regar_0")]
COLHER = [Batida(0.08, "colher_0", dy=1), Batida(0.13, "colher_1", dx=1), Batida(0.07, "colher_1", "colher", "corta", dx=2, dy=1),
          Batida(0.18, "colher_2", dy=-1), Batida(0.07, "colher_3", dy=-2), Batida(0.07, "colher_3", dy=1), Batida(0.30, "colher_3")]
PLANTAR = [Batida(0.08, "plantar_0", dy=1), Batida(0.12, "plantar_1"), Batida(0.14, "plantar_2"), Batida(0.12, "plantar_3", "", "terra"),
           Batida(0.07, "plantar_3", "", "", dx=1, dy=1), Batida(0.07, "plantar_3"), Batida(0.10, "plantar_2", dy=-1)]
ADUBAR = [Batida(0.09, "adubar_0", dy=1), Batida(0.12, "adubar_1"), Batida(0.09, "adubar_2", "terra", "terra", dx=1),
          Batida(0.16, "adubar_2", dx=2), Batida(0.06, "adubar_3", dy=-1), Batida(0.08, "adubar_3")]
PEGAR = [Batida(0.30, "plantar_1"), Batida(0.05, "plantar_1", "mochila")]      # abaixa; no fim a peça está na mão

# ---------------------------------------------------------------- passar o café: 3,8 s
CAFE = [Batida(0.4, "cafe_0", "fogao", "fogo"),
        *(Batida(0.2, f"cafe_{1 + k % 2}", "borbulha" if k in (1, 4, 7) else "", "fogo") for k in range(8)),
        Batida(0.4, "cafe_3"),
        Batida(0.7, "cafe_4", "gole", "bebe"), Batida(0.4, "cafe_5", "", "bebe"), Batida(0.3, "cafe_6")]
CANECA = (".#####...", "#ccccc##.", "#wwwwb#.#", "#wwwwb#.#", "#wwwwb##.", "#wwwwb#..", "#wwwwb#..", ".#bbb#...")
COR_CANECA = {"#": "#4a4248", "c": "#5a3018", "w": "#f4f0e4", "b": "#cbc4b4"}


def pinta(s: pygame.Surface, desenho, cores: dict, x0: int, y0: int) -> None:
    for y, linha in enumerate(desenho):
        for x, c in enumerate(linha):
            if c in cores:
                s.set_at((x0 + x, y0 + y), pygame.Color(cores[c]))


def _pele(c) -> bool:
    return c.a > 127 and c.r > c.g + 28 and c.r > 60


def maos_livres(encher: pygame.Surface) -> pygame.Surface:
    """encher_0 sem o regador: os dois braços à frente, na altura do peito."""
    s = encher.copy()
    for y in range(62, 84):                                            # respingo verde na calça
        if s.get_at((56, y)).g > 60:
            s.set_at((56, y), (0, 0, 0, 0))
    for y in range(46, 78):
        for x in range(56 if y < 60 else 59, 96):
            if _pele(encher.get_at((x, y))) and not (y > 53 and x > 65) and not (50 <= y <= 52 and 67 <= x <= 72):
                continue
            if 50 <= y <= 52 and 64 <= x <= 72:                       # a alça passava na frente do braço de trás
                s.set_at((x, y), pygame.Color("#ef8769"))
            elif x > 62 or y > 60:
                s.set_at((x, y), pygame.Color("#842a2c") if y == 53 and x < 68 else (0, 0, 0, 0))
    return s


def _mao_adiante(img: pygame.Surface, d: int, sobe: int = 5) -> pygame.Surface:
    """O braço de trás subindo até a panela: a mão `sobe` px mais alta e d px mais à frente."""
    s = img.copy()
    s.fill((0, 0, 0, 0), (66, 46, 24, 10))
    for x in range(66, 80 + d):
        dy = min(sobe, round((x - 64) / 9 * sobe))
        s.blit(img, (x, 46 - dy), (x if x < 70 else max(69, x - d), 46, 1, 9))
    return s


def sem_baseado(img: pygame.Surface, nome: str) -> pygame.Surface:
    """fumar_1 e fumar_3 com a mão vazia (a caneca entra no lugar)."""
    s = img.copy()
    pele, borda, nada = pygame.Color("#fdb589"), pygame.Color("#822c29"), (0, 0, 0, 0)
    if nome == "fumar_1":
        for y in (33, 34, 35, 36):
            for x in range(59, 66):
                s.set_at((x, y), pele)
            s.set_at((66, y), borda)
            for x in (67, 68):
                s.set_at((x, y), nada)
        for x in (55, 56, 57, 58):
            s.set_at((x, 35), pygame.Color("#672b1a"))
    else:
        for y in range(69, 75):
            for x in range(62, 72):
                s.set_at((x, y), pele if x < 65 and y < 72 else borda if x == 65 and y < 72 or y == 72 and x < 65 else nada)
    return s


def cafe(encher: pygame.Surface, fumar_1: pygame.Surface, fumar_3: pygame.Surface) -> list[pygame.Surface]:
    """Os quadros de CAFE: 0 liga o fogo, 1 e 2 mexem com a colher, 3 segura a caneca, 4 bebe, 5 vira a caneca, 6 abaixa."""
    livre = maos_livres(encher)
    out = [livre]
    for d in (0, 2):
        q = _mao_adiante(livre, d)
        for k in range(18):                                            # a colher de pau, da mão até dentro da panela
            x, y = 74 + d - k // 4, 43 - k
            q.fill(pygame.Color("#4a2c18"), (x - 1, y, 4, 1))
            q.fill(pygame.Color("#8a5a32" if k % 3 else "#a87044"), (x, y, 2, 1))
        out.append(q)
    serve = livre.copy()
    pinta(serve, CANECA, COR_CANECA, 70, 43)
    out.append(serve)
    boca, baixa = sem_baseado(fumar_1, "fumar_1"), sem_baseado(fumar_3, "fumar_3")
    for dx, dy in ((0, 0), (0, -2)):
        q = boca.copy()
        pinta(q, CANECA, COR_CANECA, 54 + dx, 32 + dy)
        q.blit(boca, (61, 34), (61, 34, 6, 7))                          # os dedos por cima da alça
        out.append(q)
    fim = baixa.copy()
    pinta(fim, CANECA, COR_CANECA, 60, 66)
    fim.blit(baixa, (60, 68), (60, 68, 3, 3))
    out.append(fim)
    return out


# ---------------------------------------------------------------- lavar a louça: três pratos em 3 s, cada um mais rápido
LOUCA = [Batida(d * f, f"louca_{q}", som, faz) for f in (1.0, 0.9, 0.78) for d, q, som, faz in (
    (0.13, 0, "esfrega", "esfrega"), (0.13, 1, "", "esfrega"), (0.13, 0, "esfrega", "esfrega"), (0.13, 1, "", "esfrega"),
    (0.30, 2, "enxagua", "enxagua"), (0.30, 3, "tim", "pronto"))]
PRATO = ("...#####...", ".##wwwww##.", "#wwbbbbbww#", "#wbwwwwwbw#", "#wbwwwwwbw#", "#wbwwwwwbs#", "#wwbbbbbss#", ".##sssss##.", "...#####...")
COR_PRATO = {"#": "#56607a", "w": "#f6f6f2", "b": "#7fa3d6", "s": "#ccd2dc"}
ESPONJA = ("ggggg", "yyyyy", "yyoyy", "oyyyo")
COR_ESPONJA = {"g": "#4f9a4a", "y": "#f0cf4a", "o": "#c99a2e"}


def pratos_lavados(t: float) -> int:
    return sum(1 for b in LOUCA[:batida(LOUCA, t)[0] + 1] if b.faz == "pronto")


def louca(encher: pygame.Surface) -> list[pygame.Surface]:
    """Os quadros de LOUCA: 0 e 1 a esponja vai e volta no prato, 2 enxágua lá na frente, 3 levanta e olha."""
    livre = maos_livres(encher)
    out = []
    for px, py, ex, ey in ((61, 47, 67, 47), (61, 47, 63, 51), (72, 44, 0, 0), (65, 40, 0, 0)):
        q = livre.copy()
        pinta(q, PRATO, COR_PRATO, px, py)
        if ex:
            pinta(q, ESPONJA, COR_ESPONJA, ex, ey)
            q.blit(livre, (ex + 4, ey - 1), (73, 49, 6, 5))              # os dedos na esponja
            q.blit(livre, (60, 55), (60, 55, 4, 5))                      # o polegar da outra mão na beira do prato
        else:
            q.blit(livre, (72, 50), (72, 50, 7, 5))                      # a mão por baixo do prato
        out.append(q)
    return out


GESTOS = {"varrer": VARRER, "cafe": CAFE, "louca": LOUCA, "regar": REGAR, "colher": COLHER, "plantar": PLANTAR,
          "adubar": ADUBAR, "pegar": PEGAR}                      # as ações tocadas por GameScene.play que têm tabela
