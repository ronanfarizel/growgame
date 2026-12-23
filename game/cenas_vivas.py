"""As cenas curtas e animadas dos momentos-chave (ideia do Ronan, 22/12): a primeira colheita, a saída do atacadão, o cartão
quitado, a primeira HPS acesa, o primeiro óleo da Dona Marta, a primeira venda e a Dona Marta curada, na manhã seguinte. Mesmo jeito da cena da chama (game/chama.py), de onde vêm a câmera, os raios e as faíscas.

As poses são do Gemini (cenas/<cena>_<0..3>.png, 640x360, a mesma câmera nos quatro quadros); o movimento é desenhado aqui em função
do tempo, sem estado: `quadro(cena, i, t)` sai sempre igual (tools/ver_vivas.py). Cada cena roda uma vez por jogo.

`World.pede_cena` põe a cena na fila (world.stats["vivas"]) na hora em que a coisa acontece, e a tela mostra quando ele está livre no quarto.
Duas cenas nunca vêm na mesma hora do jogo: a segunda espera. Sem a arte, a cena não existe. E passa a batida, Esc pula tudo.
"""
from __future__ import annotations

import math

import pygame

from game import ui
from game.chama import (FOGO, H, NOITE, OURO, RAPIDO, W, _barras, _entre, _grito, _preto_e_branco_de, _solta, _suave, brilho, camera,
                        clarao, escurece, estrela, faiscas, linhas, poeira, pose_de, raios, tremor)
from game.historia import legenda
from game.scenes import Scene

SOL, LARANJA, VERDE = (255, 226, 160), (255, 150, 50), (120, 220, 90)

# cena -> [(desenho, segundos, fala, sons [(quando, nome)])]
CENAS = {
    "colheita": [
        ("pega", 3.4, "Da sementinha do prensado, no vasinho da janela.", [(0.2, "pedaco")]),
        ("ergue", 3.4, "Eu, que já matei até *cacto*...", []),
        ("brilha", 4.4, "...fui *eu* que fiz isso.", [(0.3, "brilho")]),
        ("ri", 3.4, "Tá linda. Dá até dó de vender. *Quase*.", []),
    ],
    "saida": [
        ("cabisbaixo", 3.8, "Pediram o crachá de volta.", []),
        ("solta", 3.4, "Vão ter que *procurar*.", [(1.5, "pedaco"), (2.5, "impacto")]),
        ("anda", 5.4, "Segunda-feira, e eu vendo o *sol*. Fazia tempo.", [(0.2, "brilho")]),
    ],
    "cartao": [
        ("encara", 3.4, "Você me custou caro.", [(0.2, "coracao"), (1.4, "coracao")]),
        ("arma", 3.4, "Dez por cento. *Ao dia*.", [(0.3, "tensao")]),
        ("corte", 0.8, "", [(0.0, "impacto")]),
        ("grita", 2.6, "FATURA... *QUITADA*!", [(0.0, "chama")]),
        ("fim", 4.0, "Dava pra cancelar pelo aplicativo. Mas não ia ser a *mesma coisa*.", []),
    ],
    "luz": [                                               # na casa nova, depois do despejo
        ("escuro", 4.0, "Do zero de novo. E de novo pendurado num *fio*.", [(3.2, "pedaco")]),
        ("falha", 2.4, "", [(0.3, "bip"), (1.1, "bip")]),
        ("acende", 3.2, "*VOLTOU*!", [(0.0, "impacto"), (0.2, "chama")]),
        ("sol", 4.4, "Levaram tudo. O *sol* eu comprei de volta.", [(0.2, "brilho")]),
        ("conta", 3.6, "Agora é explicar a conta de luz pro Marcão.", []),
    ],
    "luzape": [                                            # a primeira de todas, no apartamento
        ("escuro", 3.8, "Tudo que eu juntei tá pendurado nesse fio. Acende, por favor.", [(3.0, "pedaco")]),
        ("falha", 2.4, "", [(0.3, "bip"), (1.1, "bip")]),
        ("acende", 3.2, "MEU *DEUS*.", [(0.0, "impacto"), (0.2, "chama")]),
        ("sol", 4.2, "É o *sol*. Dentro do meu quarto.", [(0.2, "brilho")]),
        ("conta", 3.4, "A conta de luz eu vejo depois.", []),
    ],
    "oleo": [                                              # o Ronnie químico (ideia do Ronan, 22/12)
        ("oculos", 3.8, "Reprovei em química. *Duas vezes*. Mas nunca tive uma cliente de *setenta anos* contando comigo.",
         [(0.2, "tensao"), (1.3, "brilho")]),
        ("gota", 4.6, "Uma gota a mais e o prédio vira *notícia*.", [(0.4, "coracao"), (1.4, "coracao"), (2.4, "coracao"), (3.6, "bip")]),
        ("puf", 1.5, "", [(0.0, "impacto")]),
        ("fuligem", 3.4, "...Acho que era pra fazer isso.", []),
        ("pronto", 4.6, "*PERFEITO*. Segura essa coluna, Dona Marta!", [(0.0, "chama"), (0.4, "brilho")]),
    ],
    "venda": [                                             # o primeiro cliente do DarkChat pagou
        ("entrega", 3.6, "Eu dei meu *trabalho* na mão de um cara de óculos espelhado.", [(0.4, "pedaco")]),
        ("espera", 3.6, "E se ele não voltar? E se ele... *fumar tudo*?", [(0.4, "coracao"), (1.4, "coracao"), (2.4, "coracao")]),
        ("plim", 2.6, "*PLIM*!", [(0.0, "brilho"), (0.1, "impacto")]),
        ("festa", 4.2, "Meu primeiro cliente! Agora eu sou uma *empresa*.", [(0.0, "chama")]),
    ],
    "vassoura": [                                          # o óleo funcionou
        ("varre", 3.0, "(Música no corredor. A essa hora?)", [(0.3, "brilho")]),
        ("danca", 3.2, "Ontem ela não abaixava nem pra pegar o *gato*.", []),
        ("roda", 2.6, "", [(0.6, "impacto")]),
        ("pisca", 4.2, "Costas, meu filho? *Que costas*?", [(0.2, "brilho")]),
    ],
}
# onde está a coisa que brilha em cada cena (fração da tela)
FOCO = {"colheita": (0.66, 0.31), "saida": (0.80, 0.28), "cartao": (0.50, 0.36), "luz": (0.67, 0.34), "luzape": (0.665, 0.30), "oleo": (0.61, 0.66),
        "venda": (0.79, 0.49), "vassoura": (0.50, 0.36)}
OCULOS, FRASCO = (0.35, 0.30), (0.545, 0.43)          # na cena do óleo: as lentes e o frasco erguido


# ---------------------------------------------------------------- a fila
def tem_arte(nome: str) -> bool:
    return all(pose_de(f"{nome}_{n}") is not None for n in range(4))


def proxima(world) -> str | None:
    """Tira da fila a próxima cena que tem arte e marca como vista."""
    fila = world.stats.get("vivas") or []
    if world.stats.get("viva_hora") == world.abs_hour:
        return None
    while fila:
        nome = fila.pop(0)
        if nome in CENAS and nome not in world.stats["vivas_vistas"] and tem_arte(nome):
            world.stats["vivas_vistas"].append(nome)
            world.stats["viva_hora"] = world.abs_hour
            return nome
    return None


# ---------------------------------------------------------------- os desenhos
def _foto(tela, cena: str, n: int, zoom: float = 1.0, foco=(0.5, 0.45), treme=(0, 0)) -> None:
    img = pose_de(f"{cena}_{n}")
    if img is None:
        tela.fill(NOITE)
    else:
        camera(tela, img, zoom, foco, treme)


def _ponto(cena: str, zoom: float, foco, alvo=None) -> tuple[float, float]:
    """Onde o FOCO da cena (ou outro alvo) cai na tela com esta câmera (a mesma conta de chama.camera)."""
    alvo = alvo or FOCO[cena]
    w, h = W / zoom, H / zoom
    x = max(0.0, min(W - w, foco[0] * W - w / 2))
    y = max(0.0, min(H - h, foco[1] * H - h / 2))
    return (alvo[0] * W - x) * zoom, (alvo[1] * H - y) * zoom


def _colheita(tela, nome: str, t: float, d: float) -> None:
    k = _suave(_entre(t, 0, d))
    f = FOCO["colheita"]
    if nome == "pega":
        _foto(tela, "colheita", 0, 1.0 + 0.08 * k)
        poeira(tela, t)
    elif nome == "ergue":
        _foto(tela, "colheita", 1, 1.10 + 0.14 * k, f)
        poeira(tela, t)
    elif nome == "brilha":
        z = 1.0 + 0.22 * _solta(_entre(t, 0, 1.2)) + 0.04 * k
        _foto(tela, "colheita", 2, z, f)
        c, luz = _ponto("colheita", z, f), _solta(_entre(t, 0.2, 1.0))
        raios(tela, c, t, 14, SOL, 0.22 * luz, 0.2)
        brilho(tela, c, 150 * luz + 12 * math.sin(t * 4), SOL, 0.30)
        estrela(tela, c[0] + 26, c[1] - 20, (15 + 5 * math.sin(t * 7)) * luz)
        estrela(tela, c[0] - 30, c[1] + 10, (8 + 4 * math.sin(t * 6 + 2)) * luz)
        faiscas(tela, t, int(34 * luz), 5, SOL, 60, c[0], 320)
        clarao(tela, 0.5 * (1 - _entre(t, 0, 0.4)), SOL)
    else:
        _foto(tela, "colheita", 3, 1.24 - 0.10 * k, f)
        faiscas(tela, t, 16, 5, SOL, 50)


def _saida(tela, nome: str, t: float, d: float) -> None:
    k = _suave(_entre(t, 0, d))
    if nome == "cabisbaixo":
        _foto(tela, "saida", 0, 1.12 - 0.06 * k)
        escurece(tela, 0.82, (214, 222, 255))
    elif nome == "solta":
        n = 1 if t < 1.5 else 2
        bate = max(0.0, 1 - _entre(t, 2.5, 2.8)) if t >= 2.5 else 0.0
        _foto(tela, "saida", n, 1.30 + 0.20 * k, (0.27, 0.40), tremor(t, 3 * bate))
        escurece(tela, 0.82, (214, 222, 255))
        if bate:
            _grito(tela, "CLANG", W // 2 + 120, 210, 4, t, (236, 236, 226))
    else:                                                      # o sol toma conta do quadro enquanto ele anda
        luz = _suave(_entre(t, 0, 2.4))
        z = 1.0 + 0.16 * k
        _foto(tela, "saida", 3, z, FOCO["saida"])
        c = _ponto("saida", z, FOCO["saida"])
        raios(tela, c, t, 12, SOL, 0.20 * luz, 0.10)
        brilho(tela, c, 200 + 120 * luz, SOL, 0.32 * luz)
        faiscas(tela, t, int(20 * luz), 9, SOL, 40)
        clarao(tela, _entre(t, d - 0.9, d) ** 2, (255, 246, 226))


def _cartao(tela, nome: str, t: float, d: float) -> None:
    k = _suave(_entre(t, 0, d))
    meio = (W / 2, H * 0.42)
    if nome == "encara":
        _foto(tela, "cartao", 0, 1.0 + 0.16 * k, FOCO["cartao"])
        escurece(tela, 0.88)
        _barras(tela, 1.5 * _solta(_entre(t, 0, 0.8)))
    elif nome == "arma":
        _foto(tela, "cartao", 1, 1.02 + 0.12 * _solta(_entre(t, 0, 0.5)) + 0.04 * k, FOCO["cartao"], tremor(t, 2.5 * k))
        linhas(tela, meio, t, 40, 230, (255, 226, 150), 5)
        faiscas(tela, t, 40, 21, vel=260)
        clarao(tela, 0.7 * (1 - _entre(t, 0, 0.3)), OURO)
    elif nome == "corte":                                      # dois quadros parados: papel e negativo
        negativo = ui.MOVIMENTO and t > 0.4
        img = _preto_e_branco_de("cartao_2")
        tela.fill((255, 255, 255))
        if img is not None:
            tela.blit(img, (0, 0))
        linhas(tela, meio, 0.0, 70, 190, (0, 0, 0), 31)
        pygame.draw.polygon(tela, (255, 255, 255), [(0, H * 0.72), (W, H * 0.16), (W, H * 0.19)])
        if negativo:
            inv = pygame.Surface((W, H))
            inv.fill((255, 255, 255))
            inv.blit(tela, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            tela.blit(inv, (0, 0))
    elif nome == "grita":
        _foto(tela, "cartao", 2, 1.22 - 0.12 * _solta(_entre(t, 0, 0.5)), FOCO["cartao"], tremor(t, 4 * (1 - _entre(t, 0, 0.8))))
        linhas(tela, meio, t, 44, 225, (255, 226, 150), 8)
        faiscas(tela, t, 70, 23, vel=340)
        clarao(tela, 0.9 * (1 - _entre(t, 0, 0.3)), (255, 210, 130))
    else:
        _foto(tela, "cartao", 3, 1.10 - 0.08 * k, FOCO["cartao"])
        faiscas(tela, t, 14, 25, vel=50)


def _luz(tela, nome: str, t: float, d: float, cena: str = "luz") -> None:
    k = _suave(_entre(t, 0, d))
    f = FOCO[cena]
    if nome == "escuro":
        _foto(tela, cena, 0, 1.0 + 0.10 * k)
        escurece(tela, 0.9)
    elif nome == "falha":                                      # tenta pegar duas vezes e apaga
        aceso = 0.3 < t < 0.55 or 1.1 < t < 1.7
        _foto(tela, cena, 1 if aceso else 0, 1.12 + 0.10 * k, f)
        c = _ponto(cena, 1.12 + 0.10 * k, f)
        if aceso:
            brilho(tela, c, 90, LARANJA, 0.30)
        else:
            escurece(tela, 0.85)
    elif nome == "acende":
        z = 1.0 + 0.10 * (1 - _solta(_entre(t, 0, 0.7)))
        _foto(tela, cena, 2, z, (0.5, 0.45), tremor(t, 5 * (1 - _entre(t, 0, 0.6))))
        c = _ponto(cena, z, (0.5, 0.45))
        raios(tela, c, t, 16, LARANJA, 0.30, 0.25)
        brilho(tela, c, 260 + 20 * math.sin(t * 9), FOGO[3], 0.35)
        faiscas(tela, t, 50, 41, vel=170)
        clarao(tela, 1 - _entre(t, 0, 0.55), (255, 226, 170))
    else:
        z = 1.0 + 0.10 * k if nome == "sol" else 1.10 + 0.06 * k
        _foto(tela, cena, 3, z, (0.45, 0.42))
        c = _ponto(cena, z, (0.45, 0.42))
        raios(tela, c, t, 14, LARANJA, 0.09, 0.12)
        brilho(tela, c, 220 + 10 * math.sin(t * 3), LARANJA, 0.22)
        faiscas(tela, t, 24, 43, vel=70)


def _fumaca(tela, c, t: float, forca: float) -> None:
    """Bolas de fumaça verde subindo do pote, em dois tons."""
    for i in range(14):
        k = (t * 0.45 + i / 14) % 1.0
        x = c[0] + math.sin(i * 2.4 + t * 1.3) * (14 + 70 * k)
        r = int((8 + 26 * k) * forca)
        if r > 2:
            s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
            a = int(110 * (1 - k) * forca)
            pygame.draw.circle(s, (70, 130, 62, a), (r, r), r)
            pygame.draw.circle(s, (140, 206, 110, a), (r - r // 5, r - r // 5), r * 2 // 3)
            tela.blit(s, (x - r, c[1] - 170 * k - r))


def _oleo(tela, nome: str, t: float, d: float) -> None:
    k = _suave(_entre(t, 0, d))
    f = FOCO["oleo"]
    if nome == "oculos":
        z = 1.06 + 0.16 * k
        _foto(tela, "oleo", 0, z, OCULOS)
        escurece(tela, 0.92, (206, 226, 214))
        linhas(tela, (W * OCULOS[0], H * 0.4), t, 26, 250, (190, 240, 200), 51)
        luz = max(0.0, 1 - abs(t - 1.5) / 0.6)                 # o reflexo que passa na lente
        if luz:
            c = _ponto("oleo", z, OCULOS, OCULOS)
            estrela(tela, c[0], c[1], 34 * luz)
            brilho(tela, c, 90 * luz, (210, 255, 230), 0.5)
    elif nome == "gota":
        z = 1.10 + 0.34 * k
        cai = _entre(t, 3.3, 3.7)
        _foto(tela, "oleo", 1, z, f, tremor(t, 1.6 * _entre(t, 0.6, 3.2) * (1 - cai)))
        c = _ponto("oleo", z, f)
        linhas(tela, c, t, 30, 210, (190, 240, 200), 53)
        if cai < 1:
            escurece(tela, 1 - 0.18 * _entre(t, 0, 3.2))
        clarao(tela, 0.8 * _entre(t, 4.2, d), VERDE)
    elif nome == "puf":
        _foto(tela, "oleo", 2, 1.26 - 0.16 * _solta(_entre(t, 0, 0.4)), f, tremor(t, 7 * (1 - _entre(t, 0, 1.0))))
        c = _ponto("oleo", 1.1, f)
        linhas(tela, c, t, 50, 190, (200, 255, 180), 55)
        _fumaca(tela, c, t + 2, 1.0)
        _grito(tela, "PUF!", round(W * 0.78), 86, 5, t, (170, 240, 130))
        clarao(tela, 1 - _entre(t, 0, 0.35), (226, 255, 210))
    elif nome == "fuligem":                                    # parado no tempo: só a fumaça mexe
        _foto(tela, "oleo", 2, 1.12 + 0.22 * k, OCULOS)
        _fumaca(tela, _ponto("oleo", 1.12 + 0.22 * k, OCULOS), t + 4, 0.8)
        poeira(tela, t)
    else:
        z = 1.20 - 0.14 * _solta(_entre(t, 0, 0.6)) + 0.05 * k
        _foto(tela, "oleo", 3, z, FRASCO)
        c, luz = _ponto("oleo", z, FRASCO, FRASCO), _solta(_entre(t, 0, 0.8))
        raios(tela, c, t, 16, OURO, 0.26 * luz, 0.22)
        brilho(tela, c, 130 * luz + 10 * math.sin(t * 4), OURO, 0.34)
        estrela(tela, c[0] + 24, c[1] - 26, (16 + 5 * math.sin(t * 7)) * luz)
        estrela(tela, c[0] - 26, c[1] + 16, (9 + 4 * math.sin(t * 6 + 2)) * luz)
        faiscas(tela, t, int(40 * luz), 57, OURO, 90, c[0], 340)
        clarao(tela, 0.7 * (1 - _entre(t, 0, 0.35)), OURO)


def _venda(tela, nome: str, t: float, d: float) -> None:
    k, f = _suave(_entre(t, 0, d)), FOCO["venda"]
    if nome == "entrega":                                      # lembrança: mais escuro e quente
        _foto(tela, "venda", 0, 1.0 + 0.08 * k)
        escurece(tela, 0.88, (255, 232, 200))
        poeira(tela, t)
    elif nome == "espera":
        _foto(tela, "venda", 1, 1.0 + 0.16 * k, (0.5, 0.40), tremor(t, 1))
        escurece(tela, 1 - 0.14 * k)
    elif nome == "plim":
        z = 1.14 - 0.12 * _solta(_entre(t, 0, 0.5))
        _foto(tela, "venda", 2, z, f, tremor(t, 4 * (1 - _entre(t, 0, 0.5))))
        c = _ponto("venda", z, f)
        linhas(tela, c, t, 44, 210, (255, 226, 150), 61)
        brilho(tela, c, 130 + 10 * math.sin(t * 6), OURO, 0.30)
        clarao(tela, 0.9 * (1 - _entre(t, 0, 0.4)), OURO)
    else:
        z = 1.0 + 0.05 * k
        _foto(tela, "venda", 3, z, f)
        c = _ponto("venda", z, f)
        raios(tela, c, t, 14, OURO, 0.08 * _solta(_entre(t, 0, 0.6)), 0.2)
        faiscas(tela, t, 44, 63, OURO, 130)
        clarao(tela, 0.6 * (1 - _entre(t, 0, 0.35)), OURO)


def _vassoura(tela, nome: str, t: float, d: float) -> None:
    k, f = _suave(_entre(t, 0, d)), (0.5, 1.0)              # câmera no chão: a faixa de baixo não corta os pés
    if nome == "varre":
        _foto(tela, "vassoura", 0, 1.10 + 0.03 * k, f)
        poeira(tela, t)
    elif nome == "danca":                                      # balança no compasso, com a folga do zoom
        passo = round(3 * math.sin(t * math.tau / 1.2)) if ui.MOVIMENTO else 0
        _foto(tela, "vassoura", 1, 1.12, f, (passo, 0))
        poeira(tela, t)
    elif nome == "roda":
        voa = max(0.0, 1 - _entre(t, 0.6, 1.0)) if t >= 0.6 else 0.0
        z = 1.10 + 0.04 * k
        _foto(tela, "vassoura", 2, z, f, tremor(t, 4 * voa))
        linhas(tela, _ponto("vassoura", z, f), t, 30, 240, (255, 240, 200), 65)
    else:
        z = 1.10 + 0.04 * k
        _foto(tela, "vassoura", 3, z, f)
        faiscas(tela, t, 12, 67, SOL, 45)


DESENHOS = {"venda": _venda, "vassoura": _vassoura, "oleo": _oleo, "colheita": _colheita, "saida": _saida, "cartao": _cartao, "luz": _luz, "luzape": lambda *a: _luz(*a, cena="luzape")}


def quadro(tela, cena: str, i: int, t: float) -> None:
    nome, dur, _f, _s = CENAS[cena][i]
    DESENHOS[cena](tela, nome, t, dur)
    if nome not in ("corte", "encara"):
        _barras(tela, 1.0)
    if i == 0:
        escurece(tela, _entre(t, 0, 0.5))
    if i == len(CENAS[cena]) - 1 and cena != "saida":          # a saída termina no branco do sol
        escurece(tela, 1 - _entre(t, dur - 0.6, dur - 0.05))


class CenaViva(Scene):
    def __init__(self, game, cena: str, on_done=None) -> None:
        super().__init__(game)
        self.cena, self.on_done = cena, on_done
        self.batidas = CENAS[cena]
        self.falas = [f for _n, _d, f, _s in self.batidas]
        self.i, self.t = 0, 0.0
        self.tela = pygame.Surface((W, H))

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self.finish()
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN) \
                or ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.t >= RAPIDO:
                self.next()

    def next(self) -> None:
        self.i, self.t = self.i + 1, 0.0
        if self.i >= len(self.batidas):
            self.finish()

    def finish(self) -> None:
        if self not in self.game.scenes:
            return
        self.game.pop()
        if self.on_done:
            self.on_done()

    def update(self, dt: float) -> None:
        from game import sons
        antes, self.t = self.t, self.t + dt
        _n, dur, _f, toques = self.batidas[self.i]
        for quando, som in toques:
            if antes <= quando < self.t:
                sons.play(som)
        if self.t >= dur:
            self.next()

    def draw(self, surf, hud) -> None:
        i = min(self.i, len(self.batidas) - 1)
        quadro(self.tela, self.cena, i, self.t)
        hud.blit(self.tela, (0, 0))
        if self.falas[i]:
            legenda(hud, self.falas[i], min(1.0, max(0.0, self.t - 0.15) / 0.25))
        ui.text(hud, "Esc pula", (W - 8, 6), ui.SOFT, anchor="topright")
