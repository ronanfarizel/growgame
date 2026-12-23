import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game import assets, hudart, procedural  # noqa: E402


def _bytes(s):
    return pygame.image.tobytes(s, "RGBA")


def test_cenario_sem_png_usa_codigo(tmp_path, monkeypatch):
    pygame.init()
    monkeypatch.setattr(procedural, "WORLD_PNG", tmp_path)
    assert procedural.pot().get_size() == (64, 44)
    for art in (procedural.bed(), procedural.desk(True), procedural.chair()):
        img, (ox, oy) = art
        assert 0 < ox < img.get_width() and 0 < oy < img.get_height()
    assert procedural.switch(True).get_size() == (40, 80)
    assert procedural.lamp(2, True).get_size() == (64, 24)
    bg, origin = procedural.room_background()
    assert bg.get_width() > 600 and origin[1] > 0


def test_cenario_com_png_usa_a_arte():
    pygame.init()
    png = procedural.world_png("vaso")
    assert png is not None and _bytes(procedural.pot()) == _bytes(png)
    assert _bytes(procedural.switch(True)) == _bytes(procedural.world_png("timer_12"))
    bg_png, o1 = procedural.room_background()
    bg_code, o2 = procedural._room_code()
    g = procedural.GROSSA                        # a arte tem a grossura das paredes em volta; o piso cai no mesmo lugar
    assert o1 == (o2[0] + g, o2[1] + g)
    assert bg_png.get_size() == (bg_code.get_width() + 2 * g, bg_code.get_height() + g)


def test_png_de_tamanho_errado_encaixa(tmp_path, monkeypatch):
    pygame.init()
    s = pygame.Surface((10, 10), pygame.SRCALPHA)
    s.fill((255, 0, 0, 255))
    pygame.image.save(s, str(tmp_path / "vaso.png"))
    monkeypatch.setattr(procedural, "WORLD_PNG", tmp_path)
    img = procedural.pot()
    assert img.get_size() == (64, 52) and img.get_at((32, 51)).a == 255


def test_icones_do_hud_png_e_reserva(tmp_path, monkeypatch):
    pygame.init()
    hudart._icon_cache.clear()
    assert hudart.icon("moeda", 2).get_size() >= (18, 18)
    monkeypatch.setattr(hudart, "HUD_PNG", tmp_path)
    hudart._icon_cache.clear()
    assert hudart.icon("moeda", 2).get_size() == (18, 18)       # 9x9 ampliado
    hudart._icon_cache.clear()


def test_oeste_espelha_leste_com_quatro_quadros():
    pygame.init()
    s = assets.Sprites()
    for f in range(4):
        assert _bytes(s.player[("o", f)]) == _bytes(pygame.transform.flip(s.player[("l", f)], True, False))


def test_moveis_png_ancorados_no_losango(tmp_path, monkeypatch):
    pygame.init()
    for name, size in (("quarto_cama", (192, 160)), ("quarto_pc_on", (128, 160))):
        pygame.image.save(pygame.Surface(size, pygame.SRCALPHA), str(tmp_path / f"{name}.png"))
    monkeypatch.setattr(procedural, "WORLD_PNG", tmp_path)
    assert procedural.bed()[1] == (64, 160 - 96)
    assert procedural.desk(True)[1] == (64, 160 - 64)


def test_janela_e_poster_batem_com_a_config():
    """A luz do sol sai do WINDOW_PIECE: a arte da janela tem de estar nesse pedaço."""
    from game.config import POSTER_PIECE, ROOM_COLS, ROOM_ROWS, WINDOW_PIECE
    from game.procedural import WALL_PIECES_L, WALL_PIECES_R
    assert WALL_PIECES_R[WINDOW_PIECE] == "janela" and WALL_PIECES_L[POSTER_PIECE] == "poster"
    assert len(WALL_PIECES_R) == ROOM_COLS and len(WALL_PIECES_L) == ROOM_ROWS
