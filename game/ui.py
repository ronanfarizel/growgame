"""HUD: barra do topo, hotbar, tooltip da planta, balões, textos flutuantes, dica de ação, ajuda e loja."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import pygame

from game import hudart, inventario, moeda, pixfont
from game.config import INTERNAL_W, INTERNAL_H, GENETICS, LAMPS, TIER_COLORS, TIER_NAMES, LIGHT_TIER_CAP, SITE_GENES
from game.hudart import INK, INK_MUTED, CREAM, OUTLINE, GOLD, icon, frame, keycap

TOOLS = [("mao", "Mão"), ("regador", "Regador"), ("terra", "Terra vegetal"), ("super_solo", "Super solo"), ("prensado", "Prensado"),
         ("semente:prensado", "Semente do prensado"), ("semente:rapida", "Semente Rápida"),
         ("semente:lenta", "Semente Lenta"), ("tesoura", "Tesoura")]
TOOLS += [("saco", "Saco zip lock grande"), ("flor", "Bud"), ("flor_zip", "Zip lock"), ("vaso", "Vaso: escolha o lugar")]
TOOLS += [(f"semente:{g}", f"Semente {GENETICS[g]['nome']}") for g in (*SITE_GENES, "santa_marta")]
TOOLS += [("frasco", "Frasco vazio"), ("oleo", "Óleo da Dona Marta")]
TOOLS += [(k, LAMPS[n]["nome"]) for k, n in inventario.LAMPADAS.items()]
TECLAS = "123456789"                  # a tecla de cada slot
UNICOS = {"mao", "regador", "tesoura", "saco"}      # sem número de quantidade


def barra(world) -> list[str]:
    """Os 9 slots: a mão e o que ele carrega ("" = vazio). Quem arruma é o inventario.slots."""
    return ["mao"] + inventario.slots(world)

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


def largura_negrito(s: str) -> int:
    return pixfont.width(s) + len(s) + 1


def negrito(surf, s: str, pos, color=CREAM, anchor: str = "topleft", alpha: int = 255) -> pygame.Rect:
    """Texto grosso com contorno: o que antes tinha moldura (Ronan, 21/12). Um pixel a mais entre as letras, para não embolar."""
    letras, x = [], 0
    for ch in re.findall("★[1-5]|.", s):                 # "★3" é uma letra só: a estrela do nível
        letras.append((x, pixfont.render(ch, color), pixfont.render(ch, OUTLINE, 1, outline=OUTLINE)))
        x += pixfont.width(ch) + pixfont.SPACING + 1
    alto = max((f.get_height() for _, _, f in letras), default=1)
    img = pygame.Surface((largura_negrito(s) + 3, alto), pygame.SRCALPHA)
    for lx, _, fundo in letras:
        img.blit(fundo, (lx, 0))
        img.blit(fundo, (lx + 1, 0))
    for lx, letra, _ in letras:
        img.blit(letra, (lx + 1, 1))
        img.blit(letra, (lx + 2, 1))
    if alpha < 255:
        img.set_alpha(alpha)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def ink(surf, s, pos, color=INK, scale=1, anchor="topleft"):
    """Texto escuro sem contorno, para usar em cima do papel."""
    return text(surf, s, pos, color, scale, anchor, outline=None)


_tool_icons: dict[str, pygame.Surface] = {}
SEED_PNG = {"rapida": "semente_verde", "lenta": "semente_roxa", "prensado": "semente_prensado"}


def _bud_icon(no_zip: bool) -> pygame.Surface | None:
    """24x24: o bud solto; embalado, o mesmo bud dentro do saquinho zip lock."""
    from game.config import ASSETS
    p = ASSETS / "png" / "embalar" / "bud.png"
    if not p.exists():
        return None
    img = pygame.image.load(str(p)).convert_alpha()
    img = img.subsurface(img.get_bounding_rect())
    k = (13 if no_zip else 21) / max(img.get_size())
    img = pygame.transform.smoothscale(img, (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))))
    for x in range(img.get_width()):                          # borda dura, de pixel
        for y in range(img.get_height()):
            c = img.get_at((x, y))
            rosa = min(c.r, c.b) > c.g + 4                    # franja do fundo da arte
            img.set_at((x, y), (*c[:3], 255) if c.a > 110 and not rosa else (0, 0, 0, 0))
    inteiro = pygame.mask.from_surface(img).connected_component()      # sem os farelos soltos em volta
    img = inteiro.to_surface(setsurface=img, unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((24, 24), pygame.SRCALPHA)
    if no_zip:
        from game.hudart import hud_png
        saco = hud_png("saco")
        if saco is None:
            return None
        saco = saco.subsurface(saco.get_bounding_rect())
        out.blit(pygame.transform.scale(saco, (18, 22)), (3, 1))
    out.blit(img, img.get_rect(center=(12, 15 if no_zip else 12)))
    if no_zip:
        for y in range(11, 17):                               # brilho do plástico por cima do bud
            out.set_at((8 + (y > 13), y), out.get_at((8 + (y > 13), y)).lerp((255, 255, 255), 0.6))
    return out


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
        if tool in ("flor", "flor_zip"):
            img = _bud_icon(tool == "flor_zip")
        if tool in ("oleo", "frasco"):                     # cheio é o desenho da Loja; vazio, o mesmo em vidro claro
            img = hud_png("loja_frasco")
            if img is not None and tool == "frasco":
                img = pygame.transform.grayscale(img)
                img.fill((60, 72, 78), special_flags=pygame.BLEND_RGB_ADD)
        if img is None and tool == "regador_vazio":
            return tool_icon("regador")
        if img is None and tool in ("tesoura", "saco", "saco_cheio", "vaso", "super_solo", *inventario.LAMPADAS):       # reserva: o desenho da Loja
            img = hud_png({"tesoura": "loja_tesoura", "saco": "loja_ziplock", "saco_cheio": "loja_ziplock",
                           "vaso": "loja_vaso"}.get(tool, f"loja_{tool}"))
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
    surf.blit(hudart.clock_face(world.clock.minutes), (13, 14))
    day = 6 * 60 <= world.clock.minutes < 18 * 60
    surf.blit(icon("sol" if day else "lua"), (34, 13))
    text(surf, f"Dia {world.clock.dia} · {world.clock.weekday}", (46, 11), SOFT)
    m = int(world.clock.minutes)
    text(surf, f"{m // 60:02d}:{m % 60:02d}", (45, 21), CREAM, scale=2)
    # luz
    on = world.lamp_on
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
        surf.blit(icon("relampago"), (305, 15))
        text(surf, f"x{speed}", (318, 12), GOLD)
    # dinheiro e colheita
    money = moeda.numero(world.inv.money if mostrado is None else mostrado)
    w = 18 + 8 + max(pixfont.width(moeda.numero(world.inv.money), 2), pixfont.width(money, 2)) + 16
    x = INTERNAL_W - 6 - w
    surf.blit(icon("moeda", 2), (x + 8, 15))
    cor = GOLD if not pulso else C("#fff3b0") if pulso > 0 else C("#ff9a80")
    pulo = -1 if pulso > 0.2 and MOVIMENTO else 0
    text(surf, money, (x + 32, 13 + pulo), cor, scale=2)
    global FIM_DOS_AVISOS, FIM_DO_GUIA
    FIM_DOS_AVISOS = FIM_DO_GUIA = 42
    GUIA_RECT.update(0, 0, 0, 0)
    from game import contatos
    novos = sum(1 for o in world.market.orders if o.status == "novo" or o.unread) + contatos.total_unread(world)
    if novos:                                       # conversas esperando no DarkChat (PC)
        label = f"{novos} conversa{'s' if novos > 1 else ''} no DarkChat"
        w3 = 9 + 6 + pixfont.width(label) + 18
        x3, y3 = INTERNAL_W - 6 - w3, 44
        FIM_DOS_AVISOS = FIM_DO_GUIA = y3 + 16                 # com o guia escondido (G), o cartão da missão também desce
        surf.blit(icon("folha"), (x3 + 7, y3 + 7))
        text(surf, label, (x3 + 21, y3 + 6), GOLD)
        GUIA_RECT.update(x3, y3, w3, 16)                       # sem o guia, os textos que sobem desviam só desta linha


# ---------------------------------------------------------------- hotbar
def tool_count(tid: str, world) -> int | None:
    """Quanto você carrega do item (None para o que é um só)."""
    if tid == "regador":
        return world.inv.agua if world.inv.regador else None
    return None if tid in UNICOS else round(inventario.carregado(world, tid))


def visible_tool_ids(world) -> list[str]:
    """Os itens que estão na barra, sem repetir."""
    return list(dict.fromkeys(t for t in barra(world) if t))


def item_icon(tid: str, world) -> pygame.Surface:
    return tool_icon("saco_cheio" if tid == "saco" and world.stats.get("saco") == "cheio" else
                     "regador_vazio" if tid == "regador" and not world.inv.agua else tid)


def item_nome(tid: str, world) -> str:
    inv = world.inv
    if tid in ("flor", "flor_zip"):                     # gramas de cada cor, com a estrela da cor
        lotes = [h for h in inv.harvest if bool(h.get("emb")) == (tid == "flor_zip")]
        cores = sorted({h["stars"] for h in lotes}, reverse=True)
        partes = [f"{sum(h['grams'] for h in lotes if h['stars'] == c):.0f} g {TIER_NAMES[c]}" for c in cores]
        return ("Bud solto: " if tid == "flor" else "No zip lock: ") + "  ".join(partes)
    if tid == "regador":
        return f"Regador ({inv.agua} rega{'s' if inv.agua != 1 else ''})" if inv.agua else "Regador vazio: pia"
    if tid == "neem":
        return f"Neem contra praga ({inv.neem} uso{'s' if inv.neem != 1 else ''})"
    return dict(TOOLS)[tid]


def draw_hotbar(surf, world, selected: int = 0) -> None:
    """Os 9 slots ficam sempre no lugar; selected = o slot na mão."""
    ids = barra(world)
    n, sw, gap = len(ids), 36, 4
    x0 = INTERNAL_W // 2 - (n * sw + (n - 1) * gap) // 2
    y = INTERNAL_H - sw - 8
    for i, tid in enumerate(ids):
        x, yy = x0 + i * (sw + gap), y - (4 if i == selected else 0)
        surf.blit(frame("slot_sel" if i == selected else "slot", sw, sw), (x, yy))
        if tid:
            ic = item_icon(tid, world)
            surf.blit(ic, ic.get_rect(center=(x + sw // 2, yy + sw // 2)))
            count = world.inv.agua if tid == "regador" else None if tid in UNICOS else inventario.no_slot(world, i - 1)
            if count is not None:
                text(surf, f"{count:.0f}", (x + sw - 3, yy + sw - 1), CREAM if count else BAD, anchor="bottomright")
        text(surf, TECLAS[i], (x + 4, yy + 1), C("#b8a888"))
    name = item_nome(ids[selected], world) if ids[selected] else "Vazio"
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
    w, h = 158, 111
    x, y = INTERNAL_W - w - 6, max(74, FIM_DO_GUIA + 4)
    if y + h > INTERNAL_H - 50:                                # encostaria na barra de itens
        x, y = 6, 92                                           # na esquerda, embaixo da linha dos avisos
    else:
        meu = pygame.Rect(x, y, w, h)                          # os textos que sobem e as dicas desviam do papel também
        GUIA_RECT.update(GUIA_RECT.union(meu) if GUIA_RECT.w else meu)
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
           "fraca": ("Saúde baixa", C("#a0402a")),
           "morta": ("Morreu. Limpe o vaso.", C("#a0402a"))}.get(status)
    if msg:
        ink(surf, msg[0], (x + 10, y + h - 18), msg[1])


def plant_status(plant) -> str | None:
    """Estado mais urgente da planta (para o balão e o tooltip)."""
    if not plant.alive:
        return "morta"
    st = plant.inspect_state()
    if plant.praga:
        return "praga"
    if plant.harvestable:
        return "pronta"
    if st["com_sede"]:
        return "sede"
    if st["encharcada"]:
        return "encharcada"
    if st["saude"] < 0.45:
        return "fraca"
    return None


BUBBLE_ICON = {"pronta": "estrela", "sede": "gota", "encharcada": "encharcada",
               "fraca": "coracao_fraco", "praga": "folha_morta", "morta": "folha_morta"}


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
    w = k.get_width() + largura_negrito(label) + 18
    k2 = keycap(extra[0]) if extra else None
    if extra:
        w += k2.get_width() + largura_negrito(extra[1]) + 14
    h = 22
    r = pygame.Rect(0, 0, w, h)
    r.midbottom = (x, y)
    r.clamp_ip(pygame.Rect(2, 50, INTERNAL_W - 4, INTERNAL_H - 100))
    if r.colliderect(GUIA_RECT):
        r.right = GUIA_RECT.left - 3
    OCUPADO.append(r.inflate(0, 14 if roda else 0).move(0, 7 if roda else 0))   # os textos que sobem desviam dela
    surf.blit(k, (r.x + 6, r.y + 5))
    negrito(surf, label, (r.x + 10 + k.get_width(), r.y + 4), CREAM)
    if extra:
        x2 = r.x + 10 + k.get_width() + largura_negrito(label) + 12
        surf.blit(k2, (x2, r.y + 5))
        negrito(surf, extra[1], (x2 + k2.get_width() + 4, r.y + 4), SOFT)
    if roda:
        text(surf, f"roda do mouse: {roda[0]}/{roda[1]}", (r.centerx, r.bottom + 1), SOFT, anchor="midtop")


OPCOES_VISIVEIS = 4


def draw_opcoes(surf, nomes: list[str], i: int, x: int, y: int, olha: str = "") -> None:
    """Várias coisas para fazer ao alcance: uma por linha, a escolhida acesa com a tecla E; a roda do mouse troca.
    Com muitas, a lista rola com a escolhida (setinhas mostram que tem mais). olha: o que o Q faz daqui."""
    dica = f"roda do mouse: {i + 1}/{len(nomes)}" + (f"  ·  Q {olha}" if olha else "")
    unicos = list(dict.fromkeys(nomes))                       # quatro vasos com sede viram uma linha: "Regar (4)"
    i, nomes = unicos.index(nomes[i]), [f"{u} ({nomes.count(u)})" if nomes.count(u) > 1 else u for u in unicos]
    k, n = keycap("E"), min(OPCOES_VISIVEIS, len(nomes))
    topo = max(0, min(i - n // 2, len(nomes) - n))
    w = k.get_width() + max(largura_negrito(nome) for nome in nomes) + 30
    r = pygame.Rect(0, 0, max(w, pixfont.width(dica) + 14), 15 * n + 16)
    r.midbottom = (x, y)
    r.clamp_ip(pygame.Rect(2, 74, INTERNAL_W - 4, INTERNAL_H - 124))
    if r.colliderect(GUIA_RECT):
        r.right = max(r.w + 4, GUIA_RECT.left - 3)
    OCUPADO.append(r)
    for j, nome in enumerate(nomes[topo:topo + n]):
        yy, sel = r.y + 5 + 15 * j, topo + j == i
        if sel:
            surf.blit(k, (r.x + 7, yy))
        (negrito if sel else text)(surf, nome, (r.x + 13 + k.get_width(), yy + 1), GOLD if sel else SOFT)
    for tem, yy, d in ((topo > 0, r.y + 9, -1), (topo + n < len(nomes), r.y + 15 * n - 3, 1)):
        if tem:
            cx = r.right - 8
            pygame.draw.polygon(surf, SOFT, [(cx - 3, yy - 2 * d), (cx + 3, yy - 2 * d), (cx, yy + 2 * d)])
    text(surf, dica, (r.centerx, r.bottom - 12), SOFT, anchor="midtop")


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
    if msg.startswith(("Plantou", "Encheu")):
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
    linhas = linhas_do_aviso(msg)
    r = pygame.Rect(0, 0, max(map(largura_negrito, linhas)) + 24, 10 + 12 * len(linhas))
    r.midtop = (INTERNAL_W // 2, 56 - 11 * (len(linhas) - 1))        # duas linhas crescem para cima, longe da lista de ações
    if r.colliderect(GUIA_RECT):
        r.right = max(r.w + 4, GUIA_RECT.left - 4)
    return r


def linhas_do_aviso(msg: str) -> list[str]:
    """O aviso do topo em uma linha ou, se passaria por cima do objetivo, em duas ou mais."""
    cabe = (GUIA_RECT.left if GUIA_RECT.w and GUIA_RECT.top < 90 else INTERNAL_W) - 34
    linhas = [""]
    for p in msg.split():
        nova = f"{linhas[-1]} {p}".strip()
        if linhas[-1] and largura_negrito(nova) > cabe:
            linhas.append(p)
        else:
            linhas[-1] = nova
    return linhas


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
        r.clamp_ip(pygame.Rect(2, 0, INTERNAL_W - 4, INTERNAL_H))
        if r.right > GUIA_RECT.left and r.top < GUIA_RECT.bottom:        # o objetivo fica livre
            r.right = GUIA_RECT.left - 3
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
    r = banner_rect(msg)
    for i, ln in enumerate(linhas_do_aviso(msg)):
        negrito(surf, ln, (r.centerx, r.y + 5 + 12 * i), CREAM, anchor="midtop", alpha=alpha)


# ---------------------------------------------------------------- ajuda
HELP = [("WASD", "andar (ou setas)"), ("1-9", "trocar o item na mão"), ("Roda", "escolher o alvo (vaso, PC, fumar...)"),
        ("E", "usar no que está destacado"), ("Q", "olhar a planta (ou a janela) de perto"), ("Clique", "usar no que está sob o mouse"),
        ("R", "pegar o vaso; de novo, guardar"), ("F", "abrir ou fechar a janela (perto dela)"), ("E", "no interruptor: a luz do teto"), ("T", "segure para o tempo correr"), ("F5", "salvar"), ("F9", "carregar"),
        ("M", "música liga/desliga"), ("N", "próxima música"),
        ("G", "mostrar/esconder o guia (objetivo)"), ("H", "mostrar/esconder ajuda"), ("F11", "tela cheia"), ("Esc", "menu")]


HELP_FIM = ("No PC: DarkChat e Loja. Dichavar o prensado solta sementes.", "Terra no vaso antes de plantar. Regue quando ela pedir.")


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
    ink(surf, HELP_FIM[0], (r.centerx, r.bottom - 32), INK_MUTED, anchor="midtop")
    ink(surf, HELP_FIM[1], (r.centerx, r.bottom - 20), INK_MUTED, anchor="midtop")


# ---------------------------------------------------------------- guia (game/guia.py)
def wrap_px(msg: str, maxw: int) -> list[str]:
    words, lines, cur = [], [], ""
    for w in msg.split():                             # "$ 105" não se separa
        if words and words[-1].endswith("$"):
            words[-1] += " " + w
        else:
            words.append(w)
    for w in words:
        nxt = f"{cur} {w}".strip()
        if pixfont.width(nxt) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + [cur] if cur else lines


GUIA_W = 190


def draw_missao(surf, titulo: str, sub: str, como: str, k: float, resto: float) -> None:
    """O cartão da missão nova, embaixo do objetivo (Ronan, 22/12): o que fazer e como. Entra pela direita, fica o tempo
    de ler e sai para cima, para dentro da quest do canto. k: 0-1 = quanto já entrou ou falta sair; resto: 0-1 do tempo."""
    global FIM_DO_GUIA
    esc = TEXTO
    w = 196 if esc == 1 else 300
    tit = wrap_px(titulo, (w - 20) // esc)
    faz, how = wrap_px(sub, (w - 20) // esc), wrap_px(como, (w - 20) // esc)
    lh = 11 * esc
    alto = lambda: 20 + lh * (len(tit) + len(faz) + len(how)) + (4 if how else 0) + 10
    cabe = lambda: FIM_DO_GUIA + 4 + alto() <= INTERNAL_H - 62      # acima da barra de itens e do nome do que está na mão
    if not cabe():                                            # Texto grande: sai a explicação e, se for preciso, o título (já está no guia)
        how = []
    if not cabe():
        tit = []
    if not cabe():                                            # o guia comprido demais: o que fazer vai na letra normal
        esc, lh = 1, 11
        faz = wrap_px(sub, w - 20)
    h = alto()
    cartao = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(cartao, (20, 15, 12, 236), (0, 0, w, h), border_radius=4)
    pygame.draw.rect(cartao, C("#5a4326"), (0, 0, w, h), 1, border_radius=4)
    pygame.draw.rect(cartao, GOLD, (0, 4, 2, h - 8))
    text(cartao, "MISSÃO NOVA", (10, 5), GOLD)
    y = 18
    for linhas, cor, folga in ((tit, CREAM, 0), (faz, C("#a8e07a"), 0), (how, SOFT, 4)):
        y += folga if linhas else 0
        for ln in linhas:
            text(cartao, ln, (10, y), cor, esc)
            y += lh
    pygame.draw.rect(cartao, C("#3a2c1c"), (10, h - 5, w - 20, 1))
    pygame.draw.rect(cartao, GOLD, (10, h - 5, round((w - 20) * resto), 1))        # quanto falta para sumir
    k = k if MOVIMENTO else 1.0
    r = cartao.get_rect(topright=(INTERNAL_W - 6, FIM_DO_GUIA + 4))
    if resto > 0.5:
        r.x += round((1 - k) ** 2 * (w + 10))                 # entrando pela direita
    else:
        r.y -= round((1 - k) * 26)                            # saindo: sobe e some na quest
        cartao.set_alpha(int(255 * k))
    surf.blit(cartao, r)
    meu = pygame.Rect(INTERNAL_W - 6 - w, FIM_DO_GUIA + 4, w, h)
    GUIA_RECT.update(GUIA_RECT.union(meu) if GUIA_RECT.w else meu)      # com o guia escondido (G) só tem este cartão
    FIM_DO_GUIA += 4 + h


def draw_guia(surf, obj, meta, feitas: int, total: int, flash: float, t: float, patrimonio: float = 0,
              extra: str = "", apagado: bool = False) -> None:
    """Objetivo no canto de cima à direita, embaixo do dinheiro, sem moldura (Ronan, 21/12): o que fazer agora e a meta do dia.
    flash > 0: o objetivo acabou de mudar (o texto pisca). extra: a segunda linha (outra missão, ou a espera que
    corre por trás, apagada)."""
    esc = TEXTO                                       # Opções > Texto grande: o objetivo em escala 2
    gw = GUIA_W if esc == 1 else 300
    lines = wrap_px(obj.texto[:1].upper() + obj.texto[1:], (gw - 20) // esc)[:4 if esc == 1 else 6]
    meta_lines = wrap_px(f"Meta dia {meta[0]}: {meta[1]}" if meta[0] is not None else f"Próxima meta: {meta[1]}",
                         gw - 20)[:2] if meta else ["Metas: todas ✓"]
    lh = 11 * esc
    extra_lines = wrap_px(extra[0].upper() + extra[1:], (gw - 20) // esc)[:3] if extra else []
    tit_lines = wrap_px(obj.titulo, (gw - 20) // esc)[:2] if obj.titulo else []       # missão da história: o nome da quest
    h = 20 + lh * (len(tit_lines) + len(lines) + len(extra_lines)) + (3 if extra_lines else 0) + 6 + 11 * len(meta_lines) + 6
    em = 1                                             # a meta do dia cresce junto, se ainda sobrar lugar para o cartão da missão
    if esc > 1 and meta:
        grande = wrap_px(" ".join(meta_lines), (gw - 20) // esc)
        if FIM_DOS_AVISOS + 4 + h + lh * len(grande) - 11 * len(meta_lines) <= 190:
            h += lh * len(grande) - 11 * len(meta_lines)
            meta_lines, em = grande, esc
    global FIM_DO_GUIA
    x, y = INTERNAL_W - 6 - gw, FIM_DOS_AVISOS + 4
    FIM_DO_GUIA = y + h
    GUIA_RECT.update(x, y, gw, h)
    if esc > 1:                                        # Texto grande passa por cima da janela: fundo escuro só nele
        largo = max(pixfont.width(ln) * e for ls, e in ((tit_lines + lines + extra_lines, esc), (meta_lines, em)) for ln in ls)
        fundo = pygame.Surface((largo + 14, h), pygame.SRCALPHA)
        fundo.fill((20, 15, 12, 178))
        surf.blit(fundo, (x + gw - 9 - largo - 7, y))
    pisca = flash > 0 and int(flash * 6) % 2 == 0      # 3 piscadas por segundo, no máximo
    label = "ESPERANDO · segure T" if obj.espera else "MISSÃO" if obj.titulo else "OBJETIVO"
    livre = feitas >= total                            # jogo livre: a régua vira o patrimônio
    dir_ = x + gw - 9                                  # sem moldura e à direita: o texto fica no fundo escuro
    regua = text(surf, f"patrimônio {moeda.grana(patrimonio)}" if livre else f"metas {feitas}/{total}", (dir_, y + 6), SOFT, anchor="topright")
    GUIA_RECT.union_ip(text(surf, label, (regua.x - 8, y + 6), SOFT if obj.espera else GOLD, anchor="topright"))
    yy = y + 18
    for ln in tit_lines:
        text(surf, ln, (dir_, yy), GOLD, esc, anchor="topright")
        yy += lh
    for ln in lines:
        text(surf, ln, (dir_, yy), GOLD if pisca else CREAM, esc, anchor="topright")
        yy += lh
    yy += 3 if extra_lines else 0
    for ln in extra_lines:
        text(surf, ln, (dir_, yy), SOFT if apagado else C("#a8e07a"), esc, anchor="topright")
        yy += lh
    yy += 4
    late = meta and meta[2]
    for ln in meta_lines:
        text(surf, ln, (dir_, yy), BAD if late else SOFT, em, anchor="topright")
        yy += 11 * em


def draw_guide_arrow(surf, x: int, y: int, t: float) -> None:
    """Seta dourada balançando, apontando para baixo em (x, y) (ponta)."""
    y = int(y - 3 * abs(math.sin(t * 5))) if MOVIMENTO else y - 2
    pts = [(x - 7, y - 9), (x + 7, y - 9), (x, y)]
    pygame.draw.polygon(surf, OUTLINE, [(x - 9, y - 10), (x + 9, y - 10), (x, y + 2)])
    pygame.draw.polygon(surf, GOLD, pts)
    pygame.draw.rect(surf, OUTLINE, (x - 4, y - 19, 8, 10))
    pygame.draw.rect(surf, GOLD, (x - 3, y - 18, 6, 9))
