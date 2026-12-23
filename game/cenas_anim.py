"""Como os cartões da história se mexem: cada cena tem uma sequência de (quadro, segundos), não um loop igual.

Por cima dos quadros do Gemini, cada pessoa (ELENCO) é recortada em camadas (corpo, cabeça, mão) que andam 1 px:
respira, acena nas ênfases, pisca com meia pálpebra e só abre a boca enquanto a fala DELA está na tela.
Nada é redesenhado: os recortes, as pálpebras e a boca usam as cores da própria imagem, em pixels inteiros.
O ônibus balança, com a cidade passando nas janelas: cenas/onibus_cidade.png, que rola atrás dos vidros
(transparentes nos quadros do ônibus). Cena sem sequência aqui alterna os quadros como antes.
Com ui.MOVIMENTO falso (Movimento reduzido) só o piscar continua.
"""
from __future__ import annotations

import math
from collections import deque
from functools import lru_cache

import pygame

from game import ui
from game.config import ASSETS, INTERNAL_W

PADRAO = 0.32                    # segundos por quadro, sem sequência própria
SEQUENCIAS = {
    # atacadão: 1 = parado, 2 = piscando, 0 = bufando, 3 = enxugando a testa, 4 e 5 = a luva subindo e descendo
    # (o gesto da testa vem cedo: o cartão fica uns 5 s na tela)
    "atacadao": [(1, 1.1), (4, 0.11), (5, 0.11), (3, 1.2), (5, 0.09), (4, 0.11), (1, 0.7), (0, 0.8), (1, 1.2),
                 (2, 0.14), (1, 1.1)],
    # 0 = olhos abertos, 1 = piscando, 2 = bufando
    "onibus": [(0, 2.2), (1, 0.14), (0, 1.4), (2, 0.8), (0, 1.8), (1, 0.12), (0, 0.16), (1, 0.12)],
    # o gesto depois da notícia: fica de cabeça baixa e leva a mão ao rosto (conta do começo do cartão, não da cena)
    "demissao_abatido": [(0, 1.9), (2, 0.16), (1, 600.0)],
    "elevador": [(0, 1.6), (1, 0.14), (0, 1.0), (2, 1.5), (0, 0.8), (1, 0.14)],      # 2 = olha o andar
}
PARADO = {"atacadao": 1}         # o quadro de descanso (sem nada aqui: 0)
PISCANDO = {"atacadao": 2, "onibus": 1, "elevador": 1}     # vira pálpebra por cima do descanso, com meia pálpebra
# As poses entram só na parte que muda ("area"), por cima do descanso: assim o cenário não treme a cada troca.
# sopro: onde está o vapor da bufada, que cresce, anda e some. entra: como a pose chega sem troca seca.
POSES = {
    "atacadao": {0: {"area": (165, 26, 130, 126), "sopro": (260, 117, 36, 34)},
                 3: {"area": (92, 26, 182, 318)},
                 4: {"area": (100, 168, 200, 177)}, 5: {"area": (100, 110, 200, 235)}},
    "demissao_abatido": {1: {"area": (104, 55, 221, 300)}, 2: {"area": (104, 55, 221, 300)}},   # 2 = a mão subindo
    "onibus": {2: {"area": (240, 26, 125, 142), "sopro": (334, 122, 34, 32)}},
    "elevador": {2: {"area": (112, 24, 90, 118), "entra": "pisca"}},
}
DO_CARTAO = ("demissao_abatido",)                          # a sequência recomeça a cada cartão
MEIO = {("demissao_gerente", "demissao_envelope"): "demissao_meio",      # a mão do chefe a caminho do envelope
        ("demissao_envelope", "demissao_abatido"): "demissao_meio"}
MEIO_S = 0.17
DISSOLVE = 0.14                  # segundos da passagem entre duas imagens do mesmo lugar
SEQUENCIAS["contas"] = [(0, 3.4), (1, 3.8)]                # 1 = a lágrima desceu
POSES["contas"] = {1: {"area": (350, 84, 66, 72), "entra": "pisca"}}
CIDADE = "onibus_cidade"
CIDADE_PX_S = 90                 # velocidade da rua (px do HUD por segundo)
CIDADE_Y = 0

# --- quem está em cada cena (coordenadas em px da imagem 640x360) ------------------------------------------------
# contorno: linha folgada em volta da pessoa; o recorte encosta sozinho no traço escuro. O último ponto liga no
#           primeiro por dentro do corpo: é ali que a parte que respira termina.
# cabeca:   até onde vai a cabeça (com o pescoço). olhos: retângulos. respira: (período, atraso) em segundos.
_CONTORNO_RONNIE = [(120, 215), (128, 188), (134, 170), (142, 160), (160, 150), (178, 144), (186, 140), (187, 134),
                    (180, 126), (179, 108), (183, 104), (183, 85), (190, 72), (205, 63), (222, 61), (240, 66),
                    (254, 78), (263, 90), (262, 104), (259, 125), (256, 145), (255, 158), (262, 170), (268, 190),
                    (277, 215)]
_CHEFE = {
    "contorno": [(455, 190), (468, 168), (474, 158), (488, 149), (484, 130), (479, 118), (477, 105), (480, 90),
                 (492, 78), (510, 73), (530, 77), (545, 92), (547, 110), (550, 120), (545, 135), (545, 137),
                 (556, 141), (575, 150), (584, 163), (587, 172), (592, 190)],
    "cabeca": [(470, 60), (560, 60), (556, 137), (541, 137), (536, 141), (533, 150), (528, 157), (520, 165),
               (514, 171), (511, 171), (508, 166), (503, 161), (498, 160), (493, 155), (489, 150), (470, 148)],
    "olhos": [(487, 119, 8, 4), (507, 119, 11, 4)],
    "respira": (3.9, 1.3), "pisca": 4.3,
}
_CHEFE_FALANDO = _CHEFE | {
    "boca": "chefe",
    "sobrancelhas": [(484, 111, 13, 7), (501, 110, 22, 8)],
    "mao": [(427, 227), (412, 230), (397, 248), (399, 263), (412, 266), (424, 263), (438, 262), (444, 246), (447, 241)],
}
ELENCO = {
    "demissao_gerente": [
        {"contorno": _CONTORNO_RONNIE,
         "cabeca": [(170, 50), (272, 50), (270, 158), (251, 160), (247, 166), (240, 173), (232, 177), (222, 179),
                    (207, 178), (198, 171), (192, 161), (187, 151), (184, 146), (170, 134)],
         "olhos": [(215, 117, 15, 7), (243, 119, 10, 7)], "respira": (3.3, 0.0), "pisca": 3.1},
        _CHEFE],
    "demissao_abatido": [
        {"contorno": _CONTORNO_RONNIE,
         "cabeca": [(170, 50), (272, 50), (270, 161), (252, 163), (248, 169), (242, 176), (234, 180), (222, 181),
                    (207, 180), (198, 173), (192, 163), (187, 152), (184, 147), (170, 136)],
         "olhos": [(215, 121, 16, 8), (243, 124, 10, 7)], "respira": (4.4, 0.0), "pisca": 3.7,
         "desaba": 2},                                     # entra com a cabeça ainda de pé e ela cai
        _CHEFE],
}
ELENCO["demissao_abatido_2"] = [_CHEFE]
ELENCO["demissao_abatido_1"] = [                           # a testa apoiada na mão: cabeça, braço e peito sobem juntos
    {"contorno": [(122, 222), (133, 195), (142, 176), (150, 166), (165, 158), (190, 150), (203, 147), (206, 141),
                  (205, 125), (213, 121), (216, 108), (222, 94), (237, 86), (255, 86), (272, 94), (282, 108), (288, 122),
                  (286, 140), (288, 160), (287, 185), (292, 205), (297, 222)],
     "cabeca": [(110, 60), (330, 60), (330, 240), (110, 240)], "olhos": [], "respira": (3.4, 0.0), "pisca": 9},
    _CHEFE]
ELENCO["demissao_envelope"] = [ELENCO["demissao_gerente"][0] | {"olhos": [(215, 116, 15, 8), (242, 117, 12, 10)]},
                               _CHEFE_FALANDO]

# No ônibus o fundo é escuro como o traço: contorno rente, seguido na imagem ("escuro": 0 = só o vidro é fundo)
_COSTAS_ONIBUS = [(182, 215), (184, 200), (187, 188), (190, 179), (196, 172), (203, 166), (210, 161), (210, 151),
                  (216, 147), (228, 145), (234, 138), (238, 128), (243, 122), (254, 118), (263, 118)]
_OMBRO_ONIBUS = [(337, 139), (352, 137), (352, 190), (350, 215)]
_CONTORNO_ONIBUS = _COSTAS_ONIBUS + [
    (261, 113), (256, 108), (253, 104), (252, 90), (252, 83), (253, 66), (254, 60), (257, 54), (259, 50), (263, 46),
    (268, 42), (274, 39), (284, 36), (308, 36), (312, 38), (320, 42), (325, 46), (329, 50), (331, 54), (333, 60),
    (335, 82), (334, 90), (333, 118), (335, 121), (335, 132), (332, 139)] + _OMBRO_ONIBUS
_CONTORNO_OLHOS = _COSTAS_ONIBUS + [
    (262, 113), (258, 110), (256, 104), (256, 90), (258, 84), (258, 60), (263, 54), (267, 50), (273, 45), (283, 38),
    (293, 36), (307, 36), (318, 39), (328, 44), (335, 51), (339, 57), (339, 83), (337, 95), (334, 101), (334, 125),
    (336, 129), (334, 138)] + _OMBRO_ONIBUS
_CONTORNO_ELEVADOR = [(42, 215), (46, 203), (54, 199), (48, 195), (49, 183), (56, 165), (62, 148), (78, 137),
                      (79, 127), (90, 120), (98, 119), (106, 108), (113, 100), (137, 98), (124, 84), (121, 72),
                      (119, 55), (126, 42), (140, 32), (160, 29), (178, 31), (192, 42), (196, 60), (197, 75),
                      (196, 90), (198, 105), (194, 118), (200, 130), (210, 140), (220, 160), (225, 190), (228, 215)]
_CABECA_ONIBUS = [(240, 20), (345, 20), (345, 128), (338, 134), (336, 145), (330, 154), (322, 160), (310, 162),
                  (304, 165), (294, 165), (288, 160), (278, 152), (268, 145), (261, 139), (261, 119), (240, 119)]
_CABECA_ELEVADOR = [(110, 20), (205, 20), (205, 108), (196, 112), (192, 120), (186, 125), (178, 128), (177, 135),
                    (172, 140), (163, 140), (154, 133), (145, 124), (135, 119), (134, 112), (136, 98), (110, 98)]
_ATACADAO = {
    "contorno": [(118, 200), (124, 172), (134, 160), (150, 150), (165, 142), (178, 138), (184, 133), (186, 116),
                 (172, 106), (171, 90), (172, 60), (180, 45), (195, 34), (210, 30), (232, 31), (249, 42), (255, 55),
                 (256, 80), (257, 100), (261, 112), (261, 126), (257, 134), (253, 150), (269, 153), (280, 170), (288, 185),
                 (291, 200)],
    "cabeca": [(165, 20), (270, 20), (270, 130), (255, 138), (250, 146), (244, 152), (238, 157), (230, 158),
               (229, 165), (210, 165), (204, 161), (198, 157), (191, 150), (184, 144), (181, 136), (184, 130),
               (165, 118)],
    "escuro": 125, "miolo": [(205, 60), (248, 60), (251, 120), (249, 135), (225, 150), (200, 120)],
    "olhos": [(208, 90, 16, 6), (241, 90, 13, 6)],
    "fechado": [(206, 88, 22, 12), (240, 88, 15, 10)], "fechado_em": (0, -1), "respira": (2.6, 0.0)}      # cansado: respira mais rápido
_ONIBUS = {"contorno": _CONTORNO_ONIBUS, "escuro": 0, "cabeca": _CABECA_ONIBUS, "respira": (3.6, 0.5), "atrasa": 0.09,
           "olhos": [(286, 87, 19, 12), (321, 87, 12, 12)], "fechado": [(283, 84, 25, 18), (319, 84, 15, 18)]}
_ELEVADOR = {"contorno": _CONTORNO_ELEVADOR, "cabeca": _CABECA_ELEVADOR, "respira": (3.7, 0.4),
             "olhos": [(157, 74, 14, 9), (184, 74, 9, 10)], "fechado": [(154, 71, 21, 16), (181, 71, 14, 16)]}
ELENCO |= {
    "atacadao": [_ATACADAO],
    "atacadao_3": [],                                      # braço na testa: só a luva passa (SOLTOS)
    "atacadao_4": [], "atacadao_5": [],                    # de passagem
    "onibus": [_ONIBUS],
    "onibus_olhos": [_ONIBUS | {"contorno": _CONTORNO_OLHOS, "olhos": [], "fechado": [], "pisca": 9,
                                "respira": (4.6, 0.2)}],     # já está de olhos fechados
    "elevador": [_ELEVADOR],
    "elevador_2": [_ELEVADOR | {"olhos": [(155, 71, 12, 8), (179, 69, 10, 8)], "fechado": []}],
}
# Sentado (contas e sementes): a parede é meio escura, então só o traço bem escuro segura o recorte
_COSTAS_SENTADO = [(415, 42), (428, 54), (435, 70), (436, 84), (442, 88), (442, 102), (438, 112), (438, 115),
                   (448, 114), (465, 118), (480, 124), (492, 131), (505, 142), (512, 156), (515, 165), (515, 180),
                   (518, 205)]
_SENTADO = {
    "contorno": [(325, 205), (332, 193), (340, 181), (343, 170), (345, 156), (351, 146), (361, 140), (361, 132),
                 (355, 120), (349, 108), (345, 92), (345, 84), (341, 76), (342, 64), (348, 54), (362, 43), (378, 37),
                 (396, 35)] + _COSTAS_SENTADO,
    "cabeca": [(330, 25), (443, 25), (443, 112), (437, 114), (446, 121), (447, 126), (443, 145), (437, 160),
               (428, 172), (418, 179), (403, 179), (397, 174), (393, 170), (380, 169), (372, 160), (369, 150),
               (363, 142), (330, 141)],
    "escuro": 75, "pele": True,
    "respira": (3.8, 0.0), "pisca": 3.3}
ELENCO |= {
    "sementes": [_SENTADO | {"olhos": [(358, 111, 14, 9), (385, 105, 19, 9)]}],
    "sementes_ideia": [_SENTADO | {"olhos": [(359, 103, 13, 12), (386, 97, 19, 13)], "respira": (2.7, 0.9)}],
    # a testa está apoiada na mão: cabeça, braço e peito sobem juntos
    "contas": [{"contorno": [(300, 210), (305, 190), (313, 165), (318, 145), (321, 125), (323, 108), (332, 92),
                             (339, 80), (341, 68), (347, 55), (362, 43), (380, 37), (400, 37)] + _COSTAS_SENTADO,
                "cabeca": [(290, 25), (530, 25), (530, 220), (290, 220)], "escuro": 75, "pele": True,
                "olhos": [(358, 111, 13, 8), (385, 105, 17, 9)], "respira": (4.2, 0.3), "pisca": 3.5}],
}
# O que balança sozinho: alça (de um lado para o outro), passageiro (a cabeça sente o tranco depois do ônibus) e
# a luva que enxuga a testa. (jeito, atraso em segundos, contorno)
_BALANCAM = [
    ("alca", 0.0, [(66, 29), (66, 43), (57, 70), (58, 80), (66, 86), (78, 86), (86, 78), (84, 68), (77, 45), (77, 29)]),
    ("alca", 1.1, [(360, 71), (361, 82), (356, 104), (359, 114), (366, 116), (375, 113), (378, 104), (373, 84),
                   (372, 71)]),
    ("passageiro", 0.16, [(424, 266), (414, 250), (413, 235), (411, 225), (416, 212), (428, 203), (440, 200),
                          (460, 203), (471, 214), (474, 235), (472, 254), (462, 262), (459, 266)]),
    ("passageiro", 0.11, [(370, 234), (366, 226), (367, 214), (372, 205), (385, 199), (398, 201), (403, 210),
                          (404, 222), (402, 234)]),
    ("passageiro", 0.2, [(28, 262), (27, 225), (34, 207), (50, 198), (66, 198), (76, 203), (83, 213), (84, 232),
                         (84, 246), (86, 254), (88, 262)]),
]
SOLTOS = {
    "onibus": _BALANCAM, "onibus_olhos": _BALANCAM,
    "atacadao_3": [("luva", 0.0, [(178, 57), (190, 50), (205, 38), (225, 36), (240, 44), (256, 56), (264, 62),
                                  (262, 66), (252, 70), (250, 78), (238, 83), (212, 84), (200, 86), (192, 92),
                                  (186, 91)])],
}
LAMPADAS = {"atacadao": [(440, 26, 66, 36)], "onibus": [(118, 0, 90, 96)], "onibus_olhos": [(118, 0, 90, 96)]}
POEIRA = {"atacadao": (440, 62, 180, 110), "cama_desarrumada": (110, 6, 200, 110), "contas": (20, 4, 190, 110),
          "carta_banco": (10, 170, 300, 150), "abertura_mesa_vazia": (110, 24, 420, 150)}     # onde a luz pega
TELA = {"sementes": (152, 100, 76, 84), "sementes_ideia": (152, 106, 72, 78)}              # o monitor de tubo
RAIOS = {"sementes_ideia": [(459, 19, 9, 10), (483, 17, 8, 10), (443, 37, 12, 8), (499, 33, 12, 8),
                            (446, 57, 12, 8), (501, 55, 12, 8), (491, 69, 9, 9)]}          # os risquinhos da ideia
RELOGIO = {"cama_madrugada": (39, 238)}                    # o rádio-relógio: o brilho vermelho cresce a cada bip
BIPES = {"cama_madrugada": (0.7, 1.0, 2.2, 2.5)}           # segundos da cena (game/historia.py toca)
PORTA = (458, 62, 3, 296)                                  # a fresta da porta do elevador

# Bocas pintadas com cores da própria imagem: canto do desenho, de onde vem cada cor e os desenhos.
# "." deixa como está. fechada = a imagem original.
BOCAS = {
    "chefe": {
        "canto": (494, 143),
        "queixo": (490, 147, 28, 9),                       # o lábio de baixo e o queixo, que descem 1 px na boca aberta
        "cores": {"L": (503, 144), "D": (500, 159), "T": (516, 121), "R": (500, 137), "s": (503, 142)},
        "entre": ["...................",                   # consoante: só os lábios separados
                  "..LLLLLLLLLLLLLLL..",
                  ".LsLDDDDDDDDDDLssL."],
        "meia": ["...................",
                 "..LLLLLLLLLLLLLLL..",
                 ".LDDDTTTTTTTTDDDsL",
                 "ssLLLLLLLLLLLLLLsss"],
        "aberta": ["....LLLLLLLLLLL....",
                   "..LLDDTTTTTTTDDLL..",
                   ".LsDDDDDDDDDDDDDsL.",
                   "sssLDDRRRRRRRDDLsss",
                   "ssssLLLLLLLLLLLssss"],
        "redonda": ["......LLLLLLL......",
                    "ssssLLDDDDDDDLLssss",
                    "ssssLDDDDDDDDDLssss",
                    "ssssLLDDRRRDDLLssss",
                    "sssssLLLLLLLLLsssss"],
    },
}

FOLGA = 3                        # quantos px as camadas podem andar sem abrir buraco
ESCURO = 100                     # soma ponderada abaixo disso é traço (o recorte para nele)

# --- a fala -------------------------------------------------------------------------------------------------------
LETRAS_S = 15                    # letras por segundo: o ritmo de quem fala
COMECA_A_FALAR = 0.35            # depois que a legenda entrou
BOCA_DA_LETRA = {**dict.fromkeys("aáàâãAÁÀÂÃ", "aberta"), **dict.fromkeys("oóôõuúOÓÔÕUÚ", "redonda"),
                 **dict.fromkeys("eéêiíEÉÊIÍ", "meia")}
PAUSAS = {",": 0.22, ".": 0.42, "!": 0.42, "?": 0.42, ":": 0.3}


@lru_cache(maxsize=32)
def _ritmo(fala: str) -> tuple:
    """A fala vira [(início, boca)] e os instantes de ênfase (começo de frase e palavra comprida)."""
    t, bocas, enfases, nova = COMECA_A_FALAR, [], [], True
    for palavra in fala.strip("\" ").split():
        letras = [c for c in palavra if c.isalpha()]
        if nova or len(letras) >= 9:
            enfases.append(t)
        k = 0
        while k < len(letras):                             # uma boca por vogal; a consoante antes dela só entreabre
            boca = BOCA_DA_LETRA.get(letras[k], "fechada")
            junto = 1
            if boca == "fechada" and letras[k] not in "mbpMBP":
                boca = "entre"
            elif boca != "fechada":
                while k + junto < len(letras) and letras[k + junto] in BOCA_DA_LETRA:
                    junto += 1                             # ditongo
            if not bocas or bocas[-1][1] != boca:
                bocas.append((t, boca))
            t += (junto if boca != "fechada" else 1) / LETRAS_S
            k += junto
        bocas.append((t, "fechada"))
        pausa = PAUSAS.get(palavra.rstrip("\"")[-1:], 0.0)
        t += 1 / LETRAS_S + pausa
        nova = pausa > 0
    return tuple(bocas), tuple(enfases), t


def falada(fala: str) -> bool:
    """Fala dita por alguém vem entre aspas; o resto é narração ou pensamento do Ronnie (ninguém mexe a boca)."""
    return fala.startswith('"')


def boca(fala: str, t: float) -> str:
    if not falada(fala) or not ui.MOVIMENTO:
        return "fechada"
    atual = "fechada"
    for ini, b in _ritmo(fala)[0]:
        if t < ini:
            break
        atual = b
    return atual


def enfase(fala: str, t: float) -> bool:
    return falada(fala) and any(0 <= t - e < 0.26 for e in _ritmo(fala)[1])


# --- o tempo do corpo ---------------------------------------------------------------------------------------------
def respira(t: float, periodo: float, atraso: float = 0.0) -> int:
    """0 = soltou o ar, 1 = peito cheio. O ritmo varia um pouco para as pessoas nunca andarem juntas."""
    if not ui.MOVIMENTO:
        return 0
    f = (t + atraso + 0.35 * math.sin(t * 0.61 + atraso)) / periodo % 1
    return 1 if 0.12 < f < 0.52 else 0


def palpebra(t: float, periodo: float, atraso: float = 0.0) -> int:
    """0 = olho aberto, 1 = meia pálpebra, 2 = fechado. Uma piscada por período, em hora diferente a cada vez."""
    k, f = divmod(t + atraso, periodo)
    ini = periodo * (0.35 + 0.4 * (math.sin(k * 12.9898 + periodo) * 43758.5453 % 1))
    piscadas = (ini, ini + 0.34) if int(k) % 4 == 2 else (ini,)        # de vez em quando pisca duas vezes
    for p in piscadas:
        d = f - p
        if 0 <= d < 0.22:
            return 2 if 0.05 <= d < 0.14 else 1
    return 0


# --- recortar e pintar --------------------------------------------------------------------------------------------
def _poligono(tam, pontos) -> pygame.Mask:
    s = pygame.Surface(tam, pygame.SRCALPHA)
    pygame.draw.polygon(s, (255, 255, 255), pontos)
    return pygame.mask.from_surface(s)


def _luz(c) -> float:
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def recorte(img: pygame.Surface, contorno, escuro: int = ESCURO, miolo=(), pele: bool = False) -> pygame.Mask:
    """A pessoa dentro do contorno folgado: come o fundo a partir da borda até bater no traço escuro.
    miolo = pedaço que é pessoa com certeza; pele = para também em cor de pele (parede verde não tem vermelho)."""
    todo = _poligono(img.get_size(), contorno)
    m = todo.copy()
    r = img.get_rect()
    dentro = _poligono(img.get_size(), miolo) if miolo else pygame.mask.Mask(img.get_size())   # é pessoa, com certeza
    fila = deque()
    for a, b in zip(contorno, contorno[1:]):               # a volta do último ao primeiro é o corte: não come por ali
        n = max(abs(a[0] - b[0]), abs(a[1] - b[1]), 1)
        fila.extend((round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1))
    while fila:
        x, y = p = fila.popleft()
        if not r.collidepoint(p) or not m.get_at(p) or dentro.get_at(p):
            continue
        c = img.get_at(p)
        if _luz(c) < escuro or (pele and c.r - c.g > 35) or (not escuro and c[:3] != (255, 0, 255)):
            continue
        m.set_at(p, 0)
        fila.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    borda = m.copy()                                       # o serrilhado do traço (1 px) anda junto com a pessoa
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        borda.draw(m, d)
    return borda.overlap_mask(todo, (0, 0)).connected_component()       # sem os riscos soltos do fundo


def _sangra(s: pygame.Surface, n: int) -> pygame.Surface:
    """Estica as bordas da figura n px para dentro do vazio, com a cor do vizinho (os lados ganham de cima/baixo)."""
    for _ in range(n):
        maior = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        for d in ((0, -1), (0, 1), (-1, 0), (1, 0), (0, 0)):
            maior.blit(s, d)
        s = maior
    return s


def _figura(img: pygame.Surface, m: pygame.Mask) -> pygame.Surface:
    return m.to_surface(pygame.Surface(img.get_size(), pygame.SRCALPHA), setsurface=img, unsetcolor=(0, 0, 0, 0))


def _sem_vidro(s: pygame.Surface) -> pygame.Surface:
    """A cor-chave dos vidros do ônibus volta a ser transparente."""
    chave = pygame.mask.from_threshold(s, (255, 0, 255), (1, 1, 1, 255))
    if chave.count():
        chave.to_surface(s, setcolor=(0, 0, 0, 0), unsetcolor=None)
    return s


def _aparado(s: pygame.Surface) -> tuple[pygame.Surface, tuple[int, int]]:
    s = _sem_vidro(s)
    r = s.get_bounding_rect()
    return s.subsurface(r).copy(), r.topleft


def _olho(img: pygame.Surface, rect, nivel: int) -> pygame.Surface:
    """A pálpebra desce: o traço dos cílios da própria imagem vai para baixo e a pele de cima ocupa o lugar."""
    x0, y0, w, h = rect
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(w):
        col = [img.get_at((x0 + i, y0 + j)) for j in range(h)]
        escuros = [j for j, c in enumerate(col) if _luz(c) < 90] if h > 6 else [0]     # olho miúdo: pálpebra reta
        if not escuros:
            continue
        topo = escuros[0]
        fundo = max(j for j, c in enumerate(col) if j in escuros or c.r - c.b < 50 or h <= 6)
        grosso = 2 if topo + 1 in escuros and fundo > topo else 1
        desce = fundo - topo + 1 - grosso
        if nivel == 1:
            desce = (desce + 1) // 2
        pele = max((img.get_at((x0 + i, y0 + topo - j)) for j in (1, 2, 3)), key=_luz)
        for j in range(topo, topo + desce):
            s.set_at((i, j), pele)
        for j in range(grosso):
            s.set_at((i, topo + desce + j), col[topo + j])
    return s


def _boca(img: pygame.Surface, spec: dict, forma: str) -> tuple[pygame.Surface, tuple[int, int]]:
    linhas = spec[forma]
    (x0, y0), q = spec["canto"], pygame.Rect(spec["queixo"])
    r = q.union((x0, y0, len(linhas[0]), len(linhas)))
    r.h += 1
    s = pygame.Surface(r.size, pygame.SRCALPHA)
    if forma in ("aberta", "redonda"):
        s.blit(img, (q.x - r.x, q.y - r.y + 1), q)
    for j, linha in enumerate(linhas):
        for i, c in enumerate(linha):
            if c != ".":
                s.set_at((x0 - r.x + i, y0 - r.y + j), img.get_at(spec["cores"][c]))
    return s, r.topleft


class _Pessoa:
    """As camadas de uma pessoa numa imagem, prontas para desenhar fora do lugar."""

    def __init__(self, img: pygame.Surface, spec: dict, fechada: pygame.Surface | None = None) -> None:
        self.spec = spec
        tudo = recorte(img, spec["contorno"], spec.get("escuro", ESCURO), spec.get("miolo", ()),
                       spec.get("pele", False))
        cabeca = _poligono(img.get_size(), spec["cabeca"]).overlap_mask(tudo, (0, 0))
        corpo = tudo.copy()
        corpo.erase(cabeca, (0, 0))
        esticado = _sangra(_figura(img, corpo), FOLGA)     # por baixo da cabeça tem gola, para o pescoço não abrir
        self.corpo = _aparado(_figura(esticado, tudo))
        self.cabeca = _aparado(_figura(img, cabeca))
        self.mascara = tudo
        self.mao = None
        if "mao" in spec:
            m = recorte(img, spec["mao"])
            self.mao = _aparado(_figura(img, m))
            tudo.draw(m, (0, 0))
        self.olhos = [None] + [[(_olho(img, r, n), r[:2]) for r in spec["olhos"]] for n in (1, 2)]
        if fechada is not None and spec.get("fechado"):    # a pálpebra fechada que o Gemini desenhou
            dx, dy = spec.get("fechado_em", (0, 0))
            self.olhos[2] = [(fechada.subsurface(r).copy(), (r[0] + dx, r[1] + dy)) for r in spec["fechado"]]
        self.bocas = {}
        if "boca" in spec:
            b = BOCAS[spec["boca"]]
            self.bocas = {f: _boca(img, b, f) for f in ("entre", "meia", "aberta", "redonda")}
        self.testa = [(img.subsurface(r).copy(), (r[0], r[1] - 1)) for r in spec.get("sobrancelhas", ())]

    def desenhar(self, hud, t: float, fala: str, t_fala: float, dy: int, fechado: int | None) -> None:
        periodo, atraso = self.spec["respira"]
        fala = fala if "boca" in self.spec else ""         # só o dono da fala reage às ênfases dela
        acena = ui.MOVIMENTO and enfase(fala, t_fala)
        peito, cy = respira(t, periodo, atraso), -respira(t - 0.17, periodo, atraso) + acena
        if "desaba" in self.spec and ui.MOVIMENTO:
            cy -= max(0, self.spec["desaba"] - int(max(0.0, t_fala - 0.2) / 0.13))
        if "atrasa" in self.spec:                          # a cabeça sente o tranco do ônibus um pouco depois
            cy += balanco("onibus", t - self.spec["atrasa"]) - dy
        _poe(hud, self.corpo, 0, dy - peito)
        _poe(hud, self.cabeca, 0, dy + cy)
        nivel = palpebra(t, self.spec["pisca"], atraso) if fechado is None else fechado
        if nivel:
            for o in self.olhos[nivel]:
                _poe(hud, o, 0, dy + cy)
        if acena:
            for s in self.testa:
                _poe(hud, s, 0, dy + cy)
        b = self.bocas.get(boca(fala, t_fala))
        if b:
            _poe(hud, b, 0, dy + cy)
        if self.mao:
            _poe(hud, self.mao, 0, dy - (ui.MOVIMENTO and enfase(fala, t_fala - 0.08)))


def _poe(hud, camada, dx: int, dy: int) -> None:
    s, (x, y) = camada
    hud.blit(s, (x + dx, y + dy))


class _Montada:
    """Um quadro separado em cenário (com o fundo esticado 3 px por trás do que se mexe), soltos e pessoas."""

    def __init__(self, nome: str, img: pygame.Surface, elenco, soltos, fechada=None) -> None:
        furos = pygame.mask.from_surface(img)              # os vidros do ônibus viram uma cor-chave até o fim da conta
        furos.invert()
        base = img.convert_alpha()
        if furos.count():
            furos.to_surface(base, setcolor=(255, 0, 255, 255), unsetcolor=None)
        self.pessoas = [_Pessoa(base, p, fechada) for p in elenco]
        mascaras = [p.mascara for p in self.pessoas]
        self.soltos = []
        for jeito, atraso, contorno in soltos:
            m = recorte(base, contorno)
            mascaras.append(m)
            self.soltos.append((jeito, atraso, _aparado(_figura(base, m))))
        atras = base.copy()
        for m in mascaras:
            m.to_surface(atras, setcolor=(0, 0, 0, 0), unsetcolor=None)
        base.blit(_sangra(atras, FOLGA), (0, 0))
        self.cenario = _sem_vidro(base) if furos.count() else base.convert()
        self.lampadas = [_lampada(img, r) for r in LAMPADAS.get(nome, ())]
        self.raios = [_raio(img, r) for r in RAIOS.get(nome, ())]
        self.sopro = None

    def desenhar(self, hud, nome, t: float, fala: str, t_fala: float, dy: int, fechado: int | None, local: float,
                 dur: float) -> None:
        hud.blit(self.cenario, (0, dy))
        if ui.MOVIMENTO and falha(t):
            for s in self.lampadas:
                _poe(hud, s, 0, dy)
        for jeito, atraso, s in self.soltos:
            x = y = 0
            if not ui.MOVIMENTO:
                pass
            elif jeito == "alca":
                x = round(1.3 * math.sin(t * 2.3 + atraso) + 0.4 * math.sin(t * 5.1))
            elif jeito == "passageiro":
                y = balanco(nome, t - atraso) - dy
            else:
                x = round(1.2 - 1.2 * math.cos(local * 6.5))
            _poe(hud, s, x, dy + y)
        for p in self.pessoas:
            p.desenhar(hud, t, fala, t_fala, dy, fechado)
        if self.sopro:
            _soprar(hud, self.sopro, local, dur, dy)


def _lampada(img: pygame.Surface, rect) -> tuple[pygame.Surface, tuple[int, int]]:
    """A lâmpada mais fraca: só o tubo aceso, escurecido."""
    s = img.subsurface(rect).convert_alpha()
    acesos = pygame.mask.from_threshold(s, (240, 245, 240), (50, 50, 60, 255))
    fraca = _figura(s, acesos)
    fraca.fill((196, 204, 214), special_flags=pygame.BLEND_RGB_MULT)
    return fraca, tuple(rect[:2])


def _raio(img: pygame.Surface, rect) -> tuple[pygame.Surface, tuple[int, int]]:
    """O risquinho amarelo quase apagado: metade dele, metade da parede do canto do retângulo."""
    s = img.subsurface(rect).convert_alpha()
    amarelo = pygame.mask.from_threshold(s, (240, 200, 90), (40, 50, 70, 255))
    parede = pygame.Surface(s.get_size())
    parede.fill(min((s.get_at((x, y)) for x in (0, s.get_width() - 1) for y in (0, s.get_height() - 1)), key=_luz))
    parede.set_alpha(150)
    s.blit(parede, (0, 0))
    return _figura(s, amarelo), tuple(rect[:2])


def falha(t: float) -> bool:
    """A lâmpada velha falha duas vezes seguidas, a cada 7 s mais ou menos."""
    f = (t + 0.8 * math.sin(t * 0.23)) % 7.1
    return 2.1 < f < 2.2 or 2.55 < f < 2.63


def _sopro(img: pygame.Surface, descanso: pygame.Surface, rect) -> tuple[pygame.Surface, tuple[int, int]]:
    """O vapor da bufada: o que é claro na pose e não está no quadro de descanso."""
    r = pygame.Rect(rect)
    s = pygame.Surface(r.size, pygame.SRCALPHA)
    for y in range(r.h):
        for x in range(r.w):
            c, d = img.get_at((r.x + x, r.y + y)), descanso.get_at((r.x + x, r.y + y))
            muda = abs(c.r - d.r) + abs(c.g - d.g) + abs(c.b - d.b) > 45 or d.a < 128
            if c.a > 60 and muda and _luz(c) > 105 and abs(c.r - c.b) < 45:
                if c.r > c.g + 8:                          # sobra do magenta do vidro: volta a ser cinza
                    c = pygame.Color(c.g, c.g + 4, min(255, c.g + 10), c.a)
                s.set_at((x, y), c)
    return s, r.topleft


def _soprar(hud, sopro, local: float, dur: float, dy: int) -> None:
    s, (x, y) = sopro
    larg, alt = s.get_size()
    frente = 4 + (larg + alt // 2) * local / 0.24
    some = max(0.0, min(1.0, (dur - local) / 0.35))
    s.set_alpha(int(255 * round(some * 4) / 4))            # some em degraus, como o resto do pixel art
    x, y = x + int(local * 5), y + dy - int(local * 2.5)
    for j in range(0, alt, 2):                             # cresce com a frente arredondada
        w = min(larg, int(frente - abs(j - alt / 2) * 0.9))
        if w > 0:
            hud.blit(s, (x, y + j), (0, j, w, 2))
    s.set_alpha(255)


def _mudou(img: pygame.Surface, descanso: pygame.Surface, area: pygame.Rect) -> pygame.Mask:
    """Onde a pose é mesmo outra: o chuvisco de cor entre duas imagens geradas fica de fora."""
    igual = pygame.mask.from_threshold(img, (0, 0, 0), (40, 40, 40, 255), descanso)
    igual.invert()
    muda = pygame.mask.Mask(img.get_size())
    for parte in igual.connected_components(12):
        for i in range(25):                                # com 2 px de folga em volta
            muda.draw(parte, (i % 5 - 2, i // 5 - 2))
    fora = muda.copy()
    fora.invert()
    for buraco in fora.connected_components():             # ilhas do descanso no meio da pose
        if buraco.count() < 90:
            muda.draw(buraco, (0, 0))
    return muda.overlap_mask(pygame.mask.Mask(area.size, fill=True), area.topleft)


_montadas: dict = {}


def montar(nome, k: int, frames: list[pygame.Surface]) -> _Montada | None:
    """O quadro k da cena já recortado (fica guardado). None se a cena não tem elenco."""
    elenco = ELENCO.get(f"{nome}_{k}", ELENCO.get(nome)) if len(frames) > 1 else ELENCO.get(nome)
    if elenco is None or frames[k].get_size() != (640, 360):
        return None
    img = frames[k]
    guardada, m = _montadas.get((nome, k), (None, None))
    if guardada is img:
        return m
    pose, sopro = POSES.get(nome, {}).get(k, {}), None
    descanso = frames[PARADO.get(nome, 0)] if len(frames) > 1 else img
    inteira = img
    if pose:
        area = pygame.Rect(pose["area"])
        inteira = descanso.copy()
        muda = _mudou(img, descanso, area)
        muda.to_surface(inteira, setcolor=(0, 0, 0, 0), unsetcolor=None)
        inteira.blit(_figura(img, muda), (0, 0))
        if "sopro" in pose:
            r = pygame.Rect(pose["sopro"])
            sopro = _sopro(img, descanso, r)
            inteira.fill((0, 0, 0, 0), r)
            inteira.blit(descanso, r, r)
    fechada = PISCANDO.get(nome, len(frames))
    chave = f"{nome}_{k}" if f"{nome}_{k}" in ELENCO and len(frames) > 1 else nome
    m = _Montada(nome, inteira, elenco, SOLTOS.get(chave, ()), frames[fechada] if fechada < len(frames) else None)
    m.sopro = sopro
    _montadas[(nome, k)] = (img, m)
    return m


def preparar(nome, frames: list[pygame.Surface]) -> None:
    """Recorta antes de a cena aparecer (uns 30 ms por quadro), para não engasgar no meio dela."""
    if nome not in ELENCO:
        return
    for k in range(len(frames)):
        if k != PISCANDO.get(nome):
            montar(nome, k, frames)


def momento(nome, n: int, t: float) -> tuple[int, float, float, int]:
    """(quadro, segundos dentro dele, quanto dura, quadro anterior) no segundo t."""
    seq = [(q, s) for q, s in SEQUENCIAS.get(nome, []) if q < n]
    if n <= 1 or len({q for q, _ in seq}) < 2:
        k = quadro(nome, n, t)
        return k, t, t + 9, k
    t %= sum(s for _, s in seq)
    for i, (q, s) in enumerate(seq):
        if t < s:
            return q, t, s, seq[i - 1][0]
        t -= s
    return seq[-1][0], 0.0, seq[-1][1], seq[-2][0]


def _meio(nome: str) -> pygame.Surface | None:
    """O quadro de passagem entre duas imagens (None se a arte não existe)."""
    if nome not in _meios:
        p = ASSETS / "png" / "cenas" / f"{nome}.png"
        _meios[nome] = pygame.image.load(str(p)).convert() if p.exists() else None
    return _meios[nome]


_meios: dict = {}


def quadro(nome, n: int, t: float) -> int:
    """Que quadro mostrar no segundo t, com n quadros desenhados. Os que faltam na arte são pulados."""
    if n <= 1:
        return 0
    seq = [(q, s) for q, s in SEQUENCIAS.get(nome, []) if q < n]
    if len({q for q, _ in seq}) < 2:
        return int(t / PADRAO) % n
    t %= sum(s for _, s in seq)
    for q, s in seq:
        if t < s:
            return q
        t -= s
    return seq[-1][0]


def balanco(nome, t: float) -> int:
    """O ônibus sacode: 1 px para cima, sem ritmo certo, com um buraco na rua de vez em quando."""
    if not str(nome).startswith("onibus") or not ui.MOVIMENTO:
        return 0
    if t % 5.3 < 0.12:
        return -2
    return -1 if math.sin(t * 7.1) + math.sin(t * 11.7) > 0.7 else 0


_cidade: list = []


def cidade() -> pygame.Surface | None:
    if not _cidade:
        p = ASSETS / "png" / "cenas" / f"{CIDADE}.png"
        _cidade.append(pygame.image.load(str(p)).convert() if p.exists() else None)
    return _cidade[0]


def _elevador(hud, t: float) -> None:
    """Passando pelos andares: a luz do corredor desce pela fresta da porta."""
    f = (t + 0.9) % 2.7 / 0.75
    if f >= 1:
        return
    x, y0, w, h = PORTA
    fresta = pygame.Rect(x - 1, y0, w + 2, h)              # fill com mistura não respeita o set_clip
    y = int(y0 - 50 + (h + 50) * f)
    for i, forca in enumerate((18, 40, 64, 40, 18)):       # degraus de luz, sem degradê liso
        for cor, r in (((forca, forca, int(forca * 0.8)), (x, y + i * 10, w, 10)),
                       ((forca // 4,) * 3, (x - 1, y + i * 10, w + 2, 10))):
            r = fresta.clip(r)
            if r.w and r.h:
                hud.fill(cor, r, special_flags=pygame.BLEND_RGB_ADD)


def _poeira(hud, area, t: float) -> None:
    x0, y0, w, h = area
    for i in range(10):
        x = x0 + (i * 61 % w + 6 * math.sin(t * (0.21 + i * 0.03) + i)) % w
        y = y0 + (i * 37 + t * (1.6 + i % 3)) % h
        forca = round(14 + 10 * math.sin(t * 0.9 + i * 2.1))
        hud.fill((forca,) * 3, (int(x), int(y), 1, 1), special_flags=pygame.BLEND_RGB_ADD)


def _relogio(hud, nome, t: float) -> None:
    bip = max((1 - (t - b) / 0.35 for b in BIPES[nome] if 0 <= t - b < 0.35), default=0.0)
    forca = round(5 + 3 * math.sin(t * 2.2) + 12 * bip)
    x, y = RELOGIO[nome]
    for r in (44, 32, 20):                                 # em degraus, como o resto do pixel art
        s = pygame.Surface((r * 2, r * 2))
        pygame.draw.circle(s, (forca, forca // 7, forca // 9), (r, r), r)
        hud.blit(s, (x - r, y - r), special_flags=pygame.BLEND_RGB_ADD)


def _cena(hud, nome, frames: list[pygame.Surface], t: float, fala: str, t_fala: float) -> None:
    k, local, dur, antes = momento(nome, len(frames), t_fala if nome in DO_CARTAO else t)
    parado, fechado = PARADO.get(nome, 0) if len(frames) > 1 else 0, None
    poses = POSES.get(nome, {})
    if PISCANDO.get(nome) == k and nome in ELENCO:
        k, fechado = parado, 1 if min(local, dur - local) < 0.045 else 2
    elif nome in SEQUENCIAS and len(frames) > 1:
        fechado = 0 if nome in PISCANDO else None
        if not ui.MOVIMENTO:
            k = parado
        elif "pisca" in (poses.get(k, {}).get("entra"), poses.get(antes, {}).get("entra")) and local < 0.1:
            fechado = 2 if local < 0.05 else 1             # vira a cabeça piscando, como todo mundo
    rua = cidade() if str(nome).startswith("onibus") else None
    hud.fill((14, 16, 22))
    if rua is not None and frames[k].get_flags() & pygame.SRCALPHA:
        x = -(int(t * CIDADE_PX_S * ui.MOVIMENTO) % rua.get_width())
        while x < INTERNAL_W:
            hud.blit(rua, (x, CIDADE_Y))
            x += rua.get_width()
    dy = 0                                                 # o ônibus não sacode a imagem: só as alças e as cabeças sentem a rua
    m = montar(nome, k, frames)
    if m is None:
        hud.blit(frames[k], (0, dy))
    else:
        m.desenhar(hud, nome, t, fala, t_fala, dy, fechado, local, dur)
    if ui.MOVIMENTO:
        if m is not None and nome in RAIOS and t % 1.3 > 0.85:
            for r in m.raios:
                _poe(hud, r, 0, dy)
        if nome in TELA:                                   # a varredura do tubo, bem fraca, descendo
            x, y, w, h = TELA[nome]
            hud.fill((9, 13, 11), (x, y + int(t * 24) % (h - 3), w, 3), special_flags=pygame.BLEND_RGB_ADD)
        if nome == "elevador":
            _elevador(hud, t)
        if nome in RELOGIO:
            _relogio(hud, nome, t)
        if nome in POEIRA:
            _poeira(hud, POEIRA[nome], t)


def _misturar(hud, nome, frames, t, fala, t_fala, quanto: float) -> None:
    """Põe a cena por cima da que já está na tela, em degraus de mistura."""
    s = pygame.Surface(hud.get_size())
    _cena(s, nome, frames, t, fala, t_fala)
    s.set_alpha(int(255 * (1 + int(quanto * 4)) / 5))
    hud.blit(s, (0, 0))


def giroflex(hud, t: float) -> None:
    """A luz da viatura no olho mágico do fim da demo: vermelha à esquerda, azul à direita, uma de cada vez."""
    if not ui.MOVIMENTO:
        return
    s = pygame.Surface(hud.get_size())
    k = 0.5 + 0.5 * math.sin(t * 6.0)                      # menos de uma volta por segundo: não pisca forte
    for x in range(-150, 150, 4):                          # mais forte na parede, sumindo antes do Seu Nivaldo, que está na frente
        f = max(0.0, min(1.0, (abs(x + 2) - 52) / 70))
        if f:
            h = int(math.sqrt(150 ** 2 - x * x)) if x < 0 else int(math.sqrt(max(0, 150 ** 2 - (x + 4) ** 2)))
            s.fill((int(80 * k * f), 0, int(8 * k * f)) if x < 0 else (0, int(10 * (1 - k) * f), int(92 * (1 - k) * f)), (320 + x, 180 - h, 4, 2 * h))
    hud.blit(s, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def desenhar(hud, nome, frames: list[pygame.Surface], t: float, fala: str = "", t_fala: float = 9.0,
             antes: tuple | None = None) -> None:
    """fala e t_fala (segundos desde que o cartão entrou): para a boca de quem fala. Sem elas, ninguém fala.
    antes = (nome, quadros) do cartão anterior no mesmo lugar: a imagem passa de um para o outro sem troca seca."""
    if antes and t_fala < MEIO_S and ui.MOVIMENTO:
        meio = _meio(MEIO[antes[0], nome]) if (antes[0], nome) in MEIO else None
        if meio is not None:
            hud.blit(meio, (0, 0))
            return
    if antes and antes[1] and t_fala < DISSOLVE and ui.MOVIMENTO:
        _cena(hud, *antes, t, "", 9.0)
        _misturar(hud, nome, frames, t, fala, t_fala, t_fala / DISSOLVE)
        return
    relogio = t_fala if nome in DO_CARTAO else t
    k, local, _dur, anterior = momento(nome, len(frames), relogio)
    poses = POSES.get(nome, {})
    dissolve = "dissolve" in (poses.get(k, {}).get("entra"), poses.get(anterior, {}).get("entra"))
    if ui.MOVIMENTO and dissolve and local < DISSOLVE and relogio > DISSOLVE:
        _cena(hud, nome, frames, t - local - 0.001, fala, t_fala - local - 0.001)
        _misturar(hud, nome, frames, t, fala, t_fala, local / DISSOLVE)
        return
    _cena(hud, nome, frames, t, fala, t_fala)
    if nome == "fim_demo":
        giroflex(hud, t)
