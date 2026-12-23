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


def test_cultivo_o_vaso_nunca_sai_do_lugar():
    from game.pc import VIDEO, VIDEO_SECONDS
    pygame.display.set_mode((8, 8))
    vasos = set()
    for parte, _ in VIDEO:
        fotos = [videos.cultivo(parte, t) for t in (0.3, VIDEO_SECONDS - 0.05)]
        assert pygame.image.tobytes(fotos[0], "RGB") != pygame.image.tobytes(fotos[1], "RGB"), parte      # acontece algo
        vasos |= {pygame.image.tobytes(f.subsurface((146, 142, 36, 6)), "RGB") for f in fotos[1:]}
        parado = [pygame.image.tobytes(videos.cultivo(parte, t, False), "RGB") for t in (0.1, 0.3)]
        assert parado[0] == parado[1], parte                             # movimento reduzido: nada balança nem pisca
    assert len(vasos) <= 3                                               # o barro muda um pouco entre as pinturas, o lugar não


def test_chuva_so_nos_vidros():
    pygame.display.set_mode((8, 8))
    a, b = videos.chuva(1.0), videos.chuva(1.4)
    parede = [(20, 60), (60, 40), (120, 60), (300, 40), (200, 158), (118, 5)]
    assert all(a.get_at(p) == b.get_at(p) for p in parede)
    assert pygame.image.tobytes(a, "RGB") != pygame.image.tobytes(b, "RGB")
