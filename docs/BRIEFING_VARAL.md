# Briefing do ícone do varal de cura para o Gemini (gerador de imagem)

O varal de cura é **um item da Loja**, como a tesoura: não aparece no quarto. Comprado, a flor da gaveta cura sozinha e cada lote sobe uma cor uma vez.
Por isso só falta **o ícone da Loja**.

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem), anexe **`ronnie_ficha_jogo.png`** e **`ambiente_prancha.png`** (referências de estilo) e cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a imagem aprovada clicando nela e mande ao Claude com o nome **`varal.png`**.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art. As imagens anexadas mostram o estilo aprovado do jogo.
Preciso de **um ícone** para a Loja do jogo, no mesmo estilo: o **varal de cura**.

- O desenho: um **varal de chão dobrável**, barato, de metal branco, com **um maço de galhos de maconha pendurado de cabeça para baixo** numa vareta, preso com um pregador de madeira. Buds verdes, folhinhas secando.
- Vai aparecer **bem pequeno** no jogo (24×24 pixels), então simplifique ao máximo: contorno escuro grosso, poucas cores, silhueta clara, nada de detalhe miúdo.
- **Fundo liso magenta #FF00FF**: sem textura, sem degradê, sem sombra no chão. Nenhuma parte do desenho pode usar essa cor.
- Imagem **quadrada**, por exemplo 1024×1024, com o ícone centralizado ocupando cerca de 80% dela.
- Sem texto e sem rótulo.

Gere **uma imagem só** e pare. Se eu escrever **aprovado**, terminamos; se eu pedir mudança, refaça a mesma imagem.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Tira o magenta e reduz para 24×24 em `hud/varal.png`, o ícone do item na Loja. Hoje ele usa o ícone do pote.
