"""Todo texto que o jogo mostra precisa existir na fonte própria (senão vira "?")."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from game import pixfont, ui  # noqa: E402
from game.config import GENETICS, LAMPS  # noqa: E402
from game.economy import shop_items  # noqa: E402
from game.plant import STAGE_NAMES  # noqa: E402
from game.world import World  # noqa: E402


def _faltando(textos):
    return sorted({c for t in textos for c in t if c not in pixfont.GLYPHS})


def test_textos_do_jogo_tem_glifo():
    w = World()
    w.inv.harvest.append({"genetic": "rapida", "grams": 10.0, "stars": 2})
    textos = list(STAGE_NAMES.values()) + [g["nome"] for g in GENETICS.values()]
    textos += [l["nome"] for l in LAMPS.values()] + [n for _, n in ui.TOOLS]
    textos += [k + d for k, d in ui.HELP]
    for it in shop_items(w):
        textos += [it["rotulo"], it.get("desc", "")]
    textos += ["Colheu 24 g ★★★", "Timer → 12/12", "Plantar Rápida", "Saúde baixa", "Encharcada: espere secar",
               "Vaso vazio: sementes no 4 e 5", "Morreu. Limpe o vaso.", "Pronta para colher!"]
    assert _faltando(textos) == []


def test_fonte_renderiza_com_contorno():
    pygame.init()
    s = pixfont.render("Água ç", (255, 255, 255), 2, outline=(0, 0, 0))
    assert s.get_height() == (pixfont.CELL_H + 2) * 2
    assert s.get_width() == (pixfont.width("Água ç") + 2) * 2
