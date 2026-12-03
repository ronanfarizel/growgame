# Guia de arte do GrowGame

Por enquanto o jogo aceita arte sua para **personagem** e **plantas**. Piso, paredes e móveis
são desenhados por código (`game/procedural.py`).

Se um PNG seu não existir, o jogo usa o sprite em texto de `assets/txt/`. Ou seja, dá para
trocar um desenho por vez.

## Ferramentas
- **Aseprite** (pago, ~US$ 20, ou grátis compilando o código): o padrão do pixel art.
- **LibreSprite** ou **Pixelorama**: gratuitos e bons para começar.
- Configure o editor com: zoom alto, sem suavização, grade de 1 px, exportar PNG com transparência.

## Tamanhos e nomes
| O quê | Tamanho | Arquivo |
|---|---|---|
| Planta (cada fase) | 16×24 | `assets/png/plants/<genetica>_<fase>.png` ou `assets/png/plants/default_<fase>.png` |
| Personagem (cada direção/quadro) | 16×24 | `assets/png/player/<dir>_<quadro>.png` |
| Personagem (folha única, alternativa) | 64×48 | `assets/png/player.png` (colunas s, n, l, o; linhas quadro 0 e 1) |

- **Genéticas:** `rapida`, `lenta`. **Fases:** `semente`, `muda`, `vegetativo`, `floracao`, `pronta`, `morta`.
  A pré-floração usa o desenho do vegetativo; "passou do ponto" usa o da pronta.
- **Direções:** `s` (de frente, virado para a câmera), `n` (de costas), `l` (perfil olhando para a
  direita), `o` (perfil olhando para a esquerda). Se faltar `o`, o jogo espelha o `l`.
- **Quadros:** `0` parado/passo A, `1` passo B (andar alterna 0 e 1).
- **Planta:** desenhe só a planta, sem vaso. A **última linha** de pixels encosta na terra do vaso,
  com o caule perto do meio (colunas 7–8).
- **Personagem:** os pés na última linha, centralizado.
- Tamanho diferente funciona (o jogo avisa no console e encaixa embaixo/centralizado), mas 16×24 combina com o resto.

## Dicas de pixel art
- 3 tons por material: claro (luz vem de cima/esquerda), médio e escuro (sombra e contorno).
- Contorno escuro da própria cor (verde-escuro na folha), não preto puro.
- Na isometria, as linhas "deitadas" andam **2 pixels para o lado, 1 para cima**.
- Paleta de referência em `assets/txt/palette.txt`.

## Fluxo
1. Gere os PNG base a partir dos sprites em texto:
   `.venv\Scripts\python tools\txt2png.py --zoom 8`
   Eles saem em `assets/png_base/` (ex.: `plants/default_floracao.png`).
2. Abra no editor, redesenhe por cima e salve no mesmo caminho dentro de `assets/png/`
   (ex.: `assets/png/plants/default_floracao.png`).
3. Rode o jogo: o desenho novo já aparece.

## Sprite em texto (opcional)
Também dá para desenhar direto em `assets/txt/*.txt`: cada caractere é um pixel, `.` é
transparente e as letras são as cores de `palette.txt`. Linhas que começam com `#` são comentário.
No sprite de planta, a letra `b` (bud) é trocada pela cor da genética.
