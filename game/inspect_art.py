"""Arte da tela de inspeção: PNG do artista (assets/png/inspecao) com reserva gerada por código.

Tamanhos (game/artspec.py): planta 256x384, folha e bud 160x160, lupa 288x288, fundo 640x360.
"""
from __future__ import annotations

import math
import random

import pygame

from game.config import ASSETS, GENETICS
from game.pixel import ramp, pick, finish, seed_of

C = pygame.Color
DIR = ASSETS / "png" / "inspecao"
PLANT_SIZE, LENS_ART, LUPA_SIZE, BG_SIZE = (256, 384), (160, 160), (288, 288), (640, 360)
LENS_CENTER, LENS_R = (112, 112), 80          # centro e raio do vidro dentro de lupa.png

LEAF = {
    "saudavel": ramp("#173d1b", "#21592a", "#2f7a35", "#469a3f", "#6dbb52", "#9ad46c"),
    "fome": ramp("#3d4a18", "#5e6a22", "#869030", "#b4b23e", "#d8cf58", "#ece38a"),
    "sede": ramp("#22301f", "#33452c", "#465a3a", "#5b6e4a", "#73845c", "#8c9a72"),
    "queimada": ramp("#0e2812", "#163a1a", "#1f4e22", "#2c6430", "#3f7c3c", "#5a9650"),
    "encharcada": ramp("#3a4a26", "#55683a", "#728650", "#90a468", "#aec084", "#cad8a4"),
    "morta": ramp("#2a1c10", "#43301c", "#5e4528", "#7a5c36", "#977548", "#b0905e"),
}
BURN = ramp("#4a2410", "#7a3c18", "#a85a24", "#d08a3c")
BUD_GREEN = ramp("#1e3a14", "#2f5a1e", "#467a2a", "#62983a", "#86b452", "#b0d27a")
BUD_PURPLE = ramp("#2a1438", "#42205a", "#5e3078", "#7c4696", "#9c66b2", "#c294cc")
TRICH = {"cedo": C("#e6eef0"), "transparente": C("#d8f0f4"), "leitoso": C("#f6f2e6"), "ambar": C("#e3a046")}
PISTIL = {"cedo": C("#f4f0e8"), "transparente": C("#f0ece0"), "leitoso": C("#e08a3a"), "ambar": C("#8a4a22")}
TRICH_COUNT = {"cedo": 60, "transparente": 260, "leitoso": 380, "ambar": 380}


def _png(name: str, size) -> pygame.Surface | None:
    path = DIR / f"{name}.png"
    if not path.exists():
        return None
    img = pygame.image.load(str(path))
    if img.get_size() != size:
        print(f"[arte] inspecao/{name}.png: {img.get_size()} (esperado {size}); encaixando")
        fit = pygame.Surface(size, pygame.SRCALPHA)
        fit.blit(img, img.get_rect(midbottom=(size[0] // 2, size[1])))
        img = fit
    return img


def _arte(gen: str) -> str:
    return GENETICS.get(gen, {}).get("arte", gen)              # genética do site sem desenho próprio


def _named(kind: str, state: str, gen: str, size) -> pygame.Surface | None:
    """Procura <gen>_<kind>_<state>, depois <kind>_<state> (ex.: lenta_bud_leitoso, bud_leitoso)."""
    img = _png(f"{gen}_{kind}_{state}", size) or _png(f"{_arte(gen)}_{kind}_{state}", size)
    return img if img is not None else _png(f"{kind}_{state}", size)


# ---------------------------------------------------------------- planta grande
INSPECT_PHASE = {"semente": "muda", "pre_floracao": "vegetativo", "passou": "pronta"}


def plant_png(gen: str, stage: str) -> pygame.Surface | None:
    phase = INSPECT_PHASE.get(stage, stage)
    img = _png(f"{_arte(gen)}_{phase}", PLANT_SIZE)
    return img if img is not None else _png(f"default_{phase}", PLANT_SIZE)


def plant_from_sprite(sprite: pygame.Surface, pot: pygame.Surface) -> pygame.Surface:
    """Reserva: a planta do jogo (64x96) ampliada x4, com a boca do vaso embaixo."""
    out = pygame.Surface(PLANT_SIZE, pygame.SRCALPHA)
    big_pot = pygame.transform.scale_by(pot, 4)                 # 256 x 176
    pot_top = PLANT_SIZE[1] - 60
    big = pygame.transform.scale_by(sprite, 4)
    out.blit(big, big.get_rect(midbottom=(PLANT_SIZE[0] // 2, pot_top + 48)))
    out.blit(big_pot, big_pot.get_rect(midtop=(PLANT_SIZE[0] // 2, pot_top)))
    return out


# ---------------------------------------------------------------- folha na lupa
def leaf(state: str, gen: str = "default") -> pygame.Surface:
    img = _named("folha", state, gen, LENS_ART)
    return img if img is not None else _leaf_code(state)


def muda(state: str, gen: str = "default") -> pygame.Surface:
    """Plântula na lupa: folha_muda_<estado>.png, folha_muda.png ou, sem arte, a própria mudinha da tela ampliada."""
    img = _png(f"folha_muda_{state}", LENS_ART) or _png("folha_muda", LENS_ART)
    if img is not None:
        return img
    planta = plant_png(gen, "muda")
    if planta is None:
        return _leaf_code(state)
    bb = planta.get_bounding_rect()
    corte = planta.subsurface((bb.centerx - 40, bb.top - 8 if bb.top >= 8 else 0, 80, 80))
    return pygame.transform.scale_by(corte, 2)


def _leaf_code(state: str) -> pygame.Surface:
    """Folha de 7 folíolos serrilhados saindo de um pecíolo, com nervura central clara."""
    s = pygame.Surface(LENS_ART, pygame.SRCALPHA)
    rmp = LEAF.get(state, LEAF["saudavel"])
    droop = {"sede": 1.15, "encharcada": 0.55, "morta": 1.3}.get(state, 0.1)
    cx, cy = 80, 104
    pygame.draw.line(s, rmp[1], (cx, cy), (cx, 158), 4)        # pecíolo
    pygame.draw.line(s, rmp[3], (cx - 1, cy), (cx - 1, 158), 1)
    leaflets = [(0, 66), (-0.5, 60), (0.5, 60), (-1.0, 46), (1.0, 46), (-1.45, 28), (1.45, 28)]
    for a0, length in sorted(leaflets, key=lambda l: -abs(l[0])):   # os de trás primeiro
        side = -1 if a0 < 0 else 1
        wmax = length * 0.16
        steps = int(length * 2)
        for i in range(steps):
            t = i / steps
            ang = a0 + side * droop * t * t if a0 else droop * 0.35 * t * t
            # posição ao longo da nervura (ângulo medido a partir de "para cima")
            px = cx + math.sin(ang) * t * length
            py = cy - math.cos(ang) * t * length
            w = wmax * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.7 * (1 - 0.25 * t)
            if int(t * length / 3) % 2:                         # serrilhado
                w *= 0.82
            nx, ny = math.cos(ang), math.sin(ang)               # normal à nervura
            span = int(w * 2) + 1
            for k in range(-span, span + 1):
                o = k / 2
                if abs(o) > w:
                    continue
                x, y = int(px + nx * o), int(py + ny * o)
                if not (0 <= x < 160 and 0 <= y < 160):
                    continue
                v = 0.62 - abs(o) / max(w, 1) * 0.32 + (0.12 if o < 0 else -0.06)
                col = pick(rmp, v, x, y)
                edge = abs(o) / max(w, 1)
                if state == "fome" and (edge > 0.55 or t > 0.7):
                    col = pick(LEAF["fome"], v + 0.15, x, y)
                elif state == "fome":
                    col = pick(LEAF["saudavel"], v, x, y)
                if state == "queimada" and t > 0.78:
                    col = pick(BURN, 0.3 + (t - 0.78) * 3, x, y)
                if abs(o) < 0.6:                                 # nervura central
                    col = rmp[4] if state != "morta" else rmp[3]
                s.set_at((x, y), col)
    return finish(s, rim=0)


# ---------------------------------------------------------------- bud na lupa
def bud(state: str, gen: str = "default") -> pygame.Surface:
    img = _named("bud", state, gen, LENS_ART)
    if img is not None:
        return img
    purple = GENETICS.get(gen, {}).get("cor_bud") == "v"
    return _bud_code(state, BUD_PURPLE if purple else BUD_GREEN, seed_of("bud", gen, state))


def _bud_code(state: str, rmp, seed: int) -> pygame.Surface:
    """Bud de perto: cálices empilhados, folhinhas, pistilos e tricomas (a cor diz o ponto)."""
    rnd = random.Random(seed)
    s = pygame.Surface(LENS_ART, pygame.SRCALPHA)
    scale = 0.72 if state == "cedo" else 1.0
    top, bottom = 150 - int(118 * scale), 152
    def half_w(t: float) -> float:                    # silhueta em gota: fina em cima, cheia embaixo
        return (10 + 34 * math.sin(math.pi * min(1.0, t * 1.1)) ** 0.7) * scale
    for y in range(top, bottom):                         # corpo do bud (preenche os vãos)
        t = (y - top) / (bottom - top)
        hw = half_w(t) * 0.92
        for x in range(int(80 - hw), int(80 + hw) + 1):
            s.set_at((x, y), pick(rmp, 0.32 - (x - 80) / max(hw, 1) * 0.12, x, y))
    calyx = []
    for _ in range(int(170 * scale)):
        t = rnd.random()
        y = top + t * (bottom - top)
        half = half_w(t)
        x = 80 + rnd.uniform(-half, half) * 0.95
        calyx.append((y, x, rnd.randint(8, 13), rnd.randint(10, 16)))
    for y, x, w, h in sorted(calyx):                     # de trás (cima) para a frente (baixo)
        for yy in range(-h // 2, h // 2 + 1):
            for xx in range(-w // 2, w // 2 + 1):
                if (xx / (w / 2)) ** 2 + (yy / (h / 2)) ** 2 > 1:
                    continue
                px, py = int(x + xx), int(y + yy)
                if 0 <= px < 160 and 0 <= py < 160:
                    v = 0.62 - (xx / w) * 0.5 - (yy / h) * 0.25 + (0.0 if state != "ambar" else -0.12)
                    s.set_at((px, py), pick(rmp, v, px, py))
    for _ in range(5):                                   # folhinhas de açúcar saindo do bud
        x0, y0 = 80 + rnd.uniform(-30, 30) * scale, rnd.uniform(top + 20, bottom - 10)
        ang = rnd.uniform(-1.2, 1.2) + (math.pi if x0 < 80 else 0)
        for i in range(18):
            px = int(x0 + math.cos(ang) * i)
            py = int(y0 + math.sin(ang) * i * 0.6 - i * 0.4)
            for o in range(-max(1, 3 - i // 6), max(1, 3 - i // 6) + 1):
                if 0 <= px < 160 and 0 <= py + o < 160:
                    s.set_at((px, py + o), pick(LEAF["saudavel"], 0.55, px, py + o))
    pist = PISTIL[state]
    n_pist = {"cedo": 40, "transparente": 30, "leitoso": 26, "ambar": 22}[state]
    for _ in range(n_pist):                              # pistilos: fiozinhos curvos
        x, y = 80 + rnd.uniform(-36, 36) * scale, rnd.uniform(top, bottom - 6)
        dx, dy = rnd.choice((-1, 1)), -1
        for i in range(rnd.randint(5, 10)):
            px, py = int(x + dx * i * 0.7), int(y + dy * i + math.sin(i * 0.9) * 1.5)
            if 0 <= px < 160 and 0 <= py < 160 and s.get_at((px, py)).a:
                s.set_at((px, py), pist)
    head, stalk = TRICH[state], C("#c8d0cc") if state != "ambar" else C("#b08040")
    for _ in range(TRICH_COUNT[state]):                  # tricomas: cabinho + cabeça
        x, y = rnd.randint(6, 153), rnd.randint(top, bottom)
        if not s.get_at((x, y)).a or not s.get_at((x, y - 3)).a:
            continue
        s.set_at((x, y - 1), stalk)
        s.set_at((x, y - 2), stalk)
        s.set_at((x, y - 3), head)
        s.set_at((x + 1, y - 3), head)
    return finish(s, rim=0)


# ---------------------------------------------------------------- lupa e fundo
def lupa() -> pygame.Surface:
    img = _png("lupa", LUPA_SIZE)
    return img if img is not None else _lupa_code()


def lupa_has_glare() -> bool:
    """A lupa em PNG já traz o reflexo desenhado no vidro; só a de código precisa do glare() por cima."""
    return _png("lupa", LUPA_SIZE) is not None


def _lupa_code() -> pygame.Surface:
    s = pygame.Surface(LUPA_SIZE, pygame.SRCALPHA)
    metal = ramp("#2b3036", "#454c55", "#646d78", "#87919c", "#adb6bf", "#d4dbe1")
    wood = ramp("#33200f", "#4f3219", "#6d4624", "#8c5c31", "#a8743f")
    for i in range(16):                                   # cabo
        x, y = 150 + i * 2.6, 150 + i * 2.6
        pygame.draw.circle(s, wood[1], (int(x), int(y)), 9)
        pygame.draw.circle(s, wood[3], (int(x) - 2, int(y) - 2), 6)
    pygame.draw.circle(s, metal[1], (146, 146), 11)
    cx, cy = LENS_CENTER
    for y in range(192):
        for x in range(192):
            d = math.hypot(x - cx, y - cy)
            if LENS_R <= d < LENS_R + 8:
                ang = math.atan2(y - cy, x - cx)
                v = 0.55 + 0.35 * math.cos(ang + 2.3) - (0.25 if d > LENS_R + 6 else 0)
                s.set_at((x, y), pick(metal, v, x, y))
            elif d < LENS_R:
                s.set_at((x, y), (0, 0, 0, 0))
    return finish(s, rim=0)


def lens_geometry(img: pygame.Surface) -> tuple[tuple[int, int], int]:
    """Centro e raio do vidro, medidos na própria imagem: a partir do meio, anda até achar o aro."""
    w, h = img.get_size()
    start = (w // 2, h // 2) if img.get_at((w // 2, h // 2)).a == 0 else LENS_CENTER

    def reach(dx, dy):
        x, y = start
        while 0 <= x + dx < w and 0 <= y + dy < h and img.get_at((x + dx, y + dy)).a == 0:
            x, y = x + dx, y + dy
        return x, y
    for _ in range(2):                    # 2ª passada a partir do centro achado: mede o diâmetro, não uma corda
        left, right = reach(-1, 0)[0], reach(1, 0)[0]
        top, bottom = reach(0, -1)[1], reach(0, 1)[1]
        start = ((left + right) // 2, (top + bottom) // 2)
    center = start
    radius = max(8, min(right - left, bottom - top) // 2)
    return center, radius


def glare(center=LENS_CENTER, radius: int = LENS_R) -> pygame.Surface:
    """Reflexo no vidro (desenhado por cima do conteúdo da lupa)."""
    s = pygame.Surface(LUPA_SIZE, pygame.SRCALPHA)
    cx, cy = center
    for a in range(200, 250, 2):
        r = math.radians(a)
        for d in (radius - 10, radius - 11):
            s.set_at((int(cx + math.cos(r) * d), int(cy + math.sin(r) * d)), (255, 255, 255, 255))
    pygame.draw.rect(s, (255, 255, 255), (cx - radius * 2 // 3, cy - radius * 5 // 8, 3, 3))
    return s


def background(quartinho: bool = False) -> pygame.Surface:
    img = (_png("fundo_quartinho", BG_SIZE) if quartinho else None) or _png("fundo", BG_SIZE)
    return img if img is not None else _background_code()


def _background_code() -> pygame.Surface:
    """O quarto de perto e fora de foco: parede listrada, luz quente de cima, cantos escuros."""
    s = pygame.Surface(BG_SIZE)
    wall = ramp("#141a16", "#1f2a22", "#2c3a30", "#3b4c3e", "#4c604e", "#62785e")
    floor = ramp("#1a110a", "#2c1c10", "#40291a", "#553826")
    w, h = BG_SIZE
    for y in range(h):
        for x in range(w):
            light = max(0.0, 1 - math.hypot((x - 200) / 300, (y - 40) / 260))
            vign = max(0.0, math.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)) - 0.7)
            if y < 270:
                v = 0.25 + 0.55 * light - 0.3 * vign - (0.06 if (x // 10) % 3 == 0 else 0)
                s.set_at((x, y), pick(wall, v, x, y))
            else:
                v = 0.3 + 0.35 * light - 0.3 * vign - (0.08 if (y - 270) % 14 == 0 else 0)
                s.set_at((x, y), pick(floor, v, x, y))
    return s
