import os
import random
import struct
import wave

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from game.musica import Music, tracks  # noqa: E402


def _wav(p):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        w.writeframes(b"".join(struct.pack("<h", 0) for _ in range(2205)))


def test_so_arquivos_de_musica(tmp_path):
    _wav(tmp_path / "b.wav")
    (tmp_path / "a.mp3").write_bytes(b"x")
    (tmp_path / "leia.txt").write_text("x")
    assert [p.name for p in tracks(tmp_path)] == ["a.mp3", "b.wav"]


def test_pasta_vazia_fica_muda_e_aparece_sozinha(tmp_path):
    pygame.init()
    pasta = tmp_path / "musica"
    m = Music(pasta)
    assert pasta.is_dir() and m.next() is None


def test_toca_pula_arquivo_ruim_e_desliga(tmp_path):
    pygame.init()
    _wav(tmp_path / "boa.wav")
    (tmp_path / "quebrada.mp3").write_bytes(b"isto nao e mp3")
    m = Music(tmp_path, random.Random(1))
    if not m.ok:
        return                                   # máquina sem áudio nenhum
    assert m.next() == "boa"
    assert m.toggle() is False and m.current is None
    assert m.toggle() is True
