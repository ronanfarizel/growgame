# Briefing para o Gemini: arte do GrowGame

Parte 2: o quarto (tarefas 7 a 12). Parte 3: o modo inspeção (tarefas 13 a 17).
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
