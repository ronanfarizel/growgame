# Briefing: as 6 cenas da história em pixel art (Gemini), versão 2 detalhada

## Como usar
1. Abra uma **conversa nova** no Gemini (modelo que gera imagem).
2. Anexe, da pasta `referencias/` do pacote:
   - **`ref_retrato_eu.png`**: o Ronnie aprovado, com a paleta dele (é a régua do estilo e do tamanho do pixel);
   - **`ref_ronnie_expressoes.png`**: as expressões do Ronnie (o rosto muda, o estilo não);
   - **`ref_retratos_todos.png`**: os 4 personagens lado a lado;
   - **`ref_quarto_jogo.png`**: o quarto do jogo (cenário das cenas 2, 3 e 4);
   - **`intro_composicao.png`**: as 4 cenas atuais da história (a **composição** está aprovada, o **estilo não**; o quadro 1, do telemarketing, muda: agora ele é estoquista);
   - **`elevador_composicao.png`** e **`fim_demo_composicao.png`**: as cenas 5 e 6 atuais (mesmo caso).
3. Cole tudo a partir de "INÍCIO DO PROMPT".
4. São **6 imagens, uma por vez**. Aprove cada uma antes da próxima.
5. Baixe cada aprovada clicando nela (resolução cheia) e mande ao Claude num zip com a pasta `folhas_brutas/`,
   com os nomes **`intro_1.png`, `intro_2.png`, `intro_3.png`, `intro_4.png`, `elevador.png`, `fim_demo.png`**.

## Para que serve
As cenas 1 a 4 aparecem no jogo quando o Ronnie fuma o primeiro baseado e vai até a janela (`game/historia.py`),
cada uma com uma fala dele numa faixa embaixo:
1. "Sou estoquista no atacadão: caixa pra lá, palete pra cá o dia inteiro, por um salário mínimo."
2. "O salário mal fecha o mês. Aluguel, luz, internet... e quase nada sobra."
3. "O que sobra vai no prensadinho. Pelo menos aqui na janela, de noite, dá pra respirar."
4. "Aí, dichavando, caiu a ficha: e se eu plantar essas sementes? Uma planta só minha..."

A 5 (elevador) e a 6 (fim da demo) entram depois. Hoje as 6 parecem **pintura digital**; os retratos e o quarto
são **pixel art**. Lado a lado, destoam. A composição atual é boa e fica.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie brasileiro em **pixel art** sobre um cara que começa a plantar em
casa. Vou te pedir **6 cenas ilustradas** para contar a história. Antes, o padrão do jogo:

## As imagens anexadas
- **ref_retrato_eu**: o **Ronnie**, o protagonista, como foi aprovado. Ao lado, a paleta dele em hexadecimal.
  **Este retrato é a régua do estilo e do tamanho do pixel.**
- **ref_ronnie_expressoes**: o Ronnie com várias expressões. O rosto muda; o traço, as cores e o pixel não.
- **ref_retratos_todos**: os 4 personagens do jogo (Ronnie, Antonio, Dona Marta, comprador).
- **ref_quarto_jogo**: o quarto do Ronnie dentro do jogo.
- **intro_composicao**, **elevador_composicao**, **fim_demo_composicao**: cenas que já existem.
  **A composição delas está aprovada** (o que aparece, onde, em que pose e com que enquadramento), **menos a do
  quadro 1 da intro**, que muda (veja a cena 1 abaixo).
  **O estilo está errado**: parecem pintura digital lisa. Quero as mesmas cenas **redesenhadas em pixel art,
  igual ao ref_retrato_eu**.

## O estilo (obrigatório em todas)
1. **Pixel art de verdade.** Dando zoom, a imagem é feita de quadradinhos iguais, de borda dura.
   Nada de borda lisa, desfoque, brilho difuso, luz volumétrica, textura de pincel ou grão.
2. **Desenhe em 640 × 360 pixels** e **amplie 2 vezes sem suavizar** (vizinho mais próximo) para **1280 × 720**.
   Cada pixel do desenho vira um **quadrado de 2 × 2**. Esse é o mesmo tamanho de pixel do ref_retrato_eu:
   o rosto do Ronnie numa cena de meio corpo deve ter mais ou menos o mesmo número de pixels que no retrato.
3. **Contorno escuro de 1 pixel** em pessoas e objetos, quase preto puxado para a cor da peça.
4. **Sombra em 2 ou 3 tons chapados** por material. Sem degradê.
5. **Paleta curta**: umas 32 cores por cena. Pele, cabelo, barba e regata do Ronnie com as cores do ref_retrato_eu
   (pele #F8B890 e sombra #E88868; cabelo e barba #301810 / #582818; regata #202020 / #181818).
6. **Luz** de cima e da esquerda; sombra para baixo e para a direita (menos onde a cena pede outra luz).
7. **Sem texto**: nenhuma letra, número, legenda ou balão (o jogo escreve a fala embaixo). Objetos com escrita
   (papel, tela) mostram só rabiscos ou blocos.
8. **Sem marcas**: nada de logotipo, nome de loja, de empresa ou de produto.
9. **O terço de baixo** da imagem (os 18% finais) fica **mais calmo**: sem rosto, sem mão importante. É onde o jogo
   põe a faixa com a fala.

## O Ronnie (igual ao retrato, em todas as cenas)
- Uns 30 anos, ombros largos, braços fortes, um pouco de barriga.
- **Cabelo** castanho-escuro curto, **laterais raspadas em degradê**, topo um pouco mais comprido.
- **Barba cheia** castanha, aparada, cobrindo queixo e maxilar.
- **Pele** clara e rosada. Olhos castanho-esverdeados, sobrancelhas grossas.
- Em casa: **regata preta**, calça preta, tênis pretos de sola branca.
- **Nunca** moletom, boné ou óculos.

## As 6 cenas (16:9, uma imagem por vez)

### 1. intro_1 — O TRABALHO (estoquista)
**Atenção: esta cena muda.** O quadro 1 da intro_composicao (o escritório de telemarketing) **não vale mais**:
o Ronnie é **estoquista num atacadão** (um depósito de loja de atacado genérico, sem nome nem marca).
- **Enquadramento**: plano médio, o Ronnie da cintura para cima, à esquerda do centro, virado 3/4 para a direita,
  **segurando uma caixa de papelão grande** na frente do peito, a caminho de uma prateleira.
- **Ele**: **camiseta de uniforme cinza** de manga curta (#808890, sombra #586068), **colete refletivo laranja**
  (#F08830, sombra #C06020) com faixas cinza-claras, **crachá** num cordão preto preso no colete, **luvas de
  trabalho** cinza. Barba e cabelo **iguais ao retrato**. Testa suada (2 ou 3 gotinhas de pixel).
  Expressão: **cansado**, olheiras, ombros caídos, boca reta.
- **Cenário**: **corredor do depósito** com **porta-paletes altos** de metal (colunas azuis-escuras #305078 e
  vigas laranja-desbotado #C87840) até o teto, **caixas de papelão** empilhadas (#C89858, sombra #987040) e
  fardos embrulhados em plástico filme; uma **paleteira** (carrinho hidráulico) amarela no chão do lado direito;
  piso de cimento cinza com uma faixa amarela pintada. Ao fundo, um **relógio de parede** redondo marcando
  **quase 18h** (ponteiros, sem números legíveis).
- **Sem texto**: as caixas e as placas não têm letra nenhuma, nem nome de loja, nem logotipo.
- **Luz**: fria, de lâmpada industrial pendurada no teto alto: tons de cinza e azul (#C8D0D8, #8890A0, #505868),
  com um pouco de poeira (2 ou 3 pontinhos claros soltos, em pixel).
- **Clima**: fim de expediente que não acaba.

### 2. intro_2 — AS CONTAS
- **Enquadramento**: plano médio, o Ronnie **sentado na beira da cama** do quarto, à direita do centro,
  de frente para nós, levemente inclinado para a frente. Como na intro_composicao (quadro 2).
- **Ele**: regata preta e calça preta. Uma mão **na testa**, a outra segurando um **papel** (o holerite) na
  altura do peito. Expressão: **preocupado**, sobrancelhas erguidas no meio, boca para baixo.
- **Cenário**: a **cama do jogo** (madeira, lençol branco, travesseiro branco); em cima e no chão, **boletos e
  envelopes** espalhados e uma ou duas bolinhas de papel amassado. Ao fundo a **parede de tábuas verticais
  verde-acinzentadas** do ref_quarto_jogo.
- **Luz**: fim de tarde, quente e fraca, vinda da esquerda (da janela, fora do quadro).
- **Clima**: "fiz as contas e não fechou".

### 3. intro_3 — O PRENSADO
- **Enquadramento**: plano médio, o Ronnie **debruçado no parapeito da janela**, no centro, de frente para nós,
  com a janela aberta atrás dele. Como na intro_composicao (quadro 3).
- **Ele**: regata preta. Uma mão leva o **baseado** à boca; olhos **meio fechados**, rosto relaxado,
  um meio-sorriso. Um **fio de fumaça** cinza-claro subindo, desenhado em pixel (blocos), não em névoa.
- **Cenário**: a **janela do quarto** com a **cortina vermelha** presa de lado (#A02830, sombra #701820),
  moldura de madeira; lá fora, **noite**: céu azul-escuro (#1A2040) com estrelinhas de 1 pixel, prédios com
  janelinhas amarelas acesas, copas de árvore, um poste. No **parapeito**, o **tijolinho de prensado**
  (marrom-escuro, prensado, com palitos e sementinhas aparecendo).
- **Luz**: a lâmpada do quarto vindo de trás dele (contorno quente nos ombros) e a cidade fria lá fora.
- **Clima**: o primeiro respiro do dia.

### 4. intro_4 — A IDEIA
- **Enquadramento**: plano médio, o Ronnie **sentado na cadeira** em frente à **escrivaninha**, à esquerda,
  virado 3/4 para nós. Como na intro_composicao (quadro 4).
- **Ele**: regata preta. A mão aberta, estendida para nós, com **4 ou 5 sementes** marrons na palma.
  Expressão: **olhos arregalados e sorriso** de quem teve uma ideia.
- **Cenário**: a escrivaninha de madeira do jogo, o **PC de tubo bege** com a tela mostrando **uma plantinha
  verde num vaso** (só o desenho, sem texto, sem botões), teclado bege, uma **luminária** de mesa acesa,
  um **vaso de barro vazio** e uma **bandeja** com o dichavado (verde e marrom) ao lado. Parede de tábuas
  verde-acinzentadas e a ponta da cortina vermelha na borda.
- **Luz**: luminária quente (#F8D878) no lado da mesa e o brilho verde da tela no rosto dele.
- **Clima**: virada da história.

### 5. elevador — ELEVADOR (sem pessoas)
- **Enquadramento**: de dentro do elevador, **de frente para a porta fechada**, câmera na altura do peito.
  Como na elevador_composicao.
- **Cenário**: elevador velho de prédio popular: paredes de **inox riscado** (cinzas #A8B0B8, #788088, #505860),
  **espelho manchado** numa lateral, **painel de botões** redondos gastos (sem números legíveis, só pontinhos),
  uma plaquinha retangular sem texto, um adesivo meio arrancado, piso de borracha escura.
- **Luz**: lâmpada **amarelada** no teto, um pouco fraca.
- **Espaço vazio** à esquerda e à direita do chão (os personagens entram por cima, pelo jogo).

### 6. fim_demo — QUEM É?
- **Enquadramento**: o **corredor do prédio à noite visto pelo olho mágico**: imagem **arredondada** no centro,
  com a **borda preta** do olho mágico em volta e as bordas da imagem levemente curvadas (curvas em escada de
  pixel, não desfocadas). Como na fim_demo_composicao.
- **No corredor**: o **comprador** (ref_retratos_todos, o de boné): boné preto de aba reta, barba escura,
  **camisa listrada verde, branca e preta** sem escudo, corrente dourada, brinco de argola. Parado bem na frente
  da porta, olhando **direto para o olho mágico**, com um meio-sorriso.
- **Cenário**: paredes descascadas, piso de cerâmica, uma **lâmpada pelada** no teto.
- **Luz**: amarela e fraca de cima, sombras fortes no rosto.
- **Clima**: suspense, gancho de "continua...".

## Entrega
- **1280 × 720** (o desenho de 640 × 360 ampliado 2 vezes sem suavizar).
- Uma **moldura fina magenta lisa #FF00FF** (uns 8 pixels) em volta da cena. Nada do desenho usa essa cor.
- Gere **só a intro_1** e pare. Diga em 1–2 linhas o que eu devo conferir.
- Se eu pedir mudança, refaça **a mesma** imagem. Se eu escrever **aprovado**, faça a próxima da lista,
  **no mesmo estilo e com o mesmo tamanho de pixel da aprovada**.

FIM DO PROMPT

---

## Para conferir antes de aprovar
1. **Zoom de 400% num canto**: dá para ver quadradinhos iguais de borda dura? Se tiver borda lisa ou degradê,
   não é pixel art.
2. **Lado a lado com o ref_retrato_eu**: o pixel tem o mesmo tamanho? O Ronnie é o mesmo (barba, cabelo,
   regata, tom de pele)?
3. **Sem texto** em lugar nenhum?
4. **O terço de baixo** está livre de rosto e mão?
5. A composição bate com a cena atual?

## Se ele errar (colar na mesma conversa)
- "Está pintado, não é pixel art. Refaça desenhando em 640 × 360 e ampliando 2 vezes sem suavizar, com contorno
  escuro de 1 pixel, sombra em 2 ou 3 tons chapados e paleta curta, igual ao ref_retrato_eu."
- "O pixel ficou pequeno demais (parece imagem normal). Desenhe em 640 × 360 e amplie 2 vezes: cada pixel tem que
  virar um quadrado de 2 × 2."
- "O Ronnie mudou. Deixe o rosto, a barba cheia, o cabelo com a lateral raspada e a regata preta iguais ao
  ref_retrato_eu."
- "Tem texto no desenho. Tire todas as letras e números."
- "Quase aprovado. Mantenha tudo igual e só <a mudança>."

## O que o Claude faz quando chegar
- Acha a moldura magenta, recorta e reduz **pelo vizinho mais próximo**:
  - intro_1..4 → `assets/png/cenas/intro_0..3.png` em **640 × 360** (o pixel de 2 × 2 volta a 1 × 1, igual ao retrato);
  - elevador e fim_demo → `assets/png/cenas/elevador.png` e `fim_demo.png` em **1280 × 720** (como estão no artspec).
- O `tools/cenas.py` hoje recorta a folha antiga em grade 2 × 2; ele muda para uma imagem por cena.
- O jogo já mostra intro_0..3 na história da janela: com os arquivos novos, troca sozinho.
- Confere com `tools/checar_arte.py` e uma captura de cada fala por cima da cena.
