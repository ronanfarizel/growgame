"""HUD: barra do topo, hotbar, tooltip da planta, balões, textos flutuantes, dica de ação, ajuda e loja."""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game import hudart, pixfont
from game.config import INTERNAL_W, INTERNAL_H, GENETICS, LAMPS, TIER_COLORS, TIER_NAMES, LIGHT_TIER_CAP, SITE_GENES
from game.hudart import INK, INK_MUTED, CREAM, OUTLINE, GOLD, icon, frame, keycap

ALWAYS = {"mao", "regador"}           # ferramentas: sempre na barra; o resto só aparece quando você tem
TOOLS = [("mao", "Mão"), ("regador", "Regador"), ("terra", "Terra"), ("adubo", "Adubo"), ("prensado", "Prensado"),
         ("semente:prensado", "Semente do prensado"), ("semente:rapida", "Semente Rápida"),
         ("semente:lenta", "Semente Lenta"), ("tesoura", "Tesoura")]
BASE_SLOTS = len(TOOLS)               # sempre na barra; semente do site só ocupa slot enquanto você tem (barra())
TOOLS += [("saco", "Saco zip lock grande")]     # único: veio com o tijolinho e vai embora na 1ª venda
TOOLS += [("vaso", "Vaso: escolha o lugar")]    # chegou da Loja e ainda não foi para o chão
TOOLS += [(f"semente:{g}", f"Semente {GENETICS[g]['nome']}") for g in (*SITE_GENES, "santa_marta")]
TECLAS = "1234567890-="               # a tecla de cada slot


def do_site(world) -> list[str]:
    """As sementes do site (e a Santa Marta) que você tem, na ordem do site."""
    return (["saco"] if world.stats.get("saco") else []) + (["vaso"] if world.inv.vasos > 0 else []) + [
        tid for tid, _ in TOOLS[BASE_SLOTS:] if world.inv.seeds.get(tid.split(":")[-1], 0) > 0]


def barra(world, na_mao: str = "") -> list[str]:
    """Os slots da barra: os fixos e as sementes do site que você tem. Se não couberem nas teclas, a última tecla (=)
    alterna entre as que sobram; na_mao diz qual delas está no slot."""
    fixos = [tid for tid, _ in TOOLS[:BASE_SLOTS]]
    site, cabem = do_site(world), len(TECLAS) - BASE_SLOTS
    if len(site) > cabem:
        resto = site[cabem - 1:]
        site = site[:cabem - 1] + [na_mao if na_mao in resto else resto[0]]
    return fixos + site

C = pygame.Color
GOOD, WARN, BAD = C("#7fd06a"), C("#e8c34a"), C("#e0604a")
SOFT = C("#d8c49a")
GREEN_INK = C("#2f6a22")


# Opções > Texto grande: 2 dobra as legendas e as falas dos diálogos (acessibilidade)
TEXTO = 1
# Opções > Movimento reduzido: tira tremores e balanços (o "TOC" da porta, a seta do objetivo, o pulo do dinheiro)
MOVIMENTO = True


def text(surf, s: str, pos, color=CREAM, scale: int = 1, anchor: str = "topleft",
         outline=OUTLINE, shadow=None, alpha: int = 255) -> pygame.Rect:
    img = pixfont.render(s, color, scale, outline=outline, shadow=shadow)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def ink(surf, s, pos, color=INK, scale=1, anchor="topleft"):
    """Texto escuro sem contorno, para usar em cima do papel."""
    return text(surf, s, pos, color, scale, anchor, outline=None)


_tool_icons: dict[str, pygame.Surface] = {}
SEED_PNG = {"rapida": "semente_verde", "lenta": "semente_roxa", "prensado": "semente_prensado"}


def tool_icon(tool: str) -> pygame.Surface:
    """Ícone 24x24 da barra: PNG de assets/png/hud se houver, senão gerado por código."""
    if tool not in _tool_icons:
        from game import procedural, sprites_gen
        from game.hudart import hud_png
        bud = None
        png = tool
        if tool.startswith("semente:"):
            gen = tool.split(":", 1)[1]
            bud = sprites_gen.BUD[GENETICS[gen]["cor_bud"]]
            png = SEED_PNG.get(gen, f"semente_{gen}")         # sem desenho próprio: cai no gerado por código
        img = hud_png(png) if png else None
        if img is None and tool in ("tesoura", "saco", "saco_cheio", "vaso"):       # reserva: o desenho da Loja
            img = hud_png({"tesoura": "loja_tesoura", "saco": "loja_ziplock", "saco_cheio": "loja_ziplock",
                           "vaso": "loja_vaso"}[tool])
        _tool_icons[tool] = img if img is not None else procedural.tool_icon(tool, bud)
    return _tool_icons[tool]


def bar(surf, x, y, w, value, color) -> None:
    pygame.draw.rect(surf, OUTLINE, (x, y, w, 7))
    pygame.draw.rect(surf, C("#3a2b1d"), (x + 1, y + 1, w - 2, 5))
    inner = int((w - 2) * max(0.0, min(1.0, value)))
    if inner > 0:
        pygame.draw.rect(surf, color, (x + 1, y + 1, inner, 5))
        pygame.draw.line(surf, color.lerp(C("#ffffff"), 0.5), (x + 1, y + 1), (x + inner, y + 1))
        pygame.draw.line(surf, color.lerp(C("#000000"), 0.35), (x + 1, y + 5), (x + inner, y + 5))
    for i in (1, 2, 3):
        surf.set_at((x + w * i // 4, y + 6), C("#6a5a46"))
    if value > 1.0:
        pygame.draw.rect(surf, BAD, (x + w - 4, y - 1, 4, 9))
        pygame.draw.rect(surf, OUTLINE, (x + w - 4, y - 1, 4, 9), 1)


def level_color(v: float) -> pygame.Color:
    if v < 0.15 or v > 1.0:
        return BAD
    return WARN if v < 0.35 else GOOD


# ---------------------------------------------------------------- barra do topo
def draw_top(surf, world, speed: int, mostrado: float | None = None, pulso: float = 0.0, normal: int = 1) -> None:
    """mostrado: o dinheiro que o HUD está mostrando (sobe contando até o real); pulso > 0: entrou dinheiro
    (fica claro), < 0: saiu (fica vermelho-claro). O módulo do pulso cai de 0,4 até 0."""
    # relógio
    surf.blit(frame("placa", 128, 44), (6, 6))
    surf.blit(hudart.clock_face(world.clock.minutes), (13, 14))
    day = 6 * 60 <= world.clock.minutes < 18 * 60
    surf.blit(icon("sol" if day else "lua"), (34, 13))
    text(surf, f"Dia {world.clock.dia} · {world.clock.weekday}", (46, 11), SOFT)
    m = int(world.clock.minutes)
    text(surf, f"{m // 60:02d}:{m % 60:02d}", (45, 21), CREAM, scale=2)
    # luz
    on = world.lamp_on
    surf.blit(frame("placa", 156, 44), (138, 6))
    tier = LIGHT_TIER_CAP[world.lamp_level]
    if world.has_lamp:
        surf.blit(icon("lampada" if on else "lampada_off", 2), (147, 19))
        n = sum(p.lamp == world.lamp_level for p in world.pots)
        quantos = f" {n}/{len(world.pots)}" if n < len(world.pots) else ""
        text(surf, LAMPS[world.lamp_level]["nome"] + quantos, (172, 11), CREAM)
    else:
        surf.blit(icon("sol" if on else "lua", 2), (147, 19))
        text(surf, "Luz da janela", (172, 11), CREAM)
    text(surf, "flor", (172, 25), SOFT)
    text(surf, TIER_NAMES[tier], (172 + pixfont.width("flor") + 4, 25), C(TIER_COLORS[tier]))
    if speed > normal:                               # correndo mais que o passo normal deste momento do jogo
        surf.blit(frame("placa", 54, 26), (298, 6))
        surf.blit(icon("relampago"), (305, 15))
        text(surf, f"x{speed}", (318, 12), GOLD)
    # dinheiro e colheita
    money = f"{world.inv.money if mostrado is None else mostrado:.0f}"
    w = 18 + 8 + max(pixfont.width(f"{world.inv.money:.0f}", 2), pixfont.width(money, 2)) + 16
    x = INTERNAL_W - 6 - w
    surf.blit(frame("placa", w, 36), (x, 6))
    surf.blit(icon("moeda", 2), (x + 8, 15))
    cor = GOLD if not pulso else C("#fff3b0") if pulso > 0 else C("#ff9a80")
    pulo = -1 if pulso > 0.2 and MOVIMENTO else 0
    text(surf, money, (x + 32, 13 + pulo), cor, scale=2)
    global FIM_DOS_AVISOS, FIM_DO_GUIA
    FIM_DOS_AVISOS = FIM_DO_GUIA = 42
    GUIA_RECT.update(0, 0, 0, 0)
    g = world.inv.harvest_grams()
    if g:                                           # gaveta: gramas de cada cor, com a estrela da cor
        parts = []
        for tier in sorted({h["stars"] for h in world.inv.harvest}, reverse=True):
            tg = sum(h["grams"] for h in world.inv.harvest if h["stars"] == tier)
            parts.append((f"{tg:.0f} {TIER_NAMES[tier]}", C(TIER_COLORS[tier])))
        tw = sum(pixfont.width(t) for t, _ in parts) + 4 * (len(parts) - 1)
        w2 = 9 + 6 + tw + 18
        x2 = INTERNAL_W - 6 - w2
        surf.blit(frame("placa", w2, 24), (x2, 44))
        FIM_DOS_AVISOS = 68
        surf.blit(icon("pote"), (x2 + 7, 51))
        tx = x2 + 21
        for t, col in parts:
            tx = text(surf, t, (tx, 50), col).right + 4
    from game import contatos
    novos = sum(1 for o in world.market.orders if o.status == "novo" or o.unread) + contatos.total_unread(world)
    if novos:                                       # conversas esperando no DarkChat (PC)
        label = f"{novos} conversa{'s' if novos > 1 else ''} no DarkChat"
        w3 = 9 + 6 + pixfont.width(label) + 18
        x3, y3 = INTERNAL_W - 6 - w3, 44 + (26 if g else 0)
        surf.blit(frame("placa", w3, 24), (x3, y3))
        FIM_DOS_AVISOS = y3 + 24
        surf.blit(icon("folha"), (x3 + 7, y3 + 7))
        text(surf, label, (x3 + 21, y3 + 6), GOLD)


# ---------------------------------------------------------------- hotbar
def tool_count(tid: str, world) -> int | None:
    """Quantos você tem do item (None para as ferramentas, que não acabam)."""
    inv = world.inv
    if tid == "adubo":
        return inv.fert + inv.fert_premium
    if tid == "terra":
        return inv.terra + inv.super_solo
    if tid == "prensado":
        return inv.prensado
    if tid.startswith("semente:"):
        return inv.seeds.get(tid.split(":", 1)[1], 0)
    return None


def visible_tool_ids(world) -> list[str]:
    """Os itens da barra, na ordem de TOOLS: as ferramentas e o que você tem pelo menos 1."""
    tem = {"tesoura": world.inv.tesoura, "saco": bool(world.stats.get("saco")), "vaso": world.inv.vasos > 0}
    return [tid for tid, _ in TOOLS if tid in ALWAYS or tem.get(tid) or (tool_count(tid, world) or 0) > 0]


def draw_hotbar(surf, selected_id: str, world) -> None:
    """Os 8 slots ficam sempre no lugar; o item só aparece no slot quando você tem."""
    ids = barra(world, selected_id)
    have = set(visible_tool_ids(world))
    names = dict(TOOLS)
    selected = ids.index(selected_id) if selected_id in ids else 0
    n, sw, gap = len(ids), 36, 4
    x0 = INTERNAL_W // 2 - (n * sw + (n - 1) * gap) // 2
    y = INTERNAL_H - sw - 8
    for i, tid in enumerate(ids):
        sel = i == selected
        if tid not in have:                                  # slot vazio: só o quadro e o número
            x, yy = x0 + i * (sw + gap), y - (4 if sel else 0)
            surf.blit(frame("slot_sel" if sel else "slot", sw, sw), (x, yy))
            text(surf, TECLAS[i], (x + 4, yy + 1), C("#b8a888"))
            continue
        x, yy = x0 + i * (sw + gap), y - (4 if sel else 0)
        surf.blit(frame("slot_sel" if sel else "slot", sw, sw), (x, yy))
        ic = tool_icon("saco_cheio" if tid == "saco" and world.stats.get("saco") == "cheio" else tid)
        surf.blit(ic, ic.get_rect(center=(x + sw // 2, yy + sw // 2)))
        count = tool_count(tid, world)
        if count is not None:
            text(surf, str(count), (x + sw - 3, yy + sw - 1), CREAM if count else BAD, anchor="bottomright")
        text(surf, TECLAS[i], (x + 4, yy + 1), C("#b8a888"))
    sel_id = ids[selected]
    name = names[sel_id] if sel_id in have else "Vazio"
    if sel_id == "adubo" and world.inv.fert_premium:
        name = "Bokashi"
    elif sel_id == "terra" and world.inv.super_solo:
        name = "Super solo"
    cx = x0 + selected * (sw + gap) + sw // 2
    text(surf, name, (cx, y - 7), CREAM, anchor="midbottom")
    # dica de ajuda no canto
    k = keycap("H")
    surf.blit(k, (8, INTERNAL_H - 20))
    text(surf, "ajuda", (8 + k.get_width() + 4, INTERNAL_H - 20), SOFT)


# ---------------------------------------------------------------- planta: tooltip e balões
STAGE_ICONS = [("semente", "semente"), ("muda", "broto"), ("vegetativo", "folha"),
               ("floracao", "bud"), ("pronta", "estrela")]
STAGE_INDEX = {"semente": 0, "muda": 1, "vegetativo": 2, "pre_floracao": 3, "floracao": 3,
               "pronta": 4, "passou": 4, "morta": -1}


GUIA_RECT = pygame.Rect(0, 0, 0, 0)     # o cartão do objetivo neste quadro: aviso e dica de ação desviam dele
FIM_DO_GUIA = 42           # onde acaba o cartão do objetivo (draw_guia)
FIM_DOS_AVISOS = 42        # onde acabam as placas do canto de cima à direita (draw_top)


def draw_plant_tooltip(surf, plant) -> None:
    """Painel da planta destacada: embaixo do objetivo ou, se não couber, na lateral esquerda."""
    w, h = 158, 124
    x, y = INTERNAL_W - w - 6, max(74, FIM_DO_GUIA + 4)
    if y + h > INTERNAL_H - 50:                                # encostaria na barra de itens
        x, y = 6, 56
    surf.blit(frame("papel", w, h), (x, y))
    st = plant.inspect_state()
    big = pixfont.width(st["genetica"], 2) + pixfont.width(st["fase"]) + 26 <= w
    ink(surf, st["genetica"], (x + 10, y + (8 if big else 6)), scale=2 if big else 1)
    ink(surf, st["fase"], (x + w - 10, y + 14) if big else (x + 10, y + 18), INK_MUTED,
        anchor="topright" if big else "topleft")
    # linha do tempo das fases
    cur = STAGE_INDEX[plant.stage]
    tx, ty = x + 14, y + 36
    pygame.draw.line(surf, INK_MUTED, (tx + 4, ty + 4), (tx + 4 + 4 * 30, ty + 4))
    if cur >= 0:
        done = cur + (plant.progress() if plant.stage != "pre_floracao" else 0.0)
        pygame.draw.line(surf, GREEN_INK, (tx + 4, ty + 4), (tx + 4 + int(min(done, 4) * 30), ty + 4), 2)
    for i, (_stg, ic) in enumerate(STAGE_ICONS):
        cx = tx + i * 30
        img = icon(ic)
        if cur < 0:
            img = icon("folha_morta") if i == 2 else img
        if i == cur:
            pygame.draw.rect(surf, C("#c9a86a"), (cx - 3, ty - 3, 15, 15))
            pygame.draw.rect(surf, INK, (cx - 3, ty - 3, 15, 15), 1)
        elif i > cur:
            img = img.copy()
            img.set_alpha(80)
        surf.blit(img, (cx, ty))
    # barras
    rows = [("gota", "Água", st["agua"], level_color(st["agua"])),
            ("folha", "Nutrientes", st["nutrientes"], level_color(st["nutrientes"])),
            ("sol", f"Flor {TIER_NAMES[LIGHT_TIER_CAP[plant.main_light()]]}", 1.0,
             C(TIER_COLORS[LIGHT_TIER_CAP[plant.main_light()]])),
            ("coracao", "Saúde", st["saude"], level_color(st["saude"]))]
    for i, (ic, label, v, col) in enumerate(rows):
        ry = y + 56 + i * 13
        surf.blit(icon(ic), (x + 10, ry - 1))
        ink(surf, label, (x + 22, ry - 3), INK)
        bar(surf, x + 84, ry, 62, v, col)
    status = plant_status(plant)
    msg = {"pronta": ("Pronta para colher!", GREEN_INK), "sede": ("Com sede: regue", C("#a0402a")),
           "encharcada": ("Encharcada: espere secar", C("#a0402a")),
           "fome": ("Com fome: adube", C("#a0402a")), "fraca": ("Saúde baixa", C("#a0402a")),
           "morta": ("Morreu. Limpe o vaso.", C("#a0402a"))}.get(status)
    if msg:
        ink(surf, msg[0], (x + 10, y + h - 18), msg[1])


def plant_status(plant) -> str | None:
    """Estado mais urgente da planta (para o balão e o tooltip)."""
    if not plant.alive:
        return "morta"
    st = plant.inspect_state()
    if plant.harvestable:
        return "pronta"
    if st["com_sede"]:
        return "sede"
    if st["encharcada"]:
        return "encharcada"
    if st["com_fome"]:
        return "fome"
    if st["saude"] < 0.45:
        return "fraca"
    return None


BUBBLE_ICON = {"pronta": "estrela", "sede": "gota", "encharcada": "encharcada", "fome": "folha_amarela",
               "fraca": "coracao_fraco", "morta": "folha_morta"}


def draw_bubble(surf, status: str, x: int, y: int, t: float) -> None:
    """Balão com ícone, x/y = ponta do balão (em cima da planta)."""
    bob = round(math.sin(t * 3.2 + x * 0.05) * 1.5)
    y += bob
    b = frame("balao", 17, 17)
    surf.blit(b, (x - 8, y - 21))
    pygame.draw.polygon(surf, C("#5a4632"), [(x - 3, y - 5), (x + 3, y - 5), (x, y)])
    pygame.draw.polygon(surf, hudart.PAPER[3], [(x - 2, y - 5), (x + 2, y - 5), (x, y - 2)])
    surf.blit(icon(BUBBLE_ICON[status]), (x - 4, y - 17))


# ---------------------------------------------------------------- dica de ação [E]
def draw_prompt(surf, label: str, x: int, y: int, extra: tuple[str, str] | None = None,
                key: str = "E", roda: tuple[int, int] | None = None) -> None:
    """Dica de ação: [E] label, e opcionalmente uma segunda tecla (ex.: [Q] inspecionar).
    roda=(i, n): há n alvos ao alcance e este é o i-ésimo; embaixo aparece "roda do mouse: i/n"."""
    k = keycap(key)
    w = k.get_width() + pixfont.width(label) + 18
    k2 = keycap(extra[0]) if extra else None
    if extra:
        w += k2.get_width() + pixfont.width(extra[1]) + 14
    h = 22
    r = pygame.Rect(0, 0, w, h)
    r.midbottom = (x, y)
    r.clamp_ip(pygame.Rect(2, 50, INTERNAL_W - 4, INTERNAL_H - 100))
    if r.colliderect(GUIA_RECT):
        r.right = GUIA_RECT.left - 3
    OCUPADO.append(r.inflate(0, 14 if roda else 0).move(0, 7 if roda else 0))   # os textos que sobem desviam dela
    surf.blit(frame("placa", w, h), r)
    surf.blit(k, (r.x + 6, r.y + 5))
    text(surf, label, (r.x + 10 + k.get_width(), r.y + 4), CREAM)
    if extra:
        x2 = r.x + 10 + k.get_width() + pixfont.width(label) + 12
        surf.blit(k2, (x2, r.y + 5))
        text(surf, extra[1], (x2 + k2.get_width() + 4, r.y + 4), SOFT)
    if roda:
        text(surf, f"roda do mouse: {roda[0]}/{roda[1]}", (r.centerx, r.bottom + 1), SOFT, anchor="midtop")


def draw_opcoes(surf, nomes: list[str], i: int, x: int, y: int) -> None:
    """Várias coisas para fazer no mesmo lugar: uma por linha, a escolhida acesa com a tecla E; a roda do mouse troca."""
    k = keycap("E")
    w = k.get_width() + max(pixfont.width(n) for n in nomes) + 22
    r = pygame.Rect(0, 0, max(w, pixfont.width("roda do mouse troca") + 14), 17 * len(nomes) + 20)
    r.midbottom = (x, y)
    r.clamp_ip(pygame.Rect(2, 50, INTERNAL_W - 4, INTERNAL_H - 100))
    if r.colliderect(GUIA_RECT):
        r.right = GUIA_RECT.left - 3
    OCUPADO.append(r)
    surf.blit(frame("placa", r.w, r.h), r)
    for j, nome in enumerate(nomes):
        yy = r.y + 5 + 17 * j
        if j == i:
            pygame.draw.rect(surf, C("#6a4a26"), (r.x + 4, yy - 1, r.w - 8, 16))
            surf.blit(k, (r.x + 7, yy))
        text(surf, nome, (r.x + 13 + k.get_width(), yy + 1), GOLD if j == i else SOFT)
    text(surf, "roda do mouse troca", (r.centerx, r.bottom - 14), SOFT, anchor="midtop")


# ---------------------------------------------------------------- textos flutuantes e faixa
@dataclass
class Floater:
    text: str
    color: pygame.Color
    gx: float
    gy: float
    lift: int = 56
    age: float = 0.0
    life: float = 1.6


def floater_color(msg: str) -> pygame.Color:
    if msg.startswith("Colheu"):
        return GOLD
    if msg.startswith("Regou"):
        return C("#8bd0ff")
    if msg.startswith(("Adubou", "Plantou", "Encheu")):
        return C("#a8e07a")
    if msg.startswith("Timer"):
        return C("#ffd9a0")
    bad = ("Sem ", "Ainda", "Vaso vazio", "Vaso sem", "O vaso", "A terra", "Essa", "Chegue", "Dinheiro", "Indispon")
    return C("#ff9a7a") if msg.startswith(bad) else CREAM


OCUPADO: list[pygame.Rect] = []        # dicas [E] já desenhadas neste quadro (draw_prompt); a cena limpa a cada quadro


def banner_rect(msg: str) -> pygame.Rect | None:
    """Onde o aviso do topo (draw_banner) fica, para os textos que sobem não passarem por trás dele."""
    if not msg:
        return None
    return pygame.Rect(0, 0, pixfont.width(msg) + 24, 22).move(INTERNAL_W // 2 - (pixfont.width(msg) + 24) // 2, 56)


def draw_floaters(surf, floaters: list[Floater], to_hud, banner: str = "") -> None:
    """to_hud(gx, gy) -> posição na camada do HUD. Um texto não cai em cima de outro nem da dica [E]:
    sobe até achar lugar (o mais novo fica por cima da pilha). Se bater no aviso do topo, fica logo abaixo dele."""
    usados = list(OCUPADO)
    topo = banner_rect(banner)
    for f in sorted(floaters, key=lambda f: -f.age):
        x, y = to_hud(f.gx, f.gy)
        p = f.age / f.life
        alpha = 255 if p < 0.65 else int(255 * (1 - (p - 0.65) / 0.35))
        rise = int(26 * (1 - (1 - p) ** 2))
        r = pygame.Rect(0, 0, pixfont.width(f.text) + 6, 13)
        r.midbottom = (x, y - f.lift - rise)
        for _ in range(12):                              # empilha para cima
            bate = next((u for u in usados if u.colliderect(r)), None)
            if bate is None:
                break
            r.bottom = bate.top - 1
        if topo is not None and r.top < topo.bottom + 1 and r.bottom > topo.top - 30:   # bateu no aviso: desce
            r.top = topo.bottom + 1
            for _ in range(12):
                bate = next((u for u in usados if u.colliderect(r)), None)
                if bate is None:
                    break
                r.top = bate.bottom + 1
        usados.append(r)
        text(surf, f.text, (r.centerx, r.bottom), f.color, anchor="midbottom", alpha=max(0, alpha))


def draw_banner(surf, msg: str, alpha: int) -> None:
    if not msg:
        return
    w = pixfont.width(msg) + 24
    s = frame("placa", w, 22).copy()
    s.set_alpha(alpha)
    r = s.get_rect(midtop=(INTERNAL_W // 2, 56))
    if r.colliderect(GUIA_RECT):
        r.right = max(r.w + 4, GUIA_RECT.left - 4)
    surf.blit(s, r)
    text(surf, msg, (r.centerx, r.y + 5), CREAM, anchor="midtop", alpha=alpha)


# ---------------------------------------------------------------- ajuda
HELP = [("WASD", "andar (ou setas)"), ("1-9", "trocar o item na mão"), ("Roda", "escolher o alvo (vaso, PC, fumar...)"),
        ("E", "usar no que está destacado"), ("Q", "olhar a planta (ou a janela) de perto"), ("Clique", "usar no que está sob o mouse"),
        ("T", "segure para acelerar a espera"), ("F5", "salvar"), ("F9", "carregar"),
        ("M", "música liga/desliga"), ("N", "próxima música"),
        ("G", "mostrar/esconder o guia (objetivo)"), ("H", "mostrar/esconder ajuda"), ("F11", "tela cheia"), ("Esc", "menu")]


def draw_help(surf) -> None:
    w, h = 372, 52 + 15 * len(HELP) + 24
    r = pygame.Rect(0, 0, w, h)
    r.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 6)
    surf.blit(frame("papel", w, h), r)
    ink(surf, "Controles", (r.centerx, r.y + 10), scale=2, anchor="midtop")
    for i, (key, desc) in enumerate(HELP):
        y = r.y + 42 + i * 15
        k = keycap(key)
        surf.blit(k, (r.x + 70 - k.get_width(), y))
        ink(surf, desc, (r.x + 78, y + 1))
    ink(surf, "PC = DarkChat (Antonio e compradores) e Loja. Dichavar o prensado solta sementes.", (r.centerx, r.bottom - 32), INK_MUTED, anchor="midtop")
    ink(surf, "Terra no vaso antes de plantar. Regue na vega e na flora.", (r.centerx, r.bottom - 20), INK_MUTED, anchor="midtop")


# ---------------------------------------------------------------- guia (game/guia.py)
def wrap_px(msg: str, maxw: int) -> list[str]:
    words, lines, cur = msg.split(), [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if pixfont.width(nxt) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + [cur] if cur else lines


GUIA_W = 190


def draw_guia(surf, obj, meta, feitas: int, total: int, flash: float, t: float, patrimonio: float = 0,
              extra: str = "") -> None:
    """Cartão do objetivo no canto de cima à direita, embaixo do dinheiro: o que fazer agora e a meta do dia.
    flash > 0: o objetivo acabou de mudar (a borda pisca em dourado). extra: o opcional de agora (guia.opcional)."""
    esc = TEXTO                                       # Opções > Texto grande: o objetivo em escala 2
    gw = GUIA_W if esc == 1 else 300
    lines = wrap_px(obj.texto, (gw - 20) // esc)[:4 if esc == 1 else 6]
    meta_lines = wrap_px(f"Meta dia {meta[0]}: {meta[1]}" if meta[0] is not None else f"Próxima meta: {meta[1]}",
                         gw - 20)[:2] if meta else ["Metas: todas ✓"]
    lh = 11 * esc
    extra_lines = wrap_px(f"Se quiser: {extra}", (gw - 20) // esc)[:3] if extra else []
    h = 20 + lh * (len(lines) + len(extra_lines)) + (3 if extra_lines else 0) + 6 + 11 * len(meta_lines) + 6
    global FIM_DO_GUIA
    x, y = INTERNAL_W - 6 - gw, FIM_DOS_AVISOS + 4
    FIM_DO_GUIA = y + h
    GUIA_RECT.update(x, y, gw, h)
    surf.blit(frame("placa", gw, h), (x, y))
    if flash > 0 and int(flash * 6) % 2 == 0:          # 3 piscadas por segundo, no máximo
        pygame.draw.rect(surf, GOLD, (x, y, gw, h), 2)
    label = "ESPERANDO · segure T" if obj.espera else "OBJETIVO"
    text(surf, label, (x + 9, y + 6), SOFT if obj.espera else GOLD)
    livre = feitas >= total                            # jogo livre: a régua vira o patrimônio
    text(surf, f"patrimônio $ {patrimonio:,.0f}".replace(",", ".") if livre else f"metas {feitas}/{total}", (x + gw - 9, y + 6), SOFT, anchor="topright")
    yy = y + 18
    for ln in lines:
        text(surf, ln, (x + 9, yy), CREAM, esc)
        yy += lh
    yy += 3 if extra_lines else 0
    for ln in extra_lines:
        text(surf, ln, (x + 9, yy), C("#a8e07a"), esc)
        yy += lh
    pygame.draw.line(surf, C("#6a5a46"), (x + 8, yy + 2), (x + gw - 9, yy + 2))
    yy += 6
    late = meta and meta[2]
    for ln in meta_lines:
        text(surf, ln, (x + 9, yy), BAD if late else SOFT)
        yy += 11


def draw_guide_arrow(surf, x: int, y: int, t: float) -> None:
    """Seta dourada balançando, apontando para baixo em (x, y) (ponta)."""
    y = int(y - 3 * abs(math.sin(t * 5))) if MOVIMENTO else y - 2
    pts = [(x - 7, y - 9), (x + 7, y - 9), (x, y)]
    pygame.draw.polygon(surf, OUTLINE, [(x - 9, y - 10), (x + 9, y - 10), (x, y + 2)])
    pygame.draw.polygon(surf, GOLD, pts)
    pygame.draw.rect(surf, OUTLINE, (x - 4, y - 19, 8, 10))
    pygame.draw.rect(surf, GOLD, (x - 3, y - 18, 6, 9))
