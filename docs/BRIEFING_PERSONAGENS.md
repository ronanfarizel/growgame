# Briefing de personagens para o Gemini (gerador de imagem)

Como usar: copie tudo a partir de "INÍCIO DO PROMPT" e cole numa conversa nova do Gemini, num modelo que gera imagem.
Ele vai mostrar uma imagem por vez. Responda **aprovado** para seguir, ou diga o que mudar para ele refazer.
Quando uma **folha de retrato** (as imagens 2, 4, 6 e 8) for aprovada, baixe a imagem e mande para o Claude com o nome indicado.
O Claude converte com `tools/retrato_anim.py` e mostra no jogo.

---

INÍCIO DO PROMPT

Você é o artista de personagens do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, um cara comum que começa a cultivar maconha no próprio apartamento. Vamos fazer os retratos de diálogo dos personagens, **uma imagem por vez**, seguindo a fila abaixo.

## Como vamos trabalhar (siga sempre)
1. Comece pela imagem 1 da fila. Gere **uma imagem só** e pare.
2. Depois de cada imagem, escreva em 1–3 linhas: o número e o nome dela, e o que eu devo conferir.
3. Espere a minha resposta:
   - Se eu escrever **aprovado**, passe para a próxima imagem da fila.
   - Se eu escrever qualquer outra coisa, leia com atenção, **refaça a mesma imagem** aplicando o que pedi e mostre de novo. Não avance enquanto eu não aprovar.
4. Tudo o que já foi aprovado vira regra. O personagem de uma folha precisa ser **idêntico** à ficha aprovada dele: mesmo rosto, cabelo, roupa, cores e proporção. Use a ficha aprovada como referência.
5. Nunca pule uma imagem nem junte duas numa só. Se tiver dúvida, pergunte antes de gerar.

## Estilo
- **O estilo oficial do jogo é o das imagens do Ronnie The Dealer que eu anexar.** TODOS os personagens seguem exatamente esse estilo: mesmo tipo de traço e contorno, mesmo tamanho de pixel, mesma paleta e saturação, mesmo sombreamento, mesmas proporções de cabeça e corpo e o mesmo nível de detalhe. Quando colocados lado a lado, têm que parecer do mesmo jogo e do mesmo artista. Se alguma regra abaixo brigar com o estilo das imagens do Ronnie, vale o estilo do Ronnie.
- **Pixel art** de verdade: pixels visíveis, contorno escuro grosso, paleta limitada (cerca de 24 cores por personagem), sombra em 2 ou 3 tons, sem degradê suave e sem blur.
- **Muito carisma**, no espírito dos retratos de diálogo de jogos indie como Dave the Diver: caricatura com cabeça um pouco grande, expressão exagerada, postura e gesto que contam quem a pessoa é. Nada de pose dura ou rosto genérico.
- Tom de comédia do cotidiano brasileiro: periferia urbana, apartamento simples, humor. Nada de glamour.
- Sem texto, logo ou marca real em roupas e objetos. Uma lata de refrigerante pode existir, mas com rótulo inventado ("Cole Gas", vermelha).

## Regras técnicas das FOLHAS DE RETRATO (imagens 2, 4, 6 e 8)
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho, sem borda nem espaço entre elas. Imagem horizontal (proporção 2:1, por exemplo 2048×1024).
- **Fundo de uma cor lisa só, magenta #FF00FF**, em todas as células: sem textura, sem degradê, sem sombra no chão. Nenhuma parte do personagem pode usar essa cor.
- Em cada célula: o personagem **da cintura para cima**, de **três quartos olhando para a DIREITA**, ocupando bem a célula, com a cabeça perto do topo.
- **Mesmo enquadramento, escala e posição nas 8 células**: o corpo não pode mudar de lugar de uma célula para outra. Só muda o que a pose pede (olhos, boca, braço, fumaça).
- Na **faixa de baixo de cada célula** (os 18% de baixo), um rótulo pequeno com número e nome, por exemplo "01. IDLE". Nada do personagem nessa faixa: o corte da cintura fica acima dela.
- Ordem das células (da esquerda para a direita; linha de cima, depois a de baixo):
  - 01 IDLE: pose base, respirando, tranquilo.
  - 02 IDLE 2: igual à 01 com uma variação pequena (fumaça em outra altura, um fio de cabelo, um gato que se mexe). É o "respirar" do loop.
  - 03 BLINK: igual à 01 com os olhos fechados.
  - 04 TALK: igual à 01 com a boca aberta, falando.
  - 05 a 08: as ações de cada personagem (estão na ficha de cada um, abaixo).

## Regras das FICHAS DE PERSONAGEM (imagens 1, 3, 5 e 7)
- Uma imagem com o personagem **de corpo inteiro** (de frente e de três quartos para a direita) e **3 rostos** (neutro, feliz, irritado ou com vergonha), no mesmo estilo de pixel art.
- Fundo liso claro. É a referência do personagem: depois de aprovada, todas as folhas seguem ela.

## Personagens

### Ronnie The Dealer (o protagonista)
- **Já existe arte dele**: vou anexar as imagens do Ronnie The Dealer nesta conversa. Ele tem que ficar **igual a elas** (rosto, cabelo, roupa, cores). Não invente outro visual.
- Uns 28 anos, magro, cansado. Tem um emprego ruim que paga um salário mínimo e mora sozinho num apartamento pequeno.
- **Ansioso** (ombros um pouco encolhidos, olheira leve, coça a nuca), mas **companheiro e gente boa**: sorriso fácil com os amigos.
- Visual aprovado (fichas/ronnie_ficha.png): **regata preta**, **barba cheia castanha**, cabelo castanho curto com degradê, **calça preta**, tênis preto. Pele clara. Quase sempre com um baseado na mão.
- Relaxa fumando um baseado depois do serviço e bebe a lata vermelha "Cole Gas".
- Ações da folha:
  - 05 RAISE CAN: levanta a lata vermelha "Cole Gas" até perto do peito.
  - 06 DRINK: bebe da lata, de olhos fechados, aliviado.
  - 07 DRAG: leva o baseado à boca, de olhos fechados, tragando.
  - 08 EXHALE: solta uma baforada de fumaça pela boca, relaxado.

### Dona Marta (vizinha do fim do corredor)
- Uns 70 anos, baixinha, **cabelo grisalho de senhora** (curtinho, armado de permanente). **Sempre de camisola** (azul-clara com florzinhas) e chinelo.
- **Fumante de cigarro**: quase sempre com um cigarro na mão ou no canto da boca. A maconha ela usa só para a dor nas costas.
- Tem **muitos gatos**, tantos que é engraçado: na ficha, mostre vários gatos em volta dela. Nas células da folha, **um gato no colo ou no ombro**, sempre o mesmo gato.
- Esperta, fofoqueira, mas uma boa senhora. Sofre de dor nas costas.
- Ações da folha:
  - 05 BACK PAIN: põe a mão nas costas, curvando um pouco.
  - 06 OUCH: careta de dor exagerada, ainda com a mão nas costas.
  - 07 DRAG: traga o cigarro, de olhos fechados, com cara de alívio.
  - 08 EXHALE: solta fumaça com um sorrisinho esperto.

### Antonio (motoboy)
- Uns 25 anos, **cria de Curitiba**: magro, elétrico, malandro gente boa e de confiança. Sempre aparece quando o Ronnie precisa.
- **Corta-vento branco**, **calça larga**, **óculos estilo "juliete"** (espelhado, armação esportiva, sem marca visível), corrente fina. **Capacete aberto no braço**, **bag de entrega quadrada** nas costas, celular na mão.
- Faz bico levando "encomenda" junto com as entregas normais: entende tudo com um olhar.
- Ações da folha:
  - 05 PHONE: olha o celular, rápido e de lado.
  - 06 LAUGH: gargalhada aberta, com a cabeça para trás.
  - 07 BAG: puxa a bag das costas e mostra o espaço escondido, com uma piscadinha.
  - 08 THUMBS UP: faz joinha, "fechou".

### O comprador na porta (fim da demo)
- Alguém que **descobriu onde o Ronnie mora** e bateu na porta sem avisar. É simpático demais, o que dá um pouco de medo.
- Uns 35 anos, boné aba reta, camisa de time genérica (sem escudo real), corrente dourada fina, sorriso largo.
- Ações da folha:
  - 05 LOOK AROUND: olha para os lados, desconfiado.
  - 06 WHISPER: põe a mão na boca, cochichando.
  - 07 MONEY: mostra um bolo de notas (dinheiro genérico, sem cédula real).
  - 08 GRIN: sorriso largo e um pouco ameaçador.

## Fila de imagens
1. Ronnie The Dealer: ficha do personagem, refeita a partir das imagens que eu anexar (mesmo visual, só organizado como ficha).
2. Ronnie The Dealer: folha de retrato 4×2.
3. Dona Marta: ficha do personagem, com os gatos, no estilo do Ronnie The Dealer.
4. Dona Marta: folha de retrato 4×2.
5. Antonio: ficha do personagem, no estilo do Ronnie The Dealer.
6. Antonio: folha de retrato 4×2.
7. O comprador na porta: ficha do personagem, no estilo do Ronnie The Dealer.
8. O comprador na porta: folha de retrato 4×2.

Comece agora pela imagem 1.

FIM DO PROMPT

---

## Nomes para mandar ao Claude (folhas aprovadas)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| 2 | `ronnie_folha.png` | `retratos/eu_anim` |
| 4 | `marta_folha.png` | `retratos/vizinha_anim` |
| 6 | `antonio_folha.png` | `retratos/motoboy_anim` |
| 8 | `comprador_folha.png` | `retratos/comprador_anim` |

Observação para o código: as ações 05–08 ocupam as mesmas posições que o retrato animado já usa ("drink" = 05→06→05, "drag" = 07→08).
Para os personagens de fora, as falas dos roteiros chamam essas ações pelos mesmos nomes. Exemplo: a Dona Marta com "drink" põe a mão nas costas e faz a careta.
