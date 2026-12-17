# Briefing da janela grande para o Gemini (gerador de imagem)

Como usar: na mesma conversa do briefing de piso e paredes (ou numa nova, anexando **`parede.png`**, a folha de paredes aprovada), cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a imagem aprovada clicando nela e mande ao Claude com o nome **`janela_grande.png`**.

Para que serve: a janela do quarto fica maior e vai para perto do canto do cultivo. É de lá que vem a luz do começo do jogo, e o primeiro vaso fica embaixo dela. O feixe de luz entrando e a mancha de sol no chão o Claude faz por código, porque eles mudam com a hora do dia.

---

INÍCIO DO PROMPT

Agora preciso de **uma janela maior** para a mesma parede do quarto. Siga exatamente o estilo da folha de paredes aprovada (imagem anexada): mesma parede de tábuas verticais verde-acinzentadas, mesmo rodapé de madeira, mesmo acabamento em cima, mesma paleta e mesmo tamanho de pixel.

## Regras (iguais às da folha de paredes)
- **Textura reta, vista de frente**, sem perspectiva nenhuma: eu entorto no jogo.
- Cada quadro mostra um pedaço de parede **da altura inteira**, do acabamento de cima até o rodapé, igual aos quadros da folha anexada.
- **Este pedaço é o dobro da largura** de um quadro da folha anexada: **10 tábuas** de largura, em vez de 5.
- Fundo liso magenta #FF00FF em volta de cada quadro (moldura), como na folha anexada, e um rótulo pequeno embaixo.
- Imagem em proporção **16:9**, com **2 quadros lado a lado**.

## Os 2 quadros
- 01 JANELA GRANDE DIA: uma janela de madeira **grande**, de duas folhas, centralizada no pedaço, ocupando cerca de **60% da largura** e da altura entre o rodapé e o acabamento de cima. Lá fora, céu azul claro de dia com uma nuvenzinha. Cortina vinho só de um lado, presa e meio aberta, para a luz entrar. O peitoril de madeira um pouco gasto.
- 02 JANELA GRANDE NOITE: **a mesma janela, idêntica** (mesma posição, tamanho, cortina e parede), com céu azul-escuro de noite, umas estrelinhas e uma lua pequena. Os vidros escuros refletem um pouco.

Gere **uma imagem só** e pare.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Converte os 2 quadros no mesmo método do `tools/piso_parede.py`: cada um vira 2 pedaços de parede (64×208 cada), na parede da direita, em cima do canto do cultivo.
- O jogo troca a janela de dia pela de noite conforme a hora.
- O feixe de luz e a mancha de sol no chão já estão no jogo, por código, e passam a sair dessa janela.
