# Briefing de piso e paredes para o Gemini (gerador de imagem)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe 3 imagens:
1. `ronnie_ficha_jogo.png`: referência de estilo;
2. `ambiente_prancha.png`: a prancha de estilo e escala que você aprovou no briefing do ambiente;
3. `C:\growgame-codigo\screens\a_0_quarto.png`: o quarto de hoje, com os móveis novos e o piso e as paredes antigos.

Depois cole o trecho entre "INÍCIO DO PROMPT" e "FIM DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe cada folha aprovada clicando nela (não peça zip) e mande ao Claude com o nome da tabela no fim.

**Por que texturas retas:** o piso e as paredes do jogo precisam encaixar no losango isométrico com precisão de pixel, e gerador de imagem erra essa geometria.
Por isso o Gemini desenha só **texturas retas, vistas de frente**, e o Claude entorta e recorta cada uma no formato certo por código.

---

INÍCIO DO PROMPT

Você é o artista de cenário do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, que cultiva maconha escondido no quartinho do apartamento.
O Ronnie (imagem 1) e os móveis (imagem 2) já estão prontos e aprovados.
Falta refazer o **piso e as paredes do quarto** no mesmo estilo. Hoje eles ainda são da arte antiga, como mostra a imagem 3.

## Como vamos trabalhar (siga sempre)
1. Comece pela imagem 1 da fila. Gere **uma imagem só** e pare.
2. Depois de cada imagem, escreva em 1–3 linhas: o número e o nome dela, e o que eu devo conferir.
3. Espere a minha resposta:
   - Se eu escrever **aprovado**, passe para a próxima imagem da fila.
   - Se eu escrever qualquer outra coisa, leia com atenção, **refaça a mesma imagem** aplicando o que pedi e mostre de novo. Não avance enquanto eu não aprovar.
4. Tudo o que já foi aprovado vira regra.
5. Nunca pule uma imagem nem junte duas numa só. Se tiver dúvida, pergunte antes de gerar.
6. Não mande zip: eu baixo cada imagem direto daqui.

## O mais importante: textura RETA, sem perspectiva
- Desenhe **texturas planas, vistas exatamente de frente** (o piso visto **de cima**, reto; a parede vista **de frente**, reta).
- **Nada de isométrico, nada de perspectiva, nada de ângulo.** As bordas de cada textura são linhas retas, horizontais e verticais.
- Sem sombra de móveis, sem objetos, sem personagem: só a superfície.
- Eu mesmo entorto as texturas para o ângulo do jogo depois.

## Estilo
- **O mesmo estilo do Ronnie e dos móveis aprovados**: pixel art com contorno escuro onde fizer sentido, sombreado em vários tons, mesma paleta e saturação, e o mesmo tamanho de pixel.
- Clima: quartinho barato de apartamento antigo, gasto, meio sujo, mas acolhedor. Nada de luxo.
- **Piso:** taco de madeira (parquet) em tom de mel, gasto, com riscos e algumas tábuas mais escuras. Mesma madeira do chão da imagem 3, só que no estilo novo.
- **Parede:** pintura verde-acinzentada desbotada, como a da imagem 3, com o **rodapé de madeira** embaixo e as manchas de umidade/mofo escuras que já existem hoje.

## Regras técnicas das FOLHAS
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho. Entre as células, uma **linha fina escura** separando.
- **Fundo magenta #FF00FF** só nas sobras em volta da textura. Nenhuma parte da textura usa essa cor.
- Na **faixa de baixo de cada célula** (cerca de 8% da altura), um rótulo pequeno com número e nome, por exemplo "01. TACO A". A textura fica acima dessa faixa.
- Cada textura ocupa **quase toda a célula**: uma pequena margem magenta em volta e mais nada.

## Fila de imagens

### 1. Folha PISO
Imagem **2:1** (por exemplo 2048×1024). Em cada célula, um **QUADRADO** de piso visto de cima.
**As 8 texturas emendam umas nas outras** em qualquer combinação: a borda de cima de uma continua na de baixo da outra, e a da esquerda continua na da direita (textura "seamless").
Todas com o **mesmo padrão de taco e a mesma escala**: cerca de 6 tacos de comprimento por quadrado.
- 01 TACO A: o taco normal.
- 02 TACO B: o mesmo taco, com outra variação de tom nas tábuas.
- 03 TACO C: o mesmo, com riscos e marcas de uso.
- 04 TACO D: o mesmo, com uma tábua mais escura e gasta.
- 05 TACO MANCHA: o mesmo, com uma mancha antiga de água.
- 06 TACO QUEIMADO: o mesmo, com uma marquinha de queimado de cigarro.
- 07 TACO SOLTO: o mesmo, com um taco levantado/faltando.
- 08 TACO CLARO: o mesmo, mais claro, onde bate o sol da janela.

### 2. Folha PAREDE
Imagem **4:3** (por exemplo 2048×1536). Em cada célula, um **RETÂNGULO EM PÉ, proporção 2 de largura por 5 de altura**, de parede vista de frente, com o **rodapé de madeira** na base, ocupando a largura toda.
**Os pedaços emendam lado a lado**: a borda direita de um continua na esquerda do outro, com a pintura e o rodapé na mesma altura em todos.
- 01 PAREDE LISA: a pintura desbotada, sem mancha.
- 02 PAREDE MANCHA A: com uma mancha de umidade no alto.
- 03 PAREDE MANCHA B: com uma mancha no meio.
- 04 PAREDE MANCHA C: com mofo subindo perto do rodapé.
- 05 PAREDE JANELA: a mesma parede com uma janela pequena de madeira no meio, vista de frente, com céu azul de dia e uma cortina vinho meio aberta.
- 06 PAREDE PÔSTER: a mesma parede com um pôster roxo-escuro de uma folha de cannabis, preso com fita.
- 07 PAREDE RACHADURA: com uma rachadura fina descendo do teto.
- 08 PAREDE TOMADA: com uma tomada velha perto do rodapé e um fio saindo dela.

### 3. Folha TETO E CANTO (opcional, só se as duas primeiras ficarem boas)
Mesmo formato da folha PAREDE:
- 01 TOPO DA PAREDE: a faixa de cima da parede (o acabamento perto do teto), reta, emendável na horizontal.
- 02 CANTO: a quina entre as duas paredes, vista de frente, com a sombra do canto.
- 03 a 08: mais 6 variações de manchas na parede lisa, todas diferentes entre si.

Comece agora pela imagem 1.

FIM DO PROMPT

---

## Nomes para mandar ao Claude (folhas aprovadas)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| 1 | `piso.png` | `world/quarto_piso_0..3` (+ variações extras espalhadas pelo chão) |
| 2 | `parede.png` | `world/quarto_parede_esq/dir`, `_1..3`, `dir_janela`, `esq_poster` (+ rachadura e tomada) |
| 3 | `parede_extra.png` (se fizer) | acabamento do topo, canto e mais variações |

## O que o Claude faz quando as folhas chegarem
- **Piso:** reduz o quadrado para o tamanho do jogo, gira 45° e achata pela metade. Vira o losango de 128×64, com encaixe exato; as 8 variações se espalham pelo chão.
- **Paredes:** entorta cada retângulo na inclinação de cada lado (64×208).
  - O sombreado diferencia os lados: a parede da esquerda fica mais clara e a da direita mais escura, como luz vindo da janela.
  - A mesma textura serve aos dois lados.
- Confere a emenda entre pedaços vizinhos e ajusta onde precisar.
- O tapete, a roupa, a pizza e as latas continuam por cima do piso novo.
