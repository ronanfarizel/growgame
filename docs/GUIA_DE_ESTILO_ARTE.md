# Guia de estilo da arte do GrowGame (para o Gemini e para quem escreve briefing)

Este guia vale para **toda arte nova**. Ele descreve o padrão dos retratos e dos sprites que já foram aprovados.
Cada briefing copia o trecho que importa para dentro do prompt, porque o Gemini não lê este arquivo sozinho.
As imagens citadas estão na pasta `referencias/` do pacote.

## 1. O que é "o estilo do GrowGame"
- **Pixel art de verdade.** Dando zoom, o desenho é feito de quadradinhos iguais, de borda dura. Nada de
  borda lisa, desfoque, brilho difuso, textura de pincel, grão de papel ou "pintura digital".
- **Contorno escuro de 1 pixel** em volta de pessoas e objetos, quase preto puxado para a cor da peça
  (ex.: marrom muito escuro no cabelo castanho, azul muito escuro na calça).
- **Sombra em 2 ou 3 tons chapados** por material (luz, meio-tom, sombra). Sem degradê.
- **Paleta curta**: cerca de 32 cores por imagem. Pele, cabelo e roupa sempre com as cores das fichas (abaixo).
- **Luz vinda de cima e da esquerda**, sombra para baixo e para a direita.
- **Clima**: Brasil urbano, prédio popular, quarto simples e meio bagunçado. Tom bem-humorado, nunca sombrio.
- **Proibido**: texto escrito no desenho (o jogo escreve por cima), logotipo, marca de verdade, personagem de
  outro jogo, filme ou desenho, pessoa real, "no estilo de" um jogo famoso.

## 2. Tamanho do pixel (a regra que mais erra)
O jogo roda numa tela de **640 × 360**. Os retratos têm **160 × 224 pixels** e aparecem 1 para 1 nessa tela.
Para uma arte combinar com eles, **o pixel dela tem que ter o mesmo tamanho**:
- **Cena de tela cheia** (história, elevador, fim da demo): desenhe em **640 × 360** e entregue ampliada
  **2 vezes sem suavizar** (1280 × 720). Cada pixel vira um quadrado de 2 × 2.
- **Sprite do quarto** (o Ronnie andando, sentado, os móveis): use o **mesmo tamanho de pixel** da
  `ref_ronnie_sprites_jogo.png`, onde cada pixel aparece como um quadrado de 4 × 4. O Ronnie em pé tem
  **64 × 96 pixels**.
- **Ícone do PC**: **24 × 24 pixels** (veja `ref_icones_pc.png`, ampliada 6 vezes).

"Ampliar sem suavizar" = vizinho mais próximo (nearest neighbor). Se a ampliação suavizar, os quadradinhos
viram borrões e a arte não entra no jogo.

## 3. Fichas dos personagens (copie a que precisar para o prompt)
As cores são as mais usadas em cada retrato aprovado (`ref_retrato_<nome>.png` traz a paleta completa).

### Ronnie (o jogador) — `ref_retrato_eu.png`, `ref_ronnie_sprites_jogo.png`, `ref_ronnie_expressoes.png`
- Homem de uns 30 anos, ombros largos e braços fortes, um pouco de barriga.
- **Cabelo** castanho-escuro curto, com **degradê raspado nas laterais** e topo um pouco mais comprido
  (#301810, #381810, #582818).
- **Barba cheia** castanha, aparada, cobrindo o queixo e o maxilar, mais escura que o cabelo nas pontas.
- **Pele** clara e rosada (#F8B890 luz, #E88868 sombra). Olhos castanho-esverdeados, sobrancelhas grossas.
- **Roupa de casa**: **regata preta** (#202020, #181818), **calça preta**, **tênis pretos com sola branca**.
- Jeito: cansado mas boa praça; quando sorri, sorri com os olhos.
- **Nunca** moletom, boné, óculos ou camiseta colorida (a não ser o uniforme do trabalho na cena 1).

### Antonio (motoboy) — `ref_retrato_motoboy.png`
- Rapaz de uns 25 anos, magro, pele morena média (#E09868 luz, #C87858 sombra).
- **Cabelo** bem curto com degradê, bigode ralo e cavanhaque fino.
- **Óculos esportivos espelhados** com lente arco-íris e armação prateada (marca registrada dele).
- **Corta-vento branco** com zíper (#F0F0E8, sombra #C0C0C8) e camiseta branca por baixo.
- **Mochila de entrega vermelha** (#D84040) com alças pretas; celular escuro na mão.

### Dona Marta (vizinha) — `ref_retrato_vizinha.png`
- Senhora de uns 70 anos, sorriso gentil.
- **Cabelo grisalho** cacheado e volumoso; óculos de leitura de armação fina.
- **Camisola azul-clara** com florzinhas rosa e amarela; brinquinho dourado.
- Sempre com **cigarro** entre os dedos e **gatos**: um tricolor deitado em cima do cabelo e um laranja no colo.

### Comprador — `ref_retrato_comprador.png`
- Homem de uns 30 anos, sorriso largo mostrando os dentes, barba escura cheia e aparada.
- **Boné preto** de aba reta (#202830).
- **Camisa listrada na vertical**: verde (#488850), branco (#E8E8E0) e preto (#303840). Sem escudo nem número.
- **Corrente dourada** com pingente e **brinco de argola dourado**.

## 4. O quarto (cenário de quase tudo) — `ref_quarto_jogo.png`, `sala_pc.png`
- Parede de **tábuas verticais verde-acinzentadas**, gastas, com manchas.
- **Piso de taco** cor de mel em espinha de peixe; **tapete vermelho-vinho** com desenho geométrico.
- **Janela grande** na parede da direita com **cortina vermelha**, vista de cidade com prédios e árvores.
- **Cama de solteiro** de madeira com lençol branco e edredom azul.
- **Escrivaninha de madeira** com **PC de tubo bege** (tela verde), teclado bege, gabinete bege embaixo;
  **cadeira de escritório azul** com rodinhas; **ventilador** branco de pé; tomada na parede.
- Bagunça: latinhas vermelhas e caixa de pizza no chão, calça jeans jogada, pôster roxo com folha verde.

## 5. Formato de entrega (todas as folhas)
- **Fundo magenta liso #FF00FF** em sprite e ícone (nada do desenho usa essa cor).
- **Moldura fina magenta** em volta da cena de tela cheia.
- **Rótulo pequeno** numa faixa embaixo de cada quadro de folha com vários quadros (~8% da altura).
- **Mesma linha de base** (pés, rodinhas, fundo do vaso) e **mesma escala** em todos os quadros de animação.
- **Uma imagem por vez**: gerar, parar, esperar "aprovado".
- Baixar clicando na imagem (resolução cheia) e mandar ao Claude num zip com a pasta `folhas_brutas/`.

## 6. Frases prontas de correção (colar na mesma conversa)
- "Está pintado, não é pixel art. Refaça com pixel grande e visível, contorno escuro de 1 pixel, sombra em 2 ou
  3 tons chapados e paleta curta, igual à ref_retrato_eu."
- "A ampliação suavizou: amplie com vizinho mais próximo, cada pixel tem que virar um quadrado de borda dura."
- "O Ronnie mudou: deixe o rosto, a barba, o cabelo e a regata iguais à ref_retrato_eu."
- "Tem texto no desenho: tire todas as letras e números (menos o rótulo da faixa de baixo)."
- "Quase aprovado. Mantenha tudo igual e só <mude X>."

## Tabuleiro: o jeito certo de pedir sprite (21/12)
O Gemini ignora tamanho escrito no texto, mas respeita uma grade que ele vê. Para sprite do quarto, ícone ou objeto:
1. `tools/grade_pixel.py tabuleiro <saida.png> <colunas> <linhas> --exemplo <sprite 1x>` faz a imagem para anexar:
   casinhas cinza, moldura magenta onde ele desenha e um sprite nosso ao lado (use o Ronnie de
   `assets/png/player/idle_s_0.png` reduzido 2x, nunca a folha antiga de moletom).
2. No prompt: "mantenha o tabuleiro, a moldura e o boneco; dentro da moldura desenhe <X>; cada casinha é 1 pixel,
   uma cor chapada por casinha, contorno escuro de 1 casinha".
3. `tools/grade_pixel.py ler <gemini.jpeg> <saida.png> <colunas> <linhas> --moldura` acha a moldura sozinho (mesmo se a
   imagem voltar em outro tamanho) e devolve o PNG 1x; o fundo some só o que está ligado à borda.
4. **1 casinha = 1 pixel do mundo**, o mesmo pixel do Ronnie (`assets/png/player/*.png`, 64x96). O exemplo no tabuleiro
   vai em tamanho real. Um primeiro teste com casinha de 2x2 (lâmpada 64x32 ampliada 2x) deixou o pixel o dobro do
   Ronnie e foi descartado. Se o Gemini devolver blocos de 2x2, diga no prompt "sem blocos de 2x2, 1 pixel por casinha".
5. Depois de ler, `tools/limpar_arte.py --so world/` (ou a pasta) tira a franja magenta e acerta a paleta.
Usado nas lâmpadas HPS e LED (`world/lampada_1_*`, `lampada_2_*`, tabuleiro de 128x64). Cena de tela cheia não cabe.
