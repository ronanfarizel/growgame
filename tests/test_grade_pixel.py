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


def test_paleta_reduz_sem_mexer_na_transparencia():
    import random
    gp._init()
    rnd = random.Random(1)
    s = pygame.Surface((40, 30), pygame.SRCALPHA)
    for y in range(30):
        for x in range(40):
            if x < 5:
                continue                      # faixa transparente
            base = (200, 60, 40) if x < 22 else (40, 90, 200)
            s.set_at((x, y), (*[min(255, max(0, c + rnd.randint(-12, 12))) for c in base], 255))
    out = gp.paleta(s, 4)
    cores = {out.get_at((x, y))[:3] for y in range(30) for x in range(5, 40)}
    assert len(cores) <= 4
    assert all(out.get_at((x, y)).a == 0 for y in range(30) for x in range(5))
    assert out.get_at((10, 10))[0] > 150 and out.get_at((30, 10))[2] > 150


def test_sem_franja_tira_magenta_so_da_borda():
    gp._init()
    s = pygame.Surface((10, 10), pygame.SRCALPHA)
    s.fill((60, 120, 60, 255), (2, 2, 6, 6))
    for x in range(2, 8):
        s.set_at((x, 2), (150, 20, 70, 255))      # franja na borda de cima
    s.set_at((5, 5), (150, 20, 70, 255))          # magenta no meio: fica
    out = gp.sem_franja(s)
    assert not any(gp._franja(out.get_at((x, 2))) for x in range(2, 8) if out.get_at((x, 2)).a)
    assert gp._franja(out.get_at((5, 5)))
