"""Salvar e carregar o jogo em JSON.

Uma partida só, em saves/save.json. O jogo salva sozinho quando o Ronnie acorda e quando se sai (auto); F5 e
"Salvar jogo" no menu salvam na hora."""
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


def da_para_salvar(game) -> bool:
    """Só no quarto, no PC ou na pausa: no meio de uma cena ou conversa o save perderia o que está acontecendo."""
    from game import demo
    from game.menu import MenuScene
    from game.pc import PCScene
    gs = game.scenes[0]
    if gs.t <= 0 or demo.over(gs.world):
        return False
    if gs.door is not None or gs.chegada is not None or gs.walk_to is not None or gs.smoke_t >= 0:
        return False
    return all(isinstance(s, PCScene) or (isinstance(s, MenuScene) and s.pausa) for s in game.scenes[1:])


def auto(game) -> bool:
    """Salva sem o jogador pedir. Só na partida de verdade (game.salva_sozinho): teste e bot não tocam em saves/."""
    if not game.salva_sozinho or not da_para_salvar(game):
        return False
    gs = game.scenes[0]
    gs.sync_world()
    try:
        save(gs.world, DEFAULT)
    except OSError as e:
        print(f"Não deu para salvar: {e}")
        gs.avisar("Não deu para salvar o jogo")
        return False
    return True


def load(path: Path = DEFAULT) -> World | None:
    if not path.exists():
        return None
    return World.from_dict(json.loads(path.read_text(encoding="utf-8")))
