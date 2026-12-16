"""Retrato animado: conversor da folha 4x2 da IA, carregamento e máquina de estados (idle/talk/blink/ações)."""
import json
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from game import retratos  # noqa: E402
from game.retratos import AnimPortrait, ANIMATIONS, SIZE  # noqa: E402
import retrato_anim  # noqa: E402

pygame.init()


def _fake_sheet(path: Path) -> None:
    """Folha 4x2 como a IA entrega: fundo cinza liso, um boneco por célula (corpo mais alto no quadro 4)
    com um olho claro por dentro, e uma faixa de rótulo embaixo."""
    cw, ch = 200, 250
    s = pygame.Surface((cw * 4, ch * 2))
    s.fill((128, 128, 132))
    for i in range(8):
        x, y = (i % 4) * cw, (i // 4) * ch
        top = 40 if i == 4 else 70
        pygame.draw.rect(s, (60, 30, 20), (x + 60, y + top, 80, 200 * 0.82 - top + 5))
        pygame.draw.rect(s, (128, 128, 132), (x + 90, y + 100, 6, 6))        # cinza por dentro: não pode sumir
        pygame.draw.rect(s, (240, 240, 240), (x + 10, y + ch - 30, 120, 20))  # rótulo "01. IDLE"
    pygame.image.save(s, str(path))


def test_conversor_gera_folha_e_json(tmp_path):
    src = tmp_path / "folha.png"
    _fake_sheet(src)
    png, js = retrato_anim.build(src, "eu", out_dir=tmp_path)
    out = pygame.image.load(str(png))
    assert out.get_size() == (SIZE[0] * 4, SIZE[1] * 2)
    meta = json.loads(js.read_text(encoding="utf-8"))
    assert list(meta["frames"]) == retratos.ANIM_FRAMES
    # canto (fundo) transparente; centro do boneco opaco; rótulo fora
    assert out.get_at((2, 2)).a == 0
    assert out.get_at((SIZE[0] // 2, SIZE[1] - 3)).a == 255
    # cinza dentro do boneco continua (flood-fill só pela borda)
    olho = [out.get_at((x, y)) for x in range(SIZE[0]) for y in range(SIZE[1])
            if out.get_at((x, y)).a == 255 and abs(out.get_at((x, y)).r - 128) < 4]
    assert olho
    # pé no mesmo lugar em todos os quadros (mesma escala e base)
    for i in range(8):
        f = out.subsurface(((i % 4) * SIZE[0], (i // 4) * SIZE[1], *SIZE))
        assert f.get_bounding_rect().bottom == SIZE[1]
    # alfa duro (o checador aceita poucos níveis)
    alphas = {out.get_at((x, y)).a for x in range(0, out.get_width(), 3) for y in range(0, out.get_height(), 3)}
    assert alphas <= {0, 255}


def test_carrega_animado(tmp_path, monkeypatch):
    src = tmp_path / "folha.png"
    _fake_sheet(src)
    base = tmp_path / "png" / "retratos"
    retrato_anim.build(src, "vizinha", out_dir=base)
    monkeypatch.setattr(retratos, "ASSETS", tmp_path)
    a = retratos.animated("vizinha")
    assert a is not None and len(a.frames) == 8 and a.frame().get_size() == SIZE
    assert retratos.animated("motoboy") is None


def _anim() -> AnimPortrait:
    frames = [pygame.Surface(SIZE) for _ in range(8)]
    a = AnimPortrait(frames, ANIMATIONS, random.Random(1))
    a.next_blink = 999
    return a


def test_idle_fala_e_acoes():
    a = _anim()
    seen = set()
    for _ in range(200):
        a.update(0.01, talking=False)
        seen.add(a.index())
    assert seen == {0, 1}                                   # idle: fumaça
    seen = set()
    for _ in range(100):
        a.update(0.01, talking=True)
        seen.add(a.index())
    assert seen == {0, 3}                                   # fala: boca
    a.play("drag")
    seq = []
    for _ in range(110):
        a.update(0.01, talking=True)
        seq.append(a.index())
    assert seq[0] == 6 and 7 in seq and seq[-1] in (0, 3)   # trago, baforada, volta
    a.play("nada")                                          # ação desconhecida: ignora
    assert a.action is None


def test_piscada_aparece_e_some():
    a = _anim()
    a.next_blink = 0.05
    idx = []
    for _ in range(40):
        a.update(0.01, talking=False)
        idx.append(a.index())
    assert 2 in idx and idx[-1] != 2
    assert 3.0 <= a.next_blink <= 5.5


def test_fundo_magenta_sem_franja(tmp_path):
    """Folha no padrão do briefing: fundo #FF00FF com ruído de compressão e franja rosada no contorno."""
    cw, ch = 200, 250
    s = pygame.Surface((cw * 4, ch * 2))
    s.fill((255, 0, 255))
    for i in range(8):
        x, y = (i % 4) * cw, (i // 4) * ch
        pygame.draw.rect(s, (235, 20, 240), (x + 5, y + 5, 30, 30))               # magenta "sujo"
        pygame.draw.rect(s, (200, 120, 205), (x + 58, y + 68, 84, 140))           # franja rosada
        pygame.draw.rect(s, (40, 70, 45), (x + 60, y + 70, 80, 136))              # corpo
    src = tmp_path / "folha.png"
    pygame.image.save(s, str(src))
    png, _ = retrato_anim.build(src, "vizinha", out_dir=tmp_path)
    out = pygame.image.load(str(png))
    for x in range(out.get_width()):
        for y in range(out.get_height()):
            c = out.get_at((x, y))
            if c.a:
                assert not (c.r > c.g + 45 and c.b > c.g + 45), (x, y, c)
    assert out.get_at((SIZE[0] // 2, SIZE[1] - 3)).a == 255
