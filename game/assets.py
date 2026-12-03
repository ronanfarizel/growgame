"""Carregamento de sprites.

Ordem de busca:
- Plantas: assets/png/plants/<genetica>_<fase>.png -> assets/png/plants/default_<fase>.png
           -> assets/txt/plant_<fase>.txt
- Personagem: assets/png/player/<dir>_<quadro>.png -> assets/png/player.png (folha 4x2)
              -> assets/txt/player_<dir>_<quadro>.txt (oeste espelha o leste se faltar)
Piso, parede e móveis são desenhados por código (procedural.py).
"""
from __future__ import annotations

import pygame

from game.config import ASSETS, SPRITE_W, SPRITE_H, GENETICS

TXT = ASSETS / "txt"
PNG = ASSETS / "png"
DIRS = ["s", "n", "l", "o"]          # ordem das colunas da folha player.png
PLANT_PHASES = ["semente", "muda", "vegetativo", "floracao", "pronta", "morta"]


def hex_color(s: str) -> pygame.Color:
    return pygame.Color(s)


def load_palette() -> dict[str, pygame.Color]:
    """Linhas "<char> #rrggbb"; linhas começando com "#" são comentário."""
    pal: dict[str, pygame.Color] = {}
    for line in (TXT / "palette.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 1 and parts[0] != "#" and parts[1].startswith("#"):
            pal[parts[0]] = hex_color(parts[1])
    return pal


PALETTE: dict[str, pygame.Color] = {}


def palette() -> dict[str, pygame.Color]:
    if not PALETTE:
        PALETTE.update(load_palette())
    return PALETTE


def read_txt_rows(path) -> list[str]:
    return [ln.rstrip("\n\r") for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def txt_to_surface(path, w: int = SPRITE_W, h: int = SPRITE_H,
                   swap: dict[str, str] | None = None) -> pygame.Surface:
    """Converte um sprite em texto numa Surface w x h, encostado embaixo."""
    rows = read_txt_rows(path)
    pal = palette()
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    top = h - len(rows)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row[:w]):
            ch = (swap or {}).get(ch, ch)
            if ch in pal:
                surf.set_at((i, top + j), pal[ch])
    return surf


def _load_png(path, expect: tuple[int, int] | None = None) -> pygame.Surface | None:
    if not path.exists():
        return None
    try:
        img = pygame.image.load(str(path))
        img = img.convert_alpha() if pygame.display.get_surface() else img
    except pygame.error as e:
        print(f"[arte] não consegui abrir {path.name}: {e}")
        return None
    if expect and img.get_size() != expect:
        print(f"[arte] {path.parent.name}/{path.name} tem {img.get_size()}, esperado {expect}. "
              f"Vou usar assim mesmo (encostado embaixo e centralizado).")
    return img


class Sprites:
    def __init__(self) -> None:
        self.plants: dict[tuple[str, str], pygame.Surface] = {}
        self.player: dict[tuple[str, int], pygame.Surface] = {}
        self.reload()

    def reload(self) -> None:
        self.plants.clear()
        self.player.clear()
        for gen, info in GENETICS.items():
            for phase in PLANT_PHASES:
                self.plants[(gen, phase)] = self._plant(gen, phase, info["cor_bud"])
        self._load_player()

    def _plant(self, gen: str, phase: str, bud: str) -> pygame.Surface:
        exp = (SPRITE_W, SPRITE_H)
        for name in (f"{gen}_{phase}.png", f"default_{phase}.png"):
            img = _load_png(PNG / "plants" / name, exp)
            if img:
                return img
        return txt_to_surface(TXT / f"plant_{phase}.txt", swap={"b": bud})

    def _load_player(self) -> None:
        exp = (SPRITE_W, SPRITE_H)
        sheet = _load_png(PNG / "player.png", (SPRITE_W * 4, SPRITE_H * 2))
        for d_i, d in enumerate(DIRS):
            for f in (0, 1):
                img = _load_png(PNG / "player" / f"{d}_{f}.png", exp)
                if img is None and sheet is not None:
                    img = sheet.subsurface((d_i * SPRITE_W, f * SPRITE_H, SPRITE_W, SPRITE_H)).copy()
                if img is None:
                    p = TXT / f"player_{d}_{f}.txt"
                    if p.exists():
                        img = txt_to_surface(p)
                if img is not None:
                    self.player[(d, f)] = img
        for f in (0, 1):    # oeste = leste espelhado, se não houver arte própria
            if ("o", f) not in self.player and ("l", f) in self.player:
                self.player[("o", f)] = pygame.transform.flip(self.player[("l", f)], True, False)

    def plant(self, gen: str, phase: str) -> pygame.Surface:
        return self.plants[(gen, phase)]
