"""Polida de 22/12: textos que se atropelavam, letra sem acento e quem fica zerado no prédio."""
import pygame

from game import contatos, despejo, encounters, guia, pixfont, ui
from main import Game


def test_i_com_acento_tem_acento():
    assert pixfont.GLYPHS["í"] != pixfont.GLYPHS["ı"]
    topo = pixfont.GLYPHS["í"][:pixfont.TOP + 1]
    assert sum(r.count("#") for r in topo) == 2                       # o acento
    assert pixfont.GLYPHS["í"][pixfont.TOP + 1] == ".."               # solto da haste


def test_aviso_comprido_nao_cobre_o_objetivo():
    ui.GUIA_RECT.update(444, 52, 190, 80)
    msg = "O Antonio saiu com 2 pedidos numa viagem só (25 g): Playboy da 7 e Foguinho."
    r = ui.banner_rect(msg)
    assert not r.colliderect(ui.GUIA_RECT) and r.left >= 0
    assert " ".join(ui.linhas_do_aviso(msg)) == msg and len(ui.linhas_do_aviso(msg)) == 2
    assert r.top + 5 + 12 + 11 <= 74                                  # e acaba antes da lista de ações


def test_texto_que_sobe_respeita_o_objetivo(monkeypatch):
    ui.GUIA_RECT.update(444, 52, 190, 80)
    ui.OCUPADO.clear()
    onde = []
    real = ui.text
    monkeypatch.setattr(ui, "text", lambda *a, **k: onde.append(real(*a, **k)) or onde[-1])
    f = ui.Floater("Alguém varrendo a calçada.", ui.CREAM, 0, 0)
    ui.draw_floaters(pygame.Surface((640, 360), pygame.SRCALPHA), [f], lambda gx, gy: (470, 170))
    assert onde and not onde[0].colliderect(ui.GUIA_RECT)


def test_ajuda_cabe_na_folha_e_fecha_com_esc():
    assert all(pixfont.width(ln) <= 352 for ln in ui.HELP_FIM)
    gs = Game(headless=True).scenes[0]
    gs.show_help = True
    gs.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0))
    assert not gs.show_help and gs.game.scenes[-1] is gs


def test_o_mesmo_texto_nao_empilha():
    gs = Game(headless=True).scenes[0]
    gs.floaters.clear()
    for c in range(3):
        gs.float_at("Vegetativo: agora ela estica", c, 1)
    assert len(gs.floaters) == 1


def _zerado(w):
    w.inv.money, w.inv.terra, w.inv.super_solo, w.inv.prensado, w.inv.prensado_lacrado = 0, 0, 0, 0, 0
    w.inv.seeds.clear()
    w.inv.harvest.clear()
    w.market.deliveries.clear()
    w.market.orders.clear()
    for p in w.pots:
        p.plant, p.soil = None, None


def test_zerado_no_predio_o_antonio_salva():
    w = Game(headless=True).scenes[0].world
    _zerado(w)
    assert not despejo.feito(w) and guia.atual(w).id == "moral"
    ops = contatos.options(w, "antonio")
    contatos.send(w, "antonio", next(o["key"] for o in ops if o["key"] == "moral"))
    contatos.flush(w)
    assert guia.atual(w).id == "moral_espera"
    assert despejo.tick(w, w.abs_hour + 1) and w.pending_encounter == "moral"
    enc = encounters.build(w, "moral")
    w.pending_encounter = None
    enc.steps[-1]["choices"][0]["do"](w)
    assert w.inv.packed_grams() == 5 and not despejo.zerado(w) and not despejo.feito(w)


def test_com_entrega_na_rua_o_guia_fala_do_antonio():
    w = Game(headless=True).scenes[0].world
    _zerado(w)

    class Pedido:
        status, eta, created = "a_caminho", w.abs_hour + 1, w.abs_hour
    w.market.orders.append(Pedido())
    assert guia._esperar(w).id == "corrida"
    w.market.orders.clear()
    w.atrav["chega"] = w.abs_hour + 1
    assert guia._esperar(w).id == "atrav_vem"


def test_dinheiro_nao_se_separa_do_cifrao():
    for larg in range(60, 200, 7):
        assert not any(ln.endswith("$") for ln in ui.wrap_px("Próxima meta: Segundo vaso · $ 105 de 105", larg))


def test_cartao_de_missao_com_o_guia_escondido():
    """Sem o objetivo na tela (G), o cartão empurrava avisos e lista de ações para fora, pela esquerda."""
    hud = pygame.Surface((640, 360), pygame.SRCALPHA)
    ui.GUIA_RECT.update(0, 0, 0, 0)
    ui.draw_missao(hud, "Primeira grana", "Chame o Atravessador", "No DarkChat, chame o Atravessador.", 1.0, 0.9)
    assert ui.GUIA_RECT.left > 320
    assert len(ui.linhas_do_aviso("Missão nova: óleo pra Dona Marta.")) == 1
    ui.OCUPADO.clear()
    ui.draw_opcoes(hud, ["Abrir a mochila", "Colher", "Dormir"], 0, 600, 200)
    assert hud.get_rect().contains(ui.OCUPADO[-1])
    ui.OCUPADO.clear()
    ui.GUIA_RECT.update(0, 0, 0, 0)


def test_cartao_de_missao_nao_cobre_o_aviso_de_conversas():
    """Com o guia escondido (G), o cartão "Missão nova" entrava por cima de "2 conversas no DarkChat"."""
    from game import contatos
    from main import Game
    g = Game(headless=True)
    w = g.scenes[0].world
    hud = pygame.Surface((640, 360), pygame.SRCALPHA)
    for conversas in (0, 2):
        contatos.total_unread, velho = (lambda _w, n=conversas: n), contatos.total_unread
        try:
            ui.draw_top(hud, w, 0.0)
        finally:
            contatos.total_unread = velho
        assert ui.FIM_DO_GUIA == ui.FIM_DOS_AVISOS == (60 if conversas else 42)
        ui.GUIA_RECT.update(0, 0, 0, 0)
        ui.draw_missao(hud, "Primeira grana", "Chame o Atravessador", "", 1.0, 0.9)
        assert ui.GUIA_RECT.y == (64 if conversas else 46)


def test_com_o_guia_escondido_o_texto_desvia_das_conversas_e_do_papel_da_planta():
    """Sem o objetivo na tela, "Ainda é cedo pra dormir" passava por cima da linha do DarkChat e sumia atrás do papel."""
    from game.plant import Plant
    w, tela = Game(headless=True).scenes[0].world, pygame.Surface((640, 360), pygame.SRCALPHA)
    w.market.orders.append(type("O", (), {"status": "novo", "unread": True})())
    ui.draw_top(tela, w, 1)
    assert ui.GUIA_RECT.w and ui.GUIA_RECT.top <= 50 <= ui.GUIA_RECT.bottom
    linha = ui.GUIA_RECT.copy()
    ui.draw_plant_tooltip(tela, Plant("prensado"))
    assert ui.GUIA_RECT.contains(linha) and ui.GUIA_RECT.bottom >= 180


def test_texto_velho_nao_volta_depois_de_dormir():
    gs = Game(headless=True).scenes[0]
    gs.update(0.01)
    gs.float_at("Ainda não está pronta.", 1, 1)
    gs.update(0.01)
    assert gs.floaters
    gs.world.clock.minutes += 120
    gs.float_at("Pronta pra colher!", 2, 2)
    gs.update(0.01)
    assert [f.text for f in gs.floaters] == ["Pronta pra colher!"]
