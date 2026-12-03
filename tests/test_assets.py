import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game import assets  # noqa: E402


def test_png_do_jogador_e_da_planta_tem_prioridade(tmp_path, monkeypatch, capsys):
    pygame.init()
    (tmp_path / "plants").mkdir()
    (tmp_path / "player").mkdir()
    red = pygame.Surface((16, 24), pygame.SRCALPHA)
    red.fill((255, 0, 0, 255))
    pygame.image.save(red, str(tmp_path / "plants" / "default_muda.png"))
    pygame.image.save(red, str(tmp_path / "player" / "l_0.png"))
    big = pygame.Surface((20, 30), pygame.SRCALPHA)
    pygame.image.save(big, str(tmp_path / "plants" / "lenta_pronta.png"))
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    assert s.plant("rapida", "muda").get_at((5, 5)) == pygame.Color(255, 0, 0, 255)
    assert s.plant("lenta", "pronta").get_size() == (20, 30)
    assert "esperado (16, 24)" in capsys.readouterr().out
    # oeste quadro 0 espelha o PNG do leste; quadro 1 continua o sprite em texto
    assert s.player[("o", 0)].get_at((0, 0)) == pygame.Color(255, 0, 0, 255)
    assert s.player[("s", 1)].get_size() == (16, 24)
