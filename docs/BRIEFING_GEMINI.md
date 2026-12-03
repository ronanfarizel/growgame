# Briefing para o Gemini: arte do GrowGame

Parte 2: o quarto (tarefas 7 a 12). Parte 3: o modo inspeção (tarefas 13 a 17).
Parte 4: refinamento do que já foi entregue (tarefas 18 a 25).
Nomes e tamanhos oficiais: `game/artspec.py`. Regras de trabalho: `AGENTS.md`.

Copie daqui para baixo e cole no Gemini. Peça **uma tarefa por vez** e confira o resultado antes da próxima.
Mande junto as imagens de referência (veja "Para o Ronan" no fim).

---

Estou fazendo um jogo em Python (pygame) de cultivo indoor, em **pixel art isométrica**, com arte original
(sem copiar nenhum jogo). O jogo agora começa num **quarto pequeno e pobre**: cama velha, escrivaninha com um
**computador antigo de monitor de tubo (CRT) bege**, piso de taco, papel de parede listrado e gasto, uma janela
com cortina, um pôster e um tapete. Você já fez para mim o personagem, o vaso, os timers, as lâmpadas e os ícones;
mantenha a mesma paleta e o mesmo estilo.

**Regras para todos os arquivos:**
- PNG RGBA, fundo 100% transparente, pixels duros (cada pixel é uma cor sólida, sem anti-aliasing nem borrão).
- Tamanho exato pedido em cada item (é o tamanho final, não ampliar depois).
- Isometria 2:1: linhas "deitadas" andam 2 pixels para o lado e 1 para cima. Vista de cima, a ~30°.
- Luz vindo de cima e um pouco da janela (direita): topo mais claro, base mais escura.
- Rampas de 4–6 tons por material, dithering leve, contorno na cor escura do próprio material (não preto).
- Sem sombra projetada no chão (o jogo desenha).
- Me entregue um **.zip** com a estrutura de pastas e os nomes exatos abaixo.

**Como a grade funciona:** um tile de chão é um losango de 128×64. O quarto tem 6×6 tiles. A parede da
esquerda e a da direita são feitas de pedaços de 1 tile (64 de largura, 176 de altura, inclinados).

## Tarefa 7: piso de taco (128×64)
- `assets/png/world/quarto_piso_0.png` a `quarto_piso_3.png`: losango 128×64 que encosta nas 4 bordas
  (fora do losango é transparente). Taco de madeira marrom-mel, réguas paralelas a um dos lados do losango,
  emendas desencontradas. As 4 variações mudam só detalhes (risco, mancha, régua mais clara).

## Tarefa 8: paredes do quarto (64×208 cada pedaço)
- `assets/png/world/quarto_parede_esq.png` (desce para a esquerda) e `quarto_parede_dir.png` (desce para a direita).
  Mesmo formato das paredes que você já fez: 176 de altura; a imagem tem 208 porque a base sobe 32 px de um lado ao outro.
- Papel de parede verde-acinzentado com listras finas verticais, gasto, com uma mancha de umidade aqui e ali;
  rodapé de madeira embaixo, moldura simples em cima.
- `assets/png/world/quarto_parede_dir_janela.png`: o mesmo pedaço da direita com uma **janela** pequena
  (caixilho de madeira, vidro azulado, cortina vinho meio fechada dos dois lados).
- `assets/png/world/quarto_parede_esq_poster.png`: o mesmo pedaço da esquerda com um **pôster** colado
  (fundo roxo escuro com uma folha verde grande, cantos com fita).

## Tarefa 9: móveis do quarto
Cada móvel fica em cima do seu losango de chão. **O losango do móvel encosta na borda de baixo e nas laterais
da imagem**; o resto da altura é o móvel subindo.
- `assets/png/world/quarto_cama.png` (**192×160**, ocupa 2×1 tiles: o losango de baixo tem 192×96). Cama de
  solteiro de madeira com cabeceira na ponta de cima-esquerda, colchão, travesseiro, coberta azul amarrotada.
- `assets/png/world/quarto_pc_on.png` e `quarto_pc_off.png` (**128×160**, 1 tile). Escrivaninha de madeira simples
  com um **PC antigo**: monitor CRT bege grande (a tela olha para a **direita-baixo**, para dentro do quarto),
  teclado bege, mouse, gabinete bege embaixo da mesa. `_on`: tela verde-azulada acesa com algumas linhas de texto;
  `_off`: tela cinza-escura apagada.
- `assets/png/world/quarto_cadeira.png` (**128×112**, 1 tile). Cadeira de escritório velha, tecido azul-escuro,
  encosto do lado direito-baixo (quem senta olha para o PC, que fica à esquerda-cima).
- `assets/png/world/quarto_tapete.png` (**768×384**, o piso do quarto inteiro, quase tudo transparente).
  Um tapete retangular vinho/rosado com borda e franja, deitado no chão no meio do quarto (um pouco abaixo do
  centro da imagem), e uma camiseta azul largada perto do canto de baixo.

## Tarefa 10: personagem fumando (64×96)
- `assets/png/player/fumar_0.png`: o personagem de frente (o mesmo de `s_0`), parado, segurando um baseado aceso
  na mão direita (lado esquerdo da imagem), braço baixo, ponta laranja acesa.
- `assets/png/player/fumar_1.png`: o mesmo, tragando: a mão com o baseado na boca, olhos semicerrados,
  ponta laranja mais forte. (A fumaça o jogo desenha.)

## Tarefa 11: a tela do PC
- `assets/png/pc/monitor.png` (**500×332**): a moldura de um monitor CRT bege dos anos 90 vista de frente,
  ocupando a imagem toda (cantos arredondados). A **área da tela fica em x=40, y=26, com 420×252**: pinte essa
  área de quase preto (o jogo desenha a tela por cima). Embaixo da tela: uma marca inventada ("TUBOTRON"),
  botões e um LED verde. Plástico bege, levemente amarelado pelo tempo.
- `assets/png/pc/app_feira.png`, `app_loja.png`, `app_desligar.png` (**24×24**): ícones de área de trabalho
  no estilo anos 90. Feira = folha verde com cifrão; Loja = pacote de correio; Desligar = botão de energia.

## Tarefa 12: ícones novos do HUD (24×24)
- `assets/png/hud/prensado.png`: tijolinho prensado marrom-esverdeado com uma fita bege em volta.
- `assets/png/hud/semente_prensado.png`: saquinho plástico com fecho vermelho e 4 sementes marrons dentro.

---

## Para o Ronan (não precisa mandar ao Gemini)
- Imagens de referência para mandar junto: `screens/q_dia.png` (o quarto com a arte provisória feita por código),
  `screens/fumaca_feira.png` (a tela do PC) e `screens/gem_jogo.png` (a arte que ele já fez).
- **Tudo já está ligado no código:** cada PNG que chegar com o nome e o tamanho certos entra sozinho no lugar
  da arte provisória. Se faltar algum, o jogo continua usando a provisória daquela peça.
- O piso e as paredes só trocam quando chegarem os 4 pisos e as 2 paredes básicas.
- Tarefas 1 a 6 (personagem andando, sala de cultivo, vaso, timers, lâmpadas, ícones) foram entregues e instaladas
  em 03/12/2026. A sala de cultivo com placas de metal e a mesa ficaram guardadas em
  `assets/alternativas/sala_cultivo/`, para quando o jogo tiver uma segunda sala.
- O que **não** passar ao Gemini: mexer no código, na simulação ou no HUD.

---

# Parte 3: modo inspeção (tarefas 13 a 17)

Cole esta parte depois da parte 2 (as regras gerais lá de cima continuam valendo).

O jogador chega perto de um vaso e abre uma **tela de inspeção**: a planta aparece **grande**, em pé, à esquerda,
e à direita uma **lupa** mostra de perto uma folha ou um bud. É assim que ele descobre o que a planta tem
(sede, fome, excesso de adubo, encharcada) e quando colher (pelos tricomas). Tudo em pixel art, no mesmo estilo
do jogo, só que com mais detalhe. Pasta de tudo: `assets/png/inspecao/`.

## Tarefa 13: a planta de perto (256×384)
- `inspecao/default_muda.png`, `default_vegetativo.png`, `default_floracao.png`, `default_pronta.png`, `default_morta.png`.
- A mesma planta das artes pequenas (64×96), agora com folhas recortadas de 5–7 folíolos, nervuras, caule com nós.
  Nas **últimas ~60 linhas**, a boca do vaso de barro com terra (o resto do vaso fica fora da tela).
  Base do caule no meio (x ≈ 128).
- Floração: buds se formando com pistilos brancos. Pronta: buds grandes e cheios, pistilos alaranjados,
  brilho de resina. Morta: seca, marrom, caída.
- Opcional, depois: `inspecao/lenta_floracao.png` e `lenta_pronta.png` com buds **roxos** (a genética Lenta).

## Tarefa 14: folhas na lupa (160×160)
- `inspecao/folha_saudavel.png`: folha verde viva, nervuras claras, folíolos firmes.
- `inspecao/folha_fome.png`: falta de nutriente: amarelando das bordas e de baixo, nervuras ainda verdes.
- `inspecao/folha_sede.png`: murcha: folíolos caídos e enrolados, verde mais opaco.
- `inspecao/folha_queimada.png`: excesso de adubo: pontas queimadas marrom-alaranjadas, verde escuro demais.
- `inspecao/folha_encharcada.png`: água demais: folha "inchada", verde-pálido, curvada para baixo.
- A folha preenche o quadrado (o jogo recorta num círculo de 160); fundo transparente.

## Tarefa 15: bud e tricomas na lupa (160×160)
O ponto de colheita é pela cor dos tricomas (as "gotinhas" de resina em cima do bud).
- `inspecao/bud_cedo.png`: bud pequeno, muitos pistilos brancos, poucos tricomas.
- `inspecao/bud_transparente.png`: tricomas cristalinos, transparentes (ainda cedo).
- `inspecao/bud_leitoso.png`: tricomas brancos leitosos (**ponto certo**), pistilos alaranjados.
- `inspecao/bud_ambar.png`: tricomas âmbar/dourados (passou do ponto), pistilos marrons.
- Opcional, depois: as mesmas 4 com prefixo `lenta_` (bud roxo).

## Tarefa 16: a lupa (192×192)
- `inspecao/lupa.png`: aro de lupa de metal com cabo saindo para baixo-direita (o cabo pode passar da borda:
  corte nela). **No meio, um círculo totalmente transparente de 160 de diâmetro**, centralizado (é por ele que
  o jogo mostra a folha ou o bud). Um reflexo branco no vidro, de leve, perto do aro.

## Tarefa 17: o fundo (640×360)
- `inspecao/fundo.png`: o quarto visto de perto e fora de foco: parede verde listrada, luz quente vindo de cima,
  canto escuro. Sem planta, sem personagem. Pode ser opaco (é o fundo da tela inteira). O jogo amplia ×2.

## Para o Ronan
- Ordem que mais ajuda: 13 (pelo menos `default_vegetativo` e `default_pronta`), 15, 14, 16, 17.
- Confira cada entrega com `.venv\Scripts\python tools\checar_arte.py <pasta do zip> --folha screens\folha_arte.png`.

---

# Parte 4: refinamento (tarefas 18 a 25)

Cole esta parte depois das anteriores (as regras gerais lá de cima continuam valendo). Mande junto as imagens
da seção "Para o Ronan" no fim.

As partes 2 e 3 ficaram muito boas e já estão no jogo. O quarto está ótimo. Agora quero refinar algumas peças,
principalmente as da **lupa**, porque é por elas que o jogador diagnostica a planta e decide a hora de colher.
Mesmos nomes e tamanhos de antes: é só substituir o arquivo.

## Tarefa 18: buds na lupa, de novo (160×160) — a mais importante
Hoje os buds parecem cachos de bolinhas (uvas). Um bud de cannabis é outra coisa:
- **Forma:** um cone alongado e denso (mais alto que largo, ~90×130 dentro do quadro), feito de **cálices em forma
  de gota** empilhados, com **folhinhas de açúcar** finas e serrilhadas saindo entre eles. Nada de esferas lisas.
- **Pistilos:** fios finos e curvos (1 pixel), saindo dos cálices.
- **Tricomas:** são a peça principal. Cada um é um "cogumelinho": talo de 1–2 pixels e uma cabeça redonda de
  2×2 ou 3×3. Muitos, cobrindo cálices e folhinhas de açúcar, mais densos nas pontas.
- **Os 4 estados usam o mesmo bud** (mesma silhueta, mesma posição); só mudam tricomas e pistilos. O jogador
  precisa distinguir num relance:
  - `bud_cedo.png`: bud menor e mais aberto, **muitos pistilos brancos** longos, quase sem tricomas.
  - `bud_transparente.png`: tricomas **cristalinos**: cabeça clara azulada com brilho branco, parecendo vidro.
    Pistilos ainda brancos.
  - `bud_leitoso.png`: tricomas **branco leitoso opaco** (o ponto certo). Pistilos alaranjados.
  - `bud_ambar.png`: tricomas **âmbar/dourados** (cabeça laranja-mel). Pistilos marrom-ferrugem, folhinhas de
    açúcar começando a secar.
- Cor do bud por genética (mesmos 4 estados para cada uma):
  - `bud_<estado>.png`: verde-limão (a padrão, usada também pelo prensado).
  - `lenta_bud_<estado>.png`: roxo (refazer no novo formato).
  - **Novo:** `rapida_bud_<estado>.png`: rosa/magenta, que é a cor que a Rápida já tem no quarto.
- Transparência: pode usar até 4 níveis fixos de alfa para o vidro dos tricomas; sem borrão.

## Tarefa 19: folhas na lupa, de novo (160×160)
Hoje elas parecem agave/babosa (roseta de pontas). Quero **uma folha de cannabis em leque**:
- 7 folíolos (5 nas fases fracas) longos e serrilhados saindo **do mesmo ponto**, abertos em leque; o do meio maior.
  Nervura central clara em cada folíolo. Talo (pecíolo) entrando por baixo, no meio.
- **Mesma folha nos 5 estados**, só muda o sintoma:
  - `folha_saudavel.png`: verde vivo, folíolos firmes e retos.
  - `folha_fome.png`: amarela a partir da base e das bordas; nervuras ainda esverdeadas.
  - `folha_sede.png`: folíolos **pendurados**, moles, caindo para baixo do ponto de união; verde opaco.
  - `folha_queimada.png`: pontas marrom-alaranjadas, secas e **torcidas para cima**; resto verde escuro demais.
  - `folha_encharcada.png`: verde-pálido, folíolos grossos curvados para baixo **em garra** (a ponta dobra).
- A folha ocupa quase todo o quadrado (o jogo recorta num círculo de 160 de diâmetro).

## Tarefa 20: a planta de perto, de novo (256×384)
- Hoje é um caule reto com tufos colados. Quero estrutura de planta:
  - caule principal com **nós alternados**; de cada nó sai um **galho lateral** em diagonal para cima;
  - **folhas em leque grandes** (iguais à da tarefa 19, menores) penduradas nos galhos, algumas na frente
    do caule e outras atrás (mais escuras), para dar volume.
- Mantenha o vaso e a terra como estão nas últimas ~60 linhas, com a base do caule no meio (x ≈ 128).
- Deixe ~8 pixels livres nas laterais e no topo: o jogo balança a planta.
- Arquivos:
  - refazer `default_muda`, `default_vegetativo`, `default_floracao`, `default_pronta`, `default_morta`;
  - **novos** `rapida_floracao.png` e `rapida_pronta.png`, com buds rosa/magenta como no quarto;
  - **novos** `lenta_muda.png` e `lenta_vegetativo.png`, com folhas verde-azuladas mais escuras como a Lenta do quarto;
  - refazer `lenta_floracao.png` e `lenta_pronta.png` no novo formato.
- Buds no topo de cada galho e um bud maior (a "cola") no topo do caule, no mesmo estilo da tarefa 18.

## Tarefa 21: o fundo, de novo (640×360)
- Hoje o degradê pontilhado parece cortina de teatro e tem um **corte duro** perto de x ≈ 510, onde vira um
  bloco escuro liso.
- Quero o canto do quarto, fora de foco e com poucos detalhes:
  - parede verde listrada com rodapé de madeira;
  - um pouco de taco no chão embaixo;
  - uma faixa de luz quente da janela vindo da direita, em diagonal.
- Pontilhado leve, nada de ruído. Sem emendas: a imagem é uma cena só, de ponta a ponta.
- A lupa fica sobre a região de x 370–560, y 55–250. Ali o fundo pode ser um pouco mais escuro e calmo,
  mas a transição tem que ser suave.

## Tarefa 22: variações da parede (64×208 cada)
- Hoje a mesma mancha de mofo aparece em todos os pedaços, e a repetição fica evidente.
- Refazer `quarto_parede_dir.png` e `quarto_parede_esq.png` **limpos**, sem mancha nenhuma.
- **Novos:**
  - `quarto_parede_dir_1.png`, `_2.png`, `_3.png`;
  - `quarto_parede_esq_1.png`, `_2.png`, `_3.png`.
- Cada variação traz um desgaste diferente, em alturas diferentes: uma mancha de umidade pequena, um rasgo
  no papel de parede descascando, uma rachadura fina.
- Todas precisam **encaixar entre si em qualquer ordem**: listras, rodapé e sanca na mesma altura e na mesma
  posição das bordas.
- O jogo mistura os pedaços sozinho.

## Tarefa 23: piso sem grade (128×64)
- Refazer `quarto_piso_0.png` a `quarto_piso_3.png`: hoje cada losango tem uma borda escura, e o chão vira
  uma grade de losangos.
- Tire a borda: as tábuas de taco devem **continuar** de um losango para o outro, na mesma direção, para que o chão
  pareça uma superfície só. A variação entre os 4 fica nos veios, nós e tons das tábuas.

## Tarefa 24: personagem fumando, de novo (64×96)
- Hoje `fumar_0`/`fumar_1` mostram outro rapaz, sem o capuz verde. Tem que ser **exatamente o mesmo personagem**
  de `player/s_0.png`: capuz, roupa, cores e cabeça na mesma posição. Virado para a frente (sul).
- `fumar_0.png`: baseado na mão, na altura do peito, com a brasa laranja visível.
- `fumar_1.png`: mão levando o baseado **à boca**, olhos semicerrados. A diferença entre os dois quadros tem que
  ser clara.
- Sem fumaça: o jogo desenha.

## Tarefa 25 (opcional, por último): plantas pequenas do quarto (64×96)
- As folhas das plantas pequenas (`plants/*`) parecem folhas de bordo/carvalho.
- Se der tempo, refaça com folhas em leque serrilhadas, iguais às da tarefa 20 em miniatura.
- Mantenha as cores de cada genética: padrão verde, Rápida rosa e Lenta roxa.

## Para o Ronan
- Ordem que mais ajuda: 18, 19, 24, 20, 21, 22, 23 e, se der, 25.
- Imagens para mandar junto:
  - `screens/n_insp_bud.png` e `screens/n_insp_lenta_sede.png`: como a lupa e a planta estão hoje;
  - `screens/n_quarto.png` e `screens/n_fumando.png`: parede, piso e personagem fumando;
  - `assets/png/player/s_0.png`: o personagem certo para a tarefa 24.
- O que já está pronto no código (não precisa fazer nada):
  - as variações de parede `quarto_parede_<dir|esq>_1..3` entram sozinhas, misturadas com a parede base;
  - os buds e plantas com prefixo `rapida_` são usados no lugar dos `default_` quando existirem;
  - quando a lupa é PNG, o jogo não desenha mais o reflexo dele por cima, só o que vem desenhado na imagem.
- O checador aceita até 4 níveis fixos de alfa por imagem (transparência de propósito); mais que isso, ele avisa.
- Confira cada entrega com `.venv\Scripts\python tools\checar_arte.py <pasta do zip> --folha screens\folha_arte.png`.

## Tarefa 26: ícones da Feira (24×24)
A Loja agora vende saquinhos e tesoura, e as compras chegam pelo correio.
- `assets/png/hud/ziplock.png`: saquinho zip lock vazio, de plástico transparente com o fecho vermelho em cima.
  Use o mesmo estilo do `semente_prensado.png`, só que sem as sementes.
- `assets/png/hud/tesoura.png`: tesoura de poda pequena, de cabo verde ou laranja, levemente aberta.

## Tarefa 27: ícone do Papo (24×24)
A Feira virou o **Papo**, um app de mensagens no PC de tubo (estilo 1998), onde os compradores mandam pedidos.
- `assets/png/pc/app_papo.png`: balão de conversa branco com contorno escuro e o "rabinho" embaixo à esquerda,
  com três pontinhos verdes dentro (ou uma folhinha verde pequena). Fundo transparente.
- Mesmo estilo e mesmo peso de contorno de `app_loja.png` e `app_desligar.png`, para os três ficarem juntos na área de trabalho.
- Não use nada parecido com o logo de WhatsApp, Telegram ou outro app real (nem o telefone dentro do balão, nem o avião de papel).
- O `app_feira.png` antigo não é mais usado: não precisa mexer nele.

## Tarefa 28: retratos dos encontros, meio corpo com gesto (160×224 cada pose)
A 1ª versão (bustos 128×176) foi recusada pelo Ronan: "zero carisma". Os quatro tinham o mesmo rosto de anime
(olho grande brilhante, sorriso genérico), de frente, parados, sem mãos. O que ele quer é o oposto:
- **Meio corpo** (da cintura para cima), ocupando a imagem toda, com **braços e mãos fazendo um gesto**:
  é a pose que conta quem a pessoa é.
- **Caricatura**, não anime: olhos pequenos (pontinhos ou tracinhos), nariz e queixo marcados, proporções
  diferentes para cada um (cabeça, ombros, altura). Cada um reconhecível só pela silhueta preta.
- Virados **três-quartos para a direita** (o jogo espelha o visitante, que fica do lado direito da tela).
- Objeto na mão quando fizer sentido (capacete, cigarrinho, dinheiro).
- Contorno escuro, 3–4 tons por cor, luz de cima à esquerda, sem antialias, fundo transparente.
- O corpo é cortado na cintura pela borda de baixo da imagem; a cena põe uma plaquinha com o nome embaixo.

Arquivos em `assets/png/retratos/<nome>_<pose>.png` (160×224):
- `eu_neutro` (mãos no bolso do moletom), `eu_desconfiado` (braços cruzados, olho apertado),
  `eu_sem_graca` (coçando a nuca). Moletom verde com capuz levantado e barba, como `player/s_0.png`.
- `motoboy_neutro` (capacete debaixo do braço, cabelo amassado), `motoboy_negociando` (esfregando os dedos,
  gesto de dinheiro), `motoboy_rindo` (cabeça para trás, mão na barriga). Biel: magro, jaqueta laranja com faixa
  refletiva, malandro e gente boa.
- `vizinha_neutro` (curvada, mão nas costas doendo), `vizinha_esperta` (piscando, segurando o cigarrinho apagado
  na altura do rosto), `vizinha_brava` (dedo em riste). Dona Marta: ~70 anos, baixinha, coque grisalho meio
  desfeito, óculos na ponta do nariz, cardigã roxo gasto, rugas de quem ri muito.
- `comprador_neutro` (mãos nos bolsos, olhando de lado), `comprador_sem_graca` (coçando a cabeça por baixo do boné),
  `comprador_feliz` (joinha com as duas mãos). Boné e camiseta azul, um pouco acima do peso.
- Personagens originais: nada copiado de outro jogo.
