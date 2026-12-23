"""As cenas em que o Ronnie está sentado, com o boneco do jogo (pedido do Ronan, 23/12): a demissão na salinha, a delegacia, as sementes
na frente do PC, as contas na cama, a espera de "1 hora depois" e o ônibus até a Dona Marta.

Os lugares são cenas/salinha, delegacia_vazia, cama_dia, cama_noite e canto_pc, sem ninguém; as pessoas são cenas/sentado_<pose> (o
Ronnie, 64x96) e cenas/mesa_<pose> (o gerente e a delegada, da cintura para cima, 96x72), ampliadas Z vezes. Quem chama é
game/abertura.py; as falas ficam em game/roteiro.py e game/despejo.py. t = desde que a cena começou; t_fala = desde que esta fala entrou.
Medidas de lugar em pixels do HUD (640x360); a tela é 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import poses_rua, ui
from game.cenas_anim import _ritmo, boca, palpebra, respira
from game.config import ASSETS

PASTA = ASSETS / "png" / "cenas"
Z = 5
LUGAR = {"demissao_gerente": "salinha", "demissao_envelope": "salinha", "demissao_abatido": "salinha",
         **{f"delegacia_{n}": "delegacia_vazia" for n in range(4)},
         "sementes": "canto_pc", "sementes_ideia": "canto_pc", "contas": "cama_dia", "espera": "cama_noite"}
LUZ = {"salinha": (246, 244, 240), "delegacia_vazia": (226, 218, 212), "canto_pc": (255, 244, 226), "cama_dia": (250, 248, 240),
       "cama_noite": (160, 160, 200)}
POSES = {"salinha": ("colete", "colete_baixo"), "delegacia_vazia": ("regata", "regata_baixo"), "canto_pc": ("semente", "semente_ideia"),
         "cama_dia": ("papel", "testa"), "cama_noite": ("queixo",)}
MESA = {"salinha": ("gerente", "gerente_envelope"), "delegacia_vazia": ("delegada", "delegada_carimbo")}
# os olhos de cada pose, no quadro dela: (x, y, largura, altura)
OLHOS = {"colete": ((23, 19, 6, 4), (34, 19, 3, 4)), "colete_baixo": ((30, 26, 5, 4), (39, 27, 3, 3)),
         "regata": ((23, 20, 5, 3), (33, 20, 3, 3)), "regata_baixo": ((31, 27, 5, 3), (41, 28, 4, 3)),
         "papel": ((22, 21, 6, 3), (33, 21, 3, 3)), "testa": ((24, 24, 5, 4), (34, 25, 3, 4)),
         "semente": ((22, 20, 5, 4), (33, 21, 3, 3)), "semente_ideia": ((22, 20, 5, 4), (33, 21, 3, 3)), "queixo": ((29, 25, 6, 3), (40, 25, 3, 3)),
         "gerente": ((54, 20, 4, 2), (64, 19, 3, 3)), "gerente_envelope": ((56, 21, 3, 2), (65, 20, 3, 3)),
         "delegada": ((66, 32, 3, 2), (73, 32, 3, 2)), "delegada_carimbo": ((65, 33, 3, 2), (73, 33, 3, 2))}
BOCA = {"gerente": (59, 31, 3), "gerente_envelope": (60, 32, 3), "delegada": (70, 40, 3), "delegada_carimbo": (68, 41, 4)}
CORTE = {"mesa": 47, "sentado": 60}           # acima desta linha o corpo sobe 1 px quando ele respira
CHAO, CADEIRA_X, MESA_XY = 346, 224, (470, 233)
ENTREGA, BAIXA = 0.5, 0.7         # o envelope estica; o carimbo desce; a cabeça cai
CARIMBA, LE_CONTA = 0.45, 2.2
FOLHA = (812, 440)                            # a multa, embaixo do carimbo
LAMPADA = 0.45
# (segundo da fala, som)
SONS = {"demissao_envelope": ((ENTREGA, "pedaco"),), "demissao_abatido": ((BAIXA + 0.3, "suspiro"),), "delegacia_3": ((CARIMBA, "impacto"),),
        "sementes_ideia": ((LAMPADA, "tim"),), "contas": ((LE_CONTA, "suspiro"),)}


def _arquivos(nome: str) -> list[str]:
    lugar = LUGAR[nome]
    return [lugar, *(f"sentado_{p}" for p in POSES[lugar]), *(f"mesa_{p}" for p in MESA.get(lugar, ()))]


def tem_arte(nome) -> bool:
    return nome in LUGAR and all((PASTA / f"{a}.png").exists() for a in _arquivos(nome))


def preparar(nome: str) -> None:
    """Lê e pinta tudo antes da cena, para não engasgar no primeiro quadro."""
    _fundo(LUGAR[nome])
    for quem, poses in (("sentado", POSES[LUGAR[nome]]), ("mesa", MESA.get(LUGAR[nome], ()))):
        for p in poses:
            for olho in range(3):
                for ar in range(2):
                    _pronta(quem, p, olho, ar, False, LUGAR[nome])
            if p in BOCA:
                _pronta(quem, p, 0, 0, True, LUGAR[nome])


def sons_entre(nome, antes: float, agora: float) -> list[str]:
    return [s for t, s in SONS.get(nome, ()) if antes < t <= agora]


@lru_cache(maxsize=None)
def _fundo(nome: str) -> pygame.Surface:
    return pygame.transform.scale_by(pygame.image.load(str(PASTA / f"{nome}.png")), 2).convert()


@lru_cache(maxsize=None)
def _quadro(quem: str, pose: str) -> pygame.Surface:
    return pygame.image.load(str(PASTA / f"{quem}_{pose}.png")).convert_alpha()


@lru_cache(maxsize=256)
def _pronta(quem: str, pose: str, olho: int, ar: int, fala: bool, lugar: str, desce: int = 0) -> pygame.Surface:
    """A pose com a pálpebra (0 a 2), o peito cheio ou não e a boca aberta ou não, já com a luz do lugar e no tamanho da tela."""
    img = _quadro(quem, pose).copy()
    for x, y, w, h in OLHOS[pose] if olho else ():
        pele = img.get_at((x + w // 2, y + h + 1))
        tampa = tuple(round(v * 0.93) for v in pele[:3])
        img.fill(tampa, (x, y, w, h if olho == 2 else max(1, h // 2)))
        if olho == 2:
            img.fill((74, 34, 30), (x, y + h - 1, w, 1))
    if fala:
        x, y, w = BOCA[pose]
        img.fill((82, 26, 28), (x, y, w, 2))
        img.fill((150, 62, 56), (x, y + 2, w, 1))
    if ar:                                                    # o peito enche: do corte para cima, tudo sobe 1 px
        c = CORTE[quem]
        cheia = pygame.Surface(img.get_size(), pygame.SRCALPHA)
        cheia.blit(img, (0, c), (0, c, img.get_width(), img.get_height()))
        cheia.blit(img, (0, -1), (0, 0, img.get_width(), c + 1))
        cheia.blit(img, (0, c), (0, c, img.get_width(), 1))
        img = cheia
    if desce:                                                 # o braço do carimbo gira do ombro para baixo
        a, b = 34, 64
        braco = img.subsurface((a, 44, b - a, 24)).copy()
        img.fill((0, 0, 0, 0), (a, 44, b - a, 24))
        for x in range(b - a):
            img.blit(braco, (a + x, 44 + round(desce * (b - a - x) / (b - a))), (x, 0, 1, 24))
    img = pygame.transform.scale_by(img, Z)
    img.fill((*LUZ[lugar], 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def _pessoa(surf, quem: str, pose: str, lugar: str, x: int, y: int, t: float, periodo: float, atraso: float, fala: bool = False,
            fecha: bool = False, desce: int = 0) -> tuple[int, int]:
    """A pose com a base em (x, y). Devolve o canto dela na tela."""
    olho = 2 if fecha else palpebra(t, periodo, atraso) if ui.MOVIMENTO else 0
    img = _pronta(quem, pose, 0 if fala and olho < 2 else olho, 0 if fala else respira(t, periodo * 0.9, atraso), fala, lugar, desce)
    canto = x * 2 - img.get_width() // 2, y * 2 - img.get_height()
    surf.blit(img, canto)
    return canto


# --- as duas mesas -----------------------------------------------------------------------------------------------
def _envelope(surf, x: int, y: int) -> None:
    """O envelope largado na mesa, visto de cima."""
    pygame.draw.polygon(surf, (58, 44, 40), [(x + 12, y - 4), (x + 104, y - 2), (x + 92, y + 34), (x - 6, y + 30)])
    pygame.draw.polygon(surf, (236, 230, 214), [(x + 14, y), (x + 98, y + 2), (x + 88, y + 30), (x, y + 26)])
    pygame.draw.lines(surf, (176, 164, 146), False, [(x + 14, y + 1), (x + 52, y + 18), (x + 98, y + 3)], 3)


def _demissao(surf, nome: str, t: float, t_fala: float, fala: str) -> None:
    lugar = "salinha"
    surf.blit(_fundo(lugar), (0, 0))
    abre = boca(fala, t_fala) != "fechada"
    pose = "gerente_envelope" if nome == "demissao_envelope" and t_fala >= ENTREGA else "gerente"
    _pessoa(surf, "mesa", pose, lugar, *MESA_XY, t, 4.3, 1.1, abre)
    if nome == "demissao_abatido":
        _envelope(surf, 636, 448)
    baixo = nome == "demissao_abatido" and t_fala >= BAIXA
    _pessoa(surf, "sentado", "colete_baixo" if baixo else "colete", lugar, CADEIRA_X, CHAO, t, 3.7, 0.0,
            fecha=baixo and BAIXA + 0.3 < t_fala < BAIXA + 1.5)


def _ventilador(surf, t: float) -> None:
    """Quatro pás girando em volta da lâmpada do teto, vistas de baixo."""
    cx, cy, giro = 768, 16, t * 2.6 if ui.MOVIMENTO else 0.6
    lampada = surf.subsurface((700, 0, 140, 50)).copy()
    for n in sorted(range(4), key=lambda n: math.sin(giro + n * math.pi / 2)):
        a = giro + n * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        pts = [(cx + 62 * c - 12 * s, cy + 14 * s + 3 * c), (cx + 190 * c - 26 * s, cy + 40 * s + 6 * c),
               (cx + 190 * c + 26 * s, cy + 40 * s - 6 * c), (cx + 62 * c + 12 * s, cy + 14 * s - 3 * c)]
        pygame.draw.polygon(surf, (104, 72, 46) if s > 0 else (84, 58, 40), pts)
        pygame.draw.polygon(surf, (44, 30, 26), pts, 3)
    surf.blit(lampada, (706, 0), (6, 0, 128, 48))


@lru_cache(maxsize=1)
def _multa() -> pygame.Surface:
    """A folha da multa, com o carimbo vermelho."""
    s = pygame.Surface((108, 40), pygame.SRCALPHA)
    pygame.draw.polygon(s, (58, 44, 40), [(14, 0), (107, 2), (94, 39), (0, 36)])
    pygame.draw.polygon(s, (236, 230, 214), [(16, 3), (102, 5), (91, 35), (5, 32)])
    for y in (9, 14, 19):
        pygame.draw.line(s, (160, 152, 140), (24, y), (60, y + 1), 2)
    pygame.draw.ellipse(s, (190, 44, 40), (58, 12, 30, 17), 3)
    return s


def _delegada_fala(fala: str, t_fala: float) -> bool:
    """Com duas falas no mesmo cartão, a primeira é do Ronnie: ela só mexe a boca na segunda."""
    if '" "' in fala:
        dele, dela = fala.split('" "', 1)
        fala, t_fala = '"' + dela, t_fala - _ritmo(dele + '"')[2] - 0.3
    return boca(fala, t_fala) != "fechada"


def _delegacia(surf, nome: str, t: float, t_fala: float, fala: str) -> None:
    lugar, n = "delegacia_vazia", int(nome[-1])
    surf.blit(_fundo(lugar), (0, 0))
    _ventilador(surf, t)
    abre = _delegada_fala(fala, t_fala)
    bateu = n == 3 and t_fala >= CARIMBA
    if n >= 2:
        folha = _multa()
        surf.blit(folha, FOLHA, None if bateu else (0, 0, 58, 40))
        if not bateu:
            pygame.draw.polygon(surf, (236, 230, 214), [(FOLHA[0] + a, FOLHA[1] + b) for a, b in ((54, 4), (102, 5), (91, 35), (54, 34))])
    desce = 0
    if n == 3 and ui.MOVIMENTO:                                # levanta um pouco e bate
        desce = -3 if t_fala < CARIMBA - 0.06 else 5 if t_fala < CARIMBA + 0.3 else 0
    _pessoa(surf, "mesa", "delegada_carimbo" if n >= 2 else "delegada", lugar, MESA_XY[0] - 8, MESA_XY[1], t, 4.6, 0.8, abre, desce=desce)
    baixo = n in (0, 3)
    _pessoa(surf, "sentado", "regata_baixo" if baixo else "regata", lugar, CADEIRA_X, CHAO, t, 3.9, 0.3,
            fecha=bateu and t_fala < CARIMBA + 0.25)


# --- em casa -----------------------------------------------------------------------------------------------------
BULBO = ("..kkkk..", ".kaaaak.", "kabbaaak", "kabaaaak", "kaaaaaak", ".kaooak.", "..kook..", "..kcck..", "..kddk..", "...kk...")
CORES = {"k": (84, 50, 22), "a": (255, 216, 92), "b": (255, 252, 220), "o": (244, 170, 58), "c": (176, 178, 190), "d": (116, 118, 132)}


@lru_cache(maxsize=1)
def _bulbo() -> pygame.Surface:
    s = pygame.Surface((8, 10), pygame.SRCALPHA)
    for y, linha in enumerate(BULBO):
        for x, c in enumerate(linha):
            if c in CORES:
                s.set_at((x, y), CORES[c])
    return pygame.transform.scale_by(s, 6)


def _lampada(surf, x: int, y: int, t: float) -> None:
    """A ideia: acende em cima da cabeça, com uns raios em volta."""
    if t <= 0:
        return
    y += round(4 * (1 - min(1.0, t / 0.16))) * 6
    surf.blit(_bulbo(), (x - 24, y - 60))
    abre = int(t * 3) % 2 if ui.MOVIMENTO else 0
    for a in range(-170, 0, 40):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for r in (48, 56):
            surf.fill((255, 226, 130), (round(x + c * (r + abre * 6)) - 3, round(y - 36 + s * (r + abre * 6)) - 3, 6, 6))


def _sementes(surf, nome: str, t: float, t_fala: float) -> None:
    lugar = "canto_pc"
    surf.blit(_fundo(lugar), (0, 0))
    if ui.MOVIMENTO:                                           # o vídeo na tela: uma linha clara que desce
        surf.fill((22, 30, 26), (864, 248 + int(t * 34) % 88, 112, 4), special_flags=pygame.BLEND_RGB_ADD)
    ideia = nome == "sementes_ideia"
    x, y = _pessoa(surf, "sentado", "semente_ideia" if ideia and t_fala > LAMPADA else "semente", lugar, CADEIRA_X + 6, CHAO, t, 3.6, 0.0)
    if ideia:
        _lampada(surf, x + 25 * Z, y - 8 * Z, t_fala - LAMPADA)


def _papel(surf, pts) -> None:
    pygame.draw.polygon(surf, (242, 240, 232), pts)
    pygame.draw.polygon(surf, (92, 86, 96), pts, 3)
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    for k in (0.3, 0.5, 0.7):
        a, b = (x0 + (x3 - x0) * k, y0 + (y3 - y0) * k), (x1 + (x2 - x1) * k, y1 + (y2 - y1) * k)
        pygame.draw.line(surf, (168, 166, 170), (a[0] + (b[0] - a[0]) * 0.2, a[1]), (a[0] + (b[0] - a[0]) * 0.75, b[1]), 2)


def _cama(surf, nome: str, t: float) -> None:
    lugar = LUGAR[nome]
    surf.blit(_fundo(lugar), (0, 0))
    if nome == "contas":
        for pts in ([(760, 478), (836, 472), (856, 512), (776, 520)], [(850, 502), (926, 508), (914, 548), (834, 540)],
                    [(470, 486), (538, 480), (534, 516), (462, 524)]):
            _papel(surf, pts)
    pose = "queixo" if nome == "espera" else "papel" if t < LE_CONTA else "testa"
    _pessoa(surf, "sentado", pose, lugar, 312, CHAO, t, 3.8, 0.2, fecha=nome == "contas" and LE_CONTA < t < LE_CONTA + 1.1)


@lru_cache(maxsize=1)
def com_vidrinho() -> pygame.Surface:
    """Em pé no ônibus, uma mão na alça e o óleo da Dona Marta na outra."""
    img = poses_rua.na_alca(False).copy()
    x, y = 15, 63
    img.fill((40, 22, 16), (x - 1, y, 7, 11))
    img.fill((176, 98, 30), (x, y + 1, 5, 9))
    img.fill((234, 168, 70), (x + 1, y + 2, 1, 6))
    img.fill((238, 230, 208), (x + 1, y + 5, 4, 3))
    img.fill((40, 22, 16), (x + 1, y - 4, 3, 4))
    for n in range(3):                                        # os dedos em volta do vidro
        img.fill((247, 184, 148), (x - 1, y + 4 + n * 2, 3, 1))
        img.fill((196, 104, 84), (x - 1, y + 5 + n * 2, 3, 1))
    return img


def desenhar(surf, nome: str, t: float, t_fala: float, fala: str = "") -> None:
    if nome.startswith("demissao"):
        _demissao(surf, nome, t, t_fala, fala)
    elif nome.startswith("delegacia"):
        _delegacia(surf, nome, t, t_fala, fala)
    elif nome.startswith("sementes"):
        _sementes(surf, nome, t, t_fala)
    else:
        _cama(surf, nome, t)
