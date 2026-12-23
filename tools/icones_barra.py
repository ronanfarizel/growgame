r"""Ícones da barra de itens e do alto da tela: folha 3x3 do Gemini (23/12) -> assets/png/hud/*.png (24x24).

    .venv\Scripts\python tools\icones_barra.py <folha.png>
    .venv\Scripts\python tools\icones_barra.py --regador        o regador da barra = o da Loja (vazio: em cinza)
    .venv\Scripts\python tools\icones_barra.py --sementes <folha.png>     os pacotes de semente (folha 5x2, por tools/pixelar.py)

A folha já veio em pixel art, 34 blocos por casa: cada bloco vira um pixel, sem reduzir.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init, _mediana, sem_franja  # noqa: E402
from pixelar import Paleta, pixela  # noqa: E402
from ronnie_varrer import _magenta  # noqa: E402

HUD = Path(__file__).resolve().parents[1] / "assets" / "png" / "hud"
NOMES = ("mao", "saco", "saco_cheio", "pote", "semente_prensado", "prensado", "sol", "lua", "moeda")
BLOCOS, LADO = 34, 24


def icone(img: pygame.Surface, n: int) -> pygame.Surface:
    b = img.get_width() / (3 * BLOCOS)
    s = pygame.Surface((BLOCOS, BLOCOS), pygame.SRCALPHA)
    for y in range(BLOCOS):
        for x in range(BLOCOS):
            c = _mediana(img, (n % 3 * BLOCOS + x) * b, (n // 3 * BLOCOS + y) * b, b, b)
            if not _magenta(c):
                s.set_at((x, y), (*c, 255))
    r = s.get_bounding_rect()
    out = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
    out.blit(s, ((LADO - r.w) // 2, (LADO - r.h) // 2), r)
    return sem_franja(out)


def regador() -> None:
    s = pygame.image.load(str(HUD / "loja_regador.png")).convert_alpha()
    pygame.image.save(s, str(HUD / "regador.png"))
    for y in range(LADO):
        for x in range(LADO):
            r, g, b, a = s.get_at((x, y))
            m = (r * 30 + g * 59 + b * 11) // 100
            s.set_at((x, y), (m, m, max(0, m - 4), a))
    pygame.image.save(s, str(HUD / "regador_vazio.png"))


SEMENTES = ("verde", "roxa", "santa_marta", "og_kush", "colombian_gold", "green_crack", "green_poison", "purple_haze", "sour_diesel",
            "white_widow")
PACOTE = (19, 22)


def _pacote(img: pygame.Surface, n: int) -> pygame.Surface:
    """A casa n sem o magenta, comido de fora para dentro (o roxo do purple_haze fica), e cortada rente ao pacote."""
    w, h = img.get_width() // 5, img.get_height() // 2
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.blit(img, (0, 0), (n % 5 * img.get_width() // 5, n // 5 * h, w, h))
    pilha, visto = [(0, 0)], bytearray(w * h)
    while pilha:
        x, y = pilha.pop()
        if not (0 <= x < w and 0 <= y < h) or visto[y * w + x]:
            continue
        visto[y * w + x] = 1
        r, g, b, _ = s.get_at((x, y))
        if min(r, b) > 150 and g < min(r, b) - 120 and abs(r - b) < 70:
            s.set_at((x, y), (0, 0, 0, 0))
            pilha += ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
    maior = pygame.mask.from_surface(s).connected_component()
    return maior.to_surface(setsurface=s, unsetcolor=(0, 0, 0, 0)).subsurface(maior.get_bounding_rects()[0]).copy()


def sementes(entrada: str) -> None:
    img = pygame.image.load(entrada).convert(24)
    pacotes = [_pacote(img, n) for n in range(len(SEMENTES))]
    pal = Paleta([pygame.image.tobytes(p, "RGBA") for p in pacotes], 64)
    ox, oy = (LADO - PACOTE[0]) // 2, (LADO - PACOTE[1]) // 2
    for nome, p in zip(SEMENTES, pacotes):
        out = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
        out.blit(pixela(p, pal, *PACOTE), (ox, oy))
        if nome == "white_widow":                           # a teia inteira vira um borrão neste tamanho: 8 fios e um anel
            cx, cy = ox + 7, oy + 14
            fio = min(pal.rgb, key=lambda c: sum(abs(a - b) for a, b in zip(c, (74, 144, 217))))
            out.fill(out.get_at((ox + 2, oy + 9)), (cx - 5, cy - 5, 10, 11))
            for k in range(-4, 5):
                for dx, dy in ((k, 0), (0, k), (k, k), (k, -k)):
                    if abs(dx) + abs(dy) < 7:
                        out.set_at((cx + dx, cy + dy), fio)
        pygame.image.save(out, str(HUD / f"semente_{nome}.png"))
        print(nome, p.get_size(), out.get_bounding_rect())


def main(entrada: str) -> None:
    _init()
    if entrada == "--sementes":
        sementes(sys.argv[2])
        return
    if entrada == "--regador":
        regador()
        return
    img = pygame.image.load(entrada).convert(24)
    for n, nome in enumerate(NOMES):
        s = icone(img, n)
        pygame.image.save(s, str(HUD / f"{nome}.png"))
        print(nome, s.get_bounding_rect())


if __name__ == "__main__":
    main(sys.argv[1])
