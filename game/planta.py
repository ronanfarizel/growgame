"""A planta de cada casa: tamanho, onde fica cada móvel, a porta, a janela e o sol. Python puro.

PREDIO é o apê dos dias 0 a 7 (e o apê novo do fim, que tem a mesma planta). QUARTINHO é o cômodo em cima da borracharia, depois do
despejo: menor e com tudo em outro lugar, porque é outra casa (Ronan, 22/12). O desenho segue as cenas da chama e da HPS.
Quem precisa de um lugar pergunta para world.planta; nada de posição fixa no resto do código.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from game import config as c

Tile = tuple[int, int]


@dataclass(frozen=True)
class Planta:
    cols: int
    rows: int
    vasos: tuple[Tile, ...]              # onde o jogo põe os vasos quando escolhe
    janela_tiles: tuple[Tile, ...]       # onde bate sol: é onde dá para pôr vaso sem lâmpada
    escuro: tuple[Tile, ...]             # marcado como "sem sol" quando o vaso está na mão
    passagem: tuple[Tile, ...] | None    # tiles onde nem com lâmpada cabe vaso; None = só valem os janela_tiles
    cama: tuple[Tile, Tile]              # cabeceira, pés
    mesa: Tile
    cadeira: Tile
    ventilador: Tile | None
    moveis: dict[Tile, str]
    porta: int                           # pedaço da parede da esquerda
    janela: float                        # onde ela começa na parede da direita (ocupa 2 tiles)
    vao: tuple[float, float, float, float]    # o vidro: de c a c, e altura em fração da parede
    sol_desce: int                       # px de altura na parede por tile que o raio anda no piso
    comeco: tuple[float, float]
    espelhada: bool = False              # a cama fica na parede da esquerda e a mesa na da direita: a arte é virada
    bancada: bool = True                 # pia e fogareiro numa peça só
    _onde: dict[str, Tile] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        self._onde.update({nome: tile for tile, nome in self.moveis.items()})

    def lugar(self, nome: str) -> Tile | None:
        """O tile do móvel, ou None se essa casa não tem."""
        return self._onde.get(nome)

    def frente(self, tile: Tile) -> tuple[float, float]:
        """Onde ele encosta para usar um móvel: na frente dele, do lado de dentro do quarto."""
        return (tile[0] + 0.5, 0.95) if tile[1] == 0 and self.espelhada else (0.95, tile[1] + 0.5)


PREDIO = Planta(
    cols=c.ROOM_COLS, rows=c.ROOM_ROWS, vasos=tuple(c.POT_SLOTS), janela_tiles=tuple(c.JANELA_TILES), escuro=tuple(c.ESCURO_TILES),
    passagem=((1, 1), (1, 3)), cama=tuple(c.BED_TILES), mesa=c.DESK_POS, cadeira=c.CHAIR_POS, ventilador=c.FAN_POS,
    moveis={(1, 5): "lixeira", (0, 0): "geladeira", (0, 1): "fogareiro", (0, 2): "pia", (1, 0): "despensa"},
    porta=3, janela=c.WINDOW_PIECE, vao=c.WINDOW_OPENING, sol_desce=c.SUN_DROP, comeco=c.PLAYER_START)

# 5x5. Cabem os 4 vasos no meio, com uma volta livre em torno deles: coluna 1, coluna 4 e fileiras 1 e 4.
QUARTINHO = Planta(
    cols=5, rows=5, vasos=((2, 2), (3, 2), (2, 3), (3, 3)), janela_tiles=((2, 2), (3, 2), (2, 3), (3, 3), (3, 1)), escuro=(),
    passagem=None, cama=((0, 2), (0, 3)), mesa=(4, 0), cadeira=(4, 1), ventilador=None,
    moveis={(0, 0): "despensa", (1, 0): "pia", (3, 0): "pneus", (0, 4): "fogareiro"},
    porta=1, janela=1.5, vao=(1.72, 3.27, 0.30, 0.81), sol_desce=40, comeco=(1.5, 3.5), espelhada=True, bancada=False)


def de(world) -> Planta:
    from game import casa
    return QUARTINHO if casa.lugar(world) == "quartinho" else PREDIO


def arruma_vasos(world) -> None:
    """Vaso que ficou num lugar que esta casa não tem (mudança, ou save de quando o quartinho era igual ao apê) vai para um que tem."""
    pl = de(world)

    def vale(p) -> bool:
        t = (p.col, p.row)
        return t in pl.janela_tiles or pl.passagem is not None and 0 <= t[0] < pl.cols and 0 <= t[1] < pl.rows
    ocupados = {(p.col, p.row) for p in world.pots if vale(p)}
    for p in world.pots:
        if not vale(p):
            livre = next((t for t in pl.vasos + pl.janela_tiles if t not in ocupados), None)
            if livre:
                p.col, p.row = livre
                ocupados.add(livre)
