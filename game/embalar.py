"""Embalar: 1 bud = 1 g = 1 zip lock. O cliente do DarkChat só compra embalado; o atravessador leva de qualquer jeito.

Lógica em Python puro (pack_one, can_pack); a tela do minigame (arrastar o bud para dentro do saquinho) fica em
EmbalarScene, que importa o pygame só quando abre.
"""
from __future__ import annotations

from game.economy import merge_lot


def loose_lots(inv) -> list[dict]:
    return [h for h in inv.harvest if not h.get("emb") and h["grams"] >= 1]


def can_pack(world) -> tuple[bool, str]:
    inv = world.inv
    if not loose_lots(inv):
        return False, "Nada a granel pra embalar."
    if inv.ziplock <= 0:
        return False, "Sem zip lock. Compre no PC (Agricultura)."
    return True, ""


def pack_one(world) -> str:
    """Põe 1 g (o lote a granel de menor cor primeiro) num zip lock."""
    ok, why = can_pack(world)
    if not ok:
        return why
    inv = world.inv
    lot = min(loose_lots(inv), key=lambda h: (h["stars"], -h["grams"]))
    lot["grams"] = round(lot["grams"] - 1, 1)
    inv.ziplock -= 1
    novo = {k: lot[k] for k in ("genetic", "stars", "ambar", "curado") if k in lot}
    novo.update(grams=1.0, emb=True)
    inv.harvest[:] = [h for h in inv.harvest if h["grams"] > 0.05]
    merge_lot(inv, novo)
    world.stats["embalou_g"] = world.stats.get("embalou_g", 0) + 1
    return f"Embalou 1 g ({inv.packed_grams():.0f} g embalado)"


def pack_all(world) -> int:
    """Embala tudo que der (bot e testes). Devolve quantos saquinhos fechou."""
    n = 0
    while can_pack(world)[0]:
        pack_one(world)
        n += 1
    return n


# ---------------------------------------------------------------- tela do minigame
def _bud_name(genetic: str) -> str:
    return "bud_leitoso" if genetic == "prensado" else f"{genetic}_bud_leitoso"


class EmbalarScene:
    """Mesa de embalar: os buds (1 g cada) à esquerda, o zip lock aberto à direita. Arraste um bud com o mouse
    para dentro do saquinho (ou aperte E) e ele fecha; vem o próximo. Esc/Q volta."""
    overlay = False
    BAG = (820, 300)                  # centro do saquinho (pixels do mundo 1280x720)
    BAG_R = 120

    def __init__(self, game, game_scene) -> None:
        import pygame
        from game.config import ASSETS
        self.pg = pygame
        self.game, self.gs = game, game_scene
        self.t, self.drag, self.closed_t = 0.0, None, -1.0
        base = ASSETS / "png" / "inspecao"
        self.bg = pygame.image.load(str(base / "fundo.png")).convert() if (base / "fundo.png").exists() else None
        self.buds: dict[str, pygame.Surface] = {}
        for gen in ("prensado", "rapida", "lenta"):
            p = base / f"{_bud_name(gen)}.png"
            if p.exists():
                self.buds[gen] = pygame.transform.scale_by(pygame.image.load(str(p)).convert_alpha(), 0.6)
        zp = ASSETS / "png" / "hud" / "loja_ziplock.png"
        self.bag = (pygame.transform.scale_by(pygame.image.load(str(zp)).convert_alpha(), 8)
                    if zp.exists() else None)

    @property
    def world(self):
        return self.gs.world

    def _slots(self) -> list[tuple[int, int, str]]:
        """Os buds que ainda estão na mesa (até 10 aparecem), com a genética de cada um."""
        out = []
        for lot in sorted(loose_lots(self.world.inv), key=lambda h: (h["stars"], -h["grams"])):
            for _ in range(int(lot["grams"])):
                i = len(out)
                if i >= 10:
                    return out
                out.append((140 + (i % 3) * 130, 150 + (i // 3) * 120, lot["genetic"]))
        return out

    def _pack(self) -> None:
        from game import roteiro, sons
        msg = pack_one(self.world)
        if msg.startswith("Embalou"):
            self.closed_t = 0.0
            sons.play("colher")
        self.gs.say(msg)
        roteiro.check(self.world)
        if not can_pack(self.world)[0] and not msg.startswith("Embalou"):
            self.gs.say(msg)

    def handle(self, ev) -> None:
        pg = self.pg
        if ev.type == pg.KEYDOWN:
            if ev.key in (pg.K_ESCAPE, pg.K_q):
                self.game.pop()
            elif ev.key in (pg.K_e, pg.K_SPACE, pg.K_RETURN):
                if can_pack(self.world)[0]:
                    self._pack()
                else:
                    self.game.pop()
        elif ev.type == pg.MOUSEBUTTONDOWN and ev.button == 1:
            x, y = self.game.to_world(ev.pos)
            for sx, sy, gen in self._slots():
                if abs(x - sx) < 50 and abs(y - sy) < 50:
                    self.drag = [x, y, gen]
                    return
        elif ev.type == pg.MOUSEMOTION and self.drag:
            self.drag[0], self.drag[1] = self.game.to_world(ev.pos)
        elif ev.type == pg.MOUSEBUTTONUP and ev.button == 1 and self.drag:
            x, y, _g = self.drag
            self.drag = None
            bx, by = self.BAG
            if (x - bx) ** 2 + (y - by) ** 2 <= self.BAG_R ** 2:
                self._pack()

    def update(self, dt: float) -> None:
        self.t += dt
        if self.closed_t >= 0:
            self.closed_t += dt
            if self.closed_t > 0.5:
                self.closed_t = -1.0

    def _draw_bud(self, surf, gen: str, x: int, y: int) -> None:
        pg = self.pg
        img = self.buds.get(gen) or self.buds.get("prensado")
        if img is not None:
            surf.blit(img, img.get_rect(center=(x, y)))
        else:
            pg.draw.circle(surf, (110, 170, 70), (x, y), 26)
            pg.draw.circle(surf, (230, 150, 60), (x + 8, y - 6), 4)

    def draw(self, surf, hud) -> None:
        from game import ui
        from game.config import INTERNAL_W, INTERNAL_H
        pg = self.pg
        if self.bg is not None:
            surf.blit(pg.transform.scale(self.bg, surf.get_size()), (0, 0))
        else:
            surf.fill((60, 44, 30))
        slots = self._slots()
        dragging = self.drag is not None
        for i, (sx, sy, gen) in enumerate(slots):
            if dragging and i == 0:
                continue
            self._draw_bud(surf, gen, sx, sy)
        bx, by = self.BAG
        if self.bag is not None:
            img = self.bag if self.closed_t < 0 else pg.transform.scale_by(self.bag, 0.9)
            surf.blit(img, img.get_rect(center=(bx, by)))
        else:
            r = pg.Rect(0, 0, 200, 240)
            r.center = (bx, by)
            pg.draw.rect(surf, (225, 230, 240), r, border_radius=8)
            pg.draw.rect(surf, (200, 60, 60), (r.x, r.y + 20, r.w, 8))
        if self.drag:
            self._draw_bud(surf, self.drag[2], int(self.drag[0]), int(self.drag[1]))
        inv = self.world.inv
        r = pg.Rect(10, 10, 300, 52)
        hud.blit(ui.frame("placa", r.w, r.h), r)
        ui.text(hud, "Embalar: 1 bud = 1 g = 1 zip lock", (r.x + 12, r.y + 8), ui.CREAM)
        ui.text(hud, f"a granel {inv.loose_grams():.0f} g · embalado {inv.packed_grams():.0f} g · "
                     f"zip lock {inv.ziplock}", (r.x + 12, r.y + 26), ui.GOLD)
        ok, why = can_pack(self.world)
        dica = "Arraste o bud pro saquinho (ou E)" if ok else f"{why} · E/Esc volta"
        ui.text(hud, dica, (INTERNAL_W // 2, INTERNAL_H - 22), ui.CREAM, anchor="midtop")
