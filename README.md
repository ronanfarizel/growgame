# GrowGame

Protótipo de jogo de cultivo indoor em pixel art isométrica (mundo 1280×720 com sprites 64×96, HUD 640×360 ampliado ×2), 100% Python (pygame-ce).

## Rodar
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Como jogar e como o projeto funciona
Tudo atualizado em [docs/PROJETO.md](docs/PROJETO.md) (regras do jogo, teclas, onde fica cada coisa, como a arte entra).
Para trabalhar no projeto (pessoas e agentes): [AGENTS.md](AGENTS.md), [docs/DECISOES.md](docs/DECISOES.md) e
[docs/ROADMAP.md](docs/ROADMAP.md).

## Testes
```powershell
.venv\Scripts\python -m pytest
```
O teste de fumaça roda o jogo sem janela e salva screenshots em `screens/`.
