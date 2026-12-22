r"""O retrato do Mingau (o gato da Dona Marta), da prancha 2x2 em fundo magenta para o jogo.

    .venv\Scripts\python tools\mingau.py <prancha.png> [pasta de saída]

Quadros da prancha: sentado, piscando, miando e sendo levantado. A prancha (1728x2304) tem pixels de 9: são lidos um a um
e dobrados com Scale2x, que mantém a borda limpa. Sai mingau_anim.png/.json e mingau_pego.png, olhando para a direita
como todo retrato (o diálogo espelha o visitante).
"""
import json
import sys
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade_pixel import _init, ler, paleta, paleta_comum  # noqa: E402

W, H, CASA = 160, 224, 9
NOMES = ["idle_0", "idle_smoke_1", "blink", "talk", "raise_can", "drink", "drag", "exhale"]


def sem_magenta(s: pygame.Surface) -> pygame.Surface:
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            r, g, b, _ = s.get_at((x, y))
            if min(r, b) - g > 60 and abs(r - b) < 110:
                s.set_at((x, y), (0, 0, 0, 0))
    return s


def no_retrato(s: pygame.Surface, encosta: bool) -> pygame.Surface:
    """Dobra o tamanho, espelha e põe no chão do retrato; encosta: os braços saem pela borda."""
    r = s.get_bounding_rect()
    s = pygame.transform.flip(pygame.transform.scale2x(s.subsurface(r)), True, False)
    out = pygame.Surface((W, H), pygame.SRCALPHA)
    out.blit(s, (0 if encosta else (W - s.get_width()) // 2, H - min(H, s.get_height())))
    print("tamanho no retrato:", s.get_size())
    return out


def sobe_manga(s: pygame.Surface, linhas: int = 9) -> pygame.Surface:
    """A manga sai cortada reta no alto do quadro: continua a diagonal dela até a borda da direita."""
    r = s.get_bounding_rect()
    out = pygame.Surface((s.get_width(), s.get_height() + linhas), pygame.SRCALPHA)
    out.blit(s, (0, linhas))
    for k in range(1, linhas + r.y + 1):
        out.blit(s, (k, linhas + r.y - k), (0, r.y, s.get_width(), 1))
    return out


def main() -> None:
    _init()
    saida = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "assets/png/retratos"
    im = pygame.image.load(sys.argv[1])
    c, r = im.get_width() // CASA, im.get_height() // CASA
    tudo = sem_magenta(ler(im, c, r, fundo=False))
    q = [tudo.subsurface((x * c // 2, y * r // 2, c // 2, r // 2)).copy() for y in (0, 1) for x in (0, 1)]
    q[3] = sobe_manga(q[3])
    pal = paleta_comum(q, 40)
    neutro, pisca, mia, pego = [no_retrato(paleta(f, pal=pal), i == 3) for i, f in enumerate(q)]
    folha = pygame.Surface((W * 4, H * 2), pygame.SRCALPHA)
    for i, f in enumerate([neutro, neutro, pisca, mia] + [neutro] * 4):
        folha.blit(f, (i % 4 * W, i // 4 * H))
    pygame.image.save(folha, str(saida / "mingau_anim.png"))
    pygame.image.save(pego, str(saida / "mingau_pego.png"))
    meta = {"image": "mingau_anim.png", "frameWidth": W, "frameHeight": H,
            "frames": {n: {"index": i, "x": i % 4 * W, "y": i // 4 * H, "w": W, "h": H} for i, n in enumerate(NOMES)},
            "animations": {"blink": {"frames": [2], "ms": 420, "loop": False}}}         # piscada lenta, de gato
    (saida / "mingau_anim.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
