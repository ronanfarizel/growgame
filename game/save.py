"""Salvar e carregar o jogo em JSON."""
from __future__ import annotations

import json
from pathlib import Path

from game.config import SAVES
from game.world import World

DEFAULT = SAVES / "save.json"


def save(world: World, path: Path = DEFAULT) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(world.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return path


def load(path: Path = DEFAULT) -> World | None:
    if not path.exists():
        return None
    return World.from_dict(json.loads(path.read_text(encoding="utf-8")))
