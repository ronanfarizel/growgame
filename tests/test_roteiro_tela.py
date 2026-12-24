"""O roteiro dos dias 0 a 3 jogado pela tela (headless): cartões, porta, diálogos, PC com "digitando...",
janela, vídeo, cama, inspeções e embalar. Desenha todo quadro: pega erro de interface que a API não pega.
As ações do jogador (comprar, usar ferramenta) vão pela API, como o jogador faria com a tela aberta."""
import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from game import contatos, guia, roteiro  # noqa: E402
from game.config import BED_TILES, SMOKE_SECONDS  # noqa: E402
from game.economy import buy  # noqa: E402

pytestmark = pytest.mark.comeco_real
E = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
DT = 1 / 20


class Jogo:
    def __init__(self):
        from main import Game
        self.g = Game(headless=True)
        self.gs = self.g.scenes[0]
        self.w = self.gs.world
        self.f = 0
        self.vistos = set()

    def quadro(self, eventos=()):
        self.g.step(list(eventos), DT)
        self.g.draw()
        self.f += 1
        self.vistos.add(type(self.g.scenes[-1]).__name__)

    def ate(self, cond, segundos=600, apertar=True):
        """Roda quadros; com algo por cima do quarto (cartão, diálogo, janela), aperta E de tempo em tempo."""
        for i in range(int(segundos / DT)):
            if cond():
                return
            top = self.g.scenes[-1]
            ev = [E] if apertar and top is not self.gs and i % 6 == 5 else []
            self.quadro(ev)
        raise AssertionError(f"travou: etapa {roteiro.etapa(self.w)}, {self.w.clock.text()}, "
                             f"tela {type(self.g.scenes[-1]).__name__}")

    def quarto(self):
        self.ate(lambda: self.g.scenes[-1] is self.gs and not self.gs.busy() and self.gs.door is None)

    def pc(self, app="papo", detail=None):
        from game.pc import PCScene, BOOT_SECONDS
        s = PCScene(self.g, self.gs)
        s.t, s.app, s.detail = BOOT_SECONDS, app, detail
        self.g.push(s)
        self.quadro()
        return s

    def manda(self, s, cid, key=None):
        s.detail = cid
        opts = contatos.options(self.w, cid)
        assert opts, f"nada pra mandar pro {cid} ({roteiro.etapa(self.w)})"
        contatos.send(self.w, cid, key or opts[0]["key"])
        self.ate(lambda: not contatos.typing(self.w, cid), 30, apertar=False)

    def fecha_pc(self):
        self.g.pop()
        self.quadro()

    def usa(self, alvo, tool=None):
        self.quarto()                                  # espera o gesto anterior acabar
        if tool:
            self.gs.tool = tool
        self.gs.selected = lambda: alvo
        self.gs.act()
        del self.gs.selected
        self.quadro()

    def cresce(self):
        assert any(p.plant for p in self.w.pots), "nada plantado: a ação no vaso não pegou"
        while roteiro.etapa(self.w) not in ("tesoura1", "dormir2"):          # até a noite: só o sono termina
            for p in self.w.pots:
                if p.plant and p.plant.thirsty:
                    from game import quarto
                    quarto.encher(self.w)
                    assert self.w.use_tool("regador", p) == "Regou."
            roteiro.skip_minutes(self.w, 20)
            self.quadro()
            self.ate(lambda: self.g.scenes[-1] is self.gs or False, 60)


def test_dias_0_a_3_pela_tela():
    j = Jogo()
    w = j.w
    # ---- dia 0
    j.ate(lambda: roteiro.etapa(w) == "pc_vitin")                 # cartões + a entrada no quarto
    assert "HistoriaScene" in j.vistos and "DialogScene" not in j.vistos and j.gs.chegada is None
    j.quarto()
    s = j.pc("papo", "vitin")
    j.manda(s, "vitin")
    j.manda(s, "antonio")
    j.manda(s, "antonio", "quero")
    j.manda(s, "antonio", "local")
    j.fecha_pc()
    j.ate(lambda: roteiro.has(w, "marta0"))                       # bate na porta, mas é a Dona Marta
    j.ate(lambda: roteiro.etapa(w) == "fumar")                    # "1 hora depois..." + Antonio na porta
    assert w.inv.prensado == 3 and w.inv.money == 0
    j.quarto()
    j.gs.tool = "prensado"
    j.gs.player.x, j.gs.player.y = 4.5, 4.5
    j.gs.act()
    j.ate(lambda: roteiro.etapa(w) == "videos", SMOKE_SECONDS + 30)   # anda até a janela, fumaça, "Ufa..."
    assert "WindowScene" in j.vistos
    j.quarto()
    s = j.pc("videos")
    assert "distrair" in guia.atual(w).texto and [i["id"] for i in s.items()] == ["gato", "piscina", "chuva"]
    j.quadro([E])                                                 # escolhe uma bobagem
    assert s.video == "gato"
    j.ate(lambda: s.video is None, 20, apertar=False)
    assert s.items()[0]["id"] == "cultivo" and s.puffs            # o site recomenda; e ele segue fumando
    j.quadro([E])
    j.ate(lambda: j.g.scenes[-1] is not s, 30, apertar=False)      # "Uau. Peraí..."
    assert not roteiro.has(w, "videos")                           # a Loja só é pedida depois da ideia
    j.ate(lambda: roteiro.has(w, "ideia"), 60)
    assert roteiro.etapa(w) == "cartao0" and j.g.scenes[-1] is s
    s.app = "loja"
    buy(w, "vaso")
    buy(w, "terra")
    buy(w, "regador")
    j.quadro()
    j.fecha_pc()
    j.ate(lambda: roteiro.etapa(w) == "dormir0")
    j.quarto()
    j.usa(BED_TILES[0])
    j.ate(lambda: w.clock.day == 1 and j.g.scenes[-1] is j.gs)
    # ---- dia 1
    j.ate(lambda: roteiro.has(w, "antonio_d1"), 300)
    j.quarto()
    s = j.pc("papo", "atravessador")
    j.manda(s, "atravessador")
    j.fecha_pc()
    j.ate(lambda: roteiro.etapa(w) == "plantar1")
    assert w.inv.vasos == 1
    j.usa(w.lugares_do_vaso()[0], "vaso")                 # escolhe onde bate sol
    pot = w.pots[0]
    j.usa((pot.col, pot.row), "terra")
    j.usa((pot.col, pot.row), "semente:prensado")
    j.cresce()
    j.ate(lambda: roteiro.etapa(w) == "tesoura1")
    buy(w, "tesoura")
    j.ate(lambda: roteiro.etapa(w) == "dormir1")
    j.quarto()
    j.usa(BED_TILES[0])
    j.ate(lambda: w.clock.day == 2 and j.g.scenes[-1] is j.gs)
    # ---- dia 2
    j.ate(lambda: roteiro.has(w, "antonio_d2"), 300)
    j.quarto()
    j.usa((pot.col, pot.row), "mao")                              # a 1ª vez abre a lupa: "Âmbar. Esse é o ponto."
    assert roteiro.has(w, "ponto1") and w.inv.harvest_grams() == 0
    j.usa((pot.col, pot.row), "mao")                              # a 2ª abre a planta de perto: um E por bud
    assert type(j.g.scenes[-1]).__name__ == "PodaScene" and w.inv.harvest_grams() == 0
    e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, mod=0, unicode="")
    for k in range(12 * 14):
        j.g.step([e] if k % 12 == 11 else [], 1 / 30)
        if w.inv.harvest_grams():
            break
    assert w.inv.harvest_grams() == 10 and j.gs.tool == "tesoura"
    j.ate(lambda: w.stats.get("saco") == "cheio", 20)             # ele ensaca sozinho no saco do tijolinho
    s = j.pc("papo", "atravessador")
    j.manda(s, "atravessador")
    j.fecha_pc()
    j.ate(lambda: w.inv.money == 100, 300)                         # o atravessador bate e compra
    j.quarto()
    for item in ("terra", "semente:rapida", "ziplock"):
        buy(w, item)
    j.ate(lambda: roteiro.etapa(w) == "inspecionar")
    j.quarto()
    j.gs.player.x, j.gs.player.y = 4.5, 1.4
    j.quadro([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q)])     # cama desarrumada: Q olha
    assert roteiro.has(w, "insp_cama")
    j.quarto()
    for alvo in ("janela", "prensado"):
        falas = roteiro.inspecionar(w, alvo)
        j.gs.pensar(falas)
        j.quarto()
    j.ate(lambda: w.inv.seeds.get("rapida", 0) > 0, 600)
    j.quarto()
    j.usa((pot.col, pot.row), "terra")
    j.usa((pot.col, pot.row), "semente:rapida")
    j.cresce()
    j.ate(lambda: roteiro.etapa(w) == "dormir2")
    j.quarto()
    j.usa(BED_TILES[0])
    # ---- dia 3: demissão, e a planta que amanheceu pronta
    j.ate(lambda: roteiro.etapa(w) == "colher3", 300)
    assert w.clock.day == 3 and w.clock.hour >= 13
    j.quarto()
    j.usa((pot.col, pot.row), "mao")
    j.ate(lambda: roteiro.etapa(w) == "embalar2")
    j.quarto()
    from game.embalar import EmbalarScene
    j.g.push(EmbalarScene(j.g, j.gs))
    for _ in range(10):
        j.quadro([E])
        j.quadro()
    j.g.pop()
    from game.config import RESCISAO
    assert w.inv.packed_grams() == 10 and w.inv.money == 5 + RESCISAO
    j.ate(lambda: roteiro.etapa(w) == "vaso2", 300)
    j.g.screenshot("roteiro_dia3.png")


def test_dormiu_no_domingo_cai_direto_na_cena():
    """Da cama para o despertador das 4h50, sem o quarto (e o relógio das 7h) aparecerem no meio (Ronan, 22/12)."""
    from main import Game
    from game import historia, roteiro
    from game.config import BED_TILES
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.roteiro["etapa"] = "dormir2"
    w.stats["historia"] = True
    w.clock.day, w.clock.minutes = 2, 23 * 60
    gs.chegada = None
    gs.player.x, gs.player.y, gs.pick = 4.5, 1.4, BED_TILES[0]
    gs.act()
    assert isinstance(g.scenes[-1], historia.TransicaoScene)
    for _ in range(600):
        g.step([], 1 / 60)
        if w.clock.day == 3:
            assert g.scenes[-1] is not gs                    # nem um quadro com ele solto no quarto
        if isinstance(g.scenes[-1], historia.HistoriaScene):
            break
    assert isinstance(g.scenes[-1], historia.HistoriaScene) and "4h50" in g.scenes[-1].cards[0][1]


def test_ele_deita_na_cama_e_levanta_de_manha(tmp_path, monkeypatch):
    """Uma noite comum: deitado (nunca em pé e deitado ao mesmo tempo), o dia vira uma vez só e o quarto volta ao normal."""
    from game import historia, roteiro
    from game import save as savefile
    from main import Game
    from game.config import BED_TILES
    salvou = []
    monkeypatch.setattr(savefile, "auto", lambda g: salvou.append(g.scenes[0].dormindo) or True)
    for pula in (False, True):
        g = Game(headless=True)
        gs = g.scenes[0]
        w = gs.world
        w.roteiro = roteiro.done_state()
        w.stats["historia"] = True
        w.clock.day, w.clock.minutes = 3, 23 * 60
        gs.chegada = None
        gs.player.x, gs.player.y, gs.pick = 4.2, 1.7, BED_TILES[0]
        gs.act()
        assert isinstance(g.scenes[-1], historia.DormirScene) and w.clock.day == 3
        deitado = quadros = 0
        while g.scenes[-1] is not gs and quadros < 600:
            tecla = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode="")] if pula else []
            g.step(tecla, 1 / 60)
            quadros += 1
            deitado += gs.dormindo is not None
        assert w.clock.day == 4 and gs.dormindo is None and not gs.busy()
        assert quadros < 120 if pula else 200 < quadros < 330 and deitado > 200
        g.step([], 1 / 60)
        assert salvou.pop() is None and not salvou               # salva uma vez, já de pé
