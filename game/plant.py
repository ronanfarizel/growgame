"""Simulação da planta. Python puro (sem pygame), para dar para testar.

Regras (decisões do Ronan, 18/12/2026):
- A planta passa pelas fases só pelo tempo: não tem timer nem ciclo de luz. A luz só define a cor.
- Ela rende sempre as gramas da genética (GENETICS[...]["gramas"]). Só praga sem cuidado vai tirar grama
  (as pragas ainda não entraram no jogo).
- A terra alimenta a planta até a colheita, qualquer genética: não há nutriente para cuidar (Ronan, 21/12).
- Descuido (sede) só deixa crescer mais devagar. Na demo (até o dia 7) ela não morre.
- Ela só termina dormindo (Ronan, 22/12): acordado, cresce até quase o ponto e segura; a noite de sono fecha a conta.
  Cada genética pede GENETICS[...]["noites"] noites; noite com sede ou no escuro não conta.
- A cor vem da luz que mais iluminou a floração: janela verde, HPS azul, LED roxa. O varal sobe 1 cor depois.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

from game.config import GENETICS, LIGHT_TIER_CAP, LUZ_RAPIDA

STAGES = ["semente", "muda", "vegetativo", "pre_floracao", "floracao", "pronta", "passou", "morta"]
STAGE_NAMES = {
    "semente": "Semente", "muda": "Muda", "vegetativo": "Vegetativo",
    "pre_floracao": "Pré-floração", "floracao": "Floração", "pronta": "Pronta p/ colher",
    "passou": "Passou do ponto", "morta": "Morta",
}

# Dano e recuperação da saúde por hora (a saúde só importa para a morte, depois da demo, e para as pragas)
PACE = 4

# Horas em cada fase (vegetativo e floração dependem da genética). "pronta" aguenta a noite antes de passar do ponto.
FIXED_HOURS = {"semente": 1, "muda": 2, "pre_floracao": 1, "pronta": 18}

# Água: a semente vai para a terra seca e pede a 1ª rega; dali a água baixa um pouco por hora e acaba perto do meio do
# ciclo. São duas regas por planta, curta ou longa (Ronan, 21/12). Dá para completar antes de acabar.
SECA, DA_PARA_REGAR = 0.1, 0.7                       # água de quem acabou de plantar; e abaixo de quanto aceita rega
REGA_DURA = 0.55                                     # quanto do ciclo uma rega aguenta
SLOW_ESCURO = 0.5                                   # sem sol e sem lâmpada
SLOW_THIRSTY = 0.3                                  # com sede cresce mais devagar

# Tricomas (vistos na lupa; decisão do Ronan, 21/12): transparentes no meio da floração, leitosos (bem brancos) na reta
# final, como transição, e âmbar quando ela está pronta. Passada continua âmbar: só o efeito fica mais pesado.
EARLY_FROM = 0.4          # progresso da floração a partir do qual os tricomas ficam transparentes
LEITOSO_FROM = 0.7        # e a partir daqui ficam leitosos: falta pouco

SEGURA_EM = 0.95          # até onde a floração vai com ele acordado

LOW = 0.15        # abaixo disso falta água
SOAKED = 1.0      # acima disso está encharcado / queimando


@dataclass
class Plant:
    genetic: str
    stage: str = "semente"
    hours_in_stage: float = 0.0
    water: float = 1.0
    health: float = 1.0
    health_sum: float = 0.0
    health_n: int = 0
    flower_light: dict = field(default_factory=dict)   # horas na floração por fonte de luz (0 janela, 1 HPS, 2 LED)

    noites: int = 0                                   # noites dormidas que contaram

    praga: str | None = None                          # game/pragas.py
    praga_h: int = 0
    atacada: bool = False                             # a praga ficou sem cuidado: colhe menos e com uma estrela a menos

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

    def cycle_hours(self) -> int:
        """Do plantio até ficar pronta, sem descuido."""
        g = self.gen
        return FIXED_HOURS["semente"] + FIXED_HOURS["muda"] + g["veg_h"] + FIXED_HOURS["pre_floracao"] + g["flor_h"]

    def horas_ate_pronta(self) -> float:
        """Horas de jogo até ficar pronta, sem contar a sede."""
        ordem = ["semente", "muda", "vegetativo", "pre_floracao", "floracao"]
        if self.stage not in ordem:
            return 0.0
        dur = {"vegetativo": self.gen["veg_h"], "floracao": self.gen["flor_h"]}
        i = ordem.index(self.stage)
        left = self.stage_hours() - self.hours_in_stage
        left += sum(dur.get(st, FIXED_HOURS.get(st, 0)) for st in ordem[i + 1:])
        return max(0.0, left)

    def noites_faltam(self) -> int:
        """Quantas noites de sono até ela acordar pronta."""
        return 0 if self.harvestable or not self.alive else max(1, self.gen["noites"] - self.noites)

    def noite(self, source: int = 0) -> bool:
        """O Ronnie dormiu e a noite contou (roteiro.dormir). True se ela amanheceu pronta."""
        if not self.alive or self.harvestable:
            return False
        self.noites += 2 if source in LUZ_RAPIDA else 1           # a Quantum Bar vale por duas noites
        if self.noites < self.gen["noites"]:
            return False
        if self.stage != "floracao" or not self.flower_light:      # plantada tarde: a flor abriu nesta noite
            k = str(source)
            self.flower_light[k] = self.flower_light.get(k, 0) + 1
        self._set("pronta")
        return True

    def water_rate(self) -> float:
        """Água gasta por hora, enquanto ela cresce."""
        return (1.0 - LOW + 0.01) / (self.cycle_hours() * REGA_DURA)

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
        """Como estão os tricomas: None (sem flor ou começo), "transparente", "leitoso" (quase) ou "ambar" (pronta)."""
        if self.stage == "floracao" and self.progress() >= EARLY_FROM:
            return "leitoso" if self.progress() >= LEITOSO_FROM else "transparente"
        return "ambar" if self.harvestable else None

    def progress(self) -> float:
        """0–1 dentro da fase atual (para a barra do HUD)."""
        h = self.stage_hours()
        return 1.0 if h <= 0 else min(1.0, self.hours_in_stage / h)

    def tick_hour(self, source: int = 0, can_die: bool = False, escuro: bool = False,
                  segura: bool = False) -> None:
        """Avança uma hora de jogo. segura: não passa de quase pronta (só o sono termina: noite())."""
        self._hora(source, can_die, escuro, segura)

    def _hora(self, source: int, can_die: bool, escuro: bool, segura: bool) -> None:
        """Uma hora. source = a luz de agora (0 janela, 1 HPS, 2 LED). can_die: depois da demo."""
        if not self.alive:
            return

        # Saúde: cai com sede, volta quando está tudo bem
        dmg = 0.012 * PACE if self.thirsty else 0.0
        if dmg:
            self.health = max(0.0 if can_die else 0.05, self.health - dmg)
        else:
            self.health = min(1.0, self.health + 0.004 * PACE)
        if can_die and self.health <= 0:
            self.stage = "morta"
            return
        self.health_sum += self.health
        self.health_n += 1
        if self.stage in ("pre_floracao", "floracao", "pronta"):
            k = str(source)                         # str: o save em JSON guarda as chaves como texto
            self.flower_light[k] = self.flower_light.get(k, 0) + 1

        # Crescimento: só pelo tempo; a sede deixa mais devagar
        rate = SLOW_THIRSTY if self.thirsty else SLOW_ESCURO if escuro else LUZ_RAPIDA.get(source, 1.0)
        if self.stage in ("pronta", "passou"):
            rate = 1.0                              # o ponto de colheita não acelera
        fim = self.gen["flor_h"] * SEGURA_EM
        if segura and self.stage == "floracao" and self.hours_in_stage + rate > fim:
            self.hours_in_stage = max(self.hours_in_stage, fim)      # quase: espera ele dormir, sem gastar água
            return
        self.hours_in_stage += rate
        if not self.harvestable:                    # bebe depois de crescer: a sede só atrasa a hora seguinte
            self.water = max(0.0, self.water - self.water_rate() * max(1.0, rate))
        self._advance()

    def _advance(self) -> None:
        nxt = {"semente": "muda", "muda": "vegetativo", "vegetativo": "pre_floracao", "pre_floracao": "floracao",
               "floracao": "pronta", "pronta": "passou"}
        while self.stage in nxt and self.hours_in_stage >= self.stage_hours():
            left = self.hours_in_stage - self.stage_hours()
            self._set(nxt[self.stage])
            self.hours_in_stage = left

    def _set(self, stage: str) -> None:
        self.stage = stage
        self.hours_in_stage = 0.0

    # ---------- ações ----------
    def give_water(self) -> bool:
        """Enche a água. Terra ainda molhada não aceita. Devolve se regou."""
        if self.water >= DA_PARA_REGAR:
            return False
        self.water = 1.0
        return True

    def avg_health(self) -> float:
        return self.health_sum / self.health_n if self.health_n else self.health

    def main_light(self) -> int:
        """Fonte de luz que mais iluminou a floração (empate: a mais fraca)."""
        if not self.flower_light:
            return 0
        best = max(sorted(self.flower_light, key=int), key=lambda k: self.flower_light[k])  # max fica com o 1º empatado
        return int(best)

    def harvest(self) -> tuple[float, int]:
        """Gramas (sempre as da genética) e cor (pela luz da floração). Só com a planta pronta ou passada."""
        if not self.harvestable:
            raise ValueError("planta não está pronta")
        gramas, cor = float(self.gen["gramas"]), LIGHT_TIER_CAP[self.main_light()]
        if self.atacada:
            from game.pragas import PERDE
            return float(round(gramas * (1 - PERDE))), max(1, cor - 1)
        return gramas, cor

    # ---------- sprite e estado ----------
    def sprite_phase(self) -> str:
        return {"pre_floracao": "vegetativo", "passou": "pronta"}.get(self.stage, self.stage)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Plant":
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in d.items() if k in known})   # save antigo: ignora light_sum, extra_veg...

    def inspect_state(self) -> dict:
        """Estado legível para o HUD e para a tela de inspeção."""
        return {
            "genetica": self.gen["nome"], "fase": STAGE_NAMES[self.stage], "progresso": self.progress(),
            "agua": self.water, "saude": self.health,
            "luz": 1.0, "encharcada": False,
            "com_sede": self.thirsty,
        }
