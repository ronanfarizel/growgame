# Briefing: cenas da história refeitas em pixel art (Gemini)

Como usar: abra uma **conversa nova** no Gemini (modelo que gera imagem) e anexe as imagens da pasta
`7_cenas_pixel` do pacote:
- **`retratos_ref.png`**: os 4 retratos aprovados (Ronnie, Antonio, Dona Marta, comprador). **É a régua do estilo.**
- **`sala_pc.png`**: o quarto do jogo (cama, janela com cortina vermelha, escrivaninha com PC de tubo).
- **`intro_composicao.png`**: as 4 cenas atuais. **A composição está aprovada; o estilo não** (parece pintura,
  não pixel art).
- **`elevador_composicao.png`** e **`fim_demo_composicao.png`**: as outras 2 cenas, mesmo caso.

Cole tudo a partir de "INÍCIO DO PROMPT". É **uma imagem por vez** (6 no total). Mande ao Claude com os nomes
**`intro_1.png`** a **`intro_4.png`**, **`elevador.png`** e **`fim_demo.png`** (de preferência num zip com a pasta
`folhas_brutas/`).

Para que serve: as 4 cenas aparecem quando o Ronnie fuma o primeiro baseado e vai até a janela (game/historia.py).
O elevador e o fim da demo entram depois. Hoje elas destoam do jogo: são ilustrações lisas de IA, enquanto os
retratos e o quarto são pixel art com o pixel aparecendo.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em **pixel art**. As imagens anexadas:
- **retratos_ref**: os personagens aprovados. **Este é o estilo que eu quero**: pixel grande e visível, cores chapadas, contorno escuro de 1 pixel, sombra em 2 ou 3 tons sem degradê.
- **sala_pc**: o quarto do Ronnie no jogo.
- **intro_composicao**, **elevador_composicao** e **fim_demo_composicao**: cenas que já existem. **Mantenha a composição** (o que aparece, onde e em que pose), mas **refaça no estilo dos retratos**. As atuais parecem pintura digital, e isso é o que não pode.

## Como desenhar (o mais importante)
1. Desenhe a cena em **resolução baixa de verdade: 320 × 180 pixels**.
2. Depois **amplie 4 vezes sem suavizar** (vizinho mais próximo), para 1280 × 720. Cada pixel do desenho vira um **quadrado de 4 × 4** na imagem final, nítido, com as bordas em escada.
3. **Paleta curta**, umas 32 cores no total. Nada de degradê suave, desfoque, brilho difuso, textura de pincel ou anti-aliasing.
4. Rosto, cabelo, barba e roupa do Ronnie **iguais ao retrato dele**: barba cheia castanha, cabelo curto com a lateral raspada, regata preta. Mesmo tom de pele e mesmo contorno.
5. **Sem texto** no desenho (o jogo escreve a fala embaixo), só o que já existir como objeto (ex.: o relógio de parede).

## As 6 imagens (uma por vez, 16:9)
1. **intro_1, O TRABALHO:** o Ronnie de camisa azul de atendente, crachá e fone de ouvido, numa baia cinza de telemarketing, cansado na frente de um monitor velho. Luz fria. Relógio na parede quase 18h.
2. **intro_2, AS CONTAS:** o Ronnie de regata preta sentado na cama do quarto (o do jogo), com a mão na testa, segurando um papel, cercado de boletos e envelopes.
3. **intro_3, O PRENSADO:** à noite, na janela do quarto com a cortina vermelha, fumando um baseado, relaxado. O tijolinho de prensado (marrom, com sementes) no parapeito. Cidade iluminada lá fora.
4. **intro_4, A IDEIA:** na escrivaninha, o PC de tubo mostrando uma plantinha verde num vaso, o Ronnie sorrindo para as **sementes na palma da mão**. Um vaso de barro vazio ao lado e a bandeja do dichavado.
5. **elevador:** o interior de um elevador velho de prédio popular, de frente para a porta fechada, **sem pessoas** (como a composição atual).
6. **fim_demo:** o corredor do prédio à noite visto pelo olho mágico, com o comprador (boné e camisa listrada, igual ao retrato) parado na frente da porta (como a composição atual).

## Regras técnicas
- Proporção **16:9**, imagem final **1280 × 720** (o desenho de 320 × 180 ampliado 4 vezes).
- Uma **moldura fina magenta lisa #FF00FF** em volta da cena. Nada do desenho pode usar essa cor.
- Mesma luz e mesmo quarto do jogo nas cenas 2, 3 e 4: parede verde-acinzentada de madeira, cortina vermelha, piso de taco.

Gere **só a intro_1** e pare. Escreva em 1–2 linhas o que eu devo conferir. Se eu pedir mudança, refaça a mesma imagem.
Se eu escrever **aprovado**, faça a próxima da lista, sempre no mesmo estilo da aprovada.

FIM DO PROMPT

---

## Para conferir antes de aprovar
- Dando zoom, **dá para contar os pixels**? Eles são quadrados iguais, de bordas duras? (Se tiver borda lisa e degradê, não é pixel art: peça de novo.)
- O Ronnie está igual ao retrato (barba, cabelo, regata)?
- Ficou com a mesma cara dos retratos, lado a lado?

Se ele voltar a fazer "pintura", responda na mesma conversa:
"Está pintado, não é pixel art. Desenhe em 320 × 180 pixels e amplie 4 vezes sem suavizar, com paleta curta e sem degradê, igual ao retrato_ref."

## O que o Claude faz quando chegar
- Acha a moldura magenta, recorta e reduz cada imagem para **640 × 360** pelo vizinho mais próximo (o pixel de 4 × 4 vira 2 × 2, nítido) → `assets/png/cenas/intro_0..3.png`, `elevador.png` (1280 × 720) e `fim_demo.png` (1280 × 720).
- O `tools/cenas.py` hoje recorta a folha antiga em grade 2 × 2; muda para uma imagem por cena.
- O jogo já mostra intro_0..3 na história da janela: com os arquivos novos, troca sozinho.
