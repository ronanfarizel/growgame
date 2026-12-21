r"""Gera o executável do Windows (pasta com GrowGame.exe), com o PyInstaller.

Uso (de dentro da pasta do projeto):
    .venv\Scripts\python -m pip install pyinstaller          (uma vez)
    .venv\Scripts\python tools\gerar_exe.py                   jogo completo  -> dist\GrowGame\
    .venv\Scripts\python tools\gerar_exe.py --demo            demo (7 dias)  -> dist\GrowGame_Demo\ + .zip

A pasta leva o Python, o pygame e a arte (assets/png e assets/txt). Não precisa de Python instalado para jogar.
Os saves ficam em saves\ ao lado do .exe. Sem assinatura digital: na primeira vez o Windows avisa
("Mais informações" > "Executar assim mesmo").
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST, BUILD = ROOT / "dist", ROOT / "build"
NOVO = BUILD / "novo"          # o PyInstaller apaga a pasta de saída: monta aqui e depois troca só o jogo
DEMO_HOOK = "import os\nos.environ['GROWGAME_DEMO'] = '1'\n"     # roda antes do jogo dentro do .exe da demo


def build(demo: bool, zip_it: bool, console: bool = False) -> Path:
    name = "GrowGame_Demo" if demo else "GrowGame"
    BUILD.mkdir(exist_ok=True)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
           "--console" if console else "--windowed",
           "--name", name, "--distpath", str(NOVO), "--workpath", str(BUILD / name), "--specpath", str(BUILD),
           "--add-data", f"{ROOT / 'assets' / 'png'};assets/png",
           "--add-data", f"{ROOT / 'assets' / 'txt'};assets/txt",
           "--add-data", f"{ROOT / 'assets' / 'trilha'};assets/trilha",
           "--exclude-module", "pytest"]
    if demo:
        hook = BUILD / "hook_demo.py"
        hook.write_text(DEMO_HOOK, encoding="utf-8")
        cmd += ["--runtime-hook", str(hook)]
    DIST.mkdir(exist_ok=True)
    cmd.append(str(ROOT / "main.py"))
    subprocess.run(cmd, check=True, cwd=ROOT)
    out = NOVO / name
    (out / "LEIA-ME.txt").write_text(
        f"{name}\n\nAbra {name}.exe para jogar.\n"
        "Se o Windows avisar \"O Windows protegeu o computador\": clique em \"Mais informações\" e depois em "
        "\"Executar assim mesmo\".\n\n"
        "Teclas: WASD anda · E interage · roda do mouse escolhe o alvo · Q olha a planta ou a janela de perto · "
        "1-8 item na mão · F2 acelera o tempo · H ajuda · F5 salva · F9 carrega · M música · F11 tela cheia · Esc menu (Opções > Vídeo: resolução)\n"
        + ("\nDemo: 7 dias de jogo.\n" if demo else ""), encoding="utf-8")
    if zip_it:
        z = shutil.make_archive(str(DIST / name), "zip", NOVO, name)
        print(f"zip: {z}")
    out = instalar(out, DIST / name)
    print(f"OK: {out / (name + '.exe')}")
    return out


def instalar(novo: Path, destino: Path) -> Path:
    """Troca o jogo em dist sem tocar em saves/ (partida e opções) nem em musica/ de quem joga ali."""
    destino.mkdir(parents=True, exist_ok=True)
    for item in novo.iterdir():
        alvo = destino / item.name
        if item.is_dir():
            if alvo.exists():
                shutil.rmtree(alvo)
            shutil.copytree(item, alvo)
        else:
            shutil.copy2(item, alvo)
    return destino


def main() -> None:
    ap = argparse.ArgumentParser(description="Gera o executável do GrowGame (PyInstaller).")
    ap.add_argument("--demo", action="store_true", help="versão demo (acaba no dia 8)")
    ap.add_argument("--sem-zip", action="store_true", help="não gera o .zip da pasta")
    ap.add_argument("--console", action="store_true", help="com janela de console (para ver erros)")
    a = ap.parse_args()
    build(a.demo, zip_it=not a.sem_zip, console=a.console)


if __name__ == "__main__":
    main()
