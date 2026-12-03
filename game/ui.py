"""HUD: relógio, dinheiro, barra de ferramentas, painel da planta, avisos e ajuda."""
from __future__ import annotations

import pygame

from game.config import INTERNAL_W, INTERNAL_H, GENETICS, LAMPS

TOOLS = [("mao", "Mão"), ("regador", "Regador"), ("adubo", "Adubo"),
         ("semente:rapida", "Sem. Rápida"), ("semente:lenta", "Sem. Lenta")]

WHITE, SHADOW = pygame.Color("#f4f1e8"), pygame.Color("#1b1712")
PANEL, PANEL_EDGE = pygame.Color(30, 26, 22, 215), pygame.Color("#8a7350")
GOOD, WARN, BAD = pygame.Color("#7fd06a"), pygame.Color("#e8c34a"), pygame.Color("#e0604a")

_fonts: dict[int, pygame.font.Font] = {}


def font(size: int = 16) -> pygame.font.Font:
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def text(surf, s: str, pos, color=WHITE, size: int = 16, anchor: str = "topleft") -> pygame.Rect:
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


def bar(surf, x, y, w, value, color, label: str) -> None:
    text(surf, label, (x, y - 1), size=14)
    bx = x + 58
    pygame.draw.rect(surf, SHADOW, (bx, y, w, 6))
    fill = max(0, min(1, value))
    pygame.draw.rect(surf, color, (bx + 1, y + 1, int((w - 2) * fill), 4))
    if value > 1.0:    # passou do limite: marca vermelha
        pygame.draw.rect(surf, BAD, (bx + w - 3, y, 3, 6))


def _level_color(v: float) -> pygame.Color:
    if v < 0.15 or v > 1.0:
        return BAD
    return WARN if v < 0.35 else GOOD


def tool_icon(tool: str) -> pygame.Surface:
    s = pygame.Surface((12, 12), pygame.SRCALPHA)
    if tool == "mao":
        pygame.draw.rect(s, pygame.Color("#f1c08f"), (3, 4, 6, 7))
        for i in range(4):
            pygame.draw.line(s, pygame.Color("#f1c08f"), (3 + i * 2, 1 + (i % 2)), (3 + i * 2, 5))
        pygame.draw.line(s, pygame.Color("#cf9567"), (1, 6), (3, 8))
    elif tool == "regador":
        pygame.draw.rect(s, pygame.Color("#4f8fcf"), (2, 4, 7, 6))
        pygame.draw.line(s, pygame.Color("#4f8fcf"), (9, 6), (11, 3))
        pygame.draw.arc(s, pygame.Color("#2b5c87"), (1, 1, 6, 6), 0, 3.14)
    elif tool == "adubo":
        pygame.draw.rect(s, pygame.Color("#a87444"), (2, 2, 8, 9))
        pygame.draw.rect(s, pygame.Color("#6cbf45"), (4, 5, 4, 3))
    else:
        gen = tool.split(":", 1)[1]
        col = pygame.Color("#cfe07a") if GENETICS[gen]["cor_bud"] == "b" else pygame.Color("#b98fd6")
        for (x, y) in ((3, 4), (7, 3), (5, 7), (8, 8)):
            pygame.draw.ellipse(s, pygame.Color("#c9a46a"), (x - 1, y - 1, 3, 3))
        pygame.draw.circle(s, col, (6, 6), 1)
    return s


_icons: dict[str, pygame.Surface] = {}


def draw_hotbar(surf, selected: int, world) -> None:
    n = len(TOOLS)
    w = 22
    x0 = INTERNAL_W // 2 - n * w // 2
    y = INTERNAL_H - 28
    for i, (tid, _name) in enumerate(TOOLS):
        r = pygame.Rect(x0 + i * w, y, w - 2, 20)
        panel(surf, r)
        if i == selected:
            pygame.draw.rect(surf, WARN, r, 1)
        if tid not in _icons:
            _icons[tid] = tool_icon(tid)
        surf.blit(_icons[tid], (r.x + 4, r.y + 2))
        count = None
        if tid == "adubo":
            count = world.inv.fert
        elif tid.startswith("semente:"):
            count = world.inv.seeds.get(tid.split(":", 1)[1], 0)
        if count is not None:
            text(surf, str(count), (r.right - 1, r.bottom), size=12, anchor="bottomright")
        text(surf, str(i + 1), (r.x + 1, r.y), size=11, color=pygame.Color("#bfb39a"))
    text(surf, TOOLS[selected][1], (INTERNAL_W // 2, y - 2), size=14, anchor="midbottom")


def draw_top(surf, world, speed: int) -> None:
    lamp = "acesa" if world.lamp_on else "apagada"
    t = f"{world.clock.text()}   Luz {world.photoperiod}/{24 - world.photoperiod} ({lamp})"
    if speed > 1:
        t += f"   x{speed}"
    text(surf, t, (6, 5))
    text(surf, f"$ {world.inv.money:.0f}", (INTERNAL_W - 6, 5), anchor="topright", color=GOOD)
    g = world.inv.harvest_grams()
    if g:
        text(surf, f"Colheita: {g:.0f} g", (INTERNAL_W - 6, 17), anchor="topright", size=14)
    text(surf, LAMPS[world.lamp_level]["nome"], (6, 17), size=14, color=pygame.Color("#bfb39a"))


def draw_plant_panel(surf, plant) -> None:
    r = pygame.Rect(INTERNAL_W - 146, 34, 140, 92)
    panel(surf, r)
    st = plant.inspect_state()
    text(surf, st["genetica"], (r.x + 5, r.y + 4))
    text(surf, st["fase"], (r.x + 5, r.y + 15), size=14, color=pygame.Color("#bfb39a"))
    x, y, w = r.x + 5, r.y + 30, 72
    bar(surf, x, y, w, st["progresso"], pygame.Color("#9fb8d8"), "Fase")
    bar(surf, x, y + 11, w, st["agua"], _level_color(st["agua"]), "Água")
    bar(surf, x, y + 22, w, st["nutrientes"], _level_color(st["nutrientes"]), "Nutrientes")
    bar(surf, x, y + 33, w, st["luz"], WARN if st["luz"] < 0.7 else GOOD, "Luz")
    bar(surf, x, y + 44, w, st["saude"], _level_color(st["saude"]), "Saúde")
    hint = ("Com sede!" if st["com_sede"] else "Encharcada!" if st["encharcada"]
            else "Com fome!" if st["com_fome"] else "")
    if plant.harvestable:
        hint = "Pronta! Use a mão."
    if hint:
        text(surf, hint, (r.x + 5, r.bottom - 3), size=14, anchor="bottomleft",
             color=GOOD if plant.harvestable else BAD)


def draw_toast(surf, msg: str) -> None:
    if msg:
        f = font(16)
        w = f.size(msg)[0] + 12
        r = pygame.Rect(0, 0, w, 15)
        r.midbottom = (INTERNAL_W // 2, INTERNAL_H - 46)
        panel(surf, r)
        text(surf, msg, r.center, anchor="center")


HELP = [
    "WASD / setas: andar",
    "1-5 ou roda do mouse: ferramenta",
    "E ou clique: usar no que está destacado",
    "Mesa: loja e venda   Poste: timer 18/6 <-> 12/12",
    "Plante, regue, adube. Troque para 12/12 para florir.",
    "F5 salvar   F9 carregar   F2 acelerar tempo",
    "H: mostrar/esconder ajuda   Esc: sair",
]


def draw_help(surf) -> None:
    r = pygame.Rect(0, 0, 300, 14 + 12 * len(HELP))
    r.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 10)
    panel(surf, r)
    for i, line in enumerate(HELP):
        text(surf, line, (r.x + 8, r.y + 7 + i * 12), size=14)
