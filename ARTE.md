# Guia de arte do GrowGame

## Resolução
- **Mundo:** 1280×720. Quarto de 6×6 tiles. Piso isométrico 128×64, parede 176 de altura, **sprites 64×96**.
- **HUD:** 640×360 ampliado ×2 (pixel grande). Fonte, molduras e ícones do HUD ficam nessa escala.
- **Cenário:** usa a arte PNG de `assets/png/world/`. Se faltar algum arquivo, aquela peça volta a ser gerada
  por código (1x ampliado ×2). O piso e as paredes só trocam se os 4 pisos e as 2 paredes básicas do quarto existirem.

## O que já aceita arte própria
| O quê | Tamanho | Arquivo |
|---|---|---|
| Planta (cada fase) | 64×96 | `assets/png/plants/<genetica>_<fase>.png` ou `assets/png/plants/default_<fase>.png` |
| Personagem (cada direção/quadro) | 64×96 | `assets/png/player/<dir>_<quadro>.png` |
| Piso de taco (4 variações) | 128×64 | `assets/png/world/quarto_piso_0.png` … `quarto_piso_3.png` |
| Parede do quarto (1 pedaço) | 64×208 | `assets/png/world/quarto_parede_esq.png`, `quarto_parede_dir.png` |
| Parede com janela / pôster | 64×208 | `quarto_parede_dir_janela` (pedaço 4), `quarto_parede_esq_poster` (pedaço 2) |
| Cama (2×1 tiles) | 192×160 | `assets/png/world/quarto_cama.png` |
| Escrivaninha com PC | 128×160 | `assets/png/world/quarto_pc_on.png` (`_off` também) |
| Cadeira | 128×112 | `assets/png/world/quarto_cadeira.png` |
| Tapete e roupa no chão | 768×384 | `assets/png/world/quarto_tapete.png` (o piso inteiro, quase tudo transparente) |
| Vaso (terra na linha 8) | 64×44 | `assets/png/world/vaso.png` |
| Timer 18/6 e 12/12 | 40×80 | `assets/png/world/timer_18.png`, `timer_12.png` |
| Lâmpada (1 = HPS, 2 = LED) | 128×48 | `assets/png/world/lampada_<1|2>_<on|off>.png` |
| Personagem fumando | 64×96 | `assets/png/player/fumar_0.png` (baseado na mão), `fumar_1.png` (tragando) |
| Moldura do monitor do PC | 500×332 | `assets/png/pc/monitor.png` (tela em x=40, y=26, 420×252) |
| Ícones da área de trabalho | 24×24 | `assets/png/pc/app_feira.png`, `app_loja.png`, `app_desligar.png` |
| Inspeção: planta de perto | 256×384 | `assets/png/inspecao/default_<fase>.png` (muda, vegetativo, floracao, pronta, morta) |
| Inspeção: folha / bud na lupa | 160×160 | `inspecao/folha_<estado>.png`, `inspecao/bud_<estado>.png` |
| Inspeção: lupa e fundo | 192×192 / 640×360 | `inspecao/lupa.png`, `inspecao/fundo.png` |
| Ícone da barra/loja | 24×24 | `assets/png/hud/<nome>.png` (mao, regador, adubo, prensado, semente_prensado, semente_verde, semente_roxa…) |
| Personagem (folha única, alternativa) | 256×384 (4 quadros) ou 256×192 (2) | `assets/png/player.png` (colunas s, n, l, o) |

- **Genéticas:** `rapida`, `lenta`. **Fases:** `semente`, `muda`, `vegetativo`, `floracao`, `pronta`, `morta`.
  Pré-floração usa o desenho do vegetativo; "passou do ponto" usa o da pronta.
- **Direções:** `s` (de frente), `n` (de costas), `l` (perfil olhando para a direita), `o` (perfil para a esquerda).
  Se faltar `o`, o jogo espelha o `l`.
- **Planta:** só a planta, sem vaso. A base do caule encosta na **última linha com pixel** e fica no meio (x ≈ 32).
- **Personagem:** pés nas últimas linhas, centralizado.
- Tamanho diferente funciona (o jogo avisa no console e encaixa embaixo e centralizado).

## Movimento automático (animate.py)
A arte parada ganha movimento sozinha:
- **Planta:** balança (o topo mexe mais que a base). Com **sede**, os verdes ficam apagados e o topo cai 1–2 px.
  Com **fome**, as folhas da metade de baixo amarelam.
- **Personagem:** 4 quadros de andar a partir do quadro 0:
  `0` = desenho base, `1` = passo A gerado, `2` = seu quadro 1 (se existir), `3` = passo B gerado.
  Frente/costas: uma perna sobe 3 px. Perfil: pernas em tesoura. O tronco sobe 1 px no passo.
  Parado, ele **respira** (tronco desce 1 px de vez em quando).
- Para o passo sair certo, a **calça precisa ser azulada** (o jogo acha onde começam as pernas pela cor).
  Com outra cor, ele usa 62% da altura do desenho.
- Se você desenhar os **quatro quadros** (`_0` a `_3`), o jogo usa os seus e não gera nada.
  O perfil para a esquerda (`o`) espelha o `l` quando o `l` tem os 4 quadros e o `o` não.
- **Ícones do HUD:** os 24×24 entram na barra de ferramentas, na loja e nos ícones grandes (moeda, lâmpada).
  Os ícones pequenos 9×9 (balões, tooltip, relógio) continuam os de código.

## Estilo
- Rampas de 4–6 tons por material, sombreado com dithering, contorno colorido (tom escuro da própria cor).
- Luz vem de cima (a lâmpada): borda de cima mais clara.
- Isometria: linhas "deitadas" andam 2 px para o lado e 1 para cima.

## Antes de pedir ao Gemini
O Gemini tem limite de uso apertado, então cada imagem refeita sai caro. Pedido só sai com a referência pronta (Ronan, 22/12).

1. **Personagem: nunca descreva de cabeça.** Cada um tem uma ficha em `docs/personagens/FICHAS.md` (imagem, o que é sempre, o que é
   nunca, roupa de cada lugar). Escreva num arquivo só o que acontece, o lugar e a luz, e rode
   `.venv\Scripts\python tools\personagens.py pedido <pasta> --quem ronnie:casa,marta --cena cena.txt`. Sai o `pedido.txt` completo e as
   imagens numeradas para anexar. Sem ficha ou sem a roupa, ele não gera. Personagem novo: aprove o retrato e crie a ficha antes de qualquer cena.
2. **Objeto e quarto:** `.venv\Scripts\python tools\ficha_gemini.py <pasta>` gera `ficha_objetos.png` (HPS, LED, Quantum Bar, vaso, planta e
   bud) e `ficha_quartos.png` (anexe só o quarto da cena). Objeto fora da ficha: recorte do jogo, ampliado. Escrever não substitui a imagem.
3. **Referência só de arte conferida.** Personagem sai do retrato do diálogo, nunca de uma cena recém-gerada: erro na referência vira erro em tudo.
4. **Confira o pedido antes de enviar:** o lugar é o daquele dia da história? O objeto é o do jogo? O quinto de baixo está livre para a legenda?
5. **Confira a imagem antes de aprovar:** `tools\personagens.py conferir <prancha> <saida.png> --quem ... --rostos "x,y,lado;..."`. Um recorte
   por rosto, em todos os quadros, e cada item da lista marcado. Um item errado reprova a prancha.
6. **Pixel art de verdade, sempre** (Ronan, 23/12: "tá parecendo imagem de IA"). A imagem do Gemini nunca entra só reduzida: a redução suave
   borra o contorno e cria milhares de cores. Tudo passa por `tools/pixelar.py` (a `tools/prancha.py` já chama): contorno duro, cor chapada,
   até 128 cores por cena, a mesma paleta nos quatro quadros. Cena: `--pixel 1 --cores 128 --linha 1` (o padrão da `prancha.py`); o pixel 2 ficou serrilhado demais na tela cheia (Ronan, 23/12). Objeto e retrato: `--pixel 1`, retrato com `--contorno`.
   `tools/checar_arte.py` e os testes recusam imagem com mais de 600 cores. Confira ampliada ao lado do Ronnie do quarto.
   Se ele responder que "só gera texto", é falha dele: reenvie o mesmo pedido, sem mudar nada (Ronan, 23/12).
7. **Errou, corrija numa mensagem só,** com tudo o que mudar de uma vez e a prancha anterior como modelo do resto.
8. **Um chat fixo do Gemini para o jogo todo** (Ronan, 23/12). Comece com as fichas dos personagens e siga nele: ele lembra do que foi aprovado e
   corrigido. Diga sempre qual prancha ficou certa. Chat novo só se esse travar ou misturar cenas, e aí reenvie as fichas.

| O que já saiu errado | Por quê |
|---|---|
| HPS virou luminária redonda de cozinha | descrita por escrito, sem a lâmpada do jogo |
| Bud virou margarida | "flor verde", sem foto do bud |
| Colheita do dia 2 no quartinho do dia 9 | a referência do rosto era de uma cena na borracharia |
| Cenas com cara de imagem de IA | reduzidas com suavização, sem `tools/pixelar.py` |
| Ronnie envelheceu uns 15 anos | nenhuma referência de rosto, só "barba castanha" |
| Ronnie com topete em 7 cenas | a referência do rosto era de uma cena que já tinha o topete, e a conferência olhou a prancha inteira, com a cabeça pequena |

## Fluxo
0. Nomes e tamanhos oficiais: `game/artspec.py`. Confira qualquer entrega com
   `.venv\Scripts\python tools\checar_arte.py <pasta> --folha screens\folha_arte.png` (0 erros = pode entrar).
1. `.venv\Scripts\python tools\exportar_base.py --zoom 4` exporta a arte base em 64×96 para `assets/png_base/`.
2. Desenhe ou peça a arte, salve em `assets/png/` com o nome certo.
3. Rode o jogo.

Instalado em `assets/png/`: plantas do primeiro zip (`growgame_all_sprites_bundle.zip`) e personagem, vaso, timers,
lâmpadas e ícones do Gemini (`growgame_todas_tarefas_1_a_6.zip`). Depois vieram o quarto, os móveis, o PC, as
animações e a inspeção; o padrão de toda arte nova está em `docs/GUIA_DE_ESTILO_ARTE.md`.
A sala de cultivo com placas de metal e a mesa (tarefas 3 a 5) estão em `assets/alternativas/sala_cultivo/`.
Alternativas guardadas em `assets/alternativas/`: `player_casual/` e `player_zip1/` (personagem do primeiro zip,
quadros 0–1). Para usar uma, copie os PNG dela por cima de `assets/png/player/`.
