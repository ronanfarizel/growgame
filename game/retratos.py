"""Retratos dos encontros: meio corpo (da cintura para cima), 160x224, com gesto.

Cada personagem pode ter poses: assets/png/retratos/<nome>_<pose>.png (ex.: vizinha_esperta.png).
Sem a pose, usa <nome>.png; sem arte nenhuma, desenha um busto simples por código, só para o diálogo funcionar.
"""
from __future__ import annotations

import pygame

from game.config import ASSETS

SIZE = (160, 224)
POSES = {
    "eu": ("neutro", "desconfiado", "sem_graca"),
    "motoboy": ("neutro", "negociando", "rindo"),
    "vizinha": ("neutro", "esperta", "brava"),
    "comprador": ("neutro", "sem_graca", "feliz"),
    "atravessador": ("neutro",),
    **{f"comprador_{k}": ("neutro", "sem_graca", "feliz") for k in "bcde"},      # rosto só, animado (tools/rosto_vivo.py)
    "sindico": ("neutro", "bravo", "desconfiado"),
    "mingau": ("neutro", "pego"),                    # o gato da Dona Marta, sentado na porta (animado) e no colo dela
}
C = pygame.Color
_cache: dict[tuple[str, str], pygame.Surface] = {}

# cor da pele, roupa, cabelo/capacete e um detalhe por personagem (só para o desenho provisório)
LOOKS = {
    "eu": {"pele": "#c98d62", "roupa": "#3f5a35", "cabelo": "#2b211b", "extra": "capuz"},
    "motoboy": {"pele": "#9a6440", "roupa": "#c8601e", "cabelo": "#1f2430", "extra": "capacete"},
    "vizinha": {"pele": "#e2b28a", "roupa": "#7a4a8c", "cabelo": "#b9b4ae", "extra": "oculos"},
    "comprador": {"pele": "#b47a50", "roupa": "#2f4f7a", "cabelo": "#3a2a1e", "extra": "bone"},
    "sindico": {"pele": "#d8a884", "roupa": "#b8a47c", "cabelo": "#9a958e", "extra": "oculos"},
    "atravessador": {"pele": "#c99a72", "roupa": "#26262a", "cabelo": "#2a2a2c", "extra": "bone"},
}


# ---------------------------------------------------------------- retrato animado
# Folha 4x2 de quadros 160x224 (gerada por tools/retrato_anim.py): <nome>_anim.png + <nome>_anim.json.
# Se existir, o diálogo usa ela no lugar das poses paradas.
ANIM_FRAMES = ["idle_0", "idle_smoke_1", "blink", "talk", "raise_can", "drink", "drag", "exhale"]
ANIMATIONS = {
    "idle": {"frames": [0, 1, 0], "ms": 450, "loop": True},          # fumaça subindo
    "talk": {"frames": [0, 3], "ms": 140, "loop": True},             # boca mexendo enquanto o texto aparece
    "blink": {"frames": [2], "ms": 120, "loop": False},              # piscada por cima do idle/talk
    "drink": {"frames": [4, 5, 4], "ms": [220, 650, 200], "loop": False},
    "drag": {"frames": [6, 7], "ms": [550, 450], "loop": False},     # trago e baforada
}
BLINK_EVERY = (3.0, 5.5)                                             # segundos entre piscadas


class AnimPortrait:
    """Estado da animação de um retrato durante uma conversa. update() a cada quadro; frame() para desenhar.

    Prioridade: ação pontual (drink/drag) > piscada > fala (enquanto o texto é digitado) > idle.
    """

    def __init__(self, frames: list[pygame.Surface], anims: dict, rnd=None) -> None:
        import random
        self.frames, self.anims = frames, anims
        self.caras: dict[str, list[pygame.Surface]] = {}         # pose -> o rosto dela, de boca fechada e aberta
        self._com_cara: dict[tuple, pygame.Surface] = {}
        self.rnd = rnd or random.Random()
        self.t = 0.0                 # relógio do loop (idle/talk)
        self.talking = False
        self.action: str | None = None
        self.action_t = 0.0
        self.next_blink = self.rnd.uniform(*BLINK_EVERY)
        self.blink_t = -1.0          # >= 0: piscando há blink_t segundos

    def _steps(self, name: str) -> list[tuple[int, float]]:
        a = self.anims[name]
        ms = a["ms"] if isinstance(a["ms"], list) else [a["ms"]] * len(a["frames"])
        return [(f, m / 1000) for f, m in zip(a["frames"], ms)]

    def play(self, name: str) -> None:
        if name in self.anims:
            self.action, self.action_t = name, 0.0

    def update(self, dt: float, talking: bool) -> None:
        if talking != self.talking:
            self.talking, self.t = talking, 0.0
        self.t += dt
        if self.action:
            self.action_t += dt
            if self.action_t >= sum(d for _, d in self._steps(self.action)):
                self.action = None
        if self.blink_t >= 0:
            self.blink_t += dt
            if self.blink_t >= self._steps("blink")[0][1]:
                self.blink_t = -1.0
                self.next_blink = self.rnd.uniform(*BLINK_EVERY)
        else:
            self.next_blink -= dt
            if self.next_blink <= 0:
                self.blink_t = 0.0

    def index(self) -> int:
        if self.action:
            t = self.action_t
            for f, d in self._steps(self.action):
                if t < d:
                    return f
                t -= d
            return self._steps(self.action)[-1][0]
        if self.blink_t >= 0:
            return self._steps("blink")[0][0]
        steps = self._steps("talk" if self.talking else "idle")
        t = self.t % sum(d for _, d in steps)
        for f, d in steps:
            if t < d:
                return f
            t -= d
        return steps[-1][0]

    def frame(self, pose: str = "neutro") -> pygame.Surface:
        """O quadro de agora; com outra cara, só o rosto muda (na piscada, no trago e no gole vale o quadro de sempre)."""
        i = self.index()
        if pose not in self.caras or self.action or self.blink_t >= 0:
            return self.frames[i]
        if (pose, i) not in self._com_cara:
            img = self.frames[i].copy()
            img.blit(self.caras[pose][i == ANIM_FRAMES.index("talk")], (0, 0))
            self._com_cara[pose, i] = img
        return self._com_cara[pose, i]


def animated(name: str, rnd=None) -> AnimPortrait | None:
    """Retrato animado de <nome>, se a folha e o json existirem e tiverem o tamanho certo; senão None."""
    import json
    base = ASSETS / "png" / "retratos"
    png, js = base / f"{name}_anim.png", base / f"{name}_anim.json"
    if not (png.exists() and js.exists()):
        return None
    try:
        meta = json.loads(js.read_text(encoding="utf-8"))
        sheet = pygame.image.load(str(png))
        frames = []
        for fname in ANIM_FRAMES:
            f = meta["frames"][fname]
            if (f["w"], f["h"]) != SIZE:
                return None
            frames.append(sheet.subsurface((f["x"], f["y"], f["w"], f["h"])).copy())
        custom = {k: v for k, v in meta.get("animations", {}).items()     # dá para ajustar tempos no json
                  if k in ANIMATIONS and "ms" in v and all(0 <= f < len(frames) for f in v.get("frames", [-1]))}
        anims = {**ANIMATIONS, **custom}
    except (ValueError, KeyError, TypeError, pygame.error) as e:
        print(f"[retratos] {png.name} ignorado: {e}")
        return None
    retrato = AnimPortrait(frames, anims, rnd)
    for pose in POSES.get(name, ()):                 # <nome>_cara_<pose>_0 e _1: só o rosto, no lugar certo do quadro
        caras = [_load(f"{name}_cara_{pose}_{b}") for b in (0, 1)]
        if all(caras):
            retrato.caras[pose] = caras
    return retrato


def _load(stem: str) -> pygame.Surface | None:
    path = ASSETS / "png" / "retratos" / f"{stem}.png"
    if not path.exists():
        return None
    img = pygame.image.load(str(path))
    return img if img.get_size() == SIZE else None


def portrait(name: str, pose: str = "neutro") -> pygame.Surface:
    key = (name, pose)
    if key not in _cache:
        img = _load(f"{name}_{pose}") or _load(name)
        if img is None:
            img = pygame.Surface(SIZE, pygame.SRCALPHA)
            bust = pygame.transform.scale(_draw(LOOKS.get(name, LOOKS["comprador"])), (128, 176))
            img.blit(bust, bust.get_rect(midbottom=(SIZE[0] // 2, SIZE[1])))
        _cache[key] = img
    return _cache[key]


def _shade(col: str, f: float) -> pygame.Color:
    c = C(col)
    return C(max(0, min(255, int(c.r * f))), max(0, min(255, int(c.g * f))), max(0, min(255, int(c.b * f))))


def _draw(look: dict) -> pygame.Surface:
    s = pygame.Surface((64, 88), pygame.SRCALPHA)
    out = C("#141218")
    skin, cloth, hair = look["pele"], look["roupa"], look["cabelo"]
    pygame.draw.ellipse(s, out, (2, 58, 60, 46))
    pygame.draw.ellipse(s, C(cloth), (4, 60, 56, 44))
    pygame.draw.ellipse(s, _shade(cloth, 0.75), (4, 72, 56, 32))
    pygame.draw.rect(s, out, (24, 46, 16, 16))
    pygame.draw.rect(s, _shade(skin, 0.8), (25, 46, 14, 15))
    head = pygame.Rect(16, 16, 32, 38)
    pygame.draw.ellipse(s, out, head.inflate(2, 2))
    pygame.draw.ellipse(s, C(skin), head)
    pygame.draw.ellipse(s, _shade(skin, 0.85), (head.x + 18, head.y + 6, 14, 30))
    for x in (25, 36):
        pygame.draw.rect(s, out, (x, 33, 3, 3))
    pygame.draw.line(s, _shade(skin, 0.55), (29, 45), (35, 45))
    extra = look["extra"]
    if extra == "capuz":
        pygame.draw.arc(s, out, (8, 6, 48, 60), 0.2, 2.95, 9)
        pygame.draw.arc(s, C(cloth), (9, 7, 46, 58), 0.25, 2.9, 7)
        pygame.draw.rect(s, C(hair), (22, 46, 20, 6))
    elif extra == "capacete":
        pygame.draw.ellipse(s, out, (11, 6, 42, 34))
        pygame.draw.ellipse(s, C(hair), (12, 7, 40, 32))
        pygame.draw.rect(s, C(hair), (12, 22, 40, 8))
        pygame.draw.rect(s, C("#5a8aa0"), (16, 26, 32, 5))
    elif extra == "oculos":
        for dx in (-3, 3):
            for cx in range(14 + dx, 52 + dx, 7):
                pygame.draw.circle(s, C(hair), (cx, 17), 6)
        for x in (23, 34):
            pygame.draw.rect(s, out, (x, 31, 8, 7), 1)
    elif extra == "bone":
        pygame.draw.rect(s, out, (14, 12, 36, 12), border_radius=6)
        pygame.draw.rect(s, C(cloth), (15, 13, 34, 10), border_radius=5)
        pygame.draw.rect(s, _shade(cloth, 0.7), (30, 21, 22, 4))
    return s
