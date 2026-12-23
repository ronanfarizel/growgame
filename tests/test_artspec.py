import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game.artspec import expected  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import checar_arte  # noqa: E402


def test_arte_do_repositorio_esta_conforme():
    pygame.init()
    errors, warns, ok = checar_arte.check(checar_arte.png_root(None))
    assert errors == [] and warns == [] and ok


def test_conferidor_pega_tamanho_e_nome_errados(tmp_path):
    pygame.init()
    (tmp_path / "world").mkdir()
    pygame.image.save(pygame.Surface((10, 10), pygame.SRCALPHA), str(tmp_path / "world" / "vaso.png"))
    pygame.image.save(pygame.Surface((64, 44), pygame.SRCALPHA), str(tmp_path / "world" / "vasso.png"))
    errors, warns, _ = checar_arte.check(tmp_path)
    assert any("vaso" in e and "64x52" in e for e in errors)
    assert any("vasso" in w for w in warns)


def test_borda_borrada_avisa_mas_transparencia_fixa_nao(tmp_path):
    pygame.init()
    (tmp_path / "hud").mkdir()
    fixo = pygame.Surface((24, 24), pygame.SRCALPHA)
    fixo.fill((200, 220, 240, 150))                              # saquinho plástico: um nível só
    borrado = pygame.Surface((24, 24), pygame.SRCALPHA)
    for i in range(24):
        pygame.draw.line(borrado, (90, 60, 30, 20 + i * 9), (i, 0), (i, 23))   # 24 níveis = antialias
    pygame.image.save(fixo, str(tmp_path / "hud" / "pote.png"))
    pygame.image.save(borrado, str(tmp_path / "hud" / "mao.png"))
    _, warns, _ = checar_arte.check(tmp_path)
    assert any("hud/mao" in w for w in warns)
    assert not any("hud/pote" in w for w in warns)


def test_nomes_que_o_codigo_usa_estao_na_especificacao():
    nomes = ["world/vaso", "world/quarto_cama", "world/quarto_pc_off", "world/lampada_1_on", "hud/prensado",
             "pc/monitor", "pc/app_feira", "player/fumar_1", "plants/lenta_pronta", "inspecao/default_pronta",
             "inspecao/lenta_bud_ambar", "inspecao/folha_fome", "inspecao/lupa", "inspecao/fundo"]
    assert all(expected(n) for n in nomes)
    assert expected("inspecao/default_semente") is None


def test_imagem_borrada_e_recusada_e_o_pixelar_conserta(tmp_path):
    """23/12: as cenas do Gemini entravam só reduzidas, com dezenas de milhares de cores e cara de imagem de IA."""
    from pixelar import pixelar
    borrada = pygame.Surface((640, 360), pygame.SRCALPHA)
    for x in range(640):
        for y in range(0, 360, 4):
            borrada.fill((x * 255 // 640, y * 255 // 360, 90, 255), (x, y, 1, 4))
    (tmp_path / "cenas").mkdir()
    pygame.image.save(borrada, str(tmp_path / "cenas" / "venda_0.png"))
    assert any("pixelar" in e for e in checar_arte.check(tmp_path)[0])
    boa = pixelar([borrada], (640, 360))[0]
    pygame.image.save(boa, str(tmp_path / "cenas" / "venda_0.png"))
    assert not checar_arte.check(tmp_path)[0]
    assert all(boa.get_at((x, y)) == boa.get_at((x + 1, y + 1)) for x in range(0, 640, 38) for y in range(0, 360, 38))   # pixel de 2
