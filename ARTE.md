# Guia de arte do GrowGame

O jogo aceita arte sua para **personagem** e **plantas**. Piso, paredes e móveis são
desenhados por código (`game/procedural.py`).

Se um PNG seu não existir, o jogo usa a **arte base gerada por código** (`game/sprites_gen.py`).
Dá para trocar um desenho por vez.

## Estilo
Pixel art "16/32 bits" rica: tela interna 640×360 (ampliada ×2), tile de piso 64×32, sprites 32×48.
- Paleta grande, mas **rampas** de 4–6 tons por material (escuro → claro).
- Sombreado com **dithering** (xadrez/pontilhado) entre dois tons vizinhos.
- **Contorno colorido:** tom escuro da própria cor, não preto puro.
- **Luz de cima** (a lâmpada): borda de cima de cada forma um pouco mais clara.

## Tamanhos e nomes
| O quê | Tamanho | Arquivo |
|---|---|---|
| Planta (cada fase) | 32×48 | `assets/png/plants/<genetica>_<fase>.png` ou `assets/png/plants/default_<fase>.png` |
| Personagem (cada direção/quadro) | 32×48 | `assets/png/player/<dir>_<quadro>.png` |
| Personagem (folha única, alternativa) | 128×192 (ou 128×96) | `assets/png/player.png` (colunas s, n, l, o; linhas = quadros 0–3, ou só 0–1) |

- **Genéticas:** `rapida`, `lenta`. **Fases:** `semente`, `muda`, `vegetativo`, `floracao`, `pronta`, `morta`.
  A pré-floração usa o desenho do vegetativo; "passou do ponto" usa o da pronta.
- **Direções:** `s` (de frente, virado para a câmera), `n` (de costas), `l` (perfil olhando para a
  direita), `o` (perfil olhando para a esquerda). Se faltar `o`, o jogo espelha o `l`.
- **Quadros de andar:** `0` parado, `1` passo A, `2` meio, `3` passo B. Se você desenhar só `0` e `1`,
  o jogo repete (2 = 0, 3 = 1).
- **Planta:** desenhe só a planta, sem vaso. O caule sai da terra na **penúltima linha** (y = 46),
  perto do meio (x = 15–16). A última linha é para o contorno.
- **Personagem:** os pés nas últimas linhas, centralizado.
- Tamanho diferente funciona (o jogo avisa no console e encaixa embaixo/centralizado).

**Sua arte é estática.** A arte base balança e muda com sede (folhas caídas) e fome (folhas amarelas).
Se quiser essas variações com a sua arte, é só pedir: dá para aceitar `<nome>_sede.png`, `<nome>_fome.png` e quadros de balanço.

## Ferramentas
- **Aseprite** (pago, ~US$ 20, ou grátis compilando o código): o padrão do pixel art.
- **LibreSprite** ou **Pixelorama**: gratuitos.
- Configure: sem suavização, grade de 1 px, exportar PNG com transparência.

## Fluxo
1. Exporte a arte base para usar de modelo:
   `.venv\Scripts\python tools\exportar_base.py --zoom 8`
   Sai em `assets/png_base/` (ex.: `plants/rapida_floracao.png`, `player/s_0.png`, `player.png`).
   As cópias `_x8.png` são só para ver ampliado.
2. Abra no editor, redesenhe e salve no mesmo caminho dentro de `assets/png/`
   (ex.: `assets/png/plants/rapida_floracao.png`).
3. Rode o jogo: o desenho novo já aparece.

## Dicas
- Na isometria, as linhas "deitadas" andam **2 pixels para o lado, 1 para cima**.
- Folha de cannabis: 5–7 folíolos finos em leque, o do meio maior.
- Bud: verde-claro (ou roxo na Lenta) com pontinhos brancos (tricomas) e alguns laranja (pistilos)
  quando está pronta para colher.

## Sprite em texto (opcional)
Também dá para desenhar direto em `assets/txt/plant_<fase>.txt` ou `player_<dir>_<quadro>.txt`:
cada caractere é um pixel, `.` é transparente e as letras são as cores de `palette.txt`.
Linhas que começam com `#` são comentário. No sprite de planta, a letra `b` (bud) é trocada
pela cor da genética.
