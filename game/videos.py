"""TuboVídeos: o que o Ronnie assiste no PC. No dia 0 ele só quer se distrair e tropeça na ideia de plantar.

Primeiro uma lista de bobagens; depois da primeira, o site recomenda "Da semente à colheita". Visto até o fim, vem a
ideia (roteiro, cena "ideia"). Os desenhos daqui são provisórios, feitos por código em blocos de pixel.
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
    if not qs:
        desenhar(s, tela, vid, t)
        return
    a, b = PISCA.get(vid, (9, 0))
    img = qs[4] if a <= t < b else qs[sum(t >= x for x in TROCA[vid])]
    dy = 2 * (1 - 2 * (int(t * 30) % 2)) if treme and 0 <= t - BAQUE.get(vid, 99) < 0.14 else 0
    s.fill(C("#08080a"), tela)
    velho = s.get_clip()
    s.set_clip(tela.clip(velho))
    sobra = img.get_height() - tela.h
    s.blit(img, (tela.centerx - img.get_width() // 2, tela.y - round(sobra * 0.65) + dy))    # corta mais o alto que o chão
    s.set_clip(velho)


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
