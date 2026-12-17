# Briefing dos ícones da Loja para o Gemini (gerador de imagem)

Como usar: abra uma conversa nova no Gemini (modelo que gera imagem) e anexe **`ronnie_ficha_jogo.png`** e **`ambiente_prancha.png`** (referências de estilo).
Cole tudo a partir de "INÍCIO DO PROMPT". Responda **aprovado** ou diga o que mudar.
Baixe a folha aprovada clicando nela e mande ao Claude com o nome **`icones_loja.png`**.

Esta folha substitui o `BRIEFING_VARAL.md`: o ícone do varal está aqui dentro.

---

INÍCIO DO PROMPT

Você é o artista do **GrowGame**, um jogo indie em pixel art sobre o Ronnie, que cultiva maconha escondido no quartinho do apartamento.
As imagens anexadas mostram o estilo aprovado.
Preciso dos **ícones da Loja do jogo** (o "Correio Verde", uma lojinha online de cultivo) no mesmo estilo.

## Regras
- Uma folha só, com **12 ícones em grade de 4 colunas × 3 linhas**, na ordem da lista.
- Cada ícone num quadrado de fundo **liso magenta #FF00FF**: sem textura, sem degradê, sem sombra no chão. Nenhuma parte dos desenhos pode usar essa cor.
- Embaixo de cada quadrado, um rótulo pequeno com o número e o nome.
- Os ícones vão aparecer **bem pequenos** no jogo (24×24 pixels): contorno escuro grosso, poucas cores, silhueta clara, objeto centralizado ocupando cerca de 80% do quadrado, vista de 3/4 de cima, nada de detalhe miúdo.
- Os 12 com o mesmo tamanho de objeto e a mesma luz (de cima à esquerda).
- Sem texto escrito nas embalagens.

## Os 12 ícones
1. SEMENTE RAPIDA: envelopinho de papel verde-claro com uma semente marrom na frente.
2. SEMENTE LENTA: envelopinho de papel roxo com uma semente marrom na frente.
3. ADUBO COMUM: saco pequeno de papel pardo, dobrado em cima, com um selo de folha verde.
4. ADUBO PREMIUM: o mesmo saco, mas preto com faixa dourada e brilho, claramente "caro".
5. ZIP LOCK: um saquinho plástico transparente com fecho azul, vazio, levemente amassado.
6. TESOURA DE PODA: tesoura de poda de jardim, cabo verde, lâmina curta e curva.
7. VARAL DE CURA: varal de chão dobrável de metal branco, com um maço de galhos de maconha pendurado de cabeça para baixo, preso com pregador de madeira.
8. TERRA VEGETAL: saco de terra aberto, de plástico marrom, com a terra escura aparecendo na boca.
9. SUPER SOLO PREMIUM: saco de terra maior, verde-escuro com faixa dourada, terra escura e fofa com pontinhos brancos (perlita) na boca.
10. VASO VAZIO: vaso de barro (terracota) vazio, vista de cima mostrando o fundo vazio por dentro.
11. LAMPADA HPS: lâmpada de sódio barata, bulbo comprido, luz amarelo-alaranjada, com refletor simples de metal.
12. PAINEL LED: painel de LED quadrado e fino, preto, com os LEDs acesos em rosa-roxo.

Gere **a folha** e pare. Depois escreva em 1–2 linhas o que eu devo conferir.
Se eu escrever **aprovado**, terminamos; se eu pedir mudança, refaça só os ícones citados, mantendo os outros iguais.

FIM DO PROMPT

---

## O que o Claude faz quando chegar
- Recorta cada quadrado, tira o magenta e reduz para 24×24 em `assets/png/hud/loja_<id>.png`:
  `semente_rapida`, `semente_lenta`, `adubo`, `adubo_premium`, `ziplock`, `tesoura`, `varal`, `terra`, `super_solo`, `vaso`, `lampada`, `lampada_led`.
- A Loja já procura esses nomes: com o arquivo presente, o ícone provisório sai sozinho.
- O saco de terra também vira o ícone da ferramenta Terra (tecla 3) na barra.
