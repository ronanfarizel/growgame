"""Relógio do jogo e fotoperíodo."""
from __future__ import annotations

from dataclasses import dataclass, asdict

from game.config import GAME_MINUTES_PER_SECOND, LIGHTS_ON_HOUR, START_DAY, START_HOUR, WEEKDAYS, FIM_DO_DIA


@dataclass
class Clock:
    day: int = START_DAY
    minutes: float = START_HOUR * 60      # minuto do dia (0–1439)

    @property
    def hour(self) -> int:
        return int(self.minutes // 60)

    def advance(self, real_seconds: float, speed: int = 1) -> int:
        """Avança o tempo. Devolve quantas viradas de hora aconteceram."""
        before = (self.day * 1440 + self.minutes) // 60
        self.minutes += real_seconds * GAME_MINUTES_PER_SECOND * speed
        while self.minutes >= 1440:
            self.minutes -= 1440
            self.day += 1
        after = (self.day * 1440 + self.minutes) // 60
        return int(after - before)

    @property
    def dia(self) -> int:
        """O dia do jogador: a madrugada (até as 5h) ainda é o dia anterior. Ele só vira dormindo
        (acordado, o relógio para às 5h)."""
        return self.day - (1 if self.minutes <= FIM_DO_DIA * 60 and self.day > 0 else 0)

    @property
    def weekday(self) -> str:
        return WEEKDAYS[self.dia % len(WEEKDAYS)]

    def text(self) -> str:
        m = int(self.minutes)
        return f"Dia {self.dia} · {self.weekday} {m // 60:02d}:{m % 60:02d}"

    def to_dict(self) -> dict:
        return asdict(self)


def light_on(hour: int, photoperiod: int) -> bool:
    """A lâmpada liga às LIGHTS_ON_HOUR e fica acesa por `photoperiod` horas."""
    return (hour - LIGHTS_ON_HOUR) % 24 < photoperiod
