# Briefing do varal de cura para o Gemini (gerador de imagem)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe estas 3 imagens:
1. `ronnie_ficha_jogo.png` (a ficha de jogo do Ronnie, referência de estilo e de tamanho);
2. `ambiente_prancha.png` (a prancha de estilo do quarto que você aprovou);
3. `a_0_quarto.png` (o quarto como está hoje no jogo, referência de ângulo).

Depois cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a folha aprovada clicando nela (não peça zip) e mande ao Claude com o nome da tabela no fim.

Para que serve: o varal é um item novo da Loja. O Ronnie pendura um lote colhido e, com o tempo, a flor cura e sobe uma cor (vermelha → verde → azul → dourada). Ele cabe até 3 lotes.

---

INÍCIO DO PROMPT

Você é o artista de cenário do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, que cultiva maconha escondido no quartinho do apartamento.

As imagens anexadas são as referências já aprovadas:
- o Ronnie;
- a prancha de estilo do quarto;
- o quarto como ele aparece no jogo.

Agora preciso de **um objeto novo para o quarto**, no mesmo estilo: o **varal de cura**, onde ele pendura os galhos colhidos de cabeça para baixo para secar e curar.

## Como vamos trabalhar (siga sempre)
1. Gere **uma imagem só** e pare.
2. Depois da imagem, escreva em 1–3 linhas o que eu devo conferir.
3. Se eu escrever **aprovado**, terminamos. Se eu escrever qualquer outra coisa, **refaça a mesma imagem** aplicando o que pedi.
4. Não mande zip: eu baixo a imagem direto daqui.

## Estilo
- **O mesmo estilo do Ronnie e dos móveis da prancha anexada**: pixel art com contorno escuro, sombreado em vários tons, mesma paleta, saturação e tamanho de pixel. Ao lado da cama e da escrivaninha, tem que parecer do mesmo jogo.
- **O objeto:** um **varal de chão dobrável**, daqueles baratos de secar roupa, de metal branco meio descascado, com **3 varetas** na horizontal. Os galhos ficam pendurados de cabeça para baixo nas varetas, presos com pregadores de madeira ou barbante.
- **Ângulo:** o mesmo do quarto (isométrico, visto de cima na diagonal), com o varal **paralelo à parede da janela**, igual à cama na imagem do quarto.
- **Tamanho:** o varal chega mais ou menos **na altura do peito do Ronnie** e ocupa **um quadrado do piso**.

## Regras técnicas da folha
- **Grade 4 colunas × 2 linhas**, 8 células do mesmo tamanho, mais altas que largas. Imagem em proporção **4:3**, por exemplo 2048×1536.
- **Fundo liso magenta #FF00FF** em todas as células: sem textura, sem degradê, **sem sombra no chão**, sem piso nem parede. Nenhuma parte do desenho pode usar essa cor.
- **Um desenho por célula**, inteiro, centralizado e apoiado na base da célula.
- **As células 01 a 04 são o MESMO varal, idêntico:** mesma posição, escala, ângulo e cor. Muda só o que está pendurado nele. No jogo, uma imagem troca pela outra, e o varal não pode "pular".
- Na faixa de baixo de cada célula (cerca de 8% da altura), um rótulo pequeno com número e nome, por exemplo "01. VARAL VAZIO". O desenho fica acima dessa faixa.

## A folha: VARAL
- 01 VARAL VAZIO: o varal aberto, sem nada pendurado, só os pregadores nas varetas.
- 02 VARAL 1 LOTE: o mesmo varal com **um maço** de galhos de maconha pendurado de cabeça para baixo na vareta da esquerda. Os buds são verdes, com folhinhas secando.
- 03 VARAL 2 LOTES: o mesmo varal com maços na vareta da esquerda e na do meio.
- 04 VARAL 3 LOTES: o mesmo varal cheio, com um maço em cada uma das 3 varetas.
- 05 ÍCONE VARAL: o varal vazio, simplificado e de frente, **bem legível em tamanho pequeno** (vai virar um ícone de 24×24 na Loja). Contorno grosso, poucas cores.
- 06 ÍCONE MAÇO: só um maço de galhos pendurado, simplificado, também para ícone de 24×24.
- 07 e 08: **células vazias**, só o fundo magenta, sem rótulo.

Pode gerar a folha agora.

FIM DO PROMPT

---

## Nome para mandar ao Claude (folha aprovada)
| Imagem | Arquivo | Vira no jogo |
|---|---|---|
| folha | `varal.png` | `world/quarto_varal_0..3` (vazio, 1, 2 e 3 lotes), `hud/varal`, `hud/maco` |

## O que o Claude faz quando a folha chegar
- Converte a folha com o mesmo método das outras (`tools/ambiente_arte.py`): tira o magenta e o rótulo. As 4 versões do varal usam o mesmo enquadramento, para não pularem ao trocar.
- No jogo:
  - o varal entra na Loja e chega pelo correio, como os outros itens;
  - fica num quadrado livre do quarto;
  - com **E** no varal, o Ronnie pendura um lote da gaveta, até 3 lotes;
  - cada lote leva um tempo e sobe uma cor (vermelha → verde → azul → dourada), sem perder peso;
  - com **E** de novo, ele recolhe os lotes curados de volta para a gaveta;
  - o HUD mostra quanto falta para cada lote subir de cor.
- Antes de programar, o Claude confirma com o Ronan o preço do varal e o tempo de cura.
