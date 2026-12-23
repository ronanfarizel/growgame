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

# Tempo: 1 segundo real = 1 minuto de jogo, sempre (Ronan, 21/12). Só corre mais segurando T (roteiro.ACELERA).
GAME_MINUTES_PER_SECOND = 1.0
FIM_DO_DIA = 5               # acordado, o relógio para às 5h: o dia só vira quando ele dorme
SPEEDS = [1, 30, 180]        # F2 alterna (debug)
LIGHTS_ON_HOUR = 6            # dia lá fora e lâmpada acesa a partir das 06:00 (só visual: a planta não depende disso)
LAMP_HOURS = 18               # a lâmpada fica acesa 18 h por dia (visual)
START_DAY, START_HOUR = 0, 19 # o jogo começa na sexta (dia 0) às 19h, o Ronnie chegando do atacadão
WEEKDAYS = ["Sex", "Sáb", "Dom", "Seg", "Ter", "Qua", "Qui"]   # dia 0 = sexta
SLEEP_FROM, WAKE_HOUR = 20, 7 # E na cama a partir das 20h: dorme até as 7h
PLANT_DEATH_FROM_DAY = 8      # na demo (dias 0-7) a planta não morre; depois volta a regra de morte

# Jogador
PLAYER_SPEED = 3.0            # tiles por segundo
REACH = 1.6                   # distância máxima para interagir (em tiles)

# Genéticas. preco_semente None = não se compra (só sai do prensado).
# Ciclo (semente 1 h + muda 2 h + vega + pré-flora 1 h + flora): Prensado 12 h, Rápida 10 h, Lenta 20 h.
# gramas: o que a planta rende, sempre (luz, colheita e cuidado mexem só na cor; só praga sem cuidado tira grama).
# mult: o preço por grama da genética sobre o preço da cor (TIER_PRICE).
GENETICS = {
    "prensado": {"nome": "Prensado", "veg_h": 3, "flor_h": 5, "noites": 1, "gramas": 10,
                 "mult": 1.0, "preco_semente": None, "cor_bud": "b"},
    "rapida": {"nome": "Rápida", "veg_h": 2, "flor_h": 4, "noites": 1, "gramas": 10,
               "mult": 1.0, "preco_semente": 50, "cor_bud": "b"},
    "lenta": {"nome": "Lenta", "veg_h": 6, "flor_h": 10, "noites": 2, "gramas": 22,
              "mult": 1.3, "preco_semente": 90, "cor_bud": "v"},
    # Só no site das genéticas (site = True): as lendárias de verdade, a pedido do Ronan (21/12). Os números são do jogo.
    # arte: usa os desenhos dessa outra genética até ter os próprios.
    "green_crack": {"nome": "Green Crack", "veg_h": 2, "flor_h": 5, "noites": 1, "gramas": 12,
        "mult": 1.4, "preco_semente": 100, "cor_bud": "b", "site": True, "arte": "rapida"},
    "green_poison": {"nome": "Green Poison", "veg_h": 3, "flor_h": 5, "noites": 1, "gramas": 13,
        "mult": 1.5, "preco_semente": 120, "cor_bud": "b", "site": True, "arte": "rapida"},
    "white_widow": {"nome": "White Widow", "veg_h": 4, "flor_h": 7, "noites": 2, "gramas": 26,
        "mult": 1.6, "preco_semente": 150, "cor_bud": "v", "site": True, "arte": "lenta"},
    "og_kush": {"nome": "OG Kush", "veg_h": 4, "flor_h": 7, "noites": 2, "gramas": 27,
        "mult": 1.7, "preco_semente": 170, "cor_bud": "b", "site": True, "arte": "lenta"},
    "sour_diesel": {"nome": "Sour Diesel", "veg_h": 5, "flor_h": 8, "noites": 2, "gramas": 30,
        "mult": 1.7, "preco_semente": 190, "cor_bud": "b", "site": True, "arte": "lenta"},
    "purple_haze": {"nome": "Purple Haze", "veg_h": 5, "flor_h": 9, "noites": 2, "gramas": 30,
        "mult": 1.9, "preco_semente": 220, "cor_bud": "v", "site": True, "arte": "lenta"},
    "colombian_gold": {"nome": "Colombian Gold", "veg_h": 7, "flor_h": 13, "noites": 2, "gramas": 38,
        "mult": 1.7, "preco_semente": 260, "cor_bud": "b", "site": True, "arte": "lenta"},
    # Única: só a Dona Marta dá, em troca do óleo (game/oleo.py). Não vende em lugar nenhum.
    "santa_marta": {"nome": "Santa Marta", "veg_h": 4, "flor_h": 7, "noites": 2, "gramas": 36,
        "mult": 2.2, "preco_semente": None, "cor_bud": "b", "unica": True, "arte": "lenta"},
}
SITE_GENES = [g for g, i in GENETICS.items() if i.get("site")]
SITE_VENDAS = 15              # vendas até alguém passar o link do site das genéticas
# Encomenda: o cliente pede uma genética que você talvez nem tenha, com prazo para plantar, e paga mais por isso.
ENCOMENDA_CHANCE, ENCOMENDA_MAX, ENCOMENDA_BONUS = 0, 2, 1.3    # desligada: cliente só pede o que está anunciado (Ronan, 22/12)
QUALQUER_CHANCE = 0.3         # com o site aberto: parte dos clientes aceita qualquer genética daquela cor

# Luz: nível 0 = só a janela; 1 = HPS; 2 = LED. A luz da floração define a cor (LIGHT_TIER_CAP), não as gramas.
LAMPS = {
    0: {"nome": "Só a janela", "potencia": 0.25, "preco": 0},
    1: {"nome": "HPS", "potencia": 0.55, "preco": 250},
    2: {"nome": "LED forte", "potencia": 1.0, "preco": 900},
    3: {"nome": "Quantum Bar", "potencia": 1.0, "preco": 2500},        # depois da demo
}
WINDOW_PHOTOPERIOD = 12       # dia lá fora: 12 h (só visual)

# Economia (escassa, estilo tycoon). Preço fixo: não tem variação de mercado.
START_MONEY = 70              # o que sobrou do mês: exatamente o tijolinho
START_SEEDS = {"prensado": 0, "rapida": 0, "lenta": 0}
START_PRENSADO = 0            # o prensado vem do Antonio (DarkChat): cada pedaço, dichavado, solta 2 ou 3 sementes
START_TERRA = 0               # sem terra e sem vaso: o vaso e a terra vêm no cartão (história do dia 0)
START_POTS = 0
SMOKE_SECONDS = 6.0           # duração da animação de fumar (a soma das batidas de game/gestos.py)
# Antonio: o tijolinho do cliente que deu pra trás (game/antonio.py)
TIJOLO_PRICE, TIJOLO_PIECES, ANTONIO_HOURS = 70, 3, 1
# Terra. O vaso vem vazio: a terra dura N colheitas inteiras, de qualquer genética.
TERRA_PRICE, SUPER_SOLO_PRICE = 25, 70
SOIL_CYCLES = {"vegetal": 1, "super": 3}
POT_PRICE = 80
RESCISAO = 105               # o que cai na demissão (dia 3): o 2º vaso ($ 80) com terra ($ 25)
FIRST_POT_PRICE = 25          # o primeiro vaso (de barro), no cartão
# Qualidade da flor em 5 cores (o campo "stars" dos lotes guarda o nível 1-5).
# Na tela ela é só uma estrela na cor do nível (pedido do Ronan, 21/12), sem nome nem número: vermelha, verde, azul, roxa
# e dourada. O "3" de "★3" nunca aparece: diz ao pixfont a cor.
TIER_NAMES = {1: "★1", 2: "★2", 3: "★3", 4: "★4", 5: "★5"}
TIER_COLORS = {1: "#e0503c", 2: "#5cc85a", 3: "#4aa0ff", 4: "#b46cff", 5: "#ffc832"}   # sobre fundo escuro (HUD)
TIER_INK = {1: "#b83224", 2: "#2e8a2c", 3: "#2a62c0", 4: "#7a3cc8", 5: "#a8780e"}      # sobre o fundo claro do PC
TIER_PRICE = {1: 18, 2: 30, 3: 48, 4: 68, 5: 98}   # $ por grama para o cliente (vezes o mult da genética)
TOP_TIER = 5
LUZ_RAPIDA = {3: 1.5}         # a Quantum Bar dá a mesma roxa da LED, mas a planta cresce 1,5x mais rápido
LIGHT_TIER_CAP = {0: 2, 1: 3, 2: 4, 3: 4}      # luz que mais iluminou a floração -> cor (janela verde, HPS azul, LED roxa)
# Sem o que ele pediu, dá para oferecer outra flor no chat: chance de aceitar, pela diferença de cores (0 = outra genética,
# da cor pedida ou melhor), mais a confiança daquele cliente
LOWER_ACCEPT_BASE = {0: 0.45, 1: 0.35, 2: 0.10, 3: 0.0}
LOWER_ACCEPT_CONF = 0.50                 # + até 50% com confiança 100
LOWER_ACCEPT_OUTRA = 0.15                # cor abaixo e ainda de outra genética: menos 15%
# Confiança de cada cliente (0 a 100): entregar sobe, brinde sobe mais, furar derruba
CONF_START, CONF_VITIN = 30, 60
CONF_ENTREGA, CONF_BRINDE, BRINDE_MAX = 8, 8, 2      # por entrega; por grama a mais; gramas a mais por pedido
CONF_FUROU, CONF_RODOU, CONF_IGNORADO, CONF_TROCA_RUIM = -30, -5, -5, -4
CONF_FIEL = 80                           # daqui para cima é cliente de confiança (meta do jogo livre)
LOWER_ACCEPT_RUSH, LOWER_ACCEPT_RUSH_HOURS = 0.10, 3   # chega a 3 h ou menos do prazo final: +10%
LOWER_ACCEPT_MIN, LOWER_ACCEPT_MAX = 0.05, 0.95
# Varal de cura (game/cure.py): item da Loja, trancado até a primeira colheita azul. Sobe 1 cor, uma vez;
# dourada só sai de uma roxa.
VARAL_PRICE = 300
VARAL_USADO = 90                         # na casa nova: o varal velho do Marcão (game/despejo.py)
CURE_HOURS = {1: 16, 2: 16, 3: 40, 4: 64}     # horas para um lote subir de cada cor (1, 1, 2 e 3 noites); só 1 vez

# Loja: tudo chega pelo Antonio, SHOP_DELIVERY_HOURS depois da compra (ele só entrega das 8h às 21h).
SHOP_DELIVERY_HOURS = 4
DELIVERY_HOURS = (8, 21)
ZIPLOCK_PACK, ZIPLOCK_PRICE = 10, 20      # saquinhos 1x1: 1 g embalada em cada (game/embalar.py)
ZIPLOCK_CAIXA, ZIPLOCK_CAIXA_PRICE = 50, 90      # a caixa aparece com 3 vasos: com 4 colheitas por dia eram 6 compras de 10
TESOURA_PRICE = 35                        # só colhe com a tesoura de poda
REGADOR_PRICE, REGADOR_CABE = 15, 3       # comprado na Loja; cada enchida na pia rega 3 vezes (Ronan, 21/12)
START_ZIPLOCK = 0

# Feira: pedidos de compradores, entrega pelo Antonio, reputação e movimento.
MOTOBOY_FEE = 30                          # cada corrida do Antonio: valor fixo
MOTOBOY_PAGA = "ronnie"                   # "ronnie": sai do que o cliente paga; "cliente": o cliente paga por fora
MOTOBOY_HOURS = 1                         # tempo até o comprador receber (e pagar)
ATRAVESSADOR = 1 / 3                      # o Atravessador Sinistro paga um terço do preço (verde: $ 10 a grama)
ATRAVESSADOR_HOURS = 1                    # chamou: ele chega em 1 h
ORDER_ANSWER_HOURS = 4                    # tempo para responder um pedido antes do comprador desistir
LEVA_DIA, LEVA_HORAS = 4, (10, 13, 16, 19, 22)   # do dia 4 em diante os pedidos chegam juntos, em levas: menos idas ao PC
ORDER_HOURS = (9, 23)                     # pedidos chegam entre 9h e 23h
ORDER_MIN_GRAMS = 5                       # pedido do DarkChat: no mínimo 5 g, sempre
REP_START, REP_DELIVERED, REP_FAILED, REP_IGNORED, REP_SEIZED = 15, 4, -12, -1, -3   # começa desconhecido
ORDER_CHANCE_BASE, ORDER_CHANCE_REP = 0.08, 1 / 300   # chance por hora com produto anunciado e embalado
ORDER_CHANCE_STOCK, ORDER_CHANCE_MAX = 0.03, 0.7      # + por grama embalada livre: a demanda segue a produção
REP_SMALL_ORDERS = 40                     # abaixo disso só chegam pedidos pequenos (5 ou 10 g)
HEAT_PER_DISPATCH, HEAT_DECAY = 10, 3     # movimento (heat): sobe a cada despacho (+ gramas/2) e cai 3 por hora
HEAT_RISK_FROM = 60                       # acima disso o motoboy pode rodar numa blitz
DELIVERY_SLOTS = [(0, 15, "hoje à tarde"), (0, 20, "hoje à noite"),
                  (1, 9, "amanhã de manhã"), (1, 15, "amanhã à tarde")]   # (dias depois, hora, rótulo)
ENCOMENDA_SLOTS = [(1, 20, "amanhã à noite"), (2, 9, "em 2 dias, de manhã"), (2, 15, "em 2 dias, à tarde"),
                   (2, 20, "em 2 dias, à noite")]
BUYERS = ["Magrão", "Cabelo", "DJ Brisa", "Careca", "Gringo", "Rasta", "Professor", "Baixinho",
          "Biscoito", "Playboy da 7", "Fumaça", "Galego", "Cachinhos", "Foguinho"]
# O rosto de cada um na porta (assets/png/retratos): o apelido tem que combinar com a cara. O resto é o de boné.
ROSTOS = {"Cachinhos": "comprador_b", "Cabelo": "comprador_b", "Professor": "comprador_c", "Galego": "comprador_d",
          "Gringo": "comprador_d", "Biscoito": "comprador_d", "Foguinho": "comprador_e"}

# Encontros no quarto (cena de diálogo): quem bate na porta, quando e o que muda.
ENC_HOURS = (9, 21)                       # ninguém bate na porta de madrugada
# Óleo da Dona Marta (game/oleo.py): 5 g viram 1 frasco, que ela compra por OLEO_PRICE, seja qual for a flor
FRASCO_PRICE, OLEO_GRAMS, OLEO_PRICE, OLEO_DIAS = 15, 5, 200, 2
OLEO_SEMENTES = (1, 2)        # sementes de Santa Marta que ela dá: vendendo o frasco, dando de graça
ENC_PORTA_REP = 25                        # comprador aparece na porta a partir desta reputação
ENC_PORTA_CHANCE, ENC_PORTA_COOLDOWN = 0.05, 24
# Jogo livre: gente do bairro na porta por 1 a 3 g em zip lock, pagando mais pela grama
VAREJO_GRAMS, VAREJO_BONUS, VAREJO_HEAT, VAREJO_COOLDOWN, VAREJO_CHANCE = (1, 3), 1.25, 5, 4, 0.2
ENC_PORTA_GRAMS, ENC_PORTA_HEAT = 5, 12   # leva 5 g na mão; gente na porta é movimento

# Quarto 6x6. Canto do cultivo no fundo; cama na parede da direita; escrivaninha com o PC na da esquerda.
POT_SLOTS = [(2, 1), (2, 2), (3, 2), (3, 1)]  # 4 vasos no máximo; as posições quando o jogo escolhe (testes, save antigo)
JANELA_TILES = POT_SLOTS + [(1, 2), (2, 3), (3, 3)]  # cabem 4 juntos em (2-3, 2-3), com passagem em volta (Ronan, 22/12). (1, 1) fica livre: é por ali que se chega na geladeira e no armário
ESCURO_TILES = [(4, 2), (4, 3)]   # sem sol: só serve para vaso que já ganha uma lâmpada guardada
VASOS_APE_NOVO = 6            # no apê novo cabem mais vasos (game/casa.py)
SWITCH_POS = (0, 1)           # poste do timer (aparece com a primeira lâmpada)
BED_TILES = [(4, 0), (5, 0)]
DESK_POS = (0, 4)             # escrivaninha + PC de tubo (mercado e loja)
CHAIR_POS = (1, 4)                # lixeira, geladeira e fogareiro: game/quarto.py
FAN_POS = (0, 5)              # ventilador de chão, ao lado da escrivaninha
WINDOW_PIECE = 2              # 1º pedaço da parede da direita com a janela grande (ocupa este e o seguinte)
# Vão (vidro) da janela por onde o sol entra: ao longo da parede (c) e altura em fração da parede (0 piso, 1 teto)
WINDOW_OPENING = (2.36, 3.69, 0.35, 0.74)
SUN_DROP = 67                 # px de altura na parede por tile que o raio avança para dentro do quarto
POSTER_PIECE = 2              # pedaço da parede da esquerda com o pôster
PLAYER_START = (4.3, 3.2)
