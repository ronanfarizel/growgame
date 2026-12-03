# Como trabalhamos no GrowGame (Ronan + Claude + Gemini)

Este arquivo vale para todo agente que mexer no projeto. `CLAUDE.md` e `GEMINI.md` só apontam para cá.

## Quem faz o quê
| Quem | Faz | Mexe em |
|---|---|---|
| **Gemini** | Toda a **arte** (sprites, cenário, HUD, PC, modo inspeção) e conteúdo de texto quando pedido | `assets/png/**`, `docs/arte/**` |
| **Claude** | **Código**: simulação, telas, animação, ligar a arte no jogo, testes, ferramentas | `game/**`, `tests/**`, `tools/**`, `main.py`, docs técnicos |
| **Ronan** | Decide o jogo, aprova pull requests, testa jogando | tudo |

- **Nunca** dois agentes no mesmo arquivo. Arte não mexe em código; código não redesenha arte do Gemini
  (pode gerar arte **provisória** por código, que a PNG substitui).
- O que fazer e para quem está em [docs/ROADMAP.md](docs/ROADMAP.md). Pedidos de arte estão em
  [docs/BRIEFING_GEMINI.md](docs/BRIEFING_GEMINI.md).

## Regras da arte (Gemini)
- Nomes e tamanhos exatos estão em `game/artspec.py` (fonte única) e no briefing. PNG RGBA, fundo transparente,
  pixel art de verdade (alfa 0 ou 255, sem borrão), isometria 2:1, contorno colorido, luz de cima.
- Antes de entregar, rode o conferidor (ou peça para o Ronan rodar):
  `.venv\Scripts\python tools\checar_arte.py <pasta> --folha screens\folha_arte.png`.
  Ele precisa terminar com **0 erros**.
- Arte nova entra num branch `arte/<assunto>` (ex.: `arte/inspecao`) com pull request para `main`.
  Sem acesso ao repositório: entregue um `.zip` com a estrutura `assets/png/...` e o Ronan sobe.

## Regras do código (Claude)
- Python 3.12, pygame-ce. Toda arte nova é lida com reserva: se o PNG faltar, o jogo usa arte gerada por código.
- `.venv\Scripts\python -m pytest` precisa passar antes de qualquer commit. Branch `claude/<assunto>` ou direto
  em `main` quando o Ronan pedir.
- Mudou nome/tamanho de arte? Atualize `game/artspec.py`, `ARTE.md` e o briefing no mesmo commit.

## Git
- Repositório privado: https://github.com/ronanfarizel/growgame. `main` sempre roda e passa nos testes.
- Antes de começar: `git pull`. Commits pequenos, mensagem em português dizendo o que muda no jogo.
- Não apagar nem reescrever histórico; não fazer push forçado.
