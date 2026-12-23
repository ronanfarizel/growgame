"""A primeira colheita, com o boneco do jogo (pedido do Ronan, 23/12): ele corta a flor no vaso, ergue, separa uma pontinha, dichava,
acende, puxa, solta a fumaça e o olho vai ficando vermelho. As batidas e as falas ficam em game/cenas_vivas.py.

As poses são as mesmas do quarto (player/colher, dichavar e fumar). De perto, a cabeça é ampliada com contorno liso (scale2x) e os olhos
são pintados aqui: `Olhar` diz o quanto estão abertos, vermelhos e para onde olham. O quarto é cenas/cama_dia espelhado (a janela à
direita). Tudo em função do tempo, sem estado. Desenha em 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import ui
from game.config import ASSETS

PNG = ASSETS / "png"
ARTE = PNG / "cenas" / "cama_dia.png"
W, H = 1280, 720
Z, PES = 6, (632, 668)                         # o boneco: ampliação e onde pisa
SALA = (98, 56, 512, 288)                      # o pedaço do quarto que aparece, 2,5x
VASO, ZP = (965, 676), 5                       # o vaso e a planta
CORTE = 1.75                                   # segundos na batida "corta": a tesoura fecha
CORTA_EM = (838, 352)                          # onde a tesoura encontra a planta
FLOR = (70, 33)                                # a flor no quadro colher_3
PONTA = (66.4, 35.6)                               # a ponta do cigarro em fumar_1
SOPRA = 0.55                                   # na batida "solta": abre a boca e a fumaça sai
PELE, PELE_ESC, PALPEBRA, LINHA = (253, 190, 148), (236, 134, 106), (226, 146, 116), (40, 18, 16)


def _k(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def _suave(k: float) -> float:
    return k * k * (3 - 2 * k)


def _t(t: float) -> float:
    return t if ui.MOVIMENTO else 0.0


# ---------------------------------------------------------------- arte
@lru_cache(maxsize=None)
def _pose(nome: str) -> pygame.Surface:
    return pygame.image.load(str(PNG / "player" / f"{nome}.png")).convert_alpha()


@lru_cache(maxsize=None)
def _de_corpo(nome: str, luz: tuple) -> pygame.Surface:
    img = pygame.transform.scale_by(_pose(nome), Z)
    img.fill((*luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


@lru_cache(maxsize=None)
def _fundo(luz: tuple = (255, 255, 255)) -> pygame.Surface:
    img = pygame.transform.flip(pygame.image.load(str(ARTE)), True, False).subsurface(SALA)
    img = pygame.transform.scale(img, (W, H)).convert()
    img.fill(luz, special_flags=pygame.BLEND_RGB_MULT)
    return img


@lru_cache(maxsize=None)
def _de_perto(luz: tuple) -> pygame.Surface:
    """O quarto atrás do close: um pedaço ampliado e desfocado."""
    img = pygame.transform.smoothscale(_fundo(luz).subsurface((520, 0, 700, 394)), (160, 90))
    return pygame.transform.smoothscale(img, (W, H)).convert()


@lru_cache(maxsize=2)
def _planta(cortada: bool) -> pygame.Surface:
    planta = pygame.image.load(str(PNG / "plants" / "default_pronta.png")).convert_alpha()
    if cortada:                                               # falta a ponta da frente
        planta.fill((0, 0, 0, 0), (0, 40, 19, 20))
    vaso = pygame.image.load(str(PNG / "world" / "vaso.png")).convert_alpha()
    s = pygame.Surface((64, 134), pygame.SRCALPHA)
    s.blit(vaso, (0, 82))
    s.blit(planta, (0, 0))
    return pygame.transform.scale_by(s, ZP)


# ---------------------------------------------------------------- de corpo inteiro
def _sombra(tela, x: int, y: int, w: int) -> None:
    s = pygame.Surface((w, 30), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (20, 14, 22, 80), s.get_rect())
    tela.blit(s, s.get_rect(center=(x, y)))


def _boneco(tela, nome: str, dy: int = 0, luz=(255, 252, 244)) -> tuple[int, int]:
    img = _de_corpo(nome, luz)
    _sombra(tela, PES[0] + 10, PES[1] - 4, 210)
    canto = PES[0] - img.get_width() // 2, PES[1] - img.get_height() + 5 + dy
    tela.blit(img, canto)
    return canto


def _cena_aberta(tela, cortada: bool, luz=(255, 255, 255)) -> None:
    tela.blit(_fundo(luz), (0, 0))
    p = _planta(cortada)
    _sombra(tela, VASO[0], VASO[1] - 6, 230)
    tela.blit(p, p.get_rect(midbottom=VASO))


def _flor_caindo(tela, k: float) -> None:
    """A pontinha cortada vai da planta até a mão."""
    flor = _pose("colher_2").subsurface((56, 26, 24, 26))
    a, b = CORTA_EM, (PES[0] + 110, CORTA_EM[1])
    x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - 46 * math.sin(k * math.pi)
    img = pygame.transform.scale_by(flor, Z)
    tela.blit(img, img.get_rect(center=(round(x), round(y))))


def _corta(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    _cena_aberta(tela, t >= CORTE)
    if t < 0.7:
        _boneco(tela, "colher_0")
    elif t < CORTE + 0.16:                                    # abre e fecha no ar antes do corte
        _boneco(tela, "colher_1", dy=0 if int(t * 5) % 2 or t > 1.4 else 2)
    else:
        _boneco(tela, "colher_2")
    f = t - CORTE
    if 0 <= f < 0.22:
        x, y = CORTA_EM
        for n in range(8):
            a, r = n * math.pi / 4, 20 + 150 * f
            pygame.draw.line(tela, (255, 250, 224), (x + math.cos(a) * r, y + math.sin(a) * r),
                             (x + math.cos(a) * (r + 26), y + math.sin(a) * (r + 26)), 5)
    if f >= 0:                                                # folhinhas soltas
        for n in range(9):
            v = 0.7 + (n * 37 % 10) / 14
            x, y = CORTA_EM[0] + (n * 53 % 90 - 50) * (0.4 + f), CORTA_EM[1] - 60 * v * f + 190 * f * f
            if y < 640:
                tela.fill((74, 128, 52) if n % 2 else (120, 160, 70), (round(x / 5) * 5, round(y / 5) * 5, 10, 5))
    _po_na_luz(tela, t, cv)


def _po_na_luz(tela, t: float, cv, n: int = 20) -> None:
    """Poeira no sol da janela."""
    if not ui.MOVIMENTO:
        return
    for i in range(n):
        x = (520 + i * 97 % 700 + 26 * math.sin(t * 0.5 + i)) % W
        y = (i * 71 + t * (9 + i % 5 * 3)) % 560
        a = 0.5 + 0.5 * math.sin(t * 1.3 + i * 2)
        tela.fill((round(46 * a), round(42 * a), round(26 * a)), (round(x), round(y), 4, 4), special_flags=pygame.BLEND_RGB_ADD)


def _na_metade(tela, desenha) -> None:
    """Os efeitos de luz de cenas_vivas são em 640x360: desenha sobre a tela reduzida e soma só o que clareou."""
    luz = pygame.Surface((W // 2, H // 2))
    desenha(luz)
    tela.blit(pygame.transform.scale(luz, (W, H)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def _ergue(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    forte = _suave(_k(t, 0.2, 1.1))
    sombra = 1 - 0.34 * forte
    luz = tuple(round(255 * sombra * c) for c in (1.0, 0.96, 0.98))
    _cena_aberta(tela, True, luz)
    cx, cy = PES[0] - _pose("colher_3").get_width() * Z // 2 + FLOR[0] * Z, PES[1] - 96 * Z + 5 + FLOR[1] * Z
    sobe = round(12 * (1 - _suave(_k(t, 0, 0.35)))) + (2 if math.sin(t * 2.4) > 0 and ui.MOVIMENTO else 0)
    c = (cx / 2, cy / 2)

    def brilhos(s):
        cv.raios(s, c, _t(t), 16, cv.SOL, 0.26 * forte, 0.16)
        cv.brilho(s, c, 150 * forte + 8 * math.sin(_t(t) * 3), cv.SOL, 0.42)
    _na_metade(tela, brilhos)
    _boneco(tela, "colher_3", dy=sobe)
    for n in range(7):                                        # estrelinhas em volta da flor
        fase = (_t(t) * 0.8 + n / 7) % 1
        a = n * 2.4 + 0.6
        r = 74 + 34 * (n % 3)
        g = round(4 * math.sin(fase * math.pi) * forte) * 3
        x, y = round(cx + math.cos(a) * r), round(cy + sobe + math.sin(a) * r * 0.9)
        if g and x > cx - 60:                                 # nenhuma em cima do rosto
            tela.fill((255, 250, 214), (x - g, y - 2, g * 2, 4))
            tela.fill((255, 250, 214), (x - 2, y - g, 4, g * 2))


def _dichava(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    _cena_aberta(tela, True)
    nome = "dichavar_0" if t < 0.4 else f"dichavar_{1 + int(t * 5) % 2}" if t < 2.3 else "dichavar_3"
    _boneco(tela, nome)
    _po_na_luz(tela, t, cv)


def _acende(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    escuro = 1 - 0.42 * _suave(_k(t, 0, 0.5))
    _cena_aberta(tela, True, tuple(round(255 * escuro * c) for c in (0.96, 0.92, 1.0)))
    aceso = t >= 0.55
    treme = 0.86 + 0.14 * math.sin(_t(t) * 17) * math.sin(_t(t) * 7.3)
    x, y = _boneco(tela, "fumar_0", luz=(255, 236, 206) if aceso else (196, 190, 206))
    fx, fy = x + 62 * Z, y + 40 * Z
    if not aceso:                                             # ainda sem fogo: some com a chama do quadro
        tela.blit(_apagado(), (x, y))
        if 0.18 < t < 0.24 or 0.36 < t < 0.42:
            for n in range(5):
                tela.fill((255, 224, 140), (fx + (n * 13 % 30) - 15, fy + (n * 17 % 24) - 18, 5, 5))
        return
    _na_metade(tela, lambda s: cv.brilho(s, (fx / 2, fy / 2), 120 * treme, (255, 160, 60), 0.62))
    for n in range(3):                                        # a chama dança
        alto = round((26 - n * 8) * treme)
        cor = ((240, 104, 36), (255, 178, 58), (255, 244, 176))[n]
        dx = round(math.sin(_t(t) * 11 + n) * 2)
        pygame.draw.polygon(tela, cor, [(fx - 13 + n * 4, fy + 8), (fx + dx, fy + 6 - alto * 2), (fx + 13 - n * 4, fy + 8), (fx, fy + 16 - n * 3)])


@lru_cache(maxsize=1)
def _apagado() -> pygame.Surface:
    """O fumar_0 sem a chama do isqueiro."""
    img = _pose("fumar_0").copy()
    img.fill((0, 0, 0, 0), (59, 35, 5, 8))
    img = pygame.transform.scale_by(img, Z)
    img.fill((196, 190, 206, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


# ---------------------------------------------------------------- o close
ZC = 16                                                       # 8 do scale2x e 2 de ampliação
CLOSE = pygame.Rect(30, 5, 66, 45)                            # o pedaço do quadro que aparece
PERTO = (150, 0)


@lru_cache(maxsize=None)
def _cabeca(nome: str) -> pygame.Surface:
    """A cabeça em 8x, contorno liso, sem a fumaça e sem os olhos do quadro (eles são pintados por cima)."""
    img = _pose(nome).copy()
    if nome == "fumar_2":
        for y in range(28, 42):
            for x in range(56, img.get_width()):
                c = img.get_at((x, y))
                if c.a and c.b >= c.r - 4:
                    img.set_at((x, y), (66, 30, 22, 255) if x < 59 else (0, 0, 0, 0))
        for y in range(32, 42):                               # o resto da fumaça na beira da boca
            for x in range(54, 60):
                c = img.get_at((x, y))
                if c.a and (c.b > c.r * 0.72 and c.r > 50 or x > 57):
                    img.set_at((x, y), (40, 18, 16) if x > 57 else (92, 44, 32))
        img.fill((0, 0, 0, 0), (60, 14, img.get_width() - 60, 26))
    if nome == "colher_3":
        img.fill((0, 0, 0, 0), (60, 0, img.get_width() - 60, 60))
    for r in OLHOS.get(nome, ()):
        img.fill(PELE, (r[0], r[1], r[2], r[3]))
        if r[0] < 53:                                         # a sombra do canto do rosto
            img.fill(PELE_ESC, (r[0], r[1], 1, r[3]))
    grande = img.subsurface(CLOSE.clip(img.get_rect()))
    for _ in range(3):
        grande = pygame.transform.scale2x(grande)
    return grande


# onde ficam os dois olhos em cada quadro (x, y, largura, altura)
OLHOS = {"fumar_2": ((46, 25, 6, 4), (55, 25, 4, 4)), "fumar_3": ((46, 25, 6, 4), (55, 25, 4, 4)), "colher_3": ((45, 24, 6, 5), (54, 24, 4, 5))}


def _mistura(a, b, k: float) -> tuple:
    return tuple(round(p + (q - p) * k) for p, q in zip(a, b))


def _olho(s, r, aberto: float, vermelho: float, olha: float, longe: bool) -> None:
    """Um olho em 8x. aberto: 0 fechado, 1 arregalado. vermelho: 0 a 1."""
    x, y, w, h = (r[0] - CLOSE.x) * 8, (r[1] - CLOSE.y) * 8, r[2] * 8, r[3] * 8
    x, w = x + 2, w - 4
    meio, alto = y + h * 0.58, h * 0.86
    cima, baixo = meio - alto * 0.62 * aberto, meio + alto * (0.12 + 0.26 * aberto)
    if vermelho > 0:                                          # a olheira
        pygame.draw.ellipse(s, _mistura(PELE, (222, 104, 92), 0.75 * vermelho), (x - 2, meio - 2, w + 4, h * 0.62))
    if aberto < 0.08:                                         # fechado: um risco curvo com cílios
        pygame.draw.arc(s, LINHA, (x, meio - h * 0.45, w, h * 0.62), math.pi, math.tau, 4)
        return
    forma = [(x, meio + 1), (x + w * 0.2, cima + 2), (x + w * 0.5, cima), (x + w * 0.82, cima + 2), (x + w, meio),
             (x + w * 0.8, baixo - 1), (x + w * 0.5, baixo), (x + w * 0.18, baixo - 1)]
    olho = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(olho, (255, 255, 255, 255), forma)
    dentro = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    dentro.fill((*_mistura((250, 248, 244), (240, 112, 104), vermelho), 255))
    if vermelho > 0.15:                                       # as veinhas, do canto para o meio
        cor = _mistura((250, 200, 196), (190, 26, 34), vermelho)
        for n in range(6):
            lado = n % 2
            x0, y0 = (x + 1 if lado == 0 else x + w - 1), meio - 7 + n * 3
            dx = (w * (0.10 + 0.20 * vermelho)) * (1 if lado == 0 else -1)
            pygame.draw.lines(dentro, cor, False, [(x0, y0), (x0 + dx * 0.5, y0 + (2 if n % 3 else -2)), (x0 + dx, y0 + (0 if n % 3 else 2))], 1)
    raio = h * 0.34
    ix, iy = x + w * (0.52 + 0.20 * olha), meio - alto * 0.10
    pygame.draw.circle(dentro, (72, 36, 22), (ix, iy), raio)
    pygame.draw.circle(dentro, (120, 66, 36), (ix, iy + raio * 0.3), raio * 0.62)
    pygame.draw.circle(dentro, (22, 10, 10), (ix, iy), raio * (0.46 + 0.18 * vermelho))
    pygame.draw.rect(dentro, (255, 255, 255), (ix - raio * 0.6, iy - raio * 0.6, 4, 4))
    olho.blit(dentro, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    s.blit(olho, (0, 0))
    if aberto < 0.8:                                          # a pálpebra pesada
        topo = meio - alto * 0.62
        pygame.draw.polygon(s, _mistura(PALPEBRA, (214, 108, 92), vermelho), [(x - 1, meio), (x + w * 0.2, topo + 2), (x + w * 0.5, topo - 1), (x + w * 0.82, topo + 2),
                                             (x + w + 1, meio - 1), (x + w * 0.82, cima + 2), (x + w * 0.5, cima), (x + w * 0.2, cima + 2)])
    pygame.draw.lines(s, LINHA, False, [forma[0], *forma[1:5]], 4)
    pygame.draw.lines(s, (150, 66, 54), False, [forma[4], *forma[5:], forma[0]], 1)


@lru_cache(maxsize=96)
def _rosto(nome: str, aberto: int, vermelho: int, olha: int, luz: tuple) -> pygame.Surface:
    """A cabeça pronta, na tela. aberto, vermelho e olha em décimos (para o cache)."""
    s = _cabeca(nome).copy()
    for r in OLHOS.get(nome, ()):
        _olho(s, r, aberto / 10, vermelho / 10, olha / 10, r[0] > 53)
    s = pygame.transform.scale_by(s, 2)
    s.fill((*luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return s


def _close(tela, nome: str, aberto: float = 1, vermelho: float = 0, olha: float = 0, luz=(255, 250, 244), dy: int = 0) -> None:
    tela.blit(_rosto(nome, round(aberto * 10), round(vermelho * 10), round(olha * 10), luz), (PERTO[0], PERTO[1] + dy))


def _na_tela(x: float, y: float) -> tuple[float, float]:
    """Um ponto do quadro (64x96) na tela do close."""
    return PERTO[0] + (x - CLOSE.x) * ZC, PERTO[1] + (y - CLOSE.y) * ZC


# ---------------------------------------------------------------- a fumaça
def fumaca(tela, bolas: list[tuple[float, float, float]], alfa: float = 1.0) -> None:
    """Nuvem de desenho animado: a sombra, o corpo e a luz de todas as bolas juntas, sem emenda. Em 640x360, ampliada."""
    if not bolas or alfa <= 0:
        return
    s = pygame.Surface((W // 2, H // 2), pygame.SRCALPHA)
    for cor, dx, dy, k in (((142, 138, 166), 0, 2, 1.0), ((196, 194, 214), -1, -1, 0.93), ((234, 233, 243), -3, -4, 0.66)):
        for x, y, r in bolas:
            if r * k > 1:
                pygame.draw.circle(s, cor, (x / 2 + dx * r / 24, y / 2 + dy * r / 24), r * k / 2)
    s.set_alpha(round(235 * min(1.0, alfa)))
    tela.blit(pygame.transform.scale(s, (W, H)), (0, 0))


def _sopro(t: float, ini: float, fim: float, boca, longe: float = 640) -> list:
    """As bolas que saíram da boca entre `ini` e `fim`: vão para a direita, crescem, sobem e somem."""
    bolas, n, passo = [], 0, 0.045
    while ini + n * passo < min(t, fim):
        idade = t - ini - n * passo
        vida = 2.6 + (n * 7 % 5) * 0.2
        if idade < vida:
            k = 1 - (1 - idade / vida) ** 2.4
            abre = ((n * 37 % 21) - 10) / 10
            x = boca[0] + longe * k * (0.8 + (n * 13 % 7) / 20)
            y = boca[1] + abre * 150 * k - 130 * k * k + 10 * math.sin(idade * 2 + n)
            r = (16 + 92 * k) * (1 - max(0.0, idade / vida - 0.62) / 0.38)
            bolas.append((x, y, r))
        n += 1
    return bolas


def _fiapo(t: float, x: float, y: float, alto: float = 260) -> list:
    """O fio que sobe da brasa."""
    return [(x + math.sin(_t(t) * 1.8 - k * 0.13) * k * 0.42, y - k * alto / 60, 3 + k * 0.11) for k in range(1, 60)]


# ---------------------------------------------------------------- as batidas de perto
def _puxa(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    tela.blit(_de_perto((170, 150, 160)), (0, 0))
    puxando = _suave(_k(t, 0.5, 1.2)) * (1 - _suave(_k(t, d - 0.7, d - 0.4)))
    _close(tela, "fumar_1", luz=(255, round(250 - 14 * puxando), round(244 - 40 * puxando)), dy=-round(6 * _suave(_k(t, 0.5, 2.4))))
    x, y = _na_tela(*PONTA)
    y -= round(6 * _suave(_k(t, 0.5, 2.4)))
    pisca = puxando * (0.88 + 0.12 * math.sin(_t(t) * 13))
    _na_metade(tela, lambda s: cv.brilho(s, (x / 2, y / 2), 34 + 96 * pisca, (255, 120, 40), 0.35 + 0.5 * pisca))
    for r, cor in ((17, (150, 34, 20)), (13, (236, 88, 30)), (8, (255, 190, 80))):
        pygame.draw.circle(tela, _mistura((120, 44, 32), cor, 0.35 + 0.65 * pisca), (x, y), round(r * (0.8 + 0.3 * pisca)))
    if ui.MOVIMENTO:
        for n in range(round(10 * puxando)):                  # fagulhas
            f = (t * 0.9 + n * 0.137) % 1
            tela.fill((255, 176, 80), (round(x + math.sin(n * 5 + f * 4) * 46 * f), round(y - 170 * f), 4, 4))
    fumaca(tela, _fiapo(t, x, y - 14), 0.55 * (1 - 0.7 * puxando))


def _solta(tela, t: float, d: float) -> None:
    """Segura o ar, sopra, e o branco do olho começa a mudar de cor."""
    tela.blit(_de_perto((214, 200, 200)), (0, 0))
    segura = t < SOPRA
    vermelho = _k(t, 1.3, d - 0.3)
    pesa = _suave(_k(t, 1.6, d - 0.2))
    pisca = 0.0 if 2.35 < t < 2.5 else 1.0
    _close(tela, "fumar_2", (0.96 if segura else 0.9 - 0.42 * pesa) * pisca, 0.85 * vermelho, 0.5 if segura else 0.35)
    fumaca(tela, _sopro(t, SOPRA, 2.7, _na_tela(57.5, 36)), 1.0)


@lru_cache(maxsize=1)
def _onda_base() -> pygame.Surface:
    """O quarto do close com as cores da brisa, em 640x360, para ondular."""
    img = pygame.transform.smoothscale(_de_perto((235, 220, 235)), (W // 2, H // 2 + 24)).convert()
    return img


def _viagem(tela, t: float, forca: float) -> None:
    """O fundo ondula devagar e muda de cor; o rosto fica parado."""
    base, meia = _onda_base(), pygame.Surface((W // 2, H // 2))
    for y in range(0, H // 2, 3):
        dx = round(9 * forca * math.sin(_t(t) * 1.1 + y / 34) + 4 * forca * math.sin(_t(t) * 0.7 + y / 13))
        for x in (dx - W // 2, dx, dx + W // 2):
            meia.blit(base, (x, y), (0, y + 12, W // 2, 3))
    cor = pygame.Color(0)
    cor.hsva = ((280 + _t(t) * 26) % 360, 46 * forca, 100, 100)
    meia.fill(cor, special_flags=pygame.BLEND_RGB_MULT)
    tela.blit(pygame.transform.scale(meia, (W, H)), (0, 0))
    for n in range(11):                                       # luzes desfocadas subindo
        f = (_t(t) * (0.05 + n % 4 * 0.012) + n * 0.37) % 1
        x, r = (n * 211 + 60) % W + 24 * math.sin(_t(t) * 0.6 + n), 26 + n * 17 % 46
        c = pygame.Color(0)
        c.hsva = ((n * 47 + _t(t) * 20) % 360, 60, round(26 * forca * math.sin(f * math.pi)), 100)
        bola = pygame.Surface((r * 2, r * 2))
        pygame.draw.circle(bola, c, (r, r), r)
        tela.blit(bola, (x - r, H - f * (H + 120)), special_flags=pygame.BLEND_RGB_ADD)


def _nuvens(t: float, n: int = 24) -> list:
    """A fumaça que ficou no quarto, embaixo e nos cantos."""
    return [((k * 173 + _t(t) * (12 + k % 5 * 5)) % (W + 260) - 130, H + 26 + 30 * math.sin(k * 1.7) + 8 * math.sin(_t(t) + k), 96 + k * 29 % 60)
            for k in range(n)]


def _brisa(tela, t: float, d: float) -> None:
    """Pálpebra caída, olho vermelho, sorriso de canto. Um olho pisca atrasado."""
    _viagem(tela, t, _suave(_k(t, 0, 1.4)))
    lento = 1 - math.sin(_k(t, 1.5, 2.3) * math.pi)
    olha = 0.4 - 0.9 * _suave(_k(t, 2.6, 3.4))                # até olhar para quem joga
    _close(tela, "fumar_3", max(0.0, 0.48 * lento), 1.0, olha, (255, 240, 246), dy=round(3 * math.sin(_t(t) * 1.3)))
    fumaca(tela, _nuvens(t), 0.5)


def _ri(tela, t: float, d: float) -> None:
    """O sorrisão, de olho quase fechado; os ombros sacodem na risada."""
    _viagem(tela, t + 9, 1.0)
    rindo = ui.MOVIMENTO and 0.4 < t < 2.0
    dy = round(5 * abs(math.sin(t * 15))) if rindo else 0
    _close(tela, "colher_3", 0.3 if t > 0.25 else 0.6, 1.0, 0.0, (255, 240, 246), dy=dy)
    fumaca(tela, _nuvens(t + 9), 0.5)


def _esquece(tela, t: float, d: float) -> None:
    """De longe: o quarto inteiro na névoa, a planta de um lado e ele do outro."""
    from game import cenas_vivas as cv
    _cena_aberta(tela, True, (248, 236, 240))
    x, y = _boneco(tela, "fumar_3")
    for ox, w in ((46, 3), (55, 3)):                          # de longe também dá para ver
        tela.fill((206, 54, 54), (x + ox * Z, y + 28 * Z, w * Z, Z))
    _po_na_luz(tela, t, cv)
    fumaca(tela, _fiapo(t, x + 68 * Z, y + 72 * Z, 200), 0.6)
    fumaca(tela, _nuvens(t + 14), 0.62)


DESENHOS = {"corta": _corta, "ergue": _ergue, "dichava": _dichava, "acende": _acende, "puxa": _puxa, "solta": _solta, "brisa": _brisa,
            "ri": _ri, "esquece": _esquece}


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "corta" and t < 0.5:
        k = round(255 * _k(t, 0, 0.5))
        tela.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    if nome == "esquece" and t > d - 0.6:
        k = round(255 * (1 - _k(t, d - 0.6, d - 0.05)))
        tela.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
