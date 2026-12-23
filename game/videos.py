"""TuboVídeos: o que o Ronnie assiste no PC. No dia 0 ele só quer se distrair e tropeça na ideia de plantar.

Primeiro uma lista de bobagens; depois da primeira, o site recomenda "Da semente à colheita". Visto até o fim, vem a
ideia (roteiro, cena "ideia"). Gato e piscina são quadros pintados; o de cultivo é a planta da lupa num cenário pintado;
na chuva, a miniatura ganha chuva nos vidros. Sem a arte, valem os desenhos de blocos do fim do arquivo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game.config import ASSETS

C = pygame.Color
CULTIVO = "cultivo"


@dataclass(frozen=True)
class Video:
    id: str
    titulo: str
    canal: str
    pensa: str = ""               # o que o Ronnie acha, na metade final
    segundos: float = 6.0


BOBAGENS = [
    Video("gato", "Gato x sofá: quem ganha?", "Canal do Bigode · 2 mi de visualizações", "O gato perdeu. E saiu como se nada tivesse acontecido."),
    Video("piscina", "Cavei uma piscina com um graveto", "Mato e Barro · 9 mi de visualizações", "E eu não monto nem uma gaveta."),
    Video("chuva", "10 horas de chuva na janela", "Sons pra Dormir · 40 mi de visualizações", "Quase dormi. Tem gente ganhando dinheiro com isso."),
]
RECOMENDADO = Video(CULTIVO, "Da semente à colheita, em casa", "Vaso na Janela · recomendado pra você")
POR_ID = {v.id: v for v in [*BOBAGENS, RECOMENDADO]}

FALAS_IDEIA = ["Uau. Peraí... é só isso? Um vaso, terra e uma janela?",
               "E eu acabei de pagar $ 70 num tijolo seco, cheio de semente.",
               "Dá pra fumar coisa boa... e ainda tirar uma grana com o que sobrar."]


def vistos(world) -> list[str]:
    return world.stats.get("videos_vistos", [])


def viu(world, vid: str) -> None:
    lista = world.stats.setdefault("videos_vistos", [])
    if vid not in lista:
        lista.append(vid)


def lista(world) -> list[Video]:
    """O recomendado entra no topo depois da primeira bobagem (ou se a história já passou daqui)."""
    from game import roteiro
    return ([RECOMENDADO] if vistos(world) or roteiro.has(world, "videos") else []) + BOBAGENS


# ---------------------------------------------------------------- os quadros desenhados
TROCA = {"gato": (1.6, 1.95, 2.5), "piscina": (1.3, 2.8, 4.4)}      # quando entram os quadros 1, 2 e 3
BAQUE = {"gato": 2.5}                                              # o "tum" da queda
PIADA = {"piscina": 4.4}                                          # o que ele acha só entra com a piscina pronta
PISCA = {"gato": (4.0, 4.14)}                                      # no quadro 3 ele pisca, uma vez só
OLHOS = pygame.Rect(200, 78, 32, 16)                               # onde estão os olhos no gato_3
_quadros: dict = {}


def _carrega(vid: str) -> list[pygame.Surface]:
    if vid not in _quadros:
        arqs = [ASSETS / "png" / "videos" / f"{vid}_{n}.png" for n in range(4)]
        qs = [pygame.image.load(str(p)).convert(24) for p in arqs] if vid in TROCA and all(p.exists() for p in arqs) else []
        if qs and vid in PISCA:
            fecha = qs[3].copy()
            for y in range(OLHOS.top, OLHOS.bottom):
                for x in range(OLHOS.left, OLHOS.right):
                    c = fecha.get_at((x, y))
                    if c.r > 100 and c.g > 95:
                        fecha.set_at((x, y), C("#2b2a2e"))
            qs.append(fecha)
        _quadros[vid] = qs
    return _quadros[vid]


def tocar(s, tela: pygame.Rect, vid: str, t: float, treme: bool = True) -> None:
    """O vídeo no instante t, com faixa preta dos lados. Sem os quadros de assets/png/videos, o desenho por código."""
    qs = _carrega(vid)
    img = chuva(t, treme) if vid == "chuva" else None
    if not qs and img is None:
        desenhar(s, tela, vid, t)
        return
    a, b = PISCA.get(vid, (9, 0))
    if qs:
        img = qs[4] if a <= t < b else qs[sum(t >= x for x in TROCA[vid])]
    dy = 2 * (1 - 2 * (int(t * 30) % 2)) if treme and 0 <= t - BAQUE.get(vid, 99) < 0.14 else 0
    na_tela(s, tela, img, dy)


def na_tela(s, tela: pygame.Rect, img: pygame.Surface, dy: int = 0) -> None:
    s.fill(C("#08080a"), tela)
    velho = s.get_clip()
    s.set_clip(tela.clip(velho))
    sobra = img.get_height() - tela.h
    s.blit(img, (tela.centerx - img.get_width() // 2, tela.y - round(sobra * 0.65) + dy))    # corta mais o alto que o chão
    s.set_clip(velho)


# ---------------------------------------------------------------- a chuva na janela
VIDROS = [((39, 0), (55, 0), (55, 14), (39, 16)), ((62, 0), (78, 0), (78, 12), (62, 14)), ((82, 0), (101, 0), (101, 10), (82, 11)),
          ((106, 0), (127, 0), (127, 7), (106, 9)), ((39, 21), (54, 20), (54, 39), (39, 40)),
          ((39, 44), (54, 44), (54, 61), (47, 60), (47, 57), (39, 57)),
          ((62, 19), (127, 13), (127, 69), (104, 67), (102, 65), (91, 65), (62, 62))]       # em px da miniatura (160x90)


def chuva(t: float, movimento: bool = True) -> pygame.Surface | None:
    """A miniatura em dobro, com a chuva caindo só dentro dos vidros e o vapor saindo da caneca."""
    if "janela" not in _quadros:
        p = ASSETS / "png" / "videos" / "chuva.png"
        fundo = pygame.transform.scale_by(pygame.image.load(str(p)).convert(24), 2) if p.exists() else None
        mascara = pygame.Surface((320, 180), pygame.SRCALPHA)
        for v in VIDROS:
            pygame.draw.polygon(mascara, (255, 255, 255, 255), [(x * 2, y * 2) for x, y in v])
        _quadros["janela"] = (fundo, mascara)
    fundo, mascara = _quadros["janela"]
    if fundo is None:
        return None
    t = t if movimento else t * 0.4
    img, gotas = fundo.copy(), pygame.Surface((320, 180), pygame.SRCALPHA)
    for i in range(28):
        perto = i % 3 == 0
        y = (i * 47 + t * (230 if perto else 170)) % 170 - 20
        x = 78 + (i * 61) % 182 - y * 0.12
        pygame.draw.line(gotas, (222, 234, 244, 190) if perto else (190, 208, 222, 130), (x, y), (x - 1, y + (13 if perto else 8)))
    gotas.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    img.blit(gotas, (0, 0))
    vapor = pygame.Surface((320, 180), pygame.SRCALPHA)
    for i in range(5):
        k = (t * 0.35 + i / 5) % 1
        x, y = 191 + 3 * math.sin(k * 7 + i), 130 - 26 * k
        vapor.fill((236, 238, 240, int(120 * math.sin(math.pi * k))), (round(x), round(y), 3, 4))
    img.blit(vapor, (0, 0))
    return img


# ---------------------------------------------------------------- da semente à colheita
PLANTA, PLANTA_XY = (92, 138), (118, 22)                 # a planta da lupa em 0,36: o vaso fica no mesmo lugar nas 5 partes
TERRA_Y = 129                                            # onde a semente some e a água bate
CRESCE_S, CAI_S, PRONTA_S, CORTA_S, SACO_S = 0.5, 1.2, 1.2, 0.8, 1.4


def _pixel(img: pygame.Surface, size) -> pygame.Surface:
    """Reduz sem deixar borda meio transparente."""
    out = pygame.transform.smoothscale(img, size)
    for y in range(size[1]):
        for x in range(size[0]):
            c = out.get_at((x, y))
            if 0 < c.a < 255:
                out.set_at((x, y), (c.r, c.g, c.b, 255 if c.a >= 120 else 0))
    return out


def _so_o_vaso(muda: pygame.Surface) -> pygame.Surface:
    """O vaso sem a muda: tira as folhas e completa a boca com o barro e a terra do lado."""
    s = muda.copy()
    s.fill((0, 0, 0, 0), (0, 0, s.get_width(), 279))
    for y in range(279, 304):
        for x in range(122, 134):                          # só o talo: 12 px ao lado a borda ainda está na mesma altura
            s.set_at((x, y), muda.get_at((x + (12 if x >= 128 else -12), y)))
    return s


def _cultivo_arte() -> dict | None:
    if CULTIVO not in _quadros:
        png = ASSETS / "png"
        arqs = {"fundo": "videos/cultivo_fundo", "muda": "inspecao/default_muda", "vega": "inspecao/default_vegetativo",
                "flor": "inspecao/default_floracao", "pronta": "inspecao/default_pronta", "tesoura": "hud/tesoura",
                "saco": "embalar/saco_fechado", "bud": "embalar/bud"}
        _quadros[CULTIVO] = None
        if all((png / f"{p}.png").exists() for p in arqs.values()):
            a = {k: pygame.image.load(str(png / f"{p}.png")).convert_alpha() for k, p in arqs.items()}
            a["vaso"] = _pixel(_so_o_vaso(a["muda"]), PLANTA)
            for k in ("muda", "vega", "flor", "pronta"):
                a[k] = _pixel(a[k], PLANTA)
            a["saco"], a["bud"] = _pixel(a["saco"], (34, 41)), _pixel(a["bud"], (14, 12))
            for y in range(41):                                # restos do fundo magenta na borda do plástico
                for x in range(34):
                    c = a["saco"].get_at((x, y))
                    if c.a and x in (*range(3), *range(31, 34)) and min(c.r, c.b) > c.g + 30:
                        a["saco"].set_at((x, y), C("#8a92ac"))
            sombra = pygame.Surface((62, 11), pygame.SRCALPHA)
            pygame.draw.ellipse(sombra, (92, 54, 28, 150), sombra.get_rect())
            a["fundo"].blit(sombra, (164 - 31, 153))
            _quadros[CULTIVO] = a
    return _quadros[CULTIVO]


def cultivo(parte: str, t: float, movimento: bool = True) -> pygame.Surface | None:
    """Um quadro de 320x180 da parte (semente, muda, vega, flor, colher) no segundo t. None: falta arte."""
    a = _cultivo_arte()
    if a is None:
        return None
    s = a["fundo"].copy()
    (px, py), (w, h) = PLANTA_XY, PLANTA
    if parte == "semente":
        s.blit(a["vaso"], (px, py))
        if t < CAI_S:
            k = t / CAI_S if movimento else 0.6
            y = round(62 + (TERRA_Y - 62) * k * k)
            s.fill(C("#4a3018"), (162, y + 1, 5, 2)); s.fill(C("#4a3018"), (163, y, 3, 4))
            s.fill(C("#9a7444"), (163, y + 1, 3, 2)); s.fill(C("#c8a068"), (163, y + 1, 1, 1))
    elif parte == "muda":
        k = min(1.0, t / CRESCE_S) if movimento else 1.0
        s.blit(a["vaso"], (px, py))
        pe = 106                                          # a linha da terra dentro do sprite
        alto = max(1, round(pe * k))
        if k < 1:                                          # brota da terra para cima
            broto = a["muda"].subsurface((0, 0, w, 100))
            s.blit(pygame.transform.scale(broto, (max(1, round(w * k)), max(1, round(100 * k)))),
                   (px + round(w * (1 - k) / 2), py + pe - alto))
        else:
            s.blit(a["muda"], (px, py))
    elif parte == "vega":
        for y in range(h):                                # o pé fica parado; a ponta vai e volta 1 px
            dx = round(math.sin(t * 2.6) * (1 - y / 98)) if movimento and y < 98 else 0
            s.blit(a["vega"], (px + dx, py + y), (0, y, w, 1))
        if 0.6 <= t < 2.2:
            for i in range(7):
                y = 30 + ((t - 0.6) * 150 + i * 37) % 130
                if y < TERRA_Y and y - 30 < (t - 0.6) * 150 and t < 2.0:
                    s.fill(C("#5aa8d8"), (151 + i * 4, round(y), 2, 4)); s.fill(C("#d8f0fa"), (151 + i * 4, round(y), 1, 2))
            for i in range(3):
                if t > 1.2 and int(t * 12 + i) % 3 == 0:
                    s.fill(C("#a8d8f0"), (153 + i * 9, TERRA_Y - 3, 2, 1))
    elif parte == "flor":
        s.blit(a["pronta" if t >= PRONTA_S else "flor"], (px, py))
        for i, (x, y) in enumerate(((162, 34), (187, 80), (143, 88))):          # os tricomas brilham
            if t >= PRONTA_S and (not movimento or (t * 1.6 + i / 3) % 1 < 0.35):
                s.fill(C("#fff6d0"), (x - 2, y, 5, 1)); s.fill(C("#fff6d0"), (x, y - 2, 1, 5)); s.fill(C("#ffffff"), (x, y, 1, 1))
    else:
        s.blit(a["pronta"], (px, py))
        vem = 1 - min(1.0, t / 0.6) if movimento else 0.0
        vai = max(0.0, t - CORTA_S - 0.2) * 120 if movimento else 0.0
        corte = 2 if CORTA_S <= t < CORTA_S + 0.12 else 0
        if vai < 170 and (movimento or t < SACO_S):
            s.blit(a["tesoura"], (117 + corte - round(60 * vem * vem) - round(vai), 78 - corte + round(20 * vem)))
        if CORTA_S <= t < SACO_S:
            q = (t - CORTA_S) / (SACO_S - CORTA_S) if movimento else 1.0
            s.blit(a["bud"], (138, round(76 + 74 * min(1.0, q * 1.3) ** 2)))
        elif t >= SACO_S:
            q = min(1.0, (t - SACO_S) / 0.2) if movimento else 1.0
            sombra = pygame.Surface((38, 7), pygame.SRCALPHA)
            pygame.draw.ellipse(sombra, (92, 54, 28, round(150 * q)), sombra.get_rect())
            s.blit(sombra, (212, 158))
            s.blit(a["saco"], (214, round(94 + 28 * q * q)))
    if movimento and t < 0.05 and parte != "semente":        # a emenda de vídeo caseiro: um quadro claro
        s.fill((70, 66, 56), special_flags=pygame.BLEND_RGB_ADD)
    return s


# ---------------------------------------------------------------- desenho provisório
def _bloco(s, r, cor, x, y, w, h) -> None:
    """Retângulo numa grade de 80 x 45 dentro de r."""
    kx, ky = r.w / 80, r.h / 45
    x0, y0 = round(r.x + x * kx), round(r.y + y * ky)
    s.fill(C(cor), (x0, y0, max(1, round(r.x + (x + w) * kx) - x0), max(1, round(r.y + (y + h) * ky) - y0)))


def desenhar(s, r: pygame.Rect, vid: str, t: float) -> None:
    """Um quadro do vídeo (ou a miniatura) dentro de r; t em segundos."""
    velho = s.get_clip()
    s.set_clip(r.clip(velho))
    b = lambda *a: _bloco(s, r, *a)                      # noqa: E731
    if vid == "gato":
        b("#c9a877", 0, 0, 80, 34); b("#7a5236", 0, 34, 80, 11)                    # parede e chão
        b("#4a6a8c", 6, 18, 40, 18); b("#5f83a8", 6, 14, 40, 6); b("#3a5470", 42, 16, 6, 20)
        k = min(1.0, max(0.0, (t - 1.6) / 0.5))                                    # anda até a beirada, pula e cai
        x = 14 + 18 * min(1.0, t / 1.6) + 22 * k
        y = 8 - 8 * math.sin(math.pi * k) + 21 * k * k
        rabo = 2 * math.sin(t * 9)
        if t > 2.6:                                                                # sentado, fingindo que nada aconteceu
            b("#2a2622", x, y - 1, 7, 7); b("#2a2622", x + 1, y - 6, 6, 5)
            b("#2a2622", x + 1, y - 8, 2, 2); b("#2a2622", x + 5, y - 8, 2, 2); b("#e8d060", x + 2, y - 4, 1, 1)
            b("#e8d060", x + 5, y - 4, 1, 1); b("#2a2622", x - 4, y + 4 + rabo / 3, 5, 1.6)
        else:
            b("#2a2622", x, y, 11, 5); b("#2a2622", x + 9, y - 3, 6, 5); b("#2a2622", x + 9, y - 5, 2, 2)
            b("#2a2622", x + 13, y - 5, 2, 2); b("#e8d060", x + 13, y - 1, 1, 1)
            b("#2a2622", x - 4, y - 2 + rabo / 2, 5, 1.6); b("#2a2622", x + 1, y + 5, 2, 2); b("#2a2622", x + 8, y + 5, 2, 2)
    elif vid == "piscina":
        b("#8cc4dc", 0, 0, 80, 16); b("#3f7a3a", 0, 10, 80, 8); b("#a8743f", 0, 18, 80, 27)
        fundo = min(14.0, 3 + t * 2.6)
        b("#7a5028", 34, 22, 38, fundo + 2); b("#5c3a1c", 36, 23, 34, fundo)
        if t > 3.6:                                                                # do nada, pronta e cheia
            b("#3fa8c8", 36, 25, 34, 12)
            for i in range(4):
                b("#9fe0ee", 38 + (i * 9 + t * 6) % 28, 27 + i * 2.4, 5, 0.9)
        bate = 3 if t <= 3.6 and int(t * 5) % 2 else 0
        b("#8a5a3a", 20, 20 + bate / 2, 7, 11); b("#a06c48", 21, 14 + bate / 2, 5, 6); b("#2a1c14", 21, 13 + bate / 2, 5, 2)
        b("#7a4a26", 20, 31, 3, 6); b("#7a4a26", 24, 31, 3, 6); b("#4a7a30", 19, 27 + bate / 2, 9, 4)
        b("#4e3018", 27, 21 + bate, 10, 1.6)
    elif vid == CULTIVO:                                                           # só a miniatura
        b("#9fc8d8", 0, 0, 80, 34); b("#c8e0e4", 48, 4, 24, 26); b("#6a4428", 0, 34, 80, 11)
        b("#b5562c", 28, 30, 24, 4); b("#9c4622", 30, 34, 20, 9)
        b("#2e7a26", 39, 12, 2, 18)
        for x, y, w in ((26, 22, 13), (41, 22, 13), (28, 15, 11), (41, 15, 11), (33, 8, 6), (41, 8, 6)):
            b("#4caf3c", x, y, w, 3); b("#3c9a30", x + 2, y + 3, w - 4, 1.5)
        b("#5cc44a", 37, 4, 6, 9)
    else:                                                                          # chuva
        b("#4a5a6a", 0, 0, 80, 45); b("#5c6e80", 0, 0, 80, 14)
        for i, h in enumerate((14, 20, 11, 17, 23, 13)):
            b("#38454f", 6 + i * 12, 40 - h, 9, h)
        for i in range(34):
            x, y = (i * 37) % 79, (i * 23 + t * 48) % 50 - 5
            b("#9db4c6", x, y, 0.7, 4)
        b("#6a4428", 0, 0, 80, 3); b("#6a4428", 0, 40, 80, 5); b("#6a4428", 0, 0, 3, 45); b("#6a4428", 77, 0, 3, 45)
        b("#6a4428", 39, 0, 2, 45)
    s.set_clip(velho)
