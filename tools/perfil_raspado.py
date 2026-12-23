r"""O cabelo do Ronnie de perfil, rebaixado para o raspado da ficha (docs/personagens/ronnie.png).

    .venv\Scripts\python tools\perfil_raspado.py <pasta de saída>

De lado ele tinha 2 px de cabelo a mais e uma ponta por cima da testa: ampliado 3x no corredor, virava topete. Tira duas linhas do
miolo do cabelo (o contorno do alto desce junto) e a ponta da frente. Rode uma vez só por arte: rodar de novo tira mais duas.
"""
import os
import re
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame  # noqa: E402

PLAYER = Path(__file__).resolve().parents[1] / "assets" / "png" / "player"
PERFIL = re.compile(r"(?:adubar_\d|colher_[0-2]|dichavar_[01]|encher_\d|(?:moletom_)?(?:idle_)?l_\d|plantar_0|regar_\d|varrer_\d)")
TIRA = (4, 6)                    # linhas do cabelo, contadas do alto da cabeça


def cabelo(c) -> bool:
    return c.a > 0 and c.r < 125 and c.r + c.g + c.b < 270


def rebaixa(img: pygame.Surface) -> pygame.Surface:
    topo = img.get_bounding_rect().y
    w = img.get_width()
    out = img.copy()
    fica = [y for y in range(topo, topo + max(TIRA) + 1) if y - topo not in TIRA]
    out.fill((0, 0, 0, 0), (0, topo, w, max(TIRA) + 1))
    for i, y in enumerate(fica):
        out.blit(img, (0, topo + len(TIRA) + i), (0, y, w, 1))
    # a ponta: na primeira linha da testa, o cabelo que volta a aparecer depois da pele vira pele (menos o contorno)
    for y in range(topo + max(TIRA) + 1, topo + max(TIRA) + 4):
        xs = [x for x in range(w) if out.get_at((x, y)).a]
        pele = [x for x in xs if not cabelo(out.get_at((x, y))) and out.get_at((x, y)).r > 200]
        if len(pele) < 3:
            continue
        tom = out.get_at((pele[1], y))
        for x in range(pele[0], xs[-1] - 1):
            if cabelo(out.get_at((x, y))):
                out.set_at((x, y), tom)
    return out


if __name__ == "__main__":
    pygame.display.set_mode((1, 1))
    saida = Path(sys.argv[1])
    saida.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(PLAYER.glob("*.png")):
        if PERFIL.fullmatch(p.stem):
            pygame.image.save(rebaixa(pygame.image.load(str(p)).convert_alpha()), str(saida / p.name))
            n += 1
    print(n, "quadros")
