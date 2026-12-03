"""Cenas: jogo (cômodo) e loja. A tela de inspeção da etapa 2 entra aqui como outra cena."""
from __future__ import annotations

import pygame

from game import procedural, ui
from game import save as savefile
from game.assets import Sprites
from game.camera import Camera
from game.config import (ROOM_COLS, ROOM_ROWS, REACH, SPEEDS, TABLE_POS, SWITCH_POS, LAMP_CENTER,
                         INTERNAL_W, INTERNAL_H, TILE_W, TILE_H)
from game.economy import shop_items, buy
from game.iso import screen_to_grid, depth
from game.player import Player
from game.world import World, Pot

MOVE_KEYS = {
    pygame.K_w: "n", pygame.K_UP: "n", pygame.K_s: "s", pygame.K_DOWN: "s",
    pygame.K_d: "l", pygame.K_RIGHT: "l", pygame.K_a: "o", pygame.K_LEFT: "o",
}


class Scene:
    overlay = False      # se True, a cena de baixo continua sendo desenhada

    def __init__(self, game) -> None:
        self.game = game

    def handle(self, ev: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, surf: pygame.Surface) -> None: ...


class GameScene(Scene):
    def __init__(self, game, world: World | None = None) -> None:
        super().__init__(game)
        self.sprites = Sprites()
        self.floor = procedural.floor_tile()
        self.pot_img = procedural.pot()
        self.table_img = procedural.table()
        self.hl_near = procedural.highlight_tile((255, 230, 120, 220))
        self.hl_mouse = procedural.highlight_tile((255, 255, 255, 90))
        self.camera = Camera()
        self.set_world(world or World())
        self.held: set[str] = set()
        self.tool = 0
        self.speed_i = 0
        self.toast = ""
        self.toast_t = 0.0
        self.show_help = True
        self.mouse_tile: tuple[int, int] | None = None

    def set_world(self, world: World) -> None:
        self.world = world
        self.player = Player(world.player_pos)

    @property
    def speed(self) -> int:
        return SPEEDS[self.speed_i]

    def say(self, msg: str) -> None:
        if msg:
            self.toast, self.toast_t = msg, 2.5

    # ---------- alvo ----------
    def target(self) -> tuple[int, int] | None:
        """O que a ação vai atingir: o tile sob o mouse (se alcançável) ou o objeto mais próximo."""
        p = self.player
        if self.mouse_tile and self.mouse_tile in self.world.interactables():
            if p.dist_to_tile(*self.mouse_tile) <= REACH:
                return self.mouse_tile
        near = [(p.dist_to_tile(c, r), (c, r)) for c, r in self.world.interactables()]
        near = [n for n in near if n[0] <= REACH]
        return min(near)[1] if near else None

    def act(self) -> None:
        t = self.target()
        if t is None:
            self.say("Chegue mais perto de um vaso, da mesa ou do timer.")
            return
        obj = self.world.object_at(*t)
        if obj == "mesa":
            self.game.push(ShopScene(self.game, self))
        elif obj == "timer":
            self.say(self.world.toggle_timer())
        elif isinstance(obj, Pot):
            self.say(self.world.use_tool(ui.TOOLS[self.tool][0], obj))

    # ---------- eventos ----------
    def handle(self, ev) -> None:
        if ev.type == pygame.KEYDOWN:
            if ev.key in MOVE_KEYS:
                self.held.add(MOVE_KEYS[ev.key])
            elif pygame.K_1 <= ev.key <= pygame.K_5:
                self.tool = ev.key - pygame.K_1
            elif ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN):
                self.act()
            elif ev.key == pygame.K_h:
                self.show_help = not self.show_help
            elif ev.key == pygame.K_F2:
                self.speed_i = (self.speed_i + 1) % len(SPEEDS)
                self.say(f"Velocidade do tempo x{self.speed}")
            elif ev.key == pygame.K_F5:
                self.sync_world()
                p = savefile.save(self.world)
                self.say(f"Jogo salvo ({p.name})")
            elif ev.key == pygame.K_F9:
                w = savefile.load()
                if w:
                    self.set_world(w)
                    self.say("Jogo carregado")
                else:
                    self.say("Nenhum save encontrado")
            elif ev.key == pygame.K_ESCAPE:
                self.game.running = False
        elif ev.type == pygame.KEYUP and ev.key in MOVE_KEYS:
            self.held.discard(MOVE_KEYS[ev.key])
        elif ev.type == pygame.MOUSEMOTION:
            self.mouse_tile = self.tile_under(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.mouse_tile = self.tile_under(ev.pos)
            self.act()
        elif ev.type == pygame.MOUSEWHEEL:
            self.tool = (self.tool - ev.y) % len(ui.TOOLS)

    def tile_under(self, pos) -> tuple[int, int] | None:
        x, y = self.game.to_internal(pos)
        gx, gy = screen_to_grid(x - self.camera.ox, y - self.camera.oy)
        c, r = int(gx // 1), int(gy // 1)
        return (c, r) if self.world.inside(c, r) else None

    def sync_world(self) -> None:
        self.world.player_pos = [self.player.x, self.player.y]

    # ---------- atualização ----------
    def update(self, dt: float) -> None:
        self.world.update(dt, self.speed)
        self.player.update(dt, self.held, self.world.blocked)
        self.sync_world()
        self.camera.follow(self.player.x, self.player.y)
        if self.toast_t > 0:
            self.toast_t -= dt
            if self.toast_t <= 0:
                self.toast = ""

    # ---------- desenho ----------
    def draw(self, surf) -> None:
        cam, w = self.camera, self.world
        surf.fill((24, 20, 26))
        # paredes do fundo
        for c in range(ROOM_COLS):
            procedural.draw_wall_segment(surf, cam.to_screen(c, 0), cam.to_screen(c + 1, 0), False)
        for r in range(ROOM_ROWS):
            procedural.draw_wall_segment(surf, cam.to_screen(0, r + 1), cam.to_screen(0, r), True)
        # piso
        for r in range(ROOM_ROWS):
            for c in range(ROOM_COLS):
                surf.blit(self.floor, cam.tile_origin(c, r))
        self._draw_glow(surf)
        # destaque
        t = self.target()
        if self.mouse_tile and self.mouse_tile != t:
            surf.blit(self.hl_mouse, cam.tile_origin(*self.mouse_tile))
        if t:
            surf.blit(self.hl_near, cam.tile_origin(*t))
        # objetos e jogador por profundidade
        items = []
        for p in w.pots:
            items.append((depth(p.col + 0.5, p.row + 0.5), "pot", p))
        items.append((depth(TABLE_POS[0] + 0.5, TABLE_POS[1] + 0.5), "mesa", None))
        items.append((depth(SWITCH_POS[0] + 0.5, SWITCH_POS[1] + 0.5), "timer", None))
        items.append((depth(self.player.x, self.player.y), "player", None))
        for _, kind, obj in sorted(items, key=lambda i: i[0]):
            getattr(self, f"_draw_{kind}")(surf, obj)
        self._draw_light(surf)
        # HUD
        ui.draw_top(surf, w, self.speed)
        pot = w.object_at(*t) if t else None
        if isinstance(pot, Pot) and pot.plant and not self.show_help:
            ui.draw_plant_panel(surf, pot.plant)
        ui.draw_hotbar(surf, self.tool, w)
        ui.draw_toast(surf, self.toast)
        if self.show_help:
            ui.draw_help(surf)

    def _foot(self, gx, gy):
        return self.camera.to_screen(gx, gy)

    def _draw_pot(self, surf, pot: Pot) -> None:
        x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
        r = self.pot_img.get_rect(midbottom=(x, y + 3))
        surf.blit(self.pot_img, r)
        if pot.plant:
            img = self.sprites.plant(pot.plant.genetic, pot.plant.sprite_phase())
            surf.blit(img, img.get_rect(midbottom=(x, r.top + 2)))

    def _draw_mesa(self, surf, _):
        x, y = self._foot(TABLE_POS[0] + 0.5, TABLE_POS[1] + 0.5)
        surf.blit(self.table_img, self.table_img.get_rect(midbottom=(x, y + 6)))

    def _draw_timer(self, surf, _):
        x, y = self._foot(SWITCH_POS[0] + 0.5, SWITCH_POS[1] + 0.5)
        img = procedural.switch(self.world.photoperiod == 12)
        surf.blit(img, img.get_rect(midbottom=(x, y + 1)))

    def _draw_player(self, surf, _):
        p = self.player
        x, y = self._foot(p.x, p.y)
        shadow = pygame.Surface((12, 4), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
        surf.blit(shadow, shadow.get_rect(center=(x, y)))
        img = self.sprites.player.get((p.facing, p.frame)) or self.sprites.player.get(("s", 0))
        if img:
            surf.blit(img, img.get_rect(midbottom=(x, y + 1)))

    def _draw_glow(self, surf) -> None:
        """Mancha de luz quente no piso embaixo da lâmpada (soma de cor, em anéis)."""
        if not self.world.lamp_on:
            return
        lx, ly = self.camera.to_screen(*LAMP_CENTER)
        rad = 76 if self.world.lamp_level >= 2 else 56
        glow = pygame.Surface((INTERNAL_W, INTERNAL_H))
        for i in (1.0, 0.75, 0.5):
            pygame.draw.ellipse(glow, (14, 12, 4),
                                pygame.Rect(0, 0, rad * 2 * i, rad * i).move(lx - rad * i, ly - rad * i / 2))
            surf.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            glow.fill((0, 0, 0))

    def _draw_light(self, surf) -> None:
        w, cam = self.world, self.camera
        lx, ly = cam.to_screen(*LAMP_CENTER)
        on = w.lamp_on
        if not on:
            dark = pygame.Surface((INTERNAL_W, INTERNAL_H), pygame.SRCALPHA)
            dark.fill((10, 12, 40, 120))
            surf.blit(dark, (0, 0))
        lamp = procedural.lamp(w.lamp_level, on)
        top = cam.to_screen(LAMP_CENTER[0] - 3.5, LAMP_CENTER[1] - 3.5)[1] - 40   # teto
        pygame.draw.line(surf, procedural.METAL_D, (lx, top), (lx, ly - 46))
        surf.blit(lamp, lamp.get_rect(midtop=(lx, ly - 46)))


class ShopScene(Scene):
    overlay = True

    def __init__(self, game, game_scene: GameScene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.sel = 0
        self.rows: list[pygame.Rect] = []

    def items(self):
        return shop_items(self.gs.world)

    def handle(self, ev) -> None:
        n = len(self.items())
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                self.game.pop()
            elif ev.key in (pygame.K_w, pygame.K_UP):
                self.sel = (self.sel - 1) % n
            elif ev.key in (pygame.K_s, pygame.K_DOWN):
                self.sel = (self.sel + 1) % n
            elif ev.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.buy(self.sel)
        elif ev.type == pygame.MOUSEMOTION:
            p = self.game.to_internal(ev.pos)
            for i, r in enumerate(self.rows):
                if r.collidepoint(p):
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            p = self.game.to_internal(ev.pos)
            for i, r in enumerate(self.rows):
                if r.collidepoint(p):
                    self.buy(i)
                    return
            self.game.pop()

    def buy(self, i: int) -> None:
        items = self.items()
        self.gs.say(buy(self.gs.world, items[i]["id"]))
        self.sel = min(self.sel, len(self.items()) - 1)

    def update(self, dt: float) -> None:
        if self.gs.toast_t > 0:    # o jogo fica pausado com a loja aberta; só o aviso some
            self.gs.toast_t -= dt
            if self.gs.toast_t <= 0:
                self.gs.toast = ""

    def draw(self, surf) -> None:
        items = self.items()
        r = pygame.Rect(0, 0, 250, 40 + 16 * len(items))
        r.center = (INTERNAL_W // 2, INTERNAL_H // 2 - 8)
        ui.panel(surf, r)
        ui.text(surf, "Mesa: loja e venda", (r.x + 8, r.y + 6))
        ui.text(surf, f"$ {self.gs.world.inv.money:.0f}", (r.right - 8, r.y + 6), anchor="topright", color=ui.GOOD)
        self.rows = []
        for i, it in enumerate(items):
            row = pygame.Rect(r.x + 4, r.y + 22 + i * 16, r.w - 8, 15)
            self.rows.append(row)
            if i == self.sel:
                pygame.draw.rect(surf, (90, 74, 50), row)
            col = ui.WHITE if it["ok"] else pygame.Color("#7a7060")
            ui.text(surf, it["rotulo"], (row.x + 4, row.y + 2), color=col, size=15)
            preco = it["preco"]
            ptxt = f"+$ {-preco:.0f}" if preco < 0 or it["id"] == "vender" else f"$ {preco:.0f}"
            ui.text(surf, ptxt, (row.right - 4, row.y + 2), anchor="topright", size=15,
                    color=ui.GOOD if it["id"] == "vender" else col)
        ui.text(surf, "W/S escolher · E comprar · Esc fechar", (r.centerx, r.bottom - 4),
                anchor="midbottom", size=13, color=pygame.Color("#bfb39a"))
        ui.draw_toast(surf, self.gs.toast)
