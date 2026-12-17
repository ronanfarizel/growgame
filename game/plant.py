"""Simulação da planta. Python puro (sem pygame), para dar para testar."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

from game.config import GENETICS, LIGHT_TIER_CAP, CARE_HEALTH_MIN

STAGES = ["semente", "muda", "vegetativo", "pre_floracao", "floracao", "pronta", "passou", "morta"]
STAGE_NAMES = {
    "semente": "Semente", "muda": "Muda", "vegetativo": "Vegetativo",
    "pre_floracao": "Pré-floração", "floracao": "Floração", "pronta": "Pronta p/ colher",
    "passou": "Passou do ponto", "morta": "Morta",
}

# Ritmo: tudo acontece PACE vezes mais rápido por hora de jogo que numa planta real
# (fases mais curtas, consumo e dano proporcionais). Rápida ~4 dias de jogo, Lenta ~6,5.
PACE = 4

# Horas mínimas em cada fase (vegetativo e floração dependem da genética)
FIXED_HOURS = {"semente": 6, "muda": 18, "pre_floracao": 12, "pronta": 24}

WATER_USE = {k: v * PACE for k, v in {"semente": 0.006, "muda": 0.010, "vegetativo": 0.014,
             "pre_floracao": 0.016, "floracao": 0.018, "pronta": 0.014, "passou": 0.012}.items()}
NUTRIENT_USE = {k: v * PACE for k, v in {"vegetativo": 0.006, "pre_floracao": 0.007, "floracao": 0.008}.items()}

LOW = 0.15        # abaixo disso falta água/nutriente
SOAKED = 1.0      # acima disso está encharcado / queimando


@dataclass
class Plant:
    genetic: str
    stage: str = "semente"
    hours_in_stage: float = 0.0
    water: float = 0.7
    nutrients: float = 0.6
    health: float = 1.0
    health_sum: float = 0.0
    health_n: int = 0
    light_sum: float = 0.0
    light_n: int = 0
    extra_veg_hours: float = 0.0
    flower_light: dict = field(default_factory=dict)   # horas de luz na floração por fonte (0 janela, 1 HPS, 2 LED)

    # ---------- regras ----------
    @property
    def gen(self) -> dict:
        return GENETICS[self.genetic]

    def stage_hours(self) -> float:
        if self.stage == "vegetativo":
            return self.gen["veg_dias"] * 24
        if self.stage == "floracao":
            return self.gen["flor_dias"] * 24
        return FIXED_HOURS.get(self.stage, 0)

    @property
    def alive(self) -> bool:
        return self.stage != "morta"

    @property
    def harvestable(self) -> bool:
        return self.stage in ("pronta", "passou")

    def progress(self) -> float:
        """0–1 dentro da fase atual (para a barra do HUD)."""
        h = self.stage_hours()
        return 1.0 if h <= 0 else min(1.0, self.hours_in_stage / h)

    def tick_hour(self, light_on: bool, light_power: float, photoperiod: int, source: int = 0) -> None:
        """Avança uma hora de jogo. source = de onde vem a luz (0 janela, 1 HPS, 2 LED)."""
        if not self.alive:
            return

        # Consumo
        self.water = max(0.0, self.water - WATER_USE.get(self.stage, 0.01))
        self.nutrients = max(0.0, self.nutrients - NUTRIENT_USE.get(self.stage, 0.0))

        # Saúde
        dmg = 0.0
        if self.water < LOW:
            dmg += 0.012 * PACE
        elif self.water > SOAKED:
            dmg += 0.005 * PACE
        if self.stage in NUTRIENT_USE:
            if self.nutrients < LOW:
                dmg += 0.006 * PACE
            elif self.nutrients > SOAKED:
                dmg += 0.008 * PACE
        if dmg:
            self.health = max(0.0, self.health - dmg)
        elif light_on:
            self.health = min(1.0, self.health + 0.004 * PACE)
        # água acima de 1 escorre aos poucos
        if self.water > SOAKED:
            self.water = max(SOAKED, self.water - 0.02 * PACE)

        if self.health <= 0:
            self.stage = "morta"
            return

        self.health_sum += self.health
        self.health_n += 1
        if light_on and self.stage != "semente":
            self.light_sum += light_power
            self.light_n += 1
            if self.stage in ("pre_floracao", "floracao", "pronta"):
                k = str(source)                     # str: o save em JSON guarda as chaves como texto
                self.flower_light[k] = self.flower_light.get(k, 0) + 1

        # Crescimento: com sede cresce devagar
        rate = 0.3 if self.water < LOW else 1.0
        flowering_light = photoperiod <= 12
        if self.stage in ("pre_floracao", "floracao") and not flowering_light:
            rate = 0.0    # com 18/6 a floração para
        self.hours_in_stage += rate
        if self.stage == "vegetativo" and self.hours_in_stage > self.stage_hours():
            self.extra_veg_hours += rate
        self._advance(flowering_light)

    def _advance(self, flowering_light: bool) -> None:
        if self.hours_in_stage < self.stage_hours():
            return
        nxt = {"semente": "muda", "muda": "vegetativo", "pre_floracao": "floracao",
               "floracao": "pronta", "pronta": "passou"}
        if self.stage == "vegetativo":
            if not flowering_light:
                return      # fica no vegetativo até trocar o timer para 12/12
            self._set("pre_floracao")
        elif self.stage in nxt:
            self._set(nxt[self.stage])

    def _set(self, stage: str) -> None:
        self.stage = stage
        self.hours_in_stage = 0.0

    # ---------- ações ----------
    def give_water(self, amount: float = 0.5) -> None:
        self.water = min(1.3, self.water + amount)

    def give_nutrients(self, amount: float = 0.4) -> None:
        self.nutrients = min(1.3, self.nutrients + amount)

    def light_factor(self) -> float:
        return self.light_sum / self.light_n if self.light_n else 0.0

    def avg_health(self) -> float:
        return self.health_sum / self.health_n if self.health_n else self.health

    def main_light(self) -> int:
        """Fonte de luz que mais iluminou a floração (empate: a mais fraca)."""
        if not self.flower_light:
            return 0
        best = max(sorted(self.flower_light, key=int), key=lambda k: self.flower_light[k])  # max fica com o 1º empatado
        return int(best)

    def harvest(self, by_hand: bool = False) -> tuple[float, int]:
        """Gramas e cor (1 vermelha, 2 verde, 3 azul). Só vale se harvestable.

        A luz da floração define a melhor cor possível; saúde baixa, passar do ponto ou colher na mão
        derrubam 1 cor (no máximo 1, e nunca abaixo da vermelha)."""
        if not self.harvestable:
            raise ValueError("planta não está pronta")
        veg_bonus = 1 + min(self.extra_veg_hours / (24 / PACE), 7) * 0.03
        grams = self.gen["rend_base"] * self.avg_health() * max(self.light_factor(), 0.2) * veg_bonus
        if self.stage == "passou":
            grams *= 0.8
        tier = LIGHT_TIER_CAP[self.main_light()]
        if by_hand or self.stage == "passou" or self.avg_health() < CARE_HEALTH_MIN:
            tier -= 1
        return round(grams, 1), max(1, tier)

    # ---------- sprite e estado ----------
    def sprite_phase(self) -> str:
        return {"pre_floracao": "vegetativo", "passou": "pronta"}.get(self.stage, self.stage)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Plant":
        return cls(**d)

    def inspect_state(self) -> dict:
        """Estado legível para o HUD e, no futuro, para a tela de inspeção."""
        return {
            "genetica": self.gen["nome"], "fase": STAGE_NAMES[self.stage], "progresso": self.progress(),
            "agua": self.water, "nutrientes": self.nutrients, "saude": self.health,
            "luz": self.light_factor(), "encharcada": self.water > SOAKED,
            "com_sede": self.water < LOW, "com_fome": self.nutrients < LOW and self.stage in NUTRIENT_USE,
        }
