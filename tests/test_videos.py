"""Os vídeos do TuboVídeos com quadros desenhados: a ordem, o piscar e o tremor da queda."""
import pygame

from game import videos


def _foto(vid, t, treme=True):
    s = pygame.Surface((338, 182))
    videos.tocar(s, pygame.Rect(4, 4, 330, 152), vid, t, treme)
    return pygame.image.tobytes(s, "RGB")


def test_quatro_quadros_na_ordem():
    pygame.display.init()
    pygame.display.set_mode((8, 8))
    for vid, (a, b, c) in videos.TROCA.items():
        assert len(videos._carrega(vid)) >= 4
        fotos = [_foto(vid, t) for t in (0.0, a + 0.01, b + 0.01, c + 0.5)]
        assert len(set(fotos)) == 4 and _foto(vid, a - 0.01) == fotos[0] and _foto(vid, 5.9) == fotos[3]
        assert c < videos.POR_ID[vid].segundos
    assert _foto("gato", 4.05) != _foto("gato", 4.5)                     # piscou
    parado = _foto("gato", 3.5)
    assert _foto("gato", 2.51) != parado and _foto("gato", 2.51, treme=False) == parado      # movimento reduzido não treme
