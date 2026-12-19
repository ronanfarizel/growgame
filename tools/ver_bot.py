r"""Assistir o bot jogando a demo, numa janela, em ritmo de gente (ele anda, lê as falas e mexe no PC).

Uso (de dentro da pasta do projeto):
    .venv\Scripts\python tools\ver_bot.py                 joga sem parar (acabou a demo, começa outra)
    .venv\Scripts\python tools\ver_bot.py --ritmo 4       já começa 4x mais rápido
    .venv\Scripts\python tools\ver_bot.py --uma-vez       só uma partida

Teclas na janela: + e - mudam o ritmo (1 a 16x), Espaço pausa, Esc ou fechar a janela sai.
Não lê nem grava o save do jogador. Quem decide é o mesmo bot de tools/bot_7dias.py.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bot_7dias as base  # noqa: E402

for _v in ("SDL_VIDEODRIVER", "SDL_AUDIODRIVER"):      # o bot pede a tela de mentira; aqui é de verdade
    if os.environ.get(_v) == "dummy" and "--sem-janela" not in sys.argv:
        del os.environ[_v]

import pygame  # noqa: E402

from game import contatos, guia, roteiro  # noqa: E402
from game.config import DESK_POS, FPS, PLAYER_SPEED, WINDOW_PIECE  # noqa: E402
from game.player import SCREEN_DIRS  # noqa: E402
from game.procedural import DOOR_PIECE  # noqa: E402

base.WAIT_SPEED = 1            # esperas em x10 (dá para ver a planta crescer); o bot sem janela usa x60
RITMOS = [1, 2, 4, 8, 16]
DT = base.DT


class BotNaTela(base.Bot):
    def __init__(self, seed: int, ritmo: int = 1) -> None:
        super().__init__(seed, janela=True)
        self.ritmo, self.pausado = ritmo, False
        self.n, self.parado, self.topo = 0, 0.0, None
        self._draw = type(self.g).draw.__get__(self.g)
        self._step = self.g.step
        self.g.draw = self.quadro
        self.g.step = self.passo
        self.linger = 0.0
        self.titulo()

    # ---------- janela ----------
    def titulo(self) -> None:
        estado = "PAUSADO" if self.pausado else f"{self.ritmo}x"
        pygame.display.set_caption(f"Bot jogando ({estado})   + / - ritmo   Espaço pausa   Esc sai")

    def teclas(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                raise SystemExit(0)
            if ev.type == self.g.music_end:
                self.g.music.handle(ev)
            elif ev.type == pygame.KEYDOWN:
                i = RITMOS.index(self.ritmo)
                if ev.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    self.ritmo = RITMOS[min(i + 1, len(RITMOS) - 1)]
                elif ev.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    self.ritmo = RITMOS[max(i - 1, 0)]
                elif ev.key == pygame.K_SPACE:
                    self.pausado = not self.pausado
                self.titulo()

    def quadro(self) -> None:
        """Mostra 1 quadro a cada `ritmo` passos do jogo, a 60 por segundo."""
        self.n += 1
        if self.n % self.ritmo:
            return
        self._draw()
        self.g.clock.tick(FPS)
        self.teclas()
        while self.pausado:
            self.g.clock.tick(30)
            self.teclas()

    # ---------- ritmo de gente ----------
    def esperar(self, segundos: float) -> None:
        for _ in range(int(segundos / DT)):
            self._step([], DT)

    def leitura(self, top) -> float:
        """Segundos que um jogador leva antes de apertar a próxima tecla nesta tela."""
        nome = type(top).__name__
        if nome == "DialogScene":
            return 0.9 + 0.035 * len((top.step or {}).get("text", "x" * 45))
        if nome == "HistoriaScene":
            return 1.6 + 0.04 * len(top.falas[min(top.i, len(top.falas) - 1)])
        return {"WindowScene": 4.0, "InspectScene": 4.0, "EmbalarScene": 0.5, "PCScene": 0.6}.get(nome, 0.0)

    def passo(self, evs, dt) -> None:
        top = self.g.scenes[-1]
        if top is not self.topo:
            self.topo, self.parado = top, 0.0
        if type(top).__name__ == "DialogScene" and (not top.started() or (top.step and top.typing())):
            self.parado = 0.0                             # a fala ainda está aparecendo: deixa terminar
            evs = []
        self.parado += dt
        if evs and self.parado < self.leitura(top):
            evs = []                                      # ainda lendo (o bot aperta de novo depois)
        elif evs:
            self.parado = 0.0
        self._step(evs, dt)
        if self.linger:
            t, self.linger = self.linger, 0.0
            self.esperar(t)

    def andar(self, x: float, y: float) -> None:
        """Anda até (x, y) desviando dos móveis, em vez de teleportar."""
        p, w = self.gs.player, self.w
        ini, fim = (math.floor(p.x), math.floor(p.y)), (math.floor(x), math.floor(y))
        veio, fila = {ini: None}, deque([ini])
        while fila and fim not in veio:
            c, r = fila.popleft()
            for q in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if q not in veio and not w.blocked(*q):
                    veio[q] = (c, r)
                    fila.append(q)
        rota, q = [(x, y)], veio.get(fim)
        while q is not None and q != ini:
            rota.append((q[0] + 0.5, q[1] + 0.5))
            q = veio[q]
        if q == ini and len(rota) > 1:
            rota.append((ini[0] + 0.5, ini[1] + 0.5))
        for tx, ty in reversed(rota):
            while (d := math.hypot(tx - p.x, ty - p.y)) > 0.02:
                passo = min(d, PLAYER_SPEED * DT)
                dx, dy = (tx - p.x) / d, (ty - p.y) / d
                self._step([], DT)                        # o tempo corre (e zera a animação); depois move
                p.x, p.y, p.moving = p.x + dx * passo, p.y + dy * passo, True
                p.facing = max(SCREEN_DIRS, key=lambda k: SCREEN_DIRS[k][0] * dx + SCREEN_DIRS[k][1] * dy)
                self._anim = getattr(self, "_anim", 0.0) + DT
                p.anim_t = self._anim
                if self.gs.busy() or self.g.scenes[-1] is not self.gs:
                    p.x, p.y = x, y                       # algo abriu no caminho: chega de uma vez
                    break
        p.moving = False

    def near(self, c: int, r: int) -> None:
        p = self.gs.player
        x0, y0 = p.x, p.y
        super().near(c, r)
        x1, y1 = p.x, p.y
        p.x, p.y = x0, y0
        self.andar(x1, y1)

    def decide(self) -> list:
        alvo = guia.atual(self.w).alvo
        if alvo == "mesa":
            self.near(*DESK_POS)
        elif alvo == "porta":
            self.andar(0.6, DOOR_PIECE + 0.5)
        elif alvo == "janela":
            self.andar(WINDOW_PIECE + 1.0, 0.6)
        if self.g.scenes[-1] is not self.gs or self.gs.busy() or self.w.pending_encounter or self.gs.door:
            return []                                     # bateram na porta enquanto ele andava
        evs = super().decide()
        if self.g.scenes[-1] is not self.gs or self.w.pending_encounter or self.gs.door:
            return []
        if evs:
            self.cool = max(self.cool, 45)
        return evs

    def do_pc(self, pc) -> list:
        w = self.w
        if self.pc_wait:
            if self.pc_wait[0] == "contato" and not contatos.typing(w, self.pc_wait[1]):
                self.esperar(2.5)                         # lê a última mensagem
        elif self.pc_job is not None:
            self.esperar(0.6)
            pc.app = self.pc_job.app
            self.esperar(0.8)
            self.linger = 1.5                             # deixa ver o app depois de mexer
        else:
            self.linger = 0.0
        if self.g.scenes[-1] is not pc:
            return []
        return super().do_pc(pc)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ritmo", type=int, default=1, choices=RITMOS)
    ap.add_argument("--semente", type=int, default=12345)
    ap.add_argument("--uma-vez", action="store_true", help="para no fim da demo em vez de recomeçar")
    ap.add_argument("--sem-janela", action="store_true", help="teste: mesma lógica, sem abrir janela")
    args = ap.parse_args()
    semente, ritmo = args.semente, args.ritmo
    while True:
        bot = BotNaTela(semente, ritmo)
        r = bot.run()
        print(f"semente {semente}: {'ERRO' if r.erro else 'fim da demo'} {r.fim} {r.aceite()}", flush=True)
        if r.erro:
            print(r.erro)
            raise SystemExit(1)
        bot.esperar(8)                                    # mostra o resumo do fim da demo
        if args.uma_vez:
            return
        semente, ritmo = semente + 1000, bot.ritmo


if __name__ == "__main__":
    main()
