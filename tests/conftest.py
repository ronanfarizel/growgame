"""Os testes antigos foram escritos com 1 vaso já no quarto. O jogo agora começa sem vaso (compra na Loja);
para não repetir a compra em todo teste, eles ganham o vaso de partida. Os testes do começo real usam
@pytest.mark.comeco_real e veem o quarto vazio."""
import os

# antes de qualquer pygame: teste não abre janela nem toca som na caixa de quem está no PC
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pytest  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line("markers", "comeco_real: começa como o jogo de verdade (sem vaso)")


@pytest.fixture(autouse=True)
def _vaso_de_partida(request, monkeypatch):
    if request.node.get_closest_marker("comeco_real") is None:
        monkeypatch.setattr("game.world.START_POTS", 1)


@pytest.fixture(autouse=True)
def _terra_de_partida(request, monkeypatch):
    """Junto com o vaso de partida, o saco de terra que vinha com ele."""
    if request.node.get_closest_marker("comeco_real") is not None:
        return
    from game import world as world_mod
    original = world_mod.World.__init__

    def init(self, *a, **k):
        original(self, *a, **k)
        self.inv.terra = 1
        self.inv.regador, self.inv.agua = True, 999      # encher na pia tem teste próprio
        self.inv.tesoura = True               # os testes antigos colhem; só se colhe com a tesoura
        from game import roteiro
        self.roteiro = roteiro.done_state()   # sem o roteiro dos dias 0-3 (tem testes próprios)
        self.para_as_5 = False                # o relógio corre direto (a parada das 5h tem teste próprio)

    monkeypatch.setattr(world_mod.World, "__init__", init)
