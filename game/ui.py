"""HUD: relógio, dinheiro, barra de ferramentas, painel da planta, avisos e ajuda."""
from __future__ import annotations

import pygame

from game.config import INTERNAL_W, INTERNAL_H, GENETICS, LAMPS

TOOLS = [("mao", "Mão"), ("regador", "Regador"), ("adubo", "Adubo"),
         ("semente:rapida", "Semente Rápida"), ("semente:lenta", "Semente Lenta")]

WHITE, SHADOW = pygame.Color("#f4f1e8"), pygame.Color("#14110d")
MUTED = pygame.Color("#bfb39a")
PANEL, PANEL_EDGE, PANEL_HI = pygame.Color(28, 24, 20, 225), pygame.Color("#8a7350"), pygame.Color("#c9a86a")
GOOD, WARN, BAD = pygame.Color("#7fd06a"), pygame.Color("#e8c34a"), pygame.Color("#e0604a")

_fonts: dict[int, pygame.font.Font] = {}
_icons: dict[str, pygame.Surface] = {}


def font(size: int = 20) -> pygame.font.Font:
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def text(surf, s: str, pos, color=WHITE, size: int = 20, anchor: str = "topleft") -> pygame.Rect:
    f = font(size)
    img = f.render(s, False, color)
    sh = f.render(s, False, SHADOW)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(sh, rect.move(1, 1))
    surf.blit(img, rect)
    return rect


def panel(surf, rect) -> None:
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    s.fill(PANEL)
    surf.blit(s, rect.topleft)
    pygame.draw.rect(surf, PANEL_EDGE, rect, 1)
    pygame.draw.line(surf, PANEL_HI, (rect.x + 1, rect.y + 1), (rect.right - 2, rect.y + 1))


def bar(surf, x, y, w, value, color, label: str) -> None:
    text(surf, label, (x, y - 2), size=17)
    bx = x + 76
    pygame.draw.rect(surf, SHADOW, (bx, y, w, 9))
    fill = max(0, min(1, value))
    inner = int((w - 2) * fill)
    pygame.draw.rect(surf, color, (bx + 1, y + 1, inner, 7))
    if inner > 2:
        pygame.draw.line(surf, color.lerp(WHITE, 0.45), (bx + 1, y + 1), (bx + inner, y + 1))
    for i in range(1, 4):   # marcas de 25%
        pygame.draw.line(surf, (60, 54, 46), (bx + w * i // 4, y + 8), (bx + w * i // 4, y + 8))
    if value > 1.0:         # passou do limite
        pygame.draw.rect(surf, BAD, (bx + w - 4, y, 4, 9))


def _level_color(v: float) -> pygame.Color:
    if v < 0.15 or v > 1.0:
        return BAD
    return WARN if v < 0.35 else GOOD


def icon(tool: str) -> pygame.Surface:
    if tool not in _icons:
        from game import procedural, sprites_gen
        bud = None
        if tool.startswith("semente:"):
            bud = sprites_gen.BUD[GENETICS[tool.split(":", 1)[1]]["cor_bud"]]
        _icons[tool] = procedural.tool_icon(tool, bud)
    return _icons[tool]


def draw_hotbar(surf, selected: int, world) -> None:
    n = len(TOOLS)
    w = 34
    x0 = INTERNAL_W // 2 - n * w // 2
    y = INTERNAL_H - 40
    for i, (tid, _name) in enumerate(TOOLS):
        r = pygame.Rect(x0 + i * w, y, w - 3, 32)
        panel(surf, r)
        if i == selected:
            pygame.draw.rect(surf, WARN, r, 2)
        surf.blit(icon(tid), (r.x + 4, r.y + 4))
        count = None
        if tid == "adubo":
            count = world.inv.fert
        elif tid.startswith("semente:"):
            count = world.inv.seeds.get(tid.split(":", 1)[1], 0)
        if count is not None:
            text(surf, str(count), (r.right - 2, r.bottom), size=16, anchor="bottomright")
        text(surf, str(i + 1), (r.x + 2, r.y + 1), size=14, color=MUTED)
    text(surf, TOOLS[selected][1], (INTERNAL_W // 2, y - 3), size=18, anchor="midbottom")


def draw_top(surf, world, speed: int) -> None:
    lamp = "acesa" if world.lamp_on else "apagada"
    t = f"{world.clock.text()}    Luz {world.photoperiod}/{24 - world.photoperiod} ({lamp})"
    if speed > 1:
        t += f"    x{speed}"
    text(surf, t, (8, 7), size=22)
    text(surf, f"$ {world.inv.money:.0f}", (INTERNAL_W - 8, 7), anchor="topright", color=GOOD, size=22)
    g = world.inv.harvest_grams()
    if g:
        text(surf, f"Colheita: {g:.0f} g", (INTERNAL_W - 8, 25), anchor="topright", size=17)
    text(surf, LAMPS[world.lamp_level]["nome"], (8, 25), size=17, color=MUTED)


def draw_plant_panel(surf, plant) -> None:
    r = pygame.Rect(INTERNAL_W - 192, 46, 184, 122)
    panel(surf, r)
    st = plant.inspect_state()
    text(surf, st["genetica"], (r.x + 8, r.y + 6), size=21)
    text(surf, st["fase"], (r.x + 8, r.y + 22), size=17, color=MUTED)
    x, y, w = r.x + 8, r.y + 42, 96
    bar(surf, x, y, w, st["progresso"], pygame.Color("#9fb8d8"), "Fase")
    bar(surf, x, y + 14, w, st["agua"], _level_color(st["agua"]), "Água")
    bar(surf, x, y + 28, w, st["nutrientes"], _level_color(st["nutrientes"]), "Nutrientes")
    bar(surf, x, y + 42, w, st["luz"], WARN if st["luz"] < 0.7 else GOOD, "Luz")
    bar(surf, x, y + 56, w, st["saude"], _level_color(st["saude"]), "Saúde")
    hint = ("Com sede!" if st["com_sede"] else "Encharcada!" if st["encharcada"]
            else "Com fome!" if st["com_fome"] else "")
    if plant.harvestable:
        hint = "Pronta! Use a mão."
    if hint:
        text(surf, hint, (r.x + 8, r.bottom - 4), size=17, anchor="bottomleft",
             color=GOOD if plant.harvestable else BAD)


def draw_toast(surf, msg: str) -> None:
    if msg:
        f = font(20)
        w = f.size(msg)[0] + 16
        r = pygame.Rect(0, 0, w, 20)
        r.midbottom = (INTERNAL_W // 2, INTERNAL_H - 64)
        panel(surf, r)
        text(surf, msg, r.center, anchor="center")


HELP = [
    "WASD / setas: andar",
    "1-5 ou roda do mouse: ferramenta",
    "E ou clique: usar no que está destacado",
    "Mesa: loja e venda     Poste: timer 18/6 <-> 12/12",
    "Plante, regue, adube. Troque para 12/12 para florir.",
    "F5 salvar   F9 carregar   F2 acelerar tempo",
    "H: mostrar/esconder ajuda   Esc: sair",
]


def draw_help(surf) -> None:
    r = pygame.Rect(0, 0, 380, 20 + 17 * len(HELP))
    r.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 10)
    panel(surf, r)
    for i, line in enumerate(HELP):
        text(surf, line, (r.x + 12, r.y + 10 + i * 17), size=19)
