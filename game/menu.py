"""Menu: a janela do quarto com a cortina balançando e as opções na parede, à direita dela.

Abre ao iniciar o jogo (main.py run) e com Esc no quarto (aí "Continuar" volta para a partida, que fica parada).
Setas/WASD ou mouse escolhem; E, Enter, Espaço ou clique confirmam; Esc volta.
Páginas: principal, Opções (vídeo e música) e Vídeo (tela cheia e resolução, game/video.py).
"""
from __future__ import annotations

import math

import pygame

from game import pixfont, save as savefile, sons, ui, video
from game.config import INTERNAL_W, INTERNAL_H
from game.hudart import frame, CREAM, GOLD
from game.janela import WindowScene

MINUTOS = 18 * 60                # pôr do sol em cheio (hora da arte, sem fundir com a vizinha)
MENU_X = 506                     # centro da parede vazia, à direita da janela (px do HUD)
TITULO_Y, LISTA_Y = 62, 138
BOTAO, VAO = (196, 30), 36
BOTAO_VIDEO, VAO_VIDEO, LISTA_VIDEO_Y = (196, 24), 27, 132      # mais opções: botões mais baixos
VOLTA = {"opcoes": "principal", "video": "opcoes"}
SUBTITULO = {"principal": "um vaso, uma janela e um salário mínimo", "opcoes": "Opções", "video": "Vídeo"}


class MenuScene(WindowScene):
    fechada = False                    # no menu a vista está sempre aberta

    def __init__(self, game, game_scene, pausa: bool = False) -> None:
        super().__init__(game, game_scene, minutos=MINUTOS)
        self.pausa = pausa                     # aberto com Esc: a partida está parada embaixo
        self.pagina = "principal"
        self.i = 0
        self.salvou = False
        self.certeza: str | None = None        # opção que perde a partida: pede para apertar de novo

    # ---------- opções ----------
    def opcoes(self) -> list[tuple]:
        """[(id, texto)] da página. Resolução vem como id ("res", (largura, altura))."""
        if self.pagina == "opcoes":
            v = self.game.video
            return [("video", "Vídeo"), ("musica", f"Música: {'ligada' if self.game.music.on else 'desligada'}"),
                    ("efeitos", f"Efeitos sonoros: {'ligados' if v.efeitos else 'desligados'}"),
                    ("texto", f"Texto grande: {'sim' if v.texto_grande else 'não'}"),
                    ("movimento", f"Movimento reduzido: {'sim' if v.movimento_reduzido else 'não'}"),
                    ("luz", f"Luz do quarto: {'completa' if v.luz_nova else 'simples'}"),
                    ("voltar", "Voltar")]
        if self.pagina == "video":
            v = self.game.video
            res = [(("res", r), f"{'✓ ' if r == v.atual else ''}{r[0]} x {r[1]}") for r in video.disponiveis(v.cheia)]
            return [("tela", f"Tela cheia: {'sim' if v.cheia else 'não'}"), *res, ("voltar", "Voltar")]
        ops = []
        if self.pausa or savefile.DEFAULT.exists():
            ops.append(("continuar", "Continuar"))
        if self.pausa:
            ops.append(("salvar", "Jogo salvo!" if self.salvou else "Salvar jogo"))
        return ops + [("novo", "Começar novo jogo"), ("opcoes", "Opções"),
                      ("sair", "Salvar e sair" if self.pausa and self.salvavel() else "Sair")]

    def salvavel(self) -> bool:
        return self.game.salva_sozinho and savefile.da_para_salvar(self.game)

    def ir(self, pagina: str, em: str | None = None) -> None:
        """Troca de página; em = a opção que fica marcada."""
        self.pagina, self.certeza, self.i = pagina, None, 0
        self.i = next((i for i, (op, _) in enumerate(self.opcoes()) if op == em), 0)

    def voltar(self) -> None:
        if self.pagina in VOLTA:
            self.ir(VOLTA[self.pagina], em=self.pagina)
        elif self.pausa:
            self.game.pop()

    def rect(self, i: int) -> pygame.Rect:
        size, vao, y = (BOTAO_VIDEO, VAO_VIDEO, LISTA_VIDEO_Y) if self.pagina in VOLTA else (BOTAO, VAO, LISTA_Y)
        r = pygame.Rect(0, 0, *size)
        r.midtop = (MENU_X, y + vao * i)
        return r

    def mover(self, i: int) -> None:
        i %= len(self.opcoes())
        if i != self.i:
            self.i, self.certeza = i, None

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_UP, pygame.K_w):
                self.mover(self.i - 1)
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.mover(self.i + 1)
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE):
                self.escolher()
            elif ev.key == pygame.K_ESCAPE:
                self.voltar()
        elif ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            pos = self.game.to_hud(ev.pos)
            hit = next((i for i in range(len(self.opcoes())) if self.rect(i).collidepoint(pos)), None)
            if hit is not None:
                self.mover(hit)
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self.escolher()

    def escolher(self) -> None:
        op = self.opcoes()[self.i][0]
        perde = (op == "novo" and (self.pausa or savefile.DEFAULT.exists())) \
            or (op == "sair" and self.pausa and not self.salvavel())
        if perde and self.certeza != op:
            self.certeza = op
            return
        sons.play("meta" if op == "novo" else "chat")
        if op == "continuar":
            if self.pausa:
                self.game.pop()
            else:
                self.continuar_save()
        elif op == "salvar":
            gs = self.game.scenes[0]
            gs.sync_world()
            savefile.save(gs.world, savefile.DEFAULT)
            self.salvou = True
        elif op == "novo":
            self.game.novo_jogo()
        elif op in ("opcoes", "video"):
            self.ir(op)
        elif op == "voltar":
            self.voltar()
        elif op == "musica":
            self.game.music.toggle()
        elif op in ("efeitos", "texto", "movimento", "luz"):
            v = self.game.video
            if op == "efeitos":
                v.efeitos = not v.efeitos
            elif op == "texto":
                v.texto_grande = not v.texto_grande
            elif op == "luz":
                v.luz_nova = not v.luz_nova
            else:
                v.movimento_reduzido = not v.movimento_reduzido
            self.game.aplicar_acessibilidade()
            v.salvar()
        elif op == "tela":
            self.game.alternar_tela()
        elif op[0] == "res":
            if op[1] != self.game.video.atual:
                self.game.trocar_resolucao(op[1])
        elif op == "sair":
            self.game.running = False

    def continuar_save(self) -> None:
        w = savefile.load(savefile.DEFAULT)
        if w is not None:
            self.game.novo_jogo(w)

    # ---------- desenho ----------
    def _draw_hud(self, hud, k: float) -> None:
        y = TITULO_Y + round(math.sin(self.t * 1.2) * 1.5)
        tw = pixfont.width("GrowGame", 4)
        ui.text(hud, "GrowGame", (MENU_X - tw // 2 + 3, y + 3), pygame.Color("#1c1410"), scale=4)
        ui.text(hud, "GrowGame", (MENU_X - tw // 2, y), GOLD, scale=4)
        ui.text(hud, SUBTITULO[self.pagina], (MENU_X, y + 48), CREAM, anchor="midtop")
        for i, (op, label) in enumerate(self.opcoes()):
            r = self.rect(i)
            on = i == self.i
            hud.blit(frame("papel" if on else "placa", r.w, r.h), r)
            txt = {"novo": "Apagar a partida atual?", "sair": "Perder o que não salvou?"}[op] if self.certeza == op else label
            if on:
                ui.ink(hud, txt, (r.centerx, r.y + (r.h - 12) // 2), anchor="midtop")
            else:
                ui.text(hud, txt, (r.centerx, r.y + (r.h - 12) // 2), CREAM, anchor="midtop")
        ui.text(hud, "Setas ou mouse · E confirma · F11 tela cheia", (MENU_X, INTERNAL_H - 20), ui.SOFT,
                anchor="midtop")
