"""O sonho do Ronnie (ideia do Ronan, 23/12): na noite em que o síndico reclama da vaga da dona Cida de novo, ele dorme e sonha que é
herói de anime. Homenagem ao Jujutsu Kaisen com os personagens do jogo: nomes, rostos e arte são todos nossos.

As poses são do Gemini (cenas/sonhoporta, sonhodemonio, sonhocorte, sonhopose, sonhofim e sonhogato, _0.._3); os olhos azuis são os da cena da chama com outra
cor. O resto (anel, buds em órbita, cortes, destroços, kanji) é desenhado aqui em função do tempo. Quem toca é cenas_vivas.CenaViva.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from game import ui
from game.assets import ASSETS
from game.chama import (H, W, _entre, _grito, _preto_e_branco_de, _solta, _suave, _tq, brilho, camera, clarao, escurece, estrela, faiscas,
                        linhas, poeira, pose_de, raios)

VERDE, ROXO, LILAS = (96, 226, 92), (150, 62, 226), (214, 160, 255)
VERMELHO, AZUL, NEVE = (222, 40, 44), (96, 206, 255), (244, 240, 255)
ARTES = ("sonhoporta", "sonhopose", "sonhocorte", "sonhofim", "sonhogato", "sonhodemonio")

# (desenho, segundos, fala, sons)
BATIDAS = [
    ("dorme", 3.2, "(A dona Cida nem *carro* tem...)", []),
    ("toc", 2.2, "", [(0.3, "porta"), (0.62, "porta"), (0.94, "porta")]),
    ("chega", 3.0, "O motoboy. Na vaga da dona Cida. *De novo*.", []),
    ("sorri", 3.0, "Eu já falei com ele, seu Nivaldo. Ele não vai parar mais lá.", [(1.2, "coracao")]),
    ("abrem", 3.0, "Tarde demais. Eu tô de *olho* no senhor.", [(0.0, "tensao"), (1.6, "coracao"), (2.6, "coracao")]),
    ("possuido", 3.4, "O seu Nivaldo *saiu*. Quem fala agora é o *Regulamento*.", [(0.0, "grave")]),
    ("selo", 2.6, "Expansão de Domínio...", [(0.3, "coracao"), (1.5, "coracao")]),
    ("dominio", 1.4, "", [(0.0, "grave")]),
    ("santuario", 3.2, "*Assembleia Extraordinária*!", []),
    ("golpe", 1.5, "", [(0.3, "grave")]),
    ("fatia", 3.2, "", [(0.1, "explosao"), (0.75, "pedaco"), (1.15, "pedaco"), (1.55, "pedaco"), (1.95, "grave")]),
    ("joelho", 3.2, "Artigo doze: aqui só tem uma *lei*. A *minha*.", [(1.0, "coracao"), (2.4, "coracao")]),
    ("cura", 3.8, "...Só isso, seu Nivaldo?", [(1.4, "brilho")]),
    ("mascara", 3.0, "Sabe o que é, seu Nivaldo...", []),
    ("olhos", 3.8, "...nesta vaga, quem *manda* sou eu.", [(0.8, "coracao"), (1.8, "brilho")]),
    ("cortes", 3.2, "Por que não *encosta* no senhor?!", [(0.8, "pedaco"), (1.2, "pedaco"), (1.6, "pedaco"), (2.0, "pedaco")]),
    ("pose", 2.8, "Expansão de Domínio...", [(0.3, "coracao"), (1.5, "coracao")]),
    ("titulo", 1.7, "", [(0.0, "grave")]),
    ("junta", 6.0, "", [(0.2, "coracao"), (1.4, "coracao"), (2.6, "coracao"), (3.4, "grave")]),
    ("solta", 3.0, "", [(0.0, "explosao")]),
    ("negativo", 0.9, "", [(0.34, "grave")]),
    ("destroi", 6.4, "", [(0.9, "grave"), (2.4, "explosao"), (4.9, "grave")]),
    ("ruina", 3.4, "Isso... vai pra *ata*.", [(2.6, "pedaco")]),
    ("gato", 3.0, "(Que domínio... *quentinho*...)", []),
    ("acorda", 2.4, "(...e *peludo*.)", [(0.6, "miau")]),
    ("tira", 2.8, "*MINGAU*?!", []),
    ("fim", 3.6, "Amanhã eu falo com o Antonio. *De verdade*.", []),
]
SEM_BARRAS = ("titulo", "negativo", "olhos", "dominio", "golpe", "fatia")
TRILHA = {"dorme": None, "mascara": "calma", "pose": "volta", "gato": None}      # sem música até ele se levantar; com o gato, silêncio


def e_hoje(world) -> bool:
    """Teve a discussão da vaga hoje e a noite está livre: nem a demissão nem o despejo de manhã, nem outro prédio."""
    from game import despejo, roteiro
    return world.stats.get("sonho") == "hoje" and tem_arte() and not despejo.feito(world) and not despejo.devido(world) \
        and roteiro.cena_atual(world) != "demissao"


def falas(world, todas: list[str]) -> list[str]:
    """Quem pagou a taxa em vez de falar com o motoboy sonha com outra resposta."""
    if (world.stats.get("sindico") or {}).get("vaga") == "pagou":
        return ["Eu até *paguei* a taxa, seu Nivaldo." if "Eu já falei" in f else f for f in todas]
    return todas


# ---------------------------------------------------------------- peças
def tem_arte() -> bool:
    return all(pose_de(f"{a}_{n}") is not None for a in ARTES for n in range(4))


# a venda preta do Ronnie no sonho, no pixel de cada pose: ele luta vendado e só tira na hora dos olhos (Ronan, 23/12)
_PERFIL = [(228, 112), (228, 126), (225, 137), (212, 138), (205, 134), (199, 120), (185, 117), (150, 119), (110, 124), (110, 114), (150, 109), (190, 106), (212, 108)]
VENDAS = {"sonhoporta_0": _PERFIL, "sonhoporta_1": [(x - 24, y - 2) for x, y in _PERFIL], "sonhoporta_2": _PERFIL, "sonhoporta_3": _PERFIL,
          "sonhocorte_0": [(301, 132), (341, 131), (321, 149)],
          "sonhocorte_1": [(294, 178), (308, 181), (330, 181), (343, 178), (343, 190), (331, 195), (319, 193), (307, 195), (294, 190)],
          "sonhocorte_2": [(294, 153), (308, 155), (330, 155), (344, 153), (344, 166), (332, 172), (320, 169), (307, 172), (294, 166)],
          "sonhocorte_3": [(291, 87), (308, 88), (332, 88), (349, 87), (349, 100), (335, 107), (320, 104), (305, 107), (291, 100)]}


@lru_cache(maxsize=None)
def _vendado(nome: str) -> pygame.Surface | None:
    img = pose_de(nome)
    if img is None or nome not in VENDAS:
        return img
    img, pts = img.copy(), VENDAS[nome]
    pano = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(pano, (26, 26, 38), pts)
    topo = pts[8:] + pts[:1] if "porta" in nome else pts[:4 if len(pts) > 3 else 2]
    pygame.draw.lines(pano, (70, 68, 94), False, [(x, y + 2) for x, y in (topo[1:] if "porta" in nome else topo)])
    pygame.draw.polygon(pano, (8, 6, 12), pts, 1)
    if "porta" in nome:                                        # atrás da cabeça é parede: o pano só fica em cima do cabelo e da pele
        for x in range(80, 140):
            for y in range(100, 130):
                r, g, _b, _a = img.get_at((x, y))
                if g >= r:
                    pano.set_at((x, y), (0, 0, 0, 0))
    img.blit(pano, (0, 0))
    return img


def _foto(tela, nome: str, n: int, zoom: float = 1.0, foco=(0.5, 0.45)) -> None:
    img = _vendado(f"{nome}_{n}")
    camera(tela, img, zoom, foco) if img is not None else tela.fill((14, 8, 24))


@lru_cache(maxsize=None)
def _olhos_azuis(n: int) -> pygame.Surface | None:
    """O close da cena da chama com a íris de brasa trocada por azul (só o que é laranja vivo dentro dos olhos)."""
    img = pose_de(f"chama_olhos_{n}")
    if img is None or n < 3:                                   # antes de acender é o olho castanho dele
        return img
    out = img.copy()
    for cx in (166, 474):                                      # os dois olhos
        for x in range(cx - 62, cx + 63):
            for y in range(158, 246):
                r, g, b, _a = out.get_at((x, y))
                if (x - cx) ** 2 / 44 ** 2 + (y - 202) ** 2 / 40 ** 2 <= 1 and r > 110 and r - b > 70:
                    luz = max(r, g) / 255
                    out.set_at((x, y), (int(70 * luz + 150 * max(0, g - 140) / 115), int(165 * luz + 85 * max(0, g - 140) / 115), int(255 * min(1, luz * 1.08))))
    return out


@lru_cache(maxsize=None)
def _buds() -> list[list[pygame.Surface]]:
    """O topo do bud em oito giros: verde, roxo, verde..."""
    out = []
    for nome in ("bud_leitoso", "purple_haze_bud_leitoso", "green_crack_bud_leitoso"):
        p = ASSETS / "png" / "inspecao" / f"{nome}.png"
        if not p.exists():
            continue
        img = pygame.image.load(str(p)).convert_alpha()
        img = img.subsurface(img.get_bounding_rect())
        k = 66 / max(img.get_size())
        img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
        out.append([pygame.transform.rotate(img, a) for a in range(0, 360, 45)])
    return out


@lru_cache(maxsize=2)
def _kanji(cor: tuple) -> pygame.Surface | None:
    """領域展開 ("expansão de domínio"), desenhado em cenas/sonho_kanji.png: branco, pintado na hora."""
    p = ASSETS / "png" / "cenas" / "sonho_kanji.png"
    if not p.exists():
        return None
    img = pygame.image.load(str(p)).convert_alpha()
    img.fill((*cor, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def _escreve_kanji(tela, cor, x: int, y: int, escala: float = 1.0, mostra: float = 1.0) -> None:
    """Uma letra por vez, com sombra dura."""
    img, sombra = _kanji(cor), _kanji((0, 0, 0))
    if img is None:
        return
    if escala != 1.0:
        tam = (int(img.get_width() * escala), int(img.get_height() * escala))
        img, sombra = pygame.transform.scale(img, tam), pygame.transform.scale(sombra, tam)
    w = int(img.get_width() * (math.ceil(mostra * 4) / 4))
    r = (0, 0, w, img.get_height())
    x, y = x - img.get_width() // 2, y - img.get_height() // 2
    for d in ((4, 4), (-2, 0), (2, 0), (0, -2), (0, 2)):
        tela.blit(sombra, (x + d[0], y + d[1]), r)
    tela.blit(img, (x, y), r)


def bola(tela, c, raio: float, cor, t: float, miolo=(255, 255, 255)) -> None:
    """Uma esfera de energia de uma cor: halo em degraus, casca que ferve e miolo claro."""
    if raio < 2:
        return
    brilho(tela, c, raio * 2.6, cor, 0.55)
    r = random.Random(int(_tq(t) * 100) if ui.MOVIMENTO else 1)
    pts = [(c[0] + math.cos(math.tau * i / 26) * raio * r.uniform(0.94, 1.10), c[1] + math.sin(math.tau * i / 26) * raio * r.uniform(0.94, 1.10)) for i in range(26)]
    pygame.draw.polygon(tela, tuple(int(v * 0.6) for v in cor), pts)
    pygame.draw.circle(tela, cor, c, raio * 0.86)
    pygame.draw.circle(tela, tuple(min(255, v + 70) for v in cor), (c[0] - raio * 0.12, c[1] - raio * 0.12), raio * 0.58)
    pygame.draw.circle(tela, miolo, (c[0] - raio * 0.2, c[1] - raio * 0.2), raio * 0.26)


def _anel(tela, c, raio: float, t: float, frente: bool) -> None:
    """Meia volta do anel inclinado, metade verde e metade roxa, em blocos que correm."""
    for k, (cor, esp) in enumerate(((ROXO, 16), (VERDE, 9), (NEVE, 3))):
        for i in range(48):
            a = math.tau * i / 48 + _tq(t) * 2.4
            if (math.sin(a) > 0) != frente:
                continue
            q = cor if k == 2 or (i // 6) % 2 == k % 2 else (VERDE if cor == ROXO else ROXO)
            p = [(c[0] + math.cos(b) * raio * 2.05, c[1] + math.sin(b) * raio * 0.50 + math.cos(b) * raio * 0.36) for b in (a, a + math.tau / 46)]
            pygame.draw.line(tela, q, *p, esp if raio > 40 else max(1, esp // 2))


def gorila(tela, c, raio: float, t: float, buds: float = 1.0, longe: float = 999.0) -> None:
    """O Gorila Roxo: núcleo escuro que engole a luz, casca verde e roxa, o anel e os buds em órbita."""
    if raio < 3:
        return
    c = (int(c[0]), int(c[1]))
    brilho(tela, c, raio * 3.2, ROXO, 0.75)
    brilho(tela, (c[0] - raio * 0.5, c[1]), raio * 2.2, VERDE, 0.35)
    todos, lista = _buds(), []
    n = int(18 * buds)
    for i in range(n):                                          # espiral: entram de longe e ficam na órbita
        a = i * 2.399 + _tq(t) * (1.5 + 0.35 * (i % 4))
        d = raio * (1.8 + 0.5 * (i % 3)) + 420 * (1 - _solta(_entre(buds * 18 - i, 0, 6)))
        d = min(d, longe) if buds >= 1 else d                  # `longe`: a órbita não passa por cima do Ronnie
        lista.append((math.sin(a), i, c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * 0.36 + math.cos(a) * d * 0.17))
    lista.sort()

    def poe(atras: bool) -> None:
        for prof, i, x, y in lista:
            if (prof < 0) == atras and todos:
                img = todos[i % len(todos)][int(_tq(t) * 8 + i * 3) % 8]
                z = (0.75 + 0.35 * prof) * max(0.7, min(1.5, raio / 60))
                if abs(z - 1) > 0.05:
                    img = pygame.transform.scale(img, (max(1, int(img.get_width() * z)), max(1, int(img.get_height() * z))))
                if atras:
                    img = img.copy()
                    img.fill((150, 120, 190, 255), special_flags=pygame.BLEND_RGBA_MULT)
                tela.blit(img, img.get_rect(center=(int(x), int(y))))
    poe(True)
    _anel(tela, c, raio, t, False)
    r = random.Random(int(_tq(t) * 100) if ui.MOVIMENTO else 1)
    for cor, k, lado in ((VERDE, 1.12, -1), (ROXO, 1.08, 1), (LILAS, 0.92, 1)):
        pts = [(c[0] + lado * raio * 0.05 + math.cos(math.tau * i / 30) * raio * k * r.uniform(0.95, 1.07),
                c[1] + math.sin(math.tau * i / 30) * raio * k * r.uniform(0.95, 1.07)) for i in range(30)]
        pygame.draw.polygon(tela, cor, pts)
    pygame.draw.circle(tela, (46, 12, 78), c, raio * 0.86)
    pygame.draw.circle(tela, (12, 4, 24), c, raio * 0.68)
    for i in range(5):                                          # raios presos dentro do núcleo
        a, p = r.uniform(0, math.tau), [c]
        for j in range(1, 5):
            a += r.uniform(-0.6, 0.6)
            p.append((c[0] + math.cos(a) * raio * 0.2 * j, c[1] + math.sin(a) * raio * 0.2 * j))
        pygame.draw.lines(tela, VERDE if i % 2 else LILAS, False, p, 2)
    _anel(tela, c, raio, t, True)
    poe(False)


@lru_cache(maxsize=1)
def _possuido() -> pygame.Surface | None:
    """O síndico tomado: as marcas pretas pintadas em cima da pose dos olhos, no pixel dela."""
    img = pose_de("sonhoporta_3")
    if img is None:
        return None
    img = img.copy()
    for pts in MARCAS:
        for (x1, y1, e1), (x2, y2, e2) in zip(pts, pts[1:]):
            n = max(abs(x2 - x1), abs(y2 - y1), 1)
            for k in range(n + 1):
                x, y, e = x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n, e1 + (e2 - e1) * k / n
                img.fill((22, 8, 14), (round(x - e / 2), round(y - e / 2), max(1, round(e)), max(1, round(e))))
    return img


# riscos (x, y, grossura) no rosto e nos antebraços da pose sonhoporta_3
MARCAS = (((401, 167, 2), (405, 170, 4), (410, 168, 2)), ((403, 175, 2), (407, 179, 3), (411, 180, 2)),   # as bochechas
          ((455, 169, 2), (463, 170, 4), (471, 162, 2)), ((455, 177, 2), (463, 179, 4), (470, 172, 2)),
          ((431, 187, 4), (431, 197, 2)), ((417, 188, 2), (423, 194, 3)), ((445, 188, 2), (439, 194, 3)),  # o queixo
          ((352, 296, 3), (362, 312, 4)), ((361, 288, 3), (371, 304, 4)),                                 # os antebraços
          ((523, 304, 4), (531, 289, 3)), ((513, 308, 4), (520, 294, 3)))


# os talhos no corpo dele, na pose do joelho: (x1, y1, x2, y2)
FERIDAS = ((266, 208, 281, 219), (262, 238, 276, 230), (257, 276, 268, 284), (374, 196, 388, 209), (366, 228, 384, 222), (334, 197, 342, 201),
           (300, 206, 312, 214), (330, 246, 344, 238))


def feridas(tela, quanto: float) -> None:
    """Cortes finos de desenho animado; `quanto` vai a 0 e eles se fecham."""
    for x1, y1, x2, y2 in FERIDAS:
        x, y = x1 + (x2 - x1) * quanto, y1 + (y2 - y1) * quanto
        if quanto > 0.05:
            pygame.draw.line(tela, (110, 10, 18), (x1, y1 + 1), (x, y + 1), 2)
            pygame.draw.line(tela, (232, 48, 48), (x1, y1), (x, y))


def fatia(tela, talhos) -> None:
    """Corta a TELA: cada talho (x, y, ângulo, quanto) divide o quadro numa reta e escorrega um lado sobre o outro."""
    for x, y, ang, quanto in talhos:
        dx, dy = math.cos(ang), math.sin(ang)
        a, b = (x - dx * 900, y - dy * 900), (x + dx * 900, y + dy * 900)
        lado = [a, b, (b[0] - dy * 900, b[1] + dx * 900), (a[0] - dy * 900, a[1] + dx * 900)]
        parte = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.polygon(parte, (255, 255, 255, 255), lado)
        parte.blit(tela, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        pygame.draw.polygon(tela, (10, 2, 6), lado)
        tela.blit(parte, (round(dx * quanto), round(dy * quanto)))
        pygame.draw.line(tela, (10, 2, 6), a, b, 3)


def risco(tela, x, y, ang, idade: float, dura: float = 0.35) -> None:
    """O corte passando: uma lâmina branca de ponta a ponta que afina e some."""
    if not 0 <= idade < dura:
        return
    k, dx, dy = 1 - idade / dura, math.cos(ang), math.sin(ang)
    for cor, e in ((VERMELHO, 9 * k + 2), (NEVE, 5 * k + 1)):
        pygame.draw.polygon(tela, cor, [(x - dx * 700, y - dy * 700), (x - dy * e, y + dx * e), (x + dx * 700, y + dy * 700), (x + dy * e, y - dx * e)])


TALHOS = ((300, 120, 0.42, 10), (350, 210, -0.5, -12), (330, 160, 1.15, 9), (310, 250, 0.08, -14), (360, 90, -0.95, 8))


def cortes(tela, t: float, semente: int = 4) -> None:
    """Os cortes do síndico: riscos brancos que rasgam a tela e param numa parede invisível em volta do Ronnie."""
    r = random.Random(semente)
    for i in range(16):
        ini, y0 = 0.2 + i * 0.12, r.uniform(20, 300)
        idade = t - ini
        inclina = r.uniform(-0.55, 0.55)
        if not 0 <= idade < 0.5:
            continue
        fim = 300 + 14 * math.sin(i * 2.1)                     # nunca passa daqui: é onde ele está
        x = W - (W - fim) * _solta(_entre(idade, 0, 0.12))
        esp = 5 * (1 - idade / 0.5)
        a, b = (W, y0 + inclina * (W - fim)), (x, y0 + inclina * (x - fim))
        pygame.draw.polygon(tela, VERMELHO, [a, (b[0], b[1] - esp - 1), (b[0], b[1] + esp + 1)])
        pygame.draw.polygon(tela, NEVE, [a, (b[0], b[1] - esp / 2), (b[0], b[1] + esp / 2)])
        if idade > 0.1:                                        # a parede ondula onde o corte bateu
            for k in (0, 1):
                raio = int(10 + 60 * (idade - 0.1) + 9 * k)
                pygame.draw.arc(tela, AZUL if k else NEVE, (int(fim) - raio, int(y0) - raio, raio * 2, raio * 2), -1.4, 1.4, 2)


def destrocos(tela, t: float, forca: float, c) -> None:
    """Blocos de parede, tacos e papéis sugados para a esfera."""
    r = random.Random(91)
    for i in range(int(46 * forca)):
        v, fase, a = r.uniform(0.5, 1.1), r.random(), r.uniform(0, math.tau)
        vida = (t * v + fase) % 1.0
        d, z = 430 * (1 - vida) ** 0.8, r.uniform(5, 17) * (1 - 0.7 * vida)
        x, y = c[0] + math.cos(a + vida * 1.4) * d, c[1] + math.sin(a + vida * 1.4) * d * 0.7
        cor = ((108, 126, 100), (150, 96, 60), (84, 58, 44), (206, 196, 170))[i % 4]
        g = t * r.uniform(2, 6) + i
        p = [(x + z * e * math.cos(g + b), y + z * e * math.sin(g + b)) for b, e in ((0, 1), (1.5, .75), (2.9, 1), (4.4, .8))]
        pygame.draw.polygon(tela, cor, p)
        pygame.draw.polygon(tela, tuple(v // 3 for v in cor), p, 1)


# ---------------------------------------------------------------- as batidas
@lru_cache(maxsize=1)
def _cama() -> pygame.Surface | None:
    from game import procedural
    imgs = procedural.cama_dormindo()
    return pygame.transform.scale_by(imgs[0], 3) if imgs else None


def _mascara(tela, zoom: float, foco, sobe: float) -> None:
    """A venda preta na pose de frente: cobre os olhos e, com `sobe`, sai por cima da cabeça. Desenhada nas medidas da pose, com a mesma câmera."""
    w, h = W / zoom, H / zoom
    x0, y0 = min(max(foco[0] * W - w / 2, 0), W - w), min(max(foco[1] * H - h / 2, 0), H - h)
    y = 88 - 27 * sobe
    p = [(278, y + 3), (300, y - 1), (340, y - 1), (362, y + 3), (362, y + 12), (348, y + 19), (328, y + 18), (320, y + 13), (312, y + 18),
         (292, y + 19), (278, y + 12)]
    q = [((x - x0) * zoom, (b - y0) * zoom) for x, b in p]
    pygame.draw.polygon(tela, (24, 24, 34), q)
    pygame.draw.lines(tela, (66, 64, 88), False, [(a, b + 3) for a, b in q[:4]], 2)
    pygame.draw.polygon(tela, (6, 5, 10), q, 2)


MAO, PEITO_SINDICO = (330, 150), (455, 150)


def quadro(tela, nome: str, t: float, d: float) -> None:
    """Desenha um instante do sonho."""
    if nome == "dorme":                                        # a cama flutua num escuro roxo: ele está pegando no sono
        tela.fill((14, 9, 28))
        k = _suave(_entre(t, 1.0, d))
        raios(tela, (W / 2, H / 2), t, 10, (70, 34, 120), 0.35 * k, 0.12)
        img = _cama()
        if img is not None:
            tela.blit(img, img.get_rect(center=(W // 2, H // 2 - 14)))
        escurece(tela, 1 - 0.45 * k, (214, 196, 255))
        poeira(tela, t)
        escurece(tela, 1 - _entre(t, d - 0.5, d))
    elif nome == "toc":
        _foto(tela, "corredor", 0) if pose_de("corredor_0") else camera(tela, pose_de("corredor") or tela, 2.0, (0.18, 0.55))
        escurece(tela, 0.75, (214, 170, 255))
        for i, q in enumerate((0.3, 0.62, 0.94)):
            if q <= t < q + 0.75:
                _grito(tela, "TOC", (170, 330, 500)[i], (110, 170, 230)[i], 5, t, (246, 236, 210))
    elif nome == "chega":
        _foto(tela, "sonhoporta", 0)
        escurece(tela, 0.85, (224, 206, 255))
    elif nome == "sorri":
        _foto(tela, "sonhoporta", 0 if t < 1.2 else 1)
        escurece(tela, 0.85, (224, 206, 255))
    elif nome == "abrem":
        _foto(tela, "sonhoporta", 1 if t < 0.5 else 2)
        if t >= 0.5:
            clarao(tela, 0.7 * (1 - _entre(t, 0.5, 0.9)), VERMELHO)
        if t > 1.6:                                            # corta para o rosto dele
            _foto(tela, "sonhoporta", 2, 2.6, (0.67, 0.36))
            linhas(tela, (W / 2, H * 0.45), t, 34, 250, (60, 6, 10), 3)
    elif nome == "possuido":                                   # as marcas aparecem com um clarão
        if t < 0.35:
            _foto(tela, "sonhoporta", 3, 2.9, (0.68, 0.38))
        else:
            _foto(tela, "sonhodemonio", 0, 1.5, (0.5, 0.34))
        linhas(tela, (W / 2, H * 0.45), t, 40, 240, (70, 4, 10), 3)
        faiscas(tela, t, 40, 9, VERMELHO, 260)
        clarao(tela, 0.9 * (1 - _entre(t, 0.35, 0.7)) if t >= 0.35 else 0, VERMELHO)
    elif nome == "selo":                                       # o sinal de mão, com o santuário subindo atrás
        _foto(tela, "sonhodemonio", 1)
        k = _suave(_entre(t, 0, 1.6))
        escurece(tela, 0.45 + 0.55 * k, (255, 200, 200))
        faiscas(tela, t, 50, 12, (255, 120, 60), 140)
        brilho(tela, (320, 236), 60 + 40 * k, VERMELHO, 0.3 * k)
    elif nome == "dominio":                                    # a cartela dele: vermelha
        tela.fill((14, 2, 4))
        raios(tela, (W / 2, H / 2), t, 16, (150, 16, 20), 0.6, -0.3)
        _escreve_kanji(tela, (255, 74, 66), W // 2, H // 2, 1.0, _entre(t, 0, 0.4))
        clarao(tela, 0.8 * (1 - _entre(t, 0, 0.2)), VERMELHO)
    elif nome == "santuario":
        _foto(tela, "sonhodemonio", 3)
        faiscas(tela, t, 44, 12, (255, 120, 60), 120)
        clarao(tela, 1 - _entre(t, 0, 0.4), VERMELHO)
    elif nome == "golpe":                                      # preto, um fio branco, e o corredor inteiro sai do lugar
        _foto(tela, "sonhodemonio", 2)
        if t < 0.3:
            escurece(tela, 0.25, (255, 120, 120))
        else:
            fatia(tela, [(*q[:3], q[3] * _solta(_entre(t, 0.42, 0.7))) for q in TALHOS[:3]])
        for i, q in enumerate(TALHOS[:3]):
            risco(tela, *q[:3], t - 0.3 - 0.06 * i)
    elif nome == "fatia":                                      # ele se defende e a tela é cortada em cima dele
        _foto(tela, "sonhocorte", 0)
        escurece(tela, 0.85, (255, 200, 200))
        ritmo = (0.1, 0.75, 1.15, 1.55, 1.95)
        destrocos(tela, t, 0.5, (W / 2, H / 2))
        fatia(tela, [(*q[:3], q[3] * _solta(_entre(t, r + 0.08, r + 0.3))) for q, r in zip(TALHOS, ritmo) if t > r + 0.08])
        for q, r in zip(TALHOS, ritmo):
            risco(tela, *q[:3], t - r)
        clarao(tela, 0.7 * (1 - _entre(t, 0.1, 0.3)) if t >= 0.1 else 0, VERMELHO)
        escurece(tela, 1 - _entre(t, d - 0.25, d))
    elif nome == "joelho":
        _foto(tela, "sonhocorte", 1)
        feridas(tela, 1)
        escurece(tela, 0.8 * _entre(t, 0, 0.5) + 0.05, (255, 196, 196))
        poeira(tela, t, 40)
    elif nome == "cura":
        _foto(tela, "sonhocorte", 2 if t < 2.6 else 3)
        k = _suave(_entre(t, 1.2, 2.6))
        if t < 2.6:
            feridas(tela, 1 - _entre(t, 1.4, 2.4))
        brilho(tela, (W / 2, H * 0.55), 230 * k, AZUL, 0.35 * k)
        if t >= 1.4:
            faiscas(tela, t, 60, 33, AZUL, 150, 320, 200)
        clarao(tela, 0.7 * (1 - _entre(t, 2.6, 3.0)) if t >= 2.6 else 0, AZUL)
    elif nome == "cortes":
        img = _possuido() if t >= 0.6 else pose_de("sonhodemonio_2")
        tela.blit(img, (0, 0)) if img is not None else tela.fill((14, 8, 24))
        cortes(tela, t - 0.6)
        if ui.MOVIMENTO and 0.6 < t < 2.5 and int(t / 0.12) % 3 == 0:
            clarao(tela, 0.12)
    elif nome == "mascara":                                    # ele puxa a venda, que sai por cima
        _foto(tela, "sonhopose", 0 if t < 1.7 else 1, 1.6, (0.44, 0.24))
        _mascara(tela, 1.6, (0.44, 0.24), 5 * _suave(_entre(t, 1.3, 1.95)))
        if t >= 1.7:
            clarao(tela, 0.6 * (1 - _entre(t, 1.7, 2.1)), AZUL)
            faiscas(tela, t, 20, 13, AZUL, 80)
    elif nome == "olhos":
        n = 0 if t < 0.8 else 1 if t < 1.8 else 3
        img = _olhos_azuis(n)
        camera(tela, img, 1.0) if img is not None else tela.fill((10, 14, 30))
        escurece(tela, 0.62 if n < 3 else 1.0, (200, 220, 255))
        if n == 3:
            acende = _solta(_entre(t, 1.8, 2.4))
            for x in (166, 474):
                brilho(tela, (x, 202), 150 * acende + 10 * math.sin(_tq(t) * 9), AZUL, 0.42)
                estrela(tela, x + 12, 190, (26 + 8 * math.sin(_tq(t) * 11)) * acende)
            faiscas(tela, t, 46, 17, AZUL, 170)
            clarao(tela, 0.9 * (1 - _entre(t, 1.8, 2.2)), AZUL)
    elif nome == "pose":
        _foto(tela, "sonhopose", 2, 1.5, (0.5, 0.28))
        k = _entre(t, 0, d)
        brilho(tela, (120, 330), 200 + 90 * k, VERDE, 0.30 + 0.25 * k)
        brilho(tela, (520, 330), 200 + 90 * k, ROXO, 0.35 + 0.35 * k)
        faiscas(tela, t, 26, 21, VERDE, 130, 130, 260)
        faiscas(tela, t, 26, 22, LILAS, 130, 510, 260)
    elif nome == "titulo":                                     # tela preta, kanji estourado
        tela.fill((8, 3, 16))
        raios(tela, (W / 2, H / 2), t, 16, ROXO, 0.5, 0.3)
        linhas(tela, (W / 2, H / 2), t, 56, 250, (60, 24, 100), 9)
        _escreve_kanji(tela, NEVE, W // 2, H // 2, 1.0, _entre(t, 0, 0.4))
        clarao(tela, 0.8 * (1 - _entre(t, 0, 0.2)), LILAS)
    elif nome == "junta":
        tela.fill((10, 5, 20))
        c, k = (W // 2, H // 2 - 8), _suave(_entre(t, 1.6, 3.4))
        raios(tela, c, t, 14, (60, 30, 110), 0.6, 0.35)
        if t < 3.4:                                            # verde de um lado, roxo do outro, até bater
            cresce = 26 + 26 * _solta(_entre(t, 0, 1.4))
            for lado, cor in ((-1, VERDE), (1, ROXO)):
                a = t * 2.2 * k
                bola(tela, (c[0] + lado * 215 * (1 - k) * math.cos(a), c[1] + lado * 60 * math.sin(a) * (1 - k)), cresce, cor, t)
            faiscas(tela, t, 30, 31, VERDE, 150, 150, 260)
            faiscas(tela, t, 30, 32, LILAS, 150, 490, 260)
        else:
            linhas(tela, c, t, 40, 260, (92, 46, 150), 11)
            gorila(tela, c, 34 + 58 * _solta(_entre(t, 3.4, 5.6)), t, _entre(t, 3.5, 5.6))
            clarao(tela, 1 - _entre(t, 3.4, 3.8), LILAS)
    elif nome == "solta":
        _foto(tela, "sonhopose", 3, 1.35, (0.46, 0.3))
        linhas(tela, (W / 2, H * 0.42), t, 60, 215, LILAS, 15)
        faiscas(tela, t, 50, 41, VERDE, 380)
        faiscas(tela, t, 50, 42, LILAS, 380)
        _grito(tela, "GORILA ROXO!", W // 2, H - 62, 6, t, LILAS)
        clarao(tela, 0.95 * (1 - _entre(t, 0, 0.35)), LILAS)
    elif nome == "negativo":
        f = 0 if t < 0.34 or not ui.MOVIMENTO else 1 if t < 0.64 else 2
        img = _preto_e_branco_de("sonhopose_3")
        tela.fill((255, 255, 255))
        if img is not None:
            camera(tela, img, 1.35, (0.46, 0.3))
        linhas(tela, (W / 2, H * 0.42), 0.0, 70, 200, (0, 0, 0), 51)
        if f:
            inv = pygame.Surface((W, H))
            inv.fill((255, 255, 255))
            inv.blit(tela, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            tela.blit(inv, (0, 0))
        if f == 2:
            tela.fill(LILAS, special_flags=pygame.BLEND_RGB_MULT)
    elif nome == "destroi":                                    # a esfera sai da mão dele, cresce e apaga o corredor
        n = 0 if t < 0.9 else 1 if t < 2.4 else 2
        _foto(tela, "sonhofim", n)
        k = _entre(t, 0.2, 4.6)
        c = (MAO[0] + (PEITO_SINDICO[0] + 25 - MAO[0]) * _suave(k), MAO[1] + 10 * math.sin(t * 5))
        raio = 14 + 34 * _entre(t, 0.2, 2.4) + 62 * _suave(_entre(t, 2.4, 4.6)) + 520 * _entre(t, 4.9, 6.0) ** 2
        escurece(tela, 0.62, (206, 180, 255))                  # a esfera engole a luz do corredor
        if n:
            linhas(tela, c, t, 34, 210, (150, 96, 220), 19)
            destrocos(tela, t, (0.35, 1.0)[n - 1], c)
        gorila(tela, c, min(raio, 330), t, 1.0, c[0] - 195)
        for q in (0.9, 2.4):
            clarao(tela, 0.8 * (1 - _entre(t, q, q + 0.3)) if t >= q else 0, LILAS)
        clarao(tela, _entre(t, 5.3, 6.0))
    elif nome == "ruina":
        _foto(tela, "sonhofim", 3)
        poeira(tela, t, 60)
        faiscas(tela, t, 14, 61, LILAS, 40)
        clarao(tela, 1 - _entre(t, 0, 0.9))
    else:                                                      # corte seco: de manhã, com o gato
        _foto(tela, "sonhogato", {"gato": 0, "acorda": 1, "tira": 2, "fim": 3}[nome])
        poeira(tela, t, 14)
