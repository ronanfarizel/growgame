# Guia de arte do GrowGame

## Resolução
- **Mundo:** 1280×720. Piso isométrico 128×64, parede 176 de altura, **sprites 64×96**.
- **HUD:** 640×360 ampliado ×2 (pixel grande). Fonte, molduras e ícones do HUD ficam nessa escala.
- **Cenário gerado por código** (piso, paredes, vaso, mesa, timer, lâmpada): desenhado em 1x e ampliado ×2.
  Ainda parece mais "gordinho" que as plantas; a ideia é trocar peça por peça por arte 2x (veja "Próximas artes").

## O que já aceita arte própria
| O quê | Tamanho | Arquivo |
|---|---|---|
| Planta (cada fase) | 64×96 | `assets/png/plants/<genetica>_<fase>.png` ou `assets/png/plants/default_<fase>.png` |
| Personagem (cada direção/quadro) | 64×96 | `assets/png/player/<dir>_<quadro>.png` |
| Personagem (folha única, alternativa) | 256×384 (4 quadros) ou 256×192 (2) | `assets/png/player.png` (colunas s, n, l, o) |

- **Genéticas:** `rapida`, `lenta`. **Fases:** `semente`, `muda`, `vegetativo`, `floracao`, `pronta`, `morta`.
  Pré-floração usa o desenho do vegetativo; "passou do ponto" usa o da pronta.
- **Direções:** `s` (de frente), `n` (de costas), `l` (perfil olhando para a direita), `o` (perfil para a esquerda).
  Se faltar `o`, o jogo espelha o `l`.
- **Planta:** só a planta, sem vaso. A base do caule encosta na **última linha com pixel** e fica no meio (x ≈ 32).
- **Personagem:** pés nas últimas linhas, centralizado.
- Tamanho diferente funciona (o jogo avisa no console e encaixa embaixo e centralizado).

## Movimento automático (animate.py)
A arte parada ganha movimento sozinha:
- **Planta:** balança (o topo mexe mais que a base). Com **sede**, os verdes ficam apagados e o topo cai 1–2 px.
  Com **fome**, as folhas da metade de baixo amarelam.
- **Personagem:** 4 quadros de andar a partir do quadro 0:
  `0` = desenho base, `1` = passo A gerado, `2` = seu quadro 1 (se existir), `3` = passo B gerado.
  Frente/costas: uma perna sobe 3 px. Perfil: pernas em tesoura. O tronco sobe 1 px no passo.
  Parado, ele **respira** (tronco desce 1 px de vez em quando).
- Para o passo sair certo, a **calça precisa ser azulada** (o jogo acha onde começam as pernas pela cor).
  Com outra cor, ele usa 62% da altura do desenho.
- Se você desenhar os **quatro quadros** (`_0` a `_3`), o jogo usa os seus e não gera nada.

## Estilo
- Rampas de 4–6 tons por material, sombreado com dithering, contorno colorido (tom escuro da própria cor).
- Luz vem de cima (a lâmpada): borda de cima mais clara.
- Isometria: linhas "deitadas" andam 2 px para o lado e 1 para cima.

## Fluxo
1. `.venv\Scripts\python tools\exportar_base.py --zoom 4` exporta a arte base em 64×96 para `assets/png_base/`.
2. Desenhe ou peça a arte, salve em `assets/png/` com o nome certo.
3. Rode o jogo.

A arte do zip (`growgame_all_sprites_bundle.zip`) está instalada em `assets/png/`.
O personagem casual alternativo está em `assets/alternativas/player_casual/`: para usar, copie a pasta
`player/` dele por cima de `assets/png/player/`.

## Próximas artes (o jogo ainda não lê; precisa ligar no código quando chegarem)
Veja `docs/BRIEFING_GEMINI.md`: piso, paredes, vaso, mesa, timer, lâmpadas e quadros de andar em 64×96.
