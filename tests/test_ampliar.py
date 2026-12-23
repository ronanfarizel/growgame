"""O quadro ampliado para a janela não pode sair borrado (game/video.py)."""
import random

import pygame
import pytest

from game.video import ampliar


@pytest.fixture
def quadro():
    pygame.display.init()
    pygame.display.set_mode((1280, 720))
    r = random.Random(7)
    s = pygame.Surface((64, 36), 0, 32)
    for x in range(64):
        for y in range(36):
            s.set_at((x, y), r.choice(((20, 20, 20), (240, 200, 90), (180, 60, 50))))
    return pygame.transform.scale(s, (128, 72)), s                 # blocos de 2x2, como os textos e as cenas


@pytest.mark.parametrize("vezes", (1.5, 2, 3))
def test_bloco_de_dois_vira_bloco_inteiro_sem_cor_nova(quadro, vezes):
    img, base = quadro
    destino = pygame.Surface((int(128 * vezes), int(72 * vezes)), 0, 32)
    ampliar(img, destino)
    certo = pygame.transform.scale(base, destino.get_size())
    pior = max(abs(a - b) for a, b in zip(pygame.image.tobytes(destino, "RGB"), pygame.image.tobytes(certo, "RGB")))
    assert pior <= 6                                                # só arredondamento


def test_full_hd_em_faixas_sai_igual_a_ampliacao_inteira(quadro):
    """1920x1080 é reduzido em 4 faixas ao mesmo tempo: não pode aparecer emenda."""
    img = pygame.transform.scale(quadro[1], (1280, 720))
    destino = pygame.Surface((1920, 1080), 0, 32)
    ampliar(img, destino)
    certo = pygame.transform.scale(quadro[1], (1920, 1080))
    pior = max(abs(a - b) for a, b in zip(pygame.image.tobytes(destino, "RGB"), pygame.image.tobytes(certo, "RGB")))
    assert pior <= 12                                              # o smoothscale arredonda até 12 na borda do bloco, com ou sem faixas
