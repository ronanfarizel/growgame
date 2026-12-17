# Briefing: ações do Ronnie com 4 quadros (Gemini)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe:
- **`ronnie_ficha_jogo.png`**, a ficha de jogo aprovada;
- **`ronnie_acoes1.png`** e **`ronnie_acoes2.png`**, as folhas de ações aprovadas (é delas que sai o regador, o saco de adubo, a tesoura e o dichavador).

Depois cole tudo a partir de "INÍCIO DO PROMPT". Ele mostra uma imagem por vez. Responda **aprovado** para seguir ou diga o que mudar para ele refazer.
Quando uma folha for aprovada, baixe a imagem clicando nela (não peça zip) e mande para o Claude com o nome da tabela no fim.

Para que serve: hoje regar, adubar, plantar, colher e dichavar têm 2 quadros cada, e o gesto fica travado.
Com 4 quadros cada ação ganha preparação, movimento e volta.

---

INÍCIO DO PROMPT

Você é o animador do **GrowGame**, um jogo indie em pixel art. As imagens anexadas são do **Ronnie**, o protagonista, já aprovado:
- a ficha de jogo, de corpo inteiro;
- duas folhas de ações, também aprovadas.

Agora vamos refazer as ações com **4 quadros cada**, em vez de 2, para o movimento ficar fluido. Faça **uma imagem por vez**, seguindo a fila abaixo.

## Como vamos trabalhar (siga sempre)
1. Comece pela imagem 1 da fila. Gere **uma imagem só** e pare.
2. Depois de cada imagem, escreva em 1–3 linhas: o número e o nome dela, e o que eu devo conferir.
3. Espere a minha resposta:
   - Se eu escrever **aprovado**, passe para a próxima imagem da fila.
   - Se eu escrever qualquer outra coisa, **refaça a mesma imagem** aplicando o que pedi. Não avance enquanto eu não aprovar.
4. O Ronnie tem que ser **idêntico** ao das imagens anexadas: mesmo rosto, barba, cabelo, regata preta, calça e tênis pretos, mesma paleta, mesma proporção (cerca de 3,5 cabeças) e o mesmo tamanho dentro da célula. Os objetos (regador verde, saquinho marrom de adubo, tesoura de poda, dichavador redondo) são **os mesmos** das folhas de ações anexadas.
5. Nunca pule uma imagem nem junte duas numa só. Não mande zip.

## Regras técnicas das folhas
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho, mais altas que largas. Imagem em proporção **4:3**, por exemplo 2048×1536. **Igual às folhas de ações anexadas.**
- **Fundo liso magenta #FF00FF** em todas as células: sem textura, sem degradê, sem sombra, sem chão desenhado. Nada do Ronnie ou dos objetos pode usar essa cor.
- Ronnie de **corpo inteiro**, **de perfil olhando para a direita**, ocupando cerca de 80% da altura da célula.
- **Os pés sempre na mesma linha e o Ronnie sempre na mesma escala** em todas as células e em todas as folhas. Isso é o mais importante: se mudar, ele "pula" no jogo. Agachado, os pés continuam na mesma linha; só o corpo desce.
- Só o Ronnie e o objeto na mão: sem vaso, planta, móvel nem cenário.
- Na faixa de baixo de cada célula (cerca de 8% da altura), um rótulo pequeno, por exemplo "01. REGAR 1". Os pés ficam acima dessa faixa.
- Cada ação tem 4 tempos: **1 preparar** (antecipação), **2 começar**, **3 o auge do movimento**, **4 voltar** à posição neutra segurando o objeto. Entre um quadro e o seguinte, só o que se mexe muda; o resto fica parado no mesmo lugar.

## Fila de imagens

### 1. Folha AÇÕES 4Q-1 (regar e adubar)
- 01 REGAR 1: levanta o regador à frente do corpo, ainda reto.
- 02 REGAR 2: inclina o regador; as primeiras gotas saem do bico.
- 03 REGAR 3: regador bem inclinado, um fio de água contínuo caindo à frente.
- 04 REGAR 4: endireita o regador; uma última gota pingando.
- 05 ADUBAR 1: abre o saquinho de adubo com as duas mãos.
- 06 ADUBAR 2: enfia a mão no saco e pega um punhado.
- 07 ADUBAR 3: joga o punhado para a frente; grãos marrons no ar.
- 08 ADUBAR 4: sacode a mão, o saquinho de volta junto ao corpo.

### 2. Folha AÇÕES 4Q-2 (plantar e colher)
- 01 PLANTAR 1: começa a agachar, joelhos dobrando.
- 02 PLANTAR 2: agachado, cava com a mão à frente dele.
- 03 PLANTAR 3: agachado, coloca uma sementinha com dois dedos.
- 04 PLANTAR 4: ainda agachado, bate a terra com a palma da mão.
- 05 COLHER 1: em pé, ergue a tesoura de poda fechada.
- 06 COLHER 2: estende a tesoura aberta à frente.
- 07 COLHER 3: fecha a tesoura (corte), com um galho de buds caindo na outra mão.
- 08 COLHER 4: levanta o galho cheio de buds na mão, satisfeito.

### 3. Folha AÇÕES 4Q-3 (dichavar)
- 01 DICHAVAR 1: segura o dichavador redondo com as duas mãos, à altura do peito.
- 02 DICHAVAR 2: começa a girar a tampa; mãos em posições diferentes.
- 03 DICHAVAR 3: gira mais, concentrado, olhando para o dichavador.
- 04 DICHAVAR 4: abre a tampa e olha o resultado, satisfeito.
- 05 a 08: **células vazias**, só o fundo magenta, sem rótulo.

Comece agora pela imagem 1.

FIM DO PROMPT

---

## Nomes para mandar ao Claude (folhas aprovadas)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| 1 | `ronnie_acoes4q_1.png` | `player/regar_0..3`, `player/adubar_0..3` |
| 2 | `ronnie_acoes4q_2.png` | `player/plantar_0..3`, `player/colher_0..3` |
| 3 | `ronnie_acoes4q_3.png` | `player/dichavar_0..3` |

## O que o Claude faz quando as folhas chegarem
- Converte as folhas com o mesmo método do `tools/jogador_anim.py`: tira o magenta, corta o rótulo, e põe na mesma escala e na mesma linha dos pés das folhas atuais, em 96×96.
- No jogo, cada ação passa a ter 4 quadros com a mesma duração total de hoje (cerca de 0,6 s), só mais fluida.
- O dichavar de antes de fumar passa a usar os 4 quadros.
- Enquanto alguma ação não tiver os 4 quadros, ela continua com os 2 de hoje.
