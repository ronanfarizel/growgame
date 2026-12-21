"""tools/grade_pixel.py: o tabuleiro vai e volta sem perder pixel, mesmo com ruído e ampliado torto."""
import random
import sys
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import grade_pixel as gp  # noqa: E402


def _sprite():
    s = pygame.Surface((12, 16), pygame.SRCALPHA)
    pygame.draw.rect(s, (40, 20, 10), (2, 1, 8, 6))            # cabelo
    pygame.draw.rect(s, (248, 184, 144), (3, 4, 6, 5))         # rosto
    pygame.draw.rect(s, (32, 32, 32), (1, 9, 10, 7))           # regata
    return s


def test_tabuleiro_vai_e_volta():
    gp._init()
    spr = _sprite()
    tab = gp.tabuleiro(12, 16)
    casa_w = tab.get_width() / 14
    # o "Gemini" desenha nas casinhas da moldura, com ruído de JPEG e o tamanho final um pouco diferente
    for y in range(16):
        for x in range(12):
            c = spr.get_at((x, y))
            if c.a:
                tab.fill(c[:3], (round((x + 1) * casa_w), round((y + 1) * casa_w), round(casa_w), round(casa_w)))
    rnd = random.Random(1)
    for _ in range(4000):
        p = (rnd.randrange(tab.get_width()), rnd.randrange(tab.get_height()))
        c = tab.get_at(p)
        tab.set_at(p, [max(0, min(255, v + rnd.randint(-40, 40))) for v in c[:3]])
    torta = pygame.transform.smoothscale(tab, (round(tab.get_width() * 0.93), round(tab.get_height() * 0.93)))
    out = gp.ler(torta, 12, 16, gp.area_da_moldura(torta, 12, 16, 14, 18))
    for y in range(16):
        for x in range(12):
            a, b = spr.get_at((x, y)), out.get_at((x, y))
            assert (a.a > 0) == (b.a > 0), (x, y)
            if a.a:
                assert max(abs(a[k] - b[k]) for k in range(3)) <= 6, (x, y, a, b)


def test_cena_sai_em_1280x720_com_pixel_2x2():
    gp._init()
    img = pygame.Surface((2688, 1600))
    img.fill((90, 60, 30))
    out = gp.cena(img)
    assert out.get_size() == (1280, 720)
    assert out.get_at((0, 0)) == out.get_at((1, 1))
