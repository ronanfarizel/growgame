"""O Ronnie levando os três gatos da Dona Marta: o Mingau no colo, a Farofa na cabeça, o Fiapo nas costas (Ronan, 22/12).

É montado em cima do boneco do jogo, quadro a quadro: o corpo de cima fica no quadro em que o braço vem à frente (é ele
que segura o Mingau) e as pernas seguem andando. Assim é sempre o mesmo Ronnie, com a arte que ele tiver.
"""
from __future__ import annotations

import math

import pygame

CINTURA = 60                         # y do boneco de 64x96 em que o tronco vira perna
LARG, ALT, X0, Y0 = 112, 128, 24, 32       # a tela da montagem e onde o boneco entra nela


def _pele(c) -> bool:
    """Pele ou o contorno avermelhado dela (a calça e a regata são cinza)."""
    return c.a > 127 and c.r > c.g + 28 and c.r > 60


def _recorta(quadro: pygame.Surface, fica) -> pygame.Surface:
    s = quadro.copy()
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            if not fica(x, y, s.get_at((x, y))):
                s.set_at((x, y), (0, 0, 0, 0))
    return s


class Colo:
    def __init__(self, sprites, gatos_img: dict) -> None:
        q = sprites.player[("l", 1)]
        ombro = q.get_width() // 2 - 9                                     # x do ombro: o que é pele antes dele é o braço de trás
        self.corpo = _recorta(q, lambda x, y, c: y < CINTURA and not (y > 36 and x < ombro and _pele(c)))
        self.braco = _recorta(q, lambda x, y, c: 37 < y < CINTURA + 9 and x >= ombro and _pele(c) and not (y < 42 and x > ombro + 13))
        pernas = lambda f: _recorta(f, lambda x, y, c: y >= CINTURA and not _pele(c))
        self.anda, self.parado = [pernas(sprites.player[("l", k)]) for k in range(4)], pernas(sprites.idle("l", 0))
        vira = lambda g: pygame.transform.flip(gatos_img[g], True, False)
        self.mingau, self.fiapo, self.farofa = vira("mingau"), vira("fiapo"), gatos_img["farofa"]

    def quadro(self, lado: str, passo: float, t: float, fiapo: bool = True) -> pygame.Surface:
        """O boneco montado, olhando para o lado ("l" ou "o"). passo > 0: andando. Cada gato balança no seu tempo."""
        s = pygame.Surface((LARG, ALT), pygame.SRCALPHA)
        balanca = lambda fase, a: round(math.sin(passo * 12 + fase) * a) if passo else round(math.sin(t * 2 + fase) * 0.6)
        b = balanca(0, 1)
        if fiapo:
            s.blit(self.fiapo, (X0 - 8, Y0 + 15 + balanca(1.6, 1.4)))
        s.blit(self.anda[int(passo * 8) % 4] if passo else self.parado, (X0, Y0))
        s.blit(self.corpo, (X0, Y0 + b))
        s.blit(self.mingau, (X0 + 23, Y0 + 33 + balanca(0.8, 1.4)))
        s.blit(self.braco, (X0, Y0 + b))
        g = self.farofa
        s.blit(g, (X0 + 31 - g.get_width() // 2 + balanca(2.4, 1), Y0 + 15 - g.get_height() + b + balanca(2.2, 1)))
        return s if lado == "l" else pygame.transform.flip(s, True, False)
