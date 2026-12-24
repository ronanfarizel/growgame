"""Pinta os lugares do fim da demo (game/olho_magico.py) e da Dona Marta curada (game/vassoura.py): o quarto e a porta por dentro na
primeira luz do dia, o corredor visto pelo olho mágico e o corredor com a porta do Ronnie entreaberta.

    python tools/luz_fim.py
"""
from __future__ import annotations

import math

import pygame

from luz_cenas import CENAS, _abre, _poucas, _vezes, ceu, poca

AURORA = [(58, 64, 122), (104, 96, 156), (190, 128, 146), (238, 184, 140)]
FRIO = (158, 164, 212)                         # o quarto antes de o sol entrar
LENTE, ARO = 152, 152                          # o raio do vidro e o do buraco no aro, em 640x360
MEIO, ALCANCE, CURVA = (320, 196), 236, 1.02   # o que a lente mostra de cenas/corredor.png e quanto ela entorta
FRESTA = pygame.Rect(96, 22, 32, 168)          # o vão da porta aberta dentro do recorte de cenas/vassoura_1.png
RECORTE = (50, 84, 134, 206)


def _grava(img, nome: str) -> None:
    pygame.image.save(img, str(CENAS / f"{nome}.png"))
    print(nome)


def olho() -> tuple[pygame.Surface, pygame.Surface]:
    """O corredor entortado pela lente e, por cima dele, a madeira com o aro (transparente no meio)."""
    corredor = _abre("corredor")
    dentro = pygame.Surface((640, 360))
    aro = pygame.transform.scale(pygame.image.load(str(CENAS / "fim_demo.png")).convert_alpha(), (640, 360))
    for y in range(360):
        for x in range(640):
            dx, dy = x - 320, y - 180
            r = math.hypot(dx, dy)
            if r > ARO:
                continue
            aro.set_at((x, y), (0, 0, 0, 0))
            q = min(1.0, r / LENTE)
            de = ALCANCE * math.tan(q * CURVA) / math.tan(CURVA)
            sx = MEIO[0] + (dx / r * de if r else 0)
            sy = MEIO[1] + (dy / r * de if r else 0)
            sy = 718 - sy if sy > 359 else max(0, sy)
            cor = corredor.get_at((max(0, min(639, int(sx))), max(0, min(359, int(sy)))))
            sombra = 1.0 if r < LENTE - 22 else 0.72 if r < LENTE - 9 else 0.44
            dentro.set_at((x, y), tuple(round(v * sombra) for v in cor[:3]))
    return dentro, aro


def fresta() -> pygame.Surface:
    """O corredor com a porta da esquerda aberta, sem ninguém no vão: quem espia agora é o boneco do jogo."""
    img = _abre("corredor")
    porta = _abre("vassoura_1").subsurface((40, 80, 150, 210)).copy()
    porta.blit(porta.subsurface((87, 74, 10, 34)).copy(), (87, 108))       # a mão que segurava a porta
    porta.fill((44, 46, 50), FRESTA)
    porta.fill((58, 60, 62), (FRESTA.right - 4, FRESTA.y, 4, FRESTA.h))
    img.blit(porta, RECORTE[:2], (RECORTE[0] - 40, RECORTE[1] - 80, RECORTE[2], RECORTE[3]))
    return img


def main() -> None:
    pygame.init()
    pygame.display.set_mode((8, 8))
    dia = _abre("cama_dia")
    aurora = _vezes(dia, FRIO)
    ceu(aurora, dia, AURORA, casas=(40, 34, 70))
    _grava(_poucas(pygame.transform.flip(aurora, True, False)), "quarto_aurora")
    for nome in ("canto", "frente", "chave"):
        _grava(_poucas(_vezes(_abre(f"porta_{nome}"), FRIO)), f"porta_{nome}_aurora")
    aberta = _abre("porta_aberta")
    clara = poca(_vezes(aberta, FRIO), _vezes(aberta, (255, 246, 226)), (402, 220), 250, 6)
    for y in range(360):                           # a luz que entra não esfria com o quarto
        for x in range(360, 480):
            cor = aberta.get_at((x, y))
            if cor.r > 236 and cor.g > 222:
                clara.set_at((x, y), cor)
    _grava(_poucas(clara), "porta_aberta_aurora")
    dentro, aro = olho()
    _grava(_poucas(dentro), "olho_corredor")
    _grava(aro, "olho_aro")
    _grava(_poucas(fresta()), "corredor_fresta")


if __name__ == "__main__":
    main()
