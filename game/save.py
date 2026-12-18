"""Salvar e carregar o jogo em JSON.

No navegador (versão web, pygbag) o save padrão vai para o localStorage do site:
cada pessoa tem o seu, e ele some se ela limpar os dados do site.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from game.config import SAVES
from game.world import World

DEFAULT = SAVES / "save.json"
WEB = sys.platform == "emscripten"
WEB_KEY = "growgame_save"


def _storage():
    import platform                       # no pygbag, platform.window é o window do JavaScript
    return platform.window.localStorage


def save(world: World, path: Path = DEFAULT) -> Path:
    if WEB and path == DEFAULT:
        _storage().setItem(WEB_KEY, json.dumps(world.to_dict(), ensure_ascii=False))
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(world.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return path


def load(path: Path = DEFAULT) -> World | None:
    if WEB and path == DEFAULT:
        raw = _storage().getItem(WEB_KEY)
        return World.from_dict(json.loads(raw)) if raw else None
    if not path.exists():
        return None
    return World.from_dict(json.loads(path.read_text(encoding="utf-8")))
