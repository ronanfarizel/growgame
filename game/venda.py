"""A primeira venda no DarkChat, com o boneco do jogo (pedido do Ronan, 23/12): o Ronnie entrega o saquinho para o Antonio no corredor,
espera na frente do PC imaginando o pior, o pagamento cai (PLIM) e ele comemora. As batidas e as falas ficam em game/cenas_vivas.py.

Lugares: cenas/corredor e cenas/canto_pc, sem ninguém. O Antonio é cenas/antonio_<pose> (o rosto da ficha dele no corpo do boneco). O close
é o de game/colheita.py. Tudo em função do tempo. Desenha em 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import colheita as col, ui
from game.colheita import H, PNG, W, _k, _suave

ARTES = [PNG / "cenas" / f"{n}.png" for n in ("corredor", "canto_pc", "antonio_recebe", *(f"antonio_anda_{k}" for k in range(4)))]
CORREDOR = (128, 72, 512, 288)                 # o pedaço que aparece, 2,5x
Z, CHAO = 5, 664
RONNIE_X, ANTONIO_X = 960, 610
PASSA, VIRA = 1.3, 2.5                         # na batida "entrega": o saquinho troca de mão; o Antonio vai embora
TELA = pygame.Rect(866, 250, 110, 86)          # a tela do PC em canto_pc, já em 1280x720
PC_X, PC_CHAO, ZPC = 330, 700, 6
ROSTO = 1.15                                   # na batida "plim": da tela do PC para o rosto
OURO = (255, 206, 84)


@lru_cache(maxsize=None)
def _lugar(nome: str) -> pygame.Surface:
    img = pygame.image.load(str(PNG / "cenas" / f"{nome}.png"))
    if nome == "corredor":
        img = img.subsurface(CORREDOR)
    return pygame.transform.scale(img, (W, H)).convert()


@lru_cache(maxsize=None)
def _figura(nome: str, z: int, esquerda: bool, luz: tuple) -> pygame.Surface:
    if nome == "entrega":                                     # o colher_1 sem a tesoura
        img = col._pose("colher_1").copy()
        for y in range(38, 62):
            for x in range(64, img.get_width()):
                c = img.get_at((x, y))
                if x >= 66 and (y < 49 or c.b > c.r - 20) or c.r > 150 and c.g < 90 and c.b < 60:
                    img.set_at((x, y), (0, 0, 0, 0))
    elif nome.startswith("antonio"):
        img = pygame.image.load(str(PNG / "cenas" / f"{nome}.png")).convert_alpha()
    else:
        img = col._pose(nome)
    img = pygame.transform.scale_by(pygame.transform.flip(img, True, False) if esquerda else img, z)
    img.fill((*luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def _poe(tela, nome: str, x: float, chao: float, z: int = Z, esquerda: bool = False, luz=(255, 250, 240), dy: float = 0) -> None:
    img = _figura(nome, z, esquerda, luz)
    col._sombra(tela, round(x), round(chao) - 5, 34 * z)
    tela.blit(img, (round(x) - img.get_width() // 2, round(chao) - img.get_height() + z + round(dy)))


@lru_cache(maxsize=None)
def _peca(nome: str, z: int) -> pygame.Surface:
    return pygame.transform.scale_by(pygame.image.load(str(PNG / f"{nome}.png")).convert_alpha(), z)


def _saquinho(tela, x: float, y: float) -> None:
    s = _peca("inspecao/saco_fechado", 2)
    tela.blit(s, s.get_rect(center=(round(x), round(y))))


# ---------------------------------------------------------------- a entrega
def _entrega(tela, t: float, d: float) -> None:
    tela.blit(_lugar("corredor"), (0, 0))
    vai = t - VIRA
    if vai < 0:
        _poe(tela, "antonio_recebe", ANTONIO_X, CHAO)
    else:
        _poe(tela, f"antonio_anda_{int(vai * 6) % 4}", ANTONIO_X - 250 * vai, CHAO, esquerda=True)
    if t < PASSA + 0.45:
        solta = _suave(_k(t, PASSA - 0.5, PASSA))             # ele demora para largar
        treme = math.sin(t * 26) * 2 * (1 - solta) if ui.MOVIMENTO else 0
        _poe(tela, "entrega", RONNIE_X, CHAO, esquerda=True)
        _saquinho(tela, RONNIE_X - 128 - 92 * solta + treme, 446)
    else:
        _poe(tela, "ansioso_0" if t < d - 1.0 else "ansioso_1", RONNIE_X, CHAO, esquerda=True)
        if vai < 0:
            _saquinho(tela, ANTONIO_X + 130, 446)


# ---------------------------------------------------------------- a espera
def _tela_pc(tela, t: float, pago: bool) -> None:
    antes = tela.get_clip()
    tela.set_clip(TELA)
    if pago:
        tela.fill((250, 190, 60), TELA)
        for n in range(10):
            a = n * math.tau / 10 + col._t(t) * 0.8
            pts = [TELA.center] + [(TELA.centerx + math.cos(a + e) * 90, TELA.centery + math.sin(a + e) * 90) for e in (0, 0.3)]
            pygame.draw.polygon(tela, (255, 226, 130), pts)
    else:                                                     # o DarkChat, sem resposta
        tela.fill((22, 30, 34), TELA)
        for y, w, meu in ((8, 52, False), (26, 66, True), (44, 44, True)):
            r = pygame.Rect(TELA.right - w - 8 if meu else TELA.x + 8, TELA.y + y, w, 12)
            pygame.draw.rect(tela, (52, 128, 92) if meu else (62, 72, 82), r, border_radius=4)
        for n in range(3):
            alto = 4 if ui.MOVIMENTO and int(t * 3) % 3 == n else 0
            pygame.draw.circle(tela, (150, 164, 172), (TELA.x + 16 + n * 12, TELA.y + 70 - alto), 4)
    tela.set_clip(antes)


def _pensamento(tela, t: float) -> None:
    """O balão: o Antonio, de óculos espelhado, fumando a encomenda inteira."""
    k = _suave(_k(t, 0, 0.35))
    cx, cy = 742, 172
    for (x, y, r), q in (((470, 262, 11), 0.05), ((506, 240, 17), 0.15), ((552, 216, 24), 0.25)):
        if t > q:
            pygame.draw.circle(tela, (58, 54, 74), (x, y), r + 4)
            pygame.draw.circle(tela, (236, 238, 246), (x, y), r)
    if k <= 0.02:
        return
    bolas = [(-150, 10, 66), (-88, -48, 76), (0, -62, 84), (88, -46, 76), (152, 8, 66), (92, 54, 72), (0, 66, 80), (-92, 56, 72), (0, 0, 118)]
    for cor, mais in (((58, 54, 74), 4), ((236, 238, 246), 0)):
        for x, y, r in bolas:
            pygame.draw.circle(tela, cor, (cx + x * k, cy + y * k), r * k + mais)
    if k < 1:
        return
    x, y = cx - 236, cy - 112
    quem = pygame.Surface((440, 330), pygame.SRCALPHA)         # recortado pelo balão, sem os braços
    quem.blit(_figura("antonio_recebe", 4, False, (255, 255, 255)), (x - cx + 220, y - cy + 165))
    quem.fill((0, 0, 0, 0), (x - cx + 220 + 61 * 4, y - cy + 165 + 45 * 4, 200, 200))
    dentro = pygame.Surface(quem.get_size(), pygame.SRCALPHA)
    for bx, by, r in bolas:
        pygame.draw.circle(dentro, (255, 255, 255, 255), (bx + 220, by + 165), r)
    quem.blit(dentro, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    tela.blit(quem, (cx - 220, cy - 165))
    ponta = (x + 70 * 4, y + 39 * 4)
    pygame.draw.line(tela, (96, 74, 60), (x + 58 * 4 - 3, y + 40 * 4), (ponta[0] + 3, ponta[1]), 15)
    pygame.draw.line(tela, (246, 240, 214), (x + 58 * 4, y + 40 * 4), ponta, 9)
    pygame.draw.circle(tela, (240, 96, 34) if int(t * 5) % 2 else (255, 176, 72), ponta, 7)
    nuvem = [(ponta[0] + (n * 31 % 70) - 26 + 8 * math.sin(col._t(t) * 2 + n), ponta[1] - 16 - ((n * 23 + col._t(t) * 60) % 130), 10 + n * 7 % 16)
             for n in range(12)]
    col.fumaca(tela, nuvem, 0.8)


def _espera(tela, t: float, d: float) -> None:
    tela.blit(_lugar("canto_pc"), (0, 0))
    _tela_pc(tela, t, False)
    if t < 1.8:                                               # de um lado para o outro
        volta = t >= 0.9
        x = PC_X + (110 * _k(t, 0, 0.9) if not volta else 110 - 110 * _k(t, 0.9, 1.8))
        _poe(tela, f"l_{int(t * 8) % 4}", x, PC_CHAO, ZPC, esquerda=volta)
        return
    _poe(tela, "ansioso_0" if t < 2.3 or t > 3.9 else "ansioso_1", PC_X, PC_CHAO, ZPC)
    _pensamento(tela, t - 2.1)


# ---------------------------------------------------------------- o pagamento
def _luz_da_tela(tela, t: float, forca: float) -> None:
    from game import cenas_vivas as cv
    c = (TELA.centerx / 2, TELA.centery / 2)

    def luz(s):
        cv.raios(s, c, col._t(t), 14, cv.OURO, 0.30 * forca, 0.3)
        cv.brilho(s, c, 170 * forca, cv.OURO, 0.55 * forca)
    col._na_metade(tela, luz)
    m = _peca("hud/moeda", 3)                                 # por cima da luz, para não estourar
    tela.blit(m, m.get_rect(center=TELA.center))


def _moeda_no_olho(tela, x: float, y: float, k: float) -> None:
    m = _peca("hud/moeda", 1)
    lado = round(46 * k)
    if lado > 4:
        m = pygame.transform.scale(m, (lado, lado))
        tela.blit(m, m.get_rect(center=(round(x), round(y))))


def _plim(tela, t: float, d: float) -> None:
    if t < ROSTO:
        tela.blit(_lugar("canto_pc"), (0, 0))
        forte = _suave(_k(t, 0, 0.2))
        _tela_pc(tela, t, True)
        _luz_da_tela(tela, t, forte)
        _poe(tela, "ansioso_0", PC_X, PC_CHAO, ZPC, luz=(255, 240, 200))
        return
    f = t - ROSTO
    tela.blit(_onde_brilha(), (0, 0))
    if ui.MOVIMENTO:
        from game import cenas_vivas as cv
        col._na_metade(tela, lambda s: cv.raios(s, (W / 2 + 150, 170), t, 16, cv.OURO, 0.22, 0.4))
    abre = 0.45 + 0.55 * _suave(_k(f, 0.1, 0.4))
    col._close(tela, "fumar_3", abre, 0, 0, (255, 238, 196))
    brilha = _suave(_k(f, 0.45, 0.75))
    for x, y, w, h in col.OLHOS["fumar_3"]:
        _moeda_no_olho(tela, *col._na_tela(x + w * 0.52, y + h * 0.5), brilha)


@lru_cache(maxsize=1)
def _onde_brilha() -> pygame.Surface:
    img = pygame.transform.smoothscale(_lugar("canto_pc").subsurface((0, 0, 640, 360)), (160, 90))
    img = pygame.transform.smoothscale(img, (W, H)).convert()
    img.fill((255, 214, 140), special_flags=pygame.BLEND_RGB_MULT)
    return img


# ---------------------------------------------------------------- a festa
def _festa(tela, t: float, d: float) -> None:
    from game import cenas_vivas as cv
    tela.blit(_lugar("canto_pc"), (0, 0))
    _tela_pc(tela, t + 2, True)
    _luz_da_tela(tela, t + 2, 0.7)
    c = (PC_X / 2, 220)
    col._na_metade(tela, lambda s: cv.raios(s, c, col._t(t), 14, cv.OURO, 0.16 * _suave(_k(t, 0, 0.4)), 0.25))
    _moedas(tela, t, False)
    pulo = (t * 1.9) % 1 if ui.MOVIMENTO and t < 3.0 else 0
    _poe(tela, "comemora_0" if pulo or t >= 3.0 else "comemora_1", PC_X, PC_CHAO, ZPC, dy=-84 * math.sin(pulo * math.pi) if 0.12 < pulo else 0)
    _moedas(tela, t, True)


def _moedas(tela, t: float, frente: bool) -> None:
    """Chuva de moedas: as de trás pequenas, as da frente maiores e mais rápidas."""
    if not ui.MOVIMENTO:
        return
    base = _peca("hud/moeda", 1)
    for n in range(8 if frente else 16):
        lado, vel = (48, 520) if frente else (24, 330)
        y = -80 - (n * 137 % 620) + t * vel * (0.85 + n % 4 * 0.1)
        if not -60 < y < H + 60:
            continue
        x = (n * 331 + (90 if frente else 0)) % W
        larg = max(6, round(lado * abs(math.cos(t * 5 + n))))
        m = pygame.transform.scale(base, (larg, lado))
        tela.blit(m, m.get_rect(center=(round(x), round(y))))


DESENHOS = {"entrega": _entrega, "espera": _espera, "plim": _plim, "festa": _festa}


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "entrega" and t < 0.5:
        k = round(255 * _k(t, 0, 0.5))
        tela.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    if nome == "festa" and t > d - 0.6:
        k = round(255 * (1 - _k(t, d - 0.6, d - 0.05)))
        tela.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
