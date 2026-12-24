"""O fim da demo e o começo do despejo, com o boneco do jogo: a manhã do dia 8. O Ronnie dorme bem pela primeira vez, a luz da viatura
passa pela parede, três batidas secas, ele vai na ponta do pé até a porta e, no olho mágico, o síndico não veio sozinho. Ele fica
de costas na porta, olhando para as plantas, enquanto a chave gira por fora.

As batidas e as falas ficam em game/cenas_vivas.py ("olho"); a luz e o boneco, em game/cinema.py; os lugares, em tools/luz_fim.py.
Tudo em função do tempo. Desenha em 1280x720.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from game import cinema as c, ui
from game.cinema import H, PASTA, W, Z, ZP, k
from game.config import GENETICS

PNG = PASTA.parent
ARTES = [PASTA / f"{n}.png" for n in (
    "quarto_aurora", "porta_canto_aurora", "porta_frente_aurora", "porta_aberta_aurora", "porta_chave_aurora", "olho_corredor", "olho_aro",
    "pose_dorme", "pose_acorda", "pose_cotovelo", "pose_ponta_0", "pose_ponta_1", "pose_espia", "pose_costas", "perto_susto", "perto_adeus",
    "sindico_bate", "sindico_0", "sindico_1", "sindico_2", "policial_a0", "policial_a1", "policial_b0", "policial_b1")]
BATE = (0.5, 1.15, 1.8)                        # as três batidas secas
CHEGA = 2.2                                    # na batida "olho": os policiais entram no quadro
BOCEJA = 1.9                                   # na batida "fala"
GIRA = 1.0                                     # na batida "chave"
CORTA = 2.0                                    # na batida "abre": tudo escurece de uma vez
CAMA_X, CAMA_Y = 404, 500                      # o meio dele deitado e a linha do colchão
CAMA_PERTO = (20, 80, 320, 180)
CHAO = 662
VERMELHO, AZUL = (74, 6, 14), (4, 18, 88)
QUENTE = (255, 226, 160)
vasos: list[tuple[str, str]] = []              # (genética, fase) do que está no quarto dele: cenas_vivas preenche


def olha_vasos(world) -> None:
    vasos[:] = [(p.plant.genetic, p.plant.sprite_phase()) if p.plant else ("", "") for p in world.pots]


# ---------------------------------------------------------------- a luz da viatura
def giro(t: float) -> tuple[int, int]:
    """(cor, força de 0 a 3): vermelho e azul, um de cada vez, uma volta por segundo e pouco. Parado com o movimento reduzido."""
    if not ui.MOVIMENTO:
        return 0, 1
    q = (t * 0.8) % 1
    return int(q * 2), min(3, int(math.sin((q * 2 % 1) * math.pi) * 3.4))


@lru_cache(maxsize=14)
def _luz(formas: tuple, cor: tuple, forca: int) -> pygame.Surface:
    s = pygame.Surface((W // 2, H // 2))
    for forma in formas:
        pygame.draw.polygon(s, tuple(v * forca // 3 for v in cor), forma)
    return pygame.transform.scale(s, (W, H))


def _viatura(tela, t: float, formas: tuple) -> str:
    """Acende as formas com a cor da vez e devolve a luz do boneco nesse instante."""
    lado, forca = giro(t)
    if forca:
        tela.blit(_luz(formas, (VERMELHO, AZUL)[lado], forca), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return f"giro_{lado}" if forca >= 2 else "aurora"


# a janela projetada: dois vidros tortos na parede e na cama; no resto do apartamento ela vem de trás da câmera
NA_CAMA = (((446, 66), (490, 66), (330, 340), (238, 340)), ((504, 66), (548, 66), (432, 340), (346, 340)))
NA_PAREDE = (((150, 40), (236, 28), (236, 178), (150, 186)), ((246, 27), (332, 15), (332, 170), (246, 177)))
NA_PORTA = (((96, 60), (186, 50), (186, 214), (96, 220)), ((452, 34), (542, 24), (542, 190), (452, 198)))


def _figura(tela, nome: str, x: float, chao: int, luz: str, z: int = Z, esquerda: bool = False) -> None:
    img = c.iluminado(nome, luz, z, esquerda)
    tela.blit(img, (round((x - img.get_width() / 2) / z) * z, chao - img.get_height()))


# ---------------------------------------------------------------- a cama
def _dorme(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("quarto_aurora"), (0, 0))
    luz = _viatura(tela, t - 1.9, NA_CAMA) if t > 1.9 else "aurora"      # chega devagar: primeiro só o sossego
    c.pose(tela, "dorme", CAMA_X, CAMA_Y, luz, ar=c.passo(t, 0.7) % 2, corte=84)


def _batidas(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("quarto_aurora", CAMA_PERTO), (0, 0))
    lado, forca = giro(t)
    luz = f"giro_{lado}" if forca >= 2 else "aurora"
    nome = "dorme" if t < BATE[0] + 0.12 else "acorda" if t < BATE[2] else "cotovelo"
    treme = ui.MOVIMENTO and any(b <= t < b + 0.09 for b in BATE)
    x, chao = CAMA_X * 2 - CAMA_PERTO[0] * 4, CAMA_Y * 2 - CAMA_PERTO[1] * 4
    _figura(tela, f"pose_{nome}", x - (60 if nome == "cotovelo" else 0), chao + (30 if nome == "cotovelo" else 0) - (ZP if treme else 0), luz, ZP)



# ---------------------------------------------------------------- até a porta
FRESTA = (160, 174, 320, 180)                  # o pé da porta, de perto


def _pes(tela, t: float, d: float) -> None:
    """O vão embaixo da porta: a luz do corredor e, nela, a sombra de três pares de pés."""
    tela.blit(c.lugar("porta_frente_aurora", FRESTA), (0, 0))
    y, x0, x1 = (318 - FRESTA[1]) * 4, (252 - FRESTA[0]) * 4, (388 - FRESTA[0]) * 4
    for n, cor in enumerate(((132, 104, 84), (104, 80, 72), (78, 60, 64))):      # a luz esparrama no taco em três degraus
        pygame.draw.polygon(tela, cor, [(x0 - n * 24, y + 8 + n * 28), (x1 + n * 24, y + 8 + n * 28), (x1 + 24 + n * 24, y + 36 + n * 28), (x0 - 24 - n * 24, y + 36 + n * 28)])
    tela.fill(QUENTE, (x0, y - 4, x1 - x0, 12))
    for n, (alvo, quando, lado) in enumerate(((640, -1.0, 0), (486, 0.7, -1), (792, 1.05, 1))):
        q = k(t, quando, quando + 0.35)
        if q <= 0:
            continue
        x = alvo + lado * (1 - c.suave(q)) * 130
        troca = c.passo(t + n * 0.4, 1.6) % 4 == 0 and n != 1     # troca o peso do pé: gente esperando
        for pe in (-1, 1):
            a = round((x + pe * 26) / 4) * 4
            if x0 - 20 < a < x1 + 20:
                alto = 0 if troca and pe == 1 else 4
                tela.fill((40, 26, 34), (a - 16, y - 4, 32, 8 + alto))
                for m in range(3):
                    tela.fill((58 - m * 4, 40, 48), (a - 20 - m * 4 + pe * m * 6, y + 8 + m * 28, 40 + m * 8, 28))


def _ponta(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("porta_canto_aurora"), (0, 0))
    luz = _viatura(tela, t + 0.4, NA_PAREDE)
    por_passo = 0.46
    n, q = divmod(max(0.0, t - 0.2), por_passo)
    n = min(6, n)
    if n >= 6:
        q = por_passo
    anda = c.suave(min(1.0, q / 0.2)) if n < 6 else 1.0       # avança depressa e congela, escutando
    x = 250 + 106 * min(6.0, n + (anda if n < 6 else 0))
    sobe = Z if ui.MOVIMENTO and n < 6 and q < 0.2 else 0
    c.sombra(tela, round(x) - 10, CHAO - 5, 34)
    _figura(tela, f"pose_ponta_{int(n) % 2 if t > 0.2 else 1}" if n < 6 else "pose_espia", x, CHAO - sobe, luz)


def _espia(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("porta_canto_aurora", (352, 34, 288, 162)), (0, 0))
    lado, _f = giro(t + 0.3)
    fundo = CHAO + 500
    _figura(tela, "pose_espia", 690, fundo - (0 if t > 0.5 else ZP), f"espia_{lado}", ZP)


# ---------------------------------------------------------------- pelo olho mágico
@lru_cache(maxsize=1)
def _aro() -> pygame.Surface:
    return pygame.transform.scale_by(pygame.image.load(str(PASTA / "olho_aro.png")).convert_alpha(), 2)


def _beirada(lado: int) -> tuple:
    """A meia-lua acesa na beira da lente: à esquerda vermelha, à direita azul."""
    s = -1 if lado == 0 else 1
    fora = [(320 + s * round(152 * math.cos(a)), 180 + round(152 * math.sin(a))) for a in (x * 0.2 - 1.2 for x in range(13))]
    dentro = [(320 + s * round(152 * math.cos(a) - 70 * math.cos(a)), 180 + round(152 * math.sin(a) * 0.96)) for a in (1.2 - x * 0.2 for x in range(13))]
    return (tuple(fora + dentro),)


def _lente(tela, t: float, gente) -> None:
    """`gente` = [(nome, x, chão, z)] de trás para a frente, dentro do vidro. A luz acende a parede e quem está daquele lado."""
    tela.fill((0, 0, 0))
    tela.blit(c.lugar("olho_corredor"), (0, 0))
    lado, forca = giro(t)
    if forca:
        tela.blit(_luz(_beirada(lado), ((96, 8, 16), (8, 28, 116))[lado], forca), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    for nome, x, chao, z in gente:
        perto = nome.startswith("policial") and forca >= 2 and (nome[9] == "a") == (lado == 0)
        _figura(tela, nome, x, chao, f"lente_{lado}" if perto else "normal", z)
    tela.blit(_aro(), (0, 0))


SINDICO_Y, POLICIA_Y = 804, 756


def _policia(t: float, bocejo: bool = False) -> list:
    q = c.suave(k(t, CHEGA, CHEGA + 0.3))
    q2 = c.suave(k(t, CHEGA + 0.35, CHEGA + 0.65))
    sai = []
    if q > 0:
        sai.append(("policial_a1" if bocejo else "policial_a0", 432 - (1 - q) * 190, POLICIA_Y, 6))
    if q2 > 0:
        sai.append(("policial_b1" if bocejo or 4.6 < t < 5.6 else "policial_b0", 858 + (1 - q2) * 190, POLICIA_Y, 6))
    return sai


def _olho(tela, t: float, d: float) -> None:
    if t < 1.5:                                               # bate mais duas vezes, com cara de quem tem razão
        bate = ui.MOVIMENTO and any(a <= t < a + 0.1 for a in (0.5, 0.75))
        eu = ("sindico_bate", 634, SINDICO_Y - (7 if bate else 0), 7)
    else:
        eu = ("sindico_2" if 1.5 < t < 3.4 and c.passo(t, 5) % 2 else "sindico_0", 634, SINDICO_Y, 7)
    _lente(tela, t, [*_policia(t), eu])


def _fala(tela, t: float, d: float) -> None:
    fala = 0.2 < t < 1.5 or 1.9 < t < 3.0
    eu = "sindico_1" if fala and c.passo(t, 7) % 2 else "sindico_0" if t < 3.3 else ("sindico_2" if c.passo(t, 5) % 2 else "sindico_0")
    _lente(tela, t + 6, [*_policia(9, BOCEJA <= t < BOCEJA + 1.3), (eu, 634, SINDICO_Y, 7)])


# ---------------------------------------------------------------- encurralado
APERTO = (60, 40, 320, 180)


def _aperto(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("porta_frente_aurora", APERTO), (0, 0))
    lado, forca = giro(t)
    luz = f"giro_{lado}" if forca >= 2 else "aurora"
    x, y = c.perto(tela, "susto", 300, luz, dy=-1 if c.passo(t, 2.4) % 2 else 0)
    c.pisca(tela, (x, y + 4 * ZP), "susto", luz, t + 1.4, 1.9)


@lru_cache(maxsize=24)
def _vaso(gen: str, fase: str, luz: str) -> pygame.Surface:
    """Um vaso do quarto dele, com a planta que estiver lá."""
    s = pygame.Surface((64, 134), pygame.SRCALPHA)
    s.blit(pygame.image.load(str(PNG / "world" / "vaso.png")).convert_alpha(), (0, 82))
    if fase:
        achou = next((p for p in (PNG / "plants" / f"{g}_{fase}.png" for g in (gen, GENETICS.get(gen, {}).get("arte", gen), "default")) if p.exists()), None)
        if achou:
            s.blit(pygame.image.load(str(achou)).convert_alpha(), (0, 0))
    s.fill((*c.LUZ[luz][0], 255), special_flags=pygame.BLEND_RGBA_MULT)
    return pygame.transform.scale_by(s, Z)


LUGARES = (326, 1000, 96, 1230)              # os dois da frente e os dois de trás


def _costas(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("porta_frente_aurora"), (0, 0))
    luz = _viatura(tela, t, NA_PORTA)
    c.sombra(tela, 640, CHAO - 10, 44)
    c.pose(tela, "costas", 640, CHAO, luz, ar=c.passo(t, 1.7) % 2, corte=60)
    for x, (gen, fase) in reversed(list(zip(LUGARES, vasos))):
        y = 696 if x in LUGARES[:2] else 678
        c.sombra(tela, x, y - 6, 42)
        p = _vaso(gen, fase, luz)
        tela.blit(p, p.get_rect(midbottom=(x, y)))


# ---------------------------------------------------------------- a chave
MIOLO, RAIO = (390, 263), 13                   # o miolo da fechadura em porta_chave (640x360)


@lru_cache(maxsize=4)
def _miolo(graus: int) -> pygame.Surface:
    img = pygame.image.load(str(PASTA / "porta_chave_aurora.png")).convert_alpha()
    s = pygame.Surface((RAIO * 2 + 1, RAIO * 2 + 1), pygame.SRCALPHA)
    a = math.radians(graus)
    for y in range(-RAIO, RAIO + 1):
        for x in range(-RAIO, RAIO + 1):
            if x * x + y * y <= RAIO * RAIO:
                s.set_at((x + RAIO, y + RAIO), img.get_at((MIOLO[0] + round(x * math.cos(a) + y * math.sin(a)), MIOLO[1] + round(y * math.cos(a) - x * math.sin(a)))))
    return pygame.transform.scale_by(s, 2)


def _chave(tela, t: float, d: float) -> None:
    tela.blit(c.lugar("porta_chave_aurora"), (0, 0))
    q = t - GIRA
    graus = 0 if q < 0 else 30 if q < 0.12 else 60 if q < 0.24 else 90       # estala de um dente para o outro
    if graus:
        m = _miolo(graus)
        tela.blit(m, m.get_rect(center=(MIOLO[0] * 2, MIOLO[1] * 2)))
    lado, forca = giro(t)
    if forca:
        tela.blit(_luz((((150, 0), (270, 0), (190, 360), (70, 360)),), (VERMELHO, AZUL)[lado], forca), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    if 0.24 <= q < 0.5:
        c.estrela(tela, MIOLO[0] * 2 + 26, MIOLO[1] * 2 - 40, 3 if q < 0.36 else 2, (255, 236, 170), 6)


def _abre(tela, t: float, d: float) -> None:
    if t >= CORTA:
        tela.fill((0, 0, 0))
        return
    tela.blit(c.lugar("porta_frente_aurora" if t < 0.35 else "porta_aberta_aurora"), (0, 0))
    recua = 40 * c.suave(k(t, 0.35, 0.7))
    c.sombra(tela, 330 - round(recua), CHAO - 5, 36)
    _figura(tela, "pose_espia", 330 - recua, CHAO, "aurora" if t < 0.35 else "porta")


DESENHOS = {"dorme": _dorme, "batidas": _batidas, "pes": _pes, "ponta": _ponta, "espia": _espia, "olho": _olho, "fala": _fala,
            "aperto": _aperto, "costas": _costas, "chave": _chave, "abre": _abre}

PREPARO = [(c.lugar, "quarto_aurora", CAMA_PERTO), *((c.iluminado, "pose_dorme", x, Z) for x in ("giro_0", "giro_1")),
           *((c.iluminado, f"pose_{n}", x, ZP) for n in ("acorda", "cotovelo") for x in ("aurora", "giro_0", "giro_1")),
           (c.lugar, "porta_frente_aurora", FRESTA), (c.lugar, "porta_canto_aurora"),
           *((c.iluminado, f"pose_{n}", x, Z) for n in ("ponta_0", "ponta_1", "espia") for x in ("aurora", "giro_0", "giro_1")),
           (c.lugar, "porta_canto_aurora", (352, 34, 288, 162)), (c.iluminado, "pose_espia", "espia_0", ZP), (c.iluminado, "pose_espia", "espia_1", ZP),
           (c.lugar, "olho_corredor"), (_aro,), *((c.iluminado, n, "normal", 7) for n in ("sindico_bate", "sindico_0", "sindico_1", "sindico_2")),
           *((c.iluminado, f"policial_{n}", x, 6) for n, l in (("a0", 0), ("a1", 0), ("b0", 1), ("b1", 1)) for x in ("normal", f"lente_{l}")),
           (c.lugar, "porta_frente_aurora", APERTO), *((c.iluminado, "perto_susto", x, ZP) for x in ("aurora", "giro_0", "giro_1")),
           (c.lugar, "porta_frente_aurora"), *((c.iluminado, "pose_costas", x, Z) for x in ("aurora", "giro_0", "giro_1")),
           (c.lugar, "porta_chave_aurora"), (c.lugar, "porta_aberta_aurora"), (c.iluminado, "pose_espia", "porta", Z)]
SOBE = {"dorme": 0, "ponta": 40, "costas": 48, "abre": 40}


def desenhar(tela: pygame.Surface, nome: str, t: float, d: float) -> None:
    DESENHOS[nome](tela, t, d)
    if nome == "dorme":
        c.escuro(tela, k(t, 0, 1.0))
    elif nome == "ponta":
        c.escuro(tela, k(t, 0, 0.25))
    c.barras(tela, SOBE.get(nome, 0))
