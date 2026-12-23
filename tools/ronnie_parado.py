r"""O Ronnie parado de perfil: prancha 2x2 do Gemini (23/12) -> player/idle_l_0..1.png e moletom_idle_l_0..1.png (64x96).

    .venv\Scripts\python tools\ronnie_parado.py <prancha.png>

Quadros: regata, regata piscando, moletom, moletom piscando. A mesma escala nos quatro, medida contra l_0 (86 px da cabeça ao pé),
pés na última linha e o nariz na mesma coluna do nariz de l_0: ao parar de andar a cabeça não pula. No quadro piscando só muda o
rosto; o resto é cópia do outro, para o corpo não tremer.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana, paleta, paleta_comum, sem_franja  # noqa: E402
from ronnie_varrer import _magenta  # noqa: E402

PLAYER = Path(__file__).resolve().parents[1] / "assets" / "png" / "player"
TOPO, PE, ALTO = 140, 968, 86                       # px da prancha (cabeça e sola) e a altura no jogo
LARG, ALT = 64, 96
ROSTO = pygame.Rect(34, 20, 12, 12)                 # onde fica o olho


def nariz(s: pygame.Surface) -> int:
    """A coluna mais à direita na altura do nariz."""
    r = s.get_bounding_rect()
    return max(x for y in range(r.y + 18, r.y + 26) for x in range(s.get_width()) if s.get_at((x, y)).a)


def quadro(img: pygame.Surface, n: int, alvo: int) -> pygame.Surface:
    meio, casa = img.get_width() // 2, (PE - TOPO) / ALTO
    q = img.subsurface((n % 2 * meio, n // 2 * meio, meio, meio))
    larg = int(meio / casa)
    s = pygame.Surface((larg, ALTO), pygame.SRCALPHA)
    for y in range(ALTO):
        for x in range(larg):
            c = _mediana(q, x * casa, TOPO + y * casa, casa, casa)
            if not _magenta(c):
                s.set_at((x, y), (*c, 255))
    out = pygame.Surface((LARG, ALT), pygame.SRCALPHA)
    out.blit(s, (alvo - nariz(s), ALT - ALTO))
    return sem_franja(out)


def main(entrada: str) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    andando = [pygame.image.load(str(PLAYER / f"{p}l_{f}.png")).convert_alpha() for p in ("", "moletom_") for f in range(4)]
    alvo = nariz(andando[0])
    quadros = [quadro(img, n, alvo) for n in range(4)]
    pal = paleta_comum(andando + quadros, 48)
    quadros = [paleta(q, 48, pal) for q in quadros]
    for n, nome in enumerate(("idle_l_0", "idle_l_1", "moletom_idle_l_0", "moletom_idle_l_1")):
        s = quadros[n - n % 2].copy()
        if n % 2:
            s.blit(quadros[n], ROSTO, ROSTO)
        pygame.image.save(s, str(PLAYER / f"{nome}.png"))
        print(nome, s.get_bounding_rect())


if __name__ == "__main__":
    main(*sys.argv[1:])
