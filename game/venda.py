"""A primeira venda no DarkChat, com o boneco do jogo (pedido do Ronan, 23/12): no corredor o Ronnie entrega o saquinho para o Antonio, que
vai embora enquanto a luz falha; de madrugada ele espera, iluminado só pela tela; o pagamento cai (PLIM) e o dourado bate no rosto; ele
levanta da cadeira e comemora.

As batidas e as falas ficam em game/cenas_vivas.py; a luz e o boneco, em game/cinema.py. Tudo em função do tempo. Desenha em 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import cinema as c, ui
from game.cinema import H, PASTA, W, Z, ZP, k

PNG = PASTA.parent
ARTES = [PASTA / f"{n}.png" for n in ("corredor", "canto_pc", "canto_madrugada", "canto_ouro", "antonio_recebe", "pose_unha", "pose_susto",
                                      "perto_aflito", "perto_uau", *(f"antonio_anda_{n}" for n in range(4)))]
CORREDOR = (128, 72, 512, 288)                 # o pedaço que aparece, 2,5x
CHAO, RONNIE_X, ANTONIO_X, SACO = 664, 960, 726, (838, 446)
PASSA, VIRA, FALHA = 1.3, 2.4, 3.3             # na batida "entrega": o saquinho troca de mão; o Antonio vai embora; a luz falha
PC_X, PC_CHAO = 432, 692
TELA = pygame.Rect(866, 250, 110, 86)          # a tela do PC em canto_pc, já em 1280x720
APROXIMA = 2.7                                 # na batida "espera": de longe para o rosto
CAI = 0.45                                     # na batida "plim": o dinheiro entra
LEVANTA, POUSA = 0.45, 0.95                    # na batida "festa"
DE_PERTO, ROSTO_X = (150, 40, 320, 180), 130
OURO, OURO_CLARO = (255, 206, 84), (255, 240, 170)
GELO = ((22, 30, 34), (52, 128, 92), (62, 72, 82), (150, 164, 172))


@lru_cache(maxsize=2)
def _corredor(escuro: bool) -> pygame.Surface:
    img = pygame.transform.scale(pygame.image.load(str(PASTA / "corredor.png")).subsurface(CORREDOR), (W, H)).convert()
    if escuro:
        img.fill((92, 90, 126), special_flags=pygame.BLEND_RGB_MULT)
    return img


@lru_cache(maxsize=48)
def _figura(nome: str, z: int, esquerda: bool, luz: tuple) -> pygame.Surface:
    if nome == "entrega":                                     # o colher_1 sem a tesoura
        img = pygame.image.load(str(PNG / "player" / "colher_1.png")).convert_alpha()
        for y in range(38, 62):
            for x in range(64, img.get_width()):
                p = img.get_at((x, y))
                if x >= 66 and (y < 49 or p.b > p.r - 20) or p.r > 150 and p.g < 90 and p.b < 60:
                    img.set_at((x, y), (0, 0, 0, 0))
    else:
        img = pygame.image.load(str((PASTA if nome.startswith("antonio") else PNG / "player") / f"{nome}.png")).convert_alpha()
    img = pygame.transform.scale_by(pygame.transform.flip(img, True, False) if esquerda else img, z)
    img.fill((*luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def _poe(tela, nome: str, x: float, chao: int, z: int = Z, esquerda: bool = False, luz=(255, 250, 240), dy: float = 0, larga: int = 34) -> None:
    img = _figura(nome, z, esquerda, luz)
    c.sombra(tela, round(x), chao - z, max(12, larga - round(abs(dy) / 12)), z)
    tela.blit(img, (round(x) - img.get_width() // 2, chao - img.get_height() + z + round(dy / z) * z))


@lru_cache(maxsize=8)
def _peca(nome: str, z: int) -> pygame.Surface:
    return pygame.transform.scale_by(pygame.image.load(str(PNG / f"{nome}.png")).convert_alpha(), z)


def _saquinho(tela, x: float, y: float) -> None:
    s = _peca("inspecao/saco_fechado", 2)
    tela.blit(s, s.get_rect(center=(round(x), round(y))))


# ---------------------------------------------------------------- o corredor
def _entrega(tela, t: float, d: float) -> None:
    f = t - FALHA                                             # a lâmpada pisca duas vezes e apaga: ele fica no escuro, sozinho
    apagada = 0 <= f < 0.09 or 0.24 <= f < 0.36 or f >= 0.75
    luz = (112, 110, 156) if apagada else (255, 250, 240)
    tela.blit(_corredor(apagada), (0, 0))
    vai = t - VIRA
    if vai < 0:
        _poe(tela, "antonio_recebe", ANTONIO_X, CHAO, luz=luz)
    else:
        _poe(tela, f"antonio_anda_{int(vai * 6) % 4}", ANTONIO_X - 250 * vai, CHAO, esquerda=True, luz=luz)
    if t < PASSA + 0.45:
        puxa = ui.MOVIMENTO and 0.6 < t < PASSA and int(t * 7) % 2      # os dois segurando: ele demora para largar
        _poe(tela, "entrega", RONNIE_X - (Z if puxa else 0), CHAO, esquerda=True, luz=luz)
        _saquinho(tela, SACO[0] - (Z if puxa else 0) - (Z * 2 if t >= PASSA else 0), SACO[1])
    else:
        _poe(tela, "ansioso_0" if t < FALHA + 0.75 else "ansioso_1", RONNIE_X, CHAO, esquerda=True, luz=luz)
        if vai < 0:
            _saquinho(tela, SACO[0] - Z * 2, SACO[1])


# ---------------------------------------------------------------- a madrugada
def _na_tela(t: float, pago: bool) -> pygame.Surface:
    """O que o monitor mostra: o DarkChat sem resposta ou o pagamento."""
    s = pygame.Surface(TELA.size)
    if pago:
        s.fill((250, 190, 60))
        for n in range(0, 5, 2):                              # faixas correndo para cima
            s.fill((255, 226, 130), (0, (n * 18 - int(c.anda(t) * 30)) % 90, TELA.w, 10))
        m = _peca("hud/moeda", 3)
        s.blit(m, m.get_rect(center=(TELA.w // 2, TELA.h // 2)))
        return s
    s.fill(GELO[0])
    for y, w, meu in ((8, 52, False), (26, 66, True), (44, 44, True)):
        s.fill(GELO[1] if meu else GELO[2], (TELA.w - w - 8 if meu else 8, y, w, 12))
    for n in range(3):
        s.fill(GELO[3], (12 + n * 14, 66 - (4 if c.passo(t, 3) % 3 == n else 0), 8, 8))
    return s


def _tela_pc(tela, t: float, pago: bool, de_perto: bool = False) -> None:
    img = _na_tela(t, pago)
    if de_perto:
        tela.blit(pygame.transform.scale_by(img, 2), (TELA.x * 2 - DE_PERTO[0] * 4, TELA.y * 2 - DE_PERTO[1] * 4))
    else:
        tela.blit(img, TELA)


def _espera(tela, t: float, d: float) -> None:
    if t < APROXIMA:
        tela.blit(c.lugar("canto_madrugada"), (0, 0))
        _tela_pc(tela, t, False)
        c.sombra(tela, PC_X + 8, PC_CHAO - 6, 40)
        perna = c.passo(t, 9) % 2 if t % 1.5 < 1.0 else 0     # não consegue ficar quieto
        c.pose(tela, "unha", PC_X, PC_CHAO, "monitor", ar=perna)
        return
    f = t - APROXIMA
    tela.blit(c.lugar("canto_madrugada", DE_PERTO), (0, 0))
    _tela_pc(tela, t, False, True)
    canto = c.perto(tela, "aflito", ROSTO_X, "monitor_perto", dy=-1 if c.passo(f, 1.4) % 2 else 0)
    c.pisca(tela, canto, "aflito", "monitor_perto", f + 2.2, 1.55)
    _suor(tela, canto, f)


def _suor(tela, canto, t: float) -> None:
    """Uma gota desce pela têmpora."""
    if not ui.MOVIMENTO or t < 0.5:
        return
    y = 20 + int((t - 0.5) * 7)
    if y < 34:
        x = canto[0] + 24 * ZP
        tela.fill((150, 214, 240), (x, canto[1] + y * ZP, ZP, ZP * 2))
        tela.fill((236, 250, 255), (x, canto[1] + y * ZP, ZP, ZP))


# ---------------------------------------------------------------- o pagamento
def _plim(tela, t: float, d: float) -> None:
    pago = t >= CAI
    tela.blit(c.lugar("canto_ouro" if pago else "canto_madrugada", DE_PERTO), (0, 0))
    _tela_pc(tela, t, pago, True)
    if not pago:
        c.perto(tela, "aflito", ROSTO_X, "monitor_perto")
        return
    f = t - CAI
    x, y = c.perto(tela, "aflito" if f < 0.35 else "uau", ROSTO_X, "ouro_perto", dy=-1 if 0.35 <= f < 0.5 else 0)
    if f >= 0.6:                                              # a moeda no fundo do olho
        for ox, oy, w in ((31, 26, 4), (44, 26, 3)):
            tela.fill((196, 116, 24), (x + ox * ZP, y + oy * ZP, w * ZP, 4 * ZP))
            tela.fill(OURO, (x + ox * ZP, y + oy * ZP, (w - 1) * ZP, 3 * ZP))
            tela.fill((255, 255, 230), (x + ox * ZP, y + oy * ZP, ZP, ZP))
    for n, (a, b) in enumerate(((760, 130), (930, 250), (820, 420), (1080, 160), (1130, 380))):
        q = (f * 1.1 - n * 0.16) % 1.3 if ui.MOVIMENTO else 0.3
        if f > n * 0.16 and q < 0.6:
            c.estrela(tela, a, b, 2 if 0.15 < q < 0.42 else 1, OURO_CLARO, ZP)


# ---------------------------------------------------------------- a festa
def _moedas(tela, t: float) -> None:
    """As moedas saltam da tela em arco, quicam uma vez no piso e param."""
    if not ui.MOVIMENTO:
        return
    base = _peca("hud/moeda", 1)
    for n in range(14):
        f = t - 0.1 - n * 0.09
        if f < 0:
            continue
        vx, vy = -60 - n * 47 % 420 if n % 4 else 90 + n * 9, 520 + n * 61 % 260
        piso = 640 + n * 17 % 56
        cai = (vy + math.sqrt(vy * vy + 2 * 1500 * (piso - 300))) / 1500
        if f < cai:
            x, y, gira = TELA.centerx + vx * f, 300 - vy * f + 750 * f * f, True
        else:
            q = min(1.0, (f - cai) / 0.35)
            x, y, gira = TELA.centerx + vx * (cai + 0.25 * q), piso - 46 * math.sin(q * math.pi), q < 1
        larg = (48, 32, 12, 32)[int(f * 14 + n) % 4] if gira else 48
        m = pygame.transform.scale(base, (larg, 48 if gira else 16))
        tela.blit(m, m.get_rect(midbottom=(round(x / 2) * 2, round(y / 2) * 2)))


def _festa(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("canto_ouro"), (0, 0))
    _tela_pc(tela, t, True)
    if t < LEVANTA:
        c.sombra(tela, PC_X + 8, PC_CHAO - 6, 40)
        c.pose(tela, "susto", PC_X, PC_CHAO, "pago", ar=int(t < 0.12))
        _moedas(tela, t)
        return
    x = 330                                                   # ele pula para a frente da cadeira; os pés voltam sempre à mesma linha
    f = t - LEVANTA
    pulos = ((0.0, POUSA - LEVANTA, 78), (0.75, 1.2, 60), (1.35, 1.75, 42))
    dy = next((-alto * math.sin(k(f, a, b) * math.pi) for a, b, alto in pulos if a <= f < b), 0) if ui.MOVIMENTO else 0
    agacha = ui.MOVIMENTO and any(b <= f < b + 0.13 for _a, b, _h in pulos)
    _poe(tela, "comemora_1" if agacha or f > 1.75 and int(t * 2.2) % 2 else "comemora_0", x, 704, 6, luz=(255, 226, 172), dy=dy, larga=32)
    for _a, b, _h in pulos:                                   # a poeira do piso quando ele cai
        q = f - b
        if ui.MOVIMENTO and 0 <= q < 0.3:
            for lado in (-1, 1):
                for n in range(3):
                    tela.fill((214, 170, 112), (round((x + lado * (70 + n * 22 + q * 150)) / 6) * 6, 692 - (n * 6 if q < 0.15 else 0), 12 if q < 0.15 else 6, 6))
    _moedas(tela, t)


DESENHOS = {"entrega": _entrega, "espera": _espera, "plim": _plim, "festa": _festa}


PREPARO = [(_corredor, True), (c.lugar, "canto_madrugada"), (c.iluminado, "pose_unha", "monitor", Z), (c.lugar, "canto_madrugada", DE_PERTO),
           (c.iluminado, "perto_aflito", "monitor_perto", ZP), (c.lugar, "canto_ouro", DE_PERTO), (c.iluminado, "perto_aflito", "ouro_perto", ZP),
           (c.iluminado, "perto_uau", "ouro_perto", ZP), (c.lugar, "canto_ouro"), (c.iluminado, "pose_susto", "pago", Z)]


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "entrega":
        c.escuro(tela, min(k(t, 0, 0.6), 1 - k(t, d - 0.4, d)))
    elif nome == "espera":
        c.escuro(tela, k(t, 0, 0.5))
    elif nome == "festa":
        c.escuro(tela, 1 - k(t, d - 0.7, d - 0.05))
    c.barras(tela, {"entrega": 24, "festa": 52, "espera": 52 if t < APROXIMA else 0}.get(nome, 0))
