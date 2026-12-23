"""Opções de vídeo: resolução da janela, resolução da tela cheia e qual das duas usar.

O jogo é sempre desenhado em 1280x720 e ampliado para a resolução escolhida (todas são 16:9). Fica guardado em
saves/opcoes.json, separado da partida.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pygame

from game.config import SAVES, WORLD_W, WORLD_H

ARQUIVO = SAVES / "opcoes.json"
RESOLUCOES = [(960, 540), (1280, 720), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160)]
NATIVA = (WORLD_W, WORLD_H)


def tamanho_real() -> None:
    """Com o zoom do Windows (125%, 150%), pede o monitor em pixels de verdade; senão a imagem sai borrada."""
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def monitor() -> tuple[int, int]:
    return pygame.display.get_desktop_sizes()[0]


def disponiveis(cheia: bool) -> list[tuple[int, int]]:
    """As que cabem no monitor. Em janela tem que sobrar espaço para a barra de título."""
    dw, dh = monitor()
    ok = [r for r in RESOLUCOES if (r[0] <= dw and r[1] <= dh if cheia else r[0] < dw and r[1] < dh)]
    return ok or [RESOLUCOES[0]]


class Video:
    def __init__(self) -> None:
        self.cheia = False
        self.janela, self.tela = NATIVA, NATIVA         # resolução em cada modo
        self.texto_grande = False                       # acessibilidade: legendas e falas em escala 2
        self.efeitos = True                             # efeitos sonoros (a música tem o próprio botão)
        self.movimento_reduzido = False                 # sem tremores nem balanços
        self.luz_nova = True                            # lâmpadas com cor e sombra (game/luz.py)

    @property
    def atual(self) -> tuple[int, int]:
        return self.tela if self.cheia else self.janela

    def padrao(self) -> None:
        """Primeira vez: tela cheia na maior resolução do monitor; em janela (F11), a maior que cabe."""
        self.cheia = True
        self.janela, self.tela = disponiveis(False)[-1], disponiveis(True)[-1]

    def carregar(self, path: Path | None = None) -> None:
        self.padrao()
        path = path or ARQUIVO
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            janela, tela, cheia = tuple(d["janela"]), tuple(d["tela"]), bool(d["cheia"])
        except (OSError, ValueError, KeyError, TypeError):
            return                                       # sem arquivo, ou estragado: fica o padrão
        self.cheia = cheia
        self.texto_grande = bool(d.get("texto_grande", False))
        self.efeitos = bool(d.get("efeitos", True))
        self.movimento_reduzido = bool(d.get("movimento_reduzido", False))
        self.luz_nova = bool(d.get("luz_nova", True))
        if janela in disponiveis(False):                 # trocou de monitor: só vale se ainda couber
            self.janela = janela
        if tela in disponiveis(True):
            self.tela = tela

    def salvar(self, path: Path | None = None) -> None:
        path = path or ARQUIVO
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"janela": self.janela, "tela": self.tela, "cheia": self.cheia,
                                       "texto_grande": self.texto_grande, "efeitos": self.efeitos,
                                       "movimento_reduzido": self.movimento_reduzido, "luz_nova": self.luz_nova}),
                            encoding="utf-8")
        except OSError as e:                             # pasta protegida: vale só para esta vez
            print(f"[video] não deu para guardar as opções: {e}")

    def escolher(self, res: tuple[int, int]) -> None:
        if self.cheia:
            self.tela = res
        else:
            self.janela = res

    def abrir(self) -> pygame.Surface:
        """Abre (ou troca) a janela do jogo do jeito escolhido. Se a placa recusar, volta para a janela nativa."""
        try:
            if self.cheia:
                # resolução menor que a do monitor: ampliação quebrada é suavizada, senão o pixel fica torto
                if monitor()[0] % self.tela[0]:
                    os.environ["PYGAME_FORCE_SCALE"] = "photo"
                else:
                    os.environ.pop("PYGAME_FORCE_SCALE", None)
                return pygame.display.set_mode(self.tela, pygame.SCALED | pygame.FULLSCREEN)
            win = pygame.display.set_mode(self.janela)
            dw, dh = monitor()
            pygame.display.set_window_position(((dw - self.janela[0]) // 2, max(32, (dh - self.janela[1]) // 2)))
            return win
        except pygame.error as e:
            print(f"[video] {self.atual} recusada: {e}")
            self.cheia, self.janela = False, NATIVA
            return pygame.display.set_mode(NATIVA)


_dobro: pygame.Surface | None = None                     # o quadro dobrado, guardado para não criar um por quadro
FAIXAS = 4                                               # em 1920x1080 a redução sozinha levava 5 ms; em faixas, uns 2
_faixas = ThreadPoolExecutor(FAIXAS, thread_name_prefix="ampliar")


def ampliar(img: pygame.Surface, destino: pygame.Surface) -> None:
    """Leva a imagem de 1280x720 para a janela sem borrar.

    Dobro ou triplo: pixel seco. Nas outras ampliações, dobra seco antes de ajustar: em 1920x1080 cada bloco de 2x2 (textos, cenas,
    interface) vira 3x3 exato, e o que é desenhado em pixel simples (o Ronnie) mantém todos do mesmo tamanho.
    """
    global _dobro
    (w, h), (iw, ih) = destino.get_size(), img.get_size()
    if (w, h) == (iw, ih):
        destino.blit(img, (0, 0))
    elif w % iw == 0 and h % ih == 0:
        pygame.transform.scale(img, (w, h), destino)
    elif w > iw:
        if _dobro is None or _dobro.get_size() != (iw * 2, ih * 2) or _dobro.get_bitsize() != img.get_bitsize():
            _dobro = pygame.Surface((iw * 2, ih * 2), 0, img)
        pygame.transform.scale(img, (iw * 2, ih * 2), _dobro)
        if h % (FAIXAS * 3) or ih % (FAIXAS * 2):           # a emenda das faixas tem que cair entre dois blocos
            pygame.transform.smoothscale(_dobro, (w, h), destino)
            return
        a, b = ih * 2 // FAIXAS, h // FAIXAS
        partes = [(_dobro.subsurface((0, i * a, iw * 2, a)), (w, b), destino.subsurface((0, i * b, w, b))) for i in range(FAIXAS)]
        list(_faixas.map(lambda p: pygame.transform.smoothscale(*p), partes))
    else:
        pygame.transform.smoothscale(img, (w, h), destino)
