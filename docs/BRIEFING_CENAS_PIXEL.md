# Briefing: as cenas da história em pixel art, com animação do personagem (Gemini), versão 3

## Como usar
1. Abra uma **conversa nova** no Gemini (modelo que gera imagem).
2. Anexe, da pasta `referencias/` do pacote:
   - **`ref_retrato_eu.png`**: o Ronnie aprovado, com a paleta dele (é a régua do estilo e do tamanho do pixel);
   - **`ref_ronnie_expressoes.png`**: as expressões do Ronnie (o rosto muda, o estilo não);
   - **`ref_retratos_todos.png`**: os 4 personagens lado a lado;
   - **`ref_quarto_jogo.png`**: o quarto do jogo (cenário das cenas 2, 3 e 4);
   - **`intro_composicao.png`**: as 4 cenas atuais (a **composição** das cenas 2 e 4 está aprovada; a 1 e a 3
     mudam; o **estilo** de todas está errado);
   - **`elevador_composicao.png`** e **`fim_demo_composicao.png`**: as cenas 5 e 6 atuais (composição aprovada,
     estilo errado).
3. Cole tudo a partir de "INÍCIO DO PROMPT".
4. Cada cena tem **vários quadros** (a animação do Ronnie). O Gemini faz **primeiro o quadro "a"** (a cena
   inteira); depois de aprovado, faz os outros quadros **na mesma conversa**, como cópias do "a" em que **só o
   personagem mexe**. Uma imagem por vez, sempre esperando o "aprovado".
5. Baixe cada aprovada clicando nela (resolução cheia) e mande ao Claude num zip com a pasta `folhas_brutas/`,
   com estes nomes (16 imagens):

| Cena | Quadros |
|---|---|
| 1. O trabalho | `intro_1a.png`, `intro_1b.png`, `intro_1c.png` |
| 2. As contas | `intro_2a.png`, `intro_2b.png`, `intro_2c.png` |
| 3. O prensado (janela, por dentro) | `intro_3a.png`, `intro_3b.png`, `intro_3c.png`, `intro_3d.png` |
| 4. A ideia | `intro_4a.png`, `intro_4b.png`, `intro_4c.png` |
| 5. Elevador (parado, sem gente) | `elevador.png` |
| 6. Fim da demo | `fim_demo_a.png`, `fim_demo_b.png` |

## Para que serve
As cenas 1 a 4 aparecem no jogo quando o Ronnie fuma o primeiro baseado e vai até a janela (`game/historia.py`),
cada uma com uma fala dele numa faixa embaixo:
1. "Sou estoquista no atacadão: caixa pra lá, palete pra cá o dia inteiro, por um salário mínimo."
2. "O salário mal fecha o mês. Aluguel, luz, internet... e quase nada sobra."
3. "O que sobra vai no prensadinho. Pelo menos aqui na janela, de noite, dá pra respirar."
4. "Aí, dichavando, caiu a ficha: e se eu plantar essas sementes? Uma planta só minha..."

Enquanto a fala está na tela, os quadros tocam em loop (um a cada 0,3 s): o cenário fica parado e **só o Ronnie
mexe** (bufa, chora, fuma, sorri). A 5 (elevador) e a 6 (fim da demo) entram depois.

O que muda em relação às cenas de hoje: todas viram **pixel art** (hoje parecem pintura digital); na cena 1 ele é
**estoquista**, não telemarketing; na cena 3 a câmera fica **dentro do quarto** (hoje ele aparece do lado de fora
da janela, o que não faz sentido).

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie brasileiro em **pixel art** sobre um cara que começa a plantar em
casa. Vou te pedir as **cenas ilustradas da história**, cada uma com alguns **quadros de animação** em que só o
personagem mexe. Antes, o padrão do jogo:

## As imagens anexadas
- **ref_retrato_eu**: o **Ronnie**, o protagonista, como foi aprovado. Ao lado, a paleta dele em hexadecimal.
  **Este retrato é a régua do estilo e do tamanho do pixel.**
- **ref_ronnie_expressoes**: o Ronnie com várias expressões. O rosto muda; o traço, as cores e o pixel não.
- **ref_retratos_todos**: os 4 personagens do jogo (Ronnie, Antonio, Dona Marta, comprador).
- **ref_quarto_jogo**: o quarto do Ronnie dentro do jogo.
- **intro_composicao**, **elevador_composicao**, **fim_demo_composicao**: cenas que já existem, com o **estilo
  errado** (pintura digital lisa). Das cenas 2, 4, 5 e 6 **aproveite a composição** (o que aparece, onde, em que
  pose, com que enquadramento). As cenas 1 e 3 **mudam** (estão descritas abaixo).

## O estilo (obrigatório em todas)
1. **Pixel art de verdade.** Dando zoom, a imagem é feita de quadradinhos iguais, de borda dura.
   Nada de borda lisa, desfoque, brilho difuso, luz volumétrica, textura de pincel ou grão.
2. **Desenhe em 640 × 360 pixels** e **amplie 2 vezes sem suavizar** (vizinho mais próximo) para **1280 × 720**.
   Cada pixel do desenho vira um **quadrado de 2 × 2**. É o mesmo tamanho de pixel do ref_retrato_eu: o rosto do
   Ronnie numa cena de meio corpo tem mais ou menos o mesmo número de pixels que no retrato.
3. **Contorno escuro de 1 pixel** em pessoas e objetos, quase preto puxado para a cor da peça.
4. **Sombra em 2 ou 3 tons chapados** por material. Sem degradê.
5. **Paleta curta**: umas 32 cores por cena. Pele, cabelo, barba e regata do Ronnie com as cores do ref_retrato_eu
   (pele #F8B890 e sombra #E88868; cabelo e barba #301810 / #582818; regata #202020 / #181818).
6. **Luz** de cima e da esquerda, salvo quando a cena pede outra.
7. **Sem texto**: nenhuma letra, número, legenda ou balão. Papel e tela mostram só rabiscos ou blocos.
8. **Sem marcas**: nada de logotipo, nome de loja, de empresa ou de produto.
9. **O terço de baixo** da imagem (os 18% finais) fica **mais calmo**: sem rosto, sem mão importante. É onde o jogo
   põe a faixa com a fala.
10. **Fumaça, lágrima, suor e sopro** também em pixel: blocos de 1 a 3 pixels com contorno ou tom chapado,
    nunca névoa desfocada.

## O Ronnie (igual ao retrato, em todas as cenas)
- Uns 30 anos, ombros largos, braços fortes, um pouco de barriga.
- **Cabelo** castanho-escuro curto, **laterais raspadas em degradê**, topo um pouco mais comprido.
- **Barba cheia** castanha, aparada, cobrindo queixo e maxilar.
- **Pele** clara e rosada. Olhos castanho-esverdeados, sobrancelhas grossas.
- Em casa: **regata preta**, calça preta, tênis pretos de sola branca. **Nunca** moletom, boné ou óculos.

## Como fazer os quadros de animação (muito importante)
- O **quadro "a"** é a cena completa. Depois que eu aprovar, cada quadro seguinte é **uma cópia exata do "a"**:
  **mesmo cenário, mesma posição, mesmas cores, mesmo enquadramento, pixel por pixel**. **Só muda o que a lista
  diz** (o rosto, a mão, a fumaça, a lágrima). O fundo **não pode** mudar nem 1 pixel.
- O corpo do Ronnie também **não sai do lugar**: a cabeça mexe no máximo 1 ou 2 pixels; ombros e mãos só o
  necessário para o gesto.
- Pense nos quadros como uma animação curta em loop: a → b → c (→ d) → a de novo. O último tem que emendar bem
  no primeiro.

## As cenas e os quadros (16:9)

### Cena 1 — O TRABALHO (estoquista) · 3 quadros
**Composição nova** (não use a do quadro 1 da intro_composicao): o Ronnie é **estoquista num atacadão** (depósito
de uma loja de atacado genérica, sem nome nem marca).
- **Enquadramento**: plano médio, o Ronnie da cintura para cima, à esquerda do centro, virado 3/4 para a direita,
  **segurando uma caixa de papelão grande** na frente do peito.
- **Ele**: **camiseta de uniforme cinza** de manga curta (#808890, sombra #586068), **colete refletivo laranja**
  (#F08830, sombra #C06020) com faixas cinza-claras, **crachá** num cordão preto preso no colete, **luvas de
  trabalho** cinza. Barba e cabelo **iguais ao retrato**. Cansado, olheiras, ombros caídos.
- **Cenário**: **corredor do depósito** com **porta-paletes altos** de metal (colunas azuis-escuras #305078,
  vigas laranja-desbotado #C87840) até o teto, **caixas de papelão** empilhadas (#C89858, sombra #987040) e fardos
  em plástico filme; uma **paleteira** amarela no chão à direita; piso de cimento cinza com uma faixa amarela; ao
  fundo um **relógio de parede** redondo marcando **quase 18h** (ponteiros, sem números legíveis). Caixas e placas
  **sem nenhuma letra**.
- **Luz**: fria, de lâmpada industrial no teto alto (#C8D0D8, #8890A0, #505868), 2 ou 3 pontinhos de poeira.
- **Quadros**:
  - **1a**: a cena completa. Boca fechada, olhar cansado para a frente.
  - **1b**: **bufando**: bochechas um pouco infladas, lábios apertados, um **sopro de ar** saindo da boca (2 ou 3
    tracinhos claros em pixel), sobrancelhas franzidas. Uma **gota de suor** aparece na têmpora.
  - **1c**: **soltou o ar**: boca entreaberta, ombros 1 pixel mais baixos, olhos meio fechados de cansaço; a gota
    de suor **escorreu** até a altura da bochecha.

### Cena 2 — AS CONTAS · 3 quadros
- **Enquadramento**: igual ao quadro 2 da intro_composicao: o Ronnie **sentado na beira da cama** do quarto, à
  direita do centro, de frente para nós, inclinado para a frente.
- **Ele**: regata preta e calça preta. Uma mão **na testa**, a outra segurando um **papel** (o holerite) na altura
  do peito. Sobrancelhas erguidas no meio, boca para baixo.
- **Cenário**: a **cama do jogo** (madeira, lençol branco, travesseiro branco); em cima e no chão, **boletos e
  envelopes** espalhados e uma ou duas bolinhas de papel amassado. Parede de **tábuas verticais
  verde-acinzentadas** do ref_quarto_jogo.
- **Luz**: fim de tarde, quente e fraca, vinda da esquerda (da janela, fora do quadro).
- **Quadros**:
  - **2a**: a cena completa. Olhos no papel.
  - **2b**: os olhos **marejam**: uma **lágrima** (2 ou 3 pixels azul-claros com brilho branco de 1 pixel) aparece
    no canto do olho esquerdo; a boca treme (lábio de baixo 1 pixel mais para baixo).
  - **2c**: a lágrima **escorre** pela bochecha até a barba; ele funga (nariz 1 pixel mais franzido), a mão na
    testa desce 1 ou 2 pixels.

### Cena 3 — O PRENSADO (na janela, **visto de dentro do quarto**) · 4 quadros
**Composição nova** (não use a do quadro 3 da intro_composicao, em que ele aparece do lado de fora):
- **Enquadramento**: a câmera está **dentro do quarto**, atrás e um pouco ao lado do Ronnie. Ele está **em pé,
  encostado no parapeito** da janela aberta, de **perfil 3/4 de costas** (vemos a lateral do rosto, a barba, a
  orelha, o ombro e as costas da regata), olhando para fora. A janela ocupa o centro e a direita da imagem.
- **Ele**: regata preta. O **antebraço apoiado** no parapeito; a outra mão leva o **baseado** à boca.
  Rosto relaxado, olhos meio fechados.
- **Cenário**: o **canto do quarto do jogo** visto de dentro: parede de tábuas verde-acinzentadas, a **cortina
  vermelha** presa de lado (#A02830, sombra #701820), moldura de madeira da janela aberta. **Lá fora, noite**: céu
  azul-escuro (#1A2040) com estrelinhas de 1 pixel, prédios com janelinhas amarelas acesas, copas de árvore, um
  poste. No **parapeito**, do lado de dentro, o **tijolinho de prensado** (marrom-escuro, com palitos e
  sementinhas) e um isqueiro.
- **Luz**: a lâmpada do quarto atrás dele (contorno quente nos ombros e na nuca) e a cidade fria lá fora.
- **Quadros**:
  - **3a**: **tragando**: o baseado na boca, a **brasa acesa** forte (laranja e amarelo, 2 ou 3 pixels),
    bochechas levemente encolhidas.
  - **3b**: tirou o baseado da boca (mão 6 a 8 pixels mais para baixo); uma **nuvem de fumaça** pequena **saindo
    da boca** (blocos cinza-claros #C8C8D0 e #9898A8).
  - **3c**: a nuvem **sobe e vai para fora da janela**, maior e mais clara; da **ponta do baseado** sobe um **fio
    de fumaça** fino; a brasa mais fraca (laranja-escuro).
  - **3d**: a nuvem quase sumindo lá fora (só 2 ou 3 blocos), o fio da ponta continua subindo em zigue-zague;
    o rosto solta um meio-sorriso. Depois do 3d volta para o 3a (tragada de novo).

### Cena 4 — A IDEIA · 3 quadros
- **Enquadramento**: igual ao quadro 4 da intro_composicao: o Ronnie **sentado na cadeira** em frente à
  **escrivaninha**, à esquerda, virado 3/4 para nós.
- **Ele**: regata preta. A mão aberta, estendida para nós, com **4 ou 5 sementes** marrons na palma.
- **Cenário**: a escrivaninha de madeira, o **PC de tubo bege** com a tela mostrando **uma plantinha verde num vaso**
  (só o desenho, sem texto), teclado bege, **luminária** de mesa acesa, um **vaso de barro vazio** e uma **bandeja**
  com o dichavado ao lado. Parede de tábuas verde-acinzentadas e a ponta da cortina vermelha na borda.
- **Luz**: luminária quente (#F8D878) e o brilho verde da tela no rosto dele.
- **Quadros**:
  - **4a**: olhando para as sementes, curioso, boca fechada.
  - **4b**: **caiu a ficha**: olhos **arregalados**, sobrancelhas lá em cima, boca começando a abrir.
  - **4c**: **sorriso largo** mostrando os dentes, olhos apertados de alegria; a mão fecha um pouco sobre as
    sementes (dedos 1 ou 2 pixels mais curvos).

### Cena 5 — ELEVADOR (sem pessoas, 1 imagem parada)
- Igual à elevador_composicao: **de dentro do elevador, de frente para a porta fechada**, câmera na altura do peito.
- Elevador velho de prédio popular: paredes de **inox riscado** (#A8B0B8, #788088, #505860), **espelho manchado**
  numa lateral, **painel de botões** redondos gastos (só pontinhos, sem números), plaquinha sem texto, adesivo meio
  arrancado, piso de borracha escura. Lâmpada **amarelada** no teto, um pouco fraca.
- **Espaço vazio** à esquerda e à direita do chão (os personagens entram por cima, pelo jogo).

### Cena 6 — FIM DA DEMO: QUEM É? · 2 quadros
- Igual à fim_demo_composicao: o **corredor do prédio à noite visto pelo olho mágico**, imagem **arredondada** no
  centro com a **borda preta** do olho mágico em volta (curvas em escada de pixel, sem desfoque).
- No corredor, o **comprador** (ref_retratos_todos, o de boné): boné preto de aba reta, barba escura, **camisa
  listrada verde, branca e preta** sem escudo, corrente dourada, brinco de argola. Parado na frente da porta, olhando
  **direto para o olho mágico**. Paredes descascadas, piso de cerâmica, **lâmpada pelada** no teto, luz amarela fraca
  de cima.
- **Quadros**:
  - **6a**: sério, encarando.
  - **6b**: o mesmo, mas abre um **meio-sorriso** de canto e ergue uma sobrancelha.

## Entrega
- Cada imagem em **1280 × 720** (o desenho de 640 × 360 ampliado 2 vezes sem suavizar).
- Uma **moldura fina magenta lisa #FF00FF** (uns 8 pixels) em volta da cena, **no mesmo lugar em todos os quadros**.
  Nada do desenho usa essa cor.
- Comece pelo **1a** e pare. Diga em 1–2 linhas o que eu devo conferir.
- Se eu pedir mudança, refaça **a mesma** imagem. Se eu escrever **aprovado**, faça o próximo quadro da mesma cena
  (1b, 1c...) como cópia do "a" mudando só o personagem; quando a cena acabar, passe para o "a" da próxima,
  **no mesmo estilo e com o mesmo tamanho de pixel**.

FIM DO PROMPT

---

## Para conferir antes de aprovar
**No quadro "a" de cada cena:**
1. **Zoom de 400% num canto**: quadradinhos iguais de borda dura? Se tiver borda lisa ou degradê, não é pixel art.
2. **Lado a lado com o ref_retrato_eu**: o pixel tem o mesmo tamanho? O Ronnie é o mesmo (barba, cabelo, regata, pele)?
3. **Sem texto** e **sem marca** em lugar nenhum?
4. **O terço de baixo** está livre de rosto e mão?
5. Cena 1: depósito, caixa, colete laranja (não escritório). Cena 3: câmera **dentro** do quarto.

**Nos outros quadros:**
6. Abra o "a" e o quadro novo e alterne entre eles: **o fundo ficou igual**? Só o Ronnie mexeu?
7. O gesto aparece (sopro, lágrima, fumaça, sorriso) e emenda bem com o "a"?

## Se ele errar (colar na mesma conversa)
- "Está pintado, não é pixel art. Refaça desenhando em 640 × 360 e ampliando 2 vezes sem suavizar, com contorno
  escuro de 1 pixel, sombra em 2 ou 3 tons chapados e paleta curta, igual ao ref_retrato_eu."
- "O fundo mudou. Este quadro tem que ser uma cópia exata do quadro 'a', pixel por pixel; só o Ronnie mexe: <o gesto>."
- "O Ronnie saiu do lugar. Deixe o corpo exatamente onde está no quadro 'a' e mude só <rosto / mão / fumaça>."
- "A fumaça está desfocada. Faça em blocos de pixel cinza-claros, com tons chapados."
- "O Ronnie mudou. Deixe o rosto, a barba cheia, o cabelo com a lateral raspada e a regata preta iguais ao
  ref_retrato_eu."
- "Tem texto ou marca no desenho. Tire todas as letras, números e logotipos."
- "Quase aprovado. Mantenha tudo igual e só <a mudança>."

## O que o Claude faz quando chegar
- Acha a moldura magenta de cada imagem, recorta e reduz **pelo vizinho mais próximo** para **640 × 360**.
- Nos quadros b, c, d: usa o **fundo do quadro "a"** e copia do quadro novo **só a região do Ronnie** (onde ele
  difere do "a"). Se o Gemini tremer o fundo, o tremor não aparece no jogo.
- Grava `assets/png/cenas/intro_<n>_<quadro>.png` (cena 1 → `intro_0_0..2`, cena 2 → `intro_1_0..2`,
  cena 3 → `intro_2_0..3`, cena 4 → `intro_3_0..2`), `elevador.png` e `fim_demo_0..1.png`.
- O jogo já toca os quadros na história da janela (um a cada 0,32 s, em loop); sem os quadros, usa a imagem parada.
- Confere com `tools/checar_arte.py` e uma captura de cada cena com a fala por cima.
