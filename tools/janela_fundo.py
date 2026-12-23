r"""Dá profundidade à janela grande do quarto (Ronan, 23/12): a paisagem fica reta, atrás da parede, em vez de inclinada como um pôster.

    .venv\Scripts\python tools\janela_fundo.py <pasta com os quarto_parede_dir_janela_grande_* de tools/janela_quarto.py> [saída]

Trabalha na parede desinclinada (128x176). O fundo do vão anda FUNDO px para dentro: aparecem o lado esquerdo do vão e o topo do
peitoril, que também avança para o quarto e faz sombra embaixo. A faixa do alto é a da parede lisa.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pygame  # noqa: E402

from pixelar import pixelar  # noqa: E402

PNG = Path(__file__).resolve().parents[1] / "assets" / "png"
L, H, FUNDO, AVANCA = 128, 176, 7, 7
U0, U1, V0, V1 = 17, 113, 33, 116                      # o vão, na parede desinclinada
VISTA = {"dia": "tarde", "noite": "noite"}
RECORTE = pygame.Rect(90, 48, 158, 250)                # a paisagem livre em inspecao/janela_hora_*.png
MADEIRA = {"dia": ((52, 30, 22), (92, 56, 36), (134, 86, 50), (176, 122, 74), (206, 158, 104)),
           "noite": ((22, 17, 22), (42, 31, 34), (64, 47, 46), (88, 68, 64), (112, 92, 86))}


def desinclina(img, volta=False):
    w, h = img.get_size()
    out = pygame.Surface((w, h + w // 2 if volta else h - w // 2), pygame.SRCALPHA)
    for x in range(w):
        out.blit(img, (x, x // 2 if volta else 0), (x, 0 if volta else x // 2, 1, h if volta else out.get_height()))
    return out


def escurece(s, x, y, k):
    if 0 <= x < L and 0 <= y < H:
        c = s.get_at((x, y))
        s.set_at((x, y), (int(c.r * k), int(c.g * k), int(c.b * k), c.a))


PANO = ((27, 37), (45, 35), (60, 30), (70, 25), (76, 20), (86, 20), (96, 22), (112, 25), (131, 26))      # (linha, até onde o pano vai)


def pano(v: int) -> int:
    for (a, x), (b, y) in zip(PANO, PANO[1:]):
        if a <= v <= b:
            return round(x + (y - x) * (v - a) / (b - a))
    return 26


def cortina(c) -> bool:
    return c.r > c.b + 14 and c.r > c.g * 1.75 and c.b >= c.g * 0.95


def janela(q: str, pasta: Path) -> list[pygame.Surface]:
    junto = pygame.Surface((L, H + L // 2), pygame.SRCALPHA)
    for k in (0, 1):
        junto.blit(pygame.image.load(str(pasta / f"quarto_parede_dir_janela_grande_{q}_{k}.png")), (k * 64, k * 32))
    s = desinclina(junto)
    velha = s.copy()
    lisa = desinclina(pygame.image.load(str(PNG / "world" / "quarto_parede_dir_lisa.png")).convert_alpha())
    for x in (0, 64):
        s.blit(lisa, (x, 0), (0, 0, 64, 9))
    m0, m1, m2, m3, m4 = MADEIRA[q]
    vista = pygame.image.load(str(PNG / "inspecao" / f"janela_hora_{VISTA[q]}.png")).convert_alpha().subsurface(RECORTE)
    larg, alt = U1 - U0, V1 - V0 + (U1 - U0) // 2 + 2
    vista = pygame.transform.smoothscale(vista, (larg, alt))
    if q == "dia":                                         # a vista da tarde, com o céu mais azul
        vista.fill((206, 232, 255), special_flags=pygame.BLEND_RGB_MULT)
    vista = pixelar([vista], None, 1, 64, 1.0)[0]
    fora = lambda u, v: vista.get_at((min(larg - 1, u - U0), min(alt - 1, max(0, v - V0 + (u - U0) // 2))))  # noqa: E731
    # onde a cortina termina em cada linha (o que está à esquerda dela não muda)
    borda = {}
    for v in range(V0 - 6, V1 + 16):
        us = [u for u in range(4, 40) if cortina(velha.get_at((u, min(H - 1, v))))]
        borda[v] = min(max(us), pano(v)) if us else 0
    for v in range(V0, V1):
        for u in range(max(U0, borda[v] + 1), U1):
            folha = 97 <= u and 40 - (u - 97) * 6 // 13 <= v <= 109 + (u - 97) * 7 // 13          # a folha aberta
            vidro = 101 <= u <= 108 and (43 - (u - 101) // 2 <= v <= 72 or 78 <= v <= 106 + (u - 101) // 2)
            if folha and not vidro:
                continue
            du, dv = u - U0, V1 - 1 - v
            if vidro:
                c = fora(u, v)
                risco = (u + v // 2) % 17 in (0, 1, 4)
                k = 0.42 if risco else 0.20
                claro = (214, 232, 236) if q == "dia" else (84, 100, 140)
                cor = tuple(round(c[i] + (claro[i] - c[i]) * k) for i in range(3))
            elif du < FUNDO and dv >= du:                      # o lado do vão
                cor = m1 if du < FUNDO - 2 else m0 if du == FUNDO - 2 else m2
            elif dv < FUNDO:                                   # o topo do peitoril, na luz de fora
                cor = m0 if dv == FUNDO - 1 else m2 if dv == FUNDO - 2 else m4 if dv in (2, 3) else m3
                if u >= 95 and dv < FUNDO - 2:                 # embaixo da folha aberta
                    cor = m2
            else:
                cor = fora(u, v)[:3]
                if v < V0 + 2:                                 # a verga tapa um pouco da luz
                    cor = tuple(int(x * 0.72) for x in cor)
            s.set_at((u, v), (*cor, 255))
    # o peitoril avança para dentro do quarto
    topo, frente = 119, 6
    parede = lambda u, v: velha.get_at((u, 134 + v % 20))  # noqa: E731
    for v in range(topo, topo + AVANCA + frente + 12):
        for u in range(max(6, borda.get(v, 0) + 1), 127):
            fim = 123                                          # a ponta do peitoril, encostada na parede
            dv = v - topo
            if dv < AVANCA and u <= fim - dv:
                s.set_at((u, v), m1 if dv == 0 else m4 if dv in (2, 3) else m3)
            elif AVANCA <= dv < AVANCA + frente and u <= fim - AVANCA:
                s.set_at((u, v), m4 if dv == AVANCA else m0 if dv == AVANCA + frente - 1 else m2)
            elif fim - AVANCA < u <= fim and fim - u <= dv < fim - u + frente:                     # a ponta
                s.set_at((u, v), m0 if dv == fim - u + frente - 1 or u == fim else m1)
            elif v < 134:
                s.set_at((u, v), parede(u, v))
    base = topo + AVANCA + frente
    for u in range(8, 122):                                    # sombra embaixo do peitoril, em degraus
        alto = base if u <= 116 else base - (u - 116)
        for k, f in ((range(0, 4), 0.66), (range(4, 8), 0.80), (range(8, 11), 0.91)):
            for d in k:
                if alto + d < 166 and u > borda.get(alto + d, 0):
                    escurece(s, u, alto + d, f)
    for v in range(28, topo):                                  # sombra do batente e da cortina na parede
        for u, f in ((120, 0.70), (121, 0.80), (122, 0.88), (123, 0.94)):
            escurece(s, u, v, f)
    out = desinclina(s, volta=True)
    return [out.subsurface((k * 64, k * 32, 64, H + 32)).copy() for k in (0, 1)]


if __name__ == "__main__":
    pygame.display.set_mode((1, 1))
    saida = Path(sys.argv[2]) if len(sys.argv) > 2 else PNG / "world"
    for q in VISTA:
        for k, img in enumerate(janela(q, Path(sys.argv[1]))):
            pygame.image.save(img, str(saida / f"quarto_parede_dir_janela_grande_{q}_{k}.png"))
