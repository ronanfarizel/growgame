# Como trabalhamos no GrowGame

Vale para toda pessoa e todo agente (Claude de qualquer um de nós). `CLAUDE.md` aponta para cá.

## Antes de qualquer coisa, leia
1. [docs/PROJETO.md](docs/PROJETO.md): o que o jogo é hoje, como rodar, onde fica cada coisa, como a arte entra.
2. [docs/DECISOES.md](docs/DECISOES.md): decisões de design e o porquê. Não contrarie sem falar com o Ronan.
3. [docs/ROADMAP.md](docs/ROADMAP.md): o que falta, quem pegou cada tarefa, o checklist da demo.
O repositório é a memória comum: o que não está nesses arquivos, o outro Claude não sabe.

## Quem faz o quê
| Quem | Faz |
|---|---|
| **Ronan** | Dono do jogo: decide design e história, aprova pull requests, gera arte no Gemini, testa jogando |
| **Amigo do Ronan** | Desenvolve com o Claude dele e gera arte no Gemini, como o Ronan |
| **Claude (de cada um)** | Código, testes, conversores de arte (`tools/`), briefings para o Gemini, documentação |
| **Gemini (gerador de imagem)** | Toda a arte final, a partir de um `docs/BRIEFING_*.md` |

## Regras do código
- Python 3.12 + pygame-ce. Polars/pandas não: é jogo.
- **`.venv\Scripts\python -m pytest -q` e `tools\checar_arte.py` passam antes de todo commit.**
- Balanço e números em `game/config.py`; nome e tamanho de arte em `game/artspec.py` (fontes únicas).
- Arte é lida com reserva: PNG faltando cai na arte por código, nunca quebra.
- Nunca redesenhar por código uma arte do Gemini (só efeitos por cima: luz, noite, balanço).
- Arte nova: briefing em `docs/`, conversor em `tools/`, **só as `folhas_brutas` do zip**. Ver PROJETO.md.
- Briefings para o Gemini: use o agente **briefing-gemini** (`.claude/agents/briefing-gemini.md`). Ele escreve o
  `docs/BRIEFING_*.md` e monta a pasta do pacote com as referências; a conversão e o commit ficam com a conversa principal.
- Antes de dizer "falta X", confira `git log` e `assets/png/`: não confie em memória.

## Git (nós dois commitando)
- Repositório **público**: https://github.com/ronanfarizel/growgame. Nada de dado pessoal, senha ou arquivo de terceiros.
- `main` sempre roda e passa nos testes. **Ninguém manda direto na `main`**: cada um trabalha num branch
  (`ronan/<assunto>`, `<amigo>/<assunto>`), abre pull request, e o outro revisa e aprova.
- Antes de começar: `git pull` na `main` e marque seu nome na tarefa do ROADMAP (no mesmo pull request).
  Dois não mexem no mesmo arquivo ao mesmo tempo; se precisar, combinem antes.
- Commits pequenos, mensagem em português dizendo o que muda no jogo.
- Ao terminar uma sessão: atualize o ROADMAP (feito/falta) e, se houve decisão nova, o DECISOES.md.
- Não reescrever histórico, não fazer push forçado, não apagar branch dos outros.
- Nunca sobem: `.venv/`, `dist/`, `build/`, `saves/`, `screens/`, `musica/`.
- Push, tag `demo-*` e apagar qualquer coisa: só com o "sim" do dono.
