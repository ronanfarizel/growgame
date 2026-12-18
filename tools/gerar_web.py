"""Gera a versão de navegador do jogo com o pygbag (Python + pygame-ce em WebAssembly).

    .venv\\Scripts\\python -m pip install pygbag          (uma vez)
    .venv\\Scripts\\python tools\\gerar_web.py --demo      demo (7 dias) -> build\\web_src\\build\\web\\
    .venv\\Scripts\\python tools\\gerar_web.py --demo --servir   gera e abre em http://localhost:8000

Copia só o que o jogo usa (main.py, game/, assets/ sem alternativas/) para build/web_src e roda o pygbag.
A pasta build/web_src/build/web é o site pronto (index.html + growgame.apk): dá para subir no itch.io
(zipado, "HTML") ou no GitHub Pages. O runtime do Python é baixado do CDN do pygame-web na hora de jogar.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build" / "web_src"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "alternativas")
DEMO_LINE = "os.environ['GROWGAME_DEMO'] = '1'   # versão web da demo\n"


def stage(demo: bool) -> Path:
    if SRC.exists():
        shutil.rmtree(SRC)
    SRC.mkdir(parents=True)
    shutil.copytree(ROOT / "game", SRC / "game", ignore=IGNORE)
    shutil.copytree(ROOT / "assets", SRC / "assets", ignore=IGNORE)
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    if demo:
        main = main.replace("import sys\n", "import sys\n" + DEMO_LINE, 1)
    (SRC / "main.py").write_text(main, encoding="utf-8")
    return SRC


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="versão demo (acaba no dia 8)")
    ap.add_argument("--servir", action="store_true", help="depois de gerar, serve em localhost:8000")
    a = ap.parse_args()
    src = stage(a.demo)
    cmd = [sys.executable, "-m", "pygbag", "--title", "GrowGame" + (" (demo)" if a.demo else "")]
    if not a.servir:
        cmd.append("--build")
    cmd.append(str(src))
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)
    print("site:", src / "build" / "web")


if __name__ == "__main__":
    main()
