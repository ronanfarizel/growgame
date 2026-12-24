"""Carregamento de sprites (planta e personagem), com prioridade para a arte própria (PNG).

Ordem de busca:
- Plantas: assets/png/plants/<genetica>_<fase>.png -> assets/png/plants/default_<fase>.png
           -> assets/txt/plant_<fase>.txt -> arte gerada por código (sprites_gen.py, ampliada x2)
- Personagem: assets/png/player/<dir>_<quadro>.png (oeste = leste espelhado). A folha antiga player.png saiu em 21/12.
              -> assets/txt/player_<dir>_<quadro>.txt -> arte gerada por código (ampliada x2)

Movimento: arte parada ganha balanço, sede/fome (plantas), passos e respiração (personagem) em animate.py.
Se o artista desenhar os quadros 2 e 3 de andar, eles são usados como estão.
"""
from __future__ import annotations

from functools import lru_cache

import pygame

from game import animate, gestos, sprites_gen
from game.config import ASSETS, SPRITE_W, SPRITE_H, GENETICS, ART_SCALE

TXT = ASSETS / "txt"
PNG = ASSETS / "png"
DIRS = ["s", "n", "l", "o"]          # ordem das colunas da folha player.png
FRAMES = 4
ACTION_SIZE = (96, 96)          # quadros de ação do Ronnie (o objeto na mão sobra para o lado)
# ação -> quadros mínimos; usa até ACTION_MAX_FRAMES se houver (_0.._3, docs/BRIEFING_ACOES_4Q.md)
ACTIONS = {"regar": 2, "adubar": 2, "plantar": 2, "colher": 2, "dichavar": 2, "comemora": 1, "ansioso": 1, "tirar_moletom": 4, "encher": 4, "varrer": 4}
ACTION_MAX_FRAMES = 4
SMOKE_FRAMES = 4                # fumar: acende, traga, solta a fumaça, relaxa
PLANT_PHASES = ["semente", "muda", "vegetativo", "floracao", "pronta", "morta"]
SWAYS = (0, 1, 0, -1)                # ciclo de balanço da planta
MOOD_ART = {"sede": ("vegetativo",), "fome": ("vegetativo",)}   # humor com desenho próprio, e em que fases


def _up(s: pygame.Surface) -> pygame.Surface:
    return pygame.transform.scale_by(s, ART_SCALE) if ART_SCALE > 1 else s


def load_palette() -> dict[str, pygame.Color]:
    """Linhas "<char> #rrggbb"; linhas começando com "#" são comentário."""
    pal: dict[str, pygame.Color] = {}
    for line in (TXT / "palette.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 1 and parts[0] != "#" and parts[1].startswith("#"):
            pal[parts[0]] = pygame.Color(parts[1])
    return pal


def read_txt_rows(path) -> list[str]:
    return [ln.rstrip("\n\r") for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def txt_to_surface(path, swap: dict[str, str] | None = None) -> pygame.Surface:
    """Sprite em texto -> Surface do tamanho do desenho (largura da maior linha)."""
    rows = read_txt_rows(path)
    pal = load_palette()
    w = max(len(r) for r in rows)
    surf = pygame.Surface((w, len(rows)), pygame.SRCALPHA)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            ch = (swap or {}).get(ch, ch)
            if ch in pal:
                surf.set_at((i, j), pal[ch])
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


PISCADAS, PISCA_S = (3.0, 6.6, 11.4), 0.12           # num ciclo de 12 s: de 3,6 em 3,6 ou 4,8 s, por 0,12 s


def _piscando(t: float) -> bool:
    return any(p <= t % 12 < p + PISCA_S for p in PISCADAS)


class Sprites:
    def __init__(self) -> None:
        self._plant_cache: dict[tuple, pygame.Surface] = {}
        self._plant_custom: dict[tuple[str, str], pygame.Surface | None] = {}
        self.player: dict[tuple[str, int], pygame.Surface] = {}
        self.player_idle: dict[str, list[pygame.Surface]] = {}
        self.reload()

    def reload(self) -> None:
        self._plant_cache.clear()
        self._plant_custom.clear()
        for gen in GENETICS:
            for phase in PLANT_PHASES + list(MOOD_ART):
                self._plant_custom[(gen, phase)] = self._custom_plant(gen, phase)
        self._load_player()

    # ---------- plantas ----------
    @staticmethod
    @lru_cache(maxsize=None)
    def _plant_propria(gen: str, phase: str) -> bool:
        return (PNG / "plants" / f"{gen}_{phase}.png").exists()

    def _custom_plant(self, gen: str, phase: str) -> pygame.Surface | None:
        exp = (SPRITE_W, SPRITE_H)
        for name in (f"{gen}_{phase}.png", f"default_{phase}.png"):
            img = _load_png(PNG / "plants" / name, exp)
            if img:
                return img
        txt = TXT / f"plant_{phase}.txt"
        if txt.exists():
            return txt_to_surface(txt, swap={"b": GENETICS[gen]["cor_bud"]})
        return None

    def plant(self, gen: str, phase: str, frame: int = 0, mood: str = "ok") -> pygame.Surface:
        if not self._plant_propria(gen, phase):               # genética do site sem desenho próprio nesta fase
            gen = GENETICS.get(gen, {}).get("arte", gen)
        sway = SWAYS[frame % len(SWAYS)]
        key = (gen, phase, sway, mood)
        if key not in self._plant_cache:
            custom = self._plant_custom.get((gen, phase))
            drawn = self._plant_custom.get((gen, mood)) if phase in MOOD_ART.get(mood, ()) else None
            if drawn is not None:                       # com sede / com fome desenhadas (só na vegetativa)
                img = animate.sway(drawn, sway, amp=2.0 * drawn.get_height() / SPRITE_H)
            elif custom is not None:
                img = animate.sway(animate.mood(custom, mood), sway, amp=2.0 * custom.get_height() / SPRITE_H)
            else:
                img = _up(sprites_gen.plant_sprite(phase, GENETICS[gen]["cor_bud"], sway, mood))
            self._plant_cache[key] = img
        return self._plant_cache[key]

    # ---------- personagem ----------
    def _load_player(self) -> None:
        exp = (SPRITE_W, SPRITE_H)
        self.player.clear()
        self.player_idle.clear()
        self.smoke: list[pygame.Surface] = []
        self.smoke_custom = False
        sheet = _load_png(PNG / "player.png")
        rows = sheet.get_height() // SPRITE_H if sheet else 0
        drawn: dict[tuple[str, int], pygame.Surface] = {}
        for d_i, d in enumerate(DIRS):
            for f in range(FRAMES):
                img = _load_png(PNG / "player" / f"{d}_{f}.png", exp)
                if img is None and sheet is not None and f < rows and sheet.get_width() >= (d_i + 1) * SPRITE_W:
                    img = sheet.subsurface((d_i * SPRITE_W, f * SPRITE_H, SPRITE_W, SPRITE_H)).copy()
                if img is None:
                    p = TXT / f"player_{d}_{f}.txt"
                    if p.exists():
                        img = txt_to_surface(p)
                if img is not None:
                    drawn[(d, f)] = img
        custom = bool(drawn)
        for d in DIRS:
            full = lambda k: all((k, f) in drawn for f in range(FRAMES))  # noqa: E731
            mirror = (d, 0) not in drawn or (full("l") and not full("o"))
            if custom and d == "o" and mirror and ("l", 0) in drawn:
                for f in range(FRAMES):     # oeste = leste espelhado
                    if ("l", f) in drawn:
                        drawn[("o", f)] = pygame.transform.flip(drawn[("l", f)], True, False)
            if custom and (d, 0) in drawn:
                if all((d, f) in drawn for f in range(FRAMES)):
                    frames = [drawn[(d, f)] for f in range(FRAMES)]
                else:
                    frames = animate.walk_cycle(drawn[(d, 0)], drawn.get((d, 1)), d)
                base = drawn[(d, 0)]
            else:
                frames = [_up(sprites_gen.player_sprite(d, f)) for f in range(FRAMES)]
                base = frames[0]
            for f, img in enumerate(frames):
                self.player[(d, f)] = img
            self.player_idle[d] = [base, animate.breathe(base)]
        # parado desenhado (idle_<dir>_<n>): respira trocando 0 e 1; sem o 1, respira por código. De lado, o 1 é ele piscando
        self.pisca: dict[tuple[str, bool], pygame.Surface] = {}               # (lado, de moletom) -> olho fechado
        for d in ("s", "n", "l"):
            img = _load_png(PNG / "player" / f"idle_{d}_0.png", exp)
            if img is not None:
                second = _load_png(PNG / "player" / f"idle_{d}_1.png", exp)
                if d == "l" and second is not None:
                    self.pisca["l", False], second = second, None
                self.player_idle[d] = [img, second or animate.breathe(img)]
        if (PNG / "player" / "idle_l_0.png").exists():
            self.player_idle["o"] = [pygame.transform.flip(i, True, False) for i in self.player_idle["l"]]
        # ações (olhando para a direita; a cena espelha quando precisa)
        self.actions: dict[str, list[pygame.Surface]] = {}
        for name, n in ACTIONS.items():
            frames = []
            for i in range(ACTION_MAX_FRAMES):
                path = PNG / "player" / f"{name}_{i}.png"
                if not path.exists():
                    break
                frames.append(_load_png(path, ACTION_SIZE))
            if len(frames) >= n and all(f is not None for f in frames):
                self.actions[name] = frames
        if "plantar" in self.actions:
            self.actions["pegar"] = self.actions["plantar"]             # os mesmos quadros, outra tabela (gestos.PEGAR)
        if "plantar" in self.actions:                    # mexendo na bancada (louça, café): inclinado, balançando de leve
            um = self.actions["plantar"][0]
            dois = pygame.Surface(um.get_size(), pygame.SRCALPHA)
            dois.blit(um, (1, 0))
            self.actions["mexer"] = [um, dois] * 3
        # fumando: 4 quadros desenhados (96x96); sem eles, as 2 poses antigas geradas por código
        base = self.player_idle["s"][0]
        drawn = [_load_png(PNG / "player" / f"fumar_{i}.png", ACTION_SIZE) for i in range(SMOKE_FRAMES)]
        self.smoke_custom = all(f is not None for f in drawn)
        self.smoke = drawn if self.smoke_custom else [animate.smoke_pose(base, bool(i)) for i in range(2)]
        if self.smoke_custom and "encher" in self.actions:                # montado com as mãos de encher e de fumar
            self.actions["louca"] = gestos.louca(self.actions["encher"][0])
            self.actions["cafe"] = gestos.cafe(self.actions["encher"][0], drawn[1], drawn[3])
        self.gesto = {n: gestos.quadros(n, f) for n, f in self.actions.items() if n in gestos.GESTOS}      # um por batida da tabela
        self.fumar: dict[tuple[str, int], pygame.Surface] = {}           # os quadros de fumar retocados (game/gestos.py)
        if self.smoke_custom:
            acende, traga, sopra, fim = self.smoke
            self.smoke[2] = gestos.sem_nuvem(sopra)
            for k in range(2):
                self.fumar["chama", k] = gestos.chama(acende, k)
            for k in (1, 2):
                self.fumar["traga", k] = gestos.tronco(gestos.brasa(traga, "fumar_1", k), -1)
            self.fumar["solta", 0] = gestos.tronco(fim, 1)

        # vestido da rua (moletom, jeans e tênis), só na chegada do dia 0: moletom_<dir>_<n> e moletom_idle_<dir>_<n>
        self.moletom: dict[tuple[str, int], pygame.Surface] = {}
        self.moletom_idle: dict[str, pygame.Surface] = {}
        for d in ("s", "n", "l"):
            for f in range(FRAMES):
                img = _load_png(PNG / "player" / f"moletom_{d}_{f}.png", exp)
                if img is not None:
                    self.moletom[(d, f)] = img
            img = _load_png(PNG / "player" / f"moletom_idle_{d}_0.png", exp)
            if img is not None:
                self.moletom_idle[d] = img
        if len(self.moletom) < 3 * FRAMES or len(self.moletom_idle) < 3:          # tudo ou nada
            self.moletom, self.moletom_idle = {}, {}
        for f in range(FRAMES if self.moletom else 0):
            self.moletom[("o", f)] = pygame.transform.flip(self.moletom[("l", f)], True, False)
        if self.moletom:
            self.moletom_idle["o"] = pygame.transform.flip(self.moletom_idle["l"], True, False)
            img = _load_png(PNG / "player" / "moletom_idle_l_1.png", exp)
            if img is not None:
                self.pisca["l", True] = img
        for (_, rua), img in list(self.pisca.items()):
            self.pisca["o", rua] = pygame.transform.flip(img, True, False)

    def vestido(self, d: str, frame: int | None, t: float = 0.0) -> pygame.Surface:
        """O Ronnie com a roupa da rua: andando (frame) ou parado (None)."""
        if frame is not None:
            return self.moletom[(d, frame)]
        return self.pisca[d, True] if (d, True) in self.pisca and _piscando(t) else self.moletom_idle[d]

    def idle(self, d: str, t: float) -> pygame.Surface:
        """Parado: respira (quadro 1 por ~0,5 s a cada ~1,6 s)."""
        if (d, False) in self.pisca and _piscando(t):
            return self.pisca[d, False]
        frames = self.player_idle.get(d) or self.player_idle["s"]
        return frames[1] if (t % 1.6) > 1.1 else frames[0]
