"""As primeiras cenas do jogo com o boneco do jogo (pedido do Ronan, 23/12): o fim do expediente no atacadão, o vermelhão e o elevador.

Os lugares são os das ilustrações antigas, vistos de mais longe e sem ninguém (cenas/galpao, vermelhao, elevador_fechado, elevador_aberto);
o Ronnie entra por cima, animado. Os cartões continuam em game/roteiro.py e quem passa as falas é a HistoriaScene. A cena toca uma vez e
fica viva (respira, pisca, a rua passa) até o jogador passar a fala. Medidas de lugar em pixels do HUD (640x360); a tela é 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import poses_rua, salas, ui
from game.config import ASSETS

PASTA = ASSETS / "png" / "cenas"
ARTE = {"atacadao": ("galpao",), "onibus": ("vermelhao", "onibus_cidade"), "onibus_olhos": ("vermelhao", "onibus_cidade"),
        "onibus_oleo": ("vermelhao", "onibus_cidade_dia"),      # indo levar o óleo da Dona Marta (TransicaoScene)
        "elevador": ("elevador_fechado", "elevador_aberto")}

Z = 4                                        # o boneco no atacadão; no ônibus e no elevador ele está mais perto da gente
# atacadão: de onde vem, onde para, a pilha em cima da paleteira
VEM, PILHA_X, CHAO = 96, 400, 317
ANDA, LARGA, SOLTA, VIRA = 2.6, 3.35, 3.9, 4.5
# ônibus
BARRA_Y, RUA_PX_S = 40, 90
# elevador
PERTO = pygame.Rect(128, 28, 512, 288)       # o pedaço da arte que enche a tela: com ela inteira, a cabine parecia uma sala
ZE = 6                                       # ele quase alcança o alto da porta
VAO = pygame.Rect(311, 46, 190, 280)         # o vão da porta, já aproximado
ABRE, ABRINDO, SAI, ENTRA = 2.5, 1.4, 4.1, 5.5
PASSOS_S = {"atacadao": 6, "elevador": 6.5}  # quadros do andar por segundo; o pé toca o chão nos quadros pares


def _passos(nome: str, som: str, de: float, ate: float) -> list[tuple[float, str]]:
    q = PASSOS_S[nome]
    return [(n * 2 / q, f"{som}_{n % 4}") for n in range(int(ate * q)) if de < n * 2 / q < ate]


# segundo da cena -> som, uma vez. Um som limpo por momento, sem camadas (docs/DECISOES.md)
SONS = {"atacadao": [*_passos("atacadao", "bota", 0.2, ANDA), (LARGA + 0.06, "caixa"), (VIRA + 0.4, "suspiro")],
        "elevador": [(ABRE - 0.35, "sino"), (ABRE, "porta_elevador"), *_passos("elevador", "tenis", SAI, ENTRA + 1.9)]}


def tem_arte(nome) -> bool:
    return salas.tem_arte(nome) or nome in ARTE and all((PASTA / f"{n}.png").exists() for n in ARTE[nome])


@lru_cache(maxsize=None)
def _arte(nome: str) -> pygame.Surface:
    img = pygame.image.load(str(PASTA / f"{nome}.png"))
    if nome.startswith("elevador"):               # 2,5x: amplia sem borrar e reduz à metade, para o pixel não sair torto
        return pygame.transform.smoothscale(pygame.transform.scale_by(img.convert().subsurface(PERTO), 5), (1280, 720)).convert()
    img = pygame.transform.scale_by(img, 2)
    return img.convert_alpha() if nome == "vermelhao" else img.convert()


def preparar(nome) -> None:
    """Lê a arte antes da cena, para não engasgar no primeiro quadro."""
    if nome not in ARTE:
        return salas.preparar(nome)
    for n in ARTE[nome]:
        _arte(n)


def ambiente(nome, t: float) -> str | None:
    """O som de fundo: o motor do vermelhão; a cabine subindo, até chegar no andar."""
    if nome in ("onibus", "onibus_olhos", "onibus_oleo"):
        return "onibus"
    return "cabine" if nome == "elevador" and t < ABRE - 0.4 else None


def sons_entre(nome, antes: float, agora: float) -> list[str]:
    return [s for t, s in SONS.get(nome, ()) if antes < t <= agora]


@lru_cache(maxsize=8)
def _sombra(w: int) -> pygame.Surface:
    from game.corredor import _sombra as sombra
    return sombra(w, w // 5)


def _k(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def _suave(k: float) -> float:
    return k * k * (3 - 2 * k)


def _poe(surf, img: pygame.Surface, x: float, y: float, luz, z: int = Z, sombra: bool = True) -> tuple[int, int]:
    """O boneco pisando em (x, y); o eixo é o do quadro de 64 px, mesmo quando ele é mais largo por causa da caixa. Devolve o canto."""
    g = pygame.transform.scale_by(img, z)
    g.fill((*luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    canto = round(x * 2) - 32 * z, round(y * 2) - 95 * z
    if sombra:
        s = _sombra(38 * z)
        surf.blit(s, s.get_rect(center=(round(x * 2), round(y * 2) - 2)))
    surf.blit(g, canto)
    return canto


def _moletom(sprites, lado: str, passo: int | None, t: float) -> pygame.Surface:
    return sprites.vestido(lado, passo, t) if sprites.moletom else sprites.player[(lado, passo)] if passo is not None else sprites.idle(lado, t)


# --- o atacadão --------------------------------------------------------------------------------------------------
def _caixa(surf, x: int, y: int) -> None:
    surf.blit(_caixa_grande(), (x, y))


@lru_cache(maxsize=1)
def _caixa_grande() -> pygame.Surface:
    return pygame.transform.scale_by(poses_rua.caixa(), Z)


@lru_cache(maxsize=1)
def _palete() -> pygame.Surface:
    s = pygame.Surface((54, 7), pygame.SRCALPHA)
    c = poses_rua.PAPELAO
    s.fill(c["contorno"])
    s.fill((178, 128, 78), (1, 1, 52, 2))
    for x in (1, 24, 47):
        s.fill((140, 96, 56), (x, 4, 6, 2))
    for x in (7, 30):
        s.fill((44, 32, 28), (x, 4, 17, 2))
    return pygame.transform.scale_by(s, Z)


def _relogio(surf) -> None:
    """18h: o ponteiro grande em cima e o pequeno embaixo."""
    x, y = 1140, 206
    pygame.draw.circle(surf, (214, 216, 212), (x, y), 28)
    for i in range(12):
        a = math.radians(i * 30)
        pygame.draw.rect(surf, (70, 72, 78), (round(x + math.sin(a) * 23) - 1, round(y - math.cos(a) * 23) - 1, 3, 3))
    pygame.draw.rect(surf, (34, 36, 42), (x - 1, y - 19, 3, 20))
    pygame.draw.rect(surf, (34, 36, 42), (x - 2, y, 5, 13))


def _bufo(surf, x: float, y: float, k: float) -> None:
    """O ar que ele solta: três bolinhas de pixel que sobem e somem."""
    if not 0 < k < 1:
        return
    for i, (dx, dy, r) in enumerate(((0, 0, 3), (5, -2, 4), (11, -1, 3))):
        lado = max(1, round(r * (0.6 + k) - (3 * k if k > 0.6 else 0)))
        s = pygame.Surface((lado * 4, lado * 4), pygame.SRCALPHA)
        s.fill((232, 236, 240, round(200 * (1 - k))))
        surf.blit(s, (round(x + (dx * (0.5 + k)) * 4), round(y + (dy - 5 * k) * 4 + i % 2 * 4)))


def _atacadao(surf, sprites, t: float) -> None:
    surf.blit(_arte("galpao"), (0, 0))
    _relogio(surf)
    luz = (246, 244, 240)
    dx, dy = poses_rua.onde_larga()
    # a caixa que ele larga cai no topo da pilha: a pilha é montada a partir do lugar dela
    canto_x, canto_y = PILHA_X * 2 - 32 * Z + dx * Z, CHAO * 2 - 95 * Z + dy * Z
    topo = canto_y + _caixa_grande().get_height() + 2 * Z
    s = _sombra(300)
    base = topo + 18 * Z + _palete().get_height()
    surf.blit(s, s.get_rect(center=(canto_x + 27 * Z, base - 2)))
    surf.blit(_palete(), (canto_x - Z, base - _palete().get_height()))
    for x in (canto_x, canto_x + 27 * Z):
        _caixa(surf, x, topo - 5 * Z)
    _caixa(surf, canto_x + 27 * Z, topo - 23 * Z)
    if t >= LARGA:
        cai = _k(t, LARGA, LARGA + 0.09)
        _caixa(surf, canto_x, round(canto_y + (topo - 23 * Z - canto_y) * cai))
    if t < ANDA:
        x = VEM + (PILHA_X - VEM) * t / ANDA
        _poe(surf, poses_rua.carrega(int(t * PASSOS_S["atacadao"]) % 4), x, CHAO, luz)
        return
    if t < LARGA:
        img = poses_rua.larga(_suave(_k(t, ANDA + 0.1, LARGA - 0.1)))
    elif t < VIRA:
        img = poses_rua.recolhe(_suave(_k(t, LARGA + 0.12, SOLTA)))
    else:
        img = poses_rua.de_luva("idle_s_0")
    solta_o_ar = (t - VIRA) % 5.2 if t >= VIRA else 0.0
    if t >= VIRA:
        img = poses_rua.ombros(img, solta_o_ar < 0.4, pisca=1.0 < solta_o_ar < 1.75 or 3.9 < solta_o_ar < 4.02)
    x, y = _poe(surf, img, PILHA_X, CHAO, luz)
    _bufo(surf, x + 46 * Z, y + 35 * Z, _k(solta_o_ar, 0.45, 1.5))


# --- o vermelhão -------------------------------------------------------------------------------------------------
def _alca(surf, x: int, y: int) -> None:
    """A alça amarela da ilustração, com a ponta de baixo em (x, y) e a de cima presa na barra."""
    escuro, couro, luz = (58, 40, 22), (186, 134, 48), (224, 176, 82)
    topo = (x, BARRA_Y * 2 - 8)
    surf.fill(escuro, (topo[0] - 10, topo[1], 20, 22))
    surf.fill(luz, (topo[0] - 6, topo[1] + 4, 12, 14))
    corte = y - 40
    pygame.draw.line(surf, escuro, (topo[0], topo[1] + 20), (x, corte), 14)
    pygame.draw.line(surf, couro, (topo[0], topo[1] + 20), (x, corte), 6)
    pygame.draw.polygon(surf, escuro, [(x, corte - 8), (x - 26, y + 6), (x + 26, y + 6)], 12)
    pygame.draw.polygon(surf, luz, [(x, corte - 2), (x - 20, y + 2), (x + 20, y + 2)], 5)


def _alca_solta(surf, x: int, t: float, fase: float) -> None:
    balanco = round(math.sin(t * 2.3 + fase) * 4 + math.sin(t * 5.1 + fase) * 2) * 2 * ui.MOVIMENTO
    escuro, couro, luz = (58, 40, 22), (186, 134, 48), (224, 176, 82)
    y0, y1 = BARRA_Y * 2 - 8, BARRA_Y * 2 + 62
    surf.fill(escuro, (x - 8, y0, 16, 20))
    surf.fill(luz, (x - 4, y0 + 4, 8, 12))
    pygame.draw.line(surf, escuro, (x, y0 + 18), (x + balanco // 2, y1), 10)
    pygame.draw.line(surf, couro, (x, y0 + 18), (x + balanco // 2, y1), 4)
    b = x + balanco
    pygame.draw.polygon(surf, escuro, [(x + balanco // 2, y1 - 6), (b - 18, y1 + 32), (b + 18, y1 + 32)], 10)
    pygame.draw.polygon(surf, luz, [(x + balanco // 2, y1), (b - 13, y1 + 29), (b + 13, y1 + 29)], 4)


@lru_cache(maxsize=1)
def _vermelhao_dia() -> pygame.Surface:
    img = _arte("vermelhao").copy()
    img.fill((34, 33, 27), special_flags=pygame.BLEND_RGB_ADD)
    return img


def _onibus(surf, sprites, t: float, olhos: bool, t_fala: float, boneco=None) -> None:
    """De noite, voltando do trabalho; com boneco (o do vidrinho), de dia."""
    rua = _arte("onibus_cidade_dia" if boneco else "onibus_cidade")
    x = -(int(t * RUA_PX_S * ui.MOVIMENTO) * 2 % rua.get_width())
    while x < surf.get_width():
        surf.blit(rua, (x, 0))
        x += rua.get_width()
    surf.blit(_vermelhao_dia() if boneco else _arte("vermelhao"), (0, 0))
    for n, ax in enumerate((250, 560, 1000)):
        _alca_solta(surf, ax, t, n * 1.7)
    z, px, chao = 5, 610, 319
    balanco = math.sin(t * 1.9) + 0.6 * math.sin(t * 4.3) if ui.MOVIMENTO else 0.0
    if olhos:
        fechado = t_fala > 0.5
    else:
        fechado = t % 3.7 > 3.58
    img = poses_rua.balanca(boneco or poses_rua.na_alca(fechado), round(balanco))
    # a rua ilumina o rosto quando passa um poste
    poste = max(0.0, math.sin(t * 1.35)) ** 6 * ui.MOVIMENTO
    luz = (round(196 + 34 * poste), round(192 + 24 * poste), round(206 + 4 * poste))
    if boneco:
        luz = (246, 242, 234)
    canto = px - 32 * z, chao * 2 - 95 * z
    mx = canto[0] + (poses_rua.MAO_ALCA[0] + round(balanco)) * z + z // 2
    my = canto[1] + (poses_rua.MAO_ALCA[1] + 2) * z
    _alca(surf, mx, my)
    _poe(surf, img, px / 2, chao, luz, z)


# --- o elevador --------------------------------------------------------------------------------------------------
def _visor(surf, t: float) -> None:
    """A seta subindo; quando chega, fica acesa."""
    x, y = 812, 23
    acesa = t >= ABRE - 0.1 or t % 0.7 < 0.42 or not ui.MOVIMENTO
    cor = (255, 150, 58) if acesa else (96, 52, 30)
    for i, w in enumerate((2, 6, 10, 14)):
        surf.fill(cor, (x - w // 2, y - 8 + i * 3, w, 3))
    surf.fill(cor, (x - 2, y + 4, 4, 7))


def _portas(surf, k: float) -> None:
    """As duas folhas correm para dentro da parede; pelo vão aparece o corredor do prédio."""
    fechado, aberto = _arte("elevador_fechado"), _arte("elevador_aberto")
    v = pygame.Rect(VAO.x * 2, VAO.y * 2, VAO.w * 2, VAO.h * 2)
    if k > 0:
        surf.blit(aberto, v, v)
    if k >= 1:
        return
    meio, anda = v.w // 2, round(v.w // 2 * k)
    antes = surf.get_clip()
    surf.set_clip(v)
    surf.blit(fechado, (v.x - anda, v.y), (v.x, v.y, meio, v.h))
    surf.blit(fechado, (v.x + meio + anda, v.y), (v.x + meio, v.y, meio, v.h))
    surf.set_clip(antes)


def _elevador(surf, sprites, t: float) -> None:
    surf.blit(_arte("elevador_fechado"), (0, 0))
    k = _suave(_k(t, ABRE, ABRE + ABRINDO))
    _portas(surf, k)
    _visor(surf, t)
    if 0 < k:                                                 # a luz quente do corredor entra no chão da cabine
        _luz_do_corredor(surf, k)
    luz, meio, vem = (226, 232, 226), VAO.centerx, 146
    if t < SAI:
        _poe(surf, _moletom(sprites, "l", None, t), vem, 340, luz, ZE)
        return
    passo = int(t * PASSOS_S["elevador"]) % 4
    if t < ENTRA:                                             # até a frente da porta
        a = _k(t, SAI, ENTRA)
        _poe(surf, _moletom(sprites, "l", passo, t), vem + (meio - vem) * a, 340 - 4 * a, luz, ZE)
        return
    b = _k(t, ENTRA, ENTRA + 0.9)
    if b < 1:                                                 # de costas, passa pela porta
        _poe(surf, _moletom(sprites, "n", passo, t), meio, 336 - 15 * b, luz, ZE)
        return
    c = _k(t, ENTRA + 0.9, ENTRA + 2.5)                       # já no corredor, vira e some atrás da parede
    if c < 1:
        antes = surf.get_clip()
        surf.set_clip((VAO.x * 2 + 20, VAO.y * 2, VAO.w * 2 - 48, VAO.h * 2))
        _poe(surf, _moletom(sprites, "l", passo, t), meio + 175 * c, 321, (255, 240, 214), ZE)
        surf.set_clip(antes)


@lru_cache(maxsize=1)
def _mancha_de_luz() -> pygame.Surface:
    s = pygame.Surface((520, 150))
    for i, forca in enumerate((10, 9, 8)):
        d = 34 * i
        pygame.draw.polygon(s, tuple(sum((10, 9, 8)[:i + 1]) * v // 10 for v in (13, 10, 5)),
                            [(122 + d // 2, 0), (398 - d // 2, 0), (510 - d, 149 - d), (10 + d, 149 - d)])
    return pygame.transform.scale(s, (650, 188))


def _luz_do_corredor(surf, k: float) -> None:
    m = _mancha_de_luz()
    if k < 1:
        m = m.copy()
        m.fill((round(255 * k),) * 3, special_flags=pygame.BLEND_RGB_MULT)
    surf.blit(m, (VAO.centerx * 2 - m.get_width() // 2, VAO.bottom * 2), special_flags=pygame.BLEND_RGB_ADD)


def desenhar(surf, sprites, nome: str, t: float, t_fala: float, fala: str = "") -> None:
    """t = desde que a cena começou; t_fala = desde que esta fala entrou (o ônibus tem duas)."""
    if nome in salas.LUGAR:
        salas.desenhar(surf, nome, t, t_fala, fala)
    elif nome == "atacadao":
        _atacadao(surf, sprites, t)
    elif nome == "elevador":
        _elevador(surf, sprites, t)
    else:
        _onibus(surf, sprites, t, nome == "onibus_olhos", t_fala, salas.com_vidrinho() if nome == "onibus_oleo" else None)
