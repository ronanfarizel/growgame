from game.config import GAME_MINUTES_PER_SECOND
HORA = 60 / GAME_MINUTES_PER_SECOND          # segundos reais para 1 hora de jogo
import pygame

from game import save
from game.world import World
from main import Game


def test_save_load_identico(tmp_path):
    w = World()
    w.inv.seeds["rapida"] = 1
    w.use_tool("semente:rapida", w.pots[0])
    w.lamp_level = 1
    w.update(HORA, speed=10)
    w.add_pot()
    from game import divida
    divida.open_card(w, "vaso")
    path = save.save(w, tmp_path / "s.json")
    w2 = save.load(path)
    assert w2.to_dict() == w.to_dict()


def test_loop_de_compra_e_venda():
    w = World()
    w.inv.harvest.append({"genetic": "rapida", "grams": 20.0, "stars": 2})
    from game.config import ATRAVESSADOR, SHOP_DELIVERY_HOURS
    from game.economy import buy, receber_entregas, sell, gram_price
    m0 = w.inv.money
    sell(w)                                       # atravessador: metade do preço
    assert abs(w.inv.money - (m0 + 20 * gram_price("rapida", 2) * ATRAVESSADOR)) < 1e-9
    w.clock.minutes = 10 * 60
    assert not w.inv.harvest
    buy(w, "vaso")
    assert len(w.pots) == 1                       # vem pelo correio
    for _ in range(SHOP_DELIVERY_HOURS):
        w.update(HORA)
    assert w.inv.vasos == 0 and w.pending_encounter == "entrega"      # na porta: só depois da conversa
    receber_entregas(w)
    assert len(w.pots) == 1 and w.inv.vasos == 1  # chega na mão: o Ronnie escolhe o lugar
    w.por_vaso(*w.lugares_do_vaso()[0])
    assert len(w.pots) == 2 and w.inv.vasos == 0


def test_save_antigo_vai_para_o_quarto():
    w = World()
    d = w.to_dict()
    d["versao"] = 1
    d["pots"] = [{"col": 4, "row": 4, "plant": None}, {"col": 2, "row": 4, "plant": None}]
    del d["inv"]["prensado"]
    w2 = World.from_dict(d)
    assert [(p.col, p.row) for p in w2.pots] == [(2, 1), (2, 2)]
    assert w2.inv.prensado >= 0


def _partida(tmp_path, monkeypatch):
    from main import Game
    monkeypatch.setattr(save, "DEFAULT", tmp_path / "save.json")
    g = Game(headless=True)
    g.salva_sozinho = True
    g.step([], 1 / 60)
    return g


def test_salva_sozinho_ao_acordar_e_ao_sair(tmp_path, monkeypatch):
    g = _partida(tmp_path, monkeypatch)
    gs = g.scenes[0]
    gs.salvar_ao_acordar = True
    g.step([], 1 / 60)
    assert save.DEFAULT.exists() and not gs.salvar_ao_acordar
    gs.world.inv.money = 321
    assert save.auto(g) and save.load(save.DEFAULT).inv.money == 321


def test_nao_salva_no_menu_inicial_nem_no_meio_de_uma_cena(tmp_path, monkeypatch):
    from game.historia import TransicaoScene
    g = _partida(tmp_path, monkeypatch)
    g.abrir_menu()                                 # menu de abertura: a partida de baixo ainda não é de ninguém
    assert not save.auto(g)
    g.pop()
    g.push(TransicaoScene(g, "...", lambda: None))
    assert not save.auto(g) and not save.DEFAULT.exists()


def test_bot_e_teste_nao_gravam(tmp_path, monkeypatch):
    g = _partida(tmp_path, monkeypatch)
    g.salva_sozinho = False
    assert not save.auto(g) and not save.DEFAULT.exists()


def test_menu_salva_e_avisa_antes_de_apagar(tmp_path, monkeypatch):
    from game.menu import MenuScene
    g = _partida(tmp_path, monkeypatch)
    g.abrir_menu(pausa=True)
    m = g.scenes[-1]
    ids = [o for o, _ in m.opcoes()]
    assert ids == ["continuar", "salvar", "novo", "opcoes", "sair"]
    m.i = ids.index("salvar")
    m.escolher()
    assert save.DEFAULT.exists() and dict(m.opcoes())["salvar"] == "Jogo salvo!"
    g.pop()
    g.abrir_menu()                                 # com partida salva, "novo" pede para confirmar
    m = g.scenes[-1]
    assert isinstance(m, MenuScene)
    m.i = [o for o, _ in m.opcoes()].index("novo")
    m.escolher()
    assert m.certeza == "novo" and g.scenes[-1] is m
    g.draw()


def test_loja_nao_vende_vaso_sem_sobrar_para_a_terra():
    from game.config import POT_PRICE, TERRA_PRICE
    from game.economy import buy, shop_items
    w = World()
    w.pots[0].soil, w.inv.terra = "vegetal", 0
    vaso = lambda: next(i for i in shop_items(w) if i["id"] == "vaso")
    w.inv.money = POT_PRICE + TERRA_PRICE - 1
    assert not vaso()["ok"] and str(POT_PRICE + TERRA_PRICE) in vaso()["desc"]
    w.inv.money = 2 * POT_PRICE + TERRA_PRICE
    assert vaso()["ok"]
    buy(w, "vaso")                                 # sobra para outro vaso, mas não para a terra dos dois
    assert not vaso()["ok"]
    buy(w, "terra")
    w.inv.money = POT_PRICE + TERRA_PRICE
    assert vaso()["ok"]


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def test_f9_com_um_vaso_na_mao_nao_quebra(tmp_path, monkeypatch):
    """O vaso que ele carregava é do jogo de antes: carregar outro solta tudo o que estava no meio."""
    monkeypatch.setattr(save, "DEFAULT", tmp_path / "save.json")
    g = Game(headless=True)
    gs = g.scenes[0]
    g.step([], 1 / 60)
    g.step([_tecla(pygame.K_F5)], 1 / 60)
    p = gs.world.pots[0]
    gs.player.x, gs.player.y = p.col + 0.5, p.row + 1.5
    g.step([_tecla(pygame.K_r)], 1 / 60)
    assert gs.movendo is p
    g.step([_tecla(pygame.K_F9)], 1 / 60)
    assert gs.movendo is None and gs.world.pots[0] is not p


def test_f5_nao_perde_quem_bate_na_porta(tmp_path, monkeypatch):
    monkeypatch.setattr(save, "DEFAULT", tmp_path / "save.json")
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.pending_encounter = "sindico"
    for _ in range(5):
        g.step([], 1 / 60)
    assert gs.door is not None
    g.step([_tecla(pygame.K_F5)], 1 / 60)
    assert not save.DEFAULT.exists() and "não dá" in gs.banner
