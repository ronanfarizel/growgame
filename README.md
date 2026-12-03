# GrowGame

Protótipo de jogo de cultivo indoor em pixel art isométrica (mundo 1280×720 com sprites 64×96, HUD 640×360 ampliado ×2), 100% Python (pygame-ce).

## Rodar
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Como jogar
- **WASD / setas:** andar. **1–5 ou roda do mouse:** ferramenta (mão, regador, adubo, sementes).
- **E ou clique:** usar a ferramenta no que está destacado (vaso, mesa ou timer).
- **Mesa:** loja (sementes, adubo, vaso extra, LED) e venda da colheita.
- **Poste do timer:** alterna a luz entre 18/6 (vegetativo) e 12/12 (floração).
- **F5/F9:** salvar/carregar. **F2:** acelerar o tempo (x1, x10, x60). **H:** ajuda.

Ciclo: plantar → regar e adubar → trocar para 12/12 → colher com a mão → vender → investir.
Falta ou excesso de água/adubo tira saúde. Mais saúde e mais luz rendem mais gramas e mais estrelas.

## Estrutura
- `game/plant.py`: simulação da planta (sem pygame, testável).
- `game/world.py`, `economy.py`, `clock.py`: estado, loja e tempo.
- `game/scenes.py`, `ui.py`: telas e interface.
- `game/procedural.py`: cenário gerado por código. `game/sprites_gen.py`: plantas e personagem gerados por código.
- `game/assets.py`: escolhe entre a sua arte (PNG) e a gerada.
- `assets/png/`: arte própria (veja [ARTE.md](ARTE.md)). `tools/exportar_base.py`: exporta a arte base para redesenhar.

## Testes
```powershell
.venv\Scripts\python -m pytest
```
O teste de fumaça roda o jogo sem janela e salva screenshots em `screens/`.
