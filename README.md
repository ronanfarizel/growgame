# GrowGame

Protótipo de jogo de cultivo indoor em pixel art isométrica (mundo 1280×720 com sprites 64×96, HUD 640×360 ampliado ×2), 100% Python (pygame-ce).

## Rodar
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Como jogar
Você começa num quarto pequeno com $ 120, um vaso, a luz da janela e um **prensado**. Nada de lâmpada ou tenda.
- **WASD / setas:** andar. **1–7 ou roda do mouse:** ferramenta (mão, regador, adubo, prensado, sementes).
- **Prensado (4) + E:** o personagem dichava um pedaço e fuma; saem 1–2 sementes do prensado. São 3 pedaços.
- **E ou clique:** usar a ferramenta no que está destacado (vaso, PC ou timer).
- **Q perto de uma planta:** inspeção de perto. A lupa mostra a folha (sede, fome, adubo demais, encharcada) e o bud
  (os tricomas dizem a hora de colher: leitosos = ponto certo). A/D troca folha/bud, Q volta.
- **PC de tubo (escrivaninha):** **Feira** (mercado negro: preço muda todo dia e depende das estrelas) e
  **Loja** (sementes, adubo, vaso, lâmpada).
- **Luz:** sem lâmpada a planta vive da janela (12/12 natural, fraca: rende pouco). A **HPS barata** ($ 90) já vem
  com o poste do timer; o **LED** ($ 350) rende mais e dá mais estrelas.
- **Poste do timer:** alterna a lâmpada entre 18/6 (vegetativo) e 12/12 (floração).
- **F5/F9:** salvar/carregar. **F2:** acelerar o tempo (x1, x10, x60). **H:** ajuda.

Ciclo: dichavar o prensado → plantar → regar e adubar → florar no 12/12 → colher com a mão → vender no PC → investir.
Falta ou excesso de água/adubo tira saúde. Mais saúde e mais luz rendem mais gramas e mais estrelas.

## Estrutura
- `game/plant.py`: simulação da planta (sem pygame, testável).
- `game/world.py`, `economy.py`, `clock.py`: estado, mercado, loja e tempo.
- `game/scenes.py`, `ui.py`: o quarto e a interface. `game/pc.py`: a tela do PC de tubo.
- `game/inspecao.py`: tela de inspeção; `diagnose.py`: o que a planta tem e o que fazer; `inspect_art.py`: arte dela.
- `game/artspec.py`: nomes e tamanhos de toda a arte; `tools/checar_arte.py`: confere uma entrega.
- `game/procedural.py`: cenário gerado por código. `game/sprites_gen.py`: plantas e personagem gerados por código.
- `game/assets.py`: escolhe entre a sua arte (PNG) e a gerada.
- `assets/png/`: arte própria (veja [ARTE.md](ARTE.md)). `tools/exportar_base.py`: exporta a arte base para redesenhar.

## Testes
```powershell
.venv\Scripts\python -m pytest
```
O teste de fumaça roda o jogo sem janela e salva screenshots em `screens/`.
