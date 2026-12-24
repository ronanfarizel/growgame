"""Cenas: jogo (quarto). O PC fica em pc.py; a tela de inspeção da etapa 2 entra como outra cena."""
from __future__ import annotations

import math
import random

import pygame

from game import casa, contatos, despejo, embalar, fx, gatos, gestos, inventario, guia, luz, momentos, oleo, patrimonio, procedural, quarto, tarefas, roteiro, sons, ui, vida
from game import save as savefile
from game.assets import Sprites
from game.camera import Camera
from game.config import (ASSETS, ART_SCALE as A, GENETICS, LAMPS, REACH, SPEEDS, OLEO_GRAMS, WALL_H,
                         SMOKE_SECONDS, PLAYER_SPEED, TILE_W, TILE_H)
from game import planta
from game.iso import SCREEN_DIRS, screen_to_grid, depth
from game.player import Player
from game.world import World, Pot

MOVE_KEYS = {
    pygame.K_w: "n", pygame.K_UP: "n", pygame.K_s: "s", pygame.K_DOWN: "s",
    pygame.K_d: "l", pygame.K_RIGHT: "l", pygame.K_a: "o", pygame.K_LEFT: "o",
}


# gesto do Ronnie conforme a resposta da ferramenta (game/world.py use_tool)
TOOL_GESTURES = [("Regou", "regar"), ("Plantou", "plantar"), ("Colheu", "colher"),
                 ("Tirou a planta", "plantar"), ("Encheu", "adubar")]
GESTURE_SECONDS = 0.3       # por quadro, contando no máximo 2 (com 4 quadros o gesto dura o mesmo, mais fluido)
HEAT_WORRY = (40, 70)       # movimento cruzando esses valores: o Ronnie coça a nuca


class Scene:
    overlay = False      # se True, a cena de baixo continua sendo desenhada

    def __init__(self, game) -> None:
        self.game = game

    def handle(self, ev: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, surf: pygame.Surface, hud: pygame.Surface) -> None: ...


class GameScene(Scene):
    def __init__(self, game, world: World | None = None) -> None:
        super().__init__(game)
        self.sprites = Sprites()
        self._monta_fundo("")
        self.door: list | None = None                 # [fase ("batendo"|"abrindo"|"aberta"|"fechando"), segundos, encontro]
        self.ele_abriu = False                        # foi o Ronnie que quis ir até a porta: ninguém bateu
        self.pot_img = procedural.pot()
        self.pot_empty = procedural.pot_empty(self.pot_img)
        mochila = ASSETS / "png" / "world" / "mochila.png"
        self.mochila_img = pygame.image.load(str(mochila)).convert_alpha() if mochila.exists() else None
        moletom = [ASSETS / "png" / "world" / f"moletom_{n}.png" for n in ("ar", "cama")]
        self.moletom_imgs = [pygame.image.load(str(p)).convert_alpha() for p in moletom] \
            if all(p.exists() for p in moletom) else None                       # (no ar, caído na cama)
        self.manias = vida.Manias()
        self.sit: list | None = None        # no PC: [fase ("sentando"|"no_pc"|"levantando"), segundos]
        self.fan_img = procedural.fan()
        self.sujeira = procedural.sujeira()
        self.montinhos = {p: procedural.montinho(p) for p in quarto.PECAS}
        self.vassouras = {a: procedural.vassoura(a) for a in (-24, -12, 0, 12, 24)}
        self.gatos_img = {g: procedural.gato(g) for g in gatos.GATOS}
        self._miau = 3.0                          # segundos até o próximo miado de um gato escondido
        self.moveis = {(n, q): procedural.movel(n, q) for n, q in
                       (("geladeira", 0), ("fogareiro", 0), ("pia", 0), ("despensa", 0), ("pneus", 0), ("lixeira", 0), ("lixeira", 1), ("lixeira", 2))}
        self.armario = procedural.movel("armario")                 # o armário de oficina do quartinho
        self.bancada = procedural.world_png("quarto_bancada")      # pia e fogareiro numa peça só (None: os móveis soltos)
        self.monitor_glow = procedural.glow(44, (3, 9, 9), 0.55)
        self._glow_key, self._glow = None, self.monitor_glow
        self.smoke_t = -1.0                 # >= 0: fumando (segundos desde o começo)
        self.walk_to: tuple[float, float] | None = None   # andando sozinho (a caminho da janela, na história)
        self.walk_t = 0.0
        self.digitacao = contatos.Digitacao()     # as mensagens dos contatos chegam com o PC aberto ou fechado
        self.chegada = None                 # a entrada no quarto, no dia 0 (game/chegada.py)
        self.action: list | None = None     # gesto do Ronnie: [nome, segundos, duração, espelhado]
        self.fx = fx.Fx()                   # fumaça, vapor, pó e água das ações
        self._rnd = random.Random(7)
        self.hl_near = procedural.highlight_tile((255, 230, 120, 230), 1)
        self.hl_mouse = procedural.highlight_tile((255, 255, 255, 90))
        self.shadow_player = procedural.shadow(22, 8)
        self.shadow_pot = procedural.shadow(34, 12, 70)
        self.lights: dict[int, tuple[pygame.Surface, int]] = {}
        self.lamps: dict[tuple[int, bool], pygame.Surface] = {}
        self.t = 0.0
        self.bulbo_luz: pygame.Surface | None = None
        self._dark: pygame.Surface | None = None                       # a sombra da hora, no formato do quarto
        self._dark_key = None
        self.set_world(world or World())
        self._heat_seen = self.world.market.heat
        self.held: set[str] = set()
        self.tool = "mao"                 # id do item na mão (ui.TOOLS); só vale se ainda estiver no inventário
        self.speed_i = 0
        self.t_vale = True               # False: aconteceu algo com o T apertado; só volta a correr apertando de novo
        self.floaters: list[ui.Floater] = []
        self.visto = 0.0                     # minuto do jogo no último quadro desta tela
        self.banner = ""
        self.banner_t = 0.0
        self.banner_queue: list[tuple] = []   # avisos (quando, tipo, texto, minuto do jogo), um de cada vez
        self.missao: list | None = None       # cartão da missão nova: [título, o que fazer, como, segundos, duração, etapa]
        self.show_help = False
        self._anchors: dict[tuple[int, int], tuple[int, int]] = {}
        self._bubbles: list[tuple[str, int, int]] = []
        self.mouse_tile: tuple[int, int] | None = None
        self.pick = None                  # alvo escolhido com a roda do mouse (um tile ou "fumar")
        self.guia_id: str | None = None   # objetivo do guia mostrado agora (game/guia.py)
        self.guia_flash = 0.0             # > 0: o objetivo acabou de mudar (o cartão pisca)
        self.festa = False
        self.dinheiro_mostrado = self.dinheiro_visto = self.world.inv.money    # o HUD sobe contando até o real
        self.dinheiro_pulso = 0.0
        self.travado_key = None           # objetivo (id, alvo) que o jogador ainda não cumpriu
        self.travado_t = 0.0              # segundos reais nele, só no quarto e só quando dá pra agir
        self.travado_pistas: dict[str, int] = {}   # dicas já dadas por objetivo (no máximo TRAVADO_MAX)
        guia.check_metas(self.world)      # save carregado: o que já estava feito não comemora de novo

    def _monta_fundo(self, novo: str) -> None:
        """Piso, paredes e porta: o quarto de sempre, o quartinho da borracharia ou o apê novo (casa.lugar)."""
        self.fundo_novo = novo
        self.pl = planta.QUARTINHO if novo == "quartinho" else planta.PREDIO       # o lugar de cada coisa nesta casa
        self._monta_moveis()
        self.camera = Camera(self.pl)
        self.bg, self.bg_origin = procedural.room_background(novo=novo)
        self.bg_night = procedural.room_background(night=True, novo=novo)[0]      # a janela com céu de noite
        self.door_imgs = procedural.door_frames(novo)     # porta fechada → aberta ([] sem a arte)
        self._quarto, self._dark_key = pygame.mask.from_surface(self.bg), None
        self.luz = luz.Luz(self)

    def _monta_moveis(self) -> None:
        """A cama, a mesa e a cadeira desta casa; no quartinho elas encostam nas outras paredes (arte virada)."""
        vira = procedural.virada if self.pl.espelhada else lambda art: art
        colchao = procedural.colchao() if self.pl.espelhada else None
        self.no_colchao = colchao is not None
        self.bed_img = vira(colchao or procedural.bed())
        self.cama_img = vira(procedural.bed())                       # a "Cama de verdade" da Loja aposenta o colchão
        self.dormindo_imgs = [vira((img, procedural.bed()[1])) for img in procedural.cama_dormindo()]
        self.dormindo_colchao = [vira((img, colchao[1])) for img in procedural.cama_dormindo(True)] if colchao else []
        self.desk_img = vira(procedural.desk())
        self.chair_img = vira(procedural.chair())
        sentado = procedural.chair_seated(self.sprites.player_idle["n"][0])
        self.chair_seated = [vira(q) for q in sentado] if sentado else None

    def mudar_de_casa(self) -> None:
        """A mudança para o apê novo: os cartões e, no fim, o quarto já é o outro."""
        self.held.clear()
        self.movendo = None
        sons.play("trinco")

        def chegou() -> None:
            casa.mudar(self.world)
            self.set_world(self.world)
            for f in casa.CHEGOU:
                roteiro.fala(self.world, f)
        from game.historia import HistoriaScene
        self.game.push(HistoriaScene(self.game, self, [(None, f) for f in casa.mudanca(self.world)], on_done=chegou))

    def despejar(self) -> None:
        """Manhã do dia 8: o síndico e os policiais no olho mágico, a delegacia, a rua, a chama e o quartinho da borracharia."""
        from game import cenas_vivas
        from game.historia import HistoriaScene
        self.held.clear()
        self.movendo = self.pick = None
        self.limpar_avisos()

        def chegou() -> None:
            despejo.aplicar(self.world)
            self.set_world(self.world)
            self.tool = "mao"
            self.chama()

        def delegacia() -> None:
            self.game.push(HistoriaScene(self.game, self, despejo.cartoes(self.world), on_done=chegou))
        if cenas_vivas.tem_arte("olho"):
            self.game.push(cenas_vivas.CenaViva(self.game, "olho", delegacia))
        else:
            delegacia()

    def chama(self) -> None:
        """A última semente da Dona Marta (game/chama.py); depois dela o jogo recomeça."""
        from game.chama import ChamaScene

        def recomeca() -> None:
            despejo.dar_semente(self.world)
            for f in despejo.CHEGOU:
                roteiro.fala(self.world, f)
        self.game.push(ChamaScene(self.game, self, recomeca))

    def set_world(self, world: World) -> None:
        if casa.lugar(world) != self.fundo_novo:
            self._monta_fundo(casa.lugar(world))
        self.dinheiro_mostrado, self.dinheiro_pulso, self.festa = world.inv.money, 0.0, False
        self.dinheiro_visto = world.inv.money     # save carregado: sem contar
        self._fases = {(p.col, p.row): p.plant.stage for p in world.pots if p.plant}   # para notar a troca de fase
        self._colheitas_vistas = world.stats.get("colheitas", 0)
        self.brilhos: list[list[float]] = []                  # [gx, gy, idade, força] brilho de fase nova
        self.world = world
        self.held = set()                         # o que estava no meio (gesto, porta, vaso na mão) era do outro mundo
        self.door = self.sit = self.walk_to = self.action = self.bancada_t = self.usando = self.chegada = self.missao = self.respiro = None
        self.movendo = self.pick = self.dormindo = self.voa = self.passo = self.perto_de = None
        self.smoke_t = -1.0
        self.player = Player(world.player_pos)
        self._unstick()                           # save de antes da geladeira: não acorda dentro de um móvel
        self.camera.follow(self.player.x, self.player.y)     # já começa enquadrado (cenas abrem antes do 1º passo)

    @property
    def speed(self) -> int:
        ocupado = self.door is not None or self.busy()         # porta abrindo ou gesto: tempo normal
        corre = roteiro.acelera(self.world) if self.t_vale and not ocupado and self.segurando_t() else 1
        return max(SPEEDS[self.speed_i], corre)

    @staticmethod
    def segurando_t() -> bool:
        return bool(pygame.key.get_pressed()[pygame.K_t])

    AVISO_VELHO = 6.0        # segundos que um aviso espera na fila antes de perder a graça
    AVISO_PASSOU = 20        # minutos do jogo: depois disso nem "meta cumprida" faz sentido (dormiu, conversou, adiantou a hora)

    def _minuto(self) -> float:
        return self.world.clock.day * 1440 + self.world.clock.minutes

    def avisar(self, txt: str, tipo: str = "evento") -> None:
        """Põe um aviso na fila, na ordem em que as coisas aconteceram."""
        if txt.startswith("Bateram na porta"):
            return                                   # a porta já toca e abre na hora
        aviso = (self.t, tipo, txt, self._minuto())
        if tipo == "dinheiro":                       # o que a conversa acabou de render aparece antes dos outros
            self.banner_queue.insert(0, aviso)
        else:
            self.banner_queue.append(aviso)

    def _chat_step(self, dt: float) -> None:
        """Os contatos respondem mesmo com o PC desligado: toca o som e a faixa diz de quem é."""
        w = self.world
        for cid in self.digitacao.passo(w, dt):
            c = contatos.get(w, cid)
            if not c["on"] or c["chat"][-1][1] != "ele":
                continue
            sons.play("chat")
            nome = contatos.nome(cid)
            na_faixa = [self.banner] + [txt for _, _, txt, _ in self.banner_queue]
            if contatos.unread(w, cid) == 1 and not any("te chamou" in t and nome.split()[0] in t for t in na_faixa):
                self.avisar(f"{nome} respondeu no DarkChat.")

    def limpar_avisos(self) -> None:
        """Uma cena vai cobrir o quarto: o que estava na faixa não volta depois dela."""
        self.banner, self.banner_t = "", 0.0

    def missao_nova(self, titulo: str, sub: str, como: str) -> None:
        """O cartão embaixo do objetivo: fica o tempo de ler. Missão nova substitui a anterior."""
        dur = min(11.0, 3.5 + 0.05 * len(titulo + sub + como))
        self.missao = [titulo, sub, como, 0.0, dur, roteiro.etapa(self.world)]

    def _draw_missao(self, hud) -> None:
        if self.missao is None or self.show_help or self.game.scenes[-1] is not self:
            return
        titulo, sub, como, t, dur, _e = self.missao
        ui.draw_missao(hud, titulo, sub, como, max(0.0, min(1.0, t / 0.3, (dur - t) / 0.4)), max(0.0, 1 - t / dur))

    def say(self, msg: str) -> None:
        """Mensagem geral (salvar, carregar, velocidade) numa faixa no alto da tela."""
        if msg:
            self.banner, self.banner_t = msg, 2.2

    def float_at(self, msg: str, gx: float, gy: float, lift: int = 56) -> None:
        """Texto que sobe a partir de um ponto do cômodo e some."""
        if msg:
            self.floaters = [f for f in self.floaters if f.text != msg and (f.age < 0.25 or (f.gx, f.gy) != (gx, gy))]
            self.floaters.append(ui.Floater(msg, ui.floater_color(msg), gx, gy, lift))

    # ---------- alvo ----------
    def options(self) -> list:
        """Tudo o que o E pode fazer daqui, na ordem da roda do mouse: "fumar" (prensado na mão) e os objetos
        ao alcance, do mais perto ao mais longe. Com o prensado, os vasos saem (ele não faz nada no vaso)."""
        p = self.player
        if self.pondo():                                       # escolhendo o lugar do vaso
            d = {t: p.dist_to_tile(*t) for t in self.world.lugares_do_vaso(self.movendo)}
            perto = sorted((t for t in d if d[t] <= REACH), key=d.get)
            if perto:
                return perto
        smoke = self.tool_id == "prensado" and self.world.inv.prensado > 0
        near = sorted((min(p.dist_to_tile(c, r), p.dist_to_tile(*self.pl.cadeira) if (c, r) == self.pl.mesa else 99), (c, r))
                      for c, r in self.world.interactables())                # a cadeira também é o PC
        tiles = [t for d, t in near if d <= REACH and not (smoke and isinstance(self.world.object_at(*t), Pot))]
        pack = ["embalar"] if self.pl.mesa in tiles and embalar.can_pack(self.world)[0] else []
        pack += ["oleo"] if self.pl.mesa in tiles and oleo.pode_fazer(self.world)[0] else []
        marta = ["marta"] if self.near_door() and roteiro.pode_falar_marta(self.world) else []
        if self.near_door() and momentos.na_porta(self.world) and not self.world.pending_encounter:
            marta = ["abrir_porta"] + marta
        if self.near_door() and casa.pode_mudar(self.world):
            marta = ["mudar"] + marta
        if self.pl.cama[0] in tiles and self.mochila_na_cama():         # de noite a cama vem primeiro; de dia, a mochila
            tiles.insert(tiles.index(self.pl.cama[0]) + bool(roteiro.pode_dormir(self.world)[0]), "mochila")
        lixo = [t for t in quarto.alvos(self.world) if p.dist_to_tile(*t) <= REACH]
        moveis = [t for t in self.pl.moveis if self.pl.moveis[t] != "lixeira" and p.dist_to_tile(*t) <= REACH]
        if quarto.na_mao(self.world):                              # a cama não aparece duas vezes
            tiles = [t for t in tiles if t not in lixo]
        com_lixo = lixo if quarto.na_mao(self.world) else []       # com algo na mão, a lixeira vem primeiro
        if self.world.inv.agua <= 0 and self.world.inv.regador and self.pl.lugar("pia") in moveis:       # vazio: a pia primeiro
            moveis.remove(self.pl.lugar("pia"))
            com_lixo = com_lixo + [self.pl.lugar("pia")]
        bichos = [t for t in gatos.alvos(self.world) if p.dist_to_tile(*t) <= REACH]
        if bichos:
            tiles, moveis = [t for t in tiles if t not in bichos], [t for t in moveis if t not in bichos]
        return bichos + com_lixo + (["fumar"] if smoke else []) + marta + pack + tiles + ([] if quarto.na_mao(self.world) else lixo) + moveis \
            + (["interruptor"] if self.near_interruptor() else []) \
            + (["corredor"] if self.near_door() and "marta" not in marta and roteiro.pode_sair(self.world) else [])      # por último: ninguém sai sem querer

    def mochila_na_cama(self) -> bool:
        """Ele joga a mochila na cama ao chegar no dia 0, e ela fica lá."""
        if self.mochila_img is None or roteiro.etapa(self.world) == "intro":
            return False
        return self.chegada.mochila_na_cama if self.chegada else self.world.clock.dia > 0 or roteiro.has(self.world, "chegada")

    movendo: Pot | None = None                        # o vaso que ele pegou (R) para mudar de lugar

    def pondo(self) -> bool:
        return self.movendo is not None or self.tool_id == "vaso"

    def visita_marta(self) -> None:
        if roteiro.falar_marta(self.world):
            from game import encounters
            enc = encounters.build(self.world, self.world.pending_encounter)
            self.world.pending_encounter = None
            self._open_dialog(enc)

    def pegar_vaso(self) -> None:
        """R: pega o vaso mais perto para mudar de lugar; R de novo desiste."""
        if self.busy():
            return
        if self.movendo is not None:
            vaso, self.movendo = self.movendo, None
            if vaso.plant is None:                                     # R de novo num vaso sem planta: vai pro inventário
                self.float_at(self.world.guarda_vaso(vaso), self.player.x, self.player.y, 62)
                sons.play("mochila")
                self.tool, self.pick = "mao", None
            return
        perto = sorted((self.player.dist_to_tile(q.col, q.row), i) for i, q in enumerate(self.world.pots))
        if not perto or perto[0][0] > REACH:
            self.float_at("Chegue perto de um vaso", self.player.x, self.player.y, 52)
            return
        t = self.target()
        obj = self.world.object_at(*t) if t else None
        self.movendo, self.pick = obj if isinstance(obj, Pot) else self.world.pots[perto[0][1]], None
        self.float_at("Pegou o vaso: escolha o lugar" + ("" if self.movendo.plant else " ou R para guardar"), self.player.x, self.player.y, 62)

    def mexer_janela(self) -> None:
        if self.near_window() and not self.busy():
            self.float_at(self.world.mexe_janela(), self.player.x, self.player.y, 62)
            sons.play("mochila")

    MESA = {"embalar": "Embalar", "oleo": f"Fazer óleo ({OLEO_GRAMS} g)"}

    ACOES = {**MESA, "fumar": "Dichavar e fumar", "marta": "Levar o óleo pra Dona Marta", "corredor": "Ir pro corredor", "mudar": "Mudar para o apê novo", "mochila": "Abrir a mochila",
             "abrir_porta": "Abrir a porta", "interruptor": "Acender a luz"}

    def lista_de_acoes(self) -> list[tuple]:
        """[(opção, texto)] de tudo o que dá para fazer daqui, para escolher na roda. Vazia com uma só, ocupado ou
        escolhendo o lugar de um vaso (aí são todos iguais)."""
        if self.busy() or self.pondo():
            return []
        out = [(o, self.nome_da_acao(o) if isinstance(o, str) else self.action_label(o) or "Olhar") for o in self.options()]
        return out if len(out) > 1 else []

    def nome_da_acao(self, o: str) -> str | None:
        return "Apagar a luz" if o == "interruptor" and self.world.luz_acesa else self.ACOES.get(o)

    def para_olhar(self) -> str | None:
        """O que o Q inspeciona daqui na missão do dia 2: "prensado" (na mão, ou o saco vazio na mesa) ou "cama"."""
        p, w = self.player, self.world
        perto = lambda t: p.dist_to_tile(*t) <= REACH
        if roteiro.pode_inspecionar(w, "prensado") and (
                self.tool_id == "prensado" if w.inv.prensado > 0 else perto(self.pl.mesa)):
            return "prensado"
        if roteiro.pode_inspecionar(w, "cama") and perto(self.pl.cama[0]):
            return "cama"
        return None

    def selected(self):
        """O alvo atual: o tile sob o mouse (se der para usar), senão o escolhido na roda, senão o primeiro."""
        opts = self.options()
        if self.mouse_tile in opts:
            return self.mouse_tile
        if self.pick in opts:
            return self.pick
        return opts[0] if opts else None

    roda_tile: tuple[int, int] | None = None          # onde o mouse estava quando a roda escolheu

    def cycle_target(self, step: int) -> None:
        """Roda do mouse: passa para o próximo alvo (vaso, PC, fumar...)."""
        opts = self.options()
        if len(opts) < 2:
            return
        cur = self.selected()
        self.mouse_tile, self.roda_tile = None, self.mouse_tile or self.roda_tile      # manda até o mouse ir para outro tile
        self.pick = opts[(opts.index(cur) + step) % len(opts)]

    def target(self) -> tuple[int, int] | None:
        """O tile que a ação vai atingir (None quando nada está ao alcance ou o escolhido é fumar)."""
        sel = self.selected()
        return sel if isinstance(sel, tuple) else None

    @property
    def tool_id(self) -> str:
        """O item na mão; slot vazio (o item acabou ou ainda não tem) funciona como a mão."""
        return self.tool if self.tool in ui.visible_tool_ids(self.world) else "mao"

    def select_slot(self, i: int) -> None:
        ids = ui.barra(self.world)
        if 0 <= i < len(ids):
            self.tool, self.slot = ids[i], i

    slot = 0                                          # o slot escolhido (a flor pode ocupar vários)

    def slot_na_mao(self) -> int:
        ids = ui.barra(self.world)
        if ids[self.slot] != self.tool:               # o item mudou de slot, ou a mão pegou outro sozinha
            self.slot = ids.index(self.tool) if self.tool in ids else self.slot
        return self.slot

    def smoke_aim(self) -> bool:
        """O alvo escolhido é fumar o prensado."""
        return self.selected() == "fumar"

    def act(self) -> None:
        if self.door is not None and self.door[0] in ("batendo", "abrindo"):   # alguém já está entrando
            return
        if self.busy():
            return
        if self.smoke_aim():
            self.start_smoke()
            return
        if self.selected() in ("marta", "corredor"):
            self.held.clear()
            from game.corredor import CorredorScene
            sons.play("trinco")
            if despejo.feito(self.world):                       # ela continua no prédio antigo: ele vai de ônibus
                from game.historia import TransicaoScene, desenho_da_transicao
                self.game.push(TransicaoScene(self.game, "Dois ônibus até a Dona Marta...", self.visita_marta,
                                               desenho_da_transicao(self.world, 3)))
                return
            self.game.push(CorredorScene(self.game, self))  # ele vai a pé até a porta dela
            return
        if self.selected() == "mudar":
            self.mudar_de_casa()
            return
        if self.selected() == "interruptor":
            self.world.mexe_luz()
            sons.play("interruptor")
            return
        if self.selected() == "abrir_porta":
            self.held.clear()
            self.ele_abriu = momentos.abrir_porta(self.world)
            return
        if self.selected() == "mochila":
            from game.despensa import MochilaScene
            self.held.clear()
            sons.play("mochila")
            self.game.push(MochilaScene(self.game, self))
            return
        if self.selected() == "oleo":
            self.held.clear()
            from game import cenas_vivas
            from game.historia import TransicaoScene, desenho_da_transicao
            if "oleo" not in self.world.stats.get("vivas_vistas", []) and cenas_vivas.tem_arte("oleo"):      # a primeira é a cena do químico
                self.world.stats.setdefault("vivas_vistas", []).append("oleo")
                self.game.push(cenas_vivas.CenaViva(self.game, "oleo", lambda: self.say(oleo.fazer(self.world))))
                return
            self.game.push(TransicaoScene(self.game, "Fazendo o óleo...", lambda: self.say(oleo.fazer(self.world)),
                                           desenho_da_transicao(self.world, 2)))
            return
        if self.selected() == "embalar":
            self.held.clear()
            self.game.push(embalar.EmbalarScene(self.game, self))
            return
        t = self.target()
        if t is None:
            self.float_at("Chegue mais perto", self.player.x, self.player.y, 52)
            return
        obj = self.world.object_at(*t)
        cx, cy = t[0] + 0.5, t[1] + 0.5
        if gatos.em(self.world, t):
            sons.play("miau")
            self.pick = None
            self.pensar([gatos.pegar(self.world, t)])
            return
        if quarto.rotulo(self.world, t):
            if t == self.pl.lugar("pia") and quarto.lava_louca(self.world):
                tarefas.fazer(self.world, "louca")
                self.na_bancada(t, "louca" if "louca" in self.sprites.actions else "mexer", gestos.duracao(gestos.LOUCA),
                                lambda: self.respira(lambda: self.pensar([tarefas.LOUCA_FALA])))
                return
            if t == self.pl.lugar("fogareiro") and tarefas.pode_cafe(self.world):
                falas = tarefas.tomar_cafe(self.world)

                def tomou() -> None:
                    self.float_at("Café: hoje ele anda mais rápido", cx, cy, 62)
                    if falas:
                        self.respira(lambda: self.pensar(falas))
                self.na_bancada(t, "cafe" if "cafe" in self.sprites.actions else "mexer", gestos.duracao(gestos.CAFE), tomou)
                return
            if t == self.pl.lugar("pia") and quarto.pode_encher(self.world):
                self.float_at(quarto.encher(self.world), cx, cy, 62)
                self.na_bancada(t, "encher", 2.0)
                self.tool, self.pick = "regador", None
                return
            if t == self.pl.lugar("despensa"):
                from game.despensa import DespensaScene
                self.held.clear()
                self.game.push(DespensaScene(self.game, self))
                return
            if isinstance(obj, str) and not (quarto.na_mao(self.world) and t == quarto.destino(self.world)):
                self.pensar(quarto.falas_do_movel(self.world, t))
                return
            po = quarto.po_em(self.world, t)
            if po:
                self.pick = None
                longe = gestos.PALHA / TILE_W                              # do lado que couber, com a palha caindo no montinho
                if self.world.bate(cx - longe, cy + longe) and not self.world.bate(cx + longe, cy - longe):
                    longe = -longe
                self.na_bancada(t, "varrer" if "varrer" in self.sprites.actions else "mexer", gestos.duracao(gestos.VARRER),
                                lambda: self.float_at(quarto.varrer(self.world, po), cx, cy, 40), pe=(cx - longe, cy + longe))
                return
            flip = self._foot(cx, cy)[0] < self._foot(self.player.x, self.player.y)[0]
            peca = quarto.na_mao(self.world)
            msg = quarto.jogar(self.world) if obj else quarto.pegar(self.world, t)
            self.float_at(msg, cx, cy, 62)
            self.pick = None
            if not obj and msg and "pegar" in self.sprites.actions:
                self.play("pegar", flip=flip)                       # a peça só sai do chão no fim do gesto
            elif obj and peca in self.sujeira:
                x, y = self._foot(self.player.x, self.player.y)
                self.voa = [peca, 0.0, (x, y - 22 - self.sujeira[peca][0].get_height() // 2), t]
                self.player.facing = "o" if flip else "l"
            else:
                sons.play("mochila")
            return
        if obj is None and self.movendo is not None:
            self.float_at(self.world.muda_vaso(self.movendo, *t), cx, cy, 62)
            sons.play("mochila")
            self.movendo = self.pick = None
            self._unstick()
            return
        if obj is None and self.tool_id == "vaso":
            msg = self.world.por_vaso(*t)
            self.float_at(msg, cx, cy, 62)
            sons.play(sons.for_message(msg))
            self.pick = None
            self._unstick()
            if self.world.inv.terra + self.world.inv.super_solo > 0:
                self.tool = inventario.qual_terra(self.world)
            return
        if obj == "pc":
            self.held.clear()
            if self.chair_seated:                          # senta, vira pro PC e aí abre a tela
                self.sit = ["sentando", 0.0]
                self.player.moving = False
            else:
                self._open_pc()
        elif obj == "cama":
            self.held.clear()
            w = self.world
            ok, why = roteiro.pode_dormir(w)
            if not ok:
                self.float_at(why, cx, cy, 46)
                return
            from game.historia import DormirScene, TransicaoScene

            def acorda() -> None:
                dia = self.world.clock.day
                msg = roteiro.dormir(self.world)
                if self.world.clock.day == dia and self.world.clock.hour > 8:
                    self.say(msg)                              # não dormiu: diz por quê
                noite.texto = momentos.bom_dia(self.world)
                self.salvar_ao_acordar = self.world.clock.day != dia
                from game import demo
                if roteiro.cena_atual(self.world) == "demissao":
                    noite.texto = "Segunda-feira"                # a cena começa às 4h50: nada de quarto nem relógio antes
                    noite.depois = lambda: self.update(0.0)
                elif demo.over(self.world) or despejo.devido(self.world):
                    noite.depois = lambda: self.update(0.0)
                elif self.salvar_ao_acordar:
                    from game import cenas_vivas, sonho
                    if sonho.e_hoje(self.world):                 # no escuro, por cima da noite: quando acaba, o dia clareia
                        self.world.stats["sonho"] = "visto"
                        self.game.push(cenas_vivas.CenaViva(self.game, "sonho"))
            self.world.stats["luz_teto"] = False                     # ele apaga a luz para dormir
            noite = DormirScene(self.game, self, acorda) if self._dormindo_arte() else TransicaoScene(self.game, "Zzz...", acorda)
            noite.SECONDS = 3.2 if roteiro.etapa(self.world) == "dormir2" else 2.6      # dá para ler o dia que nasceu
            self.game.push(noite)
        elif isinstance(obj, Pot):
            pronta = obj.plant is not None and obj.plant.harvestable and self.world.inv.tesoura
            if pronta and self.tool_id == "mao":
                self.tool = "tesoura"                          # a mão pega a tesoura sozinha
            if pronta and self.tool_id == "tesoura" and roteiro.etapa(self.world) == "colher2" \
                    and not roteiro.has(self.world, "ponto1"):
                self._olhar_planta(obj)                        # 1ª colheita: antes de cortar, vê o ponto na lupa
                return
            from game import poda
            if pronta and self.tool_id == "tesoura" and poda.e_a_primeira(self.world, obj):      # bud por bud, na mão
                self.held.clear()
                self.game.push(poda.PodaScene(self.game, self, obj, lambda: self._usa_no_vaso(obj, t)))
                return
            self._usa_no_vaso(obj, t)

    def _usa_no_vaso(self, pot, t) -> None:
        """A ferramenta da mão no vaso, com o gesto."""
        cx, cy = t[0] + 0.5, t[1] + 0.5
        msg = self.world.use_tool(self.tool_id, pot)
        self.float_at(msg, cx, cy, 62)
        gesture = next((g for pre, g in TOOL_GESTURES if msg.startswith(pre)), None)
        if gesture not in self.sprites.actions:                     # com gesto, o som sai na batida certa (game/gestos.py)
            sons.play(sons.for_message(msg))
        if gesture:
            left = self._foot(cx, cy)[0] < self._foot(self.player.x, self.player.y)[0]
            self.play(gesture, flip=left)
            self._encosta_no_vaso(t)

    dormindo: tuple | None = None                     # (segundos deitado, já é de manhã): ele está na cama, não em pé
    salvar_ao_acordar = False                         # o dia virou: salva no 1º quadro de volta ao quarto
    SIT_SECONDS = 0.45                                # sentado antes de a tela do PC abrir
    STAND_SECONDS = 0.35                              # ainda sentado depois de fechar o PC

    def _open_pc(self) -> None:
        from game.pc import PCScene
        self.game.push(PCScene(self.game, self))

    def _sit_step(self, dt: float) -> bool:
        """Sentando no PC. True enquanto segura o jogo; quando o PC fecha, levanta."""
        if self.sit is None:
            return False
        phase, t = self.sit
        if phase == "no_pc":                              # o PC fechou: fica sentado um instante
            self.sit = ["levantando", 0.0]
            return True
        t += dt
        if phase == "sentando" and t >= self.SIT_SECONDS:
            self.sit = ["no_pc", 0.0]
            self._open_pc()
        elif phase == "levantando" and t >= self.STAND_SECONDS:
            self.sit = None
            self.player.facing = "s"
            return False
        else:
            self.sit[1] = t
        return True

    vasos_antes = 99                                  # vasos no inventário quando a conversa na porta começou
    DOOR_STEP = 0.16                                  # segundos por quadro da porta

    def _open_dialog(self, enc) -> None:
        from game.dialogo import DialogScene
        self.limpar_avisos()
        self.vasos_antes = self.world.inv.vasos
        self.game.push(DialogScene(self.game, self, enc))

    def _door_step(self, dt: float) -> bool:
        """Anda a porta. True enquanto ela segura o jogo (abrindo antes da conversa)."""
        phase, t, enc = self.door
        last = len(self.door_imgs) - 1
        if phase == "batendo":                           # TOC TOC, cada um com o seu som, e só depois a porta abre
            from game.dialogo import KNOCK_SECONDS, TOCS
            for quando in TOCS:
                if t < quando <= t + dt:
                    sons.play("porta")
            self.door[1] = t + dt
            if self.door[1] >= KNOCK_SECONDS:
                self.door = ["abrindo", 0.0, enc]
                sons.play("trinco")
            return True
        if phase == "abrindo":
            t += dt
            if t >= self.DOOR_STEP * (last + 1.5):        # aberta e um respiro: começa a conversa
                self.door = ["aberta", 0.0, None]
                if enc is not None:                       # None: é o próprio Ronnie chegando (game/chegada.py)
                    self._open_dialog(enc)
            else:
                self.door[1] = t
            return True
        if phase == "aberta":                             # a conversa acabou: fecha
            if self.chegada is not None and self.chegada.segura_porta():
                return False
            self.door = ["fechando", 0.0, None]
            if self.world.inv.vasos > self.vasos_antes:
                self.tool = "vaso"                        # chegou um vaso: já na mão, é só escolher o lugar
            roteiro.check(self.world)                     # a conversa pode ter cumprido a missão
            return False
        self.door[1] = t + dt
        if self.door[1] >= self.DOOR_STEP * last:
            self.door = None
        return False

    def door_frame(self) -> int:
        if self.door is None or not self.door_imgs:
            return 0
        phase, t, _ = self.door
        last = len(self.door_imgs) - 1
        if phase == "aberta":
            return last
        if phase == "batendo":
            return 0
        k = min(last, int(t / self.DOOR_STEP))
        return k if phase == "abrindo" else max(0, last - 1 - k)

    def busy(self) -> bool:
        return self.smoke_t >= 0 or self.action is not None or self.sit is not None or self.walk_to is not None or self.bancada_t is not None \
            or self.chegada is not None or self.dormindo is not None or self.respiro is not None

    bancada_t: list | None = None         # [tile, gesto, duração, no fim, segundos andando, onde pisa]: indo até a pia, o fogão ou o pó
    usando: tuple | None = None           # o tile da bancada em uso enquanto o gesto toca

    PASSO = 0.25                          # o passo até o vaso, por mais longe que ele esteja, cabe nisto
    passo: list | None = None             # [onde pisa, velocidade, segundos, teclas que já estavam apertadas, tile]
    perto_de: tuple | None = None         # (tile, x, y): o vaso em que acabou de mexer continua sendo o alvo até ele sair dali

    def lado_do_vaso(self, tile) -> tuple[float, float, bool] | None:
        """Onde pisar para a água cair dentro do vaso: atrás dele, à esquerda ou à direita, o lado mais perto.
        Devolve (x, y, virado para a esquerda). Contra a parede, encosta mais; sem lugar nenhum, None."""
        w, p = self.world, self.player
        for sobe in (30, 22, 14):                                        # px acima do pé do vaso: a boca dele fica a 30
            livres = []
            for lado in (-1, 1):
                a, b = lado * gestos.ALCANCE / (TILE_W / 2), -sobe / (TILE_H / 2)
                x, y = tile[0] + 0.5 + (a + b) / 2, tile[1] + 0.5 + (b - a) / 2
                if not w.bate(x, y):
                    livres.append((math.dist((x, y), (p.x, p.y)), x, y, lado > 0))
            if livres:
                return min(livres)[1:]
        return None

    def _encosta_no_vaso(self, tile) -> None:
        """Antes do gesto, um passo rápido até o lado do vaso. O efeito no mundo já aconteceu: só o desenho espera."""
        alvo = self.lado_do_vaso(tile)
        if alvo is None or self.action is None:
            return
        x, y, flip = alvo
        d = math.dist((x, y), (self.player.x, self.player.y))
        self.action[3] = flip
        self.passo = [(x, y), max(PLAYER_SPEED, d / (self.PASSO - 0.04)), 0.0, set(self.held), tile]

    def _passo_step(self, dt: float) -> None:
        (x, y), vel, t, teclas, tile = self.passo
        self.passo[2] += dt
        p = self.player
        chegou = self.andar_para(x, y, vel, dt)
        if not chegou and t + dt < self.PASSO and not (self.held - teclas):      # tecla nova: faz dali mesmo
            return
        p.moving, p.anim_t = False, 0.0
        vaso, ele = self._foot(tile[0] + 0.5, tile[1] + 0.5)[0], self._foot(p.x, p.y)[0]
        if self.action and abs(vaso - ele) > 4:                          # parou no caminho: vira para onde o vaso está
            self.action[3] = vaso < ele
        self.pick, self.perto_de, self.passo = tile, (tile, p.x, p.y), None

    RESPIRO = 0.35
    respiro: list | None = None           # [segundos que faltam, o que vem]: parado um instante entre o gesto e o pensamento

    def respira(self, depois) -> None:
        self.respiro = [self.RESPIRO, depois]

    def na_bancada(self, tile, gesto: str, dur: float, fim=None, pe=None) -> None:
        """Dá os passos que faltam até a bancada (ou até `pe`, no chão do quarto), faz o gesto virado para ela e chama fim()."""
        self.held.clear()
        self.bancada_t = [tile, gesto, dur, fim, 0.0, pe]

    def na_parede_dir(self, tile) -> bool:
        """O móvel encosta na parede da direita: ele usa virado para o outro lado."""
        return self.pl.espelhada and tile[1] == 0

    def _bancada_step(self, dt: float) -> None:
        tile, gesto, dur, fim, t, pe = self.bancada_t
        if self.usando is None:
            self.bancada_t[4] += dt
            if not self.andar_para(*(pe or self.pl.frente(tile)), PLAYER_SPEED, dt) and t < 0.9:     # vaso no caminho: faz dali mesmo
                return
            self.usando = tile
            lado = self._foot(self.player.x, self.player.y)[0] > self._foot(tile[0] + 0.5, tile[1] + 0.5)[0]
            self.play(gesto, flip=lado if pe else not self.na_parede_dir(tile), dur=dur)
            if tile == self.pl.lugar("pia"):
                sons.play("rega")
            return
        if self.action is not None:
            self._gesto_step(dt)
            if tile == self.pl.lugar("fogareiro") and self.fogo_aceso() and self.panela and self._rnd.random() < dt * 12:
                self.fx.solta("vapor", self.panela[0] + self._rnd.uniform(-5, 5), self.panela[1], vy=-20, abre=4)
            if self.action[1] < self.action[2]:
                return
        flip = bool(self.action and self.action[3])
        self.action = self.usando = self.bancada_t = None
        if pe:
            self.player.facing = "o" if flip else "l"
        else:
            self.player.facing = "n" if self.na_parede_dir(tile) else "o"
        if fim:
            fim()

    panela: tuple | None = None           # a boca da panela na tela

    def fogo_aceso(self) -> bool:
        if self.usando != self.pl.lugar("fogareiro") or self.action is None:
            return False
        return self.action[0] != "cafe" or gestos.CAFE[gestos.batida(gestos.CAFE, self.action[1])[0]].faz == "fogo"

    def _gesto_step(self, dt: float) -> None:
        """Anda o gesto; o que tem tabela (gestos.GESTOS) toca o som e solta as partículas de cada batida."""
        nome, antes, _dur, flip = self.action
        self.action[1] = agora = antes + dt
        tabela = gestos.GESTOS.get(nome)
        if not tabela:
            return
        i = gestos.batida(tabela, agora)[0]
        if tabela[i].faz == "bebe" and self._rnd.random() < dt * 5:
            x, y = self._foot(self.player.x, self.player.y)
            self.fx.solta("vapor", x + (-11 if flip else 11), y - 66, vy=-16, escala=0.6)
        if i == gestos.batida(tabela, antes)[0] and antes > 0:
            return
        b = tabela[i]
        if b.som:
            sons.play(b.som)
        lado = -1 if flip else 1
        x, y = self._foot(self.player.x, self.player.y)
        if b.faz == "esfrega":
            self.fx.solta("espuma", x + lado * 20, y - 44, lado * 4, -10, n=2, abre=14)
        elif b.faz == "enxagua":
            self.fx.solta("gota", x + lado * 28, y - 46, lado * 6, -20, n=5, abre=24)
        elif b.faz == "respinga" and self.perto_de:                # a água batendo na terra do vaso
            c, r = self.perto_de[0]
            x, y = self._foot(c + 0.5, r + 0.5)
            self.fx.solta("gota", x, y - gestos.BOCA_DO_VASO, 0, -24, n=3, abre=26)
        elif b.faz in ("corta", "terra") and self.perto_de:        # a folha que cai da tesoura, a terra que pula
            c, r = self.perto_de[0]
            x, y = self._foot(c + 0.5, r + 0.5)
            corta = b.faz == "corta"
            self.fx.solta("folha" if corta else "grao", x, y - gestos.BOCA_DO_VASO - (24 if corta else 0), 0, -40, n=5 if corta else 4, abre=30)
        elif b.faz == "contato":                                   # a palha empurra a sujeira: o pó sai dela
            self.fx.solta("po", x + lado * (gestos.PALHA + 6), y - 3, lado * 26, -14, n=4, abre=12)
            self.fx.solta("grao", x + lado * (gestos.PALHA + 8), y - 3, lado * 34, -52, n=3, abre=16)

    def play(self, name: str, flip: bool | None = None, dur: float | None = None) -> None:
        """Toca um gesto do Ronnie (se a arte existir). Durante o gesto ele não anda."""
        frames = self.sprites.actions.get(name)
        if not frames:
            return
        if flip is None:
            flip = self.player.facing == "o"
        if name in gestos.GESTOS:
            dur = gestos.duracao(gestos.GESTOS[name])
        self.action = [name, 0.0, dur or GESTURE_SECONDS * min(2, len(frames)), flip]
        self.player.moving = False

    def inspect(self) -> None:
        """Abre a tela de inspeção da planta destacada."""
        if self.busy():
            return
        w = self.world
        olhar = self.para_olhar()
        if olhar is not None and not (self.near_window() and roteiro.pode_inspecionar(w, "janela")):
            self.held.clear()
            self.pensar(roteiro.inspecionar(w, olhar), img="cama_desarrumada" if olhar == "cama" else "_")
            return
        if self.near_window():                    # encostado na janela: Q é a janela (o vaso se olha de outro lado)
            from game.janela import WindowScene
            self.held.clear()
            if roteiro.pode_inspecionar(w, "janela"):
                w.stats["janela_fechada"] = False               # para ver a vista, ele abre
                falas = roteiro.inspecionar(w, "janela")
            else:
                falas = None if w.janela_fechada else momentos.olhar_janela(w)
            self.game.push(WindowScene(self.game, self, falas))
            return
        t = self.target()
        obj = self.world.object_at(*t) if t else None
        if not isinstance(obj, Pot) or obj.plant is None:     # alvo é outra coisa (PC, fumar): a planta mais perto
            p = self.player
            pots = sorted((p.dist_to_tile(q.col, q.row), i) for i, q in enumerate(self.world.pots)
                          if q.plant and p.dist_to_tile(q.col, q.row) <= REACH)
            obj = self.world.pots[pots[0][1]] if pots else None
        if obj is None:
            self.float_at("Chegue perto de uma planta ou da janela", self.player.x, self.player.y, 52)
            return
        self._olhar_planta(obj)

    def _olhar_planta(self, pot) -> None:
        from game.inspecao import InspectScene
        w, depois = self.world, None
        if tarefas.fazer(w, "foto"):
            self.float_at("Foto enviada pro Antonio", self.player.x, self.player.y, 62)
        self.held.clear()
        if pot.plant.stage == "floracao":
            roteiro.flag(w, "lupa1")                       # o tutorial do dia 1 pede uma olhada na lupa
        if pot.plant.harvestable and roteiro.etapa(w) == "colher2" and not roteiro.has(w, "ponto1"):
            roteiro.flag(w, "ponto1")
            depois = lambda: self.pensar(["Âmbar. Esse é o ponto. Agora é cortar."])
        self.game.push(InspectScene(self.game, self, pot, depois))

    WINDOW_NEAR = 1.0                                 # até onde (em tiles, a partir da parede) dá para olhar a janela
    DOOR_NEAR = 1.2                                   # até onde dá para usar a porta (parede da esquerda)

    def near_door(self) -> bool:
        """Encostado na parede da porta: na primeira coluna de tiles, na frente do pedaço da porta."""
        p = self.player
        return p.x <= self.DOOR_NEAR and self.pl.porta - 0.4 <= p.y <= self.pl.porta + 1.4

    def near_interruptor(self) -> bool:
        """Ao alcance do interruptor, do lado da porta."""
        p = self.player
        return p.x <= 1.6 and abs(p.y - luz.lugar_do_interruptor(self.pl)) <= 0.8

    def near_window(self) -> bool:
        """Encostado na parede da janela: na faixa da primeira fileira de tiles, embaixo dos 2 pedaços dela."""
        p = self.player
        colado = any(q.plant and p.dist_to_tile(q.col, q.row) <= 0.7 for q in self.world.pots)     # Q é da planta
        return p.y <= self.WINDOW_NEAR and self.pl.janela - 0.1 <= p.x <= self.pl.janela + 2.1 and not colado

    def action_label(self, t: tuple[int, int]) -> str:
        """Texto da dica [E] para o alvo atual com a ferramenta na mão."""
        obj = self.world.object_at(*t)
        bicho = gatos.em(self.world, t)
        if bicho:
            return f"Pegar {'a' if bicho == 'farofa' else 'o'} {gatos.GATOS[bicho][1]}"
        if obj == "pc":
            return "Ligar o PC"
        if obj == "cama" and not quarto.rotulo(self.world, t):
            return "Dormir" if roteiro.pode_dormir(self.world)[0] else "Cama"
        if quarto.rotulo(self.world, t):
            return quarto.rotulo(self.world, t)
        if obj is None and self.pondo():
            return "Pôr o vaso aqui"
        if not isinstance(obj, Pot):
            return ""
        tool, pl = self.tool_id, obj.plant
        if tool in inventario.TERRAS:
            return "Vaso ocupado" if pl else "Já tem terra" if obj.soil else "Colocar terra"
        if tool in inventario.LAMPADAS:
            nome = LAMPS[inventario.LAMPADAS[tool]]["nome"]
            return f"Já tem {nome}" if obj.lamp == inventario.LAMPADAS[tool] else f"Pôr a {nome} neste vaso"
        if not obj.soil:
            return "Vaso sem terra: use a terra"
        if tool.startswith("semente:"):
            return "Vaso ocupado" if pl else f"Plantar {GENETICS[tool.split(':', 1)[1]]['nome']}"
        if pl is None:
            return "Vaso vazio: escolha uma semente"
        if tool == "saco":
            return "Saco grande: guarde pra colheita"
        if tool == "tesoura" and not pl.alive:
            return "Planta morta: use a mão"
        if tool in ("mao", "tesoura"):
            if pl.harvestable:
                return "Colher" if self.world.inv.tesoura else "Pronta: precisa de tesoura"
            return "Limpar vaso" if not pl.alive else "Ainda crescendo"
        if not pl.alive:
            return "Planta morta: use a mão"
        return "Regar" if tool == "regador" else ""

    # ---------- eventos ----------
    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            self.manias.corta()
            if self.show_help and ev.key in (pygame.K_ESCAPE, pygame.K_e, pygame.K_q, pygame.K_RETURN, pygame.K_SPACE):
                self.show_help = False                      # a folha dos controles cobre a tela: fechar vem primeiro
                return
            if ev.key in MOVE_KEYS:
                self.held.add(MOVE_KEYS[ev.key])
            elif ev.key < 128 and chr(ev.key) in ui.TECLAS:
                self.select_slot(ui.TECLAS.index(chr(ev.key)))
            elif ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.act()
            elif ev.key == pygame.K_q:
                self.inspect()
            elif ev.key == pygame.K_r:
                self.pegar_vaso()
            elif ev.key == pygame.K_f:
                self.mexer_janela()
            elif ev.key == pygame.K_h:
                self.show_help = not self.show_help
            elif ev.key == pygame.K_g:
                off = not self.world.stats.get("guia_off")
                self.world.stats["guia_off"] = off
                self.say("Guia escondido (G mostra)" if off else "Guia ligado")
            elif ev.key == pygame.K_m:
                on = self.game.music.toggle()
                name = self.game.music.current
                self.say(("Música: " + name.stem) if on and name else "Música ligada"
                         if on else "Música desligada")
            elif ev.key == pygame.K_n:
                name = self.game.music.next()
                self.say(f"Música: {name}" if name else "Música desligada (M liga)" if not self.game.music.on else "Sem música")
            elif ev.key == pygame.K_F2:
                self.speed_i = (self.speed_i + 1) % len(SPEEDS)
                self.say(f"Velocidade do tempo x{self.speed}")
            elif ev.key == pygame.K_F5:
                if not savefile.da_para_salvar(self.game):          # quem está batendo na porta não fica no save
                    self.say("Agora não dá pra salvar")
                    return
                self.sync_world()
                p = savefile.save(self.world, savefile.DEFAULT)
                self.say(f"Jogo salvo ({p.name})")
            elif ev.key == pygame.K_F9:
                w = savefile.load(savefile.DEFAULT)
                if w:
                    self.set_world(w)
                    self.say("Jogo carregado")
                else:
                    self.say("Nenhum save encontrado")
            elif ev.key == pygame.K_ESCAPE:
                self.held.clear()
                self.game.abrir_menu(pausa=True)
        elif ev.type == pygame.KEYUP and ev.key in MOVE_KEYS:
            self.held.discard(MOVE_KEYS[ev.key])
        elif ev.type == pygame.MOUSEMOTION:
            tile = self.no_pc_pela_cadeira(self.tile_under(ev.pos))
            if tile != self.roda_tile:                         # uma tremida no mesmo lugar não desfaz a escolha da roda
                self.mouse_tile, self.roda_tile = tile, None
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            tile = self.no_pc_pela_cadeira(self.tile_under(ev.pos))
            if tile != self.roda_tile:
                self.mouse_tile, self.roda_tile = tile, None
            self.act()
        elif ev.type == pygame.MOUSEWHEEL:
            self.cycle_target(-ev.y)

    def no_pc_pela_cadeira(self, tile):
        return self.pl.mesa if tile == self.pl.cadeira else tile

    def tile_under(self, pos) -> tuple[int, int] | None:
        x, y = self.game.to_world(pos)
        gx, gy = screen_to_grid(x - self.camera.ox, y - self.camera.oy)
        c, r = int(gx // 1), int(gy // 1)
        return (c, r) if self.world.inside(c, r) else None

    def sync_world(self) -> None:
        self.world.player_pos = [self.player.x, self.player.y]

    # ---------- atualização ----------
    def _unstick(self) -> None:
        """Um vaso chegou pelo correio no tile em que o Ronnie estava: tira ele de dentro (senão não anda mais)."""
        p, w = self.player, self.world
        if not w.bate(p.x, p.y):
            return
        spots = [(c + 0.5, r + 0.5) for c in range(-1, 2) for r in range(-1, 2)]
        spots = [(math.floor(p.x) + dx, math.floor(p.y) + dy) for dx, dy in spots]
        free = [s for s in spots if not w.bate(*s)]
        if free:
            p.x, p.y = min(free, key=lambda s: math.dist(s, (p.x, p.y)))

    def _dinheiro_step(self, dt: float) -> None:
        real = self.world.inv.money
        dif = real - self.dinheiro_mostrado
        mudou = real - self.dinheiro_visto
        if abs(mudou) >= 0.5:                                          # um pulso por mudança, com a cor dela
            self.dinheiro_pulso = 0.4 if mudou > 0 else -0.4
        self.dinheiro_visto = real
        if abs(dif) >= 0.5:
            self.dinheiro_mostrado += dif * min(1.0, dt * 9)           # ~0,4 s até chegar
        else:
            self.dinheiro_mostrado = real
        if self.dinheiro_pulso:
            s = 1 if self.dinheiro_pulso > 0 else -1
            self.dinheiro_pulso = s * max(0.0, abs(self.dinheiro_pulso) - dt)

    FASE_AVISO = {"muda": "Brotou!", "vegetativo": "Vegetativo: agora ela estica", "floracao": "Floração!",
                  "pronta": "Pronta pra colher!"}

    def _fases_step(self, dt: float) -> None:
        """A planta mudou de fase: brilho no vaso, um som baixo e o nome da fase subindo (sentir o progresso)."""
        for b in self.brilhos:
            b[2] += dt
        self.brilhos = [b for b in self.brilhos if b[2] < 1.2]
        agora, tocou = {}, False
        for p in self.world.pots:
            if not p.plant:
                continue
            k = (p.col, p.row)
            st = agora[k] = p.plant.stage
            antes = self._fases.get(k)
            if antes is not None and antes != st and st in self.FASE_AVISO:
                forte = 2.0 if st == "pronta" else 1.0
                self.brilhos.append([p.col + 0.5, p.row + 0.5, 0.0, forte])
                self.float_at(self.FASE_AVISO[st], p.col + 0.5, p.row + 0.5, 62)
                if not tocou:                                             # vários vasos juntos: um som só
                    sons.play("brota")
                    tocou = True
        self._fases = agora
        n = self.world.stats.get("colheitas", 0)
        if n > self._colheitas_vistas == 0:                               # a 1ª colheita da vida: comemora
            self.festa = True
        self._colheitas_vistas = n
        if self.festa and self.action is None:                            # depois do gesto de colher
            self.festa = False
            self.play("comemora", dur=1.4)
            sons.play("meta")
            self.avisar("Primeira colheita! Agora é vender.", "meta")

    def _draw_brilhos(self, surf) -> None:
        cam = self.camera
        for gx, gy, idade, forte in self.brilhos:
            x, y = cam.to_screen(gx, gy)
            p = idade / 1.2
            n = int(6 * forte)
            if p > 0.85:
                continue
            for i in range(n):
                ang = i / n * math.tau + idade * (1.5 if ui.MOVIMENTO else 0)
                raio = (10 + 26 * p) * (1 + 0.3 * (i % 2))
                sx = x + math.cos(ang) * raio
                sy = y - 40 - math.sin(ang) * raio * 0.6 - (18 * p if ui.MOVIMENTO else 0)
                a = 1 - p
                braco = 4 if i % 3 == 0 else 3                     # estrelinha de 4 pontas, contorno escuro
                cx, cy = round(sx), round(sy)
                sombra = (40, 28, 10)
                for dx, dy, w_, h_ in ((-braco, -1, braco * 2 + 1, 3), (-1, -braco, 3, braco * 2 + 1)):
                    pygame.draw.rect(surf, sombra, (cx + dx, cy + dy, w_, h_))
                cor = (255, 226, 120) if i % 2 else (255, 250, 220)
                cor = tuple(int(c * (0.35 + 0.65 * a)) for c in cor)
                pygame.draw.rect(surf, cor, (cx - braco + 1, cy, braco * 2 - 1, 1))
                pygame.draw.rect(surf, cor, (cx, cy - braco + 1, 1, braco * 2 - 1))
                pygame.draw.rect(surf, (255, 255, 255), (cx, cy, 1, 1))

    def update(self, dt: float) -> None:
        self.t += dt
        self.manias.update(dt, not self.busy() and not self.player.moving and not self.held and self.door is None)
        if self._minuto() - self.visto > 30:                 # dormiu ou passou horas em outra tela: o que subia aqui já é velho
            self.floaters = [f for f in self.floaters if f.age == 0]
        self._dinheiro_step(dt)
        self._fases_step(dt)
        if self.salvar_ao_acordar and self.game.scenes[-1] is self:
            self.salvar_ao_acordar = False
            if savefile.auto(self.game):
                self.avisar("Jogo salvo")
        pots, hora, na_mao = len(self.world.pots), self.world.abs_hour, self.world.inv.vasos
        self.world.update(dt, self.speed)
        self.visto = self._minuto()
        if self.world.clock.dia >= 1 and self.world.clock.hour >= 19 and not self.world.luz_acesa and not self.world.stats.get("viu_interruptor"):
            self.world.stats["viu_interruptor"] = True          # a primeira noite de luz apagada: ele lembra onde fica, uma vez só
            roteiro.fala(self.world, "Escureceu. O interruptor é ali, do lado da porta.")
        self._chat_step(dt)
        if self.world.abs_hour == hora + 1 and not self.busy() and self.door is None:
            som = momentos.som_do_bairro(self.world.clock.dia, self.world.clock.hour)
            self.float_at(som or "", self.pl.janela + 1.0, 0.0, 60)          # o bairro marca a hora
        if self.world.inv.vasos > na_mao:
            self.tool = "vaso"                                         # chegou um vaso: já na mão, é só escolher o lugar
        if len(self.world.pots) > pots:
            self._unstick()
        if not self.segurando_t():
            self.t_vale = True
        elif self.world.events or self.world.pending_encounter:
            self.t_vale = False                                        # algo aconteceu: o tempo volta ao normal
        if self.world.events:
            if any("recebeu e pagou" in e for e in self.world.events) and not self.busy():
                self.play("comemora", dur=1.2)
            for name in dict.fromkeys(sons.for_message(e) for e in self.world.events):
                sons.play(name)
            for e in self.world.events:
                self.avisar(e)
            self.world.events.clear()
        self._guia_step(dt)
        escondidos = gatos.escondidos(self.world)
        if escondidos and not self.busy():
            self._miau -= dt
            if self._miau <= 0:                                        # a pista: um deles mia de onde está
                self._miau = 6.0
                c, r = gatos.GATOS[escondidos[int(self.t) % len(escondidos)]][0]
                self.float_at("miau", c + 0.5, r + 0.5, 70)
                sons.play("miau")
        heat = self.world.market.heat
        if any(self._heat_seen < lim <= heat for lim in HEAT_WORRY) and not self.busy():
            self.play("ansioso", dur=1.4)                           # movimento demais
        self._heat_seen = heat
        from game import demo
        if demo.over(self.world):                                   # acabou a demo: resumo e fim
            self.held.clear()
            demo.acaba(self.game, self)
            return
        if despejo.devido(self.world) and not self.busy() and self.door is None:
            self.despejar()
            return
        if despejo.chama_pendente(self.world) and not self.busy() and self.door is None:
            self.chama()
            return
        if self._sit_step(dt):
            return
        if self.door is not None and self._door_step(dt):          # a porta abrindo ou fechando
            return
        if roteiro.etapa(self.world) == "chegada" and self.chegada is None and not roteiro.cena_atual(self.world):
            from game.chegada import Chegada
            self.chegada = Chegada(self)
            return
        if gatos.levando(self.world) and not self.busy() and self.door is None and not self.world.pending_encounter:
            from game.corredor import CorredorGatos
            self.held.clear()
            self.limpar_avisos()
            sons.play("trinco")
            self.game.push(CorredorGatos(self.game, self))
            return
        if self._roteiro_step():                                   # cena, pensamento, dica ou pulo do roteiro
            return
        if self.world.pending_encounter and not self.busy():      # alguém bateu na porta
            from game import encounters
            enc = encounters.build(self.world, self.world.pending_encounter)
            self.world.pending_encounter = None
            self.held.clear()
            self.limpar_avisos()
            self.door = ["abrindo" if self.ele_abriu else "batendo", 0.0, enc]
            if self.ele_abriu:
                sons.play("trinco")
            self.ele_abriu = False
            return
        if self.chegada is not None:
            self.chegada.update(dt)
        elif self.smoke_t >= 0:
            self.update_smoke(dt)
        elif self.walk_to is not None:
            self._walk_step(dt)
        elif self.bancada_t is not None:
            self._bancada_step(dt)
        elif self.respiro is not None:
            self.respiro[0] -= dt
            if self.respiro[0] <= 0:
                depois, self.respiro = self.respiro[1], None
                depois()
        elif self.passo is not None:
            self._passo_step(dt)
        elif self.action is not None:
            self._gesto_step(dt)
            if self.action[1] >= self.action[2]:
                if self.action[0] in gestos.GESTOS:                 # continua olhando para onde trabalhava
                    self.player.facing = "o" if self.action[3] else "l"
                self.action = None
        else:
            self.player.ritmo = tarefas.ritmo(self.world)
            self.player.update(dt, self.held, self.world.anda)
            if self.perto_de and math.dist(self.perto_de[1:], (self.player.x, self.player.y)) > 0.25:
                if self.pick == self.perto_de[0]:
                    self.pick = None
                self.perto_de = None
        self.fx.update(dt)
        if self.voa:
            self.voa[1] += dt
            if self.voa[1] >= self.VOO:                             # caiu na lixeira (ou na cama): o som é daqui
                self.voa = None
                sons.play("mochila")
        self.sync_world()
        self.camera.follow(self.player.x, self.player.y)
        for f in self.floaters:
            f.age += dt
        self.floaters = [f for f in self.floaters if f.age < f.life]
        if self.banner_t > 0:
            self.banner_t -= dt
            if self.banner_t <= 0:
                self.banner = ""
        etapa = roteiro.etapa(self.world)
        if self.missao is not None:
            self.missao[3] += dt
            if self.missao[3] >= self.missao[4] or self.missao[5] != etapa:      # deu o tempo, ou a missão já passou
                self.missao = None
        while self.banner_t <= 0 and self.banner_queue:
            nasceu, tipo, txt, minuto = self.banner_queue.pop(0)
            if tipo == "evento" and self.t - nasceu > self.AVISO_VELHO or self._minuto() - minuto > self.AVISO_PASSOU:
                continue                                         # ficou velho na fila: não mostra fora de hora
            if txt.startswith("Primeira colheita") and not self.world.inv.harvest:
                continue                                         # já vendeu
            if txt.startswith("Mensagem nova") and not any(o.status == "novo" for o in self.world.market.orders):
                continue                                         # já respondeu
            self.banner = txt
            self.banner_t = 3.0 if not self.banner_queue else 2.0

    # ---------- roteiro (game/roteiro.py) ----------
    def pensar(self, falas: list[str], img: str = "_", on_done=None) -> None:
        """Pensamento do Ronnie: cartões por cima do quarto, E passa."""
        from game.historia import HistoriaScene, load_scene
        self.held.clear()
        if img != "_" and not load_scene(img):
            img = "_"
        cards = [(img, f) for f in falas]
        self.game.push(HistoriaScene(self.game, self, cards, on_done=on_done or (lambda: None)))

    def _roteiro_step(self) -> bool:
        """Coisas do roteiro que tomam a tela: cenas (cartões), pulos de tempo e pensamentos. True se abriu."""
        if self.busy() or self.door is not None or self.game.scenes[-1] is not self:
            return False
        w = self.world
        roteiro.check(w)
        r = w.roteiro
        nova = roteiro.nova_missao(w) or (None if r["falas"] else despejo.cartao(w))
        if nova:
            self.missao_nova(*nova)
            sons.play("meta")
        if self.action is None and oleo.cena_da_vassoura(w):
            w.pede_cena("vassoura")
        if w.stats.get("vivas") and self.action is None and not self.festa:      # um momento-chave: a cena animada
            from game import cenas_vivas
            viva = cenas_vivas.proxima(w)
            if viva:
                self.held.clear()
                self.limpar_avisos()
                self.game.push(cenas_vivas.CenaViva(self.game, viva))
                return True
        if w.stats.get("saco") == "vazio" and w.inv.harvest_grams() > 0:      # 1ª colheita: ele ensaca sozinho
            from game.historia import TransicaoScene, desenho_da_transicao

            def ensaca() -> None:
                w.stats["saco"] = "cheio"
                self.say("Coube tudo no saco do tijolinho. Agora é chamar o Atravessador.")
            self.held.clear()
            self.game.push(TransicaoScene(self.game, "Ensacando a colheita...", ensaca, desenho_da_transicao(w, 0)))
            return True
        cid = roteiro.cena_atual(w)
        if cid:
            from game.historia import HistoriaScene
            self.held.clear()
            self.limpar_avisos()
            cartoes, vista = roteiro.cartoes(w, cid), lambda c=cid: roteiro.cena_vista(self.world, c)
            from game import cenas_vivas
            if cid == "demissao" and cenas_vivas.tem_arte("saida"):      # demitido -> joga o crachá fora -> volta pra casa
                def sai() -> None:
                    if hist.i < len(cartoes) - 1:                          # pulou com Esc: pula tudo
                        return vista()
                    volta = HistoriaScene(self.game, self, cartoes[-1:], on_done=vista)
                    self.game.push(cenas_vivas.CenaViva(self.game, "saida", lambda: self.game.push(volta)))
                hist = HistoriaScene(self.game, self, cartoes[:-1], on_done=sai)
            else:
                hist = HistoriaScene(self.game, self, cartoes, on_done=vista)
            self.game.push(hist)
            return True
        if roteiro.etapa(w) == "espera_antonio" and not roteiro.has(w, "pulo_local") \
                and w.antonio["chega"] is not None:
            from game.historia import TransicaoScene, desenho_da_transicao
            roteiro.flag(w, "pulo_local")
            alvo = w.antonio["chega"]
            self.game.push(TransicaoScene(self.game, "1 hora depois...",
                                          lambda: roteiro.skip_to(self.world, alvo), desenho_da_transicao(w, 1)))
            return True
        if w.pending_encounter:
            return False
        if r["falas"]:
            falas, r["falas"] = list(r["falas"]), []
            self.pensar(falas)
            return True
        return False

    # ---------- guia (game/guia.py) ----------
    def _guia_step(self, dt: float) -> None:
        """Metas cumpridas viram aviso com som; objetivo novo faz o cartão piscar."""
        for txt in guia.check_metas(self.world):
            self.avisar(f"✓ Meta cumprida: {txt}", "meta")
            sons.play("meta")
        obj = guia.atual(self.world)
        if obj.id != self.guia_id:
            if not obj.espera and self.segurando_t():
                self.t_vale = False                                    # tem coisa nova para fazer
            if self.guia_id is not None:
                self.guia_flash = 1.2
            self.guia_id = obj.id
        self.guia_flash = max(0.0, self.guia_flash - dt)
        self._travado_step(obj, dt)

    TRAVADO_1, TRAVADO_2, TRAVADO_MAX = 45.0, 90.0, 3

    def _travado_step(self, obj, dt: float) -> None:
        """Jogador parado no mesmo objetivo (que dá pra fazer agora): primeiro o cartão pisca com um bip,
        depois vem a dica escrita. Nunca em conversa, cena ou PC, e no máximo TRAVADO_MAX vezes por objetivo."""
        key = (obj.id, str(obj.alvo))
        if key != self.travado_key:
            self.travado_key, self.travado_t = key, 0.0
            return
        if obj.espera or self.busy() or self.game.scenes[-1] is not self or self.world.stats.get("guia_off"):
            return
        antes, self.travado_t = self.travado_t, self.travado_t + dt
        if self.travado_pistas.get(obj.id, 0) >= self.TRAVADO_MAX:
            return
        if antes < self.TRAVADO_1 <= self.travado_t:
            self.guia_flash = 1.5
            sons.play("bip")
        elif antes < self.TRAVADO_2 <= self.travado_t:
            self.travado_pistas[obj.id] = self.travado_pistas.get(obj.id, 0) + 1
            self.avisar(f"Dica: {obj.texto}", "evento")
            sons.play("bip")
            self.travado_t = self.TRAVADO_1          # se continuar travado, a próxima dica vem em 45 s

    def guide_point(self, obj) -> tuple[int, int] | None:
        """Onde a seta do guia aponta (pixels do HUD), ou None."""
        alvo, w = obj.alvo, self.world
        pos = None
        if alvo in ("pc", "mesa"):
            pos = self._anchors.get(self.pl.mesa)
        elif alvo == "cama":
            pos = self._anchors.get(self.pl.cama[0])
        elif alvo == "janela":
            x, y = self.camera.to_screen(self.pl.janela + 1.0, 0.0)
            return x // A, y // A - 70
        elif isinstance(alvo, tuple) and alvo[0] == "vaso" and alvo[1] < len(w.pots):
            p = w.pots[alvo[1]]
            pos = self._anchors.get((p.col, p.row))
        elif isinstance(alvo, tuple) and alvo[0] == "piso":
            if self.pondo() and self.target():
                return None                                   # já está mirando no claro
            x, y = self.camera.to_screen(alvo[1] + 0.5, alvo[2] + 0.5)
            return x // A, y // A - 8
        elif alvo == "porta":
            x, y = self.camera.to_screen(0.0, self.pl.porta + 0.5)
            return x // A, y // A - 90
        elif alvo in ("eu", "prensado"):                      # acima da dica "Dichavar e fumar"
            x, y = self.camera.to_screen(self.player.x, self.player.y)
            return x // A, y // A - 80
        if pos is None:
            return None
        x, y = pos[0] // A, pos[1] // A
        t = self.target() if not self.busy() else None
        prompt_here = t is not None and pos == self._anchors.get(t)
        return x, y - (40 if prompt_here else 8)

    def _da_vez(self) -> tuple:
        """(objetivo que manda agora, missão da segunda linha, texto da espera que corre por trás)."""
        obj = guia.atual(self.world)
        op = guia.opcional(self.world) if obj.espera or ui.TEXTO == 1 else None      # Texto grande: um por vez
        if op and obj.espera:                                     # esperando: a missão da vez vem na frente
            return op, None, obj.texto
        return obj, op, ""

    def _draw_guia(self, hud) -> None:
        if self.world.stats.get("guia_off") or self.show_help:
            return
        obj, op, espera = self._da_vez()
        ui.draw_guia(hud, obj, guia.meta_atual(self.world), guia.metas_feitas(self.world), len(guia.METAS),
                     self.guia_flash, self.t, patrimonio.total(self.world), op.texto if op else espera, bool(espera))

    def _draw_seta(self, hud) -> None:
        """A seta do objetivo, desenhada antes dos textos para nunca cobrir uma palavra."""
        if self.world.stats.get("guia_off") or self.show_help:
            return
        obj = self._da_vez()[0]
        if not obj.espera or obj.alvo:
            na_mesa = obj.alvo in ("pc", "mesa") and self.pl.mesa in dict(self.lista_de_acoes())      # a lista de ações já mostra
            pt = None if self.busy() or na_mesa else self.guide_point(obj)
            if pt and not obj.espera:
                ui.draw_guide_arrow(hud, pt[0], pt[1], self.t)

    # ---------- fumando o prensado ----------
    def start_smoke(self) -> None:
        if self.world.inv.prensado <= 0:
            self.float_at("Acabou o prensado.", self.player.x, self.player.y, 52)
            return
        self.smoke_t = 0.0
        self.held.clear()
        self.player.moving, self.player.facing = False, "s"
        self.float_at("Dichavando o prensado...", self.player.x, self.player.y, 60)

    def smoke_raised(self) -> bool:
        t = self.smoke_t
        return 0.7 <= t < 1.4 or 2.3 <= t < 3.0

    def _sprite_px(self, px: int, py: int) -> tuple[float, float]:
        """Pixel do desenho do personagem -> ponto na tela do mundo."""
        x, y = self._foot(self.player.x, self.player.y)
        img = self.sprites.smoke[0]
        return x - img.get_width() // 2 + px, y + A - img.get_height() + py

    def update_smoke(self, dt: float) -> None:
        before = self.smoke_t
        self.smoke_t += dt
        if self.sprites.smoke_custom:
            self._fumar_step(before, dt)
            if self.smoke_t >= SMOKE_SECONDS:
                self._end_smoke()
            return
        base = self.sprites.player_idle["s"][0]
        from game import animate
        raised = self.smoke_raised()
        if int(before / 0.22) != int(self.smoke_t / 0.22):        # fio de fumaça da ponta acesa
            tx, ty = self._sprite_px(*animate.joint_tip(base, raised))
            self.fx.solta("fio", tx, ty, vy=-14)
        for mark in (1.5, 3.1):                                    # solta a fumaça da tragada
            if before < mark <= self.smoke_t:
                mx, my = self._sprite_px(*animate.mouth(base))
                self.fx.solta("fumaca", mx, my, 24, -8, n=7, abre=10)
        if self.smoke_t >= SMOKE_SECONDS:
            self._end_smoke()

    def _fumar_step(self, antes: float, dt: float) -> None:
        """Os sons e a fumaça de cada batida (gestos.FUMAR)."""
        i, k = gestos.batida(gestos.FUMAR, self.smoke_t)
        b = gestos.FUMAR[i]
        if b.som and gestos.batida(gestos.FUMAR, antes)[0] != i:
            sons.play(b.som)
        if b.faz == "sopra" and k < 0.65 and self._rnd.random() < dt * 26:          # a baforada: rápida na boca, lenta no ar
            self.fx.solta("fumaca", *self._sprite_px(*gestos.BOCA), 46, -10, abre=9, escala=1.0 if self.smoke_t < 4 else 1.25)
        if b.quadro in gestos.PONTA and int(antes / 0.13) != int(self.smoke_t / 0.13):
            self.fx.solta("fio", *self._sprite_px(*gestos.PONTA[b.quadro]), vy=-16, abre=2)

    def _end_smoke(self) -> None:
        self.smoke_t = -1.0
        n, msg = self.world.crumble_prensado()
        self.float_at(msg, self.player.x, self.player.y, 60)
        if n:
            self.tool = "semente:prensado"
        if roteiro.etapa(self.world) == "fumar":           # o primeiro baseado: vai até a janela e relaxa
            self.walk_to, self.walk_t = self.window_spot, 0.0
            self.held.clear()

    # ---------- a história (game/historia.py) ----------
    @property
    def window_spot(self) -> tuple[float, float]:
        """Encostado na janela, no meio dela."""
        return self.pl.janela + 1.0, 0.55

    WALK_SLOW = 1.1                                   # tiles por segundo (o normal é PLAYER_SPEED)
    WALK_MAX = 8.0                                    # se travar em algum móvel, a história começa assim mesmo

    def _walk_step(self, dt: float) -> None:
        p, (tx, ty) = self.player, self.walk_to
        dx, dy = tx - p.x, ty - p.y
        d = math.hypot(dx, dy)
        self.walk_t += dt
        if d < 0.06 or self.walk_t > self.WALK_MAX:
            p.moving, p.facing, p.anim_t = False, "n", 0.0
            self.walk_to = None
            self.world.stats["janela_fechada"] = False
            from game.janela import WindowScene
            self.game.push(WindowScene(self.game, self, ["Ufa... pelo menos agora eu tenho mais um dia de descanso "
                                                         "na semana."], on_done=self.story_done, fumaca=True))
            return
        self.andar_para(tx, ty, self.WALK_SLOW, dt)

    def andar_para(self, tx: float, ty: float, vel: float, dt: float) -> bool:
        """Um passo do Ronnie andando sozinho até (tx, ty). True quando chegou."""
        p = self.player
        dx, dy = tx - p.x, ty - p.y
        d = math.hypot(dx, dy)
        if d < 0.06:
            p.moving, p.anim_t = False, 0.0
            return True
        step = min(d, vel * dt)
        mx, my = dx / d * step, dy / d * step
        p.facing = max(SCREEN_DIRS, key=lambda k: SCREEN_DIRS[k][0] * dx + SCREEN_DIRS[k][1] * dy)
        p.moving = True
        p.x, p.y = self.world.anda(p.x, p.y, mx, my)
        p.anim_t += dt * vel / PLAYER_SPEED
        return False

    def story_done(self) -> None:
        self.world.stats["historia"] = True
        roteiro.flag(self.world, "janela0")

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        cam, w = self.camera, self.world
        surf.fill((20, 17, 22))
        x0, y0 = cam.to_screen(0, 0)
        canto = (x0 - self.bg_origin[0], y0 - self.bg_origin[1])
        noite = momentos.luz(w.clock.minutes)[2]                    # o céu da janela escurece aos poucos
        if noite < 1:
            surf.blit(self.bg, canto)                               # piso e paredes
        if noite > 0:
            self.bg_night.set_alpha(round(255 * noite))
            surf.blit(self.bg_night, canto)
        if w.janela_fechada:
            procedural.cortina_fechada(surf, x0, y0, noite, self.pl.janela)
        elif not self.pl.espelhada:                                 # a cortina do apê com o vento
            vida.cortina(surf, self.bg if noite < 0.5 else self.bg_night, self.bg, canto, self.t)
        k = self.door_frame()
        if k:                                                       # porta abrindo (o fundo tem ela fechada)
            dx, dy = procedural.door_offset(self.pl.porta)
            surf.blit(self.door_imgs[k], (x0 + dx, y0 + dy))
        luz.draw_interruptor(surf, self)
        self._draw_glow(surf)
        abaixado = quarto.na_mao(w) if self.action and self.action[0] == "pegar" else None
        for pid in [*quarto.no_chao(w), abaixado]:                  # a bagunça que ainda está no chão
            if pid in self.sujeira:
                img, rects = self.sujeira[pid]
                area = rects[0].unionall(rects[1:])
                surf.blit(img, (x0 - 6 * TILE_W // 2 + area.x, y0 + area.y))
        for pid in quarto.sujeira(w):                               # o pó que estava embaixo das peças
            if pid != abaixado:
                self._draw_montinho(surf, pid)
        if self.pondo() and not self.busy() and not w.janela_fechada and not (self.movendo and self.movendo.lamp):       # sem sol, sem marcação
            self._draw_lugares(surf)
        # destaque
        t = self.target() if self.smoke_t < 0 and self.sit is None else None
        if self.mouse_tile and self.mouse_tile != t:
            surf.blit(self.hl_mouse, cam.tile_origin(*self.mouse_tile))
        if t and not self.busy():
            surf.blit(self.hl_near, cam.tile_origin(*t))
        # objetos e jogador por profundidade
        self._anchors.clear()
        self._bubbles.clear()
        if t and w.object_at(*t) is None:                           # lugar do vaso: a dica fica em cima do tile
            x, y = cam.to_screen(t[0] + 0.5, t[1] + 0.5)
            self._anchors[t] = (x, y - 6 * A)
        items = []
        for p in w.pots:
            d = depth(p.col + 0.5, p.row + 0.5)
            if p.lamp:
                items.append((d - 0.01, "suporte", p))
                items.append((d + 0.01, "lampada", p))
            items.append((d, "pot", p))
        items.append((depth(self.pl.cama[-1][0] + 0.5, self.pl.cama[-1][1] + 0.5) - 0.5, "bed", None))
        items.append((depth(self.pl.mesa[0] + 0.5, self.pl.mesa[1] + 0.5), "desk", None))
        items.append((depth(self.pl.cadeira[0] + 0.5, self.pl.cadeira[1] + 0.5), "chair", None))
        for (c, r), nome in self.pl.moveis.items():
            items.append((depth(c + 0.5, r + 0.5), "movel", ((c, r), nome)))
        if self.fan_img is not None and self.pl.ventilador:
            items.append((depth(self.pl.ventilador[0] + 0.5, self.pl.ventilador[1] + 0.5), "fan", None))
        if self.sit is None and self._no_quarto():
            items.append((depth(self.player.x, self.player.y), "player", None))
        for _, kind, obj in sorted(items, key=lambda i: i[0]):
            getattr(self, f"_draw_{kind}")(surf, obj)
        if self.voa:
            self._draw_voa(surf)
        self.fx.draw(surf)
        self._draw_brilhos(surf)
        if self.chegada is not None:
            self.chegada.draw(surf)                                 # a mochila voando até a cama
        if luz.NOVA:
            self.luz.ilumina(surf)
            self._draw_sun_beam(surf)
        else:
            self._draw_light(surf)
        self._draw_bulbo(surf)
        luz.draw_interruptor(surf, self, luzinha=True)
        if self.door is not None and self.door[0] == "batendo":
            from game.dialogo import draw_knock
            draw_knock(hud, self.door[1])
        if self.chegada is not None:                                # cena: sem teclas, guia nem barra
            return
        # camada do HUD (640x360, pixel grande): balões, textos flutuantes, dica de ação
        for status, bx, by in self._bubbles:
            ui.draw_bubble(hud, status, bx // A, by // A, self.t)
        ui.OCUPADO.clear()
        self._draw_seta(hud)
        n_opts = len(self.options()) if not self.busy() else 0
        roda = (self.options().index(self.selected()) + 1, n_opts) if n_opts > 1 else None
        lista = self.lista_de_acoes()
        if lista:                                     # várias coisas perto: aparecem todas em cima dele, a roda escolhe
            px, py = cam.to_screen(self.player.x, self.player.y)
            obj = w.object_at(*t) if t else None
            olha = "inspecionar" if self.para_olhar() or isinstance(obj, Pot) and obj.plant else "janela" if self.near_window() else ""
            ui.draw_opcoes(hud, [nome for _, nome in lista], [o for o, _ in lista].index(self.selected()), px // A, py // A - 54, olha)
        elif t and t in self._anchors and self.bancada_t is None and self.respiro is None:
            label = self.action_label(t)
            ax, ay = self._anchors[t]
            if label:
                bubble = any(b[1] == ax for b in self._bubbles)
                obj = w.object_at(*t)
                extra = (("Q", "inspecionar") if self.para_olhar() else ("Q", "janela") if self.near_window()
                         else ("Q", "inspecionar") if isinstance(obj, Pot) and obj.plant else None)
                ui.draw_prompt(hud, label, ax // A, ay // A - (24 if bubble else 4), extra, roda=roda)
        elif self.selected() in ("marta", "corredor", "mudar", "abrir_porta", "embalar", "oleo", "mochila", "interruptor") and not self.busy():
            px, py = cam.to_screen(self.player.x, self.player.y)
            label = self.nome_da_acao(self.selected())
            ui.draw_prompt(hud, label, px // A, py // A - 54, roda=roda)
        elif self.smoke_aim() and not self.busy():
            px, py = cam.to_screen(self.player.x, self.player.y)
            ui.draw_prompt(hud, "Dichavar e fumar", px // A, py // A - 54, ("Q", "inspecionar") if self.para_olhar() else None,
                           roda=roda)
        elif self.near_window() and not self.busy():
            px, py = cam.to_screen(self.player.x, self.player.y)
            ui.draw_prompt(hud, "Olhar pela janela", px // A, py // A - 54,
                           ("F", "abrir" if w.janela_fechada else "fechar"), key="Q")
        ui.draw_floaters(hud, self.floaters, lambda gx, gy: tuple(v // A for v in cam.to_screen(gx, gy)),
                         self.banner if self.banner_t > 0 and self.game.scenes[-1] is self else "")
        ui.draw_top(hud, w, self.speed, self.dinheiro_mostrado, self.dinheiro_pulso)
        self._draw_guia(hud)
        self._draw_missao(hud)
        from game import demo
        if demo.active():
            demo.draw_tag(hud, w)
        pot = w.object_at(*t) if t else None
        if isinstance(pot, Pot) and pot.plant and not self.show_help:
            ui.draw_plant_tooltip(hud, pot.plant)
        ui.draw_hotbar(hud, w, self.slot_na_mao())
        if self.game.scenes[-1] is self:                 # um cartão por cima já tem o título dele
            ui.draw_banner(hud, self.banner, int(255 * min(1.0, self.banner_t / 0.4)))
        if self.show_help:
            ui.draw_help(hud)

    def _no_quarto(self) -> bool:
        """Antes de abrir a porta, no dia 0, o Ronnie ainda está no corredor."""
        if self.chegada is not None:
            return self.chegada.visivel
        return roteiro.etapa(self.world) not in ("intro", "chegada")

    def _foot(self, gx, gy):
        return self.camera.to_screen(gx, gy)

    def _draw_lugares(self, surf) -> None:
        """Vaso na mão: o claro da janela aceso no piso e, em volta, o que fica no escuro."""
        livres = self.world.lugares_do_vaso(self.movendo)
        forca = 0.75 + 0.25 * math.sin(self.t * 3)
        for tiles, cor, alfa in (([t for t in self.pl.escuro if t not in livres and self.world.object_at(*t) is None],
                                  (40, 48, 96), 70), (livres, (255, 214, 96), round(110 * forca))):
            for c, r in tiles:
                x, y = self.camera.to_screen(c + 0.5, r + 0.5)
                tmp = pygame.Surface((TILE_W, TILE_H), pygame.SRCALPHA)
                pts = [(TILE_W // 2, 4), (TILE_W - 8, TILE_H // 2), (TILE_W // 2, TILE_H - 4), (8, TILE_H // 2)]
                pygame.draw.polygon(tmp, (*cor, alfa), pts)
                pygame.draw.polygon(tmp, (*cor, min(255, alfa + 90)), pts, A)
                surf.blit(tmp, (x - TILE_W // 2, y - TILE_H // 2))

    def _draw_pot(self, surf, pot: Pot) -> None:
        x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
        surf.blit(self.shadow_pot, self.shadow_pot.get_rect(center=(x + 2 * A, y + 5 * A)))
        img = self.pot_img if pot.soil else self.pot_empty
        r = img.get_rect(midbottom=(x, y + 6 * A))
        surf.blit(img, r)
        self._draw_agua(surf, pot, x, y)
        pl = pot.plant
        if pl:
            st = pl.inspect_state()
            mood = "sede" if st["com_sede"] else "ok"
            frame = int(self.t * 1.6 + pot.col + pot.row * 2)
            img = self.sprites.plant(pl.genetic, pl.sprite_phase(), frame, mood)
            ir = img.get_rect(midbottom=(x, r.top + 6 * A))
            surf.blit(img, ir)
            top = ir.top + img.get_bounding_rect().top
            status = ui.plant_status(pl)
            if status:
                self._bubbles.append((status, x, top - 2 * A))
            self._anchors[(pot.col, pot.row)] = (x, top - 2 * A)
        else:
            self._anchors[(pot.col, pot.row)] = (x, r.top - 4 * A)

    def _draw_agua(self, surf, pot, x: int, y: int) -> None:
        """O fim do fio de água, por dentro da boca do vaso: passa na frente da borda de trás e some na terra."""
        if self.action is None or self.action[0] != "regar" or self.passo or not self.perto_de \
                or self.perto_de[0] != (pot.col, pot.row) or gestos.REGAR[gestos.batida(gestos.REGAR, self.action[1])[0]].faz != "respinga":
            return
        px, py = self._foot(self.player.x, self.player.y)
        if py >= y:                                                 # ele está na frente do vaso: o fio já é desenhado por cima
            return
        wx = px + (-gestos.ALCANCE if self.action[3] else gestos.ALCANCE)
        topo, fim = y - gestos.BOCA_DO_VASO - 8, y - gestos.BOCA_DO_VASO + 1
        for yy in range(topo, fim):
            k = (yy + int(self.t * 40)) % 6
            surf.fill(("#8fd0ff", "#5fa8f0", "#cfeaff")[k // 2], (wx - 1, yy, 3, 1))

    def _blit_furniture(self, surf, art, c: int, r: int) -> pygame.Rect:
        img, (ox, oy) = art
        x, y = self._foot(c, r)
        rect = img.get_rect(topleft=(x - ox, y - oy))
        surf.blit(img, rect)
        return rect

    def _draw_bed(self, surf, _):
        colchao = self.no_colchao and not casa.tem(self.world, "cama")
        if self.dormindo is not None:
            self._draw_dormindo(surf)
            return
        rect = self._blit_furniture(surf, self.bed_img if colchao else self.cama_img, *self.pl.cama[0])
        lado, baixo = -1 if self.pl.espelhada else 1, 8 * A if colchao else 0
        x, _y = self._foot(self.pl.cama[0][0] + 0.5, self.pl.cama[0][1] + 0.5)
        self._anchors[self.pl.cama[0]] = (x, rect.top + 10 * A)
        self.mochila_pos = (rect.centerx + 8 * A * lado, rect.bottom - 46 * A + baixo)
        if self.mochila_na_cama():
            surf.blit(self.mochila_img, self.mochila_img.get_rect(center=self.mochila_pos))
        self.moletom_pos = (rect.centerx - 14 * A, rect.top + 40 * A)
        self._draw_gato(surf, self.pl.cama[-1], (rect.centerx - 13 * A, rect.top + 44 * A))      # pãozinho no travesseiro
        self.roupa_pos = (rect.centerx + 26 * A * lado, rect.centery + 11 * A)
        no_ar = self.voa and self.voa[0] == "roupa"
        if (self.world.stats.get("quarto") or {}).get("na_cama") and "roupa" in self.sujeira and not no_ar:      # a roupa que estava no chão
            img = self.sujeira["roupa"][0]
            surf.blit(img, img.get_rect(center=self.roupa_pos))
        if self.world.clock.dia == 0 and self.moletom_imgs and roteiro.etapa(self.world) != "intro" \
                and (self.chegada.moletom_na_cama if self.chegada else roteiro.has(self.world, "chegada")):
            img = self.moletom_imgs[1]
            surf.blit(img, img.get_rect(center=self.moletom_pos))

    def _dormindo_arte(self) -> list:
        """Os quadros dele deitado onde ele dorme hoje: a cama ou o colchão do quartinho."""
        return self.dormindo_colchao if self.no_colchao and not casa.tem(self.world, "cama") else self.dormindo_imgs

    def _draw_dormindo(self, surf) -> None:
        """Ele na cama, respirando. O que estava em cima dela dá lugar: a mochila no chão, o gato nos pés."""
        t, manha = self.dormindo
        rect = self._blit_furniture(surf, self._dormindo_arte()[1 if ui.MOVIMENTO and t % 2.0 > 1.0 else 0], *self.pl.cama[0])
        lado = -1 if self.pl.espelhada else 1
        if self.mochila_na_cama():
            surf.blit(self.mochila_img, self.mochila_img.get_rect(center=(rect.centerx - 30 * lado, rect.bottom - 18)))
        self._draw_gato(surf, self.pl.cama[-1], (rect.centerx + 40 * lado, rect.top + 108))
        for k in range(0 if manha else 2):                          # o "z" sobe da cabeça e some
            f = (t * 0.55 + k * 0.5) % 1 if ui.MOVIMENTO else 0.3 + k * 0.4
            if t * 0.55 + 0.5 < k * 0.5 + f * 0.5:
                continue
            z = pygame.Surface((10, 10), pygame.SRCALPHA)
            for y, linha in enumerate(("#####", "...#.", "..#..", ".#...", "#####")):
                for x, c in enumerate(linha):
                    if c == "#":
                        z.fill((240, 240, 250), (x * 2, y * 2, 2, 2))
            z.set_alpha(round(255 * min(1.0, f * 6, (1 - f) * 3)))
            surf.blit(z, (rect.centerx - 28 * lado + round(math.sin(f * 7) * 3 + f * 14) * lado, rect.top + 28 - round(f * 34)))

    def _draw_desk(self, surf, _):
        rect = self._blit_furniture(surf, self.desk_img, *self.pl.mesa)
        x, _y = self._foot(self.pl.mesa[0] + 0.5, self.pl.mesa[1] + 0.5)
        self._anchors[self.pl.mesa] = (x, rect.top + 4 * A)

    def _draw_chair(self, surf, _):
        if self.sit is not None and self.chair_seated:
            frames = self.chair_seated
            k = int(self.t * 3) % len(frames) if self.sit[0] == "no_pc" else 0     # digitando com o PC aberto
            self._blit_furniture(surf, frames[k], *self.pl.cadeira)
        else:
            self._blit_furniture(surf, self.chair_img, *self.pl.cadeira)

    BANCADA_DX, BANCADA_DY = -4, 26                    # ajuste fino da arte sobre os 2 tiles

    def varrendo(self) -> float | None:
        """Quanto já varreu do montinho (0-1), com a vassoura na mão. None: não está varrendo."""
        if self.action is None or not self.bancada_t or self.bancada_t[5] is None:
            return None
        return min(1.0, self.action[1] / self.action[2])

    def _draw_montinho(self, surf, pid: str) -> None:
        tile = quarto.PECAS[pid][0]
        x, y = self._foot(tile[0] + 0.5, tile[1] + 0.5)
        img = self.montinhos[pid]
        n = gestos.passadas(self.action[1]) if self.usando == tile and self.varrendo() is not None else 0
        if n:                                                       # cada passada leva um pedaço e empurra o resto
            w, h = img.get_size()
            fica = (1, 0.74, 0.5, 0.28)[n]
            img = pygame.transform.scale(img, (int(w * fica) // 2 * 2, int(h * (fica + 0.1)) // 2 * 2))
            x += 3 * n * (-1 if self.action[3] else 1)
        surf.blit(img, img.get_rect(center=(x, y)))

    def _draw_movel(self, surf, obj):
        tile, nome = obj
        if self.bancada is not None and self.pl.bancada and nome in ("pia", "fogareiro"):
            if nome == "fogareiro":                                  # o tile de trás desenha a bancada inteira
                cx, cy = self.camera.to_screen(0, self.pl.lugar("pia")[1] + 1)          # canto da frente, encostado na parede
                r = self.bancada.get_rect(bottomleft=(cx + self.BANCADA_DX, cy + self.BANCADA_DY))
                surf.blit(self.bancada, r)
                self._draw_pia(surf, (r.x + 38, r.y + 91), (r.x + 66, r.y + 78))
                self._draw_fogo(surf, (r.x + 139, r.y + 42), r.y + 56)
            x, y = self._foot(tile[0] + 0.4, tile[1] + 0.5)
            self._anchors[tile] = (x, y - 31 * A)
            return
        img = self.armario if nome == "despensa" and self.pl.espelhada else self.moveis[nome, quarto.lixeira_cheia(self.world) if nome == "lixeira" else 0]
        x, y = self._foot(tile[0] + 0.5, tile[1] + 0.5)
        rect = img.get_rect(midbottom=(x, y + round(TILE_H * 0.34)))
        surf.blit(img, rect)
        if nome == "fogareiro":
            self._draw_fogo(surf, (rect.x + 28, rect.y + 5), rect.y + 26)
        if nome == "pia":
            self._draw_pia(surf, (rect.x + 40, rect.y + 34), (rect.x + 52, rect.y + 20))
        self._anchors[tile] = (x, rect.top - 2 * A)
        self._draw_gato(surf, tile, (x, rect.top + (9 * A if nome == "geladeira" else 7 * A)))

    def _draw_pia(self, surf, louca, bica) -> None:
        """Por cima da pia: a louça suja (dia 2) e a torneira aberta, cada uma no seu ponto da arte."""
        lavando = self.usando == self.pl.lugar("pia") and self.action is not None and self.action[0] in ("louca", "mexer")
        if tarefas.ativa(self.world) == "louca" or lavando or (self.bancada_t and self.bancada_t[1] == "louca"):
            sujos = 3 - (gestos.pratos_lavados(self.action[1]) if lavando else 0)          # cada prato pronto sai da pilha
            for i, (dx, dy, w) in enumerate(((0, 0, 18), (1, -3, 16), (-1, -6, 14))[:sujos]):
                prato = pygame.Rect(0, 0, w, 8)
                prato.center = (louca[0] + dx, louca[1] + dy)
                pygame.draw.ellipse(surf, pygame.Color("#5a5048"), prato.inflate(2, 2))
                pygame.draw.ellipse(surf, pygame.Color("#e8e2d2" if i % 2 else "#c9d6dc"), prato)
        if self.usando == self.pl.lugar("pia"):
            x, y = bica
            for k in range(6):                                    # o fio de água, com o brilho descendo
                claro = int(self.t * 14 + k) % 3 == 0
                surf.fill(pygame.Color("#e4f6ff" if claro else "#7cc4f0"), (x, y + 2 * k, 2, 2))
            for k in range(3):
                a = (self.t * 3 + k / 3) % 1
                surf.fill(pygame.Color("#bfe6fb"), (x + round((k - 1) * 8 * a), y + 11 - round(6 * a * (1 - a) * 2), 2, 2))

    def _draw_fogo(self, surf, panela, base: int) -> None:
        """A chama azul em volta do fundo da panela, enquanto ele passa o café."""
        self.panela = panela
        if not self.fogo_aceso():
            return
        k = int(self.t * 9) % 2 if ui.MOVIMENTO else 0
        for i, dx in enumerate((-9, -5, -1, 3, 7)):
            alto = 3 if (i + k) % 2 else 4
            y = base - abs(dx + 1) // 4
            surf.fill(pygame.Color("#3f6fe0"), (panela[0] + dx, y - alto, 2, alto))
            surf.fill(pygame.Color("#a8d4ff"), (panela[0] + dx, y - 1, 2, 1))

    def _draw_gato(self, surf, tile, pe) -> None:
        """O gato escondido neste tile, com as patas em `pe`; de tempo em tempo ele se abaixa um pouco."""
        g = gatos.em(self.world, tile)
        if g:
            img = self.gatos_img[g]
            rect = img.get_rect(midbottom=(pe[0], pe[1] + (A if self.t % 2.4 < 0.5 else 0)))
            surf.blit(img, rect)
            self._anchors[tile] = (rect.centerx, rect.top - 2 * A)

    def _draw_fan(self, surf, _):
        x, y = self._foot(self.pl.ventilador[0] + 0.5, self.pl.ventilador[1] + 0.5)
        surf.blit(self.fan_img, self.fan_img.get_rect(midbottom=(x, y + 4 * A)))

    player_img: pygame.Surface | None = None          # o quadro dele que está na tela (a sombra tem esse contorno)

    def _draw_player(self, surf, _):
        if self.dormindo is not None:
            return
        p = self.player
        x, y = self._foot(p.x, p.y)
        surf.blit(self.shadow_player, self.shadow_player.get_rect(center=(x, y)))
        if self.smoke_t >= 0:
            img = self._smoke_frame()
        elif self.action is not None and self.passo is None:
            name, t, dur, flip = self.action
            frames = self.sprites.actions[name]
            tabela = gestos.GESTOS.get(name)
            img = self.sprites.gesto[name][gestos.batida(tabela, t)[0]] if tabela \
                else frames[min(len(frames) - 1, int(t / dur * len(frames)))]
            if flip:
                img = pygame.transform.flip(img, True, False)
        elif self.chegada is not None and self.chegada.quadro is not None:
            img = self.sprites.actions["tirar_moletom"][self.chegada.quadro]
        elif self.chegada is not None and self.chegada.de_moletom and self.sprites.moletom:
            img = self.sprites.vestido(p.facing, p.frame if p.moving else None, self.t)
        elif p.moving:
            img = self.sprites.player.get((p.facing, p.frame)) or self.sprites.player[("s", 0)]
        else:
            img = self.manias.quadro(self.sprites.idle, self.t) or self.sprites.idle(p.facing, self.t)
        self.player_img = img
        rect = img.get_rect(midbottom=(x, y + A))
        surf.blit(img, rect)
        if luz.NOVA:
            self.luz.beirada(surf, img, rect)
        k = self.varrendo()
        if k is not None and self.action[0] != "varrer":            # sem a arte de varrer: a vassoura vai e volta na frente dele, levantando pó
            lado = -1 if self.action[3] else 1
            v = math.sin(k * math.tau * 3)
            vass = self.vassouras[min(self.vassouras, key=lambda a: abs(a - v * 24))]
            surf.blit(vass, vass.get_rect(center=(x + lado * 17 * A // 2 + round(v * 3) * A, y - 21 * A)))
            if self._rnd.random() < 0.25:
                self.fx.solta("po", x + lado * self._rnd.uniform(10, 26) * A, y - self._rnd.uniform(0, 5) * A, vy=-20)
        lixo = quarto.na_mao(self.world)
        if lixo in self.sujeira and not (self.action and self.action[0] == "pegar"):      # levando a peça para a lixeira
            peca = self.sujeira[lixo][0]
            surf.blit(peca, peca.get_rect(midbottom=(x, y - 22)))

    voa: list | None = None               # a peça da bagunça no ar: [id, idade, de onde saiu, tile de destino]
    roupa_pos = (0, 0)
    VOO = 0.25

    def _draw_voa(self, surf) -> None:
        pid, t, (x0, y0), tile = self.voa
        k = min(1.0, t / self.VOO)
        x1, y1 = self.roupa_pos if pid == "roupa" else self._anchors.get(tile) or self._foot(tile[0] + 0.5, tile[1] + 0.5)
        img = self.sujeira[pid][0]
        surf.blit(img, img.get_rect(center=(round(x0 + (x1 - x0) * k), round(y0 + (y1 - y0) * k - 56 * k * (1 - k)))))

    def _smoke_frame(self) -> pygame.Surface:
        """Dichava, acende, traga e solta a fumaça duas vezes, e relaxa (gestos.FUMAR)."""
        s = self.sprites
        if not s.smoke_custom:
            return s.smoke[1 if self.smoke_raised() else 0]
        i, k = gestos.batida(gestos.FUMAR, self.smoke_t)
        b = gestos.FUMAR[i]
        nome, n = b.quadro.rsplit("_", 1)
        if nome == "dichavar":
            return s.actions[nome][int(n)] if nome in s.actions else s.smoke[0]
        if b.faz == "acende":                                      # a chama do isqueiro treme
            return s.fumar["chama", int(self.t * 8) % 2 if ui.MOVIMENTO else 1]
        if b.faz == "traga" and k > 0.15:                          # o peito enche e a brasa acende junto
            return s.fumar["traga", 2 if 0.4 < k < 0.85 else 1]
        if b.faz == "solta" and k > 0.3:                           # relaxou: os ombros descem
            return s.fumar["solta", 0]
        return s.smoke[int(n)]

    # ---------- sol da janela ----------
    def _sun(self):
        """Vão da janela e mancha de sol no piso (pontos de tela) e a força do sol (0-1).

        O raio entra descendo: cada sol_desce px (game/planta.py) de altura na parede viram 1 tile para dentro do quarto (r),
        e escorrega ao longo de c conforme a hora (de manhã para um lado, à tarde para o outro)."""
        t = self.world.clock.minutes / 60
        k = math.sin(math.pi * (t - 6) / 12) if 6 <= t < 18 and not self.world.janela_fechada else 0.0
        if k <= 0:
            return None
        return *self._vao(t), min(1.0, k * 1.3)

    def _vao(self, t: float):
        """(vidro da janela na parede, a mancha dele no piso) com o sol, ou a lua, na posição da hora t (6 a 18)."""
        c0, c1, h0, h1 = self.pl.vao
        slide = (12 - t) * 0.05
        cam = self.camera
        win, patch = [], []
        for c, h in ((c0, h1), (c1, h1), (c1, h0), (c0, h0)):
            hp = h * WALL_H
            x, y = cam.to_screen(c, 0)
            win.append((x, y - hp))
            patch.append(cam.to_screen(c + slide * hp / self.pl.sol_desce, hp / self.pl.sol_desce))
        return win, patch

    @staticmethod
    def _hull(pts):
        pts = sorted(set(pts))
        def half(seq):
            out = []
            for p in seq:
                while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                         - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                    out.pop()
                out.append(p)
            return out
        lo, hi = half(pts), half(reversed(pts))
        return lo[:-1] + hi[:-1]

    def _add_poly(self, surf, pts, rgb) -> None:
        """Soma luz num polígono (fundo preto + BLEND_RGB_ADD)."""
        r = pygame.Rect(min(p[0] for p in pts), min(p[1] for p in pts), 1, 1)
        r.width, r.height = int(max(p[0] for p in pts) - r.x) + 2, int(max(p[1] for p in pts) - r.y) + 2
        tmp = pygame.Surface(r.size)
        pygame.draw.polygon(tmp, rgb, [(x - r.x, y - r.y) for x, y in pts])
        surf.blit(tmp, r.topleft, special_flags=pygame.BLEND_RGB_ADD)

    def _draw_sun_floor(self, surf) -> None:
        sun = self._sun()
        if sun is None:
            return
        _win, patch, k = sun
        cx = sum(p[0] for p in patch) / 4
        cy = sum(p[1] for p in patch) / 4
        for grow, val in ((1.2, 26), (1.0, 50), (0.75, 34)):    # bordas suaves: 3 camadas
            pts = [(cx + (x - cx) * grow, cy + (y - cy) * grow) for x, y in patch]
            self._add_poly(surf, pts, (int(val * k), int(val * 0.85 * k), int(val * 0.5 * k)))

    def _draw_sun_beam(self, surf) -> None:
        """Feixe de luz da janela até o piso, com poeira brilhando no ar."""
        sun = self._sun()
        if sun is None:
            return
        win, patch, k = sun
        self._add_poly(surf, self._hull(win + patch), (int(24 * k), int(20 * k), int(10 * k)))
        inner = [((a[0] * 3 + b[0]) / 4, (a[1] * 3 + b[1]) / 4) for a, b in zip(win + patch, patch + win)]
        self._add_poly(surf, self._hull(inner), (int(14 * k), int(12 * k), int(6 * k)))
        rnd = random.Random(7)
        for i in range(14):                                     # poeira: sobe e desce devagar dentro do feixe
            u, v = rnd.random(), rnd.random()
            top = (win[0][0] + (win[1][0] - win[0][0]) * u, win[0][1] + (win[3][1] - win[0][1]) * u)
            bot = (patch[0][0] + (patch[1][0] - patch[0][0]) * u, patch[0][1] + (patch[2][1] - patch[0][1]) * u)
            f = (v + math.sin(self.t * 0.3 + i) * 0.05) % 1.0
            x = top[0] + (bot[0] - top[0]) * f + math.sin(self.t * 0.7 + i * 1.7) * 3
            y = top[1] + (bot[1] - top[1]) * f
            b = int(90 * k * (0.5 + 0.5 * math.sin(self.t * 2 + i)))
            if b > 8:
                surf.fill((b, b, int(b * 0.7)), (int(x), int(y), A, A), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_glow(self, surf) -> None:
        """Luz que soma no piso: sol da janela (de dia) e a mancha embaixo da lâmpada (acesa)."""
        w = self.world
        self._draw_sun_floor(surf)
        if luz.NOVA:
            self.luz.piso(surf)
        if not (w.has_lamp and w.lamp_on):
            return
        for pot in w.pots:
            if pot.lamp:
                if pot.lamp not in self.lights:
                    self.lights[pot.lamp] = procedural.light_pool(pot.lamp)
                pool, drop = self.lights[pot.lamp]
                x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
                surf.blit(pool, (x - pool.get_width() // 2, y - drop), special_flags=pygame.BLEND_RGB_ADD)

    # Uma estrutura, uma lâmpada, uma planta (pedido do Ronan, 21/12): dois pés e uma travessa por vaso, nada de tenda
    SUPORTE_X, SUPORTE_H = 33, 150

    def _draw_suporte(self, surf, pot: Pot) -> None:
        """Os pés da estrutura, atrás da planta."""
        x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
        for px in (x - self.SUPORTE_X, x + self.SUPORTE_X):
            pygame.draw.rect(surf, (16, 16, 20), (px - 2, y - self.SUPORTE_H, 5, self.SUPORTE_H))
            pygame.draw.rect(surf, (52, 54, 62), (px - 1, y - self.SUPORTE_H + 1, 3, self.SUPORTE_H - 1))
            pygame.draw.line(surf, (104, 108, 120), (px - 1, y - self.SUPORTE_H + 1), (px - 1, y - 2))
            pygame.draw.rect(surf, (16, 16, 20), (px - 6, y - 2, 13, 4))
            pygame.draw.rect(surf, (70, 72, 82), (px - 5, y - 2, 11, 2))

    def _draw_lampada(self, surf, pot: Pot) -> None:
        """A travessa e a luminária deste vaso, na frente da planta."""
        x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
        topo = y - self.SUPORTE_H
        key = (pot.lamp, self.world.lamp_on)
        if key not in self.lamps:
            self.lamps[key] = procedural.lamp(*key)
        w = self.SUPORTE_X * 2 + 9
        pygame.draw.rect(surf, (16, 16, 20), (x - w // 2, topo - 3, w, 7))
        pygame.draw.rect(surf, (52, 54, 62), (x - w // 2 + 1, topo - 2, w - 2, 5))
        pygame.draw.line(surf, (104, 108, 120), (x - w // 2 + 1, topo - 2), (x + w // 2 - 1, topo - 2))
        lamp = self.lamps[key]
        surf.blit(lamp, lamp.get_rect(midtop=(x, topo + 2)))

    def _draw_bulbo(self, surf) -> None:
        """A luz do teto, no fio: o interruptor do lado da porta acende e apaga. No quartinho é a mesma da cena da chama."""
        acesa = self.world.luz_acesa
        x, y = self.camera.to_screen(0, 0)
        x, topo = x + 34, y - WALL_H + 17                       # sai do alto da parede da direita, perto do canto
        bx, by = x + round(math.sin(self.t * 0.9) * 1.2) * A // 2, topo + (62 if self.pl.espelhada else 40)
        pygame.draw.line(surf, (34, 28, 30), (x, topo), (bx, by - 12), A)
        if acesa:
            if self.bulbo_luz is None:
                self.bulbo_luz = procedural.glow(24, (15, 11, 5), 1.0)
            surf.blit(self.bulbo_luz, self.bulbo_luz.get_rect(center=(bx, by)), special_flags=pygame.BLEND_RGB_ADD)
        surf.fill((52, 42, 40), (bx - 3, by - 12, 6, 6))                              # o soquete
        vidro = (255, 226, 140) if acesa else (150, 146, 136)
        surf.fill(vidro, (bx - 4, by - 6, 8, 8))
        surf.fill(vidro, (bx - 2, by + 2, 4, 2))
        surf.fill((255, 250, 220) if acesa else (186, 182, 170), (bx - 2, by - 4, 2, 4))

    def _draw_light(self, surf) -> None:
        w, cam = self.world, self.camera
        on = w.lamp_on
        cor, forca, _ = momentos.luz(w.clock.minutes)
        if on and w.has_lamp or w.luz_acesa:
            forca = round(forca * 0.35)                             # a lâmpada segura a noite
        if forca > 0:
            if self._dark_key != (cor, forca):                      # só o quarto: o entorno da tela fica como está
                self._dark_key = (cor, forca)
                self._dark = self._quarto.to_surface(setcolor=(*cor, forca), unsetcolor=(0, 0, 0, 0))
            x0, y0 = cam.to_screen(0, 0)
            surf.blit(self._dark, (x0 - self.bg_origin[0], y0 - self.bg_origin[1]))
        if not on:
            mx, my = self.pl.mesa
            gx, gy = cam.to_screen(mx + 0.4, my + 1.0) if self.pl.espelhada else cam.to_screen(mx + 1.0, my + 0.4)   # brilho do monitor no escuro
            r, x0, y0 = self.monitor_glow.get_rect(center=(gx, gy)), *cam.to_screen(0, 0)
            onde = (r.x - x0 + self.bg_origin[0], r.y - y0 + self.bg_origin[1])
            if self._glow_key != onde:                              # a luz não passa da parede (a mesa do quartinho fica na ponta)
                self._glow_key, self._glow = onde, self.monitor_glow.copy()
                dentro = self._quarto.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 255))
                corte = pygame.Surface(r.size)
                corte.blit(dentro, (-onde[0], -onde[1]))
                self._glow.blit(corte, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            surf.blit(self._glow, r, special_flags=pygame.BLEND_RGB_ADD)
        self._draw_sun_beam(surf)
