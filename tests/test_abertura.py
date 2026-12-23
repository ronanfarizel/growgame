"""O começo do jogo: menu na janela, câmera já enquadrada e o Ronnie entrando no quarto."""
import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from game import roteiro, save as savefile, video  # noqa: E402
from game.menu import MenuScene  # noqa: E402
from game.world import World  # noqa: E402
from main import Game  # noqa: E402


def tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


@pytest.fixture
def jogo(tmp_path, monkeypatch):
    monkeypatch.setattr(savefile, "DEFAULT", tmp_path / "save.json")
    monkeypatch.setattr(video, "ARQUIVO", tmp_path / "opcoes.json")
    monkeypatch.setattr(video, "monitor", lambda: (1920, 1080))
    return Game(headless=True)


def escolhe(g, op):
    m = g.scenes[-1]
    m.i = [o for o, _ in m.opcoes()].index(op)
    g.step([tecla(pygame.K_e)], 1 / 60)


def test_menu_inicial(jogo):
    jogo.abrir_menu()
    m = jogo.scenes[-1]
    assert isinstance(m, MenuScene) and [o for o, _ in m.opcoes()] == ["novo", "opcoes", "sair"]
    quarto = jogo.scenes[0]
    for _ in range(30):
        jogo.step([], 1 / 60)
    assert quarto.t == 0                                # a partida espera o menu
    r = m.rect(0)
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(r.centerx * 2, r.centery * 2))
    jogo.step([ev], 1 / 60)
    assert jogo.scenes == [quarto]


def test_opcoes_de_video(jogo):
    jogo.abrir_menu()
    m = jogo.scenes[-1]
    escolhe(jogo, "opcoes")
    escolhe(jogo, "video")
    assert [o[1] for o, _ in m.opcoes() if o[0] == "res"] == [(960, 540), (1280, 720), (1600, 900)]
    escolhe(jogo, ("res", (1600, 900)))
    assert jogo.window.get_size() == (1600, 900) and jogo.to_hud((1600, 900)) == (640, 360)
    r = m.rect(1)                                        # o clique cai no botão certo na janela nova
    pos = (round(r.centerx * 2.5), round(r.centery * 2.5))
    jogo.step([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)], 1 / 60)
    assert jogo.window.get_size() == (960, 540)
    escolhe(jogo, "tela")
    assert jogo.tela_cheia and (("res", (1920, 1080)) in [o for o, _ in m.opcoes()])
    escolhe(jogo, ("res", (1920, 1080)))
    assert jogo.window.get_size() == (1920, 1080)
    outra = video.Video()
    outra.carregar()                                     # abriu o jogo de novo: lembra
    assert outra.cheia and outra.tela == (1920, 1080) and outra.janela == (960, 540)
    jogo.step([tecla(pygame.K_F11)], 1 / 60)
    assert not jogo.tela_cheia and jogo.window.get_size() == (960, 540)
    for pagina in ("opcoes", "principal", "principal"):  # Esc volta uma página por vez e não fecha o menu inicial
        jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
        assert m.pagina == pagina and jogo.scenes[-1] is m


def test_opcoes_estragadas_ou_de_outro_monitor(tmp_path, jogo):
    for texto in ("{", "[]", '{"janela": [3840, 2160], "tela": [3840, 2160], "cheia": false}'):
        video.ARQUIVO.write_text(texto, encoding="utf-8")
        v = video.Video()
        v.carregar()
        assert v.janela == (1600, 900) and v.tela == (1920, 1080)
        assert v.cheia == ("cheia" not in texto)         # sem opção guardada, o jogo abre em tela cheia


def test_demo_nova_nao_apaga_a_partida(tmp_path):
    from tools.gerar_exe import instalar
    novo, destino = tmp_path / "novo", tmp_path / "dist"
    for pasta, txt in ((novo, "2"), (destino, "1")):
        (pasta / "_internal").mkdir(parents=True)
        (pasta / "_internal" / f"arte{txt}.png").write_text(txt)
        (pasta / "jogo.exe").write_text(txt)
    (destino / "saves").mkdir()
    (destino / "saves" / "opcoes.json").write_text("{}")
    instalar(novo, destino)
    assert (destino / "saves" / "opcoes.json").exists() and (destino / "jogo.exe").read_text() == "2"
    assert [p.name for p in (destino / "_internal").iterdir()] == ["arte2.png"]


def test_esc_abre_o_menu_e_novo_jogo_pede_confirmacao(jogo):
    gs = jogo.scenes[0]
    gs.world.inv.money = 999
    jogo.step([], 1 / 60)
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    assert jogo.running and jogo.scenes[-1].pausa
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    assert jogo.scenes == [gs]
    jogo.step([tecla(pygame.K_ESCAPE)], 1 / 60)
    escolhe(jogo, "novo")
    assert jogo.scenes[0] is gs                         # o 1º aperto só avisa
    escolhe(jogo, "novo")
    assert jogo.scenes[0] is not gs and jogo.scenes[0].world.inv.money != 999


def test_continuar_carrega_o_save(jogo, tmp_path):
    w = World()
    w.inv.money = 321
    savefile.save(w, tmp_path / "save.json")
    jogo.abrir_menu()
    escolhe(jogo, "continuar")
    assert len(jogo.scenes) == 1 and jogo.scenes[0].world.inv.money == 321


def test_camera_comeca_enquadrada(jogo):
    cam = jogo.scenes[0].camera
    assert round(cam.to_screen(0, 0)[0]) == 640         # o canto do quarto no meio da tela, antes do 1º passo


@pytest.mark.comeco_real
def test_ronnie_entra_joga_a_mochila_e_nao_acha_nada(jogo):
    gs = jogo.scenes[0]
    roteiro.cena_vista(gs.world, "intro")
    assert not gs._no_quarto()
    falas, na_cama = [], []
    for i in range(60 * 60):
        top = jogo.scenes[-1]
        if top is not gs and i % 30 == 0:
            falas.append(top.falas[min(top.i, len(top.falas) - 1)])
        jogo.step([tecla(pygame.K_e)] if top is not gs and i % 30 == 0 else [tecla(pygame.K_w)], 1 / 60)
        if gs.chegada and gs.chegada.mochila_na_cama and not na_cama:
            na_cama.append((gs.player.x, gs.player.y))
        if roteiro.etapa(gs.world) == "pc_vitin" and jogo.scenes[-1] is gs:
            break
    assert roteiro.etapa(gs.world) == "pc_vitin" and gs.chegada is None and not gs.busy()
    assert na_cama and na_cama[0][0] > 4 and na_cama[0][1] < 2             # jogou ao lado da cama
    assert gs.player.dist_to_tile(0, 4) < 1.3                              # terminou do lado da mesa
    assert list(dict.fromkeys(falas)) == roteiro.FALAS_MESA + roteiro.FALAS_CORRE


def test_cena_tem_ritmo_em_vez_de_loop():
    from game import cenas_anim
    vistos = [cenas_anim.quadro("onibus", 3, i / 60) for i in range(60 * 8)]
    assert set(vistos) == {0, 1, 2} and vistos.count(0) > 0.7 * len(vistos)      # quase sempre parado
    assert vistos.count(1) < 0.1 * len(vistos)                                   # piscada é rápida
    assert {cenas_anim.quadro("atacadao", 2, i / 10) for i in range(80)} == {0, 1}   # arte incompleta: usa o que tem


def test_cidade_passa_atras_dos_vidros(jogo):
    from game import cenas_anim, historia
    for nome in ("onibus", "onibus_olhos"):
        frames = historia.load_scene(nome)
        telas = []
        for t in (0.0, 1.0):
            hud = pygame.Surface((640, 360), pygame.SRCALPHA)
            cenas_anim.desenhar(hud, nome, frames, t)
            telas.append(hud.get_at((600, 200))[:3])
            assert telas[-1] != (255, 0, 255)                              # vidro furado, sem magenta
        assert frames[0].get_at((600, 200)).a == 0
    assert jogo.scenes[0].sprites.moletom                                  # chega vestido da rua


CENAS_COM_GENTE = ("demissao_gerente", "demissao_envelope", "demissao_abatido", "atacadao", "onibus", "onibus_olhos",
                   "elevador", "contas", "sementes", "sementes_ideia")
CENAS_SO_COM_POEIRA = ("carta_banco", "cama_desarrumada", "abertura_mesa_vazia", "cama_madrugada")
FALA_DO_CHEFE = '"Ronnie, a empresa tá cortando gente. Infelizmente você tá na lista."'


def _cena(nome, frames, t, fala="", t_fala=9.0):
    from game import cenas_anim
    hud = pygame.Surface((640, 360), pygame.SRCALPHA)
    cenas_anim.desenhar(hud, nome, frames, t, fala, t_fala)
    return hud


def _onde_mudou(a, b) -> pygame.Mask:
    m = pygame.mask.from_threshold(a, (0, 0, 0), (4, 4, 4, 255), b)
    m.invert()
    return m


@pytest.mark.parametrize("nome", CENAS_COM_GENTE + CENAS_SO_COM_POEIRA)
def test_cena_se_mexe_sem_estourar_o_tempo(jogo, nome):
    import time
    from game import cenas_anim, historia
    frames = historia.load_scene(nome)
    cenas_anim.preparar(nome, frames)
    hud = pygame.Surface((640, 360), pygame.SRCALPHA)
    custos, vistas = [], set()
    for i in range(240):
        ini = time.perf_counter()
        cenas_anim.desenhar(hud, nome, frames, i / 30, FALA_DO_CHEFE, i / 30)
        custos.append(time.perf_counter() - ini)
        if i % 6 == 0:
            vistas.add(pygame.image.tobytes(hud, "RGB"))
    assert len(vistas) > 4
    assert sorted(custos)[len(custos) // 2] < 0.002        # a mediana: a máquina de teste pode engasgar num quadro


@pytest.mark.parametrize("nome", CENAS_COM_GENTE + CENAS_SO_COM_POEIRA)
def test_movimento_reduzido_so_pisca(jogo, nome, monkeypatch):
    from game import cenas_anim, historia, ui
    monkeypatch.setattr(ui, "MOVIMENTO", False)
    frames = historia.load_scene(nome)
    olhos = pygame.mask.Mask((640, 360))
    for pessoa in cenas_anim.ELENCO.get(nome, []):
        for x, y, w, h in list(pessoa["olhos"]) + list(pessoa.get("fechado", ())):
            olhos.draw(pygame.mask.Mask((w + 2, h + 2), fill=True), (x - 1, y - 1))
    base = _cena(nome, frames, 0.0, FALA_DO_CHEFE, 0.0)
    fora = 0
    for i in range(1, 160):
        m = _onde_mudou(_cena(nome, frames, i / 20, FALA_DO_CHEFE, i / 20), base)
        m.erase(olhos, (0, 0))
        fora += m.count()
    assert fora == 0


def test_so_quem_fala_abre_a_boca(jogo):
    from game import cenas_anim
    from game.roteiro import CENAS
    bocas = [cenas_anim.boca(FALA_DO_CHEFE, i / 60) for i in range(60 * 12)]
    assert {"aberta", "redonda", "meia", "entre", "fechada"} <= set(bocas)
    assert bocas[0] == "fechada" and set(bocas[60 * 8:]) == {"fechada"}          # começa depois da legenda e termina
    trocas = sum(a != b for a, b in zip(bocas, bocas[1:]))
    assert trocas < 12 * 8                                                       # sem metralhar
    for img, fala in CENAS["demissao"]:
        if img != "demissao_envelope":                                           # narração e pensamento
            assert {cenas_anim.boca(fala, i / 20) for i in range(200)} == {"fechada"}
    assert [("boca" in p) for p in cenas_anim.ELENCO["demissao_envelope"]] == [False, True]     # o chefe, não o Ronnie


def test_chefe_fala_na_tela(jogo):
    """Pela HistoriaScene de verdade: a boca do chefe muda no cartão dele e fica parada no da narração."""
    from game import historia, roteiro, salas
    cena = historia.HistoriaScene(jogo, jogo.scenes[0], roteiro.CENAS["demissao"], on_done=lambda: None)
    nomes = [n for n, _f in cena.cards]

    def bocas(nome, segundos):
        cena.i, cena.t, cena.t_cena, n = nomes.index(nome), 1.0, 1.0, set()
        pose = "gerente_envelope" if nome == "demissao_envelope" else "gerente"
        x, y, w = salas.BOCA[pose]
        canto = salas.MESA_XY[0] * 2 - 96 * salas.Z // 2 + x * salas.Z, salas.MESA_XY[1] * 2 - 72 * salas.Z + y * salas.Z
        for _ in range(int(segundos * 20)):
            cena.update(0.05)
            tela = pygame.Surface((1280, 720))
            cena.draw(tela, pygame.Surface((640, 360), pygame.SRCALPHA))
            labios = tela.subsurface((*canto, w * salas.Z, 2 * salas.Z))
            n.add(pygame.mask.from_threshold(labios, (80, 25, 26), (12, 12, 12, 255)).count() > 50)
        return n
    assert bocas("demissao_gerente", 3) == {False}
    assert bocas("demissao_envelope", 4) == {False, True}
    assert bocas("demissao_abatido", 3) == {False}


def _sala(nome, t, t_fala, fala=""):
    from game import salas
    tela = pygame.Surface((1280, 720))
    salas.desenhar(tela, nome, t, t_fala, fala)
    return pygame.image.tobytes(tela, "RGB")


def test_cenas_sentadas_com_o_boneco(jogo, monkeypatch):
    """As seis cenas de 23/12: todas têm arte, se mexem, cabem no tempo de um quadro e obedecem ao movimento reduzido."""
    import time
    from game import abertura, salas, ui
    for nome in salas.LUGAR:
        assert abertura.tem_arte(nome), nome
        salas.preparar(nome)
        custos, vistas = [], set()
        for i in range(120):
            ini = time.perf_counter()
            tela = pygame.Surface((1280, 720))
            salas.desenhar(tela, nome, i / 15, i / 15, FALA_DO_CHEFE)
            custos.append(time.perf_counter() - ini)
            vistas.add(pygame.image.tobytes(tela, "RGB"))
        assert len(vistas) > 1, nome
        assert sorted(custos)[len(custos) // 2] < 0.008, nome
    monkeypatch.setattr(ui, "MOVIMENTO", False)
    for nome in salas.LUGAR:
        assert _sala(nome, 6.0, 6.0) == _sala(nome, 9.0, 9.0), nome


def test_olhos_e_boca_caem_dentro_do_rosto(jogo):
    """A pálpebra e a boca são pintadas por cima: têm de cair onde já existe rosto."""
    from game import salas
    for quem, mapa in (("sentado", salas.POSES), ("mesa", salas.MESA)):
        for pose in {p for ps in mapa.values() for p in ps}:
            img = salas._quadro(quem, pose)
            for x, y, w, h in salas.OLHOS[pose]:
                assert all(img.get_at((i, j)).a == 255 for i in range(x, x + w) for j in range(y, y + h + 2)), pose
            if pose in salas.BOCA:
                x, y, w = salas.BOCA[pose]
                assert all(img.get_at((i, j)).a == 255 for i in range(x, x + w) for j in range(y, y + 3)), pose


def test_delegada_so_fala_a_parte_dela(jogo):
    from game import cenas_anim, salas
    fala = '"Então eu tô livre?" "Livre, tá."'
    dele = cenas_anim._ritmo('"Então eu tô livre?"')[2]
    fala_dela = [i / 30 for i in range(300) if salas._delegada_fala(fala, i / 30)]
    assert fala_dela and fala_dela[0] > dele and fala_dela[-1] < 9


def test_carimbo_bate_uma_vez_com_o_som(jogo):
    from game import salas, sons
    assert salas.sons_entre("delegacia_3", 0.0, 5.0) == ["impacto"] and salas.sons_entre("delegacia_3", 5.0, 9.0) == []
    assert _sala("delegacia_3", 9.0, 0.1) != _sala("delegacia_3", 9.0, salas.CARIMBA + 0.1)
    sons.carregar_efeitos()
    for lista in salas.SONS.values():
        for _t, nome in lista:
            assert nome in sons.EFEITOS or nome in sons.SONS, nome


def test_recorte_parado_e_igual_a_imagem(jogo, monkeypatch):
    """Com tudo no lugar, as camadas juntas dão exatamente o desenho original (sem costura nem buraco)."""
    from game import cenas_anim, historia, ui
    monkeypatch.setattr(ui, "MOVIMENTO", False)
    monkeypatch.setattr(cenas_anim, "palpebra", lambda *a: 0)
    for nome in ("demissao_gerente", "demissao_envelope", "demissao_abatido", "sementes", "sementes_ideia"):
        frames = historia.load_scene(nome)
        assert _onde_mudou(_cena(nome, frames, 1.0), frames[0].convert_alpha()).count() == 0


def test_lampada_nao_pisca_rapido():
    from game import cenas_anim
    apagou = [i / 60 for i in range(1, 60 * 60) if cenas_anim.falha(i / 60) and not cenas_anim.falha((i - 1) / 60)]
    assert apagou and all(sum(a <= b < a + 1 for b in apagou) <= 3 for a in apagou)


def test_visitante_olha_para_o_ronnie(jogo):
    from game import encounters
    from game.dialogo import DialogScene
    gs = jogo.scenes[0]
    for quem, espelha in (("antonio", False), ("atravessador", False), ("porta", False), ("marta0", True)):
        assert DialogScene(jogo, gs, encounters.build(gs.world, quem)).espelha_visitante() == espelha


@pytest.mark.parametrize("pedacos", [0, 2])
def test_inspecionar_o_prensado_com_ou_sem_prensado(jogo, monkeypatch, pedacos):
    """Quem fumou o tijolinho todo antes do dia 2 não pode ficar preso na missão "Inspecione sua casa"."""
    from game.config import DESK_POS
    gs, w = jogo.scenes[0], jogo.scenes[0].world
    w.roteiro["etapa"] = "inspecionar"
    roteiro.flag(w, "insp_janela")                       # só falta o prensado
    gs.chegada = None
    w.inv.prensado = pedacos
    if pedacos:
        gs.tool = "prensado"
    else:
        gs.player.x, gs.player.y = DESK_POS[0] + 1.5, DESK_POS[1] + 0.5     # do lado da escrivaninha
    m = roteiro.missao(w)
    assert m.alvo == ("mesa" if not pedacos else "prensado") and ("escrivaninha" in m.texto) == (not pedacos)
    assert gs.para_olhar() == "prensado"
    jogo.draw()                                          # a dica [Q] inspecionar aparece sem erro
    gs.inspect()
    assert roteiro.has(w, "insp_prensado") and gs.para_olhar() is None
    if not pedacos:
        assert w.inv.prensado == 0


@pytest.mark.comeco_real
def test_loja_segura_o_dinheiro_da_missao(jogo):
    """Gastar em outra coisa os $ 70 do tijolinho ou os $ 100 do dia 2 deixava a história sem saída."""
    from game.economy import buy, shop_items
    w = jogo.scenes[0].world
    w.roteiro["etapa"] = "pc_antonio"
    assert w.inv.money == 70 and buy(w, "semente:lenta") == "Indisponível." and w.inv.money == 70
    item = next(i for i in shop_items(w) if i["id"] == "semente:lenta")
    assert "tijolinho" in item["desc"]
    w.roteiro["etapa"], w.inv.money = "comprar2", 100
    assert buy(w, "semente:lenta") == "Indisponível."
    for item in ("terra", "semente:rapida", "ziplock"):
        assert buy(w, item).startswith("Comprou")
    assert w.inv.money == 5
    w.roteiro["etapa"], w.inv.money = "livre", 100
    assert buy(w, "semente:lenta").startswith("Comprou")          # fora dessas missões, a Loja é livre


# --- a abertura com o boneco do jogo (game/abertura.py) ---------------------------------------------------------
def _tela(jogo, nome, t, t_fala=None):
    from game import abertura
    s = pygame.Surface((1280, 720))
    abertura.desenhar(s, jogo.scenes[0].sprites, nome, t, t if t_fala is None else t_fala)
    return s


@pytest.mark.parametrize("nome", ("atacadao", "onibus", "onibus_olhos", "elevador"))
def test_abertura_usa_o_boneco_e_se_mexe(jogo, nome):
    import time
    from game import abertura, historia
    assert abertura.tem_arte(nome)
    h = historia.HistoriaScene(jogo, jogo.scenes[0], [(nome, "oi")], on_done=lambda: None)
    vistas, custos = set(), []
    for i in range(80):
        h.t = h.t_cena = i / 10
        ini = time.perf_counter()
        h.draw(jogo.canvas, jogo.hud)
        custos.append(time.perf_counter() - ini)
        vistas.add(pygame.image.tobytes(jogo.canvas, "RGB"))
    assert len(vistas) > 12
    assert sorted(custos)[40] < 0.016


def test_atacadao_larga_a_caixa_e_continua_no_lugar(jogo):
    from game import abertura
    antes, depois = _tela(jogo, "atacadao", 1.0), _tela(jogo, "atacadao", 4.4)
    assert _onde_mudou(antes, depois).count() > 20000                     # ele andou e a pilha cresceu
    vaga = pygame.Rect(890, 455, 60, 40)                                  # a caixa largada não sai mais dali
    a, b = (_tela(jogo, "atacadao", t).subsurface(vaga) for t in (4.4, 30.0))
    assert _onde_mudou(a, b).count() == 0
    assert abertura.sons_entre("atacadao", 2.7, 9) == ["caixa", "suspiro"]


def test_onibus_fecha_o_olho_na_fala_do_metro_e_os_vidros_mostram_a_rua(jogo):
    from game import abertura, poses_rua
    assert _onde_mudou(_tela(jogo, "onibus_olhos", 6.0, 0.2), _tela(jogo, "onibus_olhos", 6.0, 2.0)).count() > 100
    assert abertura._arte("vermelhao").get_at((600, 200)).a == 0
    assert abertura._arte("vermelhao").get_at((150, 440)).a == 255        # a manga da passageira não é vidro
    img = poses_rua.na_alca()
    rosto = pygame.image.load("assets/png/player/moletom_idle_s_0.png")
    assert all(img.get_at((x, y)) == rosto.get_at((x, y)) for x in range(22, 42) for y in range(10, 42))


def test_elevador_abre_e_ele_sai(jogo):
    fechada, saiu, depois = (_tela(jogo, "elevador", t) for t in (1.0, 9.5, 20.0))
    vao = pygame.Rect(690, 200, 260, 380)
    assert _onde_mudou(fechada.subsurface(vao), saiu.subsurface(vao)).count() > 0.9 * vao.w * vao.h
    assert _onde_mudou(saiu, depois).count() == 0                         # cabine vazia, porta aberta, seta acesa


def test_caixa_e_a_mao_ficam_juntas_em_todo_o_gesto():
    from game import poses_rua
    for img in [poses_rua.carrega(n) for n in range(4)] + [poses_rua.larga(k / 10) for k in range(11)]:
        luva = pygame.mask.from_threshold(img.subsurface((40, 40, 40, 34)), poses_rua.LUVA[2], (3, 3, 3, 255)).count()
        papel = pygame.mask.from_threshold(img, poses_rua.PAPELAO["frente"], (2, 2, 2, 255)).count()
        assert luva > 5 and papel > 150


def test_sons_da_abertura(jogo, monkeypatch):
    """Um som por momento, na ordem do desenho; o motor segue de uma fala do ônibus para a outra e para quando a cena acaba."""
    from game import abertura, historia, sons
    from game.roteiro import CENAS
    nomes = {s for lista in abertura.SONS.values() for _t, s in lista} | {"onibus", "cabine"}
    assert all((sons.PASTA / f"{n}.wav").exists() and n in sons.EFEITOS and n not in sons.SONS for n in nomes)
    tocou, fundo = [], []
    monkeypatch.setattr(sons, "play", tocou.append)
    monkeypatch.setattr(sons, "ambiente", lambda n, ms=0: fundo.append(n) if not fundo or fundo[-1] != n else None)
    h = historia.HistoriaScene(jogo, jogo.scenes[0], CENAS["intro"], on_done=lambda: None)
    jogo.push(h)
    for _ in range(4):
        for _ in range(9 * 30):
            h.update(1 / 30)
        h.next()
    uma_vez = [n for n in tocou if not n.startswith(("bota", "tenis"))]
    assert uma_vez == ["caixa", "suspiro", "sino", "porta_elevador"]
    assert 5 <= sum(n.startswith("bota") for n in tocou) <= 9 and 7 <= sum(n.startswith("tenis") for n in tocou) <= 14
    assert fundo == [None, "onibus", "cabine", None]
