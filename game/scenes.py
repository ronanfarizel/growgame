"""Cenas: jogo (cômodo) e loja. A tela de inspeção da etapa 2 entra aqui como outra cena."""
from __future__ import annotations

import pygame

from game import procedural, ui
from game import save as savefile
from game.assets import Sprites
from game.camera import Camera
from game.config import (ART_SCALE as A, GENETICS, REACH, SPEEDS, TABLE_POS, SWITCH_POS, LAMP_CENTER,
                         INTERNAL_W, INTERNAL_H, WALL_H)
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
    def draw(self, surf: pygame.Surface, hud: pygame.Surface) -> None: ...


class GameScene(Scene):
    def __init__(self, game, world: World | None = None) -> None:
        super().__init__(game)
        self.sprites = Sprites()
        self.bg, self.bg_origin = procedural.room_background()
        self.pot_img = procedural.pot()
        self.table_img = procedural.table()
        self.hl_near = procedural.highlight_tile((255, 230, 120, 230), 1)
        self.hl_mouse = procedural.highlight_tile((255, 255, 255, 90))
        self.shadow_player = procedural.shadow(22, 8)
        self.shadow_pot = procedural.shadow(34, 12, 70)
        self.lights: dict[int, tuple[pygame.Surface, int]] = {}
        self.lamps: dict[tuple[int, bool], pygame.Surface] = {}
        self.t = 0.0
        self._dark: pygame.Surface | None = None
        self.camera = Camera()
        self.set_world(world or World())
        self.held: set[str] = set()
        self.tool = 0
        self.speed_i = 0
        self.floaters: list[ui.Floater] = []
        self.banner = ""
        self.banner_t = 0.0
        self.show_help = False
        self._anchors: dict[tuple[int, int], tuple[int, int]] = {}
        self._bubbles: list[tuple[str, int, int]] = []
        self.mouse_tile: tuple[int, int] | None = None

    def set_world(self, world: World) -> None:
        self.world = world
        self.player = Player(world.player_pos)

    @property
    def speed(self) -> int:
        return SPEEDS[self.speed_i]

    def say(self, msg: str) -> None:
        """Mensagem geral (salvar, carregar, velocidade) numa faixa no alto da tela."""
        if msg:
            self.banner, self.banner_t = msg, 2.2

    def float_at(self, msg: str, gx: float, gy: float, lift: int = 56) -> None:
        """Texto que sobe a partir de um ponto do cômodo e some."""
        if msg:
            self.floaters = [f for f in self.floaters if f.age < 0.25 or (f.gx, f.gy) != (gx, gy)]
            self.floaters.append(ui.Floater(msg, ui.floater_color(msg), gx, gy, lift))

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
            self.float_at("Chegue mais perto", self.player.x, self.player.y, 52)
            return
        obj = self.world.object_at(*t)
        cx, cy = t[0] + 0.5, t[1] + 0.5
        if obj == "mesa":
            self.game.push(ShopScene(self.game, self))
        elif obj == "timer":
            self.float_at(self.world.toggle_timer().split(" (")[0], cx, cy, 46)
        elif isinstance(obj, Pot):
            self.float_at(self.world.use_tool(ui.TOOLS[self.tool][0], obj), cx, cy, 62)

    def action_label(self, t: tuple[int, int]) -> str:
        """Texto da dica [E] para o alvo atual com a ferramenta na mão."""
        obj = self.world.object_at(*t)
        if obj == "mesa":
            return "Loja"
        if obj == "timer":
            nxt = 12 if self.world.photoperiod == 18 else 18
            return f"Timer → {nxt}/{24 - nxt}"
        if not isinstance(obj, Pot):
            return ""
        tool, pl = ui.TOOLS[self.tool][0], obj.plant
        if tool.startswith("semente:"):
            return "Vaso ocupado" if pl else f"Plantar {GENETICS[tool.split(':', 1)[1]]['nome']}"
        if pl is None:
            return "Vaso vazio: sementes no 4 e 5"
        if tool == "mao":
            return "Colher" if pl.harvestable else "Limpar vaso" if not pl.alive else "Ainda crescendo"
        if not pl.alive:
            return "Planta morta: use a mão"
        return {"regador": "Regar", "adubo": "Adubar"}.get(tool, "")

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
        x, y = self.game.to_world(pos)
        gx, gy = screen_to_grid(x - self.camera.ox, y - self.camera.oy)
        c, r = int(gx // 1), int(gy // 1)
        return (c, r) if self.world.inside(c, r) else None

    def sync_world(self) -> None:
        self.world.player_pos = [self.player.x, self.player.y]

    # ---------- atualização ----------
    def update(self, dt: float) -> None:
        self.t += dt
        self.world.update(dt, self.speed)
        self.player.update(dt, self.held, self.world.blocked)
        self.sync_world()
        self.camera.follow(self.player.x, self.player.y)
        for f in self.floaters:
            f.age += dt
        self.floaters = [f for f in self.floaters if f.age < f.life]
        if self.banner_t > 0:
            self.banner_t -= dt
            if self.banner_t <= 0:
                self.banner = ""

    # ---------- desenho ----------
    def draw(self, surf, hud) -> None:
        cam, w = self.camera, self.world
        surf.fill((20, 17, 22))
        x0, y0 = cam.to_screen(0, 0)
        surf.blit(self.bg, (x0 - self.bg_origin[0], y0 - self.bg_origin[1]))   # piso e paredes
        self._draw_glow(surf)
        # destaque
        t = self.target()
        if self.mouse_tile and self.mouse_tile != t:
            surf.blit(self.hl_mouse, cam.tile_origin(*self.mouse_tile))
        if t:
            surf.blit(self.hl_near, cam.tile_origin(*t))
        # objetos e jogador por profundidade
        self._anchors.clear()
        self._bubbles.clear()
        items = []
        for p in w.pots:
            items.append((depth(p.col + 0.5, p.row + 0.5), "pot", p))
        items.append((depth(TABLE_POS[0] + 0.5, TABLE_POS[1] + 0.5), "mesa", None))
        items.append((depth(SWITCH_POS[0] + 0.5, SWITCH_POS[1] + 0.5), "timer", None))
        items.append((depth(self.player.x, self.player.y), "player", None))
        for _, kind, obj in sorted(items, key=lambda i: i[0]):
            getattr(self, f"_draw_{kind}")(surf, obj)
        self._draw_light(surf)
        # camada do HUD (640x360, pixel grande): balões, textos flutuantes, dica de ação
        for status, bx, by in self._bubbles:
            ui.draw_bubble(hud, status, bx // A, by // A, self.t)
        if t and t in self._anchors:
            label = self.action_label(t)
            ax, ay = self._anchors[t]
            if label:
                bubble = any(b[1] == ax for b in self._bubbles)
                ui.draw_prompt(hud, label, ax // A, ay // A - (24 if bubble else 4))
        ui.draw_floaters(hud, self.floaters, lambda gx, gy: tuple(v // A for v in cam.to_screen(gx, gy)))
        ui.draw_top(hud, w, self.speed)
        pot = w.object_at(*t) if t else None
        if isinstance(pot, Pot) and pot.plant and not self.show_help:
            ui.draw_plant_tooltip(hud, pot.plant)
        ui.draw_hotbar(hud, self.tool, w)
        ui.draw_banner(hud, self.banner, int(255 * min(1.0, self.banner_t / 0.4)))
        if self.show_help:
            ui.draw_help(hud)

    def _foot(self, gx, gy):
        return self.camera.to_screen(gx, gy)

    def _draw_pot(self, surf, pot: Pot) -> None:
        x, y = self._foot(pot.col + 0.5, pot.row + 0.5)
        surf.blit(self.shadow_pot, self.shadow_pot.get_rect(center=(x + 2 * A, y + 5 * A)))
        r = self.pot_img.get_rect(midbottom=(x, y + 6 * A))
        surf.blit(self.pot_img, r)
        pl = pot.plant
        if pl:
            st = pl.inspect_state()
            mood = "sede" if st["com_sede"] else "fome" if st["com_fome"] else "ok"
            frame = int(self.t * 1.6 + pot.col + pot.row * 2)
            img = self.sprites.plant(pl.genetic, pl.sprite_phase(), frame, mood)
            ir = img.get_rect(midbottom=(x, r.top + 6 * A))
            surf.blit(img, ir)
            top = ir.top + img.get_bounding_rect().top
            status = ui.plant_status(pl)
            if status:
                self._bubbles.append((status, x, top - 2 * A))
            self._anchors[(pot.col, pot.row)] = (x, top - 2 * A)
        else:
            self._anchors[(pot.col, pot.row)] = (x, r.top - 4 * A)

    def _draw_mesa(self, surf, _):
        x, y = self._foot(TABLE_POS[0] + 0.5, TABLE_POS[1] + 0.5)
        r = self.table_img.get_rect(midbottom=(x, y + 21 * A))
        surf.blit(self.table_img, r)
        self._anchors[TABLE_POS] = (x, r.top)

    def _draw_timer(self, surf, _):
        x, y = self._foot(SWITCH_POS[0] + 0.5, SWITCH_POS[1] + 0.5)
        key = ("timer", self.world.photoperiod)
        if key not in self.lamps:
            self.lamps[key] = procedural.switch(self.world.photoperiod == 12)
        img = self.lamps[key]
        r = img.get_rect(midbottom=(x, y + A))
        surf.blit(img, r)
        self._anchors[SWITCH_POS] = (x, r.top - 2 * A)

    def _draw_player(self, surf, _):
        p = self.player
        x, y = self._foot(p.x, p.y)
        surf.blit(self.shadow_player, self.shadow_player.get_rect(center=(x, y)))
        if p.moving:
            img = self.sprites.player.get((p.facing, p.frame)) or self.sprites.player[("s", 0)]
        else:
            img = self.sprites.idle(p.facing, self.t)
        surf.blit(img, img.get_rect(midbottom=(x, y + A)))

    def _draw_glow(self, surf) -> None:
        """Mancha de luz quente no piso embaixo da lâmpada (soma de cor, em anéis)."""
        if not self.world.lamp_on:
            return
        lx, ly = self.camera.to_screen(*LAMP_CENTER)
        lvl = self.world.lamp_level
        if lvl not in self.lights:
            self.lights[lvl] = procedural.light_pool(lvl)
        pool, drop = self.lights[lvl]
        surf.blit(pool, (lx - pool.get_width() // 2, ly - drop), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_light(self, surf) -> None:
        w, cam = self.world, self.camera
        lx, ly = cam.to_screen(*LAMP_CENTER)
        on = w.lamp_on
        if not on:
            if self._dark is None:
                self._dark = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                self._dark.fill((10, 12, 40, 120))
            surf.blit(self._dark, (0, 0))
        key = (w.lamp_level, on)
        if key not in self.lamps:
            self.lamps[key] = procedural.lamp(*key)
        lamp = self.lamps[key]
        top = cam.to_screen(0, 0)[1] - WALL_H               # altura do teto
        lamp_y = ly - 96 * A
        pygame.draw.rect(surf, procedural.METAL_D, (lx - 2 * A, top, A, lamp_y + 4 * A - top))
        pygame.draw.rect(surf, procedural.METAL[3], (lx - A, top, A, lamp_y + 4 * A - top))
        surf.blit(lamp, lamp.get_rect(midtop=(lx, lamp_y)))


class ShopScene(Scene):
    overlay = True

    def __init__(self, game, game_scene: GameScene) -> None:
        super().__init__(game)
        self.gs = game_scene
        self.sel = 0
        self.rows: list[pygame.Rect] = []
        self.msg = ""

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
            p = self.game.to_hud(ev.pos)
            for i, r in enumerate(self.rows):
                if r.collidepoint(p):
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            p = self.game.to_hud(ev.pos)
            for i, r in enumerate(self.rows):
                if r.collidepoint(p):
                    self.buy(i)
                    return
            self.game.pop()

    def buy(self, i: int) -> None:
        items = self.items()
        self.sel = i
        self.msg = buy(self.gs.world, items[i]["id"])
        self.sel = min(self.sel, len(self.items()) - 1)

    def draw(self, surf, hud) -> None:
        dim = pygame.Surface(hud.get_size(), pygame.SRCALPHA)
        dim.fill((10, 8, 6, 110))
        hud.blit(dim, (0, 0))
        self.rows = ui.draw_shop(hud, self.gs.world, self.items(), self.sel, self.msg)
