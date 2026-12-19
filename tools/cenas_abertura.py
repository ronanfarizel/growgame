r"""Põe no jogo a arte da abertura v2 (docs/BRIEFING_ABERTURA.md), da pasta folhas_brutas do Gemini.

Uso:
    .venv\Scripts\python tools\cenas_abertura.py <pasta folhas_brutas> [--saida <pasta>]

- cenas 640x360 sem a moldura; no ônibus, o magenta dos vidros vira transparente (o jogo põe a cidade atrás);
- a cidade (onibus_cidade) sai com a emenda fundida, para rolar sem corte;
- folhas ronnie_moletom_andar1/2 viram player/moletom_*.
Cada zip pode trazer só uma parte: o que falta é pulado e avisado.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tools")]

import pygame  # noqa: E402

from cenas import INTRO_SIZE, to_16x9  # noqa: E402
from game.config import ASSETS  # noqa: E402
from jogador_anim import WALK, convert_sheet  # noqa: E402

CENAS = {
    "abertura_onibus_a": "onibus_0", "abertura_onibus_b": "onibus_1", "abertura_onibus_c": "onibus_2",
    "abertura_onibus_d": "onibus_olhos",
    "abertura_elevador_a": "elevador_0", "abertura_elevador_b": "elevador_1", "abertura_elevador_c": "elevador_2",
    "abertura_mesa_vazia": "abertura_mesa_vazia",
    "abertura_atacadao_c": "atacadao_2", "abertura_atacadao_d": "atacadao_3",
}
GOLA, OMBRO = 40, 41                         # linha do sprite onde começa o moletom e onde começa o ombro no jogo
LARGURA = 0.86                               # o corpo veio mais largo que o do jogo
EMENDA = 48                                  # px fundidos na volta da cidade
FOLHAS = {
    "ronnie_moletom_andar1": [(f"moletom_{d}_{i}", WALK) for d in "sn" for i in range(4)],
    "ronnie_moletom_andar2": [(f"moletom_l_{i}", WALK) for i in range(4)]
                             + [("moletom_idle_s_0", WALK), None, ("moletom_idle_n_0", WALK),
                                ("moletom_idle_l_0", WALK)],
}


def _magenta(r: int, g: int, b: int) -> bool:
    return r > 130 and b > 130 and g < 110 and abs(r - b) < 90


def moldura(img: pygame.Surface) -> pygame.Rect:
    """O lado de dentro da moldura. Mede em várias linhas e fica com a menor: o vidro magenta do ônibus encosta nela."""
    w, h = img.get_size()

    def conta(pontos) -> int:
        n = 0
        for p in pontos:
            if not _magenta(*img.get_at(p)[:3]):
                break
            n += 1
        return n

    ys = [h * k // 20 for k in range(2, 19)]
    xs = [w * k // 20 for k in range(2, 19)]
    esq = min(conta((x, y) for x in range(w)) for y in ys) + 3
    dir_ = min(conta((w - 1 - x, y) for x in range(w)) for y in ys) + 3
    topo = min(conta((x, y) for y in range(h)) for x in xs) + 3
    base = min(conta((x, h - 1 - y) for y in range(h)) for x in xs) + 3
    return pygame.Rect(esq, topo, w - esq - dir_, h - topo - base)


def fura_vidros(img: pygame.Surface) -> tuple[pygame.Surface, float]:
    """Magenta vira transparente e a borda misturada perde o rosa. Devolve também a parte da tela que abriu."""
    w, h = img.get_size()
    buf = bytearray(pygame.image.tobytes(img, "RGBA"))
    n = 0
    for o in range(0, len(buf), 4):
        r, g, b = buf[o], buf[o + 1], buf[o + 2]
        if _magenta(r, g, b):
            buf[o + 3] = 0
            n += 1
        elif min(r, b) > g + 40:                             # franja: puxa o rosa para cinza escuro
            buf[o] = buf[o + 2] = g + 20
    return pygame.image.frombytes(bytes(buf), (w, h), "RGBA"), n / (w * h)


def com_a_cabeca_do_jogo(corpo: pygame.Surface, jogo: pygame.Surface, de_costas: bool) -> pygame.Surface:
    """A cabeça que o Gemini fez no boneco não parecia o Ronnie: usa a do sprite do jogo no corpo de moletom."""
    w, h = corpo.get_size()
    roupa = corpo.copy()
    roupa.fill((0, 0, 0, 0), (0, 0, w, GOLA))
    for y in range(GOLA, GOLA + 10):                         # o que sobrou da barba e do pescoço vira moletom
        for x in range(w):
            r, _g, b, a = roupa.get_at((x, y))
            if a and r > b + 4:
                roupa.set_at((x, y), (24, 27, 33, 255))
    nw = round(w * LARGURA)
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.blit(pygame.transform.scale(roupa, (nw, h)), ((w - nw) // 2, 0))
    for y in range(OMBRO + 5):
        for x in range(w):
            r, g, b, a = jogo.get_at((x, y))
            barba = not de_costas and 23 <= x <= 46 and r < 150 and r > b + 15 and g > b
            if a and (y < OMBRO or barba):                    # abaixo do ombro, só a ponta da barba
                out.set_at((x, y), (r, g, b, a))
    return out


def sem_emenda(img: pygame.Surface) -> pygame.Surface:
    """Funde o fim da imagem no começo: a saída é EMENDA px mais estreita e dá a volta sem corte."""
    w, h = img.get_size()
    out = img.subsurface((0, 0, w - EMENDA, h)).copy()
    for x in range(EMENDA):
        col = img.subsurface((w - EMENDA + x, 0, 1, h)).copy()
        col.set_alpha(round(255 * (1 - (x + 1) / (EMENDA + 1))))
        out.blit(col, (x, 0))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pasta", type=Path)
    ap.add_argument("--saida", type=Path, default=ASSETS / "png", help="outra pasta para conferir antes")
    a = ap.parse_args()
    pygame.init()
    pygame.display.set_mode((1, 1))
    cenas, player = a.saida / "cenas", a.saida / "player"
    cenas.mkdir(parents=True, exist_ok=True)
    for origem, nome in {**CENAS, "abertura_cidade_noite": "onibus_cidade"}.items():
        src = a.pasta / f"{origem}.png"
        if not src.exists():
            print(f"  falta {origem}")
            continue
        img = pygame.image.load(str(src)).convert()
        img = to_16x9(img, moldura(img), INTRO_SIZE)
        extra = ""
        if nome.startswith("onibus") and nome != "onibus_cidade":
            img, vidro = fura_vidros(img)
            extra = f" vidros: {vidro:.0%} da tela"
        if nome == "onibus_cidade":
            img = sem_emenda(img)
        pygame.image.save(img, str(cenas / f"{nome}.png"))
        print(f"  {nome}: {img.get_size()}{extra}")
    for folha, nomes in FOLHAS.items():
        src = a.pasta / f"{folha}.png"
        if not src.exists():
            print(f"  falta {folha}")
            continue
        for w in convert_sheet(src, nomes, player, cut=1.0):      # a folha não tem rótulo: o corte comeria os tênis
            print("  aviso:", w)
        for nome, _ in filter(None, nomes):
            p, jogo = player / f"{nome}.png", ASSETS / "png" / "player" / f"{nome.removeprefix('moletom_')}.png"
            img = com_a_cabeca_do_jogo(pygame.image.load(str(p)), pygame.image.load(str(jogo)), "_n_" in nome)
            pygame.image.save(img, str(p))
        print(f"  {folha} ok")
    parado = player / "moletom_idle_n_0.png"                 # o Gemini girou um passo de costas: usa o parado no lugar
    if parado.exists():
        for i in (0, 2):
            (player / f"moletom_n_{i}.png").write_bytes(parado.read_bytes())


if __name__ == "__main__":
    main()
