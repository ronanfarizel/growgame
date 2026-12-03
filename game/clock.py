"""Relógio do jogo e fotoperíodo."""
from __future__ import annotations

from dataclasses import dataclass, asdict

from game.config import GAME_MINUTES_PER_SECOND, LIGHTS_ON_HOUR


@dataclass
class Clock:
    day: int = 1
    minutes: float = 8 * 60      # minuto do dia (0–1439)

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

    def text(self) -> str:
        m = int(self.minutes)
        return f"Dia {self.day} · {m // 60:02d}:{m % 60:02d}"

    def to_dict(self) -> dict:
        return asdict(self)


def light_on(hour: int, photoperiod: int) -> bool:
    """A lâmpada liga às LIGHTS_ON_HOUR e fica acesa por `photoperiod` horas."""
    return (hour - LIGHTS_ON_HOUR) % 24 < photoperiod
