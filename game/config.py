"""Constantes do jogo: tela, grade isométrica, tempo e balanço."""
from pathlib import Path

import os
import sys

ROOT = Path(__file__).resolve().parent.parent
FROZEN = getattr(sys, "frozen", False)            # rodando de dentro do executável (PyInstaller)
ASSETS = (Path(sys._MEIPASS) if FROZEN else ROOT) / "assets"
_HOME = Path(sys.executable).resolve().parent if FROZEN else ROOT   # saves e screenshots ao lado do .exe
SAVES = _HOME / "saves"
MUSIC_DIR = _HOME / "musica"                    # músicas do jogador (fora do git e da demo)
MUSIC_VOLUME = 0.45
SCREENS = _HOME / "screens"

# Demo: versão cortada para outras pessoas jogarem. Liga com a variável GROWGAME_DEMO=1
# (o executável da demo já vem com ela ligada: tools/gerar_exe.py --demo).
DEMO = os.environ.get("GROWGAME_DEMO") == "1"
DEMO_DAYS = 7                                     # a demo acaba quando começa o dia 8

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
ROOM_COLS, ROOM_ROWS = 6, 6        # quarto pequeno

# Sprites
SPRITE_W, SPRITE_H = 64, 96

# Tempo: 1 segundo real = 3 minutos de jogo na velocidade 1 (1 dia = 8 min reais)
GAME_MINUTES_PER_SECOND = 3.0
SPEEDS = [1, 10, 60]          # F2 alterna (debug)
LIGHTS_ON_HOUR = 6            # a lâmpada liga às 06:00 e fica acesa "fotoperíodo" horas

# Jogador
PLAYER_SPEED = 3.0            # tiles por segundo
REACH = 1.6                   # distância máxima para interagir (em tiles)

# Genéticas. preco_semente None = não se compra (só sai do prensado).
# Horas de vega e flora: com as fases fixas (game/plant.py), Prensado e Rápida fecham em ~1 dia, a Lenta em ~1,5.
GENETICS = {
    "prensado": {"nome": "Prensado", "veg_h": 6, "flor_h": 10, "rend_base": 20.0,
                 "preco_g": 3.0, "preco_semente": None, "cor_bud": "b"},
    "rapida": {"nome": "Rápida", "veg_h": 5, "flor_h": 8, "rend_base": 28.0,
               "preco_g": 4.0, "preco_semente": 20, "cor_bud": "b"},
    "lenta": {"nome": "Lenta", "veg_h": 10, "flor_h": 16, "rend_base": 55.0,
              "preco_g": 5.0, "preco_semente": 45, "cor_bud": "v"},
}

# Luz: nível 0 = só a janela (luz natural 12/12, fraca); 1 = HPS barata; 2 = LED.
LAMPS = {
    0: {"nome": "Só a janela", "potencia": 0.25, "preco": 0},
    1: {"nome": "HPS barata", "potencia": 0.55, "preco": 90},
    2: {"nome": "LED forte", "potencia": 1.0, "preco": 350},
}
WINDOW_PHOTOPERIOD = 12       # sem lâmpada a planta vive da luz da janela: 12 h de dia

# Economia
START_MONEY = 100
START_SEEDS = {"prensado": 0, "rapida": 0, "lenta": 0}
START_FERT = 0
START_PRENSADO = 0            # o prensado vem do Antonio (DarkChat): cada pedaço, dichavado, solta 1-2 sementes
START_TERRA = 0               # sem terra e sem vaso: compra os dois na Loja com o que sobra do prensado
START_POTS = 0
SMOKE_SECONDS = 4.0           # duração da animação de fumar
# Antonio: o tijolinho do cliente que deu pra trás (game/antonio.py)
TIJOLO_PRICE, TIJOLO_PIECES, ANTONIO_HOURS = 70, 3, 1
# Terra e adubo. O vaso vem vazio: a terra dura N colheitas; o adubo enche ~100% dos nutrientes (dura o ciclo).
TERRA_PRICE, SUPER_SOLO_PRICE = 15, 45
SOIL_CYCLES = {"vegetal": 1, "super": 3}
SOIL_NUTRIENTS = {"vegetal": 0.25, "super": 0.45}   # nutriente que a terra sozinha dá a uma planta nova
ADUBO_PRICE, ADUBO_PREMIUM_PRICE, ADUBO_PREMIUM_CYCLES = 25, 60, 3
POT_PRICE = 60
FIRST_POT_PRICE = 15          # o primeiro vaso (de barro): com a terra, dá os $ 30 que sobram do tijolinho
# Qualidade da flor em 4 cores (o campo "stars" dos lotes guarda o nível 1-4).
TIER_NAMES = {1: "vermelha", 2: "verde", 3: "azul", 4: "dourada"}
TIER_COLORS = {1: "#e0503c", 2: "#5cc85a", 3: "#4aa0ff", 4: "#ffc832"}   # sobre fundo escuro (HUD)
TIER_INK = {1: "#b83224", 2: "#2e8a2c", 3: "#2a62c0", 4: "#a8780e"}      # sobre o fundo claro do PC
STAR_PRICE = {1: 0.6, 2: 1.0, 3: 1.5, 4: 2.2}
LIGHT_TIER_CAP = {0: 1, 1: 2, 2: 3}      # luz que mais iluminou a floração -> melhor cor possível (dourada só curando)
CARE_HEALTH_MIN = 0.7                    # saúde média abaixo disso derruba 1 cor (igual a passar do ponto / colher na mão)
# Mandar abaixo da cor pedida: chance de o comprador aceitar, pela diferença de níveis
LOWER_ACCEPT_BASE = {1: 0.55, 2: 0.20, 3: 0.05}
LOWER_ACCEPT_REP = 0.20                  # + até 20% com reputação 100
LOWER_ACCEPT_RUSH, LOWER_ACCEPT_RUSH_HOURS = 0.10, 3   # chega a 3 h ou menos do prazo final: +10%
LOWER_ACCEPT_MIN, LOWER_ACCEPT_MAX = 0.05, 0.90
# Varal de cura (game/cure.py): item da Loja, trancado até a primeira colheita azul
VARAL_PRICE = 250
CURE_DAYS = {1: 2, 2: 3, 3: 5}           # dias para um lote subir de cada cor (vermelha, verde, azul); só 1 vez

# Loja: tudo chega pelo correio, no mínimo SHOP_DELIVERY_HOURS depois da compra.
SHOP_DELIVERY_HOURS = 5
ZIPLOCK_PACK, ZIPLOCK_PRICE = 10, 8       # saquinhos: cada pedido despachado usa 1
TESOURA_PRICE = 25                        # sem tesoura, a colheita é na mão e perde qualidade
HAND_HARVEST_GRAMS = 0.85                 # colher na mão: 15% menos gramas e pode cair 1 cor
START_ZIPLOCK = 0

# Feira: pedidos de compradores, entrega por motoboy, reputação e calor.
MOTOBOY_FEE = 12                          # cada despacho paga o motoboy
MOTOBOY_HOURS = 1                         # tempo até o comprador receber (e pagar)
ATRAVESSADOR = 0.6                        # vender tudo de uma vez para o atravessador paga 60% do preço
ORDER_ANSWER_HOURS = 4                    # tempo para responder um pedido antes do comprador desistir
ORDER_HOURS = (9, 23)                     # pedidos chegam entre 9h e 23h
REP_START, REP_DELIVERED, REP_FAILED, REP_IGNORED, REP_SEIZED = 15, 4, -12, -1, -3   # começa desconhecido
ORDER_CHANCE_BASE, ORDER_CHANCE_REP = 0.02, 1 / 600   # chance por hora = base + rep * isso (rep 15: ~0,7 pedido/dia)
REP_SMALL_ORDERS = 40                     # abaixo disso só chegam pedidos pequenos (5 ou 10 g)
HEAT_PER_DISPATCH, HEAT_DECAY = 10, 2     # calor sobe a cada despacho (+ gramas/2) e cai 2 por hora
HEAT_RISK_FROM = 60                       # acima disso o motoboy pode rodar numa blitz
DELIVERY_SLOTS = [(0, 15, "hoje à tarde"), (0, 20, "hoje à noite"),
                  (1, 9, "amanhã de manhã"), (1, 15, "amanhã à tarde")]   # (dias depois, hora, rótulo)
BUYERS = ["Magrão", "Tia Cida", "DJ Brisa", "Careca", "Dona Neide", "Rasta", "Professor", "Baixinho",
          "Biscoito", "Playboy da 7", "Fumaça", "Galego"]

# Encontros no quarto (cena de diálogo): quem bate na porta, quando e o que muda.
ENC_HOURS = (9, 21)                       # ninguém bate na porta de madrugada
ENC_VIZINHA_HEAT = 35                     # a vizinha só sente o cheiro com o calor a partir daqui
ENC_VIZINHA_CHANCE, ENC_VIZINHA_COOLDOWN = 0.12, 48    # chance por hora; horas até ela poder voltar
MARTA_GRAMS = 2                           # o que a Dona Marta leva para a dor nas costas
MARTA_AMBAR = 2.0                         # flor âmbar (colhida passada, efeito pesado): ela paga o dobro
ENC_PORTA_REP = 25                        # comprador aparece na porta a partir desta reputação
ENC_PORTA_CHANCE, ENC_PORTA_COOLDOWN = 0.05, 24
ENC_PORTA_GRAMS, ENC_PORTA_HEAT = 5, 12   # leva 5 g na mão; gente na porta esquenta

# Quarto 6x6. Canto do cultivo no fundo; cama na parede da direita; escrivaninha com o PC na da esquerda.
POT_SLOTS = [(2, 1), (2, 2), (1, 2), (1, 1)]  # posições possíveis dos vasos (o 1º já vem, na luz da janela)
LAMP_CENTER = (2.0, 2.0)
SWITCH_POS = (0, 1)           # poste do timer (aparece com a primeira lâmpada)
BED_TILES = [(4, 0), (5, 0)]
DESK_POS = (0, 4)             # escrivaninha + PC de tubo (mercado e loja)
CHAIR_POS = (1, 4)
FAN_POS = (0, 5)              # ventilador de chão, ao lado da escrivaninha
WINDOW_PIECE = 2              # 1º pedaço da parede da direita com a janela grande (ocupa este e o seguinte)
# Vão (vidro) da janela por onde o sol entra: ao longo da parede (c) e altura em fração da parede (0 piso, 1 teto)
WINDOW_OPENING = (2.36, 3.69, 0.35, 0.74)
SUN_DROP = 67                 # px de altura na parede por tile que o raio avança para dentro do quarto
POSTER_PIECE = 2              # pedaço da parede da esquerda com o pôster
PLAYER_START = (4.3, 3.2)
