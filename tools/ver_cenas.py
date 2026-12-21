r"""Ver só as cenas da história (abertura, a ideia, a demissão, a carta do banco), sem jogar.

Uso (de dentro da pasta do projeto):
    .venv\Scripts\python tools\ver_cenas.py                       janela: 1 a 4 escolhe, E passa, R repete, Esc sai
    .venv\Scripts\python tools\ver_cenas.py --gravar pasta        grava os quadros em PNG (pasta\<cena>\0000.png)

Usa a mesma tela do jogo (game/historia.py). Não lê nem grava o save.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description="Ver as cenas da história")
ap.add_argument("--gravar", default="", help="pasta dos quadros (sem janela)")
ap.add_argument("--so", default="", help="grava só esta cena: intro, ideia, demissao ou carta")
ap.add_argument("--ate", type=float, default=0, help="grava só os primeiros segundos")
ap.add_argument("--fps", type=int, default=20, help="quadros por segundo da gravação")
args = ap.parse_args()
if args.gravar:
    os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from game.historia import HistoriaScene  # noqa: E402
from game.roteiro import CENAS  # noqa: E402
from main import Game  # noqa: E402

ORDEM = ["demissao", "intro", "ideia", "carta"]
NOMES = {"demissao": "A demissão", "intro": "A abertura", "ideia": "A ideia", "carta": "A carta do banco"}


def segundos(fala: str) -> float:
    """Quanto o cartão fica na tela sozinho: o tempo de ler, com folga para ver o movimento."""
    return max(4.0, 1.6 + len(fala) / 14)


class Visor:
    def __init__(self, janela: bool) -> None:
        self.g = Game(headless=not janela)
        self.gs = self.g.scenes[0]
        self.abrir(0)

    def abrir(self, n: int) -> None:
        self.n = n % len(ORDEM)
        del self.g.scenes[1:]
        cartoes = [(img, f.replace("{valor}", "85")) for img, f in CENAS[ORDEM[self.n]]]
        self.cena = HistoriaScene(self.g, self.gs, cartoes, on_done=lambda: None)
        self.g.push(self.cena)
        pygame.display.set_caption(f"Cenas: {NOMES[ORDEM[self.n]]}   1 a {len(ORDEM)} escolhe   E passa   R repete   Esc sai")

    def quadro(self, dt: float) -> bool:
        """Anda a cena; False quando ela acabou."""
        c = self.cena
        c.update(dt)
        if c.t > segundos(c.falas[c.i]):
            c.next()
        if self.g.scenes[-1] is not c:
            return False
        self.g.draw()
        return True

    def janela(self) -> None:
        relogio = pygame.time.Clock()
        while True:
            dt = min(relogio.tick(60) / 1000, 0.1)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    return
                if ev.type != pygame.KEYDOWN:
                    continue
                if pygame.K_1 <= ev.key < pygame.K_1 + len(ORDEM):
                    self.abrir(ev.key - pygame.K_1)
                elif ev.key == pygame.K_r:
                    self.abrir(self.n)
                elif ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                    self.cena.next()
            if not self.quadro(dt):
                self.abrir(self.n + 1)

    def gravar(self, pasta: Path) -> None:
        for n, nome in enumerate(ORDEM):
            if args.so and nome != args.so:
                continue
            (pasta / nome).mkdir(parents=True, exist_ok=True)
            self.abrir(n)
            k = 0
            while self.quadro(1 / args.fps) and not 0 < args.ate <= k / args.fps:
                pygame.image.save(pygame.transform.scale(self.g.window, (640, 360)), str(pasta / nome / f"{k:04d}.png"))
                k += 1
            print(nome, k, "quadros")


if __name__ == "__main__":
    v = Visor(janela=not args.gravar)
    if args.gravar:
        v.gravar(Path(args.gravar))
    else:
        v.janela()
    pygame.quit()
