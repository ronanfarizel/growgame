"""As cenas animadas dos momentos-chave: entram uma vez, na hora certa, e o jogo segue sem elas."""
import pygame
import pytest

from game import cenas_vivas as v, chama, roteiro, sons
from game.world import World
from main import Game


@pytest.fixture
def arte(monkeypatch):
    """Poses lisas: o teste não depende da arte."""
    def falsa(_arquivo):
        s = pygame.Surface((v.W, v.H))
        s.fill((90, 70, 60))
        return s
    monkeypatch.setattr(v, "pose_de", falsa)
    monkeypatch.setattr(chama, "pose_de", falsa)
    chama._preto_e_branco_de.cache_clear()
    yield
    chama._preto_e_branco_de.cache_clear()


def _roda(g, nome):
    for _ in range(200):
        g.step([], 1 / 30)
        if isinstance(g.scenes[-1], v.CenaViva):
            break
    assert isinstance(g.scenes[-1], v.CenaViva) and g.scenes[-1].cena == nome


@pytest.mark.parametrize("cena", list(v.CENAS))
def test_todo_instante_desenha_e_os_sons_existem(cena, arte):
    Game(headless=True)
    tela = pygame.Surface((v.W, v.H))
    for i, (_n, dur, fala, toques) in enumerate(v.CENAS[cena]):
        for k in (0.0, 0.3, 0.7, 0.999):
            v.quadro(tela, cena, i, dur * k)
        assert all(0 <= q < dur and (s in sons.SONS or s in sons.EFEITOS) for q, s in toques)
        assert "º" not in fala and "ª" not in fala


def test_cada_momento_pede_a_cena_uma_vez():
    w = World()
    w.instala_lampada(1)
    w.instala_lampada(1)
    assert w.stats["vivas"] == ["luzape"]
    w.stats["despejo"], w.pots[0].lamp = {"moral": "ok"}, 0           # na casa nova é outra cena
    w.instala_lampada(1)
    assert w.stats["vivas"] == ["luzape", "luz"]
    w = World()
    w.divida.update(paga=False, fechou=0, valor=50.0)
    w.inv.money = 80
    from game import divida
    divida.pay(w)
    assert "cartao" in w.stats["vivas"]
    assert World.from_dict(w.to_dict()).stats["vivas"] == w.stats["vivas"]


def test_a_cena_toca_volta_pro_quarto_e_nao_repete(arte):
    g = Game(headless=True)
    w = g.scenes[0].world
    w.pede_cena("luz")
    _roda(g, "luz")
    g.draw()
    for _ in range(int(sum(d for _n, d, _f, _s in v.CENAS["luz"]) * 30) + 30):
        g.step([], 1 / 30)
    assert not isinstance(g.scenes[-1], v.CenaViva)
    w.pede_cena("luz")
    assert not w.stats["vivas"]


def test_sem_arte_o_jogo_segue(monkeypatch):
    monkeypatch.setattr(v, "pose_de", lambda _a: None)
    w = World()
    w.pede_cena("luz")
    assert v.proxima(w) is None and not w.stats["vivas"]


@pytest.mark.parametrize("pula", (False, True))
def test_demissao_passa_pela_saida_e_volta_pra_casa(arte, pula):
    from game.historia import HistoriaScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro["cenas"] = ["demissao"]
    w.clock.day, w.clock.minutes = 3, 7 * 60
    tecla = lambda k: [pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0)]
    g.step([], 1 / 30)
    assert isinstance(g.scenes[-1], HistoriaScene)
    if pula:
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
    else:
        for _ in range(60):
            if isinstance(g.scenes[-1], v.CenaViva):
                break
            g.step(tecla(pygame.K_e), 0.1)
        assert g.scenes[-1].cena == "saida"
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
        assert isinstance(g.scenes[-1], HistoriaScene) and "Voltei pra casa" in g.scenes[-1].falas[0]
        g.step(tecla(pygame.K_ESCAPE), 1 / 30)
    assert roteiro.has(w, "demissao") and "demissao" not in w.roteiro["cenas"]


def test_o_primeiro_oleo_e_a_cena_do_quimico_e_o_segundo_nao(arte):
    from game.historia import TransicaoScene
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.stats["oleo"] = {"pediu": True, "vendidos": 0, "dia": -99}
    for vez in (1, 2):
        w.inv.frasco, w.inv.oleo = 1, 0
        w.inv.harvest = [{"genetic": "rapida", "grams": 5.0, "stars": 2}]
        c, r = w.planta.cadeira
        gs.player.x, gs.player.y = c + 0.5, r + 0.5
        gs.pick, gs.mouse_tile = "oleo", None
        gs.act()
        assert isinstance(g.scenes[-1], v.CenaViva if vez == 1 else TransicaoScene)
        for _ in range(900):
            if g.scenes[-1] is gs:
                break
            g.step([], 1 / 30)
        assert g.scenes[-1] is gs and w.inv.oleo == 1 and w.inv.frasco == 0



def _pago(w, troca=False, buyer="Bia"):
    """Um pedido do DarkChat que chega ao cliente nesta hora."""
    from game import orders
    now = w.abs_hour
    o = orders.Order(id=w.market.next_id, buyer=buyer, grams=5, min_stars=1, genetic=None, price_g=10, created=now - 3,
                     answer_by=now + 9, deliver_by=now + 9, status="a_caminho", eta=now, troca=troca)
    w.market.next_id += 1
    w.market.orders.append(o)
    return orders.tick(w, now)


def test_a_primeira_venda_tem_cena_uma_vez(arte):
    g = Game(headless=True)
    w = g.scenes[0].world
    antes = w.inv.money
    _pago(w, troca=True)                                     # flor trocada por outra: ainda não conta
    assert not w.stats.get("vivas")
    _pago(w)
    assert w.stats["vivas"] == ["venda"] and w.inv.money > antes      # o dinheiro já entrou
    _roda(g, "venda")
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0)], 1 / 30)
    _pago(w)
    assert w.stats["vivas"] == [] and w.stats["clientes"] == 2


def test_duas_cenas_nao_vem_na_mesma_hora(arte):
    w = World()
    w.pede_cena("colheita")
    w.pede_cena("venda")
    assert v.proxima(w) == "colheita" and v.proxima(w) is None and w.stats["vivas"] == ["venda"]
    w.clock.minutes += 60
    assert v.proxima(w) == "venda"


def test_save_antigo_nao_ve_cena_atrasada():
    w = World()
    w.clock.day, w.clock.minutes = 6, 10 * 60
    w.stats["oleo"] = {"pediu": True, "vendidos": 1, "dia": 4}
    d = w.to_dict()
    assert "venda" not in World.from_dict(d).stats.get("vivas_vistas", [])        # save novo: fica como está
    del d["stats"]["clientes"]
    velho = World.from_dict(d)
    assert set(velho.stats["vivas_vistas"]) == {"venda", "vassoura"}
    _pago(velho)
    assert not velho.stats.get("vivas")


def test_dona_marta_danca_na_manha_seguinte_ao_oleo(arte):
    from game import oleo, sindico
    g = Game(headless=True)
    gs = g.scenes[0]
    w = gs.world
    w.roteiro = roteiro.done_state()
    w.clock.day, w.clock.minutes = 4, 10 * 60
    w.inv.oleo = 1
    assert not oleo.cena_da_vassoura(w)
    oleo.entregar(w)
    assert not oleo.cena_da_vassoura(w)                       # no mesmo dia não
    w.clock.day, w.clock.minutes = 5, 8 * 60
    assert not oleo.cena_da_vassoura(w)                       # cedo demais
    w.clock.minutes = 13 * 60
    assert not oleo.cena_da_vassoura(w)                       # a manhã passou: fica para amanhã
    w.clock.day, w.clock.minutes = 6, 9 * 60 + 30
    sindico.estado(w)["last"] = w.abs_hour - 1
    assert oleo.cena_da_vassoura(w)
    w.pending_encounter = "entrega"
    assert not oleo.cena_da_vassoura(w)                       # visita na porta
    w.pending_encounter = None
    sindico.estado(w).update(last=w.abs_hour, ate=w.abs_hour + 3)
    assert not oleo.cena_da_vassoura(w)                       # o síndico está batendo
    sindico.estado(w)["ate"] = None
    assert not oleo.cena_da_vassoura(w)                       # ele acabou de sair: não emenda uma coisa na outra
    sindico.estado(w)["last"] = w.abs_hour - sindico.intervalo(w) + 1
    assert not oleo.cena_da_vassoura(w)                       # ele bate na próxima hora
    sindico.estado(w)["last"] = w.abs_hour - 1
    w.market.deliveries.append({"item": "terra", "arrive": w.abs_hour + 1})
    assert not oleo.cena_da_vassoura(w)                       # o Antonio chega na próxima hora
    w.market.deliveries.clear()
    dinheiro, rep = w.inv.money, w.market.rep
    _roda(g, "vassoura")
    g.step([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0)], 1 / 30)
    assert (w.inv.money, w.market.rep) == (dinheiro, rep) and not oleo.cena_da_vassoura(w)


def test_a_camera_fica_parada(arte, monkeypatch):
    """Zoom lento e tremor faziam a imagem inteira tremer (Ronan, 23/12): por batida, um enquadramento, ou um corte seco."""
    Game(headless=True)
    vistos = []
    anota = lambda tela, img, zoom=1.0, foco=(0.5, 0.5): vistos.append((zoom, foco))
    monkeypatch.setattr(v, "camera", anota)
    monkeypatch.setattr(chama, "camera", anota)
    tela = pygame.Surface((v.W, v.H))
    cenas = [(b[1], lambda t, c=c, i=i: v.quadro(tela, c, i, t)) for c, bs in v.CENAS.items() for i, b in enumerate(bs)]
    cenas += [(b[1], lambda t, b=b: chama.quadro(tela, b[0], t, b[1])) for b in chama.BATIDAS]
    for dur, desenha in cenas:
        vistos.clear()
        for k in range(24):
            desenha(dur * k / 24)
        assert sum(a != b for a, b in zip(vistos, vistos[1:])) <= 1


def test_os_dois_sons_das_cenas_fortes(monkeypatch):
    """O corte é mudo, o grave cai no quadro em negativo e a explosão no grito; sair da cena cala os dois."""
    cartao = {b[0]: b[3] for b in v.CENAS["cartao"]}
    assert cartao["corte"] == [(0.4, "grave")] and cartao["grita"] == [(0.0, "explosao")]
    semente = {b[0]: b[3] for b in chama.BATIDAS}
    assert semente["impacto"] == [(0.34, "grave")] and (0.0, "explosao") in semente["grito"]
    assert all((sons.PASTA / f"{n}.wav").exists() and 0 < vol <= 1 for n, vol in sons.EFEITOS.items())
    calou = []
    monkeypatch.setattr(sons, "calar_efeitos", lambda some_ms=0: calou.append(some_ms))
    g = Game(headless=True)
    cena = v.CenaViva(g, "cartao", None)
    g.push(cena)
    cena.finish()
    assert calou == [400]


def test_na_saida_o_ronnie_e_o_boneco_e_o_rosto_nao_muda():
    """O colete é pintado do pescoço para baixo; a mão acompanha o braço e nunca some."""
    from game import colete
    Game(headless=True)
    for nome in ("idle_l_0", "idle_s_0", "l_0", "l_2"):
        antes = pygame.image.load(str(colete.ASSETS / "png" / "player" / f"{nome}.png")).convert_alpha()
        depois = colete.quadro(nome).convert_alpha()
        assert pygame.image.tobytes(antes.subsurface((0, 0, 64, 40)), "RGBA") == pygame.image.tobytes(depois.subsurface((0, 0, 64, 40)), "RGBA")
        assert pygame.image.tobytes(antes, "RGBA") != pygame.image.tobytes(depois, "RGBA")
    maos = {p: colete.pose(p)[1] for p in colete.POSES}
    assert maos["olha"][1] < 50 < maos["solto"][1] and maos["arma"][0] < 26 < maos["solta"][0]
    caminho = (("triste", "peito"), ("peito", "olha"), ("olha", "baixa"), ("baixa", "arma"), ("arma", "solta"), ("solta", "estica"), ("estica", "solto"))
    for a, b in caminho:
        for k in range(1, 20):
            img, (x, y) = colete.pose(a, b, k / 20)
            perto = [img.get_at((round(x) + i, round(y) + j)) for i in range(-3, 4) for j in range(-3, 4) if 0 <= round(x) + i < 64]
            assert sum(colete._pele(c) for c in perto) >= 20, (a, b, k)


def test_a_saida_anima_o_cracha_ate_a_lata():
    from game import saida
    g = Game(headless=True)
    s = v.CenaViva(g, "saida")
    vistos = set()
    for i, (nome, dur, _f, _s) in enumerate(v.CENAS["saida"]):
        for k in range(12):
            s.i, s.t = i, dur * k / 12
            s.draw(g.canvas, g.hud)
            vistos.add(pygame.image.tobytes(g.canvas, "RGB"))
    assert len(vistos) >= 30                              # quase todo instante é diferente
    assert saida.SOLTA < saida.BATE < saida.SOME < v.CENAS["saida"][1][1]


@pytest.mark.parametrize("cena", ("colheita", "venda"))
def test_cena_do_boneco_nao_deforma_nem_mexe_no_jogo(cena, monkeypatch):
    """Cada batida existe no módulo, desenha igual para o mesmo instante, também com Movimento reduzido, e não muda grama nem dinheiro."""
    from game import ui
    g = Game(headless=True)
    w = g.scenes[0].world
    antes = (w.inv.money, list(w.inv.harvest))
    modulo = v.BONECO[cena]
    assert v.tem_arte(cena) and [b[0] for b in v.CENAS[cena]] == list(modulo.DESENHOS)
    a, b = pygame.Surface((1280, 720)), pygame.Surface((1280, 720))
    for mexe in (True, False):
        monkeypatch.setattr(ui, "MOVIMENTO", mexe)
        for nome, dur, _f, _s in v.CENAS[cena]:
            for k in (0.0, 0.2, 0.5, 0.8, 0.999):
                modulo.desenhar(a, nome, dur * k, dur)
                modulo.desenhar(b, nome, dur * k, dur)
                assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")
    assert antes == (w.inv.money, list(w.inv.harvest))


def test_o_olho_vai_ficando_vermelho():
    """Na batida "brisa": de olho fechado, depois rosado, depois vermelho. E o vermelho continua vivo no escuro do quarto."""
    from game import cinema, colheita as c
    Game(headless=True)
    dur = next(d for n, d, _f, _s in v.CENAS["colheita"] if n == "brisa")
    olho = pygame.Rect(c.ROSTO_X + 27 * cinema.ZP, 720 - 640 + 27 * cinema.ZP, 9 * cinema.ZP, 4 * cinema.ZP)

    def conta(t, cor):
        s = pygame.Surface((1280, 720))
        c.desenhar(s, "brisa", t, dur)
        return pygame.mask.from_threshold(s.subsurface(olho), cor, (24, 34, 34, 255)).count()
    vermelho = (226, 70, 72)
    assert conta(0.4, vermelho) == 0 and conta(c.VERMELHO - 0.6, vermelho) == 0
    assert conta(c.VERMELHO + 0.6, vermelho) >= 4 * cinema.ZP ** 2


def test_ninguem_flutua():
    """Pedido do Ronan: o boneco alinhado no chão. Em toda batida de corpo inteiro, a sola fica na mesma linha, com a sombra embaixo."""
    from game import cinema, colheita, venda
    Game(headless=True)
    for p in (*colheita.POSES, "unha", "susto"):
        img = cinema.quadro(f"pose_{p}")
        assert img.get_bounding_rect().bottom == img.get_height(), p
    for cena, modulo, nomes in (("colheita", colheita, ("corta", "ergue", "dichava", "acende", "ri", "esquece")), ("venda", venda, ("espera",))):
        for nome, dur, _f, _s in v.CENAS[cena]:
            if nome not in nomes:
                continue
            for k in (0.25, 0.4, 0.45):
                vistos, real = [], cinema.pose
                cinema.pose = lambda tela, n, x, chao, luz, *a, **b: (vistos.append(chao), real(tela, n, x, chao, luz, *a, **b))[1]
                try:
                    modulo.desenhar(pygame.Surface((1280, 720)), nome, dur * k, dur)
                finally:
                    cinema.pose = real
                assert vistos == [692], (nome, k)
