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

# Ritmo: um ciclo inteiro (semente até colher) em ~1 dia de jogo. Dano e recuperação por hora.
PACE = 4

# Horas mínimas em cada fase (vegetativo e floração dependem da genética)
FIXED_HOURS = {"semente": 2, "muda": 3, "pre_floracao": 3, "pronta": 12}

# Água: plantar já rega; depois só pede água quando entra na vega e quando entra na flora.
THIRSTY_AT = ("vegetativo", "pre_floracao")
# Nutrientes: um adubo (100%) dura o ciclo todo; a planta gasta CYCLE_NUTRIENTS do começo da vega até colher.
NUTRIENT_STAGES = ("vegetativo", "pre_floracao", "floracao")
NUTRIENT_USE = dict.fromkeys(NUTRIENT_STAGES)       # compatibilidade: as fases que comem nutriente
CYCLE_NUTRIENTS = 0.8
VEG_BONUS_HOURS = 6       # cada 6 h a mais de vega (timer 18/6) = +3% de rendimento, até 7 vezes

# Tricomas (vistos na lupa): transparentes na 2ª metade da floração, leitosos quando fica pronta, âmbar quando passa.
EARLY_FROM = 0.4          # progresso da floração a partir do qual dá para colher cedo (tricoma transparente)
EARLY_GRAMS = 0.7         # colher cedo rende 70% e cai 1 cor
AMBAR_GRAMS = 0.8         # passou do ponto (âmbar): rende 80% e cai 1 cor, mas o efeito fica pesado

LOW = 0.15        # abaixo disso falta água/nutriente
SOAKED = 1.0      # acima disso está encharcado / queimando


@dataclass
class Plant:
    genetic: str
    stage: str = "semente"
    hours_in_stage: float = 0.0
    water: float = 1.0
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
            return self.gen["veg_h"]
        if self.stage == "floracao":
            return self.gen["flor_h"]
        return FIXED_HOURS.get(self.stage, 0)

    def nutrient_rate(self) -> float:
        """Nutriente gasto por hora nas fases que comem (100% dura o ciclo todo)."""
        return CYCLE_NUTRIENTS / (self.gen["veg_h"] + FIXED_HOURS["pre_floracao"] + self.gen["flor_h"])

    @property
    def thirsty(self) -> bool:
        return self.water < LOW

    @property
    def alive(self) -> bool:
        return self.stage != "morta"

    @property
    def harvestable(self) -> bool:
        return self.stage in ("pronta", "passou")

    def trichomes(self) -> str | None:
        """Como estão os tricomas: None (sem flor ou começo), "transparente", "leitoso" (ponto) ou "ambar"."""
        if self.stage == "floracao" and self.progress() >= EARLY_FROM:
            return "transparente"
        return {"pronta": "leitoso", "passou": "ambar"}.get(self.stage)

    @property
    def early_ok(self) -> bool:
        """Dá para colher cedo (tricomas transparentes): rende menos e perde 1 cor."""
        return self.trichomes() == "transparente"

    def progress(self) -> float:
        """0–1 dentro da fase atual (para a barra do HUD)."""
        h = self.stage_hours()
        return 1.0 if h <= 0 else min(1.0, self.hours_in_stage / h)

    def tick_hour(self, light_on: bool, light_power: float, photoperiod: int, source: int = 0) -> None:
        """Avança uma hora de jogo. source = de onde vem a luz (0 janela, 1 HPS, 2 LED)."""
        if not self.alive:
            return

        # Consumo: a água não seca sozinha (a sede vem na troca de fase); o nutriente vai do vaso aos poucos
        if self.stage in NUTRIENT_STAGES:
            self.nutrients = max(0.0, self.nutrients - self.nutrient_rate())

        # Saúde
        dmg = 0.0
        if self.water < LOW:
            dmg += 0.012 * PACE
        if self.stage in NUTRIENT_STAGES and self.nutrients < LOW:
            dmg += 0.012 * PACE
        if dmg:
            self.health = max(0.0, self.health - dmg)
        elif light_on:
            self.health = min(1.0, self.health + 0.004 * PACE)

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
        if stage in THIRSTY_AT:
            self.water = 0.1           # entrou na vega / na flora: pede uma regada

    # ---------- ações ----------
    def give_water(self) -> bool:
        """Rega só quando ela pede (troca de fase). Devolve se regou."""
        if not self.thirsty:
            return False
        self.water = 1.0
        return True

    def give_nutrients(self, amount: float = 1.0) -> None:
        """Adubo: sobe ~100% dos nutrientes (no máximo cheio)."""
        self.nutrients = min(1.0, self.nutrients + amount)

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
        """Gramas e cor (1 vermelha, 2 verde, 3 azul). Vale com a planta pronta ou, mais cedo, com os tricomas
        transparentes (rende EARLY_GRAMS).

        A luz da floração define a melhor cor possível; saúde baixa, colher cedo, passar do ponto ou colher na mão
        derrubam 1 cor (no máximo 1, e nunca abaixo da vermelha)."""
        early = self.early_ok
        if not (self.harvestable or early):
            raise ValueError("planta não está pronta")
        veg_bonus = 1 + min(self.extra_veg_hours / VEG_BONUS_HOURS, 7) * 0.03
        grams = self.gen["rend_base"] * self.avg_health() * max(self.light_factor(), 0.2) * veg_bonus
        if self.stage == "passou":
            grams *= AMBAR_GRAMS
        if early:
            grams *= EARLY_GRAMS
        tier = LIGHT_TIER_CAP[self.main_light()]
        if by_hand or early or self.stage == "passou" or self.avg_health() < CARE_HEALTH_MIN:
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
            "luz": self.light_factor(), "encharcada": False,
            "com_sede": self.water < LOW, "com_fome": self.nutrients < LOW and self.stage in NUTRIENT_STAGES,
        }
