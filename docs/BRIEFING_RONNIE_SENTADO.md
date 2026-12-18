# Briefing: Ronnie sentado no PC (Gemini), versão 3: sprite do jogo, de costas

## Como usar
1. Abra uma **conversa nova** no Gemini (modelo que gera imagem). Não use a conversa das tentativas antigas:
   ele tende a repetir a pose de perfil.
2. Anexe, da pasta `referencias/` do pacote, **nesta ordem** (a primeira pesa mais):
   - **`montagem_atual.png`**: a posição certa, no quarto (é a montagem provisória do jogo);
   - **`ref_ronnie_sprites_jogo.png`**: o Ronnie do jogo de frente, **de costas**, de lado, fumando e dichavando;
   - **`ref_cadeira.png`**: a cadeira azul do jogo, sozinha;
   - **`sala_pc.png`**: o canto do quarto com a escrivaninha e a cadeira (a câmera do jogo).
3. Cole tudo a partir de "INÍCIO DO PROMPT".
4. Mande a folha aprovada ao Claude com o nome **`ronnie_sentado.png`**, num zip com a pasta `folhas_brutas/`.

## Para que serve e o que deu errado antes
Quando o jogador usa o PC, o Ronnie anda até a cadeira, senta de costas para a câmera, virado para o monitor, e
a tela do PC abre. Hoje isso é uma **montagem** feita no código (o sprite de costas colado na cadeira). Funciona,
mas é dura.

As 2 tentativas anteriores vieram **de perfil**, com cara de ilustração e fora da câmera do jogo; foram recusadas.
Esta versão pede um **sprite** no mesmo pixel e na mesma câmera dos sprites do Ronnie andando.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em **pixel art isométrica**. Preciso de **um sprite novo do
protagonista, o Ronnie, sentado na cadeira do computador, de costas para a câmera**. As imagens anexadas:
- **montagem_atual**: o quarto do jogo com uma montagem provisória dele sentado. **A posição está certa**: ele de
  costas para nós, na cadeira, de frente para a escrivaninha e o PC (que ficam para cima e para a esquerda).
  O acabamento é que está ruim (parece recortado e colado).
- **ref_ronnie_sprites_jogo**: o Ronnie do jogo. Repare no quadro **"costas"**: é assim que ele aparece de costas.
  **Mesmo estilo, mesmo tamanho de pixel, mesmas cores.**
- **ref_cadeira**: a cadeira de escritório azul do jogo, sozinha.
- **sala_pc**: o canto do quarto: escrivaninha, PC de tubo, cadeira, ventilador. **É a câmera do jogo**: vista
  de cima, na diagonal (isométrica 2:1).

## O que desenhar
Uma folha com **2 quadros**, lado a lado (grade 2 colunas × 1 linha):
1. **01. SENTADO**: o Ronnie sentado, parado, com os antebraços para a frente, como quem apoia as mãos no teclado
   (o teclado não aparece).
2. **02. DIGITANDO**: igual ao 1, mas os **ombros e cotovelos** mexem um pouco, como quem digita. A cabeça mexe no
   máximo 1 pixel.

Entre os 2 quadros **só os braços e os ombros mudam**. A cadeira, a cabeça, as pernas e o resto ficam **idênticos e
no mesmo lugar**.

## A pose, em detalhe
- **De costas para nós**, como o quadro "costas" do ref_ronnie_sprites_jogo, mas **virado uns 20° para a esquerda**
  (ele olha para o PC, que fica para cima e para a esquerda). Vemos a **nuca**, o degradê raspado do cabelo, um
  pedacinho da orelha e da barba do lado esquerdo, as **costas da regata preta** e os **dois ombros**.
- **Braços** indo para a frente e um pouco para a esquerda, cotovelos dobrados; as mãos somem na frente do corpo.
- **Sentado de verdade**: quadril no assento, **joelhos dobrados**, pés **no chão** na frente da cadeira (quase
  escondidos pelo assento; no máximo a ponta de um tênis aparece).
- **A cadeira** é a do ref_cadeira (azul, base preta de 5 rodinhas), **virada junto com ele**: o encosto fica
  **do nosso lado**, cobrindo a parte de baixo das costas (da cintura até o meio das costas). Os **braços da
  cadeira** aparecem dos dois lados do quadril.
- **Não desenhe** a escrivaninha, o PC nem o teclado: só a cadeira com o Ronnie (a mesa já está no jogo).

## Câmera e tamanho (o mais importante)
- **Câmera isométrica de cima**, igual à sala_pc e à montagem_atual. **Nada de perfil**, de vista reta ou de câmera
  na altura dos olhos.
- **Mesmo tamanho de pixel** do ref_ronnie_sprites_jogo e do ref_cadeira (nas duas imagens, cada pixel aparece como
  um quadrado de 4 × 4). A **cabeça** dele tem o mesmo número de pixels que no quadro "costas"; a **cadeira** tem a
  mesma largura que no ref_cadeira.
- Cada quadro, em pixels de verdade, tem **128 × 144** (a cadeira de 128 de largura embaixo e o Ronnie acima).
  Amplie **4 vezes sem suavizar** (vizinho mais próximo): cada quadro fica com **512 × 576** na imagem.
- **As rodinhas** ficam **no mesmo lugar** nos 2 quadros, na mesma altura. Se mudarem, a cadeira "pula" no jogo.

## Estilo
- **Igual ao ref_ronnie_sprites_jogo**: pixel art com pixel visível, **contorno escuro de 1 pixel**, sombra em 2 ou 3
  tons chapados, sem degradê, sem borda lisa, sem desfoque.
- Ronnie: **cabelo** castanho-escuro curto com laterais raspadas, **barba cheia** castanha, **pele** clara e
  rosada (#F8B890, sombra #E88868), **regata preta** (#202020), **calça preta**, **tênis pretos de sola branca**.
- Cadeira: azul (#406898, sombra #284870), base e rodinhas pretas, como no ref_cadeira.

## Entrega
- **Fundo magenta liso #FF00FF** em cada quadro: sem textura, sem degradê, **sem sombra no chão**. Nada do Ronnie
  ou da cadeira usa essa cor.
- Na **faixa de baixo** de cada quadro (~8% da altura), um rótulo pequeno: "01. SENTADO" e "02. DIGITANDO".
  As rodinhas ficam acima da faixa.
- Imagem final **16:9** (por exemplo 1280 × 720, com os 2 quadros centralizados lado a lado).

Gere a folha e pare. Diga em 1–2 linhas o que eu devo conferir. Se eu pedir mudança, refaça a mesma folha.
Se eu escrever **aprovado**, terminamos.

FIM DO PROMPT

---

## Para conferir antes de aprovar
1. Ele está **de costas para nós**, como no quadro "costas" do ref_ronnie_sprites_jogo (e **não de perfil**)?
2. O **pixel** tem o mesmo tamanho do ref_ronnie_sprites_jogo (zoom lado a lado)?
3. A **cadeira** é a azul do jogo, com o **encosto do nosso lado**?
4. As **rodinhas** estão no mesmo lugar nos 2 quadros?
5. Não tem mesa, PC, teclado, sombra no chão nem texto fora do rótulo?

## Se ele errar (colar na mesma conversa)
- "Veio de perfil. Quero de costas para a câmera, como o quadro 'costas' do ref_ronnie_sprites_jogo, só virado uns
  20° para a esquerda, na câmera de cima da sala_pc."
- "Está pintado. Refaça em pixel art com o mesmo tamanho de pixel do ref_ronnie_sprites_jogo, contorno escuro de 1
  pixel e sombra em tons chapados."
- "A cadeira mudou de lugar entre os quadros. Deixe as rodinhas exatamente no mesmo lugar nos 2."
- "Quase aprovado. Mantenha tudo igual e só <a mudança>."

## O que o Claude faz quando chegar
- `tools/ronnie_sentado.py` recorta os 2 quadros (tira o magenta e o rótulo), alinha pela base das rodinhas com a
  cadeira do jogo e grava `assets/png/world/quarto_cadeira_sentado_0.png` e `_1.png` em **128 × 144**.
- O jogo já procura esses arquivos (`procedural.chair_seated`): com eles, usa a arte desenhada e alterna os
  2 quadros enquanto o PC está aberto; sem eles, continua com a montagem.
- Confere com `tools/checar_arte.py` e uma captura do canto do PC, comparando com a montagem de hoje.
