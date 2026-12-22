r"""Ver as cenas animadas dos momentos-chave (game/cenas_vivas.py) numa folha, sem janela.

    .venv\Scripts\python tools\ver_vivas.py luz saida.png          uma cena: uma linha por batida, 4 instantes
"""
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pygame  # noqa: E402

from game import cenas_vivas as v  # noqa: E402
from game.historia import legenda  # noqa: E402
from main import Game  # noqa: E402

cena, saida, N, LW, LH = sys.argv[1], sys.argv[2], 4, 400, 225
Game(headless=True)
folha, tela = pygame.Surface((LW * N, LH * len(v.CENAS[cena]))), pygame.Surface((v.W, v.H))
for j, (_nome, dur, fala, _s) in enumerate(v.CENAS[cena]):
    for i in range(N):
        v.quadro(tela, cena, j, dur * (i + 0.5) / N)
        if fala:
            legenda(tela, fala)
        folha.blit(pygame.transform.smoothscale(tela, (LW, LH)), (i * LW, j * LH))
pygame.image.save(folha, saida)
