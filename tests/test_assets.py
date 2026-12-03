import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game import assets  # noqa: E402

RED = pygame.Color(255, 0, 0, 255)


def _png(path, size, color=RED):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill(color)
    pygame.image.save(s, str(path))


def test_sem_arte_propria_usa_a_gerada(tmp_path, monkeypatch):
    pygame.init()
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    a = s.plant("rapida", "floracao", 0)
    b = s.plant("rapida", "floracao", 1)
    assert a.get_size() == (32, 48) and b.get_size() == (32, 48)
    assert pygame.image.tobytes(a, "RGBA") != pygame.image.tobytes(b, "RGBA")   # balança
    assert len(s.player) == 16 and s.player[("o", 2)].get_size() == (32, 48)


def test_png_tem_prioridade(tmp_path, monkeypatch, capsys):
    pygame.init()
    (tmp_path / "plants").mkdir()
    (tmp_path / "player").mkdir()
    _png(tmp_path / "plants" / "default_muda.png", (32, 48))
    _png(tmp_path / "plants" / "lenta_pronta.png", (20, 30))
    _png(tmp_path / "player" / "l_0.png", (32, 48))
    _png(tmp_path / "player" / "l_1.png", (32, 48), (0, 0, 255, 255))
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    assert s.plant("rapida", "muda", 3, "sede").get_at((5, 5)) == RED
    assert s.plant("lenta", "pronta").get_size() == (20, 30)
    assert "esperado (32, 48)" in capsys.readouterr().out
    assert s.player[("l", 2)].get_at((0, 0)) == RED            # quadro 2 repete o 0
    assert s.player[("l", 3)].get_at((0, 0)).b == 255          # quadro 3 repete o 1
    assert s.player[("o", 0)].get_at((0, 0)) == RED            # oeste espelha o leste
    assert s.player[("s", 0)].get_size() == (32, 48)           # o resto continua gerado


def test_folha_unica_do_personagem(tmp_path, monkeypatch):
    pygame.init()
    sheet = pygame.Surface((128, 96), pygame.SRCALPHA)
    sheet.fill((0, 255, 0, 255), (32, 48, 32, 48))     # coluna n, linha (quadro) 1
    pygame.image.save(sheet, str(tmp_path / "player.png"))
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    assert s.player[("n", 1)].get_at((3, 3)).g == 255
    assert s.player[("n", 3)].get_at((3, 3)).g == 255          # quadro 3 repete o 1
