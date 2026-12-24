"""Cartões da história em tela cheia (docs/HISTORIA.md): a abertura do dia 0, a demissão, a carta do banco...
Também mostra pensamentos por cima do quarto (cartão sem imagem, com o quarto escurecido atrás).

Cada cartão é (imagem, fala): imagem = nome em cenas/ ("intro_0", "elevador"), None = tela escura,
"_" = por cima do quarto. E/Espaço/clique passa, Esc pula tudo.
Cada cena pode ser animada: cenas/<nome>_0.png, _1.png... no ritmo de game/cenas_anim.py. Sem quadros,
usa a imagem parada cenas/intro_<n>.png; sem arte nenhuma, fica escuro e só a fala aparece.
O tempo do jogo para enquanto ela está na tela.
"""
from __future__ import annotations

import math

import pygame

from game import abertura, cenas_anim, pixfont, rua, salas, sons, ui
from game.config import ASSETS, INTERNAL_W, INTERNAL_H, PLAYER_SPEED
from game.hudart import keycap
from game.scenes import Scene

FALAS = [
    "Sou estoquista no atacadão: caixa pra lá, palete pra cá o dia inteiro, por um salário mínimo.",
    "O salário mal fecha o mês. Aluguel, luz, internet... e quase nada sobra.",
    "O que sobra vai no prensadinho. Pelo menos aqui na janela, de noite, dá pra respirar.",
    "Aí, dichavando, caiu a ficha: e se eu plantar essas sementes? Uma planta só minha...",
]
FINAL = "Ideia: plantar as sementes do prensado. Compre um vaso e terra na Loja do PC."
FADE = 0.35


def _quadro(path) -> pygame.Surface:
    """Mantém a transparência dos quadros que têm (os vidros do ônibus)."""
    img = pygame.image.load(str(path))
    if img.get_size() == (2 * INTERNAL_W, 2 * INTERNAL_H):      # arte gravada em 1280x720 (fim_demo): cada ponto dela ocupa 2x2
        img = pygame.transform.scale(img, (INTERNAL_W, INTERNAL_H))
    return img.convert_alpha() if img.get_flags() & pygame.SRCALPHA else img.convert()


def load_scene(n: int | str | None) -> list[pygame.Surface]:
    """Os quadros da cena (vazio se não tem arte). n = número (intro_<n>) ou nome do arquivo em cenas/."""
    if n is None or n == "_":
        return []
    name = f"intro_{n}" if isinstance(n, int) else n
    base = ASSETS / "png" / "cenas"
    frames = []
    while (base / f"{name}_{len(frames)}.png").exists():
        frames.append(_quadro(base / f"{name}_{len(frames)}.png"))
    if not frames and (base / f"{name}.png").exists():
        frames.append(_quadro(base / f"{name}.png"))
    return frames


def _wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        test = f"{cur} {word}".strip()
        if pixfont.width(test) > width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = test
    return lines + ([cur] if cur else [])


def linha_com_destaque(hud, linha: str, centro: tuple[int, int], escala: int, alpha: int, aceso: bool) -> bool:
    """Uma linha centralizada em que o trecho entre asteriscos sai dourado, sem os asteriscos. Devolve se o destaque
    continua na linha seguinte."""
    x = centro[0] - pixfont.width(linha.replace("*", "")) * escala // 2
    for k, parte in enumerate(linha.split("*")):
        if k:
            aceso = not aceso
        if parte:
            ui.text(hud, parte, (x, centro[1]), ui.GOLD if aceso else ui.CREAM, escala, alpha=alpha)
            x += pixfont.width(parte) * escala + (escala if not parte.endswith(" ") else 0)
    return aceso


LEGENDA_W = 400          # largura máxima do texto da legenda (camada do HUD, 640 de largura)


def legenda(hud, fala: str, alpha: float = 1.0, contador: str = "", base: int = 16) -> pygame.Rect:
    """A fala como legenda de filme: centralizada embaixo, num fundo escuro translúcido do tamanho do texto,
    sem placa. O E (e o 1/4, se tiver) ficam pequenos à direita da última linha."""
    s = ui.TEXTO
    lines = _wrap(fala, (LEGENDA_W if s == 1 else 580) // s)
    larg = max(pixfont.width(l.replace("*", "")) for l in lines) * s if lines else 0
    k = keycap("E")
    extra = k.get_width() + 6 + (pixfont.width(contador) + 6 if contador else 0)
    h = 13 * s * len(lines) + 10
    r = pygame.Rect(0, 0, larg + 24 + extra, h)
    r.midbottom = (INTERNAL_W // 2, INTERNAL_H - base)
    fundo = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(fundo, (6, 6, 10, int(165 * alpha)), fundo.get_rect(), border_radius=6)
    hud.blit(fundo, r)
    a = int(255 * alpha)
    cx = r.centerx - extra // 2
    aceso = False
    for n, line in enumerate(lines):
        aceso = linha_com_destaque(hud, line, (cx, r.y + 5 + 13 * s * n), s, a, aceso)
    y = r.bottom - 5 - k.get_height()
    if contador:
        ui.text(hud, contador, (r.right - 8 - k.get_width() - 4, y + 1), ui.SOFT, anchor="topright", alpha=a)
    k.set_alpha(a)
    hud.blit(k, (r.right - 8 - k.get_width(), y))
    return r


class HistoriaScene(Scene):
    def __init__(self, game, game_scene, cards: list | None = None, on_done=None) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.i = 0
        self.t = self.t_cena = 0.0             # tempo do cartão e da cena (a mesma cena segue no cartão seguinte)
        self.cards = cards if cards is not None else list(enumerate(FALAS))
        self.falas = [f for _img, f in self.cards]
        self.imgs = [load_scene(img) for img, _f in self.cards]
        for (img, _f), frames in zip(self.cards, self.imgs):
            if abertura.tem_arte(img):
                abertura.preparar(img)
            else:
                cenas_anim.preparar(img, frames)
        self.on_done = on_done
        self.sonora = any(abertura.tem_arte(img) for img, _f in self.cards)
        if self.sonora:
            sons.carregar_efeitos()
        self.rua = rua.Rua(game_scene.sprites) if any(rua.etapa(img) is not None for img, _f in self.cards) else None
        self.overlay = all(img == "_" for img, _f in self.cards)     # pensamento: o quarto aparece atrás

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.finish()
            elif ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.next()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.next()

    def next(self) -> None:
        if self.t < FADE:                    # o quadro ainda está entrando: completa primeiro
            self.t = FADE
            return
        self.i += 1
        self.t = 0.0
        if self.i < len(self.cards) and not self._mesma_cena():
            self.t_cena = 0.0
            if self.sonora:
                sons.calar_efeitos(200)
        if self.i >= len(self.falas):
            self.finish()

    def finish(self) -> None:
        if self.sonora:
            sons.ambiente(None)
            sons.calar_efeitos(300)
        self.game.pop()
        if self.on_done is not None:
            self.on_done()
        else:
            self.gs.story_done()

    def _mesma_cena(self) -> bool:
        """O cartão continua no mesmo lugar do anterior (onibus -> onibus_olhos): não apaga a tela nem recomeça."""
        a, b = (str(self.cards[k][0]).split("_")[0] for k in (self.i - 1, self.i))
        return a == b and a not in ("None", "")

    def update(self, dt: float) -> None:
        antes, antes_fala = self.t_cena, self.t
        self.t += dt
        self.t_cena += dt
        nome = self.cards[self.i][0] if self.i < len(self.cards) else None
        if rua.etapa(nome) is not None:
            self.rua.update(rua.etapa(nome), dt)
        if self.sonora:
            sons.ambiente(abertura.ambiente(nome, self.t_cena) if abertura.tem_arte(nome) else None)
        if abertura.tem_arte(nome):
            for s in abertura.sons_entre(nome, antes, self.t_cena) + salas.sons_entre(nome, antes_fala, self.t):
                sons.play(s)
        if any(antes < b <= self.t_cena for b in cenas_anim.BIPES.get(nome, ())):      # o despertador
            sons.play("bip")

    def draw(self, surf, hud) -> None:
        i = min(self.i, len(self.falas) - 1)
        frames = self.imgs[i]
        if rua.etapa(self.cards[i][0]) is not None:
            self.rua.draw(surf)
        elif abertura.tem_arte(self.cards[i][0]):
            abertura.desenhar(surf, self.gs.sprites, self.cards[i][0], self.t_cena, self.t, self.falas[i])
        elif frames:
            antes = None                     # mesmo lugar, imagem nova: passa de uma para a outra
            if 0 < self.i < len(self.cards) and self._mesma_cena() and self.cards[i][0] != self.cards[i - 1][0]:
                antes = (self.cards[i - 1][0], self.imgs[i - 1])
            cenas_anim.desenhar(hud, self.cards[i][0], frames, self.t_cena, self.falas[i], self.t, antes)
        elif self.overlay:
            dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
            dim.fill((6, 8, 12, round(120 * (1.0 if self.i else min(1.0, self.t / 0.2)))))      # escurece aos poucos, só na primeira fala
            hud.blit(dim, (0, 0))
        else:
            hud.fill((14, 16, 22))
        legenda(hud, self.falas[i], min(1.0, self.t / 0.25),
                f"{i + 1}/{len(self.falas)}" if len(self.falas) > 1 else "")
        if len(self.falas) > 1:
            ui.text(hud, "Esc pula", (INTERNAL_W - 8, 6), ui.SOFT, anchor="topright")
        if self.t < FADE and not self.overlay and not (0 < self.i < len(self.cards) and self._mesma_cena()):     # entra vindo do preto
            dark = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
            dark.fill((0, 0, 0, int(255 * (1 - self.t / FADE))))
            hud.blit(dark, (0, 0))


def desenho_da_transicao(world, n: int) -> int | None:
    """O desenho n (0 ensacando, 1 uma hora depois, 2 óleo, 3 ônibus) só vale na hora e na casa que ele mostra; senão, tela preta."""
    from game import despejo
    dia = 6 <= world.clock.hour < 18
    if n != 3 and despejo.feito(world):                       # a parede é a do apê
        return None
    return n if dia == (n in (0, 3)) else None


class TransicaoScene(Scene):
    """Escurece, mostra um texto ("1 hora depois...", "Zzz..."), roda a ação (o pulo de tempo) e clareia. Com `depois`, não
    clareia: continua escuro e chama depois(), que abre a próxima cena sem o quarto aparecer no meio."""
    overlay = True
    SECONDS = 1.6
    COM_DESENHO, ENTRA = 2.4, 0.35             # com desenho (cenas/transicao_<n>): quanto dura, e cada escurecer ou clarear
    BONECO = {1: "espera", 3: "onibus_oleo"}   # estes são com o boneco do jogo (game/abertura.py), não com o desenho
    depois = desenho = viva = None

    def __init__(self, game, texto: str, acao, desenho: int | None = None) -> None:
        super().__init__(game)
        self.texto, self.acao, self.t, self.feito = texto, acao, 0.0, False
        p = ASSETS / "png" / "cenas" / f"transicao_{desenho}.png"
        if abertura.tem_arte(self.BONECO.get(desenho)):
            self.viva, self.SECONDS = self.BONECO[desenho], self.COM_DESENHO
            abertura.preparar(self.viva)
            if self.viva == "onibus_oleo":
                sons.carregar_efeitos()
        elif desenho is not None and p.exists():
            self.desenho, self.SECONDS = pygame.image.load(str(p)).convert(), self.COM_DESENHO

    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
            self.t = max(self.t, self.SECONDS - 2 * self.ENTRA if self.desenho or self.viva else self.SECONDS / 2)

    def update(self, dt: float) -> None:
        self.t += dt
        if not self.feito and self.t >= self.SECONDS / 2:
            self.feito = True
            self.acao()
        if self.viva:
            sons.ambiente(abertura.ambiente(self.viva, self.t) if self.t < self.SECONDS - self.ENTRA else None)
        if self.t >= self.SECONDS:
            self.game.pop()
            if self.depois:
                self.depois()

    def escuro(self) -> float:
        half = self.SECONDS / 2
        return self.t / (half * 0.6) if self.t < half else 1.0 if self.depois else (self.SECONDS - self.t) / (half * 0.6)

    def draw(self, surf, hud) -> None:
        if self.viva:
            return self._draw_viva(surf, hud)
        if self.desenho:
            return self._draw_desenho(hud)
        a = self.escuro()
        dark = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dark.fill((0, 0, 0, int(255 * max(0.0, min(1.0, a)))))
        hud.blit(dark, (0, 0))
        if a > 0.6:
            ui.text(hud, self.texto, (INTERNAL_W // 2, INTERNAL_H // 2 - 8), ui.CREAM, scale=2, anchor="midtop")

    def _draw_viva(self, surf, hud) -> None:
        """Como o desenho, mas com o boneco se mexendo: o quarto escurece, a cena clareia, escurece, e o quarto volta."""
        borda = min(self.t, self.SECONDS - self.t) / self.ENTRA
        if borda < 1:
            hud_escuro = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
            hud_escuro.fill((0, 0, 0, int(255 * max(0.0, borda))))
            hud.blit(hud_escuro, (0, 0))
            return
        a = min(1.0, borda - 1)
        hud.fill((0, 0, 0, 0))                                          # a barra do quarto não fica por cima da cena
        abertura.desenhar(surf, self.game.scenes[0].sprites, self.viva, self.t, self.t)
        if a < 1:
            surf.fill((round(255 * a),) * 3, special_flags=pygame.BLEND_RGB_MULT)
        legenda(hud, self.texto, a)

    def _draw_desenho(self, hud) -> None:
        """O quarto escurece, o desenho aparece com a frase embaixo, some, e o quarto clareia."""
        borda = min(self.t, self.SECONDS - self.t) / self.ENTRA          # 0 a 1: o quarto; 1 a 2: o desenho
        dark = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dark.fill((0, 0, 0, int(255 * max(0.0, min(1.0, borda)))))
        hud.blit(dark, (0, 0))
        a = max(0.0, min(1.0, borda - 1))
        if a:
            cena = pygame.Surface(hud.get_size())
            cena.blit(self.desenho, (0, 0))
            cena.set_alpha(int(255 * a))
            hud.blit(cena, (0, 0))
            legenda(hud, self.texto, a)


class DormirScene(TransicaoScene):
    """Ele chega na cama, deita, respira um pouco enquanto a luz cai, e a noite passa. De manhã ainda está deitado."""
    DEITA, LEVANTA, PENUMBRA = 1.2, 0.5, 0.45

    def __init__(self, game, gs, acao) -> None:
        super().__init__(game, "Zzz...", acao)
        self.gs, self.andou, self.deitado, self.fim = gs, 0.0, None, 0.0

    def handle(self, ev) -> None:
        if self.t > 0:
            super().handle(ev)
            if self.feito and ev.type == pygame.KEYDOWN:
                self.fim = self.LEVANTA                       # já é de manhã: levanta assim que clarear
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
            self.andou, self.deitado = 9.0, max(self.deitado or 0.0, self.DEITA)

    def update(self, dt: float) -> None:
        gs = self.gs
        if self.andou < 0.6:                                  # os passos que faltam até a beira da cama
            p, (c, r) = gs.player, gs.pl.cama[0]
            x, y = p.x, p.y
            self.andou += dt
            if not gs.andar_para(c + 0.5, r + 0.5, PLAYER_SPEED, dt) and math.hypot(p.x - x, p.y - y) > 0.2 * PLAYER_SPEED * dt:
                return
            self.andou = 9.0
        if self.deitado is None or gs.dormindo is None:
            gs.player.moving = False
            sons.play("coberta")
        self.deitado = (self.deitado or 0.0) + dt
        gs.dormindo = (self.deitado, self.feito)
        if self.deitado < self.DEITA:
            return
        if self.feito and not self.depois and self.t + dt >= self.SECONDS and self.fim < self.LEVANTA:
            self.fim += dt                                    # já clareou: mais um instante deitado
            self.t = self.SECONDS
            return
        if self.t + dt >= self.SECONDS:
            gs.dormindo, gs.player.facing = None, "s"
        super().update(dt)

    def escuro(self) -> float:
        if self.t <= 0:
            return self.PENUMBRA * min(1.0, (self.deitado or 0.0) / self.DEITA)
        a = super().escuro()
        return self.PENUMBRA + a * (1 - self.PENUMBRA) if not self.feito else a

