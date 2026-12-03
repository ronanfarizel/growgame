"""HUD: barra do topo, hotbar, tooltip da planta, balões, textos flutuantes, dica de ação, ajuda e loja."""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game import hudart, pixfont
from game.config import INTERNAL_W, INTERNAL_H, GENETICS, LAMPS
from game.hudart import INK, INK_MUTED, CREAM, OUTLINE, GOLD, icon, frame, keycap

TOOLS = [("mao", "Mão"), ("regador", "Regador"), ("adubo", "Adubo"),
         ("semente:rapida", "Semente Rápida"), ("semente:lenta", "Semente Lenta")]

C = pygame.Color
GOOD, WARN, BAD = C("#7fd06a"), C("#e8c34a"), C("#e0604a")
SOFT = C("#d8c49a")
GREEN_INK = C("#2f6a22")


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
SEED_PNG = {"b": "semente_verde", "v": "semente_roxa"}   # cor do bud -> pacote de semente


def tool_icon(tool: str) -> pygame.Surface:
    """Ícone 24x24 da barra: PNG de assets/png/hud se houver, senão gerado por código."""
    if tool not in _tool_icons:
        from game import procedural, sprites_gen
        from game.hudart import hud_png
        bud = None
        png = tool
        if tool.startswith("semente:"):
            cor = GENETICS[tool.split(":", 1)[1]]["cor_bud"]
            bud = sprites_gen.BUD[cor]
            png = SEED_PNG.get(cor, "")
        img = hud_png(png) if png else None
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
def draw_top(surf, world, speed: int) -> None:
    # relógio
    surf.blit(frame("placa", 128, 44), (6, 6))
    surf.blit(hudart.clock_face(world.clock.minutes), (13, 14))
    day = 6 * 60 <= world.clock.minutes < 18 * 60
    surf.blit(icon("sol" if day else "lua"), (34, 13))
    text(surf, f"Dia {world.clock.day}", (46, 11), SOFT)
    m = int(world.clock.minutes)
    text(surf, f"{m // 60:02d}:{m % 60:02d}", (45, 21), CREAM, scale=2)
    # luz
    on = world.lamp_on
    surf.blit(frame("placa", 156, 44), (138, 6))
    surf.blit(icon("lampada" if on else "lampada_off", 2), (147, 19))
    text(surf, f"Luz {world.photoperiod}/{24 - world.photoperiod}", (172, 11), CREAM)
    text(surf, "acesa" if on else "apagada", (230, 11), GOLD if on else C("#9aa3ad"))
    text(surf, LAMPS[world.lamp_level]["nome"], (172, 25), SOFT)
    if speed > 1:
        surf.blit(frame("placa", 54, 26), (298, 6))
        surf.blit(icon("relampago"), (305, 15))
        text(surf, f"x{speed}", (318, 12), GOLD)
    # dinheiro e colheita
    money = f"{world.inv.money:.0f}"
    w = 18 + 8 + pixfont.width(money, 2) + 16
    x = INTERNAL_W - 6 - w
    surf.blit(frame("placa", w, 36), (x, 6))
    surf.blit(icon("moeda", 2), (x + 8, 15))
    text(surf, money, (x + 32, 13), GOLD, scale=2)
    g = world.inv.harvest_grams()
    if g:
        label = f"{g:.0f} g"
        w2 = 9 + 6 + pixfont.width(label) + 18
        x2 = INTERNAL_W - 6 - w2
        surf.blit(frame("placa", w2, 24), (x2, 44))
        surf.blit(icon("pote"), (x2 + 7, 51))
        text(surf, label, (x2 + 21, 50), CREAM)


# ---------------------------------------------------------------- hotbar
def draw_hotbar(surf, selected: int, world) -> None:
    n, sw, gap = len(TOOLS), 36, 4
    x0 = INTERNAL_W // 2 - (n * sw + (n - 1) * gap) // 2
    y = INTERNAL_H - sw - 8
    for i, (tid, _name) in enumerate(TOOLS):
        sel = i == selected
        x, yy = x0 + i * (sw + gap), y - (4 if sel else 0)
        surf.blit(frame("slot_sel" if sel else "slot", sw, sw), (x, yy))
        ic = tool_icon(tid)
        surf.blit(ic, ic.get_rect(center=(x + sw // 2, yy + sw // 2)))
        count = None
        if tid == "adubo":
            count = world.inv.fert
        elif tid.startswith("semente:"):
            count = world.inv.seeds.get(tid.split(":", 1)[1], 0)
        if count is not None:
            text(surf, str(count), (x + sw - 3, yy + sw - 1), CREAM if count else BAD, anchor="bottomright")
        text(surf, str(i + 1), (x + 4, yy + 1), C("#b8a888"))
    name = TOOLS[selected][1]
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


def draw_plant_tooltip(surf, plant) -> None:
    """Painel da planta destacada, fixo na lateral direita (não cobre os vasos)."""
    w, h = 158, 124
    x, y = INTERNAL_W - w - 6, 74
    surf.blit(frame("papel", w, h), (x, y))
    st = plant.inspect_state()
    ink(surf, st["genetica"], (x + 10, y + 8), scale=2)
    ink(surf, st["fase"], (x + w - 10, y + 14), INK_MUTED, anchor="topright")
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
            ("sol", "Luz", st["luz"], WARN if st["luz"] < 0.7 else GOOD),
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
def draw_prompt(surf, label: str, x: int, y: int) -> None:
    k = keycap("E")
    w = k.get_width() + pixfont.width(label) + 18
    h = 22
    r = pygame.Rect(0, 0, w, h)
    r.midbottom = (x, y)
    r.clamp_ip(pygame.Rect(2, 50, INTERNAL_W - 4, INTERNAL_H - 100))
    surf.blit(frame("placa", w, h), r)
    surf.blit(k, (r.x + 6, r.y + 5))
    text(surf, label, (r.x + 10 + k.get_width(), r.y + 4), CREAM)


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
    if msg.startswith(("Adubou", "Plantou")):
        return C("#a8e07a")
    if msg.startswith("Timer"):
        return C("#ffd9a0")
    bad = ("Sem ", "Ainda", "Vaso vazio", "O vaso", "Essa", "Chegue", "Dinheiro", "Indispon")
    return C("#ff9a7a") if msg.startswith(bad) else CREAM


def draw_floaters(surf, floaters: list[Floater], to_hud) -> None:
    """to_hud(gx, gy) -> posição na camada do HUD."""
    for f in floaters:
        x, y = to_hud(f.gx, f.gy)
        p = f.age / f.life
        alpha = 255 if p < 0.65 else int(255 * (1 - (p - 0.65) / 0.35))
        rise = int(26 * (1 - (1 - p) ** 2))
        text(surf, f.text, (x, y - f.lift - rise), f.color, anchor="midbottom", alpha=max(0, alpha))


def draw_banner(surf, msg: str, alpha: int) -> None:
    if not msg:
        return
    w = pixfont.width(msg) + 24
    s = frame("placa", w, 22).copy()
    s.set_alpha(alpha)
    r = s.get_rect(midtop=(INTERNAL_W // 2, 56))
    surf.blit(s, r)
    text(surf, msg, (r.centerx, r.y + 5), CREAM, anchor="midtop", alpha=alpha)


# ---------------------------------------------------------------- ajuda
HELP = [("WASD", "andar (ou setas)"), ("1-5", "trocar ferramenta (ou roda do mouse)"),
        ("E", "usar no que está destacado"), ("Clique", "usar no que está sob o mouse"),
        ("F2", "acelerar o tempo"), ("F5", "salvar"), ("F9", "carregar"),
        ("H", "mostrar/esconder ajuda"), ("Esc", "sair")]


def draw_help(surf) -> None:
    w, h = 320, 52 + 15 * len(HELP) + 24
    r = pygame.Rect(0, 0, w, h)
    r.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 6)
    surf.blit(frame("papel", w, h), r)
    ink(surf, "Controles", (r.centerx, r.y + 10), scale=2, anchor="midtop")
    for i, (key, desc) in enumerate(HELP):
        y = r.y + 42 + i * 15
        k = keycap(key)
        surf.blit(k, (r.x + 70 - k.get_width(), y))
        ink(surf, desc, (r.x + 78, y + 1))
    ink(surf, "Mesa = loja e venda.  Poste = timer 18/6 ou 12/12.", (r.centerx, r.bottom - 32), INK_MUTED, anchor="midtop")
    ink(surf, "A planta só flora com 12/12.", (r.centerx, r.bottom - 20), INK_MUTED, anchor="midtop")


# ---------------------------------------------------------------- loja
SHOP_ICON = {"vender": ("moeda", 2), "adubo": None, "vaso": ("vaso", 2), "lampada": ("lampada", 2)}


def _shop_icon(item_id: str) -> pygame.Surface:
    if item_id.startswith("semente:"):
        return tool_icon(item_id)
    if item_id == "adubo":
        return tool_icon("adubo")
    name, sc = SHOP_ICON[item_id]
    return icon(name, sc)


def draw_shop(surf, world, items, sel: int, msg: str) -> list[pygame.Rect]:
    row_h = 32
    w, h = 392, 62 + row_h * len(items) + 40
    r = pygame.Rect(0, 0, w, h)
    r.center = (INTERNAL_W // 2, INTERNAL_H // 2 + 4)
    surf.blit(frame("papel", w, h), r)
    ink(surf, "Loja da mesa", (r.x + 14, r.y + 12), scale=2)
    money = f"{world.inv.money:.0f}"
    mx = r.right - 14 - pixfont.width(money, 2)
    surf.blit(icon("moeda", 2), (mx - 24, r.y + 14))
    ink(surf, money, (mx, r.y + 12), scale=2)
    pygame.draw.line(surf, INK_MUTED, (r.x + 12, r.y + 42), (r.right - 12, r.y + 42))
    rows = []
    for i, it in enumerate(items):
        row = pygame.Rect(r.x + 10, r.y + 48 + i * row_h, w - 20, row_h - 2)
        rows.append(row)
        if i == sel:
            pygame.draw.rect(surf, C("#d6bd8a"), row)
            pygame.draw.rect(surf, C("#a8885a"), row, 1)
            ink(surf, ">", (row.x + 3, row.y + 10), INK)
        ic = _shop_icon(it["id"])
        if not it["ok"]:
            ic = ic.copy()
            ic.set_alpha(90)
        surf.blit(ic, ic.get_rect(center=(row.x + 24, row.centery)))
        col = INK if it["ok"] else INK_MUTED
        ink(surf, it["rotulo"], (row.x + 42, row.y + 3), col)
        ink(surf, it.get("desc", ""), (row.x + 42, row.y + 16), INK_MUTED)
        preco = it["preco"]
        if it["id"] == "vender":
            ptxt, pcol = f"+{-preco:.0f}", GREEN_INK if it["ok"] else INK_MUTED
        else:
            ptxt = f"{preco:.0f}"
            pcol = (C("#a0402a") if preco > world.inv.money else INK) if it["ok"] else INK_MUTED
        pw = pixfont.width(ptxt)
        ink(surf, ptxt, (row.right - 8, row.y + 9), pcol, anchor="topright")
        surf.blit(icon("moeda"), (row.right - 8 - pw - 13, row.y + 10))
    if msg:
        ink(surf, msg, (r.centerx, r.bottom - 34), INK, anchor="midtop")
    # rodapé com teclas
    parts = [("W", None), ("S", "escolher"), ("E", "comprar"), ("Esc", "fechar")]
    total = sum(keycap(k).get_width() + (pixfont.width(d) + 12 if d else 2) for k, d in parts)
    x = r.centerx - total // 2
    y = r.bottom - 20
    for k, d in parts:
        kc = keycap(k)
        surf.blit(kc, (x, y))
        x += kc.get_width() + 2
        if d:
            ink(surf, d, (x + 2, y + 1), INK_MUTED)
            x += pixfont.width(d) + 10
    return rows
