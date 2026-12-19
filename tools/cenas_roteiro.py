r"""Põe no jogo as cenas do roteiro vindas do Gemini (pasta folhas_brutas): atacadão, ônibus, elevador,
sementes no PC, demissão e contas.

Uso:
    .venv\Scripts\python tools\cenas_roteiro.py <pasta folhas_brutas>

Cada folha é 1344x756 com moldura magenta; sai sem a moldura, em 640x360 (cenas/<nome>.png).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from cenas import INTRO_SIZE, to_16x9  # noqa: E402
from game.config import ASSETS  # noqa: E402

CENAS = {
    "cena01_01_quarto_inicio_a": "atacadao_0",       # _0 e _1 alternam: ele bufa com a caixa na mão
    "cena01_02_quarto_inicio_b": "atacadao_1",
    "cena02_01_contas_choro_a": "contas_0",
    "cena02_02_contas_choro_b": "contas_1",
    "cena04_01_pc_sementes_ideia_a": "sementes",
    "cena04_03_pc_sementes_lampada_c": "sementes_ideia",
    "cena05_01_elevador_uniforme": "elevador",
    "cena08_01_onibus_exausto": "onibus_0",          # _0 e _1 alternam: ele bufa
    "cena08_02_onibus_bufando": "onibus_1",
    "cena08_03_onibus_olhos_fechados": "onibus_olhos",
    "cena10_01_cama_desarrumada": "cama_desarrumada",
    "cena09_01_demissao_gerente_a": "demissao_gerente",
    "cena09_02_demissao_envelope_b": "demissao_envelope",
    "cena09_03_demissao_abatido_c": "demissao_abatido",
}


def dentro_da_moldura(img: pygame.Surface) -> pygame.Rect:
    """Mede a moldura magenta pelas linhas do meio da folha, com 3 px de folga da borda misturada."""
    w, h = img.get_size()

    def magenta(x, y):
        r, g, b, _ = img.get_at((x, y))
        return r > 150 and b > 150 and g < 110

    def conta(pontos):
        n = 0
        for p in pontos:
            if not magenta(*p):
                return n + 3
            n += 1
        raise ValueError("folha sem cena")

    esq = conta((x, h // 2) for x in range(w))
    dir_ = conta((w - 1 - x, h // 2) for x in range(w))
    topo = conta((w // 2, y) for y in range(h))
    base = conta((w // 2, h - 1 - y) for y in range(h))
    return pygame.Rect(esq, topo, w - esq - dir_, h - topo - base)


def main() -> None:
    pasta = Path(sys.argv[1])
    pygame.init()
    pygame.display.set_mode((1, 1))
    for origem, nome in CENAS.items():
        if not (pasta / f"{origem}.png").exists():       # cada zip traz só uma parte
            continue
        img = pygame.image.load(str(pasta / f"{origem}.png")).convert()
        r = dentro_da_moldura(img)
        pygame.image.save(to_16x9(img, r, INTRO_SIZE), str(ASSETS / "png" / "cenas" / f"{nome}.png"))
        print(f"  {nome}: {tuple(r)}")


if __name__ == "__main__":
    main()
