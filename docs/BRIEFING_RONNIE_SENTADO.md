# Briefing: Ronnie sentado no PC, com a cadeira virada (Gemini)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe as 4 imagens da pasta
`6_ronnie_sentado` do pacote:
- **`sala_pc.png`**: o canto do quarto com a escrivaninha, o PC e a cadeira, como aparece no jogo;
- **`cadeira.png`**: a cadeira aprovada, sozinha e ampliada;
- **`ronnie_costas_e_lado.png`**: o Ronnie aprovado, de costas e de lado;
- **`montagem_atual.png`**: a montagem provisória que o jogo usa hoje (mostra a ideia, não o acabamento).

Cole tudo a partir de "INÍCIO DO PROMPT". Quando a folha for aprovada, baixe clicando na imagem e mande ao Claude
com o nome **`ronnie_sentado.png`** (de preferência num zip com a pasta `folhas_brutas/`, como os outros).

Para que serve: quando o jogador usa o PC, o Ronnie senta e vira para o monitor antes de a tela abrir.
Hoje a pose é montada no código, recortando a cadeira normal (que fica de costas para a mesa) e o sprite dele
de costas. A arte desenhada substitui essa montagem.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art isométrica. As imagens anexadas já estão aprovadas:
- **sala_pc**: o canto do quarto com a escrivaninha, o PC de tubo e a cadeira de escritório azul;
- **cadeira**: a mesma cadeira, sozinha;
- **ronnie_costas_e_lado**: o Ronnie, o protagonista (regata preta, calça e tênis pretos, cabelo curto castanho, barba);
- **montagem_atual**: uma montagem provisória da cena que quero. Use só como ideia de posição.

Preciso de **uma folha com 2 quadros**: o Ronnie **sentado na cadeira, de frente para o PC**, visto pela mesma câmera do jogo.

## A cena
- A **escrivaninha com o PC fica à esquerda e acima da cadeira** (veja sala_pc). Na sala_pc a cadeira está virada para o lado
  contrário; aqui ela **gira para a mesa**: o assento aponta para cima e para a esquerda, e o **encosto fica do lado
  de baixo e da direita, mais perto da câmera**.
- O Ronnie está **sentado, de costas para a câmera, virado em 3/4 para cima e para a esquerda**, olhando o monitor.
  Vemos a nuca, as costas acima do encosto, os ombros e os braços indo para a frente (para o teclado).
  As pernas ficam quase escondidas pelo assento; no máximo aparece um pedaço do joelho e do tênis do lado esquerdo.
- **Não desenhe a escrivaninha nem o PC**: só a cadeira com o Ronnie. A mesa já está no jogo.

## Os 2 quadros (grade 2 colunas × 1 linha)
1. **01. SENTADO**: sentado parado, mãos no teclado (fora da imagem), cabeça levemente inclinada para a tela.
2. **02. DIGITANDO**: igual ao 1, mas os ombros e cotovelos mudam um pouco, como quem está digitando. A cabeça mexe no máximo 1 pixel.

Entre os 2 quadros, **só os braços e os ombros mudam**. A cadeira e o resto do corpo ficam idênticos e no mesmo lugar.

## Regras técnicas
- **Mesma câmera isométrica 2:1** do jogo (veja sala_pc): nada de vista de frente, de cima ou de lado.
- **A cadeira tem que ser a mesma** (azul gasta, base de 5 rodinhas preta, braços pretos), só que girada. O Ronnie tem que ser
  **idêntico** ao aprovado: mesmo rosto, cabelo, regata preta, mesma paleta e a **mesma escala da sala_pc**
  (a cadeira e o Ronnie na proporção que aparecem lá).
- **A base da cadeira (as rodinhas) na mesma linha e no mesmo lugar** nos 2 quadros. Isso é o mais importante: se mudar, a cadeira "pula" no jogo.
- O conjunto ocupa cerca de 80% da altura de cada célula, centralizado.
- **Fundo liso magenta #FF00FF** em cada célula: sem textura, sem degradê, sem sombra no chão. Nada da cadeira ou do Ronnie pode usar essa cor.
- Na faixa de baixo de cada célula (cerca de 8% da altura), um rótulo pequeno: "01. SENTADO" e "02. DIGITANDO". As rodinhas ficam acima dessa faixa.
- Contorno escuro e sombreado iguais ao da cadeira e do Ronnie anexados.
- Proporção da imagem **16:9**, por exemplo 2048×1152.

Gere a folha e pare. Escreva em 1–2 linhas o que eu devo conferir. Se eu pedir mudança, refaça a mesma folha aplicando o pedido.
Se eu escrever **aprovado**, terminamos.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Recorta as 2 células (tirando o magenta e o rótulo), alinha pela base das rodinhas e reduz para a escala da cadeira do jogo
  (a cadeira com 128 px de largura no mundo) → `assets/png/world/quarto_cadeira_sentado_0.png` e `_1.png`, com 128×144.
- O jogo já procura esses arquivos (`procedural.chair_seated`): com eles, usa a arte desenhada e alterna os 2 quadros
  enquanto ele está sentado; sem eles, continua com a montagem.
- Conferir com `tools/checar_arte.py` e uma captura do canto do PC.
