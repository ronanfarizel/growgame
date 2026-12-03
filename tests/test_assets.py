import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game import animate, assets  # noqa: E402

RED = pygame.Color(255, 0, 0, 255)
BLUE = pygame.Color(0, 0, 255, 255)
SIZE = (64, 96)


def _png(path, size=SIZE, color=RED):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill(color)
    pygame.image.save(s, str(path))


def _bytes(s):
    return pygame.image.tobytes(s, "RGBA")


def test_sem_arte_propria_usa_a_gerada_ampliada(tmp_path, monkeypatch):
    pygame.init()
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    a, b = s.plant("rapida", "floracao", 0), s.plant("rapida", "floracao", 1)
    assert a.get_size() == SIZE and _bytes(a) != _bytes(b)          # balança
    assert len(s.player) == 16 and s.player[("o", 2)].get_size() == SIZE


def test_png_tem_prioridade_e_ganha_movimento(tmp_path, monkeypatch, capsys):
    pygame.init()
    (tmp_path / "plants").mkdir()
    (tmp_path / "player").mkdir()
    _png(tmp_path / "plants" / "default_muda.png")
    _png(tmp_path / "plants" / "lenta_pronta.png", (40, 60))
    _png(tmp_path / "player" / "l_0.png")
    _png(tmp_path / "player" / "l_1.png", color=BLUE)
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    assert s.plant("rapida", "muda", 0).get_at((30, 50)) == RED
    assert s.plant("lenta", "pronta").get_size() == (40, 60)
    assert "esperado (64, 96)" in capsys.readouterr().out
    assert s.player[("l", 2)].get_at((30, 50)) == BLUE                # quadro 1 do artista no meio do ciclo
    assert _bytes(s.player[("l", 1)]) != _bytes(s.player[("l", 0)])  # passo gerado
    assert s.player[("o", 0)].get_at((30, 50)) == RED                # oeste espelha o leste
    assert s.player[("s", 0)].get_size() == SIZE                     # o resto continua gerado


def test_quatro_quadros_desenhados_sao_usados_como_estao(tmp_path, monkeypatch):
    pygame.init()
    (tmp_path / "player").mkdir()
    for f in range(4):
        _png(tmp_path / "player" / f"s_{f}.png", color=(f * 60, 0, 0, 255))
    monkeypatch.setattr(assets, "PNG", tmp_path)
    s = assets.Sprites()
    assert [s.player[("s", f)].get_at((5, 5)).r for f in range(4)] == [0, 60, 120, 180]


def test_animacoes_mantem_tamanho_e_mexem():
    pygame.init()
    img = pygame.Surface(SIZE, pygame.SRCALPHA)
    pygame.draw.rect(img, (60, 160, 60, 255), (20, 10, 24, 50))   # "folhas"
    pygame.draw.rect(img, (40, 60, 160, 255), (24, 60, 16, 34))   # "calça"
    for out in (animate.sway(img, 1), animate.mood(img, "sede"), animate.mood(img, "fome"),
                animate.step(img, False, 1), animate.step(img, True, -1), animate.breathe(img)):
        assert out.get_size() == SIZE and _bytes(out) != _bytes(img)
    assert animate.hip_row(img) == 60
