"""O que saiu de docs/DIRECAO.md (21/12): previsão da colheita, "durma pra colher" e a dica para quem travou."""
import pygame

from game import guia, roteiro
from game.plant import Plant
from game.world import World


def _mundo_com_planta(gen="rapida"):
    w = World()
    w.roteiro = roteiro.done_state()
    w.pots[0].soil = True
    w.pots[0].plant = Plant(gen)
    w.inv.tesoura = True
    return w


def test_horas_ate_pronta_bate_com_o_crescimento():
    p = Plant("rapida")
    p.water = 1.0
    previsto = p.horas_ate_pronta()
    assert previsto == p.cycle_hours()
    h = 0
    while not p.harvestable:
        p.water, p.nutrients = 1.0, 1.0
        p.tick_hour()
        h += 1
    assert h == previsto and p.horas_ate_pronta() == 0


def test_de_dia_mostra_quando_fica_pronta():
    w = _mundo_com_planta()
    w.clock.day, w.clock.minutes = 3, 10 * 60
    assert " · pronta ~20h" == guia.quando(w)


def test_de_noite_vira_durma_pra_colher():
    w = _mundo_com_planta()
    w.clock.day, w.clock.minutes = 3, 21 * 60
    pl = w.pots[0].plant
    while pl.horas_ate_pronta() > 5:
        pl.water, pl.nutrients = 1.0, 1.0
        pl.tick_hour()
    pl.water = 1.0                                      # mudou de fase com sede: regar vem antes (certo)
    obj = guia.atual(w)
    assert obj.id == "durma_colher" and obj.alvo == "cama" and "madrugada" in obj.texto
    w.clock.minutes = 15 * 60                                  # de tarde não dá pra dormir: só a previsão
    assert guia.atual(w).id != "durma_colher"


def test_jogador_travado_recebe_dica_no_maximo_3_vezes():
    from main import Game
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.chegada = None
    gs.world.roteiro = roteiro.done_state()
    obj = guia.Objetivo("regar", "A planta tá com sede: regador (tecla 2) e E", ("vaso", 0))
    dicas = 0
    for _ in range(int(600 / 0.5)):                     # 10 minutos reais parado no mesmo objetivo
        antes = len(gs.banner_queue)
        gs._travado_step(obj, 0.5)
        dicas += len(gs.banner_queue) > antes
    assert dicas == gs.TRAVADO_MAX == 3
    assert any("Dica: A planta tá com sede" in b[2] for b in gs.banner_queue)
    espera = guia.Objetivo("crescendo", "espere", espera=True)
    gs._travado_step(espera, 0.5)
    for _ in range(400):
        gs._travado_step(espera, 0.5)
    assert gs.travado_pistas.get("crescendo", 0) == 0     # esperar não é estar travado


def test_texto_grande_e_efeitos_nas_opcoes(tmp_path):
    from main import Game
    from game import sons, ui, video
    g = Game(headless=True)
    try:
        g.video.texto_grande, g.video.efeitos = True, False
        g.aplicar_acessibilidade()
        assert ui.TEXTO == 2 and sons.muted
        arq = tmp_path / "opcoes.json"
        g.video.salvar(arq)
        v = video.Video()
        v.carregar(arq)
        assert v.texto_grande and not v.efeitos
        from game.historia import legenda
        hud = pygame.Surface((640, 360), pygame.SRCALPHA)
        r = legenda(hud, "Sexta-feira, 18h. Fim de expediente no atacadão, e o ônibus ainda nem chegou.")
        assert r.h >= 13 * 2 + 10 and r.right <= 640 and r.left >= 0
    finally:
        g.video.texto_grande, g.video.efeitos = False, True
        g.aplicar_acessibilidade()


def test_dinheiro_sobe_contando_e_movimento_reduzido():
    from main import Game
    from game import ui
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.chegada = None
    antes = gs.world.inv.money
    gs.world.inv.money += 100
    gs._dinheiro_step(1 / 60)
    assert antes < gs.dinheiro_mostrado < antes + 100 and gs.dinheiro_pulso > 0
    for _ in range(60):
        gs._dinheiro_step(1 / 60)
    assert gs.dinheiro_mostrado == gs.world.inv.money and gs.dinheiro_pulso == 0
    g.video.movimento_reduzido = True
    g.aplicar_acessibilidade()
    try:
        assert ui.MOVIMENTO is False
        g.draw()
    finally:
        g.video.movimento_reduzido = False
        g.aplicar_acessibilidade()


def test_som_varia_o_tom_sem_repetir():
    from game import sons
    tons = [sons.escolher_tom("zip") for _ in range(20)]
    assert all(a != b for a, b in zip(tons, tons[1:])) and set(tons) <= set(sons.TONS)
    base = sons.build("zip", 8000)
    assert len(sons.tom(base, 1.06)) < len(base) < len(sons.tom(base, 0.94))


def test_planta_mudando_de_fase_brilha_e_avisa():
    from main import Game
    from game.world import Pot
    from game.plant import Plant
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.chegada = None
    pot = Pot(3, 2, soil="vegetal")
    pot.plant = Plant("prensado")
    gs.world.pots.append(pot)
    gs._fases_step(0.0)                       # vê a planta pela 1ª vez: sem festa
    assert not gs.brilhos
    pot.plant.stage = "floracao"
    gs._fases_step(0.0)
    assert len(gs.brilhos) == 1 and any("Floração" in f.text for f in gs.floaters)
    g.draw()
    gs.world.stats["colheitas"] = 1
    gs._fases_step(0.0)
    assert any("Primeira colheita" in b[2] for b in gs.banner_queue)


def test_loja_com_texto_grande_rola_e_cabe():
    from main import Game
    from game import pixfont, roteiro, ui
    from game.pc import BOOT_SECONDS, SHOP_CATS, PCScene, _wrap
    g = Game(headless=True)
    gs = g.scenes[0]
    gs.world.roteiro = roteiro.done_state()
    g.video.texto_grande = True
    g.aplicar_acessibilidade()
    try:
        s = PCScene(g, gs)
        s.t, s.app = BOOT_SECONDS, "loja"
        g.push(s)
        for cat, _ in SHOP_CATS:
            s.cat = cat
            itens = s.items()
            for i in list(range(len(itens))) + list(reversed(range(len(itens)))):
                s.sel = i
                g.draw()
                assert len(s.rows) == len(itens) and s.rows[i].h > 0          # o escolhido está sempre na tela
                assert sum(r.h > 0 for r in s.rows) <= s.LOJA_VISIVEIS
            for it in itens:
                larg = pixfont.width(it["rotulo"], 2) + pixfont.width(f"$ {it['preco']:.0f}", 2)
                assert larg < 334 - 40, it["rotulo"]
                assert len(_wrap(it["desc"], (338 - 28) // 2)) <= 2, it["desc"]
    finally:
        ui.TEXTO = 1
