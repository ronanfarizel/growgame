# Briefing de animação da jogabilidade para o Gemini (gerador de imagem)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem), anexe **`ronnie_ficha.png`** e uma **folha de retrato do Ronnie** (as aprovadas) e cole tudo a partir de "INÍCIO DO PROMPT".
Ele mostra uma imagem por vez. Responda **aprovado** para seguir ou diga o que mudar para ele refazer.
Quando uma **folha** for aprovada, baixe a imagem clicando nela (não peça zip) e mande para o Claude com o nome da tabela no fim.

Para que serve: hoje o Ronnie que anda pelo quarto é o boneco antigo, de moletom verde, e regar, adubar, plantar, colher e dichavar acontecem na hora, sem animação.
Com estas folhas, cada ação vira um gesto curto no jogo, e o Ronnie do quarto fica igual ao dos retratos.

---

INÍCIO DO PROMPT

Você é o animador do **GrowGame**, um jogo indie em pixel art. As imagens anexadas mostram o **Ronnie The Dealer**, o protagonista, já aprovado: regata preta, barba cheia castanha, cabelo curto com degradê, calça preta e tênis preto. Agora vamos fazer o **Ronnie de corpo inteiro que anda pelo quarto** no jogo, com as animações de jogabilidade, **uma imagem por vez**, seguindo a fila abaixo.

## Como vamos trabalhar (siga sempre)
1. Comece pela imagem 1 da fila. Gere **uma imagem só** e pare.
2. Depois de cada imagem, escreva em 1–3 linhas: o número e o nome dela, e o que eu devo conferir.
3. Espere a minha resposta:
   - Se eu escrever **aprovado**, passe para a próxima imagem da fila.
   - Se eu escrever qualquer outra coisa, leia com atenção, **refaça a mesma imagem** aplicando o que pedi e mostre de novo. Não avance enquanto eu não aprovar.
4. Tudo o que já foi aprovado vira regra. O Ronnie tem que ser **idêntico** em todas as imagens: mesmo rosto, barba, cabelo, roupa, cores e proporção da ficha de jogo aprovada (imagem 1).
5. Nunca pule uma imagem nem junte duas numa só. Se tiver dúvida, pergunte antes de gerar.
6. Não mande zip: eu baixo cada imagem direto daqui.

## Estilo
- O mesmo estilo das imagens anexadas do Ronnie: pixel art com contorno escuro, mesma paleta, mesmo sombreamento.
- Ele vai aparecer **pequeno na tela** (cerca de 64×96 pixels no jogo), então simplifique: formas claras, silhueta forte, pouco detalhe miúdo. Proporção de jogo: **cerca de 3,5 cabeças de altura** (cabeça um pouco grande, como num jogo de fazendinha em pixel art), mas reconhecível como o mesmo Ronnie.
- **Câmera um pouco de cima** (vista 3/4 de jogo isométrico), não totalmente de lado.

## Regras técnicas das FOLHAS (imagens 2 a 5)
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho, **mais altas que largas**. Imagem em proporção **4:3** (por exemplo 2048×1536).
- **Fundo de uma cor lisa só, magenta #FF00FF**, em todas as células: sem textura, sem degradê, **sem sombra no chão**, sem chão desenhado. Nenhuma parte do Ronnie ou dos objetos pode usar essa cor.
- Em cada célula, o Ronnie de **corpo inteiro**, dos pés à cabeça, centralizado, ocupando cerca de 80% da altura da célula.
- **Os pés sempre na mesma linha** em todas as células, e o Ronnie sempre na **mesma escala**. Isso é o mais importante: se a escala ou a linha dos pés mudar, ele "pula" no jogo.
- **Só o Ronnie e o objeto na mão.** Não desenhe vaso, planta, móvel, chão nem cenário: o jogo já tem isso.
- Na **faixa de baixo de cada célula** (cerca de 8% da altura), um rótulo pequeno com número e nome, por exemplo "01. ANDAR FRENTE 1". Os pés ficam acima dessa faixa.
- Ciclo de andar: 4 quadros que formam um loop (1 passo com a perna direita, cruzando, passo com a esquerda, cruzando), braços balançando ao contrário das pernas.

## Fila de imagens

### 1. Ficha de jogo do Ronnie
O Ronnie de corpo inteiro na proporção de jogo, em 4 vistas lado a lado: **de frente** (andando para baixo na tela), **de costas** (andando para cima), **de lado olhando para a direita** e **3/4 de frente para a direita**. Fundo liso claro. Depois de aprovada, todas as folhas seguem esta ficha.

### 2. Folha ANDAR 1 (frente e costas)
- 01–04 ANDAR FRENTE 1–4: andando em direção à câmera (para baixo na tela), ciclo de 4 quadros.
- 05–08 ANDAR COSTAS 1–4: andando para longe da câmera (para cima na tela), ciclo de 4 quadros.

### 3. Folha ANDAR 2 (lado e parado)
- 01–04 ANDAR LADO 1–4: andando para a **direita**, de perfil, ciclo de 4 quadros. (O lado esquerdo o jogo espelha sozinho.)
- 05 PARADO FRENTE: em pé, relaxado, de frente.
- 06 PARADO FRENTE 2: igual à 05, respirando (ombros e peito um pixel mais altos).
- 07 PARADO COSTAS: em pé, de costas.
- 08 PARADO LADO: em pé, de perfil para a direita.

### 4. Folha AÇÕES 1 (cuidar das plantas), todas de perfil para a direita
- 01 REGAR 1: segura um regador verde e começa a inclinar.
- 02 REGAR 2: regador inclinado, um fio de água caindo à frente dele.
- 03 ADUBAR 1: segura um saquinho marrom de adubo aberto.
- 04 ADUBAR 2: joga um punhado de adubo para a frente.
- 05 PLANTAR 1: agachado, cavando com a mão à frente dele.
- 06 PLANTAR 2: agachado, colocando uma sementinha com dois dedos.
- 07 COLHER 1: em pé, com uma tesoura de poda aberta, estendida à frente.
- 08 COLHER 2: levanta um galho cheio de buds na mão, satisfeito.

### 5. Folha AÇÕES 2 (vício e emoções), de frente ou 3/4 para a direita
- 01 FUMAR 1: acende o baseado com um isqueiro, chama pequena.
- 02 FUMAR 2: traga, olhos fechados.
- 03 FUMAR 3: solta uma nuvem de fumaça cinza.
- 04 FUMAR 4: relaxado, sorriso de canto, baseado na mão.
- 05 DICHAVAR 1: segura um dichavador redondo com as duas mãos.
- 06 DICHAVAR 2: gira o dichavador, concentrado.
- 07 COMEMORA: punho para cima, sorrisão (uma venda boa).
- 08 ANSIOSO: coça a nuca, olhando para o lado, preocupado (o bairro esquentou).

Comece agora pela imagem 1.

FIM DO PROMPT

---

## Nomes para mandar ao Claude (folhas aprovadas)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| 1 | `ronnie_ficha_jogo.png` | referência (não entra no jogo) |
| 2 | `ronnie_andar1.png` | `player/s_0..3`, `player/n_0..3` |
| 3 | `ronnie_andar2.png` | `player/l_0..3` (o `o_` é espelhado), parado |
| 4 | `ronnie_acoes1.png` | regar, adubar, plantar, colher |
| 5 | `ronnie_acoes2.png` | fumar (4 quadros), dichavar, comemora, ansioso |

## O que o Claude faz quando as folhas chegarem
- Um conversor para estas folhas (o mesmo método do `tools/retrato_anim.py`: tira o magenta, corta o rótulo, mesma escala e mesma linha dos pés) que gera os quadros de 64×96.
- No jogo:
  - usar uma ferramenta toca o gesto (cerca de 0,6 s), e só depois a planta muda;
  - fumar passa de 2 para 4 quadros, e o dichavar ganha animação;
  - entrega paga toca o COMEMORA; o calor subindo toca o ANSIOSO;
  - parado, o Ronnie respira (05↔06).
