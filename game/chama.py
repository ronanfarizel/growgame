"""A cena da chama (ideia do Ronan, 22/12): depois da delegacia, o Ronnie sentado num colchão velho no quartinho da borracharia
tira do bolso a última semente de Santa Marta, e ela acende alguma coisa nele. Estilo shounen, com personagem e desenho nossos.

As poses são do Gemini (cenas/chama_<pose>_<n>.png, 640x360); o resto é desenhado aqui, em função do tempo: câmera, fogo, aura,
raios, linhas de velocidade, faíscas, quadro de impacto. Nada guarda estado entre quadros: `Quadro(batida, t)` sai sempre igual, e
dá para revisar qualquer instante (tools/ver_chama.py). O fogo e a aura andam a 12 quadros por segundo, como em anime, e a câmera
a 60. Com Movimento reduzido não tem tremor, clarão nem linhas piscando.

E passa para a próxima batida, Esc pula tudo. No fim a semente vai para o inventário (despejo.dar_semente).
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from game import ui
from game.config import ASSETS, INTERNAL_H as H, INTERNAL_W as W
from game.historia import legenda
from game.scenes import Scene

MEIO_W, MEIO_H = W // 2, H // 2           # o fogo e a luz são desenhados na metade e ampliados: pixel grande, custo baixo
PASSO = 1 / 12                            # o ritmo do desenho dos efeitos
FOGO = ((122, 24, 20), (214, 62, 22), (246, 138, 32), (255, 214, 92), (255, 248, 214))
OURO, BRANCO, NOITE = (255, 206, 84), (255, 250, 230), (10, 8, 18)

# (desenho, segundos, fala, sons [(quando, nome)]). {saldo} = o que falta da multa.
BATIDAS = [
    ("sozinho", 5.0, "Sete dias. Emprego, apartamento, dinheiro. *Tudo*.", []),
    ("divida", 4.8, "{saldo}", []),
    ("bolso", 4.4, "...Pera. Tem alguma coisa no meu bolso.", [(1.2, "pedaco")]),
    ("punho_fechado", 4.8, "\"Pro caso de precisar, meu filho. É a *última*.\" Dona Marta...", [(0.4, "coracao"), (2.6, "coracao")]),
    ("abre", 5.0, "Uma semente. *Santa Marta*.", [(0.4, "pedaco"), (2.6, "brilho")]),
    ("semente", 6.0, "Pequena desse jeito. E não tá nem aí pro tamanho do tombo.",
     [(0.2, "coracao"), (1.4, "coracao"), (2.5, "coracao"), (3.5, "coracao"), (4.4, "coracao"), (5.2, "coracao")]),
    ("rosto", 3.4, "", [(0.3, "brilho")]),
    ("olhos", 6.0, "Levaram o apartamento. Levaram o dinheiro.", [(1.0, "coracao"), (2.4, "coracao"), (3.6, "coracao"), (4.6, "chama")]),
    ("explode", 4.0, "Mas *isso aqui* ninguém leva!", [(0.0, "chama"), (1.6, "chama")]),
    ("punho", 3.0, "", [(2.1, "tensao")]),
    ("impacto", 0.9, "", [(0.0, "impacto")]),
    ("levanta", 6.6, "Um pé. É só disso que eu preciso: *um pé*.", [(1.6, "impacto"), (3.2, "impacto"), (4.9, "impacto"), (5.55, "chama")]),
    ("heroi", 4.2, "Pode anotar aí, Seu Nivaldo...", [(0.0, "chama")]),
    ("grito", 5.6, "EU VOU VOLTAR *COM TUDO*!", [(0.0, "impacto"), (1.8, "chama")]),
    ("vizinho", 5.2, "\"Ô de cima! São *três da manhã*!\"", [(0.3, "porta"), (0.62, "porta"), (0.94, "porta")]),
    ("fim", 3.6, "...Foi mal, Marcão.", []),
]
TRILHA = {"sozinho": "calma", "impacto": "volta", "vizinho": None}        # em que batida a música entra, troca ou corta
CHEIAS = ("colchao", "mao", "olhos")        # poses de tela cheia; as outras são recortadas
ACENDE = 2.6                               # em `abre`: quando a semente deixa de ser comum
RAPIDO = 0.25                             # E antes disso não pula: a batida acabou de entrar


# ---------------------------------------------------------------- arte
@lru_cache(maxsize=None)
def pose(nome: str, n: int = 0) -> pygame.Surface | None:
    p = ASSETS / "png" / "cenas" / f"chama_{nome}_{n}.png"
    if not p.exists():
        return None
    img = pygame.image.load(str(p))
    return img.convert() if nome in CHEIAS else img.convert_alpha()


@lru_cache(maxsize=None)
def pose_de(arquivo: str) -> pygame.Surface | None:
    """Uma pose de tela cheia de outra cena (game/cenas_vivas.py)."""
    p = ASSETS / "png" / "cenas" / f"{arquivo}.png"
    return pygame.image.load(str(p)).convert() if p.exists() else None


@lru_cache(maxsize=None)
def _preto_e_branco_de(arquivo: str) -> pygame.Surface | None:
    img = pose_de(arquivo)
    if img is None:
        return None
    claro = pygame.mask.from_threshold(pygame.transform.grayscale(img), (255, 255, 255), (150, 150, 150, 255))
    return claro.to_surface(pygame.Surface(img.get_size()), setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))


@lru_cache(maxsize=None)
def _silhueta(nome: str, n: int) -> tuple[pygame.mask.Mask, list[tuple[int, int]]]:
    m = pygame.mask.from_surface(pose(nome, n), 127)
    partes = m.connected_components(200)
    m = max(partes, key=lambda c: c.count()) if partes else m
    return m, m.outline(5)


@lru_cache(maxsize=None)
def _preto_e_branco(nome: str, n: int) -> pygame.Surface:
    """O quadro de impacto: só preto e branco, com a luz virando papel."""
    img = pose(nome, n)
    cinza = pygame.transform.grayscale(img)
    claro = pygame.mask.from_threshold(cinza, (255, 255, 255), (72, 72, 72, 255))
    out = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    corpo = pygame.mask.from_surface(img, 127)
    corpo.to_surface(out, setcolor=(0, 0, 0, 255), unsetcolor=(0, 0, 0, 0))
    claro.overlap_mask(corpo, (0, 0)).to_surface(out, setcolor=(255, 255, 255, 255), unsetcolor=None)
    return out


# ---------------------------------------------------------------- tempo e movimento
def _tq(t: float) -> float:
    """O tempo dos efeitos: de 12 em 12 quadros por segundo (4 com Movimento reduzido)."""
    p = PASSO if ui.MOVIMENTO else 0.25
    return int(t / p) * p


def _entre(t: float, a: float, b: float) -> float:
    return max(0.0, min(1.0, (t - a) / (b - a)))


def _suave(x: float) -> float:
    return x * x * (3 - 2 * x)


def _solta(x: float) -> float:
    """Sai rápido e freia (chegada de câmera)."""
    return 1 - (1 - x) ** 3


def _ruido(i: float, t: float) -> float:
    """0 a 1, contínuo no tempo: a altura das línguas de fogo."""
    return 0.5 + 0.25 * math.sin(i * 1.7 + t * 9.1) + 0.15 * math.sin(i * 3.9 - t * 13.7) + 0.10 * math.sin(i * 0.6 + t * 5.3)


def tremor(t: float, forca: float) -> tuple[int, int]:
    if not ui.MOVIMENTO or forca <= 0:
        return 0, 0
    r = random.Random(int(t * 30))
    return round(r.uniform(-forca, forca)), round(r.uniform(-forca, forca))


def camera(tela, img, zoom: float = 1.0, foco=(0.5, 0.5), treme=(0, 0)) -> None:
    """A imagem com zoom em volta de um ponto (0 a 1), sem nunca mostrar a borda."""
    w, h = W / zoom, H / zoom
    x = max(0.0, min(W - w, foco[0] * W - w / 2 - treme[0] / zoom))
    y = max(0.0, min(H - h, foco[1] * H - h / 2 - treme[1] / zoom))
    recorte = img.subsurface((int(x), int(y), max(1, int(w)), max(1, int(h))))
    tela.blit(pygame.transform.scale(recorte, (W, H)), (0, 0))


def sprite(tela, nome: str, n: int, zoom: float = 1.0, dx: int = 0, dy: int = 0, pb: bool = False) -> None:
    """A pose recortada, ampliada a partir do meio da base."""
    img = _preto_e_branco(nome, n) if pb else pose(nome, n)
    if zoom != 1.0:
        img = pygame.transform.scale(img, (int(W * zoom), int(H * zoom)))
    tela.blit(img, ((W - img.get_width()) // 2 + dx, H - img.get_height() + dy))


# ---------------------------------------------------------------- luz, fogo e linhas
def _camada() -> pygame.Surface:
    return pygame.Surface((MEIO_W, MEIO_H))


def _soma(tela, s, forca: float = 1.0) -> None:
    if forca < 1.0:
        k = max(0, int(255 * forca))
        s.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    tela.blit(pygame.transform.scale(s, (W, H)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def escurece(tela, k: float, cor=(255, 255, 255)) -> None:
    """Multiplica a tela: k = quanto sobra de luz (0 a 1), puxando para a cor."""
    tela.fill(tuple(max(0, min(255, int(c * k))) for c in cor), special_flags=pygame.BLEND_RGB_MULT)


def clarao(tela, forca: float, cor=BRANCO) -> None:
    if ui.MOVIMENTO and forca > 0.01:
        k = min(1.0, forca)
        tela.fill(tuple(int(c * k) for c in cor), special_flags=pygame.BLEND_RGB_ADD)


def brilho(tela, centro, raio: float, cor=OURO, forca: float = 1.0) -> None:
    """Halo em degraus, sem degradê liso: combina com o pixel."""
    s = _camada()
    c = (int(centro[0]) // 2, int(centro[1]) // 2)
    for k in range(6, 0, -1):
        f = (1 - k / 7) ** 1.6
        pygame.draw.circle(s, tuple(int(v * f) for v in cor), c, max(1, int(raio / 2 * k / 6)))
    _soma(tela, s, forca)


def raios(tela, centro, t: float, n: int = 14, cor=OURO, forca: float = 0.35, giro: float = 0.25) -> None:
    s = _camada()
    cx, cy = centro[0] / 2, centro[1] / 2
    for i in range(n):
        a = math.tau * i / n + t * giro * (1 if ui.MOVIMENTO else 0)
        larg = (0.05 + 0.05 * _ruido(i * 2.3, t * 0.25)) * 14 / n
        p = [(cx, cy)] + [(cx + 420 * math.cos(a + d), cy + 420 * math.sin(a + d)) for d in (-larg, larg)]
        pygame.draw.polygon(s, cor, p)
    _soma(tela, s, forca)


def linhas(tela, centro, t: float, n: int = 60, dentro: float = 150, cor=BRANCO, semente: int = 0) -> None:
    """Linhas de velocidade: cunhas da borda para o centro, trocadas a cada desenho."""
    r = random.Random(int(_tq(t) * 100) * (1 if ui.MOVIMENTO else 0) + semente)
    for i in range(n):
        a = math.tau * (i + r.random()) / n
        ini = dentro * r.uniform(0.9, 1.7)
        meia = r.uniform(0.004, 0.016)
        ponta = (centro[0] + ini * math.cos(a) * 1.35, centro[1] + ini * math.sin(a))
        fora = [(centro[0] + 800 * math.cos(a + d), centro[1] + 800 * math.sin(a + d)) for d in (-meia, meia)]
        pygame.draw.polygon(tela, cor, [ponta, *fora])


def _lingua(x: float, y: float, larg: float, alt: float, curva: float) -> list[tuple[float, float]]:
    """Uma língua de fogo: barriga redonda embaixo, cintura e ponta que dobra para o lado do vento."""
    m = larg / 2
    return [(x - m, y), (x - m * 1.04, y - alt * 0.16), (x - m * 0.82 + curva * 0.10, y - alt * 0.36), (x - m * 0.34 + curva * 0.30, y - alt * 0.60),
            (x - m * 0.10 + curva * 0.62, y - alt * 0.80), (x + curva * 1.15, y - alt), (x + m * 0.26 + curva * 0.62, y - alt * 0.74),
            (x + m * 0.62 + curva * 0.24, y - alt * 0.50), (x + m * 0.96 + curva * 0.05, y - alt * 0.26), (x + m, y)]


def fogo(tela, t: float, altura: float, base: int = H, semente: float = 0.0, cores=FOGO) -> None:
    """A parede de fogo que sobe da base: camadas de línguas curvas, da vermelha à branca."""
    if altura <= 2:
        return
    tq = _tq(t)
    s = pygame.Surface((MEIO_W, MEIO_H), pygame.SRCALPHA)
    b = base / 2 + 2
    for k, cor in enumerate(cores):
        alt, passo = altura / 2 * (1 - 0.19 * k), 34 - 3 * k
        s.fill(cor, (0, int(b - alt * 0.22), MEIO_W, MEIO_H))
        anda = tq * 14 * (1 if k % 2 else -1)
        i0 = int(-anda // passo) - 1
        for i in range(i0, i0 + MEIO_W // passo + 4):              # i acompanha a língua: ela anda sem trocar de forma
            v = _ruido(i * 2.31 + k * 2.1 + semente, tq)
            grande = 1.25 if (i * 7 + k) % 3 == 0 else 0.8
            _p = _lingua(i * passo + anda, b, passo * 1.45 * (0.8 + 0.4 * v), alt * (0.35 + 0.80 * v) * grande + 2,
                         passo * 0.55 * math.sin(tq * 5 + i * 1.9 + k))
            pygame.draw.polygon(s, cor, _p)
    r = random.Random(int(semente * 10) + 5)                      # línguas que se soltam e somem
    for j in range(16):
        vida = (tq * r.uniform(0.7, 1.3) + r.random()) % 1.0
        x0, y = r.uniform(0, MEIO_W) + 6 * math.sin(tq * 5 + j), b - altura / 2 * (0.55 + 0.8 * vida)
        z = 9 * (1 - vida)
        if z > 1.5:
            pygame.draw.polygon(s, cores[2 if j % 2 else 3], _lingua(x0, y, z, z * 2.6, z * math.sin(tq * 6 + j)))
    tela.blit(pygame.transform.scale(s, (W, H)), (0, 0))


def aura(tela, nome: str, n: int, t: float, forca: float, zoom: float = 1.0, dx: int = 0, dy: int = 0) -> None:
    """Chama colada na silhueta: o contorno empurrado para fora e para cima, em línguas, por trás da pose."""
    if forca <= 0.02:
        return
    m, pts = _silhueta(nome, n)
    if len(pts) < 8:
        return
    tq = _tq(t)
    cx, cy = m.centroid()
    s = pygame.Surface((MEIO_W, MEIO_H), pygame.SRCALPHA)
    ox, oy = (W - W * zoom) / 2 + dx, H - H * zoom + dy
    for k, cor in enumerate(FOGO[1:]):
        f = forca * (1 - 0.24 * k)
        out = []
        for i, (x, y) in enumerate(pts):
            vx, vy = x - cx, y - cy
            d = math.hypot(vx, vy) or 1
            lingua = _ruido(i * 0.9 + k * 3, tq) ** 2 * (1.5 if i % 3 == 0 else 0.45)
            sai = f * (9 + 20 * lingua)
            sobe = f * 62 * lingua * max(0.15, 0.6 - 0.5 * vy / d)
            out.append(((ox + (x + vx / d * sai) * zoom) / 2, (oy + (y + vy / d * sai * 0.5 - sobe) * zoom) / 2))
        pygame.draw.polygon(s, cor, out)
    tela.blit(pygame.transform.scale(s, (W, H)), (0, 0))


def faiscas(tela, t: float, n: int, semente: int = 1, cor=OURO, vel: float = 150, centro_x: float | None = None, abre: float = W) -> None:
    r = random.Random(semente)
    for i in range(n):
        v, fase, x0, tam = r.uniform(0.6, 1.4), r.random(), r.uniform(-0.5, 0.5), r.choice((1, 1, 2, 2, 3))
        vida = (t * v * vel / H + fase) % 1.0
        x = (W / 2 if centro_x is None else centro_x) + x0 * abre + 14 * math.sin(t * 3 * v + i)
        y = H * (1.05 - 1.15 * vida)
        if tam * (1 - vida) > 0.35:
            pygame.draw.rect(tela, BRANCO if i % 4 == 0 else cor, (int(x), int(y), tam, tam + (1 if tam > 1 else 0)))


def pedras(tela, t: float, n: int = 16, chao: int = H - 20) -> None:
    """Pedacinhos do chão que sobem com a força."""
    r = random.Random(77)
    for i in range(n):
        x, v, atraso, z = r.uniform(40, W - 40), r.uniform(28, 80), r.uniform(0, 1.2), r.randint(3, 8)
        tt = t - atraso
        if tt <= 0 or abs(x - W / 2) < 60:
            continue
        y = chao - v * tt - 10 * tt * tt
        a = tt * r.uniform(1, 4)
        p = [(x + z * math.cos(a + b) * e, y + z * math.sin(a + b) * e) for b, e in ((0, 1), (1.4, .7), (2.6, 1), (4.3, .8))]
        pygame.draw.polygon(tela, (58, 34, 38), p)
        pygame.draw.line(tela, (240, 150, 60), p[2], p[3])


def estrela(tela, x: float, y: float, r: float, cor=BRANCO) -> None:
    if r >= 1:
        f = max(1.0, r * 0.16)
        pygame.draw.polygon(tela, cor, [(x, y - r), (x + f, y - f), (x + r, y), (x + f, y + f), (x, y + r), (x - f, y + f), (x - r, y), (x - f, y - f)])


def poeira(tela, t: float, n: int = 26) -> None:
    r = random.Random(3)
    for i in range(n):
        x = (r.uniform(0, W) + t * r.uniform(-6, 6)) % W
        y = (r.uniform(0, H) + t * r.uniform(2, 7)) % H
        k = 0.4 + 0.6 * abs(math.sin(t * r.uniform(0.4, 1.2) + i))
        tela.set_at((int(x), int(y)), tuple(int(c * k) for c in (214, 178, 140)))


def _barras(tela, k: float) -> None:
    """As faixas pretas de cinema."""
    h = int(30 * k)
    if h:
        tela.fill((0, 0, 0), (0, 0, W, h))
        tela.fill((0, 0, 0), (0, H - h, W, h))


def _grito(tela, texto: str, x: int, y: int, escala: int, t: float, cor=OURO) -> None:
    """Onomatopeia de mangá, com contorno grosso."""
    j = tremor(t, 1.5)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, 2), (2, 2), (2, -2), (-2, -2)):
        ui.text(tela, texto, (x + j[0] + ox, y + j[1] + oy), pygame.Color(20, 6, 10), scale=escala, anchor="center")
    ui.text(tela, texto, (x + j[0], y + j[1]), pygame.Color(*cor), scale=escala, anchor="center")


def batida_do_peito(t: float, quando: list[float]) -> float:
    """1 no instante da batida, caindo em 0,35 s."""
    return max([0.0] + [1 - (t - q) / 0.35 for q in quando if 0 <= t - q < 0.35])


@lru_cache(maxsize=None)
def _respirando(n: int, sobe: int) -> pygame.Surface:
    img = pose("colchao", n)
    if not sobe:
        return img
    out, r = img.copy(), pygame.Rect(250, 84, 150, 132)    # da cabeça à cintura (a calça preta esconde a emenda)
    out.blit(img, (r.x, r.y - 1), r)
    return out


# ---------------------------------------------------------------- as batidas
def _quarto(tela, n: int, t: float, zoom: float, foco, luz: float = 1.0) -> None:
    img = pose("colchao", n)
    if img is None:
        tela.fill(NOITE)
        return
    if ui.MOVIMENTO:                                       # respira: o tronco sobe e desce 1 px
        img = _respirando(n, int(math.sin(t * 1.9) > 0.1))
    camera(tela, img, zoom, foco)
    falha = 0.72 if ui.MOVIMENTO and (t * 1.0) % 3.7 < 0.09 else 0.9 if ui.MOVIMENTO and 0.16 < t % 3.7 < 0.24 else 1.0
    escurece(tela, luz * falha, (226, 220, 255))
    poeira(tela, t)


def _sozinho(tela, t, d):
    k = _entre(t, 0, d)
    _quarto(tela, 0, t, 1.0 + 0.10 * k, (0.5, 0.5), 0.72 * _entre(t, 0, 1.6))


def _divida(tela, t, d):
    _quarto(tela, 0, t + 5, 1.55 + 0.22 * _suave(_entre(t, 0, d)), (0.5, 0.50), 0.62)


def _bolso(tela, t, d):
    k = _solta(_entre(t, 0.9, 1.7))
    _quarto(tela, 0 if t < 0.9 else 1, t, 1.3 + 0.55 * k, (0.5 - 0.06 * k, 0.55), 0.7)


def _mao(tela, n: int, zoom: float, treme=(0, 0)) -> None:
    img = pose("mao", n)
    if img is None:
        tela.fill(NOITE)
    else:
        camera(tela, img, zoom, (0.5, 0.52), treme)


def _punho_fechado(tela, t, d):
    if t < 2.0:
        _quarto(tela, 2, t, 1.5 + 0.35 * _suave(_entre(t, 0, 2.0)), (0.5, 0.45), 0.72)
        return
    b = batida_do_peito(t, [2.6])
    _mao(tela, 0, 1.04 + 0.05 * _entre(t, 2, d) + 0.03 * b)
    escurece(tela, 0.75 + 0.25 * b)
    faiscas(tela, t, int(10 * _entre(t, 3.4, d)), 4, vel=60, abre=160)


def _abre(tela, t, d):
    """Os dedos abrem, é uma sementinha comum... e um segundo depois ela acende."""
    n = 0 if t < 0.35 else 1 if t < 1.2 else 2 if t < ACENDE else 3
    fresta, luz = _entre(t, 0.35, 0.8) * (n == 1), _solta(_entre(t, ACENDE, ACENDE + 0.9))
    _mao(tela, n, 1.0 + 0.05 * _entre(t, 1.2, d) + 0.04 * luz, tremor(t, 1.5 * (1 - _entre(t, ACENDE, ACENDE + 0.5)) * (n == 3)))
    c = (W * 0.507, H * 0.60)
    if n == 2:
        escurece(tela, 0.72)
    raios(tela, c, t, 12, forca=0.20 * luz + 0.06 * fresta, giro=0.18)
    brilho(tela, c, 40 + 190 * luz, forca=0.26 * luz + 0.12 * fresta)
    if n == 3:
        estrela(tela, *c, (16 + 5 * math.sin(_tq(t) * 9)) * luz)
    faiscas(tela, t, int(34 * luz), 8, vel=110, abre=300)
    clarao(tela, 0.6 * (1 - _entre(t, ACENDE, ACENDE + 0.4)) if n == 3 else 0, OURO)


def _semente(tela, t, d):
    """Ela sozinha na tela, pulsando no ritmo do peito, cada vez maior."""
    tela.fill((18, 8, 22))
    toques = [0.2, 1.4, 2.5, 3.5, 4.4, 5.2]
    b = batida_do_peito(t, toques)
    k = _entre(t, 0, d)
    c = (W // 2, int(H * 0.47 + 5 * math.sin(t * 1.8)))
    raios(tela, c, t, 18, (255, 150, 50), 0.40 + 0.25 * k, 0.22)
    raios(tela, c, -t, 9, OURO, 0.25 + 0.30 * b, 0.35)
    brilho(tela, c, 220 + 120 * k + 60 * b, (255, 170, 60), 0.75 + 0.25 * b)
    for i, q in enumerate(toques):                         # um anel por batida
        idade = t - q
        if 0 < idade < 0.9:
            pygame.draw.circle(tela, FOGO[3 if idade < 0.4 else 2], c, int(60 + 420 * _solta(idade / 0.9)), max(1, int(6 * (1 - idade / 0.9))))
    img = pose("semente")
    if img is not None:
        z = 0.98 + 0.16 * k + 0.08 * b
        s = pygame.transform.scale(img, (int(img.get_width() * z), int(img.get_height() * z)))
        s.fill((int(50 * k + 70 * b), int(34 * k + 50 * b), 10), special_flags=pygame.BLEND_RGB_ADD)      # ela vai acendendo
        tela.blit(s, s.get_rect(center=c))
    faiscas(tela, t, 40, 12, vel=90)
    r = random.Random(21)
    for i in range(9):
        fase = (t * 0.8 + r.random()) % 1.0
        a, raio = r.uniform(0, math.tau), r.uniform(105, 190)
        estrela(tela, c[0] + raio * 1.4 * math.cos(a), c[1] + raio * 0.8 * math.sin(a), 11 * math.sin(math.pi * fase))
    if b > 0.25:
        _grito(tela, "TUM", 118 if toques.index(max(q for q in toques if q <= t)) % 2 else W - 118, 96, 5, t)


def _rosto(tela, t, d):
    k = _solta(_entre(t, 0, d))
    _quarto(tela, 3, t, 1.7 + 0.5 * k, (0.5, 0.36), 0.95)
    raios(tela, (W / 2, H * 0.78), t, 12, forca=0.10 + 0.05 * k)
    brilho(tela, (W / 2, H * 0.80), 260, forca=0.35 + 0.08 * math.sin(t * 6))
    faiscas(tela, t, 40, 15, vel=130, abre=420)


def _olhos(tela, t, d):
    n = 0 if t < 1.0 else 1 if t < 2.4 else 2 if t < 4.6 else 3
    img = pose("olhos", n)
    acende = _entre(t, 4.6, 4.9)
    if img is None:
        tela.fill(NOITE)
    else:
        camera(tela, img, 1.04 + 0.07 * _entre(t, 0, 4.6) + 0.22 * _solta(acende), (0.5, 0.5), tremor(t, 4 * acende))
    if n < 3:                                              # o quarto é escuro: a luz só chega com a semente
        escurece(tela, (0.55, 0.62, 0.74)[n], (240, 226, 255))
    if n == 2:                                             # a luz da semente dançando no rosto
        brilho(tela, (W / 2, H * 1.05), 330, (255, 160, 60), 0.35 + 0.12 * math.sin(_tq(t) * 9))
    if n == 3:
        fogo(tela, t, 120 * acende)
        faiscas(tela, t, 60, 31, vel=300)
        clarao(tela, 0.85 * (1 - _entre(t, 4.6, 5.0)), (255, 190, 90))
    _barras(tela, 1.9 - 0.9 * _solta(_entre(t, 0.8, 1.3)))


def _explode(tela, t, d):
    """O fogo toma a tela, com o olhar dele no meio."""
    img = pose("olhos", 3)
    treme = tremor(t, 5)
    if img is None:
        tela.fill((40, 8, 10))
    else:
        camera(tela, img, 1.28 + 0.25 * _entre(t, 0, d), (0.5, 0.48), treme)
    escurece(tela, 1.0, (255, 190, 150))
    linhas(tela, (W / 2, H * 0.46), t, 46, 215, (255, 226, 150), 3)
    sobe = _suave(_entre(t, 0.1, 1.4))
    fogo(tela, t, 90 + 110 * sobe + 260 * _entre(t, 3.2, d) ** 2, semente=2.0)
    faiscas(tela, t, 90, 41, vel=420)
    clarao(tela, 1 - _entre(t, 0, 0.25), (255, 200, 110))
    clarao(tela, _entre(t, d - 0.3, d))


def _punho(tela, t, d):
    """A mão fecha na semente e vem para a câmera."""
    n = 0 if t < 0.7 else 1 if t < 1.1 else 2 if t < 1.9 else 3
    aperta = _entre(t, 1.9, d)
    tela.fill((34, 8, 16))
    raios(tela, (W / 2, H / 2), t, 16, (230, 80, 30), 0.6, 0.5)
    linhas(tela, (W / 2, H / 2), t, 70, 175 - 40 * aperta, (255, 214, 120), 7)
    if pose("punho", n) is not None:
        z = 0.88 + 0.12 * _solta(_entre(t, 0, 1.1)) + 0.28 * _solta(_entre(t, 1.9, 2.15))
        dx, dy = tremor(t, 1 + 6 * aperta)
        aura(tela, "punho", n, t, 0.35 + 0.9 * aperta, z, dx, dy)
        sprite(tela, "punho", n, z, dx, dy)
    faiscas(tela, t, 60, 51, vel=380)
    clarao(tela, 1 - _entre(t, 0, 0.3))


def _impacto(tela, t, d):
    """Três desenhos parados, em preto e branco: papel, negativo, ouro."""
    f = 0 if t < 0.34 or not ui.MOVIMENTO else 1 if t < 0.64 else 2
    fundo, risco = [((255, 255, 255), (0, 0, 0)), ((0, 0, 0), (255, 255, 255)), ((255, 206, 84), (110, 20, 16))][f]
    tela.fill(fundo)
    linhas(tela, (W / 2, H / 2), 0.0, 90, 130, risco, 91 + f)
    if pose("punho", 3) is not None:
        if f == 1:
            m, _p = _silhueta("punho", 3)
            s = m.to_surface(pygame.Surface(m.get_size(), pygame.SRCALPHA), setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
            s = pygame.transform.scale(s, (int(W * 1.24), int(H * 1.24)))
            tela.blit(s, ((W - s.get_width()) // 2, H - s.get_height()))
        sprite(tela, "punho", 3, 1.2 + 0.05 * f, pb=f != 2)


def _palco(tela, t: float, forca: float) -> None:
    """Fundo do Ronnie de pé: céu em brasa, raios girando e fogo atrás."""
    for i in range(12):                                    # degradê em faixas
        k = i / 11
        tela.fill((int(24 + 120 * k * forca), int(8 + 30 * k * forca), int(26 + 6 * k)), (0, i * 30, W, 30))
    raios(tela, (W / 2, H * 0.55), t, 16, (255, 120, 40), 0.25 + 0.35 * forca, 0.3)
    fogo(tela, t, 60 + 170 * forca, semente=5.0, cores=FOGO[:4])


RUGIDO = 5.55


def _levanta(tela, t, d):
    n = 0 if t < 1.6 else 1 if t < 3.2 else 2 if t < 4.9 else 3
    ini = (0.0, 1.6, 3.2, 4.9)[n]
    passo = 1 - _entre(t, ini, ini + 0.45)                 # cada pose chega com um tranco
    forca = (0.25, 0.5, 0.75, 1.0)[n]
    _palco(tela, t, forca)
    if n == 3:
        linhas(tela, (W / 2, H * 0.45), t, 44, 210, (255, 226, 150), 13)
    pedras(tela, t - 1.0)
    dx, dy = tremor(t, 5 * passo * (n > 0) + 1.2 * (n == 3))
    if pose("levanta", n) is not None:
        z = 0.84 + 0.03 * _entre(t, ini, ini + 1.6) + 0.10 * passo * (n > 0)
        if t > RUGIDO:                                     # corta para o rosto
            z, dy = 1.95 + 0.12 * _solta(_entre(t, RUGIDO, d)), dy + 402
        aura(tela, "levanta", n, t, 0.2 + 0.9 * forca * (1 + 0.6 * passo), z, dx, dy)
        sprite(tela, "levanta", n, z, dx, dy)
    fogo(tela, t, 34 + 26 * forca, semente=8.0)
    faiscas(tela, t, int(30 + 60 * forca), 61, vel=200 + 160 * forca)
    clarao(tela, 0.8 * passo * (n > 0 or t < 0.45), (255, 190, 90))


VENTO = (0, 1, 2, 3, 2, 1)


def _de_pe(tela, t: float, forca: float, z: float, dy: int) -> tuple[int, int]:
    """Ele de punho erguido, com a aura, no enquadramento pedido. Devolve o tremor usado."""
    n = VENTO[int(t * 9) % len(VENTO)] if ui.MOVIMENTO and pose("heroi", 3) is not None else 0      # uma pose só também serve
    _palco(tela, t, forca)
    dx, ty = tremor(t, 1.5 * forca)
    if pose("heroi", n) is not None:
        aura(tela, "heroi", n, t, 0.6 + 0.5 * forca, z, dx, dy + ty)
        sprite(tela, "heroi", n, z, dx, dy + ty)
    fogo(tela, t, 40 + 24 * forca, semente=8.0)
    faiscas(tela, t, 90, 71, vel=340)
    return dx, dy + ty


def _heroi(tela, t, d):
    """Fechado no rosto: o punho ainda não aparece."""
    k = _entre(t, 0, d)
    _de_pe(tela, t, 0.8, 1.75 + 0.14 * k, int(200 + 32 * k))
    clarao(tela, 0.9 * (1 - _entre(t, 0, 0.35)), (255, 210, 130))


def _grita(tela, t, d):
    """A câmera recua de uma vez, as faixas de cinema abrem e o punho está no alto, com a semente brilhando dentro."""
    k = _solta(_entre(t, 0.0, 0.45))
    z, dy = 1.89 - 0.97 * k + 0.05 * _entre(t, 0.5, d), int(232 - 208 * k)
    dx, dy = _de_pe(tela, t, 1.0 + 0.5 * _suave(_entre(t, 1.6, 3.2)), z, dy)
    linhas(tela, (W / 2, H * 0.42), t, 56, 235, (255, 240, 190), 17)
    if pose("heroi", 0) is not None and t > 0.3:
        _m, pts = _silhueta("heroi", 0)
        x, y = min(pts, key=lambda p: p[1])                # o ponto mais alto da silhueta é o punho
        px, py = (W - W * z) / 2 + (x + 2) * z + dx, H - H * z + (y + 22) * z + dy
        acende = _solta(_entre(t, 0.3, 1.0))
        raios(tela, (px, py), t, 10, OURO, 0.22 * acende, 0.5)
        brilho(tela, (px, py), (110 + 20 * math.sin(_tq(t) * 11)) * acende, forca=0.32)
        estrela(tela, px, py, (21 + 8 * math.sin(_tq(t) * 13)) * acende)
    clarao(tela, 0.9 * (1 - _entre(t, 0, 0.3)), (255, 210, 130))
    clarao(tela, _entre(t, d - 0.5, d) ** 2)


def _vizinho(tela, t, d):
    """Corta tudo: o quartinho no escuro, e o Marcão batendo no teto da borracharia."""
    _quarto(tela, 2, 1.0, 1.0, (0.5, 0.5), 0.72)
    bate = batida_do_peito(t, [0.3, 0.62, 0.94])
    if bate:
        copia = tela.copy()
        tela.blit(copia, (0, round(3 * bate) if ui.MOVIMENTO else 0))
        _grito(tela, "TOC", (150, 330, 500)[min(2, int((t - 0.3) / 0.32))], H - 104, 5, t, (246, 236, 210))


def _fim(tela, t, d):
    _quarto(tela, 2, t + 1, 1.0 + 0.06 * _entre(t, 0, d), (0.5, 0.5), 0.72)
    escurece(tela, 1 - _entre(t, d - 1.0, d - 0.1))


DESENHOS = {"sozinho": _sozinho, "divida": _divida, "bolso": _bolso, "punho_fechado": _punho_fechado, "abre": _abre, "semente": _semente,
            "rosto": _rosto, "olhos": _olhos, "explode": _explode, "punho": _punho, "impacto": _impacto, "levanta": _levanta,
            "heroi": _heroi, "grito": _grita, "vizinho": _vizinho, "fim": _fim}
SEM_BARRAS = ("olhos", "impacto")


def quadro(tela, nome: str, t: float, dur: float) -> None:
    """Desenha um instante da cena."""
    DESENHOS[nome](tela, t, dur)
    if nome not in SEM_BARRAS:
        _barras(tela, 1.0 - _solta(_entre(t, 0.0, 0.45)) if nome == "grito" else 1.0)


def falas(world) -> list[str]:
    deve = world.divida.get("multa", 0)
    saldo = f"E ainda devo *$ {deve:,.0f}* por causa de meia dúzia de pé.".replace(",", ".") if deve > 0 \
        else "Um colchão mais velho que eu. E uma goteira no ritmo."
    return [f.replace("{saldo}", saldo) for _n, _d, f, _s in BATIDAS]


class ChamaScene(Scene):
    def __init__(self, game, game_scene, on_done) -> None:
        super().__init__(game)
        self.gs, self.on_done = game_scene, on_done
        self.i, self.t = 0, 0.0
        self.falas = falas(game_scene.world)
        self.tela = pygame.Surface((W, H))
        self.som = None
        self._toca_trilha()

    # ---------- som ----------
    def _musica_ligada(self) -> bool:
        m = getattr(self.game, "music", None)
        return bool(m and m.ok and m.on)

    def _toca_trilha(self) -> None:
        nome = BATIDAS[self.i][0]
        if nome not in TRILHA:
            return
        self._cala()
        faixa = TRILHA[nome]
        p = ASSETS / "trilha" / "cena" / f"chama_{faixa}.wav"
        if faixa is None or not p.exists() or not self._musica_ligada():
            return
        try:
            pygame.mixer.music.pause()
            self.som = pygame.mixer.Sound(str(p))
            self.som.set_volume(0.55)
            self.som.play(-1 if faixa == "calma" else 0)
        except pygame.error:
            self.som = None

    def _cala(self) -> None:
        if self.som is not None:
            self.som.stop()
            self.som = None

    # ---------- andar ----------
    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.finish()
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN) \
                or ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.t >= RAPIDO:
                self.next()

    def next(self) -> None:
        self.i, self.t = self.i + 1, 0.0
        if self.i >= len(BATIDAS):
            self.finish()
        else:
            self._toca_trilha()

    def finish(self) -> None:
        if self not in self.game.scenes:
            return
        self._cala()
        if self._musica_ligada():
            pygame.mixer.music.unpause()
        self.game.pop()
        self.on_done()

    def update(self, dt: float) -> None:
        from game import sons
        antes, self.t = self.t, self.t + dt
        _nome, dur, _f, toques = BATIDAS[self.i]
        for quando, som in toques:
            if antes <= quando < self.t:
                sons.play(som)
        if self.t >= dur:
            self.next()

    def draw(self, surf, hud) -> None:
        i = min(self.i, len(BATIDAS) - 1)
        nome, dur, _f, _s = BATIDAS[i]
        quadro(self.tela, nome, self.t, dur)
        hud.blit(self.tela, (0, 0))
        if self.falas[i]:
            legenda(hud, self.falas[i], min(1.0, max(0.0, self.t - 0.15) / 0.25))
        ui.text(hud, "Esc pula", (W - 8, 6), ui.SOFT, anchor="topright")
