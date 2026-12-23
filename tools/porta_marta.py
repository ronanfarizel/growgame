r"""A porta da Dona Marta abrindo no corredor: folha 2x2 do Gemini (23/12) -> assets/png/cenas/porta_marta_0..3.png (o vão, 96x191).

    .venv\Scripts\python tools\porta_marta.py <folha.png>

Quadros: 0 fresta, 1 fresta com o gato espiando, 2 aberta, 3 aberta com a mão estendida. São só o que fica dentro do batente do
corredor (VAO); a parede e o capacho continuam os de cenas/corredor.png. A folha tem a porta mais larga: a Dona Marta entra na escala
da largura, sem esticar, e quem cresce é só a parede acima dela. Na fresta a folha da porta é a do próprio corredor, encostada.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from grade_pixel import _init  # noqa: E402
from pixelar import Paleta, pixela  # noqa: E402

CENAS = Path(__file__).resolve().parents[1] / "assets" / "png" / "cenas"
VAO = pygame.Rect(473, 101, 96, 191)            # em cenas/corredor.png (o mesmo de game/corredor.py)
DENTRO = pygame.Rect(282, 94, 453, 768)         # o vão em cada quadro de 1024 da folha
TETO = 106                                      # dali para cima (acima da gata) é só parede, teto e porta: isso pode esticar
FRESTA, DOBRA = 16, 90                          # largura da fresta; onde começa a faixa das dobradiças no vão
Z = 8


def aberta(img: pygame.Surface, x0: int, y0: int) -> pygame.Surface:
    q = img.subsurface(DENTRO.move(x0, y0))
    alto = round(DENTRO.w * VAO.h / VAO.w)
    out = pygame.Surface((DENTRO.w, alto))
    resto = DENTRO.h - TETO
    out.blit(pygame.transform.scale(q.subsurface((0, 0, DENTRO.w, TETO)), (DENTRO.w, alto - resto)), (0, 0))
    out.blit(q, (0, alto - resto), (0, TETO, DENTRO.w, resto))
    return out


LENTES = ((27, 83, 11, 7), (41, 83, 11, 7))     # os óculos dela no quadro aberto: finos demais para a votação, saíam pontilhados
OLHOS = ((31, 83, 6, 4), (44, 83, 6, 4))


def oculos(s: pygame.Surface) -> None:
    """Limpa os pontos soltos e redesenha a armação inteira, com 1 px."""
    armacao = (72, 48, 44)
    for y in range(82, 92):
        for x in range(26, 53):
            c = s.get_at((x, y))
            if c.r * 30 + c.g * 59 + c.b * 11 < 9000 and not any(pygame.Rect(o).collidepoint(x, y) for o in OLHOS):
                viz = [s.get_at((x + i, y + j)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
                s.set_at((x, y), max(viz, key=lambda v: v.r))
    for x, y, w, h in LENTES:
        for i in range(2, w - 2):
            s.set_at((x + i, y), armacao)
            s.set_at((x + i, y + h - 1), armacao)
        for j in range(2, h - 2):
            s.set_at((x, y + j), armacao)
            s.set_at((x + w - 1, y + j), armacao)
        for i, j in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
            s.set_at((x + i, y + j), armacao)
    for x in range(38, 41):
        s.set_at((x, 85), armacao)


def fresta(img: pygame.Surface, gato: bool) -> pygame.Surface:
    esc = VAO.w * Z / DENTRO.w
    q = img.subsurface(DENTRO.move(1024, 0))
    out = pygame.Surface((VAO.w * Z, VAO.h * Z))
    out.blit(pygame.transform.scale(q.subsurface((8, 20, 46, 500)), (out.get_width(), out.get_height())), (0, 0))      # a luz da sala
    chao = pygame.transform.scale(img.subsurface(DENTRO.move(0, 1024)).subsurface((4, 700, 60, 66)), (out.get_width(), 14 * Z))
    out.blit(chao, (0, out.get_height() - 14 * Z))
    if gato:
        g = q.subsurface((8, 560, 76, 200))
        g = pygame.transform.scale(g, (round(76 * esc), round(200 * esc)))
        lado = round(60 * esc)                                                      # dali para a direita só o rosto passa
        topo, queixo = round(14 * esc), round(100 * esc)
        base = out.get_height() - g.get_height()
        out.blit(g, (0, base), (0, 0, lado, g.get_height()))
        out.blit(g, (lado, base + topo + 40), (lado, topo + 40, g.get_width() - lado, queixo - topo - 40))
    corr = pygame.image.load(str(CENAS / "corredor.png")).convert(24).subsurface(VAO)
    folha = pygame.transform.scale(corr.subsurface((1, 1, DOBRA - 1, VAO.h - 2)), ((DOBRA - FRESTA) * Z, (VAO.h - 2) * Z))
    for x in range(folha.get_width()):                                              # a ponta que abriu vai para dentro: um pouco menor
        some = round((1 - x / folha.get_width()) * 5) * Z
        col = pygame.transform.scale(folha.subsurface((x, 0, 1, folha.get_height())), (1, folha.get_height() - some * 2))
        if x < Z:
            col.fill((61, 35, 30))
        elif x < 2 * Z:
            col.fill((160, 113, 73))
        col.fill((61, 35, 30), (0, 0, 1, Z))
        col.fill((61, 35, 30), (0, col.get_height() - Z, 1, Z))
        out.blit(col, (FRESTA * Z + x, Z + some))
    out.blit(pygame.transform.scale(corr.subsurface((DOBRA, 0, VAO.w - DOBRA, VAO.h)), ((VAO.w - DOBRA) * Z, VAO.h * Z)), (DOBRA * Z, 0))
    return out


def main(entrada: str) -> None:
    _init()
    img = pygame.image.load(entrada).convert(24)
    qs = [fresta(img, False), fresta(img, True), aberta(img, 0, 1024), aberta(img, 1024, 1024)]
    pal = Paleta([pygame.image.tobytes(q, "RGBA") for q in qs], 72)
    for n, q in enumerate(qs):
        out = pixela(q.convert_alpha(), pal, *VAO.size, 2.4)
        for i, cor in enumerate(((61, 35, 30), (73, 54, 40))):                      # sombra do batente em cima, como na porta fechada
            out.fill(cor, (0, i, VAO.w, 1))
        out.fill((68, 44, 35), (0, VAO.h - 1, VAO.w, 1))
        if n >= 2:
            oculos(out)
        if n == 3:                                                                  # o sorriso: uma fileira de dentes, sem falhas
            out.fill((66, 20, 12), (37, 93, 8, 1))
            out.fill((246, 236, 220), (37, 94, 7, 1))
        pygame.image.save(out, str(CENAS / f"porta_marta_{n}.png"))
        print(f"porta_marta_{n}")


if __name__ == "__main__":
    main(sys.argv[1])
