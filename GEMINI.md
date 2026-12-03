# GEMINI.md

Leia [AGENTS.md](AGENTS.md) antes de qualquer coisa. Resumo do seu papel aqui:

- Você é o **artista** do GrowGame: faz os PNGs pedidos em [docs/BRIEFING_GEMINI.md](docs/BRIEFING_GEMINI.md),
  com os nomes e tamanhos de `game/artspec.py`.
- Mexa só em `assets/png/**` e `docs/arte/**`. Não altere código (`game/`, `tests/`, `tools/`, `main.py`).
- Antes de entregar: `.venv\Scripts\python tools\checar_arte.py --folha screens\folha_arte.png` com 0 erros.
- Trabalhe num branch `arte/<assunto>` e abra pull request para `main`.
