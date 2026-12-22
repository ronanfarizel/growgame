r"""A ficha visual do jogo, para anexar em todo pedido de cena ao Gemini (regras em ARTE.md, "Antes de pedir ao Gemini").

    .venv\Scripts\python tools\ficha_gemini.py <pasta>      grava ficha_ronnie.png, ficha_objetos.png e ficha_quartos.png

Sai sempre da arte que está no jogo: mudou a arte, gere de novo.
"""
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import pygame  # noqa: E402

from game import roteiro  # noqa: E402
from game.plant import Plant  # noqa: E402
from main import Game  # noqa: E402

CENAS = RAIZ / "assets" / "png" / "cenas"
FUNDO = (60, 60, 66)
saida = Path(sys.argv[1])
saida.mkdir(parents=True, exist_ok=True)


def cena(nome: str) -> pygame.Surface:
    return pygame.image.load(str(CENAS / f"{nome}.png")).convert_alpha()


def quadro_do_jogo(lampada: int, casa_nova: bool = False) -> tuple[pygame.Surface, tuple[int, int]]:
    """O quarto de verdade, com uma planta florindo, e onde fica o vaso."""
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    if casa_nova:
        w.stats["despejo"] = {"moral": "ok", "chama": True, "passos": [], "cartoes": ["varal", "hps", "vaso"]}
    if not w.pots:
        w.add_pot()
    p = w.pots[0]
    p.plant, p.soil, p.lamp = Plant("rapida", stage="floracao"), "terra", lampada
    w.stats["vivas"] = []
    w.clock.minutes = 10 * 60
    gs.set_world(w)
    for _ in range(20):
        g.step([], 1 / 60)
    g.draw()
    x, y = gs._foot(p.col + 0.5, p.row + 0.5)
    return pygame.display.get_surface().copy(), (int(x), int(y))


def recorte(img, centro, lado: int, tam: int) -> pygame.Surface:
    r = pygame.Rect(0, 0, lado, lado)
    r.center = centro
    r.clamp_ip(img.get_rect())
    return pygame.transform.scale(img.subsurface(r), (tam, tam))


pygame.display.set_mode((1280, 720))
# 1) o rosto: três cenas aprovadas, de perto
f = pygame.Surface((1530, 510))
f.fill(FUNDO)
for i, (nome, centro) in enumerate((("colheita_0", (285, 105)), ("colheita_3", (270, 100)), ("sementes", (400, 105)))):
    f.blit(recorte(cena(nome), centro, 200, 500), (5 + i * 510, 5))
pygame.image.save(f, str(saida / "ficha_ronnie.png"))
# 2) os objetos: cada lâmpada montada e o bud
f = pygame.Surface((2040, 510))
f.fill(FUNDO)
for i, nivel in enumerate((1, 2, 3)):
    img, (x, y) = quadro_do_jogo(nivel)
    f.blit(recorte(img, (x, y - 60), 230, 500), (5 + i * 510, 5))
f.blit(recorte(cena("colheita_2"), (425, 75), 150, 500), (5 + 3 * 510, 5))
pygame.image.save(f, str(saida / "ficha_objetos.png"))
# 3) os dois quartos
f = pygame.Surface((1290, 725))
f.fill(FUNDO)
for i, (nova, perto) in enumerate(((False, "cama_desarrumada"), (True, "chama_colchao_0"))):
    f.blit(pygame.transform.smoothscale(quadro_do_jogo(0, nova)[0].subsurface((250, 175, 780, 439)), (640, 360)), (i * 650, 0))
    f.blit(cena(perto), (i * 650, 365))
pygame.image.save(f, str(saida / "ficha_quartos.png"))
print("ok:", saida)
