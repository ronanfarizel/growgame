# Briefing: Ronnie sentado no PC, com a cadeira virada (Gemini), versão 2

Como usar: abra uma **conversa nova** no Gemini (modelo que gera imagem) e anexe as 5 imagens da pasta
`6_ronnie_sentado` do pacote:
- **`sala_pc.png`**: o canto do quarto com a escrivaninha, o PC e a cadeira, como aparece no jogo (é a câmera certa);
- **`cadeira.png`**: a cadeira aprovada, sozinha e ampliada;
- **`ronnie_costas_e_lado.png`**: o Ronnie aprovado, de costas e de lado;
- **`montagem_atual.png`**: a montagem provisória do jogo (a posição certa: de costas, de frente para o PC);
- **`tentativa_1.png`**: a primeira folha que o Gemini fez. O Ronnie e a cadeira estão bons; **a pose e a câmera não**.

Cole tudo a partir de "INÍCIO DO PROMPT". Quando a folha for aprovada, baixe clicando na imagem e mande ao Claude
com o nome **`ronnie_sentado.png`** (de preferência num zip com a pasta `folhas_brutas/`, como os outros).

Para que serve: quando o jogador usa o PC, o Ronnie senta e vira para o monitor antes de a tela abrir.
Hoje a pose é montada no código. A tentativa 1 veio com os pés no ar, as pernas esticadas para a frente e a
câmera de lado. No quarto ele pareceria flutuando e virado para a parede, não para o PC.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art isométrica. As imagens anexadas:
- **sala_pc**: o canto do quarto no jogo, com a escrivaninha, o PC de tubo e a cadeira de escritório azul. **Esta é a câmera do jogo**: de cima, na diagonal (isométrica 2:1).
- **cadeira**: a mesma cadeira, sozinha.
- **ronnie_costas_e_lado**: o Ronnie, o protagonista (regata preta, calça e tênis pretos, cabelo curto castanho com as laterais raspadas, barba cheia).
- **montagem_atual**: uma montagem provisória. **A posição dele está certa** (de costas para nós, de frente para o PC); só o acabamento é ruim.
- **tentativa_1**: a sua primeira versão. **Mantenha** o Ronnie, a regata, o cabelo, a barba e a cadeira azul exatamente assim. **Mude** a pose e a câmera, como abaixo.

Preciso de **uma folha com 2 quadros**: o Ronnie **sentado na cadeira, digitando no PC**, visto pela câmera do jogo.

## O que estava errado na tentativa 1 (não repita)
1. **Pés no ar e pernas esticadas para a frente.** Parece que ele flutua.
2. **Câmera de lado (perfil).** Os móveis do jogo são vistos de cima e na diagonal; de lado, ele não encaixa no quarto.

## A pose certa
- A escrivaninha fica **à esquerda e acima** da cadeira (veja sala_pc). Ele está virado para ela: **de costas para nós, em 3/4**, olhando para **cima e para a esquerda**.
- Vemos: a **nuca** e um pouco da orelha e da barba do lado direito, as **costas** acima do encosto, os dois **ombros** e os **braços indo para a frente** (cima-esquerda), com os antebraços quase na horizontal, como quem apoia as mãos num teclado. As mãos podem sumir para fora do desenho ou ficar meio escondidas pelo corpo.
- **Sentado de verdade**: quadril no assento, **joelhos dobrados em ~90°**, as **canelas descendo retas** e os **dois tênis apoiados no chão**, na **mesma linha das rodinhas**, logo à frente delas (para cima e para a esquerda). Quase nada das pernas aparece: no máximo um joelho e a ponta de um tênis.
- A **cadeira gira junto**: o assento aponta para cima e para a esquerda e o **encosto fica do nosso lado** (embaixo e à direita), na frente das costas dele, cobrindo a parte de baixo das costas. Os braços da cadeira aparecem dos dois lados dele.
- **Não desenhe a escrivaninha, o PC nem o teclado**: só a cadeira com o Ronnie. A mesa já está no jogo.

## Os 2 quadros (grade 2 colunas × 1 linha)
1. **01. SENTADO**: parado, braços para a frente, cabeça levemente inclinada para a tela.
2. **02. DIGITANDO**: igual ao 1, mas os ombros e os cotovelos mudam um pouco, como quem digita. A cabeça mexe no máximo 1 pixel.

Entre os 2 quadros **só os braços e os ombros mudam**. A cadeira, as pernas e o resto do corpo ficam idênticos e no mesmo lugar.

## Regras técnicas
- **Câmera isométrica de cima, igual à sala_pc.** Nada de perfil, de frente ou de vista reta.
- **Escala da sala_pc**: a cadeira e o Ronnie na mesma proporção que aparecem lá (o encosto bate mais ou menos na altura do meio das costas dele).
- **As rodinhas e os tênis na mesma linha e no mesmo lugar** nos 2 quadros. É o mais importante: se mudar, a cadeira "pula" no jogo.
- O conjunto ocupa cerca de 80% da altura de cada célula, centralizado.
- **Fundo liso magenta #FF00FF** em cada célula: sem textura, sem degradê, sem sombra no chão. Nada da cadeira ou do Ronnie pode usar essa cor.
- Na faixa de baixo de cada célula (cerca de 8% da altura), um rótulo pequeno: "01. SENTADO" e "02. DIGITANDO". As rodinhas ficam acima dessa faixa.
- Mesmo pixel art, contorno e sombreado da tentativa 1 (que estavam bons).
- Proporção da imagem **16:9**, por exemplo 2048×1152.

Gere a folha e pare. Escreva em 1–2 linhas o que eu devo conferir. Se eu pedir mudança, refaça a mesma folha aplicando o pedido.
Se eu escrever **aprovado**, terminamos.

FIM DO PROMPT

---

## Para conferir antes de aprovar
- Ele está **de costas para nós**, olhando para cima e para a esquerda (como na montagem_atual)?
- Os **dois tênis estão no chão**, na altura das rodinhas? Nada de perna esticada.
- O **encosto** está do nosso lado, na frente das costas dele?
- A cadeira está **no mesmo lugar** nos 2 quadros?

Se só um detalhe estiver errado, não refaça o briefing: responda na mesma conversa, por exemplo
"Quase aprovado. Mantenha tudo igual e só ponha os dois tênis no chão, na linha das rodinhas."

## O que o Claude faz quando chegar
- Recorta as 2 células (tirando o magenta e o rótulo), alinha pela base das rodinhas e reduz para a escala da cadeira do jogo
  (a cadeira com 128 px de largura no mundo) → `assets/png/world/quarto_cadeira_sentado_0.png` e `_1.png`, com 128×144.
- O jogo já procura esses arquivos (`procedural.chair_seated`): com eles, usa a arte desenhada e alterna os 2 quadros
  enquanto ele está sentado; sem eles, continua com a montagem.
- Conferir com `tools/checar_arte.py` e uma captura do canto do PC.
