# Briefing da janela do quarto igual à de perto, para o Gemini (gerador de imagem)

Como usar: **na mesma conversa** da janela por horário (ou numa nova), anexe **`janela_horarios.png`** (a folha aprovada dos 8 horários) e **`parede.png`** (a folha de paredes aprovada).
Cole tudo a partir de "INÍCIO DO PROMPT". Mande a folha aprovada ao Claude com o nome **`janela_quarto.png`**.

Para que serve: hoje a janela no quarto é fechada e a janela de perto (Q) é aberta, com vista da cidade. Ficam parecendo duas janelas diferentes. Esta folha deixa a do quarto igual à de perto.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. A **imagem 1** é a janela de perto em 8 horários que você fez e eu aprovei. A **imagem 2** é a parede do quarto.
Agora preciso **da mesma janela vista do quarto**, de longe, para ficar na parede.

## O que desenhar
- **A mesma janela** da imagem 1: moldura de madeira, folha de vidro aberta para dentro à direita, cortina vinho presa com abraçadeira à esquerda, varão com argolas, peitoril de madeira com o vasinho.
- **Vista de frente e reta** (sem perspectiva), num pedaço de parede de tábuas verticais verde-acinzentadas igual à imagem 2, com o mesmo acabamento em cima e o mesmo rodapé embaixo.
- A janela ocupa uns **70% da largura** do pedaço de parede e fica na **metade de cima** (o peitoril um pouco abaixo do meio da parede).
- Pelo vão aparece a mesma vista: prédios, árvores e céu, simplificados (vai ficar pequeno no jogo).

## 2 quadros lado a lado
1. **DIA:** céu azul do meio-dia, luz clara.
2. **NOITE:** céu escuro com estrelas e lua, janelas dos prédios acesas, o quarto mais escuro.
Mesma janela, mesma posição, mesmo tamanho nos dois.

## Como entregar
- Uma folha 16:9 com os 2 quadros, cada um com moldura fina magenta lisa #FF00FF e um rótulo pequeno embaixo (DIA / NOITE). Nenhuma parte do desenho pode usar essa cor.
- Sem texto dentro dos quadros.

Gere a folha e pare; escreva em 1–2 linhas o que eu devo conferir. Se eu escrever **aprovado**, terminamos.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Converte no mesmo método da janela grande atual (`tools/janela_varal.py`): 2 pedaços da parede da direita, dia e noite, sobre o 1º vaso, com o feixe de sol ajustado ao vão novo.
