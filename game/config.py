"""Constantes do jogo: tela, grade isométrica, tempo e balanço."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SAVES = ROOT / "saves"
SCREENS = ROOT / "screens"

# Tela: o mundo é desenhado em 1280x720 (sprites 64x96); o HUD em 640x360, ampliado x2 por cima.
WORLD_W, WORLD_H = 1280, 720
INTERNAL_W, INTERNAL_H = 640, 360     # camada do HUD
HUD_SCALE = 2
SCALE = 1                             # mundo -> janela
ART_SCALE = 2                         # arte gerada por código é desenhada em 1x e ampliada x2
FPS = 60
TITLE = "GrowGame"

# Grade isométrica 2:1
TILE_W, TILE_H = 128, 64
WALL_H = 176
ROOM_COLS, ROOM_ROWS = 8, 8

# Sprites
SPRITE_W, SPRITE_H = 64, 96

# Tempo: 1 segundo real = 1 minuto de jogo na velocidade 1 (1 dia = 24 min reais)
GAME_MINUTES_PER_SECOND = 1.0
SPEEDS = [1, 10, 60]          # F2 alterna (debug)
LIGHTS_ON_HOUR = 6            # a lâmpada liga às 06:00 e fica acesa "fotoperíodo" horas

# Jogador
PLAYER_SPEED = 3.0            # tiles por segundo
REACH = 1.6                   # distância máxima para interagir (em tiles)

# Genéticas (protótipo: duas)
GENETICS = {
    "rapida": {"nome": "Rápida", "veg_dias": 1, "flor_dias": 1.5, "rend_base": 28.0,
               "preco_g": 4.0, "preco_semente": 20, "cor_bud": "b"},
    "lenta": {"nome": "Lenta", "veg_dias": 2, "flor_dias": 3, "rend_base": 55.0,
              "preco_g": 5.0, "preco_semente": 45, "cor_bud": "v"},
}

# Lâmpadas: nível -> potência e preço
LAMPS = {
    1: {"nome": "Lâmpada fraca", "potencia": 0.6, "preco": 0},
    2: {"nome": "LED forte", "potencia": 1.0, "preco": 350},
}

# Economia
START_MONEY = 150
START_SEEDS = {"rapida": 3, "lenta": 0}
START_FERT = 2
FERT_PACK = 5
FERT_PACK_PRICE = 30
POT_PRICE = 120
POT_SLOTS = [(2, 2), (4, 2), (2, 4), (4, 4)]   # posições possíveis dos vasos
TABLE_POS = (6, 1)
SWITCH_POS = (0, 6)
LAMP_CENTER = (3.5, 3.5)
STAR_PRICE = {1: 0.7, 2: 1.0, 3: 1.4}
