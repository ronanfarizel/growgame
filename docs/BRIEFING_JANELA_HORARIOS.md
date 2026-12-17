# Briefing da janela de perto por horário, para o Gemini (gerador de imagem)

Como usar: na **mesma conversa** em que o Gemini fez a janela de perto (ou numa nova), anexe **`janela_perto_1.png`** (a folha aprovada dos quadros 01–06) e **`ambiente_prancha.png`** (estilo).
Cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a folha aprovada clicando nela e mande ao Claude com o nome **`janela_horarios.png`**.

Para que serve: hoje a janela de perto tem só dia e uma noite feita escurecendo o dia. Com esta folha, a vista muda com a hora do jogo:
- o sol nasce à esquerda e se põe à direita;
- a luz e as sombras acompanham o sol;
- as janelas dos prédios e o poste acendem quando escurece.

O balanço da cortina continua vindo dos 12 quadros que você já aprovou. Aqui o Gemini só precisa desenhar a cena parada.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. A **imagem 1** é a janela de perto que você já fez e eu aprovei.
Agora preciso da **mesma cena em 8 horários do dia**, para a vista mudar com o relógio do jogo.

## O que NÃO pode mudar (igual ao quadro 01 da imagem 1)
- Mesmo enquadramento, mesmo tamanho e mesma posição de tudo: janela aberta, folha de vidro aberta à direita, varão, peitoril, vasinho no peitoril, prédios, árvores, poste, caixas d'água e nuvens no mesmo lugar.
- Cortina **parada na posição de descanso do quadro 01** (presa com a abraçadeira).
- Mesmo estilo de pixel art, mesmo contorno, mesmo tamanho de pixel.

## O que muda: só a luz, o céu e as luzes acesas
O sol anda **da esquerda para a direita** ao longo do dia: nasce à esquerda, atrás dos prédios; passa alto no meio do dia, acima do quadro; e se põe à direita.
A luz que entra pela janela e as sombras seguem o sol. O sol baixo à esquerda faz sombras longas para a direita; o sol alto faz sombras curtas; o sol baixo à direita faz sombras longas para a esquerda.

1. **01 MADRUGADA (0h–5h):** céu azul-escuro quase preto, lua alta no meio do céu, estrelas, poste aceso, poucas janelas de prédio acesas (amarelas). Dentro do quarto, tudo escuro e azulado.
2. **02 AMANHECER (5h–7h):** horizonte rosa e laranja **à esquerda**, sol nascendo à esquerda atrás dos prédios, prédios em contraluz, céu ainda azulado em cima. Poste ainda aceso, uma ou outra janela acesa. Uma faixa de luz laranja fraca entra e bate no peitoril vindo da esquerda.
3. **03 MANHÃ (7h–10h):** céu azul limpo, sol amarelo baixo **no canto de cima à esquerda**, luz quente. Sombras compridas para a direita nos prédios e no peitoril. A luz do sol entra inclinada da esquerda e ilumina o vasinho.
4. **04 MEIO-DIA (10h–14h):** igual ao quadro 01: céu azul claro, sol alto, fora do quadro, luz branca e forte, sombras curtas.
5. **05 TARDE (14h–17h):** céu azul um pouco mais dourado, sol baixo **no canto de cima à direita**, luz amarelada. Sombras compridas para a esquerda. A luz entra inclinada da direita.
6. **06 PÔR DO SOL (17h–19h):** céu laranja, rosa e roxo, sol grande e laranja **encostando no horizonte à direita**, prédios em contraluz, nuvens pintadas de laranja por baixo. Janelas dos prédios começando a acender e poste acendendo. Luz laranja forte entra pela direita.
7. **07 ANOITECER (19h–21h):** céu azul-profundo, com uma última faixa roxa no horizonte à direita. Muitas janelas acesas e poste aceso; as primeiras estrelas. O quarto fica escuro.
8. **08 NOITE (21h–24h):** céu escuro com estrelas, **lua nascendo baixa à esquerda**, janelas acesas (menos que no anoitecer), poste aceso, luz azul da lua no peitoril.

## Como entregar
- **Uma folha só**, com os **8 quadros em grade de 4 colunas × 2 linhas**, proporção **16:9**, na ordem da lista.
- Cada quadro com uma moldura fina de magenta liso #FF00FF em volta e um rótulo pequeno embaixo com o número e o nome. Nenhuma parte do desenho pode usar essa cor.
- Sem texto dentro dos quadros.

Gere **a folha** e pare. Depois escreva em 1–2 linhas o que eu devo conferir.
Se eu escrever **aprovado**, terminamos; se eu pedir mudança, refaça só os quadros citados, mantendo os outros iguais.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Recorta os 8 quadros em `assets/png/inspecao/janela_hora_<nome>.png`, alinhados com o quadro 01 (mesmo tamanho dos 12 quadros da cortina).
- A tela da janela escolhe o horário pela hora do jogo e **funde aos poucos** com o próximo. Às 6h30, por exemplo, é metade amanhecer e metade manhã, para a luz não pular.
- A cortina dos 12 quadros recebe a cor da luz do horário (laranja no pôr do sol, azul de noite), para combinar com a cena.
- O painel continua mostrando a força do sol de verdade do jogo. Florar só com a janela continua dando 12/12, das 6h às 18h.
- A noite feita escurecendo o dia (`janela_noite_*`) sai do jogo; os arquivos só são apagados com o seu OK.
