# Briefing da janela de perto (inspeção) para o Gemini (gerador de imagem)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe **a sua imagem de referência da janela**, junto com **`ambiente_prancha.png`** (estilo).
Cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** a cada folha ou diga o que mudar.
Baixe as 2 folhas aprovadas clicando nelas e mande ao Claude com os nomes **`janela_perto_1.png`** e **`janela_perto_2.png`**.

Para que serve: no jogo, perto da janela, a tecla **Q** abre a janela de perto (como a inspeção da planta). Hoje ela é desenhada por código (provisória).
A arte nova tem **12 quadros** da cortina balançando de leve, o triplo dos 4 quadros das animações de hoje, para o movimento ficar bem suave.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, que cultiva maconha escondido no quartinho do apartamento.
A **imagem 1** é a referência da janela: siga a composição dela. A **imagem 2** mostra o estilo aprovado do jogo (pixel art, paleta e contorno): redesenhe a referência nesse estilo.

## O que eu preciso
A **janela do quarto vista de perto**, de frente, com a parede de tábuas verde-acinzentadas em volta, o peitoril de madeira e uma **cortina vinho** de um lado, presa e meio aberta.
Lá fora, céu azul claro de dia com uma nuvenzinha. A luz do sol entra pela janela.
A cortina **balança de leve com a brisa**: é uma animação em loop de **12 quadros**.

## Regras da animação
- **Tudo igual nos 12 quadros**: mesmo enquadramento, mesma janela, mesma parede, mesma luz. **Só a cortina se mexe** (e a nuvem pode andar 1–2 pixels por quadro).
- O movimento é **pequeno e suave**: a barra da cortina e a parte presa ficam paradas; a ponta solta vai um pouco para dentro do quarto e volta. Do quadro 12 volta para o 1 sem salto.
- Quadros 1–6: a cortina vai do ponto de descanso até o máximo do balanço. Quadros 7–12: volta ao descanso.

## Como entregar
- **2 folhas**, cada uma com **6 quadros em grade de 3 colunas × 2 linhas**, proporção **16:9**.
- Folha 1: quadros 01 a 06. Folha 2: quadros 07 a 12.
- Cada quadro com uma moldura fina de magenta liso #FF00FF em volta e um rótulo pequeno embaixo com o número (01, 02...). Nenhuma parte do desenho pode usar essa cor.
- Sem texto dentro dos quadros.

Comece pela folha 1. Gere **uma imagem só** e pare. Quando eu escrever **aprovado**, faça a folha 2 **idêntica**, continuando o movimento.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Recorta os 12 quadros, tira o magenta e salva em `assets/png/inspecao/janela_00..11.png` (520×430).
- A tela da janela já procura esses arquivos e toca os 12 quadros a 6 por segundo (a cortina vai e volta em 2 s). A informação do sol continua por cima.
