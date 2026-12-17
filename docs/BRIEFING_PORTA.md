# Briefing da porta do quarto para o Gemini (gerador de imagem)

Como usar: na conversa do briefing de piso e paredes (ou numa nova, anexando **`parede.png`**, a folha de paredes aprovada), cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a imagem aprovada clicando nela e mande ao Claude com o nome **`porta.png`**.

Para que serve: o quarto ganha uma porta na parede da esquerda, entre o pôster e a escrivaninha.
É por ela que entram o Antonio, a Dona Marta e os compradores: quando alguém bate, a porta abre antes da conversa.

---

INÍCIO DO PROMPT

Agora preciso de **uma porta** para a mesma parede do quarto. Siga exatamente o estilo da folha de paredes aprovada (imagem anexada): mesma parede de tábuas verticais verde-acinzentadas, mesmo rodapé de madeira, mesmo acabamento em cima, mesma paleta e mesmo tamanho de pixel.

## Regras (iguais às da folha de paredes)
- **Textura reta, vista de frente**, sem perspectiva nenhuma: eu entorto no jogo.
- Cada quadro mostra um pedaço de parede **da altura inteira**, do acabamento de cima até o rodapé, com **5 tábuas de largura**, igual aos quadros da folha anexada.
- A porta fica centralizada no pedaço, ocupando cerca de **70% da largura** e **80% da altura** (do rodapé para cima).
- Fundo liso magenta #FF00FF em volta de cada quadro (moldura) e um rótulo pequeno embaixo.
- Imagem em proporção **16:9**, com **4 quadros lado a lado**.

## A porta
Porta de madeira barata de apartamento antigo, pintada de bege e descascando nas bordas, maçaneta redonda de metal, olho mágico, um adesivo meio arrancado. Batente de madeira escura.

## Os 4 quadros (a mesma porta, abrindo para dentro do quarto)
- 01 FECHADA.
- 02 FRESTA: abriu um palmo; pela fresta aparece o corredor escuro com luz amarelada.
- 03 MEIO ABERTA: a folha da porta em escorço, metade do vão mostra o corredor.
- 04 ABERTA: o vão todo mostra o corredor do prédio, escuro, com uma lâmpada amarela fraca e o piso de cerâmica.

Mesma posição, mesmo tamanho e mesma parede nos 4 quadros: só a porta muda. Gere **uma imagem só** e pare.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Converte os 4 quadros no mesmo método do `tools/piso_parede.py` (64×208, parede da esquerda, pedaço 3).
- Quando alguém bate, a porta abre (quadros 1→4) antes da cena de diálogo e fecha depois.
