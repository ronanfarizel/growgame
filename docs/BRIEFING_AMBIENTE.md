# Briefing do ambiente para o Gemini (gerador de imagem): objetos do quarto e plantas no vaso

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe estas 3 imagens:
1. `ronnie_ficha_jogo.png` (a ficha de jogo aprovada: é a referência de estilo e de tamanho);
2. `C:\growgame-codigo\screens\j_2_regar.png` (o quarto como está hoje, com o Ronnie novo: referência de ângulo e de onde cada coisa fica);
3. `C:\growgame-codigo\screens\folha_arte.png` (a arte antiga: mostra o que cada objeto é).

Depois cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe cada folha aprovada clicando nela (não peça zip) e mande ao Claude com o nome da tabela no fim.

---

INÍCIO DO PROMPT

Você é o artista de cenário do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, que cultiva maconha escondido no quartinho do apartamento.
O Ronnie (imagem anexada 1) já está pronto e aprovado. Agora o cenário precisa ficar **no mesmo estilo dele**, porque hoje os objetos do quarto e as plantas parecem de outro jogo (imagens anexadas 2 e 3). Vamos refazer **uma imagem por vez**, seguindo a fila abaixo.

## Como vamos trabalhar (siga sempre)
1. Comece pela imagem 1 da fila. Gere **uma imagem só** e pare.
2. Depois de cada imagem, escreva em 1–3 linhas: o número e o nome dela, e o que eu devo conferir.
3. Espere a minha resposta:
   - Se eu escrever **aprovado**, passe para a próxima imagem da fila.
   - Se eu escrever qualquer outra coisa, leia com atenção, **refaça a mesma imagem** aplicando o que pedi e mostre de novo. Não avance enquanto eu não aprovar.
4. Tudo o que já foi aprovado vira regra, principalmente **o estilo, o ângulo e o tamanho** definidos na imagem 1.
5. Nunca pule uma imagem nem junte duas numa só. Se tiver dúvida, pergunte antes de gerar.
6. Não mande zip: eu baixo cada imagem direto daqui.

## Estilo
- **O mesmo estilo do Ronnie**: pixel art com contorno escuro, sombreado em vários tons, mesma paleta e saturação, mesmo nível de detalhe e o mesmo tamanho de pixel. Lado a lado com ele, tem que parecer do mesmo jogo e do mesmo artista.
- Clima: quartinho simples de apartamento pequeno, móveis baratos e gastos, nada de luxo.
- **Ângulo**: o quarto do jogo é **isométrico** (visto de cima na diagonal, piso em losango 2:1). Desenhe cada objeto **exatamente no ângulo e na orientação em que ele aparece na imagem anexada 2** (por exemplo, a cama encostada na parede da janela, a escrivaninha encostada na parede esquerda). Só o estilo muda; o ângulo e a posição continuam.
- **Tamanho**: respeite a escala do Ronnie. Ele tem cerca de 1,75 m. A cama, a cadeira, a escrivaninha e o vaso têm tamanho de verdade em relação a ele.

## Regras técnicas das FOLHAS (imagens 2 a 5)
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho, **mais altas que largas**. Imagem em proporção **4:3** (por exemplo 2048×1536).
- **Fundo de uma cor lisa só, magenta #FF00FF**, em todas as células: sem textura, sem degradê, **sem sombra no chão**, sem piso nem parede desenhados. Nenhuma parte dos objetos pode usar essa cor.
- **Um objeto por célula**, inteiro, centralizado, apoiado na base da célula. Não corte nenhuma parte.
- **Mesma escala em todas as células da folha** (um vaso não pode ficar do tamanho da cama).
- Na **faixa de baixo de cada célula** (cerca de 8% da altura), um rótulo pequeno com número e nome, por exemplo "01. VASO". O objeto fica acima dessa faixa.

## Fila de imagens

### 1. Prancha de estilo e escala
Uma cena de referência, com fundo liso claro: o **Ronnie de pé** (da ficha de jogo) ao lado de **um vaso com uma planta pronta para colher**, da **cama** e da **escrivaninha com o PC**, no ângulo isométrico do jogo. Serve para aprovarmos o estilo e o tamanho de tudo em relação a ele. Depois de aprovada, todas as folhas seguem esta prancha.

### 2. Folha MÓVEIS 1
- 01 VASO: vaso de barro (terracota) com terra escura, **vazio**, sem planta.
- 02 CAMA: cama de solteiro simples, lençol azul amarrotado, travesseiro, cabeceira de madeira.
- 03 PC DESLIGADO: escrivaninha de madeira com um PC antigo (monitor de tubo bege), teclado e gabinete embaixo, tela apagada.
- 04 PC LIGADO: a mesma escrivaninha da 03, idêntica, com a tela acesa (brilho verde-azulado).
- 05 CADEIRA: cadeira de escritório azul, de rodinhas, meio gasta.
- 06 LÂMPADA HPS APAGADA: luminária de cultivo barata, refletor de metal com uma lâmpada amarela, apagada. Vista de baixo na diagonal, como pendurada no teto.
- 07 LÂMPADA HPS ACESA: a mesma da 06, acesa, com brilho amarelo-alaranjado.
- 08 LÂMPADA LED APAGADA: painel LED de cultivo quadrado e moderno, apagado.

### 3. Folha MÓVEIS 2
- 01 LÂMPADA LED ACESA: o mesmo painel da 08 anterior, aceso, com brilho rosa-violeta típico de LED de cultivo.
- 02 TIMER 18/6: um pedestal fino com um timer digital de tomada no alto, mostrando "18".
- 03 TIMER 12/12: o mesmo timer, mostrando "12".
- 04 TAPETE: tapete vinho surrado, visto de cima no ângulo isométrico (em losango).
- 05 ROUPA NO CHÃO: um montinho de roupa jogada (camiseta e calça).
- 06 CAIXA DE PIZZA: uma caixa de pizza vazia no chão.
- 07 LATAS: duas latas de "Cole Gas" amassadas no chão.
- 08 VENTILADOR: um ventilador de chão barato, branco.

### 4. Folha PLANTAS: PRENSADO (genética de semente de prensado)
A planta **sem o vaso**: só o caule e a planta, com o pé do caule no centro da base da célula (o jogo põe ela dentro do vaso da folha 2). Mesma escala em todas as fases; a planta **pronta tem a altura do ombro do Ronnie**.
Folhas verde-médio, flores (buds) verde-claras com pelinhos laranja.
- 01 SEMENTE: um brotinho minúsculo saindo da terra (só duas folhinhas).
- 02 MUDA: plantinha pequena com poucos pares de folhas.
- 03 VEGETATIVO: planta média, cheia de folhas, sem flores.
- 04 FLORAÇÃO: planta grande com os primeiros buds aparecendo nas pontas.
- 05 PRONTA: planta grande e carregada de buds grossos e brilhantes, pronta para colher.
- 06 MORTA: a planta seca, marrom, caída.
- 07 COM SEDE: a planta da 03 murcha, com as folhas caídas.
- 08 COM FOME: a planta da 03 com as folhas de baixo amareladas.

### 5. Folha PLANTAS: RÁPIDA
As mesmas 8 células e regras da folha 4, mas da genética **Rápida**: planta mais baixa e compacta, folhas verde-claras, **buds rosados**.

### 6. Folha PLANTAS: LENTA
As mesmas 8 células e regras da folha 4, mas da genética **Lenta**: planta mais alta e cheia (a pronta passa da cabeça do Ronnie), folhas verde-azuladas escuras, **buds roxos**.

Comece agora pela imagem 1.

FIM DO PROMPT

---

## Nomes para mandar ao Claude (folhas aprovadas)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| 1 | `ambiente_prancha.png` | referência (não entra no jogo) |
| 2 | `moveis1.png` | `world/vaso`, `world/quarto_cama`, `world/quarto_pc_off/on`, `world/quarto_cadeira`, `world/lampada_1_off/on`, `world/lampada_2_off` |
| 3 | `moveis2.png` | `world/lampada_2_on`, `world/timer_18/12`, `world/quarto_tapete` + enfeites novos |
| 4 | `plantas_prensado.png` | `plants/default_*` (prensado usa a padrão) |
| 5 | `plantas_rapida.png` | `plants/rapida_*` |
| 6 | `plantas_lenta.png` | `plants/lenta_*` |

## O que o Claude faz quando as folhas chegarem
- Um conversor (mesmo método dos personagens) que encaixa cada objeto no tamanho do jogo:
  - vaso 64×44, cama 192×160, PC 128×160, cadeira 128×112, lâmpadas 128×48, timer 40×80;
  - plantas 64×96, todas na mesma escala.
- Ajuste de posição de cada móvel no quarto, comparando com a screenshot.
- Plantas com sede e com fome passam a usar o desenho próprio (hoje a cor é mudada por código).
- Os enfeites novos (roupa, pizza, latas, ventilador) entram espalhados pelo quarto.
- Piso e paredes ficam para outro briefing: precisam de encaixe exato no losango, então o Gemini vai fazer só a textura, e o Claude recorta por código.
