"""Câmera: segue o jogador e para nos limites do cômodo (centraliza se o cômodo couber na tela)."""
from __future__ import annotations

from game.config import WORLD_W as INTERNAL_W, WORLD_H as INTERNAL_H, WALL_H, TILE_W, TILE_H
from game.iso import grid_to_screen
from game.planta import PREDIO, Planta

TOP_MARGIN = 88      # espaço do HUD em cima
BOTTOM_MARGIN = 112   # espaço da barra de ferramentas embaixo


class Camera:
    def __init__(self, planta: Planta = PREDIO) -> None:
        # limites do cômodo em coordenadas "mundo-tela" (antes do deslocamento)
        self.left = grid_to_screen(0, planta.rows)[0]
        self.right = grid_to_screen(planta.cols, 0)[0]
        self.top = -WALL_H
        self.bottom = grid_to_screen(planta.cols, planta.rows)[1]
        self.ox = self.oy = 0.0

    def follow(self, gx: float, gy: float) -> None:
        sx, sy = grid_to_screen(gx, gy)
        view_h = INTERNAL_H - TOP_MARGIN - BOTTOM_MARGIN
        self.ox = self._axis(sx, self.left, self.right, INTERNAL_W, 0)
        self.oy = self._axis(sy, self.top, self.bottom, view_h, TOP_MARGIN)

    @staticmethod
    def _axis(p, lo, hi, view, margin) -> float:
        size = hi - lo
        if size <= view:                       # cabe: centraliza
            return margin + (view - size) / 2 - lo
        off = margin + view / 2 - p            # segue o jogador
        return min(margin - lo, max(margin + view - hi, off))

    def to_screen(self, gx: float, gy: float) -> tuple[int, int]:
        sx, sy = grid_to_screen(gx, gy)
        return round(sx + self.ox), round(sy + self.oy)

    def tile_origin(self, c: int, r: int) -> tuple[int, int]:
        """Canto de cima-esquerda do retângulo do tile (TILE_W x TILE_H)."""
        x, y = self.to_screen(c, r)
        return x - TILE_W // 2, y
